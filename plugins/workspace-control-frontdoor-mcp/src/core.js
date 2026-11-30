import { randomUUID } from "node:crypto";
import {
  closeSync,
  existsSync,
  fsyncSync,
  mkdirSync,
  openSync,
  readFileSync,
  readdirSync,
  renameSync,
  unlinkSync,
  writeFileSync,
} from "node:fs";
import { basename, dirname, join } from "node:path";

const TASK_ID_RE = /^[a-z0-9][a-z0-9._-]*$/;
const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

export class FrontDoorPolicyError extends Error {
  constructor(code, message) {
    super(message);
    this.name = "FrontDoorPolicyError";
    this.code = code;
  }
}

function requireNonEmptyString(value, code, label, max = 8192) {
  if (typeof value !== "string" || !value.trim()) {
    throw new FrontDoorPolicyError(code, `${label} is required`);
  }
  if (value.length > max) {
    throw new FrontDoorPolicyError(code, `${label} exceeds ${max} characters`);
  }
  return value.trim();
}

export function requireChatGptSession(meta) {
  const value = meta?.["openai/session"];
  return requireNonEmptyString(
    value,
    "CHATGPT_SESSION_REQUIRED",
    "authentic openai/session metadata",
    1024,
  );
}

export function optionalChatGptSubject(meta) {
  const value = meta?.["openai/subject"];
  if (value === undefined || value === null || value === "") return null;
  return requireNonEmptyString(
    value,
    "CHATGPT_SUBJECT_INVALID",
    "openai/subject metadata",
    1024,
  );
}

function makeProvenance(meta, { eventId = randomUUID() } = {}) {
  const sessionId = requireChatGptSession(meta);
  const subjectId = optionalChatGptSubject(meta);
  return {
    provider: "chatgpt",
    session_id: sessionId,
    subject_id: subjectId,
    event_id: eventId,
  };
}

function sourceRef(provenance) {
  return `chatgpt-mcp://session/${encodeURIComponent(provenance.session_id)}/event/${provenance.event_id}`;
}

export function buildIntakeEnvelope({
  objective,
  meta,
  submittedAt = new Date().toISOString(),
  eventId = randomUUID(),
}) {
  const cleanObjective = requireNonEmptyString(
    objective,
    "OBJECTIVE_REQUIRED",
    "objective",
    20000,
  );
  const provenance = makeProvenance(meta, { eventId });
  return {
    schema_version: 1,
    kind: "FRONTDOOR_MCP_TASK_INTAKE_CANDIDATE",
    submitted_at: submittedAt,
    provenance,
    candidate: {
      intake_id: `frontdoor-mcp:${eventId}`,
      objective: cleanObjective,
      source_ref: sourceRef(provenance),
      requested_by: "human",
      authorization_state: "UNDECIDED",
    },
  };
}

export function buildControlEnvelope({
  taskId,
  intent,
  text,
  meta,
  submittedAt = new Date().toISOString(),
  eventId = randomUUID(),
}) {
  if (!TASK_ID_RE.test(taskId ?? "")) {
    throw new FrontDoorPolicyError("TASK_ID_INVALID", "task_id is invalid");
  }
  if (!["PROVIDE_DECISION", "CANCEL_REQUEST"].includes(intent)) {
    throw new FrontDoorPolicyError(
      "CONTROL_INTENT_INVALID",
      "control intent is not permitted by this MCP surface",
    );
  }
  const cleanText = requireNonEmptyString(
    text,
    "CONTROL_TEXT_REQUIRED",
    "control text",
    20000,
  );
  const provenance = makeProvenance(meta, { eventId });
  return {
    schema_version: 1,
    kind: "FRONTDOOR_MCP_TASK_CONTROL_CANDIDATE",
    submitted_at: submittedAt,
    provenance,
    candidate: {
      control_id: `frontdoor-mcp-control:${eventId}`,
      intent,
      target_task_id: taskId,
      text: cleanText,
      source_ref: sourceRef(provenance),
      requested_by: "human",
      authorization_state: "UNDECIDED",
    },
  };
}

function validateMcpEnvelope(envelope) {
  if (!envelope || typeof envelope !== "object") {
    throw new FrontDoorPolicyError("ENVELOPE_INVALID", "candidate envelope is invalid");
  }
  if (envelope.schema_version !== 1) {
    throw new FrontDoorPolicyError("ENVELOPE_SCHEMA_INVALID", "unsupported candidate schema");
  }
  if (
    ![
      "FRONTDOOR_MCP_TASK_INTAKE_CANDIDATE",
      "FRONTDOOR_MCP_TASK_CONTROL_CANDIDATE",
    ].includes(envelope.kind)
  ) {
    throw new FrontDoorPolicyError("ENVELOPE_KIND_INVALID", "candidate kind is invalid");
  }
  const eventId = envelope?.provenance?.event_id;
  if (typeof eventId !== "string" || !UUID_RE.test(eventId)) {
    throw new FrontDoorPolicyError("EVENT_ID_INVALID", "event_id is invalid");
  }
  if (envelope?.provenance?.provider !== "chatgpt") {
    throw new FrontDoorPolicyError("PROVENANCE_PROVIDER_INVALID", "provenance provider is invalid");
  }
  requireNonEmptyString(
    envelope?.provenance?.session_id,
    "PROVENANCE_SESSION_INVALID",
    "provenance session_id",
    1024,
  );
  if (envelope?.candidate?.authorization_state !== "UNDECIDED") {
    throw new FrontDoorPolicyError(
      "AUTHORIZATION_STATE_INVALID",
      "front-door candidates must remain UNDECIDED",
    );
  }
  if (envelope?.candidate?.requested_by !== "human") {
    throw new FrontDoorPolicyError(
      "REQUESTED_BY_INVALID",
      "front-door candidate requested_by must be human",
    );
  }
  return eventId;
}

function payloadFor(envelope) {
  return JSON.stringify(envelope, null, 2) + "\n";
}

function fsyncDirectory(path) {
  const fd = openSync(path, "r");
  try {
    fsyncSync(fd);
  } finally {
    closeSync(fd);
  }
}

export function ensureDurableDirectory(
  path,
  {
    syncDirectory = fsyncDirectory,
    beforeParentSync = null,
  } = {},
) {
  const parent = dirname(path);
  if (parent === path) {
    if (!existsSync(path)) {
      throw new FrontDoorPolicyError(
        "DURABLE_DIRECTORY_ROOT_MISSING",
        "filesystem root is missing",
      );
    }
    // Re-establish a durability barrier even for an existing root.
    syncDirectory(path);
    return false;
  }

  // Always recurse, even when the parent already exists. A previous process
  // may have crashed after mkdir(path) but before fsync(parent); replaying the
  // chain makes retry/EEXIST paths safe rather than trusting visibility.
  ensureDurableDirectory(parent, { syncDirectory, beforeParentSync });

  let created = false;
  if (!existsSync(path)) {
    try {
      mkdirSync(path, { mode: 0o700 });
      created = true;
    } catch (error) {
      if (error?.code !== "EEXIST") throw error;
    }
  }

  // Both newly-created and already-visible managed directories must pass the
  // same durability barrier before callers may commit records beneath them.
  syncDirectory(path);
  beforeParentSync?.(path, parent, created);
  syncDirectory(parent);
  return created;
}

function atomicCreateText(
  finalPath,
  payload,
  {
    existingCode,
    beforeCommit,
    directoryOptions,
  } = {},
) {
  const dir = dirname(finalPath);
  ensureDurableDirectory(dir, directoryOptions);
  if (existsSync(finalPath)) {
    throw new FrontDoorPolicyError(existingCode, "immutable record already exists");
  }

  const tempPath = join(
    dir,
    `.${basename(finalPath)}.tmp-${process.pid}-${randomUUID()}`,
  );
  let fd = null;
  let renamed = false;
  try {
    fd = openSync(tempPath, "wx", 0o600);
    writeFileSync(fd, payload, { encoding: "utf8" });
    fsyncSync(fd);
    closeSync(fd);
    fd = null;

    beforeCommit?.(tempPath, finalPath);

    if (existsSync(finalPath)) {
      throw new FrontDoorPolicyError(existingCode, "immutable record already exists");
    }
    renameSync(tempPath, finalPath);
    renamed = true;
    fsyncDirectory(dir);
    return finalPath;
  } finally {
    if (fd !== null) {
      try {
        closeSync(fd);
      } catch {
        // Best-effort cleanup only.
      }
    }
    if (!renamed && existsSync(tempPath)) {
      try {
        unlinkSync(tempPath);
        fsyncDirectory(dir);
      } catch {
        // A leftover temp file is never treated as committed state.
      }
    }
  }
}

function workspaceCandidatePath(workspaceRoot, envelope) {
  const eventId = validateMcpEnvelope(envelope);
  const prefix =
    envelope.kind === "FRONTDOOR_MCP_TASK_INTAKE_CANDIDATE"
      ? "frontdoor-mcp-intake"
      : "frontdoor-mcp-control";
  return join(
    workspaceRoot,
    "tasks",
    "intake",
    `${prefix}--${eventId}.json`,
  );
}

function ensureWorkspaceControlCandidate(workspaceRoot, envelope, options = {}) {
  const path = workspaceCandidatePath(workspaceRoot, envelope);
  const payload = payloadFor(envelope);
  if (existsSync(path)) {
    if (readFileSync(path, "utf8") !== payload) {
      throw new FrontDoorPolicyError(
        "WORKSPACE_CANDIDATE_CONFLICT",
        "existing workspace candidate differs from canonical outbox record",
      );
    }
    return path;
  }
  return atomicCreateText(path, payload, {
    existingCode: "WORKSPACE_CANDIDATE_ALREADY_EXISTS",
    beforeCommit: options.beforeCommit,
  });
}

export function persistEnvelope(stateRoot, lane, envelope, options = {}) {
  if (!["intake", "control"].includes(lane)) {
    throw new FrontDoorPolicyError("STATE_LANE_INVALID", "invalid persistence lane");
  }
  const eventId = validateMcpEnvelope(envelope);
  const expectedLane =
    envelope.kind === "FRONTDOOR_MCP_TASK_INTAKE_CANDIDATE" ? "intake" : "control";
  if (lane !== expectedLane) {
    throw new FrontDoorPolicyError(
      "STATE_LANE_MISMATCH",
      "candidate kind does not match persistence lane",
    );
  }
  const path = join(stateRoot, lane, `${eventId}.json`);
  return atomicCreateText(path, payloadFor(envelope), {
    existingCode: "EVENT_ALREADY_PERSISTED",
    beforeCommit: options.beforeCommit,
    directoryOptions: options.directoryOptions,
  });
}

export function persistWorkspaceControlCandidate(
  workspaceRoot,
  envelope,
  options = {},
) {
  const path = workspaceCandidatePath(workspaceRoot, envelope);
  if (existsSync(path)) {
    throw new FrontDoorPolicyError(
      "WORKSPACE_CANDIDATE_ALREADY_EXISTS",
      "workspace candidate already exists",
    );
  }
  return atomicCreateText(path, payloadFor(envelope), {
    existingCode: "WORKSPACE_CANDIDATE_ALREADY_EXISTS",
    beforeCommit: options.beforeCommit,
    directoryOptions: options.directoryOptions,
  });
}

export function persistCandidateTransaction(
  stateRoot,
  workspaceRoot,
  lane,
  envelope,
  options = {},
) {
  const outboxPath = persistEnvelope(stateRoot, lane, envelope, {
    beforeCommit: options.beforeCanonicalCommit,
  });
  options.afterCanonical?.(outboxPath);

  try {
    const candidatePath = ensureWorkspaceControlCandidate(
      workspaceRoot,
      envelope,
      { beforeCommit: options.beforeMirrorCommit },
    );
    return { outboxPath, candidatePath };
  } catch (error) {
    throw new FrontDoorPolicyError(
      "CANDIDATE_MIRROR_PENDING_RECOVERY",
      `canonical outbox commit succeeded but workspace mirror is pending recovery: ${error instanceof Error ? error.message : String(error)}`,
    );
  }
}

export function recoverWorkspaceControlCandidates(stateRoot, workspaceRoot) {
  let recovered = 0;
  for (const lane of ["intake", "control"]) {
    const dir = join(stateRoot, lane);
    if (!existsSync(dir)) continue;
    for (const name of readdirSync(dir)) {
      if (!UUID_RE.test(name.replace(/\.json$/, "")) || !name.endsWith(".json")) {
        continue;
      }
      const path = join(dir, name);
      let envelope;
      try {
        envelope = JSON.parse(readFileSync(path, "utf8"));
      } catch {
        throw new FrontDoorPolicyError(
          "CANONICAL_OUTBOX_CORRUPT",
          `canonical outbox record is unreadable: ${name}`,
        );
      }
      const expectedLane =
        envelope?.kind === "FRONTDOOR_MCP_TASK_INTAKE_CANDIDATE"
          ? "intake"
          : envelope?.kind === "FRONTDOOR_MCP_TASK_CONTROL_CANDIDATE"
            ? "control"
            : null;
      validateMcpEnvelope(envelope);
      if (expectedLane !== lane) {
        throw new FrontDoorPolicyError(
          "CANONICAL_OUTBOX_LANE_MISMATCH",
          `canonical outbox record is in the wrong lane: ${name}`,
        );
      }
      const mirror = workspaceCandidatePath(workspaceRoot, envelope);
      const existed = existsSync(mirror);
      ensureWorkspaceControlCandidate(workspaceRoot, envelope);
      if (!existed) recovered += 1;
    }
  }
  return recovered;
}

export function readTaskStatus(workspaceRoot, taskId) {
  if (!TASK_ID_RE.test(taskId ?? "")) {
    throw new FrontDoorPolicyError("TASK_ID_INVALID", "task_id is invalid");
  }
  const path = join(workspaceRoot, "tasks", "active", `${taskId}.json`);
  let raw;
  try {
    raw = JSON.parse(readFileSync(path, "utf8"));
  } catch (error) {
    if (error?.code === "ENOENT") {
      throw new FrontDoorPolicyError("TASK_NOT_FOUND", "task capsule not found");
    }
    throw new FrontDoorPolicyError(
      "TASK_CAPSULE_UNREADABLE",
      "task capsule is unreadable",
    );
  }
  if (!raw || typeof raw !== "object" || raw.task_id !== taskId) {
    throw new FrontDoorPolicyError(
      "TASK_CAPSULE_IDENTITY_MISMATCH",
      "task capsule identity mismatch",
    );
  }
  for (const field of ["title", "status", "next_safe_action"]) {
    if (typeof raw[field] !== "string" || !raw[field]) {
      throw new FrontDoorPolicyError(
        "TASK_CAPSULE_STATUS_INVALID",
        `task capsule field ${field} is invalid`,
      );
    }
  }
  const blockers = Array.isArray(raw.blockers)
    ? raw.blockers.filter((x) => typeof x === "string")
    : [];
  const remaining = Array.isArray(raw.remaining_work)
    ? raw.remaining_work.filter((x) => typeof x === "string")
    : [];
  let latestCheckpointId = null;
  if (Array.isArray(raw.checkpoints)) {
    for (let i = raw.checkpoints.length - 1; i >= 0; i -= 1) {
      const id = raw.checkpoints[i]?.id;
      if (typeof id === "string" && id) {
        latestCheckpointId = id;
        break;
      }
    }
  }
  return {
    task_id: taskId,
    title: raw.title,
    status: raw.status,
    current_stage:
      typeof raw.current_stage === "string" ? raw.current_stage : null,
    next_safe_action: raw.next_safe_action,
    blockers,
    remaining_work_count: remaining.length,
    latest_checkpoint_id: latestCheckpointId,
  };
}
