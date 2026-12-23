"""A lock one run holds over a folder, which names its owner (UR136).

`acquire` writes the owner's pid, host and start time into the lock, all at once: the
record is written beside the lock and linked into place, so no other run ever reads a
lock that exists but is still empty. A later run reads the record back. A lock whose
owner is no longer running on this host (or an empty one, left by a urdido that wrote
no owner) is stale: the run takes it over and says so. A live lock is refused in plain
words, naming who holds it and since when.
"""

from __future__ import annotations

import contextlib
import json
import os
import signal
import socket
import sys
import threading
import uuid
from datetime import UTC, datetime
from pathlib import Path

from urdido.errors import Refused


def alive(pid: int) -> bool:
    """Whether a process with this pid is running on this host."""
    if pid <= 0:
        return False
    if sys.platform == "win32":
        import ctypes

        kernel = ctypes.windll.kernel32
        handle = kernel.OpenProcess(0x1000, False, pid)  # QUERY_LIMITED_INFORMATION
        if not handle:
            return kernel.GetLastError() == 5  # access denied: it exists
        try:
            code = ctypes.c_ulong()
            if not kernel.GetExitCodeProcess(handle, ctypes.byref(code)):
                return True
            return code.value == 259  # STILL_ACTIVE
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def owner(lock: Path) -> dict | None:
    """The record a lock holds, `{}` for an empty or unreadable one, None if no lock."""
    try:
        text = lock.read_text("utf-8")
    except FileNotFoundError:
        return None
    except OSError:
        return {}
    try:
        record = json.loads(text)
    except ValueError:
        return {}
    return record if isinstance(record, dict) else {}


def stale(record: dict) -> bool:
    """A lock nobody can still be holding: no owner, or an owner gone from this host."""
    pid = record.get("pid")
    if not isinstance(pid, int):
        return True
    if record.get("host") != socket.gethostname():
        return False  # another machine's run: its process cannot be looked up here
    return not alive(pid)


def place(draft: Path, lock: Path) -> None:
    """Put the written record at `lock`, raising FileExistsError if one is there. A
    hard link is atomic; a filesystem without links gets an exclusive create, whose
    record is written a moment after the file appears."""
    try:
        os.link(draft, lock)
    except FileExistsError:
        raise
    except OSError:
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        with os.fdopen(descriptor, "wb") as out:
            out.write(draft.read_bytes())


@contextlib.contextmanager
def terminable():
    """Turn SIGTERM (and SIGBREAK on Windows) into SystemExit while the block runs, so
    a stopped run unwinds through its `finally` and releases what it holds. Outside the
    main thread signals cannot be handled, and nothing changes."""
    if threading.current_thread() is not threading.main_thread():
        yield
        return

    def stop(signum, frame):
        raise SystemExit(128 + signum)

    names = [name for name in ("SIGTERM", "SIGBREAK") if hasattr(signal, name)]
    previous = {name: signal.signal(getattr(signal, name), stop) for name in names}
    try:
        yield
    finally:
        for name, handler in previous.items():
            signal.signal(getattr(signal, name), handler)


def acquire(lock: Path, what: str) -> dict | None:
    """Take `lock` for this process. Returns the stale owner it took over, or None;
    raises `Refused` while another run holds it."""
    lock = Path(lock)
    lock.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "pid": os.getpid(),
        "host": socket.gethostname(),
        "started": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    draft = lock.with_name(f"{lock.name}.{uuid.uuid4().hex}.tmp")
    draft.write_text(json.dumps(record) + "\n", encoding="utf-8")
    taken_over = None
    try:
        for _ in range(2):
            try:
                place(draft, lock)
                return taken_over
            except FileExistsError:
                held = owner(lock)
                if held is None:
                    continue  # released between the two calls
                if not stale(held):
                    raise Refused(
                        f"another {what} is running: pid {held.get('pid')} on "
                        f"{held.get('host')}, since {held.get('started')} ({lock})",
                        "wait for it to finish, or stop that process; a lock whose "
                        "process has ended is taken over on the next run",
                    ) from None
                lock.unlink(missing_ok=True)
                taken_over = {**held, "lock": str(lock)}
        raise Refused(
            f"another {what} took {lock} at the same moment",
            f"run the {what} again once the other one finishes",
        )
    finally:
        draft.unlink(missing_ok=True)


def release(lock: Path) -> None:
    """Remove `lock` if this process holds it."""
    held = owner(Path(lock))
    if held is not None and held.get("pid") == os.getpid():
        Path(lock).unlink(missing_ok=True)
