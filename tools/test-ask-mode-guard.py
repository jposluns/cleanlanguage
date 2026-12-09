#!/usr/bin/env python3
"""Behaviour tests for .claude/hooks/ask_mode_guard.py, the repository AskUserQuestion guard.

Each behaviour case runs the guard in a subprocess with python3 -I, passes it a mode file path
through the test-only --mode-file argument, since CI has no /opt/orch-operator, and asserts the exit
code and the verdict the guard prints. Every behaviour case but 1 puts that path under a temporary
directory and sets up what it leads to, or its absence, except that in the 2 owner rename cases it
can lead to a file outside that directory, as described below; the device case uses a path below
/dev/null, since only root can create a device node. The directory that holds the mode file is a
real directory with mode 0755 unless a case sets up another state there. Most cases run the guard
as a script; 7 cases load it as a module in that subprocess and inject a fault before they call
its main function: a read that fails after the open, and, for each of the type, owner and write
checks, 1 case where the file opened is not the one the mode file's path led to before the guard
called os.open, and 1 case where it is not the one the path leads to just after the open; renames
inside the wrapped os.open set up both. The owner rename cases rename a symlink above the
directory that holds the mode file, since the guard requires that directory itself to be a real
directory. The files a case creates belong to the uid running the tests, so every case passes that
uid through the test-only --expect-owner-uid argument, except the 2 cases that pass another uid or
none to test the expected owner. The owner rename cases need a readable file that another uid owns:
run as root, they create one and give it to uid 65534; otherwise they use the first suitable file
among /etc/passwd, /etc/group, /etc/hosts and the Python interpreter, and skip when none is
suitable. A missing guard fails every behaviour case rather than skipping it, so an absent file
cannot read as a green run. Every deny must carry the complete record-and-continue instruction, and
1 case checks that the vendored orch_ask_guard words that instruction the same way. Because the
behaviour cases bypass the guard's production mode file, 1 case loads the guard without running it
and checks the mode file and owner uid it uses when it receives no argument. Another case reads only
.claude/settings.json and checks every hook, under every event and matcher, whose definition names
ask_mode_guard: exactly 1 must, as the AskUserQuestion entry, with neither test-only argument.
The 2 Unix socket cases make their socket file through make_socket_file, a helper that binds the
final name from inside the socket's parent folder in a short-lived child process, so the depth of
the temporary directory does not matter and the test process never changes its own working
folder; there is no restore step whose failure could strand the run or end the process. The child
closes its socket and its folder descriptor explicitly before it writes its report, and
read_bind_report accepts only a well-formed report: 1 JSON line on stdout and nothing else,
nothing on stderr, the exact fields and field types of its step, and the exit status that the step
requires. The cases require that lstat finds a socket before they run the guard. They skip only
where the OS refuses to create or bind a Unix socket, with an errno in REFUSAL_ERRNOS, as a
well-formed report says. Every other fault errors the case: a well-formed create or bind failure
report whose errno is not in REFUSAL_ERRNOS, or is null, is an OSError that bind_or_skip raises,
and a fault of the child's folder work, of a close, of its spawn or of its report, any output on
stderr, and a reported success that left no socket, is a RuntimeError. The deep case fails on any
skip whose cause is no such refusal. The plain run names no skipped case, so a verbose run is
what shows which case skipped.
The helper and its skip policy, bind_or_skip, have cases of their own in BindSocketAt, which run no
guard; among them, test_bind_child_faults_raise_runtime_error runs the helper with child programs
that write malformed or faulty reports, including a boolean errno, a missing message, garbage
before a valid report, stdout that is not valid UTF-8, output on stderr and a close that fails
before the report or at exit, each after a refusal, and a reported success that left no node or a
regular file in place of the socket, and requires RuntimeError for each, with no real socket, so
it runs on every runner that can spawn the child. StrictTearDown requires that a fixture the shared
teardown cannot remove errors its case, and SetUpFailure requires that a fault in the shared setUp
removes the fixture, since no tearDown runs then.

Usage: python3 -I tools/test-ask-mode-guard.py
"""
import ast
import errno
import json
import os
import posix
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
GUARD = REPO_ROOT / ".claude" / "hooks" / "ask_mode_guard.py"
SETTINGS = REPO_ROOT / ".claude" / "settings.json"
VENDORED_HOOKS = (REPO_ROOT / "plugin" / "aiqt-guardrails-hooks" / "hooks" / "scripts"
                  / "aiqt_hooks.py")
REGISTERED_COMMAND = "python3 -I \"$CLAUDE_PROJECT_DIR/.claude/hooks/ask_mode_guard.py\""
GUARD_NAME = "ask_mode_guard"
MAX_BYTES = 4096

# What the registered guard reads and expects, since the registration passes no argument.
PRODUCTION_MODE_FILE = "/opt/orch-operator/operating-mode"
PRODUCTION_OWNER_UID = 0

# The whole instruction, so a deny that keeps only its opening words fails.
RECORD_AND_CONTINUE = (
    "RECORD the decision as pending (the registry's pending-decisions surface) with your "
    "recommended option and rationale, then CONTINUE with the next authorized independent item. "
    "If the decision sits at the human-oversight threshold (high-consequence, irreversible, or "
    "outward-facing), record it and HOLD that item; the hold never licenses acting without the "
    "answer.")

# The whole warning for a legacy "attended" record, so a change to its wording fails.
LEGACY_WARNING = ('Repository guard: {} holds the legacy mode "attended", read as '
                  'attended-autonomous; AskUserQuestion allowed. The operator runs `orchmod aa` '
                  'to rewrite the record as attended-autonomous.')

# Loads the guard as a module, which does not run main, and prints what parse_args returns for no
# argument together with the two constants behind it. The -B flag keeps the import from writing
# bytecode under .claude/hooks.
DEFAULTS_PROBE = (
    "import importlib.util, json, sys\n"
    "spec = importlib.util.spec_from_file_location('ask_mode_guard', sys.argv[1])\n"
    "guard = importlib.util.module_from_spec(spec)\n"
    "spec.loader.exec_module(guard)\n"
    "mode_file, owner = guard.parse_args([])\n"
    "print(json.dumps({'parse_args': [mode_file, owner], 'MODE_FILE': guard.MODE_FILE,\n"
    "                  'EXPECTED_OWNER_UID': guard.EXPECTED_OWNER_UID}))\n")

# The start of each fault probe: load the guard as a module from sys.argv[1], which does not run main.
LOAD_GUARD = (
    "import errno, importlib.util, os, sys\n"
    "spec = importlib.util.spec_from_file_location('ask_mode_guard', sys.argv[1])\n"
    "guard = importlib.util.module_from_spec(spec)\n"
    "spec.loader.exec_module(guard)\n")

# Makes every os.read raise EIO, then runs main on the remaining arguments. The suite has no way to
# make a read of a regular temporary file fail once its open has succeeded, so the probe injects the
# error. main reads the payload through sys.stdin.buffer, not os.read, so only the guard's read of
# the mode file meets the fault.
READ_ERROR_PROBE = LOAD_GUARD + (
    "def failing_read(fd, length):\n"
    "    raise OSError(errno.EIO, os.strerror(errno.EIO))\n"
    "os.read = failing_read\n"
    "sys.exit(guard.main(sys.argv[2:]))\n")

# Wraps os.open so that the entry at sys.argv[3] is renamed over the path sys.argv[4] just before the
# open, when sys.argv[2] is "before", or just after it, when it is "after"; when it is "around",
# sys.argv[3] is renamed over sys.argv[4] just before the open and sys.argv[5] over sys.argv[6] just
# after it. It then runs main on the remaining arguments. The guard opens only the mode file, so the
# renames happen once. A check that looks at the path instead of the open descriptor, on the side of
# the open where the renames leave a file that passes it, then judges a file other than the one the
# guard reads.
SWAP_PROBE = LOAD_GUARD + (
    "when = sys.argv[2]\n"
    "count = 4 if when == 'around' else 2\n"
    "paths = sys.argv[3:3 + count]\n"
    "real_open = os.open\n"
    "def open_with_swap(path, flags, *rest):\n"
    "    if when in ('before', 'around'):\n"
    "        os.rename(paths[0], paths[1])\n"
    "    fd = real_open(path, flags, *rest)\n"
    "    if when == 'after':\n"
    "        os.rename(paths[0], paths[1])\n"
    "    if when == 'around':\n"
    "        os.rename(paths[2], paths[3])\n"
    "    return fd\n"
    "os.open = open_with_swap\n"
    "sys.exit(guard.main(sys.argv[3 + count:]))\n")

# The shape of the host record: a JSON object whose "mode" decides, with members whose values do not.
# The host's only writer, orch-set-mode, run through orchmod, writes exactly 2 values:
# "attended-autonomous" (orchmod aa) and "unattended" (orchmod ua). "attended" is not one of them:
# it is the legacy value, which the guard reads as attended-autonomous with 1 warning.
UNATTENDED_LINE = ('{"mode": "unattended", "phase": "dispatch", "set_by": "orch-operator", '
                   '"set_at": "2026-11-07T00:00:00Z"}\n')
ATTENDED_AUTONOMOUS_LINE = UNATTENDED_LINE.replace('"unattended"', '"attended-autonomous"')
ATTENDED_LINE = UNATTENDED_LINE.replace('"unattended"', '"attended"')
ASK = {"tool_name": "AskUserQuestion", "session_id": "s1", "tool_use_id": "tu1",
       "tool_input": {"questions": [{"question": "Which option?"}]}}

# The open fails with ELOOP both for a symlink at the mode file and for a loop in a directory above
# it, so every case that reaches that error requires the cause that is true of both.
SYMLINK_CAUSE = "is a symlink, or its path holds a symlink loop or too many symlinks"

# The errors with which the OS refuses a Unix socket: the run lacks the
# privilege (EPERM, EACCES), or the file system or the kernel does not
# support it (EOPNOTSUPP, ENOSYS). bind_or_skip skips only on these.
REFUSAL_ERRNOS = frozenset({errno.EPERM, errno.EACCES, errno.EOPNOTSUPP, errno.ENOSYS})


# The child program behind make_socket_file. It opens the parent folder of the socket with
# O_NOFOLLOW, enters it with fchdir, creates the socket and binds the final name, so only the
# child's own working folder ever changes and the address it binds is the final name alone. It
# stops at the first step that fails (folder, create or bind). It then closes the socket and the
# folder descriptor it opened, explicitly and in that order, and only after that writes its
# report; the first close that fails replaces the step with close and its error, even after a
# failed bind. The report is exactly 1 JSON line on stdout: the step done alone, with exit status
# 0, or the step that failed with its errno (null where the error carries none) and its message,
# with exit status 1. The child writes nothing to stderr itself, so anything there, such as a
# traceback from an exit handler, is a fault.
BIND_CHILD = (
    "import json, os, socket, sys\n"
    "step, error, folder, listener = 'done', None, None, None\n"
    "try:\n"
    "    folder = os.open(sys.argv[1], os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)\n"
    "    os.fchdir(folder)\n"
    "except OSError as caught:\n"
    "    step, error = 'folder', caught\n"
    "if error is None:\n"
    "    try:\n"
    "        listener = socket.socket(socket.AF_UNIX)\n"
    "    except OSError as caught:\n"
    "        step, error = 'create', caught\n"
    "if error is None:\n"
    "    try:\n"
    "        listener.bind(os.fsencode(sys.argv[2]))\n"
    "    except OSError as caught:\n"
    "        step, error = 'bind', caught\n"
    "closes = []\n"
    "if listener is not None:\n"
    "    closes.append(listener.close)\n"
    "if folder is not None:\n"
    "    closes.append(lambda: os.close(folder))\n"
    "for close in closes:\n"
    "    try:\n"
    "        close()\n"
    "    except OSError as caught:\n"
    "        if step != 'close':\n"
    "            step, error = 'close', caught\n"
    "payload = {'step': step}\n"
    "if error is not None:\n"
    "    payload['errno'] = error.errno\n"
    "    payload['message'] = error.strerror or str(error)\n"
    "sys.stdout.write(json.dumps(payload) + '\\n')\n"
    "sys.stdout.flush()\n"
    "sys.exit(0 if error is None else 1)\n")
# The exit status that the bind child must give with each step it can report.
REPORT_STATUS = {"done": 0, "folder": 1, "create": 1, "bind": 1, "close": 1}


def read_bind_report(path: Path, status: int, stdout: bytes, stderr: bytes) -> None:
    """Read the report of the bind child for ``path`` from its exit status and its raw output,
    and accept only a well-formed report: nothing on stderr; stdout valid UTF-8 holding exactly
    1 line, ended by LF, and nothing else; that line a bare JSON object with no repeated key and
    exactly the fields its step requires, which for done is step alone and for every other step
    is step, errno and message; step a string naming 1 of the steps in REPORT_STATUS; errno an
    int that is not a bool, or null where the error carried none; message a string; and the exit
    status that REPORT_STATUS gives the step, so a child that ended on a signal never matches.
    Any violation is raised as RuntimeError naming the fault, never as OSError, so no refusal
    policy can skip it; that includes a line that json.loads meets with RecursionError, nested
    too deeply to parse, which is raised as RuntimeError itself, not as that subclass. A
    well-formed report of a failed create or bind is raised as OSError, with the reported errno
    where there is one, whether or not that errno is a refusal, and is the only OSError raised
    here; a well-formed report of a failed folder step or close is raised as RuntimeError, and
    done returns None."""
    def fault(what):
        return RuntimeError(f"the bind child for {path} {what}; exit status {status}, "
                            f"stdout {stdout!r}, stderr {stderr!r}")

    def unique(pairs):
        keys = [key for key, _ in pairs]
        if len(set(keys)) != len(keys):
            raise ValueError(f"repeated key among {keys}")
        return dict(pairs)

    if stderr:
        raise fault("wrote to stderr")
    try:
        text = stdout.decode("utf-8")
    except UnicodeDecodeError as error:
        raise fault(f"wrote stdout that is not valid UTF-8 ({error})") from error
    lines = text.split("\n")
    if len(lines) != 2 or lines[1]:
        raise fault("did not write exactly 1 report line ended by LF and nothing else")
    line = lines[0]
    if not (line.startswith("{") and line.endswith("}")):
        raise fault("wrote a report line that is not a bare JSON object")
    try:
        report = json.loads(line, object_pairs_hook=unique)
    except (ValueError, RecursionError) as error:
        raise fault(f"wrote a report line that is not valid JSON or is nested too deeply to "
                    f"parse ({error})") from error
    if not isinstance(report, dict):
        raise fault("wrote a report line that is not a JSON object")
    step = report.get("step")
    if not isinstance(step, str) or step not in REPORT_STATUS:
        raise fault(f"reported the step {step!r}, which is not 1 of {sorted(REPORT_STATUS)}")
    fields = ["step"] if step == "done" else ["errno", "message", "step"]
    if sorted(report) != fields:
        raise fault(f"reported the fields {sorted(report)} for the step {step}, not {fields}")
    number = report.get("errno")
    message = report.get("message")
    if step != "done":
        if number is not None and (isinstance(number, bool) or not isinstance(number, int)):
            raise fault(f"reported the errno {number!r}, which is neither an int that is not "
                        f"a bool nor null")
        if not isinstance(message, str):
            raise fault(f"reported the message {message!r}, which is not a string")
    if status != REPORT_STATUS[step]:
        raise fault(f"reported the step {step}, which requires exit status "
                    f"{REPORT_STATUS[step]}")
    if step in ("create", "bind"):
        if number is None:
            raise OSError(f"the bind child could not {step} a Unix socket at {path}: {message}")
        raise OSError(number, message, str(path))
    if step == "folder":
        raise fault(f"could not open or enter the parent folder: {message}")
    if step == "close":
        raise fault(f"could not close its socket or its folder descriptor: {message}")


def make_socket_file(path: Path, child: str = BIND_CHILD) -> None:
    """Make a Unix socket file at ``path`` by binding its final name from inside its parent
    folder in a short-lived child process that runs ``child``, so the address fits a socket
    address at any folder depth the file system itself accepts and the test process never
    changes its own working folder. Only the cases that inject a faulty child pass another
    program. There is no working folder to restore here and no descriptor of the child's to
    close: the child closes its socket and its folder descriptor itself before it reports, and
    the socket file stays at ``path`` for the caller's teardown to remove.

    Every fault reaches a caller as 1 of 2 error types. OSError comes only from a well-formed
    report of a failed create or bind, rebuilt by read_bind_report with the errno the child
    carried, so the caller's skip policy reads exactly the OS's answer to the socket.
    RuntimeError, which no refusal policy catches, comes from every other fault: a spawn that
    fails, including the ValueError of an argument that holds a NUL character, so a NUL-led
    name never reaches a child at all; a child that runs out of time; any report that
    read_bind_report does not accept, any output on stderr and any exit status that does not
    match the step, a signal included, even where the step is a refusal; a reported failure of
    the folder work (opening or entering the parent) or of a close; and a reported success that
    left no socket at ``path``, which this function requires with os.lstat before it returns.
    The child opens the parent with O_NOFOLLOW, so a symlink at the parent itself is refused
    there, not one higher up. bind can be refused by the parent's own mode, such as EACCES in a
    folder without write permission, which then reads as a refusal; the fixtures are fresh 0700
    and 0755 folders the tests themselves make. An empty name would bind in the Linux abstract
    namespace, and the os.lstat check would then find no socket at ``path``; the names in use
    are fixed literals."""
    command = [sys.executable, "-I", "-B", "-c", child, str(path.parent), path.name]
    try:
        ended = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True,
                               timeout=30)
    except (OSError, ValueError) as error:
        raise RuntimeError(f"cannot spawn the bind child for {path}: {error}") from error
    except subprocess.SubprocessError as error:
        raise RuntimeError(f"the bind child for {path} did not finish: {error}") from error
    read_bind_report(path, ended.returncode, ended.stdout, ended.stderr)
    try:
        found = stat.S_ISSOCK(os.lstat(path).st_mode)
    except OSError as error:
        raise RuntimeError(f"the bind child reported success, but {path} cannot be "
                           f"examined: {error}") from error
    if not found:
        raise RuntimeError(f"the bind child reported success, but no socket is at {path}")


def bind_or_skip(test: unittest.TestCase, path: Path, bind=None) -> None:
    """Make a Unix socket file at ``path`` through make_socket_file, or through ``bind`` where
    the policy case injects one. Where the OS refuses Unix sockets, with an OSError whose errno
    is in REFUSAL_ERRNOS, skip ``test``; raise any other error, so nothing else reads as a
    refusal. make_socket_file lets an OSError out only for a well-formed report that the child's
    creating of the socket or its bind failed, and raises RuntimeError for every other fault, so
    the skip reads exactly the OS's answer to the socket."""
    try:
        (bind or make_socket_file)(path)
    except OSError as error:
        if error.errno not in REFUSAL_ERRNOS:
            raise
        test.skipTest("cannot bind a Unix socket at {}: {}".format(path, error))


def fake_child(stdout: bytes, status: int, stderr: bytes = b"") -> str:
    """A child program for make_socket_file that writes ``stdout`` and ``stderr`` as raw bytes
    and exits with ``status``, standing for a bind child whose report is under test."""
    return ("import sys\n"
            f"sys.stdout.buffer.write({stdout!r})\n"
            f"sys.stderr.buffer.write({stderr!r})\n"
            f"sys.exit({status})\n")


def fake_socket(close: str) -> str:
    """A prelude for BIND_CHILD that replaces socket.socket with a socket whose bind is refused
    with EPERM and whose close runs the statement ``close``, so a refusal and a close fault can
    be staged on any runner, with no real socket."""
    return ("import errno, os, socket\n"
            "class FakeSocket:\n"
            "    def __init__(self, *args):\n"
            "        pass\n"
            "    def bind(self, address):\n"
            "        raise OSError(errno.EPERM, os.strerror(errno.EPERM))\n"
            "    def close(self):\n"
            f"        {close}\n"
            "socket.socket = FakeSocket\n")


# A well-formed report of a bind refused with EPERM.
REFUSAL_LINE = b'{"step": "bind", "errno": 1, "message": "Operation not permitted"}\n'
# The statement of a close that fails with EIO.
CLOSE_FAILS = "raise OSError(errno.EIO, os.strerror(errno.EIO))"
# Each faulty child that make_socket_file must raise as RuntimeError, with a fragment of the
# message that names the fault.
BIND_FAULTS = (
    ("a boolean errno",
     fake_child(b'{"step": "bind", "errno": true, "message": "m"}\n', 1), "the errno True,"),
    ("a missing message",
     fake_child(b'{"step": "bind", "errno": 1}\n', 1), "the fields ['errno', 'step']"),
    ("garbage before a valid report",
     fake_child(b"garbage\n" + REFUSAL_LINE, 1), "exactly 1 report line"),
    ("stdout that is not valid UTF-8",
     fake_child(b'{"step": "bind", "errno": 1, "message": "\xff"}\n', 1), "not valid UTF-8"),
    ("garbage after a valid report",
     fake_child(REFUSAL_LINE + b"garbage\n", 1), "exactly 1 report line"),
    ("a report without its LF", fake_child(REFUSAL_LINE[:-1], 1), "exactly 1 report line"),
    ("no report", fake_child(b"", 1), "exactly 1 report line"),
    ("a report led by a space", fake_child(b" " + REFUSAL_LINE, 1), "not a bare JSON object"),
    ("a report that is not JSON", fake_child(b"{step}\n", 1), "not valid JSON"),
    # An extra field nested 100000 brackets deep, which json.loads cannot parse and meets with
    # RecursionError. The child builds the line itself, so the program stays short.
    ("a report nested too deeply to parse",
     "import sys\n"
     "depth = 100000\n"
     "line = b'{\"step\": \"bind\", \"errno\": 1, \"message\": \"m\", \"extra\": '\n"
     "line += b'[' * depth + b']' * depth + b'}\\n'\n"
     "sys.stdout.buffer.write(line)\n"
     "sys.exit(1)\n", "nested too deeply to parse"),
    ("a repeated key",
     fake_child(b'{"step": "bind", "errno": 1, "message": "m", "errno": 1}\n', 1),
     "repeated key"),
    ("a step that is not a string",
     fake_child(b'{"step": 1, "errno": 1, "message": "m"}\n', 1), "the step 1,"),
    ("an unknown step",
     fake_child(b'{"step": "listen", "errno": 1, "message": "m"}\n', 1), "the step 'listen',"),
    ("a missing errno",
     fake_child(b'{"step": "bind", "message": "m"}\n', 1), "the fields ['message', 'step']"),
    ("an errno on done", fake_child(b'{"step": "done", "errno": null}\n', 0),
     "the fields ['errno', 'step']"),
    ("an unknown field",
     fake_child(b'{"step": "bind", "errno": 1, "message": "m", "extra": 0}\n', 1),
     "the fields ['errno', 'extra', 'message', 'step']"),
    ("a string errno",
     fake_child(b'{"step": "bind", "errno": "1", "message": "m"}\n', 1), "the errno '1',"),
    ("a float errno",
     fake_child(b'{"step": "bind", "errno": 1.0, "message": "m"}\n', 1), "the errno 1.0,"),
    ("a message that is not a string",
     fake_child(b'{"step": "bind", "errno": 1, "message": 5}\n', 1), "the message 5,"),
    ("a refusal with exit status 0", fake_child(REFUSAL_LINE, 0), "requires exit status 1"),
    ("a refusal with exit status 2", fake_child(REFUSAL_LINE, 2), "requires exit status 1"),
    ("done with exit status 1", fake_child(b'{"step": "done"}\n', 1), "requires exit status 0"),
    ("a refusal and then a signal",
     "import os, signal, sys\n"
     f"sys.stdout.buffer.write({REFUSAL_LINE!r})\n"
     "sys.stdout.flush()\n"
     "os.kill(os.getpid(), signal.SIGKILL)\n", "requires exit status 1"),
    ("a refusal with output on stderr", fake_child(REFUSAL_LINE, 1, b"warning\n"),
     "wrote to stderr"),
    ("done with output on stderr", fake_child(b'{"step": "done"}\n', 0, b"warning\n"),
     "wrote to stderr"),
    ("a reported folder failure",
     fake_child(b'{"step": "folder", "errno": 13, "message": "Permission denied"}\n', 1),
     "could not open or enter the parent folder"),
    ("a reported close failure",
     fake_child(b'{"step": "close", "errno": 5, "message": "Input/output error"}\n', 1),
     "could not close"),
    ("done that left no socket", fake_child(b'{"step": "done"}\n', 0), "cannot be examined"),
    ("a close error at exit after a refusal",
     "import atexit, errno, os\n"
     "def close_at_exit():\n"
     f"    {CLOSE_FAILS}\n"
     "atexit.register(close_at_exit)\n" + fake_socket("pass") + BIND_CHILD,
     "wrote to stderr"),
    ("a socket close error after a refusal", fake_socket(CLOSE_FAILS) + BIND_CHILD,
     "could not close"),
    ("a folder close error after a refusal",
     fake_socket("pass") + "def close_fails(fd):\n"
     f"    {CLOSE_FAILS}\n"
     "os.close = close_fails\n" + BIND_CHILD, "could not close"),
)
# A child that makes a regular file at the socket's path and reports done, so the os.lstat check
# of make_socket_file finds a node that is not a socket. The subtest that runs it removes the file.
REGULAR_FILE_CHILD = (
    "import os, sys\n"
    "path = os.path.join(sys.argv[1], sys.argv[2])\n"
    "os.close(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))\n"
    "sys.stdout.buffer.write(b'{\"step\": \"done\"}\\n')\n")
# A child that runs BIND_CHILD on the socket's name with .real appended and, only once that bind
# has succeeded, makes a symlink at the socket's own name that leads to the socket it bound, so
# os.stat of the path finds a socket and os.lstat finds a symlink. A refused create or bind
# arrives as BIND_CHILD reports it. The case that runs it removes both nodes.
SYMLINK_TO_SOCKET_CHILD = (
    "import os, sys\n"
    "name = sys.argv[2]\n"
    "sys.argv[2] = name + '.real'\n"
    "exit_with = sys.exit\n"
    "def finish(status):\n"
    "    if status == 0:\n"
    "        os.symlink(sys.argv[2], name)\n"
    "    exit_with(status)\n"
    "sys.exit = finish\n" + BIND_CHILD)
# Each well-formed create or bind failure report that make_socket_file must raise as OSError,
# with the reported errno, or with errno None where the report carries a null errno. The first 2
# carry a refusal errno; the third, with a null errno, is no refusal, and bind_or_skip raises it.
BIND_REFUSALS = (
    ("a bind refusal through BIND_CHILD", fake_socket("pass") + BIND_CHILD, errno.EPERM),
    ("a create refusal",
     fake_child(b'{"step": "create", "errno": 13, "message": "Permission denied"}\n', 1),
     errno.EACCES),
    ("a bind failure with no errno",
     fake_child(b'{"step": "bind", "errno": null, "message": "m"}\n', 1), None),
)


class AskModeGuard(unittest.TestCase):
    def setUp(self):
        if not GUARD.exists():
            self.fail("repository guard not found: {}".format(GUARD))
        self._tmp = Path(tempfile.mkdtemp(prefix="ask-mode-guard-"))
        try:
            self.host_dir = self._tmp / "orch-operator"
            self.host_dir.mkdir()
            # Set explicitly, whatever the umask, since the guard denies a group- or
            # other-writable host directory.
            os.chmod(self.host_dir, 0o755)
            self.mode_file = self.host_dir / "operating-mode"
        except BaseException:
            # unittest runs no tearDown when setUp fails, so the fixture is removed here, with
            # the same strict removal; SetUpFailure pins it.
            shutil.rmtree(self._tmp)
            raise

    def tearDown(self):
        # A removal error must reach unittest, as BindSocketAt.tearDown lets it, so no case can
        # pass while its fixture leaks; the 2 cases that narrow a folder mode widen it again in
        # their own finally, so the removal has nothing to heal.
        shutil.rmtree(self._tmp)

    # --- helpers -------------------------------------------------------------------------------------
    def write_mode(self, content, mode=0o644, path=None):
        """Write content (str or bytes) to the mode file with an explicit mode, whatever the umask."""
        path = path or self.mode_file
        data = content.encode("utf-8") if isinstance(content, str) else content
        path.write_bytes(data)
        os.chmod(path, mode)
        return path

    def run_guard(self, payload=ASK, mode_file=None, owner=None, extra=(), stdin=None):
        """Run the guard on payload with --mode-file and, unless owner is False, --expect-owner-uid."""
        args = [sys.executable, "-I", str(GUARD), "--mode-file", str(mode_file or self.mode_file)]
        if owner is not False:
            args += ["--expect-owner-uid", str(os.geteuid() if owner is None else owner)]
        args += list(extra)
        return subprocess.run(args, input=json.dumps(payload) if stdin is None else stdin,
                              capture_output=True, text=True, timeout=30)

    def run_probe(self, probe, probe_args=(), mode_file=None):
        """Run a fault probe on the guard for the AskUserQuestion payload, with probe_args, then
        --mode-file and --expect-owner-uid; -B keeps the import from writing bytecode."""
        args = [sys.executable, "-I", "-B", "-c", probe, str(GUARD)] + list(probe_args)
        args += ["--mode-file", str(mode_file or self.mode_file),
                 "--expect-owner-uid", str(os.geteuid())]
        return subprocess.run(args, input=json.dumps(ASK), capture_output=True, text=True, timeout=30)

    def run_swap(self, when, renames, mode_file=None):
        """Run the swap probe with renames, a sequence of (source, target) pairs: 1 pair for
        "before" or "after", 2 for "around"; fail unless every rename took place."""
        args = [when] + [str(path) for pair in renames for path in pair]
        result = self.run_probe(SWAP_PROBE, args, mode_file)
        for source, _target in renames:
            self.assertFalse(os.path.lexists(source), "the probe did not rename {}".format(source))
        return result

    def foreign_file(self):
        """A readable regular file that a uid other than the test's owns and that neither its group
        nor others can write, so that it passes the type and write checks and fails the owner check;
        skips the case without one. Run as root, it is an attended-autonomous record, so only the
        owner check refuses it. Run as another uid, it is a system file such as /etc/passwd or the
        Python interpreter, not a mode record, so a check on its content can refuse it too; the
        owner cases therefore require the owner cause."""
        if os.geteuid() == 0:
            foreign_dir = self._tmp / "foreign"
            foreign_dir.mkdir()
            path = self.write_mode(ATTENDED_AUTONOMOUS_LINE, path=foreign_dir / "operating-mode")
            os.chown(path, 65534, -1)
            return path
        for candidate in ("/etc/passwd", "/etc/group", "/etc/hosts", sys.executable):
            path = Path(os.path.realpath(candidate))
            try:
                info = path.lstat()
            except OSError:
                continue
            if (stat.S_ISREG(info.st_mode) and info.st_uid != os.geteuid()
                    and not info.st_mode & (stat.S_IWGRP | stat.S_IWOTH)
                    and os.access(path, os.R_OK)):
                return path
        self.skipTest("no readable file that another uid owns, for the owner check")

    def assert_allows_silently(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "", result.stdout)

    def assert_allows_with_legacy_warning(self, result):
        """An allow with no permissionDecision whose only output is 1 line: the legacy warning."""
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(result.stdout.splitlines()), 1, result.stdout)
        self.assertEqual(json.loads(result.stdout),
                         {"systemMessage": LEGACY_WARNING.format(self.mode_file)})

    def assert_denies(self, result, cause):
        """A PreToolUse deny on exit 0 whose reason and banner both name cause."""
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotEqual(result.stdout.strip(), "", "expected a deny verdict, got no output")
        out = json.loads(result.stdout)
        specific = out["hookSpecificOutput"]
        self.assertEqual(specific["hookEventName"], "PreToolUse")
        self.assertEqual(specific["permissionDecision"], "deny")
        self.assertIn(cause, specific["permissionDecisionReason"])
        self.assertIn(cause, out["systemMessage"])
        # Every deny carries the vendored instruction, so an agent meets one instruction whichever
        # guard denies first.
        self.assertIn(RECORD_AND_CONTINUE, specific["permissionDecisionReason"])
        return specific["permissionDecisionReason"]

    # --- what a valid record decides: the writer's 2 values, the legacy "attended", and other tools
    def test_unattended_record_denies(self):
        self.write_mode(UNATTENDED_LINE)
        reason = self.assert_denies(self.run_guard(), "unattended")
        self.assertIn(RECORD_AND_CONTINUE, reason)
        # Of the denies for a "mode" value, only the unattended reason tells the operator how to
        # take over; the deny for any other value also contains "unattended", so the substring
        # above cannot tell the 2 apart. The file is root-owned and orch-set-mode is its only
        # writer, so the remedy is orchmod.
        self.assertIn("is unattended", reason)
        self.assertIn("the operator runs `orchmod aa`", reason)
        self.assertNotIn("sets \"mode\"", reason)

    def test_attended_autonomous_record_allows_silently(self):
        self.write_mode(ATTENDED_AUTONOMOUS_LINE)
        self.assert_allows_silently(self.run_guard())

    def test_legacy_attended_record_allows_with_one_warning(self):
        # The writer does not write "attended", the legacy value; the guard reads it as
        # attended-autonomous, never as unattended, and prints the whole warning.
        self.write_mode(ATTENDED_LINE)
        self.assert_allows_with_legacy_warning(self.run_guard())

    def test_other_tool_allows_silently_even_when_unattended(self):
        self.write_mode(UNATTENDED_LINE)
        payload = dict(ASK, tool_name="Bash", tool_input={"command": "true"})
        self.assert_allows_silently(self.run_guard(payload))

    def test_members_other_than_mode_do_not_decide(self):
        # With content that passes the whole-content checks, other members, their values, or their
        # absence leave an attended-autonomous record allowed, an unattended record denied, and a
        # legacy attended record allowed with the warning.
        for name, members in (("mode alone", {}),
                              ("other values", {"phase": "maintenance", "set_by": None, "set_at": 0}),
                              ("a nested mode", {"extra": {"mode": "unattended"}})):
            with self.subTest(record=name, mode="attended-autonomous"):
                self.write_mode(json.dumps(dict({"mode": "attended-autonomous"}, **members)) + "\n")
                self.assert_allows_silently(self.run_guard())
            with self.subTest(record=name, mode="unattended"):
                self.write_mode(json.dumps(dict({"mode": "unattended"}, **members)) + "\n")
                self.assert_denies(self.run_guard(), "is unattended")
            with self.subTest(record=name, mode="attended"):
                self.write_mode(json.dumps(dict({"mode": "attended"}, **members)) + "\n")
                self.assert_allows_with_legacy_warning(self.run_guard())

    # --- where the file is, and what it is -----------------------------------------------------------
    def test_absent_host_directory_denies(self):
        # Removing the root-owned host directory must not disarm the guard, so its absence denies.
        host_dir = self._tmp / "no-such-dir"
        cause = "{} is absent, so this host declares no operating-mode".format(host_dir)
        reason = self.assert_denies(self.run_guard(mode_file=host_dir / "operating-mode"), cause)
        self.assertIn("the operator creates {}, owned by root, writable by neither its group nor "
                      "others, and searchable by the session's user, for example with mode 0755, "
                      "runs `orchmod aa`, which sets the host operating-mode to attended-autonomous, "
                      "and lets the session's user read the mode file in it; then "
                      "re-issue.".format(host_dir), reason)

    def test_host_directory_that_cannot_be_checked_denies(self):
        # lstat failing for a reason other than absence, here a parent directory without search
        # permission, must deny naming that failure rather than an absent directory.
        if os.geteuid() == 0:
            self.skipTest("root searches a mode 600 directory, so this case needs a uid other than 0")
        self.write_mode(ATTENDED_AUTONOMOUS_LINE)
        os.chmod(self._tmp, 0o600)
        try:
            result = self.run_guard()
        finally:
            os.chmod(self._tmp, 0o700)
        self.assert_denies(result, "cannot be checked")

    def test_path_component_that_is_a_file_denies(self):
        # A regular file above the host directory makes lstat fail with ENOTDIR, which is not
        # absence, so it must deny naming that error rather than an absent directory.
        blocker = self.write_mode(ATTENDED_AUTONOMOUS_LINE, path=self._tmp / "blocker")
        result = self.run_guard(mode_file=blocker / "orch-operator" / "operating-mode")
        self.assert_denies(result, "cannot be checked: {}".format(os.strerror(errno.ENOTDIR)))

    def test_regular_file_at_the_host_directory_denies(self):
        # lstat finds the file, so the host directory is present but not a directory.
        self.host_dir.rmdir()
        self.write_mode(ATTENDED_AUTONOMOUS_LINE, path=self.host_dir)
        self.assert_denies(self.run_guard(), "{} is not a directory".format(self.host_dir))

    def test_dangling_symlink_at_the_host_directory_denies(self):
        # lstat does not follow the link, so the host directory is present and is a symlink; a
        # check that followed it would read the directory as absent and name that cause.
        self.host_dir.rmdir()
        self.host_dir.symlink_to(self._tmp / "no-such-dir")
        self.assert_denies(self.run_guard(), "{} is a symlink".format(self.host_dir))

    def test_symlink_loop_at_the_host_directory_denies(self):
        # lstat does not follow the loop, so the host directory is present and is a symlink.
        self.host_dir.rmdir()
        self.host_dir.symlink_to(self.host_dir)
        self.assert_denies(self.run_guard(), "{} is a symlink".format(self.host_dir))

    def test_symlink_to_a_directory_at_the_host_directory_denies(self):
        # Whoever controls a symlink at the host directory chooses the record the guard reads, so
        # the guard denies it even when it leads to a real directory with an attended-autonomous
        # or legacy record that passes every check on the file.
        real_dir = self._tmp / "real-dir"
        real_dir.mkdir()
        os.chmod(real_dir, 0o755)
        self.host_dir.rmdir()
        self.host_dir.symlink_to(real_dir)
        for mode, line in (("attended-autonomous", ATTENDED_AUTONOMOUS_LINE),
                           ("attended", ATTENDED_LINE)):
            with self.subTest(mode=mode):
                self.write_mode(line, path=real_dir / "operating-mode")
                self.assert_denies(self.run_guard(), "{} is a symlink".format(self.host_dir))

    def test_host_directory_owned_by_another_uid_denies(self):
        # The test cannot give a directory to another uid without root, so it expects another
        # owner instead. The cause must name the host directory: the mode file, owned by the same
        # uid, would fail the file's owner check too, so only a cause that names the directory
        # shows that the directory's owner check ran. The owner rename cases below test the file's
        # owner check.
        self.write_mode(ATTENDED_AUTONOMOUS_LINE)
        other = os.geteuid() + 1
        self.assert_denies(self.run_guard(owner=other), "{} is owned by uid {}, not uid {}".format(
            self.host_dir, os.geteuid(), other))

    def test_group_writable_host_directory_denies(self):
        # Someone who can write the host directory can replace the mode file in it.
        self.write_mode(ATTENDED_AUTONOMOUS_LINE)
        os.chmod(self.host_dir, 0o775)
        self.assert_denies(self.run_guard(), "{} is writable by group".format(self.host_dir))

    def test_other_writable_host_directory_denies(self):
        self.write_mode(ATTENDED_AUTONOMOUS_LINE)
        os.chmod(self.host_dir, 0o757)
        self.assert_denies(self.run_guard(), "{} is writable by others".format(self.host_dir))

    def test_fifo_at_the_host_directory_denies(self):
        # lstat finds the FIFO, so the host directory is present but not a directory; a check that
        # read a host directory that is not a directory as absent would name the wrong cause.
        self.host_dir.rmdir()
        os.mkfifo(self.host_dir)
        self.assert_denies(self.run_guard(), "{} is not a directory".format(self.host_dir))

    def test_socket_at_the_host_directory_denies(self):
        # As for the FIFO: lstat finds the socket, which is not a directory. The socket file is
        # made by a short-lived child process that binds the final name from inside its parent
        # folder, so the depth of TMPDIR does not matter and this process never changes its
        # working folder. Where the OS refuses Unix sockets, with a refusal errno from creating
        # the socket or from bind in the child, the case cannot set up the state it tests, so it
        # skips, naming the error; any other error is raised, so the case errors: the OSError of
        # a well-formed create or bind failure report whose errno is not a refusal or is null,
        # and the RuntimeError that the helper raises for every fault but a well-formed create
        # or bind failure report. It runs wherever the bind succeeds. The guard denies any host
        # directory that is not a directory, so the case also requires that lstat finds a socket
        # before it runs the guard. Nothing stays open here: the socket file alone carries the
        # fixture, and tearDown removes it.
        self.host_dir.rmdir()
        bind_or_skip(self, self.host_dir)
        self.assertTrue(stat.S_ISSOCK(os.lstat(self.host_dir).st_mode),
                        "the fixture at {} is not a socket".format(self.host_dir))
        self.assert_denies(self.run_guard(), "{} is not a directory".format(self.host_dir))

    def test_socket_at_a_deep_host_directory_denies(self):
        # The socket case again, with the host directory at a path of at least 200 bytes, longer
        # than a socket address holds, so a bind at the absolute path cannot succeed there. The
        # case may skip only where the OS refuses Unix sockets: a skip whose cause, the exception
        # it was raised while handling, is not an OSError carrying 1 of the 4 refusal errnos named
        # here, fails. The errno free OSError of an absolute bind at this depth is no refusal, so
        # the case fails or errors against an absolute bind on every runner that can create a
        # socket: it fails where that OSError leads to a skip, and errors where it is raised, as
        # bind_or_skip raises it.
        # A skip policy wider than the refusal errnos alone does not fail it: where the bind
        # succeeds nothing skips, and where the OS refuses the bind the skip still carries a
        # refusal cause; test_bind_or_skip_skips_only_on_refusal is what fails against that
        # widening.
        deep = self._tmp / ("d" * 60) / ("e" * 60) / ("f" * 60)
        deep.mkdir(parents=True)
        self.host_dir = deep / "orch-operator"
        self.host_dir.mkdir()
        os.chmod(self.host_dir, 0o755)
        self.mode_file = self.host_dir / "operating-mode"
        self.assertGreaterEqual(len(os.fsencode(self.host_dir)), 200)
        refusals = {errno.EPERM, errno.EACCES, errno.EOPNOTSUPP, errno.ENOSYS}
        try:
            self.test_socket_at_the_host_directory_denies()
        except unittest.SkipTest as skip:
            cause = skip.__context__
            if not (isinstance(cause, OSError) and cause.errno in refusals):
                self.fail("the socket case skipped at a deep host directory with the cause {!r}: "
                          "{}".format(cause, skip))
            raise

    def test_device_at_the_host_directory_denies(self):
        # Only root can create a device node, so the case puts the mode file below /dev/null, a
        # character device every Linux host has: lstat finds it, and it is not a directory.
        # Where lstat cannot examine /dev/null, as where the environment does not provide it, the
        # case cannot set up the state it tests, so it skips, naming the error; it also skips where
        # /dev/null is not a character device, and it runs wherever /dev/null is one.
        device = Path("/dev/null")
        try:
            device_mode = device.lstat().st_mode
        except OSError as error:
            self.skipTest("cannot examine /dev/null: {}".format(error))
        if not stat.S_ISCHR(device_mode):
            self.skipTest("/dev/null is not a character device on this host")
        self.assert_denies(self.run_guard(mode_file=device / "operating-mode"),
                           "{} is not a directory".format(device))

    def test_symlink_to_a_file_at_the_host_directory_denies(self):
        # lstat does not follow the link, so the host directory is present and is a symlink, and
        # the attended-autonomous file it leads to never decides.
        target = self.write_mode(ATTENDED_AUTONOMOUS_LINE, path=self._tmp / "real-file")
        self.host_dir.rmdir()
        self.host_dir.symlink_to(target)
        self.assert_denies(self.run_guard(), "{} is a symlink".format(self.host_dir))

    def test_symlink_loop_above_the_host_directory_denies(self):
        # Here lstat itself meets the loop and fails with ELOOP, which is not absence, so it must
        # deny naming that error rather than an absent directory.
        loop = self._tmp / "loop"
        loop.symlink_to(loop)
        result = self.run_guard(mode_file=loop / "orch-operator" / "operating-mode")
        self.assert_denies(result, "cannot be checked: {}".format(os.strerror(errno.ELOOP)))

    def test_host_directory_that_cannot_be_searched_denies(self):
        # lstat of the directory succeeds, since its parent can be searched, and the open of the
        # mode file inside it fails with EACCES, which must deny even over an attended-autonomous
        # record.
        if os.geteuid() == 0:
            self.skipTest("root searches a mode 600 directory, so this case needs a uid other than 0")
        self.write_mode(ATTENDED_AUTONOMOUS_LINE)
        os.chmod(self.host_dir, 0o600)
        try:
            result = self.run_guard()
        finally:
            os.chmod(self.host_dir, 0o700)
        self.assert_denies(result, "is unreadable: {}".format(os.strerror(errno.EACCES)))

    def test_missing_file_with_directory_present_denies(self):
        self.assert_denies(self.run_guard(), "is missing")

    def test_symlink_to_attended_autonomous_file_denies(self):
        target = self.write_mode(ATTENDED_AUTONOMOUS_LINE, path=self._tmp / "real-mode")
        self.mode_file.symlink_to(target)
        self.assert_denies(self.run_guard(), SYMLINK_CAUSE)

    def test_dangling_symlink_at_the_mode_file_denies(self):
        # O_NOFOLLOW refuses the link itself, so a link to nothing is a symlink, not a missing file.
        self.mode_file.symlink_to(self._tmp / "no-such-file")
        self.assert_denies(self.run_guard(), SYMLINK_CAUSE)

    def test_fifo_denies_without_hanging(self):
        os.mkfifo(self.mode_file)
        self.assert_denies(self.run_guard(), "not a regular file")

    def test_directory_at_the_path_denies(self):
        self.mode_file.mkdir()
        self.assert_denies(self.run_guard(), "not a regular file")

    def test_unreadable_file_denies(self):
        if os.geteuid() == 0:
            self.skipTest("root reads a mode 000 file, so this case needs a uid other than 0")
        self.write_mode(ATTENDED_AUTONOMOUS_LINE, mode=0o000)
        self.assert_denies(self.run_guard(), "unreadable")

    def test_read_error_after_open_denies(self):
        # The file opens and passes its checks, then the read fails: that must deny, naming the
        # error, rather than read as an attended-autonomous record.
        self.write_mode(ATTENDED_AUTONOMOUS_LINE)
        self.assert_denies(self.run_probe(READ_ERROR_PROBE),
                           "is unreadable: {}".format(os.strerror(errno.EIO)))

    # --- who owns the file and who can write it ------------------------------------------------------
    def test_default_expects_root_owner(self):
        # Without the test-only argument the guard expects uid 0, as the production registration
        # does; run as another uid, it denies, and the host directory's owner check, which runs
        # first, names the test's uid as the owner.
        self.write_mode(ATTENDED_AUTONOMOUS_LINE)
        result = self.run_guard(owner=False)
        if os.geteuid() == 0:
            self.assert_allows_silently(result)
        else:
            self.assert_denies(result, "owned by uid {}, not uid 0".format(os.geteuid()))

    def test_group_writable_file_denies(self):
        self.write_mode(ATTENDED_AUTONOMOUS_LINE, mode=0o664)
        self.assert_denies(self.run_guard(), "writable by group")

    def test_other_writable_file_denies(self):
        self.write_mode(ATTENDED_AUTONOMOUS_LINE, mode=0o646)
        self.assert_denies(self.run_guard(), "writable by others")

    def test_checks_judge_the_opened_file_not_its_path(self):
        # The opened file is group-writable; the file renamed over its path just after the open is
        # not. The guard denies on group write only if its write check does not look at the path
        # after the open; the cases below cover a look before the open and the other checks.
        self.write_mode(ATTENDED_AUTONOMOUS_LINE, mode=0o664)
        replacement = self.write_mode(ATTENDED_AUTONOMOUS_LINE, path=self.host_dir / "replacement")
        self.assert_denies(self.run_swap("after", [(replacement, self.mode_file)]),
                           "writable by group")

    def test_write_check_judges_the_opened_file_not_an_earlier_look(self):
        # The file at the path before the open passes every check; the group-writable file renamed
        # over it just before the open is the one opened. The guard denies on group write only if
        # its write check does not rely on a look at the path before the open.
        self.write_mode(ATTENDED_AUTONOMOUS_LINE)
        replacement = self.write_mode(ATTENDED_AUTONOMOUS_LINE, mode=0o664,
                                      path=self.host_dir / "replacement")
        self.assert_denies(self.run_swap("before", [(replacement, self.mode_file)]),
                           "writable by group")

    def test_type_check_judges_the_opened_file_not_an_earlier_look(self):
        # A regular attended-autonomous file before the open; a FIFO renamed over it just before the
        # open is the one opened, so only a type check that does not rely on the earlier look denies
        # on type.
        self.write_mode(ATTENDED_AUTONOMOUS_LINE)
        fifo = self.host_dir / "replacement"
        os.mkfifo(fifo)
        os.chmod(fifo, 0o644)
        self.assert_denies(self.run_swap("before", [(fifo, self.mode_file)]), "not a regular file")

    def test_type_check_judges_the_opened_file_not_a_later_look(self):
        # A FIFO is opened; a regular attended-autonomous file renamed over it just after the open
        # passes every check, so only a type check that does not look at the path after the open
        # denies on type.
        os.mkfifo(self.mode_file)
        os.chmod(self.mode_file, 0o644)
        replacement = self.write_mode(ATTENDED_AUTONOMOUS_LINE, path=self.host_dir / "replacement")
        self.assert_denies(self.run_swap("after", [(replacement, self.mode_file)]),
                           "not a regular file")

    def owner_rename_layout(self, foreign):
        """The paths for the owner rename cases, as (link, own_parent, mode_file). The test cannot
        give a file it creates to another uid without root, and the guard requires the host
        directory itself to be a real directory, so the renames move a symlink above it: the mode
        file is link/D/N, where D and N are the names of the foreign file's directory and of the
        file. own_parent holds a real directory D, mode 0755, whose attended-autonomous file N the
        test's uid owns, and link starts as a symlink to own_parent, so the host directory passes
        its checks."""
        own_parent = self._tmp / "own-parent"
        own_dir = own_parent / foreign.parent.name
        own_dir.mkdir(parents=True)
        os.chmod(own_dir, 0o755)
        self.write_mode(ATTENDED_AUTONOMOUS_LINE, path=own_dir / foreign.name)
        link = self._tmp / "link"
        link.symlink_to(own_parent)
        return link, own_parent, link / foreign.parent.name / foreign.name

    def test_owner_check_judges_the_opened_file_not_an_earlier_look(self):
        # When the guard checks the host directory, the mode file's path leads to the file the
        # expected uid owns; just before the open, link is repointed at the parent of the foreign
        # file's directory, so the path leads to the foreign file and the file opened is another
        # uid's. Only an owner check that does not rely on the earlier look denies on owner.
        foreign = self.foreign_file()
        link, _own_parent, mode_file = self.owner_rename_layout(foreign)
        to_foreign = self._tmp / "to-foreign"
        to_foreign.symlink_to(foreign.parent.parent)
        result = self.run_swap("before", [(to_foreign, link)], mode_file)
        self.assert_denies(result, "owned by uid {}, not uid {}".format(
            foreign.stat().st_uid, os.geteuid()))

    def test_owner_check_judges_the_opened_file_not_a_later_look(self):
        # The reverse: link is repointed just before the open, so the file opened is another uid's,
        # and back just after it, so the path leads again to the file the expected uid owns. Only an
        # owner check that does not look at the path after the open denies on owner.
        foreign = self.foreign_file()
        link, own_parent, mode_file = self.owner_rename_layout(foreign)
        to_foreign = self._tmp / "to-foreign"
        to_foreign.symlink_to(foreign.parent.parent)
        to_own = self._tmp / "to-own"
        to_own.symlink_to(own_parent)
        result = self.run_swap("around", [(to_foreign, link), (to_own, link)], mode_file)
        self.assert_denies(result, "owned by uid {}, not uid {}".format(
            foreign.stat().st_uid, os.geteuid()))

    # --- what the file holds -------------------------------------------------------------------------
    def test_unparseable_content_denies(self):
        cases = (
            ("not JSON", "Operating-mode: attended-autonomous\n", "not one JSON document"),
            ("two JSON documents", ATTENDED_AUTONOMOUS_LINE + ATTENDED_AUTONOMOUS_LINE,
             "not one JSON document"),
            ("bad UTF-8", b'{"mode": "attended-autonomous\xff"}\n', "not UTF-8"),
            ("a JSON array", '["attended-autonomous"]\n', "not a JSON object"),
            ("no mode member", '{"phase": "dispatch"}\n', "no \"mode\" member"),
            ("a numeric mode", '{"mode": 1}\n', "\"mode\" is not a string"),
            ("a duplicate mode key",
             '{"mode": "attended-autonomous", "mode": "attended-autonomous"}\n',
             "duplicate key 'mode'"),
            # A repeated key other than "mode", and one inside a nested object, are refused too.
            ("a duplicate key other than mode",
             '{"mode": "attended-autonomous", "phase": "a", "phase": "b"}\n',
             "duplicate key 'phase'"),
            ("a duplicate key in a nested object",
             '{"mode": "attended-autonomous", "extra": {"set_by": "a", "set_by": "a"}}\n',
             "duplicate key 'set_by'"),
        )
        for name, content, cause in cases:
            with self.subTest(case=name):
                self.write_mode(content)
                self.assert_denies(self.run_guard(), cause)

    def test_non_json_constants_deny(self):
        # json.loads accepts NaN, Infinity and -Infinity by default, but JSON has no such values, so
        # an attended-autonomous record that holds one is not one JSON document.
        for name, member in (("NaN", '"phase": NaN'), ("Infinity", '"set_at": Infinity'),
                             ("nested -Infinity", '"extra": [-Infinity]')):
            with self.subTest(case=name):
                self.write_mode('{"mode": "attended-autonomous", ' + member + '}\n')
                self.assert_denies(self.run_guard(), "not one JSON document")

    def test_unknown_mode_values_deny(self):
        # Case and spacing variants of the writer's 2 values and the legacy value, a near miss, and
        # other strings.
        for value in ("Unattended", "ATTENDED-AUTONOMOUS", "attended-autonomous ",
                      "attended_autonomous", "Attended", "ATTENDED", " attended", "attended ",
                      "maintenance", ""):
            with self.subTest(mode=value):
                self.write_mode(json.dumps({"mode": value}) + "\n")
                self.assert_denies(self.run_guard(), "unknown mode")

    def test_content_over_the_size_limit_denies(self):
        padded = (ATTENDED_AUTONOMOUS_LINE.rstrip("\n")
                  + " " * (MAX_BYTES + 1 - len(ATTENDED_AUTONOMOUS_LINE)) + "\n")
        self.assertEqual(len(padded.encode("utf-8")), MAX_BYTES + 1)
        self.write_mode(padded)
        self.assert_denies(self.run_guard(), "over {} bytes".format(MAX_BYTES))

    def test_content_at_the_size_limit_allows(self):
        padded = (ATTENDED_AUTONOMOUS_LINE.rstrip("\n")
                  + " " * (MAX_BYTES - len(ATTENDED_AUTONOMOUS_LINE)) + "\n")
        self.assertEqual(len(padded.encode("utf-8")), MAX_BYTES)
        self.write_mode(padded)
        self.assert_allows_silently(self.run_guard())

    # --- the guard's own failures --------------------------------------------------------------------
    def test_unreadable_payload_denies(self):
        self.write_mode(ATTENDED_AUTONOMOUS_LINE)
        self.assert_denies(self.run_guard(stdin="not json"), "guard internal error")

    def test_unknown_argument_denies(self):
        self.write_mode(ATTENDED_AUTONOMOUS_LINE)
        self.assert_denies(self.run_guard(extra=["--allow"]), "guard internal error")

    def test_payload_that_is_not_an_object_denies_any_tool(self):
        # The guard reads the payload before it looks at the tool, so a payload it cannot read as an
        # object denies even where it names another tool.
        self.write_mode(ATTENDED_AUTONOMOUS_LINE)
        for name, stdin in (("an array", '["tool_name", "Bash"]'), ("a string", '"Bash"'),
                            ("a number", "1"), ("null", "null")):
            with self.subTest(payload=name):
                self.assert_denies(self.run_guard(stdin=stdin), "guard internal error")

    def test_payload_without_a_string_tool_name_denies(self):
        # An object payload that names no tool is as malformed as one that is not an object, so it
        # denies, even while the record says attended-autonomous, rather than passing as some other
        # tool.
        self.write_mode(ATTENDED_AUTONOMOUS_LINE)
        base = {key: value for key, value in ASK.items() if key != "tool_name"}
        for name, payload in (("missing", base), ("null", dict(base, tool_name=None)),
                              ("a number", dict(base, tool_name=1)),
                              ("true", dict(base, tool_name=True)),
                              ("a list", dict(base, tool_name=["AskUserQuestion"])),
                              ("an object", dict(base, tool_name={"name": "AskUserQuestion"}))):
            with self.subTest(tool_name=name):
                self.assert_denies(self.run_guard(payload), "malformed hook payload")

    def test_bad_argument_denies_any_tool(self):
        # The guard reads its arguments before it looks at the tool, so a bad argument denies a Bash
        # call too.
        self.write_mode(ATTENDED_AUTONOMOUS_LINE)
        payload = dict(ASK, tool_name="Bash", tool_input={"command": "true"})
        for name, extra in (("unknown", ["--allow"]), ("unparseable uid", ["--expect-owner-uid", "x"]),
                            ("missing value", ["--mode-file"])):
            with self.subTest(argument=name):
                self.assert_denies(self.run_guard(payload, extra=extra), "guard internal error")


class ProductionDefaults(unittest.TestCase):
    def test_defaults_name_the_host_file_and_root(self):
        # Every behaviour case passes --mode-file, so only this case fails when the mode file the
        # registered guard uses with no argument changes. A change to the owner uid it expects with
        # no argument fails this case and test_default_expects_root_owner.
        result = subprocess.run([sys.executable, "-I", "-B", "-c", DEFAULTS_PROBE, str(GUARD)],
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout),
                         {"parse_args": [PRODUCTION_MODE_FILE, PRODUCTION_OWNER_UID],
                          "MODE_FILE": PRODUCTION_MODE_FILE,
                          "EXPECTED_OWNER_UID": PRODUCTION_OWNER_UID})


class VendoredWording(unittest.TestCase):
    def test_vendored_ask_guard_gives_the_same_instruction(self):
        # The guard words its instruction as the vendored orch_ask_guard does, so an agent meets
        # one instruction whichever guard denies first. The parser joins adjacent string literals,
        # so the vendored reason reads as one constant however its source lines are split.
        tree = ast.parse(VENDORED_HOOKS.read_text(encoding="utf-8"))
        reasons = [node.value for node in ast.walk(tree)
                   if isinstance(node, ast.Constant) and isinstance(node.value, str)
                   and node.value.startswith("AskUserQuestion BLOCKED:")]
        self.assertEqual(len(reasons), 1, reasons)
        self.assertIn(RECORD_AND_CONTINUE, reasons[0])


class Registration(unittest.TestCase):
    def test_settings_register_the_guard_once_without_test_arguments(self):
        settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
        # Every hook under every event and matcher whose definition names the guard, so a second
        # registration of it under another matcher or event, or with a test-only argument, is
        # counted too.
        found = [(event, entry.get("matcher"), hook)
                 for event, entries in settings.get("hooks", {}).items()
                 for entry in entries
                 for hook in entry.get("hooks", [])
                 if GUARD_NAME in json.dumps(hook)]
        self.assertEqual(found, [("PreToolUse", "AskUserQuestion",
                                  {"type": "command", "command": REGISTERED_COMMAND,
                                   "timeout": 10})])
        entries = [entry for entry in settings.get("hooks", {}).get("PreToolUse", [])
                   if entry.get("matcher") == "AskUserQuestion"]
        self.assertEqual(len(entries), 1, entries)
        self.assertEqual(entries[0]["hooks"],
                         [{"type": "command", "command": REGISTERED_COMMAND, "timeout": 10}])
        self.assertNotIn("--mode-file", REGISTERED_COMMAND)
        self.assertNotIn("--expect-owner-uid", REGISTERED_COMMAND)


class BindSocketAt(unittest.TestCase):
    """Cases for make_socket_file and bind_or_skip, this file's copy of the bind helper, which
    run no guard. The fixture is a fresh folder, removed in tearDown with a plain rmtree; the
    cases change no folder mode, so the removal has nothing to heal."""

    def setUp(self):
        self._tmp = Path(tempfile.mkdtemp(prefix="bind-socket-at-"))

    def tearDown(self):
        shutil.rmtree(self._tmp)

    def test_bind_child_faults_raise_runtime_error(self):
        # make_socket_file must raise RuntimeError, which bind_or_skip does not catch, for every
        # report that read_bind_report does not accept and for every fault but a well-formed
        # report that creating or binding the socket failed, so none of them can skip a socket
        # case. Each entry of BIND_FAULTS runs as the child and must raise RuntimeError itself,
        # not a subclass of it, whose message names its fault: among them a boolean errno, which
        # would otherwise read as EPERM, a missing message, garbage before a valid refusal, a
        # report nested too deeply to parse, which json.loads meets with RecursionError, stdout
        # that is not valid UTF-8, output on stderr after a valid refusal, a close error in an
        # exit handler after a refusal, and the real BIND_CHILD whose socket or folder
        # descriptor fails to close after an injected bind refusal, which also errors a child
        # that leaves its descriptors to process exit, since its refusal then arrives as OSError,
        # which assertRaises(RuntimeError) lets through. A reported success must raise
        # RuntimeError both where no node is at the path ("cannot be examined") and where
        # REGULAR_FILE_CHILD left a regular file there ("no socket is at"), which that subtest
        # then removes. A name led by NUL must fail at the spawn as RuntimeError. Each entry of
        # BIND_REFUSALS is a well-formed create or bind failure report, 2 with a refusal errno
        # and 1 with a null errno, which is no refusal, and must still arrive as OSError with the
        # reported errno, or with errno None for the null, so a parser that rejects every report
        # errors too, since its RuntimeError passes through assertRaises(OSError). No entry
        # makes a real socket, so the case needs no socket and runs wherever the test can spawn
        # the child.
        target = self._tmp / "socket"
        for label, child, fragment in BIND_FAULTS:
            with self.subTest(fault=label):
                with self.assertRaises(RuntimeError) as caught:
                    make_socket_file(target, child)
                self.assertIs(type(caught.exception), RuntimeError)
                self.assertIn(fragment, str(caught.exception))
        with self.subTest(fault="done that left a regular file"):
            try:
                with self.assertRaises(RuntimeError) as caught:
                    make_socket_file(target, REGULAR_FILE_CHILD)
                self.assertIs(type(caught.exception), RuntimeError)
                self.assertIn("no socket is at", str(caught.exception))
            finally:
                target.unlink(missing_ok=True)
        with self.subTest(fault="a name led by NUL"):
            with self.assertRaises(RuntimeError) as caught:
                make_socket_file(self._tmp / "\0socket")
            self.assertIn("cannot spawn", str(caught.exception))
        for label, child, number in BIND_REFUSALS:
            with self.subTest(report=label):
                with self.assertRaises(OSError) as caught:
                    make_socket_file(target, child)
                self.assertEqual(caught.exception.errno, number)
        self.assertEqual(os.listdir(self._tmp), [])

    def test_symlink_to_a_socket_raises_runtime_error(self):
        # make_socket_file requires the socket with os.lstat, so a reported success that left a
        # symlink to a socket at the path must raise RuntimeError ("no socket is at"); a check
        # through os.stat, which follows the symlink, would accept it. The fake subtest pins that
        # wherever the test can spawn the child: the child reports done and makes nothing, and
        # while it runs, os.lstat of the path and os.stat of it with follow_symlinks=False give
        # a symlink and os.stat of it gives a socket, so it needs no socket. The real subtest
        # makes the socket and the symlink through SYMLINK_TO_SOCKET_CHILD and bind_or_skip, so
        # it skips only where the OS refuses to create or bind the socket with a refusal errno,
        # and it requires that the real path is a symlink that os.stat follows to a socket.
        target = self._tmp / "socket"
        real_stat, real_lstat = os.stat, os.lstat

        def fake_stat(path, *, dir_fd=None, follow_symlinks=True):
            if (dir_fd is None and isinstance(path, (str, os.PathLike))
                    and os.fspath(path) == str(target)):
                mode = stat.S_IFSOCK | 0o755 if follow_symlinks else stat.S_IFLNK | 0o777
                return os.stat_result((mode,) + (0,) * 9)
            return real_stat(path, dir_fd=dir_fd, follow_symlinks=follow_symlinks)

        def fake_lstat(path, *, dir_fd=None):
            return fake_stat(path, dir_fd=dir_fd, follow_symlinks=False)

        with self.subTest(node="a fake symlink to a socket"):
            os.stat, os.lstat = fake_stat, fake_lstat
            try:
                with self.assertRaises(RuntimeError) as caught:
                    make_socket_file(target, fake_child(b'{"step": "done"}\n', 0))
            finally:
                os.stat, os.lstat = real_stat, real_lstat
            self.assertIs(type(caught.exception), RuntimeError)
            self.assertIn("no socket is at", str(caught.exception))
        with self.subTest(node="a real symlink to a socket"):
            real = self._tmp / "socket.real"
            try:
                with self.assertRaises(RuntimeError) as caught:
                    bind_or_skip(self, target,
                                 bind=lambda path: make_socket_file(path, SYMLINK_TO_SOCKET_CHILD))
                self.assertIs(type(caught.exception), RuntimeError)
                self.assertIn("no socket is at", str(caught.exception))
                self.assertTrue(stat.S_ISLNK(os.lstat(target).st_mode),
                                "no symlink at {}".format(target))
                self.assertTrue(stat.S_ISSOCK(os.stat(target).st_mode),
                                "{} does not lead to a socket".format(target))
            finally:
                target.unlink(missing_ok=True)
                real.unlink(missing_ok=True)
        self.assertEqual(os.listdir(self._tmp), [])

    def test_bind_socket_holds_at_any_depth(self):
        # make_socket_file binds the final name from inside the parent folder of the socket, in a
        # short-lived child process, so a socket path longer than a socket address holds still
        # binds and the test process never changes its own working folder.
        # An OSError of the child's folder work must arrive as RuntimeError, never as the OSError
        # itself, since EACCES, a refusal errno, would otherwise make bind_or_skip skip the case:
        # the symlink and missing parent subtests pin that wherever the test can spawn the child,
        # since the child fails at its folder step before it creates a socket, so these 2
        # subtests need no socket. The symlink subtest also fails or errors without O_NOFOLLOW
        # in the child: it fails where creating and binding the socket are permitted, at its
        # assertRaises, since the bind then lands inside the real folder, and errors where either
        # is refused, on the raw OSError of the refusal.
        # The deep subtest errors against an absolute in-process bind, on the errno free OSError,
        # which bind_or_skip raises, wherever creating a socket is permitted, whatever the host's
        # TMPDIR, and skips where creating or binding is refused. While it runs, os.chdir,
        # os.fchdir, posix.chdir and posix.fchdir are replaced, so a helper that calls any of them
        # fails it, unless the OS refuses the socket before that call; the identity check of the
        # working folder afterwards fails it for a folder change by any route that is not undone.
        # A change by another route, such as ctypes, that is undone before the helper returns is
        # not caught.
        with self.subTest(parent="a symlink"):
            real = self._tmp / "real"
            real.mkdir()
            link = self._tmp / "link"
            link.symlink_to(real)
            with self.assertRaises(RuntimeError):
                make_socket_file(link / "socket")
            self.assertEqual(os.listdir(real), [])
        with self.subTest(parent="missing"):
            with self.assertRaises(RuntimeError):
                make_socket_file(self._tmp / "missing" / "socket")
        with self.subTest(depth="at least 200 bytes"):
            deep = self._tmp / ("d" * 60) / ("e" * 60) / ("f" * 60)
            deep.mkdir(parents=True)
            target = deep / "socket"
            self.assertGreaterEqual(len(os.fsencode(target)), 200)
            info = os.stat(".")
            before = (info.st_dev, info.st_ino)
            changes = []

            def forbid(*args, **kwargs):
                changes.append(args)
                raise AssertionError("the test process changed its working folder")

            saved = (os.chdir, os.fchdir, posix.chdir, posix.fchdir)
            os.chdir, os.fchdir, posix.chdir, posix.fchdir = forbid, forbid, forbid, forbid
            try:
                bind_or_skip(self, target)
            finally:
                os.chdir, os.fchdir, posix.chdir, posix.fchdir = saved
                info = os.stat(".")
                self.assertEqual((info.st_dev, info.st_ino), before)
            self.assertEqual(changes, [])
            self.assertTrue(stat.S_ISSOCK(os.lstat(target).st_mode),
                            "no socket at {}".format(target))

    def test_bind_or_skip_skips_only_on_refusal(self):
        # Follows test_make_node_skips_only_on_refusal in tools/test-agent-plugin-manifest.py: the
        # case names the 4 refusal errnos itself, not through REFUSAL_ERRNOS, so an edit of that
        # set fails or errors here: an errno dropped from it is raised past the skip check, which
        # errors its subtest, and one added to it is skipped, which fails its subtest.
        # bind_or_skip must skip on each of the 4, naming the path and the error, and raise every
        # other error: an OSError for every other errno the errno module names (EADDRINUSE at a
        # name that exists among them), one for the number 1 above the highest it names, the
        # errno free OSError that an absolute bind raises for a long path, and a
        # RuntimeError standing for any fault of the helper but a well-formed create or bind
        # failure report, which a handler widened to Exception would wrongly skip.
        refusals = {errno.EPERM, errno.EACCES, errno.EOPNOTSUPP, errno.ENOSYS}
        target = self._tmp / "socket"

        def binder(error):
            def bind(path):
                raise error
            return bind

        for number in sorted(refusals):
            with self.subTest(skips=errno.errorcode[number]):
                error = OSError(number, os.strerror(number), str(target))
                try:
                    bind_or_skip(self, target, bind=binder(error))
                except unittest.SkipTest as skip:
                    self.assertIn(str(target), str(skip))
                    self.assertIn(os.strerror(number), str(skip))
                else:
                    self.fail("bind_or_skip did not skip on {!r}".format(error))
        raised = [OSError(number, os.strerror(number), str(target))
                  for number in sorted(set(errno.errorcode) - refusals)]
        raised.append(OSError(max(errno.errorcode) + 1,
                              "an errno the module does not name", str(target)))
        raised.append(OSError("AF_UNIX path too long"))
        raised.append(RuntimeError("cannot enter the parent"))
        for error in raised:
            with self.subTest(raises="{}: {}".format(type(error).__name__, error)):
                try:
                    bind_or_skip(self, target, bind=binder(error))
                except unittest.SkipTest:
                    self.fail("bind_or_skip skipped on {!r}".format(error))
                except (OSError, RuntimeError) as caught:
                    self.assertIs(caught, error)
                else:
                    self.fail("bind_or_skip raised nothing for {!r}".format(error))


class StrictTearDown(unittest.TestCase):
    """The shared teardown of AskModeGuard must let a removal error reach unittest, so no
    behaviour case can pass while its fixture leaks. The case stages a fixture the teardown
    cannot remove, an entry inside a folder whose mode 0 refuses the listing, requires the
    OSError, then widens the mode again and removes the fixture itself. Root ignores folder
    modes, so the case skips as root, naming that reason."""

    def test_teardown_raises_when_removal_fails(self):
        # Restoring ignore_errors=True in AskModeGuard.tearDown fails here: the staged removal
        # error then reaches nothing, so assertRaises sees no OSError. The staged fault is real,
        # not injected: rmtree must list the blocker folder to empty it, and mode 0 refuses that
        # listing to every uid but root.
        if os.geteuid() == 0:
            self.skipTest("root removes any fixture, so no removal error can be staged")
        case = AskModeGuard("test_socket_at_the_host_directory_denies")
        case.setUp()
        blocker = case._tmp / "blocker"
        try:
            blocker.mkdir()
            (blocker / "entry").write_text("held\n", encoding="utf-8")
            os.chmod(blocker, 0)
            try:
                with self.assertRaises(OSError):
                    case.tearDown()
            finally:
                os.chmod(blocker, 0o700)
        finally:
            shutil.rmtree(case._tmp)


class SetUpFailure(unittest.TestCase):
    """unittest runs no tearDown when setUp fails, so a fault in AskModeGuard.setUp after its
    fixture exists must remove the fixture there. The case injects EACCES at the chmod of the
    host directory and requires the error and no fixture; a setUp without that removal leaves
    the fixture, which the case then removes itself, so a red run leaks nothing."""

    def test_setup_failure_removes_the_fixture(self):
        def refuse(path, mode, *args, **kwargs):
            raise PermissionError(errno.EACCES, os.strerror(errno.EACCES), str(path))

        case = AskModeGuard("test_socket_at_the_host_directory_denies")
        saved = os.chmod
        os.chmod = refuse
        try:
            with self.assertRaises(PermissionError):
                case.setUp()
        finally:
            os.chmod = saved
        leaked = os.path.lexists(case._tmp)
        if leaked:
            shutil.rmtree(case._tmp)
        self.assertFalse(leaked, "setUp left its fixture {} behind".format(case._tmp))


if __name__ == "__main__":
    unittest.main()
