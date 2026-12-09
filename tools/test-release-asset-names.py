#!/usr/bin/env python3
"""Test tools/release_assets.py, the one definition of the release asset names (TODO 398).

Part (a), the oracle: every constant, builder, published name, the SHA256SUMS order and the
packager's output ERE are pinned to independent literals written out here, byte for byte, so any
undo of a constant, a name, an order or the ERE fails. zip_regex and zip_regex_bytes are pinned by
behaviour, not pattern text, since re.escape's output is version-defined. The CLI is run as a
separate python3 -I process: each happy path pins exit 0, empty stderr and stdout exactly; each
refusal pins exit 2, empty stdout and stderr exactly the USAGE line.

The module is loaded by its explicit path, never through sys.path.

Part (b) runs tools/check-release-asset-names.py on fixtures, the plan section 5 table plus the
rows named beside it, each fixture a git work tree whose root the lint is given with --root; the
root cases pin each refusal of the root and its folders (exit 3), that git is never taken from
inside the root (run from the root, as the callers run the lint) nor from a default list when the
PATH variable is unset, that a file name that is not UTF-8 is printed back byte for byte, and that
a name holding a line-breaking character is written escaped on 1 line. Part (c)
runs the lint on the repository, on 2 reverts, and on a sums name added to tools/build-site.py
outside its exempt value. Part (d) pins the wiring of the 5 Python tools,
the 2 scripts and release-skill.yml to the module, and the SHA256SUMS order guards of the 3
Python readers, each branch of their stem proof included. These cases run git, which must be
installed.

Exit 0 when every case passes; 1 otherwise.
"""

from __future__ import annotations

import ast
import contextlib
import hashlib
import io
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import textwrap
import types
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
MODULE_PATH = TOOLS / "release_assets.py"

PUBLISHED = (
    "cleanlanguage.zip",
    "cleanlanguage.zip.sha256",
    "cleanlanguage-1.2.3.zip",
    "cleanlanguage-1.2.3.zip.sha256",
    "cleanlanguage-plugin-1.2.3.zip",
    "cleanlanguage-plugin-1.2.3.zip.sha256",
    "SHA256SUMS",
)
SUMS = ("cleanlanguage-1.2.3.zip", "cleanlanguage-plugin-1.2.3.zip")
USAGE = "usage: release_assets.py published X.Y.Z | name KIND [X.Y.Z] | output-ere\n"
OUTPUT_ERE = (
    r"^(cleanlanguage(-[0123456789]+\.[0123456789]+\.[0123456789]+)?\.zip(\.sha256)?"
    r"|cleanlanguage-plugin-[0123456789]+\.[0123456789]+\.[0123456789]+\.zip(\.sha256)?|SHA256SUMS)$"
)
KINDS = {
    "stable-zip": "cleanlanguage.zip",
    "stable-sum": "cleanlanguage.zip.sha256",
    "skill-zip": "cleanlanguage-1.2.3.zip",
    "skill-sum": "cleanlanguage-1.2.3.zip.sha256",
    "plugin-zip": "cleanlanguage-plugin-1.2.3.zip",
    "plugin-sum": "cleanlanguage-plugin-1.2.3.zip.sha256",
    "sums": "SHA256SUMS",
}
# The 4th is U+FF11 FULLWIDTH DIGIT ONE, then .2.3.
REFUSED_VERSIONS = ("1.2", "1.2.3\n", "../1.2.3", "\uff11.2.3")
BAD_USAGE = (
    [],
    ["no-such-command"],
    ["name"],
    ["name", "stable-zip"],
    ["name", "stable-zip", "1.2.3", "x"],
    ["name", "plugin-latest", "1.2.3"],
    ["name", "plugin-glob", "1.2.3"],
    ["name", "no-such-kind"],
    ["name", "no-such-kind", "1.2.3"],
    ["published"],
    ["published", "1.2.3", "x"],
    ["output-ere", "x"],
)


def load():
    module = types.ModuleType("release_assets")
    module.__file__ = str(MODULE_PATH)
    exec(compile(MODULE_PATH.read_bytes(), str(MODULE_PATH), "exec", dont_inherit=True), module.__dict__)
    return module


def cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-I", str(MODULE_PATH), *args],
        capture_output=True, check=False,
    )


class OracleTest(unittest.TestCase):
    """Part (a): the module against today's literals."""

    def setUp(self):
        self.ra = load()

    def test_constants(self):
        self.assertEqual(self.ra.SKILL_STEM, "cleanlanguage")
        self.assertEqual(self.ra.PLUGIN_STEM, "cleanlanguage-plugin")
        self.assertEqual(self.ra.ZIP_SUFFIX, ".zip")
        self.assertEqual(self.ra.SUM_SUFFIX, ".sha256")
        self.assertEqual(self.ra.SUMS_NAME, "SHA256SUMS")
        self.assertEqual(self.ra.LATEST_NAME, "latest")
        self.assertEqual(self.ra.USAGE, USAGE)

    def test_builders(self):
        self.assertEqual(self.ra.stable_zip(), "cleanlanguage.zip")
        self.assertEqual(self.ra.skill_zip("1.2.3"), "cleanlanguage-1.2.3.zip")
        self.assertEqual(self.ra.plugin_zip("1.2.3"), "cleanlanguage-plugin-1.2.3.zip")
        self.assertEqual(self.ra.plugin_latest(), "cleanlanguage-plugin-latest.zip")
        self.assertEqual(self.ra.plugin_glob(), "cleanlanguage-plugin-*.zip")
        self.assertEqual(self.ra.checksum("cleanlanguage.zip"), "cleanlanguage.zip.sha256")

    def test_published_and_sums(self):
        self.assertEqual(self.ra.published("1.2.3"), PUBLISHED)
        self.assertEqual(self.ra.sums_names("1.2.3"), SUMS)

    def test_output_ere(self):
        self.assertEqual(self.ra.output_ere(), OUTPUT_ERE)

    def test_zip_regex_behaviour(self):
        import re
        for stem, name in (("cleanlanguage", "cleanlanguage-1.2.3.zip"),
                           ("cleanlanguage-plugin", "cleanlanguage-plugin-1.2.3.zip")):
            stem_value = getattr(self.ra, "SKILL_STEM" if stem == "cleanlanguage" else "PLUGIN_STEM")
            pattern = self.ra.zip_regex(stem_value, r"1\.2\.3")
            self.assertIsNotNone(re.fullmatch(pattern, name), name)
            self.assertIsNone(re.fullmatch(pattern, name[:-4] + "xzip"), name)
            pattern_bytes = self.ra.zip_regex_bytes(stem_value, r"1\.2\.3")
            self.assertIsInstance(pattern_bytes, bytes)
            self.assertIsNotNone(re.fullmatch(pattern_bytes, name.encode("ascii")), name)
            self.assertIsNone(re.fullmatch(pattern_bytes, (name[:-4] + "xzip").encode("ascii")), name)

    def test_builders_refuse_versions(self):
        for builder in (self.ra.skill_zip, self.ra.plugin_zip, self.ra.published, self.ra.sums_names):
            for version in REFUSED_VERSIONS:
                with self.subTest(builder=builder.__name__, version=version):
                    with self.assertRaises(ValueError):
                        builder(version)


class CliTest(unittest.TestCase):
    """Part (a): the CLI contract."""

    def assert_out(self, args, expected: str):
        result = cli(*args)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, expected.encode("utf-8"), b""), args)

    def assert_usage(self, args):
        result = cli(*args)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b"", USAGE.encode("utf-8")), args)

    def test_published(self):
        self.assert_out(["published", "1.2.3"], "".join(name + "\n" for name in PUBLISHED))

    def test_name_kinds(self):
        for kind, expected in KINDS.items():
            with self.subTest(kind=kind):
                self.assert_out(["name", kind, "1.2.3"], expected + "\n")
        self.assert_out(["name", "plugin-latest"], "cleanlanguage-plugin-latest.zip\n")
        self.assert_out(["name", "plugin-glob"], "cleanlanguage-plugin-*.zip\n")

    def test_output_ere(self):
        self.assert_out(["output-ere"], OUTPUT_ERE + "\n")

    def test_refused_versions(self):
        for version in REFUSED_VERSIONS:
            with self.subTest(command="published", version=version):
                self.assert_usage(["published", version])
            for kind in KINDS:
                with self.subTest(kind=kind, version=version):
                    self.assert_usage(["name", kind, version])

    def test_bad_usage(self):
        for args in BAD_USAGE:
            with self.subTest(args=args):
                self.assert_usage(args)


# Part (b): the lint self-tests, the plan section 5 table plus row b17 (section 11, T6) and the rows named beside it.
LINT_PATH = TOOLS / "check-release-asset-names.py"
REPO = TOOLS.parent
T0 = {
    "tools/copy-baseline.py": 'P = ".baseline/SHA256SUMS"\n',
    "tools/check-baseline-pin.py": 'P = ".baseline/SHA256SUMS"\n',
    # The exempt value of tools/build-site.py: the name of the vendored parser's manifest.
    "tools/build-site.py": 'VENDOR_MANIFEST_NAME = "SHA256SUMS"\n',
    "tools/notes.txt": "echo ok\n",
    ".github/workflows/ok.yml": "on: push\n",
}
SYMLINK = object()
# g1: a folder; g2: .github a real folder holding a symlink workflows to a folder that holds ok.yml; g3: mode 000.
FOLDER = object()
LINKED_WORKFLOWS = object()
UNREADABLE = object()
# g6: a scope folder (holding ok.yml) set to mode 000 after the tree is built.
UNREADABLE_FOLDER = object()
# f5: an empty folder; t1: an entry removed after the lint and module are copied in.
EMPTY_FOLDER = object()
ABSENT = object()
# git runs with no GIT_ variable, as the lint runs it, so the caller's environment cannot redirect it.
GIT_ENV = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}


def git_init(root: Path) -> None:
    subprocess.run(["git", "init", "-q", str(root)], env=GIT_ENV, capture_output=True, check=True)


def hit(*lines):
    return ("HIT", lines)


def ok(count):
    return ("OK", count)


def refuse(*lines):
    return ("REFUSE", lines)


def refuse_root(*lines):
    """A refusal of the root or its folders: exit 3, empty stdout, these stderr lines."""
    return ("ROOT", lines)


def hit_and_refuse(hits, refusals):
    return ("BOTH", (hits, refusals))


def in_turn(*cases):
    """Several trees 1 row checks in turn, each a pair of changes and expected result; the row fails when any
    does."""
    return ("TURN", cases)


ROWS = {
    "b1": ({"tools/case.py": 'X = "cleanlanguage.zip"\n'}, hit("tools/case.py:1")),
    "b2": ({"tools/case.py": 'X = ("clean" "language.zip")\n'}, hit("tools/case.py:1")),
    "b3": ({"tools/case.py": 'X = "clean\\x6canguage.zip"\n'}, hit("tools/case.py:1")),
    "b4": ({"tools/case.py": 'X = b"cleanlanguage.zip"\n'}, hit("tools/case.py:1")),
    "b5": ({"tools/case.py": "X = f\"cleanlanguage-{d['v']}.zip\"\n"}, hit("tools/case.py:1")),
    "b6": ({"tools/case.py": 'X = f"cleanlanguage-" f"{v}.zip"\n'}, hit("tools/case.py:1")),
    "b7": ({"tools/case.py": 'X = "cleanlanguage-plugin"\n'}, hit("tools/case.py:1")),
    "b8": ({"tools/case.py": 'X = "SHA256SUMS"\n'}, hit("tools/case.py:1")),
    "b9": ({"tools/case.py": 'X = "CLEANLANGUAGE.ZIP"\n'}, hit("tools/case.py:1")),
    "b10": ({"tools/case.py": 'def f():\n    """cleanlanguage.zip"""\n'}, ok(6)),
    "b11": ({"tools/case.sh": "rm -f dist/cleanlanguage.zip\n"}, hit("tools/case.sh:1")),
    "b12": ({".github/workflows/case.yml": "        run: rm -f dist/SHA256SUMS\n"}, hit(".github/workflows/case.yml:1")),
    "b13": ({".github/workflows/case.yaml": "        run: rm -f dist/SHA256SUMS\n"}, hit(".github/workflows/case.yaml:1")),
    "b14": ({"tools/case.sh": "  # rm -f dist/cleanlanguage.zip\n"}, ok(6)),
    "b15": ({".github/workflows/case.yml": "  # rm -f dist/SHA256SUMS\n"}, ok(6)),
    "b16": ({"tools/case.sh": 'echo "cleanlanguage ships a zip"\n'}, ok(6)),
    "b17": ({"tools/case.py": 'def f():\n    pass\n    "cleanlanguage.zip"\n'}, hit("tools/case.py:3")),
    "x1": ({"tools/test-case.py": 'X = "cleanlanguage.zip"\n'}, ok(5)),
    # The fixture holds the real module, which the lint loads, so the literal is appended to it.
    "x2": ({"tools/release_assets.py": MODULE_PATH.read_text(encoding="utf-8") + 'X = "cleanlanguage.zip"\n'}, ok(5)),
    "x3": ({"tools/sub/case.sh": "rm -f dist/cleanlanguage.zip\n"}, ok(5)),
    # Rows beyond the plan section 5 table. x4 and x5 pin the exact test- prefix and the exact
    # module name of the exclusions; b9p and b9s the case-insensitive flag of the plugin and sums branches; b10a the
    # docstring skip of an async function.
    "x4": ({"tools/testcase.py": 'X = "cleanlanguage.zip"\n'}, hit("tools/testcase.py:1")),
    "x5": ({"tools/release_assets2.py": 'X = "cleanlanguage.zip"\n'}, hit("tools/release_assets2.py:1")),
    "b9p": ({"tools/case.py": 'X = "CLEANLANGUAGE-PLUGIN"\n'}, hit("tools/case.py:1")),
    "b9s": ({"tools/case.py": 'X = "sha256sums"\n'}, hit("tools/case.py:1")),
    "b10a": ({"tools/case.py": 'async def f():\n    """cleanlanguage.zip"""\n'}, ok(6)),
    # b10b: a bytes constant in the place of a docstring is no docstring, so it is read like any other value.
    "b10b": ({"tools/case.py": 'def f():\n    b"cleanlanguage.zip"\n'}, hit("tools/case.py:2")),
    # n5: a field whose value is a constant other than a str (an int, a bytes or None) stays 1 U+0000.
    "n5": ({"tools/case.py": "X = f\"{1}{b'x'}{None}\"\n"}, ok(6)),
    # g1 to g5 pin the scope handling: a folder with a scoped name is no file of the set, so the empty-scope test
    # sees no regular file (g1); a symlinked scope folder is refused (g2); an unreadable file is refused, not a
    # traceback (g3, skipped as root); a coding declaration is honoured as the interpreter honours it, so a name the
    # declaration reveals is a hit (g4: under unicode_escape, \x0a ends the comment and starts line 3).
    "g1": ({".github/workflows/ok.yml": None, ".github/workflows/only.yml": FOLDER},
           refuse("refuse: empty-scope: .github/workflows/")),
    # g2: a symlinked .github/workflows/ is a refusal of the root's folders, exit 3.
    "g2": ({".github/workflows/ok.yml": None, ".github": LINKED_WORKFLOWS},
           refuse_root("refuse: symlink: .github/workflows/")),
    "g3": ({"tools/case.sh": UNREADABLE}, refuse("refuse: unreadable: tools/case.sh")),
    "g4": ({"tools/case.py": '# -*- coding: unicode_escape -*-\nX = 1  # \\x0aY = "cleanlanguage.zip"\n'},
           hit("tools/case.py:3")),
    # g5: a t-string is joined as an f-string is (skipped where the interpreter has no t-strings).
    "g5": ({"tools/case.py": 'X = t"cleanlanguage-{v}.zip"\n'}, hit("tools/case.py:1")),
    "r1": ({"tools/case.sh": "zip_name=\"$(printf 'cleanlanguage-%s.zip' \"$v\")\"\n"}, hit("tools/case.sh:1")),
    "r2": ({".github/workflows/case.yml": "        run: echo \"${{ format('cleanlanguage-{0}.zip', inputs.version) }}\"\n"},
           hit(".github/workflows/case.yml:1")),
    "r3": ({"tools/case.sh": 'sums="${sums_name:-SHA256SUMS}"\n'}, hit("tools/case.sh:1")),
    "s1": ({".github/workflows/case.yml": '        run: echo cleanlanguage-${{ format("{0}", v) }}.zip\n'},
           hit(".github/workflows/case.yml:1")),
    "s2": ({".github/workflows/case.yml": "        run: echo cleanlanguage-${{ a }}.zip ${{ b }}\n"},
           hit(".github/workflows/case.yml:1")),
    "s3": ({"tools/case.sh": "echo cleanlanguage-${v:- }.zip\n"}, hit("tools/case.sh:1")),
    "s4": ({"tools/case.sh": "echo cleanlanguage-$(cat v).zip\n"}, hit("tools/case.sh:1")),
    "s5": ({"tools/case.sh": "echo cleanlanguage-$(a b).zip $(c)\n"}, hit("tools/case.sh:1")),
    "s6": ({"tools/case.sh": "echo cleanlanguage-$(echo $(cat v)).zip\n"}, hit("tools/case.sh:1")),
    "s7": ({"tools/case.sh": "echo cleanlanguage-`cat v`.zip\n"}, hit("tools/case.sh:1")),
    "s8": ({"tools/case.sh": "echo cleanlanguage-`a`.zip `b`\n"}, hit("tools/case.sh:1")),
    "s9": ({"tools/case.sh": 'echo cleanlanguage-"x".zip\n'}, hit("tools/case.sh:1")),
    "s10": ({"tools/case.sh": "echo cleanlanguage-'x'.zip\n"}, hit("tools/case.sh:1")),
    "s11": ({"tools/case.sh": "echo cleanlanguage-`x.zip\n"}, hit("tools/case.sh:1")),
    "e1": ({}, ok(5)),
    # n1 and n2: nested PEP 701 and PEP 750 string forms are joined as the literal they spell
    # (n2 skipped where the interpreter has no t-strings). n3: a field with a format spec stays 1 U+0000.
    # l1: the lint is in its own scope, so a name added to a string of the lint is a hit. g6: a scope folder that
    # cannot be listed is refused as unreadable, never taken as empty (skipped as root).
    "n1": ({"tools/case.py": "X = f\"{'cleanlanguage'}-{v}.zip\"\n"}, hit("tools/case.py:1")),
    "n2": ({"tools/case.py": "X = t\"cleanlanguage-{f'{v}.zip'}\"\n"}, hit("tools/case.py:1")),
    "n3": ({"tools/case.py": "X = f\"{'cleanlanguage':>5}-{v}.zip\"\n"}, ok(6)),
    "l1": ({"tools/" + LINT_PATH.name: LINT_PATH.read_text(encoding="utf-8") + 'X = "cleanlanguage.zip"\n'},
           hit(f"tools/{LINT_PATH.name}:{len(LINT_PATH.read_text(encoding='utf-8').split(chr(10)))}")),
    "g6": ({".github/workflows": UNREADABLE_FOLDER}, refuse("refuse: unreadable: .github/workflows/")),
    "e2": ({"tools/copy-baseline.py": 'P = ".baseline/SHA256SUMS"\nZ = "cleanlanguage.zip"\n'}, hit("tools/copy-baseline.py:2")),
    "e3": ({"tools/copy-baseline.py": 'P = ".baseline/SHA256SUMS"\nQ = "cleanlanguage-plugin"\n'}, hit("tools/copy-baseline.py:2")),
    "e4": ({"tools/copy-baseline.py": "P = 1\n"}, refuse("refuse: stale-exemption: tools/copy-baseline.py")),
    "e5": ({"tools/check-baseline-pin.py": None}, refuse("refuse: stale-exemption: tools/check-baseline-pin.py")),
    "f1": ({"tools/case.sh": SYMLINK}, refuse("refuse: symlink: tools/case.sh")),
    "f2": ({"tools/case.sh": b"echo \xff\n"}, refuse("refuse: not-utf8: tools/case.sh")),
    "f3": ({"tools/case.py": "def (:\n"}, refuse("refuse: unparsable: tools/case.py")),
    "f4": ({"tools/copy-baseline.py": None, "tools/check-baseline-pin.py": None},
           # The lint itself is in scope, so tools/ always holds a regular file of its set and its empty-scope
           # refusal no longer fires while the lint lies there; an unlistable tools/ is refused as unreadable.
           refuse("refuse: stale-exemption: tools/check-baseline-pin.py",
                  "refuse: stale-exemption: tools/copy-baseline.py")),
    # f5: .github/workflows/ is a real folder holding no file of its set; f6: it is missing under a real .github/,
    # a refusal of the root's folders (exit 3).
    "f5": ({".github/workflows/ok.yml": None, ".github/workflows": EMPTY_FOLDER},
           refuse("refuse: empty-scope: .github/workflows/")),
    "f6": ({".github/workflows/ok.yml": None, ".github": EMPTY_FOLDER},
           refuse_root("refuse: not-a-directory: .github/workflows/")),
    # t1: with the lint absent from the tools/ it reads, the empty-scope refusal of tools/ fires.
    "t1": ({"tools/check-release-asset-names.py": ABSENT, "tools/copy-baseline.py": None,
            "tools/check-baseline-pin.py": None, "tools/build-site.py": None},
           refuse("refuse: empty-scope: tools/", "refuse: stale-exemption: tools/build-site.py",
                  "refuse: stale-exemption: tools/check-baseline-pin.py",
                  "refuse: stale-exemption: tools/copy-baseline.py")),
    # c1 to c3: a carriage return, or U+2028, inside an LF line ends a piece that is read on its own, under the
    # number of its LF line (c3 is line 2, which a splitlines reader would number 3).
    "c1": ({".github/workflows/case.yml": "# note\r- cleanlanguage-1.0.0.zip\non: push\n"},
           hit(".github/workflows/case.yml:1")),
    "c2": ({".github/workflows/case.yml": "# note run: rm -f dist/SHA256SUMS\n"},
           hit(".github/workflows/case.yml:1")),
    "c3": ({"tools/case.sh": "echo ok\n# x\rrm -f dist/cleanlanguage.zip\necho ok\n"}, hit("tools/case.sh:2")),
    # h1: a hit and a refusal are both printed; h2: hits sorted by path then line, a line that hits on the raw and
    # the sanitized side printed once.
    "h1": ({"tools/case.py": 'X = "cleanlanguage.zip"\n', "tools/bad.sh": b"echo \xff\n"},
           hit_and_refuse(("tools/case.py:1",), ("refuse: not-utf8: tools/bad.sh",))),
    "h2": ({"tools/case.sh": "rm cleanlanguage.zip\nrm SHA256SUMS\n", "tools/a.sh": "rm 'SHA256SUMS'\n"},
           hit("tools/a.sh:1", "tools/case.sh:1", "tools/case.sh:2")),
    # w1: a subfolder of .github/workflows/ is not read; w2: nor is a file there with another suffix.
    "w1": ({".github/workflows/sub/case.yml": "run: rm -f dist/SHA256SUMS\n"}, ok(5)),
    "w2": ({".github/workflows/notes.txt": "run: rm -f dist/SHA256SUMS\n"}, ok(5)),
    # n4: a field with a conversion stays 1 U+0000, even when its value is a str constant.
    "n4": ({"tools/case.py": "X = f\"{'cleanlanguage'!s}-{v}.zip\"\n"}, ok(6)),
    # c4 and c5: U+0085 and U+2029 end a piece as a carriage return and U+2028 do.
    "c4": ({".github/workflows/case.yml": "# note\x85run: rm -f dist/SHA256SUMS\n"},
           hit(".github/workflows/case.yml:1")),
    "c5": ({".github/workflows/case.yml": "# note run: rm -f dist/SHA256SUMS\n"},
           hit(".github/workflows/case.yml:1")),
    # e6: an exempt file refused on another ground gives that refusal alone, with no stale-exemption beside it.
    "e6": ({"tools/copy-baseline.py": "def (:\n"}, refuse("refuse: unparsable: tools/copy-baseline.py")),
    # e7: an exempt file whose string values hold no sums-name match is stale. The int of e4 is no value the walk
    # reads, so e4 never reaches the test that a value of an exempt file matched the sums branch; e7 does.
    "e7": ({"tools/copy-baseline.py": 'P = "other"\n'}, refuse("refuse: stale-exemption: tools/copy-baseline.py")),
    # f7 and f8: a source nested past the parser's stack raises MemoryError, not SyntaxError, and is refused as
    # unparsable, never a traceback. UnparsableTest pins RecursionError, which depends on the stack size.
    "f7": ({"tools/case.py": "X = " + "+" * 6000 + "1\n"}, refuse("refuse: unparsable: tools/case.py")),
    "f8": ({"tools/case.py": "X = " + "-" * 200000 + "1\n"}, refuse("refuse: unparsable: tools/case.py")),
    # v1 to v13: the exempt value of tools/build-site.py (T0 holds it alone, so every ok row pins that it is spared).
    # Only the one constant is spared: the sums name elsewhere in the file (v1) is a hit. v2 checks 2 trees in turn,
    # since the lint prints a line once however many matches it holds: the assignment sharing its line with other
    # code is no hit, which fails when the exemption is removed, and a second sums name on that line is a hit, which
    # fails when the exemption is widened to the line or the file. Nothing is spared, and the exemption is stale,
    # when the statement is doubled (v3), its value differs in letter case (v4), is bytes (v8) or is no constant
    # (v13), the file is missing (v5), or the assignment is nested (v6), annotated (v7) or has more targets (v9).
    # v10: the value is compared with the module's sums name, never a spelled copy of it. v11: only the sums branch
    # is lifted from the spared value, so a match of another branch there is a hit. v12: an augmented assignment is
    # no plain assignment, so it neither counts as one nor cancels the exemption.
    "v1": ({"tools/build-site.py": 'VENDOR_MANIFEST_NAME = "SHA256SUMS"\ndef f():\n    return "SHA256SUMS"\n'},
           hit("tools/build-site.py:3")),
    "v2": ({}, in_turn(({"tools/build-site.py": 'VENDOR_MANIFEST_NAME = "SHA256SUMS"; X = 1\n'}, ok(5)),
                       ({"tools/build-site.py": 'VENDOR_MANIFEST_NAME = "SHA256SUMS"; X = "SHA256SUMS"\n'},
                        hit("tools/build-site.py:1")))),
    "v3": ({"tools/build-site.py": 'VENDOR_MANIFEST_NAME = "SHA256SUMS"\nVENDOR_MANIFEST_NAME = "SHA256SUMS"\n'},
           hit_and_refuse(("tools/build-site.py:1", "tools/build-site.py:2"),
                          ("refuse: stale-exemption: tools/build-site.py",))),
    "v4": ({"tools/build-site.py": 'VENDOR_MANIFEST_NAME = "sha256sums"\n'},
           hit_and_refuse(("tools/build-site.py:1",), ("refuse: stale-exemption: tools/build-site.py",))),
    "v5": ({"tools/build-site.py": None}, refuse("refuse: stale-exemption: tools/build-site.py")),
    "v6": ({"tools/build-site.py": 'def f():\n    VENDOR_MANIFEST_NAME = "SHA256SUMS"\n'},
           hit_and_refuse(("tools/build-site.py:2",), ("refuse: stale-exemption: tools/build-site.py",))),
    "v7": ({"tools/build-site.py": 'VENDOR_MANIFEST_NAME: str = "SHA256SUMS"\n'},
           hit_and_refuse(("tools/build-site.py:1",), ("refuse: stale-exemption: tools/build-site.py",))),
    "v8": ({"tools/build-site.py": 'VENDOR_MANIFEST_NAME = b"SHA256SUMS"\n'},
           hit_and_refuse(("tools/build-site.py:1",), ("refuse: stale-exemption: tools/build-site.py",))),
    "v9": ({"tools/build-site.py": 'VENDOR_MANIFEST_NAME = X = "SHA256SUMS"\n'},
           hit_and_refuse(("tools/build-site.py:1",), ("refuse: stale-exemption: tools/build-site.py",))),
    # v10 and v11 hold the real module with SUMS_NAME rebound after it, which the lint reads as the sums name.
    "v10": ({"tools/release_assets.py": MODULE_PATH.read_text(encoding="utf-8") + 'SUMS_NAME = "B2SUMS"\n',
             "tools/copy-baseline.py": 'P = ".baseline/B2SUMS"\n',
             "tools/check-baseline-pin.py": 'P = ".baseline/B2SUMS"\n',
             "tools/build-site.py": 'VENDOR_MANIFEST_NAME = "B2SUMS"\n'}, ok(5)),
    "v11": ({"tools/release_assets.py": MODULE_PATH.read_text(encoding="utf-8")
             + 'SUMS_NAME = "cleanlanguage-plugin.sums"\n',
             "tools/copy-baseline.py": 'P = "cleanlanguage-plugin.sums"\n',
             "tools/check-baseline-pin.py": 'P = "cleanlanguage-plugin.sums"\n',
             "tools/build-site.py": 'VENDOR_MANIFEST_NAME = "cleanlanguage-plugin.sums"\n'},
            hit("tools/build-site.py:1", "tools/check-baseline-pin.py:1", "tools/copy-baseline.py:1")),
    "v12": ({"tools/build-site.py": 'VENDOR_MANIFEST_NAME = "SHA256SUMS"\nVENDOR_MANIFEST_NAME += ""\n'}, ok(5)),
    "v13": ({"tools/build-site.py": "VENDOR_MANIFEST_NAME = SUMS\n"},
            refuse("refuse: stale-exemption: tools/build-site.py")),
    # v14 to v17 pin checks that v1 to v13 do not reach. v14: a target that is no plain name (an
    # attribute, a subscript or a tuple) is passed over, never read for a name. v15: the value is spared only in the
    # file the table names, so the same assignment in another file is a hit. v16: the file of an exempt value refused
    # on another ground gives that refusal alone, with no stale-exemption beside it. v17: a shell or workflow line,
    # whose values have no node, is never spared, so a sums name there is a hit beside the spared value.
    "v14": ({"tools/build-site.py": 'VENDOR_MANIFEST_NAME = "SHA256SUMS"\nX.y = 1\nX[0] = 1\nA, B = 1, 2\n'}, ok(5)),
    "v15": ({"tools/case.py": 'VENDOR_MANIFEST_NAME = "SHA256SUMS"\n'}, hit("tools/case.py:1")),
    "v16": ({"tools/build-site.py": "def (:\n"}, refuse("refuse: unparsable: tools/build-site.py")),
    "v17": ({"tools/case.sh": "rm SHA256SUMS\n", ".github/workflows/case.yml": "run: rm SHA256SUMS\n"},
            hit(".github/workflows/case.yml:1", "tools/case.sh:1")),
}


def run_lint(root, lint: Path = LINT_PATH, cwd=None, env=None, args=None, flags=()) -> subprocess.CompletedProcess:
    """Run lint (the repository's own by default) with --root root, from cwd or else a working directory outside
    root: the lint reads the root it is given, never the folder it lies in or the working directory. flags are
    interpreter options given before -I."""
    argv = ["--root", str(root)] if args is None else args
    with tempfile.TemporaryDirectory() as elsewhere:
        return subprocess.run([sys.executable, *flags, "-I", str(lint), *argv], cwd=cwd or elsewhere, env=env,
                              capture_output=True, check=False)


def build_fixture(root: Path, changes: dict) -> None:
    (root / "tools").mkdir(parents=True, exist_ok=True)
    git_init(root)
    shutil.copyfile(LINT_PATH, root / "tools" / LINT_PATH.name)
    shutil.copyfile(MODULE_PATH, root / "tools" / MODULE_PATH.name)
    locked = []
    for rel, content in {**T0, **changes}.items():
        path = root / rel
        if content is None:
            continue
        if content is UNREADABLE_FOLDER:
            locked.append(path)
            continue
        if content is ABSENT:
            path.unlink()
            continue
        if content is EMPTY_FOLDER:
            path.mkdir(parents=True, exist_ok=True)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        if content is SYMLINK:
            os.symlink("notes.txt", path)
        elif content is FOLDER:
            path.mkdir()
        elif content is LINKED_WORKFLOWS:
            (root / "elsewhere").mkdir()
            (root / "elsewhere" / "ok.yml").write_bytes(b"on: push\n")
            path.mkdir(exist_ok=True)
            if (path / "workflows").exists():
                shutil.rmtree(path / "workflows")
            os.symlink("../elsewhere", path / "workflows")
        elif content is UNREADABLE:
            path.write_bytes(b"echo ok\n")
            path.chmod(0)
        elif isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_bytes(content.encode("utf-8"))
    for path in locked:
        path.chmod(0)


class LintTableTest(unittest.TestCase):
    def check_row(self, name):
        changes, expected = ROWS[name]
        if expected[0] == "TURN":
            for step, (step_changes, step_expected) in enumerate(expected[1], start=1):
                with self.subTest(step=step):
                    self.check_tree(name, step_changes, step_expected)
        else:
            self.check_tree(name, changes, expected)

    def check_tree(self, name, changes, expected):
        kind, value = expected
        if any(content is UNREADABLE or content is UNREADABLE_FOLDER for content in changes.values()) and os.geteuid() == 0:
            self.skipTest("root reads a mode 000 file, so this row needs a uid other than 0")
        if name in ("g5", "n2") and not hasattr(ast, "TemplateStr"):
            self.skipTest("this interpreter has no t-strings")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            try:
                build_fixture(root, changes)
                result = run_lint(root)
            finally:
                for rel, content in changes.items():
                    if content is UNREADABLE_FOLDER:
                        (root / rel).chmod(0o755)
        def lines(items):
            return "".join(f"{line}\n" for line in items).encode()
        if kind == "HIT":
            self.assertEqual((result.returncode, result.stdout, result.stderr), (1, lines(value), b""))
        elif kind == "OK":
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, f"ok: {value} files\n".encode(), b""))
        elif kind == "BOTH":
            self.assertEqual((result.returncode, result.stdout, result.stderr), (1, lines(value[0]), lines(value[1])))
        elif kind == "ROOT":
            self.assertEqual((result.returncode, result.stdout, result.stderr), (3, b"", lines(value)))
        else:
            self.assertEqual((result.returncode, result.stdout, result.stderr), (1, b"", lines(value)))


for _name in ROWS:
    setattr(LintTableTest, f"test_row_{_name}_", lambda self, _n=_name: self.check_row(_n))


# Part (c): the lint on the repository, and reverts of it.
FIRST_SUM_REVERT = "first_sum=\"$(cut -d' ' -f1 < dist/cleanlanguage.zip.sha256)\"\n"
SKILL_LOOP_REVERT = (
    '              for asset in cleanlanguage.zip cleanlanguage.zip.sha256 "cleanlanguage-${VERSION}.zip" '
    '"cleanlanguage-${VERSION}.zip.sha256" "cleanlanguage-plugin-${VERSION}.zip" '
    '"cleanlanguage-plugin-${VERSION}.zip.sha256" SHA256SUMS; do\n'
)


def copy_scope(root: Path) -> None:
    git_init(root)
    for folder in ("tools", ".github/workflows"):
        (root / folder).mkdir(parents=True)
        for entry in sorted((REPO / folder).iterdir()):
            if entry.is_file() and not entry.is_symlink():
                shutil.copyfile(entry, root / folder / entry.name)


def replace_unique_line(path: Path, test, replacement: str) -> int:
    lines = path.read_text(encoding="utf-8").split("\n")
    found = [index for index, line in enumerate(lines) if test(line)]
    if len(found) != 1:
        raise AssertionError(f"{path.name}: expected 1 matching line, found {len(found)}")
    lines[found[0]] = replacement.rstrip("\n")
    path.write_text("\n".join(lines), encoding="utf-8")
    return found[0] + 1


def scoped_count(root: Path) -> int:
    """The plan section 1 scope, counted here on its own: the regular non-symlink files directly in tools/ ending .py
    or .sh, less test-* files and release_assets.py (the lint itself is in scope), plus the .yml and .yaml files
    directly in .github/workflows/."""
    count = 0
    for folder, suffixes in (("tools", (".py", ".sh")), (".github/workflows", (".yml", ".yaml"))):
        for entry in (root / folder).iterdir():
            name = entry.name
            if not name.endswith(suffixes) or entry.is_symlink() or not entry.is_file():
                continue
            if folder == "tools" and (name.startswith("test-") or name == "release_assets.py"):
                continue
            count += 1
    return count


class RepositoryLintTest(unittest.TestCase):
    def test_repository_is_clean(self):
        result = run_lint(REPO)
        self.assertEqual(result.returncode, 0, result.stdout.decode(errors="replace"))
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout.decode(), f"ok: {scoped_count(REPO)} files\n")

    def test_revert_release_skill_loop(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            copy_scope(root)
            workflow = root / ".github/workflows/release-skill.yml"
            lines = workflow.read_text(encoding="utf-8").split("\n")
            loops = [index for index, line in enumerate(lines) if line.strip() == 'for asset in "${published_names[@]}"; do']
            self.assertGreaterEqual(len(loops), 1)
            lines[loops[0]] = SKILL_LOOP_REVERT.rstrip("\n")
            workflow.write_text("\n".join(lines), encoding="utf-8")
            result = run_lint(root)
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (1, f".github/workflows/release-skill.yml:{loops[0] + 1}\n".encode(), b""))

    def test_revert_first_sum(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            copy_scope(root)
            script = root / "tools/release-dry-run.sh"
            # The revert must change the line: the migrated read is not already the literal, and the copy is clean.
            before = [line for line in script.read_text(encoding="utf-8").split("\n") if line.startswith("first_sum=")]
            self.assertEqual(len(before), 1)
            self.assertNotEqual(before[0], FIRST_SUM_REVERT.rstrip("\n"))
            clean = run_lint(root)
            self.assertEqual((clean.returncode, clean.stderr), (0, b""), clean.stdout.decode(errors="replace"))
            number = replace_unique_line(script, lambda line: line.startswith("first_sum="), FIRST_SUM_REVERT)
            result = run_lint(root)
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (1, f"tools/release-dry-run.sh:{number}\n".encode(), b""))

    def test_build_site_sums_name_elsewhere_is_a_hit(self):
        # The real tools/build-site.py is spared the name of its vendored manifest alone: a sums name added anywhere
        # else in it is a hit, and the line of the spared value is not.
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            copy_scope(root)
            script = root / "tools/build-site.py"
            text = script.read_text(encoding="utf-8")
            self.assertTrue(text.endswith("\n"))
            script.write_text(text + 'RELEASE_SUMS = "SHA256SUMS"\n', encoding="utf-8")
            result = run_lint(root)
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (1, f"tools/build-site.py:{text.count(chr(10)) + 1}\n".encode(), b""))


# Part (d): the consumers stay wired to the module.
PYTHON_CONSUMERS = ("build-site.py", "check-headers.py", "set-release-links.py", "check-release-links.py",
                    "check-release-checksum-live.py")
SHELL_CONSUMERS = ("tools/release-package.sh", "tools/release-dry-run.sh", ".github/workflows/release-skill.yml")
LAUNCH = "python3 -I tools/release_assets.py"
MESSAGE = "from tools/release_assets.py"
# An independent literal, as part (a) keeps its oracles.
SUM_SUFFIX_LITERAL = ".sha256"


def code_lines(path: Path):
    for number, line in enumerate(path.read_text(encoding="utf-8").split("\n"), start=1):
        if not line.lstrip(" \t").startswith("#"):
            yield number, line


class WiringTest(unittest.TestCase):
    def test_python_consumers_load_once(self):
        for name in PYTHON_CONSUMERS:
            with self.subTest(tool=name):
                tree = ast.parse((TOOLS / name).read_text(encoding="utf-8"))
                calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
                         and isinstance(node.func, ast.Name) and node.func.id == "_load_sibling"
                         and node.args and isinstance(node.args[0], ast.Constant)
                         and node.args[0].value == "release_assets"]
                self.assertEqual(len(calls), 1)

    def test_python_consumers_spell_no_checksum_suffix(self):
        # The section 6 lint does not read a bare checksum suffix; this static pin does, in the 5 Python tools: no
        # str constant outside a docstring holds it.
        suffix = SUM_SUFFIX_LITERAL
        for name in PYTHON_CONSUMERS:
            with self.subTest(tool=name):
                tree = ast.parse((TOOLS / name).read_text(encoding="utf-8"))
                docstrings = {id(node.body[0].value) for node in ast.walk(tree)
                              if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                              and node.body and isinstance(node.body[0], ast.Expr)
                              and isinstance(node.body[0].value, ast.Constant)}
                found = [node.lineno for node in ast.walk(tree) if isinstance(node, ast.Constant)
                         and isinstance(node.value, str) and suffix in node.value.lower()
                         and id(node) not in docstrings]
                self.assertEqual(found, [], f"{name} spells {suffix} at these lines")

    def test_sums_order_readers_take_the_shared_order(self):
        # The 3 Python readers of the sums file compare their fixed line order with sums_names at load
        # set-release-links.py also writes the file in that order.
        for name in ("set-release-links.py", "check-release-links.py", "check-release-checksum-live.py"):
            with self.subTest(tool=name):
                tree = ast.parse((TOOLS / name).read_text(encoding="utf-8"))
                calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
                         and isinstance(node.func, ast.Attribute) and node.func.attr == "sums_names"
                         and isinstance(node.func.value, ast.Name) and node.func.value.id == "release_assets"]
                self.assertGreaterEqual(len(calls), 2 if name == "set-release-links.py" else 1)

    def test_scripts_launch_only_by_the_isolated_form(self):
        for rel in SHELL_CONSUMERS:
            with self.subTest(script=rel):
                launches = 0
                for number, line in code_lines(REPO / rel):
                    mentions = line.count("release_assets")
                    if not mentions:
                        continue
                    count = line.count(LAUNCH)
                    launches += count
                    self.assertEqual(mentions, count + line.count(MESSAGE), f"{rel}:{number}")
                self.assertGreaterEqual(launches, 1)

    def test_release_skill_has_one_mapfile_launch_in_its_naming_block(self):
        # The one published read is a command substitution whose status the if tests, and the one mapfile of the
        # names reads its value; both lie in the one name-spelling run block.
        lines = list(code_lines(REPO / ".github/workflows/release-skill.yml"))
        reads = [index for index, (number, line) in enumerate(lines) if f"{LAUNCH} published " in line]
        self.assertEqual(len(reads), 1)
        read = lines[reads[0]][1].strip()
        self.assertTrue(read.startswith('if ! published_text="$(') and read.endswith(")\"; then"), read)
        mapfiles = [number for number, line in lines if line.strip() == 'mapfile -t published_names <<< "${published_text}"']
        self.assertEqual(len(mapfiles), 1)
        starts = [number for number, line in lines if line.strip() == "- name: Create or verify GitHub Release"]
        self.assertEqual(len(starts), 1)
        ends = [number for number, line in lines if number > starts[0] and line.strip().startswith("- name:")]
        end = ends[0] if ends else lines[-1][0] + 1
        self.assertTrue(starts[0] < lines[reads[0]][0] < mapfiles[0] < end)


def published_read_block(rel: str) -> str:
    """The lines of rel from its one published read through its 7-name count refusal, dedented."""
    lines = (REPO / rel).read_text(encoding="utf-8").split("\n")
    starts = [index for index, line in enumerate(lines)
              if f"{LAUNCH} published " in line and not line.lstrip().startswith("#")]
    if len(starts) != 1:
        raise AssertionError(f"{rel}: expected 1 published read, found {len(starts)}")
    counts = [index for index in range(starts[0], len(lines)) if '[ "${#' in lines[index]]
    if not counts:
        raise AssertionError(f"{rel}: no count check after the published read")
    end = counts[0]
    if "|| fail" not in lines[end]:
        end = next(index for index in range(end, len(lines)) if lines[index].strip() == "fi")
    return textwrap.dedent("\n".join(lines[starts[0]:end + 1])) + "\n"


STUB_SEVEN_THEN_FAIL = 'import sys\nsys.stdout.write("n\\n" * 7)\nsys.exit(1)\n'
STUB_SEVEN = 'import sys\nsys.stdout.write("n\\n" * 7)\n'
STUB_SIX = 'import sys\nsys.stdout.write("n\\n" * 6)\n'


class PublishedReadStatusTest(unittest.TestCase):
    """Each shell reader of `published` fails when the module fails, even after 7 lines: the
    block from the read through the count refusal runs in bash under set -euo pipefail with a stub module."""

    def run_block(self, rel: str, stub: str) -> subprocess.CompletedProcess:
        script = ("set -euo pipefail\n"
                  "fail() { printf '%s\\n' \"$1\" >&2; exit 1; }\n"
                  "VERSION=1.2.3\nversion=1.2.3\ndry_version=1.2.3\n"
                  + published_read_block(rel) + "echo reached\n")
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / "tools").mkdir()
            (Path(temp) / "tools" / "release_assets.py").write_text(stub, encoding="utf-8")
            return subprocess.run(["bash", "-c", script], cwd=temp, capture_output=True, check=False)

    def test_each_reader(self):
        for rel in SHELL_CONSUMERS:
            with self.subTest(reader=rel, stub="7 lines, exit 1"):
                result = self.run_block(rel, STUB_SEVEN_THEN_FAIL)
                self.assertEqual((result.returncode, result.stdout), (1, b""), result.stderr)
            with self.subTest(reader=rel, stub="6 lines, exit 0"):
                result = self.run_block(rel, STUB_SIX)
                self.assertEqual((result.returncode, result.stdout), (1, b""), result.stderr)
            with self.subTest(reader=rel, stub="7 lines, exit 0"):
                result = self.run_block(rel, STUB_SEVEN)
                self.assertEqual((result.returncode, result.stdout), (0, b"reached\n"), result.stderr)
            # A command substitution strips trailing LFs, so a blank eighth line must be refused.
            with self.subTest(reader=rel, stub="7 lines and a blank 8th, exit 0"):
                result = self.run_block(rel, STUB_SEVEN_BLANK)
                self.assertEqual((result.returncode, result.stdout), (1, b""), result.stderr)
            with self.subTest(reader=rel, stub="a blank line among 7, exit 0"):
                result = self.run_block(rel, STUB_BLANK_INSIDE)
                self.assertEqual((result.returncode, result.stdout), (1, b""), result.stderr)
            # A command substitution drops NUL bytes, so each must be refused, not dropped.
            with self.subTest(reader=rel, stub="7 lines then a NUL, exit 0"):
                result = self.run_block(rel, STUB_SEVEN_NUL)
                self.assertEqual((result.returncode, result.stdout), (1, b""), result.stderr)
            with self.subTest(reader=rel, stub="a NUL inside a name of 7 lines, exit 0"):
                result = self.run_block(rel, STUB_NUL_INSIDE)
                self.assertEqual((result.returncode, result.stdout), (1, b""), result.stderr)


STUB_SEVEN_BLANK = 'import sys\nsys.stdout.write("n\\n" * 7 + "\\n")\n'
STUB_BLANK_INSIDE = 'import sys\nsys.stdout.write("n\\n" * 3 + "\\n" + "n\\n" * 3)\n'
STUB_SEVEN_NUL = 'import sys\nsys.stdout.write("n\\n" * 7 + "\\0")\n'
STUB_NUL_INSIDE = 'import sys\nsys.stdout.write("n\\0n\\n" + "n\\n" * 6)\n'


# The published SHA256SUMS comparison of release-skill.yml keeps the status of each
# manifest read, so a manifest that cannot be read refuses even when the sums file equals the readable rest.
def sums_check_block() -> str:
    lines = (REPO / ".github/workflows/release-skill.yml").read_text(encoding="utf-8").split("\n")
    starts = [index for index, line in enumerate(lines) if line.strip().startswith('sums_order="$(')]
    if len(starts) != 1:
        raise AssertionError(f"expected 1 sums_order line, found {len(starts)}")
    ends = [index for index in range(starts[0], len(lines)) if "is not exactly the 2 versioned published" in lines[index]]
    return textwrap.dedent("\n".join(lines[starts[0]:ends[0] + 1])) + "\n"


class PublishedSumsCheckTest(unittest.TestCase):
    def run_block(self, files: dict, skill_sum: str = "s.sha256") -> subprocess.CompletedProcess:
        # The temporary path holds a space, so every case fails unless the assignment quotes it.
        with tempfile.TemporaryDirectory(prefix="sums check ") as temp:
            verify = Path(temp) / "verify"
            verify.mkdir()
            for name, data in files.items():
                (verify / name).write_bytes(data)
            script = ("set -euo pipefail\n"
                      f"verify_dir={shlex.quote(str(verify))}\nskill_sum={skill_sum}\nplugin_sum=t.sha256\n"
                      "sums_name=SUMS\n"
                      "RELEASE_TAG=v1.2.3\nSUPERSEDED_RELEASE_ADVICE=advice\n"
                      + sums_check_block() + "echo reached\n")
            return subprocess.run(["bash", "-c", script], capture_output=True, check=False)

    def test_sums_check(self):
        skill, plugin = b"a  s.zip\n", b"b  t.zip\n"
        with self.subTest(case="both manifests, sums in order"):
            result = self.run_block({"s.sha256": skill, "t.sha256": plugin, "SUMS": skill + plugin})
            self.assertEqual((result.returncode, result.stdout), (0, b"reached\n"), result.stderr)
        with self.subTest(case="second manifest missing, sums holds only the first"):
            result = self.run_block({"s.sha256": skill, "SUMS": skill})
            self.assertEqual((result.returncode, result.stdout), (1, b""), result.stderr)
        with self.subTest(case="sums out of order"):
            result = self.run_block({"s.sha256": skill, "t.sha256": plugin, "SUMS": plugin + skill})
            self.assertEqual((result.returncode, result.stdout), (1, b""), result.stderr)
        # The order is LC_ALL=C name order, not a fixed skill-then-plugin order: with a skill manifest name that
        # sorts after the plugin one, the plugin line comes first (the real names never sort so; this pins the sort).
        with self.subTest(case="order taken by name, skill name sorting last"):
            result = self.run_block({"u.sha256": skill, "t.sha256": plugin, "SUMS": plugin + skill}, "u.sha256")
            self.assertEqual((result.returncode, result.stdout), (0, b"reached\n"), result.stderr)


# The root comes from --root alone, and each refusal of the root and its folders is exit 3 with 1 line each,
# every cause gathered before exit.
USAGE_LINE = b"check-release-asset-names: usage: check-release-asset-names.py --root PATH\n"


def root_line(kind: str, argument: str) -> bytes:
    return f"refuse: {kind}: --root {argument!r}\n".encode()


# Appended to the module: its class raises on a second read of any of the 4 names the lint reads.
READ_ONCE_MODULE = """
import types as _types


class _ReadOnce(_types.ModuleType):
    def __getattribute__(self, name):
        if name in ("SKILL_STEM", "PLUGIN_STEM", "ZIP_SUFFIX", "SUMS_NAME"):
            seen = _types.ModuleType.__getattribute__(self, "__dict__").setdefault("_seen", set())
            if name in seen:
                raise RuntimeError("read twice: " + name)
            seen.add(name)
        return _types.ModuleType.__getattribute__(self, name)


sys.modules[__name__].__class__ = _ReadOnce
"""


class RootTest(unittest.TestCase):
    def assert_root(self, result, stderr: bytes):
        self.assertEqual((result.returncode, result.stdout, result.stderr), (3, b"", stderr))

    def test_usage(self):
        with tempfile.TemporaryDirectory() as temp:
            build_fixture(Path(temp), {})
            for args in ([], ["--root"], ["--root", ""], ["--root", temp, temp], [temp], ["--other", temp],
                         [f"--root={temp}"]):
                with self.subTest(args=args):
                    self.assert_root(run_lint(temp, args=args), USAGE_LINE)

    def test_root_is_read_from_the_argument_only(self):
        # The lint run from one tree, with the other tree as the working directory, reads only the tree --root names.
        with tempfile.TemporaryDirectory() as temp:
            clean, dirty = Path(temp) / "clean", Path(temp) / "dirty"
            build_fixture(clean, {})
            build_fixture(dirty, {"tools/case.sh": "rm -f dist/cleanlanguage.zip\n"})
            from_dirty = run_lint(clean, lint=dirty / "tools" / LINT_PATH.name, cwd=dirty / "tools")
            from_clean = run_lint(dirty, lint=clean / "tools" / LINT_PATH.name, cwd=clean)
        self.assertEqual((from_dirty.returncode, from_dirty.stdout, from_dirty.stderr), (0, b"ok: 5 files\n", b""))
        self.assertEqual((from_clean.returncode, from_clean.stdout, from_clean.stderr), (1, b"tools/case.sh:1\n", b""))

    def test_root_itself(self):
        with tempfile.TemporaryDirectory() as temp:
            real = Path(temp) / "real"
            build_fixture(real, {})
            link = Path(temp) / "link"
            os.symlink("real", link)
            plain = Path(temp) / "plain.txt"
            plain.write_bytes(b"x\n")
            missing = str(Path(temp) / "missing")
            cases = (
                (str(link), "symlink"),
                (f"{link}/", "symlink"),
                (f"{link}/.", "unsupported-path"),
                (f"{link}/tools/..", "unsupported-path"),
                # A .. after a named component is refused wherever it lies: after a symlink it leads to the parent
                # of the link's target, not of the link.
                (f"{link}/../real", "unsupported-path"),
                (f"{real}/tools/../../real", "unsupported-path"),
                (str(plain), "not-a-directory"),
                (missing, "not-a-directory"),
            )
            for argument, kind in cases:
                with self.subTest(argument=argument):
                    self.assert_root(run_lint(argument), root_line(kind, argument))
            # A trailing slash on a real root is accepted, and a bare . names the working directory.
            self.assertEqual(run_lint(f"{real}/").returncode, 0)
            dot = run_lint(".", cwd=real)
            self.assertEqual((dot.returncode, dot.stdout, dot.stderr), (0, b"ok: 5 files\n", b""))
            # A .. before every named component is accepted, after the empty component of a leading slash or a
            # leading . too.
            sub = Path(temp) / "sub"
            sub.mkdir()
            for argument in ("../real", "./../real", f"/..{real}"):
                with self.subTest(argument=argument):
                    result = run_lint(argument, cwd=sub)
                    self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"ok: 5 files\n", b""))

    def test_root_must_be_the_top_level(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp) / "repo"
            build_fixture(repo, {})
            plain = Path(temp) / "plain"
            for folder in ("tools", ".github/workflows"):
                (plain / folder).mkdir(parents=True)
            # A folder inside a work tree, and a folder in none.
            inner = repo / "tools"
            (inner / "tools").mkdir()
            (inner / ".github" / "workflows").mkdir(parents=True)
            for root in (inner, plain):
                with self.subTest(root=root.name):
                    self.assert_root(run_lint(root), root_line("not-top-level", str(root)))
            # Git runs with no GIT_ variable, so the caller's environment cannot make plain a top level.
            env = {**GIT_ENV, "GIT_DIR": str(repo / ".git"), "GIT_WORK_TREE": str(plain)}
            self.assert_root(run_lint(plain, env=env), root_line("not-top-level", str(plain)))
            # Git that cannot be run is refused, not taken as a pass.
            empty = Path(temp) / "no-git"
            empty.mkdir()
            self.assert_root(run_lint(repo, env={**GIT_ENV, "PATH": str(empty)}), root_line("git-unavailable", str(repo)))

    def test_git_is_never_taken_from_inside_the_root(self):
        # Git runs in the root, so an empty or relative entry of the PATH variable would name a folder of the tree
        # being checked, and an absolute entry can reach into it too. A decoy git in a root that is no work tree
        # answers with the root itself, so the lint would go on to read the tree; it must never run. The lint runs
        # from the root, as tools/run_all_checks.sh and the release dry run workflow run it, with the root given both
        # as its path and as . (a working directory outside the root would hide a relative entry). Each case names
        # the changes to the lint that make it fail: [a] the absolute-entry filter removed, [b] the real-path refusal
        # removed, [c] os.path.abspath in place of os.path.realpath on the git found, [d] the root compared unresolved.
        # The entries themselves are resolved before the search, so only a git that is itself a symlink into the root
        # pins [c]; PathEntryTest pins the resolution of the entries.
        git = shutil.which("git", path=GIT_ENV.get("PATH"))
        self.assertIsNotNone(git)
        real_dir = os.path.dirname(git)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "plain"
            build_fixture(root, {})
            shutil.rmtree(root / ".git")
            decoy = root / "git"
            decoy.write_bytes(b"#!/bin/sh\npwd -P\n")
            decoy.chmod(0o755)
            alias = Path(temp) / "alias"
            os.symlink("plain", alias)
            # A folder outside the root whose git is a symlink to the decoy inside it.
            outside = Path(temp) / "outside"
            outside.mkdir()
            os.symlink("../plain/git", outside / "git")
            cases = [
                (os.pathsep + real_dir, "not-top-level"),  # [a]
                ("." + os.pathsep + real_dir, "not-top-level"),  # [a]
                (os.pathsep, "git-unavailable"),  # [a] and [b] together
                (".", "git-unavailable"),  # [a] and [b] together
                (str(root) + os.pathsep + real_dir, "git-unavailable"),  # [b]
                (str(alias) + os.pathsep + real_dir, "git-unavailable"),  # [b]
                (str(outside) + os.pathsep + real_dir, "git-unavailable"),  # [b], [c]
            ]
            if os.path.isdir("/proc/self/cwd"):
                cases.append(("/proc/self/cwd" + os.pathsep + real_dir, "git-unavailable"))  # [b]
            for search, kind in cases:
                for argument in (str(root), "."):
                    with self.subTest(PATH=search, root=argument):
                        self.assert_root(run_lint(argument, cwd=root, env={**GIT_ENV, "PATH": search}),
                                         root_line(kind, argument))
            # The root named through a symlinked parent: only its real path holds the entry that finds the decoy.
            parent = Path(temp) / "parent"
            os.symlink(".", parent)
            argument = str(parent / "plain")
            with self.subTest(PATH="the root's own path", root=argument):  # [b], [d]
                self.assert_root(run_lint(argument, env={**GIT_ENV, "PATH": str(root) + os.pathsep + real_dir}),
                                 root_line("git-unavailable", argument))

    def test_git_beside_the_root_with_a_longer_name_is_used(self):
        # A git whose real path starts with the root's text but lies in a sibling folder (root r, git under r2/bin) is
        # outside the root and is run; a prefix test with no / after the root would refuse this legitimate tree.
        git = shutil.which("git", path=GIT_ENV.get("PATH"))
        self.assertIsNotNone(git)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "r"
            build_fixture(root, {})
            bin_dir = Path(temp) / "r2" / "bin"
            bin_dir.mkdir(parents=True)
            wrapper = bin_dir / "git"
            wrapper.write_bytes(f'#!/bin/sh\nexec {shlex.quote(os.path.realpath(git))} "$@"\n'.encode())
            wrapper.chmod(0o755)
            result = run_lint(root, env={**GIT_ENV, "PATH": str(bin_dir)})
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"ok: 5 files\n", b""))

    def test_unset_path_variable_is_refused(self):
        # With PATH unset, os.get_exec_path falls back to a default list; the lint refuses instead of searching it.
        # The flip to that fallback fails here wherever git lies in that list (os.defpath).
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp) / "repo"
            build_fixture(repo, {})
            env = {key: value for key, value in GIT_ENV.items() if key != "PATH"}
            self.assert_root(run_lint(repo, env=env), root_line("git-unavailable", str(repo)))
            self.assert_root(run_lint(".", cwd=repo, env=env), root_line("git-unavailable", "."))
            # The same tree with PATH set is accepted, so the refusal above is the unset variable's alone.
            result = run_lint(repo, env=GIT_ENV)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"ok: 5 files\n", b""))

    def test_folders_are_real_directories_and_every_refusal_is_printed(self):
        with tempfile.TemporaryDirectory() as temp:
            real = Path(temp) / "real"
            build_fixture(real, {})
            (Path(temp) / "other" / "workflows").mkdir(parents=True)
            (Path(temp) / "other" / "workflows" / "ok.yml").write_bytes(b"on: push\n")
            both = Path(temp) / "both"
            git_init(both)
            os.symlink("../real/tools", both / "tools")
            os.symlink("../other", both / ".github")
            self.assert_root(run_lint(both), b"refuse: symlink: .github/\nrefuse: symlink: tools/\n")
            filed = Path(temp) / "filed"
            build_fixture(filed, {})
            shutil.rmtree(filed / "tools")
            (filed / "tools").write_bytes(b"x\n")
            self.assert_root(run_lint(filed), b"refuse: not-a-directory: tools/\n")
            # Not top level and a missing .github/ are printed together.
            plain = Path(temp) / "plain"
            (plain / "tools").mkdir(parents=True)
            self.assert_root(run_lint(plain), b"refuse: not-a-directory: .github/\n"
                             + root_line("not-top-level", str(plain)))

    def test_folder_or_root_that_cannot_be_examined(self):
        if os.geteuid() == 0:
            self.skipTest("root examines a mode 000 folder, so this case needs a uid other than 0")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            build_fixture(root, {})
            (root / ".github").chmod(0)
            try:
                result = run_lint(root)
            finally:
                (root / ".github").chmod(0o755)
            self.assert_root(result, b"refuse: unreadable: .github/workflows/\n")
            # A scope folder that can be listed but not searched is refused once, as unreadable, not file by file.
            (root / ".github" / "workflows").chmod(0o444)
            try:
                result = run_lint(root)
            finally:
                (root / ".github" / "workflows").chmod(0o755)
            self.assertEqual((result.returncode, result.stdout, result.stderr),
                             (1, b"", b"refuse: unreadable: .github/workflows/\n"))
            # A tools/ that can be searched but not listed: the module loads, the listing is refused, and the exempt
            # files it holds, never read, get no stale-exemption line beside that refusal.
            (root / "tools").chmod(0o100)
            try:
                result = run_lint(root)
            finally:
                (root / "tools").chmod(0o755)
            self.assertEqual((result.returncode, result.stdout, result.stderr),
                             (1, b"", b"refuse: unreadable: tools/\n"))
            # A root that cannot be listed, or can be listed but not searched, is refused as unreadable alone, not
            # taken for a missing git, and nothing under it is examined.
            for mode in (0, 0o444):
                with self.subTest(mode=oct(mode)):
                    root.chmod(mode)
                    try:
                        result = run_lint(root)
                    finally:
                        root.chmod(0o755)
                    self.assert_root(result, root_line("unreadable", str(root)))

    def test_module_is_refused_unless_usable(self):
        prefix = "check-release-asset-names: tools/release_assets.py "
        cases = (
            ("SKILL_STEM = 5\n", "defines no SKILL_STEM as a string holding a character other than a dot"),
            ('ZIP_SUFFIX = "."\n', "defines no ZIP_SUFFIX as a string holding a character other than a dot"),
            ('PLUGIN_STEM = ""\n', "defines no PLUGIN_STEM as a string holding a character other than a dot"),
            ("del SUMS_NAME\n", "defines no SUMS_NAME as a string holding a character other than a dot"),
            # A module that exits while it loads is refused, never taken as the lint's own exit.
            ("raise SystemExit(0)\n", "could not be loaded: SystemExit(0)"),
            # Each case below ended in a traceback before: a module __getattr__ that raises when a name is read, a
            # BaseException that is neither Exception nor SystemExit, a str subclass whose translate (which
            # re.escape calls) raises, and an exception whose repr raises.
            ("def __getattr__(name):\n    raise RuntimeError(name)\ndel SUMS_NAME\n",
             "could not be loaded: RuntimeError('SUMS_NAME')"),
            ("raise GeneratorExit\n", "could not be loaded: GeneratorExit()"),
            ("class Text(str):\n    def translate(self, table):\n        raise RuntimeError('translate')\n"
             "SKILL_STEM = Text(SKILL_STEM)\n",
             "defines no SKILL_STEM as a string holding a character other than a dot"),
            ("class Failure(Exception):\n    def __repr__(self):\n        raise RuntimeError('repr')\nraise Failure()\n",
             "could not be loaded: an exception whose repr could not be read"),
            # A repr that raises SystemExit(0) gives the same fixed text: a guard narrowed to Exception would let the
            # lint exit 0 with no output.
            ("class Failure(Exception):\n    def __repr__(self):\n        raise SystemExit(0)\nraise Failure()\n",
             "could not be loaded: an exception whose repr could not be read"),
            # A repr holding a lone surrogate is written with that surrogate as a backslash escape, not replaced by
            # the fixed text that a strict encoding would raise into.
            ("class Failure(Exception):\n    def __repr__(self):\n        return 'Failure\\udc80'\nraise Failure()\n",
             "could not be loaded: Failure\\udc80"),
            # A constant holding a control character, U+2028 or U+2029 could never match a shell or workflow line.
            ('ZIP_SUFFIX = ".z\\nip"\n', "defines ZIP_SUFFIX holding a control character, U+2028 or U+2029"),
            ('PLUGIN_STEM = PLUGIN_STEM + "\\x01"\n',
             "defines PLUGIN_STEM holding a control character, U+2028 or U+2029"),
            ('SUMS_NAME = "SHA256\\x85SUMS"\n', "defines SUMS_NAME holding a control character, U+2028 or U+2029"),
            ('SKILL_STEM = "clean\\u2028language"\n',
             "defines SKILL_STEM holding a control character, U+2028 or U+2029"),
            # An exception whose repr holds a line break stays 1 line: the break is escaped, never written.
            ("class Failure(Exception):\n    def __repr__(self):\n        return 'Failure\\nrefuse: forged'\n"
             "raise Failure()\n",
             "could not be loaded: Failure\\x0arefuse: forged"),
        )
        for override, message in cases:
            with self.subTest(override=override):
                with tempfile.TemporaryDirectory() as temp:
                    root = Path(temp)
                    build_fixture(root, {})
                    module = root / "tools" / "release_assets.py"
                    module.write_text(module.read_text(encoding="utf-8") + override, encoding="utf-8")
                    result = run_lint(root)
                self.assert_root(result, f"{prefix}{message}\n".encode())
        # A module whose class raises on the second read of a name: the lint reads each of the 4 names once, so it
        # runs to its normal result instead of a traceback.
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            build_fixture(root, {})
            module = root / "tools" / "release_assets.py"
            module.write_text(module.read_text(encoding="utf-8") + READ_ONCE_MODULE, encoding="utf-8")
            result = run_lint(root)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"ok: 5 files\n", b""))
        # A module that replaces its own sys.modules entry with an object holding none of the 4 names: the lint reads
        # the module object it made, as the Python consumers do, so it runs to its normal result.
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            build_fixture(root, {})
            module = root / "tools" / "release_assets.py"
            module.write_text(module.read_text(encoding="utf-8") + "sys.modules[__name__] = object()\n",
                              encoding="utf-8")
            result = run_lint(root)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"ok: 5 files\n", b""))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "repo"
            build_fixture(root, {})
            module = root / "tools" / "release_assets.py"
            module.rename(Path(temp) / "release_assets.py")
            os.symlink("../../release_assets.py", module)
            result = run_lint(root)
        self.assertEqual((result.returncode, result.stdout), (3, b""))
        self.assertTrue(result.stderr.startswith(f"{prefix}could not be read: ".encode()), result.stderr)
        self.assertEqual(result.stderr.count(b"\n"), 1, result.stderr)
        # A module that is no regular file is refused as unreadable: a FIFO opened without blocking would otherwise
        # read as an empty module.
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            build_fixture(root, {})
            module = root / "tools" / "release_assets.py"
            module.unlink()
            os.mkfifo(module)
            result = run_lint(root)
        self.assertEqual((result.returncode, result.stdout), (3, b""))
        self.assertTrue(result.stderr.startswith(f"{prefix}could not be read: ".encode()), result.stderr)
        self.assertEqual(result.stderr.count(b"\n"), 1, result.stderr)

    def test_file_name_that_is_not_utf8(self):
        # A scoped file name that is not UTF-8 is printed back byte for byte, on stdout as a hit and on stderr as a
        # refusal, and hits are sorted bytewise: 0x80 sorts before the 0xC3 that starts the UTF-8 of U+00E9, which as
        # text sorts first. The lint runs as a process, and in this process with streams that refuse the lone
        # surrogate such a name decodes to, as the interpreter's stdout does under a UTF-8 locale such as
        # en_US.UTF-8 (under C or C.UTF-8 it escapes it instead, so a process run pins this only under a locale such
        # as en_US.UTF-8, and the process run here keeps the locale the suite is given, which may be C).
        expected = (1, b"tools/case\x80.sh:1\ntools/case\xc3\xa9.sh:1\n", b"refuse: not-utf8: tools/bad\xff.sh\n")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            build_fixture(root, {})
            tools = os.fsencode(root / "tools")
            try:
                for name, data in ((b"case\x80.sh", b"rm -f dist/cleanlanguage.zip\n"),
                                   (b"case\xc3\xa9.sh", b"rm -f dist/cleanlanguage.zip\n"),
                                   (b"bad\xff.sh", b"echo \xff\n")):
                    with open(tools + b"/" + name, "wb") as handle:
                        handle.write(data)
            except OSError as error:
                self.skipTest(f"this filesystem refuses a name that is not UTF-8: {error}")
            with self.subTest(run="process"):
                result = run_lint(root)
                self.assertEqual((result.returncode, result.stdout, result.stderr), expected)
            with self.subTest(run="in process, strict streams"):
                out = io.TextIOWrapper(io.BytesIO(), encoding="utf-8", errors="strict")
                err = io.TextIOWrapper(io.BytesIO(), encoding="utf-8", errors="strict")
                code = call_main(load_lint(), str(root), out, err)
                out.flush()
                err.flush()
                self.assertEqual((code, out.buffer.getvalue(), err.buffer.getvalue()), expected)

    def test_file_name_with_a_line_break_is_escaped(self):
        # A scoped name holding a character a reader may take as a line break is written escaped, so 1 cause stays
        # 1 line and no name forges a record; a backslash is doubled, so a name that spells an escape stays
        # distinct. Both streams are pinned whole, sorted bytewise as written. Each refused name holds a backslash
        # before its break, so a refusal line that skips the name escape (the line escape of emit alone leaves the
        # backslash single) fails here.
        hit_text = b"rm -f dist/cleanlanguage.zip\n"
        names = (
            (b"case\nrefuse: forged.sh", hit_text),
            (b"back\\x0a.sh", hit_text),
            ("nel\x85.sh".encode(), hit_text),
            ("ls\u2028.sh".encode(), hit_text),
            ("ps\u2029.sh".encode(), hit_text),
            (b"tab\t.sh", hit_text),
            (b"bad\\\r.sh", b"echo \xff\n"),
            (b"del\\\x7f.py", b"def (:\n"),
        )
        stderr = (b"refuse: not-utf8: tools/bad\\\\\\x0d.sh\n"
                  b"refuse: symlink: tools/link\\\\\\x0a.sh\n"
                  b"refuse: unparsable: tools/del\\\\\\x7f.py\n")
        # A file that cannot be read is refused under its escaped name too; root reads a mode 000 file, so this
        # line is pinned only under a uid other than 0.
        locked = os.geteuid() != 0
        if locked:
            stderr += b"refuse: unreadable: tools/locked\\\\\\x0a.sh\n"
        expected = (1,
                    b"tools/back\\\\x0a.sh:1\n"
                    b"tools/case\\x0arefuse: forged.sh:1\n"
                    b"tools/ls\\u2028.sh:1\n"
                    b"tools/nel\\x85.sh:1\n"
                    b"tools/ps\\u2029.sh:1\n"
                    b"tools/tab\\x09.sh:1\n",
                    stderr)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            build_fixture(root, {})
            tools = os.fsencode(root / "tools")
            try:
                for name, data in names:
                    with open(tools + b"/" + name, "wb") as handle:
                        handle.write(data)
                os.symlink(b"notes.txt", tools + b"/link\\\n.sh")
                if locked:
                    with open(tools + b"/locked\\\n.sh", "wb") as handle:
                        handle.write(b"echo ok\n")
                    os.chmod(tools + b"/locked\\\n.sh", 0)
            except OSError as error:
                self.skipTest(f"this filesystem refuses a name holding a control character: {error}")
            result = run_lint(root)
        self.assertEqual((result.returncode, result.stdout, result.stderr), expected)


# An entry whose type cannot be read is refused as unreadable, never skipped. The lint runs in this process with a
# listing whose entry raises on each type query, as one may where the filesystem gives no d_type.
class Untyped:
    """A listing entry whose type cannot be read."""

    def __init__(self, entry):
        self.name, self.path = entry.name, entry.path

    def is_symlink(self):
        raise OSError("no type")

    def is_file(self, follow_symlinks=True):
        raise OSError("no type")


def load_lint() -> types.ModuleType:
    """The lint, loaded by its explicit path as a fresh module."""
    lint = types.ModuleType("check_release_asset_names")
    lint.__file__ = str(LINT_PATH)
    exec(compile(LINT_PATH.read_bytes(), str(LINT_PATH), "exec", dont_inherit=True), lint.__dict__)
    return lint


def call_main(lint: types.ModuleType, root: str, out, err) -> int:
    """The exit code of the lint's main on root, run in this process with out and err as its streams; the
    release_assets module it registers is removed again."""
    saved = sys.modules.get("release_assets")
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            return lint.main(["--root", root])
    finally:
        if saved is None:
            sys.modules.pop("release_assets", None)
        else:
            sys.modules["release_assets"] = saved


def run_in_process(changes: dict, scandir_for) -> tuple[int, str, str]:
    """Run the lint's main in this process on a fixture, with its listing replaced by scandir_for(real_scandir)."""
    lint = load_lint()
    lint._scandir = scandir_for(lint._scandir)
    out, err = io.StringIO(), io.StringIO()
    with tempfile.TemporaryDirectory() as temp:
        build_fixture(Path(temp), changes)
        code = call_main(lint, temp, out, err)
    return code, out.getvalue(), err.getvalue()


def untyped(name: str):
    """A listing in which the entry called name has a type that cannot be read."""
    def scandir_for(real_scandir):
        def scandir(path):
            with real_scandir(path) as listing:
                entries = [Untyped(entry) if entry.name == name else entry for entry in listing]
            return contextlib.nullcontext(entries)
        return scandir
    return scandir_for


class UntypedEntryTest(unittest.TestCase):
    def test_untyped_entry_is_refused(self):
        self.assertEqual(run_in_process({"tools/case.sh": "echo ok\n"}, untyped("case.sh")),
                         (1, "", "refuse: unreadable: tools/case.sh\n"))

    def test_untyped_entry_name_is_escaped(self):
        # The name holds a backslash before its break, so the line escape of emit alone cannot pass this.
        self.assertEqual(run_in_process({"tools/x\\\ny.sh": "echo ok\n"}, untyped("x\\\ny.sh")),
                         (1, "", "refuse: unreadable: tools/x\\\\\\x0ay.sh\n"))

    def test_untyped_only_entry_is_no_empty_scope(self):
        # The only file of .github/workflows/ cannot be typed: its refusal stands alone, with no empty-scope beside it.
        self.assertEqual(run_in_process({}, untyped("ok.yml")),
                         (1, "", "refuse: unreadable: .github/workflows/ok.yml\n"))

    def test_unlisted_tools_gives_no_stale_exemption(self):
        # A tools/ that cannot be listed is 1 refusal; the exempt files in it were never read, so no stale-exemption
        # line is added. This runs under any uid, unlike the mode case of RootTest.
        def scandir_for(real_scandir):
            def scandir(path):
                if Path(path).name == "tools":
                    raise PermissionError("cannot be listed")
                return real_scandir(path)
            return scandir
        self.assertEqual(run_in_process({}, scandir_for), (1, "", "refuse: unreadable: tools/\n"))


class ExemptValueTest(unittest.TestCase):
    """Checks of the exempt value and of the f-string join that no row reaches as the callers run the lint: the str
    type check of the exempt value, run under -bb and on a tree whose constant is of a str subclass; the str check
    of a literal part of an f-string, which every literal part of a parsed source passes; and the reading of
    EXEMPT_VALUES on the 2 tables of 2 pairs built here, rather than a file or a name fixed in the lint, which the
    table of 1 pair cannot show. Both tables hold tools/build-site.py and 2 distinct names, and each runs as given
    and reversed. When both pairs are for tools/build-site.py, the later pair gives the exempt name. In the table of
    2 files, on 9 trees, each file binds its own name or the name of the other pair to the sums name, or binds its
    own name to another value. There each file is spared, and counted fresh, under its own name and not
    under the name of the other pair. A reading that differs only on tables other than these 2 and the real one, or
    on other trees for these 2, is not pinned. Examples are a table in which 2 files share 1 name, a table without
    tools/build-site.py, and a file that binds both names of its table."""

    def test_bytes_value_is_never_compared_with_the_sums_name(self):
        # Row v8 run under -bb, where comparing bytes with str raises: the str type check comes first, so the bytes
        # value is passed over with the result of v8 and never compared, which would end in a traceback naming
        # BytesWarning.
        changes, expected = ROWS["v8"]
        with tempfile.TemporaryDirectory() as temp:
            build_fixture(Path(temp), changes)
            result = run_lint(temp, flags=("-bb",))
        hits, refusals = expected[1]
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (1, "".join(f"{line}\n" for line in hits).encode(),
                          "".join(f"{line}\n" for line in refusals).encode()))

    def test_value_of_a_str_subclass_is_not_spared(self):
        # The type check is exact: a constant of a str subclass that equals the sums name is not spared. No source
        # gives such a constant, so the tree is parsed and its constant replaced here.
        lint = load_lint()

        class Text(str):
            pass

        for value, spared in (("SHA256SUMS", True), (Text("SHA256SUMS"), False)):
            with self.subTest(value_type=type(value).__name__):
                tree = ast.parse('VENDOR_MANIFEST_NAME = "x"\n')
                tree.body[0].value.value = value
                self.assertIs(lint.exempt_value(tree, "VENDOR_MANIFEST_NAME", "SHA256SUMS"),
                              tree.body[0].value if spared else None)

    def test_literal_part_that_is_no_str_is_a_field_marker(self):
        # A literal part of a parsed f-string is always a str constant, so the str check of a part is pinned on a
        # node built here: a part holding any other constant is joined as 1 U+0000, never as its value.
        lint = load_lint()
        for other in (5, b"x", None):
            with self.subTest(other=other):
                node = ast.JoinedStr(values=[ast.Constant("cleanlanguage-"), ast.Constant(other), ast.Constant(".zip")])
                self.assertEqual(lint._flat(node), "cleanlanguage-\0.zip")

    def run_with_table(self, pairs, changes) -> tuple[int, str, str]:
        """The lint's main, run in this process with pairs as its EXEMPT_VALUES, on a fixture with changes."""
        lint = load_lint()
        lint.EXEMPT_VALUES = pairs
        out, err = io.StringIO(), io.StringIO()
        with tempfile.TemporaryDirectory() as temp:
            build_fixture(Path(temp), changes)
            code = call_main(lint, temp, out, err)
        return code, out.getvalue(), err.getvalue()

    def test_later_pair_for_a_file_replaces_an_earlier_one(self):
        # EXEMPT_VALUES is read as a mapping, so of 2 pairs for 1 file the later names the exempt name: with
        # VENDOR_MANIFEST_NAME later the value is spared, and with it earlier nothing is and the exemption is stale. A
        # lint that fixes the name VENDOR_MANIFEST_NAME in place of reading it from the table fails the second tree.
        spared = (("tools/build-site.py", "OTHER_NAME"), ("tools/build-site.py", "VENDOR_MANIFEST_NAME"))
        for pairs, expected in (
                (spared, (0, "ok: 5 files\n", "")),
                (spared[::-1], (1, "tools/build-site.py:1\n", "refuse: stale-exemption: tools/build-site.py\n"))):
            with self.subTest(later=pairs[-1][1]):
                self.assertEqual(self.run_with_table(pairs, {}), expected)

    def test_each_file_of_the_table_has_its_own_name(self):
        # A table of 2 pairs, for 2 files, run as given and reversed. Each file holds 1 of 3 things: its own name
        # bound to the sums name (own), the name of the other pair bound to the sums name (other), or its own name
        # bound to another value (neither). The 9 trees cover every combination for the 2 files and run under 2 table
        # orders, 18 runs in all. Traced through the lint, a file that holds own is spared and fresh, so it gives no
        # hit and no refusal; one that holds other gives a hit on line 1 and a stale exemption; and one that holds
        # neither gives a stale exemption alone. So on this table, in either order, each file is spared, and counted
        # fresh, under its own name and not under the name of the other pair, whichever of the 3 the other file holds.
        pairs = (("tools/build-site.py", "VENDOR_MANIFEST_NAME"), ("tools/case.py", "OTHER_NAME"))
        holds = {"own": '{own} = "SHA256SUMS"\n', "other": '{other} = "SHA256SUMS"\n', "neither": '{own} = "other"\n'}
        site_hit, case_hit = "tools/build-site.py:1\n", "tools/case.py:1\n"
        site_stale = "refuse: stale-exemption: tools/build-site.py\n"
        case_stale = "refuse: stale-exemption: tools/case.py\n"
        expected = {
            ("own", "own"): (0, "ok: 6 files\n", ""),
            ("own", "other"): (1, case_hit, case_stale),
            ("own", "neither"): (1, "", case_stale),
            ("other", "own"): (1, site_hit, site_stale),
            ("other", "other"): (1, site_hit + case_hit, site_stale + case_stale),
            ("other", "neither"): (1, site_hit, site_stale + case_stale),
            ("neither", "own"): (1, "", site_stale),
            ("neither", "other"): (1, case_hit, site_stale + case_stale),
            ("neither", "neither"): (1, "", site_stale + case_stale),
        }
        self.assertEqual(set(expected), {(site, case) for site in holds for case in holds})
        for order, table in (("as given", pairs), ("reversed", pairs[::-1])):
            for (site, case), result in expected.items():
                with self.subTest(order=order, build_site=site, case=case):
                    changes = {rel: holds[held].format(own=own, other=other)
                               for (rel, own), (_, other), held in zip(pairs, pairs[::-1], (site, case))}
                    self.assertEqual(self.run_with_table(table, changes), result)


class UnparsableTest(unittest.TestCase):
    """A parser that runs out of stack is refused as unparsable, never a traceback. Whether a real source raises
    RecursionError depends on the stack size (a chain of 100000 additions raises it under an 8 MiB stack), so each
    error is raised here, in this process, by a stand-in parse for the one file tools/case.py; rows f7 and f8 pin a
    real MemoryError."""

    def test_parser_stack_errors_are_unparsable(self):
        for error in (RecursionError, MemoryError):
            with self.subTest(error=error.__name__):
                lint = load_lint()
                real_parse = ast.parse

                def parse(source, filename="<unknown>", *args, _error=error, **kwargs):
                    if filename == "tools/case.py":
                        raise _error("too deep")
                    return real_parse(source, filename, *args, **kwargs)

                lint.ast = types.SimpleNamespace(**{**vars(ast), "parse": parse})
                out, err = io.StringIO(), io.StringIO()
                with tempfile.TemporaryDirectory() as temp:
                    build_fixture(Path(temp), {"tools/case.py": "X = 1\n"})
                    code = call_main(lint, temp, out, err)
                self.assertEqual((code, out.getvalue(), err.getvalue()),
                                 (1, "", "refuse: unparsable: tools/case.py\n"))


class PathEntryTest(unittest.TestCase):
    """The git search, called in this process: each absolute entry of the PATH variable is resolved here, so
    /proc/self/cwd names this process's working directory, and git receives the resolved entries less any that is the
    root or lies inside it. The real git runs no other program, and no process case runs a stand-in git that reports
    the PATH git receives."""

    def find(self, lint, root: Path, variable: str, cwd: Path):
        saved_path, saved_cwd = os.environ.get("PATH"), os.getcwd()
        os.environ["PATH"] = variable
        os.chdir(cwd)
        try:
            return lint.find_git(str(root))
        finally:
            os.chdir(saved_cwd)
            if saved_path is None:
                os.environ.pop("PATH", None)
            else:
                os.environ["PATH"] = saved_path

    def test_entries_are_resolved_and_the_root_is_cut(self):
        git = shutil.which("git", path=GIT_ENV.get("PATH"))
        self.assertIsNotNone(git)
        real_git = os.path.realpath(git)
        real_dir = os.path.dirname(git)
        lint = load_lint()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "root"
            (root / "sub").mkdir(parents=True)
            alias = Path(temp) / "alias"
            os.symlink("root", alias)
            elsewhere = Path(temp) / "elsewhere"
            elsewhere.mkdir()
            linked = Path(temp) / "linked"
            os.symlink("elsewhere", linked)
            entries = [str(alias), str(root / "sub"), "relative", "", str(linked), real_dir]
            variable = os.pathsep.join(entries)
            expected = os.pathsep.join(os.path.realpath(entry) for entry in (linked, real_dir))
            with self.subTest(cwd="elsewhere"):
                self.assertEqual(self.find(lint, root, variable, elsewhere), (real_git, expected))
            if os.path.isdir("/proc/self/cwd"):
                variable = os.pathsep.join(["/proc/self/cwd", *entries])
                with self.subTest(cwd="elsewhere", entry="/proc/self/cwd"):
                    self.assertEqual(self.find(lint, root, variable, elsewhere),
                                     (real_git, os.path.realpath(elsewhere) + os.pathsep + expected))
                with self.subTest(cwd="root", entry="/proc/self/cwd"):
                    self.assertEqual(self.find(lint, root, variable, root), (real_git, expected))


class ModuleEntryTest(unittest.TestCase):
    """load_release_assets, called in this process, puts back whatever sys.modules held for release_assets before,
    whether the module loads or not."""

    def load_with(self, override: str, prior):
        lint = load_lint()
        saved = sys.modules.get("release_assets")
        if prior is None:
            sys.modules.pop("release_assets", None)
        else:
            sys.modules["release_assets"] = prior
        try:
            with tempfile.TemporaryDirectory() as temp:
                tools = Path(temp) / "tools"
                tools.mkdir()
                (tools / "release_assets.py").write_text(MODULE_PATH.read_text(encoding="utf-8") + override,
                                                         encoding="utf-8")
                try:
                    with contextlib.redirect_stderr(io.StringIO()):
                        outcome = lint.load_release_assets(tools).SUMS_NAME
                except SystemExit as error:
                    outcome = error.code
            return outcome, "release_assets" in sys.modules, sys.modules.get("release_assets")
        finally:
            if saved is None:
                sys.modules.pop("release_assets", None)
            else:
                sys.modules["release_assets"] = saved

    def test_prior_entry_is_put_back(self):
        prior = types.ModuleType("release_assets")
        for override, outcome in (("", "SHA256SUMS"), ("raise RuntimeError('load')\n", 3), ("SKILL_STEM = 5\n", 3)):
            with self.subTest(override=override, prior="an entry"):
                self.assertEqual(self.load_with(override, prior), (outcome, True, prior))
            with self.subTest(override=override, prior="none"):
                self.assertEqual(self.load_with(override, None), (outcome, False, None))


# Each load-time SHA256SUMS order guard refuses a shared definition whose order
# depends on the version. The plugin stem below is the skill stem, a hyphen and 1, so the skill zip sorts first at
# 0.0.0 (the one version the earlier guard checked) and last at 1.0.0. Each tool is run as a module, never as
# __main__, so only its load-time code runs; replacing a guard by pass makes its case exit 0 and fail here.
ORDER_GUARDS = {
    "set-release-links.py": 2,
    "check-release-links.py": 3,
    "check-release-checksum-live.py": 3,
}
GUARD_MESSAGE = b"other than the skill zip line first"
LOAD_ONLY = "import runpy, sys; runpy.run_path(sys.argv[1], run_name='load_only')"


class SumsOrderGuardTest(unittest.TestCase):
    def load(self, name: str, override: str) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as temp:
            tools = Path(temp) / "tools"
            tools.mkdir()
            for entry in TOOLS.iterdir():
                if entry.is_file() and not entry.is_symlink() and not entry.name.startswith("test-"):
                    shutil.copyfile(entry, tools / entry.name)
            module = tools / "release_assets.py"
            module.write_text(module.read_text(encoding="utf-8") + override, encoding="utf-8")
            return subprocess.run([sys.executable, "-I", "-c", LOAD_ONLY, str(tools / name)], cwd=temp,
                                  capture_output=True, check=False)

    def test_each_guard_refuses_a_version_dependent_order(self):
        for name, code in ORDER_GUARDS.items():
            with self.subTest(tool=name, module="unchanged"):
                result = self.load(name, "")
                self.assertEqual(result.returncode, 0, result.stderr)
            with self.subTest(tool=name, module="order depends on the version"):
                result = self.load(name, 'PLUGIN_STEM = SKILL_STEM + "-1"\n')
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertIn(GUARD_MESSAGE, result.stderr)
            with self.subTest(tool=name, module="order reversed at every version"):
                result = self.load(name, "_sums = sums_names\ndef sums_names(v):\n    return _sums(v)[::-1]\n")
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertIn(GUARD_MESSAGE, result.stderr)
            # The stem proof: this plugin stem puts the plugin zip first only from 9999.0.0, outside the sample, so
            # only the proof refuses it.
            with self.subTest(tool=name, module="order reversed only outside the sample"):
                result = self.load(name, 'PLUGIN_STEM = SKILL_STEM + "-9999"\n')
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertIn(GUARD_MESSAGE, result.stderr)


# The stem proof of each order guard, called directly, so each of its branches is pinned on its own; the sample of
# versions behind it would catch a wrong answer of some branches at load. Each row is (skill stem, plugin stem,
# whether the skill zip sorts first at every version); the expectation is checked against a sort of the 2 zip names
# at versions with every leading digit, so the table cannot drift from what it claims.
STEM_PROOF_ROWS = (
    ("cleanlanguage", "cleanlanguage-plugin", True),     # the skill stem and hyphen a prefix; p is no digit
    ("cleanlanguage", "cleanlanguage-1", False),         # the same, but a digit follows the prefix
    ("cleanlanguage-plugin-x", "cleanlanguage-plugin", False),  # the plugin stem and hyphen a prefix; x > every digit
    ("cleanlanguage-plugin-.", "cleanlanguage-plugin", True),   # the same, but . (0x2E) < every digit
    ("a", "b", True),                                    # the stems differ inside both
    ("b", "a", False),
    ("same", "same", False),                             # equal stems give equal names
)
STEM_PROOF = ("import json, runpy, sys; proof = runpy.run_path(sys.argv[1], run_name='load_only')"
              "['_skill_zip_first_at_every_version']; "
              "print(json.dumps([proof(skill, plugin) for skill, plugin in json.loads(sys.argv[2])] + [proof(5, 'a')]))")


class StemProofTest(unittest.TestCase):
    def test_table_matches_a_sort(self):
        versions = [f"{major}.0.0" for major in (*range(10), 10, 99, 9999)]
        for skill, plugin, expected in STEM_PROOF_ROWS:
            with self.subTest(skill=skill, plugin=plugin):
                first = all(f"{skill}-{v}.zip".encode() < f"{plugin}-{v}.zip".encode() for v in versions)
                self.assertEqual(first, expected)

    def test_each_branch_of_each_proof(self):
        pairs = json.dumps([[skill, plugin] for skill, plugin, _ in STEM_PROOF_ROWS])
        expected = [answer for _, _, answer in STEM_PROOF_ROWS] + [False]
        for name in ORDER_GUARDS:
            with self.subTest(tool=name):
                with tempfile.TemporaryDirectory() as temp:
                    result = subprocess.run([sys.executable, "-I", "-c", STEM_PROOF, str(TOOLS / name), pairs],
                                            cwd=temp, capture_output=True, check=False)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout), expected)


# set-release-links.py checks the SHA256SUMS order again at the version it writes. The sums_names below reverses the
# order only from major version 1000, outside the load-time sample, so the tool loads, and the write of 5000.0.0
# must be refused by that check, in --check mode, with exit 2 and 1 line; at 1.0.0 the check passes.
WRITER_REVERSAL = ("_sums = sums_names\n"
                   "def sums_names(v):\n"
                   "    names = _sums(v)\n"
                   "    return names[::-1] if int(v.split('.')[0]) >= 1000 else names\n")


class ReleaseWriterOrderTest(unittest.TestCase):
    def run_writer(self, version: str) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shutil.copytree(REPO / "site", root / "site", symlinks=True)
            tools = root / "tools"
            tools.mkdir()
            for entry in TOOLS.iterdir():
                if entry.is_file() and not entry.is_symlink() and not entry.name.startswith("test-"):
                    shutil.copyfile(entry, tools / entry.name)
            module = tools / "release_assets.py"
            module.write_text(module.read_text(encoding="utf-8") + WRITER_REVERSAL, encoding="utf-8")
            plugin = root / "site" / "downloads" / load().plugin_zip(version)
            plugin.parent.mkdir(parents=True, exist_ok=True)
            plugin.write_bytes(b"plugin zip of the writer order case\n")
            digest = hashlib.sha256(plugin.read_bytes()).hexdigest()
            return subprocess.run(
                [sys.executable, "-I", str(tools / "set-release-links.py"), "--version", version,
                 "--checksum", "ab" * 32, "--plugin-checksum", digest, "--date", "2026-01-01", "--check"],
                cwd=temp, capture_output=True, check=False)

    def test_order_is_checked_at_the_version_written(self):
        result = self.run_writer("5000.0.0")
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (2, b"", b"set-release-links: tools/release_assets.py orders SHA256SUMS other than the skill "
                                  b"zip line first at 5000.0.0\n"))
        result = self.run_writer("1.0.0")
        self.assertNotIn(GUARD_MESSAGE, result.stderr)


# set-release-links.py refuses a version the strict builders refuse, with exit 2 and
# 1 line, before any builder runs (it used to end in a ValueError traceback).
class ReleaseWriterVersionTest(unittest.TestCase):
    def test_loose_version_is_refused(self):
        for version in ("1.2", "1.2.3.4", "1..2", "01.2.3x"):
            with self.subTest(version=version):
                with tempfile.TemporaryDirectory() as temp:
                    result = subprocess.run(
                        [sys.executable, "-I", str(TOOLS / "set-release-links.py"), "--version", version,
                         "--checksum", "0" * 64, "--date", "2026-01-01", "--check"],
                        cwd=temp, capture_output=True, check=False)
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (2, b"", f"set-release-links: {version!r} is not a version number\n".encode()))


if __name__ == "__main__":
    result = unittest.main(exit=False, verbosity=1).result
    sys.exit(0 if result.wasSuccessful() else 1)
