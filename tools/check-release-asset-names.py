#!/usr/bin/env python3
"""Lint for release asset names spelled outside tools/release_assets.py (TODO 398).

Usage: python3 -I tools/check-release-asset-names.py --root PATH

This is a best-effort guard. What it catches, and what it does not, is stated
here in full; nothing else in the repository widens it, and no list outside
this text completes it.

The repository. The lint reads the tree that --root names and no other: never
the folder this file lies in, the path it was run by, or the working
directory. Every caller passes the root: tools/run_all_checks.sh and the
Release asset name lint step of .github/workflows/release-dry-run.yml pass
--root . from the repository root, and tools/test-release-asset-names.py
passes the root of each fixture. Usage other than exactly --root and 1
nonempty PATH is refused with exit 3 and the usage line. Before anything under
PATH is read, PATH and its folders are checked in 2 stages. Each cause found
is printed on stderr as 1 line, refuse: KIND: --root 'PATH' (PATH written as
a Python string literal, so it stays 1 line) or refuse: KIND: FOLDER/,
sorted bytewise, with exit 3. The first stage checks PATH itself and stops at
its first cause, which is then printed alone: git and the folder checks do
not run on a PATH it refuses, and nothing under PATH is examined.
- unsupported-path: PATH, with any trailing slashes removed, holds a ..
  component after a named component (one other than . and ..), or ends in a
  . or .. component and is longer than that component. The kernel may resolve
  such a step through a symlink where the text does not: a .. after a symlink
  leads to the parent of the link's target, and a last . or .. step follows a
  symlink before it. A bare . or .. is accepted, and so is a .. component
  before every named component, as in ../repo, unless it is the last one;
- not-a-directory, symlink or unreadable: PATH (any trailing slashes removed)
  is missing or not a directory, is a symlink, or cannot be examined, listed
  or searched (both read and search permission are probed).
The second stage gathers every remaining cause, so one never hides another:
- not-top-level: git does not name PATH as the top level of its working tree,
  or exits nonzero; git-unavailable: the PATH environment variable is unset
  (the interpreter's default search list is never used), no git is found in
  an absolute entry of it, the real path (os.path.realpath) of the git found
  there lies inside the real path of PATH, or git cannot be run within 60
  seconds. Git is run by that real path. Empty and relative entries, which
  would name folders inside PATH once git runs in it, are skipped. Each
  absolute entry is replaced by its real path, resolved in the lint's own
  process before git is searched for, so an entry such as /proc/self/cwd
  names the working directory the lint was started in, never the folder git
  later runs in; that folder is searched for git as any folder the PATH
  variable names is, and no file in it is read as part of the tree. The PATH
  variable git itself receives holds those real paths, less any that is the
  real path of PATH or lies inside it. These real-path tests compare text:
  they follow symlinks, /proc/self/cwd included, but they do not map a bind
  mount, a FUSE mirror, or a name spelled in another case or Unicode
  normalization on a filesystem that folds them back to PATH (residual 11).
  Git runs in PATH with every GIT_ variable removed from its environment, and
  the folder it names is compared with PATH by device and inode;
- not-a-directory, symlink or unreadable: tools/, .github/ or
  .github/workflows/ under PATH is missing or not a directory, is a symlink,
  or cannot be examined. .github/workflows/ is not examined under a refused
  .github/.
Then tools/release_assets.py under PATH is read without following a symlink
and loaded; a module that cannot be read or loaded, whose SKILL_STEM,
PLUGIN_STEM, ZIP_SUFFIX or SUMS_NAME raises when read, or whose value there is
not of type str exactly (a subclass is refused) holding a character other
than a dot, or holds a control character, U+2028 or U+2029 (the class the
output escapes; it holds LF and every character at which a YAML reader may
end a piece, so a name holding one of those could never match a shell or
workflow line), is refused with exit 3 and 1 line.
Any exception the module raises while it loads or while those 4 names are
read, SystemExit and every other BaseException included, gives that refusal.
While it loads, the module is registered as sys.modules["release_assets"],
so its own code can look itself up there; whatever entry that name held
before is put back once the 4 names are read, whether the load succeeds or
fails. The 4 names are read from the module object the lint made, as the
Python consumers read theirs, never from an object the module leaves in
sys.modules. The 4 values are read once, inside that guard, and only those
values are used afterwards; the module's code itself still runs inside the
lint's process, and residual 2 states what that code can do to the lint.

Scope: every regular non-symlink file directly in tools/ ending .py or .sh,
except test-* files and release_assets.py, plus every .yml or .yaml file
directly in .github/workflows/. In the repository this lint lies in tools/, so
it is in its own scope. Its exemption for its own definitions is empty by
construction: it builds the forbidden pattern from the release_assets
constants and spells no asset name in any string it holds; its docstrings
(this text included) and comments are never read, so it needs no entry in
EXEMPT; a name added to any string of this file other than a docstring is a
hit like any other. Within the scope these are refused, with exit 1: a scope
folder that cannot be listed or searched (unreadable) or that holds no
regular file of its set (empty-scope); a scoped symlink (symlink); a scoped
entry whose type cannot be read, and a scoped file that cannot be read
(unreadable); a scoped file that is not UTF-8 (not-utf8); a scoped .py that
does not parse, including one so deeply nested that the parser raises
MemoryError or RecursionError (unparsable; a real shortage of memory while
it is parsed is refused the same way); and an exempt file that is missing or
holds no sums-name match, or the file of an exempt value that is missing or
whose value is not spared as stated below (stale-exemption), unless that file
is already refused on another ground or lies in a scope folder refused as
unreadable, so 1 cause gives 1 refusal line. The empty-scope refusal of
tools/ fires only when the tools/ read holds no regular file of its set, so
never while this lint lies there.

What it catches. A release asset name (the skill stem running to the zip
suffix with no whitespace, quote or backtick between, the plugin stem, or the
sums name, matched case-insensitively) written as 1 literal contiguous token
on 1 line of a file it reads. Python files are read as values by an AST walk:
str constants, bytes constants decoded as latin-1, and f-strings and t-strings
joined with 1 U+0000 per expression field; a field that is itself a plain
string constant, or a nested f-string or t-string, with no conversion and no
format spec, is joined as its own joined text instead (PEP 701 and PEP 750
nesting), so f"{'x'}-{v}.zip" and t"x-{f'{v}.zip'}" read as the literal they
spell. Docstrings are skipped. Shell and workflow files are split into lines
at LF and numbered so; a line whose first non-blank character is not # is a
hit when the raw line or its sanitized form matches. A carriage return,
U+0085, U+2028 or U+2029 inside a line also ends a piece of it, since a YAML
reader may break a line there: each piece whose first non-blank character is
not # is read the same way, under the number of its LF line, so a bare
carriage return cannot hide a name behind a #-led start. Inside
tools/copy-baseline.py and tools/check-baseline-pin.py the sums name is exempt
(their .baseline protocol). In tools/build-site.py 1 value alone is exempt
from the sums branch. The table EXEMPT_VALUES pairs that file with the name
VENDOR_MANIFEST_NAME; the lint reads it as a mapping from file to name, so a
file has at most 1 exempt name, and a later pair for the same file would
replace an earlier one. The value spared is the str constant assigned by the
one module-level plain assignment to VENDOR_MANIFEST_NAME (an ast.Assign with
1 target, a plain name). That value names the manifest of the vendored
HTML5 parser under tools/vendor, a file distinct from the release sums asset
that happens to share its name. It is spared only when it equals the sums
name exactly, letter case included, and then only that constant is spared,
so a sums name in any other value the walk reads, on the same line or
anywhere else in the file, is a hit. When no such assignment exists, more than
1 does, or it assigns anything else, nothing is spared, a sums-name match
there is a hit, and the exemption is stale. Only plain module-level
assignments are counted: an annotated or nested assignment, or one with more
targets, is not such an assignment, and neither it nor any other statement
that binds the name (an augmented assignment, a for target, an import, a del,
an assignment expression or a global rebinding in a function) counts as one
or cancels it (residual 12).

What it does not catch (residuals, each stated here):
1. A sums-name misuse inside the 2 exempt baseline files, which hold the sums
   name on many lines while the lint stays green.
2. Deliberate evasion: edits to this lint or its exemption tables; removing
   both the run_all_checks.sh line and the workflow step together
   (tools/test-run-all-checks.py catches a one-sided removal only); a caller
   that passes --root another tree that is a real top level, which the lint
   then reads as asked; and edits to tools/release_assets.py under PATH, the
   module the lint runs inside its own process. Code that module runs while
   it loads can switch the lint off after the guard of the load: it can
   rebind a function of the lint through the __main__ module (so a tree
   holding a name passes with exit 0 and ok: N files), end the process with
   os._exit(0) (exit 0 and no output), or rebind a library function such as
   re.compile (a traceback and exit 1, not a refusal with exit 3). Both
   callers act on the exit status alone, so such an edit can make the gate
   pass on a tree that holds a name.
3. Semantic misuse (a wrong symbol or order) in a produced name; the kept
   cross-checks in the test suites catch it only for a name a test pins.
4. The copy list of the test suites that run the migrated scripts in their own
   trees follows a sweep of the copies those suites make; a tree built by
   other means may remain, and such a miss fails loudly, not silently.
5. The 2 pinned digests of the values that drive deletion, the packager's
   output ERE and the dry run's plugin glob, are deliberately updated in 2
   places; a one-sided edit fails.
6. Races with a concurrent writer under the same user. In
   tools/release-package.sh, dist/ swapped for a symlink between its test and
   its cd -P sends the removal into the link's target, where only
   output-named files are removed, and a file swapped for a symlink between
   its tests and its rm removes the planted link without following it. In
   this lint, PATH or a scope folder swapped for a symlink after the checks
   above and before it is listed is read through the link; a folder on the
   real path of git, or git itself, swapped after that path is resolved and
   before git starts makes the lint run whatever then lies there.
7. Undo of the readonly on assets_output_ere and on the plugin glob variable,
   and of re.ASCII on VERSION (inert for its explicit [0-9] class), has no
   failing test; each is defence in depth. The 7-name count refusals of the 3
   published readers are pinned by the published-read cases.
8. Name-bearing runtime diagnostics have no byte-pinning test: the messages
   of tools/release-package.sh and of tools/release-dry-run.sh that name
   assets; a wrong variable there passes every test and this lint.
9. These pieces of this lint have no self-test, so a regression of one can
   pass every case: Python comments (not in the AST, so no undo of the walk
   makes a hit); the raw-side match of a plain literal, which the sanitized
   side also finds (rows r1 to r3 and the repository reverts pin the raw side
   only where sanitizing loses the name); the construction of the pattern
   from the release_assets constants (a hand-written equivalent passes every
   case); latin-1 as the bytes codec; lineno rather than end_lineno for a
   multi-line constant; the order of the 4 sanitizing steps as such; the
   class docstring skip (the module and function docstring skips are pinned);
   the quote and backtick exclusions of the zip branch's class (only the
   whitespace exclusion is pinned); 1 U+0000 per expression field as the
   join marker; U+0000 as the sanitizer's replacement (the empty string
   only over-matches); the brace-free interior of the ${ } span; the
   60-second limit on git; the device and inode comparison of git's answer
   with PATH (a textual comparison passes every case, none of which reaches
   PATH through a symlinked parent); running git by its real path rather than
   by the name found (the same file unless a race of residual 6 intervenes);
   RecursionError from a real source (the cases raise it from a stand-in parse,
   since whether a real source raises it depends on the stack size); the
   /proc/self/cwd cases of the real-path test and of the entry resolution,
   which run only where that link exists; the escape of each character of the
   escape class other than those the cases hold (LF, CR, tab, U+007F, U+0085,
   U+2028 and U+2029); the refusal of a release_assets constant holding a
   character of that class other than those the cases hold (LF, U+0001, U+0085
   and U+2028); and the put-back of a prior sys.modules entry whose value is
   None (the cases hold a module entry and no entry). The PATH variable git
   itself receives is pinned only by a case that calls the search in the test's
   own process, since the real git runs no other program and no process case
   runs a stand-in git that reports it. Of the checks of the exempt value and
   the join, 3 are pinned only by cases that call the lint in the test's own
   process on a tree or table built there: the exact str type of the exempt
   value (no parsed source gives a constant of a str subclass), the str check
   of a literal part of an f-string (every literal part of a parsed source is
   a str), and the reading of EXEMPT_VALUES on the 2 tables of 2 pairs that the
   cases build (the table holds 1 pair, so a lint that fixes the file or the
   name of that pair, or keeps 1 pair alone, passes every process case). Both
   tables hold tools/build-site.py and 2 distinct names, and the cases run each
   as given and reversed. When both pairs are for tools/build-site.py, the
   later pair gives the exempt name. In the table of 2 files, on 9 trees, each
   file binds its own name or the name of the other pair to the sums name, or
   binds its own name to another value. There each file is spared, and
   counted fresh, under its own name and not under the name of the other pair.
   A reading that differs only on tables other than these 2 and the real one,
   or on other trees for these 2, is not pinned. Examples are a table in which
   2 files share 1 name, a table without tools/build-site.py, and a file that
   binds both names of its table.
   Without the str type check of the exempt value, a process run of the lint on
   a bytes value compares it with the sums name: under -b that writes a
   BytesWarning to stderr, under -bb it raises, and with neither flag the
   comparison is false and the output is unchanged. So a process case can pin
   the check only under -b or -bb, and under -b by any check of stderr that
   sees the BytesWarning line (the exit status and stdout are unchanged there);
   the process case runs under -bb, and neither caller runs the lint with
   either flag. The unreadable refusals of PATH, a folder under it, a scope
   folder and a scoped file, including those of a PATH or scope folder that can
   be listed but not searched, are pinned only when the cases run under a uid
   other than 0, except the refusal of a scope folder that cannot be listed,
   which a case that replaces the listing in the test's own process pins under
   any uid.
10. No process-level case pins a whole output stream of the packager or the
    dry run: they print progress to stdout, and in a module-missing case the
    interpreter writes its own diagnostic line, naming the fixture path, to
    stderr before the refusal line; whole-stream equality is promised only by
    the release_assets CLI cases and this lint's own cases.
11. The top-level test trusts git: the git found first in an absolute entry
    of the PATH variable, whose real path lies outside the real path of PATH,
    and the repository's own configuration, decide its answer; a
    configuration that names another work tree, or a safe.directory refusal,
    is refused as not-top-level, never followed. A git whose real path lies
    inside PATH is refused even when it is a genuine git, so a tree that
    holds the git it would be checked with cannot be checked. The real-path
    tests compare text after symlinks are resolved: a folder that reaches into
    PATH through a bind mount, a FUSE mirror, or a name spelled in another
    case or Unicode normalization on a filesystem that folds them (the
    default macOS filesystem) has a real path outside the text of the real
    path of PATH. A decoy git there is run, and git's PATH keeps such an
    entry; a decoy that answers with PATH makes the lint read a tree that is
    not a repository.
12. A misuse through the exempt value of tools/build-site.py: code that reads
    VENDOR_MANIFEST_NAME, or any name bound to its value, where the release
    sums asset is meant is not caught, since a name reached through a variable
    is outside the claim. Any other statement that binds VENDOR_MANIFEST_NAME
    and is not a plain module-level assignment (an annotated, augmented or
    nested assignment, one with more targets, a for target, an import, a del,
    an assignment expression or a global rebinding in a function) leaves the
    constant of the one plain assignment spared and the exemption not stale.
    Only that spelled constant is spared: a sums name in any other value the
    walk reads in that file is a hit, while one in a comment or docstring
    there is not read, as in every file.
Files never read: every file outside the scope above, notably the install
page site-src/pages/install.html, INSTALL.md (which spells asset names and is
pinned by no cross-check), README.md, release notes, site/, plugin/,
cleanlanguage/, .claude/, .aiqt/, .baseline/, data files in tools/, files in
subfolders of tools/ or .github/workflows/, files there with another suffix,
test-* files and release_assets.py. Within read files: comments, docstrings
and #-led lines or pieces. Forms outside the claim: a bare .sha256 suffix (the
sum suffix is no branch of the pattern); a name split by a quote, expansion,
escape, concatenation, variable, join, glob, class or line break; a field
with a conversion or a format spec, or any other non-constant field;
homoglyphs. Upper-case and mixed-case names are caught (the branches are
case-insensitive), including an upper-case .ZIP suffix; an upper-case .SHA256
suffix alone is no more caught than a lower-case one. Over-matches are
accepted: a trailing inline shell comment is read as code, a piece after a
carriage return is read even where a shell reads the whole line as 1
comment, and the sanitized side can join pieces a span or quote held apart.

Output: each hit as PATH:LINE on stdout, sorted bytewise by path as written,
then by line, 1 line for each line however many matches it holds, and each
scope refusal as refuse: KIND: PATH on stderr, sorted bytewise as written;
when both exist, both are printed. Exit 1 when any hit or scope refusal
exists; otherwise exit 0 with ok: N files on stdout, N the count of files
read. In a hit or scope refusal, the file or folder name is written escaped:
each backslash is doubled, and each character U+0000 to U+001F, U+007F to
U+009F, U+2028 or U+2029 (every control character, and every character
str.splitlines or a YAML reader takes as a line break) is written as \\xHH
or \\uHHHH, its code point in lower-case hex, so a name cannot split its
line or forge another record for a reader that decodes the output as UTF-8,
and an escape cannot be confused with a name that spells one. Every other
output line, a refusal of the root, its folders or the module included, has
each such character written the same way (its backslashes are not doubled),
so it too stays 1 line. Every output line, on either stream, is written as
UTF-8 bytes, with each byte of a file name that is not UTF-8 written back as
that byte, so no file name can stop the output. Such a byte is not escaped:
a reader that decodes the output other than as UTF-8 (as latin-1, say, where
the byte 0x85 is U+0085) may take one as a line break.
Exit 3 for bad usage and for every refusal of the root, its folders or the
module, as stated above.
"""

from __future__ import annotations

import ast
import os
import re
import shutil
import stat
import subprocess
import sys
import types
from pathlib import Path

USAGE = "usage: check-release-asset-names.py --root PATH"
NAMES = ("SKILL_STEM", "PLUGIN_STEM", "ZIP_SUFFIX", "SUMS_NAME")
# The folders under the root that must be real directories, each with the folder that must hold it.
FOLDERS = (("tools", None), (".github", None), (".github/workflows", ".github"))
GIT_SECONDS = 60
# Listing a scope folder; a name of its own so a test can give an entry whose type cannot be read.
_scandir = os.scandir
# Every control character (C0, DEL and C1) and U+2028 and U+2029, which holds every character str.splitlines or a
# YAML reader takes as a line break.
LINE_BREAKING = re.compile("[\x00-\x1f\x7f-\x9f\u2028\u2029]")


def _escape(match: re.Match) -> str:
    code = ord(match.group())
    return f"\\x{code:02x}" if code < 0x100 else f"\\u{code:04x}"


def shown(name: str) -> str:
    """name as an output line writes it: each backslash doubled, then each line-breaking character escaped as
    \\xHH or \\uHHHH, so the name stays on its line and no escape can be read as a name that spells one."""
    return LINE_BREAKING.sub(_escape, name.replace("\\", "\\\\"))


def described(error: BaseException) -> str:
    """The repr of an exception the module raised, as plain text with no lone surrogate; the repr is the module's
    own code, so a repr that raises gives a fixed text instead."""
    try:
        return str.encode(repr(error), "utf-8", "backslashreplace").decode("utf-8")
    except BaseException:
        return "an exception whose repr could not be read"


def emit(line: str, stream) -> None:
    """Write line and an LF to stream as UTF-8 bytes, each line-breaking character in it escaped so it stays 1
    line. A file name byte that is not UTF-8, which the listing decoded to a lone surrogate, is written back as that
    byte, so no name raises UnicodeEncodeError; a stream with no byte buffer gets the same text."""
    data = str.encode(LINE_BREAKING.sub(_escape, line), "utf-8", "surrogateescape") + b"\n"
    buffer = getattr(stream, "buffer", None)
    if buffer is None:
        stream.write(data.decode("utf-8", "surrogateescape"))
    else:
        buffer.write(data)
        buffer.flush()


def die(message: str) -> None:
    emit(f"check-release-asset-names: {message}", sys.stderr)
    raise SystemExit(3)


def kind_of(path: str) -> str | None:
    """None when path is a real directory; otherwise the refusal KIND."""
    try:
        info = os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        return "not-a-directory"
    except OSError:
        return "unreadable"
    if stat.S_ISLNK(info.st_mode):
        return "symlink"
    if not stat.S_ISDIR(info.st_mode):
        return "not-a-directory"
    return None


def searchable(path: str) -> bool:
    """True when a lookup inside path succeeds, which needs search permission; listing it needs read permission
    only."""
    try:
        os.stat(os.path.join(path, "."))
    except OSError:
        return False
    return True


def find_git(root: str) -> tuple[str | None, str]:
    """The real path of the first git in an absolute entry of the PATH variable, or None, and the PATH variable git
    receives. None when PATH is unset (os.get_exec_path would fall back to a default list), when no git is found, or
    when the real path of the git found lies inside the real path of root. An empty or relative entry is skipped: git
    runs in the root, where it would name a folder of the tree being checked. Each absolute entry is replaced by its
    real path, resolved in this process, so an entry such as /proc/self/cwd names this process's working directory,
    never the folder git runs in; git receives those real paths less any that is root's real path or lies inside it.
    The tests compare text after symlinks are resolved, so a bind mount or a case-folding filesystem that reaches
    into the root is not seen."""
    variable = os.environ.get("PATH")
    if variable is None:
        return None, ""
    inside = os.path.realpath(root).rstrip("/") + "/"
    entries = [os.path.realpath(entry) for entry in variable.split(os.pathsep) if os.path.isabs(entry)]
    search = os.pathsep.join(entries)
    passed = os.pathsep.join(entry for entry in entries if not (entry + "/").startswith(inside))
    found = shutil.which("git", path=search) if search else None
    if found is None:
        return None, passed
    real = os.path.realpath(found)
    if real.startswith(inside):
        return None, passed
    return real, passed


def top_level_kind(root: str) -> str | None:
    """None when git, found by find_git and run in root with no GIT_ variable, names root itself as the top level of
    its working tree."""
    git, search = find_git(root)
    if git is None:
        return "git-unavailable"
    environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    environment["PATH"] = search
    try:
        result = subprocess.run([git, "rev-parse", "--show-toplevel"], cwd=root, env=environment,
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=GIT_SECONDS, check=False)
    except (OSError, subprocess.SubprocessError):
        return "git-unavailable"
    if result.returncode != 0 or not result.stdout.endswith(b"\n"):
        return "not-top-level"
    try:
        named = os.stat(os.fsdecode(result.stdout[:-1]))
        given = os.stat(root)
    except OSError:
        return "not-top-level"
    if (named.st_dev, named.st_ino) != (given.st_dev, given.st_ino):
        return "not-top-level"
    return None


def unsupported(root: str) -> bool:
    """True when root holds a .. component after a named component (one other than . and ..), or ends in a . or ..
    component and is longer than it: a step the kernel may resolve through a symlink where the text does not."""
    parts = root.split("/")
    named = False
    for part in parts:
        if part == ".." and named:
            return True
        if part not in ("", ".", ".."):
            named = True
    return parts[-1] in (".", "..") and root != parts[-1]


def root_refusals(argument: str) -> tuple[str, list[str]]:
    """The root as read (trailing slashes removed) and its refusal lines: the first refusal of the root itself alone,
    or else every refusal of its top level and its folders."""
    root = argument.rstrip("/") or "/"
    label = f"--root {argument!r}"
    if unsupported(root):
        return root, [f"refuse: unsupported-path: {label}"]
    kind = kind_of(root)
    if kind is not None:
        return root, [f"refuse: {kind}: {label}"]
    try:
        with os.scandir(root):
            pass
    except OSError:
        return root, [f"refuse: unreadable: {label}"]
    if not searchable(root):
        return root, [f"refuse: unreadable: {label}"]
    refusals = []
    kind = top_level_kind(root)
    if kind is not None:
        refusals.append(f"refuse: {kind}: {label}")
    refused = set()
    for folder, parent in FOLDERS:
        if parent in refused:
            continue
        kind = kind_of(os.path.join(root, folder))
        if kind is not None:
            refused.add(folder)
            refusals.append(f"refuse: {kind}: {folder}/")
    return root, refusals


def read_scoped(path: Path) -> bytes:
    """The bytes of a regular file, opened without following a symlink; OSError when that cannot be done."""
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise OSError(f"not a regular file: {str(path)!r}")
        chunks = []
        while chunk := os.read(descriptor, 1 << 16):
            chunks.append(chunk)
        return b"".join(chunks)
    finally:
        os.close(descriptor)


def load_release_assets(tools: Path) -> types.SimpleNamespace:
    """The 4 names of tools/release_assets.py under the root, read without following a symlink and run as a fresh
    module. Each name is read once, inside the guard, since a read of a module attribute runs the module's own code
    (a module __getattr__ or a module class); the values returned are of type str exactly, so no method of a
    subclass runs later. The names are read from the module object made here, as the Python consumers read theirs,
    and the entry sys.modules held for release_assets before is put back once they are read, loaded or not."""
    path = tools / "release_assets.py"
    try:
        source = read_scoped(path)
    except OSError as error:
        die(f"tools/release_assets.py could not be read: {error}")
    module = types.ModuleType("release_assets")
    module.__file__ = str(path)
    missing = object()
    prior = sys.modules.get("release_assets", missing)
    sys.modules["release_assets"] = module
    values = {}
    try:
        try:
            exec(compile(source, str(path), "exec", dont_inherit=True), module.__dict__)
            for attribute in NAMES:
                values[attribute] = getattr(module, attribute, None)
        finally:
            if prior is missing:
                sys.modules.pop("release_assets", None)
            else:
                sys.modules["release_assets"] = prior
    except BaseException as error:
        die(f"tools/release_assets.py could not be loaded: {described(error)}")
    for attribute in NAMES:
        value = values[attribute]
        if type(value) is not str or not value.strip("."):
            die(f"tools/release_assets.py defines no {attribute} as a string holding a character other than a dot")
        if LINE_BREAKING.search(value):
            die(f"tools/release_assets.py defines {attribute} holding a control character, U+2028 or U+2029")
    return types.SimpleNamespace(**values)


def build_branches(release_assets) -> dict[str, re.Pattern]:
    """The 3 named branches: the skill stem running to zip with no whitespace, quote or backtick between, the plugin
    stem, and the sums name."""
    return {
        "zip": re.compile(re.escape(release_assets.SKILL_STEM) + "[^\\s\"'`]*"
                          + re.escape(release_assets.ZIP_SUFFIX.lstrip(".")), re.IGNORECASE),
        "plugin": re.compile(re.escape(release_assets.PLUGIN_STEM), re.IGNORECASE),
        "sums": re.compile(re.escape(release_assets.SUMS_NAME), re.IGNORECASE),
    }


# Files that may match the sums branch only (their .baseline protocol).
EXEMPT = ("tools/copy-baseline.py", "tools/check-baseline-pin.py")
# Values that may match the sums branch only. Each pair is a file and a name, read as a mapping from file to name, so
# a file has 1 exempt name at most: the str constant of the one module-level plain assignment to that name (an
# ast.Assign with 1 target, a plain name), when it is the sums name exactly (the manifest of the vendored parser).
# No other statement that binds the name counts as that assignment or cancels it.
EXEMPT_VALUES = (("tools/build-site.py", "VENDOR_MANIFEST_NAME"),)

SCOPES = (
    ("tools/", "tools", (".py", ".sh")),
    (".github/workflows/", ".github/workflows", (".yml", ".yaml")),
)

NUL = "\0"
BACKTICK_PAIR = re.compile(r"`[^`]*`")
GITHUB_SPAN = re.compile(r"\$\{\{.*?\}\}")
SHELL_SPAN = re.compile(r"\$\{[^{}]*\}|\$\([^()]*\)")
QUOTE = re.compile("[\"'`]")
# Line breaks a YAML reader may honour inside an LF line: carriage return, U+0085, U+2028 and U+2029.
BREAKS = re.compile("[\r\x85  ]")


def branches_in(branches: dict[str, re.Pattern], text: str) -> set[str]:
    return {name for name, pattern in branches.items() if pattern.search(text)}


def sanitize(line: str) -> str:
    line = BACKTICK_PAIR.sub(NUL, line)
    line = GITHUB_SPAN.sub(NUL, line)
    while True:
        changed = SHELL_SPAN.sub(NUL, line)
        if changed == line:
            break
        line = changed
    return QUOTE.sub(NUL, line)


# f-strings, and t-strings where the interpreter has them, joined the same way.
JOINED = tuple(getattr(ast, name) for name in ("JoinedStr", "TemplateStr") if hasattr(ast, name))


def _flat(node: ast.AST) -> str:
    """The joined text of an f-string or t-string node: literal parts as written, 1 U+0000 per expression field,
    except that a field with no conversion and no format spec whose value is a str constant or itself an f-string
    or t-string (PEP 701 and PEP 750 nesting) is joined as that value's own text."""
    parts = []
    for part in node.values:
        if isinstance(part, ast.Constant) and isinstance(part.value, str):
            parts.append(part.value)
            continue
        inner = getattr(part, "value", None)
        if getattr(part, "conversion", -1) == -1 and getattr(part, "format_spec", None) is None:
            if isinstance(inner, ast.Constant) and isinstance(inner.value, str):
                parts.append(inner.value)
                continue
            if isinstance(inner, JOINED):
                parts.append(_flat(inner))
                continue
        parts.append(NUL)
    return "".join(parts)


def exempt_value(tree: ast.AST, name: str, sums: str) -> ast.AST | None:
    """The str constant node that the one module-level plain assignment to name (an ast.Assign with 1 target, a
    plain name) assigns, when that constant is sums exactly; None when no such assignment, or more than 1, exists,
    or when it assigns anything else. No other statement that binds name (an annotated or augmented assignment, a
    for target, an import, a del) is counted, so none counts as that assignment or cancels it."""
    assigned = [statement.value for statement in tree.body
                if isinstance(statement, ast.Assign) and len(statement.targets) == 1
                and isinstance(statement.targets[0], ast.Name) and statement.targets[0].id == name]
    if len(assigned) != 1:
        return None
    value = assigned[0]
    if isinstance(value, ast.Constant) and type(value.value) is str and value.value == sums:
        return value
    return None


def python_values(tree: ast.AST):
    """Yield (lineno, value, node) for each string value the walk reads."""
    docstrings = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
                    and isinstance(first.value.value, str)):
                docstrings.add(id(first.value))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant):
            if id(node) in docstrings:
                continue
            if isinstance(node.value, str):
                yield node.lineno, node.value, node
            elif isinstance(node.value, bytes):
                yield node.lineno, node.value.decode("latin-1"), node
        elif isinstance(node, JOINED):
            yield node.lineno, _flat(node), node


def text_values(text: str):
    """Yield (number, value) for each LF line, and each piece a YAML line break ends inside it, that is not #-led,
    raw and sanitized; number counts LF lines."""
    for number, line in enumerate(text.split("\n"), start=1):
        pieces = [line, *BREAKS.split(line)] if BREAKS.search(line) else [line]
        for piece in pieces:
            if piece.lstrip(" \t").startswith("#"):
                continue
            yield number, piece
            yield number, sanitize(piece)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2 or argv[0] != "--root" or not argv[1]:
        emit(f"check-release-asset-names: {USAGE}", sys.stderr)
        return 3
    root_text, structure = root_refusals(argv[1])
    if structure:
        for line in sorted(structure, key=lambda item: item.encode("utf-8", "surrogateescape")):
            emit(line, sys.stderr)
        return 3
    root = Path(root_text)
    release_assets = load_release_assets(root / "tools")
    branches = build_branches(release_assets)
    valued = dict(EXEMPT_VALUES)
    hits: set[tuple[str, int]] = set()
    refusals: set[str] = set()
    read = 0
    sums_seen: set[str] = set()
    for label, folder, suffixes in SCOPES:
        # A folder that cannot be listed or searched, or an entry whose type cannot be read (is_symlink and is_file
        # fall back to lstat where the filesystem gives no d_type), is refused as unreadable, never taken as an empty
        # scope. A folder that can be listed but not searched would otherwise give 1 refusal per file.
        try:
            with _scandir(root / folder) as listing:
                entries = sorted(listing, key=lambda entry: entry.name)
        except OSError:
            refusals.add(f"refuse: unreadable: {label}")
            continue
        if not searchable(str(root / folder)):
            refusals.add(f"refuse: unreadable: {label}")
            continue
        named = [entry for entry in entries if entry.name.endswith(suffixes)
                 and not (folder == "tools" and (entry.name.startswith("test-") or entry.name == "release_assets.py"))]
        # A symlink in scope is refused; any other entry that is not a regular file (a folder or a FIFO with a
        # scoped name) is no file of the set. The empty-scope test counts the regular files only.
        symlinks = []
        candidates = []
        untyped = False
        for entry in named:
            try:
                if entry.is_symlink():
                    symlinks.append(entry)
                elif entry.is_file(follow_symlinks=False):
                    candidates.append(entry)
            except OSError:
                untyped = True
                refusals.add(f"refuse: unreadable: {shown(f'{folder}/{entry.name}')}")
        for entry in symlinks:
            refusals.add(f"refuse: symlink: {shown(f'{folder}/{entry.name}')}")
        if not candidates and not untyped:
            refusals.add(f"refuse: empty-scope: {label}")
        for entry in candidates:
            # rel as read, for the exemption table; every output line holds it escaped by shown.
            rel = f"{folder}/{entry.name}"
            try:
                raw = read_scoped(Path(entry.path))
            except OSError:
                refusals.add(f"refuse: unreadable: {shown(rel)}")
                continue
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                refusals.add(f"refuse: not-utf8: {shown(rel)}")
                continue
            spared = None
            if rel.endswith(".py"):
                try:
                    # The bytes, so a coding declaration is honoured as the interpreter honours it.
                    tree = ast.parse(raw, filename=rel)
                    values = list(python_values(tree))
                except (SyntaxError, ValueError, LookupError, UnicodeError, MemoryError, RecursionError):
                    # A source nested past the parser's stack gives MemoryError or RecursionError, not SyntaxError.
                    refusals.add(f"refuse: unparsable: {shown(rel)}")
                    continue
                if rel in valued:
                    spared = exempt_value(tree, valued[rel], release_assets.SUMS_NAME)
            else:
                values = ((number, value, None) for number, value in text_values(text))
            read += 1
            for number, value, node in values:
                found = branches_in(branches, value)
                if rel in EXEMPT or (spared is not None and node is spared):
                    if "sums" in found:
                        sums_seen.add(rel)
                    found = found - {"sums"}
                if found:
                    hits.add((shown(rel), number))
    # An exempt file refused on another ground, or lying in a scope folder refused as unreadable, was never read, so
    # its stale-exemption would be a second line for 1 cause. An exempt name holds no character shown escapes, so
    # its refusal lines spell it as it is. The file of an exempt value is stale when its value was not spared.
    for rel in (*EXEMPT, *valued):
        unlisted = f"refuse: unreadable: {rel.rsplit('/', 1)[0]}/"
        if (rel not in sums_seen and unlisted not in refusals
                and not any(line.endswith(f": {rel}") for line in refusals)):
            refusals.add(f"refuse: stale-exemption: {rel}")
    if hits or refusals:
        for rel, number in sorted(hits, key=lambda item: (item[0].encode("utf-8", "surrogateescape"), item[1])):
            emit(f"{rel}:{number}", sys.stdout)
        for line in sorted(refusals, key=lambda item: item.encode("utf-8", "surrogateescape")):
            emit(line, sys.stderr)
        return 1
    emit(f"ok: {read} files", sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
