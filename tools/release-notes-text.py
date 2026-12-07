#!/usr/bin/env python3
"""Check that a release notes file follows the release notes format.

This check guarantees only the shape of the notes: a fixed first line that
names the version of the file, then bullet lines of plain text, each with at
least 1 letter, from a closed set of characters that holds none of the
characters that start Markdown or HTML markup able to hide text, and with
no version number other than the version of the file. What the notes say,
and whether they describe this release, is checked by human review, in the
reviewed pull request that adds the notes and in the maintainer's merge of
it, not by this tool. The rule on version numbers reads only their shape, 3
or more numbers joined by dots: it refuses a bullet line such as
``- Release 1.0.15.`` in the notes of 1.0.16, and it does not judge what any
other words mean.

The release workflow passes ``release-notes/<version>.md`` to the create call
with ``--notes-file``, and GitHub renders it as Markdown on the release page.
The publish step runs this check on that file before its own tag operations
and the create call, and refuses to publish when it fails: on a dispatch, it
refuses before it pushes or moves the tag; on a tag push, that push has
already put the tag on origin when the run starts, and the refusal leaves the
tag there with no release. ``tools/check-portable-text-sync.sh``, which the
``check`` job of ``portable-text-sync.yml`` runs on every pull request and
push to ``main``, apart from the release workflow and its triggers, runs it
on the notes of the version in SKILL.md, so missing or invalid notes of a
version bump are reported there, on its pull request. That job is not a
required check, so its failure does not by itself block a merge. In both
places the version is the one SKILL.md names, which the workflow also
requires the tag to name.

The format is an allowlist: the file passes only when all of these hold.
The checker reads the lines in order and, on each line, its rules in the
order of rules 3 to 5, so the reason for a refusal under those rules names
the first line that breaks one; a refusal under rule 1, 2 or 6 is about the
file as a whole and names no line.

1. No part of its path is a symbolic link, the folder ``release-notes``
   included, and the file itself is a regular file.
2. Its name is ``<version>.md``, where the version is numbers joined by dots,
   such as ``1.0.16``; that is the version the file must name.
3. Its bytes are valid UTF-8, and every line, the last included, ends with a
   line feed (LF).
4. Its first line is exactly ``<!-- Release notes of version <version> -->``
   for the version in its name. GitHub shows no HTML comment, so the line
   binds the file to its version without showing on the release page.
5. Every other line is either empty or a bullet line: ``- `` (a hyphen and
   1 space), then text that does not start with a space, holds only
   characters of ``TEXT_CHARACTERS``, holds at least 1 ASCII letter and
   holds no version number (``VERSION_NUMBER``: 3 or more numbers joined by
   dots, read as the longest such run) other than the version of the file.
6. It has at least 1 bullet line.

``TEXT_CHARACTERS`` is the ASCII letters and digits, the space and the
punctuation ``. , ; ' " ( ) - / ? ! % +``. It leaves out the characters that
start markup able to hide text, such as ``<``, ``>``, ``&``, ``$``, a
backtick, square brackets, a backslash and ``:``, other markup characters
such as ``*``, ``_``, ``~``, ``|``, ``#`` and ``@``, and every character
outside ASCII, so no white space other than the space, no format character
and no filler can stand in for a word. The format refuses much plain
Markdown that a renderer shows, such as links, emphasis, code spans,
accented letters and lines that continue a bullet; the author then writes
the notes as plain bullet lines. It accepts a bullet line whose text starts
with another list marker, such as ``- - Fixed``, which a renderer shows as a
list inside a list, with its text.

Usage: ``release-notes-text.py FILE``. Exit 0 when the file passes, 1 with
the reason on standard error when it does not, and 2 on a usage error.
"""

from __future__ import annotations

import os
import re
import stat
import string
import sys
from pathlib import Path

PROG = "release-notes-text"

# The version in the name of a notes file: numbers joined by dots.
VERSION = re.compile(r"[0-9]+(?:\.[0-9]+)+")
BULLET = "- "
TEXT_CHARACTERS = frozenset(string.ascii_letters + string.digits + " .,;'\"()-/?!%+")
LETTERS = frozenset(string.ascii_letters)
# A version number in a bullet line: 3 or more numbers joined by dots. Each
# match is the longest such run, so the 1.0.15 of "1.0.15." is read whole.
VERSION_NUMBER = re.compile(r"[0-9]+(?:\.[0-9]+){2,}")


def version_line(version: str) -> str:
    """The first line of the release notes of version."""
    return f"<!-- Release notes of version {version} -->"


def refuse(message: str) -> int:
    print(f"{PROG}: {message}", file=sys.stderr)
    return 1


def format_problem(name: str, version: str, data: bytes) -> str | None:
    """The reason data, the bytes of the notes file name of version, breaks
    rules 3 to 6 of the module docstring, or None when it follows them. The
    lines are read in order, and each line against rules 3, 4 and 5 in that
    order, so the reason names the first line that breaks one of them."""
    first = (f"{name} line 1 is not {version_line(version)!r}, so the file does not name version {version}"
             " as its own")
    chunks = data.split(b"\n")
    # The bytes after the last line feed: empty when the file ends with one,
    # and otherwise a last line with no line feed at its end. A line feed
    # byte is never part of a longer UTF-8 sequence, so each line decodes on
    # its own exactly as it does within the whole file.
    unended = chunks.pop()
    if unended:
        chunks.append(unended)
    if not chunks:
        return first
    bullets = 0
    for number, chunk in enumerate(chunks, start=1):
        try:
            line = chunk.decode("utf-8")
        except UnicodeDecodeError:
            return f"{name} line {number} is not valid UTF-8"
        if unended and number == len(chunks):
            return (f"{name} line {number} has no line feed at its end, and every line, the last included,"
                    " must end with one")
        if number == 1:
            if line != version_line(version):
                return first
            continue
        if line == "":
            continue
        if not line.startswith(BULLET):
            return f"{name} line {number} is neither empty nor a bullet line ({BULLET!r} and then text)"
        body = line[len(BULLET):]
        for character in body:
            if character not in TEXT_CHARACTERS:
                return (f"{name} line {number} holds {character!r} (U+{ord(character):04X}), which is not one of"
                        " the characters release notes may hold")
        if body.startswith(" "):
            return f"{name} line {number} has more than 1 space after its bullet marker"
        if not any(character in LETTERS for character in body):
            return f"{name} line {number} is a bullet line with no letter"
        for match in VERSION_NUMBER.finditer(body):
            if match.group() != version:
                return (f"{name} line {number} names version {match.group()}, but the file holds the notes of"
                        f" version {version}")
        bullets += 1
    if bullets == 0:
        return f"{name} has no bullet line, so a reader of the release would see no notes"
    return None


def check(name: str) -> int:
    path = Path(name)
    if not path.parts or path.is_absolute() or ".." in path.parts:
        return refuse(f"{name!r} is not a relative path inside the repository")
    prefix = Path()
    for part in path.parts:
        prefix = prefix / part
        try:
            mode = os.lstat(prefix).st_mode
        except FileNotFoundError:
            return refuse(f"{prefix} does not exist")
        except OSError as error:
            return refuse(f"could not read {prefix}: {error}")
        if stat.S_ISLNK(mode):
            return refuse(f"{prefix} is a symbolic link")
    if not stat.S_ISREG(mode):
        return refuse(f"{name} is not a regular file")
    if path.suffix != ".md" or not VERSION.fullmatch(path.stem):
        return refuse(f"{name} is not named <version>.md, so it names no version")
    version = path.stem
    try:
        descriptor = os.open(name, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as error:
        return refuse(f"could not open {name}: {error}")
    with os.fdopen(descriptor, "rb") as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            return refuse(f"{name} is not a regular file")
        data = handle.read()
    problem = format_problem(name, version, data)
    if problem is not None:
        return refuse(problem)
    return 0


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(f"usage: {PROG} FILE", file=sys.stderr)
        return 2
    return check(argv[1])


if __name__ == "__main__":
    sys.exit(main(sys.argv))
