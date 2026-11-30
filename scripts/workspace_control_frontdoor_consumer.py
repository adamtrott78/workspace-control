#!/usr/bin/env python3
"""Deterministic, fail-closed Workspace Control front-door candidate consumer."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import tempfile
import uuid
from pathlib import Path

TASK_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
AUTH_ID_RE = re.compile(r"^[A-Za-z0-9._:-]{8,160}$")
POLICY_PATH = Path(__file__).resolve().parents[1] / "policies" / "frontdoor_mcp_consumer.v1.json"


class ConsumerError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _load_json_bytes(path: Path) -> tuple[bytes, dict]:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ConsumerError("READ_FAILED", f"cannot read {path}: {exc}") from exc
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ConsumerError("JSON_INVALID", f"invalid JSON in {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ConsumerError("JSON_OBJECT_REQUIRED", f"{path} must contain a JSON object")
    return raw, value


def _require_text(value, code: str, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ConsumerError(code, f"{label} must be a nonempty string")
    return value.strip()


def _parse_utc(value: str, code: str) -> dt.datetime:
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ConsumerError(code, f"invalid timestamp: {value}") from exc
    if parsed.tzinfo is None:
        raise ConsumerError(code, "timestamp must be timezone-aware")
    return parsed.astimezone(dt.timezone.utc)


def validate_candidate(candidate: dict) -> dict:
    if candidate.get("schema_version") != 1:
        raise ConsumerError("CANDIDATE_SCHEMA_INVALID", "schema_version must be 1")
    kind = candidate.get("kind")
    if kind not in {
        "FRONTDOOR_MCP_TASK_INTAKE_CANDIDATE",
        "FRONTDOOR_MCP_TASK_CONTROL_CANDIDATE",
    }:
        raise ConsumerError("CANDIDATE_KIND_INVALID", "unsupported candidate kind")

    provenance = candidate.get("provenance")
    if not isinstance(provenance, dict):
        raise ConsumerError("PROVENANCE_INVALID", "provenance object is required")
    if provenance.get("provider") != "chatgpt":
        raise ConsumerError("PROVENANCE_PROVIDER_INVALID", "provider must be chatgpt")
    _require_text(provenance.get("session_id"), "PROVENANCE_SESSION_INVALID", "session_id")
    event_id = _require_text(provenance.get("event_id"), "EVENT_ID_INVALID", "event_id")
    try:
        uuid.UUID(event_id)
    except ValueError as exc:
        raise ConsumerError("EVENT_ID_INVALID", "event_id must be a UUID") from exc

    body = candidate.get("candidate")
    if not isinstance(body, dict):
        raise ConsumerError("CANDIDATE_BODY_INVALID", "candidate body is required")
    if body.get("authorization_state") != "UNDECIDED":
        raise ConsumerError("CANDIDATE_AUTHORITY_INVALID", "candidate must remain UNDECIDED")
    if body.get("requested_by") != "human":
        raise ConsumerError("CANDIDATE_REQUESTER_INVALID", "requested_by must be human")

    result = {"kind": kind, "event_id": event_id}
    if kind == "FRONTDOOR_MCP_TASK_INTAKE_CANDIDATE":
        if body.get("intake_id") != f"frontdoor-mcp:{event_id}":
            raise ConsumerError("INTAKE_ID_INVALID", "intake_id/event_id mismatch")
        _require_text(body.get("objective"), "OBJECTIVE_INVALID", "objective")
        result.update({"lane": "intake", "intent": "SUBMIT_TASK", "target_task_id": None})
    else:
        if body.get("control_id") != f"frontdoor-mcp-control:{event_id}":
            raise ConsumerError("CONTROL_ID_INVALID", "control_id/event_id mismatch")
        intent = body.get("intent")
        if intent not in {"PROVIDE_DECISION", "CANCEL_REQUEST"}:
            raise ConsumerError("CONTROL_INTENT_INVALID", "unsupported control intent")
        task_id = _require_text(body.get("target_task_id"), "TASK_ID_INVALID", "target_task_id")
        if not TASK_RE.fullmatch(task_id):
            raise ConsumerError("TASK_ID_INVALID", "target_task_id is invalid")
        _require_text(body.get("text"), "CONTROL_TEXT_INVALID", "control text")
        result.update({"lane": "control", "intent": intent, "target_task_id": task_id})
    return result


def _expected_mirror(workspace_root: Path, meta: dict) -> Path:
    prefix = "frontdoor-mcp-intake" if meta["lane"] == "intake" else "frontdoor-mcp-control"
    return workspace_root / "tasks" / "intake" / f"{prefix}--{meta['event_id']}.json"


def verify_candidate_storage(candidate_raw: bytes, meta: dict, workspace_root: Path, outbox_root: Path) -> dict:
    canonical = outbox_root / meta["lane"] / f"{meta['event_id']}.json"
    mirror = _expected_mirror(workspace_root, meta)
    for label, path in (("canonical", canonical), ("mirror", mirror)):
        try:
            stored = path.read_bytes()
        except OSError as exc:
            raise ConsumerError(f"{label.upper()}_MISSING", f"{label} candidate missing: {path}") from exc
        if stored != candidate_raw:
            raise ConsumerError(f"{label.upper()}_MISMATCH", f"{label} bytes differ from supplied candidate")
    return {"canonical": str(canonical), "mirror": str(mirror)}


def load_policy(path: Path = POLICY_PATH) -> tuple[bytes, dict]:
    raw, policy = _load_json_bytes(path)
    if policy.get("schema_version") != 1 or policy.get("policy_id") != "FRONTDOOR_MCP_CONSUMER_V1":
        raise ConsumerError("POLICY_INVALID", "unsupported consumer policy")
    if policy.get("default_disposition") != "HOLD" or policy.get("promotion_mode") != "PLAN_ONLY":
        raise ConsumerError("POLICY_UNSAFE", "v1 policy must default HOLD and PLAN_ONLY")
    if policy.get("authority_required") is not True or policy.get("max_uses") != 1:
        raise ConsumerError("POLICY_UNSAFE", "v1 policy must require one-shot authority")
    return raw, policy


def _task_bytes(workspace_root: Path, task_id: str) -> tuple[Path, bytes, dict]:
    path = workspace_root / "tasks" / "active" / f"{task_id}.json"
    raw, task = _load_json_bytes(path)
    if task.get("task_id") != task_id:
        raise ConsumerError("TASK_IDENTITY_MISMATCH", "target task identity mismatch")
    return path, raw, task


def inspect(candidate_path: Path, workspace_root: Path, outbox_root: Path, policy_path: Path) -> dict:
    candidate_raw, candidate = _load_json_bytes(candidate_path)
    meta = validate_candidate(candidate)
    storage = verify_candidate_storage(candidate_raw, meta, workspace_root, outbox_root)
    policy_raw, policy = load_policy(policy_path)
    task = None
    task_sha = None
    if meta["target_task_id"]:
        task_path, task_raw, task_value = _task_bytes(workspace_root, meta["target_task_id"])
        task = {"path": str(task_path), "status": task_value.get("status")}
        task_sha = _sha256(task_raw)

    reasons = ["AUTHORITY_REQUIRED"]
    if meta["intent"] != "PROVIDE_DECISION":
        reasons.append("INTENT_NOT_PROMOTABLE_IN_V1")
    return {
        "ok": True,
        "disposition": "HOLD",
        "reasons": reasons,
        "candidate": {
            **meta,
            "sha256": _sha256(candidate_raw),
            **storage,
        },
        "policy": {"id": policy["policy_id"], "sha256": _sha256(policy_raw)},
        "target_task": task,
        "expected_task_sha256": task_sha,
        "authoritative_effect_applied": False,
    }


def validate_authority(authority: dict, authority_raw: bytes, *, policy_raw: bytes, policy: dict,
                       candidate_raw: bytes, meta: dict, task_raw: bytes, now: dt.datetime) -> dict:
    required = {
        "schema_version", "kind", "authority_id", "authorization_state", "issued_by",
        "issued_at", "expires_at", "policy_sha256", "candidate_sha256",
        "candidate_event_id", "target_task_id", "expected_task_sha256", "effect",
        "nonce", "idempotency_key", "max_uses",
    }
    if set(authority) != required:
        raise ConsumerError("AUTHORITY_FIELDS_INVALID", "authority fields do not match v1 contract")
    if authority["schema_version"] != 1 or authority["kind"] != "FRONTDOOR_MCP_CONSUMER_AUTHORITY":
        raise ConsumerError("AUTHORITY_KIND_INVALID", "unsupported authority artifact")
    if authority["authorization_state"] != "ALLOW" or authority["issued_by"] != "operator":
        raise ConsumerError("AUTHORITY_STATE_INVALID", "authority must be operator-issued ALLOW")
    if not AUTH_ID_RE.fullmatch(str(authority["authority_id"])):
        raise ConsumerError("AUTHORITY_ID_INVALID", "authority_id is invalid")
    if authority["max_uses"] != 1:
        raise ConsumerError("AUTHORITY_USE_LIMIT_INVALID", "max_uses must equal 1")
    for key in ("policy_sha256", "candidate_sha256", "expected_task_sha256"):
        if not isinstance(authority[key], str) or not SHA_RE.fullmatch(authority[key]):
            raise ConsumerError("AUTHORITY_DIGEST_INVALID", f"{key} is invalid")
    if authority["policy_sha256"] != _sha256(policy_raw):
        raise ConsumerError("POLICY_DIGEST_MISMATCH", "authority policy digest mismatch")
    if authority["candidate_sha256"] != _sha256(candidate_raw):
        raise ConsumerError("CANDIDATE_DIGEST_MISMATCH", "authority candidate digest mismatch")
    if authority["candidate_event_id"] != meta["event_id"]:
        raise ConsumerError("CANDIDATE_EVENT_MISMATCH", "authority event mismatch")
    if meta["intent"] != "PROVIDE_DECISION":
        raise ConsumerError("INTENT_NOT_PROMOTABLE", "v1 only promotes PROVIDE_DECISION")
    if authority["target_task_id"] != meta["target_task_id"]:
        raise ConsumerError("AUTHORITY_TASK_MISMATCH", "authority target task mismatch")
    if authority["expected_task_sha256"] != _sha256(task_raw):
        raise ConsumerError("STALE_TASK_CHECKPOINT", "target task bytes changed")
    if authority["effect"] != "APPEND_DECISION_CHECKPOINT":
        raise ConsumerError("AUTHORITY_EFFECT_INVALID", "unsupported authority effect")
    supported = policy.get("supported_authorized_effects")
    if not any(
        isinstance(item, dict)
        and item.get("candidate_kind") == meta["kind"]
        and item.get("candidate_intent") == meta["intent"]
        and item.get("effect") == authority["effect"]
        for item in (supported if isinstance(supported, list) else [])
    ):
        raise ConsumerError("POLICY_EFFECT_DENIED", "effect is not allowed by policy")
    issued = _parse_utc(str(authority["issued_at"]), "AUTHORITY_ISSUED_AT_INVALID")
    expires = _parse_utc(str(authority["expires_at"]), "AUTHORITY_EXPIRES_AT_INVALID")
    if not (issued <= now < expires):
        raise ConsumerError("AUTHORITY_TIME_INVALID", "authority is not currently valid")
    max_lifetime = int(policy.get("max_authority_lifetime_seconds", 0))
    if max_lifetime <= 0 or (expires - issued).total_seconds() > max_lifetime:
        raise ConsumerError("AUTHORITY_LIFETIME_INVALID", "authority lifetime exceeds policy")
    _require_text(authority["nonce"], "AUTHORITY_NONCE_INVALID", "nonce")
    _require_text(authority["idempotency_key"], "AUTHORITY_IDEMPOTENCY_INVALID", "idempotency_key")
    return authority


def _atomic_create_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        if path.exists():
            raise ConsumerError("AUTHORITY_REPLAY", f"authority receipt already exists: {path}")
        os.link(tmp, path)
        dir_fd = os.open(path.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass


def authorize(candidate_path: Path, authority_path: Path, workspace_root: Path,
              outbox_root: Path, receipt_root: Path, policy_path: Path,
              now: dt.datetime | None = None) -> dict:
    now = now or dt.datetime.now(dt.timezone.utc)
    candidate_raw, candidate = _load_json_bytes(candidate_path)
    meta = validate_candidate(candidate)
    storage = verify_candidate_storage(candidate_raw, meta, workspace_root, outbox_root)
    policy_raw, policy = load_policy(policy_path)
    if not meta["target_task_id"]:
        raise ConsumerError("TARGET_TASK_REQUIRED", "authorized promotion requires a target task")
    task_path, task_raw, task = _task_bytes(workspace_root, meta["target_task_id"])
    authority_raw, authority = _load_json_bytes(authority_path)
    validate_authority(
        authority, authority_raw,
        policy_raw=policy_raw, policy=policy,
        candidate_raw=candidate_raw, meta=meta, task_raw=task_raw, now=now,
    )

    receipt_path = receipt_root / f"{authority['authority_id']}.json"
    if receipt_path.exists():
        raise ConsumerError("AUTHORITY_REPLAY", "authority has already been consumed")

    body = candidate["candidate"]
    checkpoint_id = f"frontdoor-decision:{meta['event_id']}"
    plan = {
        "plan_version": 1,
        "effect": "APPEND_DECISION_CHECKPOINT",
        "target_task_id": meta["target_task_id"],
        "expected_task_sha256": _sha256(task_raw),
        "checkpoint": {
            "id": checkpoint_id,
            "kind": "frontdoor_human_decision",
            "identity": f"frontdoor-mcp-control:{meta['event_id']}",
            "required_for_resume": True,
            "evidence": [
                f"Authorized front-door PROVIDE_DECISION event {meta['event_id']}.",
                f"Decision text SHA256: {_sha256(body['text'].encode())}.",
                f"Authority ID: {authority['authority_id']}.",
            ],
        },
        "decision_text": body["text"],
        "authoritative_effect_applied": False,
    }
    receipt = {
        "schema_version": 1,
        "kind": "FRONTDOOR_MCP_CONSUMER_AUTHORITY_USE",
        "authority_id": authority["authority_id"],
        "idempotency_key": authority["idempotency_key"],
        "candidate_event_id": meta["event_id"],
        "candidate_sha256": _sha256(candidate_raw),
        "target_task_id": meta["target_task_id"],
        "expected_task_sha256": _sha256(task_raw),
        "policy_sha256": _sha256(policy_raw),
        "effect": authority["effect"],
        "consumed_at": now.isoformat().replace("+00:00", "Z"),
        "promotion_mode": "PLAN_ONLY",
        "promotion_plan_sha256": _sha256((json.dumps(plan, sort_keys=True, separators=(",", ":"))).encode()),
        "authoritative_effect_applied": False,
    }
    _atomic_create_json(receipt_path, receipt)
    return {
        "ok": True,
        "disposition": "ALLOW_PLAN",
        "candidate": {**meta, "sha256": _sha256(candidate_raw), **storage},
        "policy": {"id": policy["policy_id"], "sha256": _sha256(policy_raw)},
        "authority": {"authority_id": authority["authority_id"], "consumed": True},
        "target_task": {"path": str(task_path), "status": task.get("status")},
        "receipt": str(receipt_path),
        "promotion_plan": plan,
        "authoritative_effect_applied": False,
    }


def _emit(value: dict) -> None:
    print(json.dumps(value, indent=2, sort_keys=True))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--policy", type=Path, default=POLICY_PATH)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("inspect", "authorize"):
        p = sub.add_parser(name)
        p.add_argument("--candidate", type=Path, required=True)
        p.add_argument("--workspace-root", type=Path, required=True)
        p.add_argument("--outbox-root", type=Path, required=True)
        if name == "authorize":
            p.add_argument("--authority", type=Path, required=True)
            p.add_argument("--receipt-root", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "inspect":
            result = inspect(args.candidate, args.workspace_root, args.outbox_root, args.policy)
        else:
            result = authorize(
                args.candidate, args.authority, args.workspace_root,
                args.outbox_root, args.receipt_root, args.policy,
            )
        _emit(result)
        return 0
    except ConsumerError as exc:
        _emit({"ok": False, "error": {"code": exc.code, "message": str(exc)}})
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
