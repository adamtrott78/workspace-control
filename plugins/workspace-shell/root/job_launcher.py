#!/usr/bin/env python3
import argparse
import base64
import hashlib
import tempfile
import json
import os
import select
import shutil
import signal
import socket
import stat
import struct
import subprocess
import sys
import time
import uuid
import zipfile
from pathlib import Path, PurePosixPath

from runtime_common import (
    ShellRuntimeError,
    bounded_run,
    fail,
    read_json_protected,
    require_secure_directory,
    sha256_hex,
    write_receipt,
)


REQUEST_LIMIT = 65536
RESPONSE_LIMIT = 1024 * 1024
LATEX_TASK = "dqnguard-archival-recomposition-v1"
LATEX_CWD = "papers/dqnguard_journal_extension/manuscript"
LATEX_HERO_CWD = "papers/dqnguard_journal_extension/figures"
LATEX_HERO_BUNDLE = "dqnguard-figure-1-latest.zip"
LATEX_HERO_ENTRY = "hero_dqnguard_geometry_pipeline_v4.pdf"
LATEX_FIG02_ENTRY = "fig02_surrogate_dependence.pdf"
LATEX_FIG02_BUNDLE = "dqnguard-figure-2-latest.zip"
LATEX_FIG03_ENTRY = "fig03_geometry_adaptive_regime.pdf"
LATEX_FIG03_BUNDLE = "dqnguard-figure-3-latest.zip"
LATEX_FIG04_ENTRY = "fig04_residual_risk.pdf"
LATEX_FIG04_BUNDLE = "dqnguard-figure-4-latest.zip"
HERO_PDF_LIMIT = 128 * 1024
HERO_PREVIEW_LIMIT = 192 * 1024
HERO_PREVIEW_NAME = "preview.png"
HERO_PREVIEW_HEADER = b"\x89PNG\r\n\x1a\n"
LATEX_ARTIFACT_LIMIT = 16 * 1024 * 1024
LATEX_ARTIFACT_NAME = "dqnguard-manuscript-latest.zip"


def assert_latex_build_scope(task_id, cwd, *, hero=False):
    if task_id != LATEX_TASK or cwd != (LATEX_HERO_CWD if hero else LATEX_CWD):
        fail("LATEX_BUILD_SCOPE_DENIED", "latex-build requires the DQNGuard paper task and the fixed directory for its operation")


def peer_credentials(conn):
    raw = conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i"))
    return struct.unpack("3i", raw)


def safe_relative(value, field):
    if not isinstance(value, str) or not value or len(value) > 512 or "\x00" in value:
        fail("INVALID_PATH", f"{field} must be a bounded relative path")
    normalized = value.replace("\\", "/")
    p = Path(normalized)
    if p.is_absolute() or any(part == ".." for part in p.parts):
        fail("PATH_ESCAPE", f"{field} escapes workspace")
    return "." if normalized in (".", "./") else str(Path(normalized))


def validate_argv_shape(argv):
    if not isinstance(argv, list) or not (1 <= len(argv) <= 32):
        fail("INVALID_ARGV", "argv must contain 1..32 entries")
    total = 0
    for arg in argv:
        if not isinstance(arg, str) or len(arg) > 512 or any(ch in arg for ch in ("\x00", "\n", "\r")):
            fail("INVALID_ARGV", "argv entries must be bounded single-line strings without NUL")
        total += len(arg.encode("utf-8"))
    if total > 16384:
        fail("INVALID_ARGV", "argv exceeds v1 byte budget")


def validate_git_read(argv):
    exact = {
        ("rev-parse", "HEAD"),
        ("rev-parse", "HEAD^{tree}"),
        ("status", "--porcelain=v1", "--untracked-files=normal"),
        ("diff", "--name-status", "--no-ext-diff"),
        ("diff", "--stat", "--no-ext-diff"),
    }
    t = tuple(argv)
    if t in exact:
        return
    if len(argv) >= 4 and argv[:4] == ["diff", "--name-status", "--no-ext-diff", "--"]:
        for item in argv[4:]:
            safe_relative(item, "git path")
        return
    fail("PROFILE_ARGV_DENIED", "git-read argv is outside frozen grammar")


def validate_pytest(argv):
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg in ("-q", "-x", "--disable-warnings"):
            i += 1
            continue
        if arg.startswith("--maxfail=") and arg.split("=", 1)[1].isdigit() and 1 <= int(arg.split("=", 1)[1]) <= 99:
            i += 1
            continue
        if arg == "-k":
            i += 1
            if i >= len(argv) or not argv[i] or len(argv[i]) > 160:
                fail("PROFILE_ARGV_DENIED", "-k requires bounded expression")
            i += 1
            continue
        p = safe_relative(arg, "pytest path").replace("\\", "/")
        if not (
            p == "tests"
            or p.startswith("tests/")
            or p == "plugins/workspace-shell/test"
            or p.startswith("plugins/workspace-shell/test/")
        ):
            fail("PROFILE_ARGV_DENIED", "pytest-bounded may address only repository test paths")
        i += 1


def validate_workspace_control(argv):
    if not argv or argv[0] not in ("task-validate", "workflow-validate"):
        fail("PROFILE_ARGV_DENIED", "validation-bounded exposes only task-validate/workflow-validate")
    allowed = {"--file", "--profile", "--json"}
    i = 1
    while i < len(argv):
        flag = argv[i]
        if flag not in allowed:
            fail("PROFILE_ARGV_DENIED", f"unsupported validation flag {flag}")
        if flag == "--json":
            i += 1
            continue
        i += 1
        if i >= len(argv):
            fail("PROFILE_ARGV_DENIED", f"{flag} requires value")
        safe_relative(argv[i], flag)
        i += 1


def validate_file_list(argv):
    if len(argv) not in (6, 8):
        fail("PROFILE_ARGV_DENIED", "file-list grammar mismatch")
    safe_relative(argv[0], "find root")
    if argv[1] != "-maxdepth" or not argv[2].isdigit() or not 1 <= int(argv[2]) <= 12:
        fail("PROFILE_ARGV_DENIED", "file-list requires -maxdepth 1..12")
    if argv[3:5] != ["-type", "f"]:
        fail("PROFILE_ARGV_DENIED", "file-list exposes regular files only")
    if len(argv) == 6:
        if argv[5] != "-print":
            fail("PROFILE_ARGV_DENIED", "file-list must end with -print")
        return
    if argv[5] != "-name" or not argv[6] or len(argv[6]) > 128 or "/" in argv[6]:
        fail("PROFILE_ARGV_DENIED", "file-list -name pattern invalid")
    if argv[7] != "-print":
        fail("PROFILE_ARGV_DENIED", "file-list must end with -print")


def validate_file_read(argv):
    if len(argv) != 4 or argv[0] != "-c" or argv[2] != "--":
        fail("PROFILE_ARGV_DENIED", "file-read grammar is head -c N -- path")
    if not argv[1].isdigit() or not 1 <= int(argv[1]) <= 65536:
        fail("PROFILE_ARGV_DENIED", "file-read byte limit must be 1..65536")
    safe_relative(argv[3], "file path")


def validate_file_hash(argv):
    if not 1 <= len(argv) <= 16:
        fail("PROFILE_ARGV_DENIED", "file-hash accepts 1..16 paths")
    for item in argv:
        safe_relative(item, "file path")


def validate_research(argv):
    if not argv:
        fail("PROFILE_ARGV_DENIED", "research-bounded requires a Python script")
    script = safe_relative(argv[0], "research script").replace("\\", "/")
    top_level = {
        "cacheBuild.py", "discriminate.py", "dqn_osr.py", "evaluate.py",
        "manifestBuild.py", "osr_core.py", "prepData.py", "varmax_osr.py",
    }
    allowed = (
        script in top_level
        or script.startswith("experiments/")
        or script.startswith("scripts/")
        or script.startswith("tools/")
        or script == "tests/test_multisurrogate_dqnguard.py"
    )
    if not allowed or not script.endswith(".py"):
        fail("PROFILE_ARGV_DENIED", "research-bounded script is outside PADataset research code paths")


def assert_target_profile(target, profile):
    allowed = {
        "workspace-control": {"git-read", "pytest-bounded", "candidate-pytest", "validation-bounded", "file-list", "file-read", "file-hash"},
        "PADataset": {"git-read", "candidate-pytest", "file-list", "file-read", "file-hash", "research-bounded", "latex-build"},
    }
    if target not in allowed or profile not in allowed[target]:
        fail("TARGET_PROFILE_DENIED", f"profile {profile} is not authorized for target {target}")


def resolve_profile(manifest, profile, argv):
    validate_argv_shape(argv)
    entry = manifest.get("profiles", {}).get(profile)
    if not entry:
        fail("PROFILE_NOT_AUTHORIZED", "profile absent from root-owned manifest")

    expected = {
        "git-read": ("/usr/bin/git", False),
        "pytest-bounded": ("/usr/bin/python3", True),
        "candidate-pytest": ("/usr/bin/python3", True),
        "validation-bounded": ("/usr/bin/python3", True),
        "file-list": ("/usr/bin/find", False),
        "file-read": ("/usr/bin/head", False),
        "file-hash": ("/usr/bin/sha256sum", False),
        "research-bounded": ("/usr/bin/python3", True),
        "latex-build": ("/usr/bin/python3", True),
    }
    if profile not in expected:
        fail("PROFILE_NOT_AUTHORIZED", "profile absent from frozen launcher grammar")
    if (entry.get("executable"), bool(entry.get("write_scratch"))) != expected[profile]:
        fail("PROFILE_MANIFEST_MISMATCH", "root-owned profile manifest differs from frozen grammar")
    if entry.get("network") != "deny":
        fail("PROFILE_MANIFEST_MISMATCH", "v1 profiles must deny network")

    if profile == "git-read":
        validate_git_read(argv)
        resolved = [
            "-c", "core.hooksPath=/dev/null",
            "-c", "core.fsmonitor=false",
            "-c", "diff.external=",
            "-c", "credential.helper=",
            "-c", "safe.directory=/workspace",
            *argv,
        ]
        env = {
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_OPTIONAL_LOCKS": "0",
            "GIT_TERMINAL_PROMPT": "0",
        }
    elif profile in ("pytest-bounded", "candidate-pytest"):
        validate_pytest(argv)
        resolved = ["-m", "pytest", *argv]
        env = {
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
    elif profile == "validation-bounded":
        validate_workspace_control(argv)
        resolved = ["scripts/workspace_control.py", *argv]
        env = {"PYTHONDONTWRITEBYTECODE": "1"}
    elif profile == "file-list":
        validate_file_list(argv)
        resolved = argv
        env = {}
    elif profile == "file-read":
        validate_file_read(argv)
        resolved = argv
        env = {}
    elif profile == "file-hash":
        validate_file_hash(argv)
        resolved = argv
        env = {}
    elif profile == "latex-build":
        if argv not in (["compile"], ["compile-hero"], ["render-fig02"], ["render-fig03"], ["render-fig04"]):
            fail("PROFILE_ARGV_DENIED", "latex-build accepts only compile, compile-hero, render-fig02, render-fig03, or render-fig04")
        resolved = ["-I", "-B", "/workspace-shell-latex-build.py"]
        if argv != ["compile"]:
            resolved.extend(argv)
        env = {}
    else:
        validate_research(argv)
        resolved = ["-B", *argv]
        env = {
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONNOUSERSITE": "1",
            "PYTHONPATH": "/workspace",
            "LD_LIBRARY_PATH": (
                "/usr/lib/x86_64-linux-gnu/blas:"
                "/usr/lib/x86_64-linux-gnu/lapack:"
                "/usr/lib/x86_64-linux-gnu:"
                "/lib/x86_64-linux-gnu"
            ),
        }

    return {
        "executable": entry["executable"],
        "argv": resolved,
        "write_scratch": bool(entry["write_scratch"]),
        "max_timeout_ms": min(int(entry.get("max_timeout_ms", 90000)), 90000),
        "env": env,
        **({"latex_build": True, "latex_hero": argv == ["compile-hero"], "latex_fig02": argv == ["render-fig02"], "latex_fig03": argv == ["render-fig03"], "latex_fig04": argv == ["render-fig04"]} if profile == "latex-build" else {}),
    }


def hardened_git(source_root, args):
    env = {
        "PATH": "/usr/bin:/bin",
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_OPTIONAL_LOCKS": "0",
        "GIT_TERMINAL_PROMPT": "0",
    }
    command = [
        "/usr/bin/git",
        "-C",
        str(source_root),
        "-c",
        "core.hooksPath=/dev/null",
        "-c",
        "core.fsmonitor=false",
        "-c",
        "diff.external=",
        "-c",
        "credential.helper=",
        *args,
    ]
    proc = subprocess.run(
        command,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
        timeout=3,
        close_fds=True,
        text=True,
    )
    if proc.returncode != 0:
        fail("SOURCE_GIT_FAILED", proc.stderr.strip() or "git inspection failed")
    return proc.stdout.strip()

def verify_source_tree(source_root, worker_uid):
    source_root = Path(source_root).resolve()
    if not source_root.is_dir():
        fail("SOURCE_ROOT_INVALID", "configured source root missing")
    root_st = os.lstat(source_root)
    if root_st.st_mode & 0o022:
        fail("SOURCE_WRITABLE_BY_UNTRUSTED", "source root is group/world writable")
    if root_st.st_uid == worker_uid and root_st.st_mode & 0o200:
        fail("SOURCE_WRITABLE_BY_WORKER", "worker owns writable source root")
    for root, dirs, files in os.walk(source_root, followlinks=False):
        for name in dirs + files:
            p = Path(root) / name
            st = os.lstat(p)
            if stat.S_ISSOCK(st.st_mode) or stat.S_ISFIFO(st.st_mode) or stat.S_ISCHR(st.st_mode) or stat.S_ISBLK(st.st_mode):
                fail("SOURCE_SPECIAL_FILE_DENIED", f"special file in source: {p}")
            if st.st_mode & 0o022:
                fail("SOURCE_WRITABLE_BY_UNTRUSTED", f"group/world-writable source entry: {p}")
            if st.st_uid == worker_uid and st.st_mode & 0o200:
                fail("SOURCE_WRITABLE_BY_WORKER", f"worker owns writable source entry: {p}")
    return source_root


def candidate_materializer_rpc(cfg, target, candidate_sha):
    socket_path = cfg.get("candidate_materializer_socket")
    if not isinstance(socket_path, str) or not socket_path.startswith("/run/workspace-shell-control/"):
        fail("CANDIDATE_MATERIALIZER_CONFIG_INVALID", "candidate materializer socket is not trusted")
    request = {
        "schema": "workspace-shell-candidate-materialize.v1",
        "target": target,
        "candidate_sha": candidate_sha,
    }
    body = (json.dumps(request, separators=(",", ":")) + "\n").encode("utf-8")
    client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    client.settimeout(55)
    try:
        client.connect(socket_path)
        client.sendall(body)
        client.shutdown(socket.SHUT_WR)
        chunks = []
        total = 0
        while True:
            chunk = client.recv(8192)
            if not chunk:
                break
            total += len(chunk)
            if total > RESPONSE_LIMIT:
                fail("CANDIDATE_MATERIALIZER_RESPONSE_TOO_LARGE", "materializer response exceeded limit")
            chunks.append(chunk)
    except OSError as exc:
        fail("CANDIDATE_MATERIALIZER_UNAVAILABLE", str(exc))
    finally:
        client.close()
    try:
        payload = json.loads(b"".join(chunks).decode("utf-8"))
    except Exception as exc:
        fail("CANDIDATE_MATERIALIZER_RESPONSE_INVALID", str(exc))
    if payload.get("ok") is not True:
        fail(
            payload.get("code") or "CANDIDATE_MATERIALIZER_DENIED",
            payload.get("message") or "candidate materialization failed",
        )
    result = payload.get("result")
    if not isinstance(result, dict):
        fail("CANDIDATE_MATERIALIZER_RESPONSE_INVALID", "missing materializer result")
    path = result.get("path")
    if not isinstance(path, str):
        fail("CANDIDATE_MATERIALIZER_RESPONSE_INVALID", "candidate path missing")
    store = Path(cfg.get("candidate_store_root", "")).resolve()
    candidate = Path(path).resolve()
    try:
        candidate.relative_to(store)
    except ValueError:
        fail("CANDIDATE_MATERIALIZER_PATH_ESCAPE", "candidate path escaped configured store")
    if result.get("candidate_sha") != candidate_sha:
        fail("CANDIDATE_MATERIALIZER_SHA_MISMATCH", "materializer returned wrong SHA")
    return candidate, result


def verify_evidence_mount(evidence_root, worker_uid):
    root = Path(evidence_root).resolve()
    if not root.is_dir():
        fail("EVIDENCE_ROOT_INVALID", "configured evidence root missing")
    st = os.lstat(root)
    if st.st_mode & 0o022:
        fail("EVIDENCE_WRITABLE_BY_UNTRUSTED", "evidence mount root is group/world writable")
    if st.st_uid == worker_uid and st.st_mode & 0o200:
        fail("EVIDENCE_WRITABLE_BY_WORKER", "worker owns writable evidence root")

    mountpoint = str(root)
    mounted_ro = False
    try:
        for line in Path("/proc/self/mountinfo").read_text(encoding="utf-8").splitlines():
            fields = line.split()
            if len(fields) >= 6 and fields[4] == mountpoint:
                mounted_ro = "ro" in fields[5].split(",")
                break
    except OSError as exc:
        fail("EVIDENCE_MOUNT_INSPECTION_FAILED", str(exc))
    if not mounted_ro:
        fail("EVIDENCE_NOT_READ_ONLY_MOUNT", "evidence root must be an exact read-only mount")
    return root



def ensure_evidence_mountpoint(workspace_path):
    """Create only the empty per-job bind target for trusted evidence.

    Candidate materializations are exact clean Git trees, so untracked
    local_artifacts/evidence is intentionally absent. The launcher may create
    that empty directory only inside the disposable writable job copy. Refuse
    any candidate-controlled symlink or non-directory at either path component.
    """
    workspace = Path(workspace_path)
    local_artifacts = workspace / "local_artifacts"
    evidence = local_artifacts / "evidence"

    for path, label in (
        (local_artifacts, "local_artifacts"),
        (evidence, "local_artifacts/evidence"),
    ):
        if path.exists() or path.is_symlink():
            st = os.lstat(path)
            if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
                fail(
                    "EVIDENCE_MOUNTPOINT_INVALID",
                    f"{label} must be a real directory inside job scratch",
                )
        else:
            path.mkdir(mode=0o700)

    return evidence


def cleanup_disposable_workspace(job_root, original_error=None):
    """Remove one launcher-created job directory without following its root path.

    The jobs parent is root-owned and non-writable to workers. Internal symlinks
    are removed as links by shutil.rmtree; the root itself must remain a real
    directory. When cleanup follows another failure, preserve that failure code
    and include cleanup failure evidence instead of silently replacing it.
    """
    if job_root is None:
        if original_error is not None:
            raise original_error
        return
    root = Path(job_root)
    try:
        try:
            st = os.lstat(root)
        except FileNotFoundError:
            st = None
        if st is not None:
            if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
                fail("JOB_WORKSPACE_CLEANUP_INVALID", f"job workspace is not a real directory: {root}")
            shutil.rmtree(root)
    except Exception as cleanup_error:
        if original_error is not None:
            code = original_error.code if isinstance(original_error, ShellRuntimeError) else "JOB_LAUNCH_FAILED"
            raise ShellRuntimeError(
                code,
                f"{original_error}; workspace_cleanup_failed={cleanup_error}",
            ) from original_error
        raise
    if original_error is not None:
        raise original_error


def grant_readonly_workspace_access(root, worker_gid):
    """Keep a disposable evidence workspace root-owned but worker-readable.

    Copy modes originate from a source tree already verified not writable by the
    worker. Root retains ownership; the worker group receives only owner-derived
    read/traverse bits and every write bit is removed.
    """
    root = Path(root)
    for current, dirs, files in os.walk(root, topdown=False, followlinks=False):
        for name in files + dirs:
            path = Path(current) / name
            st = os.lstat(path)
            os.lchown(path, 0, worker_gid)
            if not stat.S_ISLNK(st.st_mode):
                mode = stat.S_IMODE(st.st_mode)
                group_from_owner = (mode & 0o700) >> 3
                os.chmod(path, (mode | group_from_owner) & ~0o222)
    st = os.lstat(root)
    os.lchown(root, 0, worker_gid)
    mode = stat.S_IMODE(st.st_mode)
    group_from_owner = (mode & 0o700) >> 3
    os.chmod(root, (mode | group_from_owner) & ~0o222)


def prepare_job_workspace(source_root, job_root, resolved, evidence_root=None):
    """Prepare a disposable workspace only when policy/runtime mechanics require it.

    A disposable copy is lifecycle state, not write authority. Read-only evidence
    profiles use the copy only to provide a real bind destination; their Bubblewrap
    mount and outer systemd path remain read-only.
    """
    workspace_path = Path(source_root)
    disposable_root = None
    needs_copy = bool(resolved["write_scratch"]) or evidence_root is not None

    if needs_copy:
        job_root = Path(job_root)
        try:
            job_root.mkdir(mode=0o700)
            workspace_path = job_root / "workspace"
            shutil.copytree(source_root, workspace_path, symlinks=True)
            if evidence_root is not None:
                ensure_evidence_mountpoint(workspace_path)
            disposable_root = job_root
        except Exception as exc:
            cleanup_disposable_workspace(job_root, original_error=exc)

    return workspace_path, disposable_root

def chown_tree(root, uid, gid):
    for current, dirs, files in os.walk(root, topdown=False, followlinks=False):
        for name in files + dirs:
            p = Path(current) / name
            try:
                os.lchown(p, uid, gid)
            except FileNotFoundError:
                pass
    os.lchown(root, uid, gid)


def build_bwrap_command(cfg, workspace_path, cwd, resolved, evidence_root=None):
    bwrap = cfg.get("bwrap_path", "/usr/bin/bwrap")
    if not Path(bwrap).is_file():
        fail("SANDBOX_BACKEND_MISSING", f"required bubblewrap binary missing: {bwrap}")

    cmd = [
        bwrap,
        "--die-with-parent",
        "--new-session",
        "--unshare-all",
        "--cap-drop",
        "ALL",
        "--clearenv",
        "--proc",
        "/proc",
        "--dev",
        "/dev",
        "--tmpfs",
        "/tmp",
        "--dir",
        "/home",
        "--dir",
        "/home/worker",
        "--bind" if resolved["write_scratch"] and not resolved.get("latex_build") else "--ro-bind",
        str(workspace_path),
        "/workspace",
        "--chdir",
        "/workspace" if cwd == "." else f"/workspace/{cwd}",
    ]
    if evidence_root is not None:
        evidence_dest = Path(workspace_path) / "local_artifacts" / "evidence"
        if not evidence_dest.is_dir():
            fail("EVIDENCE_MOUNTPOINT_MISSING", "workspace lacks local_artifacts/evidence mountpoint")
        cmd.extend([
            "--ro-bind",
            str(evidence_root),
            "/workspace/local_artifacts/evidence",
        ])
    for host_path in ("/usr", "/bin", "/lib", "/lib64"):
        if Path(host_path).exists():
            cmd.extend(["--ro-bind", host_path, host_path])
    if resolved.get("latex_build"):
        wrapper = Path(__file__).resolve().with_name("latex_build.py")
        if not wrapper.is_file() or wrapper.is_symlink():
            fail("LATEX_WRAPPER_MISSING", "trusted installed LaTeX build entry point is missing")
        cmd.extend(["--ro-bind", str(wrapper), "/workspace-shell-latex-build.py"])
        cmd.extend(["--bind", str(Path(workspace_path).parent / "latex-output"), "/latex-output"])
        for host_path in ("/etc/texmf", "/var/lib/texmf"):
            if Path(host_path).is_dir():
                cmd.extend(["--ro-bind", host_path, host_path])
    cmd.extend(["--setenv", "HOME", "/home/worker"])
    cmd.extend(["--setenv", "PATH", "/usr/bin:/bin"])
    cmd.extend(["--setenv", "LANG", "C.UTF-8", "--setenv", "LC_ALL", "C.UTF-8", "--setenv", "TZ", "UTC"])
    for key, value in resolved["env"].items():
        cmd.extend(["--setenv", key, value])
    cmd.extend(["--", resolved["executable"], *resolved["argv"]])
    return cmd


def build_systemd_run_command(
    cfg,
    unit,
    bwrap_cmd,
    worker_uid,
    worker_gid,
    write_scratch_path=None,
    read_only_workspace_path=None,
):
    systemd_run = cfg.get("systemd_run_path", "/usr/bin/systemd-run")
    if not Path(systemd_run).is_file():
        fail("CGROUP_BACKEND_MISSING", f"required systemd-run missing: {systemd_run}")
    props = [
        "NoNewPrivileges=yes",
        "PrivateNetwork=yes",
        "PrivateDevices=yes",
        "ProtectHome=yes",
        # Bubblewrap must read /proc/sys/kernel/overflowuid while constructing its
        # own namespace. Keep other-process visibility restricted, but do not
        # reduce the transient unit to ProcSubset=pid before bwrap mounts its
        # private /proc.
        "ProtectProc=invisible",
        "RestrictSUIDSGID=yes",
        "CapabilityBoundingSet=",
        "TasksMax=48",
        "MemoryMax=1G",
        "CPUAccounting=yes",
        "CPUQuota=100%",
        "RuntimeMaxSec=90s",
        "KillMode=control-group",
        "TimeoutStopSec=2s",
        "UMask=0077",
    ]
    cmd = [
        systemd_run,
        "--quiet",
        "--wait",
        "--pipe",
        "--collect",
        f"--unit={unit}",
        f"--uid={worker_uid}",
        f"--gid={worker_gid}",
    ]
    for prop in props:
        cmd.append(f"--property={prop}")
    if write_scratch_path is not None:
        cmd.append(f"--property=ReadWritePaths={write_scratch_path}")
    if read_only_workspace_path is not None:
        cmd.append(f"--property=ReadOnlyPaths={read_only_workspace_path}")
    cmd.extend(["--", *bwrap_cmd])
    return cmd


def unit_killer(cfg, unit):
    systemctl = cfg.get("systemctl_path", "/usr/bin/systemctl")

    def kill(sig):
        name = "TERM" if sig == signal.SIGTERM else "KILL"
        subprocess.run(
            [systemctl, "kill", f"--signal={name}", "--kill-whom=all", unit],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=2,
            close_fds=True,
            env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"},
        )

    return kill


SUPPORTED_SYSTEMD_ACTIVE_STATES = {
    "active",
    "reloading",
    "inactive",
    "failed",
    "activating",
    "deactivating",
    "maintenance",
    "refreshing",
}


def _validate_loaded_control_group(unit, control_group):
    """Validate one systemd ControlGroup value before cleanup trusts it."""
    if not control_group:
        return
    if any(ch in control_group for ch in ("\x00", "\n", "\r")):
        fail(
            "CGROUP_STATE_DISCOVERY_FAILED",
            f"malformed ControlGroup for transient unit {unit}",
        )
    if not control_group.startswith("/"):
        fail(
            "CGROUP_STATE_DISCOVERY_FAILED",
            f"relative ControlGroup={control_group} for transient unit {unit}",
        )
    if control_group.startswith("//"):
        fail(
            "CGROUP_STATE_DISCOVERY_FAILED",
            f"non-normalized ControlGroup={control_group} for transient unit {unit}",
        )
    if control_group == "/":
        fail(
            "CGROUP_STATE_DISCOVERY_FAILED",
            f"root ControlGroup is invalid for transient unit {unit}",
        )

    pure = PurePosixPath(control_group)
    if str(pure) != control_group or any(part in {".", ".."} for part in pure.parts):
        fail(
            "CGROUP_STATE_DISCOVERY_FAILED",
            f"non-normalized ControlGroup={control_group} for transient unit {unit}",
        )

    base = Path("/sys/fs/cgroup").resolve()
    candidate = (base / control_group.lstrip("/")).resolve()
    try:
        relative = candidate.relative_to(base)
    except ValueError:
        fail(
            "CGROUP_STATE_DISCOVERY_FAILED",
            f"ControlGroup escapes cgroup root for transient unit {unit}: {control_group}",
        )
    if not relative.parts:
        fail(
            "CGROUP_STATE_DISCOVERY_FAILED",
            f"ControlGroup resolves to cgroup root for transient unit {unit}",
        )


def _unit_state(cfg, unit):
    """Return verified transient-unit state, or None only for verified collection.

    State discovery is authoritative only when systemctl returns a complete,
    non-duplicated record for every requested property. Invocation failures,
    malformed output, missing/duplicate fields, and contradictory collection
    states fail closed.
    """
    systemctl = cfg.get("systemctl_path", "/usr/bin/systemctl")
    try:
        proc = subprocess.run(
            [
                systemctl,
                "show",
                unit,
                "--property=LoadState",
                "--property=ActiveState",
                "--property=ControlGroup",
                "--no-pager",
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=2,
            close_fds=True,
            text=False,
            env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"},
        )
    except (subprocess.TimeoutExpired, OSError) as exc:
        fail(
            "CGROUP_STATE_DISCOVERY_FAILED",
            f"systemctl show invocation failed for transient unit {unit}: {exc}",
        )

    if not isinstance(proc.stdout, bytes) or not isinstance(proc.stderr, bytes):
        fail(
            "CGROUP_STATE_DISCOVERY_FAILED",
            f"systemctl show did not return raw byte streams for transient unit {unit}",
        )

    if proc.returncode != 0:
        diagnostic = proc.stderr or proc.stdout
        try:
            detail = diagnostic.decode("utf-8", errors="strict").strip()
        except UnicodeDecodeError as exc:
            fail(
                "CGROUP_STATE_DISCOVERY_FAILED",
                f"systemctl show diagnostic decode failed for transient unit {unit}: {exc}",
            )
        fail(
            "CGROUP_STATE_DISCOVERY_FAILED",
            f"systemctl show failed for transient unit {unit} "
            f"rc={proc.returncode}: {detail or 'no diagnostic'}",
        )

    raw_stdout = proc.stdout
    if b"\r" in raw_stdout or b"\x00" in raw_stdout:
        fail(
            "CGROUP_STATE_DISCOVERY_FAILED",
            f"systemctl show returned noncanonical raw framing for transient unit {unit}",
        )
    if not raw_stdout.endswith(b"\n"):
        fail(
            "CGROUP_STATE_DISCOVERY_FAILED",
            f"systemctl show omitted final LF terminator for transient unit {unit}",
        )

    raw_records = raw_stdout[:-1].split(b"\n")
    if len(raw_records) != 3 or any(record == b"" for record in raw_records):
        fail(
            "CGROUP_STATE_DISCOVERY_FAILED",
            f"systemctl show returned noncanonical record count/framing for transient unit {unit}",
        )

    try:
        records = [record.decode("utf-8", errors="strict") for record in raw_records]
    except UnicodeDecodeError as exc:
        fail(
            "CGROUP_STATE_DISCOVERY_FAILED",
            f"systemctl show output decode failed for transient unit {unit}: {exc}",
        )

    expected = {"LoadState", "ActiveState", "ControlGroup"}
    values = {}
    for line in records:
        if "=" not in line:
            fail(
                "CGROUP_STATE_DISCOVERY_FAILED",
                f"malformed systemctl show output for transient unit {unit}",
            )
        key, value = line.split("=", 1)
        if key not in expected:
            fail(
                "CGROUP_STATE_DISCOVERY_FAILED",
                f"unexpected systemctl show property {key} for transient unit {unit}",
            )
        if key in values:
            fail(
                "CGROUP_STATE_DISCOVERY_FAILED",
                f"duplicate systemctl show property {key} for transient unit {unit}",
            )
        values[key] = value

    missing = sorted(expected.difference(values))
    if missing:
        fail(
            "CGROUP_STATE_DISCOVERY_FAILED",
            f"systemctl show omitted {','.join(missing)} for transient unit {unit}",
        )

    load_state = values["LoadState"]
    active_state = values["ActiveState"]
    control_group = values["ControlGroup"]

    if not load_state or not active_state:
        fail(
            "CGROUP_STATE_DISCOVERY_FAILED",
            f"systemctl show returned empty required state for transient unit {unit}",
        )

    if load_state == "not-found":
        if active_state != "inactive" or control_group:
            fail(
                "CGROUP_STATE_DISCOVERY_FAILED",
                f"contradictory collected state for transient unit {unit}: "
                f"ActiveState={active_state} ControlGroup={control_group or '<empty>'}",
            )
        return None

    if load_state != "loaded":
        fail(
            "CGROUP_STATE_DISCOVERY_FAILED",
            f"unsupported LoadState={load_state} for transient unit {unit}",
        )

    if active_state not in SUPPORTED_SYSTEMD_ACTIVE_STATES:
        fail(
            "CGROUP_STATE_DISCOVERY_FAILED",
            f"unsupported ActiveState={active_state} for transient unit {unit}",
        )

    _validate_loaded_control_group(unit, control_group)
    return values


def _cgroup_path(control_group):
    if not control_group:
        return None
    base = Path("/sys/fs/cgroup").resolve()
    candidate = (base / control_group.lstrip("/")).resolve()
    try:
        candidate.relative_to(base)
    except ValueError:
        fail("CGROUP_PATH_ESCAPE", "systemd returned a control group outside cgroup root")
    return candidate


def _cgroup_pids(control_group):
    candidate = _cgroup_path(control_group)
    if candidate is None:
        return []
    try:
        return [
            line.strip()
            for line in (candidate / "cgroup.procs").read_text().splitlines()
            if line.strip()
        ]
    except FileNotFoundError:
        return []


def _cgroup_kill(control_group):
    candidate = _cgroup_path(control_group)
    if candidate is None:
        return False
    try:
        (candidate / "cgroup.kill").write_text("1\n", encoding="ascii")
        return True
    except FileNotFoundError:
        return False
    except OSError as exc:
        fail("CGROUP_KILL_FAILED", f"unable to kill residual cgroup: {exc}")


def cleanup_state(cfg, unit):
    observed = _unit_state(cfg, unit)
    if observed is None:
        return "COLLECTED"

    state = observed.get("ActiveState", "")
    if state not in {"inactive", "failed"}:
        killer = unit_killer(cfg, unit)
        killer(signal.SIGTERM)
        deadline = time.monotonic() + 1.0
        while time.monotonic() < deadline:
            observed = _unit_state(cfg, unit)
            if observed is None or observed.get("ActiveState") in {"inactive", "failed"}:
                break
            time.sleep(0.02)
        observed = _unit_state(cfg, unit)
        if observed is not None and observed.get("ActiveState") not in {"inactive", "failed"}:
            killer(signal.SIGKILL)

    observed = _unit_state(cfg, unit)
    if observed is not None and _cgroup_pids(observed.get("ControlGroup")):
        _cgroup_kill(observed.get("ControlGroup"))

    deadline = time.monotonic() + 2.0
    last = None
    while time.monotonic() < deadline:
        observed = _unit_state(cfg, unit)
        if observed is None:
            return "COLLECTED"
        last = observed
        pids = _cgroup_pids(observed.get("ControlGroup"))
        if observed.get("ActiveState") in {"inactive", "failed"} and not pids:
            return "EMPTY"
        time.sleep(0.02)

    pids = _cgroup_pids((last or {}).get("ControlGroup"))
    fail(
        "CGROUP_CLEANUP_FAILED",
        f"transient worker unit {unit} retained state={(last or {}).get('ActiveState')} pids={pids}",
    )


def peer_disconnected(conn):
    try:
        readable, _, exceptional = select.select([conn], [], [conn], 0)
        if exceptional:
            return True
        if not readable:
            return False
        try:
            data = conn.recv(1, socket.MSG_PEEK | socket.MSG_DONTWAIT)
            return data == b""
        except BlockingIOError:
            return False
        except (ConnectionResetError, BrokenPipeError):
            return True
    except OSError:
        return True

def decode_output(data):
    try:
        return data.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        return "[non-UTF8 output omitted]"


def redact_argv(profile, argv):
    values = list(argv or [])
    if profile not in ("pytest-bounded", "candidate-pytest"):
        return values
    redacted = []
    i = 0
    while i < len(values):
        arg = values[i]
        redacted.append(arg)
        if arg == "-k" and i + 1 < len(values):
            redacted.append("[redacted-expression]")
            i += 2
            continue
        i += 1
    return redacted


def run_worker_command(
    cfg,
    unit,
    command,
    disposable_root,
    timeout_ms,
    cancel_check=None,
):
    """Run one transient worker and bound workspace cleanup to cgroup cleanup."""
    started = time.time()
    try:
        result = bounded_run(
            command,
            cwd="/",
            env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC"},
            timeout_s=timeout_ms / 1000.0,
            stdout_limit=65536,
            stderr_limit=65536,
            kill_callback=unit_killer(cfg, unit),
            cancel_check=cancel_check,
        )
    except Exception as exc:
        try:
            cleanup_state(cfg, unit)
        except Exception as cleanup_error:
            code = exc.code if isinstance(exc, ShellRuntimeError) else "JOB_LAUNCH_FAILED"
            raise ShellRuntimeError(
                code,
                f"{exc}; cgroup_cleanup_failed={cleanup_error}; workspace_retained={disposable_root}",
            ) from exc
        cleanup_disposable_workspace(disposable_root, original_error=exc)

    # Cleanup failure here is intentionally fail-closed: the workspace is retained
    # until the transient cgroup is proved inactive/empty or collected.
    cleanup = cleanup_state(cfg, unit)
    return started, result, cleanup


def stage_latex_output(job_root, scratch_root, worker_uid, *, name, header, limit):
    """Stage one fixed-name, capped worker output after cgroup cleanup."""
    dir_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    read_flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=scratch_root, prefix=".latex-output-", delete=False) as output:
            temporary = Path(output.name)
            job_fd = os.open(job_root, dir_flags)
            try:
                out_fd = os.open("latex-output", dir_flags, dir_fd=job_fd)
                try:
                    output_fd = os.open(name, read_flags, dir_fd=out_fd)
                    with os.fdopen(output_fd, "rb") as source:
                        st = os.fstat(source.fileno())
                        if (not stat.S_ISREG(st.st_mode) or st.st_uid != worker_uid
                                or st.st_nlink != 1 or not len(header) < st.st_size <= limit):
                            fail("LATEX_ARTIFACT_INVALID", "output must be a bounded worker-owned regular file")
                        first = source.read(len(header))
                        if first != header:
                            fail("LATEX_ARTIFACT_INVALID", "output does not have the expected file header")
                        output.write(first)
                        digest = hashlib.sha256(first)
                        size = len(first)
                        while True:
                            chunk = source.read(65536)
                            if not chunk:
                                break
                            size += len(chunk)
                            if size > limit:
                                fail("LATEX_ARTIFACT_INVALID", "file exceeds its output budget")
                            output.write(chunk)
                            digest.update(chunk)
                        if size != st.st_size:
                            fail("LATEX_ARTIFACT_INVALID", "file length changed during publication")
                finally:
                    os.close(out_fd)
            finally:
                os.close(job_fd)
            output.flush()
            os.fsync(output.fileno())
        staged = temporary
        temporary = None
        return staged, {"size_bytes": size, "sha256": digest.hexdigest()}
    except OSError as exc:
        fail("LATEX_ARTIFACT_IO", f"could not stage the bounded output: {exc}")
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def stage_latex_pdf(job_root, scratch_root, worker_uid, *, hero=False, fig02=False, fig03=False, fig04=False):
    return stage_latex_output(
        job_root, scratch_root, worker_uid,
        name=LATEX_FIG04_ENTRY if fig04 else LATEX_FIG03_ENTRY if fig03 else LATEX_FIG02_ENTRY if fig02 else "main.pdf", header=b"%PDF-",
        limit=HERO_PDF_LIMIT if hero or fig02 or fig03 or fig04 else LATEX_ARTIFACT_LIMIT,
    )


def publish_latex_bundle(staged, info, stored, scratch_root, *, hero=False, fig02=False, fig03=False, fig04=False, preview=None):
    """Use one atomic replacement to publish the PDF and its publication receipt."""
    receipt_digest = stored.get("receipt_sha256")
    if not receipt_digest or len(receipt_digest) != 64:
        fail("LATEX_RECEIPT_INVALID", "build receipt has no durable digest")
    entry = LATEX_FIG04_ENTRY if fig04 else LATEX_FIG03_ENTRY if fig03 else LATEX_FIG02_ENTRY if fig02 else LATEX_HERO_ENTRY if hero else "main.pdf"
    receipt = {
        "schema": "workspace-shell-latex-publication.v1",
        "build_receipt_id": stored["receipt_id"],
        "build_receipt_sha256": receipt_digest,
        "task_id": stored["task_id"],
        "git_sha": stored["observed_git_sha"],
        "pdf": {"name": entry, **info},
    }
    destination = Path(scratch_root) / (
        LATEX_FIG04_BUNDLE if fig04 else LATEX_FIG03_BUNDLE if fig03 else LATEX_FIG02_BUNDLE if fig02 else LATEX_HERO_BUNDLE if hero else LATEX_ARTIFACT_NAME
    )
    artifact = {"path": str(destination), "pdf_entry": entry, **info}
    if hero or fig02 or fig03 or fig04:
        path, preview_info = preview
        preview_meta = {"name": HERO_PREVIEW_NAME, **preview_info}
        receipt["preview"] = preview_meta
        artifact["preview"] = preview_meta
        # Encode only these two staged outputs, within their individual caps.
        # Do all artifact I/O before the atomic replacement.
        artifact["inline_pdf_base64"] = base64.b64encode(staged.read_bytes()).decode("ascii")
        artifact["inline_preview_base64"] = base64.b64encode(path.read_bytes()).decode("ascii")
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=scratch_root, prefix=".latex-bundle-", delete=False) as output:
            temporary = Path(output.name)
            with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED) as bundle:
                bundle.write(staged, entry)
                if hero or fig02 or fig03 or fig04:
                    bundle.write(path, HERO_PREVIEW_NAME)
                bundle.writestr(
                    "publication-receipt.json",
                    json.dumps(receipt, sort_keys=True, separators=(",", ":")) + "\n",
                )
            output.flush()
            os.fsync(output.fileno())
        staged.unlink()
        if hero or fig02 or fig03 or fig04:
            path.unlink()
        # Last fallible operation on the success path: both entries become
        # visible together, and pre-commit failures leave the prior ZIP alone.
        os.replace(temporary, destination)
        temporary = None
        return artifact
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def finish_latex_publication(cfg, disposable_root, scratch_root, worker_uid, receipt, *, hero=False, fig02=False, fig03=False, fig04=False):
    staged = preview = None
    try:
        try:
            staged, info = stage_latex_pdf(disposable_root, scratch_root, worker_uid, hero=hero, fig02=fig02, fig03=fig03, fig04=fig04)
            if hero or fig02 or fig03 or fig04:
                preview = stage_latex_output(
                    disposable_root, scratch_root, worker_uid, name=HERO_PREVIEW_NAME,
                    header=HERO_PREVIEW_HEADER, limit=HERO_PREVIEW_LIMIT,
                )
        except Exception as exc:
            cleanup_disposable_workspace(disposable_root, original_error=exc)
        cleanup_disposable_workspace(disposable_root)
        # This is a compiler receipt, not a claim the latest slot was replaced.
        # Only the manifest inside the atomically published bundle is that claim.
        receipt["latex_candidate_pdf"] = info
        if preview is not None:
            receipt["latex_candidate_preview"] = preview[1]
        stored = write_receipt(cfg["receipt_root"], receipt, reader_gid=int(cfg["frontend_gid"]))
        artifact = publish_latex_bundle(staged, info, stored, scratch_root, hero=hero, fig02=fig02, fig03=fig03, fig04=fig04, preview=preview)
        staged = preview = None
        return stored, artifact
    finally:
        if staged is not None:
            staged.unlink(missing_ok=True)
        if preview is not None:
            preview[0].unlink(missing_ok=True)


def run_request(cfg, manifest, request, cancel_check=None):
    if request.get("schema") != "workspace-shell-job-request.v1":
        fail("JOB_SCHEMA_INVALID", "unexpected job request schema")
    if request.get("operation") != "exec":
        fail("JOB_OPERATION_DENIED", "v1 launcher accepts exec only")
    if request.get("target") not in ("workspace-control", "PADataset"):
        fail("TARGET_NOT_AUTHORIZED", "launcher target is not in the frozen target allowlist")

    expected_sha = request.get("expected_sha")
    if not isinstance(expected_sha, str) or not expected_sha.islower() or len(expected_sha) != 40 or any(c not in "0123456789abcdef" for c in expected_sha):
        fail("INVALID_SHA", "expected_sha must be full lowercase Git SHA")

    authority_sha = request.get("authority_sha")
    if not isinstance(authority_sha, str) or not authority_sha.islower() or len(authority_sha) != 40 or any(c not in "0123456789abcdef" for c in authority_sha):
        fail("AUTHORITY_SHA_INVALID", "authority_sha must be the exact Workspace Control authority commit")

    profile = request.get("profile")
    assert_target_profile(request.get("target"), profile)
    resolved = resolve_profile(manifest, profile, request.get("argv"))
    cwd = safe_relative(request.get("cwd"), "cwd")
    if resolved.get("latex_build"):
        assert_latex_build_scope(
            request.get("task_id"), request.get("cwd"), hero=resolved["latex_hero"] or resolved["latex_fig02"] or resolved["latex_fig03"] or resolved["latex_fig04"],
        )
    timeout_ms = int(request.get("timeout_ms"))
    if not 1000 <= timeout_ms <= resolved["max_timeout_ms"]:
        fail("TIMEOUT_DENIED", "timeout exceeds profile ceiling")

    source_mode = request.get("source_mode", "task")
    if source_mode not in ("task", "candidate"):
        fail("SOURCE_MODE_DENIED", "source_mode must be task or candidate")
    task_checkpoint_sha = request.get("task_checkpoint_sha")
    if source_mode == "task" and task_checkpoint_sha is None:
        task_checkpoint_sha = expected_sha
    if not isinstance(task_checkpoint_sha, str) or len(task_checkpoint_sha) != 40 or any(c not in "0123456789abcdef" for c in task_checkpoint_sha):
        fail("TASK_CHECKPOINT_SHA_INVALID", "task_checkpoint_sha must be an exact lowercase Git SHA")
    if source_mode == "task" and task_checkpoint_sha != expected_sha:
        fail("TASK_CHECKPOINT_SHA_MISMATCH", "task source must equal the durable task checkpoint")

    worker_uid = int(cfg["worker_uid"])
    worker_gid = int(cfg["worker_gid"])
    if source_mode == "candidate" and profile != "candidate-pytest":
        fail("CANDIDATE_PROFILE_REQUIRED", "candidate source mode is restricted to candidate-pytest")
    if source_mode == "task" and profile == "candidate-pytest":
        fail("CANDIDATE_SOURCE_REQUIRED", "candidate-pytest requires candidate source mode")

    source_root, materialized = candidate_materializer_rpc(
        cfg,
        request["target"],
        expected_sha,
    )
    source_root = verify_source_tree(source_root, worker_uid)
    materialized_transport = materialized.get("transport")
    materialized_repository = materialized.get("repository")

    evidence_root = None
    configured_evidence = None if resolved.get("latex_build") else cfg.get("evidence_roots", {}).get(request["target"])
    if configured_evidence is not None:
        if not isinstance(configured_evidence, str):
            fail("EVIDENCE_ROOT_UNTRUSTED", "target evidence root is not pinned by launcher config")
        evidence_root = verify_evidence_mount(configured_evidence, worker_uid)

    observed_sha = hardened_git(source_root, ["rev-parse", "HEAD"])
    observed_tree = hardened_git(source_root, ["rev-parse", "HEAD^{tree}"])
    dirty = hardened_git(
        source_root,
        ["status", "--porcelain=v1", "--untracked-files=normal"],
    )
    if observed_sha != expected_sha:
        fail("SOURCE_SHA_MISMATCH", "observed source HEAD differs from expected_sha")
    read_only_profiles = {"git-read", "file-list", "file-read", "file-hash"}
    if dirty and profile not in read_only_profiles:
        fail("SOURCE_DIRTY", "executable profiles require a clean source checkout")

    receipt_id = f"job-{uuid.uuid4()}"
    scratch_root = require_secure_directory(cfg["scratch_root"], owner_uid=0)
    job_root = scratch_root / receipt_id
    disposable_root = None
    unit = f"workspace-shell-job-{receipt_id[4:20]}"

    try:
        workspace_path, disposable_root = prepare_job_workspace(
            source_root,
            job_root,
            resolved,
            evidence_root=evidence_root,
        )
        if disposable_root is not None:
            if resolved.get("latex_build"):
                output_dir = disposable_root / "latex-output"
                output_dir.mkdir(mode=0o700)
                os.chown(disposable_root, 0, worker_gid)
                os.chmod(disposable_root, 0o710)
                os.chown(output_dir, worker_uid, worker_gid)
                grant_readonly_workspace_access(workspace_path, worker_gid)
            elif resolved["write_scratch"]:
                chown_tree(disposable_root, worker_uid, worker_gid)
            else:
                grant_readonly_workspace_access(disposable_root, worker_gid)

        bwrap_cmd = build_bwrap_command(
            cfg,
            workspace_path,
            cwd,
            resolved,
            evidence_root=evidence_root,
        )
        command = build_systemd_run_command(
            cfg,
            unit,
            bwrap_cmd,
            worker_uid,
            worker_gid,
            write_scratch_path=disposable_root if resolved["write_scratch"] else None,
            read_only_workspace_path=(
                disposable_root
                if disposable_root is not None and not resolved["write_scratch"]
                else None
            ),
        )
    except Exception as exc:
        cleanup_disposable_workspace(job_root, original_error=exc)

    started, result, cleanup = run_worker_command(
        cfg,
        unit,
        command,
        disposable_root,
        timeout_ms,
        cancel_check=cancel_check,
    )

    latex_artifact = None
    receipt = {
        "schema": "workspace-shell-receipt.v1",
        "receipt_id": receipt_id,
        "request_id": request.get("request_id"),
        "task_id": request.get("task_id"),
        "caller_id": "workspace-shell-mcp",
        "tool_name": "workspace_shell.exec",
        "target": request.get("target"),
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(started)),
        "policy_version_sha": cfg.get("policy_version_sha"),
        "authority_sha": authority_sha,
        "review_approval_sha": None,
        "expected_git_sha": expected_sha,
        "observed_git_sha": observed_sha,
        "observed_git_tree": observed_tree,
        "source_mode": source_mode,
        "task_checkpoint_sha": task_checkpoint_sha,
        "materialized_repository": materialized_repository,
        "materialized_transport": materialized_transport,
        "argv_profile": profile,
        "argv_hash": sha256_hex(json.dumps(request.get("argv"), separators=(",", ":"), ensure_ascii=False)),
        "redacted_argv": redact_argv(profile, request.get("argv")),
        "source_dirty": bool(dirty),
        "cwd_policy_path": cwd,
        "timeout_ms": timeout_ms,
        "started_at": started,
        "finished_at": time.time(),
        "duration_ms": result["duration_ms"],
        "exit_code": result["exit_code"],
        "signal": result["signal"],
        "stdout_bytes_seen": result["stdout_bytes_seen"],
        "stderr_bytes_seen": result["stderr_bytes_seen"],
        "stdout_sha256": result["stdout_sha256"],
        "stderr_sha256": result["stderr_sha256"],
        "stdout_truncated": result["stdout_truncated"],
        "stderr_truncated": result["stderr_truncated"],
        "privileged": False,
        "operation": "exec",
        "helper_receipt_id": None,
        "cgroup_cleanup_status": cleanup,
        "authorization_decision": "ALLOW",
        "timed_out": result["timed_out"],
        "cancelled": result["cancelled"],
    }
    if resolved.get("latex_build") and result["exit_code"] == 0 and not (result["cancelled"] or result["timed_out"]):
        stored, latex_artifact = finish_latex_publication(
            cfg, disposable_root, scratch_root, worker_uid, receipt,
            hero=resolved["latex_hero"], fig02=resolved["latex_fig02"], fig03=resolved["latex_fig03"], fig04=resolved["latex_fig04"],
        )
    else:
        try:
            stored = write_receipt(
                cfg["receipt_root"], receipt, reader_gid=int(cfg["frontend_gid"]),
            )
        except Exception as exc:
            cleanup_disposable_workspace(job_root, original_error=exc)
        cleanup_disposable_workspace(disposable_root)

    stdout, stderr = decode_output(result["stdout"]), decode_output(result["stderr"])
    # The fixed hero artifacts use part of the RPC budget. Full raw log
    # digests and byte counts remain available in the durable job receipt.
    inline_hero = (resolved.get("latex_hero") or resolved.get("latex_fig02") or resolved.get("latex_fig03") or resolved.get("latex_fig04")) and latex_artifact is not None
    return {
        "ok": True,
        "receipt_id": receipt_id,
        "exit_code": result["exit_code"],
        "signal": result["signal"],
        "timed_out": result["timed_out"],
        "cancelled": result["cancelled"],
        "stdout": stdout[-8192:] if inline_hero else stdout,
        "stderr": stderr[-8192:] if inline_hero else stderr,
        "stdout_bytes_seen": result["stdout_bytes_seen"],
        "stderr_bytes_seen": result["stderr_bytes_seen"],
        "stdout_truncated": bool(result["stdout_truncated"] or (inline_hero and len(stdout) > 8192)),
        "stderr_truncated": bool(result["stderr_truncated"] or (inline_hero and len(stderr) > 8192)),
        "stdout_sha256": stored.get("stdout_sha256"),
        "stderr_sha256": stored.get("stderr_sha256"),
        "cgroup_cleanup_status": cleanup,
        "source_dirty": bool(dirty),
        **({"latex_artifact": latex_artifact} if latex_artifact is not None else {}),
    }


def rejection_receipt(cfg, request, code, message, peer_uid):
    receipt_id = f"reject-{uuid.uuid4()}"
    task_id = request.get("task_id") if isinstance(request, dict) else None
    receipt = {
        "schema": "workspace-shell-receipt.v1",
        "receipt_id": receipt_id,
        "request_id": request.get("request_id") if isinstance(request, dict) else None,
        "task_id": task_id or "unknown",
        "caller_id": f"uid:{peer_uid}",
        "tool_name": "workspace_shell.exec",
        "target": request.get("target") if isinstance(request, dict) else None,
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "policy_version_sha": cfg.get("policy_version_sha"),
        "privileged": False,
        "operation": "exec",
        "authorization_decision": "DENY",
        "authorization_reason": f"{code}: {message}",
    }
    try:
        return write_receipt(
            cfg["receipt_root"],
            receipt,
            reader_gid=int(cfg["frontend_gid"]),
        )["receipt_id"]
    except Exception:
        return None


def serve(config_path):
    if os.geteuid() != 0:
        fail("ROOT_REQUIRED", "job launcher must run as root")
    cfg = read_json_protected(config_path)
    if int(cfg["frontend_uid"]) == int(cfg["worker_uid"]):
        fail("IDENTITY_COLLAPSE", "frontend_uid and worker_uid must be distinct")
    manifest = read_json_protected(cfg["profile_manifest"])
    if manifest.get("schema_version") != 1 or manifest.get("grammar_version") != "workspace-shell-profile-grammar.v1":
        fail("PROFILE_MANIFEST_INVALID", "unexpected profile manifest schema/grammar")

    socket_path = Path(cfg["socket_path"])
    require_secure_directory(socket_path.parent, owner_uid=0)
    require_secure_directory(
        cfg["receipt_root"],
        owner_uid=0,
        owner_gid=int(cfg["frontend_gid"]),
    )
    require_secure_directory(cfg["scratch_root"], owner_uid=0)
    if socket_path.exists():
        st = socket_path.lstat()
        if not stat.S_ISSOCK(st.st_mode):
            fail("SOCKET_PATH_COLLISION", "launcher socket path exists and is not a socket")
        socket_path.unlink()

    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(str(socket_path))
    os.chown(socket_path, 0, int(cfg["frontend_gid"]))
    os.chmod(socket_path, 0o660)
    server.listen(8)

    try:
        while True:
            conn, _ = server.accept()
            with conn:
                pid, uid, gid = peer_credentials(conn)
                request = {}
                try:
                    if uid != int(cfg["frontend_uid"]):
                        fail("PEER_UID_DENIED", "job launcher accepts workspace-shell-mcp UID only")
                    raw = bytearray()
                    while b"\n" not in raw:
                        chunk = conn.recv(8192)
                        if not chunk:
                            break
                        raw.extend(chunk)
                        if len(raw) > REQUEST_LIMIT:
                            fail("REQUEST_TOO_LARGE", "launcher request exceeds 64 KiB")
                    line = bytes(raw).split(b"\n", 1)[0]
                    request = json.loads(line.decode("utf-8"))
                    response = run_request(
                        cfg,
                        manifest,
                        request,
                        cancel_check=lambda: peer_disconnected(conn),
                    )
                except Exception as exc:
                    code = exc.code if isinstance(exc, ShellRuntimeError) else "JOB_LAUNCH_FAILED"
                    message = str(exc)
                    receipt_id = rejection_receipt(cfg, request, code, message, uid)
                    response = {"ok": False, "error": {"code": code, "message": message}, "receipt_id": receipt_id}
                data = json.dumps(response, separators=(",", ":"), ensure_ascii=False).encode("utf-8") + b"\n"
                if len(data) > RESPONSE_LIMIT:
                    data = b'{"ok":false,"error":{"code":"RESPONSE_TOO_LARGE","message":"launcher response exceeded bound"}}\n'
                try:
                    conn.sendall(data)
                except (BrokenPipeError, ConnectionResetError):
                    pass
    finally:
        server.close()
        try:
            socket_path.unlink()
        except FileNotFoundError:
            pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="/etc/workspace-shell/job-launcher.json")
    args = parser.parse_args()
    serve(args.config)


if __name__ == "__main__":
    main()
