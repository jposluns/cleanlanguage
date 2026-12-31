#!/usr/bin/env python3
"""Tests for tools/skill-release-date.py, the strict Released-line extractor.

A ``Released: YYYY-MM-DD`` meta line stands directly after the
``Version:`` line of the skill and its portable renderings. Every gate reads
it through one extractor, so these tests pin that extractor grammar: the
first line carrying the key is authoritative, the value is a real calendar
date, the line sits directly after the first ``Version:`` line, a duplicate
is rejected (also behind Markdown markers or invisible format characters),
absence (exit 3) is distinct from malformed (exit 1), and an internal error
of the extractor has its own exit (6), distinct from an unreadable input (4).
They also pin the one function that interprets a release ``published_at``
value, that the portable-text builder carries the line into the generated
rendering, that its ``--check`` mode compares the generated files as
bytes and that it leaves out the text on automatic updates and the line
of the skill that points to it, and the ``--json`` mode the live checksum gate runs as a
separate child: its exact replies, its bad requests (exit 2), its internal
error (exit 6), and its agreement with the functions and the other modes,
including the ops parse_date, publish_window and confirm_published
and the refused outcome that the shell callers reach through
tools/skill-release-date-client.py.

The tests run offline and touch only throwaway directories.
"""

from __future__ import annotations

import datetime
import hashlib
import html
import importlib.util
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
EXTRACTOR = REPO / "tools" / "skill-release-date.py"
SKILL = REPO / "cleanlanguage" / "skills" / "cleanlanguage" / "SKILL.md"

spec = importlib.util.spec_from_file_location("skill_release_date", EXTRACTOR)
srd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(srd)

HEAD = "# Clean Language\n\n"
VERSION = "Version: 1.0.15  \n"
RELEASED = "Released: 2026-11-15  \n"
TAIL = "Author: Jeff Posluns  \nLicence: Apache-2.0\n\nBody text.\n"
VALID = HEAD + VERSION + RELEASED + TAIL

# Stale copies of the key that the duplicate rule must still see.
DECORATED = (
    ("bold", "**Released:** 2026-11-01"),
    ("bold key", "**Released**: 2026-11-01"),
    ("underscore emphasis", "__Released:__ 2026-11-01"),
    ("dash bullet", "- Released: 2026-11-01"),
    ("star bullet", "* Released: 2026-11-01"),
    ("plus bullet", "+ Released: 2026-11-01"),
    ("ordered list", "1. Released: 2026-11-01"),
    ("ordered list with a parenthesis", "2) Released: 2026-11-01"),
    ("block quote", "> Released: 2026-11-01"),
    ("quoted bold bullet", "> - **Released:** 2026-11-01"),
    ("heading", "## Released: 2026-11-01"),
    ("tab", "\tReleased: 2026-11-01"),
    ("no-break space", "\u00a0Released: 2026-11-01"),
    ("zero-width space", "\u200bReleased: 2026-11-01"),
    ("byte order mark", "\ufeffReleased: 2026-11-01"),
    ("word joiner", "\u2060Released: 2026-11-01"),
    ("bidirectional control", "\u202aReleased: 2026-11-01"),
    ("soft hyphen inside the key", "Rele\u00adased: 2026-11-01"),
    # A table row, a bracket, and the full-width colon.
    ("table row", "| Released: 2026-11-01 |"),
    ("bold table cell", "| **Released:** 2026-11-01 |"),
    ("second table cell", "| | Released: 2026-11-01 |"),
    ("bracket", "[Released: 2026-11-01]"),
    ("full-width colon", "Released\uff1a 2026-11-01"),
    ("table row with a full-width colon", "| Released\uff1a2026-11-01 |"),
    # Emphasis markers and blanks after the word, a leading form feed or
    # ideographic space, and a list number of 0.
    ("underscore emphasis after the key", "__Released__: 2026-11-01"),
    ("space before the colon", "Released : 2026-11-01"),
    ("tab before the colon", "Released\t: 2026-11-01"),
    ("form feed", "\x0cReleased: 2026-11-01"),
    ("ideographic space", "\u3000Released: 2026-11-01"),
    ("ordered list from zero", "0. Released: 2026-11-01"),
)

# Every character the leading \s of the key pattern matches, other than the
# newline that ends a line.
LEADING_WHITESPACE = (
    "\t", "\x0b", "\x0c", "\r", "\x1c", "\x1d", "\x1e", "\x1f", " ", "\x85", "\xa0", "\u1680",
    "\u2000", "\u2001", "\u2002", "\u2003", "\u2004", "\u2005", "\u2006", "\u2007", "\u2008", "\u2009",
    "\u200a", "\u2028", "\u2029", "\u202f", "\u205f", "\u3000",
)

# Decorations outside the rule, which the docstring states are not detected.
# A list marker with no number, a list number of another script's digits, and
# a no-break space before the colon are outside it too, as the key pattern
# takes only ASCII digits and only spaces, tabs and emphasis markers between
# the word and the colon.
UNDETECTED = (
    ("inline code", "`Released: 2026-11-01`"),
    ("HTML tag", "<b>Released:</b> 2026-11-01"),
    ("a parenthesis with no number", ") Released: 2026-11-01"),
    ("a dot with no number", ". Released: 2026-11-01"),
    ("a list number of non-ASCII digits", "\u0661. Released: 2026-11-01"),
    ("a no-break space before the colon", "Released\u00a0: 2026-11-01"),
    # A colon other than the 2 the rule names, and an angle bracket before
    # the word.
    ("a small colon", "Released\ufe55 2026-11-01"),
    ("an angle bracket", "<Released: 2026-11-01"),
)

# Runs the real extractor as a script with its input decoding made to crash,
# to observe the exit code of an internal error.
CRASH_RUNNER = (
    "import io, runpy, sys\n"
    "def crash(*args, **kwargs):\n"
    "    raise RuntimeError(\"injected internal error\")\n"
    "io.TextIOWrapper = crash\n"
    "sys.argv = sys.argv[1:]\n"
    "runpy.run_path(sys.argv[0], run_name=\"__main__\")\n"
)

# Runs the real extractor in --json mode with the function named by
# its first argument (a target of the form below) made to raise the built-in
# exception named by its second argument, and the request on stdin, to
# observe the exit code and the empty stdout of an internal error. Arguments
# after the extractor's path replace --json, so a CLI mode can be compared
# with --json. The message names the Python function that made the failing
# call and carries the positional and keyword arguments of the call, so a
# test can tell where the exception rose and with which arguments. A test
# reads them only from the error that the extractor prints, so it checks
# the arguments of no other call of the patched target, such as a call
# whose error the extractor catches and drops; and a call on a constant
# picked by the input can still pass. The runner and
# the lines the tests expect live in 1 file, so a runner replaced with a
# hardcoded line per target could forge them; that residual is inherent to
# a self-contained test. _strptime is imported
# before the patch because its import calls time.strftime, so a patched
# time.strftime is not reached by that import; the publish_window cases
# check that it fails inside publish_window_problem. A target is
# module.attribute or module.Class.method only, with a top-level module: a
# target in a dotted module, such as os.path.isfile or
# xml.dom.minidom.parseString, fails in the runner. A module.Class.method
# target replaces that class in its module with a subclass whose method
# raises, because a method of a built-in class such as datetime.date cannot
# be set on the class itself.
JSON_CRASH_RUNNER = (
    "import _strptime, builtins, importlib, runpy, sys\n"
    "kind = getattr(builtins, sys.argv[2])\n"
    "def crash(*args, **kwargs):\n"
    "    raise kind(f\"injected internal error in {sys._getframe(1).f_code.co_name}"
    " from args={args!r} kwargs={kwargs!r}\")\n"
    "module, *owner, name = sys.argv[1].split(\".\")\n"
    "home = importlib.import_module(module)\n"
    "if owner:\n"
    "    (cls_name,) = owner\n"
    "    cls = getattr(home, cls_name)\n"
    "    setattr(home, cls_name, type(cls.__name__, (cls,), {name: staticmethod(crash)}))\n"
    "else:\n"
    "    setattr(home, name, crash)\n"
    "sys.argv = [sys.argv[3], *(sys.argv[4:] or [\"--json\"])]\n"
    "runpy.run_path(sys.argv[0], run_name=\"__main__\")\n"
)

# Runs the real extractor the way an interpreter without the integer digit
# limit runs it (Python 3.9 before 3.9.14, 3.10 before 3.10.7): int()
# converts a digit run of any length, and sys has neither
# get_int_max_str_digits nor set_int_max_str_digits. Arguments after the
# extractor's path are its own.
NO_LIMIT_RUNNER = (
    "import runpy, sys\n"
    "if hasattr(sys, \"set_int_max_str_digits\"):\n"
    "    sys.set_int_max_str_digits(0)\n"
    "    del sys.get_int_max_str_digits, sys.set_int_max_str_digits\n"
    "sys.argv = sys.argv[1:]\n"
    "runpy.run_path(sys.argv[0], run_name=\"__main__\")\n"
)

# The exact usage line of the extractor, --json included.
USAGE_LINE = (
    "skill-release-date: usage: skill-release-date [FILE|-] | --baseline | --requires-date VERSION"
    " | --check-date YYYY-MM-DD | --published-day PUBLISHED_AT"
    " | --publish-window YYYY-MM-DD NOW | --confirm-published YYYY-MM-DD PUBLISHED_AT | --json\n"
)


def request(op: str, arg: str | None = None, **fields) -> bytes:
    """Encode a --json request, as the gate does; ``fields`` are the named
    keys of a two-value request."""
    body = {"op": op} if arg is None else {"op": op, "arg": arg}
    body.update(fields)
    return json.dumps(body, ensure_ascii=True).encode("ascii")


def raw_request(op: str, arg: str) -> bytes:
    """Encode a --json request as raw UTF-8 JSON, with no escapes for the
    characters outside ASCII."""
    return json.dumps({"op": op, "arg": arg}, ensure_ascii=False).encode("utf-8")


def parse_error(data: bytes) -> str:
    """The text of the error the standard library raises for a request that
    is not a UTF-8 JSON value."""
    try:
        json.loads(data.decode("utf-8"))
    except ValueError as error:
        return str(error)
    raise AssertionError(f"the request parses: {data[:40]!r}")


def reply_bytes(reply: dict) -> str:
    """The exact stdout of a delivered reply."""
    return json.dumps(reply, ensure_ascii=True, sort_keys=True) + "\n"


def run(data: bytes | None = None, *args: str, stdin: bool = False):
    """Run the extractor CLI. With ``data`` and no ``stdin``, write it to a file
    and pass the path; with ``stdin``, pipe it in. Returns (code, out, err)."""
    cmd = [sys.executable, "-I", str(EXTRACTOR), *args]
    if data is None:
        proc = subprocess.run(cmd, capture_output=True)
    elif stdin:
        proc = subprocess.run(cmd, input=data, capture_output=True)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "SKILL.md"
            path.write_bytes(data)
            proc = subprocess.run([*cmd, str(path)], capture_output=True)
    return proc.returncode, proc.stdout.decode("utf-8", "replace"), proc.stderr.decode("utf-8", "replace")


class ExtractorCliTest(unittest.TestCase):
    def assertAccepts(self, text: str | bytes, expected: str = "2026-11-15", stdin: bool = False):
        data = text.encode("utf-8") if isinstance(text, str) else text
        code, out, err = run(data, stdin=stdin)
        self.assertEqual(code, 0, err)
        self.assertEqual(out, expected + "\n")

    def assertRejects(self, text: str | bytes, fragment: str, code_expected: int = 1):
        data = text.encode("utf-8") if isinstance(text, str) else text
        code, out, err = run(data)
        self.assertEqual(code, code_expected, f"out={out!r} err={err!r}")
        self.assertEqual(out, "")
        self.assertIn(fragment, err)

    def test_valid_line_is_read(self):
        self.assertAccepts(VALID)

    def test_valid_line_is_read_from_stdin(self):
        self.assertAccepts(VALID, stdin=True)

    def test_no_trailing_spaces_is_read(self):
        # The hand-maintained renderings carry no Markdown hard break.
        self.assertAccepts(HEAD + "Version: 1.0.15\nReleased: 2026-11-15\n" + TAIL)

    def test_a_dash_reads_stdin(self):
        # "-" names standard input, as the module docstring states, never a
        # usage error.
        self.assertEqual(run(VALID.encode("utf-8"), "-", stdin=True), (0, "2026-11-15\n", ""))
        self.assertEqual(
            run((HEAD + VERSION + TAIL).encode("utf-8"), "-", stdin=True),
            (3, "", "skill-release-date: no Released: line found\n"),
        )

    def test_the_input_is_read_as_given_never_stripped(self):
        # A file and stdin are read whole and decoded as
        # Path.read_text(encoding="utf-8") reads them, never stripped and
        # with no byte order mark removed, so a blank line before the content
        # keeps the line numbers, a form feed at the very end stays in the
        # last line, and a byte order mark before the Version line keeps it
        # from being one.
        last = "Released: 2026-11-15\x0c"
        for label, text, expected in (
            ("a blank first line", "\n" + VALID + "Released: 2026-11-16\n",
             "more than one Released line (lines 5, 10)"),
            ("a form feed at the end", HEAD + VERSION + last,
             f"the first Released line is not a bare YYYY-MM-DD date: {last!r}"),
            ("a byte order mark before the Version line", "\ufeffVersion: 1.0.15\nReleased: 2026-11-15\n",
             "a Released line is present but there is no Version: line"),
        ):
            for stdin in (False, True):
                with self.subTest(label, stdin=stdin):
                    self.assertEqual(
                        run(text.encode("utf-8"), stdin=stdin), (1, "", f"skill-release-date: {expected}\n")
                    )

    def test_an_argument_with_one_leading_dash_is_a_file(self):
        # Only an argument that starts with "--" is an option, so any other
        # argument, one that starts with a single "-" included, names a file.
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "-SKILL.md").write_text(VALID, encoding="utf-8")
            proc = subprocess.run([sys.executable, "-I", str(EXTRACTOR), "-SKILL.md"], cwd=tmp, capture_output=True)
            self.assertEqual((proc.returncode, proc.stdout, proc.stderr), (0, b"2026-11-15\n", b""))
            proc = subprocess.run([sys.executable, "-I", str(EXTRACTOR), "-x"], cwd=tmp, capture_output=True)
        self.assertEqual((proc.returncode, proc.stdout), (4, b""), proc.stderr)
        self.assertTrue(proc.stderr.startswith(b"skill-release-date: could not read -x: "), proc.stderr)

    def test_absent_line_exits_3(self):
        self.assertRejects(HEAD + VERSION + TAIL, "no Released: line found", 3)

    def test_tail_carries_the_skill_licence_line(self):
        # TAIL copies the licence line of the real SKILL.md, less the URL in
        # parentheses that ends it, so it follows a change to the licence.
        skill = [line for line in SKILL.read_text(encoding="utf-8").splitlines() if line.startswith("Licence: ")]
        self.assertEqual(len(skill), 1, skill)
        self.assertEqual([line for line in TAIL.splitlines() if line.startswith("Licence: ")],
                         [skill[0].split(" (", 1)[0]])

    def test_real_skill_at_or_below_baseline_reads_absent_or_valid(self):
        # The real SKILL.md is either the undated baseline (exit 3) or a dated
        # later version (exit 0); it is never malformed.
        code, _out, err = run(SKILL.read_bytes())
        self.assertIn(code, (0, 3), err)

    def test_malformed_first_line_is_not_skipped(self):
        text = HEAD + VERSION + "Released: soon\n" + TAIL + "Released: 2026-11-15\n"
        self.assertRejects(text, "first Released line is not a bare YYYY-MM-DD")

    def test_impossible_calendar_date_is_rejected(self):
        self.assertRejects(HEAD + VERSION + "Released: 2026-02-30\n" + TAIL, "not a real calendar date")

    def test_line_not_directly_after_version_is_rejected(self):
        text = HEAD + VERSION + "Author: Jeff Posluns  \n" + RELEASED + "Licence: x\n"
        self.assertRejects(text, "not the line directly after")

    def test_line_before_version_is_rejected(self):
        text = HEAD + RELEASED + VERSION + TAIL
        self.assertRejects(text, "not the line directly after")

    def test_released_without_version_is_rejected(self):
        self.assertRejects(HEAD + RELEASED + TAIL, "there is no Version: line")

    def test_duplicate_line_is_rejected(self):
        self.assertRejects(VALID + "Released: 2026-11-15\n", "more than one Released line")

    def test_decorated_duplicate_lines_are_rejected(self):
        # A stale copy behind Markdown markers or format characters is still
        # a second Released line.
        for label, line in DECORATED:
            with self.subTest(label):
                self.assertRejects(VALID + line + "\n", "more than one Released line")

    def test_decorated_first_line_is_malformed_not_skipped(self):
        for label, line in DECORATED:
            with self.subTest(label):
                self.assertRejects(HEAD + line + "\n" + VERSION + RELEASED + TAIL, "not spelled exactly")

    def test_decorations_outside_the_rule_are_not_detected(self):
        # The residual the module docstring states, pinned so the claim and
        # the behaviour cannot drift apart.
        for label, line in UNDETECTED:
            with self.subTest(label):
                self.assertAccepts(VALID + line + "\n")

    def test_internal_error_exits_6_not_4(self):
        # An internal failure is not an unreadable input.
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "SKILL.md"
            path.write_text(VALID, encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, "-I", "-c", CRASH_RUNNER, str(EXTRACTOR), str(path)],
                capture_output=True, text=True,
            )
        self.assertEqual(proc.returncode, 6, proc.stderr)
        self.assertIn("internal error", proc.stderr)
        self.assertIn("injected internal error", proc.stderr)

    def test_misspelt_key_is_malformed_not_absent(self):
        self.assertRejects(HEAD + VERSION + "released: 2026-11-15\n" + TAIL, "not spelled exactly")
        self.assertRejects(HEAD + VERSION + "  Released: 2026-11-15\n" + TAIL, "not spelled exactly")
        self.assertRejects(HEAD + VERSION + "Released : 2026-11-15\n" + TAIL, "not spelled exactly")

    def test_trailing_non_blank_space_is_rejected(self):
        # Only spaces and tabs may follow the date; a no-break space or a
        # form feed is trailing text.
        for space in ("\u00a0", "\x0c"):
            with self.subTest(space=space):
                self.assertRejects(HEAD + VERSION + "Released: 2026-11-15" + space + "\n" + TAIL,
                                   "is not a bare YYYY-MM-DD date")

    def test_trailing_text_is_rejected(self):
        self.assertRejects(HEAD + VERSION + "Released: 2026-11-15 (draft)\n" + TAIL, "not a bare YYYY-MM-DD")

    def test_other_date_forms_are_rejected(self):
        for value in ("15 November 2026", "2026-11-5", "2026/11/15", "20261115", "2026-11-15T00:00:00Z"):
            with self.subTest(value):
                self.assertRejects(HEAD + VERSION + f"Released: {value}\n" + TAIL, "not a bare YYYY-MM-DD")

    def test_non_ascii_digits_are_rejected(self):
        self.assertRejects(HEAD + VERSION + "Released: 2026-11-\uff11\uff15\n" + TAIL, "not a bare YYYY-MM-DD")

    def test_crlf_line_endings_are_read(self):
        self.assertAccepts(VALID.replace("\n", "\r\n"))

    def test_lone_cr_line_endings_are_read(self):
        self.assertAccepts(VALID.replace("\n", "\r"))

    def test_nul_in_the_line_is_rejected(self):
        self.assertRejects(HEAD + VERSION + "Released: 2026-11-15\x00\n" + TAIL, "not a bare YYYY-MM-DD")

    def test_invalid_utf8_is_rejected(self):
        self.assertRejects(VALID.encode("utf-8") + b"\xff\n", "not valid UTF-8")

    def test_large_valid_input_on_stdin_reads_whole(self):
        big = VALID + "<!-- " + ("x" * 200000) + " -->\n"
        self.assertAccepts(big, stdin=True)

    def test_usage_errors_exit_2(self):
        code, _out, err = run(None, "a", "b")
        self.assertEqual(code, 2, err)
        code, _out, err = run(None, "--nonsense")
        self.assertEqual(code, 2, err)

    def test_baseline_is_printed(self):
        code, out, err = run(None, "--baseline")
        self.assertEqual((code, out), (0, "1.0.14\n"), err)

    def test_check_date(self):
        self.assertEqual(run(None, "--check-date", "2026-11-15")[:2], (0, "2026-11-15\n"))
        for value in ("2026-02-30", "2026-11-15 ", "2026-1-15", "", "today"):
            with self.subTest(value):
                self.assertEqual(run(None, "--check-date", value)[0], 1)
        # A month or day of 1 digit fails the date form itself, before any
        # calendar check.
        for value in ("2026-11-5", "2026-1-15"):
            with self.subTest(value):
                self.assertEqual(
                    run(None, "--check-date", value),
                    (1, "", f"skill-release-date: not a bare YYYY-MM-DD date: {value!r}\n"),
                )

    def test_released_beside_a_malformed_version_line_is_rejected(self):
        # The Version line value is validated before the placement rule. A
        # no-break space is not a blank.
        for version in ("Version: draft", "Version: 1.0", "Version: 1.0.15 beta", "Version:\u00a01.0.15"):
            with self.subTest(version):
                self.assertRejects(HEAD + version + "\n" + RELEASED + TAIL, "is not a bare X.Y.Z version")
        self.assertRejects(HEAD + "Version: draft\nAuthor: x\n" + RELEASED, "is not a bare X.Y.Z version")

    def test_unreadable_input_exits_4(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, err = run(None, tmp)
        self.assertEqual((code, out), (4, ""), err)
        self.assertIn("could not read", err)

    def test_requires_date(self):
        # One numeric baseline rule for every caller.
        for version, answer in (
            ("1.0.9", "optional"), ("1.0.14", "optional"), ("1.00.14", "optional"),
            ("1.0.15", "required"), ("1.0.100", "required"), ("1.1.0", "required"),
        ):
            with self.subTest(version):
                self.assertEqual(run(None, "--requires-date", version)[:2], (0, answer + "\n"))
        for value in ("1.0", "v1.0.15", ""):
            with self.subTest(value):
                self.assertEqual(run(None, "--requires-date", value)[0], 1)
        # An empty part is malformed (exit 1), never an internal error.
        for value in ("1.0.", "1..15", ".0.15"):
            with self.subTest(value):
                self.assertEqual(
                    run(None, "--requires-date", value),
                    (1, "", f"skill-release-date: not a bare X.Y.Z version: {value!r}\n"),
                )

    def test_publish_window(self):
        # Same UTC day with at least 10 minutes left passes; anything else is
        # refused with exit 5, and a malformed value is exit 1.
        for now in ("2026-11-15T00:00:00Z", "2026-11-15T12:00:00Z", "2026-11-15T23:50:00Z"):
            with self.subTest(now):
                self.assertEqual(run(None, "--publish-window", "2026-11-15", now)[:2], (0, "2026-11-15\n"))
        for now, fragment in (
            ("2026-11-15T23:50:01Z", "only 599 seconds remain"),
            ("2026-11-15T23:59:59Z", "only 1 second remains in"),
            ("2026-11-15T23:59:58Z", "only 2 seconds remain in"),
            ("2026-11-16T00:00:05Z", "the UTC day is now 2026-11-16"),
            ("2026-11-14T12:00:00Z", "the UTC day is now 2026-11-14"),
        ):
            with self.subTest(now):
                code, out, err = run(None, "--publish-window", "2026-11-15", now)
                self.assertEqual((code, out), (5, ""), err)
                self.assertIn(fragment, err)
                self.assertNotIn(" 1 seconds", err)
        for args in (("2026-11-15", "2026-11-15T12:00:00"), ("2026-02-30", "2026-11-15T12:00:00Z")):
            with self.subTest(args):
                self.assertEqual(run(None, "--publish-window", *args)[0], 1)
        self.assertEqual(run(None, "--publish-window", "2026-11-15")[0], 2)

    def test_publish_window_on_the_last_representable_day(self):
        # The margin is counted without building the next date, so
        # 9999-12-31, the last day a date can name, answers like any other
        # day instead of failing as an internal error.
        self.assertEqual(srd.PUBLISH_MARGIN_SECONDS, 600)
        day = "9999-12-31"
        self.assertEqual(run(None, "--publish-window", day, "9999-12-31T12:00:00Z"), (0, day + "\n", ""))
        message = (
            "refusing to start publishing: only 300 seconds remain in the UTC day 9999-12-31 "
            "(9999-12-31T23:55:00Z); publishing is refused within 10 minutes of UTC midnight, "
            "so the release cannot land on a later day than its Released line names"
        )
        self.assertEqual(
            run(None, "--publish-window", day, "9999-12-31T23:55:00Z"), (5, "", f"skill-release-date: {message}\n")
        )
        code, out, err = run(None, "--publish-window", day, "9999-12-31T23:59:59Z")
        self.assertEqual((code, out), (5, ""), err)
        self.assertIn("only 1 second remains in", err)
        for now, outcome in (
            ("9999-12-31T12:00:00Z", {"outcome": "value", "value": day}),
            ("9999-12-31T23:55:00Z", {"outcome": "refused", "message": message}),
        ):
            with self.subTest(json=now):
                self.assertEqual(
                    run(request("publish_window", expected=day, now=now), "--json", stdin=True),
                    (0, reply_bytes({"op": "publish_window", **outcome}), ""),
                )

    def test_a_version_part_past_the_integer_digit_limit_is_malformed(self):
        # A part with more digits than int() converts is malformed
        # (exit 1, a malformed reply), never an internal error, and a part at
        # the limit still compares. The child runs under the default limit,
        # 4300 digits.
        over = "9" * 4301
        for label, version in (("major", f"{over}.0.0"), ("minor", f"1.{over}.0"), ("patch", f"1.0.{over}")):
            with self.subTest(label):
                message = f"a part of the version has more than 4300 digits: {version!r}"
                self.assertEqual(run(None, "--requires-date", version), (1, "", f"skill-release-date: {message}\n"))
                self.assertEqual(
                    run(request("requires_release_date", version), "--json", stdin=True),
                    (0, reply_bytes({"op": "requires_release_date", "outcome": "malformed", "message": message}), ""),
                )
        for label, version, answer in (
            ("major, 4300 nines", "9" * 4300 + ".0.0", "required"),
            ("minor, 4300 zeros", "1." + "0" * 4300 + ".14", "optional"),
            ("patch, 4300 nines", "1.0." + "9" * 4300, "required"),
        ):
            with self.subTest(label):
                self.assertEqual(run(None, "--requires-date", version), (0, answer + "\n", ""))
                self.assertEqual(
                    run(request("requires_release_date", version), "--json", stdin=True),
                    (0, reply_bytes({"op": "requires_release_date", "outcome": "value", "value": answer == "required"}), ""),
                )

    def test_a_child_started_with_a_lower_digit_limit_reports_a_longer_part_as_malformed(self):
        # A child started with a lower limit, here 640, reports a
        # part longer than that limit as malformed, under --requires-date and
        # under --json, and a part of that length still compares.
        def run_lowered(*args: str, data: bytes = b""):
            proc = subprocess.run(
                [sys.executable, "-I", "-X", "int_max_str_digits=640", str(EXTRACTOR), *args],
                input=data, capture_output=True,
            )
            return proc.returncode, proc.stdout.decode("utf-8", "replace"), proc.stderr.decode("utf-8", "replace")

        version = "1.0." + "9" * 641
        message = f"a part of the version has more than 640 digits: {version!r}"
        self.assertEqual(run_lowered("--requires-date", version), (1, "", f"skill-release-date: {message}\n"))
        self.assertEqual(
            run_lowered("--json", data=request("requires_release_date", version)),
            (0, reply_bytes({"op": "requires_release_date", "outcome": "malformed", "message": message}), ""),
        )
        self.assertEqual(run_lowered("--requires-date", "1.0." + "9" * 640), (0, "required\n", ""))

    def test_an_interpreter_without_the_digit_limit_compares_a_long_part(self):
        # The client supports Python 3.9 and later and runs the extractor with
        # its own interpreter, which may predate the limit and so have no
        # sys.get_int_max_str_digits. There int() converts a part of any
        # length, so a 5000-digit part compares as a value, never exit 6.
        def run_unlimited(*args: str, data: bytes = b""):
            proc = subprocess.run(
                [sys.executable, "-I", "-c", NO_LIMIT_RUNNER, str(EXTRACTOR), *args],
                input=data, capture_output=True,
            )
            return proc.returncode, proc.stdout.decode("utf-8", "replace"), proc.stderr.decode("utf-8", "replace")

        for label, version, answer in (
            ("major, 5000 nines", "9" * 5000 + ".0.0", "required"),
            ("minor, 5000 zeros", "1." + "0" * 5000 + ".14", "optional"),
            ("patch, 5000 nines", "1.0." + "9" * 5000, "required"),
        ):
            with self.subTest(label):
                self.assertEqual(run_unlimited("--requires-date", version), (0, answer + "\n", ""))
                self.assertEqual(
                    run_unlimited("--json", data=request("requires_release_date", version)),
                    (0, reply_bytes({"op": "requires_release_date", "outcome": "value", "value": answer == "required"}), ""),
                )

    def test_confirm_published(self):
        self.assertEqual(
            run(None, "--confirm-published", "2026-11-15", "2026-11-15T23:59:59Z")[:2], (0, "2026-11-15\n")
        )
        code, out, err = run(None, "--confirm-published", "2026-11-15", "2026-11-16T00:00:02Z")
        self.assertEqual((code, out), (5, ""), err)
        self.assertIn("published on 2026-11-16", err)
        self.assertIn("names 2026-11-15", err)
        for value in ("null", "", "2026-11-15"):
            with self.subTest(value):
                self.assertEqual(run(None, "--confirm-published", "2026-11-15", value)[0], 1)

    def test_published_day(self):
        self.assertEqual(run(None, "--published-day", "2026-11-15T23:59:59Z")[:2], (0, "2026-11-15\n"))
        for value in (
            "null", "", "2026-11-15", "2026-11-15T09:30:00+00:00", "2026-11-15T09:30:00.123Z",
            "2026-02-30T09:30:00Z", "2026-11-15T25:00:00Z", "2026-11-15T09:30:00Z\n",
        ):
            with self.subTest(value):
                self.assertEqual(run(None, "--published-day", value)[0], 1)
        # An instant with no Z fails the instant form itself.
        value = "2026-11-15T09:30:00"
        self.assertEqual(
            run(None, "--published-day", value),
            (1, "", f"skill-release-date: published_at is not a YYYY-MM-DDTHH:MM:SSZ instant: {value!r}\n"),
        )


class FunctionTest(unittest.TestCase):
    def test_baseline_constant(self):
        self.assertEqual(srd.BASELINE_VERSION, "1.0.14")

    def test_internal_error_exit_constant(self):
        self.assertEqual(srd.INTERNAL_ERROR_EXIT, 6)

    def test_publish_margin_constant(self):
        # Every control constant is pinned at its shipped value.
        self.assertEqual(srd.PUBLISH_MARGIN_SECONDS, 600)

    def test_json_ops_constant(self):
        self.assertEqual(
            srd.JSON_OPS,
            ("extract", "requires_release_date", "release_day_from_published_at", "baseline",
             "parse_date", "publish_window", "confirm_published"),
        )
        self.assertEqual(
            srd.JSON_REQUEST_KEYS,
            {
                "extract": ("arg",),
                "requires_release_date": ("arg",),
                "release_day_from_published_at": ("arg",),
                "baseline": (),
                "parse_date": ("arg",),
                "publish_window": ("expected", "now"),
                "confirm_published": ("expected", "published_at"),
            },
        )

    def test_requires_release_date_sorts_numerically(self):
        self.assertFalse(srd.requires_release_date("1.0.14"))
        self.assertFalse(srd.requires_release_date("1.00.14"))
        self.assertFalse(srd.requires_release_date("1.0.9"))
        self.assertFalse(srd.requires_release_date("0.99.99"))
        self.assertTrue(srd.requires_release_date("1.0.15"))
        self.assertTrue(srd.requires_release_date("1.0.100"))
        self.assertTrue(srd.requires_release_date("1.1.0"))
        self.assertTrue(srd.requires_release_date("2.0.0"))

    def test_requires_release_date_rejects_a_malformed_version(self):
        for value in ("1.0", "1.0.15 ", "v1.0.15", ""):
            with self.subTest(value):
                with self.assertRaises(srd.Malformed):
                    srd.requires_release_date(value)

    def test_version_key_reads_the_digit_limit_at_run_time(self):
        # The limit in force when a version is compared decides, and
        # 0 means no limit, so a part of any length then compares.
        self.addCleanup(sys.set_int_max_str_digits, sys.get_int_max_str_digits())
        sys.set_int_max_str_digits(640)
        version = "1.0." + "9" * 641
        with self.assertRaises(srd.Malformed) as caught:
            srd.version_key(version)
        self.assertEqual(str(caught.exception), f"a part of the version has more than 640 digits: {version!r}")
        self.assertTrue(srd.requires_release_date("1.0." + "9" * 640))
        sys.set_int_max_str_digits(0)
        self.assertTrue(srd.requires_release_date("1.0." + "9" * 5000))

    def test_the_margin_agrees_with_the_next_midnight_on_ordinary_days(self):
        # Counting the margin from the time of day gives the verdict
        # that counting to the next UTC midnight gives, and in each refusal
        # the same count, on sampled instants of days that have a next day.
        # The seed is fixed, so every run checks the same instants.
        rng = random.Random(99)
        first = datetime.date(1, 1, 1).toordinal()
        last = datetime.date(9999, 12, 30).toordinal()
        days = [datetime.date(1, 1, 1), datetime.date(2024, 2, 29), datetime.date(2026, 11, 15),
                datetime.date(9999, 12, 30)]
        days += [datetime.date.fromordinal(rng.randint(first, last)) for _ in range(200)]
        edges = (0, 1, 85799, 85800, 85801, 86398, 86399)
        checked = 0
        for day in days:
            for second in (*edges, *(rng.randrange(86400) for _ in range(10))):
                now_text = f"{day.isoformat()}T{second // 3600:02d}:{second // 60 % 60:02d}:{second % 60:02d}Z"
                now = srd.parse_instant(now_text, "the current instant")
                midnight = datetime.datetime.combine(
                    day + datetime.timedelta(days=1), datetime.time(0), tzinfo=datetime.timezone.utc
                )
                old = int((midnight - now).total_seconds())
                problem = srd.publish_window_problem(day.isoformat(), now)
                if old >= srd.PUBLISH_MARGIN_SECONDS:
                    self.assertIsNone(problem, now_text)
                else:
                    left = "1 second remains" if old == 1 else f"{old} seconds remain"
                    self.assertIsNotNone(problem, now_text)
                    self.assertTrue(
                        problem.startswith(f"only {left} in the UTC day {day.isoformat()} ({now_text}); "), problem
                    )
                checked += 1
        self.assertEqual(checked, 204 * 17)

    def test_extract_matches_the_cli(self):
        self.assertEqual(srd.extract(VALID), "2026-11-15")
        self.assertIsNone(srd.extract(HEAD + VERSION + TAIL))
        with self.assertRaises(srd.Malformed):
            srd.extract(VALID + "Released: 2026-11-16\n")
        # The --json mode agrees with the function and with the other
        # modes, message text included.
        duplicate = VALID + "Released: 2026-11-16\n"
        for label, text, outcome in (
            ("a day", VALID, {"outcome": "value", "value": "2026-11-15"}),
            ("no line", HEAD + VERSION + TAIL, {"outcome": "absent"}),
            ("a duplicate line", duplicate, None),
        ):
            with self.subTest(label):
                code, out, err = run(request("extract", text), "--json", stdin=True)
                self.assertEqual(code, 0, err)
                reply = json.loads(out)
                if outcome is None:
                    with self.assertRaises(srd.Malformed) as caught:
                        srd.extract(text)
                    outcome = {"outcome": "malformed", "message": str(caught.exception)}
                self.assertEqual(reply, {"op": "extract", **outcome})
                cli_code, cli_out, cli_err = run(text.encode("utf-8"))
                if reply["outcome"] == "value":
                    self.assertEqual((cli_code, cli_out), (0, reply["value"] + "\n"), cli_err)
                elif reply["outcome"] == "absent":
                    self.assertEqual(cli_code, 3, cli_err)
                else:
                    self.assertEqual((cli_code, cli_err), (1, f"skill-release-date: {reply['message']}\n"))
        for value in ("2026-11-15T00:00:00Z", "null"):
            with self.subTest(published_at=value):
                code, out, err = run(request("release_day_from_published_at", value), "--json", stdin=True)
                self.assertEqual(code, 0, err)
                reply = json.loads(out)
                cli_code, cli_out, cli_err = run(None, "--published-day", value)
                if reply["outcome"] == "value":
                    self.assertEqual((cli_code, cli_out), (0, reply["value"] + "\n"), cli_err)
                else:
                    self.assertEqual(reply["outcome"], "malformed")
                    self.assertEqual((cli_code, cli_err), (1, f"skill-release-date: {reply['message']}\n"))

    def test_published_day_function(self):
        self.assertEqual(srd.release_day_from_published_at("2026-11-15T00:00:00Z"), "2026-11-15")
        for value in (None, "null", "2026-11-15T00:00:00"):
            with self.subTest(value):
                with self.assertRaises(srd.Malformed):
                    srd.release_day_from_published_at(value)


class JsonModeTest(unittest.TestCase):
    """The --json mode, through the real CLI."""

    def malformed_text(self, function, *args):
        with self.assertRaises(srd.Malformed) as caught:
            function(*args)
        return str(caught.exception)

    def test_every_reply_shape_is_exact(self):
        duplicate = VALID + "Released: 2026-11-16\n"
        rows = (
            ("extract a day", "extract", VALID,
             {"op": "extract", "outcome": "value", "value": "2026-11-15"}),
            ("extract with no line", "extract", HEAD + VERSION + TAIL, {"op": "extract", "outcome": "absent"}),
            ("extract a malformed line", "extract", duplicate,
             {"op": "extract", "outcome": "malformed", "message": self.malformed_text(srd.extract, duplicate)}),
            ("requires_release_date above the baseline", "requires_release_date", "1.0.15",
             {"op": "requires_release_date", "outcome": "value", "value": True}),
            ("requires_release_date at the baseline", "requires_release_date", "1.0.14",
             {"op": "requires_release_date", "outcome": "value", "value": False}),
            ("requires_release_date not a bare version", "requires_release_date", "1.0",
             {"op": "requires_release_date", "outcome": "malformed",
              "message": self.malformed_text(srd.requires_release_date, "1.0")}),
            ("release_day_from_published_at a day", "release_day_from_published_at", "2026-11-15T23:59:59Z",
             {"op": "release_day_from_published_at", "outcome": "value", "value": "2026-11-15"}),
            ("release_day_from_published_at unusable", "release_day_from_published_at", "null",
             {"op": "release_day_from_published_at", "outcome": "malformed",
              "message": self.malformed_text(srd.release_day_from_published_at, "null")}),
            ("baseline", "baseline", None, {"op": "baseline", "outcome": "value", "value": "1.0.14"}),
        )
        for label, op, arg, reply in rows:
            with self.subTest(label):
                code, out, err = run(request(op, arg), "--json", stdin=True)
                self.assertEqual(code, 0, err)
                self.assertEqual(out, reply_bytes(reply))
                self.assertEqual(err, "")

    def test_text_crosses_the_request_exactly(self):
        # A NUL, a line separator, a byte order mark, and a character outside
        # the basic plane reach the extractor exactly, so the reply equals the
        # function called directly, message text included.
        for label, text in (
            ("NUL in the line", HEAD + VERSION + "Released: 2026-11-15\x00\n" + TAIL),
            ("line separator in a key-like line", VALID + "\u2028Released: 2026-11-01\n"),
            ("byte order mark in a key-like line", VALID + "\ufeffReleased: 2026-11-01\n"),
            ("text outside the basic plane", VALID + "\U0001f600\n"),
            ("carriage returns left in the text", VALID.replace("\n", "\r\n")),
            # A malformed line that keeps a printable character outside ASCII
            # in its message, so the reply must escape it.
            ("full-width colon in the first key-like line", HEAD + VERSION + "Released\uff1a 2026-11-15\n" + TAIL),
            ("accented letter in the first Released line", HEAD + VERSION + "Released: 2026-11-15 \u00e9\n" + TAIL),
            # A request far larger than one pipe buffer is read whole.
            ("content larger than 64 KiB", VALID + ("x" * 100 + "\n") * 1000 + "Released: 2026-11-01\n"),
        ):
            with self.subTest(label):
                try:
                    value = srd.extract(text)
                except srd.Malformed as error:
                    expected = {"op": "extract", "outcome": "malformed", "message": str(error)}
                else:
                    if value is None:
                        expected = {"op": "extract", "outcome": "absent"}
                    else:
                        expected = {"op": "extract", "outcome": "value", "value": value}
                for encoding, data in (("ASCII", request("extract", text)), ("raw UTF-8", raw_request("extract", text))):
                    with self.subTest(encoding):
                        code, out, err = run(data, "--json", stdin=True)
                        self.assertEqual(code, 0, err)
                        self.assertEqual(out, reply_bytes(expected))
                        self.assertEqual(err, "")

    def test_bad_requests_exit_2_with_nothing_on_stdout(self):
        # Each bad request exits 2 with nothing on stdout and exactly one
        # line on stderr. A request that is not a UTF-8 JSON value names the
        # error the standard library gives for it; every other line is exact.
        prefix = "skill-release-date: --json: "
        not_json = prefix + "the request is not a UTF-8 JSON value: "
        for label, data, expected in (
            ("empty stdin", b"", None),
            ("invalid UTF-8", b"\xff", None),
            ("not JSON", b"not json", None),
            ("invalid UTF-8 inside a JSON string", b'{"op": "extract", "arg": "\xff"}', None),
            ("an encoded surrogate inside a JSON string", b'{"op": "extract", "arg": "\xed\xa0\x80"}', None),
            ("a byte order mark before the request", b"\xef\xbb\xbf" + request("baseline"), None),
            ("a UTF-16 request", '{"op": "baseline"}'.encode("utf-16"), None),
            # The request is parsed as sent, never stripped, so a vertical
            # tab or a form feed, which JSON does not count as whitespace,
            # makes it no JSON value; and an empty object names no op.
            ("a request wrapped in vertical tabs", b"\x0b" + request("baseline") + b"\x0b", None),
            ("a request wrapped in form feeds", b"\x0c" + request("baseline") + b"\x0c", None),
            # A single such character on either side alone is enough.
            ("a request followed by a vertical tab", request("baseline") + b"\x0b", None),
            ("a request followed by a form feed", request("baseline") + b"\x0c", None),
            ("a request behind a vertical tab", b"\x0b" + request("baseline"), None),
            ("a request behind a form feed", b"\x0c" + request("baseline"), None),
            ("an empty object", b"{}", "the request names no known op: None"),
            ("a list", b"[]", "the request is not a JSON object"),
            ("a string", b"\"extract\"", "the request is not a JSON object"),
            ("unknown op", request("nope", "x"), "the request names no known op: 'nope'"),
            ("op another function of the module", request("parse_instant", "2026-11-15"),
             "the request names no known op: 'parse_instant'"),
            ("op the main function", request("main", "x"), "the request names no known op: 'main'"),
            ("op in another case", request("Extract", "x"), "the request names no known op: 'Extract'"),
            ("op with a trailing space", request("baseline "), "the request names no known op: 'baseline '"),
            ("op not a string", b'{"op": 5, "arg": "x"}', "the request names no known op: 5"),
            ("op a list", b'{"op": ["extract"], "arg": "x"}', "the request names no known op: ['extract']"),
            ("extra key", b'{"op": "extract", "arg": "x", "extra": 1}',
             "a request for extract has exactly the keys arg, op"),
            ("missing arg", b'{"op": "extract"}', "a request for extract has exactly the keys arg, op"),
            ("missing arg for requires_release_date", b'{"op": "requires_release_date"}',
             "a request for requires_release_date has exactly the keys arg, op"),
            ("extra key for release_day_from_published_at",
             b'{"op": "release_day_from_published_at", "arg": "x", "extra": 1}',
             "a request for release_day_from_published_at has exactly the keys arg, op"),
            ("missing op", b'{"arg": "x"}', "the request names no known op: None"),
            ("arg not a string", b'{"op": "extract", "arg": 5}', "the arg of a request for extract is not a string"),
            ("arg a list", b'{"op": "requires_release_date", "arg": ["1.0.15"]}',
             "the arg of a request for requires_release_date is not a string"),
            ("arg null", b'{"op": "release_day_from_published_at", "arg": null}',
             "the arg of a request for release_day_from_published_at is not a string"),
            ("arg given for baseline", b'{"op": "baseline", "arg": "x"}', "a request for baseline has exactly the keys op"),
            # The ops with named keys take exactly those keys, each a
            # string, checked in the order JSON_REQUEST_KEYS names them.
            ("arg given for publish_window", request("publish_window", "x"),
             "a request for publish_window has exactly the keys expected, now, op"),
            ("now missing for publish_window", request("publish_window", expected="2026-11-15"),
             "a request for publish_window has exactly the keys expected, now, op"),
            ("arg beside expected and now", request("publish_window", "x", expected="2026-11-15", now="x"),
             "a request for publish_window has exactly the keys expected, now, op"),
            ("expected not a string", b'{"op": "publish_window", "expected": 5, "now": "x"}',
             "the expected of a request for publish_window is not a string"),
            ("now not a string", b'{"op": "publish_window", "expected": "2026-11-15", "now": null}',
             "the now of a request for publish_window is not a string"),
            ("both not strings, expected named first", b'{"op": "confirm_published", "published_at": 1, "expected": 2}',
             "the expected of a request for confirm_published is not a string"),
            ("published_at not a string", b'{"op": "confirm_published", "expected": "2026-11-15", "published_at": []}',
             "the published_at of a request for confirm_published is not a string"),
            ("now given for confirm_published",
             request("confirm_published", expected="2026-11-15", now="2026-11-15T12:00:00Z"),
             "a request for confirm_published has exactly the keys expected, op, published_at"),
            ("expected given for parse_date", request("parse_date", expected="2026-11-15"),
             "a request for parse_date has exactly the keys arg, op"),
            ("arg not a string for parse_date", b'{"op": "parse_date", "arg": 20261115}',
             "the arg of a request for parse_date is not a string"),
        ):
            with self.subTest(label):
                code, out, err = run(data, "--json", stdin=True)
                self.assertEqual((code, out), (2, ""), err)
                if expected is None:
                    self.assertEqual(err, not_json + parse_error(data) + "\n")
                else:
                    self.assertEqual(err, prefix + expected + "\n")
        with self.subTest("nesting too deep to parse"):
            code, out, err = run(b"[" * 100000, "--json", stdin=True)
            self.assertEqual((code, out), (2, ""), err)
            # The error text depends on the depth of the interpreter stack,
            # so only its presence on the one line is pinned.
            self.assertTrue(err.startswith(not_json), err)
            self.assertTrue(err.endswith("\n"), err)
            self.assertEqual(err.count("\n"), 1, err)
            self.assertGreater(len(err), len(not_json) + 1, err)
        with self.subTest("--json with another argument"):
            code, out, err = run(request("baseline"), "--json", "extra", stdin=True)
            self.assertEqual((code, out, err), (2, "", USAGE_LINE))

    def test_internal_error_exits_6_with_nothing_on_stdout(self):
        # An internal error while the request is parsed, or inside the op
        # itself, is never a reply: exit 6 and an empty stdout. Malformed
        # subclasses ValueError, so a ValueError that is not a Malformed is an
        # internal error too; a Malformed catch that grew to ValueError, or to
        # Exception, would fail here. carried is text the real input puts
        # into the arguments of the patched call:
        # json.loads gets the decoded request, and the first
        # unicodedata.category call gets the first character of the content.
        # Each row looks for it in stderr, so the arguments of a call whose
        # error the extractor does not print there are not checked.
        # The 2 json.loads rows carry different requests, and the second
        # pins the whole positional tuple and the empty keyword arguments,
        # where the first looks for its request anywhere in stderr.
        # Each extract row leads its content with its own marker character,
        # fixed and distinct per row (a tilde, then a caret), so the 2 rows
        # look for different arguments. The printed line is the repr
        # of the exception, which escapes
        # a single quote when the message also holds a double quote, and a
        # backslash always. The marker holds no quote and no backslash of
        # its own; the 2 json.loads requests hold no single quote and no
        # backslash, and their double quotes survive, since a double quote in
        # the message makes the repr delimit with a single quote and leave
        # every double quote alone; the second json.loads row writes the
        # single quotes around its request escaped, as that repr prints
        # them. The category calls
        # run inside a generator expression, so the frame the message names
        # there is <genexpr>, not looks_like_key; a tightening to exact
        # frame names has to allow for that.
        for label, target, kind, data, carried in (
            ("while the request is parsed", "json.loads", "RuntimeError", request("baseline"),
             request("baseline").decode("ascii")),
            ("while another request is parsed", "json.loads", "RuntimeError", request("parse_date", "2026-11-15"),
             "from args=(\\'" + request("parse_date", "2026-11-15").decode("ascii") + "\\',) kwargs={}"),
            ("inside extract", "unicodedata.category", "RuntimeError", request("extract", "~" + VALID),
             "from args=('~',)"),
            ("a ValueError inside extract", "unicodedata.category", "ValueError", request("extract", "^" + VALID),
             "from args=('^',)"),
        ):
            with self.subTest(label):
                proc = subprocess.run(
                    [sys.executable, "-I", "-c", JSON_CRASH_RUNNER, target, kind, str(EXTRACTOR)],
                    input=data, capture_output=True,
                )
                self.assertEqual(proc.returncode, 6, proc.stderr)
                self.assertEqual(proc.stdout, b"")
                err = proc.stderr.decode("utf-8")
                self.assertIn(f"internal error: {kind}(", err)
                self.assertIn("injected internal error", err)
                self.assertIn("from args=(", err)
                self.assertIn(carried, err)

    def test_an_internal_error_in_requires_date_matches_json_mode(self):
        # sys.get_int_max_str_digits, which the extractor calls only
        # in version_key, is made to raise a ValueError and then a
        # RuntimeError. --requires-date exits 6 with nothing on stdout and
        # the internal-error line, which names version_key; the
        # requires_release_date op under --json gives the same exit, the same
        # line and no reply. A Malformed catch that grew to ValueError, in
        # either mode, fails the ValueError case.
        version = "1.0.14"
        for kind in ("ValueError", "RuntimeError"):
            with self.subTest(kind):
                results = []
                for args, data in (
                    (("--requires-date", version), b""),
                    (("--json",), request("requires_release_date", version)),
                ):
                    proc = subprocess.run(
                        [sys.executable, "-I", "-c", JSON_CRASH_RUNNER, "sys.get_int_max_str_digits", kind,
                         str(EXTRACTOR), *args],
                        input=data, capture_output=True,
                    )
                    results.append((proc.returncode, proc.stdout, proc.stderr))
                line = (f"skill-release-date: internal error: "
                        f"{kind}('injected internal error in version_key from args=() kwargs={{}}')\n")
                self.assertEqual(results[0], (6, b"", line.encode("ascii")))
                self.assertEqual(results[1], results[0])

    def test_an_op_with_no_branch_is_an_internal_error(self):
        # Each op in JSON_OPS is answered by its own branch, so an op added
        # to JSON_OPS without one exits 6 with nothing on stdout, never
        # answered as another op. A copy of the extractor with such an op
        # added to JSON_OPS, just before its __main__ guard, shows it; the
        # argument is one release_day_from_published_at would answer.
        guard = '\nif __name__ == "__main__":\n'
        source = EXTRACTOR.read_text(encoding="utf-8")
        self.assertEqual(source.count(guard), 1)
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "skill-release-date.py"
            copy.write_text(
                source.replace(
                    guard,
                    '\nJSON_REQUEST_KEYS["unrouted"] = ("arg",)\nJSON_OPS = JSON_OPS + ("unrouted",)\n' + guard,
                    1,
                ),
                encoding="utf-8",
            )
            proc = subprocess.run(
                [sys.executable, "-I", str(copy), "--json"],
                input=request("unrouted", "2026-11-15T23:59:59Z"), capture_output=True,
            )
        self.assertEqual((proc.returncode, proc.stdout), (6, b""), proc.stderr)
        self.assertEqual(
            proc.stderr,
            b"skill-release-date: internal error: RuntimeError(\"--json: no branch answers the op 'unrouted'\")\n",
        )

    def refusal_text(self, function, *args):
        with self.assertRaises(srd.Refused) as caught:
            function(*args)
        return str(caught.exception)

    def test_the_ops_of_the_shell_callers_reply_exactly_and_agree_with_the_cli(self):
        # parse_date, publish_window and confirm_published answer as
        # --check-date, --publish-window and --confirm-published do: a value
        # is what the CLI prints with exit 0, a malformed reply carries the
        # message the CLI prints with exit 1, and a refused reply carries the
        # message the CLI prints with exit 5. The refusal texts are built
        # once, so the two modes cannot drift.
        window = srd.publish_window_verdict
        confirm = srd.confirm_published_verdict
        rows = (
            ("parse_date a day", "parse_date", {"arg": "2026-11-15"},
             ("--check-date", "2026-11-15"), {"outcome": "value", "value": "2026-11-15"}),
            ("parse_date an impossible day", "parse_date", {"arg": "2026-02-30"},
             ("--check-date", "2026-02-30"),
             {"outcome": "malformed", "message": self.malformed_text(srd.parse_date, "2026-02-30")}),
            ("parse_date not a day", "parse_date", {"arg": "15 November 2026"},
             ("--check-date", "15 November 2026"),
             {"outcome": "malformed", "message": self.malformed_text(srd.parse_date, "15 November 2026")}),
            ("publish_window inside the day", "publish_window",
             {"expected": "2026-11-15", "now": "2026-11-15T12:00:00Z"},
             ("--publish-window", "2026-11-15", "2026-11-15T12:00:00Z"),
             {"outcome": "value", "value": "2026-11-15"}),
            ("publish_window a malformed day", "publish_window",
             {"expected": "soon", "now": "2026-11-15T12:00:00Z"},
             ("--publish-window", "soon", "2026-11-15T12:00:00Z"),
             {"outcome": "malformed", "message": self.malformed_text(window, "soon", "2026-11-15T12:00:00Z")}),
            ("publish_window a malformed instant", "publish_window",
             {"expected": "2026-11-15", "now": "2026-11-15 12:00"},
             ("--publish-window", "2026-11-15", "2026-11-15 12:00"),
             {"outcome": "malformed", "message": self.malformed_text(window, "2026-11-15", "2026-11-15 12:00")}),
            ("publish_window too close to midnight", "publish_window",
             {"expected": "2026-11-15", "now": "2026-11-15T23:55:00Z"},
             ("--publish-window", "2026-11-15", "2026-11-15T23:55:00Z"),
             {"outcome": "refused", "message": self.refusal_text(window, "2026-11-15", "2026-11-15T23:55:00Z")}),
            ("publish_window another day", "publish_window",
             {"expected": "2026-11-15", "now": "2026-11-16T00:00:01Z"},
             ("--publish-window", "2026-11-15", "2026-11-16T00:00:01Z"),
             {"outcome": "refused", "message": self.refusal_text(window, "2026-11-15", "2026-11-16T00:00:01Z")}),
            ("confirm_published the same day", "confirm_published",
             {"expected": "2026-11-15", "published_at": "2026-11-15T23:59:59Z"},
             ("--confirm-published", "2026-11-15", "2026-11-15T23:59:59Z"),
             {"outcome": "value", "value": "2026-11-15"}),
            ("confirm_published a null published_at", "confirm_published",
             {"expected": "2026-11-15", "published_at": "null"},
             ("--confirm-published", "2026-11-15", "null"),
             {"outcome": "malformed", "message": self.malformed_text(confirm, "2026-11-15", "null")}),
            ("confirm_published another day", "confirm_published",
             {"expected": "2026-11-15", "published_at": "2026-11-16T00:00:02Z"},
             ("--confirm-published", "2026-11-15", "2026-11-16T00:00:02Z"),
             {"outcome": "refused", "message": self.refusal_text(confirm, "2026-11-15", "2026-11-16T00:00:02Z")}),
        )
        for label, op, fields, cli, outcome in rows:
            with self.subTest(label):
                code, out, err = run(request(op, **fields), "--json", stdin=True)
                self.assertEqual((code, err), (0, ""))
                self.assertEqual(out, reply_bytes({"op": op, **outcome}))
                cli_code, cli_out, cli_err = run(None, *cli)
                if outcome["outcome"] == "value":
                    self.assertEqual((cli_code, cli_out, cli_err), (0, outcome["value"] + "\n", ""))
                else:
                    expected_code = 5 if outcome["outcome"] == "refused" else 1
                    self.assertEqual(
                        (cli_code, cli_out, cli_err),
                        (expected_code, "", f"skill-release-date: {outcome['message']}\n"),
                    )
        # The refusal texts, pinned once so a change to either is seen.
        self.assertEqual(
            self.refusal_text(confirm, "2026-11-15", "2026-11-16T00:00:02Z"),
            "the release was published on 2026-11-16 (UTC; published_at 2026-11-16T00:00:02Z), "
            "but its Released line names 2026-11-15",
        )
        self.assertTrue(
            self.refusal_text(window, "2026-11-15", "2026-11-15T23:55:00Z").startswith(
                "refusing to start publishing: only 300 seconds remain in the UTC day 2026-11-15"
            )
        )

    def test_refused_is_a_reply_of_the_two_day_checks_only(self):
        # No other op ever replies refused; each, given input it
        # cannot accept, replies malformed.
        for op, arg in (
            ("extract", HEAD + VERSION + "Released: soon\n" + TAIL),
            ("requires_release_date", "1.0"),
            ("release_day_from_published_at", "null"),
            ("parse_date", "2026-13-01"),
        ):
            with self.subTest(op):
                code, out, err = run(request(op, arg), "--json", stdin=True)
                self.assertEqual(code, 0, err)
                self.assertEqual(json.loads(out)["outcome"], "malformed")
        code, out, err = run(request("baseline"), "--json", stdin=True)
        self.assertEqual((code, json.loads(out)["outcome"]), (0, "value"), err)

    def test_an_internal_error_in_an_op_of_the_shell_callers_exits_6(self):
        # As for the other ops, an Exception other than Malformed or Refused
        # inside parse_date, publish_window or confirm_published is never a
        # reply. Each case names the function making the failing call, and
        # the runner's message must name it. parse_date fails its
        # datetime.date.fromisoformat call, and confirm_published fails the
        # datetime.datetime.strptime call inside parse_instant. The
        # publish_window cases fail time.strftime, which formats the instant
        # in a refusal, so the Exception rises inside
        # publish_window_problem, after parse_instant. parse_date and
        # parse_instant read a ValueError from these calls as bad input, so
        # only RuntimeError is injected there, and a catch in either that
        # grew to RuntimeError would answer malformed and fail here. The
        # parse_date and confirm_published cases rely on those 2 calls: a
        # parse_date or parse_instant rewritten to check its input without
        # its call, even correctly, never meets the injected error, so the
        # extractor exits 0 with a reply and the case fails here. A rewrite
        # that validates the real input itself but keeps a call to the
        # patched target on a constant in the same function still meets the
        # error, so each case pins the whole stderr line by equality,
        # rebuilt here from the fixtures exactly as the runner builds it:
        # the exception type, the frame, every argument of the patched call
        # (the format strings included) and the absence of any other text
        # on the 1 line. Each of the 3 targets has rows with 2 different
        # inputs, whose expected lines differ, so an extractor that prints
        # the same line for both fails a row. The arguments of a call whose
        # error is not the one printed are not checked. The expected
        # argument tuples: the day parse_date
        # passes to fromisoformat; the instant and the format string
        # parse_instant passes to strptime; and the format string and the
        # struct_time that reach time.strftime when publish_window_problem
        # formats the instant in a refusal, each struct_time written out
        # below as literal fields (both instants fall on a Sunday, day
        # 319 of 2026, and the instant of the extractor has the zone
        # datetime.timezone.utc, whose dst() is None, so its tm_isdst is
        # -1), never
        # built with the extractor: an expectation computed by
        # parse_instant would follow a parse_instant whose instant drifts,
        # so the drifted struct_time would pass these rows. When a
        # rewrite makes no call that this runner can fail, as when
        # parse_date checks the date with only int() and str.split, keeping
        # the case needs a runner change or a different design.
        day = "2026-11-15"
        now = "2026-11-15T23:55:00Z"
        published_at = "2026-11-15T12:00:00Z"
        instant_format = "%Y-%m-%dT%H:%M:%SZ"
        now_fields = time.struct_time((2026, 11, 15, 23, 55, 0, 6, 319, -1))
        for label, target, kind, data, where, call_args in (
            ("parse_date", "datetime.date.fromisoformat", "RuntimeError",
             request("parse_date", day), "parse_date", (day,)),
            ("parse_date, another day", "datetime.date.fromisoformat", "RuntimeError",
             request("parse_date", "2026-11-16"), "parse_date", ("2026-11-16",)),
            ("publish_window", "time.strftime", "RuntimeError",
             request("publish_window", expected=day, now=now),
             "publish_window_problem", (instant_format, now_fields)),
            ("publish_window, a ValueError", "time.strftime", "ValueError",
             request("publish_window", expected=day, now=now),
             "publish_window_problem", (instant_format, now_fields)),
            ("publish_window, another instant", "time.strftime", "RuntimeError",
             request("publish_window", expected=day, now="2026-11-15T23:56:00Z"),
             "publish_window_problem", (instant_format, time.struct_time((2026, 11, 15, 23, 56, 0, 6, 319, -1)))),
            ("confirm_published", "datetime.datetime.strptime", "RuntimeError",
             request("confirm_published", expected=day, published_at=published_at),
             "parse_instant", (published_at, instant_format)),
            ("confirm_published, another instant", "datetime.datetime.strptime", "RuntimeError",
             request("confirm_published", expected=day, published_at=now),
             "parse_instant", (now, instant_format)),
        ):
            with self.subTest(label):
                proc = subprocess.run(
                    [sys.executable, "-I", "-c", JSON_CRASH_RUNNER, target, kind, str(EXTRACTOR)],
                    input=data, capture_output=True,
                )
                self.assertEqual(proc.returncode, 6, proc.stderr)
                self.assertEqual(proc.stdout, b"")
                err = proc.stderr.decode("utf-8")
                message = f"injected internal error in {where} from args={call_args!r} kwargs={{}}"
                self.assertEqual(err, f"skill-release-date: internal error: {kind}({message!r})\n")


class PatternPinTest(unittest.TestCase):
    """Every character class, width and anchor of every pattern of the
    extractor is pinned by inputs that the shipped pattern and a pattern with
    that part changed answer differently, with the exact message where one is
    given. The digits of every pattern are ASCII digits only, so a digit of
    another script fails the pattern itself; each part has its exact width;
    and the blanks of the Released and Version line patterns are spaces and
    tabs only, so a no-break space, a form feed or a vertical tab is not
    one."""

    def malformed(self, function, value):
        with self.assertRaises(srd.Malformed) as caught:
            function(value)
        return str(caught.exception)

    def test_a_list_number_of_any_width_marks_a_key_like_line(self):
        # RELEASED_KEY_LIKE: an ordered-list number has one or more digits,
        # so a stale copy behind "10." is still a second Released line.
        for line in ("10. Released: 2025-01-01", "10) Released: 2025-01-01", "123. Released: 2025-01-01"):
            with self.subTest(line):
                text = VALID + line + "\n"
                self.assertEqual(self.malformed(srd.extract, text), "more than one Released line (lines 4, 9)")
                self.assertEqual(
                    run(text.encode("utf-8")), (1, "", "skill-release-date: more than one Released line (lines 4, 9)\n")
                )

    def test_every_unicode_whitespace_may_lead_a_key_like_line(self):
        # The leading blanks of the key pattern are every character \s
        # matches, so a stale copy behind any one of them is still a second
        # Released line, and a first key-like line behind one is malformed.
        # The list is checked against every code point, so it cannot miss
        # one. A file or stdin read ends a line at a carriage return, which
        # reaches extract only through --json, so it is checked through the
        # function alone.
        self.assertEqual(
            LEADING_WHITESPACE,
            tuple(ch for ch in map(chr, range(sys.maxunicode + 1)) if ch != "\n" and re.fullmatch(r"\s", ch)),
        )
        for space in LEADING_WHITESPACE:
            with self.subTest(space=space):
                text = VALID + space + "Released: 2025-01-01\n"
                self.assertEqual(self.malformed(srd.extract, text), "more than one Released line (lines 4, 9)")
                line = space + "Released: 2025-01-01"
                self.assertEqual(
                    self.malformed(srd.extract, HEAD + line + "\n" + VERSION + RELEASED + TAIL),
                    f"the first Released line is not spelled exactly Released: {line!r}",
                )
                if space != "\r":
                    self.assertEqual(
                        run(text.encode("utf-8")),
                        (1, "", "skill-release-date: more than one Released line (lines 4, 9)\n"),
                    )

    def test_each_leading_marker_and_each_mark_before_the_colon_is_key_like(self):
        # Each leading Markdown marker, alone and with no blank after it, and
        # each blank and emphasis marker between the word and the colon,
        # alone and in a run, marks a key-like line, in any case and with
        # either colon.
        for line in (
            ">Released: 2025-01-01", "#Released: 2025-01-01", "*Released: 2025-01-01", "_Released: 2025-01-01",
            "+Released: 2025-01-01", "|Released: 2025-01-01", "[Released: 2025-01-01", "-Released: 2025-01-01",
            "0.Released: 2025-01-01", "9)Released: 2025-01-01", "> - 12. [**Released:** 2025-01-01",
            "Released : 2025-01-01", "Released\t: 2025-01-01", "Released*: 2025-01-01", "Released_: 2025-01-01",
            "Released \t*_ : 2025-01-01", "RELEASED: 2025-01-01", "rElEaSeD\uff1a 2025-01-01",
        ):
            with self.subTest(line):
                self.assertEqual(
                    self.malformed(srd.extract, VALID + line + "\n"), "more than one Released line (lines 4, 9)"
                )
        line = "Released\t: 2025-01-01"
        self.assertEqual(
            run((VALID + line + "\n").encode("utf-8")),
            (1, "", "skill-release-date: more than one Released line (lines 4, 9)\n"),
        )

    def test_every_character_that_folds_onto_a_letter_of_the_key_is_key_like(self):
        # The key word matches in any case, and re.IGNORECASE also folds a
        # character outside ASCII onto a letter of it: the long s (U+017F)
        # onto s, the only one, as the list, checked against every code
        # point, states. A stale copy written with it is still a second
        # Released line, and a first key-like line written with it is
        # malformed.
        letters = re.compile("[adelrs]", re.IGNORECASE)
        self.assertEqual(
            tuple(
                ch for ch in map(chr, range(sys.maxunicode + 1)) if ch not in "adelrsADELRS" and letters.fullmatch(ch)
            ),
            ("\u017f",),
        )
        for index, letter in enumerate("Released"):
            if not re.fullmatch(letter, "\u017f", re.IGNORECASE):
                continue
            word = "Released"[:index] + "\u017f" + "Released"[index + 1:]
            line = word + ": 2025-01-01"
            with self.subTest(line):
                self.assertEqual(line, "Relea\u017fed: 2025-01-01")
                text = VALID + line + "\n"
                self.assertEqual(self.malformed(srd.extract, text), "more than one Released line (lines 4, 9)")
                self.assertEqual(
                    run(text.encode("utf-8")), (1, "", "skill-release-date: more than one Released line (lines 4, 9)\n")
                )
                self.assertEqual(
                    self.malformed(srd.extract, HEAD + line + "\n" + VERSION + RELEASED + TAIL),
                    f"the first Released line is not spelled exactly Released: {line!r}",
                )

    def test_the_duplicate_message_names_one_based_line_numbers(self):
        self.assertEqual(
            self.malformed(srd.extract, VALID + "Released: 2026-11-16\n"), "more than one Released line (lines 4, 9)"
        )
        self.assertEqual(
            self.malformed(srd.extract, VALID + "x\nReleased: 2026-11-16\n> Released: 2026-11-17\n"),
            "more than one Released line (lines 4, 10, 11)",
        )

    def test_the_released_line_takes_any_run_of_spaces_and_tabs_only(self):
        # RELEASED_LINE: any run of spaces and tabs, none included, after the
        # colon and after the date.
        for line in (
            "Released:2026-11-15", "Released:\t2026-11-15", "Released:  2026-11-15", "Released: \t 2026-11-15",
            "Released: 2026-11-15\t", "Released: 2026-11-15 \t ",
        ):
            with self.subTest(line):
                self.assertEqual(srd.extract(HEAD + VERSION + line + "\n" + TAIL), "2026-11-15")
        for line in (
            "Released:\u00a02026-11-15", "Released:\x0c2026-11-15", "Released:\x0b2026-11-15",
            "Released: \u00a02026-11-15", "Released: 2026-11-15\x0b",
        ):
            with self.subTest(line):
                self.assertEqual(
                    self.malformed(srd.extract, HEAD + VERSION + line + "\n" + TAIL),
                    f"the first Released line is not a bare YYYY-MM-DD date: {line!r}",
                )
        line = "Released:\u00a02026-11-15"
        self.assertEqual(
            run((HEAD + VERSION + line + "\n" + TAIL).encode("utf-8")),
            (1, "", f"skill-release-date: the first Released line is not a bare YYYY-MM-DD date: {line!r}\n"),
        )

    def test_the_released_date_is_four_two_and_two_ascii_digits(self):
        # RELEASED_LINE: the date has exactly 4, 2 and 2 ASCII digits joined
        # by hyphens, so any other date fails the line pattern itself, with
        # its own message, before the date is checked on its own.
        for value in (
            "02026-11-15", "202-11-15", "2026-011-15", "2026-1-15", "2026-11-015", "2026-11-5",
            "\u0662\u0660\u0662\u0666-11-15", "2026-\u0661\u0661-15", "2026-11-\u0661\u0665",
            "2026/11/15", "2026-11/15", "2026.11.15",
            # No hyphen, or 1.
            "20261115", "2026-1115", "202611-15",
        ):
            line = "Released: " + value
            with self.subTest(value):
                self.assertEqual(
                    self.malformed(srd.extract, HEAD + VERSION + line + "\n" + TAIL),
                    f"the first Released line is not a bare YYYY-MM-DD date: {line!r}",
                )

    def test_a_bare_date_is_four_two_and_two_ascii_digits(self):
        # DATE_FORM: the whole value, exactly 4, 2 and 2 ASCII digits joined
        # by hyphens, so any other value fails the form, never the calendar.
        for value in (
            "02026-11-15", "202-11-15", "2026-011-15", "2026-11-015",
            "\u0662\u0660\u0662\u0666-11-15", "2026-\u0661\u0661-15", "2026-11-\u0661\u0665",
            "2026/11/15", "2026-11/15", "2026-11-15 ", " 2026-11-15", "2026-11-15\n",
            "20261115", "2026-1115", "202611-15",
        ):
            with self.subTest(value):
                self.assertEqual(self.malformed(srd.parse_date, value), f"not a bare YYYY-MM-DD date: {value!r}")
        self.assertEqual(
            run(None, "--check-date", "02026-11-15"),
            (1, "", "skill-release-date: not a bare YYYY-MM-DD date: '02026-11-15'\n"),
        )
        # A date with no hyphen or 1 hyphen fails the form, so
        # date.fromisoformat, which takes the basic form 20261115, never sees
        # it, in every mode that takes a bare date.
        for value in ("20261115", "2026-1115", "202611-15"):
            message = f"skill-release-date: not a bare YYYY-MM-DD date: {value!r}\n"
            for args in (
                ("--check-date", value), ("--confirm-published", value, "2026-11-15T09:30:00Z"),
                ("--publish-window", value, "2026-11-15T09:30:00Z"),
            ):
                with self.subTest(args):
                    self.assertEqual(run(None, *args), (1, "", message))

    def test_a_bare_version_is_three_runs_of_ascii_digits(self):
        # BARE_VERSION: each part one or more ASCII digits, joined by dots.
        for value in (
            "\u0661.0.15", "1.\u0660.15", "1.0.\u0661\u0665", "\uff11.0.15", "1x0x15", "1x0.15", "1.0x15",
            " 1.0.15", "1.0.15\n",
        ):
            with self.subTest(value):
                self.assertEqual(
                    self.malformed(srd.requires_release_date, value), f"not a bare X.Y.Z version: {value!r}"
                )
        self.assertEqual(
            run(request("requires_release_date", "\u0661.0.15"), "--json", stdin=True),
            (0, reply_bytes({"op": "requires_release_date", "outcome": "malformed",
                             "message": "not a bare X.Y.Z version: '\u0661.0.15'"}), ""),
        )

    def test_an_instant_is_two_ascii_digits_per_field_with_t_and_z(self):
        # PUBLISHED_AT_FORM: 4 ASCII digits for the year and exactly 2 for
        # each other field, an upper-case T and Z, hyphens and colons, so
        # any other value fails the form, never the strptime check, which
        # would accept a one-digit field or another script's digits.
        for value in (
            "2026-01-01T1:00:00Z", "2026-1-01T00:00:00Z", "2026-01-1T00:00:00Z", "2026-01-01T00:1:00Z",
            "2026-01-01T00:00:1Z", "202-01-01T00:00:00Z", "02026-01-01T00:00:00Z", "2026-001-01T00:00:00Z",
            "2026-01-001T00:00:00Z", "2026-01-01T000:00:00Z", "2026-01-01T00:000:00Z", "2026-01-01T00:00:000Z",
            "\u0662\u0660\u0662\u0666-01-01T00:00:00Z", "2026-\u0660\u0661-01T00:00:00Z",
            "2026-01-\u0660\u0661T00:00:00Z", "2026-01-01T\u0660\u0661:00:00Z", "2026-01-01T00:\u0660\u0661:00Z",
            "2026-01-01T00:00:\u0660\u0661Z", "2026-01-01 00:00:00Z", "2026-01-01t00:00:00Z",
            "2026-01-01T00:00:00z", "2026/01/01T00:00:00Z", "2026-01-01T00-00-00Z", "2026-01-01T00:00:00Z ",
            # No hyphen or 1, no colon or 1, fractional seconds, and a
            # leading blank.
            "20260101T00:00:00Z", "2026-0101T00:00:00Z", "202601-01T00:00:00Z", "2026-01-01T000000Z",
            "2026-01-01T0000:00Z", "2026-01-01T00:0000Z", "2026-01-01T00:00:00.123Z", "2026-01-01T00:00:00.5Z",
            " 2026-01-01T00:00:00Z",
        ):
            with self.subTest(value):
                self.assertEqual(
                    self.malformed(srd.release_day_from_published_at, value),
                    f"published_at is not a YYYY-MM-DDTHH:MM:SSZ instant: {value!r}",
                )
        self.assertEqual(
            run(None, "--published-day", "2026-01-01T1:00:00Z"),
            (1, "", "skill-release-date: published_at is not a YYYY-MM-DDTHH:MM:SSZ instant: '2026-01-01T1:00:00Z'\n"),
        )
        self.assertEqual(
            run(None, "--publish-window", "2026-01-01", "2026-01-01T1:00:00Z"),
            (1, "", "skill-release-date: the current instant is not a YYYY-MM-DDTHH:MM:SSZ instant: "
                    "'2026-01-01T1:00:00Z'\n"),
        )
        for value in ("20260101T00:00:00Z", "2026-01-01T00:00:00.123Z"):
            with self.subTest(value):
                message = f"skill-release-date: published_at is not a YYYY-MM-DDTHH:MM:SSZ instant: {value!r}\n"
                self.assertEqual(run(None, "--published-day", value), (1, "", message))
                self.assertEqual(run(None, "--confirm-published", "2026-01-01", value), (1, "", message))
        value = "2026-01-01T\u0660\u0661:00:00Z"
        self.assertEqual(
            run(request("release_day_from_published_at", value), "--json", stdin=True),
            (0, reply_bytes({"op": "release_day_from_published_at", "outcome": "malformed",
                             "message": f"published_at is not a YYYY-MM-DDTHH:MM:SSZ instant: {value!r}"}), ""),
        )

    def test_an_instant_has_exactly_two_digits_of_seconds(self):
        # PUBLISHED_AT_FORM requires the seconds, as exactly 2 ASCII digits,
        # so an instant with no seconds, or with 1 or 3 digits of them, fails
        # the form, never the strptime check, through the function,
        # --published-day and --json alike.
        for value in ("2026-01-01T00:00Z", "2026-01-01T00:00:1Z", "2026-01-01T00:00:000Z"):
            with self.subTest(value):
                message = f"published_at is not a YYYY-MM-DDTHH:MM:SSZ instant: {value!r}"
                self.assertEqual(self.malformed(srd.release_day_from_published_at, value), message)
                self.assertEqual(
                    run(None, "--published-day", value), (1, "", f"skill-release-date: {message}\n")
                )
                self.assertEqual(
                    run(request("release_day_from_published_at", value), "--json", stdin=True),
                    (0, reply_bytes({"op": "release_day_from_published_at", "outcome": "malformed",
                                     "message": message}), ""),
                )

    def test_an_instant_field_with_its_separator_but_no_digits_fails_the_form(self):
        # Every field of PUBLISHED_AT_FORM requires its digits: a value that
        # keeps every separator but drops only the digits of the seconds,
        # the hour, the minutes, the day, or the month fails the form, never
        # the strptime check, through the function, --published-day and
        # --json alike.
        for value in (
            "2026-01-01T00:00:Z", "2026-01-01T:00:00Z", "2026-01-01T00::00Z", "2026-01-T00:00:00Z",
            "2026--01T00:00:00Z",
        ):
            with self.subTest(value):
                message = f"published_at is not a YYYY-MM-DDTHH:MM:SSZ instant: {value!r}"
                self.assertEqual(self.malformed(srd.release_day_from_published_at, value), message)
                self.assertEqual(
                    run(None, "--published-day", value), (1, "", f"skill-release-date: {message}\n")
                )
                self.assertEqual(
                    run(request("release_day_from_published_at", value), "--json", stdin=True),
                    (0, reply_bytes({"op": "release_day_from_published_at", "outcome": "malformed",
                                     "message": message}), ""),
                )

    def test_the_version_line_takes_any_run_of_spaces_and_tabs_only(self):
        # VERSION_LINE: any run of spaces and tabs, none included, after the
        # colon and after the version, which is three runs of ASCII digits
        # joined by dots.
        for line in (
            "Version:1.0.15", "Version:\t1.0.15", "Version:  1.0.15", "Version: 1.0.15 ", "Version: 1.0.15\t",
            "Version: 1.0.15 \t ",
            # A part of any width.
            "Version: 1.0.100", "Version: 100.0.15", "Version: 1.100.15", "Version: 1234.5678.9012",
        ):
            with self.subTest(line):
                self.assertEqual(srd.extract(HEAD + line + "\n" + RELEASED + TAIL), "2026-11-15")
        for line in (
            "Version: 1.0.15\u00a0", "Version: 1.0.15\x0c", "Version: 1.0.15\x0b", "Version:\x0c1.0.15",
            "Version:\x0b1.0.15", "Version: \u0661.0.15", "Version: 1.\u0660.15", "Version: 1.0.\u0661\u0665",
            "Version: .0.15", "Version: 1..15", "Version: 1.0.", "Version: 1x0x15", "Version: 1.0x15",
            # Each dot alone.
            "Version: 1x0.15",
        ):
            with self.subTest(line):
                self.assertEqual(
                    self.malformed(srd.extract, HEAD + line + "\n" + RELEASED + TAIL),
                    f"the first Version: line (line 3) is not a bare X.Y.Z version: {line!r}",
                )
        line = "Version: 1.0.15\u00a0"
        self.assertEqual(
            run((HEAD + line + "\n" + RELEASED + TAIL).encode("utf-8")),
            (1, "", f"skill-release-date: the first Version: line (line 3) is not a bare X.Y.Z version: {line!r}\n"),
        )

    def test_the_version_line_is_the_first_line_that_starts_with_the_key_and_colon(self):
        # A line that starts with "Version" but not "Version:", one that
        # starts with the key in another case, one that holds the key after
        # other text, and one that holds it after a blank are not the Version
        # line, so the Released line after the real one is accepted.
        for lead in ("Versioning notes", "version: 9.9.9", "See Version: 9.9.9", " Version: 9.9.9"):
            with self.subTest(lead):
                text = HEAD + lead + "\n" + VERSION + RELEASED + TAIL
                self.assertEqual(srd.extract(text), "2026-11-15")
                self.assertEqual(run(text.encode("utf-8")), (0, "2026-11-15\n", ""))

    def test_the_released_line_hangs_from_the_first_version_line_not_a_later_one(self):
        # The Version line is the first line that starts with "Version:", so
        # a later Version line does not move the place the Released line
        # must sit: the Released line directly after the first one is
        # accepted.
        text = "Version: 1.0.15\nReleased: 2026-11-15\nVersion: 1.0.16\n"
        self.assertEqual(srd.extract(text), "2026-11-15")
        self.assertEqual(run(text.encode("utf-8")), (0, "2026-11-15\n", ""))


class BuilderCarriesReleasedTest(unittest.TestCase):
    """The portable-text builder copies the meta block, Released included.

    It builds from a throwaway copy of the skill source with a Released line
    inserted after Version, so a future narrowing of the builder meta-block
    selector that dropped the key goes red here."""

    def test_generated_rendering_carries_the_line_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tools").mkdir()
            shutil.copy2(REPO / "tools" / "build-portable-text.py", root / "tools" / "build-portable-text.py")
            shutil.copytree(REPO / "cleanlanguage" / "skills", root / "cleanlanguage" / "skills")
            (root / "site" / "downloads").mkdir(parents=True)
            skill = root / "cleanlanguage" / "skills" / "cleanlanguage" / "SKILL.md"
            text = skill.read_text(encoding="utf-8")
            lines = text.split("\n")
            index = next(i for i, line in enumerate(lines) if line.startswith("Version:"))
            if not lines[index + 1].startswith("Released:"):
                lines.insert(index + 1, "Released: 2026-11-15  ")
            else:
                lines[index + 1] = "Released: 2026-11-15  "
            version_line = lines[index]
            skill.write_text("\n".join(lines), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, "-I", str(root / "tools" / "build-portable-text.py")],
                capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            for name in ("cleanlanguage-instructions.md", "cleanlanguage-instructions-29k.md"):
                with self.subTest(name):
                    out = (root / "site" / "downloads" / name).read_text(encoding="utf-8")
                    self.assertEqual(out.count("Released:"), 1)
                    self.assertIn(version_line + "\nReleased: 2026-11-15  \nAuthor:", out)
                    self.assertEqual(srd.extract(out), "2026-11-15")


class BuilderCheckComparesBytesTest(unittest.TestCase):
    """The --check mode of the portable-text builder compares bytes.

    A throwaway copy of the builder and the skill source builds both
    generated files. The cases then change the bytes of 1 or both,
    remove 1, or leave both as built, and run --check there. A changed
    file gives exit 1 and a message that names it and shows the first
    line that differs as bytes, with its number, where only a line feed
    ends a line; a long line of the file is shown cut, with the number
    of bytes shown and the number held. A missing file gives exit 1 and
    only the line that names it. The files as built give exit 0 and no
    output, and exit 1 when another argument stands beside --check:
    with a message that counts --check when it is given more than
    once, and with the message for unknown arguments otherwise. No case
    gives a traceback."""

    NAMES = ("cleanlanguage-instructions.md", "cleanlanguage-instructions-29k.md")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "tools").mkdir()
        self.builder = self.root / "tools" / "build-portable-text.py"
        shutil.copy2(REPO / "tools" / "build-portable-text.py", self.builder)
        shutil.copytree(REPO / "cleanlanguage" / "skills", self.root / "cleanlanguage" / "skills")
        self.downloads = self.root / "site" / "downloads"
        self.downloads.mkdir(parents=True)
        proc = subprocess.run([sys.executable, "-I", str(self.builder)], capture_output=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.clean = (self.downloads / self.NAMES[0]).read_bytes()
        self.assertEqual((self.downloads / self.NAMES[1]).read_bytes(), self.clean)
        # The lines of the build, each with the line feed that ends it.
        self.assertTrue(self.clean.endswith(b"\n"))
        self.assertNotIn(b"\r", self.clean)
        self.lines = [line + b"\n" for line in self.clean.split(b"\n")[:-1]]
        # The number of the last line that is not empty and stands directly
        # before another line that is not empty. Replacing the line feed
        # before an empty line with a carriage return would make a CR LF.
        self.late = max(
            number for number in range(1, len(self.lines))
            if self.lines[number - 1] != b"\n" and self.lines[number] != b"\n"
        )
        self.assertGreater(self.late, len(self.lines) // 2)

    def check(self):
        proc = subprocess.run([sys.executable, "-I", str(self.builder), "--check"], capture_output=True)
        return proc.returncode, proc.stdout.decode("utf-8", "replace"), proc.stderr.decode("utf-8", "replace")

    def assertDrift(self, changed: dict, number: int, shown: bytes, cut: int = 0):
        """Write each file of ``changed`` (name to bytes), run --check, and
        expect exit 1 and, for each changed file in the order the builder
        checks them, the line that names it and line ``number`` as bytes:
        ``shown`` as the file holds it, then the line as generated. A line
        that a side lacks is b''. With ``cut``, the file's line is expected
        cut after that many bytes."""
        held = f"{shown[:cut]!r} (the first {cut} of {len(shown)} bytes)" if cut else f"{shown!r}"
        expected = ""
        built = b"".join(self.lines[number - 1:number])
        for name in self.NAMES:
            if name in changed:
                self.assertNotEqual(changed[name], self.clean)
                (self.downloads / name).write_bytes(changed[name])
                expected += (
                    f"build-portable-text: {self.downloads / name} is out of date; regenerate it.\n"
                    f"  first diff, line {number}, as bytes:\n  - {held}\n  + {built!r}\n"
                )
        code, out, err = self.check()
        self.assertNotIn("Traceback", err)
        self.assertEqual(code, 1, err)
        self.assertEqual(out, "")
        for name in self.NAMES:
            named = f"build-portable-text: {self.downloads / name} is out of date; regenerate it.\n"
            self.assertEqual(err.count(named), 1 if name in changed else 0, err)
        self.assertEqual(err, expected)

    def test_crlf_on_every_line_of_the_canonical_file_is_a_difference(self):
        first = self.lines[0][:-1] + b"\r\n"
        self.assertDrift({self.NAMES[0]: self.clean.replace(b"\n", b"\r\n")}, 1, first)

    def test_crlf_on_every_line_of_the_29k_twin_alone_is_a_difference(self):
        # The canonical file is as built, so only the twin is named.
        first = self.lines[0][:-1] + b"\r\n"
        self.assertDrift({self.NAMES[1]: self.clean.replace(b"\n", b"\r\n")}, 1, first)

    def test_one_crlf_on_a_late_line_of_both_files_is_a_difference(self):
        # The 2 files stay equal to each other and keep their first line, so
        # only a comparison with the generated bytes sees the change.
        line = self.lines[self.late - 1][:-1] + b"\r\n"
        changed = b"".join(self.lines[:self.late - 1] + [line] + self.lines[self.late:])
        self.assertDrift({name: changed for name in self.NAMES}, self.late, line)

    def test_one_lone_cr_between_two_lines_that_are_not_empty_is_a_difference(self):
        # A carriage return ends no line, so the 2 lines are shown as 1.
        joined = self.lines[self.late - 1][:-1] + b"\r" + self.lines[self.late]
        changed = b"".join(self.lines[:self.late - 1] + [joined] + self.lines[self.late + 1:])
        self.assertDrift({self.NAMES[0]: changed}, self.late, joined)

    def test_a_byte_order_mark_is_a_difference(self):
        mark = b"\xef\xbb\xbf"
        self.assertDrift({self.NAMES[0]: mark + self.clean}, 1, mark + self.lines[0])

    def test_a_byte_that_is_not_utf8_is_a_difference(self):
        # The file no longer decodes; the byte is shown, with no traceback.
        line = self.lines[self.late - 1][:1] + b"\xff" + self.lines[self.late - 1][1:]
        changed = b"".join(self.lines[:self.late - 1] + [line] + self.lines[self.late:])
        self.assertDrift({self.NAMES[0]: changed}, self.late, line)

    def test_a_missing_last_line_feed_is_a_difference(self):
        self.assertDrift({self.NAMES[0]: self.clean[:-1]}, len(self.lines), self.lines[-1][:-1])

    def test_a_missing_file_is_a_difference(self):
        # Each file in turn: the 1 line that names it, and no line to show.
        for name in self.NAMES:
            with self.subTest(name):
                (self.downloads / name).unlink()
                code, out, err = self.check()
                (self.downloads / name).write_bytes(self.clean)
                self.assertNotIn("Traceback", err)
                self.assertEqual(
                    (code, out, err),
                    (1, "", f"build-portable-text: {self.downloads / name} is out of date; regenerate it.\n"),
                )

    def test_a_file_that_only_extends_the_built_bytes_is_a_difference(self):
        for more in (b"x\n", b"\n"):
            with self.subTest(more):
                self.assertDrift({self.NAMES[0]: self.clean + more}, len(self.lines) + 1, more)

    def test_a_file_cut_at_a_line_end_is_a_difference(self):
        # Without its last line, and empty: the file lacks the line shown.
        for kept in (len(self.lines) - 1, 0):
            with self.subTest(kept):
                self.assertDrift({self.NAMES[0]: b"".join(self.lines[:kept])}, kept + 1, b"")

    def test_two_files_wrong_in_different_ways_are_each_shown(self):
        # The canonical file is empty and the twin has 1 line too many.
        (self.downloads / self.NAMES[0]).write_bytes(b"")
        (self.downloads / self.NAMES[1]).write_bytes(self.clean + b"x\n")
        self.assertEqual(self.check(), (1, "", "".join(
            f"build-portable-text: {self.downloads / name} is out of date; regenerate it.\n"
            f"  first diff, line {number}, as bytes:\n  - {held!r}\n  + {built!r}\n"
            for name, number, held, built in (
                (self.NAMES[0], 1, b"", self.lines[0]),
                (self.NAMES[1], len(self.lines) + 1, b"x\n", b""),
            )
        )))

    def test_a_nul_ends_neither_a_line_nor_the_file(self):
        # A NUL in a line, a NUL as the last byte, and a NUL after the build.
        before, line = b"".join(self.lines[:self.late - 1]), self.lines[self.late - 1]
        inside = line[:1] + b"\x00" + line[1:]
        self.assertDrift({self.NAMES[0]: before + inside + b"".join(self.lines[self.late:])}, self.late, inside)
        self.assertDrift({self.NAMES[0]: before + line[:1] + b"\x00"}, self.late, line[:1] + b"\x00")
        self.assertDrift({self.NAMES[0]: self.clean + b"\x00"}, len(self.lines) + 1, b"\x00")

    def test_a_long_line_of_the_file_is_cut_after_1000_bytes(self):
        # Lone carriage returns make the file 1 line; then lines of 1,000 and 1,001 bytes.
        joined = self.clean.replace(b"\n", b"\r")
        self.assertDrift({self.NAMES[0]: joined}, 1, joined, 1000)
        self.assertDrift({self.NAMES[0]: b"y" * 999 + b"\n" + self.clean}, 1, b"y" * 999 + b"\n")
        self.assertDrift({self.NAMES[0]: b"y" * 1000 + b"\n" + self.clean}, 1, b"y" * 1000 + b"\n", 1000)

    def test_a_longer_generated_line_moves_the_cut_to_its_length(self):
        # A generated line of 1,201 bytes: the file's longer line is cut after 1,201.
        skill = self.root / "cleanlanguage" / "skills" / "cleanlanguage" / "SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8") + "\n" + "z" * 1200 + "\n", encoding="utf-8")
        proc = subprocess.run([sys.executable, "-I", str(self.builder)], capture_output=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.clean = (self.downloads / self.NAMES[0]).read_bytes()
        self.lines = [line + b"\n" for line in self.clean.split(b"\n")[:-1]]
        number = self.lines.index(b"z" * 1200 + b"\n") + 1
        before, after = b"".join(self.lines[:number - 1]), b"".join(self.lines[number:])
        self.assertDrift({self.NAMES[0]: before + b"z" * 1200 + b"\r" + after}, number,
                         b"z" * 1200 + b"\r" + self.lines[number], 1201)

    def test_check_with_another_argument_beside_it_is_refused(self):
        # The files are as built, so only the argument fails the run.
        proc = subprocess.run([sys.executable, "-I", str(self.builder), "--check", "--bogus"], capture_output=True)
        self.assertEqual((proc.returncode, proc.stdout, proc.stderr), (
            1, b"", b"build-portable-text: unknown arguments --check --bogus; the modes are no argument and --check\n"))

    def test_check_given_more_than_once_is_refused_with_its_count(self):
        # The files are as built. An unknown argument, before, between or after, does not change the message.
        said = "build-portable-text: --check is given %d times; the modes are no argument and --check\n"
        for args, count in ((("--check", "--check"), 2), (("--check", "--bogus", "--check", "--check"), 3),
                            (("--bogus", "--check", "--check"), 2), (("--check", "--check", "--bogus"), 2)):
            with self.subTest(args=args):
                proc = subprocess.run([sys.executable, "-I", str(self.builder), *args], capture_output=True)
                self.assertEqual((proc.returncode, proc.stdout, proc.stderr),
                                 (1, b"", (said % count).encode("utf-8")))

    def test_the_files_as_built_pass_with_no_output(self):
        # No file is changed after the build in setUp: --check exits 0 and
        # writes nothing to stdout or stderr.
        self.assertEqual(self.check(), (0, "", ""))


class BuilderLeavesOutAutoUpdateTest(unittest.TestCase):
    """The portable-text builder leaves out the text on automatic updates.

    The skill carries 1 reference file for a Claude Code plugin alone, the
    file that LEFT_OUT of the builder names, and 1 line of SKILL.md that
    points to it, POINTER_LINE of the builder. The first 4 cases read this
    repository: the file holds the recorded bytes, the builder holds the
    decided line, SKILL.md holds the line once and names the file nowhere
    else, and no text for a chat assistant holds the name of the file, a
    run of RUN words of the file or of the line, or a word of WORDS. Each
    other case copies the builder, the skill source and the 2 committed
    renderings into a throwaway folder, changes the copy and runs the
    builder there. With the line moved, or with a byte of the file
    changed, --check passes on the committed renderings, since the builder
    reads neither the place of the line nor the file. With the line taken
    out, doubled, changed, joined to another paragraph or put directly
    after the metadata block, with the file named in any line of the text
    to write (a metadata line, a line of SKILL.md, a line of a reference,
    in any letter case, with or without its folder), or with the file
    missing or beside another new reference, the builder exits 1 in both
    modes with 1 line that names the cause, and writes no rendering.

    TEXT_SHA256 is the only record of the bytes of the file in this
    repository, and LINE_SHA256 the only record of the line that does not
    change when SKILL.md and POINTER_LINE change alike. A new text is a
    new file and a new TEXT_SHA256; a new line is a new line in SKILL.md
    and in POINTER_LINE and a new LINE_SHA256."""

    TEXT_SHA256 = "b11a65578dd42bcf25bcfefbe1312b2c31e6fb4a8a76087d0c8929d1998f0589"
    # The sha256 of the decided line as UTF-8, without a line feed.
    LINE_SHA256 = "9ae137bcf98f91b6e4a53f3977cd7965d0d3bb6775756cdb030f3f2963989289"
    NAMES = ("cleanlanguage-instructions.md", "cleanlanguage-instructions-29k.md")
    # The texts for a chat assistant, and the page that shows the first of them.
    CHAT_TEXTS = (
        "site/downloads/cleanlanguage-instructions.md",
        "site/downloads/cleanlanguage-instructions-29k.md",
        "site/downloads/cleanlanguage-instructions-11k.md",
        "site/downloads/cleanlanguage-instructions-8k.md",
        "site/for-ai/index.html",
        "cleanlanguage/skills/cleanlanguage-8k/SKILL.md",
    )
    # What test_no_text_for_a_chat_assistant_holds_its_words holds of each of
    # CHAT_TEXTS. A text is read as its words: HTML character references
    # resolved, lower case, each unbroken run of the letters a to z and the
    # digits 0 to 9 a word, all else a gap. No run of RUN words in a row of
    # the file or of the line stands in a chat text; a run may cross the end
    # of a sentence. The name of the file stands in none, in any letter case.
    # And none holds a word of WORDS, 7 words and phrases that the file or the
    # line holds, in lower case.
    # What this does not see: a sentence in other words or another language;
    # fewer than RUN words of a sentence in a row, so a sentence shorter than
    # RUN words that is not beside its neighbours; a sentence with a word
    # changed in every RUN, or with an HTML tag or other words between its
    # words; and a text for a chat assistant that CHAT_TEXTS does not list.
    RUN = 6
    WORDS = ("auto-update", "autoupdate", "automatic update", "update themselves", "marketplace", "bypass mode",
             "system note")

    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("build_portable_text", REPO / "tools" / "build-portable-text.py")
        cls.tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.tool)
        cls.line = cls.tool.POINTER_LINE
        cls.left_out = cls.tool.LEFT_OUT

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "tools").mkdir()
        self.builder = self.root / "tools" / "build-portable-text.py"
        shutil.copy2(REPO / "tools" / "build-portable-text.py", self.builder)
        shutil.copytree(REPO / "cleanlanguage" / "skills", self.root / "cleanlanguage" / "skills")
        self.downloads = self.root / "site" / "downloads"
        self.downloads.mkdir(parents=True)
        for name in self.NAMES:
            shutil.copyfile(REPO / "site" / "downloads" / name, self.downloads / name)
        self.committed = (self.downloads / self.NAMES[0]).read_bytes()
        self.skill = self.root / "cleanlanguage" / "skills" / "cleanlanguage" / "SKILL.md"
        self.text = self.root / "cleanlanguage" / "skills" / "cleanlanguage" / "references" / self.left_out
        self.source = self.skill.read_text(encoding="utf-8")
        self.paragraph = "\n\n" + self.line + "\n"

    def run_builder(self, *args: str):
        proc = subprocess.run([sys.executable, "-I", str(self.builder), *args], capture_output=True)
        return proc.returncode, proc.stdout.decode("utf-8", "replace"), proc.stderr.decode("utf-8", "replace")

    def assertStops(self, said: str):
        """In both modes the builder exits 1 with 1 line on stderr that
        starts with said, and leaves both renderings as they were."""
        for args in (("--check",), ()):
            with self.subTest(args=args):
                code, out, err = self.run_builder(*args)
                self.assertNotIn("Traceback", err)
                self.assertEqual((code, out), (1, ""), err)
                self.assertTrue(err.startswith("build-portable-text: " + said), err)
                self.assertEqual(err.count("\n"), 1, err)
                for name in self.NAMES:
                    self.assertEqual((self.downloads / name).read_bytes(), self.committed)

    def test_the_file_holds_the_recorded_bytes(self):
        path = REPO / "cleanlanguage" / "skills" / "cleanlanguage" / "references" / self.left_out
        self.assertTrue(path.is_file() and not path.is_symlink(), f"{path} is not a regular file")
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), self.TEXT_SHA256)

    def test_the_builder_holds_the_decided_line(self):
        # The line of the builder is the decided one, not only the line that SKILL.md holds too.
        self.assertEqual(hashlib.sha256(self.line.encode("utf-8")).hexdigest(), self.LINE_SHA256, self.line)

    def test_the_skill_holds_the_line_once_and_the_line_names_the_file(self):
        self.assertIn("`references/" + self.left_out + "`", self.line)
        lines = SKILL.read_text(encoding="utf-8").split("\n")
        self.assertEqual(lines.count(self.line), 1)
        # No other line names the file, in any letter case, with or without its folder.
        self.assertEqual([line for line in lines if self.left_out.lower() in line.lower()], [self.line])

    @staticmethod
    def words_of(text: str) -> list:
        return re.findall(r"[a-z0-9]+", html.unescape(text).lower())

    def runs_of(self, text: str) -> set:
        words = self.words_of(text)
        return {" ".join(words[at:at + self.RUN]) for at in range(len(words) - self.RUN + 1)}

    def test_no_text_for_a_chat_assistant_holds_its_words(self):
        text = self.text.read_text(encoding="utf-8")
        decided = self.runs_of(text) | self.runs_of(self.line)
        # The file and the line give runs, and a run is found where it stands:
        # in a sentence of the file among other words, and behind HTML
        # character references.
        self.assertGreater(len(decided), 500)
        sentence = "Without it, write nothing."
        self.assertIn(sentence, text)
        self.assertEqual(len(self.words_of(sentence)), 4)
        whole = "Only a clear yes or no to this question counts"
        self.assertIn(whole, text)
        self.assertTrue(decided & self.runs_of("Before. " + whole + ", and more."))
        self.assertTrue(decided & self.runs_of("this skill&#x27;s first task in a session"))
        self.assertEqual(decided & self.runs_of("Before. " + sentence + " After."), set())
        for relative in self.CHAT_TEXTS:
            with self.subTest(relative):
                raw = (REPO / relative).read_text(encoding="utf-8")
                self.assertEqual(sorted(decided & self.runs_of(raw)), [])
                self.assertNotIn(self.left_out.lower(), raw.lower())
                self.assertEqual([word for word in self.WORDS if word in raw.lower()], [])
        # The words are ones that the file and the line do hold.
        source = (text + self.line).lower()
        self.assertEqual([word for word in self.WORDS if word not in source], [])

    def test_the_committed_renderings_are_the_build_without_the_line_and_the_file(self):
        self.assertEqual(self.run_builder("--check"), (0, "", ""))
        self.assertNotIn(self.line.encode("utf-8"), self.committed)

    def test_the_line_in_another_place_is_left_out_as_well(self):
        first = "\n## Apply the precedence order\n"
        self.assertEqual((self.source.count(self.paragraph), self.source.count(first)), (1, 1))
        moved = self.source.replace(self.paragraph, "\n").replace(first, "\n" + self.line + "\n" + first)
        self.assertEqual(moved.split("\n").count(self.line), 1)
        self.skill.write_text(moved, encoding="utf-8")
        self.assertEqual(self.run_builder("--check"), (0, "", ""))

    def test_a_changed_byte_of_the_file_is_not_seen_by_the_builder(self):
        # The builder does not read the file; test_the_file_holds_the_recorded_bytes does.
        data = self.text.read_bytes()
        self.text.write_bytes(data[:-2] + b"!" + data[-1:])
        self.assertNotEqual(hashlib.sha256(self.text.read_bytes()).hexdigest(), self.TEXT_SHA256)
        self.assertEqual(self.run_builder("--check"), (0, "", ""))

    def test_the_line_taken_out_stops_the_builder(self):
        self.assertEqual(self.source.count(self.paragraph), 1)
        self.skill.write_text(self.source.replace(self.paragraph, "\n"), encoding="utf-8")
        self.assertStops("SKILL.md does not hold the line on automatic updates")

    def test_the_line_doubled_stops_the_builder(self):
        for doubled in (self.paragraph + "\n" + self.line + "\n", self.paragraph + self.line + "\n"):
            with self.subTest(doubled=doubled):
                self.skill.write_text(self.source.replace(self.paragraph, doubled), encoding="utf-8")
                self.assertStops("SKILL.md holds the line on automatic updates 2 times, not once")

    def test_the_line_changed_stops_the_builder(self):
        changes = {
            "another word": self.line.replace("first task", "second task"),
            "another letter case": self.line.replace("In Claude Code", "in Claude Code"),
            "no full stop": self.line[:-1],
            "a space at its end": self.line + " ",
            "a space at its start": " " + self.line,
            "a bullet": "- " + self.line,
            "another file": self.line.replace(self.left_out, "auto-updates.md"),
        }
        for label, changed in changes.items():
            with self.subTest(label):
                self.assertNotEqual(changed, self.line)
                self.skill.write_text(self.source.replace(self.line, changed), encoding="utf-8")
                self.assertStops("SKILL.md does not hold the line on automatic updates")

    def test_the_line_joined_to_another_paragraph_stops_the_builder(self):
        joined = {
            "no empty line before it": self.source.replace(self.paragraph, "\n" + self.line + "\n"),
            "a line of text directly after it": self.source.replace(self.paragraph, self.paragraph + "More text.\n"),
        }
        for label, changed in joined.items():
            with self.subTest(label):
                self.assertNotEqual(changed, self.source)
                self.skill.write_text(changed, encoding="utf-8")
                self.assertStops("the line on automatic updates in SKILL.md is not a paragraph of its own")

    def metadata_end(self, lines: list) -> int:
        """The index of the line after the metadata block of SKILL.md, found
        as the builder finds it."""
        at = lines.index("# Clean Language") + 1
        while lines[at].strip() == "":
            at += 1
        start = at
        while re.match(r"^[A-Za-z][A-Za-z ]*:\s", lines[at]):
            at += 1
        self.assertGreater(at, start)
        self.assertEqual(lines[at], "")
        return at

    def test_the_line_directly_after_the_metadata_block_stops_the_builder(self):
        # The line is the first line of the body, with an empty line after it
        # and the end of the file as it was, so nothing stands before it.
        self.assertEqual(self.source.count(self.paragraph), 1)
        lines = self.source.replace(self.paragraph, "\n").split("\n")
        at = self.metadata_end(lines)
        self.assertIsNone(re.match(r"^[A-Za-z][A-Za-z ]*:\s", self.line))
        moved = lines[:at] + [self.line] + lines[at:]
        self.assertEqual((moved.count(self.line), moved[at], moved[at + 1], moved[-1]), (1, self.line, "", ""))
        self.skill.write_text("\n".join(moved), encoding="utf-8")
        self.assertStops("the line on automatic updates in SKILL.md is not a paragraph of its own")

    NAMED = "the text to write names %s, which this tool leaves out, in its line "

    def test_a_second_line_that_names_the_file_stops_the_builder(self):
        second = "\nSee `references/" + self.left_out + "` for updates.\n"
        self.skill.write_text(self.source + second, encoding="utf-8")
        self.assertStops(self.NAMED % self.left_out)

    def test_the_bare_name_in_a_line_of_the_skill_stops_the_builder(self):
        # Without its folder and without backticks, in 3 letter cases, and with its folder.
        for named in (self.left_out, self.left_out.upper(), self.left_out.title(),
                      "references/" + self.left_out.upper()):
            with self.subTest(named=named):
                self.assertNotIn("`", named)
                self.skill.write_text(self.source + "\nFor updates see " + named + ".\n", encoding="utf-8")
                self.assertStops(self.NAMED % self.left_out)

    def test_a_metadata_line_that_names_the_file_stops_the_builder(self):
        # The builder copies the metadata block whole, so a line of it is a line of the text to write.
        lines = self.source.split("\n")
        at = self.metadata_end(lines)
        for added in ("Updates: references/" + self.left_out, "Updates: " + self.left_out.upper() + "  "):
            with self.subTest(added=added):
                self.assertIsNotNone(re.match(r"^[A-Za-z][A-Za-z ]*:\s", added))
                self.skill.write_text("\n".join(lines[:at] + [added] + lines[at:]), encoding="utf-8")
                self.assertStops(self.NAMED % self.left_out)

    def test_the_line_at_the_end_of_a_reference_stops_the_builder(self):
        # Each reference that the builder writes out, the last of them first; SKILL.md stays as it is.
        names = [name for name, _title, _pointer in self.tool.REFS]
        self.assertEqual(names[-1], "examples.md")
        for name in reversed(names):
            with self.subTest(name=name):
                path = self.text.with_name(name)
                held = path.read_text(encoding="utf-8")
                path.write_text(held + "\n" + self.line + "\n", encoding="utf-8")
                self.assertStops(self.NAMED % self.left_out)
                path.write_text(held, encoding="utf-8")
        self.assertEqual(self.run_builder("--check"), (0, "", ""))

    def test_the_file_missing_or_another_new_reference_stops_the_builder(self):
        self.text.rename(self.text.with_name("kept"))
        self.assertStops("the reference set changed; update REFS or LEFT_OUT")
        self.text.with_name("kept").rename(self.text)
        self.assertEqual(self.run_builder("--check"), (0, "", ""))
        self.text.with_name("more.md").write_bytes(self.text.read_bytes())
        self.assertStops("the reference set changed; update REFS or LEFT_OUT")


if __name__ == "__main__":
    unittest.main()
