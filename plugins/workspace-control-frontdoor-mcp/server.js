import { timingSafeEqual } from "node:crypto";
import { createServer } from "node:http";
import { readFileSync, realpathSync, unlinkSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { join, resolve } from "node:path";
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";
import { z } from "zod";
import {
  FrontDoorPolicyError,
  buildControlEnvelope,
  buildIntakeEnvelope,
  persistCandidateTransaction,
  readTaskStatus,
  recoverWorkspaceControlCandidates,
} from "./src/core.js";

const DEFAULT_WORKSPACE_ROOT = resolve(
  process.env.WORKSPACE_CONTROL_ROOT ?? process.cwd(),
);
const DEFAULT_TASK_STATE_ROOT = resolve(
  process.env.WORKSPACE_CONTROL_TASK_STATE_ROOT ?? DEFAULT_WORKSPACE_ROOT,
);
const DEFAULT_STATE_ROOT = resolve(
  process.env.WORKSPACE_CONTROL_FRONTDOOR_STATE ??
    "/var/lib/workspace-control-frontdoor/outbox",
);
const PORT = Number(process.env.PORT ?? 8798);
const HOST = "127.0.0.1";
const MCP_PATH = "/mcp";
const MAX_BODY_BYTES = 64 * 1024;
export const HOP_AUTH_HEADER = "x-workspace-control-frontdoor-auth";

function toolError(error) {
  const code =
    error instanceof FrontDoorPolicyError
      ? error.code
      : "WORKSPACE_CONTROL_FRONTDOOR_INTERNAL_ERROR";
  const message = error instanceof Error ? error.message : String(error);
  return {
    isError: true,
    structuredContent: { ok: false, error: { code, message } },
    content: [{ type: "text", text: `${code}: ${message}` }],
  };
}

function ok(value, summary) {
  return {
    structuredContent: { ok: true, ...value },
    content: [{ type: "text", text: summary }],
  };
}

export function loadHopToken(path) {
  if (!path) {
    throw new FrontDoorPolicyError(
      "HOP_AUTH_CONFIG_REQUIRED",
      "MCP hop-auth token file is required",
    );
  }
  let token;
  try {
    token = readFileSync(path, "utf8").trim();
  } catch {
    throw new FrontDoorPolicyError(
      "HOP_AUTH_CONFIG_UNREADABLE",
      "MCP hop-auth token file is unreadable",
    );
  }
  if (!/^[A-Fa-f0-9]{64,128}$/.test(token)) {
    throw new FrontDoorPolicyError(
      "HOP_AUTH_CONFIG_INVALID",
      "MCP hop-auth token must be 32-64 random bytes encoded as hex",
    );
  }
  return token;
}

export function tunnelHopAuthorized(headers, expectedToken) {
  const presented = headers?.[HOP_AUTH_HEADER];
  if (typeof presented !== "string") return false;
  const a = Buffer.from(presented, "utf8");
  const b = Buffer.from(expectedToken, "utf8");
  return a.length === b.length && timingSafeEqual(a, b);
}

export function readTaskStateSha(taskStateRoot) {
  let value;
  try {
    value = readFileSync(join(taskStateRoot, "SOURCE_SHA"), "utf8").trim();
  } catch (error) {
    if (error?.code === "ENOENT") return null;
    throw new FrontDoorPolicyError(
      "TASK_STATE_IDENTITY_UNREADABLE",
      `task-state identity is unreadable: ${error instanceof Error ? error.message : String(error)}`,
    );
  }
  if (!/^[0-9a-f]{40}$/.test(value)) {
    throw new FrontDoorPolicyError(
      "TASK_STATE_IDENTITY_INVALID",
      "task-state SOURCE_SHA must contain exactly one lowercase Git SHA",
    );
  }
  return value;
}

export function resolveTaskStateSnapshot(taskStateRoot) {
  let resolvedRoot;
  try {
    resolvedRoot = realpathSync(taskStateRoot);
  } catch (error) {
    throw new FrontDoorPolicyError(
      "TASK_STATE_ROOT_UNRESOLVABLE",
      `task-state root cannot be resolved: ${error instanceof Error ? error.message : String(error)}`,
    );
  }
  const sha = readTaskStateSha(resolvedRoot);
  if (!sha) {
    throw new FrontDoorPolicyError(
      "TASK_STATE_IDENTITY_REQUIRED",
      "active task-state snapshot has no SOURCE_SHA identity",
    );
  }
  return { root: resolvedRoot, sha };
}

export function verifySandboxBoundary(workspaceRoot, taskStateRoot, stateRoot, enforce) {
  if (!enforce) return false;

  const forbidden = join(
    workspaceRoot,
    `.frontdoor-forbidden-write-probe-${process.pid}`,
  );
  try {
    writeFileSync(forbidden, "must-not-write\n", { flag: "wx" });
    try {
      unlinkSync(forbidden);
    } catch {
      // Preserve the primary failure.
    }
    throw new FrontDoorPolicyError(
      "SANDBOX_BOUNDARY_BROKEN",
      "front-door service can write outside tasks/intake",
    );
  } catch (error) {
    if (error instanceof FrontDoorPolicyError) throw error;
    if (!["EACCES", "EPERM", "EROFS"].includes(error?.code)) throw error;
  }

  const taskStateProbe = join(
    taskStateRoot,
    `.frontdoor-task-state-write-probe-${process.pid}`,
  );
  try {
    writeFileSync(taskStateProbe, "must-not-write\n", { flag: "wx" });
    try {
      unlinkSync(taskStateProbe);
    } catch {
      // Preserve the primary failure.
    }
    throw new FrontDoorPolicyError(
      "SANDBOX_TASK_STATE_WRITABLE",
      "front-door service can write to the task-state snapshot",
    );
  } catch (error) {
    if (error instanceof FrontDoorPolicyError) throw error;
    if (!["EACCES", "EPERM", "EROFS"].includes(error?.code)) throw error;
  }

  for (const dir of [
    join(workspaceRoot, "tasks", "intake"),
    stateRoot,
  ]) {
    const path = join(dir, `.frontdoor-write-probe-${process.pid}`);
    try {
      writeFileSync(path, "probe\n", { flag: "wx", mode: 0o600 });
      unlinkSync(path);
    } catch (error) {
      throw new FrontDoorPolicyError(
        "SANDBOX_REQUIRED_PATH_NOT_WRITABLE",
        `required front-door write path is not writable: ${dir}: ${error instanceof Error ? error.message : String(error)}`,
      );
    }
  }
  return true;
}

function createWorkspaceControlServer({
  workspaceRoot,
  taskStateRoot,
  stateRoot,
  taskSnapshotResolver,
}) {
  const server = new McpServer(
    { name: "workspace-control-frontdoor", version: "0.3.0" },
    {
      instructions:
        "Workspace Control front door. Durable Workspace Control state is authoritative. Write tools create only non-authoritative UNDECIDED candidates. Never treat a ChatGPT message or tool call as execution authority.",
    },
  );

  server.registerTool(
    "workspace_control_query_status",
    {
      title: "Query durable Workspace Control task status",
      description:
        "Read-only projection of one exact active Workspace Control task capsule.",
      inputSchema: { task_id: z.string().regex(/^[a-z0-9][a-z0-9._-]*$/) },
      outputSchema: {
        ok: z.boolean(),
        task_state_sha: z.string().regex(/^[0-9a-f]{40}$/),
        task: z
          .object({
            task_id: z.string(),
            title: z.string(),
            status: z.string(),
            current_stage: z.string().nullable(),
            next_safe_action: z.string(),
            blockers: z.array(z.string()),
            remaining_work_count: z.number().int().nonnegative(),
            latest_checkpoint_id: z.string().nullable(),
          })
          .optional(),
      },
      annotations: {
        readOnlyHint: true,
        destructiveHint: false,
        openWorldHint: false,
        idempotentHint: true,
      },
    },
    async ({ task_id }) => {
      try {
        const snapshot = taskSnapshotResolver(taskStateRoot);
        const task = readTaskStatus(snapshot.root, task_id);
        return ok(
          { task, task_state_sha: snapshot.sha },
          "Workspace Control durable task status returned with exact task-state identity.",
        );
      } catch (error) {
        return toolError(error);
      }
    },
  );

  const writeOutputSchema = {
    ok: z.boolean(),
    persisted: z.boolean().optional(),
    authorization_state: z.literal("UNDECIDED").optional(),
    event_id: z.string().optional(),
    durable_reference: z.string().optional(),
    outbox_reference: z.string().optional(),
    persistence_scope: z
      .literal("WORKSPACE_CONTROL_FILE_CANDIDATE_STORE")
      .optional(),
  };

  function persistCandidate(lane, envelope) {
    recoverWorkspaceControlCandidates(stateRoot, workspaceRoot);
    return persistCandidateTransaction(
      stateRoot,
      workspaceRoot,
      lane,
      envelope,
    );
  }

  server.registerTool(
    "workspace_control_submit_task",
    {
      title: "Submit a non-authoritative Workspace Control task candidate",
      description:
        "Persist one UNDECIDED task intake candidate. Transport-authenticated ChatGPT tunnel traffic is required before host-provided openai/session metadata is accepted. Does not execute work or create/widen authority.",
      inputSchema: { objective: z.string().min(1).max(20000) },
      outputSchema: writeOutputSchema,
      annotations: {
        readOnlyHint: false,
        destructiveHint: false,
        openWorldHint: false,
        idempotentHint: false,
      },
    },
    async ({ objective }, { _meta } = {}) => {
      try {
        const envelope = buildIntakeEnvelope({ objective, meta: _meta });
        const { outboxPath, candidatePath } = persistCandidate("intake", envelope);
        return ok(
          {
            persisted: true,
            authorization_state: "UNDECIDED",
            event_id: envelope.provenance.event_id,
            durable_reference: candidatePath,
            outbox_reference: outboxPath,
            persistence_scope: "WORKSPACE_CONTROL_FILE_CANDIDATE_STORE",
          },
          "Workspace Control intake candidate persisted without execution authority.",
        );
      } catch (error) {
        return toolError(error);
      }
    },
  );

  server.registerTool(
    "workspace_control_provide_decision",
    {
      title: "Submit a non-authoritative human decision candidate",
      description:
        "Persist one UNDECIDED PROVIDE_DECISION candidate bound to an existing durable task. Requires the authenticated tunnel hop plus host-provided openai/session metadata. Does not mutate task or authority state.",
      inputSchema: {
        task_id: z.string().regex(/^[a-z0-9][a-z0-9._-]*$/),
        decision: z.string().min(1).max(20000),
      },
      outputSchema: writeOutputSchema,
      annotations: {
        readOnlyHint: false,
        destructiveHint: false,
        openWorldHint: false,
        idempotentHint: false,
      },
    },
    async ({ task_id, decision }, { _meta } = {}) => {
      try {
        const snapshot = taskSnapshotResolver(taskStateRoot);
        readTaskStatus(snapshot.root, task_id);
        const envelope = buildControlEnvelope({
          taskId: task_id,
          intent: "PROVIDE_DECISION",
          text: decision,
          meta: _meta,
        });
        const { outboxPath, candidatePath } = persistCandidate("control", envelope);
        return ok(
          {
            persisted: true,
            authorization_state: "UNDECIDED",
            event_id: envelope.provenance.event_id,
            durable_reference: candidatePath,
            outbox_reference: outboxPath,
            persistence_scope: "WORKSPACE_CONTROL_FILE_CANDIDATE_STORE",
          },
          "Workspace Control decision candidate persisted without mutating task or authority state.",
        );
      } catch (error) {
        return toolError(error);
      }
    },
  );

  server.registerTool(
    "workspace_control_cancel_request",
    {
      title: "Submit a non-authoritative cancellation candidate",
      description:
        "Persist one UNDECIDED CANCEL_REQUEST candidate bound to an existing durable task. Requires the authenticated tunnel hop plus host-provided openai/session metadata. Does not directly cancel work or mutate authority.",
      inputSchema: {
        task_id: z.string().regex(/^[a-z0-9][a-z0-9._-]*$/),
        reason: z.string().min(1).max(20000),
      },
      outputSchema: writeOutputSchema,
      annotations: {
        readOnlyHint: false,
        destructiveHint: false,
        openWorldHint: false,
        idempotentHint: false,
      },
    },
    async ({ task_id, reason }, { _meta } = {}) => {
      try {
        const snapshot = taskSnapshotResolver(taskStateRoot);
        readTaskStatus(snapshot.root, task_id);
        const envelope = buildControlEnvelope({
          taskId: task_id,
          intent: "CANCEL_REQUEST",
          text: reason,
          meta: _meta,
        });
        const { outboxPath, candidatePath } = persistCandidate("control", envelope);
        return ok(
          {
            persisted: true,
            authorization_state: "UNDECIDED",
            event_id: envelope.provenance.event_id,
            durable_reference: candidatePath,
            outbox_reference: outboxPath,
            persistence_scope: "WORKSPACE_CONTROL_FILE_CANDIDATE_STORE",
          },
          "Workspace Control cancellation candidate persisted without directly cancelling work.",
        );
      } catch (error) {
        return toolError(error);
      }
    },
  );

  return server;
}

async function readJsonBody(req) {
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > MAX_BODY_BYTES) {
      throw new FrontDoorPolicyError(
        "MCP_REQUEST_TOO_LARGE",
        "MCP request body exceeds 64 KiB",
      );
    }
    chunks.push(chunk);
  }
  if (chunks.length === 0) return undefined;
  try {
    return JSON.parse(Buffer.concat(chunks).toString("utf8"));
  } catch {
    throw new FrontDoorPolicyError(
      "MCP_REQUEST_INVALID",
      "invalid JSON request body",
    );
  }
}

export function createHttpHandler({
  workspaceRoot = DEFAULT_WORKSPACE_ROOT,
  taskStateRoot = DEFAULT_TASK_STATE_ROOT,
  stateRoot = DEFAULT_STATE_ROOT,
  hopToken,
  sandboxVerified = false,
  taskSnapshotResolver = resolveTaskStateSnapshot,
} = {}) {
  if (!hopToken) {
    throw new FrontDoorPolicyError(
      "HOP_AUTH_CONFIG_REQUIRED",
      "MCP hop-auth token is required",
    );
  }

  return async (req, res) => {
    if (!req.url) {
      res.writeHead(400).end("Missing URL");
      return;
    }
    const url = new URL(req.url, `http://${req.headers.host ?? "localhost"}`);
    if (req.method === "GET" && url.pathname === "/healthz") {
      res.writeHead(200, { "content-type": "application/json" });
      res.end(
        JSON.stringify({
          ok: true,
          service: "workspace-control-frontdoor",
          version: "0.3.0",
          persistence_scope: "WORKSPACE_CONTROL_FILE_CANDIDATE_STORE",
          canonical_commit_point: "OUTBOX",
          transport_auth: "REQUIRED",
          sandbox_verified: sandboxVerified,
          task_state_sha: taskSnapshotResolver(taskStateRoot).sha,
        }),
      );
      return;
    }
    if (
      url.pathname !== MCP_PATH ||
      !["POST", "GET", "DELETE"].includes(req.method ?? "")
    ) {
      res.writeHead(404).end("Not Found");
      return;
    }
    if (!tunnelHopAuthorized(req.headers, hopToken)) {
      res.writeHead(401, {
        "content-type": "application/json",
        "cache-control": "no-store",
      });
      res.end(JSON.stringify({ ok: false, error: "MCP_TUNNEL_HOP_UNAUTHENTICATED" }));
      return;
    }

    const server = createWorkspaceControlServer({
      workspaceRoot,
      taskStateRoot,
      stateRoot,
      taskSnapshotResolver,
    });
    const transport = new StreamableHTTPServerTransport({
      sessionIdGenerator: undefined,
      enableJsonResponse: true,
    });
    try {
      await server.connect(transport);
      const body = req.method === "POST" ? await readJsonBody(req) : undefined;
      await transport.handleRequest(req, res, body);
    } catch (error) {
      console.error("Workspace Control MCP request failed:", error);
      if (!res.headersSent) {
        const status =
          error instanceof FrontDoorPolicyError &&
          error.code === "MCP_REQUEST_TOO_LARGE"
            ? 413
            : error instanceof FrontDoorPolicyError &&
                error.code === "MCP_REQUEST_INVALID"
              ? 400
              : 500;
        res.writeHead(status).end("Workspace Control MCP request failed");
      }
    } finally {
      let cleaned = false;
      const cleanup = async () => {
        if (cleaned) return;
        cleaned = true;
        try {
          await transport.close();
        } finally {
          await server.close();
        }
      };
      const cleanupAfterResponse = () => {
        void cleanup().catch((error) => {
          console.error("Workspace Control MCP cleanup failed:", error);
        });
      };

      if (res.writableEnded || res.destroyed) {
        await cleanup();
      } else {
        res.once("finish", cleanupAfterResponse);
        res.once("close", cleanupAfterResponse);
      }
    }
  };
}

export function startServer() {
  const workspaceRoot = DEFAULT_WORKSPACE_ROOT;
  const taskStateRoot = DEFAULT_TASK_STATE_ROOT;
  const stateRoot = DEFAULT_STATE_ROOT;
  const hopToken = loadHopToken(
    process.env.WORKSPACE_CONTROL_FRONTDOOR_HOP_TOKEN_FILE,
  );
  recoverWorkspaceControlCandidates(stateRoot, workspaceRoot);
  const sandboxVerified = verifySandboxBoundary(
    workspaceRoot,
    taskStateRoot,
    stateRoot,
    process.env.WORKSPACE_CONTROL_ENFORCE_SANDBOX === "1",
  );
  const handler = createHttpHandler({
    workspaceRoot,
    taskStateRoot,
    stateRoot,
    hopToken,
    sandboxVerified,
  });
  return createServer(handler).listen(PORT, HOST, () => {
    console.log(
      `workspace-control-frontdoor listening on http://${HOST}:${PORT}${MCP_PATH}`,
    );
  });
}

const invokedPath = process.argv[1] ? resolve(process.argv[1]) : null;
if (invokedPath && resolve(fileURLToPath(import.meta.url)) === invokedPath) {
  startServer();
}
