#!/usr/bin/env python3
"""Test tools/release_assets.py, the one definition of the release asset names (TODO 398).

Part (a), the oracle: every constant, builder, published name, the SHA256SUMS order and the
packager's output ERE are pinned to independent literals written out here, byte for byte, so any
undo of a constant, a name, an order or the ERE fails. zip_regex and zip_regex_bytes are pinned by
behaviour, not pattern text, since re.escape's output is version-defined. The CLI is run as a
separate python3 -I process: each happy path pins exit 0, empty stderr and stdout exactly; each
refusal pins exit 2, empty stdout and stderr exactly the USAGE line.

The module is loaded by its explicit path, never through sys.path.

Parts (b) to (d), the lint self-tests, the repository run and the wiring pins, land with
tools/check-release-asset-names.py (plan step 7) and are not in this file yet.

Exit 0 when every case passes; 1 otherwise.
"""

from __future__ import annotations

import subprocess
import sys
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


if __name__ == "__main__":
    result = unittest.main(exit=False, verbosity=1).result
    sys.exit(0 if result.wasSuccessful() else 1)
