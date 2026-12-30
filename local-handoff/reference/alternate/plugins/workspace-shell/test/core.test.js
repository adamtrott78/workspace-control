import test from "node:test";
import assert from "node:assert/strict";
import { generateKeyPairSync } from "node:crypto";
import { chmodSync, mkdtempSync, mkdirSync, writeFileSync, symlinkSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { Readable } from "node:stream";
import {
  RequestAdmissionLimiter,
  TRUSTED_REPOSITORY_REGISTRY_PATH,
  assertTargetProfile,
  authorizeCandidateEvidence,
  authorizeTaskExecution,
  canonicalize,
  readBoundedJsonBody,
  readReceiptNoFollow,
  resolveProfile,
  signCanonical,
  trustedRepositoryPolicy,
  validateTrustedRepositoryRegistry,
  verifyCanonical,
} from "../src/core.js";

test("trusted repository registry validation is canonical and fail closed", () => {
  assert.equal(
    TRUSTED_REPOSITORY_REGISTRY_PATH,
    "/etc/workspace-shell/trusted-repositories.v1.json",
  );
  const valid = {
    schema_version: 1,
    registry_version: "workspace-shell-trusted-repositories.v1",
    repositories: {
      "research-engine": {
        repository: "adamtrott78/research-engine",
        transport: "public_https",
        url: "https://github.com/adamtrott78/research-engine.git",
        profiles: ["git-read", "file-read"],
      },
    },
  };
  assert.deepEqual(validateTrustedRepositoryRegistry(valid), valid);
  for (const literal of ["1.0", "1e0"]) {
    const equivalent = JSON.parse(JSON.stringify(valid));
    equivalent.schema_version = JSON.parse(literal);
    assert.equal(equivalent.schema_version, 1);
    assert.deepEqual(validateTrustedRepositoryRegistry(equivalent), equivalent);
  }
  assert.equal(
    trustedRepositoryPolicy(valid, "research-engine").repository,
    "adamtrott78/research-engine",
  );
  assert.throws(
    () => trustedRepositoryPolicy(valid, "not-registered"),
    /TARGET_NOT_AUTHORIZED/,
  );

  const malformed = [];
  const mutate = (fn) => {
    const value = JSON.parse(JSON.stringify(valid));
    fn(value);
    malformed.push(value);
  };
  mutate((v) => { v.schema_version = true; });
  mutate((v) => {
    v.repositories["bad/target"] = v.repositories["research-engine"];
    delete v.repositories["research-engine"];
  });
  mutate((v) => { v.repositories["research-engine"].repository = "owner/repo/extra"; });
  mutate((v) => {
    v.repositories["research-engine"].repository = "../repo";
    v.repositories["research-engine"].url = "https://github.com/../repo.git";
  });
  mutate((v) => {
    v.repositories["research-engine"].repository = "_owner/repo";
    v.repositories["research-engine"].url = "https://github.com/_owner/repo.git";
  });
  mutate((v) => {
    v.repositories["research-engine"].repository = "owner/..";
    v.repositories["research-engine"].url = "https://github.com/owner/...git";
  });
  mutate((v) => {
    v.repositories["research-engine"].repository = "owner/.";
    v.repositories["research-engine"].url = "https://github.com/owner/..git";
  });
  mutate((v) => { v.repositories["research-engine"].transport = "ssh_deploy_key"; });
  mutate((v) => { v.repositories["research-engine"].url = "https://github.com/other/repo.git"; });
  mutate((v) => { v.repositories["research-engine"].profiles = []; });
  mutate((v) => { v.repositories["research-engine"].profiles = ["git-read", "git-read"]; });
  mutate((v) => { v.repositories["research-engine"].profiles = ["git-read", "unknown-profile"]; });

  for (const value of malformed) {
    assert.throws(
      () => validateTrustedRepositoryRegistry(value),
      /TRUSTED_REPOSITORY_REGISTRY_INVALID/,
    );
  }
});

test("MCP admission limiter freezes two inflight and eight queued", async () => {
  const limiter = new RequestAdmissionLimiter({ maxInflight: 2, maxQueued: 8 });
  const release1 = await limiter.acquire();
  const release2 = await limiter.acquire();
  const queued = Array.from({ length: 8 }, () => limiter.acquire());
  assert.deepEqual(limiter.snapshot(), { inflight: 2, queued: 8 });
  await assert.rejects(limiter.acquire(), /MCP_QUEUE_FULL/);

  release1();
  const release3 = await queued[0];
  assert.deepEqual(limiter.snapshot(), { inflight: 2, queued: 7 });
  release3();
  const release4 = await queued[1];
  release4();
  release2();

  for (let i = 2; i < queued.length; i += 1) {
    const release = await queued[i];
    release();
  }
  assert.deepEqual(limiter.snapshot(), { inflight: 0, queued: 0 });
});

test("MCP queued request times out and is removed from admission state", async () => {
  const limiter = new RequestAdmissionLimiter({ maxInflight: 1, maxQueued: 1 });
  const release = await limiter.acquire();
  await assert.rejects(
    limiter.acquire({ timeoutMs: 5 }),
    /MCP_QUEUE_TIMEOUT/,
  );
  assert.deepEqual(limiter.snapshot(), { inflight: 1, queued: 0 });
  release();
  assert.deepEqual(limiter.snapshot(), { inflight: 0, queued: 0 });
});

test("MCP body parser rejects over 64 KiB before SDK parsing", async () => {
  const valid = Buffer.from(JSON.stringify({ jsonrpc: "2.0", id: 1, method: "ping" }));
  assert.deepEqual(
    await readBoundedJsonBody(Readable.from([valid]), 65536),
    { jsonrpc: "2.0", id: 1, method: "ping" },
  );
  const oversized = Buffer.alloc(65537, 0x20);
  await assert.rejects(
    readBoundedJsonBody(Readable.from([oversized]), 65536),
    /MCP_REQUEST_TOO_LARGE/,
  );
  await assert.rejects(
    readBoundedJsonBody(Readable.from([Buffer.from("{")]), 65536),
    /MCP_REQUEST_INVALID/,
  );
});

test("canonical JSON and Ed25519 signatures are deterministic", () => {
  assert.equal(canonicalize({ b: 2, a: [true, "x"] }), '{"a":[true,"x"],"b":2}');
  const { privateKey, publicKey } = generateKeyPairSync("ed25519");
  const priv = privateKey.export({ type: "pkcs8", format: "pem" });
  const pub = publicKey.export({ type: "spki", format: "pem" });
  const payload = { z: "last", a: 1, nested: { y: false, x: "ok" } };
  const sig = signCanonical(payload, priv);
  assert.equal(verifyCanonical(payload, sig, pub), true);
  assert.equal(verifyCanonical({ ...payload, a: 2 }, sig, pub), false);
});

test("profile grammars reject shell/interpreter/config escape shapes", () => {
  const gitRead = resolveProfile("git-read", ["rev-parse", "HEAD"]);
  assert.equal(gitRead.executable, "/usr/bin/git");
  assert.deepEqual(gitRead.argv.slice(0, 8), [
    "-c", "core.hooksPath=/dev/null",
    "-c", "core.fsmonitor=false",
    "-c", "diff.external=",
    "-c", "credential.helper=",
  ]);
  assert.deepEqual(gitRead.argv.slice(-2), ["rev-parse", "HEAD"]);
  assert.equal(gitRead.env.GIT_TERMINAL_PROMPT, "0");
  assert.throws(
    () => resolveProfile("git-read", ["-c", "alias.x=!sh", "x"]),
    /PROFILE_ARGV_DENIED/,
  );
  assert.throws(
    () => resolveProfile("git-read", ["status;rm", "-rf", "/"]),
    /PROFILE_ARGV_DENIED/,
  );
  assert.throws(
    () => resolveProfile("pytest-bounded", ["-p", "malicious_plugin"]),
    /PROFILE_ARGV_DENIED|PATH_ESCAPE/,
  );
  assert.throws(
    () => resolveProfile("pytest-bounded", ["../../etc/passwd"]),
    /PATH_ESCAPE/,
  );
  assert.throws(
    () => resolveProfile("validation-bounded", ["preflight", "--repo", "workspace-control"]),
    /PROFILE_ARGV_DENIED/,
  );
});

test("PADataset profiles expose bounded evidence and sandboxed research only", () => {
  assert.doesNotThrow(() => assertTargetProfile("PADataset", "git-read"));
  assert.doesNotThrow(() => assertTargetProfile("PADataset", "candidate-pytest"));
  assert.doesNotThrow(() => assertTargetProfile("PADataset", "file-list"));
  assert.doesNotThrow(() => assertTargetProfile("PADataset", "file-read"));
  assert.doesNotThrow(() => assertTargetProfile("PADataset", "file-hash"));
  assert.doesNotThrow(() => assertTargetProfile("PADataset", "research-bounded"));
  assert.throws(() => assertTargetProfile("PADataset", "validation-bounded"), /TARGET_PROFILE_DENIED/);
  assert.throws(() => assertTargetProfile("workspace-control", "research-bounded"), /TARGET_PROFILE_DENIED/);

  const listing = resolveProfile("file-list", ["results", "-maxdepth", "4", "-type", "f", "-name", "*.csv", "-print"]);
  assert.equal(listing.executable, "/usr/bin/find");
  const read = resolveProfile("file-read", ["-c", "4096", "--", "results/example.csv"]);
  assert.equal(read.executable, "/usr/bin/head");
  const hash = resolveProfile("file-hash", ["results/example.csv"]);
  assert.equal(hash.executable, "/usr/bin/sha256sum");
  const research = resolveProfile("research-bounded", ["experiments/pa_eval_osr_one.py", "--help"]);
  assert.equal(research.executable, "/usr/bin/python3");
  assert.deepEqual(research.argv.slice(0, 2), ["-B", "experiments/pa_eval_osr_one.py"]);
  const contractTest = resolveProfile("research-bounded", ["tests/test_multisurrogate_dqnguard.py"]);
  assert.deepEqual(contractTest.argv, ["-B", "tests/test_multisurrogate_dqnguard.py"]);
  assert.equal(contractTest.env.PYTHONPATH, "/workspace");
  assert.equal(
    contractTest.env.LD_LIBRARY_PATH,
    "/usr/lib/x86_64-linux-gnu/blas:/usr/lib/x86_64-linux-gnu/lapack:/usr/lib/x86_64-linux-gnu:/lib/x86_64-linux-gnu",
  );
  assert.throws(
    () => resolveProfile("research-bounded", ["tests/test_other_research.py"]),
    /PROFILE_ARGV_DENIED/,
  );

  assert.throws(() => resolveProfile("file-read", ["-c", "999999", "--", "x"]), /PROFILE_ARGV_DENIED/);
  assert.throws(() => resolveProfile("file-read", ["-c", "10", "--", "../secret"]), /PATH_ESCAPE/);
  assert.throws(() => resolveProfile("research-bounded", ["papers/not-approved.py"]), /PROFILE_ARGV_DENIED/);
});

test("task authority is read from the trusted authority root and target-bound", () => {
  const root = mkdtempSync(path.join(os.tmpdir(), "workspace-shell-task-"));
  mkdirSync(path.join(root, "tasks", "active"), { recursive: true });
  const taskPath = path.join(root, "tasks", "active", "task-abc.json");
  writeFileSync(
    taskPath,
    JSON.stringify({
      schema_version: 2,
      task_id: "task-abc",
      status: "IN_PROGRESS",
      repositories: [{
        name: "workspace-control",
        intent: "mutate",
        remote: { checkpoint_sha: "a".repeat(40) },
      }],
    }),
    { mode: 0o644 },
  );
  chmodSync(taskPath, 0o644);
  const result = authorizeTaskExecution({
    authorityRoot: root,
    taskId: "task-abc",
    target: "workspace-control",
    expectedSha: "a".repeat(40),
    authorityOwnerUid: typeof process.getuid === "function" ? process.getuid() : null,
  });
  assert.equal(result.repository.name, "workspace-control");
  assert.equal(result.taskCheckpointSha, "a".repeat(40));

  const candidate = authorizeCandidateEvidence({
    authorityRoot: root,
    taskId: "task-abc",
    target: "workspace-control",
    candidateSha: "b".repeat(40),
    authorityOwnerUid: typeof process.getuid === "function" ? process.getuid() : null,
  });
  assert.equal(candidate.taskCheckpointSha, "a".repeat(40));
  assert.equal(candidate.candidateSha, "b".repeat(40));

  assert.throws(
    () =>
      authorizeTaskExecution({
        authorityRoot: root,
        taskId: "task-abc",
        target: "workspace-control",
        expectedSha: "b".repeat(40),
        authorityOwnerUid: typeof process.getuid === "function" ? process.getuid() : null,
      }),
    new RegExp(`TASK_SHA_MISMATCH.*authorized_checkpoint_sha=${"a".repeat(40)}`),
  );

  chmodSync(taskPath, 0o664);
  assert.throws(
    () =>
      authorizeTaskExecution({
        authorityRoot: root,
        taskId: "task-abc",
        target: "workspace-control",
        expectedSha: "a".repeat(40),
        authorityOwnerUid: typeof process.getuid === "function" ? process.getuid() : null,
      }),
    /AUTHORITY_MODE_INVALID/,
  );
  chmodSync(taskPath, 0o644);
  assert.throws(
    () =>
      authorizeTaskExecution({
        authorityRoot: root,
        taskId: "task-abc",
        target: "research-engine",
        expectedSha: "a".repeat(40),
        authorityOwnerUid: typeof process.getuid === "function" ? process.getuid() : null,
      }),
    /TARGET_NOT_AUTHORIZED/,
  );
});

test("registry-aware task authorization admits research-engine without widening defaults", () => {
  const root = mkdtempSync(path.join(os.tmpdir(), "workspace-shell-registry-target-"));
  mkdirSync(path.join(root, "tasks", "active"), { recursive: true });
  const taskPath = path.join(root, "tasks", "active", "task-registry.json");
  writeFileSync(
    taskPath,
    JSON.stringify({
      schema_version: 2,
      task_id: "task-registry",
      status: "IN_PROGRESS",
      repositories: [{
        name: "research-engine",
        intent: "read",
        remote: { checkpoint_sha: "c".repeat(40) },
      }],
    }),
    { mode: 0o644 },
  );
  const trustedTargets = ["workspace-control", "PADataset", "research-engine"];
  const accepted = authorizeTaskExecution({
    authorityRoot: root,
    taskId: "task-registry",
    target: "research-engine",
    expectedSha: "c".repeat(40),
    trustedTargets,
    authorityOwnerUid: typeof process.getuid === "function" ? process.getuid() : null,
  });
  assert.equal(accepted.repository.name, "research-engine");
  assert.throws(
    () => authorizeTaskExecution({
      authorityRoot: root,
      taskId: "task-registry",
      target: "research-engine",
      expectedSha: "d".repeat(40),
      trustedTargets,
      authorityOwnerUid: typeof process.getuid === "function" ? process.getuid() : null,
    }),
    new RegExp(`TASK_SHA_MISMATCH.*authorized_checkpoint_sha=${"c".repeat(40)}`),
  );
  assert.throws(
    () => authorizeTaskExecution({
      authorityRoot: root,
      taskId: "task-registry",
      target: "workspace-control",
      expectedSha: "c".repeat(40),
      trustedTargets,
      authorityOwnerUid: typeof process.getuid === "function" ? process.getuid() : null,
    }),
    /TASK_TARGET_DENIED/,
  );
  assert.doesNotThrow(() => assertTargetProfile(
    "research-engine",
    "file-read",
    ["git-read", "pytest-bounded", "candidate-pytest", "file-list", "file-read", "file-hash"],
  ));
  assert.throws(
    () => assertTargetProfile(
      "research-engine",
      "research-bounded",
      ["git-read", "pytest-bounded", "candidate-pytest", "file-list", "file-read", "file-hash"],
    ),
    /TARGET_PROFILE_DENIED/,
  );
  assert.throws(
    () => authorizeTaskExecution({
      authorityRoot: root,
      taskId: "task-registry",
      target: "research-engine",
      expectedSha: "c".repeat(40),
      authorityOwnerUid: typeof process.getuid === "function" ? process.getuid() : null,
    }),
    /TARGET_NOT_AUTHORIZED/,
  );
});

test("receipt reader refuses symlink traversal", () => {
  const root = mkdtempSync(path.join(os.tmpdir(), "workspace-shell-receipt-"));
  const outside = path.join(root, "..", path.basename(root) + "-outside.json");
  writeFileSync(outside, JSON.stringify({ task_id: "task-abc" }));
  symlinkSync(outside, path.join(root, "receipt-12345678.json"));
  assert.throws(
    () => readReceiptNoFollow(root, "receipt-12345678"),
    /ELOOP|symbolic link|too many levels/i,
  );
});


test("receipt reader verifies owner group and immutable mode", () => {
  const root = mkdtempSync(path.join(os.tmpdir(), "workspace-shell-receipt-mode-"));
  const receiptId = "receipt-abcdefgh";
  const file = path.join(root, receiptId + ".json");
  writeFileSync(file, JSON.stringify({ receipt_id: receiptId, task_id: "task-abc" }));
  chmodSync(file, 0o640);
  const receipt = readReceiptNoFollow(root, receiptId, {
    expectedUid: typeof process.getuid === "function" ? process.getuid() : null,
    expectedGid: typeof process.getgid === "function" ? process.getgid() : null,
  });
  assert.equal(receipt.task_id, "task-abc");

  chmodSync(file, 0o660);
  assert.throws(
    () => readReceiptNoFollow(root, receiptId, {
      expectedUid: typeof process.getuid === "function" ? process.getuid() : null,
      expectedGid: typeof process.getgid === "function" ? process.getgid() : null,
    }),
    /RECEIPT_MODE_INVALID/,
  );
});
