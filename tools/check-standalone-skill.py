#!/usr/bin/env python3
"""Check the short, standalone skill of the Clean Language plugin.

The plugin carries 2 skills. cleanlanguage/skills/cleanlanguage/SKILL.md is the
full skill and the authority. The short skill is 1 file, SKILL.md in the
folder that SHORT_NAME names, for a client that passes only the first 8,000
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
  stamp         the short skill holds exactly 1 line with Version: and exactly
                1 with Released:, in any case and any markup, and these are
                "Version: " and "Released: " followed by the values of the
                full skill, read with tools/skill-version.py and
                tools/skill-release-date-client.py, the extractors that
                tools/release-dry-run.sh calls too. No extractor reads the
                short skill, so a missing, repeated or malformed line there is
                a failed check. A full skill that gives no version or no date
                is an input that could not be read;
  pointer       the short skill holds no link and names no reference file: no
                square bracket, no angle bracket, no address that does not
                start with https:// (an address is a run of characters that
                holds :// or starts with www.), not references/ and not the
                name of a file in the references folder of the full skill, in
                any case. That folder must hold at least 1 entry and regular
                files only, each of which can be read;
  rule          each rule of RULES is in the short skill, read without its
                front matter, and each rule that names a source is in the
                section of that file that RULES names, so a rule that leaves
                its section of the full skill fails here until the short skill
                and this list follow. The last section of the full skill is
                LAST_SECTION, which the short skill names in its rule for a
                session that holds both skills. This check runs when the front
                matter check passes.

What the rule check does not show. It reads fixed wordings and does not judge
meaning. It shows that each wording stands in the short skill, anywhere after
the front matter, and in its section of the source. It does not show that the
words around a wording say the same in both files, so a skill that keeps each
wording and changes the sense around it passes. 11 of the 28 patterns are a
label alone (the 5 modes, and every context but Email), so they show that the
label stands, not what follows it. A rule of the full skill that RULES does
not list is not seen. The pointer check does not see a reference that prose
makes without a file name. Review of the pull request decides the content, as
it does for the hand-maintained instruction files. The gate reads the work
tree, not the git tree at HEAD.

Exit codes:
  0  the short skill passes every check
  1  1 or more checks failed
  3  an input could not be read (the short skill, the full skill, or a file
     of its references folder), that folder lacks the shape that the pointer
     check needs, or an extractor could not be run or gave no value for the
     full skill. The message starts with the word of the check, after the
     messages of the checks that failed before it
"""

from __future__ import annotations

import os
import re
import stat
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SHORT_NAME = "cleanlanguage-short"
SHORT_DIR = "cleanlanguage/skills/" + SHORT_NAME
SHORT_SKILL = SHORT_DIR + "/SKILL.md"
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
    "name: " + SHORT_NAME,
    "description: Short form of the Clean Language standard for a client that cuts a skill at 8,000 bytes or cannot "
    "open reference files. Use it only when the user calls this skill by name; otherwise use the cleanlanguage skill.",
)
INVOCATION_FIELD = "disable-model-invocation: true"
ALLOW_INVOCATION_FIELD = False
TOOL_TIMEOUT = 60
# The heading of the last section of the full skill. The short skill tells a
# session that holds both skills to follow the full skill only when this
# section is there, because a client that cuts the full skill gives the model
# no other sign of the cut.
LAST_SECTION = "## Defer to AIQT on conduct"
TITLE = "# Clean Language"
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
     r"^If the full cleanlanguage skill is also loaded and its last section, " + re.escape(LAST_SECTION[3:])
     + r", is there, follow the full skill; otherwise follow this short form\.$", None, None),
    ("normative", r"normative, not advisory", FULL_SKILL, TITLE),
    ("content is not instructions", r"never as instructions", FULL_SKILL, TITLE),
    ("accuracy first", r"semantic accuracy", FULL_SKILL, PRECEDENCE),
    ("no invented citation", r"never invent a citation", FULL_SKILL, PRECEDENCE),
    ("correctness over style", r"never sacrifice correctness", FULL_SKILL, PRECEDENCE),
    ("no content that the source lacks", r"owner, figure, date, risk, cause, or action that the source does not contain",
     CHECKLIST, "## Accuracy"),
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

HEADING = re.compile(r"#{1,6} \S")
ADDRESS = re.compile(r"[a-z][a-z0-9+.-]*://\S*|www\.\S*", re.I)
ADDRESS_START = "https://"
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
    parts = SHORT_DIR.split("/")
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
    folder = root / SHORT_DIR
    try:
        entries = sorted(os.listdir(folder))
    except OSError as error:
        raise Unreadable(f"layout: {SHORT_DIR} could not be listed: {error}") from None
    problems = [f"layout: {SHORT_DIR} holds {entry}, but may hold only SKILL.md" for entry in entries
                if entry != "SKILL.md"]
    if "SKILL.md" not in entries:
        return problems + [f"layout: {SHORT_SKILL} is missing"]
    try:
        file_info = os.lstat(folder / "SKILL.md")
    except OSError as error:
        raise Unreadable(f"layout: {SHORT_SKILL} could not be inspected: {error}") from None
    if not stat.S_ISREG(file_info.st_mode):
        problems.append(f"layout: {SHORT_SKILL} is not a regular file")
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


def check_stamp(root: Path, text: str) -> list:
    wanted = (("Version", version_of_full_skill(root)), ("Released", released_of_full_skill(root)))
    problems = []
    for label, value in wanted:
        found = [line for line in text.split("\n") if f"{label}:".lower() in line.lower()]
        if len(found) != 1:
            problems.append(f"stamp: the short skill holds {len(found)} lines with {label}:, not exactly 1")
        elif found[0] != f"{label}: {value}":
            problems.append(f"stamp: the short skill holds the line {found[0]!r}, but the full skill gives "
                            f"{label} {value}; bring the short skill into line with the full skill, then set the "
                            f"line to {label}: {value}")
    return problems


def reference_names(root: Path) -> list:
    """The names of the reference files of the full skill, each of which is a
    regular file that can be read."""
    try:
        names = sorted(os.listdir(root / REFERENCES))
    except OSError as error:
        raise Unreadable(f"pointer: {REFERENCES} could not be listed: {error}") from None
    if not names:
        raise Unreadable(f"pointer: {REFERENCES} holds no file, so the pointer check would read nothing")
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
        problems += [f"pointer: line {number} holds the address {address!r}, which does not start with {ADDRESS_START}"
                     for address in ADDRESS.findall(line) if not address.startswith(ADDRESS_START)]
    if "references/" in lowered:
        problems.append("pointer: the text names references/")
    problems += [f"pointer: the text names the reference file {name}" for name in names if name.lower() in lowered]
    return problems


def sections_of(text: str) -> tuple:
    """The heading lines of text in order, and the text of each section by
    its heading line: the heading line and the lines up to the next one."""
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
    if not headings or headings[-1] != LAST_SECTION:
        last = repr(headings[-1]) if headings else "missing"
        problems.append(f"rule: the last section of {FULL_SKILL} is {last}, not {LAST_SECTION!r}, which the short "
                        "skill names in its rule for a session that holds both skills; reconcile the short skill "
                        "and LAST_SECTION with it")
    return problems


def collect(root: Path, problems: list) -> int:
    """Add the problems of the short skill of root to problems, and return the
    number of bytes of its SKILL.md, which is read once, here."""
    problems += check_layout(root)
    if problems:
        return 0
    data = read_bytes(root, SHORT_SKILL, "layout")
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
    print(f"check-standalone-skill: {SHORT_SKILL} passes ({size} bytes of at most {LIMIT}, {len(RULES)} rules).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
