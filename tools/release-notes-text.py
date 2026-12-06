#!/usr/bin/env python3
"""Check that a release notes file holds text a reader of the release sees.

The release workflow passes ``release-notes/<version>.md`` to the create call
with ``--notes-file``, and GitHub renders it as Markdown on the release page.
Before the create call, the publish step runs this check on that file, and
refuses to publish when it fails. ``tools/check-portable-text-sync.sh`` runs
it on the notes of the version in SKILL.md on every pull request and push to
``main``, so a version bump without its notes fails there, before any tag is
pushed.

The file passes only when all of these hold:

1. No part of its path is a symbolic link, the folder ``release-notes``
   included, and the file itself is a regular file.
2. Its bytes are valid UTF-8.
3. It holds a word a reader sees: a letter or a digit (a character for which
   ``str.isalnum`` is true, in any script) that is left once these are
   removed, in this order:
   - each HTML comment, from ``<!--`` to the next ``-->``, or to the end of
     the file when no ``-->`` follows;
   - each HTML tag or declaration, a ``<`` directly followed by a letter,
     ``/``, ``!`` or ``?``, up to the next ``>``;
   - each Markdown image, ``![alt](target)``, whose alt text is not shown as
     text;
   - the target of each Markdown link, the ``(target)`` directly after a
     ``]``, so a link with no text shows nothing;
   - each Markdown link reference definition, a line ``[label]: target``
     with at most 3 spaces before it;
   and then each HTML character reference is decoded, so ``&nbsp;`` counts
   as the white space it shows.

White space of every kind (a non-breaking space among them), format
characters such as a zero-width space or a byte order mark, and Markdown
punctuation such as ``-``, ``#``, ``*`` or ``---`` hold no letter or digit,
so a file of those alone fails.

Residuals: the check reads whether a reader sees a word, not what the words
say; the notes are reviewed with the version bump. It reads the Markdown by
the rules above, not as GitHub renders it, so it can refuse a file whose only
words are a comment or a tag written inside a code span or a code block,
which GitHub shows as text.

Usage: ``release-notes-text.py FILE``. Exit 0 when the file passes, 1 with
the reason on standard error when it does not, and 2 on a usage error.
"""

from __future__ import annotations

import html
import os
import re
import stat
import sys
from pathlib import Path

PROG = "release-notes-text"

COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.S)
TAG = re.compile(r"<[A-Za-z/!?][^>]*>")
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
LINK_TARGET = re.compile(r"\]\([^)]*\)")
REFERENCE = re.compile(r"^ {0,3}\[[^\]]+\]:.*$", re.M)


def visible_text(text: str) -> str:
    """The text of the notes that a reader sees, by the rules of the module
    docstring."""
    text = COMMENT.sub("", text)
    text = TAG.sub("", text)
    text = IMAGE.sub("", text)
    text = LINK_TARGET.sub("]", text)
    text = REFERENCE.sub("", text)
    return html.unescape(text)


def has_visible_word(text: str) -> bool:
    return any(character.isalnum() for character in visible_text(text))


def refuse(message: str) -> int:
    print(f"{PROG}: {message}", file=sys.stderr)
    return 1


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
    try:
        descriptor = os.open(name, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as error:
        return refuse(f"could not open {name}: {error}")
    with os.fdopen(descriptor, "rb") as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            return refuse(f"{name} is not a regular file")
        data = handle.read()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        return refuse(f"{name} is not valid UTF-8: {error}")
    if not has_visible_word(text):
        return refuse(f"{name} has no letter or digit outside white space, HTML comments and markup,"
                      " so a reader of the release would see no notes")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(f"usage: {PROG} FILE", file=sys.stderr)
        return 2
    return check(argv[1])


if __name__ == "__main__":
    sys.exit(main(sys.argv))
