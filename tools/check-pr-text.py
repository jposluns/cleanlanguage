#!/usr/bin/env python3
"""Check a pull request description and its committed squash-message file for text defects.

The gate reads 2 texts: the description, which is the body of the pull request, and the squash
message, the file .github/squash/<number>.txt that the pull request commits and that stays on
main after the merge. The subject, the first line of that file, must end with the pull request
number in the form " (#<number>)", so the file is bound to 1 pull request by its path and by its
subject.

The defect classes, each with a failing case in tools/test-check-pr-text.py:

- a review-history label, in either text: the patterns of tools/test-no-qa-labels.py, loaded by
  file path, whose scan function is called with a name ending .md, so its paragraph reader and
  both of its pattern sets apply;
- an em dash (U+2014) or an en dash (U+2013), in either text, including an en dash in a numeric
  range, which the writing standard replaces with a hyphen or the word "to";
- an -ise spelling of a word whose -ize form the writing standard asks for, in either text: a
  word with a word boundary on each side, in any letter case as Python's re module folds it
  under (?i), which also takes U+017F, the long s, for s, made of 1 of the 40 stems of
  the denylist ISE_STEMS (apolog, author, capital, categor, central, character, critic, custom,
  emphas, final, formal, general, harmon, initial, legal, local, maxim, memor, minim, mobil,
  modern, neutral, normal, optim, organ, parameter, priorit, random, real, recogn, sanit, serial,
  special, stabil, standard, summar, synchron, token, util and visual), then "is", then exactly
  1 of the 9 endings e, es, ed, ing, er, ers, able, ation and ations. So the stem organ, then
  "is", then ers or able is reported; with no ending, or with any other ending, such as ings,
  ably, ability or ational, the word is outside the rule and passes;
- an empty or blank text, in either text, which includes a description whose body is null: a
  text is blank when nothing is left of it once its HTML comments are removed first and then
  its whitespace as Python's \\s reads it, U+200B and U+FEFF, in that order, so a comment
  opener that whitespace, U+200B or U+FEFF splits, such as "< !--", opens no comment; a comment
  opened with "<!--" and never closed runs to the end of the text;
- a code fence that is opened and never closed, in either text, reported at the line of its
  opener, since every line after that opener is masked as fenced code;
- in the squash message only, a line over 72 characters;
- in the squash message only, a revision id: 7 to 40 characters from 0 to 9 and a to f, holding
  at least 1 digit and at least 1 letter, with a word boundary on each side as Python's re
  module reads \\b, so no letter, digit or underscore that \\w takes touches the run on either
  side, matched on the raw line, so a revision id written as inline code still fails, and a
  run glued to such a character, such as one followed by an underscore, is not reported;
- in the squash message only, a subject that does not end with " (#<number>)".

Before the label, dash and spelling checks, the gate masks fenced code blocks, then on each
other line the inline code spans, the URLs and the quoted text, in that order. Each masked
character becomes a space, so a word boundary next to a masked span survives.

- A fenced code block opens on a line of 0 to 3 spaces and then 3 or more backticks or tildes;
  a backtick opener with a backtick in the rest of its line is not a fence. The block, its
  opener line included, runs to the next line of 0 to 3 spaces and then at least as many of the
  opener's character, followed by nothing but spaces and tabs; any other character after that
  run, other whitespace included, leaves the fence open. When a fence is never
  closed, the block runs to the end of the text, as a renderer shows those lines as code, and
  the unclosed fence is reported as a defect, so the masked lines do not pass unseen.
- An inline code span opens on a run of backticks and closes on the next run of exactly as many
  backticks on the same line; a run with no such closer is plain text. The scan that finds the
  spans takes time linear in the length of the line.
- A URL starts with http:// or https:// after a word boundary and runs to the end of its line or
  to the first character of its stopper set: whitespace as Python's \\s reads it, the angle
  brackets, the straight double and single quote marks, the backtick, the parentheses, U+2013,
  U+2014, U+2018, U+2019, U+201C and U+201D. A parenthesis is part of it only in a pair, such as
  (bar), that holds no stopper; a trailing full stop, comma, semicolon, colon, exclamation mark
  or question mark is not part of it. Any other character glued to a URL, such as a comma,
  U+201E or U+00BB, joins it, so the text after that character up to the next stopper is masked
  with the URL.
- Quoted text is the text on 1 line between a pair of straight double quote marks, or between
  U+201C and the next U+201D, which holds quoted language and also any other text between such
  a pair, such as the text between 2 inch marks. These 2 pairs are the only ones masked: a mixed
  or reversed pair, such as a straight mark closed by U+201D, or U+201D before U+201C, and a
  pair of other marks, such as U+201E and U+201C, are read as prose.

The width check skips fenced code and a line whose excess over 72 characters lies in 1 URL: the
URL starts within the first 73 characters, so that every character past the 72nd is part of it,
and reaches the end of the line, so a line that goes on past the URL, even with closing
punctuation alone, is checked as any other. The description has no width check, because a
renderer reflows a Markdown paragraph, so an unwrapped paragraph is honest there, and no
revision-id check, because a revision id is legitimate in a description. A carriage return
before a line feed is dropped before any check.

The maintainer's decisions that this gate embodies:

- Advisory first: the gate runs on every pull request and blocks no merge. It is not a required
  check, and tools/ci-status.py does not insist on it. The maintainer decides on required status
  after the false-failure rate on real descriptions is measured.
- Existing history stays unchecked: the gate applies to new pull requests. It reads no git
  history and makes no git call, so the squash messages already on main are not checked.
- Counts stated with their selection rule stay a judgement for reviewers. No part of that class
  is mechanical: no pattern tells a count whose selecting rule is stated from one whose rule is
  missing, so the class has no committed failing case.
- The writing-standard checks are the dashes and the -ise spellings only. There is no ASCII
  check, because the writing standard states no ASCII rule, so such a check would enforce a rule
  the standard lacks and fail honest accented or quoted text. There is no numerals check,
  because the numerals rule keeps canonical forms, such as World War II, that a pattern cannot
  tell apart from a number written in words.
- No escape list: there is no allow-list or other escape for an honest false failure; the author
  rewords.

The gate checks the committed squash-message file, not the message typed or pasted into the
merge dialog, and the description as it stands in the event payload of the run.

Residual: this gate is a best-effort guard, not a complete one. Its patterns are denylists over
text, and its residual is open-ended: a defect in any form the patterns do not list passes, and
no list of known gaps can close that set. The known residual forms are these: a label in a
phrasing the lint does not list, such as a review pass named in words (the lint's docstring
names its own residual forms); a revision id in a form the pattern misses, such as one in upper
case, one of more than 40 characters or one made only of digits; an -ise stem the denylist does
not hold, such as vaporis-; a listed stem with a prefix or a further suffix, such as the stem
organ after the prefix re- or before the ending -isational, or the stem author after un-; a
dash other than U+2013 and U+2014, such as the figure dash U+2012 or the horizontal bar U+2015;
a defect inside a masked region, such as an em dash inside double quotes, between 2 inch marks
or in the lines that an unclosed fence masks; a defect in a region that the gate masks but a
renderer shows as prose, such as a fence inside an HTML block, a span opened by a backtick
escaped with a backslash, or the text glued after a URL by a character outside its stopper set,
such as a comma, U+201E or U+00BB; a message typed into the merge dialog that differs from the
committed file; and a description edited after the last run.

The known false failures are a class, accepted with no escape: honest text that the gate reads
otherwise than a renderer shows it, or that its patterns cannot tell from a defect. Examples:
code in an indented block, in a list item or in a blockquote, which the gate reads as prose, and
whose fence line can be reported as never closed; a code span or a quotation that wraps a line,
since each mask works on 1 line; in a squash message, a URL in angle brackets or backticks, or
followed by punctuation, that runs past 72 characters; in a squash message, a line that
combining marks push past 72 code points, since the width counts code points; a run of 7 to 40
hexadecimal characters with a digit and a letter in a squash message, such as a 12-character hex
run, a digest prefix or the revision id in a commit URL; and a bare id of 1 or 2 capital
letters and 1 or 2 digits in prose, which the lint reads as a finding id.

Usage, from any working directory: the gate finds the lint and the squash folder from its own
path, never from the working directory, and reads any UTF-8 text file.

    check-pr-text.py --event PATH                 the payload, then .github/squash/<number>.txt
    check-pr-text.py --description PATH           a description file
    check-pr-text.py --squash PATH [--number N]   a squash-message file

The subject binding and the digit bound. In --squash mode with --number N, the subject must
end with " (#N)"; N must be a number of 1 to 18 digits with no leading zero, and any other value
is a usage error. In --squash mode without --number, the number comes from the file name when
the path ends .github/squash/<number>.txt, where <number> is such a number; otherwise, as for
0.txt, 007.txt or a name of 19 digits, the gate prints the line "pr-text: subject binding not
checked", which is not a defect, and goes on; it prints that line for a blank squash text too,
after the defect that reports the text as empty. A blank squash text bound to a number is
reported as empty, and its subject, which it does not have, is not checked. The bound of 18
digits keeps the conversions of
the --number value and of the squash file name to a number far under the limit of 4300 digits
that Python sets. In --event mode the number is the payload's pull request number, a positive
integer of any length the JSON reader accepts, and the squash file of that number,
.github/squash/<number>.txt, binds the subject. The JSON reader refuses an integer of more than
4300 digits in any member of the payload, the number or any other, such as the action, so such
a payload is unreadable, with "not JSON", though it is valid JSON.

The exit contract. The gate decides its exit status in this order:

1. A usage error exits 2 and prints no count line; its last line starts "pr-text: " and names the
   error and the usage.
2. Otherwise, an unreadable input, or any exception the gate catches while it reads and checks,
   exits 2 with a line that starts "unreadable: ", also after defects were reported.
3. Otherwise, the gate exits 1 when it reported a defect.
4. Otherwise, it exits 0.

In cases 2 to 4 the last line is "pr-text: <n> defect(s)", where <n> counts the defects reported
before the gate stopped. A defect is counted only once its line is printed, so <n> is the number
of defect lines in the output: a hit of the lint that cannot be printed, such as one that is not
text, is not counted, and the gate stops on it as on any other exception it catches, exits 2
and reports it with a line that starts "unreadable: ". Every output line starts with 1 of the
fixed ASCII prefixes description, squash, unreadable: and pr-text:, and every character outside
printable ASCII in a reported line is written as a backslash escape, so no author text starts a
line of output.

Unreadable input is a file that the gate cannot read, whatever the OSError that the read
raises, such as a missing file, a folder given as a file or a file it may not read; a squash
file or text file that is not UTF-8; a payload that the JSON reader refuses, which is reported
with "not JSON": one that is not JSON, except that the reader takes the tokens NaN, Infinity
and -Infinity, which JSON lacks, as numbers, so a payload that is JSON but for them is read,
and one that is valid JSON but that the reader refuses, such as one with an integer of more
than 4300 digits in any member or one nested so deeply that the stack fills;
an event that is not a pull request or whose body is neither null nor text, and a payload
number that is not a positive integer; a working directory that cannot be read when a relative
squash path needs it; and a lint that cannot be loaded or that raises, exits or is interrupted
while it loads. The gate catches every exception raised while it reads and checks, SystemExit
and KeyboardInterrupt among them, such as from a scan of the lint or from a hit it returns that
cannot be printed, and reports it as unreadable with its type name.
Each handler that writes a caught error into a report line writes it through describe(), or,
for an OSError, writes its strerror when that is set, so an error whose message cannot be
formatted, even one whose formatting raises SystemExit or KeyboardInterrupt, still ends as its
case states. Formatting that ends the process, as with os._exit, or that writes to its standard
output is lint code that changes the state of the process, outside the precondition below.

The precondition of the contract: it holds when all code of the label lint that runs in the
gate process, which is trusted repository code, returns without changing the state of that
process, for example by ending it, as with os._exit, or by writing to, closing or replacing
standard output. Lint code runs wherever the gate process calls it, which includes these
places: while the lint loads; in each scan call; in the objects that the lint hands to the
gate, while the gate reads the hits that a scan returns, slices or writes out a hit, or formats
an error that the lint raised, and when such an object is freed; and in each hook that lint
code installs, whenever the process calls it, such as an exit hook that atexit registers,
which runs after the last line, or a signal handler. Outside it as well are a standard output
that cannot be written, an input that never ends, such as a FIFO given as the squash file,
which the job's time limit ends, and a payload nested so deeply that its parse uses up memory
on a stack with no limit: the JSON reader recurses once for each level, and under a stack
limit it stops with a RecursionError, reported as "not JSON", once the stack is full, but on a
stack with no limit it can grow until memory runs out and the process ends by a signal. A run
outside the precondition can end with another status, with no count line or with a line that
has no prefix.
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINT = ROOT / "tools" / "test-no-qa-labels.py"
SQUASH_DIR = ROOT / ".github" / "squash"
WIDTH = 72
MAX_DIGITS = 18
EXIT_DEFECT = 1
EXIT_UNREADABLE = 2
EXIT_USAGE = 2
USAGE = "usage: check-pr-text.py --event PATH | --description PATH | --squash PATH [--number N]"
LINT_FAILURE = "label lint {} cannot be loaded: {}"

FENCE = re.compile(r" {0,3}(`{3,}(?=[^`]*$)|~{3,})")
BACKTICKS = re.compile(r"`+")
URL = re.compile(r"\bhttps?://(?:[^\s<>\"'`()\u2013\u2014\u201c\u201d\u2018\u2019]"
                 r"|\([^\s<>\"'`()\u2013\u2014\u201c\u201d\u2018\u2019]*\))*"
                 r"(?<![.,;:!?])")
QUOTED = re.compile(r"\"[^\"\n]*\"|\u201c[^\u201d\n]*\u201d")
MASKS = (URL, QUOTED)
MASK_CHAR = " "
COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.S)
INVISIBLE = re.compile(r"[\s\u200b\ufeff]")

DASHES = (
    ("an em dash, U+2014", "\u2014"),
    ("an en dash, U+2013", "\u2013"),
)

ISE_STEMS = (
    "apolog", "author", "capital", "categor", "central", "character", "critic", "custom",
    "emphas", "final", "formal", "general", "harmon", "initial", "legal", "local", "maxim",
    "memor", "minim", "mobil", "modern", "neutral", "normal", "optim", "organ", "parameter",
    "priorit", "random", "real", "recogn", "sanit", "serial", "special", "stabil",
    "standard", "summar", "synchron", "token", "util", "visual",
)
ISE = re.compile(r"(?i)\b(?:" + "|".join(ISE_STEMS)
                 + r")is(?:e|es|ed|ing|er|ers|able|ation|ations)\b")

REVISION = re.compile(r"\b(?=[0-9a-f]*[0-9])(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b")
SQUASH_NAME = re.compile(r"[1-9][0-9]*\.txt")


class Unreadable(Exception):
    """An input the gate cannot read or does not accept as what it was given as."""


class Usage(Exception):
    """A command line the gate does not accept."""


def ascii_text(text):
    """text with every character outside printable ASCII written as a backslash escape."""
    out = []
    for char in text:
        code = ord(char)
        if 0x20 <= code < 0x7f:
            out.append(char)
        elif code < 0x100:
            out.append("\\x{:02x}".format(code))
        elif code < 0x10000:
            out.append("\\u{:04x}".format(code))
        else:
            out.append("\\U{:08x}".format(code))
    return "".join(out)


def emit(prefix, detail):
    """Print 1 report line: a fixed prefix, then the detail in printable ASCII."""
    print(prefix + ascii_text(detail))


class Report:
    """The report lines printed so far and the number of defects among them."""

    def __init__(self):
        self.count = 0

    def defect(self, prefix, detail):
        """Print 1 defect line, then count it: a line that cannot be printed is not counted."""
        emit(prefix, detail)
        self.count += 1

    def note(self, prefix, detail):
        emit(prefix, detail)


def read_utf8(path, what):
    """The text of the file at path, decoded as strict UTF-8, with CRLF read as LF."""
    try:
        data = Path(path).read_bytes()
    except OSError as error:
        raise Unreadable("{} {}: {}".format(
            what, path, error.strerror or describe(error))) from error
    try:
        text = data.decode("utf-8", "strict")
    except UnicodeDecodeError as error:
        raise Unreadable("{} {}: not UTF-8: {}".format(
            what, path, describe(error, named=False))) from error
    return text.replace("\r\n", "\n")


def read_event(path):
    """(number, description) from a pull request event payload file."""
    text = read_utf8(path, "event payload")
    try:
        event = json.loads(text)
    except (ValueError, RecursionError) as error:
        raise Unreadable("event payload {}: not JSON: {}".format(
            path, describe(error, named=False))) from error
    pull = event.get("pull_request") if isinstance(event, dict) else None
    if not isinstance(pull, dict):
        raise Unreadable("event payload {}: not a pull request event".format(path))
    number = pull.get("number")
    if type(number) is not int or number < 1:
        raise Unreadable("event payload {}: no positive integer pull request number".format(path))
    body = pull.get("body")
    if body is None:
        body = ""
    if not isinstance(body, str):
        raise Unreadable("event payload {}: the pull request body is not text".format(path))
    return number, body.replace("\r\n", "\n")


def describe(error, named=True):
    """The type name and message of a caught error, as plain text that cannot raise.

    An error from the lint can carry a message whose formatting raises, even SystemExit or
    KeyboardInterrupt; that is caught with every other exception, and the type name, or a
    fixed phrase, stands in for the part that cannot be formatted. With named false, the text
    is the message alone when it can be formatted.
    """
    try:
        name = str.__str__(str(type(error).__name__))
    except BaseException:
        name = "an exception"
    try:
        text = str.__str__(str(error))
    except BaseException:
        return name + " (its message cannot be formatted)"
    return name + ": " + text if named else text


def load_scan():
    """The scan function of the label lint, loaded by file path; a failure is unreadable input.

    A lint that exits or is interrupted while it loads raises SystemExit or KeyboardInterrupt,
    which is caught with every other exception and reported.
    """
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("pr_text_label_lint", LINT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        scan = module.scan
    except BaseException as error:
        raise Unreadable(LINT_FAILURE.format(LINT, describe(error))) from error
    return scan


def blank(text):
    """Whether nothing is left of text once HTML comments, then whitespace, U+200B and U+FEFF go.

    The comments go first, so a comment opener split by whitespace, U+200B or U+FEFF opens no
    comment. A comment runs from "<!--" to the next "-->", or to the end of the text when it is
    never closed.
    """
    return not INVISIBLE.sub("", COMMENT.sub("", text))


def fenced(lines):
    """(inside, unclosed) for the fenced code blocks of lines.

    inside holds the indexes of the lines inside a fenced code block, its fences included; when
    a fence is opened and never closed, every line from its opener to the end is inside, as a
    renderer shows them as code. unclosed is the index of that opener, or None when every fence
    is closed.
    """
    inside = set()
    opener = None
    start = None
    for index, line in enumerate(lines):
        match = FENCE.match(line)
        if opener is None:
            if match:
                opener = match.group(1)
                start = index
                inside.add(index)
            continue
        inside.add(index)
        if (match and match.group(1)[0] == opener[0] and len(match.group(1)) >= len(opener)
                and not line[match.end():].strip(" \t")):
            opener = None
    return inside, (start if opener is not None else None)


def code_spans(line):
    """The (start, end) spans of the inline code spans of line, found in linear time.

    A span opens on a run of backticks and closes on the next run of exactly as many backticks;
    a run with no such closer on the line is plain text, and the scan goes on after it. closer
    holds, for each run, the index of the next run of the same length, found in 1 pass from the
    end of the line.
    """
    runs = [match.span() for match in BACKTICKS.finditer(line)]
    closer = [None] * len(runs)
    later = {}
    for index in range(len(runs) - 1, -1, -1):
        width = runs[index][1] - runs[index][0]
        closer[index] = later.get(width)
        later[width] = index
    spans = []
    index = 0
    while index < len(runs):
        if closer[index] is None:
            index += 1
        else:
            spans.append((runs[index][0], runs[closer[index]][1]))
            index = closer[index] + 1
    return spans


def masked(line, spans):
    """line with each character of each (start, end) span written as MASK_CHAR."""
    chars = list(line)
    for start, end in spans:
        chars[start:end] = MASK_CHAR * (end - start)
    return "".join(chars)


def mask(line):
    """line with each inline code span, then each URL and double-quoted text, masked."""
    line = masked(line, code_spans(line))
    for pattern in MASKS:
        line = masked(line, [match.span() for match in pattern.finditer(line)])
    return line


def excess_is_url(line):
    """Whether every character of line past the width limit lies in 1 URL."""
    return any(match.start() <= WIDTH and match.end() >= len(line)
               for match in URL.finditer(line))


def check_text(report, prefix, text, squash, scan):
    """Report the defects of 1 text; squash adds the width and revision-id checks."""
    if blank(text):
        report.defect(prefix, ": the text is empty")
        return
    lines = text.split("\n")
    fence, unclosed = fenced(lines)
    if unclosed is not None:
        report.defect(prefix, ":{0}: the code fence opened on line {0} is never closed".format(
            unclosed + 1))
    prose = ["" if index in fence else mask(line) for index, line in enumerate(lines)]
    rel = prefix + ".md"
    hits = scan(rel, "\n".join(prose))
    for hit in hits:
        report.defect(prefix, hit[len(rel):])
    for number, line in enumerate(prose, 1):
        for name, dash in DASHES:
            if dash in line:
                report.defect(prefix, ":{}: {}: {}".format(number, name, line.strip()))
        for match in ISE.finditer(line):
            report.defect(prefix, ":{}: an -ise spelling: {}".format(number, match.group(0)))
    width_applies = squash
    revision_applies = squash
    if width_applies:
        for number, line in enumerate(lines, 1):
            exempt = number - 1 in fence or excess_is_url(line)
            if len(line) > WIDTH and not exempt:
                report.defect(prefix, ":{}: {} characters, over {}: {}".format(
                    number, len(line), WIDTH, line))
    if revision_applies:
        for number, raw in enumerate(lines, 1):
            for match in REVISION.finditer(raw):
                report.defect(prefix, ":{}: a revision id: {}".format(number, match.group(0)))


def check_squash(report, text, number, scan):
    """Report the defects of a squash message, then its subject binding.

    When number is None, the note that the binding is not checked is printed, for a blank text
    too; when number is known, the subject of a text that is not blank is checked against it.
    """
    check_text(report, "squash", text, True, scan)
    if number is None:
        report.note("pr-text:", " subject binding not checked")
        return
    if blank(text):
        return
    subject = text.split("\n", 1)[0]
    suffix = " (#{})".format(number)
    if not subject.endswith(suffix):
        report.defect("squash", ':1: the subject does not end with "{}": {}'.format(
            suffix, subject))


def bounded_number(digits):
    """int(digits), or None when digits holds more than MAX_DIGITS digits."""
    if len(digits) > MAX_DIGITS:
        return None
    return int(digits)


def number_from_name(path):
    """The number in a path that ends .github/squash/<number>.txt, or None."""
    try:
        parts = Path(path).absolute().parts
    except OSError as error:
        raise Unreadable("squash file {}: the working directory cannot be read: {}".format(
            path, error.strerror or describe(error))) from error
    if parts[-3:-1] == (".github", "squash") and SQUASH_NAME.fullmatch(parts[-1]):
        return bounded_number(parts[-1][:-len(".txt")])
    return None


def parse(argv):
    """(mode, path, number) from the arguments; raises Usage on anything else."""
    if not argv:
        raise Usage("no mode given")
    options = {}
    rest = list(argv)
    while rest:
        flag = rest.pop(0)
        if flag not in ("--event", "--description", "--squash", "--number"):
            raise Usage("unknown argument {}".format(flag))
        if flag in options or not rest:
            raise Usage("{} needs 1 value and is given once".format(flag))
        options[flag] = rest.pop(0)
    modes = [flag for flag in ("--event", "--description", "--squash") if flag in options]
    if len(modes) != 1:
        raise Usage("give exactly 1 of --event, --description and --squash")
    number = None
    if "--number" in options:
        if modes[0] != "--squash":
            raise Usage("--number applies to --squash only")
        if not re.fullmatch(r"[1-9][0-9]*", options["--number"]):
            raise Usage("--number takes a positive integer")
        number = bounded_number(options["--number"])
        if number is None:
            raise Usage("--number takes at most {} digits".format(MAX_DIGITS))
    return modes[0], options[modes[0]], number


def main(argv):
    """Run the gate on the arguments and return its exit status."""
    report = Report()
    try:
        mode, path, given_number = parse(argv)
        scan = load_scan()
        if mode == "--event":
            number, body = read_event(path)
            check_text(report, "description", body, False, scan)
            squash_path = SQUASH_DIR / "{}.txt".format(number)
            check_squash(report, read_utf8(squash_path, "squash file"), number, scan)
        elif mode == "--description":
            check_text(report, "description", read_utf8(path, "description file"), False, scan)
        else:
            number = given_number if given_number is not None else number_from_name(path)
            check_squash(report, read_utf8(path, "squash file"), number, scan)
        status = EXIT_DEFECT if report.count else 0
    except Usage as error:
        report.note("pr-text:", " {}; {}".format(describe(error, named=False), USAGE))
        return EXIT_USAGE
    except Unreadable as error:
        report.note("unreadable:", " {}".format(describe(error, named=False)))
        status = EXIT_UNREADABLE
    except BaseException as error:
        # A scan of the lint, or a hit it returns, that raises SystemExit or KeyboardInterrupt
        # is caught here, as load_scan() catches a lint that does so while it loads, so it
        # cannot end the gate with no report. describe() keeps an error whose message raises
        # from escaping this handler. Lint code that ends the process itself, as with os._exit,
        # or writes to its standard output is outside the precondition of the exit contract.
        report.note("unreadable:", " the gate stopped on an unexpected error: {}".format(
            describe(error)))
        status = EXIT_UNREADABLE
    report.note("pr-text:", " {} defect(s)".format(report.count))
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
