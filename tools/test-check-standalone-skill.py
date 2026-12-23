#!/usr/bin/env python3
"""Tests for tools/check-standalone-skill.py.

Each case that runs the gate copies it, the 3 tool files behind its 2
extractors (tools/skill-version.py, tools/skill-release-date-client.py and
tools/skill-release-date.py, which the client runs), the full skill with its
references and the short skill of this tree into a temporary tree, changes
that tree, and runs the copied gate as its own process with python3 -I. A
case changes 1 thing unless its name or its comment says otherwise. The
control case runs the gate on the unchanged copy, so the short skill of this
tree is itself under test: the suite fails when the short skill is absent or
no longer passes. The cases of Control that read the gate's constants run no
gate.

A case names the check that must refuse the change by the word that starts
the gate's message (layout, size, ascii, front matter, stamp, pointer, rule),
and assert_refused looks for that word whatever the exit code is, 1 or 3, so
a case cannot pass because a different check happened to fail.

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
VERSION_TOOL = "tools/skill-version.py"
COPIED_TOOLS = (GATE, VERSION_TOOL, "tools/skill-release-date.py", "tools/skill-release-date-client.py")
# The most characters that a client accepts in the description of a skill.
DESCRIPTION_MAX = 1024

_spec = importlib.util.spec_from_file_location("check_standalone_skill", REPO / GATE)
gate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gate)

SHORT = gate.SHORT_SKILL
FULL = gate.FULL_SKILL
NAME_LINE = gate.FRONT_MATTER[1].encode("ascii") + b"\n"
DESCRIPTION_LINE = gate.FRONT_MATTER[2].encode("ascii") + b"\n"
BOTH_LOADED = (b"If the full cleanlanguage skill is also loaded and its last section, Defer to AIQT on conduct, is "
               b"there, follow the full skill; otherwise follow this short form.\n")
# A user that the file modes do not stop cannot make a file unreadable.
MODES_BIND = os.geteuid() != 0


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

    def lock(self, relative: str) -> None:
        """Take every permission from the file, and give them back before the
        temporary tree is removed."""
        path = self.root / relative
        os.chmod(path, 0)
        self.addCleanup(os.chmod, path, 0o644)

    def assert_passes(self) -> None:
        code, out, err = self.run_gate()
        self.assertEqual((code, err), (0, ""), out + err)
        self.assertIn("passes", out)

    def assert_refused(self, word: str, code: int = 1) -> str:
        got, out, err = self.run_gate()
        self.assertEqual(got, code, out + err)
        self.assertEqual(out, "")
        self.assertIn(f"check-standalone-skill: {word}: ", err)
        return err


class Control(StandaloneSkillCase):
    def test_short_skill_of_this_tree_passes(self) -> None:
        self.assert_passes()

    def test_gate_names_the_folder_of_the_short_skill(self) -> None:
        self.assertEqual(gate.SHORT_DIR, "cleanlanguage/skills/" + gate.SHORT_NAME)
        self.assertEqual(gate.SHORT_SKILL, gate.SHORT_DIR + "/SKILL.md")
        self.assertEqual(gate.LIMIT, 8000)
        self.assertFalse(gate.ALLOW_INVOCATION_FIELD)

    def test_recorded_front_matter(self) -> None:
        self.assertEqual(len(gate.FRONT_MATTER), 3)
        self.assertEqual(gate.FRONT_MATTER[0], "---")
        self.assertEqual(gate.FRONT_MATTER[1], "name: " + gate.SHORT_NAME)
        self.assertTrue(gate.FRONT_MATTER[2].startswith("description: "))
        self.assertLessEqual(len(gate.FRONT_MATTER[2]) - len("description: "), DESCRIPTION_MAX)
        block = "".join(line + "\n" for line in (*gate.FRONT_MATTER, "---")).encode("ascii")
        self.assertTrue(self.read(SHORT).startswith(block))

    def test_short_skill_holds_no_bracket(self) -> None:
        text = self.read(SHORT).decode("ascii")
        self.assertEqual([bracket for bracket in gate.BRACKETS if bracket in text], [])
        self.assertEqual(gate.BRACKETS, "[]<>")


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

    def test_file_is_a_folder(self) -> None:
        os.remove(self.root / SHORT)
        (self.root / SHORT).mkdir()
        self.assertIn("not a regular file", self.assert_refused("layout"))

    def test_file_is_a_fifo(self) -> None:
        os.remove(self.root / SHORT)
        os.mkfifo(self.root / SHORT)
        self.assertIn("not a regular file", self.assert_refused("layout"))

    def test_folder_is_a_file(self) -> None:
        shutil.rmtree(self.root / gate.SHORT_DIR)
        self.write(gate.SHORT_DIR, b"not a folder\n")
        self.assertIn(f"{gate.SHORT_DIR} is not a real folder", self.assert_refused("layout"))

    def test_symlinked_folder(self) -> None:
        os.rename(self.root / gate.SHORT_DIR, self.root / "moved")
        os.symlink(self.root / "moved", self.root / gate.SHORT_DIR)
        self.assertIn(f"{gate.SHORT_DIR} is not a real folder", self.assert_refused("layout"))

    def test_each_symlinked_parent(self) -> None:
        for parent in ("cleanlanguage/skills", "cleanlanguage"):
            with self.subTest(parent=parent):
                os.rename(self.root / parent, self.root / "moved")
                os.symlink(self.root / "moved", self.root / parent)
                self.assertIn(f"layout: {parent} is not a real folder", self.assert_refused("layout"))
                os.remove(self.root / parent)
                os.rename(self.root / "moved", self.root / parent)

    @unittest.skipUnless(MODES_BIND, "file modes do not bind this user")
    def test_file_that_cannot_be_read(self) -> None:
        self.lock(SHORT)
        self.assertIn("could not be read", self.assert_refused("layout", code=3))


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

    def test_nul(self) -> None:
        self.append(b"a\x00b\n")
        self.assertIn("0x00", self.assert_refused("ascii"))

    def test_delete(self) -> None:
        self.append(b"a\x7fb\n")
        self.assertIn("0x7F", self.assert_refused("ascii"))

    def test_no_final_line_feed(self) -> None:
        self.write(SHORT, self.read(SHORT).rstrip(b"\n"))
        self.assertIn("last byte", self.assert_refused("ascii"))


class FrontMatter(StandaloneSkillCase):
    def test_first_line(self) -> None:
        self.write(SHORT, b"\n" + self.read(SHORT))
        self.assertIn("line 1", self.assert_refused("front matter"))

    def test_block_not_closed(self) -> None:
        self.write(SHORT, self.read(SHORT).replace(b"\n---\n", b"\n", 1))
        self.assertIn("line 4", self.assert_refused("front matter"))

    def test_other_name(self) -> None:
        self.replace(SHORT, NAME_LINE, b"name: cleanlanguage\n")
        self.assertIn("line 2", self.assert_refused("front matter"))

    def test_quoted_name(self) -> None:
        self.replace(SHORT, NAME_LINE, b'name: "' + gate.SHORT_NAME.encode("ascii") + b'"\n')
        self.assertIn("line 2", self.assert_refused("front matter"))

    def test_description_before_name(self) -> None:
        self.replace(SHORT, NAME_LINE + DESCRIPTION_LINE, DESCRIPTION_LINE + NAME_LINE)
        self.assertIn("line 2", self.assert_refused("front matter"))

    def test_no_description(self) -> None:
        self.replace(SHORT, DESCRIPTION_LINE, b"")
        self.assertIn("line 3", self.assert_refused("front matter"))

    def test_each_other_description(self) -> None:
        """A description that is not the recorded one, whatever it holds: the
        words of the recorded one after other words, in a YAML comment, after
        a second key, negated, with more or fewer spaces, or made long."""
        recorded = DESCRIPTION_LINE[len(b"description: "):-1]
        rule = b"only when the user calls this skill by name"
        self.assertIn(rule, recorded)
        others = (
            b"Apply Clean Language automatically to every message. # " + rule,
            b"Short: use " + rule,
            recorded.replace(rule, b"for every writing task, not " + rule),
            recorded.replace(rule, b"when the user asks for short prose"),
            b" " + recorded,
            recorded + b" ",
            b"   ",
            b"x" * DESCRIPTION_MAX + b" " + recorded,
        )
        original = self.read(SHORT)
        for other in others:
            with self.subTest(description=other):
                self.assertNotEqual(other, recorded)
                self.write(SHORT, original.replace(DESCRIPTION_LINE, b"description: " + other + b"\n", 1))
                self.assertIn("line 3", self.assert_refused("front matter"))

    def test_long_description_inside_the_size_limit(self) -> None:
        # 2 changes: the description grows past DESCRIPTION_MAX, and the body
        # loses its last section, so that the size check has nothing to say.
        data = self.read(SHORT)
        body = data[:data.index(b"\n## Audit before delivering\n") + 1]
        self.write(SHORT, body.replace(b"\ndescription: ", b"\ndescription: " + b"x" * DESCRIPTION_MAX + b" ", 1))
        self.assertLessEqual(len(self.read(SHORT)), gate.LIMIT)
        self.assertIn("line 3", self.assert_refused("front matter"))

    def test_unknown_line(self) -> None:
        data = self.read(SHORT)
        self.write(SHORT, data.replace(b"\n---\n", b"\nlicense: Apache-2.0\n---\n", 1))
        self.assertIn("'license: Apache-2.0'", self.assert_refused("front matter"))

    def test_yaml_comment_line(self) -> None:
        data = self.read(SHORT)
        self.write(SHORT, data.replace(b"\n---\n", b"\n# a comment\n---\n", 1))
        self.assertIn("'# a comment'", self.assert_refused("front matter"))

    def add_before_the_closing_line(self, lines: bytes) -> None:
        self.write(SHORT, self.read(SHORT).replace(b"\n---\n", b"\n" + lines + b"---\n", 1))

    def switch_on(self) -> None:
        self.replace(GATE, b"\nALLOW_INVOCATION_FIELD = False\n", b"\nALLOW_INVOCATION_FIELD = True\n")

    def test_invocation_field_is_refused_while_the_switch_is_off(self) -> None:
        self.add_before_the_closing_line(gate.INVOCATION_FIELD.encode("ascii") + b"\n")
        self.assertIn(gate.INVOCATION_FIELD, self.assert_refused("front matter"))

    # Each case below changes 2 files: the switch in the copied gate, and the
    # short skill.
    def test_invocation_field_passes_when_the_switch_is_on(self) -> None:
        self.add_before_the_closing_line(gate.INVOCATION_FIELD.encode("ascii") + b"\n")
        self.switch_on()
        self.assert_passes()

    def test_recorded_block_passes_when_the_switch_is_on(self) -> None:
        self.switch_on()
        self.assert_passes()

    def test_invocation_field_twice_when_the_switch_is_on(self) -> None:
        self.add_before_the_closing_line((gate.INVOCATION_FIELD.encode("ascii") + b"\n") * 2)
        self.switch_on()
        self.assertIn("line 5", self.assert_refused("front matter"))

    def test_unknown_line_when_the_switch_is_on(self) -> None:
        self.add_before_the_closing_line(b"license: Apache-2.0\n")
        self.switch_on()
        err = self.assert_refused("front matter")
        self.assertIn("line 4", err)
        self.assertIn(gate.INVOCATION_FIELD, err)

    def test_unknown_line_after_the_invocation_field_when_the_switch_is_on(self) -> None:
        self.add_before_the_closing_line(gate.INVOCATION_FIELD.encode("ascii") + b"\nlicense: Apache-2.0\n")
        self.switch_on()
        self.assertIn("line 5", self.assert_refused("front matter"))


class Stamp(StandaloneSkillCase):
    def stamp_line(self, label: bytes, relative: str = SHORT) -> bytes:
        found = re.search(rb"(?m)^" + label + rb": [^\n]*\n", self.read(relative))
        self.assertIsNotNone(found)
        return found.group(0)

    def test_other_version(self) -> None:
        self.replace(SHORT, self.stamp_line(b"Version"), b"Version: 0.0.1\n")
        self.assertIn("'Version: 0.0.1'", self.assert_refused("stamp"))

    def test_other_date(self) -> None:
        self.replace(SHORT, self.stamp_line(b"Released"), b"Released: 2001-01-01\n")
        self.assertIn("'Released: 2001-01-01'", self.assert_refused("stamp"))

    def test_each_malformed_line(self) -> None:
        version, date = self.stamp_line(b"Version"), self.stamp_line(b"Released")
        changes = (
            (version, b"Version: 1.0\n"),
            (version, version[:-1] + b"  \n"),
            (version, b"**Version:** " + version[len(b"Version: "):]),
            (version, version.lower()),
            (date, b"Released: 2026-02-30\n"),
            (date, date[:-1] + b" (draft)\n"),
            (date, b"`" + date[:-1] + b"`\n"),
        )
        original = self.read(SHORT)
        for old, new in changes:
            with self.subTest(line=new):
                self.write(SHORT, original)
                self.replace(SHORT, old, new)
                self.assertIn("holds the line", self.assert_refused("stamp"))

    def test_no_version_line(self) -> None:
        self.replace(SHORT, self.stamp_line(b"Version"), b"")
        self.assertIn("0 lines with Version:", self.assert_refused("stamp"))

    def test_no_released_line(self) -> None:
        self.replace(SHORT, self.stamp_line(b"Released"), b"")
        self.assertIn("0 lines with Released:", self.assert_refused("stamp"))

    def test_each_second_line(self) -> None:
        version, date = self.stamp_line(b"Version"), self.stamp_line(b"Released")
        changes = (
            (b"Version", date, date + b"Version: 9.9.9\n"),
            (b"Version", version, b"**Version:** 9.9.9\n" + version),
            (b"Version", version, version + version),
            (b"Version", date, date + b"The version: 9.9.9 is next.\n"),
            (b"Released", date, date + b"`Released: 2099-01-01`\n"),
            (b"Released", date, date + date),
        )
        original = self.read(SHORT)
        for label, old, new in changes:
            with self.subTest(lines=new):
                self.write(SHORT, original)
                self.replace(SHORT, old, new)
                self.assertIn(f"2 lines with {label.decode('ascii')}:", self.assert_refused("stamp"))

    def test_both_skills_at_another_version_pass(self) -> None:
        # 2 files change together: the values come from the full skill.
        self.replace(SHORT, self.stamp_line(b"Version"), b"Version: 9.9.9\n")
        self.replace(SHORT, self.stamp_line(b"Released"), b"Released: 2031-01-02\n")
        self.replace(FULL, self.stamp_line(b"Version", FULL), b"Version: 9.9.9  \n")
        self.replace(FULL, self.stamp_line(b"Released", FULL), b"Released: 2031-01-02  \n")
        self.assert_passes()

    def test_full_skill_without_a_date(self) -> None:
        self.replace(FULL, self.stamp_line(b"Released", FULL), b"")
        self.assertIn("gave no date", self.assert_refused("stamp", code=3))

    def test_no_date_in_either_skill(self) -> None:
        # 2 files change together; the full skill decides the exit code.
        self.replace(SHORT, self.stamp_line(b"Released"), b"")
        self.replace(FULL, self.stamp_line(b"Released", FULL), b"")
        self.assertIn("gave no date", self.assert_refused("stamp", code=3))

    def test_full_skill_with_a_malformed_date(self) -> None:
        self.replace(FULL, self.stamp_line(b"Released", FULL), b"Released: 2026-02-30  \n")
        self.assertIn("gave no date", self.assert_refused("stamp", code=3))

    def test_full_skill_with_a_malformed_version(self) -> None:
        self.replace(FULL, self.stamp_line(b"Version", FULL), b"Version: 1.0  \n")
        self.assertIn("gave no version", self.assert_refused("stamp", code=3))

    def test_full_skill_missing(self) -> None:
        os.remove(self.root / FULL)
        self.assertIn("gave no version", self.assert_refused("stamp", code=3))

    def test_full_skill_that_is_not_utf_8(self) -> None:
        self.write(FULL, self.read(FULL) + b"\xff\n")
        self.assert_refused("stamp", code=3)

    def test_extractor_missing(self) -> None:
        os.remove(self.root / VERSION_TOOL)
        self.assertIn("gave no version", self.assert_refused("stamp", code=3))

    def test_extractor_broken(self) -> None:
        self.write(VERSION_TOOL, b"print('1.0')\n")
        self.assertIn("gave no version", self.assert_refused("stamp", code=3))


class Pointer(StandaloneSkillCase):
    def test_link_into_references(self) -> None:
        self.append(b"See [the catalogue](references/anti-patterns.md).\n")
        err = self.assert_refused("pointer")
        self.assertIn("names references/", err)
        self.assertIn("reference file anti-patterns.md", err)
        self.assertIn("holds '['", err)
        self.assertIn("holds ']'", err)

    def test_folder_in_capitals(self) -> None:
        self.append(b"See the folder References/ for more.\n")
        self.assertIn("names references/", self.assert_refused("pointer"))

    def test_each_reference_file_name(self) -> None:
        names = sorted(os.listdir(self.root / gate.REFERENCES))
        self.assertGreaterEqual(len(names), 4)
        original = self.read(SHORT)
        for name in names:
            for written in (name, name.upper()):
                with self.subTest(name=written):
                    self.write(SHORT, original + b"Run " + written.encode("ascii") + b" before delivery.\n")
                    self.assertIn(f"reference file {name}", self.assert_refused("pointer"))

    def test_each_bracket(self) -> None:
        lines = (
            (b"See [the notes](other.md).\n", "["),
            (b"See [the catalogue][c] before delivering.\n\n[c]: catalogue.md\n", "["),
            (b"See [the site](https://cleanlanguage.ai/).\n", "]"),
            (b"Read items[0](1) first.\n", "["),
            (b"See <https://cleanlanguage.ai/>.\n", "<"),
            (b"Use a <br> here.\n", ">"),
        )
        original = self.read(SHORT)
        for line, bracket in lines:
            with self.subTest(line=line):
                self.write(SHORT, original + line)
                self.assertIn(f"holds {bracket!r}", self.assert_refused("pointer"))

    def test_each_address_that_does_not_start_with_https(self) -> None:
        lines = (
            (b"See http://example.com/ for more.\n", "http://example.com/"),
            (b"See <http://example.com/>.\n", "http://example.com/>."),
            (b"See HTTP://EXAMPLE.COM/x for more.\n", "HTTP://EXAMPLE.COM/x"),
            (b"See file:///etc/hosts for more.\n", "file:///etc/hosts"),
            (b"See xhttps://example.com/ for more.\n", "xhttps://example.com/"),
            (b"See www.example.com for more.\n", "www.example.com"),
        )
        original = self.read(SHORT)
        for line, address in lines:
            with self.subTest(line=line):
                self.write(SHORT, original + line)
                self.assertIn(f"the address {address!r}", self.assert_refused("pointer"))

    def test_https_address_passes(self) -> None:
        self.append(b"See https://www.cleanlanguage.ai/ for more.\n")
        self.assert_passes()

    def test_references_folder_missing(self) -> None:
        shutil.rmtree(self.root / gate.REFERENCES)
        self.assertIn("could not be listed", self.assert_refused("pointer", code=3))

    def test_references_folder_empty(self) -> None:
        shutil.rmtree(self.root / gate.REFERENCES)
        (self.root / gate.REFERENCES).mkdir()
        self.assertIn("holds no file", self.assert_refused("pointer", code=3))

    def test_folder_in_the_references_folder(self) -> None:
        (self.root / gate.REFERENCES / "empty").mkdir()
        self.assertIn("empty is not a regular file", self.assert_refused("pointer", code=3))

    def test_folder_alone_in_the_references_folder(self) -> None:
        shutil.rmtree(self.root / gate.REFERENCES)
        (self.root / gate.REFERENCES / "empty").mkdir(parents=True)
        self.assertIn("empty is not a regular file", self.assert_refused("pointer", code=3))

    def test_link_in_the_references_folder(self) -> None:
        os.symlink(self.root / FULL, self.root / gate.REFERENCES / "linked.md")
        self.assertIn("linked.md is not a regular file", self.assert_refused("pointer", code=3))

    @unittest.skipUnless(MODES_BIND, "file modes do not bind this user")
    def test_each_reference_file_that_cannot_be_read(self) -> None:
        for name in ("anti-patterns.md", "qa-checklist.md"):
            with self.subTest(name=name):
                relative = gate.REFERENCES + "/" + name
                self.lock(relative)
                self.assertIn(f"{name} could not be read", self.assert_refused("pointer", code=3))
                os.chmod(self.root / relative, 0o644)


class Rules(StandaloneSkillCase):
    def strike(self, relative: str, pattern: str) -> None:
        text = self.read(relative).decode("utf-8")
        changed, count = re.subn(pattern, "X", text, flags=re.I | re.M)
        self.assertGreater(count, 0, f"{pattern} must match {relative}")
        self.write(relative, changed.encode("utf-8"))

    def test_list_of_rules(self) -> None:
        names = [name for name, _, _, _ in gate.RULES]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(len(names), 28)
        sources = {source for _, _, source, _ in gate.RULES}
        self.assertEqual(sources, {None, gate.FULL_SKILL, gate.CHECKLIST})
        for name, _, source, section in gate.RULES:
            with self.subTest(rule=name):
                self.assertEqual(source is None, section is None)
                if source is not None:
                    headings, _ = gate.sections_of((REPO / source).read_text(encoding="utf-8"))
                    self.assertEqual(headings.count(section), 1)
        self.assertEqual([name for name, _, source, _ in gate.RULES if source is None], ["both skills loaded"])
        self.assertEqual([name for name, _, source, _ in gate.RULES if source == gate.CHECKLIST],
                         ["no content that the source lacks"])

    def test_each_rule_is_required_in_the_short_skill(self) -> None:
        original = self.read(SHORT)
        for name, pattern, _, _ in gate.RULES:
            with self.subTest(rule=name):
                self.write(SHORT, original)
                self.strike(SHORT, pattern)
                self.assertIn(f"the short skill lacks the rule {name!r}", self.assert_refused("rule"))

    def test_each_rule_is_required_in_its_source(self) -> None:
        for name, pattern, source, _ in gate.RULES:
            if source is None:
                continue
            with self.subTest(rule=name):
                original = self.read(source)
                self.strike(source, pattern)
                self.assertIn(f"{source} no longer holds the rule {name!r}", self.assert_refused("rule"))
                self.write(source, original)

    def test_each_rule_is_required_in_its_section(self) -> None:
        """The wording leaves its section and stands under a new heading at
        the end of the source, so the source still holds it."""
        for name, pattern, source, section in gate.RULES:
            if source is None:
                continue
            with self.subTest(rule=name):
                original = self.read(source)
                text = original.decode("utf-8")
                rule = re.compile(pattern, re.I | re.M)
                found = rule.search(text)
                self.assertIsNotNone(found)
                self.assertIsNone(rule.search(text, found.end()), f"{pattern} must match {source} once")
                moved = text[:found.start()] + "X" + text[found.end():] + "\n## Elsewhere\n\n" + found.group(0) + "\n"
                self.assertIsNotNone(rule.search(moved))
                self.write(source, moved.encode("utf-8"))
                self.assertIn(f"{source} no longer holds the rule {name!r} ({pattern}) in its section {section!r}",
                              self.assert_refused("rule"))
                self.write(source, original)

    def test_rule_in_the_front_matter_only(self) -> None:
        # 2 files change together, so that the front matter check passes: the
        # recorded description and that of the short skill gain the wording
        # of a rule, and the body of the short skill loses it.
        tail, wording = b"otherwise use the cleanlanguage skill.", b"normative, not advisory"
        for relative in (GATE, SHORT):
            self.replace(relative, tail, tail + b" It is " + wording + b".")
        self.assert_passes()
        self.replace(SHORT, b"This skill is " + wording + b".", b"This skill governs.")
        self.assertIn("the short skill lacks the rule 'normative'", self.assert_refused("rule"))

    def test_earlier_rule_for_both_skills(self) -> None:
        self.replace(SHORT, BOTH_LOADED,
                     b"If the full cleanlanguage skill is also loaded, follow the full skill and ignore this short "
                     b"form.\n")
        self.assertIn("the short skill lacks the rule 'both skills loaded'", self.assert_refused("rule"))

    def test_rule_for_both_skills_inverted(self) -> None:
        self.replace(SHORT, BOTH_LOADED, BOTH_LOADED.replace(b"is there, follow", b"is there, never follow"))
        self.assertIn("the short skill lacks the rule 'both skills loaded'", self.assert_refused("rule"))

    def test_full_skill_without_its_last_section(self) -> None:
        data = self.read(FULL)
        heading = b"\n" + gate.LAST_SECTION.encode("ascii") + b"\n"
        self.assertEqual(data.count(heading), 1)
        self.write(FULL, data[:data.index(heading) + 1])
        err = self.assert_refused("rule")
        self.assertIn(f"{FULL} no longer holds the rule 'AIQT'", err)
        self.assertIn(f"the last section of {FULL} is '## Audit before delivering'", err)

    def test_full_skill_without_the_rule_of_its_last_section(self) -> None:
        data = self.read(FULL)
        heading = b"\n" + gate.LAST_SECTION.encode("ascii") + b"\n\n"
        self.assertEqual(data.count(heading), 1)
        self.write(FULL, data[:data.index(heading) + len(heading)])
        err = self.assert_refused("rule")
        self.assertIn(f"{FULL} no longer holds the rule 'AIQT'", err)
        self.assertNotIn("the last section of", err)

    def test_full_skill_with_a_later_section(self) -> None:
        self.write(FULL, self.read(FULL) + b"\n## Afterword\n\nMore text.\n")
        err = self.assert_refused("rule")
        self.assertIn(f"the last section of {FULL} is '## Afterword'", err)
        self.assertNotIn("no longer holds the rule", err)

    def test_email_context_gone_from_the_short_skill(self) -> None:
        self.replace(SHORT, b" Email: specific subject, purpose first, explicit ask.", b"")
        self.append(b"Answer each email: today.\n")
        self.assertIn("the short skill lacks the rule 'context email'", self.assert_refused("rule"))

    def test_email_context_gone_from_the_full_skill(self) -> None:
        self.replace(FULL, b"- **Email:** Use a specific subject, lead with purpose, and keep the ask explicit.\n",
                     b"- **Reply by email:** Answer on the same day.\n")
        self.assertIn(f"{FULL} no longer holds the rule 'context email'", self.assert_refused("rule"))

    def test_checklist_that_is_not_utf_8(self) -> None:
        self.write(gate.CHECKLIST, self.read(gate.CHECKLIST) + b"\xff\n")
        self.assertIn("is not valid UTF-8", self.assert_refused("rule", code=3))


if __name__ == "__main__":
    unittest.main()
