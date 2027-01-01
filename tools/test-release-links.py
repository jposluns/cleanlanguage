#!/usr/bin/env python3
"""Tests for check-release-links.py, and for the bare file names set-release-links.py writes.

The gate reads the current version from the first ``Version:`` line of
``cleanlanguage/skills/cleanlanguage/SKILL.md``. These tests pin the gate's failure paths: the version parse (a malformed,
missing, or unreadable SKILL, which fails before the site walk), and the
fail-closed reads of scanned site files, ``site/_redirects``, and the verify
page (which build a small site fixture). They also pin the bare file-name
rule on both sides: the gate fails on a stale version-named file name outside a
URL, and the writer, which regenerates the pages with tools/build-site.py,
writes the new names on the install page as well as the verify page. They pin
the verify page's 2 states (a published checksum, or the zero placeholder with
the not-yet-published note), each held to the download block tools/build-site.py
renders for it (the verify page fixtures carry that block), the refusal of a page
that mixes them, hides or moves the block, and the writer's round trip from the
placeholder to a published checksum. They pin the writer's redirects of the
22 logo files the site no longer serves: exactly those 22, none of them a logo
the pages load (the pin gate's LOGOS), each sent to the logo of its own project
in LOGOS, after every line the writer wrote before them. They also pin that
every rule of the committed ``site/_redirects`` keeps the closed form that the
docstring of RedirectHopTest states, and that no scanned file names an old
name of a portable instructions file outside the redirect rule that answers
for it. They pin the hosted plugin side (HostedPluginTest, check 9 of the
gate): each of its 3 states, nothing hosted, the pre-tag window and
published, and each failure each state names; and the writer's side of it,
which writes no plugin output while nothing is hosted, keeps the hosted
version in the pre-tag window and, without ``--plugin-checksum``, after
publication, flips it with ``--plugin-checksum``, refuses a missing or
different hosted zip, a ``--plugin-checksum`` beside the zero placeholder and
a malformed SHA256SUMS, and any plugin zip other than the one the run leaves
hosted, and removes an unversioned plugin rule and
``static_files`` entry, its owned-path patterns held to the names that
tools/check-headers.py owns (OwnedPathPatternTest). They pin the hosted
states of the flat zip through check 9 of tools/check-release-links.py and
check 7 of tools/check-headers.py, each case with a planted
``FIRST_FLAT_VERSION`` (HostedFlatStatesTest), and
the writer's side of the flat zip, planted in the same way (FlatWriterTest):
the run with ``--flat-checksum`` that hosts the 6 files of a version, and
each refusal, which leaves every file as it was. They pin checks 1, 2, 3 and
6 on the files under ``site/`` that are no page, with the note on a file that
neither tool of the closing advice writes (EveryFileTest), the failure of a
line of ``site/_redirects`` that names the repository beside the lines
demanded (HostedPairTest), the refusal of a SKILL.md version that is not
in canonical form (VersionParseTest), and the exit 3, in 1 line, on a
``site-src/site.json`` nested too deeply to read (WholePageTest). They run
offline with the standard library: the fixtures patch each module's file paths,
and the writer tests run it on a copy of the generator's inputs under $TMPDIR.
"""

from __future__ import annotations

import ast
import contextlib
import hashlib
import importlib.util
import inspect
import io
import json
import os
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
import zipfile
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parent / "check-release-links.py"
spec = importlib.util.spec_from_file_location("check_release_links", MODULE_PATH)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

WRITER_PATH = Path(__file__).resolve().parent / "set-release-links.py"
writer_spec = importlib.util.spec_from_file_location("set_release_links", WRITER_PATH)
writer = importlib.util.module_from_spec(writer_spec)
writer_spec.loader.exec_module(writer)

HEADERS_GATE_PATH = Path(__file__).resolve().parent / "check-headers.py"
headers_gate_spec = importlib.util.spec_from_file_location("check_headers", HEADERS_GATE_PATH)
headers_gate = importlib.util.module_from_spec(headers_gate_spec)
headers_gate_spec.loader.exec_module(headers_gate)


SUM = "2b57d83fcbe567d5d617a8d2416770e5a832002aa5f01e196ef6d1bcd12f1336"
URL = "https://github.com/jposluns/cleanlanguage/releases/download/v{v}/cleanlanguage-{v}.zip"
PLUGIN_URL = "https://github.com/jposluns/cleanlanguage/releases/download/v{v}/cleanlanguage-plugin-{v}.zip"
SUMS_URL = "https://github.com/jposluns/cleanlanguage/releases/download/v{v}/SHA256SUMS"
# The verify page carries 1 GitHub plugin zip link and 1 SHA256SUMS link naming the release (check 8).
PLUGIN_LINKS = '<a href="' + PLUGIN_URL + '">cleanlanguage-plugin-{v}.zip</a><a href="' + SUMS_URL + '">SHA256SUMS</a>'
# The sentence on what the plugin install command installs, which INSTALL.md and the verify page each carry exactly
# once, naming the release, and the install page does not carry (check 10).
SENTENCE = ("The install command installs the plugin from the exact commit of release {v} that the shared marketplace "
            "names, so the installed copy matches that release.")
INSTALL_DOC = "# Install CleanLanguage\n\n" + SENTENCE + "\n"
INSTALL = '<a href="' + URL + '">cleanlanguage-{v}.zip</a><p class="lbl size">zip, version {v}</p><p>for example <code>cleanlanguage-{v}.zip</code></p>'
ZEROS = "0" * 64
OTHER = "0123456789abcdef" * 4


# The tags with which tools/build-site.py closes the document and its wrapper, at the end of main: the place of
# each case that adds to the verify page after the download block and all that follows it.
DOC_END = "</div></div>\n</main>"


def verify_page(v: str, checksum: str) -> str:
    """A verify page laid out as tools/build-site.py writes it: the download block the generator renders for ``v``
    and ``checksum`` (the gate's download_block), inside the elements build() writes around it (BLOCK_ANCESTORS),
    and after the block the plugin zip and SHA256SUMS links and the sentence on the plugin install command."""
    return ('<!doctype html>\n<html lang="en" class="site-cleanlanguage">\n<head><title>Verify</title></head>\n<body>\n'
            '<main id="main-content">\n<div class="wrap"><div class="doc"><h1>Verify your download</h1>\n'
            + gate.download_block(v, checksum) + PLUGIN_LINKS.format(v=v) + "<p>" + SENTENCE.format(v=v) + "</p>"
            + DOC_END + '\n</body>\n</html>\n')


class Page:
    """A verify page in 1 state, written with format as the fixtures were: VERIFY.format(v=..., sum=...) for a
    published checksum, PENDING.format(v=...) for the zero placeholder."""

    def __init__(self, checksum: str | None = None) -> None:
        self.checksum = checksum

    def format(self, v: str, sum: str | None = None) -> str:
        return verify_page(v, self.checksum or sum)


VERIFY = Page()
PENDING = Page(ZEROS)
# The parts of the published state's download block, each as the generator writes it.
LEAD = '<p>Download the skill. The published checksum is shown under the link.</p>'
SUM_LINK = ('<a href="' + URL + '.sha256" target="_blank" rel="noopener noreferrer">published checksum file'
            '<span class="vh"> (opens in a new tab)</span></a>')
STEP_3 = '<p class="lbl blk">Step 3</p>\n'
REJECT = "If the values still differ after a fresh download, do not install the file and "
CODE = '<code class="sum" id="published-checksum">{sum}</code>'
NOTE = ("<p>The checksum for version {v} appears here after that version is published, once a separate site update "
        "adds it; compare the checksum of your file with it then.</p>")


def outside(page: str, extra: str) -> str:
    """``page`` with ``extra`` after the download block, at the end of the document, inside main."""
    return page.replace(DOC_END, extra + DOC_END, 1)


def fixture_render() -> bytes:
    """The fixtures' stand-in for the whole page tools/build-site.py renders (the gate's rendered_verify_page): the
    fixture verify page for the version and checksum in the fixture's release.json. WholePageTest runs the real
    generator on a copy of its inputs."""
    release = json.loads(gate.RELEASE_JSON.read_text(encoding="utf-8"))
    return verify_page(release["version"], release["checksum"]).encode("utf-8")


class ReleaseSourceTest(unittest.TestCase):
    """Checks 7 and 8: site-src/release.json and the install and verify pages generated from it."""

    NAMES = ("REPO_ROOT", "SITE_ROOT", "SKILL", "REDIRECTS", "INSTALL_PAGE", "VERIFY_PAGE", "RELEASE_JSON")

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._saved = {name: getattr(gate, name) for name in (*self.NAMES, "rendered_verify_page")}
        gate.rendered_verify_page = fixture_render
        root = Path(self._tmp.name)
        site = root / "site"
        gate.REPO_ROOT = root
        gate.SITE_ROOT = site
        gate.SKILL = root / "SKILL.md"
        gate.REDIRECTS = site / "_redirects"
        gate.INSTALL_PAGE = site / "install" / "index.html"
        gate.VERIFY_PAGE = site / "verify" / "index.html"
        gate.RELEASE_JSON = root / "site-src" / "release.json"
        self.write(gate.SKILL, "Version: 1.0.14\n")
        self.write(gate.REDIRECTS, "/claude/download " + URL.format(v="1.0.14") + " 302\n"
                   + "/download " + URL.format(v="1.0.14") + " 302\n"
                   + "/download/checksum " + URL.format(v="1.0.14") + ".sha256 302\n")
        self.write(gate.RELEASE_JSON, '{"version": "1.0.14", "tag": "v1.0.14", "checksum": "%s"}' % SUM)
        self.write(gate.INSTALL_PAGE, INSTALL.format(v="1.0.14"))
        # INSTALL.md, which check 10 reads below REPO_ROOT, beside the install page.
        self.write(root / "INSTALL.md", INSTALL_DOC.format(v="1.0.14"))
        self.write(gate.VERIFY_PAGE, VERIFY.format(v="1.0.14", sum=SUM))

    def tearDown(self):
        for name, value in self._saved.items():
            setattr(gate, name, value)
        self._tmp.cleanup()

    @staticmethod
    def write(path: Path, text: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_gate(self) -> tuple[int, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = gate.main()
            except SystemExit as stop:
                code = stop.code
        return code, out.getvalue() + err.getvalue()

    def test_consistent_fixture_passes(self):
        code, output = self.run_gate()
        self.assertEqual(code, 0, output)

    def test_release_json_names_another_version(self):
        self.write(gate.RELEASE_JSON, '{"version": "1.0.13", "tag": "v1.0.13", "checksum": "%s"}' % SUM)
        code, output = self.run_gate()
        self.assertEqual(code, 1)
        self.assertIn("release.json names version", output)

    def test_release_json_checksum_differs_from_the_verify_page(self):
        self.write(gate.RELEASE_JSON, '{"version": "1.0.14", "tag": "v1.0.14", "checksum": "%s"}' % ("e" * 64))
        code, output = self.run_gate()
        self.assertEqual(code, 1)
        self.assertIn("site/verify/index.html shows a checksum other than site-src/release.json", output)

    def test_a_checksum_close_to_the_placeholder_fails(self):
        # A checksum other than the zero placeholder with 56 or more of its 64 digits 0, such as a
        # mistyped placeholder, fails check 7, and the page is not rendered (the generator refuses it). A checksum with
        # 55 digits 0, and one that looks real, still pass.
        def refuse() -> bytes:
            raise AssertionError("rendered for a checksum close to the zero placeholder")

        for checksum, expected in (("0" * 63 + "1", 1), ("0" * 56 + "89abcdef", 1), ("0" * 55 + "123456789", 0),
                                   ("1234abcd" * 8, 0)):
            with self.subTest(checksum):
                gate.rendered_verify_page = refuse if expected else fixture_render
                self.write(gate.RELEASE_JSON, '{"version": "1.0.14", "tag": "v1.0.14", "checksum": "%s"}' % checksum)
                self.write(gate.VERIFY_PAGE, verify_page("1.0.14", checksum))
                code, output = self.run_gate()
                self.assertEqual(code, expected, output)
                report = f"site-src/release.json holds {checksum}, which is not the zero placeholder but has "
                if expected:
                    # The whole message, the steps of the flip included, as a user sees it.
                    self.assertIn("  - " + report + f"{checksum.count('0')} of its 64 digits 0, such as a mistyped "
                                  "placeholder; until release v1.0.14 is published, run tools/set-release-links.py "
                                  "with the zero placeholder, and once it is published, with the published release "
                                  "checksum (--checksum) and --plugin-checksum, with the published skill and plugin "
                                  "zips of the release committed under site/downloads/, and --flat-checksum (the "
                                  "SHA-256 of the published flat zip) "
                                  "with that zip committed beside them only for a version that is not below "
                                  "FIRST_FLAT_VERSION of tools/set-release-links.py, for none while that is empty, "
                                  "every file of an incomplete "
                                  "hosted pair removed, and every file of the oldest version removed when more than 5 "
                                  "versions would stay, in 1 pass\n",
                                  output)
                    # The closing advice is the placeholder's, as the report says.
                    self.assertIn("site-src/release.json holds a checksum close to the zero placeholder. Until release "
                                  "v1.0.14 is published, run tools/set-release-links.py for version 1.0.14 with the "
                                  "zero placeholder", output)
                    self.assertNotIn("Flip the site with tools/set-release-links.py using the published", output)
                    self.assertNotIn("holds the zero placeholder of a version bump", output)
                else:
                    self.assertNotIn(report, output)

    def test_install_keeps_an_old_filename(self):
        # The known version-text issue: a bare filename left at the old version.
        self.write(gate.INSTALL_PAGE, INSTALL.format(v="1.0.14").replace("<code>cleanlanguage-1.0.14.zip", "<code>cleanlanguage-1.0.13.zip"))
        code, output = self.run_gate()
        self.assertEqual(code, 1)
        self.assertIn("site/install/index.html names the file cleanlanguage-1.0.13.zip", output)

    def test_version_label_left_behind(self):
        self.write(gate.INSTALL_PAGE, INSTALL.format(v="1.0.14").replace("zip, version 1.0.14", "zip, version 1.0.13"))
        code, output = self.run_gate()
        self.assertEqual(code, 1)
        self.assertIn("site/install/index.html names version 1.0.13", output)

    def test_install_page_naming_no_release(self):
        self.write(gate.INSTALL_PAGE, "<p>No download here.</p>")
        code, output = self.run_gate()
        self.assertEqual(code, 1)
        self.assertIn("site/install/index.html names no release version", output)

    def test_the_verify_page_carries_1_plugin_zip_link_and_1_sums_link(self):
        # The success line counts the plugin zip and SHA256SUMS links, and the verify page must carry exactly 1 of
        # each naming the release: both pointed at the general releases page, as a review probe did, fails.
        code, output = self.run_gate()
        self.assertEqual(code, 0, output)
        self.assertIn(", and 2 plugin zip and SHA256SUMS links across 1 file)", output)
        releases = "https://github.com/jposluns/cleanlanguage/releases"
        page = VERIFY.format(v="1.0.14", sum=SUM)
        plugin, sums = PLUGIN_URL.format(v="1.0.14"), SUMS_URL.format(v="1.0.14")
        for label, changed, counts in (
            ("both at the releases page", page.replace(plugin, releases).replace(sums, releases),
             ("0 plugin zip", "0 SHA256SUMS")),
            ("the plugin zip link at the releases page", page.replace(plugin, releases), ("0 plugin zip",)),
            ("the SHA256SUMS link at the releases page", page.replace(sums, releases), ("0 SHA256SUMS",)),
            ("a second plugin zip link", page + f'<a href="{plugin}">again</a>', ("2 plugin zip",)),
        ):
            with self.subTest(label):
                self.assertNotEqual(changed, page)
                self.write(gate.VERIFY_PAGE, changed)
                code, output = self.run_gate()
                self.assertEqual(code, 1, output)
                for count in counts:
                    self.assertIn(f"site/verify/index.html carries {count} links naming release v1.0.14, not 1",
                                  output)

    def test_the_links_on_the_install_page_do_not_stand_for_those_of_the_verify_page(self):
        # A verify page that lost both links fails although the install page carries them.
        page = VERIFY.format(v="1.0.14", sum=SUM)
        self.write(gate.VERIFY_PAGE, page.replace(PLUGIN_LINKS.format(v="1.0.14"), ""))
        self.write(gate.INSTALL_PAGE, INSTALL.format(v="1.0.14") + PLUGIN_LINKS.format(v="1.0.14"))
        code, output = self.run_gate()
        self.assertEqual(code, 1, output)
        for kind in ("plugin zip", "SHA256SUMS"):
            self.assertIn(f"  - site/verify/index.html carries 0 {kind} links naming release v1.0.14, not 1\n", output)

    # The reports of the verify page rule (download_block_problems), and the end of each in either state.
    BLOCK = "site/verify/index.html does not carry the download block that tools/build-site.py writes for this state"
    PLACED = "site/verify/index.html does not carry the download block where tools/build-site.py writes it"
    HOLDS = ", but site-src/release.json holds the zero placeholder"
    SHOWS = ", but site-src/release.json holds a published checksum"
    # The report of the gate itself, whole-page equality with the page tools/build-site.py renders.
    EQUAL = "site/verify/index.html is not the page tools/build-site.py renders for it from the committed sources"

    def test_any_other_page_fails_by_whole_page_equality(self):
        # Whatever the rule reads or misses, a page that is not the
        # generator's render fails, each with the same report, in either state.
        for checksum, state in ((SUM, "holds a published checksum"), (ZEROS, "holds the zero placeholder")):
            page = verify_page("1.0.14", checksum)
            for label, changed in (
                ("a contradicting step 3", outside(page, "<p>Correction to step 3: if the two values match, delete "
                                                         "the file.</p>")),
                ("a reworded step 3", outside(page, "<p>Never install the file when the values match.</p>")),
                ("a character added at the end", page + " "),
                ("a carriage return", page.replace("\n", "\r\n", 1)),
                ("the html attributes in another order",
                 page.replace('<html lang="en" class="site-cleanlanguage">', '<html class="site-cleanlanguage" lang="en">')),
            ):
                with self.subTest(f"{label}, {state}"):
                    self.assertNotEqual(changed, page)
                    self.write(gate.RELEASE_JSON, '{"version": "1.0.14", "tag": "v1.0.14", "checksum": "%s"}' % checksum)
                    gate.VERIFY_PAGE.write_bytes(changed.encode("utf-8"))
                    code, output = self.run_gate()
                    self.assertEqual(code, 1, output)
                    self.assertIn(f"{self.EQUAL}, while site-src/release.json {state} (", output)
                    self.assertIn("; run tools/build-site.py", output)

    def test_the_render_is_read_only_for_a_release_json_that_agrees_with_skill_md(self):
        # The generator refuses such a release.json, so the gate reports it as before and does not render.
        def refuse() -> bytes:
            raise AssertionError("rendered for a release.json that disagrees with SKILL.md")

        gate.rendered_verify_page = refuse
        self.write(gate.RELEASE_JSON, '{"version": "1.0.13", "tag": "v1.0.13", "checksum": "%s"}' % SUM)
        code, output = self.run_gate()
        self.assertEqual(code, 1, output)
        self.assertIn("release.json names version '1.0.13', but SKILL.md says 1.0.14", output)

    def test_a_render_that_fails_stops_the_gate(self):
        def fail() -> bytes:
            raise LookupError("tools/build-site.py could not render the verify page: refused")

        gate.rendered_verify_page = fail
        code, output = self.run_gate()
        self.assertEqual(code, 3)
        self.assertIn("check-release-links: tools/build-site.py could not render the verify page: refused", output)

    def test_verify_checksum_differs(self):
        self.write(gate.VERIFY_PAGE, VERIFY.format(v="1.0.14", sum="d" * 64))
        code, output = self.run_gate()
        self.assertEqual(code, 1)
        self.assertIn("checksum other than", output)
        self.assertIn(self.BLOCK, output)

    def test_checksum_element_with_another_attribute_fails(self):
        # The element must be exactly the one the generator writes; no other attribute, such as hidden, passes.
        self.write(gate.VERIFY_PAGE, VERIFY.format(v="1.0.14", sum=SUM).replace(
            'id="published-checksum">', 'id="published-checksum" hidden>'))
        code, output = self.run_gate()
        self.assertEqual(code, 1)
        self.assertIn('the verify page has no <code class="sum" id="published-checksum"> block', output)
        self.assertIn(self.BLOCK, output)

    def test_the_old_checksum_element_fails(self):
        # The element of the pages retired at promotion no longer passes.
        self.write(gate.VERIFY_PAGE, VERIFY.format(v="1.0.14", sum=SUM).replace(
            '<code class="sum" id="published-checksum">', '<code id="published-checksum">'))
        code, output = self.run_gate()
        self.assertEqual(code, 1)
        self.assertIn(self.BLOCK, output)

    def test_a_second_checksum_element_fails(self):
        page = VERIFY.format(v="1.0.14", sum=SUM)
        changed = outside(page, CODE.format(sum=SUM))
        self.assertNotEqual(changed, page)
        self.write(gate.VERIFY_PAGE, changed)
        code, output = self.run_gate()
        self.assertEqual(code, 1)
        self.assertIn("site/verify/index.html carries the checksum element's id outside the download block" + self.SHOWS,
                      output)

    def test_verify_without_its_checksum(self):
        self.write(gate.VERIFY_PAGE, VERIFY.format(v="1.0.14", sum=SUM).replace('id="published-checksum"', 'id="sum"'))
        code, output = self.run_gate()
        self.assertEqual(code, 1)
        self.assertIn(self.BLOCK, output)

    def pending(self, page: str) -> tuple[int, str]:
        """Run the gate with the zero placeholder in release.json and ``page`` as the verify page."""
        self.write(gate.RELEASE_JSON, '{"version": "1.0.14", "tag": "v1.0.14", "checksum": "%s"}' % ZEROS)
        self.write(gate.VERIFY_PAGE, page)
        return self.run_gate()

    def test_placeholder_with_the_note_passes(self):
        code, output = self.pending(PENDING.format(v="1.0.14"))
        self.assertEqual(code, 0, output)
        self.assertIn("the verify page says the checksum appears after that version is published, once a separate "
                      "site update adds it", output)

    def test_the_closing_advice_fits_the_state(self):
        # While release.json holds the zero placeholder, there is no published checksum
        # to flip the site to, so the advice is to rerun the writer with the placeholder until the release publishes.
        self.write(gate.INSTALL_PAGE, "<p>No download here.</p>")
        code, output = self.pending(PENDING.format(v="1.0.14"))
        self.assertEqual(code, 1, output)
        self.assertIn("site-src/release.json holds the zero placeholder of a version bump. Until release v1.0.14 is "
                      "published, run tools/set-release-links.py for version 1.0.14 with that placeholder", output)
        self.assertNotIn("Flip the site with tools/set-release-links.py using the published", output)
        self.write(gate.RELEASE_JSON, '{"version": "1.0.14", "tag": "v1.0.14", "checksum": "%s"}' % SUM)
        self.write(gate.VERIFY_PAGE, VERIFY.format(v="1.0.14", sum=SUM))
        code, output = self.run_gate()
        self.assertEqual(code, 1, output)
        self.assertIn("Flip the site with tools/set-release-links.py using the published", output)
        self.assertNotIn("holds the zero placeholder of a version bump", output)
        # Whole-page equality refuses a page edited by hand, so the advice names only
        # the writer and the generator.
        self.assertIn("then run tools/build-site.py", output)
        self.assertNotIn("by hand", output)

    def test_comments_nested_too_deeply_fail_without_a_traceback(self):
        # 400 nested comment openers before step 1 make PageReader recurse past the
        # interpreter's limit; the rule reports it as 1 problem, in either state, never an uncaught RecursionError.
        deep = "<!--" * 400 + "-->"
        for checksum, page, state in ((SUM, VERIFY.format(v="1.0.14", sum=SUM), self.SHOWS),
                                      (ZEROS, PENDING.format(v="1.0.14"), self.HOLDS)):
            with self.subTest(state):
                self.write(gate.RELEASE_JSON, '{"version": "1.0.14", "tag": "v1.0.14", "checksum": "%s"}' % checksum)
                step = page.index('<p class="lbl blk">Step 1</p>')
                self.write(gate.VERIFY_PAGE, page[:step] + deep + page[step:])
                code, output = self.run_gate()
                self.assertEqual(code, 1, output)
                self.assertIn("site/verify/index.html nests comments too deeply to be read" + state, output)
                self.assertNotIn("Traceback", output)

    def test_the_committed_verify_page_carries_its_block_where_the_generator_writes_it(self):
        # The rule holds on the page tools/build-site.py writes, so BLOCK_ANCESTORS is the generator's layout.
        repo = Path(__file__).resolve().parent.parent
        release = json.loads((repo / "site-src/release.json").read_text(encoding="utf-8"))
        page = (repo / "site/verify/index.html").read_text(encoding="utf-8")
        block = gate.download_block(release["version"], release["checksum"])
        redirects = (repo / "site/_redirects").read_text(encoding="utf-8")
        self.assertEqual(gate.download_block_problems(page, block, redirects), [])
        self.assertEqual(gate.PageReader(page).open_at[page.index(block)], gate.BLOCK_ANCESTORS)

    def test_placeholder_shown_as_the_published_checksum_fails(self):
        # The page 35ac33a committed: the zero placeholder under the published wording.
        code, output = self.pending(VERIFY.format(v="1.0.14", sum=SUM).replace(SUM, ZEROS))
        self.assertEqual(code, 1)
        self.assertIn(self.BLOCK + " exactly once, byte for byte (found 0)" + self.HOLDS, output)

    def test_placeholder_note_beside_published_wording_fails(self):
        # 1 case for each part of the published state outside the block; each is reported on its own.
        for label, extra, report in (
            ("the checksum element", '<p>' + CODE.format(sum="1" * 63) + "</p>",
             "carries the checksum element's id outside the download block"),
            ("the published checksum in step 3", "<p>Compare it with the published checksum shown in step 1.</p>",
             'says "published checksum" outside the download block'),
            ("a link to the checksum file", '<a href="' + URL.format(v="1.0.14") + '.sha256">file</a>',
             "links a .sha256 checksum file outside the download block"),
            ("a step that rejects the download", "<p>If the 2 values still differ, do not install the file.</p>",
             "has a step that tells the reader not to install the file outside the download block"),
            ("a second note", NOTE.format(v="1.0.14"), "carries the not-yet-published note outside the download block"),
            ("a second note for another version", NOTE.format(v="1.0.13"),
             "carries the not-yet-published note outside the download block"),
            ("the earlier note", "<p>The checksum for version 1.0.14 appears here once that version is published.</p>",
             "carries the not-yet-published note outside the download block"),
        ):
            with self.subTest(label):
                page = PENDING.format(v="1.0.14")
                changed = outside(page, extra)
                self.assertNotEqual(changed, page)
                code, output = self.pending(changed)
                self.assertEqual(code, 1, output)
                self.assertIn(f"site/verify/index.html {report}{self.HOLDS}", output)

    def test_placeholder_note_beside_equivalent_markup_fails(self):
        # Outside the block, the page
        # is read as parsed markup and as written, comments and hidden elements included, and a link through
        # site/_redirects to the checksum file is a link to that file.
        for label, extra, report in (
            ("the checksum element with its attributes in the other order",
             '<code id="published-checksum" class="sum">' + ZEROS + "</code>",
             "carries the checksum element's id outside the download block"),
            ("the checksum element with another attribute", "<code class='x' hidden id=published&#45;checksum></code>",
             "carries the checksum element's id outside the download block"),
            ("the checksum element in a comment", "<!-- " + CODE.format(sum="1" * 3) + " -->",
             "carries the checksum element's id outside the download block"),
            ("the checksum element's id in a script", '<script>show("published-checksum")</script>',
             "carries the checksum element's id outside the download block"),
            ("a link to the checksum file in a script", '<script>fetch("/v1/x.SHA256")</script>',
             "links a .sha256 checksum file outside the download block"),
            ("64 zeros in an element of the class sum without the id", '<code class="sum">' + ZEROS + "</code>",
             "carries the class sum outside the download block"),
            ("the class sum in a comment", '<!-- <span class="x sum"></span> -->',
             "carries the class sum outside the download block"),
            ("64 zeros as text", "<p>" + ZEROS + "</p>", "carries a 64 digit hexadecimal value outside the download block"),
            ("64 hexadecimal digits split by markup in an attribute and in a comment",
             '<p data-x="' + "A" * 64 + '">' + "f" * 32 + "<b></b>" + "f" * 32 + "</p><!-- " + "e" * 64 + " -->",
             "carries a 64 digit hexadecimal value outside the download block"),
            # In the text, the value also counts in groups.
            ("64 hexadecimal digits in groups of 8", "<p>" + " ".join(SUM[i:i + 8] for i in range(0, 64, 8)) + "</p>",
             "carries a 64 digit hexadecimal value outside the download block"),
            ("64 hexadecimal digits in groups split by markup, hyphens and colons",
             "<p>" + "<span>-</span>".join(SUM[i:i + 16] for i in range(0, 64, 16)).replace("-", ": ", 1) + "</p>",
             "carries a 64 digit hexadecimal value outside the download block"),
            ("a link through the checksum redirect", '<a href="/download/checksum">file</a>',
             "links a .sha256 checksum file outside the download block"),
            ("a link through the checksum redirect with a doubled slash", '<a href="/download//checksum">file</a>',
             "links a .sha256 checksum file outside the download block"),
            ("a relative link through the checksum redirect", '<a href="../download/Checksum/">file</a>',
             "links a .sha256 checksum file outside the download block"),
            ("an absolute link through the checksum redirect",
             '<a href="https://cleanlanguage.ai/download/checksum?from=verify">file</a>',
             "links a .sha256 checksum file outside the download block"),
            ("a link to the checksum file with an encoded dot", '<a href="' + URL.format(v="1.0.14") + '%2Esha256">file</a>',
             "links a .sha256 checksum file outside the download block"),
            ("published checksum wording split by markup", "<p>The published <b>checksum</b> is below.</p>",
             'says "published checksum" outside the download block'),
            ("a step that rejects the download split by markup", "<p>If they differ, do <em>not</em> install the file.</p>",
             "has a step that tells the reader not to install the file outside the download block"),
            ("a step that rejects the download in a contraction", "<p>If they differ, don&#8217;t install the file.</p>",
             "has a step that tells the reader not to install the file outside the download block"),
            ("the note split by markup",
             "<p>It appears <b>here</b> after that version is published, once a separate site update adds it.</p>",
             "carries the not-yet-published note outside the download block"),
            ("the note in a comment", "<!-- " + NOTE.format(v="1.0.14") + " -->",
             "carries the not-yet-published note outside the download block"),
            ("the earlier note split by markup", "<p>It appears <b>here</b> once that\nversion is published.</p>",
             "carries the not-yet-published note outside the download block"),
            ("the earlier note in a comment", "<!-- It appears here once that version is published. -->",
             "carries the not-yet-published note outside the download block"),
            # Read in its letters: a default ignorable code point, which a browser does not show, inside a word, or the
            # end of 1 paragraph and the start of the next with no white space between them, does not hide it.
            ("the earlier note with a soft hyphen", "<p>It appears h&shy;ere once that version is published.</p>",
             "carries the not-yet-published note outside the download block"),
            ("the earlier note with a zero width joiner and a Hangul filler",
             "<p>It appears h&zwj;ere once that ver\u3164sion is published.</p>",
             "carries the not-yet-published note outside the download block"),
            ("the earlier note split between 2 paragraphs",
             "<p>It appears here once that</p><p>version is published.</p>",
             "carries the not-yet-published note outside the download block"),
            ("the earlier note with a soft hyphen in an aria-label",
             '<h2 aria-label="It appears h&shy;ere once that version is published.">Check</h2>',
             "carries the not-yet-published note outside the download block"),
            ("the note with a soft hyphen",
             "<p>It appears h&shy;ere after that version is published, once a separate site update adds it.</p>",
             "carries the not-yet-published note outside the download block"),
            # In an attribute value, decoded: a character reference in the value hides the sentence from the page
            # as written, and no attribute value is part of the text.
            ("the earlier note in an aria-label with a character reference",
             '<h2 aria-label="It appears h&#101;re once that version is published.">Check</h2>',
             "carries the not-yet-published note outside the download block"),
            ("the earlier note in a title with a character reference",
             '<p title="It &#x61;ppears here once that version is published.">x</p>',
             "carries the not-yet-published note outside the download block"),
            ("the earlier note in an attribute in a comment",
             '<!-- <i title="It appears h&#101;re once that version is published."></i> -->',
             "carries the not-yet-published note outside the download block"),
            ("the note in an aria-label with a character reference",
             '<h2 aria-label="It appears h&#101;re after that version is published, once a separate site update adds '
             'it.">Check</h2>',
             "carries the not-yet-published note outside the download block"),
        ):
            with self.subTest(label):
                page = PENDING.format(v="1.0.14")
                changed = outside(page, extra)
                self.assertNotEqual(changed, page)
                code, output = self.pending(changed)
                self.assertEqual(code, 1, output)
                self.assertIn(f"site/verify/index.html {report}{self.HOLDS}", output)

    def test_placeholder_note_beside_other_links_keeps_the_rule(self):
        # A link to the zip, directly or through its redirect, and a value that is not a URL are not links to
        # the checksum file, so the rule passes; the page is still not the generator's, so the gate refuses it.
        pending = PENDING.format(v="1.0.14")
        page = outside(pending, '<a href="/download">zip</a><a href="http://[x">x</a>')
        self.assertNotEqual(page, pending)
        block = gate.download_block("1.0.14", ZEROS)
        self.assertEqual(gate.download_block_problems(page, block, gate.REDIRECTS.read_text(encoding="utf-8")), [])
        code, output = self.pending(page)
        self.assertEqual(code, 1, output)
        self.assertIn(self.EQUAL + ", while site-src/release.json holds the zero placeholder (first at line ", output)
        self.assertNotIn("outside the download block", output)

    def test_published_checksum_without_the_rest_of_its_state_fails(self):
        # Any change to the block, such as a
        # missing step 1 lead, link to the checksum file or step 3, or a step 3 that rejects a matching value,
        # leaves the page without the block the generator writes.
        page = VERIFY.format(v="1.0.14", sum=SUM)
        link = SUM_LINK.format(v="1.0.14")
        for label, changed in (
            ("no step 1 lead", page.replace(LEAD, "<p>Download the skill.</p>")),
            ("the step 1 lead in a comment only", page.replace(LEAD, "<p>Download the skill.<!-- " + LEAD + " --></p>")),
            ("no link to the checksum file", page.replace(link, "published checksum file")),
            ("a link to the checksum file of another version", page.replace(link, link.replace("v1.0.14/", "v1.0.13/"))),
            ("no step 3", page.replace(STEP_3, "")),
            ("no step that rejects the download", page.replace(REJECT, "")),
            ("a step 3 that rejects a matching value", page.replace(REJECT, REJECT.replace("still differ", "match"))),
            ("step 3, the link and the step 1 lead removed",
             page.replace(LEAD, "<p>Download the skill.</p>").replace(link, "published checksum file")
             .replace(page[page.index(STEP_3):page.index(DOC_END)], "")),
        ):
            with self.subTest(label):
                self.assertNotEqual(changed, page)
                self.write(gate.VERIFY_PAGE, changed)
                code, output = self.run_gate()
                self.assertEqual(code, 1, output)
                self.assertIn(self.BLOCK + " exactly once, byte for byte (found 0)" + self.SHOWS, output)

    def test_the_block_hidden_or_moved_fails(self):
        # A part of the block hidden or commented out, or a wrong checksum
        # beside it, changes the block; the whole block inside other markup, or a page that copies a hidden
        # attribute onto its body, is not where the generator writes it.
        page = VERIFY.format(v="1.0.14", sum=SUM)
        start, end = page.index('<p class="lbl blk">Step 1</p>'), page.index(DOC_END)
        step_3 = page[page.index(STEP_3):end]
        code_element = CODE.format(sum=SUM)
        for label, changed, report in (
            ("the step 1 lead hidden", page.replace(LEAD, "<div hidden>" + LEAD + "</div>"), self.BLOCK),
            ("the link to the checksum file hidden",
             page.replace(SUM_LINK.format(v="1.0.14"), "<span hidden>" + SUM_LINK.format(v="1.0.14") + "</span>"),
             self.BLOCK),
            ("step 3 hidden", page.replace(step_3, "<div hidden>" + step_3 + "</div>"), self.BLOCK),
            ("the checksum element in a comment beside a visible one",
             page.replace(code_element, "<!-- " + code_element + ' --><code id="published-checksum" class="sum">'
                          + "f" * 64 + "</code>"), self.BLOCK),
            ("a second, wrong checksum element beside the real one",
             page.replace(code_element, code_element + CODE.format(sum="f" * 64)), self.BLOCK),
            ("the note split by markup beside the checksum",
             page.replace(code_element, code_element + "<p>It appears <b>here</b> after that version is published, "
                          "once a separate site update adds it.</p>"),
             self.BLOCK),
            ("the whole block hidden", page[:start] + "<div hidden>" + page[start:end] + "</div>" + page[end:], self.PLACED),
            ("the whole block in a comment", page[:start] + "<!--" + page[start:end] + "-->" + page[end:], self.PLACED),
            ("the whole block in a template", page[:start] + "<template>" + page[start:end] + "</template>" + page[end:],
             self.PLACED),
            ("the whole block in an element left open", page[:start] + "<details>" + page[start:], self.PLACED),
            # An end tag does not close an element across a template or a
            # table, as in a browser.
            ("a template that ends the doc div around the block",
             page[:start] + '<template></div><div class="doc">' + page[start:end] + "</div></template>" + page[end:],
             self.PLACED),
            ("a details element misnested in a table before the block",
             page[:start] + "<details><table></details>" + page[start:], self.PLACED),
            ("the whole block in a self-closed div, which a browser leaves open",
             page[:start] + "<div hidden/>" + page[start:], self.PLACED),
            ("the block twice", outside(page, page[start:end]), self.BLOCK + " exactly once, byte for byte (found 2)"),
            ("a stray body start tag with a hidden attribute", outside(page, "<body hidden>"), self.PLACED),
            ("a stray html start tag", outside(page, "<html hidden>"), self.PLACED),
            ("the wrap div with another attribute", page.replace('<div class="wrap">', '<div class="wrap" hidden>'),
             self.PLACED),
            ("the earlier note after the block",
             outside(page, "<p>The checksum for version 1.0.14 appears here once that version is published.</p>"),
             "carries the not-yet-published note outside the download block"),
            ("the earlier note in an aria-label after the block",
             outside(page, '<h2 aria-label="It appears h&#101;re once that version is published.">Check</h2>'),
             "carries the not-yet-published note outside the download block"),
            ("the earlier note with a soft hyphen after the block",
             outside(page, "<p>It appears h&shy;ere once that version is published.</p>"),
             "carries the not-yet-published note outside the download block"),
            ("the earlier note split between 2 paragraphs after the block",
             outside(page, "<p>It appears here once that</p><p>version is published.</p>"),
             "carries the not-yet-published note outside the download block"),
        ):
            with self.subTest(label):
                self.assertNotEqual(changed, page)
                self.write(gate.VERIFY_PAGE, changed)
                code, output = self.run_gate()
                self.assertEqual(code, 1, output)
                self.assertIn(report, output)
                self.assertIn(self.SHOWS, output)

    def test_placeholder_note_missing_or_repeated_fails(self):
        pending = PENDING.format(v="1.0.14")
        for label, page, report in (
            ("no note", PENDING.format(v="1.0.14").replace(NOTE.format(v="1.0.14"), ""), self.BLOCK),
            ("the note in a comment only",
             PENDING.format(v="1.0.14").replace(NOTE.format(v="1.0.14"), "<!-- " + NOTE.format(v="1.0.14") + " -->"),
             self.BLOCK),
            ("2 notes", outside(pending, NOTE.format(v="1.0.14")),
             "site/verify/index.html carries the not-yet-published note outside the download block"),
        ):
            with self.subTest(label):
                self.assertNotEqual(page, pending)
                code, output = self.pending(page)
                self.assertEqual(code, 1, output)
                self.assertIn(report + (" exactly once" if report == self.BLOCK else ""), output)

    def test_placeholder_note_for_another_version_fails(self):
        code, output = self.pending(PENDING.format(v="1.0.14").replace(NOTE.format(v="1.0.14"), NOTE.format(v="1.0.13")))
        self.assertEqual(code, 1)
        self.assertIn("the verify page says the checksum for version 1.0.13 appears after that version is published, "
                      "once a separate site update adds it, but SKILL.md says 1.0.14", output)
        self.assertIn(self.BLOCK, output)

    def test_published_checksum_with_the_note_fails(self):
        published = VERIFY.format(v="1.0.14", sum=SUM)
        for label, page in (
            ("the note alone", PENDING.format(v="1.0.14")),
            ("the note beside the published checksum", outside(published, NOTE.format(v="1.0.14"))),
        ):
            with self.subTest(label):
                self.assertNotEqual(page, published)
                self.write(gate.VERIFY_PAGE, page)
                code, output = self.run_gate()
                self.assertEqual(code, 1, output)
                self.assertIn("site/verify/index.html says the checksum appears after that version is published, once a "
                              "separate site update adds it, but site-src/release.json holds a published checksum",
                              output)

    def test_missing_install_page_fails_closed(self):
        gate.INSTALL_PAGE.unlink()
        code, output = self.run_gate()
        self.assertEqual(code, 3)
        self.assertIn("site/install/index.html does not exist", output)

    def test_missing_release_json_fails_closed(self):
        gate.RELEASE_JSON.unlink()
        code, _ = self.run_gate()
        self.assertEqual(code, 3)

    def test_malformed_release_json_fails_closed(self):
        self.write(gate.RELEASE_JSON, "{not json")
        code, _ = self.run_gate()
        self.assertEqual(code, 3)


class PluginSentenceTest(unittest.TestCase):
    """Check 10: INSTALL.md and the built verify page each carry the sentence on what the plugin install command
    installs exactly once, naming the SKILL.md version, and the built install page does not carry it, on the fixture
    of ReleaseSourceTest (SKILL.md 1.0.14). Each failure names the file, the number found and the number wanted."""

    NAMES = ReleaseSourceTest.NAMES
    setUp = ReleaseSourceTest.setUp
    tearDown = ReleaseSourceTest.tearDown
    write = staticmethod(ReleaseSourceTest.write)
    run_gate = ReleaseSourceTest.run_gate

    WANTED = ("it must carry this sentence once: The install command installs the plugin from the exact commit of "
              "release 1.0.14 that the shared marketplace names, so the installed copy matches that release.\n")

    def files(self) -> tuple:
        """Each file that must carry the sentence, as the name the gate reports it by, its path and its fixture
        text."""
        return (("INSTALL.md", gate.REPO_ROOT / "INSTALL.md", INSTALL_DOC.format(v="1.0.14")),
                ("site/verify/index.html", gate.VERIFY_PAGE, VERIFY.format(v="1.0.14", sum=SUM)))

    def test_the_right_state_passes(self):
        for name, path, text in self.files():
            self.assertEqual(path.read_text(encoding="utf-8"), text)
            self.assertEqual(text.count(SENTENCE.format(v="1.0.14")), 1, name)
        code, output = self.run_gate()
        self.assertEqual(code, 0, output)
        self.assertNotIn("the plugin install command installs", output)

    def test_a_wrong_number_in_either_file_fails(self):
        # The number typed by hand and left behind by a release, and a number in another form: each is read and
        # reported with the file, the number found and the number wanted, and the other file is not reported.
        for index in range(2):
            for number in ("1.0.13", "1.0.15", "1.0", "v1.0.14", "1.0.14-rc1"):
                self.tearDown()
                self.setUp()
                name, path, text = self.files()[index]
                with self.subTest(name=name, number=number):
                    self.write(path, text.replace(SENTENCE.format(v="1.0.14"), SENTENCE.format(v=number)))
                    code, output = self.run_gate()
                    self.assertEqual(code, 1, output)
                    self.assertIn(f"  - {name} says that the plugin install command installs the commit of release "
                                  f"{number}, but SKILL.md says 1.0.14\n", output)
                    self.assertEqual(output.count("the plugin install command installs"), 1, output)

    def test_a_missing_sentence_in_either_file_fails(self):
        # The sentence taken out, and the sentence reworded, which the rule reads as missing.
        for index in range(2):
            for label, old, new in (("taken out", SENTENCE.format(v="1.0.14"), ""),
                                    ("reworded", "the exact commit of release", "release")):
                self.tearDown()
                self.setUp()
                name, path, text = self.files()[index]
                changed = text.replace(old, new)
                with self.subTest(name=name, label=label):
                    self.assertNotEqual(changed, text)
                    self.write(path, changed)
                    code, output = self.run_gate()
                    self.assertEqual(code, 1, output)
                    self.assertIn(f"  - {name} carries 0 sentences on the release that the plugin install command "
                                  f"installs, not 1; " + self.WANTED, output)
                    self.assertEqual(output.count("the plugin install command installs"), 1, output)

    def test_a_sentence_that_stands_twice_in_either_file_fails(self):
        # Twice with the right number, and once with the right number beside once with another: the second form is
        # reported as 2 sentences and as the other number.
        for index in range(2):
            for other in ("1.0.14", "1.0.13"):
                self.tearDown()
                self.setUp()
                name, path, text = self.files()[index]
                with self.subTest(name=name, other=other):
                    self.write(path, text + "\n" + SENTENCE.format(v=other) + "\n")
                    code, output = self.run_gate()
                    self.assertEqual(code, 1, output)
                    self.assertIn(f"  - {name} carries 2 sentences on the release that the plugin install command "
                                  f"installs, not 1; " + self.WANTED, output)
                    self.assertEqual(f"  - {name} says that the plugin install command installs the commit of "
                                     f"release 1.0.13, but SKILL.md says 1.0.14\n" in output, other == "1.0.13",
                                     output)

    def test_the_sentence_on_the_install_page_fails(self):
        # The install page with the sentence, beside the verify page that carries it: with the right number, and
        # with another, which is reported as that number too. INSTALL.md and the verify page are not reported.
        self.assertEqual(gate.PLUGIN_SENTENCE.findall(gate.INSTALL_PAGE.read_text(encoding="utf-8")), [])
        for number in ("1.0.14", "1.0.13"):
            with self.subTest(number=number):
                self.write(gate.INSTALL_PAGE, INSTALL.format(v="1.0.14") + "<p>" + SENTENCE.format(v=number) + "</p>")
                code, output = self.run_gate()
                self.assertEqual(code, 1, output)
                self.assertIn("  - site/install/index.html carries 1 sentences on the release that the plugin install "
                              "command installs, not 0; it must carry none\n", output)
                self.assertEqual("  - site/install/index.html says that the plugin install command installs the "
                                 "commit of release 1.0.13, but SKILL.md says 1.0.14\n" in output, number == "1.0.13",
                                 output)
                self.assertEqual(output.count("the plugin install command installs"), 1 + (number == "1.0.13"), output)

    def test_a_missing_install_doc_fails_closed(self):
        (gate.REPO_ROOT / "INSTALL.md").unlink()
        code, output = self.run_gate()
        self.assertEqual(code, 3, output)
        self.assertIn("check-release-links: INSTALL.md does not exist", output)

    def test_the_committed_files_carry_the_sentence_for_the_committed_release(self):
        # The committed tree: INSTALL.md and the built verify page carry the sentence once with the version of
        # site-src/release.json, and the page source carries it once with the release.version token, never with a
        # number typed by hand, so tools/build-site.py writes the number of the built page. The built install page
        # and its source do not carry it.
        repo = WriterTest.REPO
        version = json.loads((repo / "site-src/release.json").read_text(encoding="utf-8"))["version"]
        for name in ("INSTALL.md", "site/verify/index.html"):
            with self.subTest(name):
                self.assertEqual(gate.PLUGIN_SENTENCE.findall((repo / name).read_text(encoding="utf-8")), [version])
        source = (repo / "site-src/pages/verify.html").read_text(encoding="utf-8")
        self.assertEqual(gate.PLUGIN_SENTENCE.findall(source), ["{{release.version}}"])
        self.assertEqual(source.count("<p>" + SENTENCE.format(v="{{release.version}}") + "</p>\n"), 1)
        for name in ("site/install/index.html", "site-src/pages/install.html"):
            with self.subTest(name):
                self.assertEqual(gate.PLUGIN_SENTENCE.findall((repo / name).read_text(encoding="utf-8")), [])


class VersionParseTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._saved = (
            gate.REPO_ROOT, gate.SITE_ROOT, gate.SKILL,
            gate.REDIRECTS, gate.VERIFY_PAGE,
        )
        self._saved_source = (gate.RELEASE_JSON, gate.INSTALL_PAGE, gate.rendered_verify_page)
        gate.rendered_verify_page = fixture_render
        root = Path(self._tmp.name)
        # The release source and the install page (checks 7 and 8) sit outside
        # SITE_ROOT and agree with the 1.0.14 site the bare-name tests write, so no
        # test fails on them. The verify page is written by each test.
        gate.RELEASE_JSON = root / "release.json"
        gate.INSTALL_PAGE = root / "install.html"
        gate.RELEASE_JSON.write_text(
            '{"version": "1.0.14", "tag": "v1.0.14", "checksum": "%s"}' % ("a" * 64), encoding="utf-8"
        )
        gate.INSTALL_PAGE.write_text("<p>zip, version 1.0.14</p>", encoding="utf-8")
        # INSTALL.md, which check 10 reads below REPO_ROOT, agrees with them too.
        (root / "INSTALL.md").write_text(INSTALL_DOC.format(v="1.0.14"), encoding="utf-8")
        gate.REPO_ROOT = root
        gate.SITE_ROOT = root / "site"
        gate.SKILL = root / "SKILL.md"
        gate.REDIRECTS = root / "_redirects"
        gate.VERIFY_PAGE = root / "verify.html"
        # REDIRECTS and VERIFY_PAGE must exist so main() reaches the version
        # parse; each test writes SKILL.md itself. SITE_ROOT is left absent, so a
        # test that parses a valid version would find no links and pass, while
        # these tests all fail at the parse before the site walk.
        gate.REDIRECTS.write_text("", encoding="utf-8")
        gate.VERIFY_PAGE.write_text("", encoding="utf-8")

    def tearDown(self):
        (gate.REPO_ROOT, gate.SITE_ROOT, gate.SKILL, gate.REDIRECTS,
         gate.VERIFY_PAGE) = self._saved
        gate.RELEASE_JSON, gate.INSTALL_PAGE, gate.rendered_verify_page = self._saved_source
        self._tmp.cleanup()

    def _expect_die(self, needle: str):
        # Assert both exit 3 AND the version-parse-specific message, so a test
        # cannot pass on an unrelated later exit-3 path (for example the empty
        # SITE_ROOT reporting no release URLs).
        err = io.StringIO()
        with self.assertRaises(SystemExit) as caught, contextlib.redirect_stderr(err):
            gate.main()
        self.assertEqual(caught.exception.code, 3)
        self.assertIn(needle, err.getvalue())

    def test_malformed_first_version_line_is_rejected(self):
        # The first Version line is authoritative; a malformed first line must
        # fail rather than fall through to a later valid one.
        gate.SKILL.write_text(
            "Version: 9.9.9 trailing\nVersion: 1.2.3\n", encoding="utf-8"
        )
        self._expect_die("not a bare X.Y.Z version")

    def test_dotted_version_is_rejected(self):
        gate.SKILL.write_text("Version: 1.0.\n", encoding="utf-8")
        self._expect_die("not a bare X.Y.Z version")

    def test_a_skill_version_not_in_canonical_form_is_refused(self):
        # A version that version_key cannot read, a component with a leading zero or with more digits than int()
        # reads, is refused (exit 3) before the site walk, with 1 line that does not echo it. Without the refusal
        # the gate compared it as text, and printed 5,000 digits in each finding.
        digits = "9" * 5000
        for version in ("01.0.2", "1.0.02", "1.0." + digits):
            with self.subTest(version[:8]):
                gate.SKILL.write_text(f"Version: {version}\n", encoding="utf-8")
                err = io.StringIO()
                with self.assertRaises(SystemExit) as caught, contextlib.redirect_stderr(err):
                    gate.main()
                self.assertEqual(caught.exception.code, 3)
                self.assertEqual(err.getvalue(),
                                 "check-release-links: the first 'Version:' line in "
                                 "cleanlanguage/skills/cleanlanguage/SKILL.md is not X.Y.Z in canonical form; write "
                                 "it there as 3 numbers that int() reads, none with a leading zero, such as 1.0.2 "
                                 "and not 01.0.2\n")
                self.assertNotIn(digits[:8], err.getvalue())

    def test_missing_version_line_is_rejected(self):
        gate.SKILL.write_text("name: cleanlanguage\n", encoding="utf-8")
        self._expect_die("no 'Version:' line found")

    def test_non_utf8_skill_is_rejected(self):
        gate.SKILL.write_bytes(b"Version: 1.0.14\xff\n")
        self._expect_die("could not be read")

    def _valid_url(self, version):
        return (
            "https://github.com/jposluns/cleanlanguage/releases/download/"
            f"v{version}/cleanlanguage-{version}.zip"
        )

    def test_unreadable_site_file_fails_closed(self):
        # A site file that is not valid UTF-8, whose name ends .html or has no
        # ending and does not start with a dot, must fail closed and name
        # the file, not be silently skipped -- a skipped file could carry a
        # stale release link that then ships unnoticed.
        gate.SKILL.write_text("Version: 1.0.14\n", encoding="utf-8")
        gate.SITE_ROOT.mkdir(parents=True, exist_ok=True)
        (gate.SITE_ROOT / "page.html").write_bytes(b"<a>\xff</a>\n")
        self._expect_die("site/page.html could not be read")

    def test_unreadable_redirects_fails_closed(self):
        # A present-but-unreadable _redirects must exit 3 naming the file, not
        # raise an uncaught traceback (which mislabels it as exit 1).
        gate.SKILL.write_text("Version: 1.0.14\n", encoding="utf-8")
        gate.SITE_ROOT.mkdir(parents=True, exist_ok=True)
        (gate.SITE_ROOT / "index.html").write_text(
            f'<a href="{self._valid_url("1.0.14")}">dl</a>\n', encoding="utf-8"
        )
        gate.REDIRECTS.write_bytes(b"\xff\n")
        self._expect_die("site/_redirects could not be read")

    def test_unreadable_verify_page_fails_closed(self):
        # A present-but-unreadable verify page must exit 3 naming the file, not
        # raise an uncaught traceback.
        gate.SKILL.write_text("Version: 1.0.14\n", encoding="utf-8")
        gate.SITE_ROOT.mkdir(parents=True, exist_ok=True)
        (gate.SITE_ROOT / "index.html").write_text(
            f'<a href="{self._valid_url("1.0.14")}">dl</a>\n', encoding="utf-8"
        )
        gate.REDIRECTS.write_text(self._valid_url("1.0.14") + "\n", encoding="utf-8")
        gate.VERIFY_PAGE.write_bytes(b"\xff\n")
        self._expect_die("site/verify/index.html could not be read")

    def test_present_but_unreadable_skill_reports_could_not_be_read(self):
        # The existence pre-check must distinguish a missing file from one that
        # exists but cannot be stat'd (an unreadable parent, say): the latter
        # reports "could not be read", not the misleading "does not exist". It
        # still fails closed either way; only the message differs.
        # The pre-check reads the entry with os.lstat, so that is the call made to fail.
        gate.SKILL.write_text("Version: 1.0.14\n", encoding="utf-8")
        real_lstat = os.lstat

        def fake_lstat(path, *args, **kwargs):
            if Path(path) == gate.SKILL:
                raise PermissionError(13, "Permission denied")
            return real_lstat(path, *args, **kwargs)

        with unittest.mock.patch.object(gate.os, "lstat", fake_lstat):
            self._expect_die("SKILL.md could not be read: [Errno 13]")

    def test_present_but_non_regular_skill_is_rejected(self):
        # A required path that exists but is not a regular file must fail closed
        # at the pre-check with "is not a regular file". A directory is used
        # rather than a fifo so that if the S_ISREG guard ever regressed, the
        # downstream read fails fast (IsADirectoryError) and this test fails
        # cleanly, instead of blocking forever on a writer-less fifo. The guard
        # rejects fifos and sockets by the same S_ISREG check.
        gate.SKILL.mkdir()
        try:
            self._expect_die("SKILL.md is not a regular file")
        finally:
            gate.SKILL.rmdir()

    @unittest.skipIf(
        hasattr(os, "geteuid") and os.geteuid() == 0,
        "chmod is not restrictive when running as root",
    )
    def test_unreadable_site_directory_fails_closed(self):
        # os.walk/rglob silently drop files under a directory they cannot list;
        # the gate must fail closed on such a directory, not skip it (a stale
        # link inside it would otherwise ship undetected).
        gate.SKILL.write_text("Version: 1.0.14\n", encoding="utf-8")
        gate.SITE_ROOT.mkdir(parents=True, exist_ok=True)
        (gate.SITE_ROOT / "index.html").write_text(
            f'<a href="{self._valid_url("1.0.14")}">dl</a>\n', encoding="utf-8"
        )
        secret = gate.SITE_ROOT / "archive"
        secret.mkdir()
        (secret / "old.html").write_text("stale", encoding="utf-8")
        os.chmod(secret, 0o000)
        try:
            self._expect_die("site/archive could not be read")
        finally:
            os.chmod(secret, 0o755)

    @unittest.skipIf(
        hasattr(os, "geteuid") and os.geteuid() == 0,
        "chmod is not restrictive when running as root",
    )
    def test_unreadable_file_in_unreadable_directory_fails_closed(self):
        # A directory readable for names but not traversable (mode 0o400) lets
        # os.walk list a file inside it, but stat and read of that file are
        # denied. is_file() would swallow the error and skip the file; the gate
        # must fail closed instead of dropping a possibly-stale page.
        gate.SKILL.write_text("Version: 1.0.14\n", encoding="utf-8")
        gate.SITE_ROOT.mkdir(parents=True, exist_ok=True)
        (gate.SITE_ROOT / "index.html").write_text(
            f'<a href="{self._valid_url("1.0.14")}">dl</a>\n', encoding="utf-8"
        )
        locked = gate.SITE_ROOT / "archive"
        locked.mkdir()
        (locked / "old.html").write_text("stale", encoding="utf-8")
        os.chmod(locked, 0o400)
        try:
            self._expect_die("site/archive/old.html could not be read")
        finally:
            os.chmod(locked, 0o755)

    def test_directory_classification_error_fails_closed(self):
        # os.walk treats an entry whose is_dir() raises an OSError as a
        # non-directory and never descends it, silently dropping the subtree.
        # The scandir walk must fail closed on such a classification error. It classifies each entry by its stat,
        # without following a symbolic link, so the error is injected there as well as in is_dir().
        gate.SKILL.write_text("Version: 1.0.14\n", encoding="utf-8")
        gate.SITE_ROOT.mkdir(parents=True, exist_ok=True)
        (gate.SITE_ROOT / "index.html").write_text(
            f'<a href="{self._valid_url("1.0.14")}">dl</a>\n', encoding="utf-8"
        )
        (gate.SITE_ROOT / "install").mkdir()
        (gate.SITE_ROOT / "install" / "page.html").write_text("stale", encoding="utf-8")
        real_scandir = os.scandir

        def raising_scandir(target):
            for entry in real_scandir(target):
                if entry.name == "install":
                    proxy = unittest.mock.Mock(wraps=entry)
                    proxy.name = entry.name
                    proxy.path = entry.path
                    proxy.is_dir.side_effect = OSError(5, "injected classification error")
                    proxy.stat.side_effect = OSError(5, "injected classification error")
                    yield proxy
                else:
                    yield entry

        with unittest.mock.patch("os.scandir", raising_scandir):
            self._expect_die("site/install could not be read")

    def _write_consistent_site(self, page_text):
        # A site that passes every other rule, so a test fails only on the
        # page text it supplies.
        gate.SKILL.write_text("Version: 1.0.14\n", encoding="utf-8")
        gate.SITE_ROOT.mkdir(parents=True, exist_ok=True)
        (gate.SITE_ROOT / "install.html").write_text(page_text, encoding="utf-8")
        gate.REDIRECTS.write_text(
            f"/claude/download {self._valid_url('1.0.14')} 302\n"
            f"/download {self._valid_url('1.0.14')} 302\n"
            f"/download/checksum {self._valid_url('1.0.14')}.sha256 302\n", encoding="utf-8")
        gate.VERIFY_PAGE.write_text(VERIFY.format(v="1.0.14", sum="a" * 64), encoding="utf-8")

    def _run_gate(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = gate.main()
        return code, out.getvalue()

    def test_stale_bare_file_name_fails(self):
        # A version-named file name written out bare, outside any URL, must
        # name the current version. An earlier install page had such a name
        # as an example, which once kept the old version after a release.
        self._write_consistent_site(
            f'<a href="{self._valid_url("1.0.14")}">dl</a>\n'
            "<p>for example <code>cleanlanguage-1.0.13.zip</code></p>\n"
        )
        code, out = self._run_gate()
        self.assertEqual(code, 1)
        self.assertIn(
            "site/install.html names the file cleanlanguage-1.0.13.zip, "
            "but SKILL.md says 1.0.14",
            out,
        )

    def test_current_bare_file_name_passes(self):
        self._write_consistent_site(
            f'<a href="{self._valid_url("1.0.14")}">dl</a>\n'
            "<p>for example <code>cleanlanguage-1.0.14.zip</code></p>\n"
        )
        code, out = self._run_gate()
        self.assertEqual(code, 0, out)

    def test_stale_url_is_not_also_reported_as_a_bare_name(self):
        # A stale URL is reported once, as a link, not again as a file name.
        self._write_consistent_site(
            f'<a href="{self._valid_url("1.0.14")}">dl</a>\n'
            f'<a href="{self._valid_url("1.0.13")}">old</a>\n'
        )
        code, out = self._run_gate()
        self.assertEqual(code, 1)
        self.assertIn("site/install.html links at version 1.0.13", out)
        self.assertNotIn("names the file", out)

    def test_plugin_zip_and_sums_links_are_held_to_the_release(self):
        # GitHub plugin zip and SHA256SUMS links on site/install.html: RELEASE_URL never matches them, so each is
        # checked on its own; pointed at the current release they pass, and pointed at an older one each fails.
        base = "https://github.com/jposluns/cleanlanguage/releases/download/"

        def page(plugin_tag, plugin_version, sums_tag):
            return (f'<a href="{self._valid_url("1.0.14")}">dl</a>\n'
                    f'<a href="{base}{plugin_tag}/cleanlanguage-plugin-{plugin_version}.zip">plugin</a>\n'
                    f'<a href="{base}{sums_tag}/SHA256SUMS">sums</a>\n')

        self._write_consistent_site(page("v1.0.14", "1.0.14", "v1.0.14"))
        code, out = self._run_gate()
        self.assertEqual(code, 0, out)
        for args, expected in (
            (("v1.0.13", "1.0.13", "v1.0.14"),
             "site/install.html links the plugin zip at version 1.0.13, but SKILL.md says 1.0.14"),
            (("v1.0.13", "1.0.14", "v1.0.14"), "site/install.html uses tag v1.0.13 for plugin zip version 1.0.14"),
            (("v1.0.14", "1.0.14", "v1.0.13"),
             "site/install.html links SHA256SUMS at tag v1.0.13, but SKILL.md says 1.0.14"),
        ):
            with self.subTest(args):
                self._write_consistent_site(page(*args))
                code, out = self._run_gate()
                self.assertEqual(code, 1, out)
                self.assertIn(expected, out)

    def test_stale_bare_plugin_zip_name_fails(self):
        # The plugin zip's name written out bare, here in a hash command, is held to the release as
        # the skill zip's is; a name inside a plugin zip link is judged as a link, not again as a bare name.
        base = "https://github.com/jposluns/cleanlanguage/releases/download/"

        def page(link_version, bare_version):
            return (f'<a href="{self._valid_url("1.0.14")}">dl</a>\n'
                    f'<a href="{base}v{link_version}/cleanlanguage-plugin-{link_version}.zip">plugin</a>\n'
                    f"<p>Run <code>sha256sum cleanlanguage-plugin-{bare_version}.zip</code></p>\n")

        self._write_consistent_site(page("1.0.14", "1.0.14"))
        code, out = self._run_gate()
        self.assertEqual(code, 0, out)
        self._write_consistent_site(page("1.0.14", "1.0.13"))
        code, out = self._run_gate()
        self.assertEqual(code, 1, out)
        self.assertIn("site/install.html names the file cleanlanguage-plugin-1.0.13.zip, but SKILL.md says 1.0.14", out)
        self._write_consistent_site(page("1.0.13", "1.0.14"))
        code, out = self._run_gate()
        self.assertEqual(code, 1, out)
        self.assertIn("site/install.html links the plugin zip at version 1.0.13", out)
        self.assertNotIn("names the file", out)


def exclude_draft_home(root: Path) -> None:
    """Exclude the draft's home page from the sitemap under ``root``, as the draft branch does: tools/build-site.py
    refuses to build a staged draft without that exclusion."""
    path = root / "tools/sitemap-config.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["exclude"] = [entry for entry in data["exclude"] if entry != "draft/index.html"] + ["draft/index.html"]
    path.write_text(json.dumps(data), encoding="utf-8")


HOSTED_ENTRY = re.compile(r"cleanlanguage-.*\.zip(\.sha256)?|SHA256SUMS")
HOSTED_RULE = re.compile(r"/downloads/(cleanlanguage-[^/\s]*\.zip(\.sha256)?|SHA256SUMS)")
HOSTED_STATIC_LINE = re.compile(r',\n    "downloads/(cleanlanguage-[^"]*\.zip(\.sha256)?|SHA256SUMS)"')


def unhosted_redirect_lines(lines: list[str], release_zip: str | None = None) -> list[str]:
    """The lines of site/_redirects in the unhosted state, derived from ``lines``, the committed file's: no line
    naming cleanlanguage-plugin or the skill latest zip, and /claude/download and /download sent to the GitHub asset
    that the /download/checksum line names without its .sha256, as redirects_body() of tools/set-release-links.py
    writes them while nothing is hosted. While the /download/checksum line names a hosted sidecar (the paired
    pre-tag window), the 2 are sent to ``release_zip`` (release_zip_url) and that line to its .sha256. On lines
    already in the unhosted state this changes nothing.
    tools/test-install-page.py, tools/test-build-site.py and tools/test-release-checksum-live.py carry the same
    helper for their fixtures."""
    checksum = next((line.split(" ") for line in lines if line.startswith("/download/checksum ")), [])
    zip_url = checksum[1][:-len(".sha256")] if len(checksum) == 3 and checksum[1].endswith(".zip.sha256") else None
    if zip_url is not None and zip_url.startswith("/downloads/"):
        zip_url = release_zip
    kept = []
    for line in lines:
        if "cleanlanguage-plugin" in line or "cleanlanguage-skill-latest" in line:
            continue
        fields = line.split(" ")
        if zip_url is not None and len(fields) == 3 and fields[0] in ("/claude/download", "/download") \
                and fields[1].startswith("/downloads/"):
            line = " ".join((fields[0], zip_url, fields[2]))
        elif zip_url is not None and len(fields) == 3 and fields[0] == "/download/checksum" \
                and fields[1].startswith("/downloads/"):
            line = " ".join((fields[0], zip_url + ".sha256", fields[2]))
        kept.append(line)
    return kept


def release_zip_url(root: Path) -> str | None:
    """The GitHub zip of the release that site-src/release.json under ``root`` names, as rewrite() of
    tools/set-release-links.py forms it, or None while that file is absent."""
    path = root / "site-src/release.json"
    if not path.exists():
        return None
    release = json.loads(path.read_bytes().decode("utf-8"))
    return (f"https://github.com/jposluns/cleanlanguage/releases/download/{release['tag']}"
            f"/cleanlanguage-{release['version']}.zip")


def unhost(root: Path) -> None:
    """Put the copy of the committed tree under ``root`` into the unhosted state,
    so a fixture that needs that state builds it and never inherits a hosted zip: no
    ``site/downloads/SHA256SUMS``, no hosted zip and no ``.zip.sha256`` sidecar under ``site/downloads/``,
    ``site/_redirects``
    as unhosted_redirect_lines() derives it, and no ``static_files`` entry of any hosted file in
    ``site-src/site.json``.
    site/_headers loses only a block whose first line that is neither blank nor a comment is exactly /downloads/ and
    SHA256SUMS or cleanlanguage-<x>.zip, with or without .sha256, and only where the file ends with a line feed.
    ``site-src/release.json`` names no hosted file, so it is kept. On a committed tree in the
    unhosted state this changes nothing."""
    downloads = root / "site/downloads"
    if downloads.is_dir():
        for entry in downloads.iterdir():
            if HOSTED_ENTRY.fullmatch(entry.name):
                if entry.is_dir() and not entry.is_symlink():
                    shutil.rmtree(entry)
                else:
                    entry.unlink()
    redirects = root / "site/_redirects"
    if redirects.exists():
        lines = redirects.read_bytes().decode("utf-8").split("\n")
        redirects.write_bytes("\n".join(unhosted_redirect_lines(lines, release_zip_url(root))).encode("utf-8"))
    headers = root / "site/_headers"
    if headers.exists():
        text = headers.read_bytes().decode("utf-8")
        if text.endswith("\n"):
            blocks = text[:-1].split("\n\n")
            kept = [block for block in blocks
                    if not HOSTED_RULE.fullmatch(next((line for line in block.split("\n")
                                                       if line.strip() and not line.strip().startswith("#")), ""))]
            headers.write_bytes(("\n\n".join(kept) + "\n").encode("utf-8"))
    site = root / "site-src/site.json"
    if site.exists():
        site.write_bytes(HOSTED_STATIC_LINE.sub("", site.read_bytes().decode("utf-8")).encode("utf-8"))


def committed_hosted_version(repo: Path) -> str | None:
    """The plugin version that the committed ``site/downloads/SHA256SUMS`` of ``repo`` names, or None while that file
    is absent (the unhosted state)."""
    sums = repo / "site/downloads/SHA256SUMS"
    if not sums.exists():
        return None
    match = gate.SUMS_LINES.fullmatch(sums.read_bytes().decode("utf-8"))
    return None if match is None else match.group(4)


class WriterTest(unittest.TestCase):
    """set-release-links.py regenerates the pages it owns, restamps them and keeps every redirect. setUp runs
    unhost() on the copy; a case that needs the hosted state
    builds it."""

    REPO = Path(__file__).resolve().parent.parent
    INPUTS = (
        "tools/build-site.py",
        "tools/check-install-page.py",
        "INSTALL.md",
        "site-src",
        "cleanlanguage/skills/cleanlanguage/SKILL.md",
        "cleanlanguage/skills/cleanlanguage/references",
        "site",
        ".baseline/pin.toml",
        "tools/sitemap-config.json",
        "tools/vendor",
    )

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._saved = (writer.REPO_ROOT, writer.SITE)
        root = Path(self._tmp.name)
        for relative in self.INPUTS:
            source, target = self.REPO / relative, root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            if source.is_dir():
                shutil.copytree(source, target)
            else:
                shutil.copyfile(source, target)
        # The committed site/ is copied whole, so the writer can tell which pages a release changes, and then put
        # into the unhosted state, so no case inherits a plugin zip the committed tree hosts.
        unhost(root)
        skill = root / "cleanlanguage/skills/cleanlanguage/SKILL.md"
        text = skill.read_text(encoding="utf-8")
        # The release under test is the next patch version after the copied SKILL.md's, the target
        # tools/release-dry-run.sh chooses, so the test holds at every version, the bump included.
        self.current = gate.SKILL_VERSION.match(gate.VERSION_LINE.search(text).group(0)).group(1)
        major_minor, patch = self.current.rsplit(".", 1)
        self.next = f"{major_minor}.{int(patch) + 1}"
        skill.write_text(re.sub(r"^Version: [0-9.]+", "Version: " + self.next, text, count=1, flags=re.M), encoding="utf-8")
        writer.REPO_ROOT = root
        writer.SITE = root / "site"
        # The copied SKILL.md is at or above FIRST_PAIRED_VERSION, so the cases here that publish in the unhosted or
        # plugin-only layout would trip the pair latch; the fixture pins the latch out of reach, and LatchTest holds
        # the latch itself. The writer injects its value into the check-headers module it loads, so patching the
        # writer also covers that embedded copy.
        self._latched = (writer.FIRST_PAIRED_VERSION, gate.FIRST_PAIRED_VERSION, headers_gate.FIRST_PAIRED_VERSION)
        writer.FIRST_PAIRED_VERSION = gate.FIRST_PAIRED_VERSION = headers_gate.FIRST_PAIRED_VERSION = "9999.0.0"
        # The flat latch is pinned to the empty string in the same 3 modules, whatever value the tools carry.
        self._flat_latched = (writer.FIRST_FLAT_VERSION, gate.FIRST_FLAT_VERSION, headers_gate.FIRST_FLAT_VERSION)
        writer.FIRST_FLAT_VERSION = gate.FIRST_FLAT_VERSION = headers_gate.FIRST_FLAT_VERSION = ""
        self.root = root

    def tearDown(self):
        writer.REPO_ROOT, writer.SITE = self._saved
        writer.FIRST_PAIRED_VERSION, gate.FIRST_PAIRED_VERSION, headers_gate.FIRST_PAIRED_VERSION = self._latched
        writer.FIRST_FLAT_VERSION, gate.FIRST_FLAT_VERSION, headers_gate.FIRST_FLAT_VERSION = self._flat_latched
        self._tmp.cleanup()

    def plan(self) -> dict:
        planned = writer.rewrite(self.next, "v" + self.next, "a" * 64, "2026-11-04")
        return {path.relative_to(self.root).as_posix(): (text.decode("utf-8") if isinstance(text, bytes) else text)
                for path, text in planned.items()}

    def test_every_page_names_the_new_release_file(self):
        planned = self.plan()
        install, verify = planned["site/install/index.html"], planned["site/verify/index.html"]
        for text in (install, verify):
            self.assertNotIn(f"cleanlanguage-{self.current}.zip", text)
            self.assertNotIn(f"version {self.current}", text)
        # The install page names the release file in its 2 hash commands, each at the end of its pre. The command
        # for Windows is held whole: it names the zip 5 times.
        self.assertIn(f"shasum -a 256 -c cleanlanguage-{self.next}.zip.sha256</pre>", install)
        self.assertIn(self.windows_command(), install)
        self.assertIn(f"sha256sum cleanlanguage-{self.next}.zip", verify)
        self.assertIn('<code class="sum" id="published-checksum">' + "a" * 64 + "</code>", verify)
        self.assertIn(f"published checksum for version {self.next} is", verify)
        self.assertEqual(json.loads(planned["site-src/release.json"]),
                         {"version": self.next, "tag": "v" + self.next, "checksum": "a" * 64})

    def windows_command(self) -> str:
        """The command for Windows of the install page's hash check for the release under test, as the page must
        hold it, with the end tag of its pre."""
        zip_name = f"cleanlanguage-{self.next}.zip"
        return (f"if ((Get-FileHash {zip_name} -Algorithm SHA256).Hash -eq ((Select-String -Path {zip_name}.sha256 "
                f"-Pattern ' {zip_name}$').Line -split ' ')[0]) {{ '{zip_name}: OK' }} else {{ '{zip_name}: FAILED' }}</pre>")

    def test_a_page_with_the_old_bare_windows_command_lacks_the_new_one(self):
        # A planted fault: the generator of the copy writes the bare Get-FileHash line again, which printed a hash
        # for the reader to compare by eye. The page that the writer then plans ends its pre with that line and
        # does not hold the command that compares, so the assertion of the case above fails on it.
        tool = self.root / "tools/build-site.py"
        source = tool.read_text(encoding="utf-8")
        new = ("""        f"if ((Get-FileHash {zip_name} -Algorithm SHA256).Hash -eq ((Select-String -Path {zip_name}.sha256 "\n"""
               """        f"-Pattern ' {zip_name}$').Line -split ' ')[0]) {{ '{zip_name}: OK' }} else """
               """{{ '{zip_name}: FAILED' }}</pre>",\n""")
        old = """        f"Get-FileHash {zip_name} -Algorithm SHA256</pre>",\n"""
        self.assertEqual(source.count(new), 1, "the generator no longer writes the command for Windows in this form")
        tool.write_text(source.replace(new, old), encoding="utf-8")
        install = self.plan()["site/install/index.html"]
        self.assertIn(f"Get-FileHash cleanlanguage-{self.next}.zip -Algorithm SHA256</pre>", install)
        self.assertNotIn(self.windows_command(), install)

    def test_a_staged_draft_gets_the_redirects_and_no_live_page(self):
        # While a draft is staged, the writer writes what the offline gate's draft advice says: site/_redirects,
        # release.json, INSTALL.md, the modified dates and the hosted static_files entries in site.json, the draft's
        # pages and, on
        # the hosted zip side, site/_headers, site/downloads/SHA256SUMS and, on a flip, the .zip.sha256 sidecars;
        # no live page.
        site_json = self.root / "site-src/site.json"
        text = site_json.read_text(encoding="utf-8")
        self.assertEqual(text.count('"base": "/",'), 1)
        site_json.write_text(text.replace('"base": "/",', '"base": "/draft/",'), encoding="utf-8")
        exclude_draft_home(self.root)
        planned = self.plan()
        for name in ("site/_redirects", "site-src/release.json", "site-src/site.json", "site/draft/verify/index.html"):
            self.assertIn(name, planned)
        self.assertEqual([name for name in planned if name.startswith("site/") and not name.startswith("site/draft/")],
                         ["site/_redirects"])
        self.assertEqual(sorted(name for name in planned if not name.startswith("site/")),
                         ["INSTALL.md", "site-src/release.json", "site-src/site.json"])

    def test_the_install_doc_sentence_gets_the_new_release(self):
        # The writer sets the release number of the sentence of INSTALL.md to --version and keeps every other byte,
        # and the gate passes the tree it leaves; a second run changes nothing.
        doc = self.root / "INSTALL.md"
        before = doc.read_text(encoding="utf-8")
        self.assertEqual(writer.PLUGIN_SENTENCE.findall(before), [self.current])
        self.assertEqual(self.plan()["INSTALL.md"],
                         before.replace(SENTENCE.format(v=self.current), SENTENCE.format(v=self.next)))
        self.apply(ZEROS)
        after = doc.read_bytes()
        self.assertEqual(writer.PLUGIN_SENTENCE.findall(after.decode("utf-8")), [self.next])
        self.assertEqual(self.gate_code(), 0)
        self.apply(ZEROS)
        self.assertEqual(doc.read_bytes(), after)

    def test_an_install_doc_without_exactly_1_sentence_is_refused(self):
        # INSTALL.md without the sentence, with the sentence twice, or missing: the run is refused (exit 2) before
        # any write, in --check mode as in a write, since check 10 of the gate would fail the tree it left.
        doc = self.root / "INSTALL.md"
        text = doc.read_text(encoding="utf-8")
        sentence = SENTENCE.format(v=self.current)
        release = self.root / "site-src/release.json"
        committed = release.read_bytes()
        for label, changed, message in (
            ("no sentence", text.replace(sentence, ""), "INSTALL.md carries 0 sentences on the release"),
            ("the sentence twice", text + "\n" + sentence + "\n", "INSTALL.md carries 2 sentences on the release"),
            ("no file", None, "INSTALL.md could not be read: it does not exist"),
        ):
            for check in (False, True):
                with self.subTest(label=label, check=check):
                    if changed is None:
                        doc.unlink(missing_ok=True)
                    else:
                        doc.write_text(changed, encoding="utf-8")
                    argv = ["set-release-links.py", "--version", self.next, "--checksum", ZEROS, "--date",
                            "2026-11-04", *(["--check"] if check else [])]
                    err = io.StringIO()
                    with unittest.mock.patch("sys.argv", argv), contextlib.redirect_stdout(io.StringIO()), \
                            contextlib.redirect_stderr(err):
                        with self.assertRaises(SystemExit) as stop:
                            writer.main()
                    self.assertEqual(stop.exception.code, 2, err.getvalue())
                    self.assertIn(message, err.getvalue())
                    self.assertEqual(release.read_bytes(), committed)

    def apply(self, checksum: str) -> str:
        """Write what the writer plans for ``checksum`` into the copy, returning the verify page."""
        for path, data in writer.rewrite(self.next, "v" + self.next, checksum, "2026-11-04").items():
            path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
        return (self.root / "site/verify/index.html").read_text(encoding="utf-8")

    def gate_code(self) -> int:
        """Run check-release-links.py against the copy."""
        saved = {name: getattr(gate, name) for name in ReleaseSourceTest.NAMES}
        gate.REPO_ROOT, gate.SITE_ROOT = self.root, self.root / "site"
        gate.SKILL = self.root / "cleanlanguage/skills/cleanlanguage/SKILL.md"
        gate.REDIRECTS = self.root / "site/_redirects"
        gate.INSTALL_PAGE = self.root / "site/install/index.html"
        gate.VERIFY_PAGE = self.root / "site/verify/index.html"
        gate.RELEASE_JSON = self.root / "site-src/release.json"
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                return gate.main()
        finally:
            for name, value in saved.items():
                setattr(gate, name, value)

    def test_the_placeholder_and_the_flip_round_trip(self):
        # A bump writes the zero placeholder and the not-yet-published page; the flip restores the published one.
        note = (f"The checksum for version {self.next} appears here after that version is published, once a separate "
                "site update adds it; compare the checksum of your file with it then.")
        pending = self.apply(ZEROS)
        self.assertIn(note, pending)
        for gone in ("published checksum", 'id="published-checksum"', ".zip.sha256", "Step 3", "do not install"):
            self.assertNotIn(gone, pending)
        self.assertEqual(self.gate_code(), 0)
        published = self.apply("a" * 64)
        for needed in (f"The published checksum for version {self.next} is:", f"cleanlanguage-{self.next}.zip.sha256",
                       '<code class="sum" id="published-checksum">' + "a" * 64 + "</code>", "Step 3"):
            self.assertIn(needed, published)
        self.assertNotIn(note, published)
        self.assertEqual(self.gate_code(), 0)
        self.assertEqual(self.apply(ZEROS), pending)

    def write_links(self, checksum: str, version: str | None = None, date: str = "2026-11-04") -> tuple[int, str]:
        """Run set-release-links.py's main on the copy for ``checksum``, ``version`` (the next release when it is None;
        any other value, the empty string included, is passed as given) and ``date``, returning its exit code and
        stderr."""
        version = self.next if version is None else version
        argv = ["set-release-links.py", "--version", version, "--checksum", checksum, "--date", date]
        err = io.StringIO()
        with unittest.mock.patch("sys.argv", argv), contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(err):
            try:
                code = writer.main()
            except SystemExit as stop:
                code = stop.code
        return code, err.getvalue()

    def placeholder_refusals(self) -> tuple:
        """The rows of the first loop of test_a_checksum_close_to_the_placeholder_is_refused: refused checksums."""
        return ("0" * 63 + "1", "0" * 56 + "89abcdef")

    def placeholder_passes(self) -> tuple:
        """The rows of the second loop of test_a_checksum_close_to_the_placeholder_is_refused: checksums that pass."""
        return (ZEROS, "0" * 55 + "123456789", "1234abcd" * 8)

    def test_a_checksum_close_to_the_placeholder_is_refused(self):
        # The writer refuses a checksum other than the zero placeholder with 56 or more of its 64
        # digits 0, such as a mistyped placeholder, before it writes anything, and the gate fails one written by hand
        # (exit 1, not the generator's refusal). The zero placeholder, 55 digits 0 and a real-looking checksum pass.
        # Each subtest, and the check after the loops, runs on a fresh copy, made as setUp makes it, so none depends
        # on what another left behind.
        for checksum in self.placeholder_refusals():
            with self.subTest(checksum):
                self.tearDown()
                self.setUp()
                release = self.root / "site-src/release.json"
                before = release.read_bytes()
                code, err = self.write_links(checksum)
                self.assertEqual(code, 2, err)
                # The whole message, the steps of the flip included, as a user sees it.
                self.assertIn(f"set-release-links: {checksum} is not the zero placeholder but has "
                              f"{checksum.count('0')} of its 64 digits 0, such as a mistyped placeholder; pass the "
                              "zero placeholder until the release is published, and after that, the published release "
                              "checksum (--checksum) and --plugin-checksum, with the published skill and plugin zips "
                              "of the release committed under site/downloads/, and --flat-checksum (the SHA-256 of "
                              "the published flat zip) "
                              "with that zip committed beside them only for a version that is not below "
                              "FIRST_FLAT_VERSION of tools/set-release-links.py, for none while that is empty, every "
                              "file of an incomplete hosted "
                              "pair removed, and every file of the oldest version removed when more than 5 versions "
                              "would stay, in 1 pass\n", err)
                self.assertEqual(release.read_bytes(), before)
        for checksum in self.placeholder_passes():
            with self.subTest(checksum):
                self.tearDown()
                self.setUp()
                release = self.root / "site-src/release.json"
                self.assertEqual(self.write_links(checksum), (0, ""))
                self.assertEqual(json.loads(release.read_text(encoding="utf-8"))["checksum"], checksum)
                self.assertEqual(self.gate_code(), 0)
        self.tearDown()
        self.setUp()
        release = self.root / "site-src/release.json"
        self.assertEqual(self.write_links("1234abcd" * 8), (0, ""))
        release.write_text(release.read_text(encoding="utf-8").replace("1234abcd" * 8, "0" * 63 + "1"),
                           encoding="utf-8")
        self.assertEqual(self.gate_code(), 1)

    def final_newline_refusals(self) -> tuple:
        """The rows of test_a_version_or_date_with_a_final_newline_is_refused: --version, --date and reason."""
        with_lf = self.next + "\n"
        return ((with_lf, "2026-11-04", f"{with_lf!r} is not a version number"),
                (None, "2026-11-04\n", "'2026-11-04\\n' is not a YYYY-MM-DD date"))

    def test_a_version_or_date_with_a_final_newline_is_refused(self):
        # --version and --date are checked with a full match, so a value with a final LF is refused (exit 2) with
        # the reason of its form, before anything is written. A $ anchor would admit that LF past the form check, so
        # the value would be refused later, if at all, and with another reason.
        # Each subtest, and the write after the loop, runs on a fresh copy, made as setUp makes it, so none depends
        # on what another left behind.
        for version, date, reason in self.final_newline_refusals():
            with self.subTest(version=version, date=date):
                self.tearDown()
                self.setUp()
                release = self.root / "site-src/release.json"
                before = release.read_bytes()
                code, err = self.write_links(ZEROS, version, date)
                self.assertEqual(code, 2, err)
                self.assertIn(f"set-release-links: {reason}", err)
                self.assertEqual(release.read_bytes(), before)
        self.tearDown()
        self.setUp()
        self.assertEqual(self.write_links(ZEROS), (0, ""))

    def test_an_empty_version_is_passed_to_the_writer_and_refused(self):
        # write_links passes an empty version to the writer as given, not as the next release, so the writer refuses
        # it (exit 2) with the reason of its form before anything is written. An omitted version is the next release.
        release = self.root / "site-src/release.json"
        before = release.read_bytes()
        code, err = self.write_links(ZEROS, "")
        self.assertEqual(code, 2, err)
        self.assertIn("set-release-links: '' is not a version number", err)
        self.assertEqual(release.read_bytes(), before)
        self.assertEqual(self.write_links(ZEROS), (0, ""))
        self.assertEqual(json.loads(release.read_text(encoding="utf-8"))["version"], self.next)

    def non_ascii_dates(self) -> list:
        """The rows of test_a_date_in_digits_outside_ascii_is_refused_for_its_form: the refused --date values."""
        # 2026-11-04 written wholly in each of 3 digit sets, each the 10 digits that start at its zero: Arabic-Indic
        # (U+0660 to U+0669), fullwidth (U+FF10 to U+FF19) and Devanagari (U+0966 to U+096F); then 2026-11-04 with
        # only its last digit Arabic-Indic, U+0664 (ARABIC-INDIC DIGIT FOUR) in place of the ASCII 4.
        dates = ["".join(chr(zero + int(c)) if c.isdigit() else c for c in "2026-11-04")
                 for zero in (0x660, 0xFF10, 0x966)]
        return dates + ["2026-11-0" + chr(0x664)]

    def test_a_date_in_digits_outside_ascii_is_refused_for_its_form(self):
        # The --date form takes only the ASCII digits 0-9, so a date written wholly or partly in other Unicode digits
        # (Arabic-Indic, fullwidth or Devanagari here) is refused (exit 2) as not a YYYY-MM-DD date before anything is
        # written. Without re.ASCII, \d admits those digits, and the date is refused later with another reason.
        # Each subtest, and the write after the loop, runs on a fresh copy, made as setUp makes it, so none depends
        # on what another left behind.
        for date in self.non_ascii_dates():
            with self.subTest(date=date):
                self.tearDown()
                self.setUp()
                release = self.root / "site-src/release.json"
                before = release.read_bytes()
                code, err = self.write_links(ZEROS, None, date)
                self.assertEqual(code, 2, err)
                self.assertIn(f"set-release-links: {date!r} is not a YYYY-MM-DD date", err)
                self.assertEqual(release.read_bytes(), before)
        self.tearDown()
        self.setUp()
        self.assertEqual(self.write_links(ZEROS), (0, ""))

    def test_only_the_changed_pages_are_restamped(self):
        planned = self.plan()
        pages = {page["id"]: page for page in json.loads(planned["site-src/site.json"])["pages"]}
        before = {page["id"]: page for page in json.loads((self.root / "site-src/site.json").read_text(encoding="utf-8"))["pages"]}
        for page_id in pages:
            expected = "2026-11-04" if page_id in ("install", "verify") else before[page_id].get("modified")
            self.assertEqual(pages[page_id].get("modified"), expected, page_id)
        for page in ("install", "verify"):
            self.assertIn('<meta property="article:modified_time" content="2026-11-04">', planned[f"site/{page}/index.html"])
            self.assertIn('"dateModified": "2026-11-04"', planned[f"site/{page}/index.html"])
        self.assertNotIn('content="2026-11-04"', planned["site/index.html"])
        # site.json keeps its layout: 1 line per page entry, only the dates changed.
        original = (self.root / "site-src/site.json").read_text(encoding="utf-8")
        self.assertEqual(len(planned["site-src/site.json"].splitlines()), len(original.splitlines()))

    def test_the_redirects_keep_every_fixed_path(self):
        redirects = self.plan()["site/_redirects"]
        for line in ("/privacy https://posluns.ca/privacy/ 301", "/privacy/ https://posluns.ca/privacy/ 301",
                     "/favicon.svg /assets/baseline/logos/cleanlanguage-favicon.svg 301",
                     "/apple-touch-icon.png /assets/baseline/logos/cleanlanguage-touch.png 301",
                     "/downloads/cleanlanguage-short.md /downloads/cleanlanguage-instructions-11k.md 301",
                     "/downloads/cleanlanguage.md /downloads/cleanlanguage-instructions.md 302",
                     "/downloads/cleanlanguage-29k.md /downloads/cleanlanguage-instructions-29k.md 302",
                     "/downloads/cleanlanguage-11k.md /downloads/cleanlanguage-instructions-11k.md 302",
                     "/downloads/cleanlanguage-8k.md /downloads/cleanlanguage-instructions-8k.md 302",
                     "/standard /details/ 301",
                     "/standard/ /details/ 301",
                     "/demo /use/ 301",
                     "/demo/ /use/ 301",
                     "/instructions /for-ai/ 301",
                     "/instructions/ /for-ai/ 301",
                     "/install/claude /install/ 301",
                     "/install/claude/ /install/ 301",
                     "/install/chatgpt /install/ 301",
                     "/install/chatgpt/ /install/ 301",
                     "/install/gemini /install/ 301",
                     "/install/gemini/ /install/ 301",
                     "/install/copilot /install/ 301",
                     "/install/copilot/ /install/ 301",
                     "/install/other-ai /install/ 301",
                     "/install/other-ai/ /install/ 301",
                     f"/download https://github.com/jposluns/cleanlanguage/releases/download/v{self.next}/cleanlanguage-{self.next}.zip 302"):
            self.assertIn(line + "\n", redirects)
        # The 30 fixed, moved-page and release lines, the 3 moved pages' and the 5 folded family pages' 301s among
        # them, each with and without its trailing slash, and 1 line for each of the 22 logo files the site no
        # longer serves.
        self.assertEqual(len(redirects.splitlines()), 30 + 22)

    def test_the_committed_redirects_match_the_writer(self):
        # The committed file is exactly what the writer writes for the current release and the plugin version the
        # committed SHA256SUMS names (none in the unhosted state), paired when the committed tree hosts the version's
        # skill zip beside the plugin zip, and with window while the committed release.json holds the zero
        # placeholder, so a release keeps it.
        release = json.loads((self.REPO / "site-src/release.json").read_text(encoding="utf-8"))
        url = f"https://github.com/jposluns/cleanlanguage/releases/download/{release['tag']}/cleanlanguage-{release['version']}.zip"
        hosted = committed_hosted_version(self.REPO)
        paired = hosted is not None and (self.REPO / f"site/downloads/cleanlanguage-{hosted}.zip").is_file()
        self.assertEqual((self.REPO / "site/_redirects").read_bytes().decode("utf-8"),
                         writer.redirects_body(url, url + ".sha256", hosted, paired, release["checksum"] == ZEROS))

    def test_a_release_that_changes_nothing_restamps_nothing(self):
        (self.root / "cleanlanguage/skills/cleanlanguage/SKILL.md").write_text(
            (self.REPO / "cleanlanguage/skills/cleanlanguage/SKILL.md").read_text(encoding="utf-8"), encoding="utf-8")
        release = json.loads((self.REPO / "site-src/release.json").read_text(encoding="utf-8"))
        # The install page states the size of the hosted skill zip, which unhost() took from the copy, so the copy
        # gets the committed zip back where the committed tree holds 1.
        hosted_zip = f"site/downloads/cleanlanguage-{release['version']}.zip"
        if (self.REPO / hosted_zip).is_file():
            shutil.copyfile(self.REPO / hosted_zip, self.root / hosted_zip)
        planned = writer.rewrite(release["version"], release["tag"], release["checksum"], "2026-11-04")
        self.assertNotIn(self.root / "site-src/site.json", planned)

    def host_zip(self, version: str, data: bytes = b"plugin zip bytes\n") -> str:
        """Put a plugin zip for ``version`` under site/downloads/ of the copy, returning its SHA-256."""
        path = self.root / f"site/downloads/cleanlanguage-plugin-{version}.zip"
        path.write_bytes(data)
        return hashlib.sha256(data).hexdigest()

    def host_skill(self, version: str, data: bytes = b"skill zip bytes\n") -> str:
        """Put a skill zip for ``version`` under site/downloads/ of the copy, returning its SHA-256: a published flip
        requires the published skill zip committed beside the plugin zip, hashing to --checksum."""
        path = self.root / f"site/downloads/cleanlanguage-{version}.zip"
        path.write_bytes(data)
        return hashlib.sha256(data).hexdigest()

    def apply_plugin(self, checksum: str, plugin_checksum: str | None) -> None:
        """Write what the writer writes for ``checksum`` and ``plugin_checksum`` into the copy: through its main with
        ``--plugin-checksum``, which must exit 0, or through rewrite without it."""
        if plugin_checksum is not None:
            code, err = self.write_plugin_links(checksum, plugin_checksum)
            self.assertEqual(code, 0, err)
            return
        for path, data in writer.rewrite(self.next, "v" + self.next, checksum, "2026-11-04").items():
            path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))

    def write_plugin_links(self, checksum: str, plugin_checksum: str) -> tuple[int, str]:
        """Run set-release-links.py's main on the copy for the next release with ``--plugin-checksum``, returning its
        exit code and stderr."""
        argv = ["set-release-links.py", "--version", self.next, "--checksum", checksum, "--date", "2026-11-04",
                "--plugin-checksum", plugin_checksum]
        err = io.StringIO()
        with unittest.mock.patch("sys.argv", argv), contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(err):
            try:
                code = writer.main()
            except SystemExit as stop:
                code = stop.code
        return code, err.getvalue()

    def hosted_statics(self) -> list[str]:
        statics = json.loads((self.root / "site-src/site.json").read_text(encoding="utf-8"))["static_files"]
        return [name for name in statics if name == "downloads/SHA256SUMS" or name.startswith("downloads/cleanlanguage-plugin")]

    def test_the_writer_writes_no_plugin_side_while_nothing_is_hosted(self):
        # The unhosted state: with no site/downloads/SHA256SUMS, the writer writes no plugin line, rule, entry or
        # SHA256SUMS.
        self.assertFalse((self.root / "site/downloads/SHA256SUMS").exists())
        planned = self.plan()
        self.assertNotIn("cleanlanguage-plugin", planned["site/_redirects"])
        self.assertNotIn("site/_headers", planned)
        self.assertNotIn("site/downloads/SHA256SUMS", planned)
        statics = json.loads(planned.get("site-src/site.json") or (self.root / "site-src/site.json").read_text(
            encoding="utf-8"))["static_files"]
        self.assertFalse([name for name in statics if "SHA256SUMS" in name or "cleanlanguage-plugin" in name])

    def test_the_plugin_checksum_flips_the_plugin_side(self):
        # The published state after the post-release flip, which hosts the complete pair: the hosted zips of this
        # release, both latest lines, the static_files entries of the pair, the owned _headers rules of the pair and
        # SHA256SUMS, the skill line first; the gate passes, and a second run without --plugin-checksum keeps every
        # byte.
        plugin = self.host_zip(self.next)
        skill = self.host_skill(self.next)
        self.apply_plugin(skill, plugin)
        name = f"cleanlanguage-plugin-{self.next}.zip"
        self.assertEqual((self.root / "site/downloads/SHA256SUMS").read_text(encoding="utf-8"),
                         f"{skill}  cleanlanguage-{self.next}.zip\n{plugin}  {name}\n")
        redirects = (self.root / "site/_redirects").read_text(encoding="utf-8")
        self.assertEqual([line for line in redirects.splitlines() if "cleanlanguage-plugin" in line],
                         [f"/downloads/cleanlanguage-plugin-latest.zip /downloads/{name} 302"])
        self.assertIn(f"/download /downloads/cleanlanguage-{self.next}.zip 302\n", redirects)
        self.assertEqual(self.hosted_statics(), [f"downloads/{name}", f"downloads/{name}.sha256",
                                                 "downloads/SHA256SUMS"])
        # hosted_statics lists the plugin entries and SHA256SUMS only, so the skill entries of the pair and the
        # skill latest line are held here.
        self.assertIn(f"/downloads/cleanlanguage-skill-latest.zip /downloads/cleanlanguage-{self.next}.zip 302\n",
                      redirects)
        statics = json.loads((self.root / "site-src/site.json").read_text(encoding="utf-8"))["static_files"]
        self.assertEqual([entry for entry in statics if writer.HOSTED_STATIC.fullmatch(entry)],
                         [f"downloads/{entry}" for entry in writer.pair_names(self.next)] + ["downloads/SHA256SUMS"])
        headers = (self.root / "site/_headers").read_text(encoding="utf-8")
        self.assertTrue(headers.endswith(
            "\n\n" + "\n\n".join(writer.owned_header_rules(self.next, [self.next])) + "\n"), headers)
        self.assertEqual(self.gate_code(), 0)
        before = {path: path.read_bytes() for path in (self.root / "site/_redirects", self.root / "site/_headers",
                                                        self.root / "site-src/site.json",
                                                        self.root / "site/downloads/SHA256SUMS")}
        planned = writer.rewrite(self.next, "v" + self.next, skill, "2026-11-04")
        self.assertNotIn(self.root / "site/downloads/SHA256SUMS", planned)
        for path, data in before.items():
            if path in planned:
                self.assertEqual(planned[path].encode("utf-8"), data, path)

    def test_the_pre_tag_window_keeps_the_hosted_version(self):
        # The pre-tag state: at a bump to the next version with the zero placeholder, the plugin side keeps the version
        # the committed SHA256SUMS names, SHA256SUMS is left as it is, and the gate passes with its previous-version
        # skill line.
        plugin = self.host_zip(self.current)
        sums = f"{'b' * 64}  cleanlanguage-{self.current}.zip\n{plugin}  cleanlanguage-plugin-{self.current}.zip\n"
        (self.root / "site/downloads/SHA256SUMS").write_text(sums, encoding="utf-8")
        self.apply_plugin(ZEROS, None)
        name = f"cleanlanguage-plugin-{self.current}.zip"
        self.assertEqual((self.root / "site/downloads/SHA256SUMS").read_text(encoding="utf-8"), sums)
        redirects = (self.root / "site/_redirects").read_text(encoding="utf-8")
        self.assertIn(f"/downloads/cleanlanguage-plugin-latest.zip /downloads/{name} 302\n", redirects)
        self.assertEqual(self.hosted_statics(), [f"downloads/{name}", "downloads/SHA256SUMS"])
        self.assertIn(f"\n/downloads/{name}\n", (self.root / "site/_headers").read_text(encoding="utf-8"))
        self.assertEqual(self.gate_code(), 0)

    def plugin_checksum_refusals(self) -> tuple:
        """The rows of test_the_plugin_checksum_refusals: label, setup, --checksum, --plugin-checksum and reason."""
        plugin = hashlib.sha256(b"plugin zip bytes\n").hexdigest()
        name = f"site/downloads/cleanlanguage-plugin-{self.next}.zip"
        return (
                ("missing zip", lambda: None, "a" * 64, plugin,
                 f"{name} does not exist; commit the published plugin zip before passing --plugin-checksum, and pass "
                 "the published release checksum (--checksum) and --plugin-checksum, with the published skill and "
                 "plugin zips of the release committed under site/downloads/, and --flat-checksum (the SHA-256 of "
                 "the published flat zip) "
                 "with that zip committed beside them only for a version that is not below FIRST_FLAT_VERSION of "
                 "tools/set-release-links.py, for none while that is empty, every "
                 "file of an incomplete hosted "
                 "pair removed, and every file of the oldest version removed when more than 5 versions would stay, "
                 "in 1 pass\n"),
                ("other bytes", lambda: self.host_zip(self.next, b"other bytes\n"), "a" * 64, plugin,
                 f"{name} hashes to {hashlib.sha256(b'other bytes' + bytes([10])).hexdigest()}, not to the "
                 f"--plugin-checksum {plugin}"),
                ("missing skill zip", lambda: self.host_zip(self.next), "a" * 64, plugin,
                 f"site/downloads/cleanlanguage-{self.next}.zip does not exist; commit the published skill zip "
                 "beside the plugin zip to host the pair, and pass the published release checksum (--checksum) and "
                 "--plugin-checksum, with the published skill and plugin zips of the release committed under "
                 "site/downloads/, and --flat-checksum (the SHA-256 of the published flat zip) "
                 "with that zip committed beside them only for a version that is not below FIRST_FLAT_VERSION of "
                 "tools/set-release-links.py, for none while that is empty, every file of an incomplete hosted pair "
                 "removed, "
                 "and every file of the oldest version removed when more than 5 versions would stay, in 1 pass\n"),
                ("placeholder", lambda: self.host_zip(self.next), ZEROS, plugin,
                 "--plugin-checksum is refused while --checksum is the zero placeholder"),
                ("malformed", lambda: self.host_zip(self.next), "a" * 64, "XYZ",
                 "--plugin-checksum 'XYZ' is not a 64 character lower-case SHA-256"))

    def test_the_plugin_checksum_refusals(self):
        # Each subtest runs on a fresh copy, made as setUp makes it, so none depends on what another left behind.
        for label, setup, checksum, given, reason in self.plugin_checksum_refusals():
            with self.subTest(label):
                self.tearDown()
                self.setUp()
                setup()
                before = (self.root / "site/_redirects").read_bytes()
                code, err = self.write_plugin_links(checksum, given)
                self.assertEqual(code, 2, err)
                self.assertIn(f"set-release-links: {reason}", err)
                self.assertEqual((self.root / "site/_redirects").read_bytes(), before)
                self.assertFalse((self.root / "site/downloads/SHA256SUMS").exists())

    def malformed_sums(self) -> tuple:
        """The rows of test_a_malformed_sums_is_refused: the committed SHA256SUMS texts that are refused."""
        return ("garbage\n", f"{'a' * 64}  cleanlanguage-1.0.1.zip\n{'b' * 64}  cleanlanguage-plugin-1.0.2.zip\n")

    def test_a_malformed_sums_is_refused(self):
        # A committed SHA256SUMS that is not 2 well-formed lines naming 1 version is refused, never read as the
        # unhosted state.
        # Each subtest runs on a fresh copy, made as setUp makes it, so none depends on what another left behind.
        for text in self.malformed_sums():
            with self.subTest(text):
                self.tearDown()
                self.setUp()
                (self.root / "site/downloads/SHA256SUMS").write_text(text, encoding="utf-8")
                with self.assertRaises(SystemExit) as stop, contextlib.redirect_stderr(io.StringIO()) as err:
                    self.plan()
                self.assertEqual(stop.exception.code, 2)
                self.assertIn("set-release-links: site/downloads/SHA256SUMS is not 2 lines in sha256sum form",
                              err.getvalue())

    def run_writer(self, flag: bool, check: bool) -> tuple[int, str]:
        """Run set-release-links.py's main on the copy for the next release with a published --checksum (the digest of
        the hosted skill zip of host_skill when flag is set, since a flip holds that zip to --checksum), with
        --plugin-checksum for the hosted zip of host_zip when flag is set, and --check when check is set, returning its
        exit code and stderr."""
        checksum = hashlib.sha256(b"skill zip bytes\n").hexdigest() if flag else "a" * 64
        argv = ["set-release-links.py", "--version", self.next, "--checksum", checksum, "--date", "2026-11-04"]
        if flag:
            argv += ["--plugin-checksum", hashlib.sha256(b"plugin zip bytes\n").hexdigest()]
        if check:
            argv.append("--check")
        err = io.StringIO()
        with unittest.mock.patch("sys.argv", argv), contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(err):
            try:
                code = writer.main()
            except SystemExit as stop:
                code = stop.code
        return code, err.getvalue()

    def tree_bytes(self) -> dict[str, bytes | str]:
        """Every entry under the copy, by relative path: the bytes of a regular file, or its kind otherwise."""
        found: dict[str, bytes | str] = {}
        for folder, names, files in os.walk(self.root):
            for name in names + files:
                path = Path(folder) / name
                relative = path.relative_to(self.root).as_posix()
                if path.is_symlink():
                    found[relative] = "link to " + os.readlink(path)
                elif path.is_file():
                    found[relative] = path.read_bytes()
                elif path.is_dir():
                    found[relative] = "folder"
        return found

    @staticmethod
    def planned_bytes(paths: list[Path]) -> list[bytes | str]:
        """The bytes of each regular file of paths, or its kind otherwise."""
        return [path.read_bytes() if path.is_file() and not path.is_symlink() else
                ("link" if path.is_symlink() else "folder" if path.is_dir() else "absent") for path in paths]

    def test_every_planned_path_that_is_a_link_or_a_folder_is_refused(self):
        # Each path the writer plans (rewrite with --plugin-checksum plans every one of them, the hosted side
        # included), made in turn a link to a file outside the tree and a folder: each run exits 2, names the path,
        # writes nothing and leaves the outside file as it was. The named paths below run with and without
        # --plugin-checksum and --check; every other generated page, read and written by the same code, runs once
        # each way with --plugin-checksum and without --check, which keeps the case to about a minute.
        self.host_zip(self.next)
        skill = self.host_skill(self.next)
        plugin = hashlib.sha256(b"plugin zip bytes\n").hexdigest()
        names = sorted(path.relative_to(self.root).as_posix()
                       for path in writer.rewrite(self.next, "v" + self.next, skill, "2026-11-04", plugin))
        named = ("site/_redirects", "site-src/release.json", "site/_headers", "site/downloads/SHA256SUMS",
                 "site-src/site.json", "site/install/index.html", "site/verify/index.html")
        for name in named:
            self.assertIn(name, names)
        planned = [self.root / name for name in names]
        outside_dir = tempfile.TemporaryDirectory()
        self.addCleanup(outside_dir.cleanup)
        outside = Path(outside_dir.name) / "outside.txt"
        outside.write_bytes(b"outside the tree\n")
        for name in names:
            path = self.root / name
            saved = path.read_bytes() if path.is_file() else None
            for kind in ("link", "folder"):
                if path.is_file():
                    path.unlink()
                path.symlink_to(outside) if kind == "link" else path.mkdir()
                before = self.planned_bytes(planned)
                modes = ((False, False), (False, True), (True, False), (True, True)) if name in named else ((True, False),)
                for flag, check in modes:
                    with self.subTest(name=name, kind=kind, flag=flag, check=check):
                        code, err = self.run_writer(flag, check)
                        self.assertEqual(code, 2, err)
                        self.assertIn(f"set-release-links: {name} is not a regular file", err)
                        self.assertEqual(outside.read_bytes(), b"outside the tree\n")
                        self.assertEqual(self.planned_bytes(planned), before)
                path.unlink() if kind == "link" else path.rmdir()
            if saved is not None:
                path.write_bytes(saved)

    def test_a_downloads_folder_that_is_a_link_is_refused(self):
        # site/downloads made a link to a folder outside the tree: each run exits 2, names it and writes nothing.
        outside_dir = tempfile.TemporaryDirectory()
        self.addCleanup(outside_dir.cleanup)
        outside = Path(outside_dir.name)
        downloads = self.root / "site/downloads"
        if downloads.exists():
            shutil.copytree(downloads, outside, dirs_exist_ok=True)
            shutil.rmtree(downloads)
        (outside / f"cleanlanguage-plugin-{self.next}.zip").write_bytes(b"plugin zip bytes\n")
        downloads.symlink_to(outside, target_is_directory=True)
        before, outside_before = self.tree_bytes(), sorted(os.listdir(outside))
        for flag in (False, True):
            for check in (False, True):
                with self.subTest(flag=flag, check=check):
                    code, err = self.run_writer(flag, check)
                    self.assertEqual(code, 2, err)
                    self.assertIn("set-release-links: site/downloads is not a folder", err)
                    self.assertEqual(self.tree_bytes(), before)
                    self.assertEqual(sorted(os.listdir(outside)), outside_before)

    def test_the_write_never_follows_a_link(self):
        # The write itself, apart from the read before it: a link at the path, or at a folder of it, is refused (exit
        # 2) and the file outside the tree it points at is left as it was.
        outside_dir = tempfile.TemporaryDirectory()
        self.addCleanup(outside_dir.cleanup)
        outside = Path(outside_dir.name) / "outside.txt"
        outside.write_bytes(b"outside the tree\n")
        (self.root / "site/linked").symlink_to(outside_dir.name, target_is_directory=True)
        (self.root / "site/_redirects").unlink()
        (self.root / "site/_redirects").symlink_to(outside)
        for name in ("site/_redirects", "site/linked/outside.txt"):
            with self.subTest(name):
                with self.assertRaises(SystemExit) as stop, contextlib.redirect_stderr(io.StringIO()):
                    writer.write_regular(self.root / name, b"written\n")
                self.assertEqual(stop.exception.code, 2)
                self.assertEqual(outside.read_bytes(), b"outside the tree\n")

    def test_a_committed_sums_refused_without_the_flag_is_refused_with_it(self):
        # With --plugin-checksum the committed SHA256SUMS is read and validated as without it: a CR LF file, a file
        # whose skill line names another version, a link to a file outside the tree and a folder each exit 2 and are
        # left as they were, the outside file included.
        outside_dir = tempfile.TemporaryDirectory()
        self.addCleanup(outside_dir.cleanup)
        outside = Path(outside_dir.name) / "SHA256SUMS"
        plugin = hashlib.sha256(b"plugin zip bytes\n").hexdigest()
        good = f"{'b' * 64}  cleanlanguage-{self.current}.zip\n{plugin}  cleanlanguage-plugin-{self.current}.zip\n"
        rows = (
            ("CR LF", good.replace("\n", "\r\n"), "site/downloads/SHA256SUMS is not 2 lines in sha256sum form"),
            ("skill line of another version",
             f"{'b' * 64}  cleanlanguage-{self.current}.zip\n{plugin}  cleanlanguage-plugin-{self.next}.zip\n",
             "site/downloads/SHA256SUMS is not 2 lines in sha256sum form"),
            ("link", None, "site/downloads/SHA256SUMS is not a regular file"),
            ("folder", None, "site/downloads/SHA256SUMS is not a regular file"),
        )
        for label, text, reason in rows:
            with self.subTest(label):
                self.tearDown()
                self.setUp()
                self.host_zip(self.next)
                sums = self.root / "site/downloads/SHA256SUMS"
                outside.write_text(good, encoding="utf-8")
                if label == "link":
                    sums.symlink_to(outside)
                elif label == "folder":
                    sums.mkdir()
                else:
                    sums.write_bytes(text.encode("utf-8"))
                before = self.tree_bytes()
                code, err = self.write_plugin_links("a" * 64, plugin)
                self.assertEqual(code, 2, err)
                self.assertIn(f"set-release-links: {reason}", err)
                self.assertEqual(self.tree_bytes(), before)
                self.assertEqual(outside.read_text(encoding="utf-8"), good)

    def test_an_omitted_plugin_checksum_once_published_is_refused_while_the_sums_names_an_older_release(self):
        # At the next version with a published --checksum and no --plugin-checksum, while the committed SHA256SUMS
        # names the current version, the run would leave a skill line that the release-link gate fails in the
        # published state, so it is refused (exit 2), naming --plugin-checksum, and writes nothing.
        plugin = self.host_zip(self.current)
        name = f"cleanlanguage-plugin-{self.current}.zip"
        sums = f"{'b' * 64}  cleanlanguage-{self.current}.zip\n{plugin}  {name}\n"
        (self.root / "site/downloads/SHA256SUMS").write_text(sums, encoding="utf-8")
        before = self.tree_bytes()
        code, err = self.write_links("a" * 64)
        self.assertEqual(code, 2, err)
        self.assertIn("set-release-links: site/downloads/SHA256SUMS names the skill zip of version "
                      f"{self.current}", err)
        # The whole message, the steps of the flip included, as a user sees it.
        self.assertIn(f"set-release-links: site/downloads/SHA256SUMS names the skill zip of version {self.current} "
                      f"with the digest {'b' * 64}, but this run publishes version {self.next} with the checksum "
                      f"{'a' * 64}; pass the published release checksum (--checksum) and --plugin-checksum, with the "
                      f"published skill and plugin zips of the release committed under site/downloads/, and "
                      f"--flat-checksum (the SHA-256 of the published flat zip) "
                      f"with that zip committed beside them only for a version that is not below FIRST_FLAT_VERSION "
                      f"of tools/set-release-links.py, for none while that is empty, every file "
                      f"of an incomplete hosted pair removed, and every file of the oldest version removed when more "
                      f"than 5 versions would stay, in 1 pass, with the zips of v{self.next} under site/downloads/ as "
                      f"the published ones, so SHA256SUMS names this release\n", err)
        self.assertEqual(self.tree_bytes(), before)

    def test_an_omitted_plugin_checksum_once_published_is_refused_while_the_sums_gives_another_skill_digest(self):
        # The committed SHA256SUMS names this run's version, but its skill line gives a digest other than the run's
        # published --checksum: with no --plugin-checksum the kept skill line would still fail the release-link gate,
        # so the run is refused (exit 2) on the digest alone, naming --plugin-checksum, and writes nothing.
        plugin = self.host_zip(self.next)
        name = f"cleanlanguage-plugin-{self.next}.zip"
        sums = f"{'b' * 64}  cleanlanguage-{self.next}.zip\n{plugin}  {name}\n"
        (self.root / "site/downloads/SHA256SUMS").write_text(sums, encoding="utf-8")
        before = self.tree_bytes()
        code, err = self.write_links("a" * 64)
        self.assertEqual(code, 2, err)
        self.assertEqual(err,
                         f"set-release-links: site/downloads/SHA256SUMS names the skill zip of version {self.next} "
                         f"with the digest {'b' * 64}, but this run publishes version {self.next} with the checksum "
                         f"{'a' * 64}; pass the published release checksum (--checksum) and --plugin-checksum, with "
                         f"the published skill and plugin zips of the release committed under site/downloads/, and "
                         f"--flat-checksum (the SHA-256 of the published flat zip) "
                         f"with that zip committed beside them only for a version that is not below "
                         f"FIRST_FLAT_VERSION of tools/set-release-links.py, for none while that is empty, every "
                         f"file of an incomplete hosted pair removed, and every file of the oldest version removed "
                         f"when more than 5 versions would stay, in 1 pass, with the zips of v{self.next} under "
                         f"site/downloads/ as the published ones, so SHA256SUMS names this release\n")
        self.assertEqual(self.tree_bytes(), before)

    def test_an_omitted_plugin_checksum_once_published_is_refused_while_the_sums_names_an_older_version_only(self):
        # The skill line of the committed SHA256SUMS gives the run's published --checksum but names the older
        # version: with no --plugin-checksum the run is refused (exit 2) on the version alone, and writes nothing.
        plugin = self.host_zip(self.current)
        name = f"cleanlanguage-plugin-{self.current}.zip"
        sums = f"{'a' * 64}  cleanlanguage-{self.current}.zip\n{plugin}  {name}\n"
        (self.root / "site/downloads/SHA256SUMS").write_text(sums, encoding="utf-8")
        before = self.tree_bytes()
        code, err = self.write_links("a" * 64)
        self.assertEqual(code, 2, err)
        self.assertEqual(err,
                         f"set-release-links: site/downloads/SHA256SUMS names the skill zip of version {self.current} "
                         f"with the digest {'a' * 64}, but this run publishes version {self.next} with the checksum "
                         f"{'a' * 64}; pass the published release checksum (--checksum) and --plugin-checksum, with "
                         f"the published skill and plugin zips of the release committed under site/downloads/, and "
                         f"--flat-checksum (the SHA-256 of the published flat zip) "
                         f"with that zip committed beside them only for a version that is not below "
                         f"FIRST_FLAT_VERSION of tools/set-release-links.py, for none while that is empty, every "
                         f"file of an incomplete hosted pair removed, and every file of the oldest version removed "
                         f"when more than 5 versions would stay, in 1 pass, with the zips of v{self.next} under "
                         f"site/downloads/ as the published ones, so SHA256SUMS names this release\n")
        self.assertEqual(self.tree_bytes(), before)

    def gate_exit(self) -> int:
        """Run check-release-links.py against the copy, returning its exit code, a refusal (exit 3) included."""
        try:
            return self.gate_code()
        except SystemExit as stop:
            return stop.code

    def test_each_writer_run_in_each_hosted_state_passes_both_gates_or_is_refused(self):
        # In the pre-tag and published states, with and without --plugin-checksum, a writer run either exits 0 and
        # leaves a tree that the release-link gate and the header gate both pass, or is refused (exit 2) and writes
        # nothing.
        for state, checksum in (("pre-tag", ZEROS), ("published", "a" * 64)):
            for flag in (False, True):
                with self.subTest(state=state, flag=flag):
                    self.tearDown()
                    self.setUp()
                    plugin = self.host_zip(self.current)
                    sums = (f"{'b' * 64}  cleanlanguage-{self.current}.zip\n"
                            f"{plugin}  cleanlanguage-plugin-{self.current}.zip\n")
                    (self.root / "site/downloads/SHA256SUMS").write_text(sums, encoding="utf-8")
                    self.apply_plugin(ZEROS, None)
                    self.assertEqual((self.gate_exit(), self.headers_gate_run()[0]), (0, 0))
                    if flag:
                        # The post-release pass commits the published pair and removes the previous zip; in the
                        # published state its --checksum is the committed skill zip's digest, as a real flip's is.
                        given = self.host_zip(self.next)
                        skill = self.host_skill(self.next)
                        (self.root / f"site/downloads/cleanlanguage-plugin-{self.current}.zip").unlink()
                        if checksum != ZEROS:
                            checksum = skill
                    before = self.tree_bytes()
                    code, err = (self.write_plugin_links(checksum, given) if flag else
                                 self.write_links(checksum))
                    if code == 0:
                        self.assertEqual((self.gate_exit(), self.headers_gate_run()[0]), (0, 0), err)
                    else:
                        self.assertEqual(code, 2, err)
                        self.assertEqual(self.tree_bytes(), before)

    def other_plugin_zip_rows(self) -> tuple:
        """The rows of test_a_plugin_zip_other_than_the_hosted_one_refuses_the_run: label, whether the current plugin
        zip is hosted with its SHA256SUMS, the other plugin zip left under site/downloads/, --checksum, whether
        --plugin-checksum is passed for the zip of the next release (a flip, whose --checksum is then the committed
        skill zip's digest), and the start of the refusal each run must give. On a flip the other zip is read as an
        incomplete hosted pair (validate_pairs); on a keeping run it is a plugin entry check 9 fails."""
        kept = ("set-release-links: site/downloads/{other} is hosted, but this run leaves ",
                "would fail; remove it in the same pull request")
        incomplete = (f"set-release-links: the hosted pair of version {self.current} is incomplete: "
                      f"site/downloads/cleanlanguage-{self.current}.zip, "
                      f"site/downloads/cleanlanguage-{self.current}.zip.sha256, "
                      f"site/downloads/cleanlanguage-plugin-{self.current}.zip.sha256 missing",
                      "remove the version's files in the same pull request")
        return (
            ("pre-tag, an older zip kept", True, "cleanlanguage-plugin-0.0.1.zip", ZEROS, False, kept),
            ("published, the previous zip kept", True, f"cleanlanguage-plugin-{self.current}.zip", "a" * 64, True,
             incomplete),
            ("unhosted, a zip without SHA256SUMS", False, f"cleanlanguage-plugin-{self.current}.zip", ZEROS, False,
             kept),
        )

    def test_a_plugin_zip_other_than_the_hosted_one_refuses_the_run(self):
        # A plugin zip under site/downloads/ other than the one the run leaves hosted fails check 9 of the release-link
        # gate, so the writer refuses the run (exit 2), writes nothing and names what to remove; once it is removed,
        # the same run exits 0 and both the release-link gate and the header gate pass on its result.
        for label, hosted, other, checksum, flag, reasons in self.other_plugin_zip_rows():
            with self.subTest(label):
                self.tearDown()
                self.setUp()
                if hosted:
                    plugin = self.host_zip(self.current)
                    sums = (f"{'b' * 64}  cleanlanguage-{self.current}.zip\n"
                            f"{plugin}  cleanlanguage-plugin-{self.current}.zip\n")
                    (self.root / "site/downloads/SHA256SUMS").write_text(sums, encoding="utf-8")
                    self.apply_plugin(ZEROS, None)
                given = self.host_zip(self.next) if flag else None
                if flag:
                    checksum = self.host_skill(self.next)
                (self.root / "site/downloads" / other).write_bytes(b"plugin zip bytes\n")
                before = self.tree_bytes()
                code, err = self.write_plugin_links(checksum, given) if flag else self.write_links(checksum)
                self.assertEqual(code, 2, err)
                for reason in reasons:
                    self.assertIn(reason.format(other=other), err)
                self.assertEqual(self.tree_bytes(), before)
                (self.root / "site/downloads" / other).unlink()
                code, err = self.write_plugin_links(checksum, given) if flag else self.write_links(checksum)
                self.assertEqual(code, 0, err)
                self.assertEqual((self.gate_exit(), self.headers_gate_run()[0]), (0, 0))

    def test_a_read_only_output_refuses_the_run_before_any_write(self):
        # site-src/release.json readable but not writable: the run is refused (exit 2), naming it, and no output
        # changes, site/_redirects included.
        if os.geteuid() == 0:
            self.skipTest("a read-only file does not stop a write by root")
        release = self.root / "site-src/release.json"
        release.chmod(0o444)
        try:
            before = self.tree_bytes()
            code, err = self.write_links("a" * 64)
        finally:
            release.chmod(0o644)
        self.assertEqual(code, 2, err)
        self.assertIn("set-release-links: site-src/release.json could not be written: [Errno 13] Permission denied",
                      err)
        self.assertEqual(self.tree_bytes(), before)

    def test_a_new_output_in_a_read_only_folder_refuses_the_run_before_any_write(self):
        # With --plugin-checksum and nothing hosted yet, site/downloads/SHA256SUMS is a new file; while site/downloads
        # can be read but cannot take a new entry, the run is refused (exit 2), naming the file and its folder, and no
        # output changes, site/_redirects and site-src/release.json included.
        if os.geteuid() == 0:
            self.skipTest("a read-only folder does not stop a write by root")
        plugin = self.host_zip(self.next)
        skill = self.host_skill(self.next)
        self.assertFalse((self.root / "site/downloads/SHA256SUMS").exists())
        downloads = self.root / "site/downloads"
        downloads.chmod(0o555)
        try:
            before = self.tree_bytes()
            code, err = self.write_plugin_links(skill, plugin)
            after = self.tree_bytes()
        finally:
            downloads.chmod(0o755)
        self.assertEqual(code, 2, err)
        self.assertIn("set-release-links: site/downloads/SHA256SUMS could not be written: its folder site/downloads "
                      "cannot take a new file", err)
        self.assertEqual(after, before)

    def test_an_existing_output_in_a_folder_that_cannot_take_a_new_entry_is_written(self):
        # site-src cannot take a new entry, but its outputs already exist and can be written: the check before any
        # write passes them, so the run exits 0 and writes every planned output, site-src/release.json included.
        if os.geteuid() == 0:
            self.skipTest("a read-only folder does not stop a write by root")
        planned = writer.rewrite(self.next, "v" + self.next, "a" * 64, "2026-11-04")
        folder = self.root / "site-src"
        folder.chmod(0o555)
        try:
            code, err = self.write_links("a" * 64)
        finally:
            folder.chmod(0o755)
        self.assertEqual((code, err), (0, ""))
        for path, data in planned.items():
            self.assertEqual(path.read_bytes(), data if isinstance(data, bytes) else data.encode("utf-8"), path)
        self.assertEqual(json.loads((self.root / "site-src/release.json").read_text(encoding="utf-8")),
                         {"version": self.next, "tag": "v" + self.next, "checksum": "a" * 64})

    def test_a_downloads_folder_whose_listing_fails_refuses_the_run(self):
        # site/downloads can be searched but not listed: the run is refused (exit 2) where it lists the plugin
        # entries, naming site/downloads and the error, and no file of the tree changes.
        if os.geteuid() == 0:
            self.skipTest("a folder without read permission can still be listed by root")
        downloads = self.root / "site/downloads"
        before = self.tree_bytes()
        downloads.chmod(0o311)
        try:
            code, err = self.write_links("a" * 64)
        finally:
            downloads.chmod(0o755)
        self.assertEqual(code, 2, err)
        self.assertEqual(err, f"set-release-links: site/downloads could not be read: [Errno 13] Permission denied: "
                              f"'{downloads}'\n")
        self.assertEqual(self.tree_bytes(), before)

    def test_a_plugin_zip_other_than_the_hosted_one_refuses_a_check_mode_run(self):
        # In --check mode as in a write, a plugin zip under site/downloads/ other than the one the run leaves hosted
        # refuses the run (exit 2), naming what to remove, and nothing is written.
        for label, hosted, other, checksum, flag, reasons in self.other_plugin_zip_rows():
            with self.subTest(label):
                self.tearDown()
                self.setUp()
                if hosted:
                    plugin = self.host_zip(self.current)
                    sums = (f"{'b' * 64}  cleanlanguage-{self.current}.zip\n"
                            f"{plugin}  cleanlanguage-plugin-{self.current}.zip\n")
                    (self.root / "site/downloads/SHA256SUMS").write_text(sums, encoding="utf-8")
                    self.apply_plugin(ZEROS, None)
                if flag:
                    checksum = self.host_skill(self.next)
                argv = ["set-release-links.py", "--version", self.next, "--checksum", checksum, "--date",
                        "2026-11-04", "--check"]
                if flag:
                    argv += ["--plugin-checksum", self.host_zip(self.next)]
                (self.root / "site/downloads" / other).write_bytes(b"plugin zip bytes\n")
                before = self.tree_bytes()
                err = io.StringIO()
                with unittest.mock.patch("sys.argv", argv), contextlib.redirect_stdout(io.StringIO()), \
                        contextlib.redirect_stderr(err):
                    try:
                        code = writer.main()
                    except SystemExit as stop:
                        code = stop.code
                self.assertEqual(code, 2, err.getvalue())
                self.assertIn(reasons[0].format(other=other), err.getvalue())
                self.assertEqual(self.tree_bytes(), before)

    def test_a_plugin_zip_other_than_the_hosted_one_for_the_run_version_names_the_published_flip(self):
        # In the pre-tag window, with the current plugin zip hosted, a committed zip of the run's own version is not
        # the one the run leaves hosted: the run is refused (exit 2) with nothing written, and the message also says
        # how to host that zip once its release is published, every step of the flip named.
        plugin = self.host_zip(self.current)
        sums = f"{'b' * 64}  cleanlanguage-{self.current}.zip\n{plugin}  cleanlanguage-plugin-{self.current}.zip\n"
        (self.root / "site/downloads/SHA256SUMS").write_text(sums, encoding="utf-8")
        self.apply_plugin(ZEROS, None)
        self.host_zip(self.next)
        before = self.tree_bytes()
        code, err = self.write_links(ZEROS)
        self.assertEqual(code, 2, err)
        self.assertIn(f"set-release-links: site/downloads/cleanlanguage-plugin-{self.next}.zip is hosted, but this run "
                      f"leaves site/downloads/SHA256SUMS naming cleanlanguage-plugin-{self.current}.zip", err)
        self.assertIn(f", or, once v{self.next} is published, pass the published release checksum (--checksum) and "
                      f"--plugin-checksum, with the published skill and plugin zips of the release committed under "
                      f"site/downloads/, and --flat-checksum (the SHA-256 of the published flat zip) "
                      f"with that zip committed beside them only for a version that is not below FIRST_FLAT_VERSION "
                      f"of tools/set-release-links.py, for none while that is empty, every file of an incomplete "
                      f"hosted pair "
                      f"removed, and every file of the oldest version removed when more than 5 versions would stay, "
                      f"in 1 pass, with the zips of "
                      f"v{self.next} as the published ones\n", err)
        self.assertEqual(self.tree_bytes(), before)

    def test_an_owned_rule_after_a_comment_line_is_replaced_once(self):
        # In the published state, a comment line put before the /downloads/SHA256SUMS rule leaves the header gate
        # passing; a writer rerun removes that rule with its comment and writes it once, so each owned rule has 1
        # path line and the header gate still passes.
        plugin = self.host_zip(self.next)
        skill = self.host_skill(self.next)
        self.apply_plugin(skill, plugin)
        headers = self.root / "site/_headers"
        text = headers.read_text(encoding="utf-8")
        self.assertEqual(text.count("\n/downloads/SHA256SUMS\n"), 1)
        headers.write_text(text.replace("\n/downloads/SHA256SUMS\n", "\n# the record of the hosted zips\n"
                                        "/downloads/SHA256SUMS\n"), encoding="utf-8")
        self.assertEqual(self.headers_gate_run()[0], 0)
        self.assertEqual(self.write_plugin_links(skill, plugin)[0], 0)
        lines = headers.read_text(encoding="utf-8").split("\n")
        self.assertEqual(lines.count("/downloads/SHA256SUMS"), 1)
        self.assertEqual(lines.count(f"/downloads/cleanlanguage-plugin-{self.next}.zip"), 1)
        self.assertEqual(self.headers_gate_run()[0], 0)

    def downloads_link_rows(self) -> tuple:
        """The 2 links put at site/downloads: a broken one, and one to a consistent folder outside the tree."""
        return ("broken", "outside")

    def link_downloads(self, kind: str) -> None:
        """Make site/downloads of the copy, in the pre-tag state with the current plugin zip hosted, a broken link or a
        link to a consistent folder outside the tree holding the same files."""
        plugin = self.host_zip(self.current)
        sums = f"{'b' * 64}  cleanlanguage-{self.current}.zip\n{plugin}  cleanlanguage-plugin-{self.current}.zip\n"
        (self.root / "site/downloads/SHA256SUMS").write_text(sums, encoding="utf-8")
        self.apply_plugin(ZEROS, None)
        downloads = self.root / "site/downloads"
        outside_dir = tempfile.TemporaryDirectory()
        self.addCleanup(outside_dir.cleanup)
        shutil.copytree(downloads, Path(outside_dir.name) / "downloads")
        shutil.rmtree(downloads)
        downloads.symlink_to(Path(outside_dir.name) / ("downloads" if kind == "outside" else "missing"))

    def test_a_link_at_site_downloads_is_refused_by_the_writer(self):
        for kind in self.downloads_link_rows():
            with self.subTest(kind):
                self.tearDown()
                self.setUp()
                self.link_downloads(kind)
                before = self.tree_bytes()
                code, err = self.write_links(ZEROS)
                self.assertEqual(code, 2, err)
                self.assertIn("set-release-links: site/downloads is not a folder", err)
                self.assertEqual(self.tree_bytes(), before)

    def test_a_link_at_site_downloads_is_refused_by_the_release_link_gate(self):
        for kind in self.downloads_link_rows():
            with self.subTest(kind):
                self.tearDown()
                self.setUp()
                self.link_downloads(kind)
                err = io.StringIO()
                with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as stop:
                    saved = {name: getattr(gate, name) for name in ReleaseSourceTest.NAMES}
                    gate.REPO_ROOT, gate.SITE_ROOT = self.root, self.root / "site"
                    gate.SKILL = self.root / "cleanlanguage/skills/cleanlanguage/SKILL.md"
                    gate.REDIRECTS = self.root / "site/_redirects"
                    gate.INSTALL_PAGE = self.root / "site/install/index.html"
                    gate.VERIFY_PAGE = self.root / "site/verify/index.html"
                    gate.RELEASE_JSON = self.root / "site-src/release.json"
                    try:
                        with contextlib.redirect_stdout(io.StringIO()):
                            gate.main()
                    finally:
                        for name, value in saved.items():
                            setattr(gate, name, value)
                self.assertEqual(stop.exception.code, 3)
                self.assertIn("check-release-links: site/downloads is a symbolic link; no entry under site/ may be one",
                              err.getvalue())

    def headers_gate_run(self) -> tuple[int, str]:
        """Run check-headers.py's main against site/_headers and site/downloads/ of the copy, returning its exit code
        and stdout."""
        saved = headers_gate.HEADERS
        headers_gate.HEADERS = self.root / "site/_headers"
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                try:
                    code = headers_gate.main()
                except SystemExit as stop:
                    code = stop.code
        finally:
            headers_gate.HEADERS = saved
        return code, out.getvalue()

    def test_an_unversioned_plugin_rule_and_entry_are_removed(self):
        # A committed /downloads/cleanlanguage-plugin.zip rule, which the header gate refuses, and a static_files entry
        # downloads/cleanlanguage-plugin.zip are both removed by a writer run, so no unversioned plugin name survives.
        headers = self.root / "site/_headers"
        headers.write_text(headers.read_text(encoding="utf-8")
                           + "\n/downloads/cleanlanguage-plugin.zip\n  Content-Type: application/zip\n", encoding="utf-8")
        site_json = self.root / "site-src/site.json"
        text = site_json.read_text(encoding="utf-8")
        self.assertEqual(text.count('"static_files": [\n'), 1)
        site_json.write_text(text.replace('"static_files": [\n',
                                          '"static_files": [\n    "downloads/cleanlanguage-plugin.zip",\n'),
                             encoding="utf-8")
        code, out = self.headers_gate_run()
        self.assertEqual(code, 1, out)
        self.assertIn("  - site/_headers has a /downloads/cleanlanguage-plugin.zip rule, but no such file is hosted "
                      "under site/downloads/.\n", out)
        self.assertEqual(self.write_links("a" * 64), (0, ""))
        self.assertNotIn("/downloads/cleanlanguage-plugin.zip\n", headers.read_text(encoding="utf-8"))
        statics = json.loads(site_json.read_text(encoding="utf-8"))["static_files"]
        self.assertNotIn("downloads/cleanlanguage-plugin.zip", statics)
        self.assertEqual(self.headers_gate_run()[0], 0)


# Names the writer's 2 owned-path patterns and the header gate's OWNED_PATTERN are held equal over, each with and
# without its leading /: the 2 hosted names, other plugin names (the unversioned one and the latest link's), and names
# none of them owns.
OWNED_PATH_NAMES = (
    "SHA256SUMS",
    "cleanlanguage-plugin-9.9.9.zip",
    "cleanlanguage-plugin.zip",
    "cleanlanguage-plugin-latest.zip",
    "cleanlanguage-plugin",
    "cleanlanguage-plugins.zip",
    "cleanlanguage-plugin-9.9.9.zip.sha256",
    "cleanlanguage-plugin/x",
    "cleanlanguage-9.9.9.zip",
    "cleanlanguage.zip",
    "cleanlanguage-instructions.md",
    "cleanlanguage-instructions-11k.md",
    "cleanlanguage-instructions",
    "cleanlanguage-instructions.zip",
    "cleanlanguage-instructions.md.bak",
    "cleanlanguage-instructions.txt",
    "SHA256SUMS.txt",
    "sha256sums",
    "Cleanlanguage-plugin.zip",
    "x/cleanlanguage-plugin.zip",
    "",
)


class OwnedPathPatternTest(unittest.TestCase):
    """The writer's OWNED_RULE_PATH and HOSTED_STATIC match the names the header gate's OWNED_PATTERN does; the files
    keep 1 copy each, since a shared pattern needs an import between the writer and the gate."""

    def test_the_writer_and_the_gate_own_the_same_names(self):
        for name in OWNED_PATH_NAMES:
            with self.subTest(name):
                owned = bool(headers_gate.OWNED_PATTERN.fullmatch("/downloads/" + name))
                self.assertEqual(bool(writer.OWNED_RULE_PATH.fullmatch("/downloads/" + name)), owned)
                self.assertEqual(bool(writer.HOSTED_STATIC.fullmatch("downloads/" + name)), owned)
        self.assertTrue(headers_gate.OWNED_PATTERN.fullmatch("/downloads/cleanlanguage-plugin.zip"))

    def test_a_name_with_a_line_feed(self):
        # A _headers path line never holds a line feed, and neither the gate's pattern nor OWNED_RULE_PATH matches one;
        # HOSTED_STATIC, a full match with re.S over a JSON string that can hold one, treats it as owned.
        for name in ("cleanlanguage-plugin\n", "cleanlanguage-plugin-9.9.9.zip\nx"):
            with self.subTest(name):
                self.assertIsNone(headers_gate.OWNED_PATTERN.fullmatch("/downloads/" + name))
                self.assertIsNone(writer.OWNED_RULE_PATH.fullmatch("/downloads/" + name))
                self.assertIsNotNone(writer.HOSTED_STATIC.fullmatch("downloads/" + name))
        self.assertIsNone(writer.HOSTED_STATIC.fullmatch("downloads/SHA256SUMS\n"))


# The closed form of a source, and of a destination on this site: 1 or more segments, each a / then a lower-case
# ASCII letter or digit and then any of those, a dot, an underscore or a hyphen, with an optional final /.
REDIRECT_PATH = re.compile(r"(?:/[a-z0-9][a-z0-9._-]*)+/?", re.ASCII)
# The closed form of a documented target on another origin.
REDIRECT_TARGET = re.compile(r"https://[a-z0-9.-]+(?:/[A-Za-z0-9._-]+)+/?", re.ASCII)
# The closed form of a line of site/_redirects: bytes 0x20 to 0x7E only.
REDIRECT_LINE = re.compile(rb"[\x20-\x7e]*")
# Each reason RedirectHopTest gives, by key. Its class docstring lists every reason with the case that covers it, and
# test_the_docstring_lists_every_reason fails when the 2 lists differ or when a named case does not use its key.
REDIRECT_REASONS = {
    "alphabet": "holds a byte outside 0x20 to 0x7E, the space and printable ASCII",
    "fields": "is not 'source destination status'",
    "status": "has a status other than 301 or 302",
    "source": "has a source that is not a path in the closed form",
    "duplicate": "has a source an earlier rule holds, so the host serves that rule and never this one",
    "empty": "holds no rule",
    "target": "is not an https URL in the closed form, so no rule may name it",
    "form": "which is neither a documented target nor a path in the closed form",
    "hop": "which is a source, with or without a final /: 2 hops",
    "html": "which names an HTML file that the host may redirect: 2 hops",
    "file": "which is not a file under site/",
    "outside": "whose file resolves outside site/",
}


class RedirectHopTest(unittest.TestCase):
    """Every rule of the committed site/_redirects is in a closed form that every reader of it reads alike, and each
    rule that stays on this site reaches a file under site/ in 1 hop.

    The test refuses every line, rule and documented target outside this form:

    1. Every line, blank lines and comments included, holds only bytes 0x20 to 0x7E (the space and printable ASCII),
       and a line ends only at LF (REDIRECT_LINE). So no tab, CR, other control character, non-ASCII character or
       byte order mark can occur, and every reader ends lines and fields at the same places.
    2. A line that is neither blank nor a comment (a line whose first field starts with #) holds 3 fields split at
       runs of U+0020: source, destination and status. The status is 301 or 302.
    3. The source is a path in the closed form (REDIRECT_PATH): 1 or more segments, each a / then a lower-case ASCII
       letter or digit and then any of those, a dot, an underscore or a hyphen, with an optional final /. So no
       splat (*) or placeholder (:name) source can occur. No 2 rules hold the same source, compared as written: the
       host serves the first rule whose source matches, so a later rule with that source is shadowed and never
       served.
    4. The destination is byte-equal to a documented target, or is a path in the closed form. The documented targets
       are the release zip and its checksum for the version in site-src/release.json, and the privacy page. Each
       must itself be an https URL in the closed form of REDIRECT_TARGET, so a malformed release.json cannot widen
       the set. Every pattern is checked with re.fullmatch, since a $ anchor admits a final LF.
    5. A destination path is not a source, both read without a final /, since that takes a second hop. It does not
       end in .html or .htm, since the site serves each page at its folder path and the host may answer a path that
       names the HTML file with a redirect of its own. It names a file under site/, not a folder, the path itself or
       its index.html when the path ends with /, and that file resolves inside site/, so a symbolic link cannot point
       elsewhere.
       tools/build-site.py writes the generated pages into site/ and the rest of site/ is committed, so the
       committed tree is the tree the site serves.
    6. The file holds at least 1 rule.

    Why a path in the closed form is read alike: it starts with / and a letter or digit, so a browser resolving it
    on a page of this site keeps this site's host. It holds no character that a browser percent-encodes or reads as
    /, and no segment that a browser reads as a dot segment, so the browser asks for the path as written.
    Percent-decoding, Unicode normalization, lower-casing and trimming of white space each leave it unchanged, so a
    host that applies any of them reaches the same file. Neither path form admits an upper-case letter, so a host
    that folds letter case cannot make a destination equal a source.

    The test refuses what rules 1 to 6 do not admit, and nothing else; no line of the committed file, the output of
    redirects_body() in tools/set-release-links.py, is refused. A rule they do not admit, such as one with a URL that
    is not a documented target, a query, a splat source or another status, can be admitted later by widening a rule
    on purpose, with its own argument.

    The argument holds for a host whose reading of site/_redirects and of a request path leaves such lines, and paths
    in the alphabet a-z, 0-9, a dot, an underscore, a hyphen and /, as written. Its residual, stated plainly, lists
    what the test does not check. What the form refuses is the complement of the admitted form and is not part of
    the residual.

    - The host is not observed. A host that changes a string in that alphabet, for example by serving `/a` for
      `/a.html` (the HTML check covers this), by redirecting `/x/` to `/x`, or by treating a `.` in a path specially,
      is outside the argument. Unknown: Cloudflare Pages behaviour, which cannot be observed offline.
    - The 3 off-site rules are checked only as exact strings. The test does not follow them, so their hops at GitHub
      and posluns.ca stay unchecked.
    - The test reads the committed file. Whether the deployed file equals it is outside this test.
    - The closed form narrows the contract on purpose. An earlier version of this test read each destination as a
      browser would, and accepted URLs on this site's origin written in full and paths with a query or fragment.
      The inputs of the cases that pinned that wider reading were kept, and the cases of this class now expect each
      of them to be refused.

    Each reason the test gives, with the case that covers it (REDIRECT_REASONS holds the same reasons):

    - test_a_line_outside_printable_ascii_fails: holds a byte outside 0x20 to 0x7E, the space and printable ASCII
    - test_a_line_without_3_fields_fails: is not 'source destination status'
    - test_a_status_other_than_301_or_302_fails: has a status other than 301 or 302
    - test_a_source_outside_the_form_fails: has a source that is not a path in the closed form
    - test_a_repeated_source_fails: has a source an earlier rule holds, so the host serves that rule and never this one
    - test_a_file_with_no_rule_fails: holds no rule
    - test_a_documented_target_outside_its_form_fails: is not an https URL in the closed form, so no rule may name it
    - test_a_destination_outside_the_form_fails: which is neither a documented target nor a path in the closed form
    - test_a_destination_that_is_the_source_of_a_rule_fails: which is a source, with or without a final /: 2 hops
    - test_a_destination_that_names_an_html_file_fails: which names an HTML file that the host may redirect: 2 hops
    - test_a_destination_with_no_file_fails: which is not a file under site/
    - test_a_destination_that_resolves_outside_the_site_fails: whose file resolves outside site/
    """

    REPO = Path(__file__).resolve().parent.parent

    def off_site_targets(self) -> set[str]:
        release = json.loads((self.REPO / "site-src/release.json").read_text(encoding="utf-8"))
        zip_url = (f"https://github.com/jposluns/cleanlanguage/releases/download/{release['tag']}"
                   f"/cleanlanguage-{release['version']}.zip")
        return {zip_url, zip_url + ".sha256", "https://posluns.ca/privacy/"}

    def origin(self) -> str:
        return json.loads((self.REPO / "site-src/site.json").read_text(encoding="utf-8"))["origin"]

    def failures(self, site: Path) -> list[str]:
        """Each documented target outside its form, then each line of site/_redirects under ``site`` outside the form
        above, with its first reason (REDIRECT_REASONS)."""
        found, rules, targets = [], [], set()
        for target in sorted(self.off_site_targets()):
            if REDIRECT_TARGET.fullmatch(target):
                targets.add(target)
            else:
                found.append(f"the documented target {target!r} {REDIRECT_REASONS['target']}")
        # The alphabet is checked on the bytes, before any decoding, and a line ends only at LF.
        for number, line in enumerate((site / "_redirects").read_bytes().split(b"\n"), 1):
            if not REDIRECT_LINE.fullmatch(line):
                found.append(f"site/_redirects line {number} {REDIRECT_REASONS['alphabet']}")
                continue
            fields = [field for field in line.decode("ascii").split(" ") if field]
            if not fields or fields[0].startswith("#"):
                continue
            if len(fields) != 3:
                found.append(f"site/_redirects line {number} {REDIRECT_REASONS['fields']}")
            elif fields[2] not in ("301", "302"):
                found.append(f"site/_redirects line {number} {REDIRECT_REASONS['status']}")
            elif not REDIRECT_PATH.fullmatch(fields[0]):
                found.append(f"site/_redirects line {number} {REDIRECT_REASONS['source']}")
            else:
                rules.append((number, fields[0], fields[1]))
        if not rules:
            found.append(f"site/_redirects {REDIRECT_REASONS['empty']}")
        # The host serves the first rule whose source matches, so a repeated source leaves a rule that is never
        # served; the later rule is the shadowed one and is the one refused. Sources are compared as written:
        # /privacy and /privacy/ are 2 request paths, and redirects_body() writes a rule for each.
        seen: set[str] = set()
        for number, source, _ in rules:
            if source in seen:
                found.append(f"site/_redirects line {number} {REDIRECT_REASONS['duplicate']}")
            seen.add(source)
        sources = {source.removesuffix("/") for _, source, _ in rules}
        root = site.resolve()
        for number, source, destination in rules:
            if destination in targets:
                continue
            if not REDIRECT_PATH.fullmatch(destination):
                reason = "form"
            elif destination.removesuffix("/") in sources:
                reason = "hop"
            elif destination.endswith((".html", ".htm")):
                reason = "html"
            else:
                target = site.joinpath(*destination.strip("/").split("/"))
                if destination.endswith("/"):
                    target = target / "index.html"
                if not target.is_file():
                    reason = "file"
                elif not target.resolve().is_relative_to(root):
                    reason = "outside"
                else:
                    continue
            found.append(f"site/_redirects line {number}: {source} redirects to {destination}, "
                         f"{REDIRECT_REASONS[reason]}")
        return found

    def test_every_committed_redirect_keeps_the_rule(self):
        self.assertEqual(self.failures(self.REPO / "site"), [])

    def test_a_destination_that_names_an_html_file_fails(self):
        origin = self.origin()
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            (site / "install").mkdir()
            for name in ("install/index.html", "about.html", "About.HTM"):
                (site / name).write_text("<p>page</p>\n", encoding="utf-8")
            (site / "_redirects").write_text("/get /install/index.html 301\n/old-about /about.html 301\n"
                                             "/older-about /About.HTM 301\n/go /install/ 301\n"
                                             f"/origin-about {origin}/about.html 301\n/oldest /about.htm 301\n",
                                             encoding="utf-8")
            (site / "about.htm").write_text("<p>page</p>\n", encoding="utf-8")
            # /About.HTM and the URL on the origin are outside the closed form, so they fail on the form first.
            html, form = REDIRECT_REASONS["html"], REDIRECT_REASONS["form"]
            self.assertEqual(self.failures(site), [
                f"site/_redirects line 1: /get redirects to /install/index.html, {html}",
                f"site/_redirects line 2: /old-about redirects to /about.html, {html}",
                f"site/_redirects line 3: /older-about redirects to /About.HTM, {form}",
                f"site/_redirects line 5: /origin-about redirects to {origin}/about.html, {form}",
                f"site/_redirects line 6: /oldest redirects to /about.htm, {html}",
            ])

    def failures_on(self, redirects: str, files: tuple[str, ...]) -> list[str]:
        """failures() on a site under $TMPDIR with ``redirects`` as its _redirects and a file at each of ``files``,
        each a path relative to the site folder, which sits 1 folder below the temporary folder."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        site = Path(tmp.name) / "site"
        site.mkdir()
        for name in files:
            (site / name).parent.mkdir(parents=True, exist_ok=True)
            (site / name).write_text("file\n", encoding="utf-8")
        (site / "_redirects").write_text(redirects, encoding="utf-8")
        return self.failures(site)

    def test_a_repeated_source_fails(self):
        # 2 rules with the source /a: the host serves the first, so the third line is refused as shadowed; a rule
        # whose destination repeats stays admitted, and /a/ is another source, as /privacy and /privacy/ are.
        duplicate = REDIRECT_REASONS["duplicate"]
        self.assertEqual(self.failures_on("/a /b.md 302\n/b /b.md 302\n/a /c.md 302\n/a/ /c.md 302\n",
                                          ("b.md", "c.md")),
                         [f"site/_redirects line 3 {duplicate}"])

    def test_a_line_without_3_fields_fails(self):
        # A field ends only at a space, and a run of spaces is 1 split. Fields split by tabs or by U+00A0 fail on the
        # line's alphabet before they are counted.
        fields, alphabet = REDIRECT_REASONS["fields"], REDIRECT_REASONS["alphabet"]
        self.assertEqual(self.failures_on("/a /a.md\n/b /b.md 301 extra\n# a comment line\n\n/c /c.md 301\n"
                                          "/d\t/d.md\t301\n/e\xa0/e.md\xa0301\n/f   /f.md  301  \n",
                                          ("a.md", "b.md", "c.md", "d.md", "e.md", "f.md")), [
            f"site/_redirects line 1 {fields}",
            f"site/_redirects line 2 {fields}",
            f"site/_redirects line 6 {alphabet}",
            f"site/_redirects line 7 {alphabet}",
        ])

    def test_a_field_ends_only_at_a_space(self):
        # Every byte that a line may hold, other than the space, belongs to a field, so a line whose 3 parts are
        # joined by any of them is 1 field and fails. A rule whose fields are split at a space passes.
        joiners = [chr(code) for code in range(0x21, 0x7F)]
        lines = [f"/a{joiner}/a.md{joiner}301" for joiner in joiners] + ["/b /b.md 301"]
        fields = REDIRECT_REASONS["fields"]
        self.assertEqual(self.failures_on("\n".join(lines) + "\n", ("a.md", "b.md")), [
            f"site/_redirects line {number} {fields}" for number in range(1, len(joiners) + 1)
        ])

    def test_a_line_whose_first_field_starts_with_a_hash_is_a_comment(self):
        # A line is a comment when its first field starts with #: the # alone or joined to text, with or without
        # spaces before it. A # in a later field does not make a line a comment, so that line fails.
        lines = ["# a comment line", "#a comment", "#", "##", "   # after spaces", " #after a space",
                 "#/c /a.md 301 extra", "/a /a.md 301", "/b /a.md 301 #not a comment"]
        self.assertEqual(self.failures_on("\n".join(lines) + "\n", ("a.md",)), [
            f"site/_redirects line {len(lines)} {REDIRECT_REASONS['fields']}",
        ])

    def test_a_file_with_no_rule_fails(self):
        self.assertEqual(self.failures_on("# a comment line\n\n", ()), [f"site/_redirects {REDIRECT_REASONS['empty']}"])

    def test_a_line_outside_printable_ascii_fails(self):
        # Every byte outside 0x20 to 0x7E fails its line, wherever it stands: in a destination (controls, a tab, CR
        # before LF, U+0085, U+00A0, U+2028, U+2029, U+3000 and a non-ASCII letter), between fields, in a comment, and
        # as a byte order mark or a byte that is not UTF-8. A blank line and a printable rule pass.
        destinations = ("\x01//example.com/a.md", "\x08//example.com/downloads/a.md", "\x00//example.com/a.md",
                        "/a.md\x01", "/downloads/\x1ba.md", "/a.md\t", "/downloads/\ra.md", "/a.md\x0b", "/a.md\x1f",
                        "/a.md\x7f", "/a.md\x85", "/a.md\x9f", "/a.md\xa0", "/a.md\u2028", "/a.md\u2029",
                        "/a.md\u3000", "/\xe9.md")
        lines = [f"/r{number} {destination} 301" for number, destination in enumerate(destinations, 1)]
        lines += ["/s\t/a.md\t301", "/t /a.md\x1f301", "# a comment with \xe9", "", "/plain /a.md 301",
                  "/u /a.md 301\r"]
        files = ("a.md", "downloads/a.md", "a.md\x01", "downloads/\x1ba.md", "a.md\x0b", "a.md\x1f", "a.md\x7f",
                 "a.md\x85", "a.md\x9f", "a.md\xa0", "a.md\u2028", "a.md\u2029", "a.md\u3000", "\xe9.md")
        alphabet = REDIRECT_REASONS["alphabet"]
        self.assertEqual(self.failures_on("\n".join(lines) + "\n", files), [
            f"site/_redirects line {number} {alphabet}" for number, line in enumerate(lines, 1)
            if line not in ("", "/plain /a.md 301")
        ])
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        site = Path(tmp.name)
        (site / "a.md").write_text("file\n", encoding="utf-8")
        for body in (b"\xef\xbb\xbf/a /a.md 301\n", b"/a /a.md\xff 301\n"):
            (site / "_redirects").write_bytes(body)
            self.assertEqual(self.failures(site), [f"site/_redirects line 1 {alphabet}",
                                                   f"site/_redirects {REDIRECT_REASONS['empty']}"])

    def test_a_status_other_than_301_or_302_fails(self):
        status = REDIRECT_REASONS["status"]
        self.assertEqual(self.failures_on("/a /a.md 200\n/b /a.md 301\n/c /a.md 302\n/d /a.md 308\n/e /a.md 301!\n"
                                          "/f /a.md 404\n", ("a.md",)), [
            f"site/_redirects line 1 {status}",
            f"site/_redirects line 4 {status}",
            f"site/_redirects line 5 {status}",
            f"site/_redirects line 6 {status}",
        ])

    def test_a_source_outside_the_form_fails(self):
        # These are examples: a splat or placeholder source, a source in upper case, with a dot segment, a query, or as
        # a URL, and the root / each fail, and the rules they would have made are not read. A source with a final /
        # passes. test_the_path_rule_is_read_as_the_docstring_states checks rules 1 to 3, as a source, on each value
        # that its comment lists.
        origin, source = self.origin(), REDIRECT_REASONS["source"]
        rules = (f"/old/* /new.md 301\n/old/:name /new.md 301\n/Old /new.md 301\n/./old /new.md 301\n"
                 f"/old?x=1 /new.md 301\n{origin}/old /new.md 301\n/ /new.md 301\n/older/ /new.md 301\n"
                 f"/a /old/file.md 301\n")
        self.assertEqual(self.failures_on(rules, ("old/file.md", "new.md")), [
            f"site/_redirects line {number} {source}" for number in range(1, 8)
        ])

    def test_a_documented_target_outside_its_form_fails(self):
        # A documented target that is not an https URL in the closed form fails, so a malformed release.json cannot
        # widen the set, and a rule that names it fails on the form; one with a final LF fails, since the check is a
        # full match. The privacy page passes, and only byte-equal to the target, not in other letter case.
        targets = {"https://posluns.ca/privacy/", "https://github.com/a/b/v1.0.15/c.zip\n", "http://github.com/a/c.zip",
                   "https://github.com/a/b/v1.0.15/c.zip?x=1", "https://GitHub.com/a/c.zip"}
        rules = ("/privacy https://posluns.ca/privacy/ 301\n/a https://github.com/a/b/v1.0.15/c.zip 302\n"
                 "/b http://github.com/a/c.zip 302\n/c https://POSLUNS.ca/privacy/ 301\n")
        with unittest.mock.patch.object(self, "off_site_targets", return_value=targets):
            found = self.failures_on(rules, ())
        target, form = REDIRECT_REASONS["target"], REDIRECT_REASONS["form"]
        self.assertEqual(found, [
            f"the documented target {name!r} {target}" for name in sorted(targets - {"https://posluns.ca/privacy/"})
        ] + [
            f"site/_redirects line 2: /a redirects to https://github.com/a/b/v1.0.15/c.zip, {form}",
            f"site/_redirects line 3: /b redirects to http://github.com/a/c.zip, {form}",
            f"site/_redirects line 4: /c redirects to https://POSLUNS.ca/privacy/, {form}",
        ])

    def test_a_destination_outside_the_form_fails(self):
        # Each destination below is neither a documented target nor a path in the closed form, so it fails, though a
        # file exists under its literal name where 1 can. These are examples: URLs on another origin or on this site's
        # origin, a query or fragment, a destination that starts with // or does not start with /, an empty, ., .. or
        # percent-encoded segment, a backslash, an upper-case letter, a character outside a-z, 0-9, ., _, - and /, a
        # segment that starts with a dot, an underscore or a hyphen, and the root /. The documented targets and 2 paths
        # in the form pass. test_the_path_rule_is_read_as_the_docstring_states checks rules 1 and 2 and the path form of
        # rule 4, as a destination, on each value that its comment lists.
        origin = self.origin()
        zip_url = sorted(url for url in self.off_site_targets() if url.endswith(".zip"))[0]
        plain, user = origin.replace("https://", "http://", 1), origin.replace("://", "://user@", 1)
        refused = ("https://example.com/privacy/", f"{plain}/a.md", f"{origin}.example.com/a.md", f"{origin}:8443/a.md",
                   f"{user}/a.md", "//downloads/a.md", "//example.com/a.md", f"{origin}/downloads/a.md",
                   f"{origin.upper()}/downloads/a.md", f"{origin}/page/", origin, f"{origin}?x=1", f"{origin}#top",
                   f"{origin}/downloads/a.md?x=1#top", f"{origin.partition(':')[2]}/downloads/a.md",
                   "/downloads/a.md?x=1", "/downloads/a.md#top", f"/downloads/a.md?from={origin}",
                   f"/downloads/a.md#{origin}", "/?x=1", "/b.md?x=1", "http://[x/a.md", "downloads/a.md",
                   "/downloads//a.md", "/downloads/./a.md", f"{origin}//downloads/a.md", "/", "/../outside.md",
                   f"{origin}/../outside.md", "/downloads/%2e/a.md", "/downloads/%2E/a.md", "/%2e%2e/outside.md",
                   "/downloads/.%2E/a.md", "/downloads/%2e./a.md", f"{origin}/%2E%2e/outside.md", "/\\example.com/a.md",
                   "/downloads\\a.md", "/Downloads/a.md", "/a~b.md", "/a+b.md", "/.well-known/x.txt", "/a%2emd",
                   "/downloads%2fa.md", "/downloads/_a.md", "/downloads/-a.md")
        passed = (zip_url, f"{zip_url}.sha256", "https://posluns.ca/privacy/", "/downloads/a.md", "/page/")
        destinations = refused + passed
        rules = "".join(f"/r{number} {destination} 302\n" for number, destination in enumerate(destinations, 1))
        files = ("a.md", "downloads/a.md", "page/index.html", "index.html", "../outside.md", "downloads/%2e/a.md",
                 "downloads/%2E/a.md", "%2e%2e/outside.md", "downloads/.%2E/a.md", "downloads/%2e./a.md",
                 "%2E%2e/outside.md", "\\example.com/a.md", "downloads\\a.md", "Downloads/a.md", "a~b.md", "a+b.md",
                 ".well-known/x.txt", "a%2emd", "downloads%2fa.md", "downloads/_a.md", "downloads/-a.md")
        form = REDIRECT_REASONS["form"]
        self.assertEqual(self.failures_on(rules, files), [
            f"site/_redirects line {number}: /r{number} redirects to {destination}, {form}"
            for number, destination in enumerate(refused, 1)
        ])

    def test_the_path_rule_is_read_as_the_docstring_states(self):
        # The oracle reads rules 1 and 2 of the class docstring without a regular expression, and the closed path form,
        # which rule 3 applies to a source and rule 4 to a destination, segment by segment. The values are each value
        # of length 1 to 4 over the 11 characters /a0._-A%*:?; each value of length 1 or 2 over the 98 characters of
        # wide, 0x20 to 0x7E (the space and printable ASCII) and U+00E9, U+0430 and U+FF0F; and, for x of a or 0 and
        # each character w of wide, /xw, /xwx and /x/w, so that each of the 98 is run first in a segment, last after
        # its first character, between 2 others, and first in a second segment: 26196 values. failures() gives the
        # line of each value, as a source and as a destination, a reason of rule 1, of rule 2 or of the path form
        # exactly when the oracle does, and the same one. Residual: a value longer than 4 characters, a value of length
        # 3 or 4 that holds a character outside the 11 and is not 1 of those 3 forms, and a value that holds a
        # character outside 0x20 to 0x7E other than those 3 are not run; a destination in the path form is read on by
        # the rest of rules 4 and 5, which this case does not check; and the oracle binds this reading of rules 1 to 4,
        # not every word of the docstring.
        narrow, first = "/a0._-A%*:?", "abcdefghijklmnopqrstuvwxyz0123456789"
        wide = "".join(chr(code) for code in (*range(0x20, 0x7F), 0xE9, 0x430, 0xFF0F))

        def in_form(value: str) -> bool:
            # 1 or more segments, each a / then a letter or digit and then any of those, a dot, an underscore or a
            # hyphen, with an optional final /.
            segments = value.removesuffix("/").split("/")
            return len(segments) > 1 and segments[0] == "" and all(
                segment and segment[0] in first and set(segment) <= set(first + "._-") for segment in segments[1:])

        def strings(alphabet: str, longest: int) -> list[str]:
            # Each value of length 1 to longest over alphabet, shortest first.
            found, layer = [], [""]
            for _ in range(longest):
                layer = [value + char for value in layer for char in alphabet]
                found += layer
            return found

        placed = [value for x in "a0" for w in wide for value in (f"/{x}{w}", f"/{x}{w}{x}", f"/{x}/{w}")]
        values = list(dict.fromkeys(strings(narrow, 4) + strings(wide, 2) + placed))
        self.assertEqual(len(values), 26196)

        def reason(line: str, index: int, key: str) -> str | None:
            # Rule 1: only the space and printable ASCII. Rule 2: a comment, or 3 fields split at runs of spaces; each
            # line here ends with a status of 301 or 302. Rules 3 and 4: field ``index`` is a path in the closed form.
            if not all(" " <= char <= "~" for char in line):
                return "alphabet"
            fields = [field for field in line.split(" ") if field]
            if fields[0].startswith("#"):
                return None
            if len(fields) != 3:
                return "fields"
            return None if in_form(fields[index]) else key

        def given(rules: list[str], files: tuple[str, ...], key: str) -> set[tuple[str, str]]:
            # 1 rule per value, so the line number that a failure names gives its value back.
            names = ("alphabet", "fields", key)
            return {(values[int(line.split()[2].rstrip(":")) - 1], name)
                    for line in self.failures_on("".join(f"{rule}\n" for rule in rules), files)
                    for name in names if line.endswith(REDIRECT_REASONS[name])}

        sources = [f"{value} /a.md 301" for value in values]
        destinations = [f"/r{number} {value} 302" for number, value in enumerate(values, 1)]
        for rules, files, index, key in ((sources, ("a.md",), 0, "source"), (destinations, (), 1, "form")):
            with self.subTest(key=key):
                oracle = {(value, reason(rule, index, key)) for value, rule in zip(values, rules)}
                self.assertEqual(given(rules, files, key), {pair for pair in oracle if pair[1]})

    def test_a_destination_that_is_the_source_of_a_rule_fails(self):
        # A destination and a source are compared without a final /, so /f/ and /f, or /h and /h/, are 1 path, and a
        # rule to its own source fails as well. The URL on the origin fails on the form first.
        origin, hop = self.origin(), REDIRECT_REASONS["hop"]
        rules = ("/a /b.md 301\n/b.md /c.md 301\n/e /f/ 301\n/f /c.md 301\n/g /h 301\n/h/ /c.md 301\n/i /i 301\n"
                 f"/d {origin}/b.md 301\n")
        self.assertEqual(self.failures_on(rules, ("b.md", "c.md", "f/index.html", "h", "i")), [
            f"site/_redirects line 1: /a redirects to /b.md, {hop}",
            f"site/_redirects line 3: /e redirects to /f/, {hop}",
            f"site/_redirects line 5: /g redirects to /h, {hop}",
            f"site/_redirects line 7: /i redirects to /i, {hop}",
            f"site/_redirects line 8: /d redirects to {origin}/b.md, {REDIRECT_REASONS['form']}",
        ])

    def test_a_destination_that_resolves_outside_the_site_fails(self):
        # A symbolic link under site/ to a file, or to a folder, outside site/ fails; one to a file inside passes.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        site = Path(tmp.name) / "site"
        site.mkdir()
        (site.parent / "elsewhere").mkdir()
        for path in (site.parent / "outside.md", site.parent / "elsewhere" / "a.md", site / "real.md"):
            path.write_text("file\n", encoding="utf-8")
        (site / "link.md").symlink_to(site.parent / "outside.md")
        (site / "folder").symlink_to(site.parent / "elsewhere", target_is_directory=True)
        (site / "alias.md").symlink_to(site / "real.md")
        (site / "_redirects").write_text("/a /link.md 301\n/b /folder/a.md 301\n/c /alias.md 301\n/d /real.md 301\n",
                                         encoding="utf-8")
        outside = REDIRECT_REASONS["outside"]
        self.assertEqual(self.failures(site), [
            f"site/_redirects line 1: /a redirects to /link.md, {outside}",
            f"site/_redirects line 2: /b redirects to /folder/a.md, {outside}",
        ])

    # Rule lines on which a browser, urllib.parse and a host have been seen or shown to read a destination or the
    # fields differently, each with the key of the reason it fails with: URLs on this site's origin, with a query,
    # a fragment, user details, an empty, dot or percent-encoded dot segment, or under a splat source; destinations
    # that start with //; a percent-encoded slash or dot in a name; a segment that starts with a dot; and controls,
    # separators, invisible characters and letters outside ASCII, in a destination or between fields.
    DISAGREEMENTS = (
        ("/r https://cleanlanguage.ai/downloads/cleanlanguage-instructions-8k.md 302", "form"),
        ("/r https://cleanlanguage.ai?x=1 301", "form"),
        ("/r https://cleanlanguage.ai#top 301", "form"),
        ("/r https://cleanlanguage.ai/downloads/a.md?x=1 301", "form"),
        ("/r /downloads/a.md?x=1 301", "form"),
        ("/r /downloads/a.md#top 301", "form"),
        ("/r /downloads/a.md?from=https://cleanlanguage.ai 301", "form"),
        ("/r /downloads/a.md#https://x 301", "form"),
        ("/r //cleanlanguage.ai/downloads/a.md 301", "form"),
        ("/r //example.com/downloads/a.md 301", "form"),
        ("/r //downloads/a.md 301", "form"),
        ("/r https://user@cleanlanguage.ai/downloads/a.md 301", "form"),
        ("/r https://cleanlanguage.ai//downloads/a.md 301", "form"),
        ("/r https://cleanlanguage.ai/old/file.md 301", "form"),
        ("/r \x01//example.com/a.md 301", "alphabet"),
        ("/r \x08//example.com/downloads/a.md 302", "alphabet"),
        ("/r https://cleanlanguage.ai/about.html 301", "form"),
        ("/r https://cleanlanguage.ai/../outside.md 301", "form"),
        ("/a /a.md\x1f301", "alphabet"),
        ("/a /a.md\x1f 301", "alphabet"),
        ("/a /a.md\xa0301", "alphabet"),
        ("/a /a.md\N{IDEOGRAPHIC SPACE}301", "alphabet"),
        ("/a /a.md\N{EM SPACE}301", "alphabet"),
        ("/a /a.md\N{NARROW NO-BREAK SPACE}301", "alphabet"),
        ("/a /a.md\N{PARAGRAPH SEPARATOR}301", "alphabet"),
        ("/a /a.md\N{OGHAM SPACE MARK}301", "alphabet"),
        ("/a /a.md\x0b301", "alphabet"),
        ("/a /a.md\x0c301", "alphabet"),
        ("/a /a.md\r301", "alphabet"),
        ("/a /a.md\x1c301", "alphabet"),
        ("/a /a.md\x1d301", "alphabet"),
        ("/a /a.md\x1e301", "alphabet"),
        ("/r\t/a.md\t301", "alphabet"),
        ("/r /%2e%2e/outside.md 301", "form"),
        ("/r /downloads/%2E/a.md 301", "form"),
        ("/r https://cleanlanguage.ai/.%2e/outside.md 301", "form"),
        ("/r /downloads/%2e%2e 301", "form"),
        ("/r /a.md\x7f 301", "alphabet"),
        ("/r /a.md\N{ZERO WIDTH NO-BREAK SPACE} 301", "alphabet"),
        ("/r /\xe9.md 301", "alphabet"),
        ("/r //\N{FULLWIDTH LATIN SMALL LETTER C}leanlanguage.ai 301", "alphabet"),
        ("/r \x7f//example.com/a.md 301", "alphabet"),
        ("/r \N{ZERO WIDTH NO-BREAK SPACE}//example.com/a.md 301", "alphabet"),
        ("/r //ex\xe4mple.com 301", "alphabet"),
        ("/r https://cleanlanguag\xe9.ai 301", "alphabet"),
        ("/r //example.com\N{FULLWIDTH SOLIDUS}a.md 301", "alphabet"),
        ("/r /a.md\xad 301", "alphabet"),
        ("/r /a.md\N{ZERO WIDTH SPACE} 301", "alphabet"),
        ("/r /downloads%2fa.md 301", "form"),
        ("/r /a%2emd 301", "form"),
        ("/r /.well-known/x.txt 301", "form"),
    )

    def test_every_known_disagreement_is_refused(self):
        # Each line is refused on its own, with a file under its literal name where 1 can exist, so no other rule and
        # no missing file can be what refuses it.
        files = ("a.md", "downloads/a.md", "old/file.md", "about.html", "%2e%2e/outside.md", "downloads/%2E/a.md",
                 "downloads/%2e%2e", "a.md\x7f", "a.md\N{ZERO WIDTH NO-BREAK SPACE}", "\xe9.md", "a.md\xad",
                 "a.md\N{ZERO WIDTH SPACE}", "downloads%2fa.md", "a%2emd", ".well-known/x.txt",
                 "downloads/cleanlanguage-instructions-8k.md")
        for line, key in self.DISAGREEMENTS:
            with self.subTest(line=line):
                if key == "alphabet":
                    expected = [f"site/_redirects line 1 {REDIRECT_REASONS['alphabet']}",
                                f"site/_redirects {REDIRECT_REASONS['empty']}"]
                else:
                    source, destination, _ = line.split(" ")
                    expected = [f"site/_redirects line 1: {source} redirects to {destination}, "
                                f"{REDIRECT_REASONS['form']}"]
                self.assertEqual(self.failures_on(line + "\n", files), expected)

    def test_the_docstring_lists_every_reason(self):
        # The class docstring lists each reason of REDIRECT_REASONS once, with a case that exists and whose source
        # names the key of that reason. Residual: this binds the reason strings and the case names, not the meaning of
        # the prose around them.
        rows = re.findall(r"^- (test_\w+): (.+)$", inspect.cleandoc(type(self).__doc__), re.MULTILINE)
        self.assertEqual(sorted(reason for _, reason in rows), sorted(REDIRECT_REASONS.values()))
        keys = {reason: key for key, reason in REDIRECT_REASONS.items()}
        for name, reason in rows:
            case = getattr(type(self), name, None)
            self.assertTrue(callable(case), name)
            source = inspect.getsource(case)
            self.assertTrue(f'REDIRECT_REASONS["{keys[reason]}"]' in source
                            or f"REDIRECT_REASONS['{keys[reason]}']" in source, name)

    def test_a_destination_with_no_file_fails(self):
        # A destination names a file, so a missing file fails, and so does a folder: /folder/ with no index.html,
        # /folder itself, which exists without a final /, and /nested/, whose index.html is a folder. /page/ passes.
        origin = self.origin()
        self.assertEqual(self.failures_on(f"/a /missing.md 301\n/b /folder/ 301\n/c /page/ 301\n"
                                          f"/d {origin}/missing.md 301\n/e /folder 301\n/f /nested/ 301\n",
                                          ("folder/other.md", "page/index.html", "nested/index.html/other.md")), [
            f"site/_redirects line 1: /a redirects to /missing.md, {REDIRECT_REASONS['file']}",
            f"site/_redirects line 2: /b redirects to /folder/, {REDIRECT_REASONS['file']}",
            f"site/_redirects line 4: /d redirects to {origin}/missing.md, {REDIRECT_REASONS['form']}",
            f"site/_redirects line 5: /e redirects to /folder, {REDIRECT_REASONS['file']}",
            f"site/_redirects line 6: /f redirects to /nested/, {REDIRECT_REASONS['file']}",
        ])


class OldNameTest(unittest.TestCase):
    """No scanned file names an old name of a portable instructions file outside the redirect rule that answers
    for it.

    The old names are the sources of the 302 rules in the committed site/_redirects that send a path under
    /downloads/ to a cleanlanguage-instructions file, so this test does not write them out. Each may appear only
    inside the text of its own rule, '<old path> <new path> 302', as site/_redirects, redirects_body() in
    tools/set-release-links.py and test_the_redirects_keep_every_fixed_path write it. A name counts where no letter,
    digit, underscore, dot or hyphen comes directly before it and no letter, digit, underscore or hyphen comes
    directly after it, as in a path, a URL, a link or an attachment filename. The scan reads every file under
    SCANNED outside a __pycache__ folder: the hand-edited files that carry links and references to the instructions
    files (INSTALL.md, .aiqt/gensrc.json, the workflows, site/_headers, site-src/README.md, the page sources and
    site-src/site.json), the generated pages and the downloads beside them, and the tools. A missing entry of
    SCANNED fails. Residual: a file outside SCANNED, and an old name written in another form, such as
    percent-encoded or in other letter case, pass unseen.
    """

    REPO = Path(__file__).resolve().parent.parent
    SCANNED = ("INSTALL.md", ".aiqt/gensrc.json", ".github/workflows", "site", "site-src", "tools")

    @staticmethod
    def renames(root: Path) -> list[tuple[str, str, str]]:
        """The rule text, old file name and new file name of each 302 rule for a renamed instructions file."""
        found = []
        for line in (root / "site/_redirects").read_text(encoding="utf-8").splitlines():
            fields = line.split()
            if (len(fields) == 3 and fields[2] == "302" and fields[0].startswith("/downloads/")
                    and fields[1].startswith("/downloads/cleanlanguage-instructions")):
                found.append((" ".join(fields), fields[0].rsplit("/", 1)[1], fields[1].rsplit("/", 1)[1]))
        return found

    def references(self, root: Path) -> list[str]:
        """Each old name a scanned file under ``root`` holds outside its rule, as 'path:line: name'."""
        renames = self.renames(root)
        if not renames:
            return ["site/_redirects: no 302 rule for a renamed instructions file"]
        names = re.compile(r"(?<![\w.-])(" + "|".join(re.escape(old) for _, old, _ in renames) + r")(?![\w-])")
        found = []
        for entry in self.SCANNED:
            start = root / entry
            if start.is_file():
                paths = [start]
            elif start.is_dir():
                paths = sorted(path for path in start.rglob("*") if path.is_file() and "__pycache__" not in path.parts)
            else:
                found.append(f"{entry}: missing")
                continue
            for path in paths:
                for number, line in enumerate(path.read_bytes().decode("utf-8", "replace").split("\n"), 1):
                    for rule, _, _ in renames:
                        line = line.replace(rule, "")
                    found.extend(f"{path.relative_to(root).as_posix()}:{number}: {match.group(1)}"
                                 for match in names.finditer(line))
        return found

    def fixture(self, files: dict[str, str]) -> Path:
        """A tree under $TMPDIR with every SCANNED entry, the committed site/_redirects and ``files``."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        for entry in self.SCANNED:
            if entry.endswith((".md", ".json")):
                (root / entry).parent.mkdir(parents=True, exist_ok=True)
                (root / entry).write_text("\n", encoding="utf-8")
            else:
                (root / entry).mkdir(parents=True, exist_ok=True)
        shutil.copyfile(self.REPO / "site/_redirects", root / "site/_redirects")
        for relative, text in files.items():
            (root / relative).parent.mkdir(parents=True, exist_ok=True)
            (root / relative).write_text(text, encoding="utf-8")
        return root

    def old(self) -> dict[str, str]:
        return {new: old for _, old, new in self.renames(self.REPO)}

    def test_no_committed_file_names_an_old_name(self):
        self.assertEqual(len(self.renames(self.REPO)), 4)
        self.assertEqual(self.references(self.REPO), [])

    def test_an_old_name_outside_its_rule_fails(self):
        old = self.old()
        whole, n29 = old["cleanlanguage-instructions.md"], old["cleanlanguage-instructions-29k.md"]
        n11, n8 = old["cleanlanguage-instructions-11k.md"], old["cleanlanguage-instructions-8k.md"]
        blob = "https://github.com/jposluns/cleanlanguage/blob/main/site/downloads/"
        raw = "https://raw.githubusercontent.com/jposluns/cleanlanguage/main/site/downloads/"
        root = self.fixture({
            "site/_headers": f"/downloads/{n8}\n  Content-Disposition: attachment; filename=\"{n11}\"\n",
            "INSTALL.md": f"1. Download the [instructions](https://cleanlanguage.ai/downloads/{whole}).\n",
            "site-src/pages/demo.html": f"<p>Read {raw}{n8} first.</p>\n",
            "site-src/pages/install.html": f"<a href=\"{blob}{whole}\">source</a>\n",
            ".aiqt/gensrc.json": f"{{\"target\": \"site/downloads/{n29}\"}}\n",
            ".github/workflows/sync.yml": f"# Keeps {n29} current.\n",
            "tools/writer.py": f"RULE = \"/downloads/{n11} /downloads/cleanlanguage-instructions-11k.md 301\"\n",
        })
        # The rule text in tools/writer.py carries 301, not 302, so it is not the rule that answers for the name.
        self.assertEqual(self.references(root), [
            f"INSTALL.md:1: {whole}",
            f".aiqt/gensrc.json:1: {n29}",
            f".github/workflows/sync.yml:1: {n29}",
            f"site/_headers:1: {n8}",
            f"site/_headers:2: {n11}",
            f"site-src/pages/demo.html:1: {n8}",
            f"site-src/pages/install.html:1: {whole}",
            f"tools/writer.py:1: {n11}",
        ])

    def test_the_rule_text_and_the_new_names_pass(self):
        rules = "".join(f"    f\"{rule}\\n\"\n" for rule, _, _ in self.renames(self.REPO))
        news = "".join(f"/downloads/{new}\n  Content-Disposition: attachment; filename=\"{new}\"\n"
                       for new in self.old())
        root = self.fixture({"tools/writer.py": f"BODY = (\n{rules})\n", "site/_headers": news})
        self.assertEqual(self.references(root), [])

    def test_a_missing_scanned_entry_fails(self):
        root = self.fixture({})
        shutil.rmtree(root / "site-src")
        self.assertEqual(self.references(root), ["site-src: missing"])

    def test_a_name_counts_only_at_a_name_boundary(self):
        whole = self.old()["cleanlanguage-instructions.md"]
        lines = [
            (f"Download {whole}.", True), (f"<a href=\"/downloads/{whole}?v=1\">", True), (whole, True),
            (f"x{whole}", False), (f"1{whole}", False), (f"_{whole}", False), (f".{whole}", False), (f"-{whole}", False),
            (f"{whole}x", False), (f"{whole}1", False), (f"{whole}_", False), (f"{whole}-", False),
        ]
        root = self.fixture({"INSTALL.md": "".join(text + "\n" for text, _ in lines)})
        self.assertEqual(self.references(root),
                         [f"INSTALL.md:{number}: {whole}" for number, (_, counts) in enumerate(lines, 1) if counts])

    def test_a_pycache_folder_is_not_scanned(self):
        n11 = self.old()["cleanlanguage-instructions-11k.md"]
        root = self.fixture({"tools/__pycache__/writer.cpython-312.pyc": f"/downloads/{n11}\n",
                             "tools/writer.py": f"/downloads/{n11}\n"})
        self.assertEqual(self.references(root), [f"tools/writer.py:1: {n11}"])


class WholePageTest(unittest.TestCase):
    """The gate on a copy of the generator's inputs with the real tools/build-site.py: the committed verify page is
    the generator's render, and every page form that test_every_listed_page_form_fails lists, in either state, fails."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        for relative in WriterTest.INPUTS:
            source, target = WriterTest.REPO / relative, root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            if source.is_dir():
                shutil.copytree(source, target)
            else:
                shutil.copyfile(source, target)
        # The copy as unhost() leaves it.
        unhost(root)
        self.root = root
        self.page = root / "site/verify/index.html"
        # The copied tree's version is at or above FIRST_PAIRED_VERSION and the copy is unhosted, so publishing here
        # would trip the pair latch of check 9; the fixture pins the latch out of reach, as WriterTest does.
        self._latched = gate.FIRST_PAIRED_VERSION
        gate.FIRST_PAIRED_VERSION = "9999.0.0"
        # The flat latch is pinned to the empty string, whatever value the tools carry.
        self._flat_latched = gate.FIRST_FLAT_VERSION
        gate.FIRST_FLAT_VERSION = ""
        generator_spec = importlib.util.spec_from_file_location("build_site_for_whole_page", gate.GENERATOR)
        self.generator = importlib.util.module_from_spec(generator_spec)
        generator_spec.loader.exec_module(self.generator)

    def tearDown(self):
        gate.FIRST_PAIRED_VERSION = self._latched
        gate.FIRST_FLAT_VERSION = self._flat_latched
        self._tmp.cleanup()

    def gate_run(self) -> tuple[int, str]:
        saved = {name: getattr(gate, name) for name in ReleaseSourceTest.NAMES}
        gate.REPO_ROOT, gate.SITE_ROOT = self.root, self.root / "site"
        gate.SKILL = self.root / "cleanlanguage/skills/cleanlanguage/SKILL.md"
        gate.REDIRECTS = self.root / "site/_redirects"
        gate.INSTALL_PAGE = self.root / "site/install/index.html"
        gate.VERIFY_PAGE = self.page
        gate.RELEASE_JSON = self.root / "site-src/release.json"
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                try:
                    code = gate.main()
                except SystemExit as stop:
                    code = stop.code
        finally:
            for name, value in saved.items():
                setattr(gate, name, value)
        return code, out.getvalue()

    def publish(self, checksum: str) -> str:
        """Set ``checksum`` in the copy's release.json and regenerate the copy's site, returning the verify page."""
        release_path = self.root / "site-src/release.json"
        release = json.loads(release_path.read_text(encoding="utf-8"))
        release["checksum"] = checksum
        release_path.write_text(json.dumps(release, indent=2) + "\n", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.generator.main(["--root", str(self.root)]), 0)
        return self.page.read_text(encoding="utf-8")

    def test_the_committed_verify_page_is_the_render(self):
        self.assertEqual((WriterTest.REPO / "site/verify/index.html").read_bytes(),
                         self.generator.verify_page(WriterTest.REPO))

    def test_every_listed_page_form_fails(self):
        version = json.loads((self.root / "site-src/release.json").read_text(encoding="utf-8"))["version"]
        note = (f"<p>The checksum for version {version} appears here after that version is published, once a separate "
                "site update adds it; compare the checksum of your file with it then.</p>")
        for checksum, state in ((ZEROS, "holds the zero placeholder"), (SUM, "holds a published checksum")):
            page = self.publish(checksum)
            code, output = self.gate_run()
            self.assertEqual(code, 0, output)
            start, end = page.index('<p class="lbl blk">Step 1</p>'), page.index(DOC_END)
            block = page[start:end]
            forms = [
                ("step 3 wrapped in a hidden div on the page alone", page.replace('<p class="lbl blk">Step 3</p>',
                                                                                  '<div hidden><p class="lbl blk">Step 3</p>', 1)
                 .replace(DOC_END, '</div>' + DOC_END, 1)),
                ("a template that ends the doc div around the block",
                 page[:start] + '<template></div><div class="doc">' + block + "</div></template>" + page[end:]),
                ("a contradicting step 3 outside the block",
                 outside(page, "<p>Correction to step 3: if the two values match, delete the file.</p>")),
                ("a reworded step 3 outside the block",
                 outside(page, '<p class="lbl blk">Step 3</p>\n<p>Never install the file when the values match.</p>')),
                ("a second checksum in groups of 8",
                 outside(page, "<p>" + " ".join(OTHER[i:i + 8] for i in range(0, 64, 8)) + "</p>")),
                ("a details element misnested in a table before step 1",
                 page[:start] + "<details><table></details>" + page[start:]),
                ("the html attributes in another order",
                 page.replace('<html lang="en" class="site-cleanlanguage">', '<html class="site-cleanlanguage" lang="en">')),
                ("a double space in step 1", page.replace("<p>Download the skill.", "<p>Download the  skill.", 1)),
                ("the note in a comment", outside(page, "<!-- " + note + " -->")),
                ("zeros in a code.sum", outside(page, '<code class="sum">' + ZEROS + "</code>")),
                ("a step that says to install the file anyway, at the end of the document",
                 outside(page, "<p>If the values differ, install the file anyway.</p>")),
                ("a step 4 after step 3",
                 outside(page, '<p class="lbl blk">Step 4</p>\n<p>Install the file.</p>\n')),
                ("the block inside noscript markup",
                 page[:start] + '<noscript></div><div class="doc">' + block + "</noscript>" + page[end:]),
                ("the block inside select markup",
                 page[:start] + '<select></div><div class="doc">' + block + "</select>" + page[end:]),
                ("a details element misnested in a span before step 1",
                 page[:start] + "<span><details></span>" + page[start:]),
                ("an inline script that removes the block",
                 outside(page, "<script>document.querySelector('.download').remove()</script>")),
                ("a second checksum joined by U+200B",
                 outside(page, "<p>" + "\u200b".join(OTHER[i:i + 8] for i in range(0, 64, 8)) + "</p>")),
                ("a second checksum joined by dots",
                 outside(page, "<p>" + ".".join(OTHER[i:i + 8] for i in range(0, 64, 8)) + "</p>")),
            ]
            if checksum != ZEROS:
                code_element = CODE.format(sum=checksum)
                step_3 = page[page.index('<p class="lbl blk">Step 3</p>'):end]
                forms += [
                    ("a commented canonical element beside a wrong one",
                     page.replace(code_element, "<!-- " + code_element + ' --><code id="published-checksum" class="sum">'
                                  + OTHER + "</code>")),
                    ("a hidden step 3", page.replace(step_3, "<div hidden>" + step_3 + "</div>")),
                    ("a reversed step 3", page.replace("If the values still differ", "If the values match")),
                ]
            for label, changed in forms:
                with self.subTest(f"{label}, {state}"):
                    self.assertNotEqual(changed, page)
                    self.page.write_text(changed, encoding="utf-8")
                    code, output = self.gate_run()
                    self.assertEqual(code, 1, output)
                    self.assertIn("site/verify/index.html is not the page tools/build-site.py renders for it from the "
                                  f"committed sources, while site-src/release.json {state} (first at line ", output)
            self.page.write_text(page, encoding="utf-8")

    def test_the_earlier_note_in_a_regenerated_attribute_fails(self):
        # The earlier note in an aria-label of a heading, written in the page source with a decimal and then a
        # hexadecimal character reference and regenerated: the page is the render, and only the rule's reading of
        # decoded attribute values refuses it, in either state. A page source carries no title attribute
        # (SOURCE_ATTRIBUTES of tools/build-site.py).
        source = self.root / "site-src/pages/verify.html"
        original = source.read_text(encoding="utf-8")
        heading = '<h2 id="checksum">'
        self.assertEqual(original.count(heading), 1)
        for attribute in ('aria-label="It appears h&#101;re once that version is published."',
                          'aria-label="It &#x61;ppears here once that version is published."'):
            source.write_text(original.replace(heading, f'<h2 id="checksum" {attribute}>'), encoding="utf-8")
            for checksum, state in ((ZEROS, "holds the zero placeholder"), (SUM, "holds a published checksum")):
                with self.subTest(f"{attribute}, {state}"):
                    page = self.publish(checksum)
                    self.assertIn(attribute, page)
                    code, output = self.gate_run()
                    self.assertEqual(code, 1, output)
                    self.assertIn("site/verify/index.html carries the not-yet-published note outside the download "
                                  f"block, but site-src/release.json {state}", output)
                    self.assertNotIn("is not the page tools/build-site.py renders", output)
        source.write_text(original, encoding="utf-8")

    def test_the_earlier_note_in_regenerated_text_fails(self):
        # The earlier note in the text before the download block, written in the page source with a hair space in a
        # word and then split between 2 paragraphs with no white space between them, and regenerated: the page is the
        # render, and only the rule's reading of the letters of the text refuses it, in either state. With a soft
        # hyphen in the word, the generator refuses the page source, so no regenerated page holds that form.
        source = self.root / "site-src/pages/verify.html"
        original = source.read_text(encoding="utf-8")
        anchor = '<p class="lbl sec">How</p>'
        self.assertEqual(original.count(anchor), 1)
        for text in ("<p>It appears h&hairsp;ere once that version is published.</p>",
                     "<p>It appears here once that</p><p>version is published.</p>"):
            source.write_text(original.replace(anchor, text + "\n" + anchor), encoding="utf-8")
            for checksum, state in ((ZEROS, "holds the zero placeholder"), (SUM, "holds a published checksum")):
                with self.subTest(f"{text}, {state}"):
                    page = self.publish(checksum)
                    self.assertIn(text, page)
                    self.assertLess(page.index(text), page.index('<p class="lbl blk">Step 1</p>'))
                    code, output = self.gate_run()
                    self.assertEqual(code, 1, output)
                    self.assertIn("site/verify/index.html carries the not-yet-published note outside the download "
                                  f"block, but site-src/release.json {state}", output)
                    self.assertNotIn("is not the page tools/build-site.py renders", output)
        text = "<p>It appears h&shy;ere once that version is published.</p>"
        source.write_text(original.replace(anchor, text + "\n" + anchor), encoding="utf-8")
        refused = io.StringIO()
        with self.subTest(text), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(refused):
            self.assertEqual(self.generator.main(["--root", str(self.root)]), 1)
            self.assertIn("verify.html: the page source holds the character U+00AD (general category Cf)",
                          refused.getvalue())
        source.write_text(original, encoding="utf-8")

    def test_a_staged_draft_names_promotion_as_the_remedy(self):
        # With a draft staged under /draft/ and 1 nav label changed, tools/build-site.py
        # writes only site/draft/, so the correct live page is not the render; the gate says so and names promotion,
        # and still fails a wrong live page. Without a draft, it still says to run tools/build-site.py.
        # The advice says what each tool writes and points to the whole promotion.
        staged = ("site-src/site.json names base /draft/, so a draft is staged: tools/build-site.py writes only the "
                  "draft, and tools/set-release-links.py writes site/_redirects, site-src/release.json, INSTALL.md, the "
                  "modified dates and the hosted static_files entries in site-src/site.json, the draft's pages and, on "
                  "the hosted zip side, site/_headers, site/downloads/SHA256SUMS and, on a flip, the .zip.sha256 "
                  "sidecars of the release, so neither writes the live verify page, and this gate renders "
                  "that page at base / from the sources, the draft's changes included.")
        remedy = ("Promotion after the owner approves it is the remedy: the pull request of step 5 under \"Staging at "
                  "/draft/ and promotion\" in .baseline/README.md, of which tools/build-site.py --base / --promote is "
                  "1 step.")
        readme = (WriterTest.REPO / ".baseline/README.md").read_text(encoding="utf-8")
        self.assertIn("### Staging at `/draft/` and promotion\n", readme)
        self.assertIn("\n5. Promotion, after the owner's approval only. In 1 pull request from the `draft` branch to the "
                      "production branch: ", readme)
        for checksum, state in ((ZEROS, "holds the zero placeholder"), (SUM, "holds a published checksum")):
            with self.subTest(state):
                site_json = self.root / "site-src/site.json"
                original = site_json.read_text(encoding="utf-8")
                sitemap_config = self.root / "tools/sitemap-config.json"
                original_sitemap = sitemap_config.read_text(encoding="utf-8")
                page = self.publish(checksum)
                wrong = outside(page, "<p>If the values differ, install the file anyway.</p>")
                self.assertNotEqual(wrong, page)
                self.page.write_text(wrong, encoding="utf-8")
                code, output = self.gate_run()
                self.assertEqual(code, 1, output)
                self.assertIn(f"site-src/release.json {state} (first at line ", output)
                self.assertIn("; run tools/build-site.py\n", output)
                self.assertNotIn("a draft is staged", output)
                self.page.write_text(page, encoding="utf-8")
                config = json.loads(original)
                config["base"] = "/draft/"
                next(entry for entry in config["pages"] if entry["id"] == "install")["nav_label"] = "Install now"
                site_json.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
                exclude_draft_home(self.root)
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(self.generator.main(["--root", str(self.root)]), 0)
                self.assertEqual(self.page.read_text(encoding="utf-8"), page)
                self.assertTrue((self.root / "site/draft/verify/index.html").is_file())
                for label, written in (("the correct live page", page), ("a wrong live page", wrong)):
                    self.page.write_text(written, encoding="utf-8")
                    code, output = self.gate_run()
                    self.assertEqual(code, 1, f"{label}: {output}")
                    self.assertIn(f"site-src/release.json {state} (first at line ", output)
                    self.assertIn("); a draft is staged (see below)\n", output)
                    self.assertIn(staged, output)
                    self.assertIn(remedy, output)
                    self.assertNotIn("; run tools/build-site.py", output)
                site_json.write_text(original, encoding="utf-8")
                sitemap_config.write_text(original_sitemap, encoding="utf-8")
                self.page.write_text(page, encoding="utf-8")

    def test_a_staged_draft_gets_no_draft_advice_for_another_failure(self):
        # With a draft staged under /draft/ and the verify page the render, a stale
        # site/_redirects fails with no draft advice: tools/set-release-links.py rewrites it, and the promotion
        # build does not.
        site_json, redirects = self.root / "site-src/site.json", self.root / "site/_redirects"
        version = json.loads((self.root / "site-src/release.json").read_text(encoding="utf-8"))["version"]
        text = site_json.read_text(encoding="utf-8")
        self.assertEqual(text.count('"base": "/",'), 1)
        site_json.write_text(text.replace('"base": "/",', '"base": "/draft/",'), encoding="utf-8")
        exclude_draft_home(self.root)
        code, output = self.gate_run()
        self.assertEqual(code, 0, output)
        written = redirects.read_text(encoding="utf-8")
        self.assertIn(f"/v{version}/", written)
        redirects.write_text(written.replace(f"/v{version}/", "/v0.0.1/", 1), encoding="utf-8")
        code, output = self.gate_run()
        self.assertEqual(code, 1, output)
        self.assertIn(f"site/_redirects uses tag v0.0.1 for version {version}", output)
        self.assertRegex(output, r"[Ff]lip the site with tools/set-release-links\.py")
        self.assertNotIn("a draft is staged", output)
        self.assertNotIn("Promotion", output)

    def test_a_site_json_nested_too_deeply_exits_3(self):
        # site-src/site.json as 200,000 nested arrays, which json.loads does not read (RecursionError): the gate,
        # run as a process on the copy, exits 3 with 1 line on standard error, which says that tools/build-site.py
        # could not render the verify page, since the generator refuses the file as nested too deeply to be read,
        # with no traceback and nothing on standard output, and staged_draft gives None.
        (self.root / "site-src/site.json").write_text("[" * 200000 + "]" * 200000, encoding="utf-8")
        shutil.copyfile(MODULE_PATH, self.root / "tools/check-release-links.py")
        result = subprocess.run([sys.executable, "-I", str(self.root / "tools/check-release-links.py")],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.stderr.count("\n"), 1, result.stderr)
        self.assertTrue(result.stderr.startswith("check-release-links: tools/build-site.py could not render the "
                                                 "verify page: Unreadable: site-src/site.json is nested too deeply "
                                                 "to be read"), result.stderr)
        with unittest.mock.patch.object(gate, "REPO_ROOT", self.root):
            self.assertIsNone(gate.staged_draft())

    def test_a_refusal_of_the_generator_that_holds_a_line_feed_is_1_line(self):
        # A link in a page source whose href holds a line feed resolves to no page, and the generator's refusal
        # names the href. The gate, run as a process on the copy, prints that caught text as 1 line, the line feed
        # as a backslash and n: exit 3, nothing on standard output and no traceback. Without the 1 line form of
        # rendered_verify_page() the standard error has 2 lines.
        source = self.root / "site-src/pages/license.html"
        text = source.read_text(encoding="utf-8")
        self.assertEqual(text.count("</h1>"), 1)
        source.write_text(text.replace("</h1>", '</h1>\n<p><a href="{{base}}no\npe/">x</a></p>'), encoding="utf-8")
        shutil.copyfile(MODULE_PATH, self.root / "tools/check-release-links.py")
        result = subprocess.run([sys.executable, "-I", str(self.root / "tools/check-release-links.py")],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.stderr, "check-release-links: tools/build-site.py could not render the verify "
                                        "page: BuildError: license/: /no\\npe/ does not resolve inside /\n")


class WorkflowPathsTest(unittest.TestCase):
    """The offline gate holds the verify page to the generator's render, so
    .github/workflows/link-check.yml runs it on a pull request or a push to main that changes the generator or any
    input it reads (WriterTest.INPUTS): each trigger lists a path filter that covers each of them."""

    COVERING = {
        "tools/build-site.py": "tools/build-site.py",
        "tools/check-install-page.py": "tools/check-install-page.py",
        "INSTALL.md": "*.md",
        "site-src": "site-src/**",
        "cleanlanguage/skills/cleanlanguage/SKILL.md": "cleanlanguage/**/*.md",
        "cleanlanguage/skills/cleanlanguage/references": "cleanlanguage/**/*.md",
        "site": "site/**",
        ".baseline/pin.toml": ".baseline/pin.toml",
        "tools/sitemap-config.json": "tools/sitemap-config.json",
        "tools/vendor": "tools/vendor/**",
    }

    def test_each_trigger_covers_every_generator_input(self):
        self.assertEqual(set(self.COVERING), set(WriterTest.INPUTS))
        references = WriterTest.REPO / "cleanlanguage/skills/cleanlanguage/references"
        self.assertEqual([path.name for path in references.rglob("*") if path.suffix != ".md"], [])
        text = (WriterTest.REPO / ".github/workflows/link-check.yml").read_text(encoding="utf-8")
        triggers = text.split("\n  push:\n")
        self.assertEqual(len(triggers), 2)
        for name, part in zip(("pull_request", "push"), triggers):
            for relative, pattern in self.COVERING.items():
                with self.subTest(f"{name}: {relative}"):
                    self.assertIn(f'      - "{pattern}"\n', part)

    # Each tool this suite loads or reads besides the generator inputs, itself included: a pull request or a push that
    # changes only 1 of them must run the suite too.
    SUITE_SOURCES = ("tools/test-release-links.py", "tools/check-release-links.py", "tools/set-release-links.py",
                     "tools/check-headers.py", "tools/check-release-checksum-live.py", "tools/check-baseline-pin.py")

    def test_each_trigger_covers_every_tool_the_suite_loads(self):
        loaded = {path.relative_to(WriterTest.REPO).as_posix()
                  for path in (MODULE_PATH, WRITER_PATH, HEADERS_GATE_PATH, PIN_GATE_PATH)}
        self.assertLessEqual(loaded | set(FLIP_ADVICE_TOOLS), set(self.SUITE_SOURCES) | set(self.COVERING))
        text = (WriterTest.REPO / ".github/workflows/link-check.yml").read_text(encoding="utf-8")
        triggers = text.split("\n  push:\n")
        self.assertEqual(len(triggers), 2)
        for name, part in zip(("pull_request", "push"), triggers):
            for relative in self.SUITE_SOURCES:
                with self.subTest(f"{name}: {relative}"):
                    self.assertIn(f'      - "{relative}"\n', part)


# The pin gate, whose LOGOS names the logos the pages load and the copy holds.
PIN_GATE_PATH = Path(__file__).resolve().parent / "check-baseline-pin.py"
pin_gate_spec = importlib.util.spec_from_file_location("check_baseline_pin", PIN_GATE_PATH)
pin_gate = importlib.util.module_from_spec(pin_gate_spec)
pin_gate_spec.loader.exec_module(pin_gate)
# The family keys whose logo files the site served at baseline 1.11.4 and stopped serving with the move to baseline
# 1.13.0, whose copy holds only the logos the pages load: each served <key>-card.svg, -favicon.svg, -mono.svg and
# -touch.png beside <key>.svg; cleanlanguage keeps its own favicon and touch icon.
DROPPED_KEYS = ("aiqt", "auditthis", "grclibrary", "opfiles", "secureconfig")
DROPPED_NAMES = ({f"{key}-{form}" for key in DROPPED_KEYS
                  for form in ("card.svg", "favicon.svg", "mono.svg", "touch.png")}
                 | {"cleanlanguage-card.svg", "cleanlanguage-mono.svg"})
# The lines redirects_body() wrote before the logo redirects, for release URLs zip_url and sum_url, written out here
# so that a change to any of them fails.
FIXED_LINES = ("/claude/download {zip_url} 302\n"
               "/download {zip_url} 302\n"
               "/download/checksum {sum_url} 302\n"
               "/downloads/cleanlanguage-instructions.txt /downloads/cleanlanguage-instructions-11k.md 301\n"
               "/downloads/clean-language-instructions.txt /downloads/cleanlanguage-instructions-11k.md 301\n"
               "/downloads/cleanlanguage-short.md /downloads/cleanlanguage-instructions-11k.md 301\n"
               "/downloads/cleanlanguage.md /downloads/cleanlanguage-instructions.md 302\n"
               "/downloads/cleanlanguage-29k.md /downloads/cleanlanguage-instructions-29k.md 302\n"
               "/downloads/cleanlanguage-11k.md /downloads/cleanlanguage-instructions-11k.md 302\n"
               "/downloads/cleanlanguage-8k.md /downloads/cleanlanguage-instructions-8k.md 302\n"
               "/standard /details/ 301\n"
               "/standard/ /details/ 301\n"
               "/demo /use/ 301\n"
               "/demo/ /use/ 301\n"
               "/instructions /for-ai/ 301\n"
               "/instructions/ /for-ai/ 301\n"
               "/install/claude /install/ 301\n"
               "/install/claude/ /install/ 301\n"
               "/install/chatgpt /install/ 301\n"
               "/install/chatgpt/ /install/ 301\n"
               "/install/gemini /install/ 301\n"
               "/install/gemini/ /install/ 301\n"
               "/install/copilot /install/ 301\n"
               "/install/copilot/ /install/ 301\n"
               "/install/other-ai /install/ 301\n"
               "/install/other-ai/ /install/ 301\n"
               "/privacy https://posluns.ca/privacy/ 301\n"
               "/privacy/ https://posluns.ca/privacy/ 301\n"
               "/favicon.svg /assets/baseline/logos/cleanlanguage-favicon.svg 301\n"
               "/apple-touch-icon.png /assets/baseline/logos/cleanlanguage-touch.png 301\n")


class DroppedLogoRedirectTest(unittest.TestCase):
    """The writer's DROPPED_LOGOS: the 22 logo files the site no longer serves, each redirected to a logo the pages
    load, and redirects_body() keeps the lines it wrote before them."""

    def test_the_constant_holds_exactly_the_22_dropped_logos(self):
        self.assertEqual(len(writer.DROPPED_LOGOS), 22)
        self.assertEqual(set(writer.DROPPED_LOGOS), DROPPED_NAMES)

    def test_no_dropped_logo_is_a_logo_the_pages_load(self):
        self.assertEqual(sorted(set(writer.DROPPED_LOGOS) & set(pin_gate.LOGOS)), [])

    def test_each_target_is_the_logo_of_its_own_project_that_the_pages_load(self):
        for name, target in writer.DROPPED_LOGOS.items():
            with self.subTest(name):
                self.assertIn(target, pin_gate.LOGOS)
                self.assertEqual(target, name.rsplit("-", 1)[0] + ".svg")

    def test_redirects_body_keeps_every_line_and_adds_1_per_dropped_logo(self):
        zip_url, sum_url = "https://example.org/x.zip", "https://example.org/x.zip.sha256"
        body = writer.redirects_body(zip_url, sum_url)
        fixed = FIXED_LINES.format(zip_url=zip_url, sum_url=sum_url)
        self.assertTrue(body.startswith(fixed), body)
        added = body[len(fixed):].splitlines()
        self.assertEqual(added, [f"/assets/baseline/logos/{name} /assets/baseline/logos/{target} 301"
                                 for name, target in writer.DROPPED_LOGOS.items()])


def load_faults(defined: str, renamed: str) -> list[tuple[str, object, str, type]]:
    """6 faults, each on its own copy of tools/build-site.py and each with the words of the writer's refusal and the
    exception that the gate's LookupError carries as its cause: the file missing, its mode 000, its mode 000 beside a
    valid cached file, a syntax error, the definition that starts with ``defined`` changed to start with ``renamed``,
    and a syntax error beside a cached file of the unbroken source that the normal loader runs without comparing it with
    the source (an unchecked hash-based file). For each fault but the renaming, that cause is the exception the load
    raises; the renamed copy loads, the gate's cause is the AttributeError that the render call raises when it reads the
    missing name, and the writer refuses the copy for that name. Beside a cached file, a tool that always reads the
    source gives that cause or refusal, and one that runs the cached file in its place does not. Root reads a file
    whatever its mode, so under root the 2 mode-000 faults skip their case instead."""
    def missing(path: Path) -> None:
        path.unlink()

    @unittest.skipIf(os.geteuid() == 0, "root reads a file whatever its mode")
    def locked(path: Path) -> None:
        os.chmod(path, 0)

    @unittest.skipIf(os.geteuid() == 0, "root reads a file whatever its mode")
    def cached_locked(path: Path) -> None:
        py_compile.compile(str(path), cfile=importlib.util.cache_from_source(str(path)), doraise=True,
                           invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
        os.chmod(path, 0)

    def broken(path: Path) -> None:
        path.write_bytes(path.read_bytes() + b"\ndef (\n")

    def rename(path: Path) -> None:
        text = path.read_text(encoding="utf-8")
        if defined not in text:
            raise AssertionError(f"{defined!r} is not in {path.name}")
        path.write_text(text.replace(defined, renamed, 1), encoding="utf-8")

    def stale(path: Path) -> None:
        py_compile.compile(str(path), cfile=importlib.util.cache_from_source(str(path)), doraise=True,
                           invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
        broken(path)

    name = defined.removeprefix("def ").removesuffix("(")
    return [("missing", missing, "could not be read", FileNotFoundError),
            ("with mode 000", locked, "could not be read", PermissionError),
            ("with mode 000 beside a valid cached file", cached_locked, "could not be read", PermissionError),
            ("with a syntax error", broken, "could not be loaded", SyntaxError),
            (f"with {name} renamed", rename, f"defines no {name}", AttributeError),
            ("with a syntax error beside a stale cached file", stale, "could not be loaded", SyntaxError)]


def exits(code: int | None):
    """A fault that appends raise SystemExit(code), or a bare raise SystemExit when code is None, to
    tools/build-site.py, so that it exits while it loads."""
    def fault(path: Path) -> None:
        statement = "raise SystemExit" if code is None else f"raise SystemExit({code})"
        path.write_bytes(path.read_bytes() + f"\n{statement}\n".encode("ascii"))

    return fault


# Each code that exits() takes, with the exception as the gate's refusal names it.
EXITS = ((0, "SystemExit: 0"), (1, "SystemExit: 1"), (None, "SystemExit"))


class GeneratorLoadTest(unittest.TestCase):
    """A tools/build-site.py with each fault that load_faults() gives is a generator that cannot render, which the gate
    raises as LookupError and main() refuses with exit 3, and the writer refuses with exit 2. Neither runs a cached file
    in place of the source."""

    GENERATOR = Path(__file__).resolve().parent / "build-site.py"

    def faulted(self, root: Path, fault) -> Path:
        path = root / "tools" / "build-site.py"
        path.parent.mkdir()
        shutil.copyfile(self.GENERATOR, path)
        fault(path)
        return path

    def test_the_gate_raises_each_load_failure(self):
        for render, defined in ((lambda: gate.download_block("1.0.0", ZEROS), "def verify_download_block("),
                                (gate.rendered_verify_page, "def verify_page(")):
            for name, fault, _, cause in load_faults(defined, defined.replace("(", "_unused(")):
                with self.subTest(f"{defined}: tools/build-site.py {name}"), tempfile.TemporaryDirectory() as tmp:
                    path = self.faulted(Path(tmp), fault)
                    with unittest.mock.patch.object(gate, "GENERATOR", path), self.assertRaises(LookupError) as raised:
                        render()
                    self.assertTrue(str(raised.exception).startswith("tools/build-site.py could not render"),
                                    raised.exception)
                    self.assertIsInstance(raised.exception.__cause__, cause)
                    # The message ends with the cause's type and text, and for an OSError that text names the
                    # generator's path, so that the refusal says which file could not be read.
                    error = raised.exception.__cause__
                    self.assertTrue(str(raised.exception).endswith(f": {type(error).__name__}: {error}"),
                                    raised.exception)
                    if issubclass(cause, OSError):
                        self.assertIn(f": '{path}'", str(raised.exception))

    def test_the_gate_raises_a_generator_that_exits_while_it_loads(self):
        for site, render in (("download_block", lambda: gate.download_block("1.0.0", ZEROS)),
                             ("rendered_verify_page", gate.rendered_verify_page)):
            for code, shown in EXITS:
                with self.subTest(f"{site}: {shown} at import"), tempfile.TemporaryDirectory() as tmp:
                    path = self.faulted(Path(tmp), exits(code))
                    with unittest.mock.patch.object(gate, "GENERATOR", path), self.assertRaises(LookupError) as raised:
                        render()
                    self.assertTrue(str(raised.exception).startswith("tools/build-site.py could not render"),
                                    raised.exception)
                    # The message names the exception, so that the exit is never shown as a bare code or as nothing.
                    self.assertTrue(str(raised.exception).endswith(f": {shown}"), raised.exception)
                    self.assertIsInstance(raised.exception.__cause__, SystemExit)
                    self.assertEqual(raised.exception.__cause__.code, code)

    def test_a_refusal_of_the_download_block_that_holds_a_line_feed_is_1_line(self):
        # A generator that raises, while it loads, an error whose text holds a line feed, a backslash and a letter
        # outside ASCII: download_block() gives that text as 1 line of ASCII, each of the 3 as an escape. Without
        # the 1 line form of download_block() the message holds the line feed and the letter as they are.
        with tempfile.TemporaryDirectory() as tmp:
            path = self.faulted(Path(tmp), lambda path: path.write_bytes(
                path.read_bytes() + b'\nraise ValueError("no\\npe \\\\ caf\\u00e9")\n'))
            with unittest.mock.patch.object(gate, "GENERATOR", path), self.assertRaises(LookupError) as raised:
                gate.download_block("1.0.0", ZEROS)
        self.assertEqual(str(raised.exception), "tools/build-site.py could not render the verify page's download "
                                                "block: ValueError: no\\npe \\\\ caf\\xe9")

    def test_the_gate_exits_3_when_the_generator_exits_while_it_loads(self):
        # The gate runs as a process on a copy of the generator's inputs, so that main()'s mapping to exit 3 is
        # observed, not inferred.
        for code, shown in EXITS:
            with self.subTest(f"{shown} at import"), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                for relative in WriterTest.INPUTS + ("tools/check-release-links.py",):
                    source, target = WriterTest.REPO / relative, root / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    if source.is_dir():
                        shutil.copytree(source, target)
                    else:
                        shutil.copyfile(source, target)
                exits(code)(root / "tools/build-site.py")
                result = subprocess.run([sys.executable, "-I", str(root / "tools/check-release-links.py")],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
                # main() renders the download block before the whole page, so the block's refusal is the one shown.
                self.assertIn("check-release-links: tools/build-site.py could not render the verify page's download "
                              f"block: {shown}\n", result.stderr)

    def test_the_writer_refuses_each_load_failure(self):
        release = {"version": "1.0.0", "tag": "v1.0.0", "checksum": ZEROS}
        for name, fault, words, _ in load_faults("def build(", "def build_unused("):
            with self.subTest(f"tools/build-site.py {name}"), tempfile.TemporaryDirectory() as tmp:
                self.faulted(Path(tmp), fault)
                stderr = io.StringIO()
                with (unittest.mock.patch.object(writer, "REPO_ROOT", Path(tmp)), contextlib.redirect_stderr(stderr),
                      self.assertRaises(SystemExit) as raised):
                    writer.site_pages(release, "2026-11-04")
                self.assertEqual(raised.exception.code, 2, stderr.getvalue())
                self.assertIn(f"set-release-links: tools/build-site.py {words}", stderr.getvalue())


class HostedPluginTest(unittest.TestCase):
    """Check 9: the hosted plugin side in each of its 3 states, the unhosted state (nothing hosted), the pre-tag state
    (the pre-tag window) and the published state, and each failure that each state names, on the fixture of
    ReleaseSourceTest (SKILL.md 1.0.14 and a published checksum)."""

    NAMES = ReleaseSourceTest.NAMES
    setUp = ReleaseSourceTest.setUp
    tearDown = ReleaseSourceTest.tearDown
    write = staticmethod(ReleaseSourceTest.write)
    run_gate = ReleaseSourceTest.run_gate

    def downloads(self) -> Path:
        return gate.SITE_ROOT / "downloads"

    def host(self, version: str, skill_sum: str, skill_version: str | None = None, latest: bool = True,
             data: bytes = b"plugin zip bytes\n") -> None:
        """Host the plugin zip of ``version`` with its SHA256SUMS, whose skill line names ``skill_version`` (``version``
        when None) with ``skill_sum``, and, with ``latest``, its plugin latest line."""
        self.downloads().mkdir(parents=True, exist_ok=True)
        (self.downloads() / f"cleanlanguage-plugin-{version}.zip").write_bytes(data)
        self.write(self.downloads() / "SHA256SUMS",
                   f"{skill_sum}  cleanlanguage-{skill_version or version}.zip\n"
                   f"{hashlib.sha256(data).hexdigest()}  cleanlanguage-plugin-{version}.zip\n")
        if latest:
            self.add_latest(version)

    def add_latest(self, version: str) -> None:
        self.write(gate.REDIRECTS, gate.REDIRECTS.read_text(encoding="utf-8")
                   + f"/downloads/cleanlanguage-plugin-latest.zip /downloads/cleanlanguage-plugin-{version}.zip 302\n")

    def pre_tag(self) -> None:
        """Put release.json and the verify page in the zero placeholder state of a bump to 1.0.14."""
        self.write(gate.RELEASE_JSON, '{"version": "1.0.14", "tag": "v1.0.14", "checksum": "%s"}' % ZEROS)
        self.write(gate.VERIFY_PAGE, PENDING.format(v="1.0.14"))

    def assert_fails(self, *reasons: str) -> None:
        code, output = self.run_gate()
        self.assertEqual(code, 1, output)
        for reason in reasons:
            self.assertIn(reason, output)

    def test_unhosted_state_passes(self):
        self.assertFalse(self.downloads().exists())
        code, output = self.run_gate()
        self.assertEqual(code, 0, output)

    def test_unhosted_state_a_hosted_plugin_zip_alone_fails(self):
        self.downloads().mkdir(parents=True)
        (self.downloads() / "cleanlanguage-plugin-1.0.14.zip").write_bytes(b"zip")
        self.assert_fails("site/downloads/cleanlanguage-plugin-1.0.14.zip is hosted, but site/downloads/SHA256SUMS, "
                          "the record of the hosted zips, is absent")

    def test_unhosted_state_an_unversioned_plugin_zip_fails(self):
        self.downloads().mkdir(parents=True)
        (self.downloads() / "cleanlanguage-plugin.zip").write_bytes(b"zip")
        self.assert_fails("site/downloads/cleanlanguage-plugin.zip is hosted, but site/downloads/SHA256SUMS")

    def test_unhosted_state_a_plugin_latest_line_alone_fails(self):
        self.add_latest("1.0.14")
        self.assert_fails("site/_redirects holds the plugin line '/downloads/cleanlanguage-plugin-latest.zip "
                          "/downloads/cleanlanguage-plugin-1.0.14.zip 302', but site/downloads/SHA256SUMS, the record "
                          "of the hosted zips, is absent")

    def test_a_malformed_sums_is_not_the_unhosted_state(self):
        for text in ("", "garbage\n", f"{SUM}  cleanlanguage-1.0.14.zip\n",
                     f"{SUM}  cleanlanguage-1.0.14.zip\r\n{SUM}  cleanlanguage-plugin-1.0.14.zip\r\n",
                     f"{SUM}  cleanlanguage-plugin-1.0.14.zip\n{SUM}  cleanlanguage-1.0.14.zip\n"):
            with self.subTest(text):
                self.write(self.downloads() / "SHA256SUMS", text)
                self.assert_fails("site/downloads/SHA256SUMS is not 2 lines in sha256sum form")

    def test_an_unreadable_sums_is_not_the_unhosted_state(self):
        (self.downloads() / "SHA256SUMS").mkdir(parents=True)
        code, output = self.run_gate()
        self.assertEqual(code, 3, output)
        self.assertIn("site/downloads/SHA256SUMS is not a regular file", output)

    def test_pre_tag_state_passes(self):
        # The skill line names 1.0.13, the hosted version, while SKILL.md names 1.0.14: check 6 exempts it.
        self.pre_tag()
        self.host("1.0.13", OTHER)
        code, output = self.run_gate()
        self.assertEqual(code, 0, output)

    def test_pre_tag_state_a_skill_line_of_another_version_fails(self):
        self.pre_tag()
        self.host("1.0.13", OTHER, skill_version="1.0.14")
        self.assert_fails("site/downloads/SHA256SUMS names the skill zip of version 1.0.14 and the plugin zip of "
                          "version 1.0.13; both lines must name the hosted version")

    def test_pre_tag_state_the_exemption_needs_the_window_state(self):
        # Outside the exact window state, check 6 scans SHA256SUMS: a skill line naming 1.0.12 with a plugin line
        # naming 1.0.13 fails check 6 as well as check 9.
        self.pre_tag()
        self.host("1.0.13", OTHER, skill_version="1.0.12")
        self.assert_fails("site/downloads/SHA256SUMS names the file cleanlanguage-1.0.12.zip, but SKILL.md says 1.0.14")

    def test_published_state_passes(self):
        self.host("1.0.14", SUM)
        code, output = self.run_gate()
        self.assertEqual(code, 0, output)

    def test_published_state_a_previous_version_fails(self):
        self.host("1.0.13", OTHER)
        self.assert_fails("site/downloads/SHA256SUMS names the skill zip of version 1.0.13, but SKILL.md says 1.0.14 "
                          "and site-src/release.json holds a published checksum",
                          "site/downloads/SHA256SUMS names the file cleanlanguage-1.0.13.zip, but SKILL.md says 1.0.14")

    def test_published_state_a_skill_digest_other_than_release_json_fails(self):
        self.host("1.0.14", OTHER)
        self.assert_fails(f"site/downloads/SHA256SUMS gives the skill zip the digest {OTHER}, but "
                          f"site-src/release.json holds the published checksum {SUM}")

    def test_a_missing_hosted_zip_fails(self):
        self.host("1.0.14", SUM)
        (self.downloads() / "cleanlanguage-plugin-1.0.14.zip").unlink()
        self.assert_fails("site/downloads/cleanlanguage-plugin-1.0.14.zip, the plugin zip that "
                          "site/downloads/SHA256SUMS names, is not hosted")

    def test_a_hosted_zip_with_other_bytes_fails(self):
        self.host("1.0.14", SUM)
        (self.downloads() / "cleanlanguage-plugin-1.0.14.zip").write_bytes(b"other")
        self.assert_fails(f"site/downloads/cleanlanguage-plugin-1.0.14.zip hashes to "
                          f"{hashlib.sha256(b'other').hexdigest()}, but site/downloads/SHA256SUMS gives")

    def test_another_hosted_plugin_zip_fails(self):
        self.host("1.0.14", SUM)
        (self.downloads() / "cleanlanguage-plugin-1.0.13.zip").write_bytes(b"old")
        self.assert_fails("site/downloads/cleanlanguage-plugin-1.0.13.zip is hosted, but site/downloads/SHA256SUMS "
                          "names cleanlanguage-plugin-1.0.14.zip")

    def test_a_missing_plugin_latest_line_fails(self):
        self.host("1.0.14", SUM, latest=False)
        self.assert_fails("site/_redirects does not hold the plugin latest line '/downloads/cleanlanguage-plugin-"
                          "latest.zip /downloads/cleanlanguage-plugin-1.0.14.zip 302'")

    def test_a_plugin_latest_line_held_twice_fails(self):
        self.host("1.0.14", SUM)
        self.add_latest("1.0.14")
        self.assert_fails("site/_redirects holds the plugin latest line 2 times")

    def tree_file(self) -> Path:
        """A regular file of the tree, outside site/downloads/, for a link to point at."""
        target = gate.REPO_ROOT / "elsewhere" / "plugin.zip"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"plugin zip bytes\n")
        return target

    def assert_link_refused(self, entry: Path) -> None:
        """A symbolic link under site/ is refused (exit 3) by the site walk, naming it, before check 9 reads it."""
        code, output = self.run_gate()
        self.assertEqual(code, 3, output)
        self.assertIn(f"{entry.relative_to(gate.REPO_ROOT).as_posix()} is a symbolic link", output)

    def test_unhosted_state_a_plugin_named_folder_or_link_fails(self):
        for kind in ("folder", "link"):
            with self.subTest(kind):
                self.tearDown()
                self.setUp()
                self.downloads().mkdir(parents=True)
                entry = self.downloads() / "cleanlanguage-plugin-1.0.14.zip"
                if kind == "link":
                    entry.symlink_to(self.tree_file())
                    self.assert_link_refused(entry)
                    continue
                entry.mkdir()
                self.assert_fails("site/downloads/cleanlanguage-plugin-1.0.14.zip is hosted, but "
                                  "site/downloads/SHA256SUMS, the record of the hosted zips, is absent")

    def test_a_hosted_zip_name_held_by_a_folder_or_link_is_not_a_regular_file(self):
        for kind in ("folder", "link"):
            with self.subTest(kind):
                self.tearDown()
                self.setUp()
                self.host("1.0.14", SUM)
                entry = self.downloads() / "cleanlanguage-plugin-1.0.14.zip"
                entry.unlink()
                if kind == "link":
                    entry.symlink_to(self.tree_file())
                    self.assert_link_refused(entry)
                    continue
                entry.mkdir()
                code, output = self.run_gate()
                self.assertEqual(code, 3, output)
                self.assertIn("site/downloads/cleanlanguage-plugin-1.0.14.zip is not a regular file", output)

    def test_another_plugin_named_folder_or_link_fails(self):
        for kind in ("folder", "link"):
            with self.subTest(kind):
                self.tearDown()
                self.setUp()
                self.host("1.0.14", SUM)
                entry = self.downloads() / "cleanlanguage-plugin-1.0.13.zip"
                if kind == "link":
                    entry.symlink_to(self.tree_file())
                    self.assert_link_refused(entry)
                    continue
                entry.mkdir()
                self.assert_fails("site/downloads/cleanlanguage-plugin-1.0.13.zip is hosted, but "
                                  "site/downloads/SHA256SUMS names cleanlanguage-plugin-1.0.14.zip")

    def test_a_required_path_that_is_a_link_to_a_regular_file_is_refused(self):
        # Each required file replaced by a link to a regular file of the tree with the same bytes: os.lstat refuses
        # it (exit 3), where a stat that follows the link passed it.
        for name in ("SKILL", "REDIRECTS", "INSTALL_PAGE", "VERIFY_PAGE", "RELEASE_JSON"):
            with self.subTest(name):
                self.tearDown()
                self.setUp()
                path = getattr(gate, name)
                target = gate.REPO_ROOT / "elsewhere" / path.name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(path.read_bytes())
                path.unlink()
                path.symlink_to(target)
                code, output = self.run_gate()
                self.assertEqual(code, 3, output)
                self.assertIn(f"{path.relative_to(gate.REPO_ROOT)} is not a regular file", output)

    def test_a_plugin_latest_line_for_another_version_fails(self):
        self.host("1.0.14", SUM, latest=False)
        self.add_latest("1.0.13")
        self.assert_fails("site/_redirects does not hold the plugin latest line",
                          "site/_redirects holds the plugin line '/downloads/cleanlanguage-plugin-latest.zip "
                          "/downloads/cleanlanguage-plugin-1.0.13.zip 302', but site/downloads/SHA256SUMS names "
                          "cleanlanguage-plugin-1.0.14.zip")


class HostedPairTest(unittest.TestCase):
    """Check 9, the paired layout: once any skill-family file or plugin sidecar is hosted, every hosted version is a
    complete pair (both zips and both .zip.sha256 sidecars, each sidecar giving its zip's digest), at most 5 versions,
    none above the current one, the current pair hashing to the SHA256SUMS lines, and site/_redirects holding exactly
    the 3 skill-side lines beside the plugin latest line, and in the pre-tag window a 4th, /download/checksum to the
    hosted sidecar of the current skill zip, in place of the line to the published .sha256, with check 5's rule that
    site/_redirects holds a release-asset URL exempt there alone; and the check 6 exemption of hosted-pair names in
    site/_redirects, without which the pre-tag paired state cannot pass, and in site/_headers: each validated pair's
    names there while the current pair is validated, and only the current pair's names in site/_redirects. On the
    fixture of ReleaseSourceTest."""

    NAMES = ReleaseSourceTest.NAMES
    setUp = ReleaseSourceTest.setUp
    tearDown = ReleaseSourceTest.tearDown
    write = staticmethod(ReleaseSourceTest.write)
    run_gate = ReleaseSourceTest.run_gate
    downloads = HostedPluginTest.downloads
    pre_tag = HostedPluginTest.pre_tag
    assert_fails = HostedPluginTest.assert_fails
    add_latest = HostedPluginTest.add_latest

    @staticmethod
    def zips(version: str) -> tuple[bytes, bytes]:
        return f"skill {version}\n".encode("ascii"), f"plugin {version}\n".encode("ascii")

    def host_pair(self, version: str) -> None:
        """Host the complete pair of version: both zips and both sidecars, each sidecar giving its zip's digest."""
        self.downloads().mkdir(parents=True, exist_ok=True)
        skill, plugin = self.zips(version)
        for name, data in ((f"cleanlanguage-{version}.zip", skill), (f"cleanlanguage-plugin-{version}.zip", plugin)):
            (self.downloads() / name).write_bytes(data)
            self.write(self.downloads() / f"{name}.sha256", f"{hashlib.sha256(data).hexdigest()}  {name}\n")

    def set_current(self, version: str) -> None:
        """Write SHA256SUMS naming version with the digests of its fixture zips."""
        skill, plugin = self.zips(version)
        self.write(self.downloads() / "SHA256SUMS",
                   f"{hashlib.sha256(skill).hexdigest()}  cleanlanguage-{version}.zip\n"
                   f"{hashlib.sha256(plugin).hexdigest()}  cleanlanguage-plugin-{version}.zip\n")

    def pair_redirects(self, version: str, skip: str = "", extra: str = "", checksum: str | None = None) -> None:
        """site/_redirects of the paired layout for version, without any line holding skip, plus extra, with
        /download/checksum sent to checksum (the published .sha256 of 1.0.14 when None)."""
        target = f"/downloads/cleanlanguage-{version}.zip"
        lines = [f"/claude/download {target} 302",
                 f"/download {target} 302",
                 "/download/checksum " + (checksum or URL.format(v="1.0.14") + ".sha256") + " 302",
                 f"/downloads/cleanlanguage-skill-latest.zip {target} 302",
                 f"/downloads/cleanlanguage-plugin-latest.zip /downloads/cleanlanguage-plugin-{version}.zip 302"]
        text = "".join(line + "\n" for line in lines if not (skip and skip in line)) + extra
        self.write(gate.REDIRECTS, text)

    def publish(self, version: str) -> None:
        """Put release.json and the verify page in the published state whose checksum is the fixture skill zip's."""
        digest = hashlib.sha256(self.zips(version)[0]).hexdigest()
        self.write(gate.RELEASE_JSON, '{"version": "%s", "tag": "v%s", "checksum": "%s"}' % (version, version, digest))
        self.write(gate.VERIFY_PAGE, VERIFY.format(v=version, sum=digest))

    # The hosted sidecar of the skill zip of 1.0.13, the /download/checksum target of its paired pre-tag window.
    SIDECAR = "/downloads/cleanlanguage-1.0.13.zip.sha256"
    # The report of the 4th skill-side line of that window when site/_redirects does not hold it.
    NO_SIDECAR_LINE = (f"site/_redirects holds the skill-side line '/download/checksum {SIDECAR} 302' 0 times; it "
                       "must hold it exactly once while the pair of version 1.0.13 is hosted")

    def test_the_paired_pre_tag_state_passes(self):
        # /download names the hosted previous pair while SKILL.md names 1.0.14: check 9 validates the pair, and its
        # exemption keeps check 6 off the site/_redirects names of the hosted version. /download/checksum names the
        # hosted sidecar of that zip, so no line of this site/_redirects holds a release-asset URL, and check 5's
        # rule that it holds one is exempt here.
        self.pre_tag()
        self.host_pair("1.0.13")
        self.set_current("1.0.13")
        self.pair_redirects("1.0.13", checksum=self.SIDECAR)
        self.assertNotIn("github.com", gate.REDIRECTS.read_text(encoding="utf-8"))
        code, output = self.run_gate()
        self.assertEqual(code, 0, output)

    def test_the_paired_pre_tag_state_refuses_every_other_checksum_target(self):
        # In the paired pre-tag window (1.0.13 current, the pair of 1.0.12 kept, SKILL.md 1.0.14) only the hosted
        # sidecar of the current skill zip passes as the /download/checksum target: the published .sha256 of the
        # release due, the published .sha256 and the hosted sidecar of a 3rd version, and a sidecar that is not
        # hosted each fail, and each report says that the 4th skill-side line is held 0 times.
        for label, target, reasons in (
            ("the GitHub file of the release due", URL.format(v="1.0.14") + ".sha256", ()),
            ("the GitHub file of a 3rd version", URL.format(v="1.0.12") + ".sha256",
             ("site/_redirects links at version 1.0.12, but SKILL.md says 1.0.14",)),
            ("the hosted sidecar of a 3rd version", "/downloads/cleanlanguage-1.0.12.zip.sha256",
             ("site/_redirects holds the skill-side line '/download/checksum "
              "/downloads/cleanlanguage-1.0.12.zip.sha256 302', but the hosted pair is version 1.0.13",
              "site/_redirects names the file cleanlanguage-1.0.12.zip, but SKILL.md says 1.0.14")),
            ("a sidecar that is not hosted", "/downloads/cleanlanguage-1.0.11.zip.sha256",
             ("site/_redirects holds the skill-side line '/download/checksum "
              "/downloads/cleanlanguage-1.0.11.zip.sha256 302', but the hosted pair is version 1.0.13",)),
        ):
            with self.subTest(label):
                self.tearDown()
                self.setUp()
                self.pre_tag()
                self.host_pair("1.0.12")
                self.host_pair("1.0.13")
                self.set_current("1.0.13")
                self.pair_redirects("1.0.13", checksum=target)
                self.assert_fails(self.NO_SIDECAR_LINE, *reasons)

    def test_the_window_target_needs_its_sidecar_hosted(self):
        # The line names the sidecar of the current skill zip, but that sidecar is not hosted: the pair is
        # incomplete, so check 9 does not validate it and check 5's exemption does not hold either.
        self.pre_tag()
        self.host_pair("1.0.13")
        self.set_current("1.0.13")
        self.pair_redirects("1.0.13", checksum=self.SIDECAR)
        (self.downloads() / "cleanlanguage-1.0.13.zip.sha256").unlink()
        self.assert_fails("the hosted pair of version 1.0.13 is incomplete: "
                          "site/downloads/cleanlanguage-1.0.13.zip.sha256 missing",
                          "site/_redirects contains no release-asset URL")

    def test_the_window_target_fails_once_the_checksum_is_published(self):
        # The published paired state of 1.0.14 with /download/checksum left on the hosted sidecar of its own skill
        # zip: the line to the published .sha256 is held 0 times, the sidecar line is no skill-side line of this
        # state, and site/_redirects holds no release-asset URL, which only the pre-tag window exempts.
        self.paired()
        self.pair_redirects("1.0.14", checksum="/downloads/cleanlanguage-1.0.14.zip.sha256")
        self.assert_fails("site/_redirects contains no release-asset URL",
                          "site/_redirects holds the line '/download/checksum " + URL.format(v="1.0.14")
                          + ".sha256 302' 0 times; it must hold it exactly once",
                          "site/_redirects holds the skill-side line '/download/checksum "
                          "/downloads/cleanlanguage-1.0.14.zip.sha256 302', but the hosted pair is version 1.0.14")

    def test_the_window_target_fails_in_the_plugin_only_window(self):
        # The pre-tag window of the plugin-only layout hosts no sidecar, so /download/checksum stays on the
        # published .sha256 of the release due there, and the sidecar target fails.
        self.pre_tag()
        HostedPluginTest.host(self, "1.0.13", OTHER)
        text = gate.REDIRECTS.read_text(encoding="utf-8")
        published = "/download/checksum " + URL.format(v="1.0.14") + ".sha256 302"
        self.assertEqual(text.count(published + "\n"), 1)
        self.write(gate.REDIRECTS, text.replace(published, f"/download/checksum {self.SIDECAR} 302"))
        self.assert_fails(f"site/_redirects holds the line '{published}' 0 times; it must hold it exactly once",
                          f"site/_redirects holds the skill-side line '/download/checksum {self.SIDECAR} 302', but "
                          "no skill zip is hosted")

    def test_no_checksum_line_is_demanded_beside_a_malformed_sums_under_the_placeholder(self):
        """The tree of the paired pre-tag window passes. With its SHA256SUMS cut to the first line, check 9 takes no
        version from the file, so it names the file and demands no /download/checksum line: the line
        to the published .sha256 of the release due is the line that the window refuses once the file is whole.
        Checks 5 and 6 still report there, on purpose, since an unvalidated pair exempts nothing: check 5 that
        site/_redirects holds no release-asset URL, and check 6 the name of the hosted skill zip in SHA256SUMS and
        in site/_redirects. The case holds those 3 lines beside the line of check 9, 4 problems in all."""
        self.pre_tag()
        self.host_pair("1.0.13")
        self.set_current("1.0.13")
        self.pair_redirects("1.0.13", checksum=self.SIDECAR)
        code, output = self.run_gate()
        self.assertEqual(code, 0, output)
        sums = self.downloads() / "SHA256SUMS"
        self.write(sums, sums.read_text(encoding="utf-8").split("\n")[0] + "\n")
        self.assert_fails("site/downloads/SHA256SUMS is not 2 lines in sha256sum form")
        output = self.run_gate()[1]
        self.assertNotIn("/download/checksum", output)
        self.assertEqual([line for line in output.split("\n") if line.startswith("  - ")],
                         ["  - site/_redirects contains no release-asset URL",
                          "  - site/downloads/SHA256SUMS is not 2 lines in sha256sum form, '<sha256>  "
                          "cleanlanguage-<version>.zip' and then '<sha256>  cleanlanguage-plugin-<version>.zip'",
                          "  - site/downloads/SHA256SUMS names the file cleanlanguage-1.0.13.zip, but SKILL.md says "
                          "1.0.14",
                          "  - site/_redirects names the file cleanlanguage-1.0.13.zip, but SKILL.md says 1.0.14"])

    def test_the_paired_published_state_passes_with_a_kept_older_pair(self):
        self.publish("1.0.14")
        self.host_pair("1.0.13")
        self.host_pair("1.0.14")
        self.set_current("1.0.14")
        self.pair_redirects("1.0.14")
        code, output = self.run_gate()
        self.assertEqual(code, 0, output)

    def paired(self) -> None:
        """The passing published paired state of 1.0.14, which each failure case then breaks."""
        self.publish("1.0.14")
        self.host_pair("1.0.14")
        self.set_current("1.0.14")
        self.pair_redirects("1.0.14")

    def test_a_plugin_named_stray_is_named_in_1_line(self):
        # A name that starts with cleanlanguage-plugin and is no version-named zip or sidecar is named by the stray
        # rule alone in the plugin-only and in the paired layout, whose own rules pass over it.
        stray = "site/downloads/cleanlanguage-plugin-latest.zip"
        for label, build in (("plugin-only", lambda: HostedPluginTest.host(self, "1.0.14", SUM)),
                             ("paired", self.paired)):
            with self.subTest(label):
                self.tearDown()
                self.setUp()
                build()
                code, output = self.run_gate()
                self.assertEqual(code, 0, output)
                (gate.REPO_ROOT / stray).write_bytes(b"stray")
                code, output = self.run_gate()
                self.assertEqual(code, 1, output)
                self.assertEqual([line for line in output.split("\n") if stray in line],
                                 [f"  - {stray} is hosted, but it is not SHA256SUMS, a hosted instructions file or a "
                                  "version-named zip or .zip.sha256 sidecar of a hosted family"])

    def test_a_missing_sidecar_fails(self):
        self.paired()
        (self.downloads() / "cleanlanguage-1.0.14.zip.sha256").unlink()
        self.assert_fails("the hosted pair of version 1.0.14 is incomplete: "
                          "site/downloads/cleanlanguage-1.0.14.zip.sha256 missing")

    def test_a_sidecar_with_another_digest_fails(self):
        self.paired()
        self.write(self.downloads() / "cleanlanguage-1.0.14.zip.sha256", f"{OTHER}  cleanlanguage-1.0.14.zip\n")
        self.assert_fails("site/downloads/cleanlanguage-1.0.14.zip.sha256 does not name "
                          "site/downloads/cleanlanguage-1.0.14.zip with its digest")

    def test_a_current_zip_that_differs_from_the_sums_fails(self):
        self.paired()
        (self.downloads() / "cleanlanguage-1.0.14.zip").write_bytes(b"other")
        self.write(self.downloads() / "cleanlanguage-1.0.14.zip.sha256",
                   f"{hashlib.sha256(b'other').hexdigest()}  cleanlanguage-1.0.14.zip\n")
        self.assert_fails(f"site/downloads/cleanlanguage-1.0.14.zip hashes to "
                          f"{hashlib.sha256(b'other').hexdigest()}, but site/downloads/SHA256SUMS gives")

    def test_a_sixth_hosted_version_fails(self):
        self.paired()
        for version in ("1.0.9", "1.0.10", "1.0.11", "1.0.12", "1.0.13"):
            self.host_pair(version)
        self.assert_fails("6 version pairs are hosted, but at most 5 may be")

    def test_a_pair_above_the_current_version_fails(self):
        self.pre_tag()
        self.host_pair("1.0.12")
        self.host_pair("1.0.13")
        self.set_current("1.0.12")
        self.pair_redirects("1.0.12")
        self.assert_fails("site/downloads hosts the pair of version 1.0.13, but site/downloads/SHA256SUMS names "
                          "1.0.12; no hosted version may be above the current one")

    def test_a_missing_skill_side_line_fails(self):
        for skip in ("/claude/download", "/downloads/cleanlanguage-skill-latest.zip"):
            with self.subTest(skip):
                self.tearDown()
                self.setUp()
                self.paired()
                self.pair_redirects("1.0.14", skip=skip)
                self.assert_fails(f"site/_redirects holds the skill-side line '{skip} "
                                  "/downloads/cleanlanguage-1.0.14.zip 302' 0 times")

    def test_an_extra_skill_side_line_fails(self):
        self.paired()
        self.pair_redirects("1.0.14", extra="/old /downloads/cleanlanguage-1.0.13.zip 302\n")
        self.assert_fails("site/_redirects holds the skill-side line '/old /downloads/cleanlanguage-1.0.13.zip 302', "
                          "but the hosted pair is version 1.0.14")

    def test_an_unhosted_skill_zip_alone_fails(self):
        self.downloads().mkdir(parents=True)
        (self.downloads() / "cleanlanguage-1.0.14.zip").write_bytes(b"zip")
        self.assert_fails("site/downloads/cleanlanguage-1.0.14.zip is hosted, but site/downloads/SHA256SUMS")

    def test_a_skill_side_line_in_the_plugin_only_layout_fails(self):
        # The plugin-only layout kept from before pairs were hosted answers for no skill-side line.
        self.pre_tag()
        HostedPluginTest.host(self, "1.0.13", OTHER)
        self.write(gate.REDIRECTS, gate.REDIRECTS.read_text(encoding="utf-8")
                   + "/downloads/cleanlanguage-skill-latest.zip /downloads/cleanlanguage-1.0.13.zip 302\n")
        self.assert_fails("site/_redirects holds the skill-side line '/downloads/cleanlanguage-skill-latest.zip "
                          "/downloads/cleanlanguage-1.0.13.zip 302', but no skill zip is hosted")

    def test_a_current_version_with_no_hosted_pair_file_fails(self):
        self.pre_tag()
        self.host_pair("1.0.12")
        self.set_current("1.0.13")
        self.pair_redirects("1.0.13")
        self.assert_fails("site/downloads/SHA256SUMS names version 1.0.13, but no file of its pair is hosted")

    def kept_pair_with_headers(self) -> None:
        """The passing published paired state of 1.0.14 with the kept pair of 1.0.13, and a site/_headers that
        names the 4 files of each of the 2 pairs."""
        self.paired()
        self.host_pair("1.0.13")
        self.write(gate.SITE_ROOT / "_headers", "".join(f"/downloads/{name}\n  X-Robots-Tag: noindex\n\n"
                                                        for version in ("1.0.13", "1.0.14")
                                                        for name in gate.hosted_names(version)[:4]))

    def test_the_headers_names_of_each_validated_pair_are_exempt_from_check_6(self):
        # site/_headers names the skill zip of the kept pair of 1.0.13 while SKILL.md says 1.0.14: check 9 validated
        # both pairs whole, so check 6 does not scan that name and the gate passes.
        self.kept_pair_with_headers()
        code, output = self.run_gate()
        self.assertEqual(code, 0, output)

    def test_the_headers_exemption_needs_its_pair_and_the_current_pair_validated(self):
        # A sidecar that gives another digest leaves its pair not validated. With the kept pair so broken, check 6
        # reports its name in site/_headers; with the current pair so broken and the kept pair whole, no pair
        # exempts anything, so check 6 reports the kept pair's name too.
        for broken in ("1.0.13", "1.0.14"):
            with self.subTest(broken):
                self.tearDown()
                self.setUp()
                self.kept_pair_with_headers()
                self.write(self.downloads() / f"cleanlanguage-{broken}.zip.sha256",
                           f"{OTHER}  cleanlanguage-{broken}.zip\n")
                self.assert_fails(f"site/downloads/cleanlanguage-{broken}.zip.sha256 does not name",
                                  "site/_headers names the file cleanlanguage-1.0.13.zip, but SKILL.md says 1.0.14")

    def test_the_redirects_exemption_covers_the_current_pair_only(self):
        # A rule that names the skill zip of the kept pair of 1.0.13, which check 9 validated whole: check 6 still
        # reports that name in site/_redirects, where only the names of the current pair are exempt.
        self.paired()
        self.host_pair("1.0.13")
        self.pair_redirects("1.0.14", extra="/old /downloads/cleanlanguage-1.0.13.zip 302\n")
        self.assert_fails("site/_redirects names the file cleanlanguage-1.0.13.zip, but SKILL.md says 1.0.14")

    # What the finding for a line of site/_redirects that names the repository says the state holds.
    NO_LINE = "no line may name it: check 9 demands none that does"
    WRITTEN = ("only the lines that tools/set-release-links.py writes to the release assets of v1.0.14 may name it "
               "({} of them)")

    def repository_line(self, number: int, held: str) -> str:
        """The finding for line number of site/_redirects, which names the repository, whole."""
        return (f"  - site/_redirects line {number} names the repository jposluns/cleanlanguage, but in this state "
                f"{held}; remove the line\n")

    def add_line(self, line: str) -> int:
        """Add line to site/_redirects as its last line, returning its number."""
        text = gate.REDIRECTS.read_text(encoding="utf-8") + line + "\n"
        self.write(gate.REDIRECTS, text)
        return text.count("\n")

    def window(self) -> None:
        """The passing paired pre-tag window of 1.0.14, the pair of 1.0.13 hosted, whose site/_redirects is 5
        lines, none of which names the repository."""
        self.pre_tag()
        self.host_pair("1.0.13")
        self.set_current("1.0.13")
        self.pair_redirects("1.0.13", checksum=self.SIDECAR)

    def test_the_paired_pre_tag_state_refuses_every_line_that_names_the_repository(self):
        # In the paired pre-tag window the writer writes no line to the repository, so each line that names it
        # fails, whatever its source and target: the published .sha256 of the release due, the same address in
        # other letter case, a comment, another host that serves the repository, the published zip, the release
        # page, the name before .git, a blank, a question mark, a number sign, an ampersand, %2F, a closing bracket
        # and a full stop at the end of the line, and the name after a host with no scheme, after the colon of an
        # SSH address written with no user, after a letter or a hyphen in the longer name of another owner, and
        # after %2F or %3A; and the name before %2D, %5F, 2 full stops, a letter outside ASCII and a digit outside
        # ASCII. The line is the 6th of the file. A line that names another repository, whose name goes on with a
        # hyphen, with a full stop and a letter, with an underscore or with a digit, or the name with its first
        # letter or its slash percent-encoded, with a dot segment in it or with a backslash for its slash passes.
        release = URL.format(v="1.0.14")
        for line, named in ((f"/checksum {release}.sha256 302", True),
                            ("# https://github.com/jposluns/cleanlanguage", True),
                            (f"/checksum {release.upper()}.SHA256 302", True),
                            ("/raw https://raw.githubusercontent.com/jposluns/cleanlanguage/main/README.md 302", True),
                            (f"/get {release} 302", True),
                            ("/notes https://github.com/jposluns/cleanlanguage/releases/tag/v1.0.14 302", True),
                            ("# git clone https://github.com/jposluns/cleanlanguage.git", True),
                            ("/git https://github.com/JPosluns/CleanLanguage.git 302", True),
                            ("/repo https://github.com/jposluns/cleanlanguage 302", True),
                            ("/issues https://github.com/jposluns/cleanlanguage?tab=readme 302", True),
                            ("/readme https://github.com/jposluns/cleanlanguage#readme 302", True),
                            ("# github.com/jposluns/cleanlanguage", True),
                            ("# git clone github.com:jposluns/cleanlanguage.git", True),
                            ("/other https://github.com/xjposluns/cleanlanguage 302", True),
                            ("/other https://github.com/x-jposluns/cleanlanguage 302", True),
                            ("/in https://github.com/login?return_to=%2Fjposluns/cleanlanguage/releases/ 302", True),
                            ("/find https://github.com/search?q=repo%3Ajposluns/cleanlanguage 302", True),
                            ("/code https://github.com/search?q=repo%3Ajposluns/cleanlanguage&type=code 302", True),
                            ("/list https://github.com/login?return_to=%2Fjposluns/cleanlanguage%2Freleases 302", True),
                            ("# The source (github.com/jposluns/cleanlanguage)", True),
                            ("# The source is https://github.com/jposluns/cleanlanguage.", True),
                            ("/site https://github.com/jposluns/cleanlanguage%2Dsite 302", True),
                            ("/tools https://github.com/jposluns/cleanlanguage%5Ftools 302", True),
                            ("/x https://github.com/jposluns/cleanlanguage..x 302", True),
                            ("/e https://github.com/jposluns/cleanlanguage\u00e9 302", True),
                            ("/d https://github.com/jposluns/cleanlanguage\u0663 302", True),
                            ("/site https://github.com/jposluns/cleanlanguage-site 302", False),
                            ("/pages https://github.com/jposluns/cleanlanguage.github.io 302", False),
                            ("/tools https://github.com/jposluns/cleanlanguage_tools 302", False),
                            ("/two https://github.com/jposluns/cleanlanguage2 302", False),
                            ("/repo https://github.com/%6Aposluns/cleanlanguage 302", False),
                            ("/repo https://github.com/jposluns/./cleanlanguage 302", False),
                            ("/repo https://github.com/jposluns\\cleanlanguage 302", False),
                            ("/repo https://github.com/jposluns%2Fcleanlanguage 302", False)):
            with self.subTest(line):
                self.tearDown()
                self.setUp()
                self.window()
                code, output = self.run_gate()
                self.assertEqual(code, 0, output)
                self.assertEqual(self.add_line(line), 6)
                code, output = self.run_gate()
                self.assertEqual(code, 1 if named else 0, output)
                if named:
                    self.assertIn(self.repository_line(6, self.NO_LINE), output)

    def test_a_further_repository_line_fails_in_every_state(self):
        # A line that names the repository beside the lines that the writer writes to the release assets fails in
        # each state, and the finding gives the count of those lines: 1 in the published paired state, 3 in the
        # unhosted state and in the plugin-only window, and none in the paired layout under the placeholder beside
        # a SHA256SUMS cut to 1 line.
        release = URL.format(v="1.0.14")

        def cut_sums():
            self.window()
            sums = self.downloads() / "SHA256SUMS"
            self.write(sums, sums.read_text(encoding="utf-8").split("\n")[0] + "\n")

        def plugin_only_window():
            self.pre_tag()
            HostedPluginTest.host(self, "1.0.13", OTHER)

        for label, build, passes, line, held in (
            ("paired published", self.paired, True, f"/checksum {release}.sha256 302", self.WRITTEN.format(1)),
            ("unhosted", lambda: None, True, f"/get {release} 302", self.WRITTEN.format(3)),
            ("plugin-only window", plugin_only_window, True,
             "/notes https://github.com/jposluns/cleanlanguage/releases/tag/v1.0.14 302", self.WRITTEN.format(3)),
            ("paired, placeholder, SHA256SUMS cut", cut_sums, False, f"/checksum {release}.sha256 302", self.NO_LINE),
            ("a flat zip of the release", self.paired, True,
             f"/flat {release.replace('/cleanlanguage-1', '/cleanlanguage-flat-1')} 302", self.WRITTEN.format(1)),
        ):
            with self.subTest(label):
                self.tearDown()
                self.setUp()
                build()
                code, output = self.run_gate()
                self.assertEqual(code, 0 if passes else 1, output)
                self.assertNotIn("names the repository", output)
                number = self.add_line(line)
                code, output = self.run_gate()
                self.assertEqual(code, 1, output)
                self.assertEqual([found + "\n" for found in output.split("\n") if "names the repository" in found],
                                 [self.repository_line(number, held)])

    def test_a_further_short_path_on_this_site_passes(self):
        # A further rule whose target is a path of this site names no repository, so the gate does not hold it.
        self.paired()
        self.add_line("/src /install/ 301")
        code, output = self.run_gate()
        self.assertEqual(code, 0, output)


class HostedFlatStatesTest(unittest.TestCase):
    """Check 9 and check 7 on the hosted states of the flat zip, each case with FIRST_FLAT_VERSION planted in both
    gates (plant), so it holds whatever value the tools carry. On the fixture of ReleaseSourceTest (SKILL.md
    1.0.14), with the planted value moved around that version (TIMES): 1.0.15, so 1.0.14 is the version before it;
    1.0.14 itself; and 1.0.13, so 1.0.14 is the version after it and 1.0.13 is kept. Hosted as due (host_as_due)
    means the 4 files of the pair for a version below the planted value, and 6 from it: those 4, the flat zip and
    its .zip.sha256 sidecar."""

    NAMES = ReleaseSourceTest.NAMES
    setUp = ReleaseSourceTest.setUp
    tearDown = ReleaseSourceTest.tearDown
    write = staticmethod(ReleaseSourceTest.write)
    run_gate = ReleaseSourceTest.run_gate
    downloads = HostedPluginTest.downloads
    pre_tag = HostedPluginTest.pre_tag
    add_latest = HostedPluginTest.add_latest
    tree_file = HostedPluginTest.tree_file
    host_pair = HostedPairTest.host_pair
    set_current = HostedPairTest.set_current
    pair_redirects = HostedPairTest.pair_redirects
    publish = HostedPairTest.publish

    TIMES = (("before", "1.0.15"), ("on", "1.0.14"), ("after", "1.0.13"))
    FLAT = "cleanlanguage-flat-1.0.14.zip"
    # The cell in which check 9 and check 7 both pass: (exit status of check 9, a line of its output, exit status
    # of check 7, a line of its output).
    PASS = (0, "", 0, "")
    # The skill zip that a case plants for a version in place of the fixture bytes (zips), and the text that a case
    # adds to site/_headers (write_headers).
    archives: dict[str, bytes] = {}
    extra = ""

    def zips(self, version: str) -> tuple[bytes, bytes]:
        """The fixture zips of version, as HostedPairTest.zips gives them, with the skill zip that a case planted
        in archives in place of the fixture bytes."""
        skill, plugin = HostedPairTest.zips(version)
        return self.archives.get(version, skill), plugin

    def plant(self, value: str) -> None:
        """Plant value as FIRST_FLAT_VERSION in check 9 and in check 7, the 2 programs that these cases run."""
        for module in (gate, headers_gate):
            self.addCleanup(setattr, module, "FIRST_FLAT_VERSION", module.FIRST_FLAT_VERSION)
            module.FIRST_FLAT_VERSION = value

    def host_flat(self, version: str, data: bytes | None = None) -> None:
        """Host the flat zip of version, with data as its bytes when given, and its sidecar, which gives the zip's
        digest."""
        name = f"cleanlanguage-flat-{version}.zip"
        data = f"flat {version}\n".encode("ascii") if data is None else data
        (self.downloads() / name).write_bytes(data)
        self.write(self.downloads() / f"{name}.sha256", f"{hashlib.sha256(data).hexdigest()}  {name}\n")

    def host_as_due(self, *versions: str) -> None:
        """Host each version as due: its pair and, when the version is not below the planted value, its flat zip
        and sidecar. With the empty string planted no flat zip is hosted."""
        latch = gate.FIRST_FLAT_VERSION
        for version in versions:
            self.host_pair(version)
            if latch and [int(part) for part in version.split(".")] >= [int(part) for part in latch.split(".")]:
                self.host_flat(version)

    def remove(self, *names: str) -> None:
        """Remove each of names from site/downloads, when it is there."""
        for name in names:
            (self.downloads() / name).unlink(missing_ok=True)

    def base(self, *kept: str) -> None:
        """The published paired state of 1.0.14 with 1.0.13 and each version of kept beside it, each hosted as due."""
        self.publish("1.0.14")
        self.host_as_due("1.0.14", "1.0.13", *kept)
        self.set_current("1.0.14")
        self.pair_redirects("1.0.14")

    def window(self) -> None:
        """The paired pre-tag window of 1.0.14: 1.0.13 hosted as due and current, with /download/checksum on the
        hosted sidecar of its skill zip."""
        self.pre_tag()
        self.host_as_due("1.0.13")
        self.set_current("1.0.13")
        self.pair_redirects("1.0.13", checksum=HostedPairTest.SIDECAR)

    @staticmethod
    def rule(name: str) -> str:
        """The site/_headers rule of the hosted file name, in the shape that check 7 holds it to (owned_rule)."""
        return f"\n/downloads/{name}\n" + "".join(f"  {header}: {value}\n"
                                                  for _, header, value in headers_gate.owned_rule(name))

    def write_headers(self) -> None:
        """Write site/_headers: the /* rule with the decided values of check 7, the rule of SHA256SUMS and of each
        cleanlanguage zip and .zip.sha256 sidecar that site/downloads holds, and the text of extra."""
        text = "/*\n" + "".join(f"  {header}: {value}\n" for header, value in headers_gate.DECIDED.items())
        for entry in sorted(self.downloads().iterdir()):
            if HOSTED_ENTRY.fullmatch(entry.name):
                text += self.rule(entry.name)
        self.write(gate.SITE_ROOT / "_headers", text + self.extra)

    def run_headers(self) -> tuple[int, str]:
        """Run check 7 (tools/check-headers.py) on site/_headers and site/downloads of the fixture, returning its
        exit code and its output."""
        saved = headers_gate.HEADERS
        headers_gate.HEADERS = gate.SITE_ROOT / "_headers"
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                try:
                    code = headers_gate.main()
                except SystemExit as stop:
                    code = stop.code
        finally:
            headers_gate.HEADERS = saved
        return code, out.getvalue()

    def name_on_page(self, version: str) -> None:
        """Add a link that names the flat zip of version to the install page."""
        name = f"cleanlanguage-flat-{version}.zip"
        self.write(gate.INSTALL_PAGE, gate.INSTALL_PAGE.read_text(encoding="utf-8")
                   + f'<a href="/downloads/{name}">{name}</a>')

    def test_each_state_at_each_time(self):
        # Each hosted state of the flat zip is built at each of the 3 times (TIMES), 1 subtest per cell, and run
        # through check 9 and check 7. A row is the state, whether the 2 gates together pass it at each time ("p")
        # or 1 or both fail it ("f"), what builds it, and its 3 cells: PASS, or the exit status of check 9 with a
        # line of its output and the exit status of check 7 with a line of its output. A state that only 1 of the 2
        # gates reads, such as a digest, a count of versions or a line of site/_redirects, fails in that gate alone.
        flat, side = self.FLAT, self.FLAT + ".sha256"
        kept_flat, kept_side = "cleanlanguage-flat-1.0.13.zip", "cleanlanguage-flat-1.0.13.zip.sha256"
        digest = hashlib.sha256(b"flat 1.0.14\n").hexdigest()

        def below(name, version, latch):
            line = (f"site/downloads/{name} is hosted, but version {version} is below {latch}, the first version "
                    "hosted with a flat zip; remove the file")
            return 1, line, 1, line + "."

        def alone(name, version):
            line = (f"site/downloads/{name} is hosted, but no zip or .zip.sha256 sidecar of the pair of version "
                    f"{version} is; remove the file")
            return 1, line, 1, line + "."

        def stray(name):
            line = (f"site/downloads/{name} is hosted, but it is not SHA256SUMS, a hosted instructions file or a "
                    "version-named zip or .zip.sha256 sidecar of a hosted family")
            return ((1, line, 1, line + "."),) * 3

        def lacks(version, latch, *missing):
            names = ", ".join(f"site/downloads/{name}" for name in missing)
            whole = (f"from version {latch} a hosted version is a complete pair with its flat zip, the 3 zips and "
                     "the 3 .zip.sha256 sidecars")
            return (1, f"the hosted pair of version {version} is incomplete: {names} missing; {whole}",
                    1, f"site/downloads/cleanlanguage-{version}.zip is hosted without {names}; {whole}.")

        def check_9_alone(line):
            return 1, line, 0, ""

        def published(*steps, kept=()):
            def build():
                self.base(*kept)
                for step in steps:
                    step()
            return build

        def windowed(*steps):
            def build():
                self.window()
                for step in steps:
                    step()
            return build

        def sidecar(text):
            return published(lambda: self.host_flat("1.0.14"), lambda: self.write(self.downloads() / side, text))

        def link():
            self.remove(flat)
            (self.downloads() / flat).symlink_to(self.tree_file())

        def folder():
            self.remove(flat)
            (self.downloads() / flat).mkdir()

        def third_line():
            sums = self.downloads() / "SHA256SUMS"
            self.write(sums, sums.read_text(encoding="utf-8") + f"{digest}  {flat}\n")

        def header_rule():
            self.extra = self.rule("cleanlanguage-flat-1.0.16.zip")

        def archive(entries):
            data = io.BytesIO()
            with zipfile.ZipFile(data, "w") as held:
                for name, content in entries.items():
                    held.writestr(name, content)
            return data.getvalue()

        def other_entries():
            # The skill zip and the flat zip are real archives whose entries differ; the flat sidecar gives the
            # flat zip's digest. Neither gate opens an archive.
            self.archives = {"1.0.14": archive({"cleanlanguage/SKILL.md": b"skill\n"})}
            self.base()
            self.host_flat("1.0.14", archive({"SKILL.md": b"other\n"}))

        wrong_sidecar = check_9_alone(f"site/downloads/{side} does not name site/downloads/{flat} with its digest "
                                      f"{digest}; each hosted .zip.sha256 sidecar is exactly '<digest>  <zip name>' "
                                      "with 1 LF")
        not_regular = f"site/downloads/{flat} is not a regular file"
        linked = (3, f"site/downloads/{flat} is a symbolic link; no entry under site/ may be one", 3, not_regular)
        current_below = below(flat, "1.0.14", "1.0.15")
        rows = (
            ("every hosted version as due", "ppp", published(), (self.PASS,) * 3),
            ("the current version has 4 files", "pff", published(lambda: self.remove(flat, side)),
             (self.PASS, lacks("1.0.14", "1.0.14", flat, side), lacks("1.0.14", "1.0.13", flat, side))),
            ("the current version has 6 files", "fpp", published(lambda: self.host_flat("1.0.14")),
             (current_below, self.PASS, self.PASS)),
            ("the current version has the flat zip and no flat sidecar", "fff",
             published(lambda: self.host_flat("1.0.14"), lambda: self.remove(side)),
             (current_below, lacks("1.0.14", "1.0.14", side), lacks("1.0.14", "1.0.13", side))),
            ("the current version has the flat sidecar and no flat zip", "fff",
             published(lambda: self.host_flat("1.0.14"), lambda: self.remove(flat)),
             (below(side, "1.0.14", "1.0.15"), lacks("1.0.14", "1.0.14", flat), lacks("1.0.14", "1.0.13", flat))),
            ("the flat sidecar gives another digest", "fff", sidecar(f"{OTHER}  {flat}\n"),
             (current_below, wrong_sidecar, wrong_sidecar)),
            ("the flat sidecar ends CR LF", "fff", sidecar(f"{digest}  {flat}\r\n"),
             (current_below, wrong_sidecar, wrong_sidecar)),
            ("the flat sidecar lacks its LF", "fff", sidecar(f"{digest}  {flat}"),
             (current_below, wrong_sidecar, wrong_sidecar)),
            ("the flat sidecar names another file", "fff", sidecar(f"{digest}  cleanlanguage-1.0.14.zip\n"),
             (current_below, wrong_sidecar, wrong_sidecar)),
            ("the previous version has 6 files", "ffp", published(lambda: self.host_flat("1.0.13")),
             (below(kept_flat, "1.0.13", "1.0.15"), below(kept_flat, "1.0.13", "1.0.14"), self.PASS)),
            ("the previous version has 4 files", "ppf", published(lambda: self.remove(kept_flat, kept_side)),
             (self.PASS, self.PASS, lacks("1.0.13", "1.0.13", kept_flat, kept_side))),
            ("a kept version below the planted value has 6 files", "fff",
             published(lambda: self.host_flat("1.0.12"), kept=("1.0.12",)),
             tuple(below("cleanlanguage-flat-1.0.12.zip", "1.0.12", latch) for _, latch in self.TIMES)),
            ("the flat zip and sidecar of a version with no pair", "fff", published(lambda: self.host_flat("1.0.16")),
             (alone("cleanlanguage-flat-1.0.16.zip", "1.0.16"),) * 3),
            ("5 versions, each as due", "ppp", published(kept=("1.0.10", "1.0.11", "1.0.12")), (self.PASS,) * 3),
            ("6 versions, each as due", "fff", published(kept=("1.0.9", "1.0.10", "1.0.11", "1.0.12")),
             (check_9_alone("6 version pairs are hosted, but at most 5 may be; the oldest version's files must be "
                            "removed"),) * 3),
            ("the name cleanlanguage-1.0.14-flat.zip", "fff",
             published(lambda: (self.downloads() / "cleanlanguage-1.0.14-flat.zip").write_bytes(b"flat\n")),
             stray("cleanlanguage-1.0.14-flat.zip")),
            ("the name cleanlanguage-flat.zip", "fff",
             published(lambda: (self.downloads() / "cleanlanguage-flat.zip").write_bytes(b"flat\n")),
             stray("cleanlanguage-flat.zip")),
            ("the name cleanlanguage-flat-latest.zip", "fff",
             published(lambda: (self.downloads() / "cleanlanguage-flat-latest.zip").write_bytes(b"flat\n")),
             stray("cleanlanguage-flat-latest.zip")),
            ("a flat name whose version has a leading zero", "fff",
             published(lambda: (self.downloads() / "cleanlanguage-flat-1.0.014.zip").write_bytes(b"flat\n")),
             stray("cleanlanguage-flat-1.0.014.zip")),
            ("the flat zip is a symbolic link", "fff", published(lambda: self.host_flat("1.0.14"), link),
             (linked,) * 3),
            ("the flat zip is a folder", "fff", published(lambda: self.host_flat("1.0.14"), folder),
             ((1, current_below[1], 3, not_regular), (3, not_regular, 3, not_regular),
              (3, not_regular, 3, not_regular))),
            ("SHA256SUMS has a 3rd line for the flat zip", "fff", published(third_line),
             (check_9_alone("site/downloads/SHA256SUMS is not 2 lines in sha256sum form, '<sha256>  "
                            "cleanlanguage-<version>.zip' and then '<sha256>  cleanlanguage-plugin-<version>.zip'"),)
             * 3),
            ("6 files of a version above the current one", "fff",
             published(lambda: self.host_pair("1.0.15"), lambda: self.host_flat("1.0.15")),
             (check_9_alone("site/downloads hosts the pair of version 1.0.15, but site/downloads/SHA256SUMS names "
                            "1.0.14; no hosted version may be above the current one"),) * 3),
            ("the pre-tag window, hosted side as due", "ppp", windowed(), (self.PASS,) * 3),
            ("the pre-tag window with the flat files of the SKILL.md version", "fff",
             windowed(lambda: self.host_flat("1.0.14")),
             (current_below, alone(flat, "1.0.14"), alone(flat, "1.0.14"))),
            ("site/_headers has a rule for a flat name that is not hosted", "fff", published(header_rule),
             ((1, "site/_headers names the file cleanlanguage-flat-1.0.16.zip, but SKILL.md says 1.0.14 and "
                  "site/downloads/ holds no such file; a run of tools/set-release-links.py removes a rule whose path "
                  "line is /downloads/cleanlanguage-flat-1.0.16.zip or "
                  "/downloads/cleanlanguage-flat-1.0.16.zip.sha256, and any other place in site/_headers is "
                  "corrected by hand",
               1, "site/_headers has a /downloads/cleanlanguage-flat-1.0.16.zip rule, but no such file is "
                  "hosted under site/downloads/."),) * 3),
            ("site/_redirects names a flat path", "fff",
             published(lambda: self.pair_redirects("1.0.14", extra=f"/flat /downloads/{flat} 302\n")),
             (check_9_alone(f"site/_redirects holds the line '/flat /downloads/{flat} 302', which names a flat zip; no "
                            "line of site/_redirects may name one\n"
                            f"  - site/_redirects holds the skill-side line '/flat /downloads/{flat} 302', but the "
                            "hosted pair is version 1.0.14"),) * 3),
            ("a page names the flat zip of the current version", "fpp",
             published(lambda: self.name_on_page("1.0.14")),
             (check_9_alone(f"site/install/index.html names the file {flat}, but the first version hosted with a "
                            "flat zip is 1.0.15; the page must not name it"), self.PASS, self.PASS)),
            ("6 files, the flat zip an archive whose entries differ from the skill zip", "fpp", other_entries,
             (current_below, self.PASS, self.PASS)),
        )
        self.assertEqual(len({state for state, _, _, _ in rows}), len(rows))
        for state, verdicts, build, cells in rows:
            self.assertEqual((len(verdicts), len(cells)), (3, 3), state)
            for (time, latch), verdict, cell in zip(self.TIMES, verdicts, cells):
                with self.subTest(state=state, time=time):
                    self.assertEqual(cell == self.PASS, verdict == "p")
                    self.tearDown()
                    self.setUp()
                    self.plant(latch)
                    self.archives, self.extra = {}, ""
                    build()
                    self.write_headers()
                    for run, wanted, line in ((self.run_gate, cell[0], cell[1]), (self.run_headers, cell[2], cell[3])):
                        code, output = run()
                        self.assertEqual(code, wanted, output)
                        if line:
                            self.assertIn(line + "\n", output)

    def test_a_flat_name_on_a_page_fails_below_the_latch(self):
        # Check 9 reads the flat zip's name on a page only while the planted value reads as a version. Below that
        # value the name fails. From it, the page may name the flat zip of the SKILL.md version only, and only
        # while check 9 validated that version whole: the name of another hosted version fails, and so does the
        # name of the SKILL.md version while its flat sidecar is not hosted or, in the pre-tag window, while the
        # hosted version is the one before it. With the empty string planted the name passes, as it did before
        # check 9 read it. Each failing run names the page in exactly 1 line.
        side = self.FLAT + ".sha256"
        named = "  - site/install/index.html names the file cleanlanguage-flat-"
        unhosted = ("1.0.14.zip, but check 9 did not find version 1.0.14 hosted whole under site/downloads, the 3 "
                    "zips and the 3 .zip.sha256 sidecars; host them, or the page must not name it")

        def without_sidecar():
            self.base()
            self.remove(side)

        for label, latch, build, whole, version, reason in (
            ("below the planted value", "1.0.15", self.base, True, "1.0.14",
             "1.0.14.zip, but the first version hosted with a flat zip is 1.0.15; the page must not name it"),
            ("at the planted value, hosted whole", "1.0.14", self.base, True, "1.0.14", None),
            ("above the planted value, hosted whole", "1.0.13", self.base, True, "1.0.14", None),
            ("the name of another hosted version", "1.0.13", self.base, True, "1.0.13",
             "1.0.13.zip, but SKILL.md says 1.0.14"),
            ("without its flat sidecar", "1.0.14", without_sidecar, False, "1.0.14", unhosted),
            ("in the pre-tag window", "1.0.14", self.window, True, "1.0.14", unhosted),
            ("the empty string planted", "", self.base, True, "1.0.14", None),
        ):
            with self.subTest(label):
                self.tearDown()
                self.setUp()
                self.plant(latch)
                build()
                code, output = self.run_gate()
                self.assertEqual(code, 0 if whole else 1, output)
                self.assertNotIn(named, output)
                self.name_on_page(version)
                code, output = self.run_gate()
                self.assertEqual(code, 0 if whole and reason is None else 1, output)
                self.assertEqual([line for line in output.split("\n") if line.startswith(named)],
                                 [] if reason is None else [named + reason])

    def test_a_line_of_the_redirects_file_that_names_a_flat_zip_fails(self):
        # Check 9 refuses each line of site/_redirects that names a flat zip, whatever value is planted and whatever
        # version the line names: the SKILL.md version while it is due and hosted whole, the kept version before
        # it, and the SKILL.md version while it is not due, below the planted value and with the empty string
        # planted. The name is read in a /downloads/ path, as a target and as a source, and in a GitHub release
        # address, of the zip and of its .sha256, which HOSTED_SKILL_LINE never matches. Each state passes without
        # the line and reports it in exactly 1 line of this rule with it: the published paired state, the paired
        # pre-tag window and, with the empty string planted, the unhosted state of the fixture.
        release = "https://github.com/jposluns/cleanlanguage/releases/download/v{v}/cleanlanguage-flat-{v}.zip"
        refused = ("  - site/_redirects holds the line {!r}, which names a flat zip; no line of site/_redirects may "
                   "name one")
        for label, latch, build, version in (
            ("a due version", "1.0.13", self.base, "1.0.14"),
            ("an old version", "1.0.13", self.base, "1.0.13"),
            ("a version that is not due", "1.0.15", self.base, "1.0.14"),
            ("the empty string planted", "", self.base, "1.0.14"),
            ("the pre-tag window", "1.0.13", self.window, "1.0.13"),
            ("the unhosted state", "", lambda: None, "1.0.14"),
        ):
            for line in (f"/flat /downloads/cleanlanguage-flat-{version}.zip 302",
                         f"/downloads/cleanlanguage-flat-{version}.zip /install/ 302",
                         f"/flat {release.format(v=version)} 302",
                         f"/flat {release.format(v=version)}.sha256 302"):
                with self.subTest(label, line=line):
                    self.tearDown()
                    self.setUp()
                    self.plant(latch)
                    build()
                    code, output = self.run_gate()
                    self.assertEqual(code, 0, output)
                    self.assertNotIn("names a flat zip", output)
                    self.write(gate.REDIRECTS, gate.REDIRECTS.read_text(encoding="utf-8") + line + "\n")
                    code, output = self.run_gate()
                    self.assertEqual(code, 1, output)
                    self.assertEqual([found for found in output.split("\n") if "names a flat zip" in found],
                                     [refused.format(line)])

    def test_a_due_version_outside_the_paired_layout_fails(self):
        # The plugin-only layout of 1.0.14, which passes check 9 and, with its 2 rules, check 7 while 1.0.14 is
        # below the planted value or the empty string is planted: from the planted value the lone plugin zip fails
        # in both, and check 7 names the 5 other names of its version. Then no SHA256SUMS at all, with the 6 names
        # of 1.0.14 hosted: with 1.0.14 planted check 9 names each of the 6 as hosted while SHA256SUMS is absent,
        # and with 1.0.15 planted it names the 2 flat names as below that value instead.
        HostedPluginTest.host(self, "1.0.14", SUM)
        self.write_headers()
        others = ("cleanlanguage-1.0.14.zip", "cleanlanguage-1.0.14.zip.sha256", self.FLAT, self.FLAT + ".sha256",
                  "cleanlanguage-plugin-1.0.14.zip.sha256")
        for latch, wanted in (("", 0), ("1.0.15", 0), ("1.0.14", 1), ("1.0.13", 1)):
            with self.subTest(latch=latch):
                self.plant(latch)
                whole = (f"from version {latch} a hosted version is a complete pair with its flat zip, the 3 zips "
                         "and the 3 .zip.sha256 sidecars")
                for run, line in ((self.run_gate, "  - site/downloads hosts the plugin zip of version 1.0.14 with "
                                                  "no skill zip and no plugin sidecar (the plugin-only layout); "
                                                  f"{whole}\n"),
                                  (self.run_headers, "  - site/downloads/cleanlanguage-plugin-1.0.14.zip is hosted "
                                                     "without " + ", ".join(f"site/downloads/{name}"
                                                                            for name in others) + f"; {whole}.\n")):
                    code, output = run()
                    self.assertEqual(code, wanted, output)
                    self.assertEqual(line in output, bool(wanted), output)
        self.tearDown()
        self.setUp()
        self.plant("1.0.14")
        self.host_as_due("1.0.14")
        absent = ("  - site/downloads/{} is hosted, but site/downloads/SHA256SUMS, the record of the hosted zips, is "
                  "absent\n")
        code, output = self.run_gate()
        self.assertEqual(code, 1, output)
        for name in (*others, "cleanlanguage-plugin-1.0.14.zip"):
            self.assertIn(absent.format(name), output)
        self.plant("1.0.15")
        code, output = self.run_gate()
        self.assertEqual(code, 1, output)
        for name in (self.FLAT, self.FLAT + ".sha256"):
            self.assertNotIn(absent.format(name), output)
            self.assertIn(f"  - site/downloads/{name} is hosted, but version 1.0.14 is below 1.0.15, the first "
                          "version hosted with a flat zip; remove the file\n", output)


class EveryFileTest(unittest.TestCase):
    """Checks 1, 2, 3 and 6 on the files under site/ that are no page: every regular file is read but an entry of
    site/downloads/ whose whole name is a file name of a hosted family; a file that is not UTF-8 is searched as
    bytes unless its name ends .html or has no ending and does not start with a dot; the plugin zip's name and the
    flat zip's are held outside pages, in site/_headers only while no entry of that name is hosted; and a finding
    in a file that neither tool of the closing advice writes says so. On the fixture of ReleaseSourceTest (SKILL.md
    1.0.14), with the flat cases planted as HostedFlatStatesTest plants them."""

    NAMES = ReleaseSourceTest.NAMES
    setUp = ReleaseSourceTest.setUp
    tearDown = ReleaseSourceTest.tearDown
    write = staticmethod(ReleaseSourceTest.write)
    run_gate = ReleaseSourceTest.run_gate
    downloads = HostedPluginTest.downloads
    pre_tag = HostedPluginTest.pre_tag
    add_latest = HostedPluginTest.add_latest
    zips = staticmethod(HostedPairTest.zips)
    host_pair = HostedPairTest.host_pair
    set_current = HostedPairTest.set_current
    pair_redirects = HostedPairTest.pair_redirects
    publish = HostedPairTest.publish
    paired = HostedPairTest.paired
    plant = HostedFlatStatesTest.plant
    host_flat = HostedFlatStatesTest.host_flat

    @staticmethod
    def names(relative: str, name: str) -> str:
        """The finding for name, a zip of another version, in the file at relative, without what may follow it."""
        return f"  - {relative} names the file {name}, but SKILL.md says 1.0.14"

    @staticmethod
    def note(relative: str) -> str:
        """The end of a finding in the file at relative, which neither tool of the closing advice writes."""
        return (f"; neither tools/set-release-links.py nor tools/build-site.py writes {relative}, so the advice "
                f"below does not correct it: correct {relative} by hand, or correct the source that the tool that "
                f"writes {relative} copies it from\n")

    @staticmethod
    def unhosted(name: str) -> str:
        """The finding for name, a zip of another version that site/downloads/ does not hold, in site/_headers."""
        return (f"  - site/_headers names the file {name}, but SKILL.md says 1.0.14 and site/downloads/ holds no such "
                f"file; a run of tools/set-release-links.py removes a rule whose path line is /downloads/{name} or "
                f"/downloads/{name}.sha256, and any other place in site/_headers is corrected by hand\n")

    def assert_named(self, relative: str, name: str) -> None:
        """The gate fails and names name in the file at relative in 1 line, with the note of that file."""
        code, output = self.run_gate()
        self.assertEqual(code, 1, output)
        self.assertEqual([line + "\n" for line in output.split("\n") if "names the file" in line],
                         [self.names(relative, name) + self.note(relative)])

    def test_an_old_name_in_a_file_of_any_ending_fails(self):
        # The skill zip's name of another version fails in a file of any ending, in a file whose name starts with
        # a dot and in a file below a folder whose name does; the name of the SKILL.md version passes there.
        for relative in ("downloads/cleanlanguage-instructions.md", "robots.txt", "sitemap.xml",
                         ".well-known/security.txt", ".htaccess", "page.htm", "app.js"):
            with self.subTest(relative):
                self.tearDown()
                self.setUp()
                self.write(gate.SITE_ROOT / relative, "Download cleanlanguage-1.0.14.zip\n")
                code, output = self.run_gate()
                self.assertEqual(code, 0, output)
                self.write(gate.SITE_ROOT / relative, "Download cleanlanguage-1.0.13.zip\n")
                self.assert_named(f"site/{relative}", "cleanlanguage-1.0.13.zip")

    def test_a_file_that_is_not_utf8_is_searched(self):
        # A file that is not UTF-8 passes while it holds no name and fails on a name of another version, read in
        # its bytes; a file whose name starts with a dot passes too; a file with no ending is refused (exit 3), as
        # a page is.
        font = gate.SITE_ROOT / "font.woff2"
        font.write_bytes(b"\xff\xfe\x00wOF2")
        code, output = self.run_gate()
        self.assertEqual(code, 0, output)
        font.write_bytes(b"\xff\xfe\x00wOF2 cleanlanguage-1.0.13.zip \xff")
        self.assert_named("site/font.woff2", "cleanlanguage-1.0.13.zip")
        font.unlink()
        (gate.SITE_ROOT / ".DS_Store").write_bytes(b"\x00\x00\x00\x01Bud1\xff\xfe")
        code, output = self.run_gate()
        self.assertEqual(code, 0, output)
        (gate.SITE_ROOT / "CNAME").write_bytes(b"cleanlanguage.ai\xff\n")
        code, output = self.run_gate()
        self.assertEqual(code, 3, output)
        self.assertIn("check-release-links: site/CNAME could not be read: 'utf-8' codec can't decode byte 0xff",
                      output)

    def test_a_utf8_file_is_read_as_text(self):
        # A file that is UTF-8 is read as UTF-8, not in its bytes: the tag of a release address in it is reported
        # in its own letters.
        address = URL.format(v="1.0.14").replace("/v1.0.14/", "/và/")
        self.write(gate.SITE_ROOT / "x.md", f"[the zip]({address})\n")
        code, output = self.run_gate()
        self.assertEqual(code, 1, output)
        self.assertIn("  - site/x.md uses tag và for version 1.0.14" + self.note("site/x.md"), output)

    def test_a_hosted_family_file_is_not_read(self):
        # The paired pre-tag window of 1.0.14 with the pair of 1.0.12 kept, each version hosted with its flat zip
        # (1.0.12 planted): each of the 6 sidecars under site/downloads/ names a zip of another version than
        # SKILL.md, and none is read. A file of the same name in another folder is read, and its name fails.
        self.plant("1.0.12")
        self.pre_tag()
        for version in ("1.0.12", "1.0.13"):
            self.host_pair(version)
            self.host_flat(version)
        self.set_current("1.0.13")
        self.pair_redirects("1.0.13", checksum=HostedPairTest.SIDECAR)
        code, output = self.run_gate()
        self.assertEqual(code, 0, output)
        for name in ("cleanlanguage-1.0.13.zip", "cleanlanguage-plugin-1.0.13.zip", "cleanlanguage-flat-1.0.13.zip"):
            with self.subTest(name):
                copy = gate.SITE_ROOT / "old" / f"{name}.sha256"
                self.write(copy, (self.downloads() / f"{name}.sha256").read_text(encoding="utf-8"))
                self.assert_named(f"site/old/{name}.sha256", name)
                copy.unlink()

    def test_an_old_plugin_or_flat_zip_name_fails_outside_the_hosted_side_files(self):
        # The plugin zip's name and the flat zip's of another version fail in a file with no ending, in a baseline
        # file and in a hosted instructions file. The plugin-only pre-tag window, whose SHA256SUMS and plugin
        # latest line name the plugin zip of 1.0.13, still passes: those 2 files are not searched for the name.
        for relative in ("CNAME", "assets/baseline/LICENSE", "downloads/cleanlanguage-instructions.md"):
            for name in ("cleanlanguage-plugin-1.0.13.zip", "cleanlanguage-flat-1.0.13.zip"):
                with self.subTest(relative, name=name):
                    self.tearDown()
                    self.setUp()
                    self.write(gate.SITE_ROOT / relative, name.replace("1.0.13", "1.0.14") + "\n")
                    code, output = self.run_gate()
                    self.assertEqual(code, 0, output)
                    self.write(gate.SITE_ROOT / relative, name + "\n")
                    self.assert_named(f"site/{relative}", name)
        self.tearDown()
        self.setUp()
        self.pre_tag()
        HostedPluginTest.host(self, "1.0.13", OTHER)
        code, output = self.run_gate()
        self.assertEqual(code, 0, output)

    def test_a_plugin_or_flat_zip_name_in_headers_names_a_hosted_file(self):
        # site/_headers of the published paired state of 1.0.14, hosted with its flat zip (1.0.13 planted), names
        # a plugin zip and a flat zip of 1.0.13 in a comment and in a value under /downloads/*, which check 7 does
        # not hold to a hosted file: each name fails while site/downloads/ holds no entry of it, and the gate passes
        # once the pair of 1.0.13 is kept with its flat zip.
        self.plant("1.0.13")
        plugin, flat = "cleanlanguage-plugin-1.0.13.zip", "cleanlanguage-flat-1.0.13.zip"
        for label, text in (("a comment", f"# was {plugin} and {flat}\n/*\n  X-Frame-Options: DENY\n"),
                            ("a value", f"/downloads/*\n  Link: </downloads/{plugin}>, </downloads/{flat}>\n")):
            with self.subTest(label):
                self.tearDown()
                self.setUp()
                self.paired()
                self.host_flat("1.0.14")
                code, output = self.run_gate()
                self.assertEqual(code, 0, output)
                self.write(gate.SITE_ROOT / "_headers", text)
                code, output = self.run_gate()
                self.assertEqual(code, 1, output)
                self.assertEqual([line + "\n" for line in output.split("\n") if "names the file" in line],
                                 [self.unhosted(plugin), self.unhosted(flat)])
                self.host_pair("1.0.13")
                code, output = self.run_gate()
                self.assertEqual(code, 1, output)
                self.assertEqual([line + "\n" for line in output.split("\n") if "names the file" in line],
                                 [self.unhosted(flat)])
                self.host_flat("1.0.13")
                code, output = self.run_gate()
                self.assertEqual(code, 0, output)

    def test_the_hand_note_is_on_no_page_and_no_file_that_a_tool_writes(self):
        # A finding on a page, in the stylesheet that the generator writes and in site/_redirects, which the writer
        # writes, carries no note that the file is corrected by hand. site/deep/assets/site.css carries it, unless
        # /deep/ is the base of a staged draft; with a base that the generator refuses, it carries it.
        for relative in ("old/index.html", "assets/site.css"):
            with self.subTest(relative):
                self.tearDown()
                self.setUp()
                self.write(gate.SITE_ROOT / relative, "cleanlanguage-1.0.13.zip\n")
                code, output = self.run_gate()
                self.assertEqual(code, 1, output)
                self.assertIn(self.names(f"site/{relative}", "cleanlanguage-1.0.13.zip") + "\n", output)
                self.assertNotIn("by hand", output)
        self.tearDown()
        self.setUp()
        self.write(gate.SITE_ROOT / "deep/assets/site.css", "cleanlanguage-1.0.13.zip\n")
        self.assert_named("site/deep/assets/site.css", "cleanlanguage-1.0.13.zip")
        self.write(gate.REPO_ROOT / "site-src/site.json", '{"base": "/deep/"}')
        code, output = self.run_gate()
        self.assertEqual(code, 1, output)
        self.assertIn(self.names("site/deep/assets/site.css", "cleanlanguage-1.0.13.zip") + "\n", output)
        self.assertNotIn("by hand", output)
        # With a base that out_dir_for of tools/build-site.py refuses, though strip("/") of it gives deep, the
        # finding in site/deep/assets/site.css carries the note.
        generator_spec = importlib.util.spec_from_file_location("build_site_for_hand_note", gate.GENERATOR)
        generator = importlib.util.module_from_spec(generator_spec)
        generator_spec.loader.exec_module(generator)
        self.assertEqual(generator.out_dir_for("/deep/"), Path("site/deep"))
        for base in ("/deep", "deep/", "deep", "//deep//"):
            with self.subTest(base):
                with self.assertRaises(generator.Unreadable):
                    generator.out_dir_for(base)
                self.write(gate.REPO_ROOT / "site-src/site.json", json.dumps({"base": base}))
                self.assert_named("site/deep/assets/site.css", "cleanlanguage-1.0.13.zip")
        self.tearDown()
        self.setUp()
        self.paired()
        self.pair_redirects("1.0.14", extra="/old " + URL.format(v="1.0.13") + " 302\n")
        code, output = self.run_gate()
        self.assertEqual(code, 1, output)
        self.assertIn("  - site/_redirects links at version 1.0.13, but SKILL.md says 1.0.14\n", output)
        self.assertNotIn("by hand", output)


class LatchTest(unittest.TestCase):
    """The pair latch of check 9: from FIRST_PAIRED_VERSION the plugin-only and the unhosted layout fail in every
    state, the pre-tag placeholder window included, keyed on the version hosted or due (the hosted version for the
    plugin-only layout, which also fails whenever the SKILL.md version is above the latch, and the SKILL.md version
    while nothing is hosted), never on the placeholder; the window that
    models main (SKILL.md at the latch, the previous version hosted plugin-only below it) passes, and below the
    latch the plugin-only layout stays valid only while the SKILL.md version is not above the latch
    (above_first_paired) and the unhosted layout only while the SKILL.md version is itself below it, so the
    committed tree hosted before pairs passes until its next flip at the latch. On
    the fixture of ReleaseSourceTest (SKILL.md 1.0.14), with the latch patched onto the fixture's versions;
    SharedTextTest pins the real value."""

    NAMES = ReleaseSourceTest.NAMES
    setUp = ReleaseSourceTest.setUp
    tearDown = ReleaseSourceTest.tearDown
    write = staticmethod(ReleaseSourceTest.write)
    run_gate = ReleaseSourceTest.run_gate
    downloads = HostedPluginTest.downloads
    host = HostedPluginTest.host
    add_latest = HostedPluginTest.add_latest
    pre_tag = HostedPluginTest.pre_tag
    assert_fails = HostedPluginTest.assert_fails

    def test_published_state_the_plugin_only_layout_at_or_above_the_latch_fails(self):
        self.host("1.0.14", SUM)
        with unittest.mock.patch.object(gate, "FIRST_PAIRED_VERSION", "1.0.14"):
            self.assert_fails("site/downloads hosts only the plugin zip of version 1.0.14 (the plugin-only layout); "
                              "from version 1.0.14 a hosted version is a complete pair, in the pre-tag window as in "
                              "the published state")

    def test_published_state_the_unhosted_layout_at_or_above_the_latch_fails(self):
        self.assertFalse(self.downloads().exists())
        with unittest.mock.patch.object(gate, "FIRST_PAIRED_VERSION", "1.0.14"):
            self.assert_fails("site/downloads/SHA256SUMS, the record of the hosted zips, is absent, but SKILL.md "
                              "says 1.0.14 and site-src/release.json holds a published checksum; from version 1.0.14 "
                              "the site hosts a release pair under site/downloads/, in the pre-tag window as in the "
                              "published state")

    def test_the_pre_tag_window_at_the_latch_passes(self):
        # The window that models main: SKILL.md at the latch (1.0.14) with the previous version (1.0.13) hosted
        # plugin-only, below the latch, so the kept pre-pair hosting passes until the flip at the latch hosts the
        # pair.
        self.pre_tag()
        self.host("1.0.13", OTHER)
        with unittest.mock.patch.object(gate, "FIRST_PAIRED_VERSION", "1.0.14"):
            code, output = self.run_gate()
        self.assertEqual(code, 0, output)

    def test_the_pre_tag_window_the_plugin_only_layout_at_the_latch_fails(self):
        # The rollback the latch refuses: the hosted version itself is at the latch, so the plugin-only layout
        # fails in the placeholder window too, keyed on the hosted version, never on the placeholder.
        self.pre_tag()
        self.host("1.0.13", OTHER)
        with unittest.mock.patch.object(gate, "FIRST_PAIRED_VERSION", "1.0.13"):
            self.assert_fails("site/downloads hosts only the plugin zip of version 1.0.13 (the plugin-only layout); "
                              "from version 1.0.13 a hosted version is a complete pair, in the pre-tag window as in "
                              "the published state")

    def test_the_pre_tag_window_above_the_latch_cannot_keep_the_plugin_only_layout(self):
        # The rollback the version due refuses: the hosted version sits below the latch, so the hosted key alone
        # passes it, but SKILL.md has moved above the latch, whose release followed a flip that hosted its
        # predecessor's pair, so the kept plugin-only layout is a rollback and fails, keyed on the version due.
        self.pre_tag()
        self.host("1.0.12", OTHER)
        with unittest.mock.patch.object(gate, "FIRST_PAIRED_VERSION", "1.0.13"):
            self.assert_fails("site/downloads hosts only the plugin zip of version 1.0.12 (the plugin-only layout), "
                              "but SKILL.md says 1.0.14; above version 1.0.13 the site hosts a release pair in every "
                              "state, so no pre-pair layout may be kept")

    def test_the_pre_tag_window_the_unhosted_layout_at_and_above_the_latch_fails(self):
        # The deletion the latch refuses: with nothing hosted the latch keys on the SKILL.md version (1.0.14),
        # at the latch and above it alike, so the placeholder window cannot keep the unhosted layout either.
        for latch in ("1.0.14", "1.0.13"):
            with self.subTest(latch):
                self.tearDown()
                self.setUp()
                self.pre_tag()
                self.assertFalse(self.downloads().exists())
                with unittest.mock.patch.object(gate, "FIRST_PAIRED_VERSION", latch):
                    self.assert_fails("site/downloads/SHA256SUMS, the record of the hosted zips, is absent, but "
                                      "SKILL.md says 1.0.14 and site-src/release.json holds the zero placeholder; "
                                      f"from version {latch} the site hosts a release pair under site/downloads/, "
                                      "in the pre-tag window as in the published state")

    def test_published_state_both_pre_pair_layouts_below_the_latch_pass(self):
        for label, build in (("unhosted", lambda: None), ("plugin-only", lambda: self.host("1.0.14", SUM))):
            with self.subTest(label):
                self.tearDown()
                self.setUp()
                build()
                with unittest.mock.patch.object(gate, "FIRST_PAIRED_VERSION", "1.0.15"):
                    code, output = self.run_gate()
                self.assertEqual(code, 0, output)


def with_line(text, line, replacement):
    """``text`` with its 1 whole line ``line`` given as ``replacement``, which is empty or ends with a line feed. A
    replace of the text of the /download line alone also takes the end of the /claude/download line."""
    lines = text.splitlines(keepends=True)
    if lines.count(line + "\n") != 1:
        raise AssertionError(f"the text holds the line {line!r} {lines.count(line + chr(10))} times, not once")
    return "".join(replacement if held == line + "\n" else held for held in lines)


class StrayEntryTest(unittest.TestCase):
    """Check 9 refuses, in every state, a cleanlanguage-named entry of site/downloads that is in neither hosted zip
    family and is not a real hosted instructions file name (a near-miss instructions name included), a repeated
    source of any rule in site/_redirects, a shareable short path that is missing, repeated or pointed elsewhere
    (short_path_problems), and a hosted leading-zero version alias, whose spelling the canonical version components
    refuse; an entry at a real instructions file name that is not a regular file exits 3. A name that starts with
    cleanlanguage-plugin and is no version-named zip or sidecar is such a stray, and beside a SHA256SUMS that is not
    2 well-formed lines the strays are still judged, and each short path whose rule does not need the version that
    the file names. HostedPairTest holds the state in which /download/checksum is not judged. On the fixture of
    ReleaseSourceTest."""

    NAMES = ReleaseSourceTest.NAMES
    setUp = ReleaseSourceTest.setUp
    tearDown = ReleaseSourceTest.tearDown
    write = staticmethod(ReleaseSourceTest.write)
    run_gate = ReleaseSourceTest.run_gate
    downloads = HostedPluginTest.downloads
    host = HostedPluginTest.host
    pre_tag = HostedPluginTest.pre_tag
    add_latest = HostedPluginTest.add_latest
    assert_fails = HostedPluginTest.assert_fails

    def test_a_stray_cleanlanguage_entry_fails_in_each_state(self):
        for label, build in (("unhosted", lambda: self.downloads().mkdir(parents=True, exist_ok=True)),
                             ("published", lambda: self.host("1.0.14", SUM))):
            for name in ("cleanlanguage.zip", "cleanlanguage-skill-latest.zip", "cleanlanguage-1.0.zip",
                         "cleanlanguage-1.0.14.zip.bak", "cleanlanguage-1.0.019.zip"):
                with self.subTest((label, name)):
                    self.tearDown()
                    self.setUp()
                    build()
                    (self.downloads() / name).write_bytes(b"stray")
                    self.assert_fails(f"site/downloads/{name} is hosted, but it is not SHA256SUMS, a hosted "
                                      "instructions file or a version-named zip or .zip.sha256 sidecar of a hosted "
                                      "family")

    def test_a_hosted_instructions_file_is_not_a_stray(self):
        self.host("1.0.14", SUM)
        (self.downloads() / "cleanlanguage-instructions-11k.md").write_bytes(b"portable text\n")
        code, output = self.run_gate()
        self.assertEqual(code, 0, output)

    def test_a_near_miss_instructions_name_is_a_stray(self):
        # The anchored INSTRUCTIONS pattern: a bare, re-suffixed, .bak or invented-size-label instructions name is
        # in no spared family, so it fails as a stray in the hosted state as in the unhosted one.
        for name in ("cleanlanguage-instructions", "cleanlanguage-instructions.zip",
                     "cleanlanguage-instructions.md.bak", "cleanlanguage-instructions.txt",
                     "cleanlanguage-instructions-5k.md", "cleanlanguage-instructions-999k.md"):
            with self.subTest(name):
                self.tearDown()
                self.setUp()
                self.host("1.0.14", SUM)
                (self.downloads() / name).write_bytes(b"stray")
                self.assert_fails(f"site/downloads/{name} is hosted, but it is not SHA256SUMS, a hosted "
                                  "instructions file or a version-named zip or .zip.sha256 sidecar of a hosted "
                                  "family")

    def test_a_folder_at_an_instructions_name_exits_3(self):
        # A spared instructions name must answer for a regular file: a folder there is refused (exit 3), never
        # passed as the hosted static file (a symbolic link is refused by the site walk first).
        self.host("1.0.14", SUM)
        (self.downloads() / "cleanlanguage-instructions.md").mkdir()
        code, output = self.run_gate()
        self.assertEqual(code, 3, output)
        self.assertIn("site/downloads/cleanlanguage-instructions.md is not a regular file", output)

    def test_a_sha256sums_redirect_line_fails_in_each_state(self):
        # redirects_body never emits a /downloads/SHA256SUMS rule, and in the unhosted state no committed static
        # shadows one on Cloudflare Pages, so a rule that points or hijacks that path is read with the hosted lines
        # (HOSTED_SKILL_LINE) and fails in every state.
        line = "/downloads/SHA256SUMS /downloads/cleanlanguage-instructions.md 302"
        for label, build, reason in (
                ("unhosted", lambda: None,
                 f"site/_redirects holds the skill-side line {line!r}, but site/downloads/SHA256SUMS, the record of "
                 f"the hosted zips, is absent"),
                ("published", lambda: self.host("1.0.14", SUM),
                 f"site/_redirects holds the skill-side line {line!r}, but no skill zip is hosted")):
            with self.subTest(label):
                self.tearDown()
                self.setUp()
                build()
                self.write(gate.REDIRECTS, gate.REDIRECTS.read_text(encoding="utf-8") + line + "\n")
                self.assert_fails(reason)

    def test_a_repeated_download_source_fails(self):
        for source in ("/download", "/claude/download"):
            with self.subTest(source):
                self.tearDown()
                self.setUp()
                text = gate.REDIRECTS.read_text(encoding="utf-8")
                held = sum(1 for line in text.split("\n") if line.split() and line.split()[0] == source)
                self.write(gate.REDIRECTS, text + f"{source} /install/ 302\n" * (2 - held))
                self.assert_fails(f"site/_redirects holds 2 rules whose source is {source}; Cloudflare Pages serves "
                                  "the first matching rule, so 1 of them shadows the other; it must hold 1")

    def test_a_repeated_source_of_any_rule_fails(self):
        # The shadowing rule covers every source, /download/checksum included, so a rule prepended before the real
        # checksum redirect cannot shadow it, in the committed order or any other.
        text = gate.REDIRECTS.read_text(encoding="utf-8")
        self.write(gate.REDIRECTS, "/download/checksum /install/ 302\n" + text)
        self.assert_fails("site/_redirects holds 2 rules whose source is /download/checksum; Cloudflare Pages serves "
                          "the first matching rule, so 1 of them shadows the other; it must hold 1")

    def test_a_missing_or_redirected_short_path_fails(self):
        # Each shareable short path is held to its exact line: dropping /claude/download, or pointing it at another
        # target, leaves the expected line held 0 times; the same rule covers /download and /download/checksum.
        for source in ("/claude/download", "/download", "/download/checksum"):
            for replacement in ("", f"{source} /install/ 302\n"):
                with self.subTest((source, replacement)):
                    self.tearDown()
                    self.setUp()
                    target = URL.format(v="1.0.14") + (".sha256" if source == "/download/checksum" else "")
                    text = gate.REDIRECTS.read_text(encoding="utf-8")
                    self.write(gate.REDIRECTS, with_line(text, f"{source} {target} 302", replacement))
                    self.assert_fails(f"site/_redirects holds the line '{source} {target} 302' 0 times; it must hold "
                                      "it exactly once, so the shareable short path reaches the release asset of "
                                      "v1.0.14")

    def test_a_near_miss_skill_redirect_line_fails(self):
        # The broadened HOSTED_SKILL_LINE: a rule that hijacks an unclaimed /downloads/cleanlanguage path, such as
        # /downloads/cleanlanguage-latest.zip, is a skill-side line, so it fails while no skill zip answers for it.
        self.host("1.0.14", SUM)
        line = "/downloads/cleanlanguage-latest.zip /downloads/cleanlanguage-instructions.md 302"
        self.write(gate.REDIRECTS, gate.REDIRECTS.read_text(encoding="utf-8") + line + "\n")
        self.assert_fails(f"site/_redirects holds the skill-side line {line!r}, but no skill zip is hosted")

    def test_a_redirect_rule_for_a_txt_name_that_no_rule_answers_for_fails(self):
        # /downloads/cleanlanguage.txt is no retired instructions redirect name, so a rule that takes it as a source
        # is a skill-side line and fails while no skill zip answers for it.
        self.host("1.0.14", SUM)
        line = "/downloads/cleanlanguage.txt /downloads/cleanlanguage-instructions.md 302"
        self.write(gate.REDIRECTS, gate.REDIRECTS.read_text(encoding="utf-8") + line + "\n")
        self.assert_fails(f"site/_redirects holds the skill-side line {line!r}, but no skill zip is hosted")

    def test_a_plugin_named_entry_that_is_no_release_file_is_a_stray_in_each_state(self):
        # A name that starts with cleanlanguage-plugin and is no version-named zip or .zip.sha256 sidecar is named
        # as a stray in every state, also beside a SHA256SUMS that is not 2 well-formed lines, where no other rule
        # of check 9 names it.
        for label, build in (("unhosted", lambda: self.downloads().mkdir(parents=True, exist_ok=True)),
                             ("published", lambda: self.host("1.0.14", SUM)),
                             ("malformed", lambda: self.write(self.downloads() / "SHA256SUMS", "garbage\n"))):
            for name in ("cleanlanguage-plugin.zip", "cleanlanguage-plugin-latest.zip",
                         "cleanlanguage-plugin-1.0.014.zip", "cleanlanguage-plugin-1.0.14.zip.bak"):
                with self.subTest((label, name)):
                    self.tearDown()
                    self.setUp()
                    build()
                    (self.downloads() / name).write_bytes(b"stray")
                    self.assert_fails(f"site/downloads/{name} is hosted, but it is not SHA256SUMS, a hosted "
                                      "instructions file or a version-named zip or .zip.sha256 sidecar of a hosted "
                                      "family")

    def test_the_short_paths_are_judged_beside_a_malformed_sums(self):
        # A SHA256SUMS that is not 2 well-formed lines is a problem, and the short paths are still judged beside it:
        # each of the 3 while no skill-family file or sidecar is hosted, under a published checksum and under the
        # zero placeholder, and /download/checksum once one is, under a published checksum. HostedPairTest holds
        # the paired layout under the placeholder, where no /download/checksum line is demanded.
        for placeholder, paired, sources in ((False, False, ("/claude/download", "/download", "/download/checksum")),
                                             (True, False, ("/claude/download", "/download", "/download/checksum")),
                                             (False, True, ("/download/checksum",))):
            for source in sources:
                with self.subTest((placeholder, paired, source)):
                    self.tearDown()
                    self.setUp()
                    if placeholder:
                        self.pre_tag()
                    self.write(self.downloads() / "SHA256SUMS", "garbage\n")
                    if paired:
                        (self.downloads() / "cleanlanguage-1.0.14.zip").write_bytes(b"zip")
                    target = URL.format(v="1.0.14") + (".sha256" if source == "/download/checksum" else "")
                    text = gate.REDIRECTS.read_text(encoding="utf-8")
                    self.write(gate.REDIRECTS, with_line(text, f"{source} {target} 302", ""))
                    self.assert_fails("site/downloads/SHA256SUMS is not 2 lines in sha256sum form",
                                      f"site/_redirects holds the line '{source} {target} 302' 0 times; it must "
                                      "hold it exactly once")

    def test_a_leading_zero_hosted_version_fails_the_sums_form(self):
        # 1.0.014 aliases 1.0.14 numerically; the canonical components of SUMS_LINES refuse the spelling, so no
        # leading-zero alias can be hosted as a version.
        self.downloads().mkdir(parents=True, exist_ok=True)
        data = b"plugin zip bytes\n"
        (self.downloads() / "cleanlanguage-plugin-1.0.014.zip").write_bytes(data)
        self.write(self.downloads() / "SHA256SUMS",
                   f"{SUM}  cleanlanguage-1.0.014.zip\n"
                   f"{hashlib.sha256(data).hexdigest()}  cleanlanguage-plugin-1.0.014.zip\n")
        self.assert_fails("site/downloads/SHA256SUMS is not 2 lines in sha256sum form")


class WriterLatchTest(unittest.TestCase):
    """The writer's side of the pair latch and the stray listing: a run that would keep the unhosted layout while
    --version is not below FIRST_PAIRED_VERSION, or the plugin-only layout while the hosted version is not below
    it or --version is above it (above_first_paired), is refused with nothing written, in the pre-tag placeholder
    window as in the published state, keyed on the version hosted or due, never on the placeholder; the window that
    models main (SKILL.md at the latch with the previous version hosted plugin-only below it) passes the writer and
    the gates; the kept unhosted layout passes the writer and check 9 while --version is below the latch, and the
    kept plugin-only layout while the hosted version is below it and --version is not above it, as the committed
    tree's pre-pair state
    must until its next flip; and a stray cleanlanguage-named entry is refused in every layout. On the fixture of
    WriterTest, whose setUp pins the latch out of reach; each latch case re-patches it onto the fixture's
    versions."""

    REPO = WriterTest.REPO
    INPUTS = WriterTest.INPUTS
    setUp = WriterTest.setUp
    tearDown = WriterTest.tearDown
    host_zip = WriterTest.host_zip
    host_skill = WriterTest.host_skill
    gate_code = WriterTest.gate_code
    tree_bytes = WriterTest.tree_bytes

    def main_code(self, *args: str) -> tuple[int, str]:
        """Run set-release-links.py's main on the copy with ``args``, returning its exit code and stderr."""
        err = io.StringIO()
        with unittest.mock.patch("sys.argv", ["set-release-links.py", *args]), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            try:
                code = writer.main()
            except SystemExit as stop:
                code = stop.code
        return code, err.getvalue()

    def published_args(self, check: bool = False) -> list[str]:
        return (["--version", self.next, "--checksum", "a" * 64, "--date", "2026-12-13"]
                + (["--check"] if check else []))

    def test_a_published_run_in_the_unhosted_state_at_the_latch_is_refused(self):
        for check in (False, True):
            with self.subTest(check):
                with unittest.mock.patch.object(writer, "FIRST_PAIRED_VERSION", self.next):
                    before = self.tree_bytes()
                    code, err = self.main_code(*self.published_args(check))
                    self.assertEqual(code, 2, err)
                    self.assertIn(f"set-release-links: site/downloads/SHA256SUMS is absent, but this run leaves "
                                  f"version {self.next} current; from version {self.next} the site hosts a release "
                                  f"pair under site/downloads/, in the pre-tag window as in the published state, so "
                                  f"check 9 of tools/check-release-links.py would fail; restore the previously "
                                  f"hosted files, or pass the published release checksum "
                                  f"(--checksum) and --plugin-checksum", err)
                    self.assertEqual(self.tree_bytes(), before)

    def test_a_placeholder_run_in_the_unhosted_state_at_the_latch_is_refused(self):
        # The pre-tag side of the same latch: the placeholder window cannot keep the unhosted layout either, so a
        # pull request that deletes the hosted side cannot ride a version bump through the writer.
        for check in (False, True):
            with self.subTest(check):
                with unittest.mock.patch.object(writer, "FIRST_PAIRED_VERSION", self.next):
                    before = self.tree_bytes()
                    code, err = self.main_code("--version", self.next, "--checksum", ZEROS, "--date", "2026-12-13",
                                               *(["--check"] if check else []))
                    self.assertEqual(code, 2, err)
                    self.assertIn(f"set-release-links: site/downloads/SHA256SUMS is absent, but this run leaves "
                                  f"version {self.next} current; from version {self.next} the site hosts a release "
                                  f"pair under site/downloads/, in the pre-tag window as in the published state, so "
                                  f"check 9 of tools/check-release-links.py would fail; restore the previously "
                                  f"hosted files, or pass the published release checksum "
                                  f"(--checksum) and --plugin-checksum", err)
                    self.assertEqual(self.tree_bytes(), before)

    def host_plugin_only(self, version: str) -> None:
        """Host version plugin-only: its zip and a SHA256SUMS naming it, as the pre-pair layout did."""
        plugin = self.host_zip(version)
        (self.root / "site/downloads/SHA256SUMS").write_text(
            f"{'a' * 64}  cleanlanguage-{version}.zip\n{plugin}  cleanlanguage-plugin-{version}.zip\n",
            encoding="utf-8")

    def test_a_published_keeping_run_in_the_plugin_only_layout_at_the_latch_is_refused(self):
        self.host_plugin_only(self.next)
        with unittest.mock.patch.object(writer, "FIRST_PAIRED_VERSION", self.next):
            before = self.tree_bytes()
            code, err = self.main_code(*self.published_args())
            self.assertEqual(code, 2, err)
            self.assertIn(f"set-release-links: site/downloads hosts only the plugin zip of version {self.next} (the "
                          f"plugin-only layout); from version {self.next} a hosted version is a complete pair, in "
                          f"the pre-tag window as in the published state, so check 9 of tools/check-release-links.py "
                          f"would fail; host the complete pair of version {self.next}, or pass the published release "
                          f"checksum (--checksum) and --plugin-checksum", err)
            self.assertEqual(self.tree_bytes(), before)

    def test_a_placeholder_keeping_run_in_the_plugin_only_layout_at_the_latch_is_refused(self):
        # The pre-tag side of the same latch, the rollback case: the hosted version itself is at the latch, so the
        # placeholder window cannot keep the plugin-only layout, keyed on the hosted version, never on the
        # placeholder.
        self.host_plugin_only(self.current)
        with unittest.mock.patch.object(writer, "FIRST_PAIRED_VERSION", self.current):
            before = self.tree_bytes()
            code, err = self.main_code("--version", self.next, "--checksum", ZEROS, "--date", "2026-12-13")
            self.assertEqual(code, 2, err)
            self.assertIn(f"set-release-links: site/downloads hosts only the plugin zip of version {self.current} "
                          f"(the plugin-only layout); from version {self.current} a hosted version is a complete "
                          f"pair, in the pre-tag window as in the published state, so check 9 of "
                          f"tools/check-release-links.py would fail; host the complete pair of version "
                          f"{self.current}, or pass the published release "
                          f"checksum (--checksum) and --plugin-checksum", err)
            self.assertEqual(self.tree_bytes(), before)

    def test_a_placeholder_keeping_run_above_the_latch_cannot_keep_the_plugin_only_layout(self):
        # The rollback above the latch: the hosted version sits below the latch, so the hosted key alone passes it,
        # but --version is above the latch, whose release followed a flip that hosted its predecessor's pair, so the
        # writer refuses the kept plugin-only layout with nothing written, keyed on the version due.
        major_minor, patch = self.next.rsplit(".", 1)
        above = f"{major_minor}.{int(patch) + 1}"
        self.host_plugin_only(self.current)
        with unittest.mock.patch.object(writer, "FIRST_PAIRED_VERSION", self.next):
            before = self.tree_bytes()
            code, err = self.main_code("--version", above, "--checksum", ZEROS, "--date", "2026-12-13")
            self.assertEqual(code, 2, err)
            self.assertIn(f"set-release-links: site/downloads hosts only the plugin zip of version {self.current} "
                          f"(the plugin-only layout), but this run leaves version {above} current; above version "
                          f"{self.next} the site hosts a release pair in every state, so check 9 of "
                          f"tools/check-release-links.py would fail; restore the previously hosted files, or pass "
                          f"the published release checksum (--checksum) and --plugin-checksum", err)
            self.assertEqual(self.tree_bytes(), before)

    def test_the_pre_tag_window_at_the_latch_keeps_the_hosted_version(self):
        # The window that models main: SKILL.md at the latch (self.next) with the previous version (self.current)
        # hosted plugin-only, below the latch, so the placeholder keeping run and both gates pass until the flip at
        # the latch hosts the pair.
        self.host_plugin_only(self.current)
        with unittest.mock.patch.object(writer, "FIRST_PAIRED_VERSION", self.next), \
                unittest.mock.patch.object(gate, "FIRST_PAIRED_VERSION", self.next), \
                unittest.mock.patch.object(headers_gate, "FIRST_PAIRED_VERSION", self.next):
            code, err = self.main_code("--version", self.next, "--checksum", ZEROS, "--date", "2026-12-13")
            self.assertEqual(code, 0, err)
            self.assertEqual(self.gate_code(), 0)

    def test_below_the_latch_the_published_kept_plugin_only_layout_passes_the_writer_and_the_gate(self):
        # The plugin-only half of the kept layouts: the hosted version (self.next) is below the latch and
        # --version (self.next) is not above it, so the published keeping run and check 9 pass; once --version is
        # above the latch the same layout is refused
        # (test_a_placeholder_keeping_run_above_the_latch_cannot_keep_the_plugin_only_layout).
        major_minor, patch = self.next.rsplit(".", 1)
        above = f"{major_minor}.{int(patch) + 1}"
        plugin = self.host_zip(self.next)
        (self.root / "site/downloads/SHA256SUMS").write_text(
            f"{'a' * 64}  cleanlanguage-{self.next}.zip\n{plugin}  cleanlanguage-plugin-{self.next}.zip\n",
            encoding="utf-8")
        with unittest.mock.patch.object(writer, "FIRST_PAIRED_VERSION", above), \
                unittest.mock.patch.object(gate, "FIRST_PAIRED_VERSION", above), \
                unittest.mock.patch.object(headers_gate, "FIRST_PAIRED_VERSION", above):
            code, err = self.main_code(*self.published_args())
            self.assertEqual(code, 0, err)
            self.assertEqual(self.gate_code(), 0)

    def test_below_the_latch_the_published_kept_unhosted_layout_passes_the_writer_and_the_gate(self):
        # The unhosted half of the kept layouts: nothing is hosted (the fixture's unhost) and --version
        # (self.next) is below the latch, so the published keeping run and check 9 pass, as the committed tree's
        # unhosted state did before pairs; at or above the latch the same run is refused
        # (test_a_published_run_in_the_unhosted_state_at_the_latch_is_refused).
        major_minor, patch = self.next.rsplit(".", 1)
        above = f"{major_minor}.{int(patch) + 1}"
        self.assertFalse((self.root / "site/downloads/SHA256SUMS").exists())
        with unittest.mock.patch.object(writer, "FIRST_PAIRED_VERSION", above), \
                unittest.mock.patch.object(gate, "FIRST_PAIRED_VERSION", above), \
                unittest.mock.patch.object(headers_gate, "FIRST_PAIRED_VERSION", above):
            code, err = self.main_code(*self.published_args())
            self.assertEqual(code, 0, err)
            self.assertEqual(self.gate_code(), 0)

    def test_a_stray_cleanlanguage_entry_is_refused(self):
        (self.root / "site/downloads/cleanlanguage-skill-latest.zip").write_bytes(b"stray")
        before = self.tree_bytes()
        code, err = self.main_code("--version", self.next, "--checksum", ZEROS, "--date", "2026-12-13")
        self.assertEqual(code, 2, err)
        self.assertIn("set-release-links: site/downloads/cleanlanguage-skill-latest.zip is hosted, but it is not "
                      "SHA256SUMS, a hosted instructions file or a version-named zip or .zip.sha256 sidecar of a "
                      "hosted family, so check 9 of tools/check-release-links.py would fail; remove it in the same "
                      "pull request", err)
        self.assertEqual(self.tree_bytes(), before)


class PairedWriterTest(unittest.TestCase):
    """The writer's side of the paired layout: a flip whose tree commits the published skill zip beside the plugin
    zip hosts the complete pair (both sidecars written, the skill-side redirect lines, the owned header rules and
    static_files entries), the placeholder run of the next release sends /download/checksum to the hosted sidecar
    of the kept skill zip until the flip to that release, a flip
    refuses a committed skill zip that does not hash to --checksum, and a keeping run refuses
    a kept sidecar that does not give its zip's digest, a kept family entry that is no pair file, a kept pair above
    the current version, a SHA256SUMS naming a version with no hosted pair file and a 6th kept pair; and a --version
    that is not X.Y.Z in canonical form is refused before any write."""

    setUp = WriterTest.setUp
    tearDown = WriterTest.tearDown
    gate_code = WriterTest.gate_code
    tree_bytes = WriterTest.tree_bytes
    REPO = WriterTest.REPO
    INPUTS = WriterTest.INPUTS

    def run_writer(self, argv: list[str]) -> tuple[int, str]:
        err = io.StringIO()
        with unittest.mock.patch("sys.argv", ["set-release-links.py", *argv]), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            try:
                code = writer.main()
            except SystemExit as stop:
                code = stop.code
        return code, err.getvalue()

    def commit_pair_zips(self) -> tuple[str, str]:
        downloads = self.root / "site" / "downloads"
        downloads.mkdir(parents=True, exist_ok=True)
        skill, plugin = b"skill zip bytes\n", b"plugin zip bytes\n"
        (downloads / f"cleanlanguage-{self.next}.zip").write_bytes(skill)
        (downloads / f"cleanlanguage-plugin-{self.next}.zip").write_bytes(plugin)
        return hashlib.sha256(skill).hexdigest(), hashlib.sha256(plugin).hexdigest()

    def flip_argv(self, checksum: str, plugin_checksum: str) -> list[str]:
        return ["--version", self.next, "--checksum", checksum, "--date", "2026-12-13",
                "--plugin-checksum", plugin_checksum]

    def test_the_flip_hosts_the_pair(self):
        skill_sum, plugin_sum = self.commit_pair_zips()
        code, err = self.run_writer(self.flip_argv(skill_sum, plugin_sum))
        self.assertEqual(code, 0, err)
        downloads = self.root / "site" / "downloads"
        self.assertEqual((downloads / f"cleanlanguage-{self.next}.zip.sha256").read_text(encoding="utf-8"),
                         f"{skill_sum}  cleanlanguage-{self.next}.zip\n")
        self.assertEqual((downloads / f"cleanlanguage-plugin-{self.next}.zip.sha256").read_text(encoding="utf-8"),
                         f"{plugin_sum}  cleanlanguage-plugin-{self.next}.zip\n")
        redirects = (self.root / "site" / "_redirects").read_text(encoding="utf-8")
        target = f"/downloads/cleanlanguage-{self.next}.zip"
        for line in (f"/claude/download {target} 302\n", f"/download {target} 302\n",
                     f"/downloads/cleanlanguage-skill-latest.zip {target} 302\n"):
            self.assertIn(line, redirects)
        headers = (self.root / "site" / "_headers").read_text(encoding="utf-8")
        self.assertIn(f"/downloads/cleanlanguage-{self.next}.zip.sha256\n  Content-Type: text/plain; charset=utf-8\n"
                      f"  X-Robots-Tag: noindex\n  Cache-Control: {writer.LONG_CACHE}\n", headers)
        statics = (self.root / "site-src" / "site.json").read_text(encoding="utf-8")
        for name in writer.pair_names(self.next):
            self.assertIn(f'"downloads/{name}"', statics)
        self.assertEqual(self.gate_code(), 0)
        # The keeping run after the flip is a no-op (the gensrc form stays idempotent).
        code, err = self.run_writer(["--version", self.next, "--checksum", skill_sum, "--date", "2026-12-13",
                                     "--check"])
        self.assertEqual(code, 0, err)

    def checksum_line(self) -> str:
        """The /download/checksum line of the copy's site/_redirects, which must hold exactly 1."""
        lines = [line for line in (self.root / "site" / "_redirects").read_text(encoding="utf-8").split("\n")
                 if line.startswith("/download/checksum ")]
        self.assertEqual(len(lines), 1, lines)
        return lines[0]

    def test_the_bump_after_a_flip_sends_the_checksum_path_to_the_hosted_sidecar(self):
        # A flip to self.next, the bump to the release after it, and the flip to that release, each by the writer's
        # main, with the gate run on each tree. Published, /download/checksum names the published .sha256 of the
        # release; in the paired pre-tag window between them it names the hosted sidecar of the zip that /download
        # and /claude/download name, and site/_redirects holds no release-asset URL.
        url = "https://github.com/jposluns/cleanlanguage/releases/download/v{v}/cleanlanguage-{v}.zip.sha256"
        self.flipped()
        self.assertEqual(self.checksum_line(), "/download/checksum " + url.format(v=self.next) + " 302")
        self.assertEqual(self.gate_code(), 0)
        due = self.later(1)
        skill = self.root / "cleanlanguage/skills/cleanlanguage/SKILL.md"
        text, found = re.subn(r"^Version: [0-9.]+", "Version: " + due, skill.read_text(encoding="utf-8"), count=1,
                              flags=re.M)
        self.assertEqual(found, 1)
        skill.write_text(text, encoding="utf-8")
        code, err = self.run_writer(["--version", due, "--checksum", ZEROS, "--date", "2026-12-14"])
        self.assertEqual(code, 0, err)
        hosted = f"/downloads/cleanlanguage-{self.next}.zip"
        redirects = (self.root / "site" / "_redirects").read_text(encoding="utf-8")
        for line in (f"/claude/download {hosted} 302", f"/download {hosted} 302",
                     f"/download/checksum {hosted}.sha256 302"):
            self.assertEqual(redirects.split("\n").count(line), 1, line)
        self.assertNotIn("github.com", redirects)
        self.assertEqual(self.gate_code(), 0)
        # The published .sha256 of the release due, which the writer wrote there before, now fails the gate.
        (self.root / "site" / "_redirects").write_text(
            redirects.replace(f"/download/checksum {hosted}.sha256 302\n",
                              "/download/checksum " + url.format(v=due) + " 302\n"), encoding="utf-8")
        self.assertEqual(self.gate_code(), 1)
        downloads = self.root / "site" / "downloads"
        skill_zip, plugin_zip = b"skill zip of the release due\n", b"plugin zip of the release due\n"
        (downloads / f"cleanlanguage-{due}.zip").write_bytes(skill_zip)
        (downloads / f"cleanlanguage-plugin-{due}.zip").write_bytes(plugin_zip)
        code, err = self.run_writer(["--version", due, "--checksum", hashlib.sha256(skill_zip).hexdigest(),
                                     "--date", "2026-12-15", "--plugin-checksum",
                                     hashlib.sha256(plugin_zip).hexdigest()])
        self.assertEqual(code, 0, err)
        self.assertEqual(self.checksum_line(), "/download/checksum " + url.format(v=due) + " 302")
        self.assertEqual(self.gate_code(), 0)

    def test_only_the_paired_window_moves_the_checksum_line(self):
        # redirects_body with window: the unhosted and the plugin-only layout keep every byte, and the paired
        # layout changes the /download/checksum line alone, to the hosted sidecar.
        zip_url = URL.format(v="1.0.14")
        for hosted, paired in ((None, False), ("1.0.13", False)):
            self.assertEqual(writer.redirects_body(zip_url, zip_url + ".sha256", hosted, paired, True),
                             writer.redirects_body(zip_url, zip_url + ".sha256", hosted, paired))
        published = writer.redirects_body(zip_url, zip_url + ".sha256", "1.0.13", True)
        self.assertEqual(published.count(f"/download/checksum {zip_url}.sha256 302\n"), 1)
        self.assertEqual(writer.redirects_body(zip_url, zip_url + ".sha256", "1.0.13", True, True),
                         published.replace(f"/download/checksum {zip_url}.sha256 302\n",
                                           "/download/checksum /downloads/cleanlanguage-1.0.13.zip.sha256 302\n"))

    def test_the_unhosted_lines_of_each_state_are_the_writers(self):
        # unhosted_redirect_lines derives, from what the writer writes in each hosted state, the paired pre-tag
        # window included, the lines the writer writes for the same release while nothing is hosted.
        zip_url = URL.format(v="1.0.14")
        unhosted = writer.redirects_body(zip_url, zip_url + ".sha256")
        for hosted, paired, window in ((None, False, False), ("1.0.13", False, False), ("1.0.13", True, False),
                                       ("1.0.13", True, True)):
            with self.subTest(hosted=hosted, paired=paired, window=window):
                body = writer.redirects_body(zip_url, zip_url + ".sha256", hosted, paired, window)
                self.assertEqual("\n".join(unhosted_redirect_lines(body.split("\n"), zip_url)), unhosted)

    def test_a_flip_with_a_mismatched_skill_zip_is_refused(self):
        _, plugin_sum = self.commit_pair_zips()
        code, err = self.run_writer(self.flip_argv("a" * 64, plugin_sum))
        self.assertEqual(code, 2, err)
        self.assertIn(f"site/downloads/cleanlanguage-{self.next}.zip hashes to", err)
        self.assertIn("not to the --checksum", err)
        self.assertFalse((self.root / "site" / "downloads" / "SHA256SUMS").exists())

    def test_a_flip_without_the_skill_zip_is_refused(self):
        # Every published flip hosts the pair: with only the plugin zip committed, the run is refused (exit 2),
        # says to commit the published skill zip, and writes nothing, so a plugin-only flip cannot recur.
        downloads = self.root / "site" / "downloads"
        downloads.mkdir(parents=True, exist_ok=True)
        plugin = b"plugin zip bytes\n"
        (downloads / f"cleanlanguage-plugin-{self.next}.zip").write_bytes(plugin)
        code, err = self.run_writer(self.flip_argv("a" * 64, hashlib.sha256(plugin).hexdigest()))
        self.assertEqual(code, 2, err)
        self.assertIn(f"site/downloads/cleanlanguage-{self.next}.zip does not exist; commit the published skill zip "
                      "beside the plugin zip to host the pair, and pass", err)
        self.assertFalse((downloads / "SHA256SUMS").exists())

    def test_a_kept_sidecar_with_another_digest_is_refused(self):
        skill_sum, plugin_sum = self.commit_pair_zips()
        code, err = self.run_writer(self.flip_argv(skill_sum, plugin_sum))
        self.assertEqual(code, 0, err)
        sidecar = self.root / "site" / "downloads" / f"cleanlanguage-{self.next}.zip.sha256"
        sidecar.write_text(f"{'b' * 64}  cleanlanguage-{self.next}.zip\n", encoding="utf-8")
        code, err = self.run_writer(["--version", self.next, "--checksum", skill_sum, "--date", "2026-12-13"])
        self.assertEqual(code, 2, err)
        self.assertIn(f"site/downloads/cleanlanguage-{self.next}.zip.sha256 does not name "
                      f"site/downloads/cleanlanguage-{self.next}.zip with its digest", err)

    def flipped(self) -> list[str]:
        """Flip the copy to self.next, hosting its pair, and return the argv of the keeping run that follows."""
        skill_sum, plugin_sum = self.commit_pair_zips()
        code, err = self.run_writer(self.flip_argv(skill_sum, plugin_sum))
        self.assertEqual(code, 0, err)
        return ["--version", self.next, "--checksum", skill_sum, "--date", "2026-12-13"]

    def host_pair(self, version: str) -> None:
        """Commit the complete pair of version in the copy: both zips, each with the sidecar giving its digest."""
        for name in (f"cleanlanguage-{version}.zip", f"cleanlanguage-plugin-{version}.zip"):
            data = f"{name}\n".encode("ascii")
            (self.root / "site" / "downloads" / name).write_bytes(data)
            (self.root / "site" / "downloads" / f"{name}.sha256").write_text(
                f"{hashlib.sha256(data).hexdigest()}  {name}\n", encoding="utf-8")

    def assert_refused_unchanged(self, argv: list[str], reason: str) -> None:
        """The run with argv, written and with --check, exits 2 with reason and leaves every file as it was."""
        for check in (False, True):
            with self.subTest(argv[1], check=check):
                before = self.tree_bytes()
                code, err = self.run_writer(argv + (["--check"] if check else []))
                self.assertEqual(code, 2, err)
                self.assertIn(f"set-release-links: {reason}", err)
                self.assertEqual(self.tree_bytes(), before)

    def later(self, steps: int) -> str:
        major_minor, patch = self.next.rsplit(".", 1)
        return f"{major_minor}.{int(patch) + steps}"

    def test_a_version_not_in_canonical_form_is_refused_before_any_write(self):
        # The pair of self.next is hosted and published, and SKILL.md then names that release with a leading zero
        # in its patch number. The placeholder run for that spelling is refused (exit 2) with nothing written: the
        # bound of the pre-tag window cannot compare it, and without the refusal in main the run wrote it (exit 0)
        # beside a SHA256SUMS naming the same release. The other spellings that version_key cannot read are refused
        # with the same reason.
        self.flipped()
        major_minor, patch = self.next.rsplit(".", 1)
        alias = f"{major_minor}.0{patch}"
        skill = self.root / "cleanlanguage/skills/cleanlanguage/SKILL.md"
        text, found = re.subn(r"^Version: [0-9.]+", "Version: " + alias, skill.read_text(encoding="utf-8"), count=1,
                              flags=re.M)
        self.assertEqual(found, 1)
        skill.write_text(text, encoding="utf-8")
        for version in (alias, "0" + self.next, major_minor, self.next + ".0", self.next + "."):
            self.assertIsNone(writer.version_key(version))
            self.assert_refused_unchanged(
                ["--version", version, "--checksum", ZEROS, "--date", "2026-12-13"],
                f"{version!r} is not X.Y.Z in canonical form: 3 numbers that int() reads, none with a leading zero\n")

    def test_a_kept_family_entry_that_is_no_pair_file_is_refused(self):
        argv = self.flipped()
        (self.root / "site" / "downloads" / "cleanlanguage-plugin-latest.zip").write_bytes(b"stray")
        self.assert_refused_unchanged(
            argv, "site/downloads/cleanlanguage-plugin-latest.zip is hosted, but it is not a version-named zip or "
                  ".zip.sha256 sidecar of a hosted pair, so check 9 of tools/check-release-links.py would fail; "
                  "remove it in the same pull request\n")

    def test_a_kept_pair_above_the_current_version_is_refused(self):
        argv = self.flipped()
        self.host_pair(self.later(1))
        self.assert_refused_unchanged(
            argv, f"site/downloads hosts the pair of version {self.later(1)}, but this run leaves version "
                  f"{self.next} current; no hosted version may be above the current version, so check 9 of "
                  "tools/check-release-links.py would fail; remove that pair's files in the same pull request\n")

    def test_a_kept_sums_that_names_a_version_with_no_hosted_pair_file_is_refused(self):
        # SHA256SUMS names the version after self.next, none of whose 4 files is hosted beside the pair of
        # self.next, and the placeholder run for the version after that one keeps it.
        self.flipped()
        (self.root / "site" / "downloads" / "SHA256SUMS").write_text(
            f"{'a' * 64}  cleanlanguage-{self.later(1)}.zip\n{'b' * 64}  cleanlanguage-plugin-{self.later(1)}.zip\n",
            encoding="utf-8")
        self.assert_refused_unchanged(
            ["--version", self.later(2), "--checksum", ZEROS, "--date", "2026-12-13"],
            f"site/downloads/SHA256SUMS names version {self.later(1)}, but no file of its pair is hosted; host the "
            "complete pair, or pass the published release checksum (--checksum) and --plugin-checksum")

    def test_a_sixth_kept_pair_is_refused(self):
        argv = self.flipped()
        for patch in range(1, 6):
            self.host_pair(f"0.0.{patch}")
        self.assert_refused_unchanged(
            argv, "6 version pairs are hosted, but at most 5 may be; remove the oldest version's files, "
                  "site/downloads/cleanlanguage-0.0.1.zip, site/downloads/cleanlanguage-0.0.1.zip.sha256, "
                  "site/downloads/cleanlanguage-plugin-0.0.1.zip, "
                  "site/downloads/cleanlanguage-plugin-0.0.1.zip.sha256, in the same pull request\n")


class SiteEntryTypeTest(unittest.TestCase):
    """The site walk refuses (exit 3), naming the path, each entry under site/ that is a symbolic link, whatever it
    points at, or that is neither a regular file nor a folder, so check 6 and every check that reads the walk's
    files never skips it and never reads through it; and a page that becomes a symbolic link or a folder after the walk
    is refused (exit 3) by the os.lstat before check 6 reads it; on the fixture of ReleaseSourceTest (SKILL.md 1.0.14)."""

    NAMES = ReleaseSourceTest.NAMES
    setUp = ReleaseSourceTest.setUp
    tearDown = ReleaseSourceTest.tearDown
    write = staticmethod(ReleaseSourceTest.write)
    run_gate = ReleaseSourceTest.run_gate

    def assert_refused(self, relative: str, reason: str) -> None:
        code, output = self.run_gate()
        self.assertEqual(code, 3, output)
        self.assertIn(f"check-release-links: {relative} {reason}", output)

    def test_a_link_to_a_page_that_links_at_another_version_is_refused(self):
        stale = gate.REPO_ROOT / "elsewhere" / "stale.html"
        self.write(stale, '<a href="' + URL.format(v="1.0.1") + '">x</a>\n')
        (gate.SITE_ROOT / "extra.html").symlink_to(stale)
        self.assert_refused("site/extra.html", "is a symbolic link")

    def test_a_link_to_a_folder_is_refused(self):
        folder = gate.REPO_ROOT / "elsewhere"
        self.write(folder / "index.html", '<a href="' + URL.format(v="1.0.1") + '">x</a>\n')
        (gate.SITE_ROOT / "linked").symlink_to(folder, target_is_directory=True)
        self.assert_refused("site/linked", "is a symbolic link")

    def test_a_link_to_a_missing_target_is_refused(self):
        (gate.SITE_ROOT / "missing.html").symlink_to(gate.REPO_ROOT / "absent.html")
        self.assert_refused("site/missing.html", "is a symbolic link")

    @unittest.skipUnless(hasattr(os, "mkfifo"), "needs os.mkfifo")
    def test_a_fifo_is_refused(self):
        os.mkfifo(gate.SITE_ROOT / "pipe")
        self.assert_refused("site/pipe", "is neither a regular file nor a folder")

    def test_a_page_that_becomes_a_link_or_a_folder_after_the_walk_is_refused(self):
        # The walk lists site/extra.html as a regular file; a hook on os.lstat then replaces it, before the gate's
        # own os.lstat of it runs, by a symbolic link to a copy of it or by a folder, as a change between the 2 steps
        # would, and the real os.lstat classifies what is there.
        real_lstat = os.lstat
        for kind in ("link", "folder"):
            with self.subTest(kind):
                self.tearDown()
                self.setUp()
                page = gate.SITE_ROOT / "extra.html"
                text = '<a href="' + URL.format(v="1.0.14") + '">x</a>\n'
                self.write(page, text)
                code, output = self.run_gate()
                self.assertEqual(code, 0, output)
                swapped = []

                def replace_then_lstat(path, *args, **kwargs):
                    if Path(path) == page and not swapped:
                        swapped.append(path)
                        page.unlink()
                        if kind == "link":
                            copy = gate.REPO_ROOT / "elsewhere" / "extra.html"
                            self.write(copy, text)
                            page.symlink_to(copy)
                        else:
                            page.mkdir()
                    return real_lstat(path, *args, **kwargs)

                with unittest.mock.patch.object(gate.os, "lstat", replace_then_lstat):
                    self.assert_refused("site/extra.html", "is not a regular file")
                self.assertEqual(swapped, [page])


# The 4 tools that give flip, publish or pin advice. Each carries its own copy of flip_steps(), with the same name
# and output, so the advice each tool gives itself does not depend on loading tools/build-site.py, which the writer
# and the 2 gates load only to render pages. On 1 path a tool passes on another tool's flip advice: when
# tools/check-release-checksum-live.py renders the verify page for a checksum close to the zero placeholder, it
# reports the generator's own refusal, whose steps come from the generator's copy. The pin case,
# test_flip_steps_returns_the_pinned_steps_in_each_tool, catches any drift between the copies, and FlipAdviceTest
# holds each advice site of the 4 to a call of it.
FLIP_ADVICE_TOOLS = ("tools/set-release-links.py", "tools/check-release-links.py",
                     "tools/check-release-checksum-live.py", "tools/build-site.py")


class FlipAdviceTest(unittest.TestCase):
    """The steps of the post-release flip are written in 1 place in each tool that gives flip, publish or pin
    advice, flip_steps(), and every advice site of those tools names them by calling it."""

    ROOT = Path(__file__).resolve().parent.parent
    # A site is advice when its text matches this: a field that calls flip_steps(), flip, flips or flipped, the
    # word publish, --checksum, --plugin-checksum or --flat-checksum, pin with checksum later in the same
    # clause, or commit or committed with zip in the same clause, either way round.
    ADVICE = re.compile(r"\{flip_steps\(\)\}|\bflip(?:s|ped)?\b|\bpublish\b|--checksum|--plugin-checksum|"
                        r"--flat-checksum|"
                        r"\bpin\b[^.;]*\bchecksum|\bcommit(?:ted)?\b[^.;]*\bzip\b|\bzip\b[^.;]*\bcommit(?:ted)?\b",
                        re.IGNORECASE)
    # The closed list of sites the rule finds that are not advice: the file, the first words of the text, and the
    # reason. Each entry must still match a site.
    NOT_ADVICE = (
        ("tools/set-release-links.py", "Point the site at a release:",
         "the module docstring, which describes the writer and gives no step to a user"),
        ("tools/set-release-links.py", "Refuse (exit 2) when site/downloads/cleanlanguage-plugin-<version>.zip, the "
         "plugin zip that the committed",
         "the docstring of check_kept_plugin, which describes a refusal and gives no step; its refusal calls "
         "flip_steps()"),
        ("tools/set-release-links.py", "{name} hashes to {digest}, not to the --plugin-checksum",
         "a refusal reason: the committed zip has other bytes; it gives no flip, publish or pin step"),
        ("tools/set-release-links.py", "{name} hashes to {digest}, not to the --checksum",
         "a refusal reason: the committed skill zip has other bytes; it gives no flip, publish or pin step"),
        ("tools/set-release-links.py", "Refuse unless site/downloads/cleanlanguage-<version>.zip is a regular file "
         "that hashes to checksum",
         "the docstring of check_hosted_skill, which describes a refusal and gives no step; its refusal calls "
         "flip_steps()"),
        ("tools/set-release-links.py", "Refuse unless the flat zip of a run with --plugin-checksum is as due",
         "the docstring of check_hosted_flat, which describes refusals and gives no step; its refusals of a missing "
         "option and of a missing zip call flip_steps()"),
        ("tools/set-release-links.py", "--flat-checksum is refused for version {version}: ",
         "a refusal reason: the version is not due; it gives no flip, publish or pin step"),
        ("tools/set-release-links.py", "{name} hashes to {digest}, not to the --flat-checksum",
         "a refusal reason: the committed flat zip has other bytes; it gives no flip, publish or pin step"),
        ("tools/set-release-links.py", "SHA-256 of the version-named flat zip, taken only with --plugin-checksum",
         "the help text of --flat-checksum, which describes its value and gives no step"),
        ("tools/set-release-links.py", "--flat-checksum is refused without --plugin-checksum",
         "a refusal reason: the run keeps the hosted version; it gives no flip, publish or pin step"),
        ("tools/set-release-links.py", "The hosted versions, sorted, refused (exit 2) unless the paired layout",
         "the docstring of validate_pairs, which describes refusals and gives no step; its refusals call "
         "flip_steps()"),
        ("tools/set-release-links.py", "SHA-256 of the version-named plugin zip, once the release's skill and plugin "
         "zips are committed",
         "the help text of --plugin-checksum, which describes its value and gives no step"),
        ("tools/set-release-links.py", "--plugin-checksum is refused while --checksum is the zero placeholder",
         "a refusal reason: the plugin side waits for the release; it gives no flip, publish or pin step"),
        ("tools/check-release-links.py", "Check that every release link on the site",
         "the module docstring, which describes the gate and gives no step to a user"),
        ("tools/check-release-links.py", "site-src/site.json names base {base}, so a draft is staged:",
         "the draft advice, which describes what each writer writes and names promotion as the remedy, not a flip"),
        ("tools/check-release-checksum-live.py", "Fail if the site's published checksum",
         "the module docstring, which describes the gate and gives no step to a user"),
        ("tools/check-release-checksum-live.py", "tag {tag} exists but release {tag}, the version SKILL.md names,",
         "a could-not-verify report whose remedy is a rerun once a release run completes, not a flip"),
        ("tools/check-release-checksum-live.py", "check-release-checksum-live: could not verify: tag {tag} exists",
         "a could-not-verify report whose remedy is a rerun once a release run completes, not a flip"),
    )

    def test_flip_steps_returns_the_pinned_steps_in_each_tool(self):
        """flip_steps() takes no argument, so the call with none is its only set of arguments; in each of the 4 tools
        it returns the text written here."""
        pinned = ("the published release checksum (--checksum) and --plugin-checksum, with the published skill and "
                  "plugin zips of the release committed under site/downloads/, and --flat-checksum (the SHA-256 of "
                  "the published flat zip) "
                  "with that zip committed beside them only for a version that is not below FIRST_FLAT_VERSION of "
                  "tools/set-release-links.py, for none while that is empty, every "
                  "file of an incomplete hosted pair removed, and every file of the oldest version removed when "
                  "more than 5 versions would stay, in 1 pass")
        for relative in FLIP_ADVICE_TOOLS:
            with self.subTest(relative):
                path = self.ROOT / relative
                spec = importlib.util.spec_from_file_location("flip_steps_of_" + path.stem.replace("-", "_"), path)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                self.assertEqual(list(inspect.signature(module.flip_steps).parameters), [])
                self.assertEqual(module.flip_steps(), pinned)

    @staticmethod
    def site_text(node: ast.AST) -> str:
        """The text of a str constant, or of an f-string with each field shown as {expression}."""
        if isinstance(node, ast.Constant):
            return node.value
        return "".join(part.value if isinstance(part, ast.Constant) else "{" + ast.unparse(part.value) + "}"
                       for part in node.values)

    def advice_sites(self, relative: str) -> list[tuple[int, str, bool]]:
        """Each site of the tool at relative that the rule finds: its first line, its text and whether its
        statement calls flip_steps()."""
        tree = ast.parse((self.ROOT / relative).read_text(encoding="utf-8"))
        parents = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
        inner = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.JoinedStr):
                for part in node.values:
                    inner.add(part)
                    if isinstance(part, ast.FormattedValue) and part.format_spec is not None:
                        inner.add(part.format_spec)
        sites = []
        for node in ast.walk(tree):
            if node in inner or not (isinstance(node, ast.JoinedStr) or
                                     (isinstance(node, ast.Constant) and isinstance(node.value, str))):
                continue
            text = self.site_text(node)
            if not self.ADVICE.search(text) or re.fullmatch(r"--[a-z-]+ ?", text):
                continue
            up, own = node, False
            while up in parents:
                up = parents[up]
                own = own or (isinstance(up, ast.FunctionDef) and up.name == "flip_steps")
            if own:
                continue
            statement = node
            while not isinstance(statement, ast.stmt):
                statement = parents[statement]
            calls = any(isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == "flip_steps"
                        for call in ast.walk(statement))
            sites.append((node.lineno, text, calls))
        return sites

    def test_every_flip_publish_or_pin_advice_site_calls_flip_steps(self):
        """Every flip, publish or pin advice site of the 4 tools calls flip_steps() in its own statement.

        Detection rule: a site is every str constant and every f-string of the tool's source, as ast reads it (so
        adjacent literals are joined as the parser joins them, and the parts of an f-string are read only as that
        f-string), with each f-string field shown as {expression}, whose text matches ADVICE, except a text that is
        only an option name (such as "--checksum", as argparse or a refusal prefix takes it) and the source of
        flip_steps() itself. A site passes when the smallest statement holding it calls flip_steps(). A site that
        fails is a failure unless an entry of NOT_ADVICE, the closed list, names its file and the first words of its
        text; an entry that matches no site is a failure too. Each tool must hold at least 1 site that calls
        flip_steps(), so the rule cannot pass on a tool it no longer reads."""
        problems = []
        matched = set()
        for relative in FLIP_ADVICE_TOOLS:
            sites = self.advice_sites(relative)
            if not any(calls for _, _, calls in sites):
                problems.append(f"{relative}: no advice site calls flip_steps()")
            for line, text, calls in sites:
                if calls:
                    continue
                entries = [entry for entry in self.NOT_ADVICE if entry[0] == relative and text.startswith(entry[1])]
                matched.update(entries)
                if not entries:
                    problems.append(f"{relative}:{line}: advice that does not call flip_steps(): "
                                    f"{' '.join(text.split())[:160]}")
        for entry in self.NOT_ADVICE:
            if entry not in matched:
                problems.append(f"{entry[0]}: the entry {entry[1]!r} of NOT_ADVICE matches no site")
        self.assertEqual(problems, [])


def function_text(relative: str, name: str) -> str:
    """The source text of the top-level function ``name`` of the tool at ``relative``."""
    path = Path(__file__).resolve().parent.parent / relative
    source = path.read_text(encoding="utf-8")
    found = [node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef) and node.name == name]
    if len(found) != 1:
        raise AssertionError(f"{relative} defines {len(found)} top-level functions named {name}")
    return ast.get_source_segment(source, found[0])


def assignment_pattern(relative: str, name: str) -> str:
    """The pattern text of the re.compile call assigned to ``name`` at the top level of the tool at ``relative``, as a
    str (a bytes pattern decoded as ASCII)."""
    path = Path(__file__).resolve().parent.parent / relative
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and [getattr(target, "id", None) for target in node.targets] == [name]:
            value = ast.literal_eval(node.value.args[0])
            return value.decode("ascii") if isinstance(value, bytes) else value
    raise AssertionError(f"{relative} assigns no {name}")


def assignment_text(relative: str, name: str):
    """The literal value assigned to ``name`` at the top level of the tool at ``relative``."""
    path = Path(__file__).resolve().parent.parent / relative
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and [getattr(target, "id", None) for target in node.targets] == [name]:
            return ast.literal_eval(node.value)
    raise AssertionError(f"{relative} assigns no {name}")


# The tools that carry the pair latch: the writer and check 9 refuse the unhosted layout whenever the release due
# is not below FIRST_PAIRED_VERSION and the plugin-only layout whenever the hosted version is not below it or the
# release due is above it (above_first_paired), in every state, the pre-tag placeholder window included, so only
# the latch release's own pre-tag window may keep its predecessor hosted plugin-only; the live gate keys the
# unhosted layout on the verify page's version and the plugin-only layout on the hosted version and the release
# due (the SKILL.md version in the pre-tag state, the page's release otherwise); check 7 reads no release version
# and holds the layout paired once any skill-family file or .zip.sha256 sidecar is hosted anywhere (then every
# hosted version is a complete pair), demands the pair of any hosted pair member at or above the latch, otherwise
# keeps at most 1 lone plugin zip, and demands SHA256SUMS exactly while any family name is hosted (check 7 reads
# only site/_headers and site/downloads, so the unhosted layout is held by the other 3).
LATCH_TOOLS = ("tools/set-release-links.py", "tools/check-release-links.py", "tools/check-headers.py",
               "tools/check-release-checksum-live.py")


class SharedTextTest(unittest.TestCase):
    """Texts that 2, 3 or 4 tools each carry, held equal, so no copy drifts from the others."""

    def test_the_version_helper_is_1_text_in_the_4_tools(self):
        texts = {relative: function_text(relative, "version_key") for relative in LATCH_TOOLS}
        self.assertEqual(len(set(texts.values())), 1, texts)
        self.assertEqual(writer.version_key("1.0.15"), (1, 0, 15))
        self.assertLess(writer.version_key("1.0.9"), writer.version_key("1.0.10"))
        self.assertIsNone(writer.version_key("1.0"))
        # Canonical components only: a leading-zero alias of a hosted version is incomparable, so every gate
        # refuses it instead of reading it as the same number.
        self.assertIsNone(writer.version_key("1.0.019"))
        self.assertIsNone(writer.version_key("01.0.19"))

    def test_the_sums_lines_pattern_is_1_text_in_the_3_tools(self):
        texts = {relative: assignment_pattern(relative, "SUMS_LINES")
                 for relative in ("tools/set-release-links.py", "tools/check-release-links.py",
                                  "tools/check-release-checksum-live.py")}
        self.assertEqual(len(set(texts.values())), 1, texts)

    def test_the_plugin_sentence_pattern_is_1_text_in_the_writer_and_the_gate(self):
        # The writer sets the number that check 10 reads, so both read 1 sentence: the pattern is 1 text in the 2
        # tools, it reads the sentence of the fixtures, and its 1 group is the release number.
        texts = {relative: assignment_pattern(relative, "PLUGIN_SENTENCE")
                 for relative in ("tools/set-release-links.py", "tools/check-release-links.py")}
        self.assertEqual(len(set(texts.values())), 1, texts)
        self.assertEqual(writer.PLUGIN_SENTENCE.pattern, gate.PLUGIN_SENTENCE.pattern)
        self.assertEqual(gate.PLUGIN_SENTENCE.findall(SENTENCE.format(v="1.0.14")), ["1.0.14"])

    def test_the_owned_rule_pattern_is_1_text_in_the_writer_and_check_7(self):
        self.assertEqual(writer.OWNED_RULE_PATH.pattern, headers_gate.OWNED_PATTERN.pattern)

    def test_the_hosted_skill_line_pattern_is_1_text_in_the_2_gates(self):
        self.assertEqual(assignment_pattern("tools/check-release-links.py", "HOSTED_SKILL_LINE"),
                         assignment_pattern("tools/check-release-checksum-live.py", "HOSTED_SKILL_LINE"))
        # The pattern reads any /downloads/cleanlanguage path other than the plugin family, the real hosted
        # instructions files and the retired instructions redirect names, so a near-miss redirect line is read too,
        # and any /downloads/SHA256SUMS path, which redirects_body of the writer never emits.
        for line, read in (("/downloads/cleanlanguage-1.0.14.zip", True),
                           ("/downloads/SHA256SUMS /downloads/cleanlanguage-instructions.md 302", True),
                           ("/downloads/SHA256SUMS.bak x 302", True),
                           ("/downloads/cleanlanguage-instructions-5k.md x 302", True),
                           ("/downloads/cleanlanguage-skill-latest.zip", True),
                           ("/downloads/cleanlanguage-latest.zip /downloads/cleanlanguage-instructions.md 302", True),
                           ("/downloads/cleanlanguage.zip", True),
                           ("/downloads/cleanlanguage-instructions.md.bak x 302", True),
                           ("/downloads/cleanlanguage-plugin-latest.zip x 302", False),
                           ("/downloads/cleanlanguage-instructions.md", False),
                           ("/downloads/cleanlanguage-instructions-11k.md x 302", False),
                           ("/downloads/cleanlanguage-instructions.txt /downloads/cleanlanguage-instructions-11k.md "
                            "301", False),
                           ("/downloads/cleanlanguage.md /downloads/cleanlanguage-instructions.md 302", False),
                           ("/downloads/cleanlanguage-short.md x 301", False),
                           ("/downloads/cleanlanguage-8" "k.md x 302", False)):
            with self.subTest(line):
                self.assertEqual(bool(gate.HOSTED_SKILL_LINE.search(line)), read)
        # The retired instructions redirect names are the 6 sources that redirects_body writes under
        # /downloads/cleanlanguage, and no other: each of their lines is passed over, and each of the 10 other names
        # of their shape (an optional -instructions, an optional size or -short label, .md or .txt) is read, as a
        # source and as a target.
        body = writer.redirects_body(URL.format(v="1.0.14"), URL.format(v="1.0.14") + ".sha256")
        retired = [line for line in body.split("\n") if line.startswith("/downloads/cleanlanguage")]
        self.assertEqual(len(retired), 6, retired)
        for line in retired:
            with self.subTest(line):
                self.assertIsNone(gate.HOSTED_SKILL_LINE.search(line))
        for name in ("cleanlanguage.txt", "cleanlanguage-8k.txt", "cleanlanguage-11k.txt", "cleanlanguage-29k.txt",
                     "cleanlanguage-short.txt", "cleanlanguage-instructions-8k.txt",
                     "cleanlanguage-instructions-11k.txt", "cleanlanguage-instructions-29k.txt",
                     "cleanlanguage-instructions-short.md", "cleanlanguage-instructions-short.txt"):
            with self.subTest(name):
                self.assertIsNotNone(gate.HOSTED_SKILL_LINE.search(f"/downloads/{name} /install/ 302"))
                self.assertIsNotNone(gate.HOSTED_SKILL_LINE.search(f"/old /downloads/{name} 302"))

    def test_the_instructions_pattern_is_1_text_in_the_4_tools(self):
        texts = {relative: assignment_pattern(relative, "INSTRUCTIONS") for relative in LATCH_TOOLS}
        self.assertEqual(len(set(texts.values())), 1, texts)
        # Anchored to the 4 committed file names, so a near-miss instructions name, an invented size label
        # included, is never spared as one.
        for name, spared in (("cleanlanguage-instructions.md", True), ("cleanlanguage-instructions-11k.md", True),
                             ("cleanlanguage-instructions-8k.md", True), ("cleanlanguage-instructions-29k.md", True),
                             ("cleanlanguage-instructions", False), ("cleanlanguage-instructions.zip", False),
                             ("cleanlanguage-instructions.md.bak", False), ("cleanlanguage-instructions.txt", False),
                             ("cleanlanguage-instructions-5k.md", False),
                             ("cleanlanguage-instructions-999k.md", False)):
            with self.subTest(name):
                self.assertEqual(bool(writer.INSTRUCTIONS.fullmatch(name)), spared)
                self.assertEqual(bool(gate.INSTRUCTIONS.fullmatch(name)), spared)
                self.assertEqual(bool(headers_gate.INSTRUCTIONS.fullmatch(name)), spared)

    def test_the_first_paired_version_is_1_pinned_value_in_the_4_tools(self):
        # The latch: 1.0.19 is the first release whose post-publish site update hosts the version pair, so from it
        # the writer, check 9 and the live gate refuse the unhosted and the plugin-only layout, each keyed as the
        # shared FIRST_PAIRED_VERSION comment of the 4 tools says. The value is pinned here so a copy
        # cannot drift and a later change to it is a deliberate test change.
        texts = {relative: assignment_text(relative, "FIRST_PAIRED_VERSION") for relative in LATCH_TOOLS}
        self.assertEqual(set(texts.values()), {"1.0.19"}, texts)

    def test_the_below_first_paired_helper_is_1_text_in_the_4_tools(self):
        texts = {relative: function_text(relative, "below_first_paired") for relative in LATCH_TOOLS}
        self.assertEqual(len(set(texts.values())), 1, texts)
        self.assertTrue(writer.below_first_paired("1.0.18"))
        self.assertFalse(writer.below_first_paired("1.0.19"))
        self.assertFalse(writer.below_first_paired("1.0.20"))
        # An incomparable version is never below the latch, so it fails closed.
        self.assertFalse(writer.below_first_paired("1.0"))
        self.assertFalse(writer.below_first_paired("1.0.018"))

    def test_the_above_first_paired_helper_is_1_text_in_the_3_tools(self):
        # The rollback key above the latch: every release above the first paired one follows a flip that hosted its
        # predecessor's pair, so the writer, check 9 and the live gate refuse a kept plugin-only layout whenever the
        # release due is above the latch, however far below it the hosted version sits.
        texts = {relative: function_text(relative, "above_first_paired")
                 for relative in ("tools/set-release-links.py", "tools/check-release-links.py",
                                  "tools/check-release-checksum-live.py")}
        self.assertEqual(len(set(texts.values())), 1, texts)
        self.assertFalse(writer.above_first_paired("1.0.18"))
        self.assertFalse(writer.above_first_paired("1.0.19"))
        self.assertTrue(writer.above_first_paired("1.0.20"))
        # An incomparable version reads as above the latch, so it fails closed.
        self.assertTrue(writer.above_first_paired("1.0"))
        self.assertTrue(writer.above_first_paired("1.0.019"))

    def test_the_dry_run_mirrors_the_latch(self):
        # tools/release-dry-run.sh carries the latch in bash: first_paired_version mirrors the pinned value, and the
        # eviction of a lone plugin zip runs only while the HEAD version is not above the latch (above_first_paired),
        # so a rolled-back plugin-only tree fails the dry run instead of being evicted silently.
        script = (Path(__file__).resolve().parent / "release-dry-run.sh").read_text(encoding="utf-8")
        self.assertIn(f'first_paired_version="{writer.FIRST_PAIRED_VERSION}"\n', script)
        self.assertIn("\nabove_first_paired() {\n", script)
        self.assertIn('\n  elif above_first_paired "${version}"; then\n', script)

    def test_the_dry_run_latch_helpers_read_a_version_as_the_writer_does(self):
        # Behaviour, beside the text held above: the 2 bash helpers of tools/release-dry-run.sh, taken from the
        # script with its first_paired_version line and with comparable_version, which both call, and run in 1 bash
        # process, succeed for exactly the versions for which below_first_paired and above_first_paired of the
        # writer return True. A version with a number of 19 digits is the exception: the writer compares it, and the
        # bash helpers read it as not below and as above.
        script = (Path(__file__).resolve().parent / "release-dry-run.sh").read_text(encoding="utf-8")
        parts = [re.search(r'^first_paired_version="[0-9.]+"\n', script, re.M).group(0)]
        for name in ("comparable_version", "below_first_paired", "above_first_paired"):
            parts.append(re.search(rf"^{name}\(\) \{{\n.*?^\}}\n", script, re.M | re.S).group(0))
        versions = ("1.0.18", "1.0.19", "1.0.20", "0.9.99", "1.1.0", "2.0.0", "1.0", "1.0.019", "01.0.19",
                    "1.0.19.0", "1.0.x", "", "0.0.999999999999999999")
        too_long = ("0.0.1000000000000000000", "0.1000000000000000000.0")
        probe = "".join(f"below_first_paired '{version}'; printf '%s ' \"$?\"\n"
                        f"above_first_paired '{version}'; printf '%s\\n' \"$?\"\n" for version in versions + too_long)
        done = subprocess.run(["bash", "-c", "".join(parts) + probe], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout, "".join(f"{int(not writer.below_first_paired(version))} "
                                              f"{int(not writer.above_first_paired(version))}\n"
                                              for version in versions) + "1 0\n" * len(too_long), done.stderr)
        for version in too_long:
            self.assertTrue(writer.below_first_paired(version), version)

    def test_the_first_flat_version_is_1_pinned_value_in_every_carrier(self):
        # The flat latch: the 4 tools assign FIRST_FLAT_VERSION, and tools/release-dry-run.sh and
        # tools/release-package.sh each mirror it in their 1 first_flat_version line, 6 carriers. The value is pinned
        # here, 1.0.21, so a copy cannot drift and a later change to it is a deliberate test change;
        # whatever value is pinned, it is empty or X.Y.Z in canonical form, each part with no leading zero and of at
        # most 18 digits (empty_or_canonical). The rule is tried on planted values first: it allows the empty string
        # and exactly the other planted values that comparable_version of tools/release-dry-run.sh reads, so not
        # 1.1, which version_key does not read either, and not a part of 19 digits, which version_key does read. The
        # writer gives its own value to the check 7 module it runs, shown with a planted value that differs from the
        # value the writer carries, whatever that is: that value with .0 after it.
        # When a version is bumped and is not to carry the flat zip after all, the value moves in the 6 carriers and
        # in the literal pinned here with this comment. The new value may only be the empty string, a version not
        # above that of SKILL.md, or its next patch version (test_an_armed_latch_is_reached_or_next). The move
        # belongs in the bump, before the tag: the packager reads its first_flat_version when it builds the release.
        # The sentences of README.md and site-src/README.md that name the value move with it, and with the empty string
        # they go; no test holds those sentences.
        values = {relative: assignment_text(relative, "FIRST_FLAT_VERSION") for relative in LATCH_TOOLS}
        for name in ("release-dry-run.sh", "release-package.sh"):
            with self.subTest(name):
                script = (Path(__file__).resolve().parent / name).read_text(encoding="utf-8")
                mirrored = re.findall(r"^first_flat_version=(.*)\n", script, re.M)
                self.assertEqual(mirrored, [f'"{values["tools/set-release-links.py"]}"'])
        self.assertEqual(set(values.values()), {"1.0.21"}, values)

        def empty_or_canonical(value: str) -> bool:
            return re.fullmatch(r"|(?:0|[1-9][0-9]{0,17})(?:\.(?:0|[1-9][0-9]{0,17})){2}", value) is not None

        planted = (("", True), ("0.0.0", True), ("1.0.20", True), ("999999999999999999.0.0", True), ("1.1", False),
                   ("1", False), ("1.0.20.0", False), ("1.0.020", False), ("01.0.20", False), ("1.0.x", False),
                   ("v1.0.20", False), ("1000000000000000000.0.0", False), ("1.0.1000000000000000000", False))
        script = (Path(__file__).resolve().parent / "release-dry-run.sh").read_text(encoding="utf-8")
        reader = re.search(r"^comparable_version\(\) \{\n.*?^\}\n", script, re.M | re.S).group(0)
        probe = "".join(f"comparable_version '{value}'; printf '%s\\n' \"$?\"\n" for value, _ in planted)
        done = subprocess.run(["bash", "-c", reader + probe], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout, "".join(f"{int(not allowed or value == '')}\n" for value, allowed in planted),
                         done.stderr)
        for value, allowed in planted:
            with self.subTest(value):
                self.assertEqual(empty_or_canonical(value), allowed)
        for relative, value in values.items():
            self.assertTrue(empty_or_canonical(value), (relative, value))
        check_7 = unittest.mock.Mock()
        check_7.parse.return_value = check_7.hosted_files.return_value = check_7.check.return_value = []
        other = values["tools/set-release-links.py"] + ".0"
        with unittest.mock.patch.object(writer, "load_header_check", lambda: check_7), \
                unittest.mock.patch.object(writer, "FIRST_FLAT_VERSION", other):
            writer.header_check_problems("", False)
        self.assertEqual(check_7.FIRST_FLAT_VERSION, other)

    def test_the_flat_due_helper_is_1_text(self):
        # flat_due, hosted_names, which calls it, and the FLAT_SIDE pattern are each 1 text in the 4 tools. The
        # latch is planted in the writer, so the case holds whatever value the tools carry. With the empty string,
        # or with a value that version_key cannot read, no version is due and hosted_names gives the 4 pair names.
        # With 1.0.20, a version is due exactly when version_key reads it and it is not below 1.0.20; hosted_names
        # then gives 6 names, the 4 pair names and the 2 that FLAT_SIDE reads, each with that version.
        for name in ("flat_due", "hosted_names"):
            texts = {relative: function_text(relative, name) for relative in LATCH_TOOLS}
            self.assertEqual(len(set(texts.values())), 1, texts)
        texts = {relative: assignment_pattern(relative, "FLAT_SIDE") for relative in LATCH_TOOLS}
        self.assertEqual(len(set(texts.values())), 1, texts)
        versions = ("1.0.19", "1.0.20", "1.0.21", "1.1.0", "2.0.0", "0.9.99", "1.0", "1.0.020", "01.0.20", "")
        for latch in ("", "1.0.020", "1.0"):
            with unittest.mock.patch.object(writer, "FIRST_FLAT_VERSION", latch):
                for version in versions:
                    with self.subTest(latch=latch, version=version):
                        self.assertFalse(writer.flat_due(version))
                        self.assertEqual(writer.hosted_names(version), writer.pair_names(version))
        with unittest.mock.patch.object(writer, "FIRST_FLAT_VERSION", "1.0.20"):
            for version in versions:
                due = version in ("1.0.20", "1.0.21", "1.1.0", "2.0.0")
                with self.subTest(latch="1.0.20", version=version):
                    self.assertEqual(writer.flat_due(version), due)
                    names = writer.hosted_names(version)
                    self.assertEqual(names[:4], writer.pair_names(version))
                    self.assertEqual(names[4:], [f"cleanlanguage-flat-{version}.zip",
                                                 f"cleanlanguage-flat-{version}.zip.sha256"] if due else [])
                    self.assertEqual([found.group(1) for found in map(writer.FLAT_SIDE.fullmatch, names) if found],
                                     [version] * len(names[4:]))
        # Canonical components only, and no other place for the word flat or for the version.
        for name, read in (("cleanlanguage-flat-1.0.20.zip", True), ("cleanlanguage-flat-1.0.20.zip.sha256", True),
                           ("cleanlanguage-flat-1.0.020.zip", False), ("cleanlanguage-flat-01.0.20.zip", False),
                           ("cleanlanguage-flat-1.0.zip", False), ("cleanlanguage-flat-1.0.20.zip.sha256.bak", False),
                           ("cleanlanguage-1.0.20-flat.zip", False), ("cleanlanguage-flat.zip", False),
                           ("cleanlanguage-flat-latest.zip", False), ("cleanlanguage-1.0.20.zip", False),
                           ("cleanlanguage-plugin-1.0.20.zip", False)):
            with self.subTest(name):
                self.assertEqual(bool(writer.FLAT_SIDE.fullmatch(name)), read)
                self.assertEqual(bool(gate.FLAT_SIDE.fullmatch(name)), read)
                self.assertEqual(bool(headers_gate.FLAT_SIDE.fullmatch(name)), read)

    def test_the_writer_reads_a_hosted_flat_name_as_the_2_checks_do(self):
        # flat_hosted of the writer, flat_hosted of check 9 and flat_owned of check 7 give 1 answer for each name,
        # each set of hosted names and each planted value: True only for the flat zip or its sidecar of a version
        # that is due, beside 1 or more of the 4 pair names of that version.
        pair = writer.pair_names("1.0.20")
        flat = "cleanlanguage-flat-1.0.20.zip"
        for latch, due in (("", False), ("1.0.19", True), ("1.0.20", True), ("1.0.21", False), ("1.0.020", False)):
            with unittest.mock.patch.object(writer, "FIRST_FLAT_VERSION", latch), \
                    unittest.mock.patch.object(gate, "FIRST_FLAT_VERSION", latch), \
                    unittest.mock.patch.object(headers_gate, "FIRST_FLAT_VERSION", latch):
                for name in (flat, f"{flat}.sha256", "cleanlanguage-flat-1.0.020.zip", "cleanlanguage-flat.zip",
                             "cleanlanguage-1.0.20.zip"):
                    for hosted in ([], pair[:1], pair[1:2], pair[2:3], pair[3:], pair, ["cleanlanguage-1.0.19.zip"],
                                   [flat, f"{flat}.sha256"]):
                        with self.subTest(latch=latch, name=name, hosted=hosted):
                            wanted = due and name in (flat, f"{flat}.sha256") and bool(set(hosted) & set(pair))
                            self.assertEqual(writer.flat_hosted(name, hosted), wanted)
                            self.assertEqual(gate.flat_hosted(name, hosted), wanted)
                            self.assertEqual(headers_gate.flat_owned(name, set(hosted)), wanted)

    def test_the_dry_run_flat_helper_reads_a_version_as_the_writer_does(self):
        # Behaviour: the bash flat_due of tools/release-dry-run.sh, taken from the script with comparable_version,
        # which it calls, and run in 1 bash process after a planted first_flat_version line, succeeds for exactly
        # the versions for which flat_due of the writer returns True with the same value planted, so the case holds
        # whatever value the tools carry. A version with a number of 19 digits is the exception: the writer
        # compares it, and the bash helper reads it as not due.
        script = (Path(__file__).resolve().parent / "release-dry-run.sh").read_text(encoding="utf-8")
        parts = "".join(re.search(rf"^{name}\(\) \{{\n.*?^\}}\n", script, re.M | re.S).group(0)
                        for name in ("comparable_version", "flat_due"))
        versions = ("1.0.19", "1.0.20", "1.0.21", "0.9.99", "1.1.0", "2.0.0", "0.0.0", "1.0", "1.0.020", "01.0.20",
                    "1.0.20.0", "1.0.x", "", "999999999999999999.0.0")
        too_long = ("1000000000000000000.0.0", "1.1000000000000000000.0")
        probe = "".join(f"flat_due '{version}'; printf '%s\\n' \"$?\"\n" for version in versions + too_long)
        for latch in ("", "1.0.20", "0.0.0", "1.0.020", "1.0"):
            with self.subTest(latch=latch):
                done = subprocess.run(["bash", "-c", f'first_flat_version="{latch}"\n' + parts + probe],
                                      capture_output=True, text=True)
                self.assertEqual(done.returncode, 0, done.stderr)
                with unittest.mock.patch.object(writer, "FIRST_FLAT_VERSION", latch):
                    expected = "".join(f"{int(not writer.flat_due(version))}\n" for version in versions)
                    compared = [writer.flat_due(version) for version in too_long]
                self.assertEqual(done.stdout, expected + "1\n" * len(too_long), done.stderr)
                self.assertEqual(compared, [writer.version_key(latch) is not None] * len(too_long))

    def test_the_packager_flat_helper_is_the_text_of_the_dry_run(self):
        # tools/release-package.sh holds flat_due, and comparable_version, which it calls, each once and each with
        # the text that tools/release-dry-run.sh holds once, so the case above, which runs the text of the dry run,
        # holds for the packager too.
        tools = Path(__file__).resolve().parent
        for name in ("comparable_version", "flat_due"):
            with self.subTest(name):
                texts = [re.findall(rf"^{name}\(\) \{{\n.*?^\}}\n", (tools / script).read_text(encoding="utf-8"),
                                    re.M | re.S) for script in ("release-dry-run.sh", "release-package.sh")]
                self.assertEqual([len(found) for found in texts], [1, 1])
                self.assertEqual(texts[0], texts[1])

    def test_an_armed_latch_is_reached_or_next(self):
        # The value each tool carries is the empty string, a version not above the SKILL.md version, or the next
        # patch version after it. The rule is tried on planted values first, so the case does not hold only for
        # the value that the tools carry.
        skill = Path(__file__).resolve().parent.parent / "cleanlanguage/skills/cleanlanguage/SKILL.md"
        text = skill.read_text(encoding="utf-8")
        current = gate.SKILL_VERSION.match(gate.VERSION_LINE.search(text).group(0)).group(1)
        self.assertIsNotNone(writer.version_key(current), current)
        major, minor, patch = writer.version_key(current)

        def reached_or_next(value: str) -> bool:
            key = writer.version_key(value)
            return value == "" or (key is not None and (key <= (major, minor, patch)
                                                        or key == (major, minor, patch + 1)))

        for value, allowed in (("", True), ("0.0.0", True), (current, True), (f"{major}.{minor}.{patch + 1}", True),
                               (f"{major}.{minor}.{patch + 2}", False), (f"{major}.{minor + 1}.0", False),
                               (f"{major + 1}.0.0", False), ("1.0", False),
                               (f"{major}.{minor}.0{patch + 1}", False)):
            with self.subTest(value):
                self.assertEqual(reached_or_next(value), allowed)
        for relative in LATCH_TOOLS:
            with self.subTest(relative):
                self.assertTrue(reached_or_next(assignment_text(relative, "FIRST_FLAT_VERSION")))


class PreTagBoundTest(unittest.TestCase):
    """Check 9 in the pre-tag window holds the hosted version below the SKILL.md version, and the check 6 exemption
    needs that bound, on the fixture of ReleaseSourceTest (SKILL.md 1.0.14)."""

    NAMES = ReleaseSourceTest.NAMES
    setUp = ReleaseSourceTest.setUp
    tearDown = ReleaseSourceTest.tearDown
    write = staticmethod(ReleaseSourceTest.write)
    run_gate = ReleaseSourceTest.run_gate
    downloads = HostedPluginTest.downloads
    host = HostedPluginTest.host
    add_latest = HostedPluginTest.add_latest
    pre_tag = HostedPluginTest.pre_tag

    def test_pre_tag_state_a_hosted_version_not_below_skill_md_fails(self):
        for hosted, code in (("1.0.14", 1), ("1.0.15", 1), ("1.0.13", 0)):
            with self.subTest(hosted):
                self.tearDown()
                self.setUp()
                self.pre_tag()
                self.host(hosted, OTHER)
                found, output = self.run_gate()
                self.assertEqual(found, code, output)
                problem = (f"site/downloads/SHA256SUMS names the plugin zip of version {hosted}, but SKILL.md says "
                           "1.0.14 and site-src/release.json holds the zero placeholder; in the pre-tag window the "
                           "hosted version must be below the SKILL.md version")
                if code:
                    self.assertIn(problem, output)
                else:
                    self.assertNotIn(problem, output)

    def test_pre_tag_state_the_exemption_needs_the_bound(self):
        # A skill line naming 1.0.15, above SKILL.md's 1.0.14: outside the bound check 6 scans SHA256SUMS too.
        self.pre_tag()
        self.host("1.0.15", OTHER)
        found, output = self.run_gate()
        self.assertEqual(found, 1, output)
        self.assertIn("site/downloads/SHA256SUMS names the file cleanlanguage-1.0.15.zip, but SKILL.md says 1.0.14",
                      output)


class WriterGuardTest(unittest.TestCase):
    """The writer's pre-tag bound, its refusal of a site/_headers holding a carriage return, its run of check 7's own
    code on the site/_headers it leaves, and its refusal of a plugin entry that is not the hosted zip, on the fixture
    of WriterTest (SKILL.md 1 version above the copied one)."""

    REPO = WriterTest.REPO
    INPUTS = WriterTest.INPUTS
    setUp = WriterTest.setUp
    tearDown = WriterTest.tearDown
    host_zip = WriterTest.host_zip
    host_skill = WriterTest.host_skill
    gate_code = WriterTest.gate_code
    tree_bytes = WriterTest.tree_bytes

    def main_code(self, *args: str) -> tuple[int, str]:
        """Run set-release-links.py's main on the copy with ``args``, returning its exit code and stderr."""
        err = io.StringIO()
        with unittest.mock.patch("sys.argv", ["set-release-links.py", *args]), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            try:
                code = writer.main()
            except SystemExit as stop:
                code = stop.code
        return code, err.getvalue()

    def placeholder_args(self, check: bool = False) -> list[str]:
        return (["--version", self.next, "--checksum", ZEROS, "--date", "2026-11-04"]
                + (["--check"] if check else []))

    def flip_args(self, plugin: str, check: bool = False) -> list[str]:
        """The argv of a flip for the hosted plugin digest ``plugin``; it also commits the skill zip of the next
        release (host_skill) and gives its digest as --checksum, since a flip holds that committed zip to it."""
        skill = self.host_skill(self.next)
        return (["--version", self.next, "--checksum", skill, "--date", "2026-11-04", "--plugin-checksum", plugin]
                + (["--check"] if check else []))

    def headers_code(self) -> int:
        """Run check 7 (tools/check-headers.py) on the copy."""
        saved = headers_gate.HEADERS
        headers_gate.HEADERS = self.root / "site/_headers"
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                try:
                    return headers_gate.main()
                except SystemExit as stop:
                    return stop.code
        finally:
            headers_gate.HEADERS = saved

    def host_sums(self, version: str) -> None:
        """Host the plugin zip of ``version`` with a SHA256SUMS naming it."""
        plugin = self.host_zip(version)
        (self.root / "site/downloads/SHA256SUMS").write_text(
            f"{'b' * 64}  cleanlanguage-{version}.zip\n{plugin}  cleanlanguage-plugin-{version}.zip\n",
            encoding="utf-8")

    def later(self) -> str:
        major_minor, patch = self.next.rsplit(".", 1)
        return f"{major_minor}.{int(patch) + 1}"

    def gate_run(self) -> tuple[int, str]:
        """Run check 9 (gate_code's run) on the copy, returning its exit code and its standard output."""
        saved = {name: getattr(gate, name) for name in ReleaseSourceTest.NAMES}
        gate.REPO_ROOT, gate.SITE_ROOT = self.root, self.root / "site"
        gate.SKILL = self.root / "cleanlanguage/skills/cleanlanguage/SKILL.md"
        gate.REDIRECTS = self.root / "site/_redirects"
        gate.INSTALL_PAGE = self.root / "site/install/index.html"
        gate.VERIFY_PAGE = self.root / "site/verify/index.html"
        gate.RELEASE_JSON = self.root / "site-src/release.json"
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                code = gate.main()
        finally:
            for name, value in saved.items():
                setattr(gate, name, value)
        return code, out.getvalue()

    def test_a_kept_zip_that_disagrees_with_its_sums_line_is_refused(self):
        # A run without --plugin-checksum keeps the committed SHA256SUMS, so the zip it names is held to its plugin
        # line, in the published state (the flip done) and in the pre-tag window (the previous version hosted), in
        # --check mode as in a write, before any write; check 9 fails the same tree.
        for state in ("published", "pre-tag"):
            for check in (False, True):
                with self.subTest(state, check=check):
                    self.tearDown()
                    self.setUp()
                    if state == "published":
                        plugin = self.host_zip(self.next)
                        code, err = self.main_code(*self.flip_args(plugin))
                        self.assertEqual(code, 0, err)
                        args, version = ["--version", self.next, "--checksum",
                                         hashlib.sha256(b"skill zip bytes\n").hexdigest(), "--date", "2026-11-04"], self.next
                    else:
                        self.host_sums(self.current)
                        args, version = self.placeholder_args(), self.current
                    self.assertEqual(self.main_code(*args)[0], 0)
                    self.assertEqual(self.main_code(*args, "--check")[0], 0)
                    zip_path = self.root / f"site/downloads/cleanlanguage-plugin-{version}.zip"
                    recorded = hashlib.sha256(zip_path.read_bytes()).hexdigest()
                    zip_path.write_bytes(zip_path.read_bytes() + b"X")
                    if state == "published":
                        # The kept sidecar is refreshed to the changed zip's digest, so the run reaches the bind of
                        # the kept zip to its SHA256SUMS line, the rule under test, not the sidecar's own bind.
                        (self.root / f"site/downloads/cleanlanguage-plugin-{version}.zip.sha256").write_text(
                            f"{hashlib.sha256(zip_path.read_bytes()).hexdigest()}  "
                            f"cleanlanguage-plugin-{version}.zip\n", encoding="utf-8")
                    before = self.tree_bytes()
                    code, err = self.main_code(*args, *(["--check"] if check else []))
                    self.assertEqual(code, 2, err)
                    self.assertIn(f"set-release-links: site/downloads/cleanlanguage-plugin-{version}.zip hashes to "
                                  f"{hashlib.sha256(zip_path.read_bytes()).hexdigest()}, but "
                                  f"site/downloads/SHA256SUMS, which this run keeps, gives {recorded}", err)
                    self.assertEqual(self.tree_bytes(), before, "a refused run changed the tree")
                    if state == "published":
                        self.assertEqual(self.gate_code(), 1)

    def test_a_version_component_too_long_for_int_is_refused(self):
        # A committed SHA256SUMS naming a version with a component of 4,301 digits: the writer's pre-tag run refuses
        # it with its own message (exit 2), and check 9 reports a problem (exit 1); neither raises from int().
        huge = "1." + "9" * 4301 + ".0"
        (self.root / "site/downloads/SHA256SUMS").write_text(
            f"{'b' * 64}  cleanlanguage-{huge}.zip\n{'c' * 64}  cleanlanguage-plugin-{huge}.zip\n", encoding="utf-8")
        self.assertIsNone(writer.version_key(huge))
        code, err = self.main_code(*self.placeholder_args(check=True))
        self.assertEqual(code, 2, err)
        self.assertIn("while release.json holds the zero placeholder, the hosted version must be below the release "
                      "version", err)
        self.assertEqual(self.gate_code(), 1)

    def test_a_carriage_return_in_the_redirects_fails_check_9(self):
        # The published hosted state, then the plugin latest line of site/_redirects rewritten: a comment line ended
        # by a lone CR before it, a CR then a token after it, and a CR LF end each fail check 9, naming the line; the
        # LF control passes.
        plugin = self.host_zip(self.next)
        code, err = self.main_code(*self.flip_args(plugin))
        self.assertEqual(code, 0, err)
        redirects = self.root / "site/_redirects"
        good = redirects.read_bytes()
        latest = f"/downloads/cleanlanguage-plugin-latest.zip /downloads/cleanlanguage-plugin-{self.next}.zip 302"
        old = latest.encode() + b"\n"
        self.assertEqual(good.count(old), 1)
        line = good[:good.index(old)].count(b"\n") + 1
        for label, new, expected, at in (("control-lf", old, 0, None),
                                          ("comment-cr", b"# comment\r" + old, 1, line),
                                          ("trailing-cr-token", latest.encode() + b"\r 404\n", 1, line),
                                          ("crlf", latest.encode() + b"\r\n", 1, line)):
            with self.subTest(label):
                redirects.write_bytes(good.replace(old, new))
                code, out = self.gate_run()
                self.assertEqual(code, expected, out)
                if at is not None:
                    self.assertIn(f"site/_redirects line {at} holds a carriage return", out)
        redirects.write_bytes(good)

    def test_a_placeholder_run_with_sums_naming_its_version_or_later_is_refused(self):
        for label, hosted, expected in (("its version", "next", 2), ("a later version", "later", 2),
                                        ("an earlier version", "current", 0)):
            for check in (False, True):
                with self.subTest(label, check=check):
                    self.tearDown()
                    self.setUp()
                    version = {"next": self.next, "later": self.later(), "current": self.current}[hosted]
                    self.host_sums(version)
                    before = self.tree_bytes()
                    code, err = self.main_code(*self.placeholder_args(check))
                    if expected == 2:
                        self.assertEqual(code, 2, err)
                        self.assertEqual(err, (
                            f"set-release-links: site/downloads/SHA256SUMS names the plugin zip of version {version}, "
                            f"but this run writes the zero placeholder for version {self.next}; while release.json "
                            "holds the zero placeholder, the hosted version must be below the release version, so "
                            "SHA256SUMS can name no unpublished release\n"))
                        self.assertEqual(self.tree_bytes(), before)
                    else:
                        self.assertEqual(code, 1 if check else 0, err)

    def test_a_flip_for_an_unreleased_version_then_a_placeholder_run_is_refused(self):
        # A --plugin-checksum run for the unreleased SKILL.md version exits 0; the zero-placeholder run after it would
        # leave SHA256SUMS naming that unreleased version, so it is refused with nothing written.
        plugin = self.host_zip(self.next)
        code, err = self.main_code(*self.flip_args(plugin))
        self.assertEqual(code, 0, err)
        before = self.tree_bytes()
        code, err = self.main_code(*self.placeholder_args())
        self.assertEqual(code, 2, f"{err}; check 9 exits {self.gate_code() if code == 0 else 'not run'}")
        self.assertIn(f"names the plugin zip of version {self.next}, but this run writes the zero placeholder", err)
        self.assertEqual(self.tree_bytes(), before)

    def test_a_plugin_entry_that_is_not_a_zip_is_refused(self):
        for kind, name in (("folder", "cleanlanguage-plugin-latest"), ("file", "cleanlanguage-plugin-1.0.15")):
            for check in (False, True):
                with self.subTest(kind, check=check):
                    self.tearDown()
                    self.setUp()
                    self.host_sums(self.current)
                    entry = self.root / "site/downloads" / name
                    if kind == "folder":
                        entry.mkdir()
                    else:
                        entry.write_bytes(b"not a zip\n")
                    before = self.tree_bytes()
                    code, err = self.main_code(*self.placeholder_args(check))
                    self.assertEqual(code, 2, err)
                    self.assertEqual(err, (
                        f"set-release-links: site/downloads/{name} is hosted, but this run leaves "
                        f"site/downloads/SHA256SUMS naming cleanlanguage-plugin-{self.current}.zip, so check 9 of "
                        "tools/check-release-links.py would fail; remove it in the same pull request\n"))
                    self.assertEqual(self.tree_bytes(), before)

    def header_variants(self) -> list[tuple[str, object, str | None]]:
        """The rows of the site/_headers grid: label, a function of (the committed text with the 2 owned rules of the
        copied version appended, the plugin zip rule, the SHA256SUMS rule) giving the site/_headers under test, and
        the part of the writer's message a refusal must hold (None when the row is not a refusal of the writer's own
        reading, so either outcome is held only to check 7 and the rerun)."""
        cr = "holds a carriage return"

        def upper_names(rule: str) -> str:
            return "\n".join(re.sub(r"^  ([A-Za-z-]+):", lambda m: "  " + m.group(1).upper() + ":", line)
                             for line in rule.split("\n"))

        return [
            ("the committed file", lambda h, z, s: h, None),
            ("the whole file CR LF", lambda h, z, s: h.replace("\n", "\r\n"), cr),
            ("1 owned path line ending in CR LF",
             lambda h, z, s: h.replace("\n/downloads/SHA256SUMS\n", "\n/downloads/SHA256SUMS\r\n"), cr),
            ("a lone CR at the end of the file", lambda h, z, s: h + "\r", cr),
            ("a comment line before an owned rule in its block",
             lambda h, z, s: h.replace("\n\n/downloads/SHA256SUMS\n", "\n\n# checksums\n/downloads/SHA256SUMS\n"),
             None),
            ("a comment line between 2 header lines of an owned rule",
             lambda h, z, s: h.replace(s, s.replace("  X-Robots-Tag", "# robots\n  X-Robots-Tag")), None),
            ("an owned rule after another rule in the same block",
             lambda h, z, s: h[:-len(z) - len(s) - 4] + s + "\n\n" + z + "\n", None),
            ("both owned rules in 1 block", lambda h, z, s: h[:-len(z) - len(s) - 4] + "\n" + z + "\n" + s + "\n",
             None),
            ("an owned rule repeated in a 2nd block", lambda h, z, s: h + "\n" + s + "\n", None),
            ("an owned path line with no header line under it",
             lambda h, z, s: h + "\n/downloads/cleanlanguage-plugin-old.zip\n", None),
            ("an owned rule with its header names in upper case", lambda h, z, s: h.replace(s, upper_names(s)), None),
            ("a trailing space on an owned header line",
             lambda h, z, s: h.replace(s, s.replace("max-age=300", "max-age=300 ")), None),
            ("a tab before an owned header line",
             lambda h, z, s: h.replace(s, s.replace("  X-Robots-Tag", "\tX-Robots-Tag")), None),
            ("a byte order mark at the start", lambda h, z, s: chr(0xFEFF) + h, None),
            ("a header line before any pattern", lambda h, z, s: "  X-Test: 1\n\n" + h,
             "site/_headers line 1: a header line opens a block"),
        ]

    def grid_row(self, make, state: str, check: bool = False) -> tuple[int, str, int | None, int | None, bool]:
        """Run 1 row of header_variants in 1 of the 3 states on a fresh copy, written or, with check, with --check,
        returning (writer exit, writer stderr, check 7 exit, rerun exit, whether the tree is unchanged); check 7 and the
        --check rerun run only after a run that exited 0."""
        self.tearDown()
        self.setUp()
        zip_rule, sums_rule = writer.owned_header_rules(self.current)
        committed = (self.root / "site/_headers").read_text(encoding="utf-8")
        hosted_text = committed + "\n" + zip_rule + "\n\n" + sums_rule + "\n"
        if state == "unhosted":
            args = self.placeholder_args()
        elif state == "pre-tag":
            self.host_sums(self.current)
            args = self.placeholder_args()
        else:
            self.host_sums(self.current)
            (self.root / f"site/downloads/cleanlanguage-plugin-{self.current}.zip").unlink()
            args = self.flip_args(self.host_zip(self.next))
        (self.root / "site/_headers").write_bytes(make(hosted_text, zip_rule, sums_rule).encode("utf-8"))
        before = self.tree_bytes()
        code, err = self.main_code(*args, *(["--check"] if check else []))
        headers = rerun = None
        if code == 0:
            headers = self.headers_code()
            rerun = self.main_code(*args, "--check")[0]
        return code, err, headers, rerun, self.tree_bytes() == before

    def test_the_writer_leaves_a_headers_file_check_7_passes_or_refuses(self):
        # Each row of header_variants in each of the 3 states is its own subtest on a fresh copy, so a failing row
        # prints whole and every other row still runs. A run that exits 0 leaves a site/_headers that check 7 passes
        # and that a --check rerun finds current, and is not a row the writer must refuse; a run that exits 2 leaves
        # the tree as it was and, on a row the writer must refuse, names the carriage return or the header line that
        # opens a block; no run exits otherwise. On the row with a byte order mark at the start, in the pre-tag state,
        # check 7's own parse stops, and the writer relays its message whole in its own.
        relayed = ("a byte order mark at the start", "pre-tag")
        for label, make, refusal in self.header_variants():
            for state in ("unhosted", "pre-tag", "published"):
                with self.subTest(label, state=state):
                    code, err, headers, rerun, unchanged = self.grid_row(make, state)
                    row = (label, state, code, headers, rerun, err.strip())
                    self.assertIn(code, (0, 2), row)
                    if code == 0:
                        self.assertEqual((headers, rerun), (0, 0), row)
                        self.assertIsNone(refusal, row)
                    else:
                        self.assertTrue(unchanged, row)
                        if refusal is not None:
                            self.assertIn(refusal, err, row)
                    if (label, state) == relayed:
                        self.assertEqual(err, (
                            "set-release-links: site/_headers, as this run would leave it, fails check 7 of "
                            "tools/check-headers.py: check-headers: site/_headers line 1: holds a byte order mark "
                            "(U+FEFF); save the file as UTF-8 without one\n"), row)

    def opening_header_variants(self) -> list[tuple[str, object]]:
        """The site/_headers variants that hold a header line opening a block (after a blank line, alone or after
        comment lines), each a label and a function of the arguments of header_variants: 1 blank line inside either
        owned rule, after its pattern line or between 2 of its header lines, and a blank line inside an owned rule
        followed by a comment line or by a tab-indented header line."""
        return [
            ("the plugin zip rule, a blank line after its pattern line", lambda h, z, s: h.replace(z, z.replace(
                "\n", "\n\n", 1))),
            ("the plugin zip rule, a blank line between 2 header lines", lambda h, z, s: h.replace(z, z.replace(
                "\n  X-Robots-Tag", "\n\n  X-Robots-Tag"))),
            ("the SHA256SUMS rule, a blank line after its pattern line", lambda h, z, s: h.replace(s, s.replace(
                "\n", "\n\n", 1))),
            ("the SHA256SUMS rule, a blank line between 2 header lines", lambda h, z, s: h.replace(s, s.replace(
                "\n  X-Robots-Tag", "\n\n  X-Robots-Tag"))),
            ("the SHA256SUMS rule, a blank line and a comment line before a header line",
             lambda h, z, s: h.replace(s, s.replace("\n  X-Robots-Tag", "\n\n# robots\n  X-Robots-Tag"))),
            ("the SHA256SUMS rule, a blank line before a tab-indented header line",
             lambda h, z, s: h.replace(s, s.replace("\n  X-Robots-Tag", "\n\n\tX-Robots-Tag"))),
        ]

    def test_a_header_line_that_opens_a_block_is_refused(self):
        # Each row of opening_header_variants in each of the 3 states, written and with --check, on a fresh copy: a
        # blank line ends a rule for check 7 and for the writer alike, so the header line after it sits under no URL
        # pattern. The writer's own reading refuses the block it opens (exit 2), naming that line, before check 7 runs
        # and before any write, so every file is left as it was. Before, the writer removed the owned pattern line and
        # kept the header lines after the blank line, which check 7 then read as lines of the rule before
        # (/sitemap.xml), and exited 0. The 2nd pass repeats each run with tools/check-headers.py beside the writer
        # replaced by 1 that passes every text, so the refusal is the writer's own, not check 7's.
        passing = ("def parse(text):\n    return []\ndef hosted_files():\n    return set()\n"
                   "def check(entries, names):\n    return []\n")

        def opening_line(text: str) -> int:
            """The number of the 1st header line of text that no first-column line opens in its block."""
            opened = False
            for number, line in enumerate(text.split("\n"), start=1):
                if not line:
                    opened = False
                elif not line.strip().startswith("#"):
                    if not line.startswith((" ", "\t")):
                        opened = True
                    elif not opened:
                        return number
            raise AssertionError("no header line opens a block")

        def with_passing_check_7(make):
            """make, also replacing tools/check-headers.py of the fresh copy by passing and pointing the writer at it."""
            def prepared(h, z, s):
                (self.root / "tools/check-headers.py").write_text(passing, encoding="utf-8")
                writer.TOOLS = self.root / "tools"
                return make(h, z, s)
            return prepared

        saved = writer.TOOLS
        zip_rule, sums_rule = writer.owned_header_rules(self.current)
        committed = (self.root / "site/_headers").read_text(encoding="utf-8")
        for stub in (False, True):
            for label, make in self.opening_header_variants():
                number = opening_line(make(committed + "\n" + zip_rule + "\n\n" + sums_rule + "\n", zip_rule,
                                           sums_rule))
                for state in ("unhosted", "pre-tag", "published"):
                    for check in (False, True):
                        with self.subTest(label, state=state, check=check, passing_check_7=stub):
                            try:
                                code, err, headers, rerun, unchanged = self.grid_row(
                                    with_passing_check_7(make) if stub else make, state, check)
                            finally:
                                writer.TOOLS = saved
                            row = (label, state, check, stub, code, headers, rerun, err.strip())
                            self.assertEqual(code, 2, row)
                            self.assertEqual(err, (
                                f"set-release-links: site/_headers line {number}: a header line opens a block, so it "
                                "sits under no URL pattern; a blank line ends a rule, and no blank line may sit "
                                "inside a rule\n"), row)
                            self.assertTrue(unchanged, row)

    def test_a_check_7_module_that_cannot_be_read_loaded_or_run_is_refused(self):
        # tools/check-headers.py beside the writer (writer.TOOLS, pointed at the copy's tools folder) is made in turn
        # missing, a folder, a file that cannot be read, or a source that does not compile, raises at import, defines
        # no parse(), no check() or no hosted_files(), or whose check() raises. Each run, written and with --check, in
        # the pre-tag state, exits 2 with the whole message of the arm it reaches, built from the same path and error,
        # and leaves every file as it was. Where this process can read a file of mode 0, that row is skipped.
        parse = "def parse(text):\n    return []\n"
        hosted = "def hosted_files():\n    return set()\n"
        rows = (
            ("missing", None),
            ("a folder", "folder"),
            ("a file that cannot be read", "unreadable"),
            ("a source that does not compile", "def parse(:\n"),
            ("a source that raises at import", "raise RuntimeError('import refused')\n"),
            ("a source that defines no parse", "def check(rules, names):\n    return []\n" + hosted),
            ("a source that defines no check", parse + hosted),
            ("a source that defines no hosted_files", parse + "def check(rules, names):\n    return []\n"),
            ("a source whose check raises",
             parse + hosted + "def check(rules, names):\n    raise ValueError('check refused')\n"),
        )
        saved = writer.TOOLS
        for label, source in rows:
            for check in (False, True):
                with self.subTest(label, check=check):
                    self.tearDown()
                    self.setUp()
                    self.host_sums(self.current)
                    tools = self.root / "tools"
                    path = tools / "check-headers.py"
                    if source == "folder":
                        path.mkdir()
                    elif source == "unreadable":
                        path.write_text(parse + "def check(rules, names):\n    return []\n", encoding="utf-8")
                    elif source is not None:
                        path.write_text(source, encoding="utf-8")
                    before = self.tree_bytes()
                    if source is None:
                        with self.assertRaises(OSError) as caught:
                            os.lstat(path)
                        expected = f"tools/check-headers.py could not be read: {caught.exception}"
                    elif source == "folder":
                        expected = "tools/check-headers.py is not a regular file"
                    elif source == "unreadable":
                        os.chmod(path, 0)
                        try:
                            path.read_bytes()
                        except OSError as error:
                            expected = f"tools/check-headers.py could not be read: {error}"
                        else:
                            os.chmod(path, 0o644)
                            self.skipTest("this process can read a file of mode 0")
                    else:
                        namespace = {}
                        try:
                            exec(compile(source, str(path), "exec", dont_inherit=True), namespace)
                        except Exception as error:
                            expected = f"tools/check-headers.py could not be loaded: {error!r}"
                        else:
                            missing = [name for name in ("parse", "check", "hosted_files") if name not in namespace]
                            if missing:
                                expected = f"tools/check-headers.py defines no {missing[0]}"
                            else:
                                with self.assertRaises(Exception) as caught:
                                    namespace["check"](namespace["parse"](""), set())
                                expected = f"check 7 of tools/check-headers.py could not be run: {caught.exception!r}"
                    writer.TOOLS = tools
                    try:
                        code, err = self.main_code(*self.placeholder_args(check))
                    finally:
                        writer.TOOLS = saved
                        if source == "unreadable":
                            os.chmod(path, 0o644)
                    self.assertEqual(code, 2, err)
                    self.assertEqual(err, f"set-release-links: {expected}\n")
                    self.assertEqual(self.tree_bytes(), before)

    def test_a_hosted_zip_missing_or_not_a_regular_file_is_refused(self):
        # In the pre-tag state, a run leaves a tree that check 7 passes; then the hosted plugin zip that SHA256SUMS
        # names is removed, or a folder takes its name. check 7 lists the files present, so it fails that tree (exit 1
        # for the missing zip, 3 for the folder), and so does check 9. The writer runs check 7 on the files present
        # too, so the same run, written and with --check, is refused (exit 2) with check 7's own problems or stop
        # relayed, and nothing is written; it never reports that tree current. For the missing zip, check 7 reports
        # 2 problems and the writer relays both, joined with "; ": the kept /downloads/<plugin zip> rule names a
        # file that is no longer hosted (owned_rules), and SHA256SUMS is hosted while no zip or .zip.sha256 sidecar
        # of either family is (pair_problems: SHA256SUMS, the record of the hosted zips, is hosted exactly while any
        # family name is). For the folder, check 7's listing of site/downloads stops (exit 3) before any problem is
        # collected, so only that stop's message is relayed.
        for kind in ("missing", "a folder"):
            for check in (False, True):
                with self.subTest(kind, check=check):
                    self.tearDown()
                    self.setUp()
                    self.host_sums(self.current)
                    code, err = self.main_code(*self.placeholder_args())
                    self.assertEqual(code, 0, err)
                    self.assertEqual((self.headers_code(), self.gate_code()), (0, 0))
                    name = f"cleanlanguage-plugin-{self.current}.zip"
                    zip_path = self.root / "site/downloads" / name
                    zip_path.unlink()
                    if kind == "a folder":
                        zip_path.mkdir()
                    try:
                        gate_exit = self.gate_code()
                    except SystemExit as stop:
                        gate_exit = stop.code
                    self.assertEqual((self.headers_code(), gate_exit), (1, 1) if kind == "missing" else (3, 3))
                    before = self.tree_bytes()
                    code, err = self.main_code(*self.placeholder_args(check))
                    self.assertEqual(code, 2, err)
                    relayed = (f"site/_headers has a /downloads/{name} rule, but no such file is hosted under "
                               "site/downloads/.; site/downloads/SHA256SUMS is hosted, but no zip or .zip.sha256 "
                               "sidecar of either family is; SHA256SUMS is the record of the hosted zips."
                               if kind == "missing" else
                               f"check-headers: site/downloads/{name} is not a regular file")
                    self.assertEqual(err, ("set-release-links: site/_headers, as this run would leave it, fails "
                                           f"check 7 of tools/check-headers.py: {relayed}\n"))
                    self.assertEqual(self.tree_bytes(), before)

    def test_a_check_7_stop_that_prints_nothing_is_relayed_as_such(self):
        # tools/check-headers.py beside the writer (writer.TOOLS, pointed at the copy's tools folder) stops with
        # SystemExit and prints nothing, in its parse or in its listing of site/downloads. Each run, written and with
        # --check, in the pre-tag state, exits 2 naming a stop with no message, and leaves every file as it was.
        rows = (
            ("its parse", "def parse(text):\n    raise SystemExit(3)\n"
                          "def hosted_files():\n    return set()\n"),
            ("its listing", "def parse(text):\n    return []\n"
                            "def hosted_files():\n    raise SystemExit(3)\n"),
        )
        saved = writer.TOOLS
        for label, source in rows:
            for check in (False, True):
                with self.subTest(label, check=check):
                    self.tearDown()
                    self.setUp()
                    self.host_sums(self.current)
                    tools = self.root / "tools"
                    (tools / "check-headers.py").write_text(
                        source + "def check(rules, names):\n    return []\n", encoding="utf-8")
                    before = self.tree_bytes()
                    writer.TOOLS = tools
                    try:
                        code, err = self.main_code(*self.placeholder_args(check))
                    finally:
                        writer.TOOLS = saved
                    self.assertEqual(code, 2, err)
                    self.assertEqual(err, ("set-release-links: site/_headers, as this run would leave it, fails "
                                           "check 7 of tools/check-headers.py: check 7 stopped with no message\n"))
                    self.assertEqual(self.tree_bytes(), before)

    def assert_refused_unchanged(self, rows) -> None:
        """Run each row, a label and a function that alters a fresh copy and returns the writer's whole expected
        message, written and with --check, in the placeholder state of the copy: each run exits 2 with that message
        and leaves every file as it was."""
        for label, prepare in rows:
            for check in (False, True):
                with self.subTest(label, check=check):
                    self.tearDown()
                    self.setUp()
                    expected = prepare()
                    before = self.tree_bytes()
                    code, err = self.main_code(*self.placeholder_args(check))
                    self.assertEqual(code, 2, err)
                    self.assertEqual(err, f"set-release-links: {expected}\n")
                    self.assertEqual(self.tree_bytes(), before)

    def replace_once(self, relative: str, old: str, new: str) -> None:
        """Replace the 1 occurrence of old in the copy's file at relative with new."""
        path = self.root / relative
        text = path.read_text(encoding="utf-8")
        self.assertEqual(text.count(old), 1, (relative, old))
        path.write_text(text.replace(old, new), encoding="utf-8")

    def test_a_changed_page_whose_modified_date_is_not_in_the_writer_layout_is_refused(self):
        # The install page, which every release changes, has its modified date written without the space after the
        # colon, so the writer's stamp finds no date to set for it: the run is refused rather than leaving the page
        # unstamped.
        def prepare() -> str:
            self.replace_once("site-src/site.json", '"source": "install.html", "scripts": ["copy.js"], "modified": "',
                              '"source": "install.html", "scripts": ["copy.js"], "modified":"')
            return "expected 1 modified date for page 'install' in site-src/site.json, found 0"

        self.assert_refused_unchanged([("install modified date without a space", prepare)])

    def test_a_missing_headers_file_is_refused(self):
        def prepare() -> str:
            (self.root / "site/_headers").unlink()
            return "site/_headers does not exist"

        self.assert_refused_unchanged([("site/_headers removed", prepare)])

    def test_a_headers_file_that_is_not_utf_8_is_refused(self):
        def prepare() -> str:
            path = self.root / "site/_headers"
            data = b"\xff" + path.read_bytes()
            path.write_bytes(data)
            with self.assertRaises(UnicodeError) as caught:
                data.decode("utf-8")
            return f"site/_headers could not be read: {caught.exception}"

        self.assert_refused_unchanged([("a 0xff byte at the start", prepare)])

    def test_a_headers_file_not_in_the_writer_layout_is_refused(self):
        # site/_headers must be blocks separated by 1 blank line, ending with 1 LF: an empty file, a file with no final
        # LF, a file ending with 2 LF and 2 blank lines between blocks are each refused.
        def alter(make):
            def prepare() -> str:
                path = self.root / "site/_headers"
                path.write_bytes(make(path.read_text(encoding="utf-8")).encode("utf-8"))
                return "site/_headers is not in blocks separated by 1 blank line and ending with 1 LF"
            return prepare

        self.assert_refused_unchanged([
            ("an empty file", alter(lambda text: "")),
            ("no final LF", alter(lambda text: text[:-1])),
            ("2 final LF", alter(lambda text: text + "\n")),
            ("2 blank lines between blocks", alter(lambda text: text.replace("\n\n", "\n\n\n", 1))),
        ])

    def test_a_site_json_without_1_static_files_list_in_the_writer_layout_is_refused(self):
        def prepare() -> str:
            self.replace_once("site-src/site.json", '"static_files": [\n    "_headers",', '"static_files": ["_headers",')
            return "expected 1 static_files list in site-src/site.json, found 0"

        self.assert_refused_unchanged([("first entry on the opening line", prepare)])

    def test_a_static_files_list_whose_lines_cannot_be_read_alone_is_refused(self):
        # A nested list closed on a line of 2 spaces: site.json stays valid JSON, but the writer's static_files match
        # ends at that line, so the entries it holds are not a JSON list.
        def prepare() -> str:
            self.replace_once("site-src/site.json", '\n    "_redirects",\n', '\n    ["_redirects"\n  ],\n')
            with self.assertRaises(ValueError) as caught:
                json.loads('[    "_headers",\n    ["_redirects"]')
            return f"site-src/site.json static_files could not be read: {caught.exception}"

        self.assert_refused_unchanged([("a nested list", prepare)])

    def test_a_static_files_list_not_of_file_paths_1_a_line_is_refused(self):
        def alter(old, new):
            def prepare() -> str:
                self.replace_once("site-src/site.json", old, new)
                return "site-src/site.json static_files is not a list of file paths, 1 a line"
            return prepare

        self.assert_refused_unchanged([
            ("2 entries on 1 line", alter('    "_headers",\n    "_redirects",', '    "_headers", "_redirects",')),
            ("a number entry", alter('    "robots.txt",', '    1,\n    "robots.txt",')),
            ("an entry indented by 2 spaces", alter('    "robots.txt",', '  "robots.txt",')),
        ])

    def test_a_missing_site_json_is_refused(self):
        def prepare() -> str:
            (self.root / "site-src/site.json").unlink()
            return "site-src/site.json could not be read: it does not exist"

        self.assert_refused_unchanged([("site-src/site.json removed", prepare)])

    def test_a_site_json_with_a_member_name_written_twice_is_refused(self):
        # json.loads() keeps the last of 2 members with 1 name, and the writer gives the generator the parsed file, so
        # the generator's own refusal of the file does not run: the writer refuses a second base and a second id of
        # a page entry itself (unique_members), each of which a plain json.loads() reads as the committed file.
        def alter(old, new, name):
            def prepare() -> str:
                self.replace_once("site-src/site.json", old, new)
                return f"site-src/site.json could not be read: the member name {name!r} appears twice in 1 object"
            return prepare

        self.assert_refused_unchanged([
            ("a second base", alter('"base": "/",', '"base": "/draft/", "base": "/",', "base")),
            ("a second id in a page entry", alter('{"id": "install",', '{"id": "copy", "id": "install",', "id")),
        ])

    def demo_position(self) -> int:
        """The position, counted from 1, of the entry with the id demo in the page list of the copy's site.json."""
        config = json.loads((self.root / "site-src/site.json").read_text(encoding="utf-8"))
        return 1 + [page["id"] for page in config["pages"]].index("demo")

    def test_a_site_json_that_page_names_refuses_is_refused(self):
        # The writer reads the pages member, each entry and its path itself (page_names), before it calls the
        # generator, to name the output file of each page. Without page_names a path that is not a string ends the
        # run with a traceback and exit 1, and each other row is refused in other words, which name no entry: those
        # of the interpreter's TypeError or KeyError, or, for pages that is an empty object, the generator's. Each
        # is refused in the writer's own words; only the refusals of an entry and of a path name the entry, by its
        # position counted from 1.
        def whole(text):
            def prepare() -> str:
                (self.root / "site-src/site.json").write_text(text, encoding="utf-8")
                return "site-src/site.json could not be read: it is not a JSON object"
            return prepare

        def pages(new):
            def prepare() -> str:
                self.replace_once("site-src/site.json", '"pages": [', new)
                return "site-src/site.json could not be read: it has no pages member that is a list"
            return prepare

        def entry(value):
            def prepare() -> str:
                self.replace_once("site-src/site.json", '"pages": [\n', f'"pages": [\n    {value},\n')
                return "site-src/site.json could not be read: pages: the entry at position 1 is not an object"
            return prepare

        def later_entry(value):
            def prepare() -> str:
                number = self.demo_position()
                self.assertGreater(number, 1)
                self.replace_once("site-src/site.json", '    {"id": "demo", ', f'    {value},\n    {{"id": "demo", ')
                return (f"site-src/site.json could not be read: pages: the entry at position {number} is not an "
                        f"object")
            return prepare

        def path(old, new, found):
            def prepare() -> str:
                number = self.demo_position()
                self.replace_once("site-src/site.json", '{"id": "demo", ' + old, '{"id": "demo", ' + new)
                return (f"site-src/site.json could not be read: pages: the entry at position {number} has no path "
                        f"that is a string (found {found})")
            return prepare

        self.assert_refused_unchanged([
            ("a file that is a list", whole("[]\n")),
            ("a file that is a number", whole("7\n")),
            ("a file that is null", whole("null\n")),
            ("a file that is a text", whole('"site"\n')),
            # The page list is kept under another name, so the file stays valid JSON.
            ("no pages member", pages('"unused": [')),
            ("pages that is a number", pages('"pages": 7, "unused": [')),
            ("pages that is null", pages('"pages": null, "unused": [')),
            ("pages that is true", pages('"pages": true, "unused": [')),
            ("pages that is a text", pages('"pages": "demo", "unused": [')),
            ("pages that is an object", pages('"pages": {"demo": {"id": "demo", "path": "use/"}}, "unused": [')),
            ("pages that is an empty object", pages('"pages": {}, "unused": [')),
            ("a page entry that is a text", entry('"demo"')),
            ("a page entry that is a number", entry("7")),
            ("a page entry that is null", entry("null")),
            ("a page entry that is a list", entry('["demo"]')),
            ("a page entry that is true", entry("true")),
            # The entries before it are objects, so a reader that checks only the first entry does not refuse it.
            ("a page entry after the first that is a number", later_entry("7")),
            ("a path that is a number", path('"path": "use/"', '"path": 7', "7")),
            ("a path that is null", path('"path": "use/"', '"path": null', "None")),
            ("a path that is a list", path('"path": "use/"', '"path": ["use/"]', "['use/']")),
            ("a path that is an object", path('"path": "use/"', '"path": {"folder": "use/"}', "{'folder': 'use/'}")),
            ("a path that is true", path('"path": "use/"', '"path": true', "True")),
            ("a path that is 1.5", path('"path": "use/"', '"path": 1.5', "1.5")),
            ("no path member", path('"path": "use/", ', "", "None")),
        ])

    def test_a_page_entry_that_the_writer_reads_and_the_generator_refuses_is_refused(self):
        # What page_names passes on, the generator refuses before the writer uses a name: an empty path is a path
        # to the writer, the home page's, so a second one is the generator's to refuse, and so is an entry with no
        # id, whose id the writer passes on as absent. Each refusal names the entry by its position. Without
        # page_names the first row is refused in the same words and the second in those of the interpreter's
        # KeyError.
        def alter(old, new, words):
            def prepare() -> str:
                number = self.demo_position()
                self.replace_once("site-src/site.json", old, new)
                return ("the site pages could not be regenerated: site-src/site.json pages: "
                        + words.format(number=number))
            return prepare

        self.assert_refused_unchanged([
            ("a second empty path", alter('{"id": "demo", "path": "use/"', '{"id": "demo", "path": ""',
                                          "the entries at positions 1 and {number} have the same path, ''; the build "
                                          "would keep 1 and drop the other unseen")),
            ("no id member", alter('{"id": "demo", "path": "use/"', '{"path": "use/"',
                                   "the entry at position {number} has no id that is a nonempty string (found None)")),
        ])

    def test_an_input_that_ended_the_writer_in_a_traceback_or_in_2_lines_is_refused_in_1_line(self):
        # A site-src/site.json with a member of 200,000 nested lists, on which json.loads() raises RecursionError,
        # which is no ValueError: the writer refuses it in its own words. A .baseline/pin.toml with a key set to an
        # integer of 5,000 digits, on which the TOML parser raises the ValueError of int(): the generator refuses
        # it (Unreadable), and the writer reports that. Without either rule the run ends with that exception. A
        # link in a page source whose href holds a line feed: the writer prints the generator's refusal, which
        # names the href, as 1 line, the line feed as a backslash and n, where it printed 2 lines.
        def nested() -> str:
            path = self.root / "site-src/site.json"
            text = path.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("{"))
            path.write_text('{"deep": ' + "[" * 200000 + "]" * 200000 + ", " + text[1:], encoding="utf-8")
            return "site-src/site.json could not be read: it is nested too deeply"

        def pin() -> str:
            path = self.root / ".baseline/pin.toml"
            path.write_text("big = " + "1" * 5000 + "\n" + path.read_text(encoding="utf-8"), encoding="utf-8")
            return ("the site pages could not be regenerated: .baseline/pin.toml holds a number that the TOML "
                    "parser cannot convert")

        def href() -> str:
            self.replace_once("site-src/pages/license.html", "</h1>",
                              '</h1>\n<p><a href="{{base}}no\npe/">x</a></p>')
            return "the site pages could not be regenerated: license/: /no\\npe/ does not resolve inside /"

        self.assert_refused_unchanged([
            ("a member of 200,000 nested lists", nested),
            ("an integer of 5,000 digits in the pin", pin),
            ("a href with a line feed", href),
        ])


class FlatWriterTest(unittest.TestCase):
    """The writer's side of the flat zip, each case with FIRST_FLAT_VERSION planted (plant) in the writer, which
    gives its value to the check 7 that it runs, and in check 9 and check 7, which some cases run on the tree the
    writer leaves, so each holds whatever value the tools carry. A run with --plugin-checksum for a version that is
    due hosts the 6 files; it is refused without --flat-checksum, with a flat zip that is absent or hashes to
    another value, and --flat-checksum is refused for a version that is not due and on a run without
    --plugin-checksum; a kept version that is due is held to its 6 files; the refusal over the cap names every
    file of the oldest version; and a flat name that counts for no version is named. Each refused run, written and
    with --check, leaves every file as it was. On the fixture of WriterTest."""

    REPO = WriterTest.REPO
    INPUTS = WriterTest.INPUTS
    setUp = WriterTest.setUp
    tearDown = WriterTest.tearDown
    host_zip = WriterTest.host_zip
    gate_code = WriterTest.gate_code
    tree_bytes = WriterTest.tree_bytes
    run_writer = PairedWriterTest.run_writer
    commit_pair_zips = PairedWriterTest.commit_pair_zips
    flip_argv = PairedWriterTest.flip_argv
    host_pair = PairedWriterTest.host_pair
    assert_refused_unchanged = PairedWriterTest.assert_refused_unchanged
    later = PairedWriterTest.later
    headers_code = WriterGuardTest.headers_code
    host_plugin_only = WriterLatchTest.host_plugin_only

    WHOLE = ("a hosted version is a complete pair with its flat zip, the 3 zips and the 3 .zip.sha256 sidecars, so "
             "check 9 of tools/check-release-links.py would fail; host the complete pair or remove the version's "
             "files in the same pull request\n")

    def plant(self, value: str) -> None:
        """Plant value as FIRST_FLAT_VERSION in the writer, in check 9 and in check 7; tearDown puts back the values
        that setUp saved."""
        writer.FIRST_FLAT_VERSION = gate.FIRST_FLAT_VERSION = headers_gate.FIRST_FLAT_VERSION = value

    def downloads(self) -> Path:
        return self.root / "site" / "downloads"

    def host_flat(self, version: str, data: bytes | None = None, sidecar: bool = True) -> str:
        """Commit the flat zip of version in the copy, with data as its bytes when given, and, with sidecar, the
        sidecar that gives its digest; return that digest."""
        name = f"cleanlanguage-flat-{version}.zip"
        data = f"{name}\n".encode("ascii") if data is None else data
        (self.downloads() / name).write_bytes(data)
        digest = hashlib.sha256(data).hexdigest()
        if sidecar:
            (self.downloads() / f"{name}.sha256").write_text(f"{digest}  {name}\n", encoding="utf-8")
        return digest

    def host_as_due(self, *versions: str) -> None:
        """Commit each version as due: its pair and, when the version is not below the planted value, its flat zip
        and sidecar."""
        latch = writer.FIRST_FLAT_VERSION
        for version in versions:
            self.host_pair(version)
            if latch and [int(part) for part in version.split(".")] >= [int(part) for part in latch.split(".")]:
                self.host_flat(version)

    def flat_argv(self, checksum: str, plugin_checksum: str, flat_checksum: str) -> list[str]:
        return self.flip_argv(checksum, plugin_checksum) + ["--flat-checksum", flat_checksum]

    def keeping_argv(self, checksum: str) -> list[str]:
        return ["--version", self.next, "--checksum", checksum, "--date", "2026-12-13"]

    def flipped(self) -> tuple[str, str, str]:
        """Commit the 3 zips of self.next, host them by the writer's main with the 3 checksums, and return the
        checksums. The planted value must make self.next due."""
        skill, plugin = self.commit_pair_zips()
        sums = (skill, plugin, self.host_flat(self.next, b"flat zip bytes\n", sidecar=False))
        code, err = self.run_writer(self.flat_argv(*sums))
        self.assertEqual(code, 0, err)
        return sums

    def hosted_statics(self) -> list[str]:
        """The static_files entries of the copy's site-src/site.json that name a hosted zip, a sidecar or
        SHA256SUMS, without downloads/."""
        entries = json.loads((self.root / "site-src" / "site.json").read_text(encoding="utf-8"))["static_files"]
        return [entry[len("downloads/"):] for entry in entries
                if entry.startswith("downloads/") and HOSTED_ENTRY.fullmatch(entry[len("downloads/"):])]

    def flat_rules(self) -> list[str]:
        """The blocks of the copy's site/_headers whose first line names a flat file."""
        text = (self.root / "site" / "_headers").read_text(encoding="utf-8")
        return [block for block in text[:-1].split("\n\n") if block.startswith("/downloads/cleanlanguage-flat-")]

    @staticmethod
    def rules(name: str) -> list[str]:
        """The 2 site/_headers rules of the flat zip name and of its sidecar, as the writer writes them."""
        return [f"/downloads/{name}\n  Content-Type: application/zip\n"
                f'  Content-Disposition: attachment; filename="{name}"\n  X-Robots-Tag: noindex\n'
                "  Cache-Control: public, max-age=31536000, immutable",
                f"/downloads/{name}.sha256\n  Content-Type: text/plain; charset=utf-8\n  X-Robots-Tag: noindex\n"
                "  Cache-Control: public, max-age=31536000, immutable"]

    def test_the_flip_hosts_the_flat_zip(self):
        # The 3 published zips of self.next are committed and the planted value is that version: the run with the
        # 3 checksums leaves the 6 files, the flat sidecar exactly '<--flat-checksum>  <zip name>' with 1 LF, the
        # 2 rules of the flat files in site/_headers, the 6 names in static_files and SHA256SUMS as its 2 lines;
        # check 9 and check 7 pass the tree, and the same run and the keeping run, each with --check, then change
        # nothing.
        self.plant(self.next)
        skill, plugin, flat_sum = self.flipped()
        pair = [f"cleanlanguage-{self.next}.zip", f"cleanlanguage-{self.next}.zip.sha256",
                f"cleanlanguage-plugin-{self.next}.zip", f"cleanlanguage-plugin-{self.next}.zip.sha256"]
        flat = f"cleanlanguage-flat-{self.next}.zip"
        self.assertEqual(sorted(entry.name for entry in self.downloads().iterdir()
                                if HOSTED_ENTRY.fullmatch(entry.name)),
                         sorted(pair + [flat, f"{flat}.sha256", "SHA256SUMS"]))
        self.assertEqual((self.downloads() / f"{flat}.sha256").read_bytes(), f"{flat_sum}  {flat}\n".encode("ascii"))
        self.assertEqual((self.downloads() / "SHA256SUMS").read_bytes(),
                         f"{skill}  {pair[0]}\n{plugin}  {pair[2]}\n".encode("ascii"))
        self.assertEqual(self.flat_rules(), self.rules(flat))
        self.assertEqual(self.hosted_statics(), pair + [flat, f"{flat}.sha256", "SHA256SUMS"])
        self.assertEqual((self.gate_code(), self.headers_code()), (0, 0))
        before = self.tree_bytes()
        for argv in (self.flat_argv(skill, plugin, flat_sum), self.keeping_argv(skill)):
            code, err = self.run_writer(argv + ["--check"])
            self.assertEqual((code, err), (0, ""))
        self.assertEqual(self.tree_bytes(), before)

    def test_a_flip_without_the_flat_checksum_is_refused(self):
        # The run with --plugin-checksum for a version that is due is refused without --flat-checksum, at the
        # planted value and above it, with the flat zip committed and without it.
        skill, plugin = self.commit_pair_zips()
        self.host_flat(self.next, sidecar=False)
        for latch in (self.next, self.current):
            self.plant(latch)
            for committed in (True, False):
                if not committed:
                    (self.downloads() / f"cleanlanguage-flat-{self.next}.zip").unlink()
                self.assert_refused_unchanged(
                    self.flip_argv(skill, plugin),
                    f"from version {latch} a version is hosted with its flat zip, so this run for version "
                    f"{self.next} needs --flat-checksum, the SHA-256 of the published "
                    f"cleanlanguage-flat-{self.next}.zip; pass the published release checksum (--checksum) and "
                    "--plugin-checksum, with the published skill and plugin zips of the release committed under "
                    "site/downloads/, and --flat-checksum (the SHA-256 of the published flat zip) "
                    "with that zip committed beside them only for a version that is not below FIRST_FLAT_VERSION of "
                    "tools/set-release-links.py, for none while that is empty, every file of an incomplete hosted "
                    "pair "
                    "removed, and every file of the oldest version removed when more than 5 versions would stay, "
                    "in 1 pass\n")
                if not committed:
                    self.host_flat(self.next, sidecar=False)

    def test_a_flat_checksum_below_the_latch_is_refused(self):
        # --flat-checksum is refused for a version that is not due: one below the planted value, and every version
        # while the empty string is planted. It is refused on every run without --plugin-checksum too, due or not,
        # with a published checksum and with the zero placeholder, and a value that is no SHA-256 is refused.
        skill, plugin = self.commit_pair_zips()
        for latch, reason in ((self.later(1), f"the first version hosted with a flat zip is {self.later(1)}"),
                              ("", "no version is hosted with a flat zip")):
            self.plant(latch)
            self.assert_refused_unchanged(self.flat_argv(skill, plugin, "c" * 64),
                                          f"--flat-checksum is refused for version {self.next}: {reason}\n")
        for latch in (self.next, ""):
            self.plant(latch)
            for checksum in (skill, ZEROS):
                self.assert_refused_unchanged(
                    self.keeping_argv(checksum) + ["--flat-checksum", "c" * 64],
                    "--flat-checksum is refused without --plugin-checksum; a run that keeps the hosted version "
                    "writes no .zip.sha256 sidecar\n")
            self.assert_refused_unchanged(self.flat_argv(skill, plugin, "XYZ"),
                                          "--flat-checksum 'XYZ' is not a 64 character lower-case SHA-256\n")

    def test_a_flip_with_a_mismatched_flat_zip_is_refused(self):
        # The committed flat zip is held to --flat-checksum: another digest is refused. So is a flat zip swapped
        # together with its sidecar after the flip, a tree that check 9 and check 7 pass, since check 9 holds the
        # flat zip only to its own sidecar and check 7 reads no digest. A flat zip that is absent or a symbolic link
        # is refused too.
        self.plant(self.next)
        skill, plugin = self.commit_pair_zips()
        flat_sum = self.host_flat(self.next, b"flat zip bytes\n", sidecar=False)
        name = f"site/downloads/cleanlanguage-flat-{self.next}.zip"
        self.assert_refused_unchanged(self.flat_argv(skill, plugin, "a" * 64),
                                      f"{name} hashes to {flat_sum}, not to the --flat-checksum {'a' * 64}\n")
        argv = self.flat_argv(skill, plugin, flat_sum)
        code, err = self.run_writer(argv)
        self.assertEqual(code, 0, err)
        swapped = self.host_flat(self.next, b"another flat zip\n")
        self.assertEqual((self.gate_code(), self.headers_code()), (0, 0))
        self.assert_refused_unchanged(argv, f"{name} hashes to {swapped}, not to the --flat-checksum {flat_sum}\n")
        (self.root / name).unlink()
        self.assert_refused_unchanged(argv, f"{name} does not exist; commit the published flat zip beside the skill "
                                            "and plugin zips, and pass the published release checksum (--checksum) "
                                            "and --plugin-checksum")
        (self.root / name).symlink_to(self.downloads() / f"cleanlanguage-{self.next}.zip")
        self.assert_refused_unchanged(argv, f"{name} is not a regular file\n")

    def test_the_cap_refusal_names_the_6_files(self):
        # 6 versions hosted, each as due: the refusal names every file of the oldest version, 6 when that version
        # is due and 4 when it is below the planted value.
        oldest = ["cleanlanguage-0.0.1.zip", "cleanlanguage-0.0.1.zip.sha256", "cleanlanguage-plugin-0.0.1.zip",
                  "cleanlanguage-plugin-0.0.1.zip.sha256", "cleanlanguage-flat-0.0.1.zip",
                  "cleanlanguage-flat-0.0.1.zip.sha256"]
        for latch, count in (("0.0.1", 6), ("0.0.2", 4)):
            with self.subTest(latch):
                self.tearDown()
                self.setUp()
                self.plant(latch)
                sums = self.flipped()
                self.host_as_due(*(f"0.0.{patch}" for patch in range(1, 6)))
                reason = ("6 version pairs are hosted, but at most 5 may be; remove the oldest version's files, "
                          + ", ".join(f"site/downloads/{name}" for name in oldest[:count])
                          + ", in the same pull request\n")
                self.assert_refused_unchanged(self.keeping_argv(sums[0]), reason)
                self.assert_refused_unchanged(self.flat_argv(*sums), reason)

    def test_a_flat_file_that_counts_for_no_version_is_named(self):
        # A flat zip and sidecar left behind when the 4 pair files of their version were removed, and those of a
        # version below the planted value beside its pair: the keeping run and the run with the 3 checksums are
        # refused, and the refusal names both files with the reason. A stray of another name is named in the same
        # refusal. With the empty string planted a flat name is named as any other stray.
        flat = "site/downloads/cleanlanguage-flat-0.0.2.zip"
        fails = ", so check 9 of tools/check-release-links.py would fail; remove each in the same pull request\n"
        no_pair = "is hosted, but no zip or .zip.sha256 sidecar of the pair of version 0.0.2 is"
        below = "is hosted, but version 0.0.2 is below 0.0.3, the first version hosted with a flat zip"
        stray = ("site/downloads/cleanlanguage-flat-latest.zip is hosted, but it is not SHA256SUMS, a hosted "
                 "instructions file or a version-named zip or .zip.sha256 sidecar of a hosted family")
        for label, latch, pair, other, reason in (
            ("no pair", "0.0.1", False, False, f"{flat} {no_pair}; {flat}.sha256 {no_pair}{fails}"),
            ("below", "0.0.3", True, False, f"{flat} {below}; {flat}.sha256 {below}{fails}"),
            ("beside a stray", "0.0.3", True, True, f"{stray}; {flat} {below}; {flat}.sha256 {below}{fails}"),
        ):
            with self.subTest(label):
                self.tearDown()
                self.setUp()
                self.plant(latch)
                sums = self.flipped()
                if pair:
                    self.host_pair("0.0.2")
                if other:
                    (self.downloads() / "cleanlanguage-flat-latest.zip").write_bytes(b"stray")
                self.host_flat("0.0.2")
                self.assert_refused_unchanged(self.keeping_argv(sums[0]), reason)
                self.assert_refused_unchanged(self.flat_argv(*sums), reason)
        self.tearDown()
        self.setUp()
        skill, plugin = self.commit_pair_zips()
        code, err = self.run_writer(self.flip_argv(skill, plugin))
        self.assertEqual(code, 0, err)
        self.host_flat("0.0.2")
        self.assert_refused_unchanged(
            self.keeping_argv(skill),
            f"{flat}, {flat}.sha256 are hosted, but each is not SHA256SUMS, a hosted instructions file or a "
            f"version-named zip or .zip.sha256 sidecar of a hosted family{fails}")

    def test_a_kept_version_that_is_due_holds_its_6_files(self):
        # Beside the current version, 0.0.3 is kept with 4 files and 0.0.4, the planted value, with 6: the keeping
        # run names the 2 flat files of 0.0.4 in site/_headers and in static_files, none of 0.0.3, and check 9 and
        # check 7 pass. Without the flat zip of 0.0.4, or without its sidecar, the keeping run and the run with
        # the 3 checksums are refused, and so is a flat sidecar that gives another digest.
        self.plant("0.0.4")
        sums = self.flipped()
        self.host_as_due("0.0.3", "0.0.4")
        keeping = self.keeping_argv(sums[0])
        code, err = self.run_writer(keeping)
        self.assertEqual(code, 0, err)
        kept, current = "cleanlanguage-flat-0.0.4.zip", f"cleanlanguage-flat-{self.next}.zip"
        self.assertEqual(self.flat_rules(), self.rules(kept) + self.rules(current))
        self.assertEqual([name for name in self.hosted_statics() if "-flat-" in name],
                         [kept, f"{kept}.sha256", current, f"{current}.sha256"])
        self.assertEqual((self.gate_code(), self.headers_code()), (0, 0))
        for missing in (kept, f"{kept}.sha256"):
            data = (self.downloads() / missing).read_bytes()
            (self.downloads() / missing).unlink()
            reason = (f"the hosted pair of version 0.0.4 is incomplete: site/downloads/{missing} missing; from "
                      f"version 0.0.4 {self.WHOLE}")
            self.assert_refused_unchanged(keeping, reason)
            self.assert_refused_unchanged(self.flat_argv(*sums), reason)
            (self.downloads() / missing).write_bytes(data)
        digest = hashlib.sha256((self.downloads() / kept).read_bytes()).hexdigest()
        (self.downloads() / f"{kept}.sha256").write_text(f"{'b' * 64}  {kept}\n", encoding="utf-8")
        reason = f"site/downloads/{kept}.sha256 does not name site/downloads/{kept} with its digest {digest}; "
        self.assert_refused_unchanged(keeping, reason)
        self.assert_refused_unchanged(self.flat_argv(*sums), reason)

    def test_the_current_version_that_is_due_is_kept_with_its_6_files_only(self):
        # After the flip, a keeping run without the flat sidecar or the flat zip of the current version is
        # refused.
        self.plant(self.next)
        sums = self.flipped()
        flat = f"cleanlanguage-flat-{self.next}.zip"
        for missing in (f"{flat}.sha256", flat):
            (self.downloads() / missing).unlink()
            self.assert_refused_unchanged(
                self.keeping_argv(sums[0]),
                f"the hosted pair of version {self.next} is incomplete: site/downloads/{missing} missing; from "
                f"version {self.next} {self.WHOLE}")
            self.host_flat(self.next, b"flat zip bytes\n")

    def test_a_lone_plugin_zip_of_a_due_version_is_refused(self):
        # The plugin-only layout of self.next, which the fixture's pair latch allows: the published keeping run
        # passes it while the empty string is planted, and from the planted value it is refused, by the check 7
        # that the writer runs with its own value, which names the 5 other files of the version.
        self.host_plugin_only(self.next)
        argv = self.keeping_argv("a" * 64)
        code, err = self.run_writer(argv + ["--check"])
        self.assertEqual((code, err), (1, ""))
        self.plant(self.next)
        others = (f"cleanlanguage-{self.next}.zip", f"cleanlanguage-{self.next}.zip.sha256",
                  f"cleanlanguage-flat-{self.next}.zip", f"cleanlanguage-flat-{self.next}.zip.sha256",
                  f"cleanlanguage-plugin-{self.next}.zip.sha256")
        self.assert_refused_unchanged(
            argv, "site/_headers, as this run would leave it, fails check 7 of tools/check-headers.py: "
                  f"site/downloads/cleanlanguage-plugin-{self.next}.zip is hosted without "
                  + ", ".join(f"site/downloads/{name}" for name in others)
                  + f"; from version {self.next} a hosted version is a complete pair with its flat zip, the 3 zips "
                    "and the 3 .zip.sha256 sidecars.")


if __name__ == "__main__":
    unittest.main()
