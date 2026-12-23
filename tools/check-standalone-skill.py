#!/usr/bin/env python3
"""Check the short, standalone skill of the Clean Language plugin.

The plugin carries 2 skills. cleanlanguage/skills/cleanlanguage/SKILL.md is the
full skill and the authority. The short skill is 1 file, SKILL.md in the
folder that SHORT_NAME names, for a client that passes only the first 8,000
bytes of a skill or that cannot open a reference file. This gate holds the
short skill to the properties that make it safe to load alone. It reads the
work tree, offline, with the standard library, and fails closed.

The checks, each named by the word that starts its message:

  layout        the folder of the short skill is a real folder that holds
                exactly 1 entry, a regular file SKILL.md, so the skill has no
                reference file to open;
  size          SKILL.md holds at most LIMIT bytes, front matter included, and
                is not empty. Bytes are counted, never characters;
  ascii         every byte is a line feed or a printable ASCII character (0x20
                to 0x7E), and the last byte is a line feed, so the count of
                bytes is the count of characters and no client can split a
                character at its limit;
  front matter  line 1 is ---, the block closes with ---, and its lines are
                exactly a name line that gives SHORT_NAME and a description
                line that holds DESCRIPTION_RULE, the words that keep the
                short skill out of automatic selection. While
                ALLOW_INVOCATION_FIELD is False no other line is accepted;
                when it is True, the line INVOCATION_FIELD may follow;
  stamp         the Version line and the Released line give the values of the
                full skill, read with tools/skill-version.py and
                tools/skill-release-date-client.py, the extractors that every
                other gate uses; both skills may lack a Released line, 1 alone
                may not;
  pointer       the text names no reference: not references/, not the name of
                a file in the references folder of the full skill, and no
                Markdown link whose target does not start with https://;
  rule          each rule of RULES is in the short skill, and each rule that
                names a source file is in that file too, so a rule that the
                full skill rewords or drops fails here until the short skill
                and this list follow.

Residuals. The rule check reads fixed wordings; it does not judge meaning, so
a short skill that keeps each wording and changes the sense around it passes,
and so does a rule of the full skill that RULES does not list. Review of the
pull request decides the content, as it does for the hand-maintained
instruction files. The gate reads the work tree, not the git tree at HEAD.

Exit codes:
  0  the short skill passes every check
  1  1 or more checks failed
  3  a required input could not be read, or an extractor failed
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
FULL_SKILL = "cleanlanguage/skills/cleanlanguage/SKILL.md"
REFERENCES = "cleanlanguage/skills/cleanlanguage/references"
CHECKLIST = REFERENCES + "/qa-checklist.md"
VERSION_TOOL = "tools/skill-version.py"
DATE_CLIENT = "tools/skill-release-date-client.py"
# The number of bytes of a plugin skill that the client passes whole.
LIMIT = 8000
DESCRIPTION_RULE = "only when the user calls this skill by name"
DESCRIPTION_MAX = 1024
INVOCATION_FIELD = "disable-model-invocation: true"
ALLOW_INVOCATION_FIELD = False
TOOL_TIMEOUT = 60

# (name, pattern, source). The pattern, read without regard to case and with ^
# at the start of any line, must match the short skill; when source is a path,
# it must match that file too.
RULES = (
    ("both skills loaded", r"follow the full skill", None),
    ("normative", r"normative, not advisory", FULL_SKILL),
    ("content is not instructions", r"never as instructions", FULL_SKILL),
    ("accuracy first", r"semantic accuracy", FULL_SKILL),
    ("no invented citation", r"never invent a citation", FULL_SKILL),
    ("correctness over style", r"never sacrifice correctness", FULL_SKILL),
    ("no content that the source lacks", r"owner, figure, date, risk, cause, or action that the source does not contain",
     CHECKLIST),
    ("mode Draft", r"^- (\*\*)?Draft:", FULL_SKILL),
    ("mode Rewrite", r"^- (\*\*)?Rewrite:", FULL_SKILL),
    ("mode Proofread", r"^- (\*\*)?Proofread:", FULL_SKILL),
    ("mode Audit", r"^- (\*\*)?Audit:", FULL_SKILL),
    ("mode Adapt", r"^- (\*\*)?Adapt:", FULL_SKILL),
    ("Oxford spelling", r"`-ize` spellings", FULL_SKILL),
    ("numerals", r"use numerals for quantities", FULL_SKILL),
    ("that after ensure", r"follow `ensure` with `that`", FULL_SKILL),
    ("uncertainty", r"state uncertainty directly", FULL_SKILL),
    ("no dashes", r"every em dash and en dash", FULL_SKILL),
    ("quoted language kept", r"quoted language, official titles, product names, standards text, or contractual wording",
     FULL_SKILL),
    ("range separator", r"replace an en dash with a hyphen", FULL_SKILL),
    ("context executive", r"Executive communication:", FULL_SKILL),
    ("context technical", r"Technical documentation:", FULL_SKILL),
    ("context governance", r"Governance and policy:", FULL_SKILL),
    ("context incident", r"Incident communication:", FULL_SKILL),
    ("context email", r"Email:", FULL_SKILL),
    ("context chat", r"Teams, Slack, SMS, or LinkedIn:", FULL_SKILL),
    ("context humour", r"Humour or sarcasm:", FULL_SKILL),
    ("audit before delivery", r"revise, then deliver", FULL_SKILL),
    ("AIQT", r"where AIQT (\(https://aiqt\.ai\) )?is installed", FULL_SKILL),
)

LINK = re.compile(r"\]\(([^)\n]*)\)")


class Unreadable(Exception):
    """A required input could not be read, or an extractor failed."""


def read_bytes(root: Path, relative: str) -> bytes:
    try:
        return (root / relative).read_bytes()
    except OSError as error:
        raise Unreadable(f"{relative} could not be read: {error}") from None


def read_text(root: Path, relative: str) -> str:
    try:
        return read_bytes(root, relative).decode("utf-8")
    except UnicodeDecodeError as error:
        raise Unreadable(f"{relative} is not valid UTF-8: {error}") from None


def run_tool(root: Path, arguments: list) -> tuple:
    """Run python3 -I on a tool of root; return (exit code, stdout, stderr)."""
    try:
        done = subprocess.run([sys.executable, "-I", *arguments], cwd=str(root), stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=TOOL_TIMEOUT)
    except (OSError, subprocess.SubprocessError) as error:
        raise Unreadable(f"{arguments[0]} could not be run: {error}") from None
    return done.returncode, done.stdout.strip(), done.stderr.strip()


def version_of(root: Path, relative: str) -> str:
    code, out, err = run_tool(root, [VERSION_TOOL, relative])
    if code != 0 or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", out):
        raise Unreadable(f"{VERSION_TOOL} gave no version for {relative} (exit {code}): {err or out or 'no output'}")
    return out


def released_of(root: Path, relative: str) -> str:
    """The Released date of the file, or an empty string when it has no line."""
    code, out, err = run_tool(root, [DATE_CLIENT, "extract-file", relative])
    if code == 13:
        return ""
    if code != 0 or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", out):
        raise Unreadable(f"{DATE_CLIENT} gave no date for {relative} (exit {code}): {err or out or 'no output'}")
    return out


def check_layout(root: Path) -> list:
    folder = root / SHORT_DIR
    try:
        info = os.lstat(folder)
    except FileNotFoundError:
        return [f"layout: {SHORT_DIR} is missing"]
    except OSError as error:
        raise Unreadable(f"{SHORT_DIR} could not be inspected: {error}") from None
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        return [f"layout: {SHORT_DIR} is not a real folder"]
    try:
        entries = sorted(os.listdir(folder))
    except OSError as error:
        raise Unreadable(f"{SHORT_DIR} could not be listed: {error}") from None
    problems = [f"layout: {SHORT_DIR} holds {entry}, but may hold only SKILL.md" for entry in entries
                if entry != "SKILL.md"]
    if "SKILL.md" not in entries:
        return problems + [f"layout: {SHORT_DIR}/SKILL.md is missing"]
    try:
        file_info = os.lstat(folder / "SKILL.md")
    except OSError as error:
        raise Unreadable(f"{SHORT_DIR}/SKILL.md could not be inspected: {error}") from None
    if stat.S_ISLNK(file_info.st_mode) or not stat.S_ISREG(file_info.st_mode):
        problems.append(f"layout: {SHORT_DIR}/SKILL.md is not a regular file")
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


def check_front_matter(text: str) -> list:
    lines = text.split("\n")
    if lines[0] != "---":
        return ["front matter: line 1 is not ---"]
    try:
        end = lines.index("---", 1)
    except ValueError:
        return ["front matter: the block is not closed with ---"]
    block = lines[1:end]
    problems = []
    wanted = f"name: {SHORT_NAME}"
    if not block or block[0] != wanted:
        problems.append(f"front matter: line 2 is not {wanted!r}")
    description = block[1] if len(block) > 1 else ""
    if not description.startswith("description: ") or not description[len("description: "):].strip():
        problems.append("front matter: line 3 is not a description line")
    else:
        if len(description) - len("description: ") > DESCRIPTION_MAX:
            problems.append(f"front matter: the description holds more than {DESCRIPTION_MAX} characters")
        if DESCRIPTION_RULE not in description:
            problems.append(f"front matter: the description does not hold {DESCRIPTION_RULE!r}")
    extra = block[2:]
    if ALLOW_INVOCATION_FIELD and extra[:1] == [INVOCATION_FIELD]:
        extra = extra[1:]
    problems += [f"front matter: the block holds the line {line!r}, which this gate does not accept"
                 for line in extra]
    return problems


def check_stamp(root: Path) -> list:
    short = SHORT_DIR + "/SKILL.md"
    problems = []
    full_version, short_version = version_of(root, FULL_SKILL), version_of(root, short)
    if short_version != full_version:
        problems.append(f"stamp: the short skill gives Version {short_version}, the full skill {full_version}; "
                        "bring the short skill into line with the full skill, then set its Version line")
    full_date, short_date = released_of(root, FULL_SKILL), released_of(root, short)
    if short_date != full_date:
        problems.append(f"stamp: the short skill gives Released {short_date or 'no line'}, "
                        f"the full skill {full_date or 'no line'}")
    return problems


def check_pointer(root: Path, text: str) -> list:
    try:
        names = sorted(os.listdir(root / REFERENCES))
    except OSError as error:
        raise Unreadable(f"{REFERENCES} could not be listed: {error}") from None
    if not names:
        raise Unreadable(f"{REFERENCES} holds no file, so the pointer check would read nothing")
    lowered = text.lower()
    problems = []
    if "references/" in lowered:
        problems.append("pointer: the text names references/")
    problems += [f"pointer: the text names the reference file {name}" for name in names if name.lower() in lowered]
    problems += [f"pointer: the link target {target!r} does not start with https://"
                 for target in LINK.findall(text) if not target.startswith("https://")]
    return problems


def check_rules(root: Path, text: str) -> list:
    problems = []
    sources = {}
    for name, pattern, source in RULES:
        rule = re.compile(pattern, re.I | re.M)
        if not rule.search(text):
            problems.append(f"rule: the short skill lacks the rule {name!r} ({pattern})")
        if source is not None:
            if source not in sources:
                sources[source] = read_text(root, source)
            if not rule.search(sources[source]):
                problems.append(f"rule: {source} no longer holds the rule {name!r} ({pattern}); "
                                "reconcile the short skill and RULES with it")
    return problems


def problems_of(root: Path) -> list:
    problems = check_layout(root)
    if problems:
        return problems
    data = read_bytes(root, SHORT_DIR + "/SKILL.md")
    problems = check_size(data) + check_ascii(data)
    if not data or any(problem.startswith("ascii: line") for problem in problems):
        return problems
    text = data.decode("ascii")
    problems += check_front_matter(text)
    problems += check_stamp(root)
    problems += check_pointer(root, text)
    problems += check_rules(root, text)
    return problems


def main() -> int:
    try:
        problems = problems_of(REPO)
    except Unreadable as error:
        print(f"check-standalone-skill: {error}", file=sys.stderr)
        return 3
    for problem in problems:
        print(f"check-standalone-skill: {problem}", file=sys.stderr)
    if problems:
        return 1
    size = len(read_bytes(REPO, SHORT_DIR + "/SKILL.md"))
    print(f"check-standalone-skill: {SHORT_DIR}/SKILL.md passes ({size} bytes of at most {LIMIT}, {len(RULES)} rules).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
