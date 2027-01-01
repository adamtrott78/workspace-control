import datetime, json
from pathlib import Path

VALID_KINDS = {"EffectReceipt", "ValidationResult", "DecisionRecord"}

def now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).astimezone().isoformat(timespec="seconds")

def load_events(log_path: Path) -> list[dict]:
    if not log_path.is_file():
        return []
    return [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines() if line.strip()]

def append_event(root: Path, task_id: str, kind: str, generation: int, fields: dict) -> tuple[bool, dict]:
    if kind not in VALID_KINDS:
        return False, {"error": f"invalid kind {kind!r}; expected {sorted(VALID_KINDS)}"}
    if generation < 1:
        return False, {"error": "generation must be >= 1"}
    state_dir = root / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    log_path = state_dir / "events.jsonl"
    existing = [e for e in load_events(log_path) if e.get("task_id") == task_id]
    max_gen = max((int(e.get("generation", 0)) for e in existing), default=0)
    if generation < max_gen:
        return False, {"error": f"stale generation {generation} < current {max_gen} for task {task_id}"}
    if kind == "EffectReceipt":
        req = ("action_id", "idempotency_key", "target_ref", "effect_hash", "executor_id")
        missing = [k for k in req if not fields.get(k)]
        if missing:
            return False, {"error": f"EffectReceipt missing fields: {missing}"}
        for e in existing:
            if e.get("kind") == "EffectReceipt" and e.get("idempotency_key") == fields["idempotency_key"]:
                if e.get("effect_hash") == fields["effect_hash"]:
                    return True, {"status": "NOOP_IDEMPOTENT", "event": e}
                return False, {"error": f"conflicting EffectReceipt for idempotency_key={fields['idempotency_key']}"}
    elif kind == "ValidationResult":
        if not fields.get("validator_id") or fields.get("passed") is None or not fields.get("evidence_ref"):
            return False, {"error": "ValidationResult requires validator_id, passed, and evidence_ref"}
    elif kind == "DecisionRecord":
        if not fields.get("decision_id") or not fields.get("question") or not fields.get("chosen"):
            return False, {"error": "DecisionRecord requires decision_id, question, and chosen"}
    event = {"task_id": task_id, "kind": kind, "generation": generation, "observed_at": now_iso(), **fields}
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, sort_keys=True) + "\n")
    return True, {"status": "RECORDED", "event": event}
