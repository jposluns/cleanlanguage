#!/usr/bin/env python3
"""Check that the copied baseline files still match their pin, offline.

``tools/copy-baseline.py`` copies the runtime files of a verified baseline
version into ``<output root>/assets/baseline/`` and records each file's SHA-256
in ``.baseline/pin.toml``, in the baseline README's format: a ``version`` key
and a ``[files]`` table of path to digest, the paths under ``assets/baseline/``
relative to the output root and the build tools' keys relative to the repository
root. The output root follows the base path in ``site-src/site.json``
(``site/draft/`` while staged, ``site/`` after promotion). The copied files are
never edited. This gate makes an edit, a replacement, a deletion or an addition
fail. The pin is also the one source of the baseline version: the generator
(``tools/build-site.py``) reads it for the ``?v=`` asset tokens.

What it verifies
----------------

1. ``.baseline/pin.toml`` parses as TOML and holds exactly ``version`` (X.Y.Z)
   and a non-empty ``[files]`` table whose every key is a relative path under
   ``assets/baseline/``, or exactly 1 of the build tool keys (``TOOLS``):
   ``.baseline/check_palette.py``, the card builder
   ``.baseline/build_card.js``, and its 3 Inter fonts and their licence in
   ``.baseline/card-fonts/``; and whose every value is a lower-case SHA-256.
   The version, each key and each value are matched whole, as are the base
   path in ``site-src/site.json`` and each ``SHA256SUMS`` line, so a value
   that ends in a newline is malformed. Only a newline ends a ``SHA256SUMS``
   line, and the last line must end in one, so a line that ends in a
   carriage return (CRLF) or in another character that ``str.splitlines()``
   takes as a line end, such as U+2028, is malformed, and so is a last line
   without its newline. Any other key, such as
   ``.baseline/site-card.toml``, is malformed: the card's data file and
   illustration are the site's own, not the version's.
   A malformed pin is a failure, never a pass: exit 3, or exit 1 when a
   folder that check 4 reads is refused first.
2. Each pinned file appears in the version's ``SHA256SUMS`` (kept as
   ``.baseline/SHA256SUMS``) under its name within the package, with the same
   digest, so the pin cannot name a file or a digest the published version
   does not have. A build tool's name within the package is its key with
   ``.baseline/`` replaced by ``tools/``, such as ``tools/check_palette.py``.
3. Each pinned file exists under the output root as a regular file, not a
   link, and hashes to its pinned digest. The build tools are checked the
   same way at their paths from the repository root, such as
   ``.baseline/check_palette.py``.
4. No file under ``<output root>/assets/baseline/`` or under
   ``.baseline/card-fonts/`` is missing from the pin, and no file or link under
   ``site/`` has the file name of a pinned build tool (``check_palette.py``,
   ``build_card.js``, or the name of a pinned font or of its licence): the
   build tools are pinned and not meant to be served, and one served under
   its own name fails. ``.baseline/``, ``site/`` and,
   when present, ``.baseline/card-fonts/`` must be folders, not links, and
   nothing under ``site/`` or ``.baseline/card-fonts/`` may be a link, since
   the files that a link leads to would not be checked. The card builder
   reads its fonts from that folder by fixed names, so an unpinned file
   there is not read today; the folder is checked so that it holds no file
   the pin does not list. A subfolder there is not refused as such: an empty
   one passes, and a file in one is reported as unpinned.
5. The keys of the pin are exactly the set that this site copies from the
   version. That set is ``REQUIRED`` and every file that the version's
   ``SHA256SUMS`` lists under ``fonts/`` or ``marks/``
   (``WHOLE_FOLDERS``), apart from a name that ends in ``.ico`` in any
   letter case. ``REQUIRED`` holds the 3 stylesheets, 4 of the README's 6
   scripts, ``LICENSE`` and ``NOTICE.md`` (``TOP_FILES``),
   ``marks/NOTICE.md``, the 9 logos in ``LOGOS`` under ``logos/``, and every
   build tool key in ``TOOLS``. So a copy that drops one, such as
   ``rail.js``, ``logos/vendorreplies.png``, ``.baseline/build_card.js`` or
   a font taken out of the pin and the folder together, fails even when the
   files present match, and so does any other pinned key. The font fails
   only while ``.baseline/SHA256SUMS`` lists it: the gate holds no digest
   of that list (see below), so a font taken out of the pin, the folder and
   ``SHA256SUMS`` together passes. This site leaves
   out ``matrix.js``, by the owner's decision, and ``select.js``, which no
   page loads (``LEFT_OUT``): each fails when it is pinned, and when an
   entry of its name stands at the top level of the copy folder.
   ``LEFT_OUT`` names top-level files only: a file of either name that
   ``SHA256SUMS`` lists under ``fonts/`` or ``marks/`` is in the set like
   any other file there.
6. The pin's version is the version that ``SHA256SUMS`` belongs to:
   ``SHA256SUMS`` lines carry no version, so the gate reads it from the
   version's own README, copied unserved to ``.baseline/README.md``, which
   must hash to the ``README.md`` digest that ``SHA256SUMS`` lists and start
   with ``# Baseline X.Y.Z: `` naming the pin's version. The specification,
   copied unserved to ``.baseline/SPECIFICATION.md`` and read by
   ``tools/test-build-site.py``, must hash to its listed digest too.
7. ``NOTICE.md``'s ``## Site template`` section is exactly the entry that the
   README's "Adoption in a repository" step 7 prescribes, with ``<version>``
   set to the pin's version, so an entry edited by hand, extended, or left on
   an earlier version, fails. The gate compares the file's lines, not its
   rendering: the section is the lines after the 1 line that is exactly
   ``## Site template``, up to the next heading of level 1 or 2, so a
   subsection's lines count, and its lines other than blank ones are compared
   byte for byte with the entry. Since the rendering can differ from the
   lines, the file also fails if any other line reads as that heading once
   trailing whitespace is stripped and case folded, or if any line of the
   file, in the section or not, holds an HTML comment opener (``<!--``) or
   is a code fence line: up to 3 spaces, then 3 or more backticks or tildes.
   Nothing else about the rendering is checked: a fence after a list or
   quote marker, or another line that renders as the heading in another
   form, such as indented, closed with ``#`` or underlined, is not refused
   as such. The README's step 7 is every line after its step line up to the
   first line that ``STEP_END`` matches: 1 or more digits, ``.`` and a
   space, with no indent, or up to 2 spaces, 1 to 6 ``#``, then a space, a
   tab or the end of the line. It must hold exactly 1 quoted line, the
   entry, as its first line other than blank ones, with a blank line or the
   step's end directly after it, and no ``<blockquote`` in any letter case.
   A quoted line starts with ``>`` after leading whitespace and any list
   markers (``-``, ``+``, ``*``, or 1 to 9 digits and ``.`` or ``)``, each
   followed by whitespace), such as ``> x``, ``- > x`` or ``1. > x``. A step
   or heading in any other form does not end the step: the lines after it,
   up to a line that ``STEP_END`` matches, are read as part of step 7, so
   the README fails closed (exit 3) if they hold a quoted line or a
   ``<blockquote``, or if that form's line directly follows the entry. The
   README is read only when it matches its digest, and a README that holds
   a carriage return anywhere is refused (exit 3).
8. The copy holds only the logos in ``LOGOS`` and no ``.ico`` file.
   From baseline 1.12.2 the README's step 2 copies from ``logos/`` only the
   files the site's pages load and those its card builder reads, and never
   an ``.ico`` file: the site builds its own ``favicon.ico`` with the card
   builder and serves it at its root. ``LOGOS`` names the logos of this
   site's copy, in 2 parts. ``PAGE_LOGOS`` is the 1 logo that the built
   pages load, ``vendorreplies.png`` of the footer. ``KEPT_LOGOS`` is the 6
   full-colour family logos and the site's own
   ``cleanlanguage-favicon.svg`` and ``cleanlanguage-touch.png``: the pages
   loaded them until they changed to the site's icons under
   ``images/icons/``, which lie outside the copy, and the site still
   serves them, since posts and other sites load them at their addresses
   and each is the destination of a rule of ``site/_redirects`` for an old
   icon path; the card builder's ``favicon`` key reads the first of the 2.
   ``tools/test-build-site.py`` holds ``PAGE_LOGOS`` equal to the logos the
   built pages load, and ``KEPT_LOGOS`` equal to the logos that the rules
   of ``site/_redirects`` send to. A pinned key under
   ``assets/baseline/logos/`` whose name is not in ``LOGOS``, and a pinned
   key or a copied file under ``assets/baseline/`` whose name ends in
   ``.ico`` in any letter case, in any folder, fails.

Every folder is listed with ``os.scandir``, so a folder or file that cannot be
read fails closed (exit 3) rather than reading as empty.

Each problem and each error it prints is 1 line, whatever the file names in
it: a character that is not printable, such as a newline, a carriage return
or an escape, is written as Python writes it in a string literal (``\\n``,
``\\r``, ``\\x1b``). A backslash is printed as it is, so a printed ``\\n`` can
also stand for a backslash followed by ``n``. Any other error, such as a
RecursionError from a deeply nested pin or ``site-src/site.json``, ends the run
with exit 3 and 1 line that names it, rather than a traceback. An interrupt
(Ctrl-C) ends the run with Python's own traceback.

What it does not verify
-----------------------

It does not fetch anything, and the README's pin format carries no digest of
``SHA256SUMS`` itself: ``tools/copy-baseline.py`` checks that digest at copy
time against the published value the operator supplies, and the pin's comment
records it for review. The README's heading and the wording of its step 7 are
the template's conventions, not a published format: a version that rewords
either fails closed (exit 3) until this gate and ``tools/copy-baseline.py``
learn the new form.

Exit codes:
  0  every copied file matches the pin
  1  a file drifted, is missing, is extra, or disagrees with SHA256SUMS; a
     file of the runtime and licence set, a logo in LOGOS or a build tool
     is not pinned; a file that SHA256SUMS lists under fonts/ or marks/ is
     not pinned; a pinned key is outside the set of check 5; a script in
     LEFT_OUT stands at the top level of the copy folder; a pinned logo is not in LOGOS; a pinned key or a copied
     file under the copy folder is an .ico file; a
     file or link under site/ has a pinned build tool's file name; a
     checked folder is a link or not a folder, or a link is under site/ or
     .baseline/card-fonts/; the pin's version is not the README's; or
     NOTICE.md's Site template entry
     is not the one the README prescribes, or NOTICE.md has another line that
     reads as its heading, or a comment opener or code fence line anywhere
  3  the pin or a file could not be read, or a file it reads whole is not a
     regular file or not UTF-8; a folder could not be listed; the pin, a
     SHA256SUMS line, or site-src/site.json or its base path is malformed;
     the copy folder under the output root is missing; the README
     lacks its version heading or a step 7 NOTICE entry in the form check 7
     gives, or holds a carriage return; Python is older than 3.11; or any
     other error stops the run, such as a RecursionError from a deeply nested
     pin or site-src/site.json
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path

try:
    import tomllib
except ImportError:  # Python older than 3.11
    print("check-baseline-pin: Python 3.11 or later is required (tomllib)", file=sys.stderr)
    raise SystemExit(3)

REPO_ROOT = Path(__file__).resolve().parent.parent
PIN = Path(".baseline/pin.toml")
SUMS = Path(".baseline/SHA256SUMS")
SITE_JSON = Path("site-src/site.json")
NOTICE = Path("NOTICE.md")
# The version's documents, copied unserved to .baseline/ by tools/copy-baseline.py: their names in SHA256SUMS.
DOCUMENTS = ("README.md", "SPECIFICATION.md")
README_HEADING = re.compile(r"^# Baseline ([0-9]+\.[0-9]+\.[0-9]+): ")
# The README's "Adoption in a repository" step 7 and the prefix of its quoted NOTICE entry, read by notice_entry(),
# which tools/copy-baseline.py loads from here; the step ends at its first line that STEP_END matches: 1 or more
# digits, "." and a space, with no indent, or up to 2 spaces, 1 to 6 "#", then a space, a tab or the end of the line.
# A QUOTED line starts with ">" after leading whitespace and any list markers; BLOCKQUOTE is the HTML form. The entry's
# section in NOTICE.md, which only a heading of the same or a higher level ends: up to 3 spaces, 1 or 2 "#", then a
# space, a tab or the end of the line. No line of NOTICE.md may hold COMMENT, an HTML comment opener, or match FENCE,
# a code fence line: up to 3 spaces, then 3 or more backticks or tildes.
NOTICE_STEP = "7. Add this entry to the repository's NOTICE:"
STEP_END = re.compile(r"^(?:[0-9]+\. | {0,2}#{1,6}(?:[ \t]|$))")
QUOTED = re.compile(r"^\s*(?:(?:[-+*]|[0-9]{1,9}[.)])\s+)*>")
BLOCKQUOTE = re.compile(r"<blockquote", re.IGNORECASE)
ENTRY_PREFIX = "   > "
NOTICE_SECTION = "## Site template"
SECTION_END = re.compile(r"^ {0,3}#{1,2}(?:[ \t]|$)")
COMMENT = "<!--"
FENCE = re.compile(r"^ {0,3}(?:`{3}|~{3})")
PREFIX = "assets/baseline/"
# The pinned build tools, which check 4 keeps out of site/ by name: each key in the pin, from the repository root, and
# its name in SHA256SUMS. tools/copy-baseline.py copies and pins exactly these. The card builder reads its fonts from
# card-fonts/ beside itself.
TOOLS = {
    ".baseline/check_palette.py": "tools/check_palette.py",
    ".baseline/build_card.js": "tools/build_card.js",
    ".baseline/card-fonts/Inter-Bold.otf": "tools/card-fonts/Inter-Bold.otf",
    ".baseline/card-fonts/Inter-ExtraBold.otf": "tools/card-fonts/Inter-ExtraBold.otf",
    ".baseline/card-fonts/Inter-Regular.otf": "tools/card-fonts/Inter-Regular.otf",
    ".baseline/card-fonts/inter-LICENSE.txt": "tools/card-fonts/inter-LICENSE.txt",
}
# The logos of the copy, by their names under logos/ in the version and under assets/baseline/logos/ in the copy
# (check 8), in 2 parts. PAGE_LOGOS: the 1 logo that the built pages load, vendorreplies.png of the footer.
# KEPT_LOGOS: the 6 full-colour family logos and the site's own favicon and touch icon, which the pages loaded until
# they changed to the site's icons under images/icons/ and which the site still serves: posts and other sites load
# them at their addresses, and each is the destination of a rule of site/_redirects for an old icon path; the card
# builder's favicon key also reads the favicon. tools/copy-baseline.py copies exactly LOGOS from logos/, and
# tools/test-build-site.py fails unless PAGE_LOGOS is exactly the logos the built pages load and KEPT_LOGOS exactly
# the logos that the rules of site/_redirects send to.
PAGE_LOGOS = ("vendorreplies.png",)
KEPT_LOGOS = (
    "aiqt.svg",
    "auditthis.svg",
    "cleanlanguage-favicon.svg",
    "cleanlanguage-touch.png",
    "cleanlanguage.svg",
    "grclibrary.svg",
    "opfiles.svg",
    "secureconfig.svg",
)
LOGOS = (*KEPT_LOGOS, *PAGE_LOGOS)
LOGO_PREFIX = PREFIX + "logos/"
# The suffix of a file that the copy never holds, in any letter case and any folder (check 8).
ICO = ".ico"
# The card builder's font folder, which must hold no unpinned file (check 4).
CARD_FONTS = Path(".baseline/card-fonts")
# Folders the gate reads from or lists, each checked before anything is read through it: a linked folder would let the
# files reached through it pass as if they were in place. site-src/, which holds the site.json that it reads, is not
# among them. An absent one is reported later: the pin's folder and site/ as unreadable (exit 3), the font folder as
# each pinned file in it missing.
FOLDERS = (PIN.parent, CARD_FONTS, Path("site"))
# The top-level files of the version that the site copies (check 5); tools/copy-baseline.py copies no other top-level
# file of the version into the copy folder. It does not refuse a version for lacking 1 of these: this gate refuses the
# copy.
TOP_FILES = ("baseline.css", "palettes.css", "fonts.css", "copy.js", "search.js", "rail.js", "scheme.js", "LICENSE",
             "NOTICE.md")
# The top-level scripts of the version that no page of this site loads: neither pinned nor present at the top level of
# the copy (check 5), and never copied by tools/copy-baseline.py. Each name is matched at the top level only: a file of
# that name that SHA256SUMS lists under fonts/ or marks/ is copied and pinned like any other file there.
LEFT_OUT = ("matrix.js", "select.js")
# The folders of the version that the site copies whole, apart from any .ico file (check 5).
WHOLE_FOLDERS = ("fonts/", "marks/")
REQUIRED = ([PREFIX + name for name in (*TOP_FILES, "marks/NOTICE.md")]
            + [LOGO_PREFIX + name for name in LOGOS] + list(TOOLS))

# Each value these validate is matched whole with fullmatch(): "$" also matches before a final newline, so match()
# would accept a value that ends in one.
HEX64 = re.compile(r"[0-9a-f]{64}")
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
REL_PATH = re.compile(r"[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)*")
SUM_LINE = re.compile(r"([0-9a-f]{64})  ([A-Za-z0-9._/-]+)\n")
BASE = re.compile(r"/[a-z0-9-]+/")
# Each line of a text with its "\n", and a last line without one as it is, so that SUM_LINE refuses it. Only "\n" ends
# a line here: str.splitlines() also ends one at a carriage return and at other characters, such as U+2028, so a
# SHA256SUMS with CRLF line ends would pass although each of its lines holds more than the digest and the name.
LINE = re.compile(r"[^\n]*\n|[^\n]+")


def one_line(text: str) -> str:
    """text with each character that is not printable written as Python writes it in a string literal, such as \\n
    for a newline, so that a file name or other outside text in a message can neither end its line nor send the
    terminal a control sequence."""
    return "".join(c if c.isprintable() else c.encode("unicode_escape").decode("ascii") for c in text)


class Unreadable(Exception):
    """An input the gate must read could not be read, or is malformed."""


def read_bytes(path: Path) -> bytes:
    try:
        info = os.lstat(path)
    except OSError as error:
        raise Unreadable(f"{path} could not be read: {error}") from error
    if not stat.S_ISREG(info.st_mode):
        raise Unreadable(f"{path} is not a regular file")
    try:
        return path.read_bytes()
    except OSError as error:
        raise Unreadable(f"{path} could not be read: {error}") from error


def load_pin(root: Path) -> tuple[str, dict[str, str]]:
    """The pinned version and files; raises Unreadable on any malformed pin."""
    try:
        pin = tomllib.loads(read_bytes(root / PIN).decode("utf-8"))
    except (UnicodeError, tomllib.TOMLDecodeError) as error:
        raise Unreadable(f"{PIN} is not valid TOML: {error}") from error
    if set(pin) != {"version", "files"}:
        raise Unreadable(f"{PIN} must hold exactly version and [files], found {sorted(pin)}")
    version, files = pin["version"], pin["files"]
    if not isinstance(version, str) or not VERSION.fullmatch(version):
        raise Unreadable(f"{PIN} version {version!r} is not X.Y.Z")
    if not isinstance(files, dict) or not files:
        raise Unreadable(f"{PIN} pins no [files]")
    for path, digest in files.items():
        if path in TOOLS:
            pass
        elif not path.startswith(PREFIX) or not REL_PATH.fullmatch(path) or ".." in path.split("/"):
            raise Unreadable(f"{PIN} pins {path!r}, which is not a relative path under {PREFIX} or a pinned build tool")
        if not isinstance(digest, str) or not HEX64.fullmatch(digest):
            raise Unreadable(f"{PIN} pins {path} with a malformed sha256")
    return version, files


def output_root(root: Path) -> Path:
    try:
        base = json.loads(read_bytes(root / SITE_JSON).decode("utf-8")).get("base")
    except (UnicodeError, ValueError, AttributeError) as error:
        raise Unreadable(f"{SITE_JSON} is not a JSON object with a base: {error}") from error
    if base == "/":
        return root / "site"
    if not isinstance(base, str) or not BASE.fullmatch(base):
        raise Unreadable(f"{SITE_JSON} base {base!r} must be / or a single folder such as /draft/")
    return root / "site" / base.strip("/")


def folder_problems(root: Path) -> list[str]:
    """The first of FOLDERS that is a link or not a folder, so that nothing is read through it."""
    for folder in FOLDERS:
        try:
            mode = os.lstat(root / folder).st_mode
        except FileNotFoundError:
            continue
        except OSError as error:
            raise Unreadable(f"{folder.as_posix()} could not be read: {error}") from error
        if stat.S_ISLNK(mode):
            return [f"{folder.as_posix()} is a link, not a folder."]
        if not stat.S_ISDIR(mode):
            return [f"{folder.as_posix()} is not a folder."]
    return []


def list_tree(directory: Path) -> tuple[list[str], list[str]]:
    """The files and, apart, the links under directory, each relative to it. A link under directory is listed, never
    followed, so that the caller can refuse it: a linked folder would otherwise hide the files it leads to."""
    found: list[str] = []
    links: list[str] = []
    stack = [directory]
    while stack:
        current = stack.pop()
        try:
            entries = list(os.scandir(current))
        except OSError as error:
            raise Unreadable(f"{current} could not be listed: {error}") from error
        for entry in entries:
            try:
                mode = entry.stat(follow_symlinks=False).st_mode
            except OSError as error:
                raise Unreadable(f"{entry.path} could not be read: {error}") from error
            if stat.S_ISDIR(mode):
                stack.append(Path(entry.path))
            else:
                (links if stat.S_ISLNK(mode) else found).append(Path(entry.path).relative_to(directory).as_posix())
    return sorted(found), sorted(links)


def notice_entry(readme: str) -> str | None:
    """The NOTICE entry of the README's step 7, or None unless the step, every line after the step line up to
    STEP_END, holds exactly 1 QUOTED line, its first line other than blank ones, holding <version> once, with a
    blank line or the step's end directly after it, and no BLOCKQUOTE, and the README holds no carriage return, so
    an entry line that alone ends in CRLF is refused too."""
    if "\r" in readme:
        return None
    lines = readme.split("\n")
    steps = [number for number, line in enumerate(lines) if NOTICE_STEP[len("7. "):] in line]
    if len(steps) != 1 or lines[steps[0]] != NOTICE_STEP:
        return None
    rest = lines[steps[0] + 1:]
    rest = rest[:next((number for number, line in enumerate(rest) if STEP_END.match(line)), len(rest))]
    quoted = [number for number, line in enumerate(rest) if QUOTED.match(line)]
    if len(quoted) != 1 or any(BLOCKQUOTE.search(line) for line in rest):
        return None
    entry = quoted[0]
    if (any(line.strip() for line in rest[:entry]) or any(line.strip() for line in rest[entry + 1:entry + 2])
            or not rest[entry].startswith(ENTRY_PREFIX) or rest[entry].count("<version>") != 1):
        return None
    return rest[entry][len(ENTRY_PREFIX):]


def document_problems(root: Path, version: str, published: dict[str, str]) -> list[str]:
    """Checks 6 and 7: the copied documents match SHA256SUMS, the README names the pin's version, and NOTICE.md's
    Site template section is the README's step 7 entry for that version."""
    problems: list[str] = []
    texts: dict[str, str] = {}
    for name in DOCUMENTS:
        path = PIN.parent / name
        data = read_bytes(root / path)
        if name not in published:
            problems.append(f"{path} cannot be checked: the version's SHA256SUMS does not list {name}.")
            continue
        if hashlib.sha256(data).hexdigest() != published[name]:
            problems.append(f"{path} does not hash to the {name} digest the version's SHA256SUMS lists.")
            continue
        try:
            texts[name] = data.decode("utf-8")
        except UnicodeError as error:
            raise Unreadable(f"{path} is not UTF-8: {error}") from error
    readme = texts.get("README.md")
    if readme is None:
        return problems
    heading = README_HEADING.match(readme)
    if heading is None:
        raise Unreadable(f"{PIN.parent / 'README.md'} does not start with a '# Baseline X.Y.Z: ' heading")
    if heading.group(1) != version:
        problems.append(f"{PIN} names version {version}, but the README that SHA256SUMS lists is baseline "
                        f"{heading.group(1)}: the pin and SHA256SUMS belong to different versions.")
    entry = notice_entry(readme)
    if entry is None:
        raise Unreadable(f"{PIN.parent / 'README.md'} holds a carriage return or has no step 7 "
                         f"{NOTICE_STEP[len('7. '):]!r} that opens with its 1 quoted line, the entry, starting "
                         f"{ENTRY_PREFIX!r} and holding <version> once, followed by a blank line or the step's end, "
                         "and holds no '<blockquote'")
    try:
        lines = read_bytes(root / NOTICE).decode("utf-8").split("\n")
    except UnicodeError as error:
        raise Unreadable(f"{NOTICE} is not UTF-8: {error}") from error
    if lines.count(NOTICE_SECTION) != 1:
        problems.append(f"{NOTICE} has no single {NOTICE_SECTION!r} section for the entry the baseline README's step 7 "
                        "prescribes.")
        return problems
    start = lines.index(NOTICE_SECTION)
    if any(line.rstrip().casefold() == NOTICE_SECTION.casefold() for line in lines[:start] + lines[start + 1:]):
        problems.append(f"{NOTICE} has a line other than its {NOTICE_SECTION!r} heading that reads as that heading "
                        "once trailing whitespace is stripped and case folded; the gate compares lines, not the "
                        "rendering.")
        return problems
    if any(COMMENT in line or FENCE.match(line) for line in lines):
        problems.append(f"{NOTICE} holds an HTML comment opener or a code fence line, which can hide lines from the "
                        "rendering; the gate compares lines, not the rendering.")
        return problems
    section = []
    for line in lines[start + 1:]:
        if SECTION_END.match(line):
            break
        if line.strip():
            section.append(line)
    if section != [entry.replace("<version>", version)]:
        problems.append(f"{NOTICE}'s {NOTICE_SECTION!r} section is not exactly the entry the baseline README's step 7 "
                        f"prescribes for baseline {version}.")
    return problems


def expected_keys(published: dict[str, str]) -> set[str]:
    """The keys that the pin holds for a version whose SHA256SUMS lists the names in published (check 5): REQUIRED
    and every listed file under fonts/ or marks/ whose name does not end in .ico in any letter case."""
    whole = {PREFIX + name for name in published
             if name.startswith(WHOLE_FOLDERS) and not name.casefold().endswith(ICO)}
    return set(REQUIRED) | whole


def check(root: Path) -> list[str]:
    problems = folder_problems(root)
    if problems:
        return problems
    version, files = load_pin(root)
    out = output_root(root)
    published: dict[str, str] = {}
    try:
        sums_text = read_bytes(root / SUMS).decode("utf-8")
    except UnicodeError as error:
        raise Unreadable(f"{SUMS} is not UTF-8: {error}") from error
    for number, line in enumerate(LINE.findall(sums_text), start=1):
        match = SUM_LINE.fullmatch(line)
        if match is None:
            raise Unreadable(f"{SUMS} line {number} is malformed")
        published[match.group(2)] = match.group(1)

    shown = out.relative_to(root).as_posix()
    for path, digest in sorted(files.items()):
        if path in TOOLS:
            package_name, target, label = TOOLS[path], root / path, path
        else:
            package_name, target, label = path[len(PREFIX):], out / path, f"{shown}/{path}"
        if published.get(package_name) != digest:
            problems.append(f"{path} is pinned with a digest the version's SHA256SUMS does not list.")
        try:
            info = os.lstat(target)
        except FileNotFoundError:
            problems.append(f"{label} is pinned but missing.")
            continue
        except OSError as error:
            raise Unreadable(f"{target} could not be read: {error}") from error
        if not stat.S_ISREG(info.st_mode):
            problems.append(f"{label} is not a regular file (a link or a folder).")
            continue
        if hashlib.sha256(read_bytes(target)).hexdigest() != digest:
            problems.append(f"{label} differs from its pinned digest; never edit a copied file.")

    expected = expected_keys(published)
    for path in sorted(expected - set(files), key=lambda key: (key not in REQUIRED, key)):
        problems.append(f"{path} is part of the baseline's runtime and licence set but is not pinned.")
    for path in sorted(set(files) - expected):
        problems.append(f"{path} is pinned, but it is not part of the set this site copies from the version "
                        "(check 5); the pin holds exactly that set.")
    for name in LEFT_OUT:
        if os.path.lexists(out / PREFIX / name):
            problems.append(f"{shown}/{PREFIX}{name} is copied, but no page of this site loads {name} (LEFT_OUT); "
                            "the copy never holds it.")
    for path in sorted(files):
        if path.startswith(LOGO_PREFIX) and path[len(LOGO_PREFIX):] not in LOGOS:
            problems.append(f"{path} is pinned, but it is not 1 of the logos of the copy (LOGOS), which the "
                            "site's pages load or its redirects send to; copy only those from logos/.")

    copied = out / PREFIX
    if not copied.is_dir():
        raise Unreadable(f"{shown}/{PREFIX} is missing")
    # A link at or under the copy folder is reported below with every link under site/, which holds the folder.
    copied_files = list_tree(copied)[0]
    for name in copied_files:
        if PREFIX + name not in files:
            problems.append(f"{shown}/{PREFIX}{name} is not in the pin.")
    # An .ico file under the copy folder, pinned or copied, in any folder and any letter case: the site builds its own
    # favicon.ico and serves it at its root, outside the copy (check 8). Each name is reported once.
    icons = {path[len(PREFIX):] for path in files if path.startswith(PREFIX)} | set(copied_files)
    for name in sorted(icons):
        if name.casefold().endswith(ICO):
            problems.append(f"{PREFIX}{name} is an .ico file under the copy folder, pinned or copied; the copy holds "
                            "no .ico, since the site builds its own favicon.ico.")

    # folder_problems() has refused a font folder that is a link or a file; a missing one is already reported above,
    # as each pinned file in it missing.
    fonts = CARD_FONTS.as_posix()
    if (root / CARD_FONTS).is_dir():
        font_files, font_links = list_tree(root / CARD_FONTS)
        for name in font_files:
            if f"{fonts}/{name}" not in files:
                problems.append(f"{fonts}/{name} is not in the pin.")
        for name in font_links:
            problems.append(f"{fonts}/{name} is a link; the font folder holds no link.")

    served = root / "site"
    tool_names = {Path(key).name for key in TOOLS}
    served_files, served_links = list_tree(served)
    for name in sorted(served_files + served_links):
        if Path(name).name in tool_names:
            problems.append(f"site/{name} is a pinned build tool under the served tree; it is never served.")
    for name in served_links:
        problems.append(f"site/{name} is a link; nothing under the served tree may be a link, since the files it "
                        "leads to are not checked.")
    return problems + document_problems(root, version, published)


def main(argv: list[str]) -> int:
    try:
        root = Path(argv[1]).resolve() if len(argv) > 1 else REPO_ROOT
        problems = check(root)
        if problems:
            print("Baseline pin problems found:")
            for problem in problems:
                print(f"  - {one_line(problem)}")
            return 1
        version, files = load_pin(root)
        print(f"All {len(files)} copied files of baseline {version} match the pin and the version's SHA256SUMS, and no file is unpinned; "
              f"its README names {version} and NOTICE.md carries its Site template entry.")
        return 0
    except Unreadable as error:
        print(f"check-baseline-pin: {one_line(str(error))}", file=sys.stderr)
        return 3
    except Exception as error:
        # Any other error, such as a RecursionError from a deeply nested pin or site-src/site.json, which the parsers
        # do not report as malformed, also ends the run with exit 3 and 1 line rather than a traceback, so that the
        # exit codes and the 1-line rule hold whatever raised it. An interrupt or a SystemExit is not an Exception and
        # passes through.
        print(f"check-baseline-pin: stopped by an unexpected {one_line(f'{type(error).__name__}: {error}')}",
              file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main(sys.argv))
