#!/usr/bin/env python3
"""Check that the allowlist claims every tracked line that names a licence term, and no more.

The search has 2 layers, and a line that names a licence term in either is a matching line.

Layer 1. A line names a licence term when it holds BY-SA, ShareAlike or Creative Commons in
any ASCII letter case, as LC_ALL=C git grep -a -i -E reads that 3-way alternation. Each tracked
file is read from the work tree as bytes and split at each line feed only, so a carriage return
stays in its line, each line has the number that LC_ALL=C git grep -a -n gives it, and a file need
not be UTF-8 to be read. The comparison with git grep needs both settings: under a UTF-8 locale
git grep -i also matches non-ASCII forms that layer 1 does not, such as a long s (U+017F) in
place of an s, and without -a git grep reports a match in a file it treats as binary, such as one
that holds a NUL byte, with no line number.

Layer 2. Its scope is that of layer 1: every tracked file that layer 1 reads, which holds every
file that a change adds or edits, but the 3 named exceptions (below), whose lines neither layer
compares. Each is decoded as UTF-8. A file that is not UTF-8 is refused,
except a file whose name ends with 1 of the extensions of BINARY_KINDS (.png, .woff2, .otf, .ttf
and .ico, with that letter case), which layer 2 skips and layer 1 still reads; a file of those
kinds that is UTF-8 is read like any other. Each line of a decoded file, split at each line feed,
so with the number that layer 1 gives it, is normalized by tools/licence_text.py: its character
references are decoded as HTML5 decodes them (numeric, hexadecimal and named), then it is put in
Unicode NFKC, then its format characters (general category Cf, the combining grapheme joiner, the
Hangul fillers and the variation selectors) are removed and each run of whitespace is made 1
space; then it is case-folded. The line names a licence term when that reading holds by-sa,
sharealike or creative commons, the last with 1 space. In a file whose name ends .html, .htm,
.svg, .xml or .md (MARKUP_KINDS), where a character reference is markup, a reference that does not
decode is refused: a numeric reference to zero, to a surrogate, above U+10FFFF or to a character
that HTML does not allow, and a named one, with its semicolon, that HTML5 does not name. In any
other file such a run is text, left as html.unescape leaves it, since the tree's tests hold such
runs as data. In a file of any kind, a decimal reference whose digits, leading zeros included, are
more than Python's int() converts from a string (4300 by default) is refused, since html.unescape
cannot decode it: in a file of MARKUP_KINDS, the checks above come first, so one that also fails 1
of them, such as one above U+10FFFF or one to zero, is refused with that check's reason, and any
other is refused as too long to decode; in any other file it is refused as too long to decode. The
allowlist claims a line that layer 2 finds as it claims any other, by its raw
bytes and the number that layer 1 gives it, so a term written with references, or with characters
that NFKC folds to ASCII, such as fullwidth letters or a long s, is claimed or refused exactly as
a literal one is. The gate loads tools/licence_text.py by its path beside the gate, never through
sys.path.

The tracked files are the entries that git ls-files --stage -z lists for the repository at the
root, run with a fixed argument list and no shell. Git gets the gate's environment without
GIT_DIR, GIT_INDEX_FILE and GIT_COMMON_DIR, the 3 settings that would point it at another
repository or index than the one it finds at the root. File content is data: no line of a file is
run, parsed as code or printed whole; besides the gate's own words and counts, a problem line
shows only the fields that the output paragraph below names, written as that paragraph states.

The work tree is the root folder as the gate opens it, once, before git runs. Git starts in that
open folder, and every read of a tracked file, the allowlist included, starts from its
descriptor: each tracked path is opened 1 part at a time, each part inside the folder opened
before it and none through a symbolic link (O_NOFOLLOW, which the system applies at each open).
So neither a symbolic link in the work tree, made before or during the run, nor a root replaced
after the open can lead a read outside it, and while no other process moves a folder or file of
the work tree, each read is of the entry at its tracked path in the work tree. The gate does not
prevent a read outside the work tree by a process that moves a folder or file that the gate
opened out of it during the run: an opened folder or file is read wherever it is moved, and a
process that can move it can as well put any bytes at the tracked paths. After the read the
gate checks that each folder and the file that it opened is still in its place, the entry at its
name in the folder before it, and refuses the bytes that it read when one is not. The cases that
remain are in the list below. On a system without O_NOFOLLOW the gate refuses to run, since
without it no path can be opened without following a symbolic link. The root and each folder and
file below it are opened without waiting (O_NONBLOCK), so a FIFO in the place of any of them is
refused, with or without O_DIRECTORY, and not waited on.

The allowlist, tools/licence-names-allowlist.tsv, is UTF-8 text with LF line ends. A line that is
empty or starts with # is skipped. Every other line is a row of exactly 4 fields separated by a
tab: a repository-relative path, a count, an owner (unit-2, unit-3 or keep), and a marker, a
literal text matched with its letter case, apart from the ^ and $ of a whole-line marker (below).
The count is canonical ASCII decimal: it matches
[1-9][0-9]* in full, so a sign, a space, a leading zero, a digit outside ASCII, or any other
spelling is a bad count. It is compared as text with the decimal number of claimed lines, so a
count of any length is read. A well-formed row claims each matching line of its path that holds
its marker and the marker of no other well-formed row of that path. A line holds a marker when the
marker's text is part of the line, with 1 exception: a marker that starts with ^ and ends with $
is a whole-line marker, which a line holds only when the line is exactly the text between the ^
and the $, so a line with any other byte before or after that text, a carriage return included,
does not hold it. A ^ or $ anywhere else in a marker is literal text.

The gate fails on a matching line that no row of its path claims (unclaimed); on a matching line
that holds the markers of 2 or more well-formed rows of its path (ambiguous), which none of those
rows claims, so a broad marker cannot quietly take lines of another kind; on a well-formed row
whose claimed lines differ in number from its count (stale), fewer or more, which includes a row
whose lines are gone, though a row of a path that cannot be read is not reported stale, since its
lines are unknown; and on a malformed row, which claims nothing and whose marker makes no line
ambiguous: a row with a number of fields other than 4, a carriage
return, a count that is not canonical ASCII decimal, an owner other than unit-2, unit-3 or keep,
an empty marker, a path that is not tracked, a path of a named exception, or the path and marker
of an earlier row that has 4 fields and no carriage return, whether or not that earlier row is
well formed.

The named exceptions are the gate's own 3 files, NAMED_EXCEPTIONS: this gate, the allowlist and
tools/test-check-licence-names.py. Their lines are not compared, since they must hold the terms.
Each must be tracked and must hold at least 1 matching line, as layer 1 reads it, since layer 2
does not read them, so the list cannot quietly cover a file that needs no exemption.

The gate fails closed, exiting 1 and naming the cause, and turns no error into an empty or clean
result: when the system has no O_NOFOLLOW or the root cannot be opened as a folder, and then it
runs no git and reads no file; when git ls-files cannot run, fails or lists nothing; when it
gives an entry that cannot be read (one with no tab, or without exactly 3 fields before its tab);
when an entry is unmerged (a stage other than 0); when a tracked path has a mode other than
100644 or 100755, such as a symbolic link (120000) or a submodule (160000); when a tracked path
is not a regular file in the work tree (which includes a path that is absolute, a path with a
part that is empty, 1 dot or 2 dots, and a path with a parent at any depth that is a symbolic
link or anything else but a folder) or cannot be opened or read; when a folder or the file that
the gate opened for a tracked path is no longer in its place after the read; and when the
allowlist cannot be read or is not UTF-8. When git ls-files lists entries and the gate can read
none of them, it names each entry and no other cause.

Output and exit codes. Each problem goes to standard error, prefixed "check-licence-names: ",
then, without --list, the line "check-licence-names: checked: N lines in M files; P problem(s)"
goes to standard output, where N and M count the matching lines and files outside the named
exceptions. Git's message (its standard error, read as UTF-8 with U+FFFD in place of bytes that
are not UTF-8) and an error's text are first made 1 line, each run of whitespace that Python's
str.split finds written as 1 space, or dropped at either end, and cut to their first 300
characters. Then, in every field that a problem line or --list shows (a path, line number,
allowlist row number, count, owner, marker, mode, stage, entry of git ls-files, git's exit code,
git's message or an error's text),
each character outside printable ASCII is written once as \\xHH, \\uHHHH or \\UHHHHHHHH, and a
backslash as \\\\, so no control byte reaches the output and no escape is cut. Exit 0 when the
allowlist and the tree agree; 1 on any problem; 2 on a bad invocation, such as an unknown option
(argparse's own code). It exits 2 also when layer 2 cannot decode a file, whatever other problem it
reports: a file that is not UTF-8 and is of none of BINARY_KINDS, a line of a file of
MARKUP_KINDS with a reference that does not decode, or a line of any file with a decimal reference
too long to decode. Each is a problem line that names the path, the
line where there is one, and the reason, a fixed phrase, and never the text it could not decode. It
exits 2 as well, with no other check, when tools/licence_text.py cannot be loaded. --list prints
"path:count" for each file outside the named exceptions with a matching line, then "total: N lines
in M files". It does not parse the allowlist, so it reports no unclaimed or ambiguous line, no
stale or malformed row and no allowlist that is not UTF-8. It exits 1 when the system has no
O_NOFOLLOW or the root cannot be opened as a folder; when git ls-files cannot run, fails or lists
nothing; on an entry of git ls-files that cannot be read; on an unmerged entry; on a tracked path
with a mode other than 100644 or 100755; on a tracked path, the allowlist included, that is not a
regular file in the work tree or cannot be read; on a tracked path with a folder or file that is no
longer in its place after the read; and on a named exception that is not tracked or holds no
matching line; and it exits 2 on a file that layer 2 cannot decode, as without --list. --root PATH
points the gate at another repository.

Not covered: another spelling of a licence, such as one in words without the 3 terms, a term split
over 2 lines, a term with a character inside it that the normalization of layer 2 keeps, such as
a hyphen or a combining mark, or a lookalike character that NFKC does not fold to ASCII, such as
a Cyrillic or Greek letter; text in an image or a font, which layer 2 skips; text that a script
builds or that CSS adds (content values) when the page is shown, from parts that no 1 tracked line
holds whole; a reference that does not decode in a file outside MARKUP_KINDS, which is left as
text; a generated file outside the build that the tree does not track; untracked and ignored
files; the index copy
of a file whose work-tree copy differs (in CI they are equal); a folder or file of the work tree
that is a mount point, such as a bind mount over a tracked file, and a file that is a hard link,
each read where it stands; a folder or file that another process moves out of the work tree after
the gate opens it, whose bytes the gate reads wherever it is, and refuses only when that folder or
file is not back in its place at the check after the read, since that check sees only where it is
then; the reads of git ls-files, of the repository that git finds from the open root folder, its
index and its configuration, which can lie outside the work tree; whether a line is a true
statement of a licence; whether the owner of a row is right, which is reviewed prose; and the named
exceptions' own lines. A row counts lines per file, so fixing 1 line and adding another of the same
kind in the same file passes.
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import re
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATTERN = re.compile(rb"BY-SA|ShareAlike|Creative Commons", re.IGNORECASE)
ALLOWLIST = "tools/licence-names-allowlist.tsv"
NAMED_EXCEPTIONS = ("tools/check-licence-names.py", ALLOWLIST, "tools/test-check-licence-names.py")
OWNERS = ("unit-2", "unit-3", "keep")
REGULAR_MODES = ("100644", "100755")
COUNT = re.compile(r"[1-9][0-9]*")
PREFIX = "check-licence-names: "
# The settings that would point git at another repository or index than the one at the root.
GIT_LOCATIONS = ("GIT_DIR", "GIT_INDEX_FILE", "GIT_COMMON_DIR")
NO_NOFOLLOW = "this system has no O_NOFOLLOW, so no path can be opened without following a symbolic link"
# Layer 2: the reading of a normalized, case-folded line; the extensions of the binary files that it skips when
# they are not UTF-8; and the extensions of the files in which a reference that does not decode is refused.
TERMS = re.compile(r"by-sa|sharealike|creative commons")
BINARY_KINDS = (".png", ".woff2", ".otf", ".ttf", ".ico")
MARKUP_KINDS = (".html", ".htm", ".svg", ".xml", ".md")
NORMALIZER = Path(__file__).resolve().parent / "licence_text.py"
CANNOT_DECODE = "cannot be decoded, so layer 2 cannot read it"


def load_normalizer():
    """tools/licence_text.py, loaded by its explicit path beside this file, never through sys.path, and with no
    bytecode written; or the type name of the error that stopped the load."""
    keep = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("licence_text", NORMALIZER)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.normalize, module.TextError
        return module
    except Exception as error:
        return type(error).__name__
    finally:
        sys.dont_write_bytecode = keep


def shown(text: str) -> str:
    """text with every character outside printable ASCII, and the backslash, written as an escape."""
    out = []
    for char in text:
        code = ord(char)
        if char == "\\":
            out.append("\\\\")
        elif 0x20 <= code < 0x7F:
            out.append(char)
        elif code < 0x100:
            out.append(f"\\x{code:02x}")
        elif code < 0x10000:
            out.append(f"\\u{code:04x}")
        else:
            out.append(f"\\U{code:08x}")
    return "".join(out)


def error_text(error: BaseException) -> str:
    return f"{type(error).__name__}: {shown(' '.join(str(error).split())[:300])}"


def open_root(root: Path, problems: list):
    """A descriptor of the root folder, opened once, or None, with a problem, when it cannot be opened."""
    if not hasattr(os, "O_NOFOLLOW"):
        problems.append(f"{NO_NOFOLLOW}, and the gate runs no git and reads no file")
        return None
    cannot = f"{shown(os.fsdecode(root))}: cannot open the root folder"
    try:
        # O_NONBLOCK, so a FIFO at the root opens at once without O_DIRECTORY and the check below refuses it.
        fd = os.open(root, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NONBLOCK", 0))
    except OSError as error:
        problems.append(f"{cannot}: {error_text(error)}")
        return None
    try:
        if stat.S_ISDIR(os.fstat(fd).st_mode):
            return fd
        problems.append(f"{cannot}: it is not a folder")
    except OSError as error:
        problems.append(f"{cannot}: {error_text(error)}")
    os.close(fd)
    return None


def tracked(root: int, problems: list):
    """{path: mode} for each entry git ls-files lists in the open root folder, or None when the listing fails."""
    argv = ["git", "ls-files", "--stage", "-z"]
    env = {name: value for name, value in os.environ.items() if name not in GIT_LOCATIONS}
    try:
        # Git starts in the folder of the root descriptor, wherever that folder now is, not at a path.
        done = subprocess.run(argv, capture_output=True, stdin=subprocess.DEVNULL, shell=False, env=env,
                              preexec_fn=lambda: os.fchdir(root))
    except subprocess.SubprocessError as error:
        # The only code that runs in the child before git is the change into the root folder.
        problems.append("cannot run git ls-files, since the change into the root folder that the gate opened "
                        f"failed before git started, so no tracked file can be listed: {error_text(error)}")
        return None
    except OSError as error:
        problems.append(f"cannot run git ls-files, so no tracked file can be listed: {error_text(error)}")
        return None
    if done.returncode != 0:
        detail = shown(" ".join(done.stderr.decode("utf-8", "replace").split())[:300])
        problems.append(f"git ls-files exited {done.returncode}, so no tracked file can be listed: {detail}")
        return None
    entries, listed = {}, 0
    for entry in done.stdout.split(b"\0"):
        if not entry:
            continue
        listed += 1
        info, tab, raw = entry.partition(b"\t")
        fields = info.split()
        if not tab or len(fields) != 3:
            problems.append(f"git ls-files gave an entry that cannot be read: {shown(os.fsdecode(entry))}")
            continue
        path = os.fsdecode(raw)
        mode, stage = fields[0].decode("ascii", "replace"), fields[2].decode("ascii", "replace")
        if stage != "0":
            problems.append(f"{shown(path)}: an unmerged index entry (stage {shown(stage)}), so the gate "
                            "cannot tell which version is tracked")
        entries.setdefault(path, mode)
    if not listed:
        problems.append("git ls-files lists no tracked file, so there is nothing to compare")
        return None
    # When git listed entries and each was refused above with its own problem, nothing is compared.
    return entries or None


def in_place(parent: int, name: str, opened: int) -> bool:
    """Whether the entry at name in the folder parent is still the folder or file that opened holds."""
    try:
        entry = os.stat(name, dir_fd=parent, follow_symlinks=False)
    except (FileNotFoundError, NotADirectoryError):
        return False
    mine = os.fstat(opened)
    return (entry.st_dev, entry.st_ino) == (mine.st_dev, mine.st_ino)


def read_file(root: int, path: str, problems: list):
    """The bytes of the regular work-tree file at path, or None, with a problem, when it cannot be read.

    root is the descriptor of the root folder, which the caller opened once and closes. The path is
    opened 1 part at a time from it, each part inside the folder opened before it and none through a
    symbolic link, so neither a symbolic link in the work tree, made before or during the run, nor a
    root replaced after the open can lead a read outside the work tree. After the read each folder
    and the file that were opened must still be in their place, the entry at their name in the
    folder before them, or the bytes read are refused. This refuses bytes; it prevents no read: a
    folder or file that another process moves out of the work tree after its open is read wherever
    it is, and its bytes are accepted when it is back in its place at that check. The other cases
    that remain, such as a folder or file of the work tree that is a mount point, are in the list of
    the module docstring."""
    not_regular = f"{shown(path)}: the tracked path is not a regular file in the work tree"
    parts = path.split("/")
    # An absolute path has an empty first part.
    if any(part in ("", ".", "..") for part in parts):
        problems.append(f"{not_regular}, since it is not a plain relative path")
        return None
    # Without O_NOFOLLOW no open can refuse a symbolic link, so the gate refuses and does not fall back.
    nofollow = getattr(os, "O_NOFOLLOW", None)
    if nofollow is None:
        problems.append(f"{shown(path)}: cannot read the tracked file: {NO_NOFOLLOW}")
        return None
    # O_NONBLOCK, so a FIFO in the place of a parent opens at once without O_DIRECTORY and is refused below.
    folder_flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | nofollow | getattr(os, "O_NONBLOCK", 0)
    # (the folder it was opened in, its name, its descriptor) for each folder opened below the root.
    steps, folder = [], root
    try:
        for number, part in enumerate(parts[:-1], 1):
            not_folder = f"{not_regular}, since its parent {shown('/'.join(parts[:number]))} is not a folder in the work tree"
            if not stat.S_ISDIR(os.lstat(part, dir_fd=folder).st_mode):
                problems.append(not_folder)
                return None
            inner = os.open(part, folder_flags, dir_fd=folder)
            steps.append((folder, part, inner))
            folder = inner
            if not stat.S_ISDIR(os.fstat(folder).st_mode):
                problems.append(not_folder)
                return None
        if not stat.S_ISREG(os.lstat(parts[-1], dir_fd=folder).st_mode):
            problems.append(not_regular)
            return None
        fd = os.open(parts[-1], os.O_RDONLY | nofollow | getattr(os, "O_NONBLOCK", 0), dir_fd=folder)
        with os.fdopen(fd, "rb") as handle:
            if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
                problems.append(not_regular)
                return None
            data = handle.read()
            # From the root outwards, so the first entry that moved is the one named.
            for number, (parent, part, opened) in enumerate([*steps, (folder, parts[-1], handle.fileno())], 1):
                if not in_place(parent, part, opened):
                    problems.append(f"{shown(path)}: the work tree changed while the gate read the file, since "
                                    f"{shown('/'.join(parts[:number]))} is no longer where the gate opened it")
                    return None
            return data
    except OSError as error:
        problems.append(f"{shown(path)}: cannot read the tracked file: {error_text(error)}")
        return None
    finally:
        for _, _, opened in steps:
            os.close(opened)


def layer_two(normalizer, path: str, data: bytes, undecodable: list) -> set:
    """The numbers of the lines of data that name a licence term in layer 2; a file that it cannot decode adds a
    problem to undecodable, naming its path, its line where it has one, and the reason, never its text."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        if not path.endswith(BINARY_KINDS):
            undecodable.append(f"{shown(path)}: {CANNOT_DECODE}: it is not UTF-8")
        return set()
    strict, numbers = path.endswith(MARKUP_KINDS), set()
    for number, line in enumerate(text.split("\n"), 1):
        try:
            reading = normalizer.normalize(line, decode=True, strict=strict).casefold()
        except normalizer.TextError as error:
            undecodable.append(f"{shown(path)}:{number}: {CANNOT_DECODE}: {shown(error.reason)}")
            return numbers
        if TERMS.search(reading):
            numbers.add(number)
    return numbers


def matching_lines(data: bytes, also: set = frozenset()) -> list:
    """(line number, line) for each line of data, split at LF only, that names a licence term in layer 1 or whose
    number is in also, the lines that layer 2 finds."""
    return [(number, line) for number, line in enumerate(data.split(b"\n"), 1)
            if PATTERN.search(line) or number in also]


def scan(root: int, entries: dict, problems: list, normalizer=None, undecodable: list | None = None):
    """({path: [(number, line)]} for files outside the named exceptions, the set of unreadable paths). With a
    normalizer, layer 2 reads each file too, and adds to undecodable each file that it cannot decode."""
    found, unreadable = {}, set()
    for path, mode in sorted(entries.items()):
        if mode not in REGULAR_MODES:
            problems.append(f"{shown(path)}: tracked with mode {shown(mode)}, not as a regular file "
                            "(a symbolic link or a submodule), so the gate cannot read it")
            unreadable.add(path)
            continue
        data = read_file(root, path, problems)
        if data is None:
            unreadable.add(path)
            continue
        # The named exceptions' lines are compared in neither layer, so layer 2 does not read them.
        also = (layer_two(normalizer, path, data, undecodable)
                if normalizer is not None and path not in NAMED_EXCEPTIONS else frozenset())
        lines = matching_lines(data, also)
        if path in NAMED_EXCEPTIONS:
            if not lines:
                problems.append(f"{shown(path)}: a named exception that holds no matching line")
        elif lines:
            found[path] = lines
    for path in NAMED_EXCEPTIONS:
        if path not in entries:
            problems.append(f"{shown(path)}: a named exception that git does not track")
    return found, unreadable


def read_allowlist(root: int, entries: dict, problems: list) -> list:
    """The well-formed rows of the allowlist, each (row line number, path, count text, owner, marker)."""
    data = read_file(root, ALLOWLIST, problems)
    if data is None:
        problems.append(f"{ALLOWLIST}: the allowlist cannot be read, so no line can be claimed")
        return []
    try:
        text = data.decode("utf-8", "strict")
    except UnicodeDecodeError as error:
        problems.append(f"{ALLOWLIST}: the allowlist is not UTF-8: {error_text(error)}")
        return []
    rows, seen = [], {}
    for number, line in enumerate(text.split("\n"), 1):
        if line == "" or line.startswith("#"):
            continue
        where = f"{ALLOWLIST}:{number}: malformed row"
        if "\r" in line:
            problems.append(f"{where}: it holds a carriage return")
            continue
        fields = line.split("\t")
        if len(fields) != 4:
            problems.append(f"{where}: it has {len(fields)} tab-separated field(s), not 4")
            continue
        path, count, owner, marker = fields
        earlier = seen.setdefault((path, marker), number)
        if earlier == number:
            earlier = None
        if not COUNT.fullmatch(count):
            problems.append(f"{where}: the count '{shown(count)}' is not canonical ASCII decimal: digits 0 to 9 "
                            "only, from 1, with no sign, space or leading zero")
        elif owner not in OWNERS:
            problems.append(f"{where}: the owner '{shown(owner)}' is none of {', '.join(OWNERS)}")
        elif not marker:
            problems.append(f"{where}: the marker is empty")
        elif path in NAMED_EXCEPTIONS:
            problems.append(f"{where}: {shown(path)} is a named exception, whose lines are not compared")
        elif path not in entries:
            problems.append(f"{where}: {shown(path)} is not a tracked path")
        elif earlier is not None:
            problems.append(f"{where}: it repeats the path and marker of row {earlier}")
        else:
            rows.append((number, path, count, owner, marker))
    return rows


def holds(line: bytes, marker: str) -> bool:
    """Whether line holds marker: for a whole-line marker, one that starts with ^ and ends with $, when
    line is exactly the text between them; for any other marker, when its text is part of line."""
    if marker.startswith("^") and marker.endswith("$"):
        return line == marker[1:-1].encode("utf-8")
    return marker.encode("utf-8") in line


def compare(found: dict, unreadable: set, rows: list, problems: list) -> None:
    by_path = {}
    for row in rows:
        by_path.setdefault(row[1], []).append(row)
    claimed = {row[0]: 0 for row in rows}
    for path, lines in found.items():
        mine = by_path.get(path, [])
        for number, line in lines:
            holders = [row for row in mine if holds(line, row[4])]
            if not holders:
                problems.append(f"{shown(path)}:{number}: names a licence term and no allowlist row claims it")
            elif len(holders) > 1:
                problems.append(f"{shown(path)}:{number}: holds the markers of allowlist rows "
                                f"{', '.join(str(row[0]) for row in holders)}, so it is ambiguous and no row "
                                "claims it")
            else:
                claimed[holders[0][0]] += 1
    for number, path, count, owner, marker in rows:
        if path in unreadable:
            continue
        if str(claimed[number]) != count:
            problems.append(f"{shown(path)}: allowlist row {number} ({shown(owner)}, marker '{shown(marker)}') is "
                            f"stale: it claims {claimed[number]} line(s), the allowlist says {shown(count)}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Check that the licence-name allowlist matches the tracked tree.")
    parser.add_argument("--root", type=Path, default=ROOT, help="the repository to check (default: this one)")
    parser.add_argument("--list", action="store_true", help="print path:count per file and the total")
    args = parser.parse_args(argv)
    normalizer = load_normalizer()
    if isinstance(normalizer, str):
        print(f"{PREFIX}tools/{NORMALIZER.name} cannot be loaded, so layer 2 cannot run: {shown(normalizer)}",
              file=sys.stderr)
        return 2
    problems, undecodable = [], []
    # The root is opened once, before git runs, and every later step starts from this descriptor.
    root = open_root(args.root, problems)
    try:
        entries = tracked(root, problems) if root is not None else None
        found, unreadable = (scan(root, entries, problems, normalizer, undecodable) if entries is not None
                             else ({}, set()))
        lines = sum(len(v) for v in found.values())
        if args.list:
            for path, matched in sorted(found.items()):
                print(f"{shown(path)}:{len(matched)}")
            print(f"total: {lines} lines in {len(found)} files")
        elif entries is not None:
            compare(found, unreadable, read_allowlist(root, entries, problems), problems)
    finally:
        if root is not None:
            os.close(root)
    problems += undecodable
    for problem in problems:
        print(PREFIX + problem, file=sys.stderr)
    if not args.list:
        print(f"{PREFIX}checked: {lines} lines in {len(found)} files; {len(problems)} problem(s)")
    return 2 if undecodable else 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
