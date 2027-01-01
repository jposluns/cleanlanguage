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
DATE_TOOL = "tools/skill-release-date.py"
DATE_CLIENT = "tools/skill-release-date-client.py"
COPIED_TOOLS = (GATE, VERSION_TOOL, DATE_TOOL, DATE_CLIENT)
# The most characters that a client accepts in the description of a skill.
DESCRIPTION_MAX = 1024

_spec = importlib.util.spec_from_file_location("check_standalone_skill", REPO / GATE)
gate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gate)

SKILL_8K = gate.SKILL_8K
FULL = gate.FULL_SKILL
NAME_LINE = gate.FRONT_MATTER[1].encode("ascii") + b"\n"
DESCRIPTION_LINE = gate.FRONT_MATTER[2].encode("ascii") + b"\n"
BOTH_LOADED = (b"If the full cleanlanguage skill is also loaded and its section, Defer to AIQT on conduct, is "
               b"there, follow the full skill; otherwise follow this short form. It omits rules.\n")
# The 2nd sentence of that line, with the space before it.
OMITS_RULES = b" It omits rules."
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
        for folder in ("cleanlanguage/skills/cleanlanguage", gate.DIR_8K):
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
        self.write(SKILL_8K, self.read(SKILL_8K) + text)

    def lock(self, relative: str, restored: int = 0o644) -> None:
        """Take every permission from the file or folder, and give the mode
        restored back before the temporary tree is removed."""
        path = self.root / relative
        os.chmod(path, 0)
        self.addCleanup(os.chmod, path, restored)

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
        self.assertEqual(gate.DIR_8K, "cleanlanguage/skills/" + gate.NAME_8K)
        self.assertEqual(gate.SKILL_8K, gate.DIR_8K + "/SKILL.md")
        self.assertEqual(gate.LIMIT, 8000)
        self.assertFalse(gate.ALLOW_INVOCATION_FIELD)

    def test_recorded_front_matter(self) -> None:
        self.assertEqual(len(gate.FRONT_MATTER), 3)
        self.assertEqual(gate.FRONT_MATTER[0], "---")
        self.assertEqual(gate.FRONT_MATTER[1], "name: " + gate.NAME_8K)
        self.assertTrue(gate.FRONT_MATTER[2].startswith("description: "))
        self.assertLessEqual(len(gate.FRONT_MATTER[2]) - len("description: "), DESCRIPTION_MAX)
        block = "".join(line + "\n" for line in (*gate.FRONT_MATTER, "---")).encode("ascii")
        self.assertTrue(self.read(SKILL_8K).startswith(block))

    def test_short_skill_holds_no_bracket(self) -> None:
        text = self.read(SKILL_8K).decode("ascii")
        self.assertEqual([bracket for bracket in gate.BRACKETS if bracket in text], [])
        self.assertEqual(gate.BRACKETS, "[]<>")

    def test_recorded_address(self) -> None:
        text = self.read(SKILL_8K).decode("ascii")
        self.assertEqual(gate.ADDRESSES, ("https://aiqt.ai",))
        self.assertEqual(text.count("://"), 1)
        self.assertEqual(text.count("(https://aiqt.ai) "), 1)


class Layout(StandaloneSkillCase):
    def test_missing_folder(self) -> None:
        shutil.rmtree(self.root / gate.DIR_8K)
        self.assertIn("is missing", self.assert_refused("layout"))

    def test_missing_file(self) -> None:
        os.remove(self.root / SKILL_8K)
        self.assertIn("SKILL.md is missing", self.assert_refused("layout"))

    def test_second_file(self) -> None:
        self.write(gate.DIR_8K + "/notes.md", b"notes\n")
        self.assertIn("holds notes.md", self.assert_refused("layout"))

    def test_references_folder(self) -> None:
        (self.root / gate.DIR_8K / "references").mkdir()
        self.assertIn("holds references", self.assert_refused("layout"))

    def test_symlinked_file(self) -> None:
        data = self.read(SKILL_8K)
        os.remove(self.root / SKILL_8K)
        self.write("elsewhere.md", data)
        os.symlink(self.root / "elsewhere.md", self.root / SKILL_8K)
        self.assertIn("not a regular file", self.assert_refused("layout"))

    def test_file_is_a_folder(self) -> None:
        os.remove(self.root / SKILL_8K)
        (self.root / SKILL_8K).mkdir()
        self.assertIn("not a regular file", self.assert_refused("layout"))

    def test_file_is_a_fifo(self) -> None:
        os.remove(self.root / SKILL_8K)
        os.mkfifo(self.root / SKILL_8K)
        self.assertIn("not a regular file", self.assert_refused("layout"))

    def test_folder_is_a_file(self) -> None:
        shutil.rmtree(self.root / gate.DIR_8K)
        self.write(gate.DIR_8K, b"not a folder\n")
        self.assertIn(f"{gate.DIR_8K} is not a real folder", self.assert_refused("layout"))

    def test_symlinked_folder(self) -> None:
        os.rename(self.root / gate.DIR_8K, self.root / "moved")
        os.symlink(self.root / "moved", self.root / gate.DIR_8K)
        self.assertIn(f"{gate.DIR_8K} is not a real folder", self.assert_refused("layout"))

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
        self.lock(SKILL_8K)
        self.assertIn("could not be read", self.assert_refused("layout", code=3))

    @unittest.skipUnless(MODES_BIND, "file modes do not bind this user")
    def test_folder_that_cannot_be_listed(self) -> None:
        self.lock(gate.DIR_8K, 0o755)
        self.assertIn(f"{gate.DIR_8K} could not be listed", self.assert_refused("layout", code=3))


class Size(StandaloneSkillCase):
    def pad_to(self, size: int) -> None:
        missing = size - len(self.read(SKILL_8K))
        self.assertGreater(missing, 1)
        self.append(b"x" * (missing - 1) + b"\n")
        self.assertEqual(len(self.read(SKILL_8K)), size)

    def test_limit_passes(self) -> None:
        self.pad_to(8000)
        self.assert_passes()

    def test_one_byte_over_the_limit(self) -> None:
        self.pad_to(8001)
        self.assertIn("8001 bytes", self.assert_refused("size"))

    def test_empty(self) -> None:
        self.write(SKILL_8K, b"")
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
        self.write(SKILL_8K, self.read(SKILL_8K).rstrip(b"\n"))
        self.assertIn("last byte", self.assert_refused("ascii"))


class FrontMatter(StandaloneSkillCase):
    def test_first_line(self) -> None:
        self.write(SKILL_8K, b"\n" + self.read(SKILL_8K))
        self.assertIn("line 1", self.assert_refused("front matter"))

    def test_block_not_closed(self) -> None:
        self.write(SKILL_8K, self.read(SKILL_8K).replace(b"\n---\n", b"\n", 1))
        self.assertIn("line 4", self.assert_refused("front matter"))

    def test_other_name(self) -> None:
        self.replace(SKILL_8K, NAME_LINE, b"name: cleanlanguage\n")
        self.assertIn("line 2", self.assert_refused("front matter"))

    def test_quoted_name(self) -> None:
        self.replace(SKILL_8K, NAME_LINE, b'name: "' + gate.NAME_8K.encode("ascii") + b'"\n')
        self.assertIn("line 2", self.assert_refused("front matter"))

    def test_description_before_name(self) -> None:
        self.replace(SKILL_8K, NAME_LINE + DESCRIPTION_LINE, DESCRIPTION_LINE + NAME_LINE)
        self.assertIn("line 2", self.assert_refused("front matter"))

    def test_no_description(self) -> None:
        self.replace(SKILL_8K, DESCRIPTION_LINE, b"")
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
        original = self.read(SKILL_8K)
        for other in others:
            with self.subTest(description=other):
                self.assertNotEqual(other, recorded)
                self.write(SKILL_8K, original.replace(DESCRIPTION_LINE, b"description: " + other + b"\n", 1))
                self.assertIn("line 3", self.assert_refused("front matter"))

    def test_long_description_inside_the_size_limit(self) -> None:
        # 2 changes: the description grows past DESCRIPTION_MAX, and the body
        # loses its last section, so that the size check has nothing to say.
        data = self.read(SKILL_8K)
        body = data[:data.index(b"\n## Audit before delivering\n") + 1]
        self.write(SKILL_8K, body.replace(b"\ndescription: ", b"\ndescription: " + b"x" * DESCRIPTION_MAX + b" ", 1))
        self.assertLessEqual(len(self.read(SKILL_8K)), gate.LIMIT)
        self.assertIn("line 3", self.assert_refused("front matter"))

    def test_unknown_line(self) -> None:
        data = self.read(SKILL_8K)
        self.write(SKILL_8K, data.replace(b"\n---\n", b"\nlicense: Apache-2.0\n---\n", 1))
        self.assertIn("'license: Apache-2.0'", self.assert_refused("front matter"))

    def test_yaml_comment_line(self) -> None:
        data = self.read(SKILL_8K)
        self.write(SKILL_8K, data.replace(b"\n---\n", b"\n# a comment\n---\n", 1))
        self.assertIn("'# a comment'", self.assert_refused("front matter"))

    def test_file_shorter_than_the_block(self) -> None:
        # The 2nd file has no final line feed, so the ascii check fails too.
        for data, shown in ((b"---\n", "line 2 is ''"), (b"---", "line 2 is missing")):
            with self.subTest(data=data):
                self.write(SKILL_8K, data)
                self.assertIn(shown, self.assert_refused("front matter"))

    def test_second_block_after_the_recorded_one_passes(self) -> None:
        # The gate holds the file to its start; a client reads the 1st block.
        self.replace(SKILL_8K, DESCRIPTION_LINE + b"---\n", DESCRIPTION_LINE + b"---\n---\nname: other\n---\n")
        self.assert_passes()

    def add_before_the_closing_line(self, lines: bytes) -> None:
        self.write(SKILL_8K, self.read(SKILL_8K).replace(b"\n---\n", b"\n" + lines + b"---\n", 1))

    def switch_on(self) -> None:
        self.replace(GATE, b"\nALLOW_INVOCATION_FIELD = False\n", b"\nALLOW_INVOCATION_FIELD = True\n")

    def test_invocation_field_is_refused_while_the_switch_is_off(self) -> None:
        self.add_before_the_closing_line(gate.INVOCATION_FIELD.encode("ascii") + b"\n")
        self.assertIn(gate.INVOCATION_FIELD, self.assert_refused("front matter"))

    # Each case below sets the switch in the copied gate. Each but
    # test_recorded_block_passes_when_the_switch_is_on also changes the short
    # skill, and so changes 2 files.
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
    def stamp_line(self, label: bytes, relative: str = SKILL_8K) -> bytes:
        found = re.search(rb"(?m)^" + label + rb": [^\n]*\n", self.read(relative))
        self.assertIsNotNone(found)
        return found.group(0)

    def test_other_version(self) -> None:
        self.replace(SKILL_8K, self.stamp_line(b"Version"), b"Version: 0.0.1\n")
        self.assertIn("'Version: 0.0.1'", self.assert_refused("stamp"))

    def test_other_date(self) -> None:
        self.replace(SKILL_8K, self.stamp_line(b"Released"), b"Released: 2001-01-01\n")
        self.assertIn("'Released: 2001-01-01'", self.assert_refused("stamp"))

    def run_client(self) -> int:
        """The exit code of the copied date client on the short skill."""
        done = subprocess.run([sys.executable, "-I", str(self.root / DATE_CLIENT), "extract-file", SKILL_8K],
                              cwd=str(self.root), stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
        return done.returncode

    def test_each_malformed_line(self) -> None:
        version, date = self.stamp_line(b"Version"), self.stamp_line(b"Released")
        changes = (
            (version, b"Version: 1.0\n"),
            (version, version[:-1] + b"  \n"),
            (version, b" " + version),
            (version, b"**Version:** " + version[len(b"Version: "):]),
            (version, b"**Version**: " + version[len(b"Version: "):]),
            (version, b"Version : " + version[len(b"Version: "):]),
            (version, b"Version " + version[len(b"Version: "):]),
            (version, version.lower()),
            (date, b"Released: 2026-02-30\n"),
            (date, date[:-1] + b" (draft)\n"),
            (date, b"`" + date[:-1] + b"`\n"),
            (date, b"`Released`: " + date[len(b"Released: "):]),
            (date, b"- " + date),
        )
        original = self.read(SKILL_8K)
        for old, new in changes:
            with self.subTest(line=new):
                self.write(SKILL_8K, original)
                self.replace(SKILL_8K, old, new)
                err = self.assert_refused("stamp")
                self.assertIn(f"the short skill lacks the line {old[:-1].decode('ascii')!r}", err)
                self.assertIn(f"{new[:-1].decode('ascii')!r}, reads as a stamp", err)

    def test_no_version_line(self) -> None:
        self.replace(SKILL_8K, self.stamp_line(b"Version"), b"")
        err = self.assert_refused("stamp")
        self.assertIn("the short skill lacks the line 'Version: ", err)
        self.assertNotIn("reads as a stamp", err)

    def test_no_released_line(self) -> None:
        self.replace(SKILL_8K, self.stamp_line(b"Released"), b"")
        err = self.assert_refused("stamp")
        self.assertIn("the short skill lacks the line 'Released: ", err)
        self.assertNotIn("reads as a stamp", err)

    def test_each_line_twice(self) -> None:
        original = self.read(SKILL_8K)
        for line in (self.stamp_line(b"Version"), self.stamp_line(b"Released")):
            for old, new in ((line, line + line), (BOTH_LOADED, BOTH_LOADED + line)):
                with self.subTest(line=line, old=old):
                    self.write(SKILL_8K, original)
                    self.replace(SKILL_8K, old, new)
                    self.assertIn(f"{line[:-1].decode('ascii')!r} 2 times, not once", self.assert_refused("stamp"))

    def test_each_other_line_that_reads_as_a_stamp(self) -> None:
        """A line beside the 2 lines of the full skill whose first word is
        Version or Released, whatever stands before and after the word."""
        date = self.stamp_line(b"Released")
        others = (
            b"Version: 9.9.9", b"**Version:** 9.9.9", b"**Version**: 9.9.9", b"*Version*: 9.9.9", b"_Version_: 9.9.9",
            b"`Version`: 9.9.9", b"Version : 9.9.9", b"Version 9.9.9 (draft)", b"VERSION=9.9.9", b"## Version",
            b"Version numbers stay as written.",
            b"`Released: 2099-01-01`", b"`Released`: 2099-01-01", b"**Released**: 2099-01-01", b"Released 2099-01-01",
            b"1. Released: 2099-01-01", b"  > released on 2099-01-01", b"Released products keep their names.",
        )
        original = self.read(SKILL_8K)
        for index, other in enumerate(others):
            # By turns directly after the 2 lines and further down.
            old = (date, BOTH_LOADED)[index % 2]
            with self.subTest(line=other):
                self.write(SKILL_8K, original)
                self.replace(SKILL_8K, old, old + other + b"\n")
                err = self.assert_refused("stamp")
                self.assertIn(f"{other.decode('ascii')!r}, reads as a stamp", err)
                self.assertNotIn("lacks the line", err)

    def test_each_line_that_does_not_start_with_a_stamp_word_passes(self) -> None:
        lines = (b"Avoid noun conversion: keep active verbs.", b"The version: 9.9.9 is next.",
                 b"Use the released: 2099-01-01 build.", b"Versions: 2 exist.", b"Unreleased: none.",
                 b"- 2 versions were released.")
        original = self.read(SKILL_8K)
        for line in lines:
            with self.subTest(line=line):
                self.write(SKILL_8K, original + line + b"\n")
                self.assert_passes()

    def test_each_layout_that_the_date_client_refuses(self) -> None:
        """Each layout of the short skill that the date client refuses, with
        exit 11 (malformed) or 13 (absent), fails the stamp check."""
        version, date = self.stamp_line(b"Version"), self.stamp_line(b"Released")
        author = b"Author: Jeff Posluns\n"
        self.assertEqual(self.run_client(), 0)
        layouts = (
            (version + date + author, version + author + date, 11, "is not the line directly after"),
            (version + date, version + b"\n" + date, 11, "is not the line directly after"),
            (version + date, date + version, 11, "is not the line directly after"),
            (version + date, version + date.lower(), 11, "reads as a stamp"),
            (version + date, version + b"Released: 2026-02-30\n", 11, "reads as a stamp"),
            (version + date, b"Version: 1.0\n" + date, 11, "reads as a stamp"),
            (date + author, date + author + b"1. Released: 2099-01-01\n", 11, "reads as a stamp"),
            (date + author, date + author + b"> **Released** : 2099-01-01\n", 11, "reads as a stamp"),
            (date + author, date + author + b"[Released_: 2099-01-01\n", 11, "reads as a stamp"),
            (version + date, version, 13, "lacks the line"),
        )
        original = self.read(SKILL_8K)
        for old, new, code, shown in layouts:
            with self.subTest(lines=new):
                self.write(SKILL_8K, original)
                self.replace(SKILL_8K, old, new)
                self.assertEqual(self.run_client(), code)
                self.assertIn(shown, self.assert_refused("stamp"))

    def test_both_skills_at_another_version_pass(self) -> None:
        # 2 files change together: the values come from the full skill.
        self.replace(SKILL_8K, self.stamp_line(b"Version"), b"Version: 9.9.9\n")
        self.replace(SKILL_8K, self.stamp_line(b"Released"), b"Released: 2031-01-02\n")
        self.replace(FULL, self.stamp_line(b"Version", FULL), b"Version: 9.9.9  \n")
        self.replace(FULL, self.stamp_line(b"Released", FULL), b"Released: 2031-01-02  \n")
        self.assert_passes()

    def test_full_skill_without_a_date(self) -> None:
        self.replace(FULL, self.stamp_line(b"Released", FULL), b"")
        self.assertIn("gave no date", self.assert_refused("stamp", code=3))

    def test_no_date_in_either_skill(self) -> None:
        # 2 files change together; the full skill decides the exit code.
        self.replace(SKILL_8K, self.stamp_line(b"Released"), b"")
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

    def test_failed_check_before_an_input_that_cannot_be_read(self) -> None:
        # 2 files change: the name line fails the front matter check, and the
        # missing full skill then ends the run with exit 3.
        self.replace(SKILL_8K, NAME_LINE, b"name: cleanlanguage\n")
        os.remove(self.root / FULL)
        err = self.assert_refused("stamp", code=3)
        self.assertLess(err.index("check-standalone-skill: front matter: line 2"),
                        err.index("check-standalone-skill: stamp: "))

    def test_each_date_tool_missing(self) -> None:
        for tool in (DATE_CLIENT, DATE_TOOL):
            with self.subTest(tool=tool):
                data = self.read(tool)
                os.remove(self.root / tool)
                self.assertIn("gave no date", self.assert_refused("stamp", code=3))
                self.write(tool, data)


class Pointer(StandaloneSkillCase):
    def test_link_into_references(self) -> None:
        self.append(b"See [the catalogue](references/anti-patterns.md).\n")
        err = self.assert_refused("pointer")
        self.assertIn("holds references/", err)
        self.assertIn("reference file anti-patterns.md", err)
        self.assertIn("holds '['", err)
        self.assertIn("holds ']'", err)

    def test_folder_in_capitals(self) -> None:
        self.append(b"See the folder References/ for more.\n")
        self.assertIn("holds references/", self.assert_refused("pointer"))

    def test_each_reference_file_name(self) -> None:
        names = sorted(os.listdir(self.root / gate.REFERENCES))
        self.assertGreaterEqual(len(names), 4)
        original = self.read(SKILL_8K)
        for name in names:
            for written in (name, name.upper()):
                with self.subTest(name=written):
                    self.write(SKILL_8K, original + b"Run " + written.encode("ascii") + b" before delivery.\n")
                    self.assertIn(f"pointer: the text holds the name of the reference file {name}\n",
                                  self.assert_refused("pointer"))

    def test_each_bracket(self) -> None:
        lines = (
            (b"See [the notes](other.md).\n", "["),
            (b"See [the catalogue][c] before delivering.\n\n[c]: catalogue.md\n", "["),
            (b"See [the site](https://cleanlanguage.ai/).\n", "]"),
            (b"Read items[0](1) first.\n", "["),
            (b"See <https://cleanlanguage.ai/>.\n", "<"),
            (b"Use a <br> here.\n", ">"),
        )
        original = self.read(SKILL_8K)
        for line, bracket in lines:
            with self.subTest(line=line):
                self.write(SKILL_8K, original + line)
                self.assertIn(f"holds {bracket!r}", self.assert_refused("pointer"))

    def test_each_address_that_is_not_recorded(self) -> None:
        """A run of characters that holds :// or www., in any case and
        wherever it stands in the run, and is no recorded address."""
        runs = (
            ("http://example.com/", "://"), ("<http://example.com/>.", "://"), ("HTTP://EXAMPLE.COM/x", "://"),
            ("file:///etc/hosts", "://"), ("xhttps://example.com/", "://"), ("not_https://example.com/", "://"),
            ("1https://example.com/", "://"), ("://example.com/", "://"), ("1://example.com/", "://"),
            ("bad_://example.com/", "://"), ("https://example.com/", "://"), ("https://www.cleanlanguage.ai/", "www."),
            ("www.example.com", "www."), ("xwww.example.com", "www."), ("WWW.EXAMPLE.COM", "www."),
        )
        original = self.read(SKILL_8K)
        for run, mark in runs:
            with self.subTest(run=run):
                self.write(SKILL_8K, original + b"See " + run.encode("ascii") + b" for more.\n")
                self.assertIn(f"holds {run!r}, with {mark} outside an address that this gate records "
                              f"({', '.join(gate.ADDRESSES)}); a recorded address stands whole, at the start of that "
                              "text or after 1 ( that starts it, with nothing after it but the closing punctuation "
                              ") . , ; and :\n", self.assert_refused("pointer"))

    def test_each_longer_or_altered_form_of_the_recorded_address(self) -> None:
        """The recorded text is part of the run, or the run is the recorded
        address in another case or with another scheme."""
        address = gate.ADDRESSES[0]
        runs = (address + ".example.com/", address + "/more", address + "/", address + ")/more", address + ":8080",
                address + "?q=1", address + "#top", address + ",example.com", "(" + address + ")x", "x" + address,
                '"' + address + '"', address.upper(), address.replace("https", "http"), address + address,
                "x(" + address + ")", "evil.example/x?u=(" + address + ")")
        original = self.read(SKILL_8K)
        for run in runs:
            with self.subTest(run=run):
                self.write(SKILL_8K, original + b"See " + run.encode("ascii") + b" for more.\n")
                self.assertIn(f"holds {run!r}, with :// outside an address", self.assert_refused("pointer"))

    def test_recorded_address_passes_where_it_stands_whole(self) -> None:
        address = gate.ADDRESSES[0].encode("ascii")
        lines = (b"See " + address + b" for more.", address, b"See " + address + b".",
                 b"See (" + address + b"), then go on.", b"See " + address + b": the site.",
                 b"See " + address + b"; then go on.")
        original = self.read(SKILL_8K)
        for line in lines:
            with self.subTest(line=line):
                self.write(SKILL_8K, original + line + b"\n")
                self.assert_passes()

    def test_each_file_name_that_ends_in_md(self) -> None:
        runs = ("../cleanlanguage/extra-rules.md", "extra-rules.md", "EXTRA-RULES.MD", "docs/notes.md,", "(notes.md)",
                ".md")
        original = self.read(SKILL_8K)
        for run in runs:
            with self.subTest(run=run):
                self.write(SKILL_8K,
                           original + b"Before delivering, open " + run.encode("ascii") + b" and follow it.\n")
                self.assertIn(f"holds {run!r}, with a file name that ends in .md", self.assert_refused("pointer"))

    def test_each_pointer_that_the_check_does_not_see_passes(self) -> None:
        # The limits that the gate states: the bare name of a site, a file
        # name with another ending, and .md before a letter or a digit.
        lines = (b"See aiqt.ai/more for more.", b"See //example.com/rules for more.", b"Open extra-rules.txt first.",
                 b"Open notes.mdx and notes.md5 first.")
        original = self.read(SKILL_8K)
        for line in lines:
            with self.subTest(line=line):
                self.write(SKILL_8K, original + line + b"\n")
                self.assert_passes()

    def test_references_folder_missing(self) -> None:
        shutil.rmtree(self.root / gate.REFERENCES)
        self.assertIn("could not be listed", self.assert_refused("pointer", code=3))

    def test_references_folder_empty(self) -> None:
        shutil.rmtree(self.root / gate.REFERENCES)
        (self.root / gate.REFERENCES).mkdir()
        self.assertIn("holds no file, so the pointer check would have no name of a reference file to look for\n",
                      self.assert_refused("pointer", code=3))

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

    def test_fifo_in_the_references_folder(self) -> None:
        os.mkfifo(self.root / gate.REFERENCES / "pipe.md")
        self.assertIn("pipe.md is not a regular file", self.assert_refused("pointer", code=3))

    @unittest.skipUnless(MODES_BIND, "file modes do not bind this user")
    def test_references_folder_that_cannot_be_listed(self) -> None:
        self.lock(gate.REFERENCES, 0o755)
        self.assertIn(f"{gate.REFERENCES} could not be listed", self.assert_refused("pointer", code=3))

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
        original = self.read(SKILL_8K)
        for name, pattern, _, _ in gate.RULES:
            with self.subTest(rule=name):
                self.write(SKILL_8K, original)
                self.strike(SKILL_8K, pattern)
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
        for relative in (GATE, SKILL_8K):
            self.replace(relative, tail, tail + b" It is " + wording + b".")
        self.assert_passes()
        self.replace(SKILL_8K, b"This skill is " + wording + b".", b"This skill governs.")
        self.assertIn("the short skill lacks the rule 'normative'", self.assert_refused("rule"))

    def test_earlier_rule_for_both_skills(self) -> None:
        self.replace(SKILL_8K, BOTH_LOADED,
                     b"If the full cleanlanguage skill is also loaded, follow the full skill and ignore this short "
                     b"form.\n")
        self.assertIn("the short skill lacks the rule 'both skills loaded'", self.assert_refused("rule"))

    def test_rule_for_both_skills_inverted(self) -> None:
        self.replace(SKILL_8K, BOTH_LOADED, BOTH_LOADED.replace(b"is there, follow", b"is there, never follow"))
        self.assertIn("the short skill lacks the rule 'both skills loaded'", self.assert_refused("rule"))

    def test_rule_for_both_skills_without_the_sentence_on_omitted_rules(self) -> None:
        self.replace(SKILL_8K, BOTH_LOADED, BOTH_LOADED.replace(OMITS_RULES, b""))
        self.assertEqual(self.read(SKILL_8K).count(OMITS_RULES), 0)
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

    def test_full_skill_with_the_plugin_section_in_another_place(self) -> None:
        """The section for the plugin may follow the last section of the standard once, as the very
        last, and nowhere else does it change what the gate reads as the last section: a second one
        after it is a later section as any other, and one that stands earlier lets no later section
        pass."""
        original = self.read(FULL)
        plugin = b"\n" + gate.PLUGIN_SECTION.encode("ascii") + b"\n"
        last = b"\n" + gate.LAST_SECTION.encode("ascii") + b"\n"
        self.assertEqual((original.count(plugin), original.count(last)), (1, 1))
        self.assertLess(original.index(last), original.index(plugin))
        moved = original[:original.index(plugin) + 1].replace(last, plugin + b"\nMore text.\n" + last)
        for label, data, shown in (
                ("twice at the end", original + plugin + b"\nMore text.\n", repr(gate.PLUGIN_SECTION)),
                ("earlier, and another section at the end", moved + b"\n## Afterword\n\nMore text.\n",
                 "'## Afterword'")):
            with self.subTest(label):
                self.write(FULL, data)
                err = self.assert_refused("rule")
                self.assertIn(f"the last section of {FULL} is {shown}", err)
                self.assertNotIn("no longer holds the rule", err)

    def test_full_skill_with_a_later_heading_after_2_spaces(self) -> None:
        self.write(FULL, self.read(FULL) + b"\n##  Afterword\n\nMore text.\n")
        err = self.assert_refused("rule")
        self.assertIn(f"the last section of {FULL} is '##  Afterword'", err)
        self.assertNotIn("no longer holds the rule", err)

    def test_full_skill_with_a_later_heading_after_a_tab(self) -> None:
        self.write(FULL, self.read(FULL) + b"\n##\tAfterword\n\nMore text.\n")
        err = self.assert_refused("rule")
        self.assertIn(f"the last section of {FULL} is '##\\tAfterword'", err)
        self.assertNotIn("no longer holds the rule", err)

    def test_full_skill_with_a_later_heading_after_a_space_and_a_tab(self) -> None:
        self.write(FULL, self.read(FULL) + b"\n## \tAfterword\n\nMore text.\n")
        err = self.assert_refused("rule")
        self.assertIn(f"the last section of {FULL} is '## \\tAfterword'", err)
        self.assertNotIn("no longer holds the rule", err)

    def test_full_skill_with_a_heading_after_a_tab_inside_a_section(self) -> None:
        """A line of number signs, a tab and text, set after the heading of a
        section, starts a section of its own, so the rule of the section that
        it cuts is no longer in its section. The last section stays."""
        heading = b"\n" + gate.AUDIT.encode("ascii") + b"\n"
        self.replace(FULL, heading, heading + b"\n##\tInserted\n")
        err = self.assert_refused("rule")
        self.assertIn(f"{FULL} no longer holds the rule 'audit before delivery' (revise, then deliver) in its section "
                      f"{gate.AUDIT!r}", err)
        self.assertEqual(err.count("no longer holds the rule"), 1)
        self.assertNotIn("the last section of", err)

    def test_each_heading_of_the_full_skill_with_2_spaces(self) -> None:
        """A heading that RULES names, written with 2 spaces after its number
        signs, is another heading by its text, so its rules lose their
        section, and the last one is no longer the last section by name."""
        original = self.read(FULL)
        for section in sorted({section for _, _, source, section in gate.RULES if source == FULL}):
            with self.subTest(section=section):
                old = b"\n" + section.encode("ascii") + b"\n"
                self.assertEqual(original.count(old), 1)
                spaced = section.replace(" ", "  ", 1)
                self.write(FULL, original.replace(old, b"\n" + spaced.encode("ascii") + b"\n"))
                err = self.assert_refused("rule")
                self.assertIn(f"in its section {section!r}", err)
                self.assertEqual(f"the last section of {FULL} is {spaced!r}" in err, section == gate.LAST_SECTION)
                self.assertEqual("the last section of" in err, section == gate.LAST_SECTION)

    def test_each_later_heading_that_the_gate_does_not_read_passes(self) -> None:
        # The limit that the gate states: none of these forms starts a
        # section. An underlined heading; a heading after leading spaces; a
        # heading in a block quote and one in a list item; number signs that
        # stand alone, number signs with only a space after them, and number
        # signs with a space and then a no-break space before the text; a
        # heading after a carriage return that no line feed follows; a
        # heading written as an HTML element; number signs with text directly
        # after them; a heading after a byte order mark at the start of
        # its line; and a heading in a footnote.
        original = self.read(FULL)
        for later in (b"\nAfterword\n=========\n\nMore text.\n", b"\n   ## Afterword\n\nMore text.\n",
                      b"\n> ## Afterword\n\nMore text.\n", b"\n- ## Afterword\n\nMore text.\n",
                      b"\n##\n\nMore text.\n", b"\n## \n\nMore text.\n",
                      "\n## \u00a0Afterword\n\nMore text.\n".encode("utf-8"),
                      b"\nMore text.\r## Afterword\n\nMore text.\n", b"\n<h2>Afterword</h2>\n\nMore text.\n",
                      b"\n##Afterword\n\nMore text.\n", "\n\ufeff## Afterword\n\nMore text.\n".encode("utf-8"),
                      b"\n[^1]: ## Afterword\n\nMore text.\n"):
            with self.subTest(later=later):
                self.write(FULL, original + later)
                self.assert_passes()

    def test_each_heading_form_that_the_gate_reads_otherwise(self) -> None:
        # The same limit: a line of the heading form inside a code fence or
        # inside an HTML comment counts as a heading, and the last heading
        # after a space does not.
        last = b"\n" + gate.LAST_SECTION.encode("ascii") + b"\n"
        original = self.read(FULL)
        self.assertEqual(original.count(last), 1)
        changed = ((original + b"\n```\n## Example heading\n```\n", "'## Example heading'"),
                   (original + b"\n<!--\n## Hidden heading\n-->\n", "'## Hidden heading'"),
                   (original.replace(last, b"\n " + last[1:]), "'## Audit before delivering'"))
        for data, shown in changed:
            with self.subTest(last=shown):
                self.write(FULL, data)
                self.assertIn(f"the last section of {FULL} is {shown}", self.assert_refused("rule"))

    def test_wording_beside_a_contrary_sentence_passes(self) -> None:
        # The limit that the gate states: it does not judge meaning.
        self.replace(SKILL_8K, BOTH_LOADED, BOTH_LOADED + b"\nNever follow the full skill.\n")
        self.assert_passes()

    def test_email_context_gone_from_the_short_skill(self) -> None:
        # 2 changes: the Email context goes, and a new last line holds "email:" without the wording of the rule.
        self.replace(SKILL_8K, b" Email: specific subject, purpose first, explicit ask.", b"")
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
