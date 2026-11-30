#!/usr/bin/env python3
"""Workspace Shell snapshot-refresh transaction primitives."""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import json
import os
import pathlib
import pwd
import signal
import stat
import subprocess
import tempfile


COMMITTED = "COMMITTED"
NOT_COMMITTED = "NOT_COMMITTED"
UNRESOLVED = "UNRESOLVED"


class Busy(RuntimeError):
    pass


class PublicationUnresolved(RuntimeError):
    pass


def _regular_nofollow(path: pathlib.Path):
    st = path.lstat()
    if not stat.S_ISREG(st.st_mode):
        raise RuntimeError(f"path is not a regular file: {path}")
    return st


@contextlib.contextmanager
def exclusive_lock(path, create=False):
    path = pathlib.Path(path)
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    if create:
        flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags, 0o644)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise Busy(str(path)) from exc
        yield fd
    finally:
        os.close(fd)


def ensure_root_lock_file(path):
    if os.geteuid() != 0:
        raise RuntimeError("root required to create/verify host lock")
    path = pathlib.Path(path)
    parent = path.parent
    st = parent.stat()
    if st.st_uid != 0 or st.st_mode & 0o022:
        raise RuntimeError("lock parent must be root-owned and not group/world writable")
    try:
        fd = os.open(
            path,
            os.O_RDWR | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
            0o644,
        )
    except FileExistsError:
        st = _regular_nofollow(path)
        if st.st_uid != 0 or st.st_gid != 0 or stat.S_IMODE(st.st_mode) != 0o644:
            raise RuntimeError("existing lock file metadata is invalid")
    else:
        try:
            os.fchown(fd, 0, 0)
            os.fchmod(fd, 0o644)
            os.fsync(fd)
        finally:
            os.close(fd)
    return path


def verify_inherited_lock_owner(lock_path, inherited_fd):
    """Prove this inherited open file description owns the host lock.

    Re-applying LOCK_EX|LOCK_NB to the same locked open file description is
    idempotent. An independently opened descriptor fails when some other open
    file description owns the lock. After ownership is established, a fresh
    contender must also fail, proving the capability excludes other entries.
    """
    lock_path = pathlib.Path(lock_path)
    inherited_fd = int(inherited_fd)
    inherited = os.fstat(inherited_fd)
    target = lock_path.stat()
    if not stat.S_ISREG(inherited.st_mode):
        return False
    if (inherited.st_dev, inherited.st_ino) != (target.st_dev, target.st_ino):
        return False

    try:
        fcntl.flock(inherited_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return False

    contender = os.open(
        lock_path,
        os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
    )
    try:
        try:
            fcntl.flock(contender, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        else:
            fcntl.flock(contender, fcntl.LOCK_UN)
            return False
    finally:
        os.close(contender)


def allocate_transaction(root, prefix="workspace-control-snapshot-refresh-v1."):
    root = pathlib.Path(root)
    root.mkdir(parents=True, exist_ok=True)
    path = pathlib.Path(tempfile.mkdtemp(prefix=prefix, dir=root))
    os.chmod(path, 0o700)
    return path


def fsync_directory(path):
    path = pathlib.Path(path)
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def receipt_stage_path(destination):
    destination = pathlib.Path(destination)
    return destination.parent / ("." + destination.name + ".pending")


def _write_fsynced_exclusive(path, data):
    path = pathlib.Path(path)
    fd = os.open(
        path,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
        0o600,
    )
    try:
        with os.fdopen(fd, "wb", closefd=False) as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        os.close(fd)
        try:
            path.unlink()
        except FileNotFoundError:
            pass
        raise
    else:
        os.close(fd)


def _receipt_identity(destination):
    destination = pathlib.Path(destination)
    fd = os.open(
        destination,
        os.O_RDWR | getattr(os, "O_NOFOLLOW", 0),
    )
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise RuntimeError("receipt is not a regular file")
        chunks = []
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            chunks.append(chunk)
        data = json.loads(b"".join(chunks).decode("utf-8"))
        os.fsync(fd)
        return data
    finally:
        os.close(fd)


def _identity_matches(data, transaction_id, authority_sha, execution_sha):
    return (
        isinstance(data, dict)
        and data.get("schema")
        == "workspace-shell-workspace-control-snapshot-refresh.v1"
        and data.get("transaction_id") == transaction_id
        and data.get("post_authority_sha") == authority_sha
        and data.get("post_execution_sha") == execution_sha
    )


def publish_receipt_exclusive(source, destination, fault=None):
    """Publish a receipt with a recoverable durability boundary.

    Content is first written+fsynced to a deterministic per-transaction staging
    path. The staging directory is fsynced. Publication uses hard-link creation,
    which is atomic and fails if the final name already exists. The final
    directory entry is not considered committed until its parent directory
    fsync succeeds.
    """
    source = pathlib.Path(source)
    destination = pathlib.Path(destination)
    parent = destination.parent
    parent.mkdir(parents=True, exist_ok=True)
    stage = receipt_stage_path(destination)
    data = source.read_bytes()

    _write_fsynced_exclusive(stage, data)
    fsync_directory(parent)
    if fault == "after_stage_fsync":
        raise InterruptedError("fault after durable staging")

    try:
        os.link(stage, destination, follow_symlinks=False)
    except FileExistsError:
        raise
    if fault == "after_publish":
        raise PublicationUnresolved("fault after atomic publication")

    try:
        fsync_directory(parent)
    except BaseException as exc:
        raise PublicationUnresolved(
            "final receipt publication visibility is unresolved"
        ) from exc

    if fault == "after_publish_dirsync":
        raise PublicationUnresolved("fault after durable publication")

    try:
        stage.unlink()
        fsync_directory(parent)
    except (FileNotFoundError, OSError):
        # Staging cleanup is not part of the commit barrier. The final link is
        # already durable; a leftover hidden staging name is recoverable debris.
        pass


def recover_receipt(
    destination,
    transaction_id,
    authority_sha,
    execution_sha,
    *,
    fault=None,
):
    """Return COMMITTED, NOT_COMMITTED, or UNRESOLVED.

    A visible final receipt is never trusted merely because it parses. Recovery
    fsyncs the receipt inode and its parent directory before reporting COMMITTED.
    If that durability barrier cannot be established, callers must preserve the
    installed state and report UNRESOLVED rather than rolling back.
    """
    destination = pathlib.Path(destination)
    stage = receipt_stage_path(destination)
    if not destination.exists():
        return NOT_COMMITTED

    try:
        data = _receipt_identity(destination)
        if not _identity_matches(
            data,
            transaction_id,
            authority_sha,
            execution_sha,
        ):
            return UNRESOLVED
        if fault == "before_directory_fsync":
            raise OSError("injected directory fsync failure")
        fsync_directory(destination.parent)
    except (OSError, RuntimeError, json.JSONDecodeError, UnicodeDecodeError):
        return UNRESOLVED

    try:
        stage.unlink()
        fsync_directory(destination.parent)
    except (FileNotFoundError, OSError):
        pass
    return COMMITTED


def drop_privileges(uid, gid):
    def inner():
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            signal.signal(sig, signal.SIG_DFL)
        os.setgroups([])
        os.setgid(gid)
        os.setuid(uid)
    return inner


def command_run(args):
    if os.geteuid() != 0:
        raise RuntimeError("transaction runner must execute as root")
    lock = ensure_root_lock_file(args.lock_file)
    uid = int(args.operator_uid)
    gid = int(args.operator_gid)
    user = pwd.getpwuid(uid)
    env = {
        "PATH": "/usr/bin:/bin",
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "TZ": "UTC",
        "HOME": user.pw_dir,
        "USER": user.pw_name,
        "LOGNAME": user.pw_name,
        "WORKSPACE_SHELL_REFRESH_LOCK_HELD": "1",
        "WORKSPACE_SHELL_REFRESH_LOCK_FILE": str(lock),
    }
    with exclusive_lock(lock) as lock_fd:
        env["WORKSPACE_SHELL_REFRESH_LOCK_FD"] = str(lock_fd)
        previous = {}
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            previous[sig] = signal.signal(sig, signal.SIG_IGN)
        try:
            proc = subprocess.run(
                ["/bin/bash", args.script, *args.script_args],
                cwd=args.cwd,
                env=env,
                preexec_fn=drop_privileges(uid, gid),
                pass_fds=(lock_fd,),
                check=False,
            )
        finally:
            for sig, handler in previous.items():
                signal.signal(sig, handler)
    return proc.returncode


def command_check_held(args):
    try:
        owned = verify_inherited_lock_owner(
            args.lock_file,
            int(args.inherited_fd),
        )
    except (OSError, ValueError):
        owned = False
    if not owned:
        print("WORKSPACE_SHELL_REFRESH_LOCK_OWNERSHIP=FAIL")
        return 75
    print("WORKSPACE_SHELL_REFRESH_LOCK_OWNERSHIP=PASS")
    return 0


def command_allocate(args):
    path = allocate_transaction(args.root)
    print(path)
    return 0


def _recovery_code(state):
    if state == COMMITTED:
        return 0
    if state == NOT_COMMITTED:
        return 75
    return 76


def command_commit_receipt(args):
    try:
        publish_receipt_exclusive(args.source, args.destination)
    except (PublicationUnresolved, FileExistsError):
        state = recover_receipt(
            args.destination,
            args.transaction_id,
            args.authority_sha,
            args.execution_sha,
        )
        print("WORKSPACE_SHELL_RECEIPT_RECOVERY=" + state)
        return _recovery_code(state)
    return 0


def command_recover_receipt(args):
    state = recover_receipt(
        args.destination,
        args.transaction_id,
        args.authority_sha,
        args.execution_sha,
    )
    print("WORKSPACE_SHELL_RECEIPT_RECOVERY=" + state)
    return _recovery_code(state)


def parser():
    p = argparse.ArgumentParser()
    s = p.add_subparsers(dest="command", required=True)

    r = s.add_parser("run")
    r.add_argument("--lock-file", required=True)
    r.add_argument("--operator-uid", required=True)
    r.add_argument("--operator-gid", required=True)
    r.add_argument("--cwd", required=True)
    r.add_argument("--script", required=True)
    r.add_argument("script_args", nargs=argparse.REMAINDER)
    r.set_defaults(func=command_run)

    c = s.add_parser("check-held")
    c.add_argument("--lock-file", required=True)
    c.add_argument("--inherited-fd", required=True)
    c.set_defaults(func=command_check_held)

    a = s.add_parser("allocate")
    a.add_argument("--root", required=True)
    a.set_defaults(func=command_allocate)

    w = s.add_parser("commit-receipt")
    w.add_argument("--source", required=True)
    w.add_argument("--destination", required=True)
    w.add_argument("--transaction-id", required=True)
    w.add_argument("--authority-sha", required=True)
    w.add_argument("--execution-sha", required=True)
    w.set_defaults(func=command_commit_receipt)

    q = s.add_parser("recover-receipt")
    q.add_argument("--destination", required=True)
    q.add_argument("--transaction-id", required=True)
    q.add_argument("--authority-sha", required=True)
    q.add_argument("--execution-sha", required=True)
    q.set_defaults(func=command_recover_receipt)

    return p


def main():
    args = parser().parse_args()
    try:
        return args.func(args)
    except Busy:
        print("WORKSPACE_SHELL_REFRESH_LOCK_BUSY")
        return 75
    except Exception as exc:
        print(f"WORKSPACE_SHELL_REFRESH_TRANSACTION_ERROR={exc}")
        return 70


if __name__ == "__main__":
    raise SystemExit(main())
