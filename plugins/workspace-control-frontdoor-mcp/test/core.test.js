import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { createServer } from "node:http";
import {
  chmodSync,
  existsSync,
  mkdtempSync,
  mkdirSync,
  readFileSync,
  renameSync,
  symlinkSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import {
  FrontDoorPolicyError,
  buildControlEnvelope,
  buildIntakeEnvelope,
  ensureDurableDirectory,
  persistCandidateTransaction,
  persistEnvelope,
  persistWorkspaceControlCandidate,
  readTaskStatus,
  recoverWorkspaceControlCandidates,
} from "../src/core.js";
import {
  HOP_AUTH_HEADER,
  createHttpHandler,
  resolveTaskStateSnapshot,
  verifySandboxBoundary,
} from "../server.js";

const META = {
  "openai/session": "session-test-123",
  "openai/subject": "subject-test-456",
};
const HOP_TOKEN = "a".repeat(64);

test("front-door install shell operators have valid Bash syntax", () => {
  for (const relative of [
    "../install/install_persistent.sh",
    "../install/verify_persistent.sh",
    "../install/refresh_task_state_snapshot_v1.sh",
  ]) {
    execFileSync("bash", ["-n", fileURLToPath(new URL(relative, import.meta.url))], {
      stdio: "pipe",
    });
  }
});

test("refresh temp snapshot staging path is process-unique", () => {
  const script = readFileSync(
    fileURLToPath(
      new URL("../install/refresh_task_state_snapshot_v1.sh", import.meta.url),
    ),
    "utf8",
  );
  const tempLine = script
    .split("\n")
    .find((line) =>
      line.includes('NEXT="$STATE_BASE/snapshots/.$EXPECTED_SHA.tmp.'),
    );
  assert.equal(
    tempLine?.trim(),
    'NEXT="$STATE_BASE/snapshots/.$EXPECTED_SHA.tmp.$$"',
  );
});


test(
  "installer enumerates preserved candidates through protected intake permissions",
  { skip: process.env.CI !== "true" },
  () => {
    const installer = readFileSync(
      fileURLToPath(new URL("../install/install_persistent.sh", import.meta.url)),
      "utf8",
    );
    assert.match(
      installer,
      /done < <\(sudo find "\$WORKSPACE_ROOT\/tasks\/intake" -maxdepth 1 -type f -name 'frontdoor-mcp-\*\.json' -print0\)/,
    );

    const root = mkdtempSync(join(tmpdir(), "wc-frontdoor-intake-perms-"));
    const intake = join(root, "tasks", "intake");
    const candidate = join(
      intake,
      "frontdoor-mcp-intake--11111111-1111-4111-8111-111111111111.json",
    );
    const seed = join(root, "seed.json");
    writeFileSync(seed, "{}\n");

    try {
      execFileSync(
        "sudo",
        [
          "-n",
          "install",
          "-d",
          "-m",
          "0770",
          "-o",
          "root",
          "-g",
          "root",
          intake,
        ],
        { stdio: "pipe" },
      );
      execFileSync(
        "sudo",
        [
          "-n",
          "install",
          "-m",
          "0600",
          "-o",
          "root",
          "-g",
          "root",
          seed,
          candidate,
        ],
        { stdio: "pipe" },
      );

      assert.throws(
        () =>
          execFileSync(
            "find",
            [intake, "-maxdepth", "1", "-type", "f", "-name", "frontdoor-mcp-*.json", "-print"],
            { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] },
          ),
      );

      const found = execFileSync(
        "sudo",
        [
          "-n",
          "find",
          intake,
          "-maxdepth",
          "1",
          "-type",
          "f",
          "-name",
          "frontdoor-mcp-*.json",
          "-print",
        ],
        { encoding: "utf8" },
      ).trim();
      assert.equal(found, candidate);
    } finally {
      execFileSync("sudo", ["-n", "rm", "-rf", root], { stdio: "pipe" });
    }
  },
);

test(
  "refresh bootstrap is commit-bound across worktree mutation and rejects corrupted reuse",
  { skip: process.env.CI !== "true" },
  async () => {
    const repoRoot = fileURLToPath(new URL("../../../", import.meta.url));
    const script = fileURLToPath(
      new URL("../install/refresh_task_state_snapshot_v1.sh", import.meta.url),
    );
    const sha = execFileSync("git", ["-C", repoRoot, "rev-parse", "HEAD"], {
      encoding: "utf8",
    }).trim();
    const targetRel =
      "tasks/active/workspace-frontdoor-task-state-refresh-v1.json";
    const targetPath = join(repoRoot, targetRel);
    const original = readFileSync(targetPath);
    const committed = execFileSync(
      "git",
      ["-C", repoRoot, "show", `${sha}:${targetRel}`],
    );
    assert.deepEqual(original, committed);

    const root = mkdtempSync(join(tmpdir(), "wc-frontdoor-refresh-e2e-"));
    const stateBase = join(root, "task-state");
    const lockBase = join(root, "locks");
    const syncDir = join(root, "sync");

    const runRefresh = (extraEnv = {}) =>
      new Promise((resolve, reject) => {
        const child = spawn("bash", [script, repoRoot, sha, "bootstrap"], {
          env: {
            ...process.env,
            WORKSPACE_CONTROL_FRONTDOOR_TASK_STATE_BASE: stateBase,
            WORKSPACE_CONTROL_FRONTDOOR_LOCK_BASE: lockBase,
            ...extraEnv,
          },
          stdio: ["ignore", "pipe", "pipe"],
        });
        let stdout = "";
        let stderr = "";
        child.stdout.on("data", (chunk) => {
          stdout += chunk.toString();
        });
        child.stderr.on("data", (chunk) => {
          stderr += chunk.toString();
        });
        child.on("error", reject);
        child.on("close", (code) => {
          if (code === 0) resolve({ stdout, stderr });
          else {
            const error = new Error(
              `refresh failed with code ${code}: ${stderr || stdout}`,
            );
            error.stdout = stdout;
            error.stderr = stderr;
            reject(error);
          }
        });
      });

    const waitFor = async (path, attempts = 500) => {
      for (let i = 0; i < attempts; i += 1) {
        if (existsSync(path)) return;
        await new Promise((resolve) => setTimeout(resolve, 10));
      }
      throw new Error(`timed out waiting for ${path}`);
    };

    try {
      const staleLiteralTemp = join(
        stateBase,
        "snapshots",
        "." + sha + ".tmp.$",
      );
      execFileSync(
        "sudo",
        [
          "-n",
          "install",
          "-d",
          "-m",
          "0755",
          "-o",
          "root",
          "-g",
          "root",
          stateBase,
          join(stateBase, "snapshots"),
          staleLiteralTemp,
        ],
        { stdio: "pipe" },
      );
      assert.equal(
        existsSync(staleLiteralTemp),
        true,
        "test setup must create the root-owned stale literal .tmp.$ path",
      );

      const first = runRefresh({
        WORKSPACE_CONTROL_FRONTDOOR_TEST_SYNC_DIR: syncDir,
      });
      await waitFor(join(syncDir, "source-check-complete"));

      const mutated = Buffer.concat([
        original,
        Buffer.from("\n "),
      ]);
      writeFileSync(targetPath, mutated);
      assert.notDeepEqual(readFileSync(targetPath), committed);
      writeFileSync(join(syncDir, "continue"), "continue\n");

      const { stdout } = await first;
      assert.match(
        stdout,
        /FRONTDOOR_TASK_SOURCE_MATERIALIZATION=PASS/,
      );
      assert.match(
        stdout,
        /FRONTDOOR_TASK_CAPSULE_VALIDATION=PASS .*legacy_invalid=6/,
      );
      assert.match(stdout, /FRONTDOOR_TASK_STATE_BOOTSTRAP=PASS/);
      assert.equal(
        existsSync(staleLiteralTemp),
        true,
        "refresh must ignore, not consume, the stale literal .tmp.$ directory",
      );
      assert.equal(
        readFileSync(join(stateBase, "current", "SOURCE_SHA"), "utf8").trim(),
        sha,
        "refresh must publish the exact expected snapshot despite stale literal temp state",
      );

      const snapshotTarget = join(stateBase, "current", targetRel);
      assert.deepEqual(readFileSync(snapshotTarget), committed);
      assert.notDeepEqual(readFileSync(snapshotTarget), mutated);

      // Restore the mutable checkout before the reuse attempt so the second
      // execution reaches existing-snapshot verification rather than failing
      // the initial clean-worktree operator preflight.
      writeFileSync(targetPath, original);

      const corruptRel = "tasks/active/cis560-exam1-preparation-v1.json";
      const corruptPath = join(stateBase, "current", corruptRel);
      execFileSync("sudo", ["-n", "rm", "-f", corruptPath], {
        stdio: "pipe",
      });

      let reuseError;
      try {
        await runRefresh();
      } catch (error) {
        reuseError = error;
      }
      assert.ok(reuseError, "corrupted snapshot reuse must fail");
      assert.match(
        String(reuseError.stderr ?? reuseError.message),
        /EXISTING_SNAPSHOT_CONTENT_INVALID|EXISTING_SNAPSHOT_MISMATCH/,
      );
    } finally {
      writeFileSync(targetPath, original);
      execFileSync("sudo", ["-n", "rm", "-rf", root], { stdio: "pipe" });
    }
  },
);


test(
  "refresh bootstrap works beneath production-like restricted service root",
  { skip: process.env.CI !== "true" },
  async () => {
    const repoRoot = fileURLToPath(new URL("../../../", import.meta.url));
    const script = fileURLToPath(
      new URL("../install/refresh_task_state_snapshot_v1.sh", import.meta.url),
    );
    const sha = execFileSync("git", ["-C", repoRoot, "rev-parse", "HEAD"], {
      encoding: "utf8",
    }).trim();

    const root = mkdtempSync(join(tmpdir(), "wc-frontdoor-restricted-root-"));
    const serviceRoot = join(root, "service-root");
    const stateBase = join(serviceRoot, "task-state");
    const lockBase = join(root, "locks");

    execFileSync(
      "sudo",
      [
        "-n",
        "install",
        "-d",
        "-m",
        "0750",
        "-o",
        "root",
        "-g",
        "root",
        serviceRoot,
      ],
      { stdio: "pipe" },
    );

    assert.throws(
      () => readFileSync(join(serviceRoot, "unreadable-probe")),
      /EACCES|ENOENT/,
    );

    try {
      const result = await new Promise((resolve, reject) => {
        const child = spawn("bash", [script, repoRoot, sha, "bootstrap"], {
          env: {
            ...process.env,
            WORKSPACE_CONTROL_FRONTDOOR_TASK_STATE_BASE: stateBase,
            WORKSPACE_CONTROL_FRONTDOOR_LOCK_BASE: lockBase,
          },
          stdio: ["ignore", "pipe", "pipe"],
        });
        let stdout = "";
        let stderr = "";
        child.stdout.on("data", (chunk) => {
          stdout += chunk.toString();
        });
        child.stderr.on("data", (chunk) => {
          stderr += chunk.toString();
        });
        child.on("error", reject);
        child.on("close", (code) => {
          if (code === 0) resolve({ stdout, stderr });
          else reject(new Error(
            `restricted-root refresh failed with code ${code}: ${stderr || stdout}`,
          ));
        });
      });

      assert.match(result.stdout, /FRONTDOOR_TASK_STATE_BOOTSTRAP=PASS/);
      const activeSha = execFileSync(
        "sudo",
        ["-n", "cat", join(stateBase, "current", "SOURCE_SHA")],
        { encoding: "utf8" },
      ).trim();
      assert.equal(activeSha, sha);
    } finally {
      execFileSync("sudo", ["-n", "rm", "-rf", serviceRoot], {
        stdio: "pipe",
      });
      execFileSync("rm", ["-rf", root], { stdio: "pipe" });
    }
  },
);

test("submit candidate requires authentic openai/session metadata", () => {
  assert.throws(
    () => buildIntakeEnvelope({ objective: "smoke", meta: {} }),
    (error) =>
      error instanceof FrontDoorPolicyError &&
      error.code === "CHATGPT_SESSION_REQUIRED",
  );
});

test("intake candidate is always UNDECIDED and binds session plus server event", () => {
  const envelope = buildIntakeEnvelope({
    objective: "Dec-1 smoke",
    meta: META,
    eventId: "11111111-1111-4111-8111-111111111111",
    submittedAt: "2026-11-29T21:00:00.000Z",
  });
  assert.equal(envelope.provenance.session_id, META["openai/session"]);
  assert.equal(envelope.provenance.subject_id, META["openai/subject"]);
  assert.equal(envelope.candidate.authorization_state, "UNDECIDED");
});

test("control candidate is task-bound and non-authoritative", () => {
  const envelope = buildControlEnvelope({
    taskId: "workspace-chat-executor-compatibility-v1",
    intent: "PROVIDE_DECISION",
    text: "continue bounded certification",
    meta: META,
    eventId: "22222222-2222-4222-8222-222222222222",
  });
  assert.equal(
    envelope.candidate.target_task_id,
    "workspace-chat-executor-compatibility-v1",
  );
  assert.equal(envelope.candidate.authorization_state, "UNDECIDED");
});

test("outbox persistence is create-only", () => {
  const stateRoot = mkdtempSync(join(tmpdir(), "wc-frontdoor-state-"));
  const envelope = buildIntakeEnvelope({
    objective: "persist smoke",
    meta: META,
    eventId: "33333333-3333-4333-8333-333333333333",
  });
  persistEnvelope(stateRoot, "intake", envelope);
  assert.throws(
    () => persistEnvelope(stateRoot, "intake", envelope),
    (error) =>
      error instanceof FrontDoorPolicyError &&
      error.code === "EVENT_ALREADY_PERSISTED",
  );
});

test("first canonical lane directory is durably committed through its parent", () => {
  const root = mkdtempSync(join(tmpdir(), "wc-frontdoor-durable-dir-"));
  const stateRoot = join(root, "outbox");
  const lane = join(stateRoot, "intake");
  const synced = [];

  const created = ensureDurableDirectory(lane, {
    syncDirectory(path) {
      synced.push(path);
    },
  });

  assert.equal(created, true);
  assert.equal(existsSync(stateRoot), true);
  assert.equal(existsSync(lane), true);
  assert.deepEqual(synced.slice(-4), [
    stateRoot,
    root,
    lane,
    stateRoot,
  ]);
  assert.ok(
    synced.includes(dirname(root)),
    "ancestor replay must include the parent of the pre-existing test root",
  );
});

test("persistEnvelope creates the first canonical lane before committing the record", () => {
  const root = mkdtempSync(join(tmpdir(), "wc-frontdoor-first-record-"));
  const stateRoot = join(root, "outbox");
  const envelope = buildIntakeEnvelope({
    objective: "first canonical record",
    meta: META,
    eventId: "88888888-8888-4888-8888-888888888888",
  });

  const path = persistEnvelope(stateRoot, "intake", envelope);

  assert.equal(existsSync(stateRoot), true);
  assert.equal(existsSync(join(stateRoot, "intake")), true);
  assert.equal(existsSync(path), true);
});

test("retry re-establishes parent durability after interruption between mkdir and parent fsync", () => {
  const root = mkdtempSync(join(tmpdir(), "wc-frontdoor-retry-barrier-"));
  const stateRoot = join(root, "outbox");
  const lane = join(stateRoot, "intake");
  const envelope = buildIntakeEnvelope({
    objective: "retry durability barrier",
    meta: META,
    eventId: "99999999-9999-4999-8999-999999999999",
  });

  let injected = false;
  assert.throws(
    () =>
      persistEnvelope(stateRoot, "intake", envelope, {
        directoryOptions: {
          beforeParentSync(path) {
            if (!injected && path === lane) {
              injected = true;
              throw new Error("injected-after-lane-mkdir-before-parent-fsync");
            }
          },
        },
      }),
    /injected-after-lane-mkdir-before-parent-fsync/,
  );

  assert.equal(existsSync(lane), true);
  assert.equal(
    existsSync(join(lane, "99999999-9999-4999-8999-999999999999.json")),
    false,
  );

  const synced = [];
  let beforeCommitObservedParentBarrier = false;
  const path = persistEnvelope(stateRoot, "intake", envelope, {
    directoryOptions: {
      syncDirectory(path) {
        synced.push(path);
      },
    },
    beforeCommit() {
      const laneIndex = synced.lastIndexOf(lane);
      const parentIndex = synced.lastIndexOf(stateRoot);
      assert.ok(laneIndex >= 0, "retry must fsync the existing lane");
      assert.ok(
        parentIndex > laneIndex,
        "retry must fsync the lane parent after the lane before record commit",
      );
      beforeCommitObservedParentBarrier = true;
    },
  });

  assert.equal(beforeCommitObservedParentBarrier, true);
  assert.equal(existsSync(path), true);
});

test("interrupted canonical write never exposes a final record", () => {
  const stateRoot = mkdtempSync(join(tmpdir(), "wc-frontdoor-state-"));
  const envelope = buildIntakeEnvelope({
    objective: "fault smoke",
    meta: META,
    eventId: "66666666-6666-4666-8666-666666666666",
  });
  assert.throws(
    () =>
      persistEnvelope(stateRoot, "intake", envelope, {
        beforeCommit() {
          throw new Error("injected-before-rename");
        },
      }),
    /injected-before-rename/,
  );
  assert.equal(
    existsSync(join(stateRoot, "intake", "66666666-6666-4666-8666-666666666666.json")),
    false,
  );
});

test("split persistence is recoverable from canonical outbox commit", () => {
  const stateRoot = mkdtempSync(join(tmpdir(), "wc-frontdoor-state-"));
  const workspaceRoot = mkdtempSync(join(tmpdir(), "wc-workspace-"));
  const envelope = buildIntakeEnvelope({
    objective: "recovery smoke",
    meta: META,
    eventId: "77777777-7777-4777-8777-777777777777",
  });
  assert.throws(
    () =>
      persistCandidateTransaction(
        stateRoot,
        workspaceRoot,
        "intake",
        envelope,
        {
          afterCanonical() {
            throw new Error("injected-between-locations");
          },
        },
      ),
    /injected-between-locations/,
  );
  assert.equal(
    existsSync(join(stateRoot, "intake", "77777777-7777-4777-8777-777777777777.json")),
    true,
  );
  const mirror = join(
    workspaceRoot,
    "tasks",
    "intake",
    "frontdoor-mcp-intake--77777777-7777-4777-8777-777777777777.json",
  );
  assert.equal(existsSync(mirror), false);
  assert.equal(recoverWorkspaceControlCandidates(stateRoot, workspaceRoot), 1);
  assert.equal(existsSync(mirror), true);
  assert.deepEqual(
    JSON.parse(readFileSync(mirror, "utf8")),
    JSON.parse(
      readFileSync(
        join(stateRoot, "intake", "77777777-7777-4777-8777-777777777777.json"),
        "utf8",
      ),
    ),
  );
  assert.equal(recoverWorkspaceControlCandidates(stateRoot, workspaceRoot), 0);
});

test("workspace candidate transport writes only to tasks/intake and is create-only", () => {
  const workspaceRoot = mkdtempSync(join(tmpdir(), "wc-workspace-"));
  const envelope = buildIntakeEnvelope({
    objective: "candidate transport smoke",
    meta: META,
    eventId: "44444444-4444-4444-8444-444444444444",
  });
  const path = persistWorkspaceControlCandidate(workspaceRoot, envelope);
  assert.equal(
    path,
    join(
      workspaceRoot,
      "tasks",
      "intake",
      "frontdoor-mcp-intake--44444444-4444-4444-8444-444444444444.json",
    ),
  );
  assert.equal(existsSync(path), true);
  const payload = JSON.parse(readFileSync(path, "utf8"));
  assert.equal(payload.provenance.session_id, META["openai/session"]);
  assert.equal(payload.candidate.authorization_state, "UNDECIDED");
  assert.throws(
    () => persistWorkspaceControlCandidate(workspaceRoot, envelope),
    (error) =>
      error instanceof FrontDoorPolicyError &&
      error.code === "WORKSPACE_CANDIDATE_ALREADY_EXISTS",
  );
});

test("workspace candidate transport rejects authority tampering", () => {
  const workspaceRoot = mkdtempSync(join(tmpdir(), "wc-workspace-"));
  const envelope = buildIntakeEnvelope({
    objective: "tamper smoke",
    meta: META,
    eventId: "55555555-5555-4555-8555-555555555555",
  });
  envelope.candidate.authorization_state = "ALLOW";
  assert.throws(
    () => persistWorkspaceControlCandidate(workspaceRoot, envelope),
    (error) =>
      error instanceof FrontDoorPolicyError &&
      error.code === "AUTHORIZATION_STATE_INVALID",
  );
});

test("query status reads the exact durable task capsule", () => {
  const root = mkdtempSync(join(tmpdir(), "wc-root-"));
  mkdirSync(join(root, "tasks", "active"), { recursive: true });
  writeFileSync(
    join(root, "tasks", "active", "example-task.json"),
    JSON.stringify({
      task_id: "example-task",
      title: "Example",
      status: "IN_PROGRESS",
      current_stage: "test",
      next_safe_action: "continue",
      blockers: ["gate"],
      remaining_work: ["one", "two"],
      checkpoints: [{ id: "cp-1" }, { id: "cp-2" }],
    }),
  );
  const status = readTaskStatus(root, "example-task");
  assert.equal(status.status, "IN_PROGRESS");
  assert.equal(status.remaining_work_count, 2);
  assert.equal(status.latest_checkpoint_id, "cp-2");
});

test("health exposes the exact active task-state SHA", async () => {
  const workspaceRoot = mkdtempSync(join(tmpdir(), "wc-workspace-"));
  const taskStateRoot = mkdtempSync(join(tmpdir(), "wc-task-state-"));
  const stateRoot = mkdtempSync(join(tmpdir(), "wc-frontdoor-state-"));
  const sha = "0123456789abcdef0123456789abcdef01234567";
  writeFileSync(join(taskStateRoot, "SOURCE_SHA"), sha + "\n");
  const server = createServer(
    createHttpHandler({
      workspaceRoot,
      taskStateRoot,
      stateRoot,
      hopToken: HOP_TOKEN,
    }),
  );
  await new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", resolve);
  });
  try {
    const { port } = server.address();
    const response = await fetch(`http://127.0.0.1:${port}/healthz`);
    assert.equal(response.status, 200);
    const body = await response.json();
    assert.equal(body.task_state_sha, sha);
  } finally {
    await new Promise((resolve) => server.close(resolve));
  }
});

test("query status reads task state from the separate snapshot root", async () => {
  const workspaceRoot = mkdtempSync(join(tmpdir(), "wc-workspace-"));
  const taskStateRoot = mkdtempSync(join(tmpdir(), "wc-task-state-"));
  const stateRoot = mkdtempSync(join(tmpdir(), "wc-frontdoor-state-"));
  mkdirSync(join(workspaceRoot, "tasks", "active"), { recursive: true });
  mkdirSync(join(taskStateRoot, "tasks", "active"), { recursive: true });
  writeFileSync(
    join(workspaceRoot, "tasks", "active", "example-task.json"),
    JSON.stringify({
      task_id: "example-task",
      title: "Stale",
      status: "IN_PROGRESS",
      current_stage: "stale",
      next_safe_action: "wrong",
      blockers: [],
      remaining_work: [],
      checkpoints: [],
    }),
  );
  writeFileSync(
    join(taskStateRoot, "tasks", "active", "example-task.json"),
    JSON.stringify({
      task_id: "example-task",
      title: "Fresh",
      status: "IN_PROGRESS",
      current_stage: "fresh",
      next_safe_action: "continue",
      blockers: [],
      remaining_work: ["one"],
      checkpoints: [{ id: "cp-fresh" }],
    }),
  );
  writeFileSync(
    join(taskStateRoot, "SOURCE_SHA"),
    "0123456789abcdef0123456789abcdef01234567\n",
  );
  const server = createServer(
    createHttpHandler({
      workspaceRoot,
      taskStateRoot,
      stateRoot,
      hopToken: HOP_TOKEN,
    }),
  );
  await new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", resolve);
  });
  try {
    const { port } = server.address();
    const body = JSON.stringify({
      jsonrpc: "2.0",
      id: 7,
      method: "tools/call",
      params: {
        name: "workspace_control_query_status",
        arguments: { task_id: "example-task" },
      },
    });
    const response = await fetch(`http://127.0.0.1:${port}/mcp`, {
      method: "POST",
      headers: {
        "content-type": "application/json",
        accept: "application/json, text/event-stream",
        [HOP_AUTH_HEADER]: HOP_TOKEN,
      },
      body,
    });
    assert.equal(response.status, 200);
    const value = await response.json();
    assert.equal(
      value.result?.structuredContent?.task_state_sha,
      "0123456789abcdef0123456789abcdef01234567",
    );
    assert.equal(value.result?.structuredContent?.task?.current_stage, "fresh");
    assert.equal(value.result?.structuredContent?.task?.latest_checkpoint_id, "cp-fresh");
  } finally {
    await new Promise((resolve) => server.close(resolve));
  }
});

test("query status pins one snapshot across an atomic current switch", async () => {
  const workspaceRoot = mkdtempSync(join(tmpdir(), "wc-workspace-"));
  const stateRoot = mkdtempSync(join(tmpdir(), "wc-frontdoor-state-"));
  const taskStateBase = mkdtempSync(join(tmpdir(), "wc-task-state-race-"));
  const snapshots = join(taskStateBase, "snapshots");
  mkdirSync(snapshots, { recursive: true });

  const oldSha = "1111111111111111111111111111111111111111";
  const newSha = "2222222222222222222222222222222222222222";
  const makeSnapshot = (sha, stage, checkpoint) => {
    const root = join(snapshots, sha);
    mkdirSync(join(root, "tasks", "active"), { recursive: true });
    writeFileSync(join(root, "SOURCE_SHA"), sha + "\n");
    writeFileSync(
      join(root, "tasks", "active", "example-task.json"),
      JSON.stringify({
        task_id: "example-task",
        title: stage,
        status: "IN_PROGRESS",
        current_stage: stage,
        next_safe_action: "continue",
        blockers: [],
        remaining_work: [],
        checkpoints: [{ id: checkpoint }],
      }),
    );
  };
  makeSnapshot(oldSha, "old-stage", "old-cp");
  makeSnapshot(newSha, "new-stage", "new-cp");

  const current = join(taskStateBase, "current");
  symlinkSync(`snapshots/${oldSha}`, current);

  let switched = false;
  const resolver = (root) => {
    const pinned = resolveTaskStateSnapshot(root);
    if (!switched) {
      const next = join(taskStateBase, ".current-next");
      symlinkSync(`snapshots/${newSha}`, next);
      renameSync(next, current);
      switched = true;
    }
    return pinned;
  };

  const server = createServer(
    createHttpHandler({
      workspaceRoot,
      taskStateRoot: current,
      stateRoot,
      hopToken: HOP_TOKEN,
      taskSnapshotResolver: resolver,
    }),
  );
  await new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", resolve);
  });
  try {
    const { port } = server.address();
    const body = JSON.stringify({
      jsonrpc: "2.0",
      id: 8,
      method: "tools/call",
      params: {
        name: "workspace_control_query_status",
        arguments: { task_id: "example-task" },
      },
    });
    const response = await fetch(`http://127.0.0.1:${port}/mcp`, {
      method: "POST",
      headers: {
        "content-type": "application/json",
        accept: "application/json, text/event-stream",
        [HOP_AUTH_HEADER]: HOP_TOKEN,
      },
      body,
    });
    assert.equal(response.status, 200);
    const value = await response.json();
    assert.equal(value.result?.structuredContent?.task_state_sha, oldSha);
    assert.equal(
      value.result?.structuredContent?.task?.current_stage,
      "old-stage",
    );
    assert.equal(
      value.result?.structuredContent?.task?.latest_checkpoint_id,
      "old-cp",
    );
    assert.equal(resolveTaskStateSnapshot(current).sha, newSha);
  } finally {
    await new Promise((resolve) => server.close(resolve));
  }
});

test("direct forged loopback MCP traffic is rejected but hop-authenticated traffic reaches MCP", async () => {
  const workspaceRoot = mkdtempSync(join(tmpdir(), "wc-workspace-"));
  const stateRoot = mkdtempSync(join(tmpdir(), "wc-frontdoor-state-"));
  const server = createServer(
    createHttpHandler({ workspaceRoot, stateRoot, hopToken: HOP_TOKEN }),
  );
  await new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", resolve);
  });
  try {
    const { port } = server.address();
    const body = JSON.stringify({
      jsonrpc: "2.0",
      id: 1,
      method: "initialize",
      params: {
        protocolVersion: "2025-06-18",
        capabilities: {},
        clientInfo: { name: "frontdoor-test", version: "1" },
        _meta: { "openai/session": "forged-local-session" },
      },
    });
    const forged = await fetch(`http://127.0.0.1:${port}/mcp`, {
      method: "POST",
      headers: {
        "content-type": "application/json",
        accept: "application/json, text/event-stream",
      },
      body,
    });
    assert.equal(forged.status, 401);

    const authenticated = await fetch(`http://127.0.0.1:${port}/mcp`, {
      method: "POST",
      headers: {
        "content-type": "application/json",
        accept: "application/json, text/event-stream",
        [HOP_AUTH_HEADER]: HOP_TOKEN,
      },
      body,
    });
    assert.equal(authenticated.status, 200);
    assert.match(authenticated.headers.get("content-type") ?? "", /^application\/json\b/);
    const responseText = await authenticated.text();
    assert.notEqual(responseText, "");
    const response = JSON.parse(responseText);
    assert.equal(response.jsonrpc, "2.0");
    assert.equal(response.id, 1);
    assert.equal(response.result?.serverInfo?.name, "workspace-control-frontdoor");
    assert.equal(response.result?.serverInfo?.version, "0.3.0");
  } finally {
    await new Promise((resolve) => server.close(resolve));
  }
});

test("sandbox verification requires task state and workspace root read-only with only candidate/outbox writes", () => {
  const workspaceRoot = mkdtempSync(join(tmpdir(), "wc-workspace-"));
  const taskStateRoot = mkdtempSync(join(tmpdir(), "wc-task-state-"));
  const stateRoot = mkdtempSync(join(tmpdir(), "wc-frontdoor-state-"));
  mkdirSync(join(workspaceRoot, "tasks", "intake"), { recursive: true, mode: 0o700 });
  chmodSync(workspaceRoot, 0o555);
  chmodSync(taskStateRoot, 0o555);
  try {
    assert.equal(
      verifySandboxBoundary(workspaceRoot, taskStateRoot, stateRoot, true),
      true,
    );
  } finally {
    chmodSync(taskStateRoot, 0o755);
    chmodSync(workspaceRoot, 0o755);
  }
});
