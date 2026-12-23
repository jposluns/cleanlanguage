#!/usr/bin/env python3
"""Tests for tools/check-standalone-skill.py.

Each case copies the gate, the 2 extractors that it calls, the full skill with
its references and the short skill of this tree into a temporary tree, changes
1 thing there, and runs the copied gate as its own process with python3 -I. The
control case runs the gate on the unchanged copy, so the short skill of this
tree is itself under test: the suite fails when the short skill is absent or no
longer passes.

A case names the check that must refuse the change by the word that starts the
gate's message (layout, size, ascii, front matter, stamp, pointer, rule), so a
case cannot pass because a different check happened to fail.

Run: python3 -I tools/test-check-standalone-skill.py
"""

from __future__ import annotations

import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GATE = "tools/check-standalone-skill.py"
COPIED_TOOLS = (GATE, "tools/skill-version.py", "tools/skill-release-date.py", "tools/skill-release-date-client.py")

_spec = importlib.util.spec_from_file_location("check_standalone_skill", REPO / GATE)
gate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gate)

SHORT = gate.SHORT_DIR + "/SKILL.md"
FULL = gate.FULL_SKILL


class StandaloneSkillCase(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = Path(self._temp.name) / "tree"
        (self.root / "tools").mkdir(parents=True)
        for tool in COPIED_TOOLS:
            shutil.copyfile(REPO / tool, self.root / tool)
        for folder in ("cleanlanguage/skills/cleanlanguage", gate.SHORT_DIR):
            shutil.copytree(REPO / folder, self.root / folder, symlinks=True)

    def run_gate(self) -> tuple:
        done = subprocess.run([sys.executable, "-I", str(self.root / GATE)], cwd=str(self.root),
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
        return done.returncode, done.stdout, done.stderr

    def read(self, relative: str) -> bytes:
        return (self.root / relative).read_bytes()

    def write(self, relative: str, data: bytes) -> None:
        (self.root / relative).write_bytes(data)

    def replace(self, relative: str, old: bytes, new: bytes) -> None:
        data = self.read(relative)
        self.assertEqual(data.count(old), 1, f"{old!r} must occur exactly once in {relative}")
        self.write(relative, data.replace(old, new))

    def append(self, text: bytes) -> None:
        self.write(SHORT, self.read(SHORT) + text)

    def assert_passes(self) -> None:
        code, out, err = self.run_gate()
        self.assertEqual((code, err), (0, ""), out + err)
        self.assertIn("passes", out)

    def assert_refused(self, word: str, code: int = 1) -> str:
        got, out, err = self.run_gate()
        self.assertEqual(got, code, out + err)
        self.assertEqual(out, "")
        if code == 1:
            self.assertIn(f"check-standalone-skill: {word}: ", err)
        return err


class Control(StandaloneSkillCase):
    def test_short_skill_of_this_tree_passes(self) -> None:
        self.assert_passes()

    def test_gate_names_the_folder_of_the_short_skill(self) -> None:
        self.assertEqual(gate.SHORT_DIR, "cleanlanguage/skills/" + gate.SHORT_NAME)
        self.assertEqual(gate.LIMIT, 8000)
        self.assertFalse(gate.ALLOW_INVOCATION_FIELD)


class Layout(StandaloneSkillCase):
    def test_missing_folder(self) -> None:
        shutil.rmtree(self.root / gate.SHORT_DIR)
        self.assertIn("is missing", self.assert_refused("layout"))

    def test_missing_file(self) -> None:
        os.remove(self.root / SHORT)
        self.assertIn("SKILL.md is missing", self.assert_refused("layout"))

    def test_second_file(self) -> None:
        self.write(gate.SHORT_DIR + "/notes.md", b"notes\n")
        self.assertIn("holds notes.md", self.assert_refused("layout"))

    def test_references_folder(self) -> None:
        (self.root / gate.SHORT_DIR / "references").mkdir()
        self.assertIn("holds references", self.assert_refused("layout"))

    def test_symlinked_file(self) -> None:
        data = self.read(SHORT)
        os.remove(self.root / SHORT)
        self.write("elsewhere.md", data)
        os.symlink(self.root / "elsewhere.md", self.root / SHORT)
        self.assertIn("not a regular file", self.assert_refused("layout"))

    def test_symlinked_folder(self) -> None:
        os.rename(self.root / gate.SHORT_DIR, self.root / "moved")
        os.symlink(self.root / "moved", self.root / gate.SHORT_DIR)
        self.assertIn("not a real folder", self.assert_refused("layout"))


class Size(StandaloneSkillCase):
    def pad_to(self, size: int) -> None:
        missing = size - len(self.read(SHORT))
        self.assertGreater(missing, 1)
        self.append(b"x" * (missing - 1) + b"\n")
        self.assertEqual(len(self.read(SHORT)), size)

    def test_limit_passes(self) -> None:
        self.pad_to(8000)
        self.assert_passes()

    def test_one_byte_over_the_limit(self) -> None:
        self.pad_to(8001)
        self.assertIn("8001 bytes", self.assert_refused("size"))

    def test_empty(self) -> None:
        self.write(SHORT, b"")
        self.assertIn("is empty", self.assert_refused("size"))


class Ascii(StandaloneSkillCase):
    def test_two_byte_character(self) -> None:
        self.append("caf\u00e9\n".encode("utf-8"))
        self.assertIn("0xC3", self.assert_refused("ascii"))

    def test_carriage_return(self) -> None:
        self.append(b"line\r\n")
        self.assertIn("0x0D", self.assert_refused("ascii"))

    def test_tab(self) -> None:
        self.append(b"a\tb\n")
        self.assertIn("0x09", self.assert_refused("ascii"))

    def test_no_final_line_feed(self) -> None:
        self.write(SHORT, self.read(SHORT).rstrip(b"\n"))
        self.assertIn("last byte", self.assert_refused("ascii"))


class FrontMatter(StandaloneSkillCase):
    def name_line(self) -> bytes:
        return f"name: {gate.SHORT_NAME}\n".encode("ascii")

    def test_first_line(self) -> None:
        self.write(SHORT, b"\n" + self.read(SHORT))
        self.assertIn("line 1", self.assert_refused("front matter"))

    def test_block_not_closed(self) -> None:
        self.write(SHORT, self.read(SHORT).replace(b"\n---\n", b"\n", 1))
        self.assertIn("not closed", self.assert_refused("front matter"))

    def test_other_name(self) -> None:
        self.replace(SHORT, self.name_line(), b"name: cleanlanguage\n")
        self.assertIn("line 2", self.assert_refused("front matter"))

    def test_description_without_the_rule(self) -> None:
        self.replace(SHORT, gate.DESCRIPTION_RULE.encode("ascii"), b"when the user asks for short prose")
        self.assertIn("does not hold", self.assert_refused("front matter"))

    def test_no_description(self) -> None:
        data = self.read(SHORT)
        self.write(SHORT, re.sub(rb"\ndescription: [^\n]*\n", b"\n", data, count=1))
        self.assertIn("line 3", self.assert_refused("front matter"))

    def test_long_description(self) -> None:
        self.replace(SHORT, b"\ndescription: ", b"\ndescription: " + b"x" * gate.DESCRIPTION_MAX + b" ")
        self.assertIn("more than", self.assert_refused("front matter"))

    def test_unknown_line(self) -> None:
        data = self.read(SHORT)
        self.write(SHORT, data.replace(b"\n---\n", b"\nlicense: Apache-2.0\n---\n", 1))
        self.assertIn("license: Apache-2.0", self.assert_refused("front matter"))

    def add_invocation_field(self) -> None:
        field = gate.INVOCATION_FIELD.encode("ascii")
        self.write(SHORT, self.read(SHORT).replace(b"\n---\n", b"\n" + field + b"\n---\n", 1))

    def test_invocation_field_is_refused_while_the_switch_is_off(self) -> None:
        self.add_invocation_field()
        self.assertIn(gate.INVOCATION_FIELD, self.assert_refused("front matter"))

    def test_invocation_field_passes_when_the_switch_is_on(self) -> None:
        self.add_invocation_field()
        self.replace(GATE, b"\nALLOW_INVOCATION_FIELD = False\n", b"\nALLOW_INVOCATION_FIELD = True\n")
        self.assert_passes()


class Stamp(StandaloneSkillCase):
    def stamp_line(self, label: bytes) -> bytes:
        found = re.search(rb"(?m)^" + label + rb": [^\n]*\n", self.read(SHORT))
        self.assertIsNotNone(found)
        return found.group(0)

    def test_other_version(self) -> None:
        self.replace(SHORT, self.stamp_line(b"Version"), b"Version: 0.0.1\n")
        self.assertIn("Version 0.0.1", self.assert_refused("stamp"))

    def test_other_date(self) -> None:
        self.replace(SHORT, self.stamp_line(b"Released"), b"Released: 2001-01-01\n")
        self.assertIn("Released 2001-01-01", self.assert_refused("stamp"))

    def test_date_in_the_full_skill_only(self) -> None:
        self.replace(SHORT, self.stamp_line(b"Released"), b"")
        self.assertIn("Released no line", self.assert_refused("stamp"))

    def test_no_date_in_either_skill_passes(self) -> None:
        self.replace(SHORT, self.stamp_line(b"Released"), b"")
        full = self.read(FULL)
        changed = re.sub(rb"(?m)^Released: [^\n]*\n", b"", full, count=1)
        self.assertNotEqual(changed, full)
        self.write(FULL, changed)
        self.assert_passes()

    def test_no_version_line(self) -> None:
        self.replace(SHORT, self.stamp_line(b"Version"), b"")
        self.assert_refused("stamp", code=3)

    def test_full_skill_missing(self) -> None:
        os.remove(self.root / FULL)
        self.assert_refused("stamp", code=3)


class Pointer(StandaloneSkillCase):
    def test_link_into_references(self) -> None:
        self.append(b"See [the catalogue](references/anti-patterns.md).\n")
        err = self.assert_refused("pointer")
        self.assertIn("names references/", err)
        self.assertIn("does not start with https://", err)

    def test_folder_in_capitals(self) -> None:
        self.append(b"See the folder References/ for more.\n")
        self.assertIn("names references/", self.assert_refused("pointer"))

    def test_each_reference_file_name(self) -> None:
        names = sorted(os.listdir(self.root / gate.REFERENCES))
        self.assertGreaterEqual(len(names), 4)
        original = self.read(SHORT)
        for name in names:
            with self.subTest(name=name):
                self.write(SHORT, original + b"Run " + name.encode("ascii") + b" before delivery.\n")
                self.assertIn(f"reference file {name}", self.assert_refused("pointer"))

    def test_relative_link(self) -> None:
        self.append(b"See [the notes](other.md).\n")
        self.assertIn("'other.md'", self.assert_refused("pointer"))

    def test_https_link_passes(self) -> None:
        self.append(b"See [the site](https://cleanlanguage.ai/).\n")
        self.assert_passes()

    def test_references_folder_missing(self) -> None:
        shutil.rmtree(self.root / gate.REFERENCES)
        self.assert_refused("pointer", code=3)


class Rules(StandaloneSkillCase):
    def strike(self, relative: str, pattern: str) -> None:
        text = self.read(relative).decode("utf-8")
        changed, count = re.subn(pattern, "X", text, flags=re.I | re.M)
        self.assertGreater(count, 0, f"{pattern} must match {relative}")
        self.write(relative, changed.encode("utf-8"))

    def test_list_of_rules(self) -> None:
        names = [name for name, _, _ in gate.RULES]
        self.assertEqual(len(names), len(set(names)))
        self.assertGreaterEqual(len(names), 28)
        sources = {source for _, _, source in gate.RULES}
        self.assertEqual(sources, {None, gate.FULL_SKILL, gate.CHECKLIST})

    def test_each_rule_is_required_in_the_short_skill(self) -> None:
        original = self.read(SHORT)
        for name, pattern, _ in gate.RULES:
            with self.subTest(rule=name):
                self.write(SHORT, original)
                self.strike(SHORT, pattern)
                self.assertIn(f"the short skill lacks the rule {name!r}", self.assert_refused("rule"))

    def test_each_rule_is_required_in_its_source(self) -> None:
        for name, pattern, source in gate.RULES:
            if source is None:
                continue
            with self.subTest(rule=name):
                original = self.read(source)
                self.strike(source, pattern)
                self.assertIn(f"{source} no longer holds the rule {name!r}", self.assert_refused("rule"))
                self.write(source, original)


if __name__ == "__main__":
    unittest.main()
