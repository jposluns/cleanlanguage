#!/usr/bin/env python3
"""Check that a release notes file names its version and shows a reader text.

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
2. Its name is ``<version>.md``, which gives the version it must name.
3. Its bytes are valid UTF-8.
4. Its first line, after at most 1 byte order mark, is exactly
   ``<!-- Release notes of version <version> -->`` for the version in its
   name. GitHub shows no HTML comment, so the line binds the file to its
   version without showing on the release page.
5. It holds a letter or a digit that a Markdown renderer shows: a character
   for which ``str.isalnum`` is true, in any script, that is not a Unicode
   default ignorable code point (such as the Hangul fillers U+115F, U+1160,
   U+3164 and U+FFA0, which a renderer shows as blank), that lies outside
   every span listed below, after HTML character references are decoded.

The spans are the parts of the source a renderer can leave unshown. The check
finds each kind on the source text on its own, not on what another finding
left, and reads each as reaching at least as far as a renderer could hide, so
reading wide errs towards a refusal; tools/test-release-skill-workflow.py
pins each kind with a case:

- an HTML comment, from ``<!--`` to the next ``-->``, and a processing
  instruction, to ``?>``, each to the end of the file when its end is
  missing; a declaration, a CDATA section or a bogus comment (``<!``, or
  ``</`` without a letter), to the next ``>``, where a browser ends it;
- an HTML tag, read as a browser reads it, so a ``>`` inside a quoted
  attribute value does not end it, and an autolink;
- the content of an HTML element, from its start tag to its end tag (or the
  end of the file), unless the element and every element around it is one
  of ``KEPT_ELEMENTS`` and has no attribute, so the content of ``script``,
  ``style`` or ``template``, and of an element with ``hidden`` or ``style``,
  never counts; an end tag ends an element only when that element is the
  innermost one open here, so an end tag a browser ignores ends nothing,
  and an element a browser closes without its end tag stays open here;
- a fenced code block, from its opening fence line, info string included,
  to a closing fence with the same prefix (or the end of the file), since a
  renderer can draw a ``math``, ``mermaid`` or map block as a picture;
- a link reference definition or a footnote definition: from a line that
  starts with ``[`` (after any indent, block quote or list marker) to the
  end of its paragraph when that paragraph holds ``]:``, and for a footnote,
  the blank and indented lines after it too;
- an image, from ``![`` to the end of its paragraph;
- a link destination, a link title or a reference label, from ``](`` or
  ``][`` to the end of its paragraph;
- a task list marker, ``[ ]`` or ``[x]``, and an emoji shortcode such as
  ``:smile:``;
- math, from a ``$`` to the next ``$``, or to the end of the file.

A paragraph here is a run of lines with no line of spaces and tabs alone
between them, which is never shorter than a paragraph a renderer reads.

Residuals: the check reads whether a reader sees a letter or a digit, not
what the words say, and it binds the file to its version only through the
first line. The words below that line are not bound: a file whose first line
names its own version and whose words describe another release passes, so
the notes are reviewed with the version bump. The spans are a model of what
GitHub hides, not GitHub's renderer, so a way of hiding text that the model
lacks would pass; each one found becomes a span and a case. The check reads
every span widely, so it can refuse notes that a renderer shows: words only
in a code span or a code block, in an element with an attribute, after an
HTML tag that a renderer shows as text, after a link or an image in the same
paragraph, or between 2 ``$`` signs.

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


def version_line(version: str) -> str:
    """The first line of the release notes of version."""
    return f"<!-- Release notes of version {version} -->"


# HTML elements whose content a browser shows, so their text counts when
# the element and every element around it has no attribute.
KEPT_ELEMENTS = frozenset((
    "p", "div", "span", "b", "i", "em", "strong", "code", "pre", "kbd", "samp", "var", "tt", "s",
    "strike", "del", "ins", "sub", "sup", "small", "mark", "q", "cite", "dfn", "abbr", "h1", "h2",
    "h3", "h4", "h5", "h6", "blockquote", "ul", "ol", "li", "dl", "dt", "dd",
))
# The HTML void elements, which have no content and no end tag.
VOID_ELEMENTS = frozenset((
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr",
))

# The Unicode default ignorable code points (DerivedCoreProperties.txt),
# which a renderer shows as nothing.
DEFAULT_IGNORABLE = (
    (0x00AD, 0x00AD), (0x034F, 0x034F), (0x061C, 0x061C), (0x115F, 0x1160), (0x17B4, 0x17B5),
    (0x180B, 0x180F), (0x200B, 0x200F), (0x202A, 0x202E), (0x2060, 0x206F), (0x3164, 0x3164),
    (0xFE00, 0xFE0F), (0xFEFF, 0xFEFF), (0xFFA0, 0xFFA0), (0xFFF0, 0xFFF8), (0x1BCA0, 0x1BCA3),
    (0x1D173, 0x1D17A), (0xE0000, 0xE0FFF),
)

AUTOLINK = re.compile(
    r"<(?:[A-Za-z][A-Za-z0-9+.\-]{1,31}:[^\s<>]*"
    r"|[A-Za-z0-9.!#$%&'*+/=?^_`{|}~\-]+@[A-Za-z0-9](?:[A-Za-z0-9\-]{0,61}[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9\-]{0,61}[A-Za-z0-9])?)*)>")
# The start of a line before its content: indent, block quote markers and
# list markers, read widely.
LINE_PREFIX = re.compile(r"[ \t>*+\-]*(?:[0-9]+[.)][ \t>*+\-]*)*")
FENCE = re.compile(r"(`{3,}|~{3,})")
TASK_MARKER = re.compile(r"\[[ xX]\]")
EMOJI = re.compile(r":[A-Za-z0-9_+\-]+:")
SPACE = " \t\n\f\r"


def is_visible_character(character: str) -> bool:
    if not character.isalnum():
        return False
    code = ord(character)
    return not any(low <= code <= high for low, high in DEFAULT_IGNORABLE)


def read_tag(text: str, start: int) -> tuple[int, str, bool, bool]:
    """Read the tag that starts at text[start] (a ``<`` followed by a letter
    or by ``/`` and a letter) as the HTML tokenizer reads it. Return the
    index after it (len(text) when it never ends), its lower-case name,
    whether it is an end tag and whether it has an attribute."""
    i = start + 1
    end_tag = text.startswith("/", i)
    if end_tag:
        i += 1
    name_start = i
    while i < len(text) and text[i] not in SPACE + "/>":
        i += 1
    name = text[name_start:i].lower()
    attribute = False
    # The states of the HTML tokenizer from the tag name state on. A step
    # that reconsumes its character changes the state and leaves i alone.
    state = "before name"
    while i < len(text):
        character = text[i]
        if character == ">" and state in ("before name", "name", "after name", "before value",
                                           "after quoted", "unquoted", "self-closing"):
            return i + 1, name, end_tag, attribute
        if state == "before name":
            if character in SPACE:
                i += 1
            elif character == "/":
                state = "after name"
            else:
                # "=" here starts a name that holds it, as anything else does.
                attribute = True
                state = "name"
                i += 1
        elif state == "name":
            if character in SPACE or character == "/":
                state = "after name"
            elif character == "=":
                state = "before value"
                i += 1
            else:
                i += 1
        elif state == "after name":
            if character in SPACE:
                i += 1
            elif character == "/":
                state = "self-closing"
                i += 1
            elif character == "=":
                state = "before value"
                i += 1
            else:
                attribute = True
                state = "name"
        elif state == "before value":
            if character in SPACE:
                i += 1
            elif character in "\"'":
                close = text.find(character, i + 1)
                if close < 0:
                    return len(text), name, end_tag, attribute
                i = close + 1
                state = "after quoted"
            else:
                state = "unquoted"
        elif state == "after quoted":
            if character in SPACE:
                state = "before name"
                i += 1
            elif character == "/":
                state = "self-closing"
                i += 1
            else:
                state = "before name"
        elif state == "unquoted":
            if character in SPACE:
                state = "before name"
            i += 1
        else:  # self-closing
            state = "before name"
    return len(text), name, end_tag, attribute


def find_end(text: str, start: int, marker: str, case_insensitive: bool = False) -> int:
    """The index after the first marker at or after start, or len(text)."""
    haystack = text.lower() if case_insensitive else text
    found = haystack.find(marker, start)
    return len(text) if found < 0 else found + len(marker)


def html_spans(text: str) -> list[tuple[int, int]]:
    """The spans of text that HTML markup hides: comments, processing
    instructions, declarations, CDATA sections, bogus comments, tags,
    autolinks, and the content of elements that are not kept, by the rules
    of the module docstring."""
    spans = []
    stack: list[tuple[str, bool]] = []  # (name, shown)
    hidden_from = None
    i = 0

    def shown() -> bool:
        return all(kept for _name, kept in stack)

    while True:
        found = text.find("<", i)
        if found < 0:
            break
        i = found
        if text.startswith("<!--", i):
            end = find_end(text, i + 4, "-->")
        elif text.startswith("<?", i):
            end = find_end(text, i + 2, "?>")
        elif text.startswith("<!", i) or (text.startswith("</", i) and not text[i + 2:i + 3].isalpha()
                                         and not text.startswith("</>", i)):
            end = find_end(text, i + 2, ">")
        elif AUTOLINK.match(text, i):
            end = AUTOLINK.match(text, i).end()
        elif text[i + 1:i + 2].isalpha() or (text.startswith("</", i) and text[i + 2:i + 3].isalpha()):
            end, name, end_tag, attribute = read_tag(text, i)
            if end_tag:
                if stack and stack[-1][0] == name:
                    stack.pop()
                    if hidden_from is not None and shown():
                        spans.append((hidden_from, i))
                        hidden_from = None
            elif name not in VOID_ELEMENTS:
                was_shown = shown()
                stack.append((name, name in KEPT_ELEMENTS and not attribute))
                if was_shown and not shown():
                    hidden_from = end
        else:
            i += 1
            continue
        spans.append((i, end))
        i = end
    if hidden_from is not None:
        spans.append((hidden_from, len(text)))
    return spans


def paragraph_ends(lines: list[str]) -> list[int]:
    """For each line, the index of the last line of its paragraph: the run of
    lines with no line of spaces and tabs alone between them."""
    ends = [0] * len(lines)
    last = len(lines) - 1
    for index in range(len(lines) - 1, -1, -1):
        if lines[index].strip(" \t") == "":
            last = index - 1
            ends[index] = index
        else:
            ends[index] = last
    return ends


def block_spans(text: str) -> list[tuple[int, int]]:
    """The spans of text that fenced code blocks, link reference definitions,
    footnote definitions, images and link destinations hide, by the rules of
    the module docstring."""
    spans = []
    lines = text.split("\n")
    starts = []
    offset = 0
    for line in lines:
        starts.append(offset)
        offset += len(line) + 1
    ends = paragraph_ends(lines)

    def end_of_line(index: int) -> int:
        return min(starts[index] + len(lines[index]), len(text))

    index = 0
    while index < len(lines):
        line = lines[index]
        prefix = LINE_PREFIX.match(line).group(0)
        content = line[len(prefix):]
        fence = FENCE.match(content)
        if fence:
            run = fence.group(1)
            close = index + 1
            while close < len(lines):
                other = lines[close]
                if other.startswith(prefix):
                    rest = other[len(prefix):].rstrip(" \t")
                    if len(rest) >= len(run) and set(rest) == {run[0]}:
                        break
                close += 1
            last = min(close, len(lines) - 1)
            spans.append((starts[index], end_of_line(last)))
            index = last + 1
            continue
        if content.startswith("["):
            paragraph = text[starts[index] + len(prefix):end_of_line(ends[index])]
            if "]:" in paragraph:
                last = ends[index]
                if content.startswith("[^"):
                    while last + 1 < len(lines) and (lines[last + 1].strip(" \t") == ""
                                                     or lines[last + 1][:1] in (" ", "\t")):
                        last += 1
                spans.append((starts[index], end_of_line(last)))
        for marker in ("![", "](", "]["):
            position = line.find(marker)
            if position >= 0:
                spans.append((starts[index] + position, end_of_line(ends[index])))
        index += 1
    return spans


def inline_spans(text: str) -> list[tuple[int, int]]:
    """The spans of task list markers, emoji shortcodes and math."""
    spans = [match.span() for pattern in (TASK_MARKER, EMOJI) for match in pattern.finditer(text)]
    i = 0
    while True:
        start = text.find("$", i)
        if start < 0:
            break
        close = text.find("$", start + 1)
        end = len(text) if close < 0 else close + 1
        spans.append((start, end))
        i = end
    return spans


def visible_text(text: str) -> str:
    """The text of the notes that a Markdown renderer can show, by the rules
    of the module docstring: every hidden span is replaced by a space, so no
    span joins the text on its 2 sides, and character references are
    decoded."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    hidden = bytearray(len(text))
    for start, end in html_spans(text) + block_spans(text) + inline_spans(text):
        hidden[start:end] = b"\x01" * (end - start)
    shown = "".join(" " if hidden[index] else character for index, character in enumerate(text))
    return html.unescape(shown)


def has_visible_word(text: str) -> bool:
    return any(is_visible_character(character) for character in visible_text(text))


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
    if path.suffix != ".md" or not path.stem:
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
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        return refuse(f"{name} is not valid UTF-8: {error}")
    first = text.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n").split("\n", 1)[0]
    if first != version_line(version):
        return refuse(f"the first line of {name} is not {version_line(version)!r}, so the file does not"
                      f" name version {version} as its own")
    if not has_visible_word(text):
        return refuse(f"{name} has no letter or digit that a Markdown renderer shows, so a reader of the"
                      " release would see no notes")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(f"usage: {PROG} FILE", file=sys.stderr)
        return 2
    return check(argv[1])


if __name__ == "__main__":
    sys.exit(main(sys.argv))
