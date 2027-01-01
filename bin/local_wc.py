#!/usr/bin/env python3
import argparse, hashlib, json, subprocess, sys
from pathlib import Path
from lwc_events import append_event

SCHEMA_VERSION = "task_capsule.v3"
VALID_STATUS = {"PRESENT", "HORIZON", "BLOCKED", "COMPLETE"}
VALID_CKPT_KINDS = {"git", "db", "kv_cache", "service", "file"}
DERIVED_PREFIX = "<!-- DERIVED-FROM:"

def canonical_sha256(data: dict) -> str:
    raw = json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]

def resolve_root(capsule_path: Path) -> Path:
    p = capsule_path.resolve()
    return p.parent.parent if p.parent.name in ("capsules", "candidates") else p.parent

def validate_capsule(capsule_path: Path) -> tuple[list[str], dict | None]:
    errors = []
    if not capsule_path.is_file():
        return [f"file not found: {capsule_path}"], None
    try:
        data = json.loads(capsule_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"invalid JSON: {exc}"], None
    if data.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION!r}")
    tid = data.get("task_id")
    if not isinstance(tid, str) or not tid or tid != capsule_path.stem:
        errors.append(f"task_id {tid!r} must match filename stem {capsule_path.stem!r}")
    root = resolve_root(capsule_path)
    l0 = data.get("layer0_invariants")
    if not isinstance(l0, list) or not l0:
        errors.append("layer0_invariants must be a non-empty list")
    else:
        for item in l0:
            p = Path(item) if Path(item).is_absolute() else root / item
            if not p.is_file():
                errors.append(f"missing layer0 invariant: {p}")
    l1 = data.get("layer1_state")
    if not isinstance(l1, dict):
        errors.append("layer1_state must be an object")
    else:
        if l1.get("status") not in VALID_STATUS:
            errors.append(f"invalid status: {l1.get('status')!r}")
        rp = l1.get("restore_point")
        if not isinstance(rp, dict) or rp.get("id") != "restore-point:latest":
            errors.append("restore_point.id must be 'restore-point:latest'")
        else:
            ckpts = rp.get("checkpoints")
            if not isinstance(ckpts, list) or not ckpts:
                errors.append("restore_point.checkpoints must be a non-empty list")
            else:
                for i, c in enumerate(ckpts):
                    if not isinstance(c, dict) or c.get("kind") not in VALID_CKPT_KINDS:
                        errors.append(f"checkpoint[{i}] invalid kind")
                    if not c.get("ref") or not c.get("state"):
                        errors.append(f"checkpoint[{i}] requires non-empty ref and state")
        if not isinstance(l1.get("next_safe_action"), str) or not l1["next_safe_action"].strip():
            errors.append("layer1_state.next_safe_action must be non-empty")
    l2 = data.get("layer2_intent")
    if not isinstance(l2, dict) or not str(l2.get("primary_objective", "")).strip():
        errors.append("layer2_intent.primary_objective must be non-empty")
    return errors, data

def render_capsule(capsule_path: Path, data: dict, mode: str = "full", target: str = "human") -> str:
    h = canonical_sha256(data)
    l1, l2 = data["layer1_state"], data["layer2_intent"]
    rp = l1["restore_point"]
    lines = [
        f"{DERIVED_PREFIX} {capsule_path.name} | SHA256: {h} | MODE: {mode} | TARGET: {target} -->",
        f"# Task Capsule: {data['task_id']}",
        f"- **Status:** {l1['status']} | **Depends On:** {l1.get('depends_on') or 'None'} | **Blocks:** {l1.get('blocks') or 'None'}",
    ]
    repo = l1.get("repo") or {}
    if repo:
        lines.append(f"- **Repo:** `{repo.get('path', '')}` (branch `{repo.get('branch', '')}`, allow_dirty={repo.get('allow_dirty', False)})")
    caps = l1.get("required_capabilities") or []
    if caps:
        lines.append(f"- **Required Capabilities:** {', '.join(f'`{c}`' for c in caps)}")
    lines.append(f"- **Layer 0 Invariants:** {', '.join(f'`{p}`' for p in data['layer0_invariants'])}")
    lines.append("\n## Restore Point (`restore-point:latest`)")
    if rp.get("evidence"):
        lines.append(f"- **Boundary:** {rp['evidence']} (updated `{rp.get('updated_at', 'unknown')}`)")
    for c in rp["checkpoints"]:
        lines.append(f"- `[{c['kind']}]` `{c['ref']}` -> `{c['state']}`")
    if mode in ("full", "delta"):
        lines.append("\n## Verified State & Blockers")
        for item in l1.get("verified_state") or ["(none recorded)"]:
            lines.append(f"- {item}")
        blockers = l1.get("known_blockers") or []
        lines.append(f"- **Known Blockers:** {'; '.join(blockers) if blockers else 'None'}")
    lines.append(f"\n## Next Safe Action\n{l1['next_safe_action']}")
    if mode == "full":
        lines.append(f"\n## Layer 2: Verbatim User Intent\n**Primary Objective:** {l2['primary_objective']}")
        if l2.get("design_requirements"):
            lines.append("\n### Design Requirements")
            lines.extend(f"- {r}" for r in l2["design_requirements"])
        if l2.get("out_of_scope"):
            lines.append("\n### Out-of-Scope / Deferred")
            lines.extend(f"- {o}" for o in l2["out_of_scope"])
    if target == "human":
        lines.extend([
            "\n## Reinit Verification Check (Mandatory Before Acting)",
            "Reply with these 5 bullets and wait for go-ahead:",
            "- **(a) Primary Objective**",
            "- **(b) Current Verified State**",
            "- **(c) Active Blocker / Next Action**",
            "- **(d) Out-of-Scope / Deferred Items**",
            "- **(e) First Read-Only Verification Command**",
        ])
    return "\n".join(lines) + "\n"

def write_rendered(out_path: Path, content: str) -> None:
    if out_path.exists():
        first = out_path.read_text(encoding="utf-8").splitlines()[:1]
        if not first or not first[0].startswith(DERIVED_PREFIX):
            raise RuntimeError(f"refusing to overwrite non-derived file: {out_path}")
    out_path.write_text(content, encoding="utf-8")

def check_git_repo(repo: dict) -> list[str]:
    if not repo or not repo.get("path"):
        return []
    p = Path(repo["path"])
    if not p.is_dir():
        return [f"repo path missing: {p}"]
    res = subprocess.run(["git", "-C", str(p), "status", "--porcelain"], capture_output=True, text=True)
    if res.returncode != 0:
        return [f"git status failed for {p}: {res.stderr.strip()}"]
    if not repo.get("allow_dirty", False) and res.stdout.strip():
        return [f"repo has uncommitted changes (allow_dirty=False): {p}"]
    return []

def run_handoff_check(capsule_path: Path, receiver: str | None, rchecks: list[str]) -> tuple[bool, dict]:
    errors, data = validate_capsule(capsule_path)
    if data:
        md = capsule_path.with_suffix(".md")
        expected = f"SHA256: {canonical_sha256(data)}"
        if not md.is_file():
            errors.append(f"missing companion markdown: {md.name}")
        elif expected not in (md.read_text(encoding="utf-8").splitlines()[:1] or [""])[0]:
            errors.append(f"stale companion markdown (run render): {md.name}")
        errors.extend(check_git_repo(data["layer1_state"].get("repo") or {}))
    parsed = {}
    for item in rchecks:
        if "=" not in item or item.split("=", 1)[1] not in ("ready", "missing"):
            errors.append(f"invalid --receiver-check {item!r} (use k=ready|missing)")
        else:
            k, v = item.split("=", 1)
            parsed[k] = v
    req = (data or {}).get("layer1_state", {}).get("required_capabilities") or []
    if not rchecks:
        er_state, missing = "NOT_ASSESSED", []
    else:
        missing = [c for c in req if parsed.get(c) != "ready"]
        er_state = "EXECUTION_READY" if not missing else "NOT_EXECUTION_READY"
    safe = len(errors) == 0
    return safe, {
        "handoff_safe": safe, "errors": errors,
        "execution_readiness": {"receiver": receiver, "result": er_state, "missing": missing},
    }

def main() -> int:
    ap = argparse.ArgumentParser(prog="local_wc.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("validate", "render", "handoff-check"):
        p = sub.add_parser(name)
        p.add_argument("--file", required=True, type=Path)
        if name != "render":
            p.add_argument("--json", action="store_true")
        if name == "render":
            p.add_argument("--mode", choices=("full", "delta", "ref"), default="full")
            p.add_argument("--target", choices=("human", "llm"), default="human")
            p.add_argument("--output", type=Path)
        if name == "handoff-check":
            p.add_argument("--receiver")
            p.add_argument("--receiver-check", action="append", default=[])
    rec = sub.add_parser("record")
    rec.add_argument("--file", required=True, type=Path)
    rec.add_argument("--kind", required=True, choices=("EffectReceipt", "ValidationResult", "DecisionRecord"))
    rec.add_argument("--generation", required=True, type=int)
    rec.add_argument("--field", action="append", default=[])
    rec.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.cmd == "validate":
        errs, _ = validate_capsule(args.file)
        print(json.dumps({"valid": not errs, "errors": errs}, indent=2) if args.json else ("VALID" if not errs else "\n".join(errs)))
        return 0 if not errs else 1
    if args.cmd == "render":
        errs, data = validate_capsule(args.file)
        if errs:
            print("\n".join(errs), file=sys.stderr); return 1
        out = render_capsule(args.file, data, args.mode, args.target)
        if args.output:
            write_rendered(args.output, out)
        else:
            sys.stdout.write(out)
        return 0
    if args.cmd == "record":
        errs, data = validate_capsule(args.file)
        if errs:
            print("\n".join(errs), file=sys.stderr); return 1
        fields = {}
        for item in args.field:
            if "=" not in item:
                print(f"invalid --field {item!r} (use k=v)", file=sys.stderr); return 1
            k, v = item.split("=", 1)
            fields[k] = (v.lower() == "true") if k == "passed" and v.lower() in ("true", "false") else v
        ok, rep = append_event(resolve_root(args.file), data["task_id"], args.kind, args.generation, fields)
        print(json.dumps(rep, indent=2) if args.json else (rep.get("status") if ok else rep.get("error")))
        return 0 if ok else 1
    safe, rep = run_handoff_check(args.file, args.receiver, args.receiver_check)
    print(json.dumps(rep, indent=2) if args.json else (f"HANDOFF_SAFE={safe} EXECUTION_READY={rep['execution_readiness']['result']}" + ("" if safe else "\n" + "\n".join(rep["errors"]))))
    return 0 if safe else 1

if __name__ == "__main__":
    raise SystemExit(main())
