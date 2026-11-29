import assert from "node:assert/strict";
import { existsSync, mkdtempSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import {
  FrontDoorPolicyError,
  buildControlEnvelope,
  buildIntakeEnvelope,
  persistEnvelope,
  persistWorkspaceControlCandidate,
  readTaskStatus,
} from "../src/core.js";

const META = {
  "openai/session": "session-test-123",
  "openai/subject": "subject-test-456",
};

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
