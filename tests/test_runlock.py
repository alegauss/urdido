"""UR136: a run's lock names its owner, a dead owner's lock is taken over, and a live
one is refused in plain words."""

import json
import os
import signal
import socket
import subprocess
import sys

import pytest

from urdido import runlock
from urdido.errors import Refused


def dead_pid():
    child = subprocess.Popen([sys.executable, "-c", "pass"])
    child.wait()
    return child.pid


def test_the_lock_records_its_owner_and_release_removes_it(tmp_path):
    lock = tmp_path / "work" / "EXECUTING.lock"
    assert runlock.acquire(lock, "test run") is None
    record = json.loads(lock.read_text("utf-8"))
    assert record["pid"] == os.getpid()
    assert record["host"] == socket.gethostname()
    assert record["started"]
    assert [p.name for p in lock.parent.iterdir()] == ["EXECUTING.lock"]
    runlock.release(lock)
    assert not lock.exists()


def test_an_empty_lock_left_by_an_older_run_is_taken_over(tmp_path):
    lock = tmp_path / "EXECUTING.lock"
    lock.write_bytes(b"")
    assert runlock.acquire(lock, "test run") == {"lock": str(lock)}
    assert json.loads(lock.read_text("utf-8"))["pid"] == os.getpid()


def test_a_lock_whose_process_ended_is_taken_over(tmp_path):
    lock = tmp_path / "EXECUTING.lock"
    gone = {"pid": dead_pid(), "host": socket.gethostname(), "started": "then"}
    lock.write_text(json.dumps(gone), encoding="utf-8")
    assert runlock.acquire(lock, "test run") == {**gone, "lock": str(lock)}


def test_a_live_lock_is_refused_naming_its_holder(tmp_path):
    lock = tmp_path / "EXECUTING.lock"
    held = {"pid": os.getppid(), "host": socket.gethostname(), "started": "earlier"}
    lock.write_text(json.dumps(held), encoding="utf-8")
    with pytest.raises(Refused, match=rf"pid {os.getppid()} on .*since earlier"):
        runlock.acquire(lock, "test run")
    assert json.loads(lock.read_text("utf-8")) == held


def test_another_hosts_lock_is_never_called_stale(tmp_path):
    lock = tmp_path / "EXECUTING.lock"
    other = {"pid": dead_pid(), "host": "elsewhere", "started": "earlier"}
    lock.write_text(json.dumps(other), encoding="utf-8")
    with pytest.raises(Refused, match="on elsewhere"):
        runlock.acquire(lock, "test run")


def test_release_leaves_a_lock_another_process_holds(tmp_path):
    lock = tmp_path / "EXECUTING.lock"
    lock.write_text(json.dumps({"pid": os.getppid()}), encoding="utf-8")
    runlock.release(lock)
    assert lock.exists()


def test_alive_tells_a_running_process_from_an_ended_one():
    assert runlock.alive(os.getpid())
    assert not runlock.alive(dead_pid())
    assert not runlock.alive(0)


def test_terminable_turns_a_stop_signal_into_an_unwinding_exit():
    before = signal.getsignal(signal.SIGTERM)
    with pytest.raises(SystemExit), runlock.terminable():
        signal.getsignal(signal.SIGTERM)(signal.SIGTERM, None)
    assert signal.getsignal(signal.SIGTERM) == before
