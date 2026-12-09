#!/usr/bin/env python3
"""Tests for check-agent-plugin-manifest.py.

Patch the gate's manifest paths to a temp fixture and drive the failure and
success paths offline with the standard library. The fixture also holds a root
LICENSE and NOTICE.md and their copies under cleanlanguage/. The cases name the
2 files in COPIED_FILES below, not in the gate's own list.

The gate's refusal of each kind of licence copy is tested on every runner, with
no skip, through a seam. FakeNode answers os.stat and os.lstat, called with the
exact path string of 1 file and no dir_fd, with a stat result of the kind under
test, while the file behind it stays a real, regular copy equal to its root
file. It records a call of io.open, open, os.open, os.listdir or os.scandir
whose path argument is that exact path string only when the call looks that
name up on io, builtins or os at the time of the call.
The gate asks for the type of a copy through pathlib's is_symlink, exists and
is_file, which look up os.lstat and os.stat when they are called, so the gate
sees the fake's type. For each copy and each of the 11 kinds in COPY_KINDS (a
symlink to a regular file, to a FIFO or to a character device, a dangling
symlink, a missing copy, a folder, a FIFO, a socket, a character device, a
block device and a type that Linux does not use),
test_licence_copy_kind_refused_untouched requires exit 1, the message for that
kind and no recorded access to the copy, so a gate that opens, reads or lists a
copy before refusing it through a call that the fake records fails, whether or
not it ignores the error; one that reads the copy before refusing it through a
route that the fake does not record passes that case, as the residuals below
say. A control requires that a regular type through the same fake passes, that
the fake answered the gate and that the recorder saw the gate read the copy, so
a fake that no longer reaches the gate fails. A further seam case gives a root
LICENSE or NOTICE.md the type of a symlink and requires that the gate read it
through: it passes when its bytes equal the copy, and fails with the message
that the copy differs when they do not.

Real-node smoke cases make, where the OS allows it, a copy that is a symlink
(to the root file, to a FIFO, or to a path that does not exist), a FIFO, a Unix
socket or a character device, and a root file that is a symlink. Each requires
that the real node has the type that FakeNode gives that kind, and runs the
gate on it. They check outcomes only: the exit code, the message, that the gate
ends and, for a FIFO, whether anything opened it for reading:

- The edit sweep makes every copy that differs from its root file by 1 byte
  inserted (a space, a CR or an LF), 1 byte deleted, or 1 byte replaced (a
  letter by the same letter in the other case, any other byte by x or y), at
  every offset of the fixture texts below. For the repository's real LICENSE
  and NOTICE.md it makes the replacement at every offset, and every edit at
  offsets 0, len - 1 and len (where only an insertion exists). The gate must
  refuse every one of them with exit 1 and the message that the copy differs
  from the root file.
- A copy that is a FIFO, or a symlink to a FIFO, is checked in a process of its
  own, which must exit 1 with the copy's message within FIFO_TIMEOUT seconds,
  while a FifoWitness waits to open the FIFO for writing. A gate that opens the
  FIFO for reading before refusing the copy, with or without blocking, ends
  that wait, so it fails the case.
- A gate that reads a missing copy, a folder or a socket with its own
  read_bytes before refusing it stops with exit 3, not 1, so it fails the case
  for a missing copy, for a folder or for a socket.

Every FIFO, Unix socket, symlink and device node that a smoke case makes is
made through make_node. Where the OS refuses to make that kind of node, with
EPERM, EACCES, EOPNOTSUPP or ENOSYS from the call that makes it, the smoke case
or subtest skips with a message that names the kind of node, its path and the
error; the seam still tests the gate's refusal of that kind. Any other error
from that call, such as a path that already exists, is raised, so the case
errors. A Unix socket file is made by make_socket_file, which binds the final
name from inside the socket's parent folder in a short-lived child process, so
the depth of TMPDIR does not matter and the test process never changes its own
working folder; there is no restore step whose failure could strand the run or
end the process. The child closes its socket and its folder descriptor
explicitly before it writes its report, and read_bind_report accepts only a
well-formed report: 1 JSON line on stdout and nothing else, nothing on stderr,
the exact fields and field types of its step, and the exit status that the step
requires. Only a well-formed report that creating the socket or binding it
failed arrives as OSError.
Every other fault arrives as RuntimeError, which make_node does not catch: one
of the child's folder work, of a close, of its spawn or of its report, any
output on stderr, and a reported success that left no socket.
So only creating the socket and bind in the child can skip a socket case.
test_bind_child_faults_raise_runtime_error runs the helper with child programs
that write malformed or faulty reports, including a boolean errno, a missing
message, garbage before a valid report, stdout that is not valid UTF-8, output
on stderr and a close that fails before the report or at exit, each after a
refusal, and a reported success that left no node or a regular file in place of
the socket, and requires RuntimeError for each, while well-formed create or
bind failure reports, with a refusal errno or with a null errno, still arrive
as OSError. It makes no real socket, so it runs on every runner that can spawn
the child.
test_symlink_to_a_socket_raises_runtime_error requires RuntimeError for a
reported success that left a symlink to a socket at the path, since
make_socket_file requires the socket with os.lstat and a check through os.stat,
which follows the symlink, would accept it: once through FakeNode, whose lstat
of the path gives a symlink and whose stat gives a socket, which runs on every
runner that can spawn the child and requires that the helper asked the fake,
and once through a real symlink to a bound socket, which skips only where the
OS refuses the socket.
test_bind_socket_holds_at_any_depth tests the bind helper directly: it makes
its folders and symlinks itself, runs no gate, skips only where creating or
binding a Unix socket is refused with a refusal errno, fails where the helper
calls os.chdir, os.fchdir, posix.chdir or posix.fchdir or leaves this process
in another working folder, and errors loudly where the OS refuses one of its
own folders or symlinks, so it is not one of the smoke cases above.
test_driver_writes_no_bytecode requires that the interpreter that
driver_command launches writes no bytecode beside the gate it imports, and
SetUpFailure requires that a fault in setUp restores the gate's paths and
removes the fixture, since no tearDown runs then.
test_make_node_skips_only_on_refusal tests this policy. It names the 4 refusal
errors itself, not through REFUSAL_ERRNOS, and requires a skip on each of them,
for a test node at cleanlanguage/node and for a FIFO at LICENSE.fifo in the
fixture root, whose message is, character for character, the one that names the
kind, the path and the error, so a message that drops any of the 3, names 1
fixed kind or puts every path under cleanlanguage/ fails. It requires make_node
to raise, not skip, each error of a fixed set: for each other errno that the
errno module names on the running platform (ENOSPC, EINVAL and EROFS among
them) and for the number 1 above the highest that the module names, an OSError
with that errno, a message and a path; 1 OSError with no errno, whose message
is "AF_UNIX path too long", which is what Python raises for a socket path
longer than a socket address holds; and 1 ValueError, which is not an OSError,
whose message is "embedded null character in path". A skip on any error of that
set fails it; the residuals below name what it does not catch. unittest counts
a skipped case as skipped, not as failed, so a run whose other cases pass ends
with OK (skipped=N) and exit 0.
The script then prints, after unittest's summary, each skip that unittest
recorded, with the test's id, which for a subtest carries its parameters, so
each skipped subtest is named once.

These residuals remain:

- The seam reaches the gate only while the gate asks for a file type through
  os.stat or os.lstat looked up when it is called. A gate that asks another way
  sees the real regular copy through that query, so the refusal subtests for
  each kind that the query refuses fail, and the control fails too when the
  gate no longer calls os.lstat, or no longer calls os.stat, with the exact
  path string: a false alarm on a correct refactor, never a silent pass, and
  whoever changes that route must update FakeNode.
- Only a call of io.open, open, os.open, os.listdir or os.scandir whose path
  argument is the exact path string, with or without a dir_fd, and that looks
  that name up on io, builtins or os at the time of the call is recorded. The
  seam does not catch a read before the refusal through io.FileIO, a bytes
  path, another spelling of the path (such as one relative to a dir_fd), a
  reference to 1 of those 5 functions taken before FakeNode is in place (such
  as a name bound at import), the same function reached through another module
  (such as posix.open), a subprocess or ctypes. Where the OS lets the test make
  a FIFO, the FIFO smoke cases catch such a read, since it opens the FIFO for
  reading. The cases for a missing copy and for a folder, on every runner, and
  the smoke cases for a socket and for a dangling symlink, where the OS lets
  the test make those, catch one that lets through an error that it meets on
  that copy. So when the OS refuses to make every kind of node, one that lets
  no such error through passes every case, such as one that ignores the errors
  of its open and of its read, or one that ignores the error of its open when
  its open of a folder fails, as that of io.FileIO does.
- The seam case for a root file answers only os.stat and os.lstat called with
  the exact path string and no dir_fd, so it catches a gate that refuses a root
  symlink that such a call reports, including os.stat with
  follow_symlinks=False and os.path.islink of that string. A gate that finds
  the symlink any other way is not caught, such as through os.readlink, a call
  with a dir_fd, or os.stat, os.lstat or a function that calls them, such as
  os.path.islink, given a bytes path or another spelling of the path. The
  real-node case catches it where the OS lets the test make a symlink. Since a
  correct gate never asks for the type of a root file, the seam case cannot
  require that the gate asked the fake, and the real-node case is the one that
  catches a gate that finds the symlink another way.
- The gate reads only the type bits of a stat result, so no case checks the
  rest of the result that FakeNode gives: a fake whose permission bits are
  other than 0o777 for a symlink and 0o644 for any other type, or whose other
  fields differ from those of the real file, passes every case.
- test_make_node_skips_only_on_refusal tries a fixed set of errors for a raise:
  each errno that the errno module names other than the 4 refusal errors and 1
  errno number that it does not name, each as an OSError with a message and a
  path; 1 OSError with no errno, whose message is "AF_UNIX path too long"; and
  1 exception that is not an OSError, a ValueError whose message is "embedded
  null character in path". A make_node that skips only on an error outside that
  set is not caught, such as another errno number that the errno module does
  not name, an OSError with no errno and another message, an OSError with an
  errno of the set but no path, a ValueError with another message, or another
  exception that is not an OSError.
- Where the OS refuses to make a kind of node, nothing on that runner checks
  that FakeNode describes that kind as the kernel does. No unprivileged run can
  make a block device, so that kind has no smoke case, and a character device
  has one only where the run has the CAP_MKNOD capability.
- Deleting the lines that print the skip records fails no case; unittest's own
  summary still reads skipped=N.
- The seam has been run on Python 3.14 only. If a Python release reaches the
  type of a file another way, the seam fails closed, as in the first item.
"""
from __future__ import annotations

import builtins
import contextlib
import errno
import importlib.util
import io
import json
import os
import posix
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parent / "check-agent-plugin-manifest.py"
REAL_ROOT = MODULE_PATH.parent.parent
spec = importlib.util.spec_from_file_location("check_agent_plugin_manifest", MODULE_PATH)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
# The root files that cleanlanguage/ must carry as byte-equal copies, named
# here and not read from the gate, so a gate that drops 1 of them fails.
COPIED_FILES = ("LICENSE", "NOTICE.md")
LICENCE_TEXTS = {
    "LICENSE": b"Apache License\nVersion 2.0, January 2004\nhttp://www.apache.org/licenses/\n\nTERMS AND CONDITIONS\n",
    "NOTICE.md": b"# Notice\n\n## Scope\n\nThe licence text is in [LICENSE](LICENSE).\n\n## Clean Language\n\nCopyright line.\n",
}
# Seconds the gate may take to refuse a FIFO copy.
FIFO_TIMEOUT = 10
# The errors with which the OS refuses to make a kind of node: the run lacks
# the privilege (EPERM, EACCES), or the file system or the kernel does not
# support that kind (EOPNOTSUPP, ENOSYS). make_node skips only on these.
REFUSAL_ERRNOS = frozenset({errno.EPERM, errno.EACCES, errno.EOPNOTSUPP, errno.ENOSYS})
# A file type that Linux does not use (a Solaris door has this value).
FOREIGN_TYPE = 0o150000
# Each kind of node a licence copy can be: its label, the type that lstat of
# the copy gives, the type that stat of it gives (None where that call finds
# nothing) and the end of the gate's message for it.
COPY_KINDS = (
    ("symlink to a regular file", stat.S_IFLNK, stat.S_IFREG, "is a symlink"),
    ("symlink to a FIFO", stat.S_IFLNK, stat.S_IFIFO, "is a symlink"),
    ("symlink to a character device", stat.S_IFLNK, stat.S_IFCHR, "is a symlink"),
    ("dangling symlink", stat.S_IFLNK, None, "is a symlink"),
    ("missing", None, None, "is missing"),
    ("folder", stat.S_IFDIR, stat.S_IFDIR, "is not a regular file"),
    ("FIFO", stat.S_IFIFO, stat.S_IFIFO, "is not a regular file"),
    ("socket", stat.S_IFSOCK, stat.S_IFSOCK, "is not a regular file"),
    ("character device", stat.S_IFCHR, stat.S_IFCHR, "is not a regular file"),
    ("block device", stat.S_IFBLK, stat.S_IFBLK, "is not a regular file"),
    ("type that Linux does not use", FOREIGN_TYPE, FOREIGN_TYPE, "is not a regular file"),
)
KIND_TYPES = {label: (ltype, ftype) for label, ltype, ftype, _ in COPY_KINDS}
# The real calls, taken before any FakeNode replaces them.
REAL_STAT = os.stat
REAL_LSTAT = os.lstat
# Runs the gate's licence-copy check on the fixture root given as argv[2]. driver_command
# launches it with -B, so its import of the gate writes no bytecode beside the gate.
DRIVER = (
    "import importlib.util, sys\n"
    "from pathlib import Path\n"
    "spec = importlib.util.spec_from_file_location('gate', sys.argv[1])\n"
    "gate = importlib.util.module_from_spec(spec)\n"
    "spec.loader.exec_module(gate)\n"
    "gate.REPO_ROOT = Path(sys.argv[2])\n"
    "gate.check_licence_copies()\n"
)


def single_edits(data: bytes, every_kind_at=None):
    """Yield (kind, offset, edited) for the 1-byte insertions, deletions and
    replacements of ``data`` described in the module docstring: a replacement
    at every offset, and the insertions and the deletion at every offset in
    ``every_kind_at``, or at every offset when it is None."""
    for offset in range(len(data) + 1):
        every_kind = every_kind_at is None or offset in every_kind_at
        if every_kind:
            for inserted in (b" ", b"\r", b"\n"):
                yield f"insert {inserted!r}", offset, data[:offset] + inserted + data[offset:]
        if offset == len(data):
            break
        byte = data[offset:offset + 1]
        if byte.isalpha():
            replaced = byte.swapcase()
        else:
            replaced = b"x" if byte != b"x" else b"y"
        yield "replace", offset, data[:offset] + replaced + data[offset + 1:]
        if every_kind:
            yield "delete", offset, data[:offset] + data[offset + 1:]


def driver_command(module: Path, root: Path) -> list:
    """The command that runs DRIVER on the gate at ``module`` for the fixture root ``root``, in
    an interpreter of its own. -B keeps that interpreter's import of the gate from writing
    bytecode beside the gate, which for the real gate is under tools/ in the repository."""
    return [sys.executable, "-I", "-B", "-c", DRIVER, str(module), str(root)]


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


def bind_socket(path: Path) -> None:
    """Make the Unix socket file at ``path`` through make_socket_file, so
    the depth of TMPDIR does not matter, this process never changes its
    working folder, and only creating the socket and bind in the child may
    raise OSError, which makes make_node's skip policy read exactly the
    OS's answer to the socket."""
    make_socket_file(path)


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
# A child that makes a regular file at the socket's path and reports done, so the os.lstat check of
# make_socket_file finds a node that is not a socket. The subtest that runs it removes the file.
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
# carry a refusal errno; the third, with a null errno, is no refusal, and make_node raises it.
BIND_REFUSALS = (
    ("a bind refusal through BIND_CHILD", fake_socket("pass") + BIND_CHILD, errno.EPERM),
    ("a create refusal",
     fake_child(b'{"step": "create", "errno": 13, "message": "Permission denied"}\n', 1),
     errno.EACCES),
    ("a bind failure with no errno",
     fake_child(b'{"step": "bind", "errno": null, "message": "m"}\n', 1), None),
)


class FifoWitness:
    """A thread that waits to open the FIFO at ``path`` for writing, which
    records whether anything opened that FIFO for reading.

    An open of a FIFO for writing waits until a reader opens it. On Linux a
    reader that opens the FIFO, with or without O_NONBLOCK, ends that wait
    even if it closes the FIFO at once, so a gate that only opens the FIFO
    and closes it is recorded as well as one that reads it. The writer closes
    the FIFO without writing, so a gate that reads it gets no bytes and ends.
    Start the witness before the gate, and call ``opened_by_reader`` before
    ``release``, so that release's own open of the FIFO is not counted. An
    open by the gate before the thread begins to wait would go unrecorded, so
    that race can only hide an open, never report one that did not happen.
    """

    def __init__(self, path: Path):
        self.path = path
        self._waiting = threading.Event()
        self._opened = threading.Event()
        self._writer = threading.Thread(target=self._wait_for_reader, daemon=True)
        self._writer.start()
        self._waiting.wait(FIFO_TIMEOUT)

    def _wait_for_reader(self) -> None:
        self._waiting.set()
        try:
            os.close(os.open(self.path, os.O_WRONLY))
        except OSError:
            return
        self._opened.set()

    def opened_by_reader(self) -> bool:
        return self._opened.wait(0.2)

    def release(self) -> bool:
        """End a writer still waiting for a reader: open the FIFO for reading
        without blocking until the writer ends. Return whether it ended."""
        for _ in range(100):
            if not self._writer.is_alive():
                return True
            reader = os.open(self.path, os.O_RDONLY | os.O_NONBLOCK)
            try:
                self._writer.join(0.05)
            finally:
                os.close(reader)
        return not self._writer.is_alive()


class FakeNode:
    """While in place, answer os.stat and os.lstat for 1 path with a stat
    result of the given types, and record the calls described below that
    name that path.

    ``ltype`` is the type that os.lstat gives and ``ftype`` the type that
    os.stat gives when it follows a symlink; None means that the call finds
    nothing. The result's permission bits are 0o777 for a symlink and 0o644
    for any other type, and its other fields come from the real file, which
    stays as it is. A stat or lstat call with a dir_fd, or with any path
    other than the exact path string, goes to the real function; every one
    that the fake answered is recorded in ``answered``. The fake replaces
    io.open, builtins.open, os.open, os.listdir and os.scandir on their
    modules with recorders, so a call that looks 1 of those names up on its
    module at the time of the call and whose path argument is the exact path
    string is recorded in ``touched`` before the real call, with or without
    a dir_fd. A call through a reference taken before the fake is in place,
    such as a name bound at import, or through another module, such as
    posix.open, is not recorded. Only the exact path string is matched: a
    bytes path or another spelling of the path, such as one relative to a
    dir_fd, is not.
    """

    def __init__(self, path, ltype, ftype):
        self.path = os.fspath(path)
        self.ltype = ltype
        self.ftype = ftype
        self.touched: list[str] = []
        self.answered: list[str] = []
        self._saved: list[tuple[object, str, object]] = []

    def _hit(self, target) -> bool:
        try:
            return os.fspath(target) == self.path
        except TypeError:
            return False

    def _result(self, file_type):
        if file_type is None:
            raise FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT), self.path)
        mode = file_type | (0o777 if file_type == stat.S_IFLNK else 0o644)
        return os.stat_result((mode,) + tuple(REAL_LSTAT(self.path))[1:10])

    def stat(self, path, *, dir_fd=None, follow_symlinks=True):
        if dir_fd is None and self._hit(path):
            self.answered.append("stat" if follow_symlinks else "lstat")
            return self._result(self.ftype if follow_symlinks else self.ltype)
        return REAL_STAT(path, dir_fd=dir_fd, follow_symlinks=follow_symlinks)

    def lstat(self, path, *, dir_fd=None):
        if dir_fd is None and self._hit(path):
            self.answered.append("lstat")
            return self._result(self.ltype)
        return REAL_LSTAT(path, dir_fd=dir_fd)

    def _recorder(self, label, real, keyword):
        def record(*args, **kwargs):
            target = args[0] if args else kwargs.get(keyword)
            if target is not None and self._hit(target):
                self.touched.append(label)
            return real(*args, **kwargs)
        return record

    def __enter__(self):
        patches = [
            (os, "stat", self.stat),
            (os, "lstat", self.lstat),
            (io, "open", self._recorder("io.open", io.open, "file")),
            (builtins, "open", self._recorder("open", builtins.open, "file")),
            (os, "open", self._recorder("os.open", os.open, "path")),
            (os, "listdir", self._recorder("os.listdir", os.listdir, "path")),
            (os, "scandir", self._recorder("os.scandir", os.scandir, "path")),
        ]
        for owner, name, replacement in patches:
            self._saved.append((owner, name, getattr(owner, name)))
            setattr(owner, name, replacement)
        return self

    def __exit__(self, *exc_info):
        while self._saved:
            owner, name, original = self._saved.pop()
            setattr(owner, name, original)
        return False


def valid_manifest():
    return {
        "$schema": SCHEMA,
        "name": "cleanlanguage",
        "version": "1.0.14",
        "description": "d",
        "author": {"name": "Jeff Posluns", "url": "https://cleanlanguage.ai/"},
        "keywords": ["writing"],
    }


class AgentPluginManifestTest(unittest.TestCase):
    def setUp(self):
        self._saved = (gate.REPO_ROOT, gate.MANIFEST, gate.CLAUDE_MANIFEST, gate.MARKETPLACE)
        self._tmp = tempfile.TemporaryDirectory()
        try:
            root = Path(self._tmp.name)
            gate.REPO_ROOT = root
            gate.MANIFEST = root / "cleanlanguage" / "plugin.json"
            gate.CLAUDE_MANIFEST = root / "cleanlanguage" / ".claude-plugin" / "plugin.json"
            gate.MARKETPLACE = root / ".claude-plugin" / "marketplace.json"
            gate.MANIFEST.parent.mkdir(parents=True)
            gate.CLAUDE_MANIFEST.parent.mkdir(parents=True)
            gate.MARKETPLACE.parent.mkdir(parents=True)
            gate.CLAUDE_MANIFEST.write_text(
                json.dumps({"name": "cleanlanguage", "version": "1.0.14"}), encoding="utf-8"
            )
            gate.MARKETPLACE.write_text(
                json.dumps({"plugins": [{"name": "cleanlanguage"}]}), encoding="utf-8"
            )
            self.restore_licence_files()
        except BaseException:
            # unittest runs no tearDown when setUp fails, so restore the gate's paths and remove
            # the fixture here; SetUpFailure pins it.
            (gate.REPO_ROOT, gate.MANIFEST, gate.CLAUDE_MANIFEST, gate.MARKETPLACE) = self._saved
            self._tmp.cleanup()
            raise

    def restore_licence_files(self):
        """Write each root licence file and a regular, equal copy, replacing
        whatever a case left at the copy's path."""
        for name, data in LICENCE_TEXTS.items():
            root = gate.REPO_ROOT / name
            if root.is_symlink():
                root.unlink()
            root.write_bytes(data)
            copy = gate.REPO_ROOT / "cleanlanguage" / name
            if copy.is_dir() and not copy.is_symlink():
                copy.rmdir()
            elif copy.is_symlink() or copy.exists():
                copy.unlink()
            copy.write_bytes(data)

    def tearDown(self):
        (gate.REPO_ROOT, gate.MANIFEST, gate.CLAUDE_MANIFEST, gate.MARKETPLACE) = self._saved
        self._tmp.cleanup()

    def write(self, manifest):
        gate.MANIFEST.write_text(json.dumps(manifest), encoding="utf-8")

    def expect_exit(self, code, needle):
        err = io.StringIO()
        with self.assertRaises(SystemExit) as caught, contextlib.redirect_stderr(err):
            gate.main()
        self.assertEqual(caught.exception.code, code)
        self.assertIn(needle, err.getvalue())

    def expect_bounded_refusal(self, needle):
        """Run the licence-copy check in a process of its own and require exit
        1 with ``needle`` within FIFO_TIMEOUT seconds; on timeout, kill the
        process group, so a reader the gate started ends too."""
        proc = subprocess.Popen(
            driver_command(MODULE_PATH, gate.REPO_ROOT),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True,
        )
        try:
            _out, err = proc.communicate(timeout=FIFO_TIMEOUT)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.communicate()
            self.fail(f"the gate did not end within {FIFO_TIMEOUT} s; it waits on a FIFO copy")
        self.assertEqual(proc.returncode, 1, err)
        self.assertIn(needle, err.decode("utf-8", "replace"))

    def expect_fifo_refusal(self, fifo: Path, needle):
        """Require the bounded refusal with ``needle`` while a FifoWitness
        watches ``fifo``, and require that nothing opened ``fifo`` for
        reading."""
        witness = FifoWitness(fifo)
        try:
            self.expect_bounded_refusal(needle)
            opened = witness.opened_by_reader()
        finally:
            ended = witness.release()
        self.assertTrue(ended, "the FIFO witness did not end")
        self.assertFalse(opened, f"the gate opened the FIFO {fifo.relative_to(gate.REPO_ROOT).as_posix()} "
                                 "before refusing the copy")

    def make_node(self, kind: str, path: Path, create, *args) -> None:
        """Make the node of ``kind`` (a FIFO, a Unix socket, a symlink or a
        device) at ``path`` by calling ``create(*args)``. Where the OS refuses
        to make that kind of node, with an error in REFUSAL_ERRNOS, the smoke
        case cannot set up the state it tests, so it skips with a message that
        names ``kind``, ``path`` relative to the fixture root and the error.
        Any other error, such as a path that already exists, is raised, so the
        case errors; the bind helper raises RuntimeError for every fault but a
        well-formed report that creating or binding the socket failed, and
        this handler does not catch it."""
        try:
            create(*args)
        except OSError as error:
            if error.errno not in REFUSAL_ERRNOS:
                raise
            self.skipTest(f"the OS refused to make {kind} at {path.relative_to(gate.REPO_ROOT).as_posix()}: {error}")

    def assert_real_kind(self, path: Path, label: str) -> None:
        """Require that the real node at ``path`` has the types that FakeNode
        gives the kind ``label`` in COPY_KINDS, so the seam describes that
        kind as the kernel does."""
        ltype, ftype = KIND_TYPES[label]
        self.assertEqual(stat.S_IFMT(REAL_LSTAT(path).st_mode), ltype, f"lstat type of a real {label}")
        if ftype is None:
            with self.assertRaises(FileNotFoundError):
                REAL_STAT(path)
        else:
            self.assertEqual(stat.S_IFMT(REAL_STAT(path).st_mode), ftype, f"stat type of a real {label}")

    def run_through_fake(self, fake: FakeNode):
        """Run the gate with ``fake`` in place; return its exit code and its
        stderr. An exit without SystemExit is 0."""
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            with fake:
                try:
                    code = gate.main()
                except SystemExit as stop:
                    code = stop.code
        return code, err.getvalue()

    def test_valid_passes(self):
        self.write(valid_manifest())
        self.assertEqual(gate.main(), 0)

    def test_wrong_schema_fails(self):
        manifest = valid_manifest()
        manifest["$schema"] = "https://example.com/x.json"
        self.write(manifest)
        self.expect_exit(1, "$schema must be")

    def test_bad_name_fails(self):
        manifest = valid_manifest()
        manifest["name"] = "Clean_Language"
        self.write(manifest)
        self.expect_exit(1, "name must match")

    def test_unknown_key_fails(self):
        manifest = valid_manifest()
        manifest["displayName"] = "Clean Language"
        self.write(manifest)
        self.expect_exit(1, "unknown top-level keys")

    def test_version_mismatch_with_claude_fails(self):
        manifest = valid_manifest()
        manifest["version"] = "9.9.9"
        self.write(manifest)
        self.expect_exit(1, "does not match the Claude manifest version")

    def test_name_mismatch_fails(self):
        manifest = valid_manifest()
        manifest["name"] = "other-name"
        self.write(manifest)
        self.expect_exit(1, "does not match the Claude manifest name")

    def test_unreadable_manifest_fails_closed(self):
        gate.MANIFEST.write_bytes(b"\xff")
        self.expect_exit(3, "could not be read")

    def test_unreadable_claude_manifest_fails_closed(self):
        self.write(valid_manifest())
        gate.CLAUDE_MANIFEST.write_bytes(b"\xff")
        self.expect_exit(3, "could not be read")

    def test_marketplace_name_mismatch_fails(self):
        # Claude name matches the root manifest, but the marketplace entry does
        # not, so the marketplace cross-check must fire.
        gate.CLAUDE_MANIFEST.write_text(
            json.dumps({"name": "other-name", "version": "1.0.14"}), encoding="utf-8"
        )
        manifest = valid_manifest()
        manifest["name"] = "other-name"
        self.write(manifest)
        self.expect_exit(1, "marketplace plugins[0].name")

    def test_extensions_value_not_object_fails(self):
        manifest = valid_manifest()
        manifest["extensions"] = {"org.example": 42}
        self.write(manifest)
        self.expect_exit(1, "must be an object")

    def test_missing_version_fails(self):
        manifest = valid_manifest()
        del manifest["version"]
        self.write(manifest)
        self.expect_exit(1, "version is required")

    def test_trailing_newline_name_fails(self):
        manifest = valid_manifest()
        manifest["name"] = "cleanlanguage\n"
        self.write(manifest)
        self.expect_exit(1, "name must match")

    def test_non_standard_json_number_fails(self):
        # Python's json accepts NaN/Infinity by default; the gate must reject
        # them as not valid JSON.
        gate.MANIFEST.write_text(
            '{"$schema": "' + SCHEMA + '", "name": "cleanlanguage", "version": NaN}',
            encoding="utf-8",
        )
        self.expect_exit(1, "is not valid JSON")

    def test_non_list_plugins_fails(self):
        gate.MARKETPLACE.write_text(
            json.dumps({"plugins": "not-a-list"}), encoding="utf-8"
        )
        self.write(valid_manifest())
        self.expect_exit(1, "no plugins array")

    def test_deeply_nested_json_fails_closed(self):
        # A pathologically deep JSON document makes json.loads raise
        # RecursionError; the gate must fail closed, not raise an uncaught
        # traceback.
        gate.MANIFEST.write_text('{"x":' + "[" * 100000, encoding="utf-8")
        self.expect_exit(1, "is not valid JSON")

    def test_root_skills_key_stays_rejected(self):
        # Step-3 decision: skill discovery is convention-based; the root
        # Agent Plugins manifest carries no skills field.
        manifest = valid_manifest()
        manifest["skills"] = ["./skills/cleanlanguage"]
        self.write(manifest)
        self.expect_exit(1, "unknown top-level keys")

    def test_licence_copy_differs_fails(self):
        # A valid manifest still fails when cleanlanguage/LICENSE is not a
        # byte-equal copy of the root LICENSE, even by 1 trailing byte.
        self.write(valid_manifest())
        (gate.REPO_ROOT / "cleanlanguage" / "LICENSE").write_bytes(LICENCE_TEXTS["LICENSE"] + b"\n")
        self.expect_exit(1, "cleanlanguage/LICENSE differs from the root LICENSE")

    def test_notice_copy_differs_fails(self):
        self.write(valid_manifest())
        (gate.REPO_ROOT / "cleanlanguage" / "NOTICE.md").write_bytes(b"# Notice\n\nOther scope.\n")
        self.expect_exit(1, "cleanlanguage/NOTICE.md differs from the root NOTICE.md")

    def test_root_licence_changed_alone_fails(self):
        # Editing the root file without its copy is the same drift.
        self.write(valid_manifest())
        (gate.REPO_ROOT / "LICENSE").write_bytes(b"Another licence\n")
        self.expect_exit(1, "cleanlanguage/LICENSE differs from the root LICENSE")

    def test_licence_copy_missing_fails(self):
        self.write(valid_manifest())
        for name in COPIED_FILES:
            with self.subTest(name):
                self.restore_licence_files()
                (gate.REPO_ROOT / "cleanlanguage" / name).unlink()
                self.expect_exit(1, f"cleanlanguage/{name} is missing")

    def test_licence_copy_single_edit_sweep_fails(self):
        # See the module docstring: every 1-byte edit at every offset of the
        # fixture texts; for the real files, a replaced byte at every offset
        # and every edit at the first and last offsets. So a comparison that
        # ignores the byte at any offset of a real file, such as one of
        # sampled windows, or that compares a prefix no longer than the real
        # file, also fails.
        for name in COPIED_FILES:
            real = (REAL_ROOT / name).read_bytes()
            self.assertGreater(len(real), 1000)
            for label, data, edits in (
                ("fixture", LICENCE_TEXTS[name], single_edits(LICENCE_TEXTS[name])),
                ("real", real, single_edits(real, {0, len(real) - 1, len(real)})),
            ):
                root = gate.REPO_ROOT / name
                copy = gate.REPO_ROOT / "cleanlanguage" / name
                root.write_bytes(data)
                copy.write_bytes(data)
                gate.check_licence_copies()  # the unedited pair passes
                needle = f"cleanlanguage/{name} differs from the root {name}"
                accepted = []
                count = 0
                for kind, offset, edited in edits:
                    self.assertNotEqual(edited, data)
                    copy.write_bytes(edited)
                    count += 1
                    err = io.StringIO()
                    try:
                        with contextlib.redirect_stderr(err):
                            gate.check_licence_copies()
                    except SystemExit as stop:
                        if stop.code != 1 or needle not in err.getvalue():
                            accepted.append((kind, offset, f"exit {stop.code}: {err.getvalue().strip()}"))
                        continue
                    accepted.append((kind, offset, "accepted"))
                self.assertGreaterEqual(count, 10)
                self.assertEqual(accepted[:5], [],
                                 f"{label} cleanlanguage/{name}: {len(accepted)} of {count} edits not refused "
                                 f"with exit 1 and {needle!r}")
            self.restore_licence_files()

    def test_licence_copy_kind_refused_untouched(self):
        # The seam: on every runner and with no skip, each kind of copy in
        # COPY_KINDS must fail with exit 1 and its message, with no open,
        # read or listing of the copy recorded before the refusal, while the
        # copy stays a real regular file equal to its root file. So a gate
        # that accepts the kind, or reads the copy before refusing it through
        # a call that the fake records, fails; one that reads it through a
        # route that the fake does not record passes here, as the module
        # docstring's residuals say.
        self.write(valid_manifest())
        for name in COPIED_FILES:
            copy = gate.REPO_ROOT / "cleanlanguage" / name
            for label, ltype, ftype, message in COPY_KINDS:
                with self.subTest(name, kind=label):
                    self.restore_licence_files()
                    fake = FakeNode(copy, ltype, ftype)
                    code, err = self.run_through_fake(fake)
                    self.assertTrue(fake.answered, "the gate never asked the fake for the copy's type")
                    self.assertEqual(code, 1, err)
                    self.assertIn(f"cleanlanguage/{name} {message}", err)
                    self.assertEqual(fake.touched, [], f"the gate reached cleanlanguage/{name} before refusing it")

    def test_regular_copy_through_fake_is_read(self):
        # The control: a regular copy through the same fake passes, the fake
        # answered both calls, and the recorder saw the gate read the copy,
        # so a fake that no longer reaches the gate fails here.
        self.write(valid_manifest())
        for name in COPIED_FILES:
            with self.subTest(name):
                self.restore_licence_files()
                fake = FakeNode(gate.REPO_ROOT / "cleanlanguage" / name, stat.S_IFREG, stat.S_IFREG)
                code, err = self.run_through_fake(fake)
                self.assertEqual(code, 0, err)
                self.assertIn("lstat", fake.answered)
                self.assertIn("stat", fake.answered)
                self.assertIn("io.open", fake.touched)

    def test_root_symlink_read_through_fake(self):
        # A root file whose lstat gives a symlink must be read, not refused:
        # it passes when its bytes equal the copy and fails with the message
        # that the copy differs when they do not.
        self.write(valid_manifest())
        for name in COPIED_FILES:
            root = gate.REPO_ROOT / name
            for target, data, code_wanted in (
                ("equal bytes", LICENCE_TEXTS[name], 0),
                ("different bytes", LICENCE_TEXTS[name] + b"Other text.\n", 1),
            ):
                with self.subTest(name, root=target):
                    self.restore_licence_files()
                    root.write_bytes(data)
                    fake = FakeNode(root, stat.S_IFLNK, stat.S_IFREG)
                    code, err = self.run_through_fake(fake)
                    self.assertEqual(code, code_wanted, err)
                    if code_wanted:
                        self.assertIn(f"cleanlanguage/{name} differs from the root {name}", err)
                    self.assertIn("io.open", fake.touched)
        self.restore_licence_files()

    def test_make_node_skips_only_on_refusal(self):
        # make_node must skip on each of the 4 refusal errors, named here and
        # not read from REFUSAL_ERRNOS, with a message equal to the one that
        # names the kind, the path and the error, for a test node at
        # cleanlanguage/node and for a FIFO at LICENSE.fifo in the fixture
        # root, so a message that drops any of the 3, names 1 fixed kind or
        # puts every path under cleanlanguage/ fails. A change to that set
        # fails or errors: an errno dropped from it is raised inside
        # assertRaises(unittest.SkipTest), which errors its subtest, and one
        # added to it is skipped below, which fails its subtest.
        # It must raise, not skip, each error of a fixed set, and the case
        # tries no other error for a raise: an OSError with a message and a
        # path for each other errno that the errno module names and for the
        # number 1 above the highest it names, 1 OSError with no errno whose
        # message is "AF_UNIX path too long" (as Python raises for a socket
        # path longer than a socket address holds) and 1 ValueError, which is
        # not an OSError, whose message is "embedded null character in path".
        # A skip counts as a pass in unittest, so a skip on any of them is
        # caught here and fails the subtest; a skip only on an error outside
        # that set is not, as the module docstring's residuals say.
        path = gate.REPO_ROOT / "cleanlanguage" / "node"
        refusals = {errno.EPERM, errno.EACCES, errno.EOPNOTSUPP, errno.ENOSYS}
        # Each node: its kind, its path and the path that the message gives.
        nodes = (
            ("a test node", path, "cleanlanguage/node"),
            ("a FIFO", gate.REPO_ROOT / "LICENSE.fifo", "LICENSE.fifo"),
        )

        def raise_error(error):
            raise error

        for code in sorted(refusals):
            for kind, node, shown in nodes:
                with self.subTest(errno=errno.errorcode[code], kind=kind):
                    refusal = OSError(code, os.strerror(code), str(node))
                    with self.assertRaises(unittest.SkipTest) as caught:
                        self.make_node(kind, node, raise_error, refusal)
                    self.assertEqual(str(caught.exception),
                                     f"the OS refused to make {kind} at {shown}: {refusal}")
        others = [(errno.errorcode[code], OSError(code, os.strerror(code), str(path)))
                  for code in sorted(set(errno.errorcode) - refusals)]
        unnamed = max(errno.errorcode) + 1
        others += [
            (f"unnamed errno {unnamed}", OSError(unnamed, "an errno that the errno module does not name", str(path))),
            ("no errno", OSError("AF_UNIX path too long")),
            ("ValueError", ValueError("embedded null character in path")),
        ]
        labels = [label for label, _ in others]
        for named in ("EEXIST", "ENAMETOOLONG", "ENOENT", "ENOSPC", "EINVAL", "EROFS"):
            self.assertIn(named, labels)
        for label, error in others:
            with self.subTest(error=label):
                try:
                    self.make_node("a test node", path, raise_error, error)
                except unittest.SkipTest as skip:
                    self.fail(f"make_node skipped on {label}: {skip}")
                except Exception as raised:
                    self.assertIs(raised, error)
                else:
                    self.fail(f"make_node did not raise {label}")

    def test_licence_copy_symlink_fails(self):
        # A symlink to the root file reads equal, but the plugin tree would
        # then point outside itself, so only a regular file passes.
        self.write(valid_manifest())
        for name in COPIED_FILES:
            with self.subTest(name, target="root file"):
                self.restore_licence_files()
                copy = gate.REPO_ROOT / "cleanlanguage" / name
                copy.unlink()
                self.make_node("a symlink", copy, copy.symlink_to, gate.REPO_ROOT / name)
                self.assert_real_kind(copy, "symlink to a regular file")
                self.expect_exit(1, f"cleanlanguage/{name} is a symlink")
            with self.subTest(name, target="nothing"):
                # A dangling link is a symlink, not a missing copy.
                self.restore_licence_files()
                copy = gate.REPO_ROOT / "cleanlanguage" / name
                copy.unlink()
                self.make_node("a symlink", copy, copy.symlink_to, gate.REPO_ROOT / f"{name}.absent")
                self.assert_real_kind(copy, "dangling symlink")
                self.expect_exit(1, f"cleanlanguage/{name} is a symlink")
            with self.subTest(name, target="FIFO"):
                self.restore_licence_files()
                copy = gate.REPO_ROOT / "cleanlanguage" / name
                copy.unlink()
                fifo = gate.REPO_ROOT / f"{name}.fifo"
                self.make_node("a FIFO", fifo, os.mkfifo, fifo)
                try:
                    self.make_node("a symlink", copy, copy.symlink_to, fifo)
                    self.assert_real_kind(copy, "symlink to a FIFO")
                    # A gate that opens the FIFO for reading through the link
                    # before refusing the link fails, with or without
                    # blocking.
                    self.expect_fifo_refusal(fifo, f"cleanlanguage/{name} is a symlink")
                finally:
                    fifo.unlink()

    def test_licence_copy_fifo_fails(self):
        # A FifoWitness waits to open the FIFO for writing, so a gate that
        # opens the FIFO for reading before refusing it fails, with or without
        # blocking.
        self.write(valid_manifest())
        for name in COPIED_FILES:
            with self.subTest(name):
                self.restore_licence_files()
                copy = gate.REPO_ROOT / "cleanlanguage" / name
                copy.unlink()
                self.make_node("a FIFO", copy, os.mkfifo, copy)
                self.assert_real_kind(copy, "FIFO")
                self.expect_fifo_refusal(copy, f"cleanlanguage/{name} is not a regular file")

    def test_licence_copy_folder_fails(self):
        self.write(valid_manifest())
        for name in COPIED_FILES:
            with self.subTest(name):
                self.restore_licence_files()
                copy = gate.REPO_ROOT / "cleanlanguage" / name
                copy.unlink()
                copy.mkdir()
                self.expect_exit(1, f"cleanlanguage/{name} is not a regular file")

    def test_licence_copy_socket_fails(self):
        # A Unix socket is the remaining kind that is not regular and that an
        # unprivileged test can make. Opening it fails, so a gate that reads it
        # with read_bytes before refusing it stops with exit 3, not 1. Where
        # the OS refuses to make the socket, each subtest skips, naming the
        # kind, the path and the error.
        self.write(valid_manifest())
        for name in COPIED_FILES:
            with self.subTest(name):
                self.restore_licence_files()
                copy = gate.REPO_ROOT / "cleanlanguage" / name
                copy.unlink()
                self.make_node("a Unix socket", copy, bind_socket, copy)
                self.assert_real_kind(copy, "socket")
                self.expect_exit(1, f"cleanlanguage/{name} is not a regular file")

    def test_bind_child_faults_raise_runtime_error(self):
        # make_socket_file must raise RuntimeError, which make_node does not
        # catch, for every report that read_bind_report does not accept and
        # for every fault but a well-formed report that creating or binding
        # the socket failed, so none of them can skip a socket case. Each
        # entry of BIND_FAULTS runs as the child and must raise RuntimeError
        # itself, not a subclass of it, whose message names its fault: among
        # them a boolean errno, which would otherwise read as EPERM, a
        # missing message, garbage before a valid refusal, a report nested
        # too deeply to parse, which json.loads meets with RecursionError,
        # stdout that is not valid UTF-8, output on stderr after a valid
        # refusal, a close error in an exit handler after a refusal, and the
        # real BIND_CHILD whose socket or folder descriptor fails to close
        # after an injected bind refusal, which also errors a child that
        # leaves its descriptors to process exit, since its refusal then
        # arrives as OSError, which assertRaises(RuntimeError) lets through.
        # A reported success must raise RuntimeError both where no node is at
        # the path ("cannot be examined") and where REGULAR_FILE_CHILD left a
        # regular file there ("no socket is at"), which that subtest then
        # removes. A name led by NUL must fail at the spawn as RuntimeError.
        # Each entry of BIND_REFUSALS is a well-formed create or bind failure
        # report, 2 with a refusal errno and 1 with a null errno, which is no
        # refusal, and must still arrive as OSError with the reported errno,
        # or with errno None for the null, so a parser that rejects every
        # report errors too, since its RuntimeError passes through
        # assertRaises(OSError). No entry makes a real socket, so the case
        # needs no socket and runs wherever the test can spawn the child.
        base = gate.REPO_ROOT / "report"
        base.mkdir()
        target = base / "socket"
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
                make_socket_file(base / "\0socket")
            self.assertIn("cannot spawn", str(caught.exception))
        for label, child, number in BIND_REFUSALS:
            with self.subTest(report=label):
                with self.assertRaises(OSError) as caught:
                    make_socket_file(target, child)
                self.assertEqual(caught.exception.errno, number)
        self.assertEqual(os.listdir(base), [])

    def test_symlink_to_a_socket_raises_runtime_error(self):
        # make_socket_file requires the socket with os.lstat, so a reported
        # success that left a symlink to a socket at the path must raise
        # RuntimeError ("no socket is at"); a check through os.stat, which
        # follows the symlink, would accept it. The fake subtest pins that
        # wherever the test can spawn the child: REGULAR_FILE_CHILD leaves a
        # regular file at the path, and FakeNode answers os.lstat of the
        # path with a symlink and os.stat of it with a socket, so it needs
        # no socket. The real subtest makes the socket and the symlink
        # through SYMLINK_TO_SOCKET_CHILD and make_node, so it skips only
        # where the OS refuses to create or bind the socket with a refusal
        # errno, and it requires that the real path is a symlink that
        # os.stat follows to a socket.
        base = gate.REPO_ROOT / "symlink"
        base.mkdir()
        target = base / "socket"
        with self.subTest(node="a fake symlink to a socket"):
            try:
                with FakeNode(target, stat.S_IFLNK, stat.S_IFSOCK) as fake:
                    with self.assertRaises(RuntimeError) as caught:
                        make_socket_file(target, REGULAR_FILE_CHILD)
                self.assertIs(type(caught.exception), RuntimeError)
                self.assertIn("no socket is at", str(caught.exception))
                self.assertIn("lstat", fake.answered)
            finally:
                target.unlink(missing_ok=True)
        with self.subTest(node="a real symlink to a socket"):
            real = base / "socket.real"
            try:
                with self.assertRaises(RuntimeError) as caught:
                    self.make_node("a Unix socket", target, make_socket_file, target,
                                   SYMLINK_TO_SOCKET_CHILD)
                self.assertIs(type(caught.exception), RuntimeError)
                self.assertIn("no socket is at", str(caught.exception))
                self.assertTrue(stat.S_ISLNK(REAL_LSTAT(target).st_mode),
                                f"no symlink at {target}")
                self.assertTrue(stat.S_ISSOCK(REAL_STAT(target).st_mode),
                                f"{target} does not lead to a socket")
            finally:
                target.unlink(missing_ok=True)
                real.unlink(missing_ok=True)
        self.assertEqual(os.listdir(base), [])

    def test_socket_check_decides_on_the_fake_lstat(self):
        # make_socket_file must decide on the answer of its own os.lstat
        # call. REGULAR_FILE_CHILD leaves a regular file at the path, and
        # FakeNode answers os.lstat and os.stat of the path with a socket,
        # so the helper returns only when it decides on the fake's answer.
        # A helper that asks os.lstat but decides on another call, such as
        # posix.lstat, finds the regular file and raises RuntimeError.
        base = gate.REPO_ROOT / "decides"
        base.mkdir()
        target = base / "socket"
        try:
            with FakeNode(target, stat.S_IFSOCK, stat.S_IFSOCK) as fake:
                try:
                    make_socket_file(target, REGULAR_FILE_CHILD)
                except RuntimeError as error:
                    self.fail(f"the helper did not decide on the fake's lstat: {error}")
            self.assertIn("lstat", fake.answered)
            self.assertTrue(stat.S_ISREG(REAL_LSTAT(target).st_mode),
                            f"no regular file at {target}")
        finally:
            target.unlink(missing_ok=True)
        self.assertEqual(os.listdir(base), [])

    def test_driver_writes_no_bytecode(self):
        # The FIFO cases run the gate through driver_command in an
        # interpreter of their own, which imports the gate from its file;
        # without -B that import writes a __pycache__ folder beside the
        # gate, which for the real gate is under tools/. The case runs the
        # command on a copy of the gate in the fixture and requires that
        # the copy's folder holds nothing else afterwards.
        copy = gate.REPO_ROOT / "gate" / MODULE_PATH.name
        copy.parent.mkdir()
        copy.write_bytes(MODULE_PATH.read_bytes())
        result = subprocess.run(driver_command(copy, gate.REPO_ROOT), stdin=subprocess.DEVNULL,
                                capture_output=True, timeout=FIFO_TIMEOUT)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(os.listdir(copy.parent), [copy.name])

    def test_bind_socket_holds_at_any_depth(self):
        # make_socket_file binds the final name from inside the parent folder
        # of the socket, in a short-lived child process, so a socket path
        # longer than a socket address holds still binds and the test process
        # never changes its own working folder. The case tests the bind
        # helper directly, makes its folders and symlinks itself and runs no
        # gate, so it is not a smoke case.
        # An OSError of the child's folder work must arrive as RuntimeError,
        # never as the OSError itself, since EACCES, a refusal errno, would
        # otherwise make make_node skip the case: the symlink and missing
        # parent subtests pin that wherever the test can spawn the child,
        # since the child fails at its folder step before it creates a
        # socket, so these 2 subtests need no socket. The symlink subtest
        # also fails or errors without O_NOFOLLOW in the child: it fails
        # where creating and binding the socket are permitted, at its
        # assertRaises, since the bind then lands inside the real folder, and
        # errors where either is refused, on the raw OSError of the refusal.
        # The deep subtest, bound through make_node as the smoke case binds,
        # errors against an absolute in-process bind with the errno free
        # OSError wherever creating a socket is permitted, whatever the
        # host's TMPDIR, and skips where creating or binding is refused.
        # While it runs, os.chdir, os.fchdir, posix.chdir and posix.fchdir
        # are replaced, so a helper that calls any of them fails it, unless
        # the OS refuses the socket before that call; the identity check of
        # the working folder afterwards fails it for a folder change by any
        # route that is not undone. A change by another route, such as
        # ctypes, that is undone before the helper returns is not caught.
        base = gate.REPO_ROOT / "bind"
        base.mkdir()
        with self.subTest(parent="a symlink"):
            real = base / "real"
            real.mkdir()
            link = base / "link"
            link.symlink_to(real)
            with self.assertRaises(RuntimeError):
                make_socket_file(link / "socket")
            self.assertEqual(os.listdir(real), [])
        with self.subTest(parent="missing"):
            with self.assertRaises(RuntimeError):
                make_socket_file(base / "missing" / "socket")
        with self.subTest(depth="at least 200 bytes"):
            deep = base / ("d" * 60) / ("e" * 60) / ("f" * 60)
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
                self.make_node("a Unix socket", target, bind_socket, target)
            finally:
                os.chdir, os.fchdir, posix.chdir, posix.fchdir = saved
                info = os.stat(".")
                self.assertEqual((info.st_dev, info.st_ino), before)
            self.assertEqual(changes, [])
            self.assertTrue(stat.S_ISSOCK(REAL_LSTAT(target).st_mode),
                            f"no socket at {target}")

    def test_licence_copy_device_fails(self):
        # A character device with the numbers of /dev/null reads as empty
        # with no error, so a gate that compares it with the root file before
        # refusing it gives the message that the copy differs, not the one
        # required here. A gate that only reads it before refusing it still
        # gives the message required here, so this case does not catch that
        # read. Making it needs the CAP_MKNOD capability; where the OS
        # refuses, each subtest skips, naming the kind, the path and the
        # error.
        self.write(valid_manifest())
        for name in COPIED_FILES:
            with self.subTest(name):
                self.restore_licence_files()
                copy = gate.REPO_ROOT / "cleanlanguage" / name
                copy.unlink()
                self.make_node("a character device", copy, os.mknod, copy,
                               stat.S_IFCHR | 0o600, os.makedev(1, 3))
                self.assert_real_kind(copy, "character device")
                self.expect_exit(1, f"cleanlanguage/{name} is not a regular file")

    def test_root_licence_symlink_is_read_through(self):
        # The gate refuses a copy that is a symlink but not a root file that
        # is one: it reads the root file through the link, so it compares the
        # copy with the bytes of the file the link leads to. A root file
        # linked to its own copy passes, and one linked to a different file
        # fails with the message that the copy differs.
        self.write(valid_manifest())
        for name in COPIED_FILES:
            root = gate.REPO_ROOT / name
            copy = gate.REPO_ROOT / "cleanlanguage" / name
            with self.subTest(name, target="its copy"):
                self.restore_licence_files()
                root.unlink()
                self.make_node("a symlink", root, root.symlink_to, copy)
                self.assert_real_kind(root, "symlink to a regular file")
                self.assertEqual(gate.main(), 0)
            with self.subTest(name, target="a different file"):
                self.restore_licence_files()
                other = gate.REPO_ROOT / f"{name}.other"
                other.write_bytes(LICENCE_TEXTS[name] + b"Other text.\n")
                root.unlink()
                self.make_node("a symlink", root, root.symlink_to, other)
                self.assert_real_kind(root, "symlink to a regular file")
                self.expect_exit(1, f"cleanlanguage/{name} differs from the root {name}")
        self.restore_licence_files()

    def test_unreadable_root_licence_fails_closed(self):
        self.write(valid_manifest())
        (gate.REPO_ROOT / "LICENSE").unlink()
        self.expect_exit(3, "LICENSE could not be read")


class SetUpFailure(unittest.TestCase):
    """unittest runs no tearDown when setUp fails, so a fault in AgentPluginManifestTest.setUp
    after its fixture exists must restore the gate's paths and remove the fixture there. The
    case injects a PermissionError where setUp writes the licence files and requires both; a
    setUp without that handling leaves the gate pointed at the fixture and the fixture in place,
    which the case then removes itself, so a red run leaks nothing."""

    def test_setup_failure_restores_the_gate_and_removes_the_fixture(self):
        class Broken(AgentPluginManifestTest):
            def restore_licence_files(self):
                raise PermissionError(errno.EACCES, os.strerror(errno.EACCES), "injected")

        before = (gate.REPO_ROOT, gate.MANIFEST, gate.CLAUDE_MANIFEST, gate.MARKETPLACE)
        case = Broken("test_unreadable_root_licence_fails_closed")
        try:
            with self.assertRaises(PermissionError):
                case.setUp()
        finally:
            after = (gate.REPO_ROOT, gate.MANIFEST, gate.CLAUDE_MANIFEST, gate.MARKETPLACE)
            (gate.REPO_ROOT, gate.MANIFEST, gate.CLAUDE_MANIFEST, gate.MARKETPLACE) = before
            leaked = os.path.lexists(case._tmp.name)
            if leaked:
                case._tmp.cleanup()
        self.assertEqual(after, before, "setUp left the gate pointed at its fixture")
        self.assertFalse(leaked, f"setUp left its fixture {case._tmp.name} behind")


if __name__ == "__main__":
    program = unittest.main(exit=False)
    # unittest's own skip records; a subtest's id carries its parameters.
    for test, reason in program.result.skipped:
        print(f"test-agent-plugin-manifest: skipped {test.id()}: {reason}", file=sys.stderr)
    sys.exit(0 if program.result.wasSuccessful() else 1)
