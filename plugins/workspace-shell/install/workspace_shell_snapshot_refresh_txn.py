#!/usr/bin/env python3
"""Workspace Shell snapshot-refresh transaction primitives."""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import os
import pathlib
import pwd
import signal
import stat
import subprocess
import tempfile


class Busy(RuntimeError):
    pass


def _regular_nofollow(path: pathlib.Path):
    st = path.lstat()
    if not stat.S_ISREG(st.st_mode):
        raise RuntimeError(f"lock path is not a regular file: {path}")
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


def allocate_transaction(root, prefix="workspace-control-snapshot-refresh-v1."):
    root = pathlib.Path(root)
    root.mkdir(parents=True, exist_ok=True)
    path = pathlib.Path(tempfile.mkdtemp(prefix=prefix, dir=root))
    os.chmod(path, 0o700)
    return path


def commit_receipt_exclusive(source, destination):
    source = pathlib.Path(source)
    destination = pathlib.Path(destination)
    data = source.read_bytes()
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(
        destination,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
        0o600,
    )
    try:
        with os.fdopen(fd, "wb", closefd=False) as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
    except Exception:
        os.close(fd)
        try:
            destination.unlink()
        except FileNotFoundError:
            pass
        raise
    else:
        os.close(fd)
    dfd = os.open(destination.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(dfd)
    finally:
        os.close(dfd)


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
    lock_path = pathlib.Path(args.lock_file)
    inherited_fd = int(args.inherited_fd)
    try:
        inherited = os.fstat(inherited_fd)
        target = lock_path.stat()
    except (OSError, ValueError):
        print("WORKSPACE_SHELL_REFRESH_LOCK_HELD=FAIL")
        return 75
    if not stat.S_ISREG(inherited.st_mode):
        print("WORKSPACE_SHELL_REFRESH_LOCK_HELD=FAIL")
        return 75
    if (inherited.st_dev, inherited.st_ino) != (target.st_dev, target.st_ino):
        print("WORKSPACE_SHELL_REFRESH_LOCK_HELD=FAIL")
        return 75
    try:
        with exclusive_lock(lock_path):
            pass
    except Busy:
        print("WORKSPACE_SHELL_REFRESH_LOCK_HELD=PASS")
        return 0
    print("WORKSPACE_SHELL_REFRESH_LOCK_HELD=FAIL")
    return 75


def command_allocate(args):
    path = allocate_transaction(args.root)
    print(path)
    return 0


def command_commit_receipt(args):
    commit_receipt_exclusive(args.source, args.destination)
    return 0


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
    w.set_defaults(func=command_commit_receipt)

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
