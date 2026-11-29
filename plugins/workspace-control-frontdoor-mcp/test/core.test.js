import assert from "node:assert/strict";
import { mkdtempSync, mkdirSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import {
  FrontDoorPolicyError,
  buildControlEnvelope,
  buildIntakeEnvelope,
  persistEnvelope,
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
  assert.equal(
    envelope.provenance.event_id,
    "11111111-1111-4111-8111-111111111111",
  );
  assert.equal(envelope.candidate.authorization_state, "UNDECIDED");
  assert.equal(envelope.candidate.requested_by, "human");
  assert.match(envelope.candidate.source_ref, /^chatgpt-mcp:\/\/session\//);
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
  assert.equal(envelope.candidate.intent, "PROVIDE_DECISION");
  assert.equal(envelope.candidate.authorization_state, "UNDECIDED");
});

test("persistence is create-only and rejects duplicate event ids", () => {
  const stateRoot = mkdtempSync(join(tmpdir(), "wc-frontdoor-state-"));
  const envelope = buildIntakeEnvelope({
    objective: "persist smoke",
    meta: META,
    eventId: "33333333-3333-4333-8333-333333333333",
  });
  const path = persistEnvelope(stateRoot, "intake", envelope);
  assert.match(path, /33333333-3333-4333-8333-333333333333\.json$/);
  assert.throws(
    () => persistEnvelope(stateRoot, "intake", envelope),
    (error) =>
      error instanceof FrontDoorPolicyError &&
      error.code === "EVENT_ALREADY_PERSISTED",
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
  assert.equal(status.current_stage, "test");
  assert.equal(status.remaining_work_count, 2);
  assert.equal(status.latest_checkpoint_id, "cp-2");
});
