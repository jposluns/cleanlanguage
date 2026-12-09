#!/usr/bin/env python3
"""Record every Python child of the battery in which site runs, and check the record.

tools/run_all_checks.sh arms a ledger before its first run line, marks the begin and the end
of each run line, and checks the ledger after the last one, or from the EXIT trap that its
lines before the first run line set when no line checked it (a job of a split battery runs
those lines, one run line and a tail of its own). Subcommands, each exiting 1 with a
message on error:

  create DIR                   refuse a nonempty DIR; build a venv at DIR/venv (system site
                               packages, symlinks, no pip) from the base interpreter, so this
                               also works when started from inside another venv; write the
                               module _cl_site_ledger.py and the hook 00-cl-site-ledger.pth
                               into its purelib (PURELIB_PROGRAM names it for DIR/venv
                               without site, and a folder outside DIR/venv is refused before
                               anything is written); create DIR/ledger.jsonl (mode 0600, O_EXCL);
                               run the arming canary and require exactly one record.
  mark DIR begin TEXT          append one begin mark for the run line TEXT.
  mark DIR end STATUS TEXT     append one end mark carrying the exit status of TEXT.
  check DIR BATTERY_PID        run the closing canary, then check every line of the ledger
                               against tools/battery-site-ledger.tsv and the run lines of
                               tools/run_all_checks.sh; on success remove DIR, on failure
                               keep it and print its path.

Each child whose site processes the venv purelib loads the module through the .pth from the
absolute path that create wrote, never by an import that searches sys.path, so a module of
the same name earlier on sys.path (a PYTHONPATH entry precedes the purelib) cannot stand in
for it; a module of that name already in sys.modules from any other file fails the hook. The
module appends one JSON line (pid, ppid, sys.executable and the raw sys.orig_argv, escaped
to ASCII) to the ledger in one os.write. The module imports only os and sys, which site has already
loaded, so it changes no import a child makes later. Normalization of the argv happens in
create and check, never in the child. The child binds one thing at launch: each argv element
after argv[0] that names a path under the temporary root (an absolute path, or a relative
path joined to the working folder, read lexically, in the root's own or physical spelling)
and not inside DIR (whose venv interpreter links to the base one by design) is resolved
through symlinks (os.path.realpath), and when the resolved path differs from
the lexical one and lies outside the physical root, or is or lies inside the physical
repository root or DIR, the record carries it as "resolved": [[index, path], ...]. check
reads such an element as that physical path, so a launch reached through a link that a
test made inside the root, at any depth, reads as the file it reached (for example
<repo>/tools/x.py), even when the link is gone by the time check runs.

A hook error fails closed, as plan 396 states: the child runs no program text, exits 97,
writes one stderr line when stderr accepts it, and leaves no record. The .pth guard catches
BaseException around the module load (site.addpackage would otherwise print a traceback
and carry on) and writes "cl-site-ledger: hook import failed"; the module wraps its whole
body the same way and writes "cl-site-ledger: record failed"; each calls os._exit(97) in a
finally, so the exit holds even with fd 2 closed. A ledger folder that cannot take a record
therefore never lets a child run unrecorded: a launcher that checks the exit fails visibly,
and a failed closing canary fails check. A launcher that tolerates any exit hides the error
from the battery, as the plan's residual R12 says. A second site pass in one child finds the
module cached and adds no record. The ledger path is spliced into the module, and the module
path into the .pth, by repr, so any DIR spelling installs correctly. check makes DIR absolute
at entry, as create does, so a relative DIR gives the closing canary an absolute argv[0]. A
launch with -S runs no site and leaves no record.

The canary launches, ``DIR/venv/bin/python3 -I -c pass NONCE``, deliberately omit -S: they
exist to prove that site runs the hook.

Residuals: an added hook import of a module that the plain child's start up also loads
(os, sys and stat, or importlib.util, which the system site .pth files load later in the
same start up) is unobservable by the tests, by design; a capped child whose ledger is empty
at launch may leave a truncated first line, which check reports as a parse failure.

check fails, naming the cause, on: a missing, symlinked or unreadable ledger; undecodable
ledger bytes; a line that is not one JSON object of the known shape; a partial last line; a
missing, unreadable or malformed nonce file; a lost arming canary; a failed closing canary;
an unreadable tools/run_all_checks.sh or a run line of it that is not shell words;
unbalanced marks; a record with no enclosing begin mark; a record that is neither matched
by a row of its run line nor the top-level exemption; a stale row (one whose run line is
not a run line of tools/run_all_checks.sh, so it was renamed or removed, or one with zero
matches under a run line whose end mark carries status 0 in this ledger);
and a malformed or duplicate row, an unknown CLASS, an empty REASON, or an ANCHOR whose path
is absolute or holds a .. component, whose file is missing or unreadable, whose line is
missing, or whose line names no launch or is a function head of the shapes FUNCTION_HEAD
reads (a Python def, a shell function keyword head, or a shell name() head that opens its
brace on that line, at any indentation). The last line of an anchor
file counts as a line whether or not a line feed ends it.
check names every bad row, not only the first. When any row is bad, check still runs the
canary and mark checks but matches no record and judges no row stale, and it says so in one
line, so a bad row fails the run as itself and not as a flood of unlisted launches.
Every record is matched against the rows of its run line first, so a row matched by a top-
level record still counts; the top-level exemption then accepts an unmatched record only when
it is the first record of a pid within its run line whose ppid is BATTERY_PID and whose raw
argv, joined by one space, equals the text of the current run line, which run marks with
"$*", the words bash ran joined the same way; the mark is never parsed again, so a quoted
word of a run line (a -c program with a space) compares whole. A
nonce file that is missing, unreadable or not of the nonce shape fails check as itself.

A row's run line is judged against the text of tools/run_all_checks.sh in the checkout (each
line that starts with "run ", read as shell words and joined by one space, as run's "$*"
gives a line with no expansion), never against the marks of one ledger, so the battery may
run whole or split into jobs that each run some of its run lines (a job that runs none, or
one, of them) and arm a ledger of their own. Each ledger still fails on any record that no
row of its run line lists; a row with no match fails in the ledger whose run line passed
without it; a row whose run line is no run line of the runner fails in every ledger. A
ledger with no mark and only its canaries therefore passes: it holds no launch to list.

The children's append and the mark append open the ledger with O_NOFOLLOW, so a ledger
replaced by a symlink takes no record: the child exits 97 and mark exits 1.

The temporary root is the folder that holds DIR: tools/run_all_checks.sh makes DIR (a
mktemp folder under TMPDIR) absolute and physical (cd -P and pwd -P) and exports the folder
that holds it, so spelled, as TMPDIR for every run line, so every child that honours TMPDIR
spells the root as one absolute path with no symlink and no .. component, with no folder
added below TMPDIR's own (a socket path under it grows by no more than the physical spelling
adds). check reads <tmp> and <reltmp> from that root alone (the folder that holds DIR),
never from its own TMPDIR, so the fold is fixed once by DIR and no environment of check can
move or widen it. A spelling that names the root and the repository root or the ledger DIR
(a tie: TMPDIR set to the checkout) reads the repository or ledger token and never <tmp>,
which fails closed.

Host dependences, each failing closed as an unlisted record: a child that makes its
temporary files under another folder (a cleared environment falls back to /tmp) keeps that
path as is; the repository root and the ledger DIR read their tokens as given, as resolved,
and as spelled through the root when the root is a symlink and holds them (see host_paths),
so a spelling of either through any other symlink (a logical working folder under a linked
home folder) keeps its text; a folder directly under the root that is or holds either of
them, compared through symlinks when check runs (a link to the checkout), keeps its text;
the three paths also read their tokens as JSON text escapes them, and in no other encoding,
and a folder named in JSON text through an escaped root is never compared through symlinks.

Residual (a merge, by design): an argv names a file by its text, so two launches whose argv
are equal after the fold share a row whatever files they name. A symlink that a test makes
inside the root, at any depth, that leads outside the root or into the repository root or
DIR is read at launch (see the resolved member above), whether or not it is still there
when check runs. What stays a merge: a link inside the root to another folder inside the
root that holds neither (both name temporary files, which the fold already reads by name);
a path inside a -c program, inside JSON text, or after other text in an element (such as
--root=PATH), which the child does not resolve; a relative path whose lexical spelling is
not under the root; and a link made or changed after the child started.
A host whose PIDs wrap inside one run line, so that the run line's own python3 reuses the
pid of an earlier child of the same run line, fails that run line's top-level record.

Residual (a merge, not a fail-closed case): <tmp> is a text match, because check does not
parse a -c program and cannot tell a path from other code. It reads the temporary directory
only where no letter, digit, underscore, dot, hyphen or > comes before it, so code such as
x = a/tmp/b/2 and a path such as /private/tmp/b/x or <repo>/tmp/b/x keep their text. Code
that spells the temporary directory and a folder name after any other character, such as
x = (a)/tmp/b/2 against x = (a)/tmp/c/2, still reads <tmp> and shares one digest, so one
row matches both programs. Plan 396 lists this as residual R13.

Allowlist rows, tab-separated: RUN-LINE, ARGV-PATTERN (a regular expression that must match
the whole shlex-joined normalized argv, in which check also reads the ledger DIR as <ledger>,
the repository root as <repo> and the temporary root with one folder name directly under
it, when a slash follows the name, as <tmp> (the name alone, never code after it; at the
start of an element the name may hold any character but the slash and the colon, and
elsewhere only letters, digits, the underscore, the dot and the hyphen), and with a
folder named as a whole path as <tmp> only when its name has the mkdtemp shape (a known prefix
and 8 random characters), so a row does not depend on the checkout path or a random folder
name while distinct files under the temporary directory stay distinct; an element that
starts with the temporary directory spelled relative to the repository root and one folder
name of the mkdtemp shape reads that prefix and name as <reltmp>, unless that folder is or
holds the repository root or the ledger DIR (compared through symlinks), so a row for a
relative path depends on neither the checkout depth nor the random name; the repository
root and the ledger DIR, like the temporary directory, read as tokens only where TMP_START
admits, so a longer path that ends with either keeps its text, and only where PATH_END
admits after them, so a longer name that starts with either keeps its text while a path
list delimiter such as a colon or a comma ends them), ANCHOR (repo-relative
path:line of the launch, with no .. component), CLASS and REASON. Lines that start with #
are comments.
"""

from __future__ import annotations

import functools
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
import venv
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ALLOWLIST = REPO / "tools" / "battery-site-ledger.tsv"
RUNNER = REPO / "tools" / "run_all_checks.sh"
# A run line of the runner: a line that starts with "run ", the pattern by which the build
# host's job splitter finds the gate lines it splits the runner at.
GATE_LINE = re.compile(r"run ")
CLASSES = frozenset(
    ("NEEDS_SITE", "PINNED", "GATE_ARGS", "PROBE", "RECORD", "REPLAY", "VENDORED")
)
LEDGER = "ledger.jsonl"
NONCE_FILE = "nonce"
MODULE = "_cl_site_ledger"
PTH = "00-cl-site-ledger.pth"
# An ANCHOR line must name a launch: a python word, an executable reference, an interpreter
# constant, a subprocess or exec call, or a call of a run function (the line that runs a
# replayed script). A line that drifted to a blank line, a fi or most comments names none
# of these, and a function head (FUNCTION_HEAD, at any indentation: a Python def or async
# def, a shell head with the function keyword, or a shell head such as run_py() { that
# opens its brace on the same line) is refused even when its name holds run or python, so
# load_allowlist reads each as a stale anchor. A shell head whose body opens on a later
# line (run_py() alone) or in a subshell is not refused, because a Python call line has the
# same text. The check is textual: a comment that names python still passes it, which the
# row review must catch.
# One folder name directly under the temporary directory, read only when a slash follows it.
# The name holds only letters, digits, the underscore, the dot and the hyphen, the characters
# of every mkdtemp prefix in this tree and of the random part that mkdtemp and mktemp add, and
# it is never . or ..; so a match never crosses a quote, white space, a bracket, an operator
# or a statement end, and in a -c program it reads the folder name alone and keeps the code
# after the path, so two programs that differ after a temporary path keep distinct digests.
# A folder whose name holds any other character is kept as is there, which fails closed.
TMP_FOLDER = r"/(?!\.\.?/)[\w.-]+(?=/)"
# The same at the very start of an element, which is then a path: the name holds any
# character but the slash and the colon (a colon ends a path list), so a mkdtemp prefix with
# a space, an apostrophe, a shell metacharacter, a line feed or a letter outside ASCII reads
# <tmp> too: what follows the root at the start of an element is a path, so the name is a
# folder name whatever its characters, as a name of TMP_FOLDER's characters is.
TMP_LEAD = r"/(?!\.\.?/)[^/:]+(?=/)"
# The temporary directory reads <tmp> only where no path or name character comes before it
# (a letter, digit, underscore, dot, hyphen, or the > that ends a token already read), so
# code such as a/tmp/b/2 and a longer path that ends in the same text (/private/tmp/b/x,
# <repo>/tmp/b/x) keep their text; see the residual in the module docstring.
TMP_START = r"(?<![\w.>-])"
# The repository root and the ledger DIR end only where the path ends: at a slash, white
# space, a quote, a closing bracket, a delimiter of a path list (a colon, a comma or a
# semicolon), or the end of the element. Any other character after them (a letter, digit,
# underscore, dot, hyphen, or a name character such as +, @ or ~) makes a longer name that
# starts with either (/x/repo-old, /x/repo+2), which keeps its text, so two such names
# reached through two spellings of one path never share a text. MKDTEMP_FOLDER keeps its
# narrower end, because it folds a random name: a colon or comma after it could merge two
# files whose names differ only in their random part, so such a folder stays unread.
PATH_END = r"(?=[/\s'\"\])}:,;]|$)"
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
FUNCTION_HEAD = re.compile(
    r"\s*(?:(?:async\s+)?def\s|function\s|[\w.:-]+\s*\(\s*\)\s*\{)"
)
# An ANCHOR line number: ASCII digits alone.
ASCII_DIGITS = re.compile(r"[0-9]+")
# The canary nonce, as secrets.token_hex(16) gives it.
NONCE_SHAPE = re.compile(r"[0-9a-f]{32}")
# The interpreter options that take an argument, as CPython's getopt reads them: a short
# option letter takes the rest of its element when anything follows the letter, else the
# next element; -c and -m end the options, -W and -X do not; the one long option that takes
# an argument takes the next element.
ARG_LETTERS = frozenset("cmWX")
LONG_ARG_OPTIONS = frozenset(("--check-hash-based-pycs",))

# The program by which create asks the venv's interpreter, under -I -S, for the venv's
# purelib. Before Python 3.14 the venv prefix is set by site, which -S skips, so a plain
# sysconfig.get_path('purelib') names the base interpreter's folder; the program therefore
# passes the venv folder (its one argument) as every base of the install scheme, the venv
# scheme where sysconfig has one (Python 3.11 and later) and posix_prefix otherwise.
PURELIB_PROGRAM = (
    "import sys, sysconfig\n"
    "names = sysconfig.get_scheme_names()\n"
    "scheme = 'venv' if 'venv' in names else 'posix_prefix'\n"
    "keys = ('base', 'platbase', 'installed_base', 'installed_platbase')\n"
    "print(sysconfig.get_path('purelib', scheme, dict.fromkeys(keys, sys.argv[1])))\n"
)

# The .pth guard, parsed by exec inside the .pth line and spliced into it by one repr. site
# wraps the exec of a .pth line in except Exception and carries on, so the guard catches
# BaseException itself and ends the child with exit 97, even with fd 2 closed, where the
# os.write raises and the inner finally still exits. The guard loads the module from the
# absolute path create wrote (spliced in by repr), never by an import that searches
# sys.path, where a PYTHONPATH entry comes before the purelib and a module of the same name
# there would run instead and leave no record. It builds the module object itself, with
# only builtins and the sys and os modules that site has already loaded, so it adds nothing
# to sys.modules but its own name. A module of that name already in sys.modules is the
# cached hook of an earlier site pass only when its __file__ is that path; any other entry
# fails the hook.
PTH_BLOCK = (
    "try:\n"
    " p = {module!r}\n"
    " m = sys.modules.get('_cl_site_ledger')\n"
    " if m is None:\n"
    "  m = type(sys)('_cl_site_ledger')\n"
    "  m.__file__ = p\n"
    "  f = open(p, 'rb')\n"
    "  try:\n"
    "   c = compile(f.read(), p, 'exec')\n"
    "  finally:\n"
    "   f.close()\n"
    "  sys.modules['_cl_site_ledger'] = m\n"
    "  exec(c, m.__dict__)\n"
    " elif getattr(m, '__file__', None) != p:\n"
    "  raise ImportError('_cl_site_ledger is not the module create wrote')\n"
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
    _ROOT = {root!r}
    _REAL_ROOT = {real_root!r}
    _OWN = {own!r}
    _DIR = {dirs!r}

    def _under(path, folder):
        return path == folder or path.startswith(folder.rstrip("/") + "/")

    _resolved = []
    for _i in range(1, len(_argv)):
        _e = _argv[_i]
        if len(_e) > 4096:
            continue
        if _e[:1] == "/":
            _p = _e
        else:
            try:
                _p = os.path.join(os.getcwd(), _e)
            except OSError:
                continue
        _n = os.path.normpath(_p)
        if any(_under(_n, _d) for _d in _DIR):
            # DIR is the ledger's own folder: its venv interpreter links to the base one.
            continue
        if _under(_n, _ROOT):
            _lex = _REAL_ROOT + _n[len(_ROOT):]
        elif _under(_n, _REAL_ROOT):
            _lex = _n
        else:
            continue
        _real = os.path.realpath(_p)
        if _real != _lex and (not _under(_real, _REAL_ROOT) or any(_under(_real, _o) for _o in _OWN)):
            _resolved.append('[' + str(_i) + ',"' + _esc(_real) + '"]')
    _data = (
        '{{"kind":"record","pid":' + str(os.getpid())
        + ',"ppid":' + str(os.getppid())
        + ',"executable":"' + _esc(sys.executable)
        + '","argv":[' + ",".join('"' + _esc(_e) + '"' for _e in _argv) + "]"
        + (',"resolved":[' + ",".join(_resolved) + "]" if _resolved else "") + "}}\n"
    ).encode("ascii")
    _fd = os.open(_LEDGER, os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW)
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


def pth_line(module_path: Path) -> str:
    block = PTH_BLOCK.format(module=str(module_path))
    return "import os, sys; exec(" + repr(block) + ")\n"


def module_text(directory: Path) -> str:
    # The temporary root as check reads it (the folder that holds DIR), its physical
    # spelling, and the physical repository root and DIR, fixed when create writes the hook.
    root = os.path.dirname(os.path.normpath(str(directory)))
    own = (os.path.realpath(str(REPO)), os.path.realpath(str(directory)))
    dirs = (os.path.normpath(str(directory)), os.path.realpath(str(directory)))
    return MODULE_TEXT.format(
        ledger=str(directory / LEDGER), root=root, real_root=os.path.realpath(root), own=own,
        dirs=dirs,
    )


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


def is_canary(argv: list[str], nonce: str | None) -> bool:
    """Whether a normalized argv is the canary of NONCE, or of any nonce when NONCE is None."""
    if nonce is not None:
        return argv == expected_canary(nonce)
    return (
        len(argv) == 5
        and argv[:4] == expected_canary("")[:4]
        and NONCE_SHAPE.fullmatch(argv[4]) is not None
    )


def digest(element: str) -> str:
    data = element.encode("utf-8", "surrogateescape")
    return hashlib.sha256(data).hexdigest()[:12]


def normalize(argv: list[str], bin_path: str, local=None) -> list[str]:
    """Normalize a recorded argv for matching: the venv interpreter, -c programs, long elements.

    LOCAL, when given, maps each element but argv[0] before any digest (see localize).

    The options are read as CPython reads them (see ARG_LETTERS): -X and -W take their
    argument attached (-Xdev) or as the next element, and the options go on after them; -c
    and -m end the options, with the program or module attached or in the next element; --
    ends them before a script; a program reads <c:SHA12>, in its own element or after the
    letters it is attached to (-c<c:SHA12>, -Ic<c:SHA12>).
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
            if element == "--":
                options = False
            elif element in LONG_ARG_OPTIONS:
                skip_next = True
            elif element.startswith("--"):
                pass
            elif element == "-" or not element.startswith("-"):
                options = False
            else:
                element, options, program_next, skip_next = short_options(element)
        if len(element) > 256:
            element = "<long:" + digest(element) + ">"
        out.append(element)
    return out


def short_options(element: str) -> tuple[str, bool, bool, bool]:
    """Read one element of short options as CPython's getopt does.

    Return the element as recorded (an attached -c program read as <c:SHA12>), whether the
    options go on after it, whether the next element is a -c program, and whether the next
    element is the argument of -W or -X.
    """
    for position in range(1, len(element)):
        letter = element[position]
        if letter not in ARG_LETTERS:
            continue
        attached = element[position + 1:]
        if letter == "c":
            if attached:
                return element[: position + 1] + "<c:" + digest(attached) + ">", False, False, False
            return element, False, True, False
        if letter == "m":
            return element, False, False, False
        return element, True, False, not attached
    return element, True, False, False


def localize(element: str, directory: Path, repo: Path, tmp: str) -> str:
    """Replace host paths in one argv element with fixed tokens, longest path first.

    The ledger DIR reads <ledger>, the repository root reads <repo>, and the temporary
    directory with one folder name directly under it (mktemp and mkdtemp names are random)
    reads <tmp>, so a row matches a run from any checkout path on any host. Only a folder, a
    name followed by a slash, reads <tmp>, and only the name itself (TMP_FOLDER); the rest
    of the path, and any code after it in a -c program, is kept, so two distinct scripts or
    files under the temporary directory (/tmp/a.py and /tmp/b.py, or <tmp>/a.py and
    <tmp>/b.py in two random folders) stay distinct, in an argv element and in a -c program
    alike. A folder named as a whole path, with no slash after it, reads <tmp> only when its
    name has the mkdtemp shape of MKDTEMP_FOLDER (a known prefix and 8 random characters).

    The three paths are read in every spelling host_paths gives (as given, resolved, and the
    ledger DIR and the repository root spelled through a symlinked temporary directory),
    longest first, so whichever lies inside another is read as itself: with the checkout
    inside the temporary directory a script reads <repo>/..., in either spelling of that
    directory, and with the temporary directory inside the checkout
    (TMPDIR=<checkout>/.tmp) a random folder still reads <tmp>, not <repo>/.tmp/NAME. When
    the temporary directory is spelled as the repository root or the ledger DIR (a tie,
    TMPDIR set to the checkout), nothing under it reads <tmp>: every path under
    it reads <repo> or <ledger>, which end at PATH_END. A folder directly under the
    temporary directory that is or holds the repository root or the ledger DIR, compared
    through symlinks when check runs (holds_path), keeps its text. At the start of an
    element the folder name may hold any character but the slash and the colon
    (TMP_LEAD); elsewhere it holds only the characters of TMP_FOLDER.

    The temporary directory reads <tmp> only where no path or name character comes before it
    (TMP_START), so code such as a/tmp/b/2 keeps its text; the module docstring states the
    residual this leaves.

    An element that starts with the temporary directory spelled relative to the repository
    root (os.path.relpath(tmp, repo)) and one folder name of the mkdtemp shape directly
    under it (MKDTEMP_FOLDER) has that prefix and name read as <reltmp>, the way a test that
    passes a path relative to the battery's working folder spells it. So
    ../orch-enum-ab12cd34/TODO.md from a checkout one level below the temporary directory
    and ../../orch-enum-ab12cd34/TODO.md from one two levels below both read
    <reltmp>/TODO.md. The repository root and the ledger DIR win over <reltmp>: a folder
    that is or holds either of them, compared through symlinks (holds_path), is kept, so
    with the checkout directly under the temporary directory (relative ..) the checkout
    itself (../wt/TODO.md) and a folder of any other shape beside it (../sibling/TODO.md,
    ../tmp.x/TODO.md) are kept, and never merge with a random temporary folder. A random
    folder that lies inside the checkout, as with TMPDIR=<checkout>/.tmp (relative .tmp),
    still reads <reltmp>. The repository root and the ledger DIR read <repo> and <ledger>
    only where TMP_START admits, so a longer path that ends with either (/x/repo/a) keeps
    its text. Only that exact prefix, at the start of
    the element, is read: a relative path inside a -c program or after other text cannot be
    told from any other relative path, so reading it there would merge unrelated paths;
    such a path, and a file directly under the temporary directory spelled relatively, is
    kept, which fails closed.
    """
    if tmp not in ("", "/"):
        # Read the relative prefix first: from a checkout outside the temporary directory
        # the relative spelling ends in the absolute one (../../tmp/...), which TMP_START
        # keeps from reading as ../..<tmp>/..., but the prefix belongs to <reltmp>.
        relative = os.path.relpath(tmp, str(repo))
        found = None
        if relative != ".":
            found = re.match(re.escape(relative) + MKDTEMP_FOLDER, element)
        if found is not None:
            folder = os.path.normpath(os.path.join(str(repo), found.group(0)))
            if not any(holds_path(folder, str(own)) for own in (repo, directory)):
                element = "<reltmp>" + element[found.end():]
    def fold(found: re.Match) -> str:
        # A folder under the temporary directory that is or holds the repository root or
        # the ledger DIR, compared through symlinks (a link to the checkout), keeps its text.
        folder = found.group(0)
        if any(holds_path(folder, str(own)) for own in (repo, directory)):
            return folder
        return "<tmp>"

    for path, tokens in host_paths(str(directory), str(repo), tmp):
        start = TMP_START + re.escape(path)
        if tokens == ("<tmp>",):
            # An element that starts with the root and one folder name is a path: the name
            # may hold any character but the slash and the colon (TMP_LEAD).
            lead = re.match(re.escape(path) + TMP_LEAD, element)
            if lead is not None:
                element = fold(lead) + element[lead.end():]
            element = re.sub(start + TMP_FOLDER, fold, element)
            element = re.sub(start + MKDTEMP_FOLDER, fold, element)
            continue
        element = re.sub(start + PATH_END, tokens[0], element)
    return element


@functools.lru_cache(maxsize=None)
def host_paths(directory: str, repo: str, tmp: str) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """Every spelling of the three host paths with its tokens, longest spelling first.

    Each path reads its token as given and as resolved through symlinks (os.path.realpath).
    The ledger DIR and the repository root also read their token as spelled through the
    temporary directory as check sees it, when that directory is a symlink and holds them:
    REPO is resolved while TMPDIR may name a link, and a child that reaches the checkout
    through the link (a shell's logical pwd) then spells it <link>/wt, which must read
    <repo>, not <tmp>/..., where it would merge with a copy of the checkout in a random
    folder. A spelling of the temporary directory that is also a spelling of the repository
    root or the ledger DIR (a tie, TMPDIR set to the checkout) carries only
    their token, so localize never reads <tmp> there. "" and / are never read. Each
    spelling also reads its token as JSON text spells it (json.dumps with its default ASCII
    escapes, as the hook suites pass argv lists), so a root whose name holds a letter
    outside ASCII reads its token there too; any other encoding of a path (percent escapes,
    ascii(), shell quoting inside a -c program) keeps its text, which fails closed.
    """
    real_tmp = os.path.realpath(tmp) if tmp not in ("", "/") else tmp
    tokens: dict[str, list[str]] = {}
    for path, token in ((directory, "<ledger>"), (repo, "<repo>"), (tmp, "<tmp>")):
        if path in ("", "/"):
            continue
        real = os.path.realpath(path)
        spellings = [path, real]
        if token != "<tmp>" and real_tmp != tmp and holds_path(real_tmp, real):
            # Join the part below the resolved directory, so a link to / keeps its slash.
            spellings.append(os.path.normpath(os.path.join(tmp, os.path.relpath(real, real_tmp))))
        # A path inside JSON text (json.dumps, ASCII by default) spells a letter outside
        # ASCII, a quote or a backslash as an escape, so each spelling reads so escaped too.
        spellings += [json.dumps(spelling)[1:-1] for spelling in spellings]
        for spelling in spellings:
            if spelling in ("", "/"):
                continue
            found = tokens.setdefault(spelling, [])
            if token == "<tmp>" and found:
                # A tie: the root is spelled as the repository root or the ledger DIR. Their
                # token wins and <tmp> is never read there, so no checkout or ledger path
                # can merge with a random folder.
                continue
            if token not in found:
                found.append(token)
    return tuple(
        (spelling, tuple(found))
        for spelling, found in sorted(tokens.items(), key=lambda item: len(item[0]), reverse=True)
    )


@functools.lru_cache(maxsize=None)
def holds_path(folder: str, own: str) -> bool:
    """Whether FOLDER is OWN or holds it, both read through symlinks (os.path.realpath).

    The relative spelling joins the resolved repository root with the temporary directory
    as check sees it, unresolved, so the two may name one folder by two spellings; reading
    both through realpath compares the folders themselves, on any host.
    """
    folder = os.path.realpath(folder)
    own = os.path.realpath(own)
    return folder == own or own.startswith(folder.rstrip("/") + "/")


def runner_run_lines(path: Path) -> frozenset:
    """The run lines of the runner at PATH, each as the text run's "$*" gives its mark.

    The bytes are decoded without newline translation and only a line feed ends a line, as
    bash and the splitter's grep read the file, so a carriage return stays inside its line.
    A line that starts with "run " (GATE_LINE) is read as shell words, with a comment dropped
    where bash starts one (shell_comment_start), and the words after run are joined by one
    space. An unreadable runner, or a run line that is not shell words, fails check as itself.
    """
    try:
        text = path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise LedgerError(f"runner unreadable: {path}: {exc}") from None
    lines = set()
    for number, line in enumerate(text.split("\n"), 1):
        if not GATE_LINE.match(line):
            continue
        # Only a space or a tab splits words, as bash's default IFS reads a line.
        lexer = shlex.shlex(line[: shell_comment_start(line)], posix=True)
        lexer.whitespace = " \t"
        lexer.whitespace_split = True
        lexer.commenters = ""
        try:
            words = list(lexer)
        except ValueError:
            raise LedgerError(f"runner line {number} is not shell words: {path}") from None
        lines.add(" ".join(words[1:]))
    return frozenset(lines)


def shell_comment_start(line: str) -> int:
    """The index where bash starts a comment on LINE, or its length when there is none.

    A # starts a comment only at the start of a word: at the start of the line or after
    unquoted white space, outside quotes and not escaped by a backslash; a # inside a word
    (a#b) is part of that word, as bash reads it.
    """
    quote = None
    escaped = False
    word_start = True
    for index, char in enumerate(line):
        if escaped:
            escaped = False
        elif quote == "'":
            if char == "'":
                quote = None
        elif quote == '"':
            if char == "\\":
                escaped = True
            elif char == '"':
                quote = None
        elif char in " \t":
            word_start = True
            continue
        elif char == "#" and word_start:
            return index
        elif char == "\\":
            escaped = True
        elif char in "'\"":
            quote = char
        word_start = False
    return len(line)


def append_line(path: Path, obj: dict) -> None:
    data = (json.dumps(obj, ensure_ascii=True, separators=(",", ":")) + "\n").encode("ascii")
    fd = os.open(str(path), os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW)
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
        keys = {"kind", "pid", "ppid", "executable", "argv"}
        return (
            set(obj) in (keys, keys | {"resolved"})
            and is_int(obj["pid"])
            and is_int(obj["ppid"])
            and isinstance(obj["executable"], str)
            and isinstance(obj["argv"], list)
            and all(isinstance(e, str) for e in obj["argv"])
            and ("resolved" not in obj or resolved_shape(obj["resolved"], len(obj["argv"])))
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


def resolved_shape(resolved: object, count: int) -> bool:
    """A nonempty list of [index, path] pairs, indexes rising from 1 and below COUNT."""
    if not isinstance(resolved, list) or not resolved:
        return False
    last = 0
    for pair in resolved:
        if not (isinstance(pair, list) and len(pair) == 2 and is_int(pair[0])
                and isinstance(pair[1], str) and last < pair[0] < count):
            return False
        last = pair[0]
    return True


def launch_argv(entry: dict) -> list[str]:
    """The argv of a record with each element that the hook resolved at launch (a path under
    the root that reached a file outside it, or inside the repository root or DIR, through a
    symlink) replaced by the physical path the hook read then."""
    argv = list(entry["argv"])
    for index, path in entry.get("resolved", []):
        argv[index] = path
    return argv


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
    except (re.error, OverflowError, RecursionError) as exc:
        # A repeat count past the C limit raises OverflowError, not re.error.
        return f"allowlist row {number}: pattern does not compile: {exc}", None
    file_part, sep, line_part = anchor.rpartition(":")
    # ASCII digits only: str.isdigit also accepts digits such as U+00B2, which int refuses.
    # The number is converted once; a number longer than int converts (sys.int_info's
    # string digit limit) is a bad row like any other, never an exception.
    line_number = 0
    if ASCII_DIGITS.fullmatch(line_part):
        try:
            line_number = int(line_part)
        except ValueError:
            line_number = 0
    if not sep or not file_part or line_number < 1:
        return f"allowlist row {number}: ANCHOR is not path:line", None
    if os.path.isabs(file_part) or ".." in file_part.split("/"):
        return (
            f"allowlist row {number}: ANCHOR path is not repo-relative "
            f"(absolute or holding ..): {file_part}",
            None,
        )
    anchor_path = REPO / file_part
    try:
        anchor_text = anchor_path.read_bytes().decode("utf-8", "replace")
    except FileNotFoundError:
        return f"allowlist row {number}: ANCHOR file missing: {file_part}", None
    except (OSError, ValueError) as exc:
        # A NUL in the path raises ValueError before any system call.
        return f"allowlist row {number}: ANCHOR file unreadable: {file_part}: {exc}", None
    # Only a line feed ends a line; the last line counts whether or not one ends it.
    anchor_lines = anchor_text.split("\n")
    if anchor_lines[-1] == "":
        anchor_lines.pop()
    if line_number > len(anchor_lines):
        return f"allowlist row {number}: ANCHOR line missing: {anchor}", None
    anchor_line = anchor_lines[line_number - 1]
    if FUNCTION_HEAD.match(anchor_line):
        return (
            f"allowlist row {number}: stale ANCHOR {anchor}: the line is a function head",
            None,
        )
    if not ANCHOR_LAUNCH.search(anchor_line):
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
    run of check names all the bad rows at once. The bytes are decoded without newline
    translation and only a line feed ends a line, as runner_run_lines reads the runner, so
    a carriage return or another line break character stays inside its line: a comment
    stays one comment, and a row number is the line feed count.
    """
    try:
        text = path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise AllowlistError([f"allowlist unreadable: {path}: {exc}"]) from None
    rows = []
    problems = []
    seen = set()
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    for number, line in enumerate(lines, 1):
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
    """The venv's purelib, as its own interpreter names it for the venv folder; refuse any
    folder that is not inside DIR/venv, compared through symlinks, before anything is written.
    """
    root = str(directory) + "/venv"
    result = subprocess.run(
        [root + "/bin/python3", "-I", "-S", "-c", PURELIB_PROGRAM, root],
        capture_output=True, text=True, check=False,
    )
    if result.returncode != 0 or not result.stdout.strip():
        raise LedgerError("cannot read the venv purelib")
    lib = result.stdout.strip()
    if os.path.realpath(lib) == os.path.realpath(root) or not holds_path(root, lib):
        raise LedgerError(f"refusing a purelib outside the venv {root}: {lib}")
    if not os.path.isdir(lib):
        raise LedgerError(f"the venv purelib is not a folder: {lib}")
    return Path(lib)


def cmd_create(directory: Path) -> int:
    directory = Path(os.path.abspath(str(directory)))
    if directory.exists() and (not directory.is_dir() or any(directory.iterdir())):
        raise LedgerError(f"refusing a nonempty or non-folder DIR: {directory}")
    directory.mkdir(parents=True, exist_ok=True)
    try:
        venv.EnvBuilder(system_site_packages=True, symlinks=True, with_pip=False).create(
            str(directory / "venv")
        )
    except ValueError as exc:
        # venv refuses a folder whose path holds the PATH separator with ValueError.
        raise LedgerError(f"cannot build the venv: {exc}") from None
    lib = purelib(directory)
    ledger = directory / LEDGER
    (lib / f"{MODULE}.py").write_text(module_text(directory), encoding="utf-8")
    (lib / PTH).write_text(pth_line(lib / f"{MODULE}.py"), encoding="utf-8")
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
    directory: Path,
    battery_pid: int,
    entries: list[dict],
    rows: list | None,
    closing: str,
    run_lines: frozenset | None,
) -> list[str]:
    """Check the canaries, the marks and every record; ROWS None checks no record against rows.

    cmd_check passes None when the allowlist is malformed: the canary, mark and enclosing
    begin checks still run, because they do not depend on the rows, but no record is
    matched and no row is judged stale, so a bad row is never reported as unlisted launches.

    RUN_LINES holds the run lines of the runner (runner_run_lines). A row whose run line is
    not among them is stale; a row whose run line is among them but has no mark in this
    ledger is not judged here, because a job of a split battery runs only some run lines.
    cmd_check passes None when the runner cannot be read, a cause it has already named.
    """
    causes = []
    match = rows is not None
    rows = rows or []
    bin_path = venv_bin(directory)
    ledger_dir = Path(os.path.normpath(os.path.abspath(str(directory))))
    # The battery's temporary root is the folder that holds DIR, which the runner exports
    # as TMPDIR: fixed by DIR, never check's own TMPDIR.
    tmp = os.path.dirname(str(ledger_dir))

    def local(element: str) -> str:
        return localize(element, ledger_dir, REPO, tmp)

    # RAW keeps the argv as the child recorded it, for the top-level exemption.
    entries = [
        dict(entry, argv=normalize(launch_argv(entry), bin_path, local), raw=entry["argv"])
        if entry["kind"] == "record"
        else entry
        for entry in entries
    ]
    # A nonce file that cannot be read fails the check as itself. The first line is then
    # still taken as the arming canary when it has the canary's shape with any nonce, so the
    # run is not also reported as a lost canary and a record outside any run line.
    nonce_path = directory / NONCE_FILE
    nonce = None
    try:
        nonce = nonce_path.read_text(encoding="ascii").strip()
    except (OSError, UnicodeDecodeError) as exc:
        causes.append(f"nonce file unreadable: {nonce_path}: {exc}")
    else:
        if not NONCE_SHAPE.fullmatch(nonce):
            causes.append(f"nonce file malformed: {nonce_path}")
            nonce = None
    if entries and entries[0].get("kind") == "record" and is_canary(entries[0]["argv"], nonce):
        entries = entries[1:]
    else:
        causes.append("arming canary lost: the first ledger line is not its record")
    if not entries or entries[-1].get("kind") != "record" or (
        entries[-1]["argv"] != expected_canary(closing)
    ):
        causes.append("closing canary unrecorded: the last ledger line is not its record")
    else:
        entries = entries[:-1]
    matches = [0] * len(rows)
    passed_lines = set()
    seen_pids = set()
    current = None
    for entry in entries:
        if entry["kind"] == "mark":
            if entry["mark"] == "begin":
                if current is not None:
                    causes.append(f"unbalanced marks: begin of {entry['text']!r} inside {current!r}")
                current = entry["text"]
                # The first-record rule counts records per run line: a self re-exec stays
                # inside its run line, and a pid that the host reuses in a later run line is
                # a new process there, so it is not read as a re-exec.
                seen_pids = set()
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
        # run marks its line with "$*", the words bash ran joined by one space, so the raw
        # argv joined the same way is compared with the mark text: no shell parse of the
        # mark, which would split a quoted word (a -c program) that bash kept whole.
        if first and entry["ppid"] == battery_pid and " ".join(entry["raw"]) == current:
            continue
        causes.append(f"unlisted record under {current!r}: {argv_text}")
    if current is not None:
        causes.append(f"unbalanced marks: {current!r} has no end mark")
    for index, row in enumerate(rows):
        if run_lines is not None and row[0] not in run_lines:
            causes.append(
                f"stale row (anchor {row[3]}): its run line {row[0]!r} is not a run line of "
                "tools/run_all_checks.sh, so it was renamed or removed"
            )
        elif matches[index] == 0 and row[0] in passed_lines:
            causes.append(f"stale row (anchor {row[3]}): no match under {row[0]!r}, which passed")
    return causes


def cmd_check(directory: Path, battery_pid: int) -> int:
    # A malformed allowlist stops the matching but not the check: every bad row is named,
    # one line says that no record was matched, and the run still fails. Matching against
    # the valid rows alone would report each launch of a bad row as an unlisted record,
    # which is false (the launch is listed, by a bad row) and grows with the battery.
    # DIR is made absolute once, as cmd_create does, so the closing canary's argv[0] is an
    # absolute path that normalize reads as the venv interpreter.
    directory = Path(os.path.abspath(str(directory)))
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
    run_lines = None
    try:
        run_lines = runner_run_lines(RUNNER)
    except LedgerError as exc:
        causes.append(str(exc))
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
        causes.extend(check_entries(directory, battery_pid, entries, rows, closing, run_lines))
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
