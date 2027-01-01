#!/usr/bin/env python3
import argparse, copy, difflib, hashlib, json, subprocess, sys, urllib.request
from pathlib import Path
from local_wc import resolve_root, validate_capsule
from lwc_events import append_event, load_events

ENDPOINT = "http://localhost:8081/v1"

def harvest_git(repo: dict) -> str:
    if not repo or not repo.get("path") or not Path(repo["path"]).is_dir():
        return "(no local git repo)"
    p = str(repo["path"])
    out = []
    for cmd in (["rev-parse", "--short", "HEAD"], ["status", "--short"], ["log", "-n", "3", "--oneline"]):
        r = subprocess.run(["git", "-C", p, *cmd], capture_output=True, text=True)
        out.append(f"$ git {' '.join(cmd)}\n{r.stdout.strip() or '(empty)'}")
    return "\n".join(out)

def call_qwen(layer1: dict, git_info: str, notes: str) -> dict:
    with urllib.request.urlopen(f"{ENDPOINT}/models", timeout=10) as r:
        mdata = json.loads(r.read().decode("utf-8"))
    model_id = (mdata.get("data") or mdata.get("models") or [{}])[0].get("id") or mdata["models"][0]["model"]
    prompt = (
        "Update ONLY layer1_state JSON for this task capsule using the live git state and session notes. "
        "Preserve restore_point.id='restore-point:latest', valid checkpoint kinds (git|db|kv_cache|service|file), "
        "and existing fields unless updated. Return ONLY valid JSON for the layer1_state object.\n\n"
        f"CURRENT layer1_state:\n{json.dumps(layer1, indent=2)}\n\nLIVE GIT:\n{git_info}\n\nNOTES:\n{notes}"
    )
    body = json.dumps({"model": model_id, "temperature": 0.1, "response_format": {"type": "json_object"},
                       "messages": [{"role": "user", "content": prompt}]}).encode("utf-8")
    req = urllib.request.Request(f"{ENDPOINT}/chat/completions", data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        content = json.loads(r.read().decode("utf-8"))["choices"][0]["message"]["content"]
    return json.loads(content)

def main() -> int:
    ap = argparse.ArgumentParser(prog="lwc-prep")
    ap.add_argument("--file", required=True, type=Path)
    ap.add_argument("--notes", default="")
    args = ap.parse_args()
    errs, orig = validate_capsule(args.file)
    if errs:
        print("\n".join(errs), file=sys.stderr); return 1
    root = resolve_root(args.file)
    draft_l1 = call_qwen(orig["layer1_state"], harvest_git(orig["layer1_state"].get("repo") or {}), args.notes)
    cand = copy.deepcopy(orig)
    cand["layer1_state"] = draft_l1
    assert cand["layer2_intent"] == orig["layer2_intent"], "layer2_intent lock violated"
    cdir = root / "candidates"; cdir.mkdir(parents=True, exist_ok=True)
    cpath = cdir / args.file.name
    cpath.write_text(json.dumps(cand, indent=2) + "\n", encoding="utf-8")
    cerrs, _ = validate_capsule(cpath)
    gen = max((int(e.get("generation", 0)) for e in load_events(root / "state/events.jsonl") if e.get("task_id") == orig["task_id"]), default=0) + 1
    chash = hashlib.sha256(cpath.read_bytes()).hexdigest()[:16]
    append_event(root, orig["task_id"], "EffectReceipt", gen, {
        "action_id": "lwc-prep", "idempotency_key": f"prep-{orig['task_id']}-{chash}",
        "target_ref": str(cpath), "effect_hash": f"sha256:{chash}", "executor_id": "qwen4-8081"
    })
    append_event(root, orig["task_id"], "ValidationResult", gen, {
        "validator_id": "validate_capsule", "passed": not cerrs, "evidence_ref": str(cpath)
    })
    diff = difflib.unified_diff(json.dumps(orig, indent=2).splitlines(), json.dumps(cand, indent=2).splitlines(),
                                fromfile=args.file.name, tofile=f"candidates/{args.file.name}", lineterm="")
    print("\n".join(diff) or "(no diff)")
    print(f"\nCANDIDATE={cpath} VALID={not cerrs}" + ("" if not cerrs else f" ERRORS={cerrs}"))
    return 0 if not cerrs else 1

if __name__ == "__main__":
    raise SystemExit(main())
