#!/usr/bin/env python3
"""Record every Python child of the battery in which site runs, and check the record.

tools/run_all_checks.sh arms a ledger before its first run line, marks the begin and the end
of each run line, and checks the ledger after the last one. Subcommands, each exiting 1 with a
message on error:

  create DIR                   refuse a nonempty DIR; build a venv at DIR/venv (system site
                               packages, symlinks, no pip) from the base interpreter, so this
                               also works when started from inside another venv; write the
                               module _cl_site_ledger.py and the hook 00-cl-site-ledger.pth
                               into its purelib; create DIR/ledger.jsonl (mode 0600, O_EXCL);
                               run the arming canary and require exactly one record.
  mark DIR begin TEXT          append one begin mark for the run line TEXT.
  mark DIR end STATUS TEXT     append one end mark carrying the exit status of TEXT.
  check DIR BATTERY_PID        run the closing canary, then check every line of the ledger
                               against tools/battery-site-ledger.tsv; on success remove DIR,
                               on failure keep it and print its path.

Each child whose site processes the venv purelib imports the module through the .pth, which
appends one JSON line (pid, ppid, sys.executable and the raw sys.orig_argv, escaped to ASCII)
to the ledger in one os.write. The module imports only os and sys, which site has already
loaded, so it changes no import a child makes later. Normalization of the argv happens in
create and check, never in the child.

A hook error fails closed, as plan 396 states: the child runs no program text, exits 97,
writes one stderr line when stderr accepts it, and leaves no record. The .pth guard catches
BaseException around the module import (site.addpackage would otherwise print a traceback
and carry on) and writes "cl-site-ledger: hook import failed"; the module wraps its whole
body the same way and writes "cl-site-ledger: record failed"; each calls os._exit(97) in a
finally, so the exit holds even with fd 2 closed. A ledger folder that cannot take a record
therefore never lets a child run unrecorded: a launcher that checks the exit fails visibly,
and a failed closing canary fails check. A launcher that tolerates any exit hides the error
from the battery, as the plan's residual R12 says. A second site pass in one child finds the
module cached and adds no record. The ledger path is spliced into the module by repr, so any
DIR spelling installs correctly. A launch with -S runs no site and leaves no record.

The canary launches, ``DIR/venv/bin/python3 -I -c pass NONCE``, deliberately omit -S: they
exist to prove that site runs the hook.

Residuals: an added hook import of a module that the plain child's start up also loads
(os, sys and stat, or importlib.util, which the system site .pth files load later in the
same start up) is unobservable by the tests, by design; a capped child whose ledger is empty
at launch may leave a truncated first line, which check reports as a parse failure.

check fails, naming the cause, on: a missing, symlinked or unreadable ledger; undecodable
ledger bytes; a line that is not one JSON object of the known shape; a partial last line; a
lost arming canary; a failed closing canary; a ledger with no mark (only canaries);
unbalanced marks; a record with no enclosing begin mark; a record that is neither matched by
a row of its run line nor the top-level exemption; a stale row (one whose run line was never
marked, so it was renamed, removed or did not run, or one with zero matches under a run line
whose end mark carries status 0); and a malformed or duplicate row, an unknown CLASS, an
empty REASON, or an ANCHOR whose file or line is missing or whose line names no launch.
check names every bad row, not only the first. When any row is bad, check still runs the
canary and mark checks but matches no record and judges no row stale, and it says so in one
line, so a bad row fails the run as itself and not as a flood of unlisted launches.
Every record is matched against the rows of its run line first, so a row matched by a top-
level record still counts; the top-level exemption then accepts an unmatched record only when
it is the first record of a pid whose ppid is BATTERY_PID and whose argv equals the words of
the current run line.

Allowlist rows, tab-separated: RUN-LINE, ARGV-PATTERN (a regular expression that must match
the whole shlex-joined normalized argv, in which check also reads the ledger DIR as <ledger>,
the repository root as <repo> and each folder name directly under the temporary directory,
when a slash follows it, as <tmp>, and a folder named as a whole path as <tmp> only when its
name has the mkdtemp shape (a known prefix and 8 random characters), so a row does not depend
on the checkout path or a random folder name while distinct files under the temporary
directory stay distinct; an element that starts with the temporary directory spelled relative
to the repository root, then a slash, reads that prefix as <reltmp>, so a row for a relative
path does not depend on the checkout depth), ANCHOR
(repo-relative path:line of the launch), CLASS and REASON. Lines that start with # are comments.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import venv
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ALLOWLIST = REPO / "tools" / "battery-site-ledger.tsv"
CLASSES = frozenset(
    ("NEEDS_SITE", "PINNED", "GATE_ARGS", "PROBE", "RECORD", "REPLAY", "VENDORED")
)
LEDGER = "ledger.jsonl"
NONCE_FILE = "nonce"
MODULE = "_cl_site_ledger"
PTH = "00-cl-site-ledger.pth"
# An ANCHOR line must name a launch: a python word, an executable reference, an interpreter
# constant, a subprocess or exec call, or a call of a run function (the line that runs a
# replayed script). A line that drifted to a blank line, a fi, a function head or most
# comments names none of these, so load_allowlist reads it as a stale anchor. The check is
# textual: a comment that names python still passes it, which the row review must catch.
# One folder name directly under the temporary directory, read only when a slash follows it:
# a space or a single quote may sit inside the name (mkdtemp prefixes may hold both) but only
# before a character that is neither a slash nor white space, so the name never runs into
# the next path of a -c program and a file directly under the temporary directory is kept.
TMP_FOLDER = r"/(?:[^/\s'\"\]]|[ '](?=[^/\s]))+(?=/)"
# A folder that tempfile.mkdtemp or TemporaryDirectory made directly under the temporary
# directory, named as a whole path (no slash follows it, as when a test passes the folder
# itself), also reads <tmp>, but only in the exact shape tempfile gives: one of these known
# prefixes and then 8 characters from [a-z0-9_], ending where the path ends. Any other name
# directly under the temporary directory (/tmp/a.py, /tmp/tmpab12cd34.py, a -c program that
# names two such files) is kept, so distinct temporary scripts and files stay distinct.
MKDTEMP_PREFIXES = (
    "tmp",
    "orch-enum-",
    "orch-migrate-",
    "orch-stage1-",
    "orch-stage2-",
    "orch-stage2-starts-",
    "orch-time-limits-",
)
MKDTEMP_FOLDER = (
    "/(?:" + "|".join(re.escape(prefix) for prefix in MKDTEMP_PREFIXES) + ")"
    + r"[a-z0-9_]{8}(?![^/\s'\"\]])"
)
ANCHOR_LAUNCH = re.compile(r"python|executable|\bPY\b|subprocess|\bexec\w*\(|\brun\w*\(")

# The .pth guard, parsed by exec inside the .pth line and spliced into it by one repr. site
# wraps the exec of a .pth line in except Exception and carries on, so the guard catches
# BaseException itself and ends the child with exit 97, even with fd 2 closed, where the
# os.write raises and the inner finally still exits.
PTH_BLOCK = (
    "try:\n"
    " import _cl_site_ledger\n"
    "except BaseException:\n"
    " try:\n"
    "  os.write(2, b'cl-site-ledger: hook import failed\\n')\n"
    " finally:\n"
    "  os._exit(97)"
)
HOOK_EXIT = 97

MODULE_TEXT = r'''"""Battery site ledger hook, written by tools/battery-site-ledger.py create."""
import os
import sys

try:
    _LEDGER = {ledger!r}

    def _esc(text):
        out = []
        for ch in text:
            o = ord(ch)
            if ch == '"' or ch == "\\":
                out.append("\\" + ch)
            elif 0x20 <= o < 0x7F:
                out.append(ch)
            elif o > 0xFFFF:
                o -= 0x10000
                out.append("\\u%04x\\u%04x" % (0xD800 + (o >> 10), 0xDC00 + (o & 0x3FF)))
            else:
                out.append("\\u%04x" % o)
        return "".join(out)

    _argv = list(getattr(sys, "orig_argv", sys.argv))
    _data = (
        '{{"kind":"record","pid":' + str(os.getpid())
        + ',"ppid":' + str(os.getppid())
        + ',"executable":"' + _esc(sys.executable)
        + '","argv":[' + ",".join('"' + _esc(_e) + '"' for _e in _argv) + "]}}\n"
    ).encode("ascii")
    _fd = os.open(_LEDGER, os.O_WRONLY | os.O_APPEND)
    try:
        _written = os.write(_fd, _data)
    finally:
        os.close(_fd)
    if _written != len(_data):
        raise OSError("short ledger write")
except BaseException:
    try:
        os.write(2, b"cl-site-ledger: record failed\n")
    finally:
        os._exit(97)
'''


def pth_line(directory: Path) -> str:
    return "import os; exec(" + repr(PTH_BLOCK) + ")\n"


def module_text(directory: Path) -> str:
    return MODULE_TEXT.format(ledger=str(directory / LEDGER))


class LedgerError(Exception):
    """One cause that fails a subcommand."""


def fail(message: str) -> int:
    print(f"battery-site-ledger: {message}", file=sys.stderr)
    return 1


def venv_bin(directory: Path) -> str:
    return os.path.normpath(os.path.abspath(str(directory / "venv" / "bin")))


def canary_argv(directory: Path, nonce: str) -> list[str]:
    return [str(directory) + "/venv/bin/python3", "-I", "-c", "pass", nonce]


def expected_canary(nonce: str) -> list[str]:
    return ["<venv>/python3", "-I", "-c", f"<c:{digest('pass')}>", nonce]


def digest(element: str) -> str:
    data = element.encode("utf-8", "surrogateescape")
    return hashlib.sha256(data).hexdigest()[:12]


def normalize(argv: list[str], bin_path: str, local=None) -> list[str]:
    """Normalize a recorded argv for matching: the venv interpreter, -c programs, long elements.

    LOCAL, when given, maps each element but argv[0] before any digest (see localize).
    """
    out = []
    options = True
    program_next = False
    skip_next = False
    for index, element in enumerate(argv):
        if local is not None and index > 0:
            element = local(element)
        if program_next:
            out.append("<c:" + digest(element) + ">")
            program_next = False
            continue
        if index == 0:
            norm = os.path.normpath(element)
            if os.path.dirname(norm) == bin_path:
                element = "<venv>/" + os.path.basename(norm)
            elif local is not None:
                element = local(element)
        elif skip_next:
            skip_next = False
        elif options:
            if element in ("-W", "-X", "--check-hash-based-pycs"):
                skip_next = True
            elif element == "-c" or (
                element.startswith("-")
                and not element.startswith("--")
                and element[1:].isalpha()
                and element.endswith("c")
            ):
                program_next = True
                options = False
            elif element == "-" or not element.startswith("-") or element == "-m":
                options = False
        if len(element) > 256:
            element = "<long:" + digest(element) + ">"
        out.append(element)
    return out


def localize(element: str, directory: Path, repo: Path, tmp: str) -> str:
    """Replace host paths in one argv element with fixed tokens, longest first.

    The ledger DIR reads <ledger>, the repository root reads <repo>, and each folder name
    directly under the temporary directory (mktemp and mkdtemp names are random) reads
    <tmp>, so a row matches a run from any checkout path on any host. Only a folder, a name
    followed by a slash, reads <tmp>; the rest of the path is kept, so two distinct scripts
    or files under the temporary directory (/tmp/a.py and /tmp/b.py, or <tmp>/a.py and
    <tmp>/b.py in two random folders) stay distinct, in an argv element and in a -c program
    alike, and only the random folder name is read as fixed. A folder named as a whole path,
    with no slash after it, reads <tmp> only when its name has the mkdtemp shape of
    MKDTEMP_FOLDER (a known prefix and 8 random characters).

    An element that starts with the temporary directory spelled relative to the repository
    root (os.path.relpath(tmp, repo), then a slash) has that prefix read as <reltmp>, the
    way a test that passes a path relative to the battery's working folder spells it. So
    ../orch-enum-ab12cd34/TODO.md from a checkout one level below the temporary directory
    and ../../orch-enum-ab12cd34/TODO.md from one two levels below both read
    <reltmp>/orch-enum-ab12cd34/TODO.md. Only that exact prefix, at the start of the element,
    is read; any other relative path is kept, and the rest of the element is kept as is.
    """
    for path, token in ((str(directory), "<ledger>"), (str(repo), "<repo>")):
        if path not in ("", "/"):
            element = re.sub(re.escape(path) + r"(?![^/\s'\"\]])", token, element)
    if tmp not in ("", "/"):
        # Read the relative prefix first: from a checkout outside the temporary directory
        # the relative spelling ends in the absolute one (../../tmp/...), which the two
        # substitutions below would otherwise rewrite into ../..<tmp>/...
        relative = os.path.relpath(tmp, str(repo))
        if relative != "." and element.startswith(relative + "/"):
            element = "<reltmp>" + element[len(relative):]
        element = re.sub(re.escape(tmp) + TMP_FOLDER, "<tmp>", element)
        element = re.sub(re.escape(tmp) + MKDTEMP_FOLDER, "<tmp>", element)
    return element


def append_line(path: Path, obj: dict) -> None:
    data = (json.dumps(obj, ensure_ascii=True, separators=(",", ":")) + "\n").encode("ascii")
    fd = os.open(str(path), os.O_WRONLY | os.O_APPEND)
    try:
        written = os.write(fd, data)
    finally:
        os.close(fd)
    if written != len(data):
        raise LedgerError(f"short write to {path}")


def read_ledger(path: Path) -> list[dict]:
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        raise LedgerError(f"ledger missing: {path}") from None
    except OSError as exc:
        raise LedgerError(f"ledger unreadable: {path}: {exc}") from None
    if stat.S_ISLNK(info.st_mode):
        raise LedgerError(f"ledger is a symlink: {path}")
    if not stat.S_ISREG(info.st_mode):
        raise LedgerError(f"ledger is not a regular file: {path}")
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise LedgerError(f"ledger unreadable: {path}: {exc}") from None
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError:
        raise LedgerError(f"ledger bytes undecodable: {path}") from None
    if text and not text.endswith("\n"):
        raise LedgerError("partial record: the last ledger line has no line feed")
    entries = []
    for number, line in enumerate(text.split("\n")[:-1], 1):
        try:
            obj = json.loads(line)
        except ValueError:
            raise LedgerError(f"ledger line {number} is not JSON") from None
        if not known_shape(obj):
            raise LedgerError(f"ledger line {number} is not of the known shape")
        entries.append(obj)
    return entries


def is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def known_shape(obj: object) -> bool:
    if not isinstance(obj, dict):
        return False
    kind = obj.get("kind")
    if kind == "record":
        return (
            set(obj) == {"kind", "pid", "ppid", "executable", "argv"}
            and is_int(obj["pid"])
            and is_int(obj["ppid"])
            and isinstance(obj["executable"], str)
            and isinstance(obj["argv"], list)
            and all(isinstance(e, str) for e in obj["argv"])
        )
    if kind == "mark":
        if obj.get("mark") == "begin":
            return set(obj) == {"kind", "mark", "text"} and isinstance(obj["text"], str)
        if obj.get("mark") == "end":
            return (
                set(obj) == {"kind", "mark", "status", "text"}
                and is_int(obj["status"])
                and isinstance(obj["text"], str)
            )
    return False


class AllowlistError(LedgerError):
    """A malformed allowlist: PROBLEMS holds one cause per bad row, in file order."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


def row_problem(number: int, line: str, seen: set) -> tuple[str | None, tuple | None]:
    """Validate one allowlist row: return (cause, None) for a bad row, (None, row) otherwise."""
    fields = line.split("\t")
    if len(fields) != 5:
        return f"allowlist row {number}: expected 5 tab-separated fields", None
    run_line, pattern, anchor, cls, reason = fields
    if not run_line.strip() or not pattern:
        return f"allowlist row {number}: empty RUN-LINE or ARGV-PATTERN", None
    try:
        compiled = re.compile(pattern)
    except re.error as exc:
        return f"allowlist row {number}: pattern does not compile: {exc}", None
    file_part, sep, line_part = anchor.rpartition(":")
    if not sep or not file_part or not line_part.isdigit() or int(line_part) < 1:
        return f"allowlist row {number}: ANCHOR is not path:line", None
    anchor_path = REPO / file_part
    try:
        anchor_text = anchor_path.read_bytes().decode("utf-8", "replace")
    except OSError:
        return f"allowlist row {number}: ANCHOR file missing: {file_part}", None
    anchor_lines = anchor_text.split("\n")[:-1]
    if int(line_part) > len(anchor_lines):
        return f"allowlist row {number}: ANCHOR line missing: {anchor}", None
    if not ANCHOR_LAUNCH.search(anchor_lines[int(line_part) - 1]):
        return (
            f"allowlist row {number}: stale ANCHOR {anchor}: the line names no interpreter launch",
            None,
        )
    if cls not in CLASSES:
        return f"allowlist row {number}: unknown CLASS {cls!r}", None
    if not reason.strip():
        return f"allowlist row {number}: empty REASON", None
    key = (run_line, pattern)
    if key in seen:
        return f"allowlist row {number}: duplicate row", None
    seen.add(key)
    return None, (run_line, pattern, compiled, anchor, cls, reason)


def load_allowlist(path: Path) -> list[tuple[str, str, re.Pattern, str, str, str]]:
    """Load every row; on any bad row raise AllowlistError naming every bad row, not the first.

    The first fault of each row is its cause; the remaining rows are still read, so one
    run of check names all the bad rows at once.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise AllowlistError([f"allowlist unreadable: {path}: {exc}"]) from None
    rows = []
    problems = []
    seen = set()
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        problem, row = row_problem(number, line, seen)
        if problem is not None:
            problems.append(problem)
        else:
            rows.append(row)
    if problems:
        raise AllowlistError(problems)
    return rows


def purelib(directory: Path) -> Path:
    python = str(directory) + "/venv/bin/python3"
    program = "import sysconfig; print(sysconfig.get_path('purelib'))"
    result = subprocess.run(
        [python, "-I", "-S", "-c", program], capture_output=True, text=True, check=False
    )
    if result.returncode != 0 or not result.stdout.strip():
        raise LedgerError("cannot read the venv purelib")
    return Path(result.stdout.strip())


def cmd_create(directory: Path) -> int:
    directory = Path(os.path.abspath(str(directory)))
    if directory.exists() and (not directory.is_dir() or any(directory.iterdir())):
        raise LedgerError(f"refusing a nonempty or non-folder DIR: {directory}")
    directory.mkdir(parents=True, exist_ok=True)
    venv.EnvBuilder(system_site_packages=True, symlinks=True, with_pip=False).create(
        str(directory / "venv")
    )
    lib = purelib(directory)
    ledger = directory / LEDGER
    (lib / f"{MODULE}.py").write_text(module_text(directory), encoding="utf-8")
    (lib / PTH).write_text(pth_line(directory), encoding="utf-8")
    os.close(os.open(str(ledger), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
    nonce = secrets.token_hex(16)
    (directory / NONCE_FILE).write_text(nonce + "\n", encoding="ascii")
    result = subprocess.run(canary_argv(directory, nonce), check=False)
    if result.returncode != 0:
        raise LedgerError(f"arming canary exited {result.returncode}")
    entries = read_ledger(ledger)
    if len(entries) != 1 or entries[0].get("kind") != "record" or (
        normalize(entries[0]["argv"], venv_bin(directory)) != expected_canary(nonce)
    ):
        raise LedgerError("arming canary unrecorded: the ledger does not hold exactly its record")
    return 0


def cmd_mark(directory: Path, args: list[str]) -> int:
    ledger = directory / LEDGER
    if len(args) == 2 and args[0] == "begin":
        append_line(ledger, {"kind": "mark", "mark": "begin", "text": args[1]})
        return 0
    if len(args) == 3 and args[0] == "end":
        try:
            status = int(args[1])
        except ValueError:
            raise LedgerError(f"end status is not an integer: {args[1]!r}") from None
        append_line(ledger, {"kind": "mark", "mark": "end", "status": status, "text": args[2]})
        return 0
    raise LedgerError("usage: mark DIR begin TEXT | mark DIR end STATUS TEXT")


def check_entries(
    directory: Path, battery_pid: int, entries: list[dict], rows: list | None, closing: str
) -> list[str]:
    """Check the canaries, the marks and every record; ROWS None checks no record against rows.

    cmd_check passes None when the allowlist is malformed: the canary, mark and enclosing
    begin checks still run, because they do not depend on the rows, but no record is
    matched and no row is judged stale, so a bad row is never reported as unlisted launches.
    """
    causes = []
    match = rows is not None
    rows = rows or []
    bin_path = venv_bin(directory)
    ledger_dir = Path(os.path.normpath(os.path.abspath(str(directory))))
    tmp = os.path.normpath(os.path.abspath(tempfile.gettempdir()))
    entries = [
        dict(
            entry,
            argv=normalize(entry["argv"], bin_path, lambda e: localize(e, ledger_dir, REPO, tmp)),
        )
        if entry["kind"] == "record"
        else entry
        for entry in entries
    ]
    try:
        nonce = (directory / NONCE_FILE).read_text(encoding="ascii").strip()
    except OSError:
        nonce = ""
    if not entries or entries[0].get("kind") != "record" or not nonce or (
        entries[0]["argv"] != expected_canary(nonce)
    ):
        causes.append("arming canary lost: the first ledger line is not its record")
    else:
        entries = entries[1:]
    if not entries or entries[-1].get("kind") != "record" or (
        entries[-1]["argv"] != expected_canary(closing)
    ):
        causes.append("closing canary unrecorded: the last ledger line is not its record")
    else:
        entries = entries[:-1]
    matches = [0] * len(rows)
    passed_lines = set()
    begun_lines = set()
    seen_pids = set()
    current = None
    if not any(entry["kind"] == "mark" for entry in entries):
        causes.append("no run line marked: the ledger holds only canaries")
    for entry in entries:
        if entry["kind"] == "mark":
            if entry["mark"] == "begin":
                begun_lines.add(entry["text"])
                if current is not None:
                    causes.append(f"unbalanced marks: begin of {entry['text']!r} inside {current!r}")
                current = entry["text"]
            else:
                if current != entry["text"]:
                    causes.append(f"unbalanced marks: end of {entry['text']!r} without its begin")
                elif entry["status"] == 0:
                    passed_lines.add(current)
                current = None
            continue
        first = entry["pid"] not in seen_pids
        seen_pids.add(entry["pid"])
        argv_text = shlex.join(entry["argv"])
        if current is None:
            causes.append(f"record with no enclosing begin mark: {argv_text}")
            continue
        if not match:
            continue
        try:
            words = shlex.split(current)
        except ValueError:
            words = None
        # Allowlist matching runs for every record, the top-level one included, so a row
        # matched only by a run line's own python3 counts as matched; the exemption below
        # only decides whether an unmatched record fails.
        hit = False
        for index, row in enumerate(rows):
            if row[0] == current and row[2].fullmatch(argv_text):
                matches[index] += 1
                hit = True
        if hit:
            continue
        if first and entry["ppid"] == battery_pid and entry["argv"] == words:
            continue
        causes.append(f"unlisted record under {current!r}: {argv_text}")
    if current is not None:
        causes.append(f"unbalanced marks: {current!r} has no end mark")
    for index, row in enumerate(rows):
        if row[0] not in begun_lines:
            causes.append(
                f"stale row (anchor {row[3]}): its run line {row[0]!r} was never marked, "
                "so it was renamed, removed or did not run"
            )
        elif matches[index] == 0 and row[0] in passed_lines:
            causes.append(f"stale row (anchor {row[3]}): no match under {row[0]!r}, which passed")
    return causes


def cmd_check(directory: Path, battery_pid: int) -> int:
    # A malformed allowlist stops the matching but not the check: every bad row is named,
    # one line says that no record was matched, and the run still fails. Matching against
    # the valid rows alone would report each launch of a bad row as an unlisted record,
    # which is false (the launch is listed, by a bad row) and grows with the battery.
    causes = []
    rows = None
    try:
        rows = load_allowlist(ALLOWLIST)
    except AllowlistError as exc:
        causes.extend(exc.problems)
        causes.append(
            f"no record matched: the allowlist is malformed ({len(exc.problems)} cause(s) "
            "above); fix it and run the battery again"
        )
    closing = secrets.token_hex(16)
    ledger = directory / LEDGER
    entries = None
    try:
        read_ledger(ledger)
        result = subprocess.run(canary_argv(directory, closing), check=False)
        if result.returncode != 0:
            causes.append(f"closing canary exited {result.returncode}")
        entries = read_ledger(ledger)
    except (LedgerError, OSError) as exc:
        causes.append(str(exc))
    if entries is not None:
        causes.extend(check_entries(directory, battery_pid, entries, rows, closing))
    if causes:
        for cause in causes:
            print(f"battery-site-ledger: {cause}", file=sys.stderr)
        print(f"battery-site-ledger: ledger kept at {directory}", file=sys.stderr)
        return 1
    shutil.rmtree(directory)
    return 0


def main(argv: list[str]) -> int:
    try:
        if len(argv) == 2 and argv[0] == "create":
            return cmd_create(Path(argv[1]))
        if len(argv) >= 3 and argv[0] == "mark":
            return cmd_mark(Path(argv[1]), argv[2:])
        if len(argv) == 3 and argv[0] == "check":
            try:
                battery_pid = int(argv[2])
            except ValueError:
                return fail(f"BATTERY_PID is not an integer: {argv[2]!r}")
            return cmd_check(Path(argv[1]), battery_pid)
    except LedgerError as exc:
        return fail(str(exc))
    except OSError as exc:
        return fail(f"{type(exc).__name__}: {exc}")
    return fail("usage: create DIR | mark DIR begin|end ... | check DIR BATTERY_PID")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
