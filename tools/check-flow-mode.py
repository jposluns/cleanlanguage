#!/usr/bin/env python3
"""Check /flow's mode text and 8 pinned rule paragraphs for a literal regression.

.claude/commands/flow.md tells an orchestrator session how to read the host's mode record. The
only writer of that record, orch-set-mode, writes exactly 2 values, attended-autonomous and
unattended, and .claude/hooks/ask_mode_guard.py names the same 2. A session that follows a /flow
that names another value, or that reads a missing record as "attended", can put a blocking
question to a host that nobody attends. flow.md also states rules that the maintainer's decisions
and the coordinator's rulings set and that a later edit could revert unseen. This check is a
literal regression check of 11 things in flow.md, not a reading of what its sentences mean. It
fails when any of them is missing:

- exactly 1 line is a MODE line, a line whose first characters are "- MODE (", closed or not; that
  line closes its parenthesis on the same line, and the text between the parentheses names
  exactly attended-autonomous and unattended, each once and in lower case, separated by "|", in
  either order: a missing value, an extra or repeated value, a value with a capital letter,
  another separator or a value inside quotes fails, and so do no MODE line, 2 MODE lines and a
  MODE line with no closing parenthesis;
- no line may hold an unquoted bare "attended": the word "attended", in any letter case, with no
  word character just before or just after it, a word character being what Python's re reads as
  one: an underscore or a character for which str.isalnum() is true, which takes in the letters
  and digits of every script and numeric characters such as U+00BD, so "unattended" and
  "attendedness" are not bare; that is not followed at once by "-autonomous", in any letter case,
  with no word character just after that, so "attended-autonomous" and "Attended-Autonomous"
  are not bare while "attended-autonomously" is; and that is not between a pair of straight double
  quotes (") that the check pairs left to right on the same line. The test reads each such
  quotation, its quotes included, as 1 space, so the text on its 2 sides stays apart, as it is
  in the line, and is never joined into a word that the line does not hold: the line 'A legacy
  un"stored"attended record.' holds a bare "attended" and fails, and the line 'The session runs
  attended-autonomous"x"ly.' holds none and passes;
- the file must hold the sentence that an absent mode record is read as unattended, in the words
  "reads an absent mode record as unattended" or "an absent mode record is read as unattended",
  in any letter case and matched across line breaks;
- each of the 8 paragraphs of flow.md that PARAGRAPHS names, all outside the mode section and
  not every paragraph that holds rule text, must be in the file once and unchanged: the
  header, the cycle steps (cycle step 4,
  GRADE, among them), the seeding paragraph, the GEMINI ROLE LIMIT, FAILED LEG (the count of the
  decisions of its whole-line rule among its text), the OPENAI ROLE LIMIT, the tiers paragraph and
  VERIFIER DIVERSITY. A line ends at a line feed, a carriage return, or a carriage return and a
  line feed, as Python's universal newlines read a file, and the check splits standard input by
  the same rule; no other character ends a line. White space is what Python's str.isspace()
  defines, which str.split() and the check's WHITE_SPACE pattern also use. A paragraph is a
  maximal run of lines that are not blank, and a line is blank when it is empty or holds only
  white space. Each row of PARAGRAPHS gives a paragraph's name, the text that the paragraph
  starts with, and the sha256 of the paragraph with each run of white space collapsed to 1 space
  and none at either end. A paragraph starts with that text when its text, with each run of
  white space made 1 space, starts with that text made 1 space in the same way, each letter in
  the same case; no opening text starts with white space. So the check fails when no paragraph
  or more than 1 paragraph starts with that text, so an indent put before that text fails too,
  and when the paragraph differs in anything other than the amount or kind of white space
  between its words or after its last word: a character that is not white space added, removed
  or changed, a letter in another case, 2 words joined, or a line added to it. A blank line put
  inside it fails too, though it changes only white space: the white space between 2 words
  holds a blank line when it holds 2 line ends or more, and that blank line ends the paragraph,
  so the part that keeps the opening text has another sha256, or, when the blank line is inside
  the opening text, no paragraph starts with that text. So the white space between 2 words,
  inside the opening text too, may change in amount and kind only while it holds at least 1
  character and at most 1 line end. That is the cost of this contract: every edit of these 8
  paragraphs that changes more than the white space between their words or after their last
  word, meant or not, fails this check, and so does a blank line put inside 1 of them. When the
  edited paragraph is still found once, the check reports that it has changed until the
  paragraph's sha256 in PARAGRAPHS is updated, and the report gives the paragraph's name, its
  line range, its new sha256 and the 1-line update to PARAGRAPHS that clears that report. The
  update clears only that report: the mode tests still read the edited paragraph's lines, so an
  edit that adds a bare "attended" to it still fails. When no paragraph, or more than 1, starts
  with the opening text, as after a change of any character of that text, an indent before it,
  a join to the paragraph before it, a repeat of the paragraph or another paragraph that starts
  with that text, the report gives the paragraph's name, its opening text and the number of
  paragraphs found, with no line range and no sha256. A sha256 update alone never clears that
  report, since the check finds a paragraph by its opening text before it compares a sha256,
  and an update of the row's opening text alone leaves the report that the paragraph has
  changed; only the 2 updates together clear it.

Usage: python3 -I tools/check-flow-mode.py [PATH]
PATH defaults to .claude/commands/flow.md in this checkout; "-" reads the text from standard input,
so a copy from another commit can be checked through git show.
Exit status: 0 when every check passes and the pass line is written; 1 on any finding, when the
text cannot be read or is not UTF-8, when more than 1 argument is given, and when the output
cannot be written whole.
Output: the check writes every line of its output to standard output and nothing to standard
error. It writes the output itself, as UTF-8 bytes on file descriptor 1, whatever the locale's
encoding, and it writes each byte of a path name that Python's file-system encoding cannot decode
as that byte. Output that cannot be written whole, as to a closed standard output, a standard
output open only for reading, a pipe whose reading end is closed or a full device, ends the check
with exit status 1, and the check writes nothing more on either stream. Only Python itself, not
the check's code, writes on standard error: when standard input, standard output or standard
error is a folder, Python stops before the check runs, writes its own fatal error on standard
error where it can and exits with status 1, and Python reports its own failures there, such as
memory running out. Each finding is 1 line that starts with "FAIL: " and the name of the text
read, which is PATH as given, every character kept, the default path when no PATH is given, or
"-" for standard input, and a last line, "FAIL: " and the number of findings, names no text. The
report that the text holds no MODE line or more than 1 gives the number found. The report of a
MODE line with no closing parenthesis, and the report of a bare "attended", give the number of
its line and the line with the white space at either end removed and every other character, the
white space between its words included, kept. The report that the MODE line names other values
gives the text between its parentheses split at each "|", each part with the white space at
either end removed and every other character kept, in order and joined by " | ", and then the
writer's 2 values joined in the same way. The report that the absent-record sentence is missing
gives nothing more. The report that a pinned paragraph is not found once gives the paragraph's
name, its opening text as Python's repr() writes it and the number found. The report that a
paragraph has changed gives its name, its line range, its new sha256 and the 1-line update to
PARAGRAPHS. A pass writes 1 line, which names the text read in the same way and gives the number
of pinned paragraphs. Text that cannot be read, for any reason that Python gives as an OSError,
a closed standard input included, or that is not UTF-8, gives 1 line, which names it in the same
way and gives the reason that Python gives for the failed read or decode. More than 1 argument
gives 1 line, the usage line, which names no text and does not start with "FAIL: ".

Residual: the check reads text literally. Text outside the 8 pinned paragraphs is not pinned, and
an edit there fails only in these ways: a MODE line test fails, as when a line there starts with
"- MODE (", which makes it a second MODE line; a line there holds a bare "attended" outside the
text that the bare "attended" test skips as quoted; the absent-rule sentence is no longer in the
file; a paragraph there starts with the opening text of a pinned paragraph, so that 2 paragraphs
start with that text; no blank line is left between a pinned paragraph and the text before or
after it, so that the paragraph joins that text; or the text is no longer UTF-8. Any other edit
there passes, whatever mode value it names: the line '- A third mode, supervised, is also read.'
added there passes, and the line '- A third mode, attended-only, is also read.', which holds a
bare "attended", fails. Named inside a pinned paragraph, any mode value fails, as any other edit
there does. A line that holds "- MODE (" after any other character, such as an indented one, is
not a MODE line, so the MODE line tests do not read it. Only the bare "attended" test skips
quoted text, and only text between
straight double quotes that it pairs left to right on one line, so a retired default written
inside such quotes passes, while "attended" inside typographic quotes (U+201C and U+201D) fails.
Straight double quotes do not show which one opens a quotation and which one closes it, so this
pairing can differ from the author's quotations when a quotation wraps across a line break. A
quoted phrase that wraps is not skipped, so it can fail the check falsely. A bare "attended" can
also pass: a line that closes a quotation opened on the line above pairs that closing quote with
the next opening quote on the line, so a bare "attended" between them is skipped, as in the line
'unattended" though Absent = attended "for now".'. No pairing rule for straight quotes recovers
every author's quotations, so the check keeps this simple rule and states this limit. The MODE
line and absent-rule tests read quoted text as any other text, so the absent-rule sentence inside
a quotation that rejects it passes.
Any ordinary use of the English word "attended" outside the text that the check skips, such as
"the call was attended", fails the check, so such a sentence must be reworded or quote the word.
The check cannot tell whether a sentence states the rule it matches or only mentions those words.
So a sentence elsewhere that contradicts the absent rule passes while the matched words stay; the
matched sentence itself can be negated and still pass, as in "The session never reads an absent
mode record as unattended; it reads it as attended-autonomous"; and a correct statement of the
absent rule in other words fails. A pinned paragraph with its words kept is still found once with
its sha256 unchanged when the white space after its last word changes, and when the white space
between 2 of its words, inside its opening text too, changes in amount or kind and holds at least
1 character and at most 1 line end; the mode tests read its lines as they read any other line. A
mention of an opening text inside another paragraph, not at its start, passes. A paragraph
elsewhere that contradicts one of the 8, such as one that adds a fifth decision to the decisions of
the whole-line rule, passes. An edit that leaves the paragraph found once clears the report that it
has changed when it is committed with the paragraph's new sha256 in PARAGRAPHS, and an edit of its
opening text clears its report when it is committed with the row's opening text and sha256 both
rewritten; either edit passes only when every other test passes too, and the changed row in the
diff is what shows it to a reviewer. A report of a number found, and the last line, give the
length of what the check found, and a report of a line gives its line number or line range; the
check's code bounds none of these numbers, but the test holds each only as far as it writes: up
to 1000 MODE lines, 1007 paragraphs found and 1009 findings, and line numbers and line ranges of
up to 6 digits. No finite suite can try every number, so a larger number rests on reading the
code.
tools/test-check-flow-mode.py holds a case for each verdict named in this docstring.
"""
import hashlib
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT = ROOT / ".claude" / "commands" / "flow.md"

# The 2 values orch-set-mode writes, as the guard copies them; a change to the writer's list is a
# change to this check.
WRITER_VALUES = ["attended-autonomous", "unattended"]

# Every line that starts with this prefix counts as a MODE line, closed or not, so a second
# declaration cannot escape the count by leaving out its closing parenthesis.
MODE_PREFIX = "- MODE ("
MODE_VALUES = re.compile(r"- MODE \(([^)]*)\)")
BARE_ATTENDED = re.compile(r"(?i)\battended\b(?!-autonomous\b)")
QUOTED = re.compile(r"\"[^\"\n]*\"")
ABSENT_RULE = re.compile(r"(?i)\breads an absent mode record as unattended\b"
                         r"|\ban absent mode record is read as unattended\b")
# The line ends of Python's universal newlines, which a file read through its path already has;
# splitting by them reads standard input by the same rule.
LINE_END = re.compile(r"\r\n|\r|\n")
WHITE_SPACE = re.compile(r"\s+")

# The 8 pinned paragraphs of flow.md, all outside the mode section and not every paragraph that
# holds rule text,
# each with the name the report gives it, the text it starts with, and the sha256 of its text
# with its white space collapsed. flow.md is the only copy of their text. Each sha256
# stands alone on its line in the form of DIGEST_LINE, so the update that clears the report of
# an edit that leaves a paragraph found once is the 1-line update that the report gives.
PARAGRAPHS = [
    ("the header", "INTERIM. This command's own inlined text",
     "03530403c9d582149c9fe90b75c1c77f3d7d238f37b461859f6e352df9803a18"),
    ("the cycle steps", "1. REFRESH: ",
     "3b4cece11253187064af8fd318e2fc241bfdaf1e3cc45df8670336ca697feff6"),
    ("the seeding paragraph", "Per item (the machine-local",
     "47cffeac68a4ce86e2c9fa0d6d8e1bed30289f2401f572efde9de96c9d3af7ec"),
    ("the GEMINI ROLE LIMIT", "GEMINI ROLE LIMIT: ",
     "6738c23b4e23b2961472184671dcf4c008e367acac57e846ee49da8935963517"),
    ("FAILED LEG", "FAILED LEG (every family, every tier):",
     "aa532ef7eb2da7b3b1d7c7785600d5ae3e53178cfa2b7fc71ddc6919d427b3d3"),
    ("the OPENAI ROLE LIMIT", "OPENAI ROLE LIMIT: ",
     "f0bb9ead9a3516f52a8b212bf6f0d59cfa089f5cbaac657984670e1a54202aec"),
    ("the tiers paragraph", "The tiers (light, substantive, and sensitive)",
     "bb6feb8bdadd2f10b1722b4b0b24079cab7619e415c98549050556880272e227"),
    ("VERIFIER DIVERSITY", "VERIFIER DIVERSITY (QA, every tier):",
     "ca0462e6a7303f7d7647441397e2486f6cc92373bee28de6a6bb3c445d9af812"),
]
DIGEST_LINE = "     \"{}\"),"
TABLE_FILE = "tools/check-flow-mode.py"


def paragraphs(lines):
    """Each paragraph of lines, a maximal run of lines that are not blank, as its first and last
    line numbers and its text."""
    found = []
    start = None
    for number, line in enumerate(lines + [""], 1):
        if line.strip():
            if start is None:
                start = number
        elif start is not None:
            found.append((start, number - 1, "\n".join(lines[start - 1:number - 1])))
            start = None
    return found


def digest(paragraph):
    """The sha256 of paragraph with each run of white space collapsed to 1 space."""
    return hashlib.sha256(" ".join(paragraph.split()).encode("utf-8")).hexdigest()


def starts_with(paragraph, opening):
    """Whether paragraph, with each run of white space made 1 space, starts with opening made 1
    space in the same way, so white space inside the opening text may be of any amount or kind,
    while an indent before it stays 1 space, which no opening text starts with."""
    return WHITE_SPACE.sub(" ", paragraph).startswith(WHITE_SPACE.sub(" ", opening))


def changed_report(name, first, last, label, pinned, now):
    """The report line for a pinned paragraph whose sha256 is no longer the pinned one."""
    return ("{}:{}-{}: {}, a pinned paragraph, has changed: its sha256 is now {}; to clear this"
            " report alone, replace the line '{}' of PARAGRAPHS in {} with '{}'".format(
                name, first, last, label, now, DIGEST_LINE.format(pinned), TABLE_FILE,
                DIGEST_LINE.format(now)))


def findings(text, name):
    """The report lines for each way text drifts from the writer's values and for each pinned
    paragraph that it does not hold once and unchanged."""
    found = []
    lines = LINE_END.split(text)
    modes = [(number, line) for number, line in enumerate(lines, 1) if line.startswith(MODE_PREFIX)]
    if len(modes) != 1:
        found.append("{}: expected 1 MODE line starting \"- MODE (\", found {}".format(name, len(modes)))
    for number, line in modes:
        closed = MODE_VALUES.match(line)
        if not closed:
            found.append("{}:{}: the MODE line has no closing parenthesis: {}".format(
                name, number, line.strip()))
            continue
        values = closed.group(1)
        named = [value.strip() for value in values.split("|")]
        if sorted(named) != sorted(WRITER_VALUES):
            found.append("{}: the MODE line names {}, not exactly {}".format(
                name, " | ".join(named), " | ".join(WRITER_VALUES)))
    for number, line in enumerate(lines, 1):
        # flow.md names the retired value inside straight double quotes, so this test alone skips
        # text between straight double quotes paired left to right on the line and reports every
        # other bare "attended", whatever the sentence means. The docstring states where that
        # pairing differs from the author's quotations. Each skipped quotation becomes 1 space, not
        # nothing, so the text on its 2 sides stays apart and the test sees the line's own word
        # boundaries: deleting it would join that text into words that the line does not hold.
        if BARE_ATTENDED.search(QUOTED.sub(" ", line)):
            found.append("{}:{}: unquoted bare \"attended\": {}".format(
                name, number, line.strip()))
    joined = " ".join(text.split())
    if not ABSENT_RULE.search(joined):
        found.append("{}: no statement that an absent mode record is read as unattended".format(name))
    blocks = paragraphs(lines)
    for label, opening, pinned in PARAGRAPHS:
        starting = [block for block in blocks if starts_with(block[2], opening)]
        if len(starting) != 1:
            found.append("{}: expected 1 pinned paragraph, {}, starting {!r}, found {}".format(
                name, label, opening, len(starting)))
            continue
        first, last, paragraph = starting[0]
        now = digest(paragraph)
        if now != pinned:
            found.append(changed_report(name, first, last, label, pinned, now))
    return found


def outcome(argv):
    """The exit status of the check run with argv, and the lines of its output."""
    if len(argv) > 1:
        return 1, ["usage: python3 -I tools/check-flow-mode.py [PATH]"]
    source = argv[0] if argv else str(DEFAULT)
    try:
        if source == "-":
            # File descriptor 0 is read directly, since sys.stdin is None when it is closed; so a
            # closed standard input fails the read with the error that Python gives for it.
            with open(0, "rb", closefd=False) as stream:
                text = stream.read().decode("utf-8")
        else:
            text = Path(source).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return 1, ["FAIL: {} cannot be read: {}".format(source, exc)]
    found = findings(text, source)
    if found:
        return 1, ["FAIL: " + line for line in found] + ["FAIL: {} finding(s)".format(len(found))]
    return 0, ["OK: {}: the MODE line names the writer's 2 modes, no line holds an unquoted bare "
               "\"attended\", the absent-record sentence is present, and the {} pinned paragraphs "
               "are unchanged".format(source, len(PARAGRAPHS))]


def write(lines):
    """Whether lines, each ended by a line feed, were written whole to file descriptor 1. The
    check writes them itself, as UTF-8 whatever the locale's encoding, so that no character can
    fail to encode; surrogateescape writes each byte of a path name that Python's file-system
    encoding could not decode as that byte. A write that fails, as to a closed standard output, a
    standard output open only for reading, a pipe whose reading end is closed or a full device,
    ends the writing, and nothing is written on standard error, since sys.stdout, whose buffer
    Python would flush at exit and report on there, is never written."""
    data = "".join(line + "\n" for line in lines).encode("utf-8", "surrogateescape")
    try:
        while data:
            data = data[os.write(1, data):]
    except OSError:
        return False
    return True


def main(argv):
    status, lines = outcome(argv)
    return status if write(lines) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
