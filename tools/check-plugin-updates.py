#!/usr/bin/env python3
"""Check the files of the plugin's option on automatic updates.

The Claude Code plugin, cleanlanguage/, carries 1 folder that holds programs:
cleanlanguage/updates/, with 1 text that an assistant reads and 3 programs
that do the same thing on different computers. TABLE is the 1 place that
names the files of that folder and records the sha256 of each;
tools/test-plugin-updates.py holds TABLE to those 4 names. The root
.gitattributes keeps git from changing the line ends of these files and of
TABLE in a checkout, so that their bytes stay those of TABLE and TABLE keeps
its form. This gate reads the work tree, offline,
with the standard library, and makes 3 checks; the tag starts each FAIL line.

  PU1  bytes     each file that TABLE names stands in cleanlanguage/updates/
                 as a regular file behind no link, and its bytes have the
                 recorded sha256. A missing file and a changed byte fail.
  PU2  folder    cleanlanguage/updates/ holds no entry that TABLE does not
                 name: no further file, no folder and no link.
  PU3  programs  no program lies anywhere else under cleanlanguage/. A file
                 counts as a program when its name ends, in any letter case,
                 with an ending of PROGRAM_ENDINGS, or when its first bytes
                 are 1 of PROGRAM_STARTS. An entry there that is neither a
                 regular file nor a folder, such as a link, fails as well,
                 since the gate cannot say what it is.

TABLE is in the form that sha256sum writes and reads: for each file 1 line of
64 lower-case hexadecimal digits, 2 blanks and the bare name of the file,
ended by a line feed, the names in byte order and each once. A name starts
with an ASCII letter or digit and holds only ASCII letters, digits, dots,
hyphens and underscores. tools/release-package.sh reads the same table at
HEAD: it admits these names to the package, keeps them out of the skill zip
and the flat zip, and requires them in the plugin zip. So a new file for
cleanlanguage/updates/ is the file and 1 line of TABLE, and new bytes for a
file are the file and the digest of its line; no program names a file of that
folder.

Output and exit status:
  0: every check holds; 1 last line that starts "OK:".
  1: 1 line "FAIL <tag>: ..." for each fault, then a last line
     "FAIL: <n> faults" ("FAIL: 1 fault" for 1).
  2: an argument was given: on standard error 1 line that names the first
     one. The gate takes no argument and then makes no check.
  3: TABLE or the tree could not be read: on standard error 1 cause line and
     a last line "UNREADABLE: exit 3". A TABLE that is missing, is behind a
     link, is empty or breaks its form is such a cause.

Residual: the gate reads names and bytes, not git. It does not see the mode
that git records for a file; tools/release-package.sh requires mode 100644
for every file under cleanlanguage/ at HEAD. It does not judge what a file
does: a program under a name and with first bytes that PU3 does not list is
not seen, and neither is a change of a file that TABLE names when the digest
of its line changes with it. So the bytes of a program that starts with no
mark of PROGRAM_STARTS pass under a name such as run.md or run.yaml, and a
TABLE and a folder that change together pass with fewer or more files:
tools/test-plugin-updates.py alone holds TABLE to its 4 names. It does not
run the programs.

Usage: python3 -I tools/check-plugin-updates.py
"""

from __future__ import annotations

import hashlib
import os
import re
import stat
import sys
from pathlib import Path

PROG = "check-plugin-updates"
REPO_ROOT = Path(__file__).resolve().parent.parent

PLUGIN = "cleanlanguage"
UPDATES = "cleanlanguage/updates"
TABLE = "tools/plugin-updates.sha256"
# 1 line of TABLE, without the line feed that ends it.
ROW = re.compile(r"([0-9a-f]{64})  ([A-Za-z0-9][A-Za-z0-9._-]*)")
# The endings that make a file under cleanlanguage/ a program for PU3, in lower case.
PROGRAM_ENDINGS = (".py", ".pyc", ".pyw", ".sh", ".bash", ".zsh", ".ps1", ".psm1", ".bat", ".cmd", ".js", ".mjs",
                   ".cjs", ".ts", ".rb", ".pl", ".php", ".lua", ".vbs", ".exe", ".dll", ".so", ".dylib", ".jar",
                   ".wasm")
# The first bytes that make a file a program for PU3, whatever its name: an interpreter line, and an ELF file.
PROGRAM_STARTS = (b"#!", b"\x7fELF")
CHECKS = {"PU1": "bytes", "PU2": "folder", "PU3": "programs"}


class Unreadable(Exception):
    """An input that cannot be read; the message names it and the cause."""


def one_line(text: str) -> str:
    """text with each character that str.isprintable refuses written as its Python backslash escape."""
    return "".join(char if char.isprintable() else repr(char)[1:-1] for char in text)


def emit(line: str, stream=None) -> None:
    print(one_line(line), file=stream)


def kind_of(path: Path) -> str:
    """"file", "folder", "missing" or "other" for the entry at path, read with os.lstat, so a link is "other"."""
    try:
        mode = os.lstat(path).st_mode
    except (FileNotFoundError, NotADirectoryError):
        return "missing"
    except OSError as error:
        raise Unreadable(f"{path.relative_to(REPO_ROOT)} could not be read: {error.strerror or error}") from error
    if stat.S_ISREG(mode):
        return "file"
    if stat.S_ISDIR(mode):
        return "folder"
    return "other"


def read_file(rel: str) -> bytes:
    """The bytes of the regular file at rel, each folder on the way a real folder and the file no link."""
    current = REPO_ROOT
    parts = rel.split("/")
    for index, part in enumerate(parts):
        current = current / part
        wanted = "file" if index == len(parts) - 1 else "folder"
        found = kind_of(current)
        if found != wanted:
            raise Unreadable(f"{rel} could not be read: {'/'.join(parts[:index + 1])} is "
                             f"{'missing' if found == 'missing' else 'not a regular ' + wanted}")
    try:
        return current.read_bytes()
    except OSError as error:
        raise Unreadable(f"{rel} could not be read: {error.strerror or error}") from error


def read_table() -> list:
    """The rows of TABLE as (digest, name), or Unreadable when TABLE breaks its form."""
    data = read_file(TABLE)
    if not data:
        raise Unreadable(f"{TABLE} is empty; it names at least 1 file")
    if not data.endswith(b"\n"):
        raise Unreadable(f"{TABLE} does not end with a line feed")
    try:
        text = data.decode("ascii")
    except UnicodeDecodeError as error:
        raise Unreadable(f"{TABLE} holds a byte outside ASCII") from error
    rows = []
    for number, line in enumerate(text[:-1].split("\n"), start=1):
        match = ROW.fullmatch(line)
        if match is None:
            raise Unreadable(f"{TABLE} line {number} is not 64 lower-case hexadecimal digits, 2 blanks and a "
                             f"bare file name: {line!r}")
        rows.append((match.group(1), match.group(2)))
    names = [name.encode("ascii") for _, name in rows]
    if names != sorted(set(names)):
        raise Unreadable(f"{TABLE} does not name each file once, in byte order")
    return rows


def check_bytes(rows: list, failures: list) -> None:
    """PU1."""
    for digest, name in rows:
        rel = f"{UPDATES}/{name}"
        found = kind_of(REPO_ROOT / rel) if kind_of(REPO_ROOT / UPDATES) == "folder" else "missing"
        if found == "missing":
            failures.append(f"PU1: {rel} is missing, but {TABLE} names it")
        elif found != "file":
            failures.append(f"PU1: {rel} is not a regular file")
        else:
            held = hashlib.sha256(read_file(rel)).hexdigest()
            if held != digest:
                failures.append(f"PU1: {rel} has sha256 {held}, not the {digest} that {TABLE} records")


def check_folder(rows: list, failures: list) -> None:
    """PU2."""
    folder = REPO_ROOT / UPDATES
    found = kind_of(folder)
    if found == "missing":
        return
    if found != "folder":
        failures.append(f"PU2: {UPDATES} is not a folder")
        return
    named = {name for _, name in rows}
    try:
        entries = sorted(os.listdir(folder))
    except OSError as error:
        raise Unreadable(f"{UPDATES} could not be listed: {error.strerror or error}") from error
    for entry in entries:
        if entry not in named:
            failures.append(f"PU2: {UPDATES}/{entry} is not named in {TABLE}")


def is_program(path: Path) -> str:
    """Why the regular file at path counts as a program, or "" when it does not."""
    lowered = path.name.lower()
    for ending in PROGRAM_ENDINGS:
        if lowered.endswith(ending):
            return f"its name ends with {ending}"
    try:
        with open(path, "rb") as handle:
            start = handle.read(max(len(mark) for mark in PROGRAM_STARTS))
    except OSError as error:
        raise Unreadable(f"{path.relative_to(REPO_ROOT)} could not be read: {error.strerror or error}") from error
    for mark in PROGRAM_STARTS:
        if start.startswith(mark):
            return f"it starts with the bytes {mark!r}"
    return ""


def check_programs(failures: list) -> int:
    """PU3: the count of files read under cleanlanguage/ outside cleanlanguage/updates/."""
    root = REPO_ROOT / PLUGIN
    if kind_of(root) != "folder":
        raise Unreadable(f"{PLUGIN} is not a folder")
    count = 0
    pending = [root]
    while pending:
        folder = pending.pop()
        try:
            entries = sorted(os.listdir(folder))
        except OSError as error:
            raise Unreadable(f"{folder.relative_to(REPO_ROOT)} could not be listed: "
                             f"{error.strerror or error}") from error
        for entry in entries:
            path = folder / entry
            rel = path.relative_to(REPO_ROOT).as_posix()
            if rel == UPDATES:
                continue
            found = kind_of(path)
            if found == "folder":
                pending.append(path)
            elif found == "file":
                count += 1
                why = is_program(path)
                if why:
                    failures.append(f"PU3: {rel} is a program outside {UPDATES}: {why}")
            else:
                failures.append(f"PU3: {rel} is neither a regular file nor a folder")
    return count


def run() -> int:
    failures: list = []
    rows = read_table()
    check_bytes(rows, failures)
    check_folder(rows, failures)
    count = check_programs(failures)
    for failure in failures:
        emit(f"FAIL {failure}")
    if failures:
        emit(f"FAIL: {len(failures)} {'fault' if len(failures) == 1 else 'faults'}")
        return 1
    tags = list(CHECKS)
    emit(f"OK: {tags[0]} to {tags[-1]} hold ({', '.join(CHECKS.values())}); {UPDATES} holds the {len(rows)} "
         f"{'file' if len(rows) == 1 else 'files'} of {TABLE}, and none of the {count} other files under "
         f"{PLUGIN}/ is a program")
    return 0


def main() -> int:
    try:
        return run()
    except Unreadable as error:
        cause = str(error)
    except Exception as error:
        # Whatever else stops the gate, it could not make its checks: exit 3, never exit 1.
        cause = f"the gate stopped on {type(error).__name__}: {error}"
    emit(f"{PROG}: {cause}", sys.stderr)
    emit("UNREADABLE: exit 3", sys.stderr)
    return 3


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(f"{sys.argv[0]}: unknown argument {sys.argv[1]!r}; this check takes no argument", file=sys.stderr)
        sys.exit(2)
    sys.exit(main())
