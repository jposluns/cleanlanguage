#!/usr/bin/env python3
"""Tests for check-agent-plugin-manifest.py.

Patch the gate's manifest paths to a temp fixture and drive the failure and
success paths offline with the standard library. The fixture also holds a root
LICENSE and NOTICE.md and their copies under cleanlanguage/. The cases name the
2 files in COPIED_FILES below, not in the gate's own list.

The gate's refusal of each kind of licence copy is tested on every runner,
with no skip, through a seam. FakeNode answers os.stat and os.lstat, called
with the exact path string of 1 file and no dir_fd, with a stat result of the
kind under test, while the file behind it stays a real, regular copy equal to
its root file. It records a call of io.open, open, os.open, os.listdir or
os.scandir whose path argument is that exact path string only when the call
looks that name up on io, builtins or os at the time of the call.
The gate asks for the type of a copy through pathlib's is_symlink, exists and
is_file, which look up os.lstat and os.stat when they are called, so the gate
sees the fake's type. For each copy and each of the 11 kinds in COPY_KINDS (a
symlink to a regular file, to a FIFO or to a character device, a dangling
symlink, a missing copy, a folder, a FIFO, a socket, a character device, a
block device and a type that Linux does not use),
test_licence_copy_kind_refused_untouched requires exit 1, the message for that
kind and no recorded access to the copy, so a gate that opens, reads or lists
a copy before refusing it through a call that the fake records fails, whether
or not it ignores the error; one that reads the copy before refusing it
through a route that the fake does not record passes that case, as the
residuals below say. A control requires that a regular type through the same
fake passes, that the fake answered the gate and that the recorder saw the gate
read the copy, so a fake that no longer reaches the gate fails. A further seam
case gives a root LICENSE or NOTICE.md the type of a symlink and requires that
the gate read it through: it passes when its bytes equal the copy, and fails
with the message that the copy differs when they do not.

Real-node smoke cases make, where the OS allows it, a copy that is a symlink
(to the root file, to a FIFO, or to a path that does not exist), a FIFO, a
Unix socket or a character device, and a root file that is a symlink. Each
requires that the real node has the type that FakeNode gives that kind, and
runs the gate on it. They check outcomes only: the exit code, the message,
that the gate ends and, for a FIFO, whether anything opened it for reading:

- The edit sweep makes every copy that differs from its root file by 1 byte
  inserted (a space, a CR or an LF), 1 byte deleted, or 1 byte replaced (a
  letter by the same letter in the other case, any other byte by x or y), at
  every offset of the fixture texts below. For the repository's real LICENSE
  and NOTICE.md it makes the replacement at every offset, and every edit at
  offsets 0, len - 1 and len (where only an insertion exists). The gate must
  refuse every one of them with exit 1 and the message that the copy differs
  from the root file.
- A copy that is a FIFO, or a symlink to a FIFO, is checked in a process of
  its own, which must exit 1 with the copy's message within FIFO_TIMEOUT
  seconds, while a FifoWitness waits to open the FIFO for writing. A gate
  that opens the FIFO for reading before refusing the copy, with or without
  blocking, ends that wait, so it fails the case.
- A gate that reads a missing copy, a folder or a socket with its own
  read_bytes before refusing it stops with exit 3, not 1, so it fails the
  case for a missing copy, for a folder or for a socket.

Every FIFO, Unix socket, symlink and device node that a smoke case makes is
made through make_node. Where the OS refuses to make that kind of node, with
EPERM, EACCES, EOPNOTSUPP or ENOSYS from the call that makes it, the smoke
case or subtest skips with a message that names the kind of node, its path
and the error; the seam still tests the gate's refusal of that kind. A Unix
socket is bound through its final name from inside its parent folder, so the
depth of TMPDIR does not matter; the bind helper reports the OS refusing the
socket only as SocketRefused, from creating the socket (where EAFNOSUPPORT
also counts) or from bind, and make_node skips on that too. Any other error
from that call, such as a path that already exists, or a final name longer
than a socket address holds, is raised, so the case errors; a fault in the
folder work or the cleanup of the bind helper is raised as RuntimeError,
which make_node does not catch either.
test_make_node_skips_only_on_refusal tests this policy. It names the 4
refusal errors itself, not through REFUSAL_ERRNOS, and requires a skip on
each of them, for a test node at cleanlanguage/node and for a FIFO at
LICENSE.fifo in the fixture root, whose message is, character for
character, the one that names the kind, the path and the error, so a
message that drops any of the 3, names 1 fixed kind or puts every path
under cleanlanguage/ fails. It requires make_node to raise, not skip,
each error of a fixed set: for each other errno that the errno module names
on the running platform (ENOSPC, EINVAL and EROFS among them) and for the
number 1 above the highest that the module names, an OSError with that
errno, a message and a path; 1 OSError with no errno, whose message is
"AF_UNIX path too long", which is what Python raises for a socket path
longer than a socket address holds; and 1 ValueError, which is not an
OSError, whose message is "embedded null character in path". A skip on any
error of that set fails it; the residuals below name what it does not
catch. unittest counts a skipped case as skipped, not as failed, so a run
whose other cases pass ends with OK (skipped=N) and exit 0.
The script then prints, after unittest's summary, each skip that unittest
recorded, with the test's id, which for a subtest carries its parameters, so
each skipped subtest is named once.

test_bind_socket_holds_at_any_depth tests the bind helper directly. It makes
its folders, symlinks and sockets itself and runs no gate, so it is not 1 of
the real-node smoke cases above. It calls bind_socket_at directly in its
error subtests and binds its deep socket through make_node. It skips only
where creating or binding a Unix socket is refused with a refusal errno,
and its 3 subtests that rest on folder modes skip as root, since root
ignores those modes. It errors loudly where the OS refuses 1 of its own
symlinks or chmod calls. 3 further cases inject errors into the helper
through HelperFaults, so they hold where the OS refuses bind: which errors
read as a refusal (only those from creating the socket and from bind),
that a failed cleanup step raises RuntimeError through make_node rather
than skipping and keeps the earlier error as its cause, and that the
folder descriptors carry O_CLOEXEC and are opened only after the socket.
Each compares the open descriptors and the working folder before and
after. The cases restore what they change through attempt_each, which has
a case of its own.

These residuals remain:

- The seam reaches the gate only while the gate asks for a file type through
  os.stat or os.lstat looked up when it is called. A gate that asks another
  way sees the real regular copy through that query, so the refusal
  subtests for each kind that the query refuses fail, and the control fails
  too when the gate no longer calls os.lstat, or no longer calls os.stat,
  with the exact path string: a false alarm on a correct refactor, never a
  silent pass, and whoever changes that route must update FakeNode.
- Only a call of io.open, open, os.open, os.listdir or os.scandir whose path
  argument is the exact path string, with or without a dir_fd, and that
  looks that name up on io, builtins or os at the time of the call is
  recorded. The seam does not catch a read before the refusal through
  io.FileIO, a bytes path, another spelling of the path (such as one
  relative to a dir_fd), a reference to 1 of those 5 functions taken
  before FakeNode is in place (such as a name bound at import), the same
  function reached through another module (such as posix.open), a
  subprocess or ctypes. Where the OS lets the test make a FIFO,
  the FIFO smoke cases catch such a read, since it opens the FIFO for
  reading. The cases for a missing copy and for a folder, on every runner,
  and the smoke cases for a socket and for a dangling symlink, where the OS
  lets the test make those, catch one that lets through an error that it
  meets on that copy. So when the OS refuses to make every kind of node, one
  that lets no such error through passes every case, such as one that
  ignores the errors of its open and of its read, or one that ignores the
  error of its open when its open of a folder fails, as that of io.FileIO
  does.
- The seam case for a root file answers only os.stat and os.lstat called
  with the exact path string and no dir_fd, so it catches a gate that
  refuses a root symlink that such a call reports, including os.stat with
  follow_symlinks=False and os.path.islink of that string. A gate that
  finds the symlink any other way is not caught, such as through
  os.readlink, a call with a dir_fd, or os.stat, os.lstat or a function that
  calls them, such as os.path.islink, given a bytes path or another spelling
  of the path. The real-node case catches it where the OS lets the test make
  a symlink.
- The gate reads only the type bits of a stat result, so no case checks the
  rest of the result that FakeNode gives: a fake whose permission bits are
  other than 0o777 for a symlink and 0o644 for any other type, or whose
  other fields differ from those of the real file, passes every case.
- test_make_node_skips_only_on_refusal tries a fixed set of errors for a
  raise: each errno that the errno module names other than the 4 refusal
  errors and 1 errno number that it does not name, each as an OSError with
  a message and a path; 1 OSError with no errno, whose message is "AF_UNIX
  path too long"; and 1 exception that is not an OSError, a ValueError
  whose message is "embedded null character in path". A make_node that
  skips only on an error outside that set is not caught, such as another
  errno number that the errno module does not name, an OSError with no
  errno and another message, an OSError with an errno of the set but no
  path, a ValueError with another message, or another exception that is
  not an OSError.
- Where the OS refuses to make a kind of node, nothing on that runner checks
  that FakeNode describes that kind as the kernel does. No unprivileged run
  can make a block device, so that kind has no smoke case, and a character
  device has one only where the run has the CAP_MKNOD capability.
- Deleting the lines that print the skip records fails no case; unittest's
  own summary still reads skipped=N.
- The seam has been run on Python 3.14 only. If a Python release reaches the
  type of a file another way, the seam fails closed, as in the first item.
- test_bind_socket_holds_at_any_depth binds its deep socket through
  bind_socket but runs no gate at that depth, so a test_licence_copy_socket_fails
  that bound some other way would pass under a short TMPDIR.
- Python opens every descriptor without inheritance whatever the flags, so
  only the O_CLOEXEC flag check fails when the helper drops that flag.
"""
from __future__ import annotations

import builtins
import contextlib
import errno
import importlib.util
import io
import json
import os
import signal
import socket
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
# support that kind (EOPNOTSUPP, ENOSYS). make_node skips only on these, and
# on the SocketRefused with which bind_socket_at reports a refused socket.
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
# Runs the gate's licence-copy check on the fixture root given as argv[2].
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


# socket(AF_UNIX) can also report that the OS offers no Unix sockets at all, with EAFNOSUPPORT, as a
# kernel built without them or a filter on address families does. Only the creation of the socket
# reads it as a refusal; bind does not.
CREATE_REFUSAL_ERRNOS = REFUSAL_ERRNOS | {errno.EAFNOSUPPORT}


class SocketRefused(Exception):
    """The OS refused a Unix socket: creating it failed with an errno in
    CREATE_REFUSAL_ERRNOS, or bind failed with one in REFUSAL_ERRNOS and
    every cleanup step after it succeeded. ``step`` is "create" or "bind",
    and ``error``, also the __cause__, is that OSError. bind_socket_at
    raises it for those 2 steps alone, so it is the only error a caller may
    read as a refusal; it is not an OSError, so no policy that reads an
    errno takes it, or anything else, for a refusal by accident."""

    def __init__(self, step: str, error: OSError):
        super().__init__(f"{step} refused: {error}")
        self.step = step
        self.error = error


def bind_socket_at(path: Path) -> socket.socket:
    """Bind a Unix socket at ``path`` through its final name only, from
    inside its parent folder, so the address fits a socket address at any
    folder depth the file system itself accepts. Return the bound socket,
    which the caller closes.

    The socket is created before any folder descriptor is opened, so a
    failure to create it opens nothing, and both folder descriptors are
    opened with O_CLOEXEC. Every cleanup step (the return to the working
    folder, the close of each folder descriptor and, on a failure, the
    close of the socket) is attempted whatever the steps before it did.

    Only creating the socket and bind can report a refusal: SocketRefused,
    for an errno in CREATE_REFUSAL_ERRNOS from the creation, or in
    REFUSAL_ERRNOS from bind once every cleanup step has succeeded. Any
    other errno from those 2 steps escapes as its OSError, such as
    EADDRINUSE at a name that exists. A failure of the folder work (saving
    the working folder, opening or entering the parent) or of a cleanup
    step is a RuntimeError, never an OSError, so a caller that skips on a
    refusal cannot read it as one; its message names each failure in
    order, and its __cause__ is the earliest error, so a cleanup failure
    never replaces an error before it. An exception that is not an OSError
    escapes as itself when the cleanup succeeds.

    The working folder changes for the bind alone, so nothing may rely on
    it meanwhile; where the return fails, the RuntimeError is loud and the
    process stays in the parent folder. A refusal errno from bind can also
    come from the parent's own mode, such as EACCES in a folder without
    write permission, and then reads as a refusal. O_NOFOLLOW refuses a
    symlink at the parent itself, not one higher up. ``path.name`` is not
    checked: an empty or NUL-led name would bind in the Linux abstract
    namespace, with no file at ``path``. The socket's own address is the
    final name alone."""
    try:
        listener = socket.socket(socket.AF_UNIX)
    except OSError as error:
        if error.errno in CREATE_REFUSAL_ERRNOS:
            raise SocketRefused("create", error) from error
        raise
    first = None
    failures = []
    saved = parent = None
    entered = False
    try:
        try:
            saved = os.open(".", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
            parent = os.open(path.parent,
                             os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
            os.fchdir(parent)
        except OSError as error:
            if saved is None:
                failures.append(("cannot open the working folder", error))
            elif parent is None:
                failures.append((f"cannot open {path.parent}", error))
            else:
                failures.append((f"cannot enter {path.parent}", error))
            first = error
        else:
            entered = True
            listener.bind(os.fsencode(path.name))
    except BaseException as error:
        first = error
    if entered:
        try:
            os.fchdir(saved)
        except OSError as error:
            failures.append(("cannot return to the working folder", error))
    for name, descriptor in (("the parent", parent), ("the working folder", saved)):
        if descriptor is not None:
            try:
                os.close(descriptor)
            except OSError as error:
                failures.append((f"cannot close the descriptor of {name}", error))
    if first is None and not failures:
        return listener
    try:
        listener.close()
    except OSError as error:
        failures.append(("cannot close the socket", error))
    if not failures:
        if entered and isinstance(first, OSError) and first.errno in REFUSAL_ERRNOS:
            raise SocketRefused("bind", first) from first
        raise first
    if first is not None and not isinstance(first, Exception):
        for what, error in failures:
            first.add_note(f"then {what}: {error}")
        raise first
    steps = [f"{what}: {error}" for what, error in failures]
    if first is not None and all(error is not first for _what, error in failures):
        steps.insert(0, f"bind failed: {first}" if entered else repr(first))
    earliest = first if first is not None else failures[0][1]
    raise RuntimeError(f"cannot bind a Unix socket at {path}: " + "; ".join(steps)) from earliest


def attempt_each(*steps) -> None:
    """Call each of ``steps`` in order, each one even where a step before it
    raised, then raise the first exception that any of them raised, with a
    note for each later one, so a failed step never stops the steps after
    it. The cases restore folder modes, the working folder and the
    descriptors they keep through it."""
    first = None
    for step in steps:
        try:
            step()
        except BaseException as error:
            if first is None:
                first = error
            else:
                first.add_note(f"then {error!r}")
    if first is not None:
        raise first


def open_descriptors() -> set:
    """The numbers of the descriptors open in this process, listed from
    /proc/self/fd or, where that is absent, /dev/fd. The listing's own
    descriptor appears in each reading, so 2 readings of the same state
    are equal. Where neither folder exists, raise, so no balance check
    passes without a reading."""
    for folder in ("/proc/self/fd", "/dev/fd"):
        try:
            return {int(name) for name in os.listdir(folder)}
        except FileNotFoundError:
            continue
    raise RuntimeError("neither /proc/self/fd nor /dev/fd lists the open descriptors")


def working_identity() -> tuple:
    """The device and inode of the working folder."""
    info = os.stat(".")
    return info.st_dev, info.st_ino


def require_unix_socket(test: unittest.TestCase) -> None:
    """Skip ``test`` where the OS refuses to create a Unix socket, with an
    errno in CREATE_REFUSAL_ERRNOS, since the checks after this call need a
    real socket; raise any other error."""
    try:
        socket.socket(socket.AF_UNIX).close()
    except OSError as error:
        if error.errno not in CREATE_REFUSAL_ERRNOS:
            raise
        test.skipTest(f"the OS refused to create a Unix socket: {error}")


class HelperFaults:
    """While in place, stand in for socket.socket, os.open, os.fchdir and
    os.close, which bind_socket_at looks up when it calls them, record each
    call, and inject errors. ``create`` is an OSError that creating the
    socket raises. ``bind`` is an OSError that bind raises, or "pass" for a
    bind that does nothing, so a case holds where the OS refuses bind
    itself; None keeps the real bind. ``fail`` maps a cleanup step,
    "return", "close parent", "close saved" or "close socket", to an
    OSError that the step raises once it has done its real work, so the
    injection leaves no descriptor open and the working folder restored.
    ``opened`` holds the flags and the descriptor of each os.open, the
    working folder first, ``inheritable`` whether each such descriptor
    could be inherited just after its open, ``closed`` each descriptor
    passed to os.close,
    ``entered`` each descriptor passed to os.fchdir, and ``sockets`` each
    socket created."""

    def __init__(self, create=None, bind=None, fail=None):
        self.create = create
        self.bind = bind
        self.fail = dict(fail or {})
        self.opened = []
        self.inheritable = []
        self.closed = []
        self.entered = []
        self.sockets = []
        self._saved = []

    def __enter__(self):
        faults = self
        real_socket, real_open = socket.socket, os.open
        real_close, real_fchdir = os.close, os.fchdir

        class Socket(real_socket):
            def bind(self, address):
                if faults.bind is None:
                    return super().bind(address)
                if faults.bind != "pass":
                    raise faults.bind
                return None

            def close(self):
                super().close()
                error = faults.fail.pop("close socket", None)
                if error is not None:
                    raise error

        def create(*args, **kwargs):
            if faults.create is not None:
                raise faults.create
            listener = Socket(*args, **kwargs)
            faults.sockets.append(listener)
            return listener

        def open_(path, flags, *args, **kwargs):
            descriptor = real_open(path, flags, *args, **kwargs)
            faults.opened.append((flags, descriptor))
            faults.inheritable.append(os.get_inheritable(descriptor))
            return descriptor

        def close_(descriptor):
            real_close(descriptor)
            faults.closed.append(descriptor)
            steps = dict(zip([fd for _flags, fd in faults.opened], ("close saved", "close parent")))
            error = faults.fail.pop(steps.get(descriptor, ""), None)
            if error is not None:
                raise error

        def fchdir_(descriptor):
            real_fchdir(descriptor)
            faults.entered.append(descriptor)
            if len(faults.entered) == 2:
                error = faults.fail.pop("return", None)
                if error is not None:
                    raise error

        for owner, name, replacement in ((socket, "socket", create), (os, "open", open_),
                                         (os, "close", close_), (os, "fchdir", fchdir_)):
            self._saved.append((owner, name, getattr(owner, name)))
            setattr(owner, name, replacement)
        return self

    def __exit__(self, *exc_info):
        while self._saved:
            owner, name, original = self._saved.pop()
            setattr(owner, name, original)
        return False


def check_refusal_reading(test: unittest.TestCase, target: Path) -> None:
    """Require that bind_socket_at reads a refusal at creation and at bind
    alone: for each errno that the errno module names, the number 1 above
    the highest, and an OSError with no errno, injected once at creation
    and once at bind, a SocketRefused naming that step and carrying that
    very error for each errno named here (the 4 refusal errnos, and
    EAFNOSUPPORT at creation only), and that very OSError otherwise. Every
    injection must leave the open descriptors and the working folder as
    they were; at creation it must open no folder, and at bind it must
    close every folder descriptor it opened and the socket. The creation
    half needs no real socket; where the OS refuses to create one, the bind
    half skips once the creation half has passed."""
    bind_refusals = {errno.EPERM, errno.EACCES, errno.EOPNOTSUPP, errno.ENOSYS}
    create_refusals = bind_refusals | {errno.EAFNOSUPPORT}
    codes = sorted(errno.errorcode) + [max(errno.errorcode) + 1, None]
    wrong = []
    for step, refusals in (("create", create_refusals), ("bind", bind_refusals)):
        if step == "bind":
            test.assertEqual(wrong, [])
            require_unix_socket(test)
        for code in codes:
            if code is None:
                error = OSError("AF_UNIX path too long")
            else:
                error = OSError(code, "injected", str(target))
            before = (open_descriptors(), working_identity())
            faults = HelperFaults(**{step: error})
            try:
                with faults:
                    bind_socket_at(target).close()
                outcome = ("returned",)
            except SocketRefused as refused:
                outcome = ("refused", refused.step, refused.error is error,
                           refused.__cause__ is error)
            except Exception as raised:
                outcome = ("raised", raised is error)
            if code in refusals:
                wanted = ("refused", step, True, True)
            else:
                wanted = ("raised", True)
            if outcome != wanted:
                wrong.append((step, code, outcome))
            if (open_descriptors(), working_identity()) != before:
                wrong.append((step, code, "a descriptor or the working folder changed"))
            if step == "create" and faults.opened:
                wrong.append((step, code, "a folder was opened before the socket"))
            if sorted(faults.closed) != sorted(fd for _flags, fd in faults.opened):
                wrong.append((step, code, "a folder descriptor was not closed once"))
            if any(listener.fileno() != -1 for listener in faults.sockets):
                wrong.append((step, code, "the socket stayed open"))
    test.assertEqual(wrong, [])


def check_cleanup_failures(test: unittest.TestCase, target: Path, missing: Path, policy) -> None:
    """Require that a failed cleanup step never reads as a refusal and never
    replaces an earlier error: with no earlier error, after EADDRINUSE or
    EPERM from bind, or after the real error of opening the missing parent
    of ``missing``, each cleanup step that the path reaches is made to fail
    with EPERM, a refusal errno. ``policy`` (bind_or_skip, or make_node with
    bind_socket) must then raise a RuntimeError, not skip, whose __cause__
    is the earliest error and whose message names the cleanup error; every
    other cleanup step must still run, and the open descriptors and the
    working folder must be as they were. It skips where the OS refuses to
    create a Unix socket."""
    require_unix_socket(test)
    primaries = (
        ("no earlier error", target, "pass", None),
        ("EADDRINUSE from bind", target,
         OSError(errno.EADDRINUSE, os.strerror(errno.EADDRINUSE)), None),
        ("EPERM from bind", target, OSError(errno.EPERM, os.strerror(errno.EPERM)), None),
        ("the parent open", missing, "pass", FileNotFoundError),
    )
    for label, path, bind, folder_error in primaries:
        if folder_error is not None:
            steps = ("close saved", "close socket")
        elif bind == "pass":
            steps = ("return", "close parent", "close saved")
        else:
            steps = ("return", "close parent", "close saved", "close socket")
        for step in steps:
            with test.subTest(earlier=label, failing=step):
                cleanup_error = OSError(errno.EPERM, f"injected at {step}")
                before = (open_descriptors(), working_identity())
                faults = HelperFaults(bind=bind, fail={step: cleanup_error})
                try:
                    with faults:
                        policy(path)
                except unittest.SkipTest as skip:
                    test.fail(f"a failed {step} after {label} was read as a refusal: {skip}")
                except RuntimeError as raised:
                    if folder_error is not None:
                        test.assertIsInstance(raised.__cause__, folder_error)
                    elif bind == "pass":
                        test.assertIs(raised.__cause__, cleanup_error)
                    else:
                        test.assertIs(raised.__cause__, bind)
                        test.assertIn(str(bind), str(raised))
                    test.assertIn(str(cleanup_error), str(raised))
                else:
                    test.fail(f"a failed {step} after {label} raised no RuntimeError")
                test.assertEqual(faults.fail, {}, "the failing step was never reached")
                if folder_error is None:
                    test.assertEqual(len(faults.entered), 2)
                test.assertEqual(sorted(faults.closed), sorted(fd for _f, fd in faults.opened))
                test.assertTrue(all(listener.fileno() == -1 for listener in faults.sockets))
                test.assertEqual((open_descriptors(), working_identity()), before)


def check_order_and_close_on_exec(test: unittest.TestCase, target: Path) -> None:
    """Require that bind_socket_at opens both folder descriptors with
    O_CLOEXEC, that neither they nor the socket can be inherited, that it
    closes each folder descriptor once on success, that it opens no folder
    when the socket cannot be created, and that the open descriptors and
    the working folder end as they began on both paths. The creation check
    needs no real socket; where the OS refuses to create one, the rest
    skips."""
    before = (open_descriptors(), working_identity())
    with HelperFaults(create=OSError(errno.EMFILE, os.strerror(errno.EMFILE))) as faults:
        with test.assertRaises(OSError):
            bind_socket_at(target)
    test.assertEqual(faults.opened, [], "a folder was opened before the socket")
    test.assertEqual((open_descriptors(), working_identity()), before)
    require_unix_socket(test)
    with HelperFaults(bind="pass") as faults:
        listener = bind_socket_at(target)
    try:
        test.assertEqual(len(faults.opened), 2)
        for flags, _descriptor in faults.opened:
            test.assertTrue(flags & os.O_CLOEXEC, "a folder descriptor lacks O_CLOEXEC")
        test.assertEqual(faults.inheritable, [False, False])
        test.assertEqual(sorted(faults.closed), sorted(fd for _flags, fd in faults.opened))
        test.assertFalse(listener.get_inheritable())
    finally:
        listener.close()
    test.assertEqual((open_descriptors(), working_identity()), before)


def bind_socket(path: Path) -> None:
    """Bind a Unix socket at ``path`` through its final name only and close
    it, which leaves the socket file in place at any folder depth the file
    system accepts."""
    bind_socket_at(path).close()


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
    open by the gate before the thread begins to wait would go unrecorded,
    so that race can only hide an open, never report one that did not
    happen.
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
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        self._saved = (gate.REPO_ROOT, gate.MANIFEST, gate.CLAUDE_MANIFEST, gate.MARKETPLACE)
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
            [sys.executable, "-I", "-c", DRIVER, str(MODULE_PATH), str(gate.REPO_ROOT)],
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
        case cannot set up the state it tests, so it skips with a message
        that names ``kind``, ``path`` relative to the fixture root and the
        error.
        Any other error, such as a path that already exists or a final name
        longer than a socket address holds, is raised, so the case errors. A
        socket is bound through its final name from inside its parent folder,
        so the depth of the path does not matter; bind_socket_at reports the
        OS refusing it only as SocketRefused, from creating the socket or
        from bind, which skips here with the OSError it carries, and a fault
        in its folder work or its cleanup is a RuntimeError, which is not
        caught here."""
        try:
            create(*args)
        except SocketRefused as refused:
            self.skipTest(f"the OS refused to make {kind} at {path.relative_to(gate.REPO_ROOT).as_posix()}: {refused.error}")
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
        # not read from REFUSAL_ERRNOS, so a change to that set fails too,
        # with a message equal to the one that names the kind, the path and
        # the error, for a test node at cleanlanguage/node and for a FIFO at
        # LICENSE.fifo in the fixture root, so a message that drops any of
        # the 3, names 1 fixed kind or puts every path under cleanlanguage/
        # fails.
        # It must raise, not skip, each error of a fixed set, and the case
        # tries no other error for a raise: an OSError with a message and a
        # path for each other errno that the errno module names and for the
        # number 1 above the highest it names, 1 OSError with no errno whose
        # message is "AF_UNIX path too long" (as Python raises for a socket
        # path longer than a socket address holds) and 1 ValueError, which
        # is not an OSError, whose message is "embedded null character in
        # path". A skip counts as a pass in unittest, so a skip on any of
        # them is caught here and fails the subtest; a skip only on an error
        # outside that set is not, as the module docstring's residuals say.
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
        # A refusal that bind_socket_at reports, from creating the socket or
        # from bind, skips with the OSError that it carries.
        socket_node = gate.REPO_ROOT / "cleanlanguage" / "socket"
        for step, code in (("create", errno.EAFNOSUPPORT), ("bind", errno.EPERM)):
            with self.subTest(refused=step):
                refusal = OSError(code, os.strerror(code), str(socket_node))
                with self.assertRaises(unittest.SkipTest) as caught:
                    self.make_node("a Unix socket", socket_node, raise_error, SocketRefused(step, refusal))
                self.assertEqual(str(caught.exception),
                                 f"the OS refused to make a Unix socket at cleanlanguage/socket: {refusal}")
        others = [(errno.errorcode[code], OSError(code, os.strerror(code), str(path)))
                  for code in sorted(set(errno.errorcode) - refusals)]
        unnamed = max(errno.errorcode) + 1
        others += [
            (f"unnamed errno {unnamed}", OSError(unnamed, "an errno that the errno module does not name", str(path))),
            ("no errno", OSError("AF_UNIX path too long")),
            ("ValueError", ValueError("embedded null character in path")),
            ("RuntimeError", RuntimeError("cannot close the descriptor of the parent")),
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

    def test_bind_socket_holds_at_any_depth(self):
        # bind_socket_at binds through the final name from inside the parent
        # folder, so a socket path longer than a socket address holds still
        # binds. The case tests the helper directly and runs no gate. Every
        # OSError of the helper's folder work must arrive as RuntimeError,
        # since EACCES, a refusal errno, would otherwise make make_node skip
        # the case; each of the 4 wrappers has a subtest that errors without
        # it, and the symlink subtest fails without O_NOFOLLOW, at its
        # assertRaises. The error subtests come before any deep bind, so they
        # hold where the OS refuses bind itself. Every chmod sits inside a try
        # whose finally restores mode 0700, so the fixture stays removable.
        try:
            socket.socket(socket.AF_UNIX).close()
        except OSError as error:
            if error.errno not in CREATE_REFUSAL_ERRNOS:
                raise
            self.skipTest(f"the OS refused to create a Unix socket: {error}")
        base = gate.REPO_ROOT / "bind"
        base.mkdir()
        as_root = "root ignores folder modes, so this subtest needs a uid other than 0"

        def identity():
            info = os.stat(".")
            return info.st_dev, info.st_ino

        with self.subTest(parent="a symlink"):
            real = base / "real"
            real.mkdir()
            link = base / "link"
            link.symlink_to(real)
            with self.assertRaises(RuntimeError):
                bind_socket_at(link / "socket")
            self.assertEqual(os.listdir(real), [])
        with self.subTest(parent="missing"):
            with self.assertRaises(RuntimeError):
                bind_socket_at(base / "missing" / "socket")
        with self.subTest(parent="mode 0300"):
            if os.geteuid() == 0:
                self.skipTest(as_root)
            unreadable = base / "unreadable"
            unreadable.mkdir()
            try:
                os.chmod(unreadable, 0o300)
                with self.assertRaises(RuntimeError):
                    bind_socket_at(unreadable / "socket")
            finally:
                os.chmod(unreadable, 0o700)
        with self.subTest(working_folder="mode 0300"):
            if os.geteuid() == 0:
                self.skipTest(as_root)
            working = base / "working"
            working.mkdir()
            target = base / "target-of-working"
            target.mkdir(mode=0o700)
            kept = os.open(".", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
            try:
                os.chdir(working)
                os.chmod(working, 0o300)
                with self.assertRaises(RuntimeError):
                    bind_socket_at(target / "socket")
            finally:
                attempt_each(lambda: os.chmod(working, 0o700), lambda: os.fchdir(kept),
                             lambda: os.close(kept))
        with self.subTest(parent="mode 0400"):
            if os.geteuid() == 0:
                self.skipTest(as_root)
            unsearchable = base / "unsearchable"
            unsearchable.mkdir()
            before = identity()
            try:
                os.chmod(unsearchable, 0o400)
                with self.assertRaises(RuntimeError):
                    bind_socket_at(unsearchable / "socket")
            finally:
                os.chmod(unsearchable, 0o700)
            self.assertEqual(identity(), before)
        with self.subTest(working_folder="return refused"):
            # No folder mode lets the helper save the working folder and
            # then refuses the return, so the second fchdir is made to fail.
            # The first one really enters the parent, so the process stays
            # there, and the finally returns through a kept descriptor.
            target = base / "target-of-return"
            target.mkdir(mode=0o700)
            real_fchdir = os.fchdir
            calls = []

            def fchdir_once(fd):
                calls.append(fd)
                if len(calls) == 1:
                    return real_fchdir(fd)
                raise OSError(errno.EACCES, os.strerror(errno.EACCES))

            kept = os.open(".", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
            try:
                os.fchdir = fchdir_once
                with self.assertRaises(RuntimeError):
                    bind_socket_at(target / "socket")
                info = os.stat(target)
                self.assertEqual(identity(), (info.st_dev, info.st_ino))
            finally:
                os.fchdir = real_fchdir
                attempt_each(lambda: os.fchdir(kept), lambda: os.close(kept))
        target = gate.REPO_ROOT / ("d" * 60) / ("e" * 60) / ("f" * 60) / "socket"
        target.parent.mkdir(parents=True)
        self.assertGreaterEqual(len(os.fsencode(target)), 200)
        before = identity()
        try:
            self.make_node("a Unix socket", target, bind_socket, target)
        finally:
            self.assertEqual(identity(), before)
        self.assertTrue(stat.S_ISSOCK(REAL_LSTAT(target).st_mode))
        with self.subTest(again="the same name"):
            with self.assertRaises(OSError) as caught:
                bind_socket_at(target)
            self.assertEqual(caught.exception.errno, errno.EADDRINUSE)
            self.assertEqual(identity(), before)
        with self.subTest(again="a dangling symlink"):
            link = target.parent / "dangling"
            absent = target.parent / "absent"
            link.symlink_to(absent)
            with self.assertRaises(OSError) as caught:
                bind_socket_at(link)
            self.assertEqual(caught.exception.errno, errno.EADDRINUSE)
            self.assertTrue(link.is_symlink())
            self.assertFalse(os.path.lexists(absent))

    def test_bind_socket_reads_refusals_at_create_and_bind_alone(self):
        # Errors injected through HelperFaults, so the case holds where the
        # OS refuses bind itself; see check_refusal_reading.
        target = gate.REPO_ROOT / "bind-refusals" / "socket"
        target.parent.mkdir()
        check_refusal_reading(self, target)

    def test_bind_socket_cleanup_errors_never_read_as_refusals(self):
        # Through make_node and bind_socket, so a skip there fails; see
        # check_cleanup_failures.
        base = gate.REPO_ROOT / "bind-cleanup"
        base.mkdir()
        check_cleanup_failures(self, base / "socket", base / "missing" / "socket",
                               lambda path: self.make_node("a Unix socket", path, bind_socket, path))

    def test_bind_socket_order_and_close_on_exec(self):
        # See check_order_and_close_on_exec.
        target = gate.REPO_ROOT / "bind-order" / "socket"
        target.parent.mkdir()
        check_order_and_close_on_exec(self, target)

    def test_attempt_each_attempts_every_step(self):
        # The cases restore folder modes, the working folder and their kept
        # descriptors through attempt_each, so a failed restore never stops
        # the ones after it: every step must run, and the first error must
        # be raised, with a note for the later one.
        calls = []
        first = OSError(errno.EPERM, "first")
        later = OSError(errno.EBADF, "later")

        def failing(error, label):
            def step():
                calls.append(label)
                raise error
            return step

        with self.assertRaises(OSError) as caught:
            attempt_each(failing(first, "a"), lambda: calls.append("b"), failing(later, "c"),
                         lambda: calls.append("d"))
        self.assertIs(caught.exception, first)
        self.assertEqual(calls, ["a", "b", "c", "d"])
        self.assertEqual(caught.exception.__notes__, [f"then {later!r}"])
        calls.clear()
        attempt_each(lambda: calls.append("a"), lambda: calls.append("b"))
        self.assertEqual(calls, ["a", "b"])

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


if __name__ == "__main__":
    program = unittest.main(exit=False)
    # unittest's own skip records; a subtest's id carries its parameters.
    for test, reason in program.result.skipped:
        print(f"test-agent-plugin-manifest: skipped {test.id()}: {reason}", file=sys.stderr)
    sys.exit(0 if program.result.wasSuccessful() else 1)
