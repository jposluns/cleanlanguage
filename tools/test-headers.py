#!/usr/bin/env python3
"""Tests for check-headers.py.

Each test writes a small ``_headers`` fixture, points the gate at it and runs
``main()``. A good fixture passes; each fault fails with its own message: a
decided header missing, duplicated, set to another value, or set or detached by
another rule, the ``/*`` rule included; the Content-Security-Policy missing or
duplicated; a forbidden header set or detached anywhere; a malformed line; a
line broken by any character but a line feed; a control character, a byte order
mark or whitespace other than the ASCII space; a carriage return at the end of
the file with no line feed after it; a trailing space; an indented URL or path;
a first-column line that is not a URL pattern, such as a header written without
its indent; a header name that is not an HTTP token; a header line after a
blank line inside a rule, which a blank line ends; invalid UTF-8; and an
unreadable file. HeadersGateTest also runs the gate on the repository's own
``site/_headers`` (test_repository_headers_pass) and pins that a second
``/*`` rule fails, and check 8. DraftRuleTest pins checks 5
and 6: the exact ``/draft/*`` rule passes and a changed one fails, and a rule
that detaches ``X-Robots-Tag``, or sets it where the draft is served, fails.
OwnedRulesTest pins check 7 in both directions, each owned rule required
while its file is hosted under ``site/downloads/`` and refused while it is
not, and the state with nothing hosted; PairedOwnedRulesTest pins the rules
of the hosted skill zip and its ``.zip.sha256`` sidecar in the same 2
directions, that a hosted plugin sidecar demands its rule and that the 4
hosted instructions files demand none; PairLatchTest pins the pair latch: a
hosted zip or sidecar at or above ``FIRST_PAIRED_VERSION``, or in a layout
that hosts any skill-family file or sidecar, fails without the 3 other files
of its pair, 1 lone plugin zip below that version passes and 2 fail, and
``SHA256SUMS`` is hosted exactly while a zip or a sidecar is; StrayNameTest
pins its listing of every other hosted cleanlanguage name, refused as the
writer and check 9 refuse it; FlatLatchTest pins the flat latch, each case
with a planted ``FIRST_FLAT_VERSION``: a hosted flat name below it or with
no file of its pair fails, a flat name at or above it beside its pair
demands its rule, and a hosted zip or sidecar at or above it fails without
the 2 flat names. The tests run offline with the standard library.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parent / "check-headers.py"
spec = importlib.util.spec_from_file_location("check_headers", MODULE_PATH)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

PERMISSIONS = (
    "accelerometer=(), autoplay=(), bluetooth=(), browsing-topics=(), camera=(), "
    "display-capture=(), fullscreen=(), geolocation=(), gyroscope=(), hid=(), "
    "magnetometer=(), microphone=(), midi=(), payment=(), serial=(), usb=()"
)
SHARED_CSP = (
    "default-src 'none'; script-src 'self' 'unsafe-inline' https://ajax.cloudflare.com https://static"
    ".cloudflareinsights.com; connect-src 'self' https://cloudflareinsights.com; style-src 'self'; fo"
    "nt-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)
DECIDED = {
    "X-Frame-Options": "DENY",
    "Permissions-Policy": PERMISSIONS,
    "Cross-Origin-Opener-Policy": "same-origin",
    "Content-Security-Policy": SHARED_CSP,
}
ONCE = list(DECIDED)
FORBIDDEN = ["X-Content-Type-Options", "Referrer-Policy", "Strict-Transport-Security"]
GOOD_LINES = [
    "/*",
    "  X-Frame-Options: DENY",
    f"  Permissions-Policy: {PERMISSIONS}",
    "  Cross-Origin-Opener-Policy: same-origin",
    f"  Content-Security-Policy: {SHARED_CSP}",
    "",
    "/downloads/cleanlanguage-instructions.md",
    '  Content-Disposition: attachment; filename="cleanlanguage-instructions.md"',
    "  X-Robots-Tag: noindex",
    "",
    "/sitemap.xml",
    "  Cache-Control: public, max-age=3600",
]


DRAFT_CSP = (
    "default-src 'none'; script-src 'self' 'unsafe-inline' https://ajax.cloudflare.com "
    "https://static.cloudflareinsights.com; connect-src 'self' https://cloudflareinsights.com; "
    "style-src 'self'; font-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; "
    "frame-ancestors 'none'"
)
DRAFT_LINES = [
    "",
    "/draft/*",
    "  ! Content-Security-Policy",
    f"  Content-Security-Policy: {DRAFT_CSP}",
    "  X-Robots-Tag: noindex",
]


class HeadersGateTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._saved = gate.HEADERS
        gate.HEADERS = Path(self._tmp.name) / "_headers"

    def tearDown(self):
        gate.HEADERS = self._saved
        self._tmp.cleanup()

    def run_gate(self, lines):
        return self.run_bytes(("\n".join(lines) + "\n").encode("utf-8"))

    def run_bytes(self, data):
        gate.HEADERS.write_bytes(data)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = gate.main()
            except SystemExit as stop:
                code = stop.code
        return code, out.getvalue() + err.getvalue()

    def expect_fail(self, lines, needle, code=1):
        got, text = self.run_gate(lines)
        self.assertEqual(got, code, text)
        self.assertIn(needle, text)

    def replace(self, old, new):
        lines = list(GOOD_LINES)
        lines[lines.index(old)] = new
        return lines

    def without(self, old):
        lines = list(GOOD_LINES)
        lines.remove(old)
        return lines

    def test_good_fixture_passes(self):
        code, text = self.run_gate(GOOD_LINES)
        self.assertEqual(code, 0, text)

    def test_names_compare_without_case(self):
        lines = self.replace("  X-Frame-Options: DENY", "  x-frame-options: DENY")
        code, text = self.run_gate(lines)
        self.assertEqual(code, 0, text)

    def test_each_decided_header_missing_fails(self):
        for name, value in DECIDED.items():
            with self.subTest(name=name):
                self.expect_fail(self.without(f"  {name}: {value}"),
                                 f"the /* rule sets {name} 0 times")

    def test_each_decided_header_duplicated_fails(self):
        for name, value in DECIDED.items():
            with self.subTest(name=name):
                lines = list(GOOD_LINES)
                lines.insert(1, f"  {name}: {value}")
                self.expect_fail(lines, f"the /* rule sets {name} 2 times")

    def test_each_decided_header_with_another_value_fails(self):
        for name, value in DECIDED.items():
            with self.subTest(name=name):
                lines = self.replace(f"  {name}: {value}", f"  {name}: {value}x")
                self.expect_fail(lines, f"the decided value is {value!r}")

    def test_site_wide_policy_wider_than_the_shared_policy_fails(self):
        for value in (SHARED_CSP + "; worker-src *", SHARED_CSP.replace("default-src 'none'", "default-src 'self'"),
                      SHARED_CSP.replace("img-src 'self'", "img-src 'self' data:"),
                      "default-src 'self'; style-src 'self'; script-src 'self'"):
            with self.subTest(value=value):
                lines = self.replace(f"  Content-Security-Policy: {SHARED_CSP}", f"  Content-Security-Policy: {value}")
                self.expect_fail(lines, "the decided value is")

    def test_site_wide_policy_spaced_or_ordered_differently_fails(self):
        directives = SHARED_CSP.split("; ")
        for value in (SHARED_CSP.replace("; ", ";  ", 1), SHARED_CSP.replace("'self' 'unsafe-inline'", "'self'  'unsafe-inline'"),
                      SHARED_CSP.replace("; ", ";"), "; ".join(reversed(directives)),
                      "; ".join(directives[1:] + directives[:1])):
            with self.subTest(value=value):
                lines = self.replace(f"  Content-Security-Policy: {SHARED_CSP}", f"  Content-Security-Policy: {value}")
                self.expect_fail(lines, "the decided value is")

    def test_permissions_policy_missing_one_feature_fails(self):
        lines = self.replace(f"  Permissions-Policy: {PERMISSIONS}",
                             "  Permissions-Policy: " + PERMISSIONS.replace(", usb=()", ""))
        self.expect_fail(lines, "Permissions-Policy is")

    def test_each_once_header_set_in_another_rule_fails(self):
        for name in ONCE:
            with self.subTest(name=name):
                lines = GOOD_LINES + [f"  {name}: SAMEORIGIN"]
                self.expect_fail(lines, f"/sitemap.xml sets {name}; only 1 set line")

    def test_each_once_header_detached_in_another_rule_fails(self):
        for name in ONCE:
            with self.subTest(name=name):
                lines = GOOD_LINES + [f"  ! {name}"]
                self.expect_fail(lines, f"/sitemap.xml detaches {name}; only 1 set line")

    def test_each_once_header_detached_in_all_paths_rule_fails(self):
        for name in ONCE:
            with self.subTest(name=name):
                lines = list(GOOD_LINES)
                lines.insert(5, f"  ! {name}")
                self.expect_fail(lines, f"line 6: /* detaches {name}; only 1 set line")
                _, text = self.run_gate(lines)
                self.assertNotIn(f"sets {name} 2 times", text)

    def test_csp_missing_fails(self):
        csp = next(line for line in GOOD_LINES if "Content-Security-Policy" in line)
        self.expect_fail(self.without(csp), "the /* rule sets Content-Security-Policy 0 times")

    def test_csp_duplicated_fails(self):
        lines = list(GOOD_LINES)
        lines.insert(1, "  Content-Security-Policy: default-src 'none'")
        self.expect_fail(lines, "the /* rule sets Content-Security-Policy 2 times")

    def test_each_forbidden_header_set_fails(self):
        for name in FORBIDDEN:
            for where in (1, len(GOOD_LINES)):
                with self.subTest(name=name, line=where):
                    lines = list(GOOD_LINES)
                    lines.insert(where, f"  {name.lower()}: x")
                    self.expect_fail(lines, f"sets {name.lower()}, which must not appear")

    def test_each_forbidden_header_detached_fails(self):
        for name in FORBIDDEN:
            with self.subTest(name=name):
                lines = list(GOOD_LINES)
                lines.insert(1, f"  ! {name}")
                self.expect_fail(lines, f"detaches {name}, which must not appear")

    def test_malformed_line_fails_closed(self):
        lines = list(GOOD_LINES)
        lines.insert(1, "  X-Frame-Options DENY")
        self.expect_fail(lines, "not a 'Name: value' or '! Name' line", code=3)

    def test_header_before_pattern_fails_closed(self):
        self.expect_fail(["  X-Frame-Options: DENY"] + GOOD_LINES,
                         "comes before any URL pattern", code=3)

    def test_a_blank_line_inside_a_rule_fails_closed(self):
        # A blank line ends a rule, so a header line after it, with or without a comment line between, sits under no
        # URL pattern: check 7 refuses the file (exit 3), naming that line, in the /* rule, in another rule and in the
        # last rule alike. tools/set-release-links.py splits rules at blank lines, so both readers end a rule there.
        for label, lines, number in (
            ("the /* rule", GOOD_LINES[:2] + [""] + GOOD_LINES[2:], 4),
            ("a download rule", GOOD_LINES[:7] + [""] + GOOD_LINES[7:], 9),
            ("a download rule, a comment line after the blank line", GOOD_LINES[:7] + ["", "# disposition"]
             + GOOD_LINES[7:], 10),
            ("the last rule", GOOD_LINES[:11] + [""] + GOOD_LINES[11:], 13),
        ):
            with self.subTest(label):
                self.expect_fail(lines, f"check-headers: site/_headers line {number}: a header line follows a blank "
                                 "line, which ends a rule; no blank line may sit inside a rule\n", code=3)

    def test_blank_lines_between_rules_and_a_rule_of_comment_lines_pass(self):
        # A blank line between 2 rules, 2 of them, or a block that holds only comment lines, opens no header line
        # outside a rule, so each passes.
        for label, lines in (
            ("2 blank lines between rules", GOOD_LINES[:6] + [""] + GOOD_LINES[6:]),
            ("a block of comment lines", GOOD_LINES[:6] + ["# downloads", "  # each a file", ""] + GOOD_LINES[6:]),
            ("a comment line ending a block", GOOD_LINES[:5] + ["  # end of the site-wide rule"] + GOOD_LINES[5:]),
        ):
            with self.subTest(label):
                code, text = self.run_gate(lines)
                self.assertEqual(code, 0, text)

    def test_unreadable_file_fails_closed(self):
        gate.HEADERS.mkdir()
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as stop:
                gate.main()
        self.assertEqual(stop.exception.code, 3)
        self.assertIn("could not be read", err.getvalue())

    def test_a_linked_headers_file_fails_closed(self):
        # A site/_headers that is a symbolic link to a valid file elsewhere is refused (exit 3), never read through.
        target = Path(self._tmp.name) / "elsewhere" / "_headers"
        target.parent.mkdir()
        target.write_bytes(("\n".join(GOOD_LINES) + "\n").encode("utf-8"))
        gate.HEADERS.symlink_to(target)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as stop:
                gate.main()
        self.assertEqual(stop.exception.code, 3, out.getvalue() + err.getvalue())
        self.assertIn("check-headers: site/_headers could not be read: it is not a regular file", err.getvalue())

    def test_line_breaks_only_at_line_feed(self):
        for sep in ("\f", "\v", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"):
            with self.subTest(sep=f"U+{ord(sep):04X}"):
                lines = self.without("  X-Frame-Options: DENY")
                where = lines.index("  Cross-Origin-Opener-Policy: same-origin")
                lines[where] += sep + "  X-Frame-Options: DENY"
                self.expect_fail(lines, "site/_headers line 3: holds the", code=3)
                self.expect_fail(lines, f"U+{ord(sep):04X}", code=3)
                if sep in ("\u2028", "\u2029"):
                    self.expect_fail(lines, "line or paragraph separator", code=3)

    def test_other_control_characters_fail_closed(self):
        cases = {
            "\tX-Frame-Options: DENY": "U+0009",
            "  X-Frame-Options:\tDENY": "U+0009",
            "  X-Frame-Options: DENY\x00": "U+0000",
            "  X-Frame-Options: DE\rNY": "U+000D",
            "  X-Frame-Options: DENY\x7f": "U+007F",
        }
        for line, code in cases.items():
            with self.subTest(code=code, line=line):
                lines = self.replace("  X-Frame-Options: DENY", line)
                self.expect_fail(lines, f"line 2: holds the control character {code}", code=3)

    def test_crlf_line_ends_pass(self):
        code, text = self.run_bytes(("\r\n".join(GOOD_LINES) + "\r\n").encode("utf-8"))
        self.assertEqual(code, 0, text)

    def test_carriage_return_other_than_one_before_line_feed_fails_closed(self):
        for line in ("  X-Frame-Options: DE\rNY", "  X-Frame-Options: DENY\r"):
            with self.subTest(line=line):
                lines = self.replace("  X-Frame-Options: DENY", line)
                data = ("\r\n".join(lines) + "\r\n").encode("utf-8")
                code, text = self.run_bytes(data)
                self.assertEqual(code, 3, text)
                self.assertIn("line 2: holds the control character U+000D", text)

    def test_indented_comment_is_skipped(self):
        lines = list(GOOD_LINES)
        lines.insert(2, "  # X-Content-Type-Options: nosniff")
        code, text = self.run_gate(lines)
        self.assertEqual(code, 0, text)

    def test_byte_order_mark_fails_closed(self):
        data = ("\ufeff" + "\n".join(GOOD_LINES) + "\n").encode("utf-8")
        code, text = self.run_bytes(data)
        self.assertEqual(code, 3, text)
        self.assertIn("site/_headers line 1: holds a byte order mark (U+FEFF)", text)

    def test_invalid_utf8_fails_closed(self):
        data = b"# \xff\n" + ("\n".join(GOOD_LINES) + "\n").encode("utf-8")
        code, text = self.run_bytes(data)
        self.assertEqual(code, 3, text)
        self.assertIn("site/_headers could not be read", text)

    def test_whitespace_other_than_ascii_space_fails_closed(self):
        for char in ("\u00a0", "\u2003", "\u3000"):
            with self.subTest(char=f"U+{ord(char):04X}"):
                lines = self.replace("  X-Frame-Options: DENY", "  X-Frame-Options: DENY" + char)
                self.expect_fail(
                    lines, f"line 2: holds the whitespace character U+{ord(char):04X}", code=3)

    def test_trailing_space_fails_closed(self):
        for old, new, number in (("/*", "/* ", 1),
                                 ("  X-Frame-Options: DENY", "  X-Frame-Options: DENY ", 2),
                                 ("", "  ", 6)):
            with self.subTest(line=new):
                self.expect_fail(self.replace(old, new), f"line {number}: ends in a space", code=3)

    def test_spaces_after_colon_pass(self):
        for line in ("  X-Frame-Options:DENY", "  X-Frame-Options:   DENY", "    X-Frame-Options: DENY"):
            with self.subTest(line=line):
                code, text = self.run_gate(self.replace("  X-Frame-Options: DENY", line))
                self.assertEqual(code, 0, text)

    def test_url_or_path_under_rule_fails_closed(self):
        for line in ("  https://cleanlanguage.ai/nothing", "  /nothing", "  http://:host/*",
                     "  ftp://cleanlanguage.ai/", "  git+ssh://host/x", "  a.b-c://host/x",
                     "  Z9://host/x"):
            with self.subTest(line=line):
                lines = list(GOOD_LINES)
                lines.insert(3, line)
                self.expect_fail(lines, "line 4: an indented line looks like a URL or a path",
                                 code=3)

    def test_a_set_line_that_starts_with_a_bang_fails_closed(self):
        for line in ("  !X-Frame-Options: SAMEORIGIN", "  !!X-Frame-Options: DENY"):
            with self.subTest(line=line):
                lines = list(GOOD_LINES)
                lines.insert(3, line)
                self.expect_fail(lines, "line 4: a line that starts with '!' must be a detach",
                                 code=3)
        lines = list(GOOD_LINES)
        lines.insert(3, "  ! X-Frame-Options: DENY")
        self.expect_fail(lines, "line 4: not a 'Name: value' or '! Name' line", code=3)

    def test_a_detach_of_a_name_that_starts_with_a_bang_fails_closed(self):
        for line in ("  !!X-Frame-Options", "  ! !Strict-Transport-Security",
                     "  !!Cross-Origin-Opener-Policy"):
            with self.subTest(line=line):
                lines = list(GOOD_LINES)
                lines.insert(3, line)
                self.expect_fail(lines, "line 4: a detached header name starts with '!'",
                                 code=3)

    def test_header_in_first_column_fails_closed(self):
        cases = (
            (5, "Strict-Transport-Security: max-age=0", 6),
            (9, "X-Frame-Options: SAMEORIGIN", 10),
            (5, "! X-Frame-Options", 6),
            (12, "X-Content-Type-Options: nosniff", 13),
        )
        for where, line, number in cases:
            with self.subTest(line=line):
                fixture = list(GOOD_LINES)
                fixture.insert(where, line)
                code, text = self.run_gate(fixture)
                self.assertEqual(code, 3, text)
                self.assertEqual(
                    text,
                    f"check-headers: site/_headers line {number}: a first-column line is not a URL "
                    f"pattern: {line!r}; a URL pattern is a path that starts with '/' or a URL "
                    "that starts with 'https://', with no space, and a header line is indented\n")

    def test_first_column_line_outside_the_pattern_forms_fails_closed(self):
        for line in ("http://cleanlanguage.ai/*", "https://", "cleanlanguage.ai/*",
                     "/downloads/* X-Frame-Options: DENY", "https://:host/ *", "*"):
            with self.subTest(line=line):
                lines = GOOD_LINES + [line, "  Cache-Control: no-store"]
                self.expect_fail(lines, f"line 13: a first-column line is not a URL pattern: "
                                        f"{line!r}", code=3)

    def test_url_patterns_pass(self):
        for line in ("/", "/downloads/*", "/:splat", "https://:project.pages.dev/*",
                     "https://cleanlanguage.ai/sitemap.xml"):
            with self.subTest(line=line):
                code, text = self.run_gate(GOOD_LINES + [line, "  Cache-Control: no-store"])
                self.assertEqual(code, 0, text)
                self.assertEqual(text, (
                    "site/_headers sets X-Frame-Options, Permissions-Policy, "
                    "Cross-Origin-Opener-Policy and Content-Security-Policy exactly once, in "
                    "the /* rule, with the decided values, and carries no "
                    "X-Content-Type-Options, Referrer-Policy or Strict-Transport-Security "
                    "line.\n"))

    def test_first_column_comment_is_skipped(self):
        lines = list(GOOD_LINES)
        lines.insert(0, "# Strict-Transport-Security: max-age=0")
        code, text = self.run_gate(lines)
        self.assertEqual(code, 0, text)

    def test_carriage_return_at_end_without_line_feed_fails_closed(self):
        for data, number in ((("\n".join(GOOD_LINES) + "\r"), 12),
                             (("\r\n".join(GOOD_LINES) + "\r\n\r"), 13)):
            with self.subTest(data=data[-6:]):
                code, text = self.run_bytes(data.encode("utf-8"))
                self.assertEqual(code, 3, text)
                self.assertEqual(
                    text,
                    f"check-headers: site/_headers line {number}: holds the control character "
                    "U+000D; no control character may appear but 1 carriage return right "
                    "before a line feed\n")

    def test_no_final_line_feed_passes(self):
        code, text = self.run_bytes("\n".join(GOOD_LINES).encode("utf-8"))
        self.assertEqual(code, 0, text)

    def test_every_tchar_in_a_header_name_passes(self):
        name = "A!#$%&'*+.^_`|~09az-Z"
        for line in (f"  {name}: x", f"  ! {name}"):
            with self.subTest(line=line):
                code, text = self.run_gate(GOOD_LINES + [line])
                self.assertEqual(code, 0, text)

    def test_header_name_must_be_token(self):
        for line in ("  X-Frame(Options): DENY", "  X-Frame/Options: DENY",
                     "  X-Frame-Opt\u200bions: DENY", "  X-Frame-Options : DENY",
                     "  X-Fr\u00e9me-Options: DENY"):
            with self.subTest(line=line):
                lines = self.replace("  X-Frame-Options: DENY", line)
                self.expect_fail(lines, "line 2: not a 'Name: value' or '! Name' line", code=3)

    def test_each_delimiter_in_a_header_name_fails_closed(self):
        for char in '"(),/;<=>?@[\\]{} ':
            with self.subTest(char=char):
                lines = GOOD_LINES + [f"  X-Robots{char}Tag: noindex"]
                self.expect_fail(lines, "line 13: not a 'Name: value' or '! Name' line", code=3)
        for char in '"(),/:;<=>?@[\\]{}':
            with self.subTest(char=char, detach=True):
                lines = GOOD_LINES + [f"  ! X-Robots{char}Tag"]
                self.expect_fail(lines, "line 13: not a 'Name: value' or '! Name' line", code=3)

    def test_repository_headers_pass(self):
        gate.HEADERS = self._saved
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = gate.main()
        self.assertEqual(code, 0, out.getvalue())

    # Boundaries of the first-column and bang rules: the https:// scheme is
    # matched in lower case only, and the bang rule tests the whole line, so a
    # lone '!' as the name is still a set line that starts with '!'.

    def test_first_column_url_with_an_upper_case_scheme_fails_closed(self):
        for line in ("HTTPS://cleanlanguage.ai/*", "Https://cleanlanguage.ai/*"):
            with self.subTest(line=line):
                code, text = self.run_gate(GOOD_LINES + [line, "  Cache-Control: no-store"])
                self.assertEqual(code, 3, text)
                self.assertEqual(
                    text,
                    f"check-headers: site/_headers line 13: a first-column line is not a URL "
                    f"pattern: {line!r}; a URL pattern is a path that starts with '/' or a URL "
                    "that starts with 'https://', with no space, and a header line is indented\n")

    def test_a_set_line_whose_name_is_a_lone_bang_fails_closed(self):
        code, text = self.run_gate(GOOD_LINES + ["  !: x"])
        self.assertEqual(code, 3, text)
        self.assertEqual(
            text,
            "check-headers: site/_headers line 13: a line that starts with '!' must be a detach, "
            "'! Name' alone, not a header to set: '!: x'\n")

    def test_a_second_all_paths_rule_fails(self):
        # With no header line, after or before the full rule, and the 4 headers split 2 + 2.
        for lines in (GOOD_LINES + ["", "/*"], ["/*", ""] + GOOD_LINES, GOOD_LINES[:3] + ["", "/*"] + GOOD_LINES[3:]):
            with self.subTest(lines=lines):
                self.expect_fail(lines, f"site/_headers has 2 /* rules (lines 1, {lines.index('/*', 1) + 1}); it must have 1.")

    def test_an_instructions_rule_that_names_content_disposition_otherwise_fails(self):
        # Check 8: another file name, no attachment, a detach, also before or after the right line, or a second line
        # fails; a rule without the line passes.
        for size in ("", "-8k", "-11k", "-29k"):
            name = f"cleanlanguage-instructions{size}.md"
            good = f'  Content-Disposition: attachment; filename="{name}"'
            head = GOOD_LINES[:5] + ["", f"/downloads/{name}"]
            for rule in (['  Content-Disposition: attachment; filename="other.md"'], ["  Content-Disposition: inline"],
                         ["  ! Content-Disposition"], ["  ! Content-Disposition", good],
                         [good, "  ! Content-Disposition"], [good, good.lower()]):
                with self.subTest(name=name, rule=rule):
                    self.expect_fail(head + rule, f"rule (lines 8{', 9' * (len(rule) - 1)}) may name Content-Disposition "
                                                  f"only once, as '{good.strip()}'.")
            with self.subTest(name=name, rule="none"):
                self.assertEqual(self.run_gate(head + ["  X-Robots-Tag: noindex"])[0], 0)

    def test_the_full_url_of_an_instructions_file_is_held_to_its_name(self):
        # Check 8 under https://, a host and the path: another file name and a detach before or after the right line
        # fail, and the file's own name passes, alone and beside the path with its right line.
        for host in ("cleanlanguage.ai", ":project.pages.dev"):
            for size in ("", "-8k", "-11k", "-29k"):
                name = f"cleanlanguage-instructions{size}.md"
                good = f'  Content-Disposition: attachment; filename="{name}"'
                head = GOOD_LINES[:5] + ["", f"https://{host}/downloads/{name}"]
                for rule in (['  Content-Disposition: attachment; filename="other.md"'], ["  ! Content-Disposition", good],
                             [good, "  ! Content-Disposition"]):
                    with self.subTest(host=host, name=name, rule=rule):
                        self.expect_fail(head + rule,
                                         f"the https://{host}/downloads/{name} rule (lines 8{', 9' * (len(rule) - 1)}) may "
                                         f"name Content-Disposition only once, as '{good.strip()}'.")
                with self.subTest(host=host, name=name, rule="own name"):
                    self.assertEqual(self.run_gate(head + [good])[0], 0)
        name = "cleanlanguage-instructions.md"
        good = f'  Content-Disposition: attachment; filename="{name}"'
        with self.subTest(rule="path and full URL"):
            self.assertEqual(self.run_gate(GOOD_LINES[:5] + ["", f"/downloads/{name}", good, "",
                                                             f"https://cleanlanguage.ai/downloads/{name}", good])[0], 0)


class DraftRuleTest(unittest.TestCase):
    """Check 5: exactly the staged draft's /draft/* rule is accepted, and nothing wider."""

    # The fixture helpers of HeadersGateTest, borrowed without inheriting its tests.
    setUp = HeadersGateTest.setUp
    tearDown = HeadersGateTest.tearDown
    run_gate = HeadersGateTest.run_gate
    run_bytes = HeadersGateTest.run_bytes
    expect_fail = HeadersGateTest.expect_fail

    def with_draft(self, draft):
        return GOOD_LINES + draft

    def test_exact_draft_rule_passes(self):
        code, text = self.run_gate(self.with_draft(DRAFT_LINES))
        self.assertEqual(code, 0, text)

    def test_draft_rule_header_names_compare_without_case(self):
        lines = [line.replace("Content-Security-Policy", "content-security-policy") for line in DRAFT_LINES]
        code, text = self.run_gate(self.with_draft(lines))
        self.assertEqual(code, 0, text)

    def test_draft_policy_with_another_value_fails(self):
        for value in (DRAFT_CSP + "; worker-src *", DRAFT_CSP.replace("'unsafe-inline' ", "'unsafe-inline' 'unsafe-eval' "),
                      DRAFT_CSP.replace("default-src 'none'", "default-src *")):
            with self.subTest(value=value):
                lines = list(DRAFT_LINES)
                lines[3] = f"  Content-Security-Policy: {value}"
                self.expect_fail(self.with_draft(lines), "the /draft/* rule")

    def test_draft_policy_without_detach_fails(self):
        lines = [line for line in DRAFT_LINES if "!" not in line]
        self.expect_fail(self.with_draft(lines), "the /draft/* rule")

    def test_detach_after_draft_policy_fails(self):
        lines = list(DRAFT_LINES)
        lines[2], lines[3] = lines[3], lines[2]
        self.expect_fail(self.with_draft(lines), "the /draft/* rule")

    def test_draft_rule_without_noindex_fails(self):
        self.expect_fail(self.with_draft(DRAFT_LINES[:-1]), "the /draft/* rule")

    def test_draft_rule_with_another_header_fails(self):
        for extra in ("  Cache-Control: no-store", "  X-Frame-Options: DENY", "  ! X-Frame-Options", "  Referrer-Policy: no-referrer"):
            with self.subTest(extra=extra):
                self.expect_fail(self.with_draft(DRAFT_LINES + [extra]), "the /draft/* rule")

    def test_draft_rule_repeated_fails(self):
        self.expect_fail(self.with_draft(DRAFT_LINES + DRAFT_LINES), "the /draft/* rule")

    def test_detach_alone_fails(self):
        self.expect_fail(self.with_draft(DRAFT_LINES[:3]), "the /draft/* rule")

    def test_a_headerless_split_or_respelled_draft_rule_fails(self):
        # 1 with no header line, alone or after the exact rule; the 3 lines split 1+2, 2+1 and 1+1+1; another case.
        bare, top = ["", "/draft/*"], DRAFT_LINES[:3]
        for draft, lines in ((bare, "14"), (DRAFT_LINES + bare, "14, 15, 16, 17, 19"),
                             (top + bare + DRAFT_LINES[3:], "14, 15, 17, 18, 19"),
                             (DRAFT_LINES[:4] + bare + DRAFT_LINES[4:], "14, 15, 16, 18, 19"),
                             (top + bare + DRAFT_LINES[3:4] + bare + DRAFT_LINES[4:], "14, 15, 17, 18, 20, 21"),
                             (["", "/Draft/*"], "14"), (["", "/DRAFT/*", "  Cache-Control: no-store"], "14"),
                             (DRAFT_LINES + ["", "/Draft/*"], "14, 15, 16, 17, 19")):
            with self.subTest(draft=draft):
                self.expect_fail(self.with_draft(draft), f"the /draft/* rule (lines {lines}) must be 1 rule, spelled as here,")

    def test_same_lines_under_another_pattern_fail(self):
        for pattern in ("/draft/", "/draft/assets/*", "/preview/*"):
            with self.subTest(pattern=pattern):
                lines = list(DRAFT_LINES)
                lines[1] = pattern
                self.expect_fail(self.with_draft(lines), f"{pattern} detaches Content-Security-Policy; only 1 set line")

    def test_noindex_detached_under_draft_fails(self):
        # A later rule on a narrower draft path that detaches X-Robots-Tag re-exposes the draft to indexing.
        self.expect_fail(self.with_draft(DRAFT_LINES + ["", "/draft/install/*", "  ! X-Robots-Tag"]),
                         "/draft/install/* detaches X-Robots-Tag")

    def test_noindex_detached_anywhere_fails(self):
        for pattern in ("/*", "/sitemap.xml", "https://cleanlanguage.ai/*"):
            with self.subTest(pattern=pattern):
                self.expect_fail(self.with_draft(DRAFT_LINES + ["", pattern, "  ! X-Robots-Tag"]), "detaches X-Robots-Tag")

    def test_noindex_changed_where_the_draft_is_served_fails(self):
        # "/" and a path-less full URL pin the root case of reaches_draft (path == "/").
        for pattern in ("/draft/install/*", "/draft/", "/*", "/:page/*", "https://cleanlanguage.ai/draft/*",
                        "/", "https://cleanlanguage.ai"):
            with self.subTest(pattern=pattern):
                self.expect_fail(self.with_draft(DRAFT_LINES + ["", pattern, "  X-Robots-Tag: all"]),
                                 "sets X-Robots-Tag where the draft is served")

    def test_noindex_changed_under_a_draft_pattern_in_another_case_fails(self):
        # Whether Pages matches patterns case-sensitively is not established, so /Draft/ counts as the draft.
        for pattern in ("/Draft/*", "/DRAFT/install/*", "https://cleanlanguage.ai/Draft/*"):
            with self.subTest(pattern=pattern):
                self.expect_fail(self.with_draft(DRAFT_LINES + ["", pattern, "  X-Robots-Tag: all"]),
                                 "sets X-Robots-Tag where the draft is served")

    def test_noindex_changed_under_a_mid_segment_splat_or_placeholder_fails(self):
        # A * or : anywhere in the first segment counts as reaching the draft (fail closed).
        for pattern in ("/d:x/*", "/dr*", "/x*y/install/*"):
            with self.subTest(pattern=pattern):
                self.expect_fail(self.with_draft(DRAFT_LINES + ["", pattern, "  X-Robots-Tag: all"]),
                                 "sets X-Robots-Tag where the draft is served")

    def test_noindex_on_other_paths_passes(self):
        # The download files' own noindex (GOOD_LINES) and another live path stay allowed.
        code, text = self.run_gate(self.with_draft(DRAFT_LINES + ["", "/sitemap-old.xml", "  X-Robots-Tag: noindex"]))
        self.assertEqual(code, 0, text)

    def test_draft_rule_does_not_relax_the_site_wide_rule(self):
        csp = next(line for line in GOOD_LINES if "Content-Security-Policy" in line)
        lines = [line for line in GOOD_LINES if line != csp] + DRAFT_LINES
        self.expect_fail(lines, "the /* rule sets Content-Security-Policy 0 times")


PLUGIN = "cleanlanguage-plugin-1.0.15.zip"
PLUGIN_LINES = [
    "",
    f"/downloads/{PLUGIN}",
    "  Content-Type: application/zip",
    f'  Content-Disposition: attachment; filename="{PLUGIN}"',
    "  X-Robots-Tag: noindex",
    "  Cache-Control: public, max-age=31536000, immutable",
]
SUMS_LINES = [
    "",
    "/downloads/SHA256SUMS",
    "  Content-Type: text/plain; charset=utf-8",
    "  X-Robots-Tag: noindex",
    "  Cache-Control: public, max-age=300",
]


def rule_line(rule):
    """The line number of the pattern line of rule (PLUGIN_LINES or SUMS_LINES) in GOOD_LINES + PLUGIN_LINES +
    SUMS_LINES."""
    return len(GOOD_LINES) + 2 + (len(PLUGIN_LINES) if rule is SUMS_LINES else 0)


class OwnedRulesTest(unittest.TestCase):
    """Check 7: each rule that tools/set-release-links.py owns is present, exactly, when its file is hosted under
    site/downloads/, and absent when it is not; while nothing is hosted (the unhosted state) neither is present."""

    setUp = HeadersGateTest.setUp
    tearDown = HeadersGateTest.tearDown
    run_gate = HeadersGateTest.run_gate
    run_bytes = HeadersGateTest.run_bytes
    expect_fail = HeadersGateTest.expect_fail

    def host(self, *names):
        downloads = gate.HEADERS.parent / "downloads"
        downloads.mkdir(exist_ok=True)
        for name in names:
            (downloads / name).write_bytes(b"hosted\n")

    def test_unhosted_state_with_no_owned_rule_passes(self):
        self.assertFalse((gate.HEADERS.parent / "downloads").exists())
        code, text = self.run_gate(GOOD_LINES)
        self.assertEqual(code, 0, text)

    def test_both_rules_for_both_hosted_files_pass(self):
        self.host(PLUGIN, "SHA256SUMS")
        code, text = self.run_gate(GOOD_LINES + PLUGIN_LINES + SUMS_LINES)
        self.assertEqual(code, 0, text)

    def test_a_hosted_file_without_its_rule_fails(self):
        self.host(PLUGIN, "SHA256SUMS")
        self.expect_fail(GOOD_LINES + SUMS_LINES,
                         f"site/downloads/{PLUGIN} is hosted, but site/_headers has no /downloads/{PLUGIN} rule.")
        self.expect_fail(GOOD_LINES + PLUGIN_LINES,
                         "site/downloads/SHA256SUMS is hosted, but site/_headers has no /downloads/SHA256SUMS rule.")

    def test_a_rule_without_its_hosted_file_fails(self):
        # The unhosted state and the converse direction: either owned rule with nothing hosted fails, naming its
        # pattern.
        for lines, pattern in ((PLUGIN_LINES, f"/downloads/{PLUGIN}"), (SUMS_LINES, "/downloads/SHA256SUMS")):
            with self.subTest(pattern=pattern):
                self.expect_fail(GOOD_LINES + lines,
                                 f"site/_headers has a {pattern} rule, but no such file is hosted under site/downloads/.")

    def test_a_rule_for_another_version_or_a_placeholder_fails(self):
        self.host(PLUGIN, "SHA256SUMS")
        for pattern in ("/downloads/cleanlanguage-plugin-1.0.14.zip", "/downloads/cleanlanguage-plugin-*",
                        "/downloads/cleanlanguage-plugin-:version.zip"):
            with self.subTest(pattern=pattern):
                lines = [pattern if line == f"/downloads/{PLUGIN}" else line for line in PLUGIN_LINES]
                self.expect_fail(GOOD_LINES + lines + SUMS_LINES,
                                 f"site/_headers has a {pattern} rule, but no such file is hosted")

    def test_a_rule_with_another_line_fails(self):
        self.host(PLUGIN, "SHA256SUMS")
        cases = [
            (PLUGIN_LINES, 2, "  Content-Type: application/octet-stream"),
            (PLUGIN_LINES, 3, '  Content-Disposition: attachment; filename=":splat"'),
            (PLUGIN_LINES, 4, "  X-Robots-Tag: all"),
            (PLUGIN_LINES, 5, "  Cache-Control: public, max-age=300"),
            (SUMS_LINES, 2, "  Content-Type: text/plain"),
            (SUMS_LINES, 4, "  Cache-Control: public, max-age=31536000, immutable"),
        ]
        for rule, index, line in cases:
            with self.subTest(line=line):
                changed = list(rule)
                changed[index] = line
                lines = GOOD_LINES + (changed + SUMS_LINES if rule is PLUGIN_LINES else PLUGIN_LINES + changed)
                self.expect_fail(lines, f"the {rule[1]} rule (lines ")

    def test_a_rule_with_an_extra_or_missing_line_or_order_fails(self):
        self.host(PLUGIN, "SHA256SUMS")
        # The extra line sets X-Download-Options, a header no check but check 7 refuses: not 1 of the 4 headers of
        # check 2, not 1 of the 3 of check 4 and not X-Robots-Tag, so check 7's message is the only problem.
        with self.subTest(extra="X-Download-Options"):
            code, text = self.run_gate(GOOD_LINES + PLUGIN_LINES + ["  X-Download-Options: noopen"] + SUMS_LINES)
            first = len(GOOD_LINES) + 3
            self.assertEqual(code, 1, text)
            self.assertEqual(text, (
                "site/_headers problems found:\n"
                f"  - the /downloads/{PLUGIN} rule (lines {', '.join(str(n) for n in range(first, first + 5))}) must "
                f"be exactly 'content-type: application/zip', 'content-disposition: attachment; filename=\"{PLUGIN}\"', "
                "'x-robots-tag: noindex', 'cache-control: public, max-age=31536000, immutable', in that order (header "
                "names in any case), and nothing else.\n"))
        swapped = list(SUMS_LINES)
        swapped[2], swapped[3] = swapped[3], swapped[2]
        for lines in (PLUGIN_LINES[:-1] + SUMS_LINES, PLUGIN_LINES + swapped, PLUGIN_LINES + SUMS_LINES + SUMS_LINES):
            with self.subTest(lines=lines):
                self.expect_fail(GOOD_LINES + lines, "rule (lines ")

    def test_a_headerless_owned_pattern_line_fails(self):
        # An owned pattern line with no header line under it is still a rule check 7 reads: for a file that is not
        # hosted it fails as any rule for a file that is not hosted does (nothing hosted, a previous version's zip,
        # the unversioned name), and beside the full rule of a hosted file it is a second rule for that file.
        for pattern in ("/downloads/SHA256SUMS", f"/downloads/{PLUGIN}", "/downloads/cleanlanguage-plugin-1.0.14.zip",
                        "/downloads/cleanlanguage-plugin-latest.zip"):
            with self.subTest(pattern=pattern, hosted="nothing"):
                self.expect_fail(GOOD_LINES + ["", pattern],
                                 f"site/_headers has a {pattern} rule, but no such file is hosted under site/downloads/.")
        self.host(PLUGIN, "SHA256SUMS")
        for pattern, rule in (("/downloads/SHA256SUMS", SUMS_LINES), (f"/downloads/{PLUGIN}", PLUGIN_LINES)):
            with self.subTest(pattern=pattern, hosted="both"):
                first = len(GOOD_LINES) + len(PLUGIN_LINES) + len(SUMS_LINES) + 2
                self.expect_fail(GOOD_LINES + PLUGIN_LINES + SUMS_LINES + ["", pattern],
                                 f"site/_headers has 2 {pattern} rules (lines {rule_line(rule)}, {first}); "
                                 "it must have 1.")

    def test_an_owned_rule_split_across_blocks_fails(self):
        # The header lines of 1 owned rule, in order, split between 2 or 3 rules of its pattern, with or without
        # another rule between them, fail check 7 as 2 or more rules for 1 file, where every header line taken
        # together would match the rule.
        self.host(PLUGIN, "SHA256SUMS")
        for rule in (PLUGIN_LINES, SUMS_LINES):
            for cut, between in ((3, []), (3, ["", "/downloads/*", "  X-Robots-Tag: noindex"]), (4, [])):
                with self.subTest(pattern=rule[1], cut=cut, between=between):
                    split = rule[:cut] + between + ["", rule[1]] + rule[cut:]
                    other = SUMS_LINES if rule is PLUGIN_LINES else PLUGIN_LINES
                    code, text = self.run_gate(GOOD_LINES + split + other)
                    self.assertEqual(code, 1, text)
                    self.assertIn(f"site/_headers has 2 {rule[1]} rules (lines ", text)
        with self.subTest(pattern=SUMS_LINES[1], parts=3):
            split = SUMS_LINES[:3] + ["", SUMS_LINES[1], SUMS_LINES[3], "", SUMS_LINES[1], SUMS_LINES[4]]
            self.expect_fail(GOOD_LINES + PLUGIN_LINES + split, "site/_headers has 3 /downloads/SHA256SUMS rules")

    def test_a_blank_line_inside_an_owned_rule_fails_closed(self):
        # 1 blank line inside either owned rule, between its pattern line and its first header line or between 2 of its
        # header lines, in an otherwise consistent hosted tree: a blank line ends a rule, so the header line after it
        # sits under no URL pattern and check 7 refuses the file (exit 3), naming that line. tools/set-release-links.py
        # reads a blank line as the end of a rule too, and refuses such a block itself (exit 2), naming the header line
        # that opens it, before check 7 runs.
        self.host(PLUGIN, "SHA256SUMS")
        for rule in (PLUGIN_LINES, SUMS_LINES):
            for index in (2, 3):
                with self.subTest(pattern=rule[1], blank_before=rule[index]):
                    split = rule[:index] + [""] + rule[index:]
                    lines = GOOD_LINES + (split + SUMS_LINES if rule is PLUGIN_LINES else PLUGIN_LINES + split)
                    number = len(GOOD_LINES) + (0 if rule is PLUGIN_LINES else len(PLUGIN_LINES)) + index + 2
                    self.assertEqual(lines[number - 1], rule[index])
                    self.expect_fail(lines, f"check-headers: site/_headers line {number}: a header line follows a "
                                     "blank line, which ends a rule; no blank line may sit inside a rule\n", code=3)

    def test_an_owned_rule_after_a_comment_line_in_its_block_passes(self):
        # A comment line inside the 1 rule of a hosted file leaves it 1 rule.
        self.host(PLUGIN, "SHA256SUMS")
        commented = SUMS_LINES[:3] + ["  # served as text"] + SUMS_LINES[3:]
        code, text = self.run_gate(GOOD_LINES + PLUGIN_LINES + ["", "# checksums"] + commented[1:])
        self.assertEqual(code, 0, text)

    def test_a_hosted_name_that_is_not_a_regular_file_fails_closed(self):
        (gate.HEADERS.parent / "downloads" / "SHA256SUMS").mkdir(parents=True)
        self.expect_fail(GOOD_LINES, "check-headers: site/downloads/SHA256SUMS is not a regular file", code=3)

    def test_a_hosted_name_held_by_a_link_or_a_fifo_fails_closed(self):
        # Each hosted name, alone in an otherwise consistent hosted tree, made a symbolic link to a regular file of
        # the right bytes inside the tree or a fifo: check 7 refuses it (exit 3), naming it, never following the link.
        for name in ("SHA256SUMS", PLUGIN):
            for kind in ("link", "fifo"):
                with self.subTest(name=name, kind=kind):
                    self.tearDown()
                    self.setUp()
                    self.host(PLUGIN, "SHA256SUMS")
                    entry = gate.HEADERS.parent / "downloads" / name
                    entry.unlink()
                    if kind == "link":
                        target = gate.HEADERS.parent / "elsewhere" / name
                        target.parent.mkdir()
                        target.write_bytes(b"hosted\n")
                        entry.symlink_to(target)
                    else:
                        if not hasattr(os, "mkfifo"):
                            self.skipTest("this host cannot make a fifo")
                        os.mkfifo(entry)
                    self.expect_fail(GOOD_LINES + PLUGIN_LINES + SUMS_LINES,
                                     f"check-headers: site/downloads/{name} is not a regular file\n", code=3)

    def test_a_linked_downloads_folder_fails_closed(self):
        # A site/downloads that is a symbolic link to an empty folder elsewhere is refused (exit 3), never listed
        # through the link, where a listing through it found nothing hosted and passed.
        elsewhere = Path(self._tmp.name) / "elsewhere"
        elsewhere.mkdir()
        (gate.HEADERS.parent / "downloads").symlink_to(elsewhere, target_is_directory=True)
        self.expect_fail(GOOD_LINES, "check-headers: site/downloads could not be listed: it is not a folder", code=3)

    def test_a_broken_link_at_site_downloads_fails_closed(self):
        # A site/downloads that is a symbolic link to nothing is refused (exit 3), never read as the unhosted state.
        (gate.HEADERS.parent / "downloads").symlink_to(Path(self._tmp.name) / "missing", target_is_directory=True)
        self.expect_fail(GOOD_LINES, "check-headers: site/downloads could not be listed: it is not a folder", code=3)

    def test_a_link_at_site_downloads_to_a_consistent_outside_folder_fails_closed(self):
        # A site/downloads that is a symbolic link to a folder outside the tree holding both hosted files, with both
        # owned rules present, is refused (exit 3), never listed through the link.
        elsewhere = Path(self._tmp.name) / "elsewhere"
        elsewhere.mkdir()
        for name in (PLUGIN, "SHA256SUMS"):
            (elsewhere / name).write_bytes(b"hosted\n")
        (gate.HEADERS.parent / "downloads").symlink_to(elsewhere, target_is_directory=True)
        self.expect_fail(GOOD_LINES + PLUGIN_LINES + SUMS_LINES,
                         "check-headers: site/downloads could not be listed: it is not a folder", code=3)

    def test_a_link_at_site_itself_fails_closed(self):
        # site/ made a symbolic link, to a consistent folder outside the tree (a passing _headers with both owned rules
        # and both hosted files) and to a missing target: each is refused (exit 3), naming site, and nothing under it
        # is read through the link.
        elsewhere = Path(self._tmp.name) / "elsewhere"
        (elsewhere / "downloads").mkdir(parents=True)
        for name in (PLUGIN, "SHA256SUMS"):
            (elsewhere / "downloads" / name).write_bytes(b"hosted\n")
        (elsewhere / "_headers").write_bytes(("\n".join(GOOD_LINES + PLUGIN_LINES + SUMS_LINES) + "\n").encode("utf-8"))
        site = Path(self._tmp.name) / "site"
        gate.HEADERS = elsewhere / "_headers"
        self.assertEqual(self.run_bytes(gate.HEADERS.read_bytes())[0], 0)
        for target in ("elsewhere", "missing"):
            with self.subTest(target=target):
                site.symlink_to(Path(self._tmp.name) / target, target_is_directory=True)
                gate.HEADERS = site / "_headers"
                out, err = io.StringIO(), io.StringIO()
                try:
                    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                        try:
                            code = gate.main()
                        except SystemExit as stop:
                            code = stop.code
                finally:
                    site.unlink()
                self.assertEqual(code, 3, out.getvalue() + err.getvalue())
                self.assertIn("check-headers: site could not be read: it is not a folder", err.getvalue())

    def test_a_missing_site_fails_closed_as_unreadable(self):
        # With no site/ at all, the lstat of site/ fails: the gate refuses (exit 3), naming site and the error, and
        # never ends in a traceback.
        gate.HEADERS = Path(self._tmp.name) / "no-site" / "_headers"
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = gate.main()
            except SystemExit as stop:
                code = stop.code
        self.assertEqual(code, 3, out.getvalue() + err.getvalue())
        self.assertIn("check-headers: site could not be read: [Errno 2] No such file or directory", err.getvalue())


SKILL = "cleanlanguage-1.0.15.zip"
SKILL_LINES = [
    "",
    f"/downloads/{SKILL}",
    "  Content-Type: application/zip",
    f'  Content-Disposition: attachment; filename="{SKILL}"',
    "  X-Robots-Tag: noindex",
    "  Cache-Control: public, max-age=31536000, immutable",
]
SIDECAR = f"{SKILL}.sha256"
SIDECAR_LINES = [
    "",
    f"/downloads/{SIDECAR}",
    "  Content-Type: text/plain; charset=utf-8",
    "  X-Robots-Tag: noindex",
    "  Cache-Control: public, max-age=31536000, immutable",
]


def zip_rule_lines(name):
    """The owned rule of the hosted zip ``name``, a blank separator line first."""
    return ["", f"/downloads/{name}", "  Content-Type: application/zip",
            f'  Content-Disposition: attachment; filename="{name}"', "  X-Robots-Tag: noindex",
            "  Cache-Control: public, max-age=31536000, immutable"]


def sidecar_rule_lines(name):
    """The owned rule of the hosted .zip.sha256 sidecar ``name``, a blank separator line first."""
    return ["", f"/downloads/{name}", "  Content-Type: text/plain; charset=utf-8", "  X-Robots-Tag: noindex",
            "  Cache-Control: public, max-age=31536000, immutable"]


class PairedOwnedRulesTest(unittest.TestCase):
    """Check 7, the paired layout: the hosted skill zip and each .zip.sha256 sidecar demand their exact owned rules,
    a rule for an unhosted name of either shape fails, and the 4 hosted cleanlanguage-instructions static files are
    never claimed as owned names (OWNED_PATTERN excludes those 4 exact names, and SKILL_ZIP is version-anchored)."""

    setUp = HeadersGateTest.setUp
    tearDown = HeadersGateTest.tearDown
    run_gate = HeadersGateTest.run_gate
    run_bytes = HeadersGateTest.run_bytes
    expect_fail = HeadersGateTest.expect_fail
    host = OwnedRulesTest.host

    def test_rules_for_the_hosted_skill_zip_and_sidecar_pass(self):
        # The whole pair is hosted: a skill-family file makes the layout paired, so every hosted version's pair is
        # due (PairLatchTest) and the passing fixture of the owned rules hosts all 4 files with their rules.
        self.host(SKILL, SIDECAR, PLUGIN, f"{PLUGIN}.sha256", "SHA256SUMS")
        code, text = self.run_gate(GOOD_LINES + SKILL_LINES + SIDECAR_LINES + PLUGIN_LINES
                                   + sidecar_rule_lines(f"{PLUGIN}.sha256") + SUMS_LINES)
        self.assertEqual(code, 0, text)

    def test_a_hosted_skill_zip_or_sidecar_without_its_rule_fails(self):
        self.host(SKILL, SIDECAR, "SHA256SUMS")
        self.expect_fail(GOOD_LINES + SIDECAR_LINES + SUMS_LINES,
                         f"site/downloads/{SKILL} is hosted, but site/_headers has no /downloads/{SKILL} rule.")
        self.expect_fail(GOOD_LINES + SKILL_LINES + SUMS_LINES,
                         f"site/downloads/{SIDECAR} is hosted, but site/_headers has no /downloads/{SIDECAR} rule.")

    def test_a_skill_rule_without_its_hosted_file_fails(self):
        for lines, pattern in ((SKILL_LINES, f"/downloads/{SKILL}"), (SIDECAR_LINES, f"/downloads/{SIDECAR}")):
            with self.subTest(pattern):
                self.expect_fail(GOOD_LINES + lines,
                                 f"site/_headers has a {pattern} rule, but no such file is hosted under "
                                 f"site/downloads/.")

    def test_a_sidecar_rule_with_a_zip_content_type_fails(self):
        self.host(SKILL, SIDECAR, "SHA256SUMS")
        lines = [line.replace("text/plain; charset=utf-8", "application/zip") if lines is SIDECAR_LINES else line
                 for lines in (GOOD_LINES, SKILL_LINES, SIDECAR_LINES, SUMS_LINES) for line in lines]
        self.expect_fail(lines, f"the /downloads/{SIDECAR} rule")

    def test_a_plugin_sidecar_demands_its_rule(self):
        self.host(f"{PLUGIN}.sha256")
        self.expect_fail(GOOD_LINES, f"site/downloads/{PLUGIN}.sha256 is hosted, but site/_headers has no "
                                     f"/downloads/{PLUGIN}.sha256 rule.")

    def test_the_instructions_files_are_not_claimed(self):
        # cleanlanguage-instructions.md and its 3 size-labelled renderings are the 4 exact names that OWNED_PATTERN
        # excludes, and the version anchor of SKILL_ZIP matches none of them. The case hosts them 1 after another,
        # until all 4 are hosted: each time the gate demands no owned rule, and the rule of the first name in
        # GOOD_LINES is not an owned pattern.
        for name in ("cleanlanguage-instructions.md", "cleanlanguage-instructions-8k.md",
                     "cleanlanguage-instructions-11k.md", "cleanlanguage-instructions-29k.md"):
            with self.subTest(name):
                self.host(name)
                code, text = self.run_gate(GOOD_LINES)
                self.assertEqual(code, 0, text)
                self.assertIsNone(gate.OWNED_PATTERN.fullmatch(f"/downloads/{name}"))
                self.assertIsNone(gate.SKILL_ZIP.fullmatch(name))


class PairLatchTest(unittest.TestCase):
    """Check 7's pair latch: a hosted pair member of either family, a zip or a .zip.sha256 sidecar, at or above
    FIRST_PAIRED_VERSION demands the 3 other files of its pair, whatever state the site is in, so the plugin-only
    layout rolled back after pairs shipped, a lone skill zip and a lone sidecar each fail this gate on its own;
    any hosted skill-family file or sidecar, anywhere in the layout, makes the layout paired (as is_paired of
    tools/set-release-links.py and check 9 read it) and so makes every hosted version's whole pair due, and only
    1 lone plugin zip kept from before pairs were hosted, below the latch and with no pair member of any version
    beside it, passes; SHA256SUMS is hosted exactly while any family name is. The rules of a near-miss owned name,
    a near-miss instructions name included, are refused while no such file is hosted (the broadened OWNED_PATTERN),
    and an entry at a real instructions file name that is not a regular file exits 3."""

    setUp = HeadersGateTest.setUp
    tearDown = HeadersGateTest.tearDown
    run_gate = HeadersGateTest.run_gate
    run_bytes = HeadersGateTest.run_bytes
    expect_fail = HeadersGateTest.expect_fail
    host = OwnedRulesTest.host

    LATCHED = "cleanlanguage-plugin-1.0.19.zip"

    def test_a_plugin_zip_at_the_latch_without_its_pair_fails(self):
        self.host(self.LATCHED, "SHA256SUMS")
        self.expect_fail(GOOD_LINES + zip_rule_lines(self.LATCHED) + SUMS_LINES,
                         "site/downloads/cleanlanguage-plugin-1.0.19.zip is hosted without "
                         "site/downloads/cleanlanguage-1.0.19.zip, site/downloads/cleanlanguage-1.0.19.zip.sha256, "
                         "site/downloads/cleanlanguage-plugin-1.0.19.zip.sha256; from version 1.0.19 a hosted "
                         "version is a complete pair, both zips and both .zip.sha256 sidecars.")

    def test_a_complete_pair_at_the_latch_passes(self):
        skill = "cleanlanguage-1.0.19.zip"
        self.host(skill, f"{skill}.sha256", self.LATCHED, f"{self.LATCHED}.sha256", "SHA256SUMS")
        lines = (GOOD_LINES + zip_rule_lines(skill) + sidecar_rule_lines(f"{skill}.sha256")
                 + zip_rule_lines(self.LATCHED) + sidecar_rule_lines(f"{self.LATCHED}.sha256") + SUMS_LINES)
        code, text = self.run_gate(lines)
        self.assertEqual(code, 0, text)

    def test_a_lone_plugin_zip_below_the_latch_passes(self):
        name = "cleanlanguage-plugin-1.0.18.zip"
        self.host(name, "SHA256SUMS")
        code, text = self.run_gate(GOOD_LINES + zip_rule_lines(name) + SUMS_LINES)
        self.assertEqual(code, 0, text)

    def test_a_skill_zip_at_the_latch_without_its_pair_fails(self):
        skill = "cleanlanguage-1.0.19.zip"
        self.host(skill, "SHA256SUMS")
        self.expect_fail(GOOD_LINES + zip_rule_lines(skill) + SUMS_LINES,
                         "site/downloads/cleanlanguage-1.0.19.zip is hosted without "
                         "site/downloads/cleanlanguage-1.0.19.zip.sha256, "
                         "site/downloads/cleanlanguage-plugin-1.0.19.zip, "
                         "site/downloads/cleanlanguage-plugin-1.0.19.zip.sha256; from version 1.0.19 a hosted "
                         "version is a complete pair, both zips and both .zip.sha256 sidecars.")

    def test_a_sidecar_at_the_latch_without_its_pair_fails(self):
        sidecar = f"{self.LATCHED}.sha256"
        self.host(sidecar, "SHA256SUMS")
        self.expect_fail(GOOD_LINES + sidecar_rule_lines(sidecar) + SUMS_LINES,
                         "site/downloads/cleanlanguage-plugin-1.0.19.zip.sha256 is hosted without "
                         "site/downloads/cleanlanguage-1.0.19.zip, site/downloads/cleanlanguage-1.0.19.zip.sha256, "
                         "site/downloads/cleanlanguage-plugin-1.0.19.zip; from version 1.0.19 a hosted "
                         "version is a complete pair, both zips and both .zip.sha256 sidecars.")

    def test_a_skill_zip_below_the_latch_without_its_pair_fails(self):
        skill = "cleanlanguage-1.0.18.zip"
        self.host(skill, "SHA256SUMS")
        self.expect_fail(GOOD_LINES + zip_rule_lines(skill) + SUMS_LINES,
                         "site/downloads/cleanlanguage-1.0.18.zip is hosted without "
                         "site/downloads/cleanlanguage-1.0.18.zip.sha256, "
                         "site/downloads/cleanlanguage-plugin-1.0.18.zip, "
                         "site/downloads/cleanlanguage-plugin-1.0.18.zip.sha256; a hosted skill-family file or "
                         ".zip.sha256 sidecar makes the whole pair of version 1.0.18 due, both zips and both "
                         ".zip.sha256 sidecars.")

    def test_a_plugin_sidecar_below_the_latch_without_its_pair_fails(self):
        name = "cleanlanguage-plugin-1.0.18.zip"
        self.host(name, f"{name}.sha256", "SHA256SUMS")
        self.expect_fail(GOOD_LINES + zip_rule_lines(name) + sidecar_rule_lines(f"{name}.sha256") + SUMS_LINES,
                         "site/downloads/cleanlanguage-plugin-1.0.18.zip is hosted without "
                         "site/downloads/cleanlanguage-1.0.18.zip, site/downloads/cleanlanguage-1.0.18.zip.sha256; "
                         "a hosted skill-family file or .zip.sha256 sidecar makes the whole pair of version 1.0.18 "
                         "due, both zips and both .zip.sha256 sidecars.")

    def test_a_lone_plugin_zip_beside_another_versions_pair_fails(self):
        # The layout-wide trigger: the complete 1.0.19 pair makes the layout paired, so the un-evicted lone
        # 1.0.18 plugin zip beside it misses its own pair and fails, as is_paired of the writer and check 9 read
        # the same tree.
        skill = "cleanlanguage-1.0.19.zip"
        kept = "cleanlanguage-plugin-1.0.18.zip"
        self.host(skill, f"{skill}.sha256", self.LATCHED, f"{self.LATCHED}.sha256", kept, "SHA256SUMS")
        lines = (GOOD_LINES + zip_rule_lines(skill) + sidecar_rule_lines(f"{skill}.sha256")
                 + zip_rule_lines(self.LATCHED) + sidecar_rule_lines(f"{self.LATCHED}.sha256")
                 + zip_rule_lines(kept) + SUMS_LINES)
        self.expect_fail(lines,
                         "site/downloads/cleanlanguage-plugin-1.0.18.zip is hosted without "
                         "site/downloads/cleanlanguage-1.0.18.zip, site/downloads/cleanlanguage-1.0.18.zip.sha256, "
                         "site/downloads/cleanlanguage-plugin-1.0.18.zip.sha256; a hosted skill-family file or "
                         ".zip.sha256 sidecar makes the whole pair of version 1.0.18 due, both zips and both "
                         ".zip.sha256 sidecars.")

    def test_a_hosted_family_without_sha256sums_fails(self):
        # SHA256SUMS is the record of the hosted zips: a hosted family name without it fails, the zip and the sidecar
        # of either family, below the latch as at it.
        for name in ("cleanlanguage-plugin-1.0.18.zip", self.LATCHED, "cleanlanguage-1.0.19.zip",
                     "cleanlanguage-1.0.19.zip.sha256", f"{self.LATCHED}.sha256", "cleanlanguage-1.0.18.zip",
                     "cleanlanguage-1.0.18.zip.sha256", "cleanlanguage-plugin-1.0.18.zip.sha256"):
            with self.subTest(name=name):
                self.tearDown()
                self.setUp()
                self.host(name)
                rule = sidecar_rule_lines(name) if name.endswith(".sha256") else zip_rule_lines(name)
                self.expect_fail(GOOD_LINES + rule,
                                 f"site/downloads/{name} is hosted, but site/downloads/SHA256SUMS, the record of "
                                 "the hosted zips, is absent.")

    def test_sha256sums_without_a_hosted_family_fails(self):
        self.host("SHA256SUMS")
        self.expect_fail(GOOD_LINES + SUMS_LINES,
                         "site/downloads/SHA256SUMS is hosted, but no zip or .zip.sha256 sidecar of either family "
                         "is; SHA256SUMS is the record of the hosted zips.")

    def test_two_lone_plugin_zips_below_the_latch_fail(self):
        # The plugin-only layout keeps exactly 1 lone plugin zip, the one SHA256SUMS names; check 7 reads no
        # SHA256SUMS content, so 2 lone zips fail whichever the record names.
        first, second = "cleanlanguage-plugin-1.0.17.zip", "cleanlanguage-plugin-1.0.18.zip"
        self.host(first, second, "SHA256SUMS")
        self.expect_fail(GOOD_LINES + zip_rule_lines(first) + zip_rule_lines(second) + SUMS_LINES,
                         f"site/downloads/{first}, site/downloads/{second} are 2 lone plugin zips, but the "
                         "plugin-only layout kept from before pairs were hosted keeps exactly 1, the zip "
                         "site/downloads/SHA256SUMS names.")

    def test_a_near_miss_rule_without_its_file_fails(self):
        for pattern in ("/downloads/cleanlanguage.zip", "/downloads/cleanlanguage-skill-latest.zip",
                        "/downloads/cleanlanguage-instructions.zip", "/downloads/cleanlanguage-instructions"):
            with self.subTest(pattern):
                self.expect_fail(GOOD_LINES + ["", pattern],
                                 f"site/_headers has a {pattern} rule, but no such file is hosted under "
                                 f"site/downloads/.")

    def test_a_folder_at_an_instructions_name_exits_3(self):
        # A real instructions file name must answer for a regular file: a folder there exits 3, never a pass of
        # the spared static.
        (gate.HEADERS.parent / "downloads" / "cleanlanguage-instructions.md").mkdir(parents=True)
        self.expect_fail(GOOD_LINES, "site/downloads/cleanlanguage-instructions.md is not a regular file", code=3)


class StrayNameTest(unittest.TestCase):
    """Check 7 lists every site/downloads name OWNED_PATTERN covers; the writer (family_entries and stray_entries of
    tools/set-release-links.py) and check 9 of tools/check-release-links.py list each of those names but SHA256SUMS,
    whatever the type of its entry: a hosted cleanlanguage name of neither family fails (exit 1), with its
    owned-pattern rule as without one and never as a rule for a file that is not hosted, and an entry at any listed
    name that is not a regular file exits 3, so a stray never passes this gate alone."""

    setUp = HeadersGateTest.setUp
    tearDown = HeadersGateTest.tearDown
    run_gate = HeadersGateTest.run_gate
    run_bytes = HeadersGateTest.run_bytes
    expect_fail = HeadersGateTest.expect_fail
    host = OwnedRulesTest.host

    KEPT = "cleanlanguage-plugin-1.0.18.zip"

    def test_a_hosted_stray_name_fails(self):
        # Each stray hosted beside a plugin-only layout, 1 lone plugin zip and SHA256SUMS: the 2 latest names, which
        # would shadow the 302 redirect rules when served as static files, a leading-zero alias of either family, a
        # near-miss instructions name, a .bak copy and the bare cleanlanguage.zip.
        for name in ("cleanlanguage-plugin-latest.zip", "cleanlanguage-skill-latest.zip", "cleanlanguage.zip",
                     "cleanlanguage-plugin-01.0.19.zip", "cleanlanguage-01.0.19.zip",
                     "cleanlanguage-instructions-99k.md", "cleanlanguage-plugin-1.0.18.zip.bak"):
            with self.subTest(name=name):
                self.tearDown()
                self.setUp()
                self.host(self.KEPT, "SHA256SUMS", name)
                self.expect_fail(GOOD_LINES + zip_rule_lines(self.KEPT) + SUMS_LINES,
                                 f"site/downloads/{name} is hosted, but it is not SHA256SUMS, a hosted instructions "
                                 "file or a version-named zip or .zip.sha256 sidecar of a hosted family.")

    def test_a_hosted_stray_with_its_rule_fails_as_a_stray(self):
        # The owned-pattern rule of a hosted stray is no longer reported as a rule for a file that is not hosted
        # (the false diagnostic of the narrower listing); the stray itself is the problem, rule or no rule.
        self.host(self.KEPT, "SHA256SUMS", "cleanlanguage.zip")
        lines = (GOOD_LINES + zip_rule_lines(self.KEPT) + SUMS_LINES
                 + ["", "/downloads/cleanlanguage.zip", "  X-Robots-Tag: noindex"])
        code, text = self.run_gate(lines)
        self.assertEqual(code, 1, text)
        self.assertIn("site/downloads/cleanlanguage.zip is hosted, but it is not SHA256SUMS, a hosted instructions "
                      "file or a version-named zip or .zip.sha256 sidecar of a hosted family.", text)
        self.assertNotIn("site/_headers has a /downloads/cleanlanguage.zip rule, but no such file is hosted", text)

    def test_a_stray_that_is_not_a_regular_file_exits_3(self):
        # A folder at a near-miss instructions name and a broken symbolic link at the latest plugin name: each is a
        # listed name, so lstat refuses it (exit 3), as it refuses one at a family or real instructions name.
        for kind, name in (("a folder", "cleanlanguage-instructions-99k.md"),
                           ("a broken link", "cleanlanguage-plugin-latest.zip")):
            with self.subTest(kind=kind, name=name):
                self.tearDown()
                self.setUp()
                downloads = gate.HEADERS.parent / "downloads"
                downloads.mkdir(exist_ok=True)
                if kind == "a folder":
                    (downloads / name).mkdir()
                else:
                    (downloads / name).symlink_to(downloads / "missing")
                self.expect_fail(GOOD_LINES, f"check-headers: site/downloads/{name} is not a regular file", code=3)


def pair_names(version):
    """The 4 hosted names of the pair of ``version``: both zips and both .zip.sha256 sidecars."""
    return [f"cleanlanguage-{version}.zip", f"cleanlanguage-{version}.zip.sha256",
            f"cleanlanguage-plugin-{version}.zip", f"cleanlanguage-plugin-{version}.zip.sha256"]


def flat_names(version):
    """The flat zip of ``version`` and its .zip.sha256 sidecar."""
    return [f"cleanlanguage-flat-{version}.zip", f"cleanlanguage-flat-{version}.zip.sha256"]


def hosted_rule_lines(names):
    """The owned rule of each zip and .zip.sha256 sidecar of ``names``, in that order."""
    return [line for name in names
            for line in (sidecar_rule_lines(name) if name.endswith(".sha256") else zip_rule_lines(name))]


class FlatLatchTest(unittest.TestCase):
    """Check 7's flat latch, each case with a planted FIRST_FLAT_VERSION (plant), so it holds whatever value the
    gate carries: a hosted flat name below the planted version fails, with its rule as without one, and with the
    empty string planted it fails with the message of any other stray; at or above the planted version the 2 flat
    names beside their pair demand their rules, a hosted zip or sidecar of either family fails without either flat
    name, and the 2 flat names with no file of their pair fail."""

    setUp = HeadersGateTest.setUp
    tearDown = HeadersGateTest.tearDown
    run_gate = HeadersGateTest.run_gate
    run_bytes = HeadersGateTest.run_bytes
    expect_fail = HeadersGateTest.expect_fail
    host = OwnedRulesTest.host

    def plant(self, value):
        self.addCleanup(setattr, gate, "FIRST_FLAT_VERSION", gate.FIRST_FLAT_VERSION)
        gate.FIRST_FLAT_VERSION = value

    def expect_problems(self, lines, problems):
        """The gate exits 1 and prints exactly these problems, in this order."""
        code, text = self.run_gate(lines)
        self.assertEqual(code, 1, text)
        self.assertEqual(text, "site/_headers problems found:\n" + "".join(f"  - {problem}\n" for problem in problems))

    def test_a_flat_zip_below_the_latch_is_a_stray(self):
        # The pair of 1.0.19 with its 4 rules passes with 1.0.20 planted and with the empty string planted. Either
        # flat name of 1.0.19 hosted beside it is then the 1 problem, with its rule as without one, so it is never
        # held to a rule and its rule is never a rule for a file that is not hosted: with 1.0.20 planted the message
        # names the planted version, and with the empty string planted it is the message of any other stray.
        pair = pair_names("1.0.19")
        for latch, why in (("1.0.20", "version 1.0.19 is below 1.0.20, the first version hosted with a flat zip; "
                                      "remove the file."),
                           ("", "it is not SHA256SUMS, a hosted instructions file or a version-named zip or "
                                ".zip.sha256 sidecar of a hosted family.")):
            self.plant(latch)
            for flat in flat_names("1.0.19"):
                for ruled in (False, True):
                    with self.subTest(latch=latch, flat=flat, ruled=ruled):
                        self.tearDown()
                        self.setUp()
                        self.host(*pair, "SHA256SUMS")
                        code, text = self.run_gate(GOOD_LINES + hosted_rule_lines(pair) + SUMS_LINES)
                        self.assertEqual(code, 0, text)
                        self.host(flat)
                        lines = GOOD_LINES + hosted_rule_lines(pair + [flat] * ruled) + SUMS_LINES
                        self.expect_problems(lines, [f"site/downloads/{flat} is hosted, but {why}"])

    def test_a_due_flat_zip_needs_its_2_rules(self):
        # With 1.0.20 planted, the 6 hosted names of 1.0.20, and of 1.1.0, pass with their 6 rules. Without the
        # rule of either flat name the gate names that file and the rule it lacks, and the flat zip under the rule
        # of a sidecar, or the flat sidecar under the rule of a zip, fails as any owned rule of another shape does.
        self.plant("1.0.20")
        for version in ("1.0.20", "1.1.0"):
            names = pair_names(version) + flat_names(version)
            with self.subTest(version=version):
                self.tearDown()
                self.setUp()
                self.host(*names, "SHA256SUMS")
                code, text = self.run_gate(GOOD_LINES + hosted_rule_lines(names) + SUMS_LINES)
                self.assertEqual(code, 0, text)
                for flat in names[4:]:
                    rest = [name for name in names if name != flat]
                    self.expect_problems(GOOD_LINES + hosted_rule_lines(rest) + SUMS_LINES,
                                         [f"site/downloads/{flat} is hosted, but site/_headers has no "
                                          f"/downloads/{flat} rule."])
                    other = zip_rule_lines(flat) if flat.endswith(".sha256") else sidecar_rule_lines(flat)
                    self.expect_fail(GOOD_LINES + hosted_rule_lines(rest) + other + SUMS_LINES,
                                     f"the /downloads/{flat} rule (lines ")

    def test_a_pair_at_the_latch_without_its_flat_zip_fails(self):
        # With 1.0.20 planted, the pair of 1.0.20 hosted with its rules and without the flat zip, without the flat
        # sidecar or without both: each of the 4 pair files names what is missing, and nothing else is reported. A
        # lone plugin zip, which the layout that is not paired keeps below FIRST_PAIRED_VERSION, fails in the same
        # way once its version is planted, naming the 5 other names, and passes with the next version planted.
        self.plant("1.0.20")
        pair, flats = pair_names("1.0.20"), flat_names("1.0.20")
        for kept in ([], flats[:1], flats[1:]):
            with self.subTest(kept=kept):
                self.tearDown()
                self.setUp()
                self.host(*pair, *kept, "SHA256SUMS")
                missing = ", ".join(f"site/downloads/{name}" for name in flats if name not in kept)
                self.expect_problems(GOOD_LINES + hosted_rule_lines(pair + kept) + SUMS_LINES,
                                     [f"site/downloads/{name} is hosted without {missing}; from version 1.0.20 a "
                                      "hosted version is a complete pair with its flat zip, the 3 zips and the 3 "
                                      ".zip.sha256 sidecars." for name in pair])
        lone = "cleanlanguage-plugin-1.0.18.zip"
        others = [name for name in pair_names("1.0.18") + flat_names("1.0.18") if name != lone]
        self.tearDown()
        self.setUp()
        self.host(lone, "SHA256SUMS")
        self.plant("1.0.19")
        code, text = self.run_gate(GOOD_LINES + zip_rule_lines(lone) + SUMS_LINES)
        self.assertEqual(code, 0, text)
        self.plant("1.0.18")
        self.expect_problems(GOOD_LINES + zip_rule_lines(lone) + SUMS_LINES,
                             [f"site/downloads/{lone} is hosted without "
                              + ", ".join(f"site/downloads/{name}" for name in sorted(others))
                              + "; from version 1.0.18 a hosted version is a complete pair with its flat zip, the 3 "
                                "zips and the 3 .zip.sha256 sidecars."])

    def test_a_flat_zip_without_its_pair_fails(self):
        # With 1.0.20 planted, the 2 flat names of 1.0.20 hosted beside the pair of 1.0.19 and no file of their own
        # pair: each is named as hosted with no file of its pair, with its rule as without one, and nothing else is
        # reported. With 1 file of their pair hosted, the skill zip, they own their rules: the gate then asks for
        # the rule of each and reports the 3 pair files that the skill zip lacks, and neither is a stray.
        self.plant("1.0.20")
        kept, flats = pair_names("1.0.19"), flat_names("1.0.20")
        for ruled in (False, True):
            with self.subTest(ruled=ruled):
                self.tearDown()
                self.setUp()
                self.host(*kept, *flats, "SHA256SUMS")
                self.expect_problems(GOOD_LINES + hosted_rule_lines(kept + flats * ruled) + SUMS_LINES,
                                     [f"site/downloads/{flat} is hosted, but no zip or .zip.sha256 sidecar of the "
                                      "pair of version 1.0.20 is; remove the file."
                                      for flat in flats])
        skill = "cleanlanguage-1.0.20.zip"
        self.tearDown()
        self.setUp()
        self.host(*kept, *flats, skill, "SHA256SUMS")
        self.expect_problems(GOOD_LINES + hosted_rule_lines(kept + [skill]) + SUMS_LINES,
                             [f"site/downloads/{flat} is hosted, but site/_headers has no /downloads/{flat} rule."
                              for flat in flats]
                             + [f"site/downloads/{skill} is hosted without "
                                + ", ".join(f"site/downloads/{name}" for name in pair_names("1.0.20")[1:])
                                + "; from version 1.0.20 a hosted version is a complete pair with its flat zip, the "
                                  "3 zips and the 3 .zip.sha256 sidecars."])


if __name__ == "__main__":
    unittest.main()
