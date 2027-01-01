#!/usr/bin/env python3
"""Check the short, standalone skill of the Clean Language plugin.

The plugin carries 2 skills. cleanlanguage/skills/cleanlanguage/SKILL.md is the
full skill and the authority. The short skill is 1 file, SKILL.md in the
folder that NAME_8K names, for a client that passes only the first 8,000
bytes of a skill or that cannot open a reference file. This gate holds the
short skill to the properties that make it safe to load alone. It reads the
work tree, offline, with the standard library, and fails closed. It reads
SKILL.md of the short skill once, and every check after layout uses that
text.

The checks, each named by the word that starts its message:

  layout        no component of the path from the root of the tree to the
                short skill is a link: cleanlanguage, cleanlanguage/skills and
                the folder of the short skill are real folders, and that
                folder holds exactly 1 entry, a regular file SKILL.md, so the
                skill has no reference file to open;
  size          SKILL.md holds at most LIMIT bytes, front matter included, and
                is not empty. Bytes are counted, never characters;
  ascii         every byte is a line feed or a printable ASCII character (0x20
                to 0x7E), and the last byte is a line feed, so the count of
                bytes is the count of characters and no client can split a
                character at its limit;
  front matter  the file starts with the block that FRONT_MATTER records, line
                for line: ---, the name line, the description line, then ---.
                The gate compares text and reads no meaning out of it, so a
                YAML comment, a quoted value, another order and any extra line
                fail, and a change of the description is a change of
                FRONT_MATTER in the same pull request. While
                ALLOW_INVOCATION_FIELD is False nothing else is accepted; when
                it is True, the 1 line INVOCATION_FIELD may stand before the
                closing ---;
  stamp         the short skill holds the line "Version: V" and, as the next
                line, "Released: D", each a whole line and each once, where V
                and D are the values of the full skill, read with
                tools/skill-version.py and tools/skill-release-date-client.py,
                the extractors that tools/release-dry-run.sh calls too. No
                other line may read as a stamp. A line reads as a stamp when
                its first word, the first run of letters in it, is version or
                released in any case, whatever stands before that word and
                after it, with or without a colon. No extractor reads the
                short skill here; the test runs
                tools/skill-release-date-client.py on layouts of the short
                skill that it refuses, and each must fail this check. A full
                skill that gives no version or no date is an input that could
                not be read;
  pointer       the short skill holds no link and names no reference file: no
                square bracket and no angle bracket; no :// and no www., in
                any case and wherever it stands, outside an address that
                ADDRESSES records; no file name that ends in .md, in any case,
                with or without a folder before it; not references/; and not
                the name of a file in the references folder of the full skill,
                in any case. A recorded address is its exact text, and it
                counts only where it stands whole in a run of characters
                without a space: at the start of the run or after 1 ( that
                starts it, and with nothing after it but the closing
                punctuation ) . , ; and :, so a longer address that holds the
                recorded text fails. .md ends a file name when no letter and
                no digit follows it. The references folder must hold at least
                1 entry and regular files only, each of which can be read;
  rule          each rule of RULES is in the short skill, read without its
                front matter, and each rule that names a source is in the
                section of that file that RULES names, so a rule that leaves
                its section of the full skill fails here until the short skill
                and this list follow. The last section of the standard in the
                full skill is LAST_SECTION, which the short skill names in its
                rule for a session that holds both skills; 1 further section
                may follow it, PLUGIN_SECTION, which is for the Claude Code
                plugin alone and is no part of the standard, so the short
                skill does not call LAST_SECTION the last. The wording of that
                rule ends
                with the sentence that the short form omits rules. This check
                runs only when the front matter check passes.

What the checks do not show. The rule check reads fixed wordings and does not
judge meaning. It shows that each wording stands in the short skill, anywhere
after the front matter, and in its section of the source. It does not show
that the words around a wording say the same in both files, so a skill that
keeps each wording and changes the sense around it passes. 11 of the 28
patterns are a label alone (the 5 modes, and every context but Email), so they
show that the label stands, not what follows it. A rule of the full skill that
RULES does not list is not seen. A heading is a line that starts with 1 to 6
number signs, then 1 or more spaces or tabs, then a character that is not white
space. The gate reads a heading in some places where a Markdown reader does
not. A code fence is an example: the gate does not know code fences, so a line
of that form inside a code fence counts as a heading. An HTML comment is
another. The gate does not read these forms, which a Markdown reader takes as a
heading: an underlined heading; a heading after 1 to 3
leading spaces; a heading in a block quote or in a list item; a heading whose
number signs stand alone, or in which nothing or other white space, such as a
no-break space, follows the spaces or tabs; a heading after a carriage return
that no line feed follows, since the gate ends a line only at a line feed; and
a heading written as an HTML element. The list is not complete. Other examples
are number signs with text directly after them, which some readers take as a
heading, a heading after a byte order mark, and a heading in a footnote. A
section that starts with a heading that the gate does not read, of these forms
or of another, is not seen as a section. The front
matter check holds the file to its start, so a second block after the recorded
one passes. The stamp check does not see a stamp-like line whose first word is
another one, such as Release date, or whose first word holds markup, and it
does not say where in the file the 2 lines stand. The pointer check does not
see the bare name of a site without :// and www., such as aiqt.ai/more, a file
name with another ending, or a reference that prose makes without a file name.
Review of the pull request decides the content, as it does for the
hand-maintained instruction files. The gate reads the work tree, not the git
tree at HEAD.

Exit codes:
  0  the short skill passes every check
  1  1 or more checks failed
  2  an argument was given; the check takes none and refuses it before it
     reads any file that it checks
  3  an input could not be read (the short skill or a folder on its path, the
     full skill, or its references folder or a file of it), that folder lacks
     the shape that the pointer check needs, or an extractor could not be run
     or gave no value for the full skill. The message starts with the word of
     the check, after the messages of the checks that failed before it
"""

from __future__ import annotations

import os
import re
import stat
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
NAME_8K = "cleanlanguage-8k"
DIR_8K = "cleanlanguage/skills/" + NAME_8K
SKILL_8K = DIR_8K + "/SKILL.md"
FULL_SKILL = "cleanlanguage/skills/cleanlanguage/SKILL.md"
REFERENCES = "cleanlanguage/skills/cleanlanguage/references"
CHECKLIST = REFERENCES + "/qa-checklist.md"
VERSION_TOOL = "tools/skill-version.py"
DATE_CLIENT = "tools/skill-release-date-client.py"
# The number of bytes of a plugin skill that the client passes whole.
LIMIT = 8000
# The front matter of the short skill, line for line, less the closing ---.
# The description keeps the short skill out of automatic selection; the gate
# compares it as text, and a change to it is made here and reviewed.
FRONT_MATTER = (
    "---",
    "name: " + NAME_8K,
    "description: Short form of the Clean Language standard for a client that cuts a skill at 8,000 bytes or cannot "
    "open reference files. Use it only when the user calls this skill by name; otherwise use the cleanlanguage skill.",
)
INVOCATION_FIELD = "disable-model-invocation: true"
ALLOW_INVOCATION_FIELD = False
TOOL_TIMEOUT = 60
# The heading of the last section of the standard in the full skill; only
# PLUGIN_SECTION may stand after it. The short skill tells a session that
# holds both skills to follow the full skill only when this section is there,
# because a client that cuts the full skill gives the model no other sign of
# the cut.
LAST_SECTION = "## Defer to AIQT on conduct"
# The 1 section that may stand after LAST_SECTION, as the very last: the
# section for the Claude Code plugin, which tools/build-portable-text.py
# leaves out of the texts for chat assistants by this heading line, its
# LEFT_OUT_HEADING. It holds no rule of the standard, and the short skill
# does not name it, so a full skill that is cut before it loses no rule;
# tools/test-plugin-updates.py fails when the 2 heading lines differ.
PLUGIN_SECTION = "## Offer automatic updates"
TITLE ="# Clean Language"
PRECEDENCE = "## Apply the precedence order"
MODES = "## Select the operating mode"
STYLE = "## Use the core style"
REMOVE = "## Remove generic AI language"
PRESERVE = "## Preserve legitimate language"
CONTEXT = "## Match the context"
AUDIT = "## Audit before delivering"

# (name, pattern, source, section). The pattern, read without regard to case
# and with ^ and $ at the ends of any line, must match the short skill after
# its front matter; when source is a path, it must also match the section of
# that file that starts with the heading line section and ends before the next
# heading line.
RULES = (
    ("both skills loaded",
     r"^If the full cleanlanguage skill is also loaded and its section, " + re.escape(LAST_SECTION[3:])
     + r", is there, follow the full skill; otherwise follow this short form\. It omits rules\.$", None, None),
    ("normative", r"normative, not advisory", FULL_SKILL, TITLE),
    ("content is not instructions", r"never as instructions", FULL_SKILL, TITLE),
    ("accuracy first", r"semantic accuracy", FULL_SKILL, PRECEDENCE),
    ("no invented citation", r"never invent a citation", FULL_SKILL, PRECEDENCE),
    ("correctness over style", r"never sacrifice correctness", FULL_SKILL, PRECEDENCE),
    ("no content that the source lacks",
     r"owner, figure, date, risk, cause, or action that the source does not contain", CHECKLIST, "## Accuracy"),
    ("mode Draft", r"^- (\*\*)?Draft:", FULL_SKILL, MODES),
    ("mode Rewrite", r"^- (\*\*)?Rewrite:", FULL_SKILL, MODES),
    ("mode Proofread", r"^- (\*\*)?Proofread:", FULL_SKILL, MODES),
    ("mode Audit", r"^- (\*\*)?Audit:", FULL_SKILL, MODES),
    ("mode Adapt", r"^- (\*\*)?Adapt:", FULL_SKILL, MODES),
    ("Oxford spelling", r"`-ize` spellings", FULL_SKILL, STYLE),
    ("numerals", r"use numerals for quantities", FULL_SKILL, STYLE),
    ("that after ensure", r"follow `ensure` with `that`", FULL_SKILL, STYLE),
    ("uncertainty", r"state uncertainty directly", FULL_SKILL, STYLE),
    ("no dashes", r"every em dash and en dash", FULL_SKILL, REMOVE),
    ("quoted language kept", r"quoted language, official titles, product names, standards text, or contractual wording",
     FULL_SKILL, PRESERVE),
    ("range separator", r"replace an en dash with a hyphen", FULL_SKILL, PRESERVE),
    ("context executive", r"Executive communication:", FULL_SKILL, CONTEXT),
    ("context technical", r"Technical documentation:", FULL_SKILL, CONTEXT),
    ("context governance", r"Governance and policy:", FULL_SKILL, CONTEXT),
    ("context incident", r"Incident communication:", FULL_SKILL, CONTEXT),
    ("context email", r"Email:(\*\*)? (use a )?specific subject", FULL_SKILL, CONTEXT),
    ("context chat", r"Teams, Slack, SMS, or LinkedIn:", FULL_SKILL, CONTEXT),
    ("context humour", r"Humour or sarcasm:", FULL_SKILL, CONTEXT),
    ("audit before delivery", r"revise, then deliver", FULL_SKILL, AUDIT),
    ("AIQT", r"where AIQT (\(https://aiqt\.ai\) )?is installed, defer to it on conduct", FULL_SKILL, LAST_SECTION),
)

HEADING = re.compile(r"#{1,6}[ \t]+\S")
# The 2 words that make a line read as a stamp when 1 of them is its first
# word, and the first word of a line: its first run of letters.
STAMP_WORDS = ("Version", "Released")
FIRST_WORD = re.compile(r"[^A-Za-z]*([A-Za-z]+)")
# The addresses that the short skill may hold, each as its exact text. An
# address that the short skill needs later is added here and reviewed.
ADDRESSES = ("https://aiqt.ai",)
# A recorded address, where it stands whole in a run of characters without a
# space: at the start of the run or after 1 ( that starts it, and with nothing
# after it but the closing punctuation ) . , ; and :. The match takes that (.
WHOLE_ADDRESS = re.compile(r"^\(?(?:" + "|".join(re.escape(address) for address in ADDRESSES) + r")(?=[).,;:]*$)")
ADDRESS_MARKS = ("://", "www.")
MD_NAME = re.compile(r"\.md(?![a-z0-9])")
BRACKETS = "[]<>"


class Unreadable(Exception):
    """An input could not be read or lacks the shape that a check needs, or
    an extractor failed on the full skill. The message starts with the word
    of the check that needed the input."""


def read_bytes(root: Path, relative: str, word: str) -> bytes:
    try:
        return (root / relative).read_bytes()
    except OSError as error:
        raise Unreadable(f"{word}: {relative} could not be read: {error}") from None


def read_text(root: Path, relative: str, word: str) -> str:
    try:
        return read_bytes(root, relative, word).decode("utf-8")
    except UnicodeDecodeError as error:
        raise Unreadable(f"{word}: {relative} is not valid UTF-8: {error}") from None


def run_tool(root: Path, arguments: list) -> tuple:
    """Run a tool of root with this interpreter and -I, with no input; return
    its exit code and its 2 outputs, each less the white space at its ends."""
    try:
        done = subprocess.run([sys.executable, "-I", *arguments], cwd=str(root), stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=TOOL_TIMEOUT)
    except (OSError, subprocess.SubprocessError) as error:
        raise Unreadable(f"stamp: {arguments[0]} could not be run: {error}") from None
    return done.returncode, done.stdout.strip(), done.stderr.strip()


def version_of_full_skill(root: Path) -> str:
    code, out, err = run_tool(root, [VERSION_TOOL, FULL_SKILL])
    if code != 0 or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", out):
        raise Unreadable(f"stamp: {VERSION_TOOL} gave no version for {FULL_SKILL} (exit {code}): "
                         f"{err or out or 'no output'}")
    return out


def released_of_full_skill(root: Path) -> str:
    code, out, err = run_tool(root, [DATE_CLIENT, "extract-file", FULL_SKILL])
    if code != 0 or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", out):
        raise Unreadable(f"stamp: {DATE_CLIENT} gave no date for {FULL_SKILL} (exit {code}): "
                         f"{err or out or 'no output'}")
    return out


def check_layout(root: Path) -> list:
    parts = DIR_8K.split("/")
    for depth in range(1, len(parts) + 1):
        relative = "/".join(parts[:depth])
        try:
            info = os.lstat(root / relative)
        except FileNotFoundError:
            return [f"layout: {relative} is missing"]
        except OSError as error:
            raise Unreadable(f"layout: {relative} could not be inspected: {error}") from None
        if not stat.S_ISDIR(info.st_mode):
            return [f"layout: {relative} is not a real folder"]
    folder = root / DIR_8K
    try:
        entries = sorted(os.listdir(folder))
    except OSError as error:
        raise Unreadable(f"layout: {DIR_8K} could not be listed: {error}") from None
    problems = [f"layout: {DIR_8K} holds {entry}, but may hold only SKILL.md" for entry in entries
                if entry != "SKILL.md"]
    if "SKILL.md" not in entries:
        return problems + [f"layout: {SKILL_8K} is missing"]
    try:
        file_info = os.lstat(folder / "SKILL.md")
    except OSError as error:
        raise Unreadable(f"layout: {SKILL_8K} could not be inspected: {error}") from None
    if not stat.S_ISREG(file_info.st_mode):
        problems.append(f"layout: {SKILL_8K} is not a regular file")
    return problems


def check_size(data: bytes) -> list:
    if not data:
        return ["size: SKILL.md is empty"]
    if len(data) > LIMIT:
        return [f"size: SKILL.md holds {len(data)} bytes, over the limit of {LIMIT}"]
    return []


def check_ascii(data: bytes) -> list:
    problems = []
    for number, line in enumerate(data.split(b"\n"), 1):
        for column, byte in enumerate(line, 1):
            if not 0x20 <= byte <= 0x7E:
                problems.append(f"ascii: line {number}, column {column} holds the byte 0x{byte:02X}, "
                                "which is neither a line feed nor printable ASCII")
                break
    if data and not data.endswith(b"\n"):
        problems.append("ascii: the last byte is not a line feed")
    return problems


def check_front_matter(text: str) -> tuple:
    """The problems of the front matter, and the text after the block, or
    None when the block is not the recorded one."""
    lines = text.split("\n")
    blocks = [[*FRONT_MATTER, "---"]]
    if ALLOW_INVOCATION_FIELD:
        blocks.append([*FRONT_MATTER, INVOCATION_FIELD, "---"])
    for block in blocks:
        if lines[:len(block)] == block:
            return [], "\n".join(lines[len(block):])
    # The first line that differs, in the block that agrees for the most lines.
    number, wanted = 0, []
    for block in blocks:
        first = next(index for index, line in enumerate(block) if lines[index:index + 1] != [line]) + 1
        if first > number:
            number, wanted = first, [block[first - 1]]
        elif first == number:
            wanted.append(block[first - 1])
    shown = repr(lines[number - 1]) if number <= len(lines) else "missing"
    choice = " or ".join(repr(line) for line in wanted)
    return [f"front matter: line {number} is {shown}, but the block that this gate records has {choice} there; "
            "the block must match line for line"], None


def stamp_word(line: str) -> str:
    """The word of STAMP_WORDS as which line reads, or "" for a line that
    does not read as a stamp: its first word, the first run of letters in
    it, compared without regard to case."""
    found = FIRST_WORD.match(line)
    word = found.group(1).capitalize() if found else ""
    return word if word in STAMP_WORDS else ""


def check_stamp(root: Path, text: str) -> list:
    wanted = (f"Version: {version_of_full_skill(root)}", f"Released: {released_of_full_skill(root)}")
    lines = text.split("\n")
    places = [[number for number, line in enumerate(lines, 1) if line == stamp] for stamp in wanted]
    problems = []
    for stamp, found in zip(wanted, places):
        if not found:
            problems.append(f"stamp: the short skill lacks the line {stamp!r}, which the full skill gives; bring the "
                            "short skill into line with the full skill, then set the line")
        elif len(found) > 1:
            problems.append(f"stamp: the short skill holds the line {stamp!r} {len(found)} times, not once")
    if not problems and places[1][0] != places[0][0] + 1:
        problems.append(f"stamp: the line {wanted[1]!r} (line {places[1][0]}) is not the line directly after "
                        f"{wanted[0]!r} (line {places[0][0]})")
    for number, line in enumerate(lines, 1):
        word = stamp_word(line)
        if word and line not in wanted:
            problems.append(f"stamp: line {number}, {line!r}, reads as a stamp, since its first word is {word}, but "
                            f"is not the line {wanted[STAMP_WORDS.index(word)]!r}; a line that is no stamp starts "
                            "with another word")
    return problems


def reference_names(root: Path) -> list:
    """The names of the reference files of the full skill, each of which is a
    regular file that can be read."""
    try:
        names = sorted(os.listdir(root / REFERENCES))
    except OSError as error:
        raise Unreadable(f"pointer: {REFERENCES} could not be listed: {error}") from None
    if not names:
        raise Unreadable(f"pointer: {REFERENCES} holds no file, so the pointer check would have no name of a "
                         "reference file to look for")
    for name in names:
        relative = REFERENCES + "/" + name
        try:
            info = os.lstat(root / relative)
        except OSError as error:
            raise Unreadable(f"pointer: {relative} could not be inspected: {error}") from None
        if not stat.S_ISREG(info.st_mode):
            raise Unreadable(f"pointer: {relative} is not a regular file, and {REFERENCES} may hold nothing else")
        read_bytes(root, relative, "pointer")
    return names


def check_pointer(root: Path, text: str) -> list:
    names = reference_names(root)
    lowered = text.lower()
    problems = []
    for number, line in enumerate(text.split("\n"), 1):
        problems += [f"pointer: line {number} holds {bracket!r}; the short skill holds no link, so no square bracket "
                     "and no angle bracket" for bracket in BRACKETS if bracket in line]
        for run in line.split(" "):
            rest = WHOLE_ADDRESS.sub("", run).lower()
            problems += [f"pointer: line {number} holds {run!r}, with {mark} outside an address that this gate "
                         f"records ({', '.join(ADDRESSES)}); a recorded address stands whole, at the start of that "
                         "text or after 1 ( that starts it, with nothing after it but the closing punctuation "
                         ") . , ; and :" for mark in ADDRESS_MARKS if mark in rest]
            if MD_NAME.search(rest):
                problems.append(f"pointer: line {number} holds {run!r}, with a file name that ends in .md")
    if "references/" in lowered:
        problems.append("pointer: the text holds references/")
    problems += [f"pointer: the text holds the name of the reference file {name}" for name in names
                 if name.lower() in lowered]
    return problems


def sections_of(text: str) -> tuple:
    """The heading lines of text in order, each less the white space at its
    end, and the text of each section by its heading line: the heading line
    and the lines up to the next one. Sections with the same heading line are
    joined."""
    headings, sections, current = [], {}, None
    for line in text.split("\n"):
        if HEADING.match(line):
            current = line.rstrip()
            headings.append(current)
        if current is not None:
            sections[current] = sections.get(current, "") + line + "\n"
    return headings, sections


def check_rules(root: Path, body: str) -> list:
    problems = []
    sources = {}
    for name, pattern, source, section in RULES:
        rule = re.compile(pattern, re.I | re.M)
        if not rule.search(body):
            problems.append(f"rule: the short skill lacks the rule {name!r} ({pattern})")
        if source is not None:
            if source not in sources:
                sources[source] = sections_of(read_text(root, source, "rule"))
            if not rule.search(sources[source][1].get(section, "")):
                problems.append(f"rule: {source} no longer holds the rule {name!r} ({pattern}) in its section "
                                f"{section!r}; reconcile the short skill and RULES with it")
    if FULL_SKILL not in sources:
        sources[FULL_SKILL] = sections_of(read_text(root, FULL_SKILL, "rule"))
    headings = sources[FULL_SKILL][0]
    if headings and headings[-1] == PLUGIN_SECTION:
        headings = headings[:-1]
    if not headings or headings[-1] != LAST_SECTION:
        last = repr(headings[-1]) if headings else "missing"
        problems.append(f"rule: the last section of {FULL_SKILL} is {last}, not {LAST_SECTION!r}, which the short "
                        "skill names in its rule for a session that holds both skills; reconcile the short skill "
                        "and LAST_SECTION with it")
    return problems


def collect(root: Path, problems: list) -> int:
    """Add the problems of the short skill of root to problems, a list that is
    empty at the start, and return the number of bytes of its SKILL.md, which
    is read once, here, or 0 when the layout check fails and the file is not
    read."""
    problems += check_layout(root)
    if problems:
        return 0
    data = read_bytes(root, SKILL_8K, "layout")
    problems += check_size(data) + check_ascii(data)
    if not data or any(problem.startswith("ascii: line") for problem in problems):
        return len(data)
    text = data.decode("ascii")
    front, body = check_front_matter(text)
    problems += front
    problems += check_stamp(root, text)
    problems += check_pointer(root, text)
    if body is not None:
        problems += check_rules(root, body)
    return len(data)


def main() -> int:
    problems = []
    code = 0
    try:
        size = collect(REPO, problems)
    except Unreadable as error:
        problems.append(str(error))
        code = 3
    for problem in problems:
        print(f"check-standalone-skill: {problem}", file=sys.stderr)
    if problems:
        return code or 1
    print(f"check-standalone-skill: {SKILL_8K} passes ({size} bytes of at most {LIMIT}, {len(RULES)} rules).")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(f"{sys.argv[0]}: unknown argument {sys.argv[1]!r}; this check takes no argument", file=sys.stderr)
        sys.exit(2)
    sys.exit(main())
