"""Terminal editing for the command prompt."""

import os
import pty
import select
import subprocess
import sys
import time

import pexpect
import pytest


@pytest.mark.skipif(sys.platform == "win32", reason="requires a POSIX PTY")
@pytest.mark.parametrize(
    ("keys", "expected"),
    [
        ("\x1b[A\x1b[DX\x1b[CY\r", "echo abXcY"),
        ("\x1b[A\x1b[A\r", "echo xyz"),
        ("\x1b[A\x1b[A\x1b[B\r", "echo abc"),
    ],
)
def test_preview_history_and_cursor_keys(keys, expected):
    code = (
        "from actionspath.cli import get_command_input; "
        "print('RESULT:' + repr(get_command_input(['echo abc', 'echo xyz'])))"
    )
    child = pexpect.spawn(
        sys.executable, ["-c", code], encoding="utf-8", timeout=10,
        env={**os.environ, "TERM": "xterm", "ACTIONSPATH_NO_UPDATE": "1"},
    )
    try:
        child.expect(r"\$")
        child.send(keys)
        child.expect("RESULT:'([^']*)'")
        assert child.match.group(1) == expected
        child.expect(pexpect.EOF)
    finally:
        child.close()


@pytest.mark.skipif(sys.platform == "win32", reason="requires a POSIX PTY")
def test_arrow_editing_when_stdin_is_redirected():
    master, slave = pty.openpty()
    code = (
        "from actionspath.cli import get_command_input; "
        "print('RESULT:' + repr(get_command_input(['echo abc'])), flush=True)"
    )
    process = subprocess.Popen(
        [sys.executable, "-c", code], stdin=subprocess.PIPE,
        stdout=slave, stderr=slave,
        env={**os.environ, "TERM": "dumb", "ACTIONSPATH_NO_UPDATE": "1"},
    )
    os.close(slave)
    output = bytearray()
    try:
        deadline = time.monotonic() + 10
        while b"$" not in output and time.monotonic() < deadline:
            if select.select([master], [], [], 0.1)[0]:
                output.extend(os.read(master, 4096))
        assert b"$" in output
        os.write(master, b"\x1b[A\x1b[DX\r")
        while b"RESULT:" not in output and time.monotonic() < deadline:
            if select.select([master], [], [], 0.1)[0]:
                output.extend(os.read(master, 4096))
        assert b"RESULT:'echo abXc'" in output
    finally:
        if process.poll() is None:
            process.terminate()
        process.wait(timeout=5)
        os.close(master)
        process.stdin.close()
