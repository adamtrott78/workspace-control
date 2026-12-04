#!/usr/bin/env python3
"""Trusted exact-SHA candidate materializer for Workspace Shell.

This service owns outbound Git access. The execution worker and job launcher
remain network-isolated and never receive repository credentials.
"""

import argparse
import json
import os
import shlex
import shutil
import socket
import stat
import struct
import subprocess
import uuid
from pathlib import Path

REQUEST_LIMIT = 32768
RESPONSE_LIMIT = 1024 * 1024


class MaterializerError(RuntimeError):
    def __init__(self, code, message):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


def fail(code, message):
    raise MaterializerError(code, message)


def load_json(path):
    p = Path(path)
    st = os.lstat(p)
    if not stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode):
        fail("CONFIG_INVALID", f"{p} must be a regular non-symlink file")
    if st.st_uid != 0 or st.st_mode & 0o022:
        fail("CONFIG_INVALID", f"{p} ownership/mode invalid")
    return json.loads(p.read_text(encoding="utf-8"))


def exact_sha(value):
    return isinstance(value, str) and len(value) == 40 and all(c in "0123456789abcdef" for c in value)


def git_env(source):
    env = {
        "PATH": "/usr/bin:/bin",
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_OPTIONAL_LOCKS": "0",
        "GIT_TERMINAL_PROMPT": "0",
    }
    transport = source.get("transport")
    if transport == "public_https":
        url = source.get("url")
        if not isinstance(url, str) or not url.startswith("https://github.com/") or "@" in url.split("://", 1)[1]:
            fail("SOURCE_CONFIG_INVALID", "public_https URL must be credential-free GitHub HTTPS")
    elif transport == "ssh_deploy_key":
        url = source.get("url")
        key_path = source.get("key_path")
        known_hosts = source.get("known_hosts_path")
        if not isinstance(url, str) or not url.startswith("git@github.com:"):
            fail("SOURCE_CONFIG_INVALID", "ssh_deploy_key URL must be GitHub SSH")
        for field, value in (("key_path", key_path), ("known_hosts_path", known_hosts)):
            if not isinstance(value, str) or not value.startswith("/etc/workspace-shell/candidate-sources/"):
                fail("SOURCE_CONFIG_INVALID", f"{field} must live under candidate-sources policy root")
            p = Path(value)
            if not p.is_file() or p.is_symlink():
                fail("SOURCE_CREDENTIAL_INVALID", f"{field} missing or symlinked")
            st = os.lstat(p)
            if st.st_uid != 0 or st.st_mode & 0o022:
                fail("SOURCE_CREDENTIAL_INVALID", f"{field} ownership/mode invalid")
            if field == "key_path" and st.st_mode & 0o077:
                fail("SOURCE_CREDENTIAL_INVALID", "deploy key must be root-private")
        env["GIT_SSH_COMMAND"] = " ".join([
            "/usr/bin/ssh",
            "-i", shlex.quote(str(key_path)),
            "-o", "IdentitiesOnly=yes",
            "-o", "BatchMode=yes",
            "-o", "StrictHostKeyChecking=yes",
            "-o", "UserKnownHostsFile=" + shlex.quote(str(known_hosts)),
        ])
    else:
        fail("SOURCE_CONFIG_INVALID", "unsupported candidate transport")
    return env


def run_git(args, *, env, timeout=45):
    proc = subprocess.run(
        ["/usr/bin/git", *args],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
        timeout=timeout,
        close_fds=True,
        text=True,
    )
    if proc.returncode != 0:
        msg = proc.stderr.strip() or proc.stdout.strip() or "git operation failed"
        fail("FETCH_FAILED", msg[:1200])
    return proc.stdout.strip()


def harden_tree(root, readable_gid):
    for current, dirs, files in os.walk(root, topdown=False, followlinks=False):
        for name in files + dirs:
            p = Path(current) / name
            try:
                st = os.lstat(p)
                if stat.S_ISSOCK(st.st_mode) or stat.S_ISFIFO(st.st_mode) or stat.S_ISCHR(st.st_mode) or stat.S_ISBLK(st.st_mode):
                    fail("SOURCE_SPECIAL_FILE_DENIED", f"special file in candidate: {p}")
                if stat.S_ISLNK(st.st_mode):
                    os.lchown(p, 0, readable_gid)
                    continue
                os.chown(p, 0, readable_gid)
                base = st.st_mode & 0o700
                group = 0o050 if stat.S_ISDIR(st.st_mode) else 0o040
                if not stat.S_ISDIR(st.st_mode) and st.st_mode & 0o100:
                    group |= 0o010
                os.chmod(p, base | group)
            except (FileNotFoundError, NotImplementedError):
                pass
    st = os.lstat(root)
    os.chown(root, 0, readable_gid)
    os.chmod(root, (st.st_mode & 0o700) | 0o050)

def _materialize_validated_source(cfg, target, sha, source, env):
    """Materialize an already policy-validated source.

    Only materialize() is reachable from the RPC path. This internal seam exists
    so the installed-identity regression can use a hermetic local Git fixture
    while production keeps exact repository/transport/URL validation.
    """
    if not exact_sha(sha):
        fail("INVALID_SHA", "candidate_sha must be an exact lowercase Git SHA")

    worker_gid = int(cfg.get("worker_gid", -1))
    if worker_gid < 0:
        fail("CONFIG_INVALID", "worker_gid missing from materializer config")
    store = Path(cfg["candidate_store_root"]).resolve()
    st = os.lstat(store)
    if not store.is_dir() or st.st_uid != 0 or st.st_mode & 0o022:
        fail("STORE_INVALID", "candidate store ownership/mode invalid")
    target_root = store / target
    target_root.mkdir(mode=0o700, exist_ok=True)
    os.chown(target_root, 0, worker_gid)
    os.chmod(target_root, 0o710)

    final = target_root / sha
    if final.exists():
        observed = run_git(["-C", str(final), "rev-parse", "HEAD"], env=env, timeout=5)
        dirty = run_git(["-C", str(final), "status", "--porcelain=v1", "--untracked-files=normal"], env=env, timeout=5)
        if observed != sha or dirty:
            fail("STORE_CORRUPT", "cached candidate does not match exact clean SHA")
        tree = run_git(["-C", str(final), "rev-parse", "HEAD^{tree}"], env=env, timeout=5)
        harden_tree(final, worker_gid)
        return {
            "path": str(final),
            "candidate_sha": sha,
            "candidate_tree": tree,
            "repository": source["repository"],
            "transport": source["transport"],
            "cache_hit": True,
        }

    temp = target_root / f".tmp-{sha}-{uuid.uuid4().hex}"
    temp.mkdir(mode=0o700)
    try:
        run_git(["init", "--quiet", str(temp)], env=env, timeout=10)
        run_git(["-C", str(temp), "remote", "add", "origin", source["url"]], env=env, timeout=5)
        run_git(["-C", str(temp), "fetch", "--quiet", "--depth=1", "--no-tags", "origin", sha], env=env, timeout=45)
        run_git(["-C", str(temp), "-c", "advice.detachedHead=false", "checkout", "--quiet", "--detach", "FETCH_HEAD"], env=env, timeout=15)
        observed = run_git(["-C", str(temp), "rev-parse", "HEAD"], env=env, timeout=5)
        dirty = run_git(["-C", str(temp), "status", "--porcelain=v1", "--untracked-files=normal"], env=env, timeout=5)
        if observed != sha or dirty:
            fail("SOURCE_MISMATCH", "materialized source does not equal requested clean SHA")
        harden_tree(temp, worker_gid)
        try:
            temp.rename(final)
        except FileExistsError:
            shutil.rmtree(temp, ignore_errors=True)
        observed = run_git(["-C", str(final), "rev-parse", "HEAD"], env=env, timeout=5)
        tree = run_git(["-C", str(final), "rev-parse", "HEAD^{tree}"], env=env, timeout=5)
        if observed != sha:
            fail("STORE_CORRUPT", "final candidate SHA mismatch")
        return {
            "path": str(final),
            "candidate_sha": sha,
            "candidate_tree": tree,
            "repository": source["repository"],
            "transport": source["transport"],
            "cache_hit": False,
        }
    except Exception:
        shutil.rmtree(temp, ignore_errors=True)
        raise


def trusted_repository(cfg, target):
    registry_path = cfg.get("trusted_repository_registry")
    if not isinstance(registry_path, str) or not registry_path.startswith("/etc/workspace-shell/"):
        fail("CONFIG_INVALID", "trusted_repository_registry path is not pinned under /etc/workspace-shell")
    registry = read_json_protected(registry_path)
    if registry.get("schema_version") != 1 or registry.get("registry_version") != "workspace-shell-trusted-repositories.v1":
        fail("SOURCE_CONFIG_INVALID", "trusted repository registry schema mismatch")
    repositories = registry.get("repositories")
    if not isinstance(repositories, dict):
        fail("SOURCE_CONFIG_INVALID", "trusted repository registry is missing repositories")
    source = repositories.get(target)
    if not isinstance(source, dict):
        fail("SOURCE_UNCONFIGURED", f"no trusted repository configured for {target}")
    repository = source.get("repository")
    if not isinstance(repository, str) or "/" not in repository:
        fail("SOURCE_CONFIG_INVALID", "repository identity is invalid")
    transport = source.get("transport")
    expected_urls = {
        "public_https": f"https://github.com/{repository}.git",
        "ssh_deploy_key": f"git@github.com:{repository}.git",
    }
    if source.get("url") != expected_urls.get(transport):
        fail("SOURCE_CONFIG_INVALID", "trusted repository URL does not exactly match repository identity")
    profiles = source.get("profiles")
    if not isinstance(profiles, list) or not profiles or any(not isinstance(item, str) for item in profiles):
        fail("SOURCE_CONFIG_INVALID", "trusted repository profile set is invalid")
    return source


def materialize(cfg, target, sha):
    if not exact_sha(sha):
        fail("INVALID_SHA", "candidate_sha must be an exact lowercase Git SHA")
    source = trusted_repository(cfg, target)
    return _materialize_validated_source(cfg, target, sha, source, git_env(source))


def resolve_authority_task(cfg, task_id):
    if not isinstance(task_id, str) or not __import__("re").fullmatch(r"[a-z0-9][a-z0-9._-]{2,100}", task_id):
        fail("INVALID_TASK_ID", "task_id does not match durable task grammar")
    source = trusted_repository(cfg, "workspace-control")
    branch = cfg.get("authority_branch", "main")
    if not isinstance(branch, str) or not __import__("re").fullmatch(r"[A-Za-z0-9._/-]{1,120}", branch):
        fail("AUTHORITY_BRANCH_INVALID", "configured authority branch is invalid")
    env = git_env(source)
    ref = f"refs/heads/{branch}"
    raw = run_git(["ls-remote", "--heads", source["url"], ref], env=env, timeout=30)
    rows = [line.split() for line in raw.splitlines() if line.strip()]
    if len(rows) != 1 or len(rows[0]) != 2 or rows[0][1] != ref or not exact_sha(rows[0][0]):
        fail("AUTHORITY_RESOLUTION_FAILED", "authority branch did not resolve to exactly one commit")
    authority_sha = rows[0][0]
    materialized = materialize(cfg, "workspace-control", authority_sha)
    root = Path(materialized["path"])
    candidates = [
        root / "tasks" / "active" / f"{task_id}.json",
        root / "tasks" / "completed" / f"{task_id}.json",
        root / "tasks" / "archive" / f"{task_id}.json",
    ]
    capsule = None
    capsule_rel = None
    for path in candidates:
        try:
            st = os.lstat(path)
        except FileNotFoundError:
            continue
        if not stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode) or st.st_mode & 0o022:
            fail("AUTHORITY_FILE_INVALID", "resolved task capsule is not a protected regular file")
        if st.st_size > 1024 * 1024:
            fail("AUTHORITY_FILE_TOO_LARGE", "resolved task capsule exceeds 1 MiB bound")
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            fail("AUTHORITY_FILE_INVALID", f"resolved task capsule is not valid JSON: {exc}")
        if not isinstance(value, dict) or value.get("task_id") != task_id:
            fail("TASK_ID_MISMATCH", "resolved task capsule task_id mismatch")
        capsule = value
        capsule_rel = str(path.relative_to(root))
        break
    if capsule is None:
        fail("TASK_NOT_FOUND", "task capsule not found at current Workspace Control authority")
    return {
        "authority_sha": authority_sha,
        "authority_tree": materialized["candidate_tree"],
        "authority_repository": materialized["repository"],
        "authority_branch": branch,
        "task_path": capsule_rel,
        "capsule": capsule,
    }


def recv_json(conn):
    data = bytearray()
    while True:
        chunk = conn.recv(8192)
        if not chunk:
            break
        data.extend(chunk)
        if len(data) > REQUEST_LIMIT:
            fail("REQUEST_TOO_LARGE", "materializer request exceeds limit")
        if b"\n" in chunk:
            break
    raw = bytes(data).split(b"\n", 1)[0]
    return json.loads(raw.decode("utf-8"))


def prepare_server_socket(cfg):
    sock_path = cfg["socket_path"]
    Path(sock_path).parent.mkdir(parents=True, exist_ok=True)
    try:
        os.unlink(sock_path)
    except FileNotFoundError:
        pass
    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(sock_path)
    frontend_gid = int(cfg.get("frontend_gid", -1))
    if frontend_gid < 0:
        server.close()
        fail("CONFIG_INVALID", "frontend_gid missing from materializer config")
    os.chown(sock_path, 0, frontend_gid)
    os.chmod(sock_path, 0o660)
    server.listen(8)
    return server


def serve(config_path):
    cfg = load_json(config_path)
    server = prepare_server_socket(cfg)
    while True:
        conn, _ = server.accept()
        try:
            raw = conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i"))
            _pid, uid, _gid = struct.unpack("3i", raw)
            req = recv_json(conn)
            schema = req.get("schema")
            if schema == "workspace-shell-candidate-materialize.v1":
                if uid != 0:
                    fail("PEER_DENIED", "exact source materialization accepts only root job-launcher peer")
                result = materialize(cfg, req.get("target"), req.get("candidate_sha"))
            elif schema == "workspace-shell-authority-resolve.v1":
                if uid != int(cfg.get("frontend_uid", -1)):
                    fail("PEER_DENIED", "authority resolution accepts only configured Workspace Shell frontend")
                result = resolve_authority_task(cfg, req.get("task_id"))
            else:
                fail("REQUEST_SCHEMA_INVALID", "unexpected request schema")
            payload = {"ok": True, "result": result}
        except MaterializerError as exc:
            payload = {"ok": False, "code": exc.code, "message": exc.message}
        except Exception as exc:
            payload = {"ok": False, "code": "INTERNAL_ERROR", "message": str(exc)[:1200]}
        body = (json.dumps(payload, separators=(",", ":")) + "\n").encode("utf-8")
        if len(body) > RESPONSE_LIMIT:
            payload = {
                "ok": False,
                "code": "RESPONSE_TOO_LARGE",
                "message": "materializer response exceeds 1 MiB bound",
            }
            body = (json.dumps(payload, separators=(",", ":")) + "\n").encode("utf-8")
        conn.sendall(body)
        conn.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    serve(args.config)


if __name__ == "__main__":
    main()
