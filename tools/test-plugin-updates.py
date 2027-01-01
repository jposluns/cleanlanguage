#!/usr/bin/env python3
"""Tests of the plugin's option on automatic updates: where its files may be.

The Claude Code plugin holds 1 folder with programs, cleanlanguage/updates/.
tools/plugin-updates.sha256, the table, is the 1 place that names the files of
that folder and records the sha256 of each. The full skill holds 1 section
that points to the folder, under the heading line LEFT_OUT_HEADING of
tools/build-portable-text.py. These tests hold 4 things:

  CheckTest     tools/check-plugin-updates.py passes on this repository, and in
                a throwaway copy it fails when 1 byte of a file of the table
                changes, when such a file is missing, when a further entry
                lies in cleanlanguage/updates/, a name that starts with a
                dot included, and when a program lies anywhere else under
                cleanlanguage/, by each ending of ENDINGS; a table that
                breaks its form is unreadable (exit 3).
  SectionTest   SKILL.md holds the section once, as its last section;
                tools/build-portable-text.py leaves it out, to the next
                heading of level 1 or 2 outside a code fence of backticks or
                tildes, and stops when its heading line is missing, stands
                twice or stands in a code fence, and when a line of a text to
                write is the heading in another form; a sentence with the
                words of the heading among others does not stop it; and no
                text for a chat assistant (CHAT_TEXTS) holds a line that is
                the heading or RUN words in a row of the section.
  PackagerTest  tools/release-package.sh, run in a repository that the test
                plants in a throwaway folder, builds a skill zip and a flat
                zip with the section and without a file of the table or any
                program, and a plugin zip with each file of the table; it
                refuses a tree in which a file of the table has another
                byte, is missing or has git mode 100755, in which a further
                file lies in cleanlanguage/updates/ or a program lies
                elsewhere under cleanlanguage/, and each table that the
                check refuses, from 1 list of such tables; no git setting,
                no attributes file and no template of the host reaches the
                planted repository; a clone of it
                that turns line ends on checkout, with the .gitattributes
                of this checkout, holds the table and each of its files
                byte for byte; and with the
                lines reverted that keep the files out of the skill zip and
                the flat zip, or that put them in the plugin zip, its checks
                of the built archives refuse the build, the check for a
                program for each of its 3 endings alone.
  SwapTest      new files are new files and new lines of the table, and
                nothing else: in a throwaway copy with made-up bytes for
                each file of the table and 2 made-up further files, a table
                that names all of them makes the check pass and the packager
                build, the plugin zip holding each of them and the skill zip
                none.

NAMES holds the 4 names that the table must name, 1 text and 3 programs, so a
line that leaves the table together with its file fails here; every other
case reads the names from the table. No case holds words of the section or of
a public page. The programs of the folder are never run and never imported
here.

What these tests do not show. They do not judge what the files say or do.
SectionTest reads the texts that CHAT_TEXTS lists and no other, and sees a
run of RUN words only where the words stand in a row, so a sentence in other
words, in another language or with other words between its words is not
seen. PackagerTest builds in a planted repository of 1 commit, made from the
files of this checkout as they are on disk; tools/test-release-package-dist.py
holds the cases of the packager on a clone of the checkout's HEAD.

Needs git, bash, zip, unzip, sha256sum, GNU coreutils and PyYAML, as the
packager does. Run on Linux only.

Usage: python3 -I tools/test-plugin-updates.py
"""

from __future__ import annotations

import hashlib
import html
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
TABLE = "tools/plugin-updates.sha256"
UPDATES = "cleanlanguage/updates"
# The files that the table must name, in its order: the text that an assistant reads and the 3 programs
# beside it, 1 for each kind of computer. The plugin zip holds all 4; the skill zip and the flat zip hold none.
NAMES = ("auto-update.md", "auto_update.ps1", "auto_update.py", "auto_update.sh")
PROGRAMS = tuple(name for name in NAMES if not name.endswith(".md"))
# The endings by which the check reads a file as a program, its PROGRAM_ENDINGS. A case plants a file of
# each, so an ending that leaves the list of the check fails here.
ENDINGS = (".py", ".pyc", ".pyw", ".sh", ".bash", ".zsh", ".ps1", ".psm1", ".bat", ".cmd", ".js", ".mjs", ".cjs",
           ".ts", ".rb", ".pl", ".php", ".lua", ".vbs", ".exe", ".dll", ".so", ".dylib", ".jar", ".wasm")
SKILL ="cleanlanguage/skills/cleanlanguage/SKILL.md"
CHECK = "tools/check-plugin-updates.py"
BUILDER = "tools/build-portable-text.py"
PACKAGER = "tools/release-package.sh"
# What the packager reads beside the tree under cleanlanguage/.
PLANTED = ("LICENSE", "NOTICE.md", ".claude-plugin/marketplace.json", TABLE, PACKAGER,
           "tools/skill-release-date.py", "tools/skill-release-date-client.py")
# The texts for a chat assistant, and the page that shows the first of them.
CHAT_TEXTS = (
    "site/downloads/cleanlanguage-instructions.md",
    "site/downloads/cleanlanguage-instructions-29k.md",
    "site/downloads/cleanlanguage-instructions-11k.md",
    "site/downloads/cleanlanguage-instructions-8k.md",
    "site/for-ai/index.html",
    "cleanlanguage/skills/cleanlanguage-8k/SKILL.md",
)
RENDERINGS = ("cleanlanguage-instructions.md", "cleanlanguage-instructions-29k.md")
# The number of words in a row of the section that no text of CHAT_TEXTS may hold.
RUN = 6
BUILD_TIMEOUT = 300
SHELL_VARIABLES = ("BASHOPTS", "SHELLOPTS", "GLOBIGNORE", "BASH_ENV", "CDPATH")
# Lines of the packager that a case reverts, each of which it must hold exactly once.
REMOVAL = ('for updates_path in "${updates_paths[@]}"; do\n'
           '  rm "${work}/src/${updates_path}"\n'
           'done\n'
           'rmdir "${work}/src/cleanlanguage/updates"\n')
FILTER = "      | grep -Fvx -f <(printf '%s\\n' \"${updates_paths[@]}\") \\\n"
SKILL_FOLDER_PROOF = "if grep -q '^cleanlanguage/updates/' <<< \"${actual}\"; then\n"
SKILL_ENDING_PROOF = 'if grep -Eiq "${program_ending}" <<< "${actual}"; then\n'
FLAT_FOLDER_PROOF = "  if grep -q '^updates/' <<< \"${flat_actual}\"; then\n"
PLUGIN_EXTRACT = 'git archive --format=tar HEAD cleanlanguage | tar -xf - -C "${work}/plugin"\n'
PLUGIN_EXPECTED = 'plugin_expected="$(printf \'%s\\n\' "${files}" | LC_ALL=C sort)"\n'
LATCH = re.compile(r'^first_flat_version="(.*)"$', re.M)


def load(rel: str, name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def table_rows(root: Path) -> list:
    """The lines of the table of root as (digest, name)."""
    rows = []
    for line in (root / TABLE).read_text(encoding="ascii").splitlines():
        digest, name = line.split("  ")
        rows.append((digest, name))
    return rows


def write_table(root: Path, files: dict) -> None:
    """Write the table of root for files, a map from each bare name to its bytes."""
    lines = ["%s  %s\n" % (hashlib.sha256(files[name]).hexdigest(), name)
             for name in sorted(files, key=lambda name: name.encode("ascii"))]
    (root / TABLE).write_bytes("".join(lines).encode("ascii"))


def table_faults(good: bytes) -> dict:
    """Each table that breaks its form, by a label: its bytes, made from good, the table as it should be,
    then a part of what the check says of it, then the start of what the packager says of it. The check
    and the packager read the table by 1 rule, so CheckTest and PackagerTest each try every row."""
    first = good.split(b"\n")[0]
    none = "%s names no file at HEAD" % TABLE
    row = "a line of %s at HEAD is not 64 lower-case hexadecimal digits, 2 blanks and a bare file name" % TABLE
    end = "%s at HEAD does not end with exactly 1 line feed after its last line" % TABLE
    order = "does not name each file once, in byte order"
    return {
        "empty": (b"", "is empty", none),
        "a line feed alone": (b"\n", "line 1 is not", none),
        "no last line feed": (good[:-1], "does not end with a line feed", end),
        "an empty line at the end": (good + b"\n", "line %d is not" % (good.count(b"\n") + 1), end),
        "2 empty lines at the end": (good + b"\n\n", "line %d is not" % (good.count(b"\n") + 1), end),
        "an empty line in the middle": (good.replace(b"\n", b"\n\n", 1), "line 2 is not", row),
        "1 blank": (good.replace(b"  ", b" ", 1), "line 1 is not", row),
        "upper case": (good[:64].upper() + good[64:], "line 1 is not", row),
        "63 digits": (good[1:], "line 1 is not", row),
        "a star": (good.replace(b"  ", b" *", 1), "line 1 is not", row),
        "a folder in the name": (good.replace(b"  ", b"  ../", 1), "line 1 is not", row),
        "a dot first": (good.replace(b"  ", b"  .", 1), "line 1 is not", row),
        "a carriage return": (good.replace(b"\n", b"\r\n"), "line 1 is not", row),
        "a name twice": (good + first + b"\n", order,
                         "%s at HEAD names %s more than once" % (TABLE, first.split(b"  ")[1].decode("ascii"))),
        "another order": (b"\n".join(reversed(good.split(b"\n")[:-1])) + b"\n", order,
                          "%s at HEAD does not name its files in byte order" % TABLE),
        "a byte outside ASCII": (good.replace(b"  ", b"  \xc3\xa9", 1), "holds a byte outside ASCII", row),
    }


def run(command: list, cwd: Path, env: dict = None) -> tuple:
    proc = subprocess.run(command, cwd=str(cwd), env=env, stdin=subprocess.DEVNULL, capture_output=True,
                          timeout=BUILD_TIMEOUT)
    return proc.returncode, proc.stdout.decode("utf-8", "replace"), proc.stderr.decode("utf-8", "replace")


def section_of(text: str, heading: str) -> str:
    """The section of text that the line heading starts, to the next line that starts a section of
    level 1 or 2, or to the end."""
    lines = text.split("\n")
    start = lines.index(heading)
    end = next((at for at in range(start + 1, len(lines)) if re.match(r"^#{1,2} ", lines[at])), len(lines))
    return "\n".join(lines[start:end])


def words_of(text: str) -> list:
    """The words of text: character references resolved, lower case, each unbroken run of the letters a
    to z and the digits 0 to 9 a word."""
    return re.findall(r"[a-z0-9]+", html.unescape(text).lower())


def runs_of(text: str) -> set:
    words = words_of(text)
    return {" ".join(words[at:at + RUN]) for at in range(len(words) - RUN + 1)}


class CheckTest(unittest.TestCase):
    """tools/check-plugin-updates.py on this repository and on changed copies."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "tools").mkdir()
        shutil.copyfile(REPO / CHECK, self.root / CHECK)
        shutil.copyfile(REPO / TABLE, self.root / TABLE)
        shutil.copytree(REPO / "cleanlanguage", self.root / "cleanlanguage",
                        ignore=shutil.ignore_patterns("__pycache__"))
        self.rows = table_rows(self.root)

    def check(self, root: Path = None) -> tuple:
        root = root or self.root
        return run([sys.executable, "-I", str(root / CHECK)], root)

    def assert_fails(self, *needles: str) -> str:
        code, out, err = self.check()
        self.assertEqual((code, err), (1, ""), out)
        for needle in needles:
            self.assertIn(needle, out)
        self.assertTrue(out.splitlines()[-1].startswith("FAIL: "), out)
        return out

    def assert_unreadable(self, needle: str) -> None:
        code, out, err = self.check()
        self.assertEqual((code, out), (3, ""), err)
        self.assertIn(needle, err)
        self.assertEqual(err.splitlines()[-1], "UNREADABLE: exit 3")

    def test_this_repository_passes(self):
        code, out, err = self.check(REPO)
        self.assertEqual((code, err), (0, ""), out)
        self.assertTrue(out.startswith("OK: "), out)

    def test_the_table_names_the_4_files_and_each_holds_its_bytes(self):
        self.assertEqual(tuple(name for _, name in self.rows), NAMES)
        self.assertEqual(len(PROGRAMS), 3)
        self.assertEqual(sorted(name.rsplit(".", 1)[1] for name in PROGRAMS), ["ps1", "py", "sh"])
        self.assertEqual(sorted(os.listdir(REPO / UPDATES)), sorted(NAMES))
        for digest, name in self.rows:
            with self.subTest(name=name):
                path = REPO / UPDATES / name
                self.assertTrue(path.is_file() and not path.is_symlink())
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest)

    def test_the_copy_passes(self):
        code, out, err = self.check()
        self.assertEqual((code, err), (0, ""), out)

    def test_1_changed_byte_of_each_file_fails(self):
        for _, name in self.rows:
            path = self.root / UPDATES / name
            held = path.read_bytes()
            for label, changed in (("first byte", bytes([held[0] ^ 1]) + held[1:]),
                                   ("last byte", held[:-1] + bytes([held[-1] ^ 1])),
                                   ("1 byte more", held + b"\n"), ("1 byte less", held[:-1])):
                with self.subTest(name=name, change=label):
                    path.write_bytes(changed)
                    self.assert_fails("FAIL PU1: %s/%s has sha256 " % (UPDATES, name))
            path.write_bytes(held)
        self.assertEqual(self.check()[0], 0)

    def test_each_file_missing_fails(self):
        for _, name in self.rows:
            with self.subTest(name=name):
                path = self.root / UPDATES / name
                kept = path.with_name("kept")
                path.rename(kept)
                out = self.assert_fails("FAIL PU1: %s/%s is missing" % (UPDATES, name))
                # The file under another name is a further entry of the folder as well.
                self.assertIn("FAIL PU2: %s/kept is not named" % UPDATES, out)
                kept.rename(path)

    def test_the_folder_missing_fails(self):
        shutil.rmtree(self.root / UPDATES)
        out = self.assert_fails(*("FAIL PU1: %s/%s is missing" % (UPDATES, name) for _, name in self.rows))
        self.assertNotIn("PU2", out)

    def test_a_file_that_is_a_link_fails(self):
        _, name = self.rows[0]
        path = self.root / UPDATES / name
        target = self.root / "outside"
        path.rename(target)
        path.symlink_to(target)
        self.assert_fails("FAIL PU1: %s/%s is not a regular file" % (UPDATES, name))

    def test_a_further_entry_in_the_folder_fails(self):
        for label, name, plant in (("a text", "further", lambda path: path.write_bytes(b"more\n")),
                                   ("a program", "further", lambda path: path.write_bytes(b"#!/bin/sh\n")),
                                   ("an empty file", "further", lambda path: path.write_bytes(b"")),
                                   ("a folder", "further", lambda path: path.mkdir()),
                                   ("a name that starts with a dot", ".further", lambda path: path.write_bytes(b"")),
                                   ("a folder whose name starts with a dot", ".further", lambda path: path.mkdir())):
            with self.subTest(label):
                path = self.root / UPDATES / name
                plant(path)
                self.assert_fails("FAIL PU2: %s/%s is not named" % (UPDATES, name))
                if path.is_dir():
                    path.rmdir()
                else:
                    path.unlink()

    def test_a_program_elsewhere_under_the_plugin_fails(self):
        self.assertEqual(load(CHECK, "check_plugin_updates").PROGRAM_ENDINGS, ENDINGS)
        # Each ending of ENDINGS at the top of the plugin, then other places and another letter case, and
        # 2 places whose paths start with the path of the folder and lie outside it.
        places = tuple("further" + ending for ending in ENDINGS) + (
            "agents/further.PY", "assets/further.sh", "skills/further.ps1",
            "skills/cleanlanguage/further.js", "skills/cleanlanguage/references/further.bat",
            "skills/cleanlanguage-8k/further.exe", "new/deep/further.py", "updates-more/further.py", "updates.py")
        for place in places:
            with self.subTest(place=place):
                path = self.root / "cleanlanguage" / place
                made = [folder for folder in reversed(path.parents) if not folder.exists()]
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"a text\n")
                self.assert_fails("FAIL PU3: cleanlanguage/%s is a program outside %s" % (place, UPDATES))
                path.unlink()
                for folder in reversed(made):
                    folder.rmdir()
        # By its first bytes, under a name that says nothing.
        for start in (b"#!/usr/bin/env python3\n", b"#!/bin/sh\n", b"\x7fELF\x02\x01\x01"):
            with self.subTest(start=start):
                path = self.root / "cleanlanguage" / "agents" / "further.yaml"
                path.write_bytes(start + b"more\n")
                self.assert_fails("FAIL PU3: cleanlanguage/agents/further.yaml is a program outside")
                path.unlink()
        self.assertEqual(self.check()[0], 0)

    def test_a_copy_of_a_file_of_the_table_elsewhere_fails_when_it_is_a_program(self):
        for _, name in self.rows:
            held = (self.root / UPDATES / name).read_bytes()
            program = name.lower().endswith((".py", ".sh", ".ps1")) or held.startswith(b"#!")
            with self.subTest(name=name):
                path = self.root / "cleanlanguage" / "skills" / "cleanlanguage" / name
                path.write_bytes(held)
                code, out, _ = self.check()
                self.assertEqual(code, 1 if program else 0, out)
                path.unlink()
        # At least 1 file of the table is a program by these 2 signs.
        self.assertTrue(any(name.lower().endswith((".py", ".sh", ".ps1")) for _, name in self.rows))

    def test_a_link_elsewhere_under_the_plugin_fails(self):
        (self.root / "cleanlanguage" / "agents" / "linked").symlink_to(self.root / TABLE)
        self.assert_fails("FAIL PU3: cleanlanguage/agents/linked is neither a regular file nor a folder")

    def test_a_table_that_breaks_its_form_is_unreadable(self):
        # Each table that the packager refuses, which PackagerTest tries from the same rows.
        for label, (data, needle, _) in table_faults((self.root / TABLE).read_bytes()).items():
            with self.subTest(label):
                (self.root / TABLE).write_bytes(data)
                self.assert_unreadable(needle)
        (self.root / TABLE).unlink()
        self.assert_unreadable("could not be read")


class SectionTest(unittest.TestCase):
    """The section of SKILL.md that points to the folder, and the builder that leaves it out."""

    @classmethod
    def setUpClass(cls):
        cls.tool = load(BUILDER, "build_portable_text")
        cls.heading = cls.tool.LEFT_OUT_HEADING

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "tools").mkdir()
        shutil.copyfile(REPO / BUILDER, self.root / BUILDER)
        shutil.copytree(REPO / "cleanlanguage" / "skills", self.root / "cleanlanguage" / "skills")
        self.downloads = self.root / "site" / "downloads"
        self.downloads.mkdir(parents=True)
        for name in RENDERINGS:
            shutil.copyfile(REPO / "site" / "downloads" / name, self.downloads / name)
        self.committed = (self.downloads / RENDERINGS[0]).read_bytes()
        self.skill = self.root / SKILL
        self.source = self.skill.read_text(encoding="utf-8")
        self.section = section_of(self.source, self.heading)

    def build(self, *args: str) -> tuple:
        return run([sys.executable, "-I", str(self.root / BUILDER), *args], self.root)

    def assert_stops(self, said: str) -> None:
        """In both modes the builder exits 1 with 1 line on stderr that starts with said, and leaves both
        renderings as they were."""
        for args in (("--check",), ()):
            with self.subTest(args=args):
                code, out, err = self.build(*args)
                self.assertNotIn("Traceback", err)
                self.assertEqual((code, out), (1, ""), err)
                self.assertTrue(err.startswith("build-portable-text: " + said), err)
                self.assertEqual(err.count("\n"), 1, err)
                for name in RENDERINGS:
                    self.assertEqual((self.downloads / name).read_bytes(), self.committed)

    def test_the_skill_holds_the_section_once_as_its_last_section(self):
        lines = (REPO / SKILL).read_text(encoding="utf-8").split("\n")
        self.assertEqual(lines.count(self.heading), 1)
        headings = [line for line in lines if re.match(r"^#{1,6} ", line)]
        self.assertEqual(headings[-1], self.heading)
        # The section is a heading, an empty line and text, and the file ends with it.
        self.assertTrue(self.source.endswith(self.section))
        self.assertGreater(len(words_of(self.section)), 50)

    def test_the_section_points_to_the_folder(self):
        # From the folder of the skill, 2 folders up, as the plugin lays it out.
        self.assertIn("../../" + UPDATES.split("/", 1)[1] + "/", self.section)
        self.assertTrue((REPO / SKILL).parent.joinpath("..", "..", UPDATES.split("/", 1)[1]).is_dir())

    def test_the_standalone_gate_holds_the_same_heading_line(self):
        gate = load("tools/check-standalone-skill.py", "check_standalone_skill")
        self.assertEqual(gate.PLUGIN_SECTION, self.heading)

    def test_the_committed_renderings_are_the_build_without_the_section(self):
        self.assertEqual(self.build("--check"), (0, "", ""))
        self.assertNotIn(self.heading.encode("utf-8"), self.committed)
        self.assertEqual(runs_of(self.section) & runs_of(self.committed.decode("utf-8")), set())

    def test_the_section_missing_stops_the_builder(self):
        self.assertEqual(self.source.count("\n" + self.section), 1)
        self.skill.write_text(self.source.replace("\n" + self.section, ""), encoding="utf-8")
        self.assert_stops("SKILL.md does not hold the heading of the section that this tool leaves out")

    def test_the_heading_changed_stops_the_builder(self):
        changes = {
            "another word": self.heading + " more",
            "another letter case": self.heading.upper(),
            "another level": "#" + self.heading,
            "a space at its end": self.heading + " ",
            "a space at its start": " " + self.heading,
            "2 spaces": self.heading.replace("## ", "##  "),
        }
        for label, changed in changes.items():
            with self.subTest(label):
                self.assertNotEqual(changed, self.heading)
                self.skill.write_text(self.source.replace(self.heading, changed), encoding="utf-8")
                self.assert_stops("SKILL.md does not hold the heading of the section that this tool leaves out")

    def test_the_section_doubled_stops_the_builder(self):
        first = "\n## Apply the precedence order\n"
        self.assertEqual(self.source.count(first), 1)
        doubled = {
            "at the end": self.source + "\n" + self.section,
            "in another place": self.source.replace(first, "\n" + self.section + first),
            "the heading alone": self.source + "\n" + self.heading + "\n",
        }
        for label, changed in doubled.items():
            with self.subTest(label):
                self.skill.write_text(changed, encoding="utf-8")
                self.assert_stops("SKILL.md holds the heading of the section that this tool leaves out 2 times")

    def test_the_section_in_another_place_is_left_out_as_well(self):
        first = "\n## Apply the precedence order\n"
        moved = self.source.replace("\n" + self.section, "").replace(first, "\n" + self.section + first)
        self.assertEqual(moved.split("\n").count(self.heading), 1)
        self.skill.write_text(moved, encoding="utf-8")
        self.assertEqual(self.build("--check"), (0, "", ""))

    def test_other_words_in_the_section_change_no_rendering(self):
        body = self.section.split("\n", 2)[2]
        self.skill.write_text(self.source.replace(body, "Other words.\n\nAnd a second paragraph.\n"),
                              encoding="utf-8")
        self.assertEqual(self.build("--check"), (0, "", ""))

    def test_the_section_in_a_reference_stops_the_builder(self):
        names = [name for name, _title, _pointer in self.tool.REFS]
        for name in names:
            with self.subTest(name=name):
                path = self.skill.parent / "references" / name
                held = path.read_text(encoding="utf-8")
                path.write_text(held + "\n" + self.section, encoding="utf-8")
                self.assert_stops("the text to write holds the heading of the section that this tool leaves out")
                path.write_text(held, encoding="utf-8")
        self.assertEqual(self.build("--check"), (0, "", ""))

    def in_the_skill_and_in_a_reference(self, added: str) -> list:
        """(place, file, its text with the line added in a paragraph of its own, its text as it was), for the
        skill, before the section, and for the first reference, at its end."""
        reference = self.skill.parent / "references" / self.tool.REFS[0][0]
        held = reference.read_text(encoding="utf-8")
        return [("the skill", self.skill, self.source.replace("\n" + self.section, "\n" + added + "\n\n" + self.section),
                 self.source), ("a reference", reference, held + "\n" + added + "\n", held)]

    def test_a_line_that_is_the_heading_in_another_form_stops_the_builder(self):
        words = self.heading.lstrip("#").strip()
        for added in ("### " + words.upper(), "#### " + words, "**" + words + "**", "> " + words + ":",
                      words + "\n" + "-" * len(words)):
            for place, path, text, original in self.in_the_skill_and_in_a_reference(added):
                with self.subTest(added=added, place=place):
                    path.write_text(text, encoding="utf-8")
                    self.assert_stops("the text to write holds the heading of the section that this tool leaves out")
                    path.write_text(original, encoding="utf-8")

    def test_a_sentence_with_the_words_of_the_heading_does_not_stop_the_builder(self):
        words = self.heading.lstrip("#").strip()
        for added in ("See the step " + words + ".", "Do not " + words.lower() + " in an email.",
                      "- " + words.upper() + ", when the user asks"):
            for place, path, text, original in self.in_the_skill_and_in_a_reference(added):
                with self.subTest(added=added, place=place):
                    path.write_text(text, encoding="utf-8")
                    code, out, err = self.build()
                    self.assertEqual((code, err), (0, ""), out)
                    written = (self.downloads / RENDERINGS[0]).read_text(encoding="utf-8")
                    self.assertIn("\n" + added + "\n", written)
                    self.assertEqual(runs_of(self.section) & runs_of(written), set())
                    path.write_text(original, encoding="utf-8")

    def test_the_heading_in_a_code_fence_stops_the_builder(self):
        """The heading line in a code fence starts no section. Each fence is tried beside the section and
        without it; without it, a builder that took the line for the heading would leave out every line
        from it to the end of the file."""
        first = "\n## Apply the precedence order\n"
        self.assertEqual(self.source.count(first), 1)
        fences = {
            "backticks": ("```", "```"),
            "tildes": ("~~~", "~~~"),
            "backticks after 3 spaces": ("   ```", "   ```"),
            "4 backticks that 3 do not close": ("````\n```", "````"),
            "tildes that backticks do not close": ("~~~\n```", "~~~"),
            "a fence that is never closed": ("```", ""),
        }
        without = self.source.replace("\n" + self.section, "")
        for label, (opener, closer) in fences.items():
            fence = "\n%s\n%s\n%s\n" % (opener, self.heading, closer)
            for where, text in (("beside the section", self.source), ("without the section", without)):
                with self.subTest(label, where=where):
                    self.skill.write_text(text.replace(first, fence + first), encoding="utf-8")
                    self.assert_stops("SKILL.md holds the heading of the section that this tool leaves out inside "
                                      "a code fence")
        # A fence that opens on the first line after the front matter, before the first heading, and is
        # never closed holds the section itself.
        with self.subTest("a fence that opens before the first heading"):
            self.assertTrue(self.source.startswith("---\n"))
            self.skill.write_text(self.source.replace("\n---\n", "\n---\n```\n", 1), encoding="utf-8")
            self.assert_stops("SKILL.md holds the heading of the section that this tool leaves out inside "
                              "a code fence")

    def test_the_section_runs_to_the_next_heading_of_level_1_or_2_outside_a_code_fence(self):
        # Lines that stand in the section and do not end it: with each, the renderings keep their bytes.
        inside = {
            "a heading of level 3": "### Deeper",
            "a heading of level 1 in a fence of backticks": "```\n# Not a heading\n```",
            "a heading of level 2 in a fence of tildes": "~~~\n## Not a heading\n~~~",
            "a heading in 4 backticks that 3 do not close": "````\n```\n## Not a heading\n````",
            "a heading in tildes that backticks do not close": "~~~\n```\n## Not a heading\n~~~",
            "a heading in a fence that is never closed": "```\n## Not a heading",
            "a heading in a fence behind backticks that open none, since a backtick follows them":
                "```a`b\n```\n## Not a heading\n```",
            "a heading in a fence behind backticks with words and an empty line, which close none":
                "```\n``` words\n\n## Not a heading\n```",
            "a heading in a fence of tildes whose opener has a backtick behind it":
                "~~~a`b\n## Not a heading\n~~~",
            "a heading in a fence behind 3 backticks that 4 close":
                "```\n````\n```\n## Not a heading\n```",
        }
        for label, lines in inside.items():
            with self.subTest(label):
                self.skill.write_text(self.source + "\n" + lines + "\n\nMore words of the section.\n",
                                      encoding="utf-8")
                self.assertEqual(self.build("--check"), (0, "", ""))
        # A heading of level 1 or 2 after the section ends it: the build holds that heading and its text.
        # So does 1 behind a fence in the section that a run of equal length closed.
        for fence, heading in (("", "# Afterword"), ("", "## Afterword"), ("\n```\nwords\n```\n", "## Afterword")):
            with self.subTest(fence=fence, heading=heading):
                kept = "\n" + heading + "\n\nKept words.\n"
                self.skill.write_text(self.source + fence + kept, encoding="utf-8")
                code, out, err = self.build()
                self.assertEqual((code, err), (0, ""), out)
                written = (self.downloads / RENDERINGS[0]).read_text(encoding="utf-8")
                self.assertIn(kept, written)
                self.assertEqual(runs_of(self.section) & runs_of(written), set())

    def held_by(self, raw: str) -> list:
        """What raw, a text for a chat assistant, holds of the section: a line that is its heading, as
        names_heading of the builder reads one, in raw with its character references resolved, and each
        run of RUN words of it."""
        found = sorted(runs_of(self.section) & runs_of(raw))
        if any(self.tool.names_heading(line) for line in html.unescape(raw).split("\n")):
            found.append("a line that is the heading")
        return found

    def test_no_text_for_a_chat_assistant_holds_the_section(self):
        self.assertGreater(len(runs_of(self.section)), 50)
        for relative in CHAT_TEXTS:
            with self.subTest(relative):
                raw = (REPO / relative).read_text(encoding="utf-8")
                self.assertEqual(self.held_by(raw), [])
                # The same text with the section in it is seen, whole or as 1 sentence of it, and behind
                # HTML character references; so is its heading line alone, and a sentence with the words
                # of the heading among others is not, as in the builder.
                self.assertNotEqual(self.held_by(raw + "\n" + self.section), [])
                self.assertEqual(self.held_by(raw + "\n" + html.escape(self.heading) + "\n"),
                                 ["a line that is the heading"])
                words = self.heading.lstrip("#").strip()
                self.assertEqual(self.held_by(raw + "\nDo not " + words.lower() + " in an email.\n"), [])
                sentence = max(re.split(r"(?<=\.) ", self.section.split("\n", 2)[2]), key=len)
                self.assertGreaterEqual(len(words_of(sentence)), RUN)
                self.assertNotEqual(self.held_by(raw + "\n<p>" + html.escape(sentence, quote=True) + "</p>\n"), [])


class Planted:
    """A repository of 1 commit in a throwaway folder, made from the files of this checkout that the
    packager reads, as they are on disk."""

    def plant(self, name: str, change=None) -> Path:
        root = Path(self.tmp.name) / name
        for rel in PLANTED:
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(REPO / rel, root / rel)
        shutil.copytree(REPO / "cleanlanguage", root / "cleanlanguage", ignore=shutil.ignore_patterns("__pycache__"))
        for folder, _, names in os.walk(root):
            for entry in names:
                os.chmod(Path(folder) / entry, 0o644)
        os.chmod(root / PACKAGER, 0o755)
        if change is not None:
            change(root)
        for command in (("init", "-q", "-b", "main"), ("add", "-A"),
                        ("-c", "user.name=Test Maintainer", "-c", "user.email=", "-c", "commit.gpgsign=false",
                         "commit", "-q", "-m", "a planted tree")):
            code, out, err = run(["git", *command], root, self.env())
            self.assertEqual(code, 0, out + err)
        return root

    def env(self) -> dict:
        """The environment of each git and of the packager: no GIT_ variable of the caller, and no git
        setting and no attributes file of the host, neither of its user, whose home is an empty made-up
        folder here and whose XDG_CONFIG_HOME is not passed on, nor of its system, whose attributes file
        GIT_ATTR_NOSYSTEM switches off; and no template of the host, since GIT_TEMPLATE_DIR names an
        empty made-up folder here, from which init and clone copy nothing into a new repository."""
        env = {key: value for key, value in os.environ.items()
               if not key.startswith("GIT_") and key not in SHELL_VARIABLES and key != "XDG_CONFIG_HOME"}
        env["TMPDIR"] = self.tmp.name
        home = Path(self.tmp.name) / "empty-home"
        home.mkdir(exist_ok=True)
        template = Path(self.tmp.name) / "empty-template"
        template.mkdir(exist_ok=True)
        env.update(HOME=str(home), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_ATTR_NOSYSTEM="1",
                   GIT_TEMPLATE_DIR=str(template))
        return env

    def package(self, root: Path, edits: tuple = (), latch: str = None) -> tuple:
        """Run the packager of root, with edits made to its text first, each a text that it must hold
        exactly once and its replacement, and with latch as its first_flat_version when given."""
        packager = root / PACKAGER
        original = packager.read_text(encoding="utf-8")
        text = original
        for old, new in edits:
            self.assertEqual(text.count(old), 1, "the packager does not hold exactly 1 %r" % old)
            text = text.replace(old, new)
        if latch is not None:
            self.assertEqual(len(LATCH.findall(text)), 1)
            text = LATCH.sub('first_flat_version="%s"' % latch, text)
        packager.write_text(text, encoding="utf-8")
        try:
            return run(["bash", str(packager)], root, self.env())
        finally:
            packager.write_text(original, encoding="utf-8")

    @staticmethod
    def version(root: Path) -> str:
        return re.search(r"^Version:[ \t]*([0-9]+\.[0-9]+\.[0-9]+)[ \t]*$",
                         (root / SKILL).read_text(encoding="utf-8"), re.M).group(1)

    @staticmethod
    def entries(path: Path) -> dict:
        with zipfile.ZipFile(path) as archive:
            return {name: archive.read(name) for name in archive.namelist() if not name.endswith("/")}

    def assert_refused(self, result: tuple, root: Path, reason: str) -> None:
        code, out, err = result
        self.assertEqual(code, 1, out + err)
        self.assertIn(reason, err)
        left = [name for name in os.listdir(root / "dist") if name.endswith((".zip", ".sha256", "SHA256SUMS"))] \
            if (root / "dist").is_dir() else []
        self.assertEqual(left, [], "a refused build left output in dist/")


class PackagerTest(Planted, unittest.TestCase):
    """tools/release-package.sh and the files of the table."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.names = [name for _, name in table_rows(REPO)]
        cls.heading = load(BUILDER, "build_portable_text").LEFT_OUT_HEADING

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_a_good_build_keeps_the_files_out_of_the_skill_zip_and_the_flat_zip(self):
        root = self.plant("good")
        version = self.version(root)
        code, out, err = self.package(root, latch=version)
        self.assertEqual(code, 0, out + err)
        skill = self.entries(root / "dist" / "cleanlanguage.zip")
        named = self.entries(root / "dist" / ("cleanlanguage-%s.zip" % version))
        flat = self.entries(root / "dist" / ("cleanlanguage-flat-%s.zip" % version))
        plugin = self.entries(root / "dist" / ("cleanlanguage-plugin-%s.zip" % version))
        self.assertEqual(skill, named)
        self.assertEqual({"cleanlanguage/" + name: data for name, data in flat.items()}, skill)
        for label, held in (("the skill zip", skill), ("the flat zip", flat)):
            with self.subTest(label):
                self.assertEqual([name for name in held if "updates/" in name], [])
                self.assertEqual([name for name in held if name.rsplit("/", 1)[-1] in self.names], [])
                self.assertEqual([name for name in held if name.lower().endswith((".py", ".sh", ".ps1"))], [])
                self.assertEqual([name for name, data in held.items() if data.startswith(b"#!")], [])
        # Both hold the full skill, and with it the section.
        self.assertIn(("\n" + self.heading + "\n").encode("utf-8"), skill["cleanlanguage/SKILL.md"])
        self.assertIn(("\n" + self.heading + "\n").encode("utf-8"), flat["SKILL.md"])
        # The plugin zip holds each file of the table, with the bytes that the table records.
        for digest, name in table_rows(REPO):
            with self.subTest(name=name):
                self.assertEqual(hashlib.sha256(plugin["%s/%s" % (UPDATES, name)]).hexdigest(), digest)
        self.assertEqual(sorted(name for name in plugin if name.startswith(UPDATES + "/")),
                         sorted("%s/%s" % (UPDATES, name) for name in self.names))
        self.assertEqual(tuple(self.names), NAMES)
        self.assertEqual(sorted(name for name in plugin if name.lower().endswith((".py", ".sh", ".ps1"))),
                         sorted("%s/%s" % (UPDATES, name) for name in PROGRAMS))
        self.assertEqual(plugin["cleanlanguage/skills/cleanlanguage/SKILL.md"], skill["cleanlanguage/SKILL.md"])

    def test_a_changed_byte_of_each_file_is_refused(self):
        for name in self.names:
            with self.subTest(name=name):
                def change(root: Path, name=name):
                    path = root / UPDATES / name
                    path.write_bytes(path.read_bytes() + b"\n")
                root = self.plant("changed-" + name, change)
                self.assert_refused(self.package(root), root, "release-package: %s/%s at HEAD has sha256 "
                                    % (UPDATES, name))

    def test_each_file_missing_is_refused(self):
        for name in self.names:
            with self.subTest(name=name):
                root = self.plant("missing-" + name, lambda root, name=name: (root / UPDATES / name).unlink())
                self.assert_refused(self.package(root), root, "release-package: %s/%s is missing at HEAD, but %s "
                                    "names it" % (UPDATES, name, TABLE))

    def test_a_further_file_in_the_folder_is_refused(self):
        for further in ("further.md", "further.py", "deep/further.md"):
            with self.subTest(further=further):
                def change(root: Path, further=further):
                    path = root / UPDATES / further
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(b"more\n")
                root = self.plant("further-" + further.replace("/", "-"), change)
                self.assert_refused(self.package(root), root, "release-package: paths outside the package allowlist:\n"
                                    "%s/%s\n" % (UPDATES, further))

    def test_a_program_elsewhere_under_the_plugin_is_refused(self):
        programs = [name for name in self.names if not name.endswith(".md")]
        self.assertEqual(tuple(programs), PROGRAMS)
        folders = ("skills/cleanlanguage/", "skills/cleanlanguage/references/", "agents/", "")
        # Each program in 2 of the 4 places, so that each ending and each place is tried.
        for place, program in [(folders[(at + step) % len(folders)] + program, program)
                               for at, program in enumerate(programs) for step in (0, 1)]:
            with self.subTest(place=place):
                def change(root: Path, place=place, program=program):
                    shutil.copyfile(root / UPDATES / program, root / "cleanlanguage" / place)
                root = self.plant("elsewhere-" + place.replace("/", "-"), change)
                self.assert_refused(self.package(root), root, "release-package: paths outside the package allowlist:\n"
                                    "cleanlanguage/%s\n" % place)

    def test_a_table_that_is_missing_or_breaks_its_form_is_refused(self):
        root = self.plant("no-table", lambda root: (root / TABLE).unlink())
        self.assert_refused(self.package(root), root, "release-package: %s is missing at HEAD" % TABLE)
        # Each table that the check refuses, which CheckTest tries from the same rows.
        for label, (data, _, reason) in table_faults((REPO / TABLE).read_bytes()).items():
            with self.subTest(label):
                root = self.plant("table-" + label.replace(" ", "-"),
                                  lambda root, data=data: (root / TABLE).write_bytes(data))
                self.assert_refused(self.package(root), root, "release-package: " + reason)

    def test_a_file_of_the_table_with_the_mode_of_a_program_is_refused(self):
        """Git mode 100755 on a file of the folder: the packager admits mode 100644 alone."""
        root = self.plant("mode", lambda root: os.chmod(root / UPDATES / PROGRAMS[-1], 0o755))
        self.assert_refused(self.package(root), root, "release-package: every packaged file must be a regular, "
                            "non-executable file (git mode 100644); found:\n100755 blob ")

    def test_no_git_setting_of_the_host_reaches_the_planted_repository(self):
        """A made-up home sets core.autocrlf in the 2 places of a user, and a made-up file sets it for the
        system. A git that takes the environment of this process reads all 3; a git that takes env()
        reads none, so a planted repository stores and checks out each byte as it is; the case needs
        git 2.32 or later, for GIT_CONFIG_GLOBAL. Nor does it read an attributes file of the host: git
        var names that of the system, and names none under env(); a made-up one of the user, in the
        folder that XDG_CONFIG_HOME names, marks each path, and a git that takes env() reads no mark.
        The rows of git var need a git that knows GIT_ATTR_SYSTEM. Nor does a template reach it: the
        environment of this process names a made-up template folder with info/attributes, and a
        repository that a git under env() makes holds no entry of a template. And env() passes on no
        GIT_ variable of the caller: 3 of them carry a made-up setting, which a git under env() does
        not read."""
        home = Path(self.tmp.name) / "host-home"
        (home / ".config" / "git").mkdir(parents=True)
        for place, value in (("system", "false"), (".config/git/config", "input"), (".gitconfig", "true")):
            (home / place).write_text("[core]\n\tautocrlf = %s\n" % value, encoding="ascii")
        command = ["git", "config", "--get-all", "core.autocrlf"]
        with mock.patch.dict(os.environ):
            for name in [name for name in os.environ if name.startswith("GIT_") or name == "XDG_CONFIG_HOME"]:
                del os.environ[name]
            os.environ.update(HOME=str(home), GIT_CONFIG_SYSTEM=str(home / "system"))
            self.assertEqual(run(command, home, dict(os.environ)), (0, "false\ninput\ntrue\n", ""))
            self.assertEqual(run(command, home, self.env()), (1, "", ""))
            # Each of the first 3 settings of env() alone, in the environment of this process, and what
            # git still reads with it: the system, or the 2 places of the user.
            for name, left in (("HOME", "false\n"), ("GIT_CONFIG_GLOBAL", "false\n"),
                               ("GIT_CONFIG_NOSYSTEM", "input\ntrue\n")):
                with self.subTest(name=name):
                    self.assertEqual(run(command, home, dict(os.environ, **{name: self.env()[name]})),
                                     (0, left, ""))
            # The attributes file of the system, which none of those 3 turns off: git var names it
            # without GIT_ATTR_NOSYSTEM, and names none with env().
            command = ["git", "var", "GIT_ATTR_SYSTEM"]
            code, out, err = run(command, home, {key: value for key, value in self.env().items()
                                                 if key != "GIT_ATTR_NOSYSTEM"})
            self.assertEqual((code, out.strip() == "", err), (0, False, ""))
            self.assertEqual(run(command, home, self.env()), (1, "", ""))
            # The attributes file of the user, which GIT_CONFIG_GLOBAL leaves alone: a made-up one marks
            # each path, in the folder that XDG_CONFIG_HOME names in the environment of this process.
            # In a new repository a git that takes env() reads no mark; with that 1 variable kept, it
            # reads the mark.
            os.environ["XDG_CONFIG_HOME"] = str(home / ".config")
            (home / ".config" / "git" / "attributes").write_text("* made-up\n", encoding="ascii")
            self.assertEqual(run(["git", "init", "-q"], home, self.env())[0], 0)
            command = ["git", "check-attr", "made-up", "--", "LICENSE"]
            self.assertEqual(run(command, home, self.env()), (0, "LICENSE: made-up: unspecified\n", ""))
            self.assertEqual(run(command, home, dict(self.env(), XDG_CONFIG_HOME=os.environ["XDG_CONFIG_HOME"])),
                             (0, "LICENSE: made-up: set\n", ""))
            # The template folder, from which init and clone copy into a new repository: a made-up one
            # holds info/attributes, and the environment of this process names it. A repository that a
            # git under env() makes holds no entry of a template; with that 1 variable kept, it holds
            # info, from the made-up folder, and no other entry more.
            (home / "template" / "info").mkdir(parents=True)
            (home / "template" / "info" / "attributes").write_text("* made-up\n", encoding="ascii")
            os.environ["GIT_TEMPLATE_DIR"] = str(home / "template")
            kept = dict(self.env(), GIT_TEMPLATE_DIR=os.environ["GIT_TEMPLATE_DIR"])
            for name, given in (("untouched", self.env()), ("templated", kept)):
                self.assertEqual(run(["git", "init", "-q", name], home, given)[0], 0)
            self.assertEqual(sorted(os.listdir(home / "templated" / ".git")),
                             sorted(os.listdir(home / "untouched" / ".git") + ["info"]))
            # The GIT_ variables of the caller that no setting of env() replaces: 3 of them carry a
            # made-up setting, which a git that takes the environment of this process reads, and a git
            # under env() does not.
            os.environ.update(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="made.up", GIT_CONFIG_VALUE_0="carried")
            command = ["git", "config", "--get", "made.up"]
            self.assertEqual(run(command, home, dict(os.environ)), (0, "carried\n", ""))
            self.assertEqual(run(command, home, self.env()), (1, "", ""))

    def test_a_clone_that_turns_line_ends_keeps_each_byte_of_the_table_and_of_its_files(self):
        """The .gitattributes of this checkout holds 1 line for the folder and 1 for the table. With
        it, a clone that turns line ends on checkout (core.autocrlf=true) holds the table and each of
        its files byte for byte; without the line of a file, each line feed of that file comes out
        behind a carriage return."""
        def change(root: Path):
            shutil.copyfile(REPO / ".gitattributes", root / ".gitattributes")
            (root / "plain.txt").write_bytes(b"2 lines with\nplain line ends\n")

        root = self.plant("line-ends", change)
        clone = Path(self.tmp.name) / "line-ends-clone"
        code, out, err = run(["git", "clone", "-q", "-c", "core.autocrlf=true", str(root), str(clone)], root,
                             self.env())
        self.assertEqual(code, 0, out + err)
        # The clone does turn line ends: a file that the case writes with plain line ends, and that
        # .gitattributes does not name, gains carriage returns.
        self.assertEqual((clone / "plain.txt").read_bytes(), b"2 lines with\r\nplain line ends\r\n")
        for rel in [TABLE] + ["%s/%s" % (UPDATES, name) for name in self.names]:
            with self.subTest(rel=rel):
                self.assertEqual((clone / rel).read_bytes(), (root / rel).read_bytes())

    def test_the_files_in_the_skill_zip_are_refused_by_its_own_checks(self):
        """With the removal from the layout and the filter of the expected list reverted, the files of
        the table reach the skill zip, and the check of its entries for the folder refuses the build;
        with that check reverted too, the check for a program does."""
        root = self.plant("skill-zip")
        reverted = ((REMOVAL, ""), (FILTER, ""))
        self.assert_refused(self.package(root, reverted), root,
                            "release-package: the skill zip must hold no file of updates/")
        self.assert_refused(self.package(root, reverted + ((SKILL_FOLDER_PROOF, "if false; then\n"),)), root,
                            "release-package: the skill zip must hold no program")
        # With only 1 of the 2 reverted, an older check of the packager refuses the build.
        self.assert_refused(self.package(root, ((FILTER, ""),)), root,
                            "release-package: the archive entry list does not match the git tree")
        self.assert_refused(self.package(root, ((REMOVAL, ""),)), root,
                            "release-package: the archive entry list does not match the git tree")
        # Each ending of a program alone: with the files of 1 ending kept in the layout and in the
        # expected list, and the check for the folder reverted, the check for a program refuses.
        for ending in sorted(name.rsplit(".", 1)[1] for name in PROGRAMS):
            with self.subTest(ending=ending):
                kept = ((REMOVAL, REMOVAL.replace("  rm ", '  case "${updates_path}" in *.%s) continue ;; esac\n'
                                                  "  rm " % ending).replace(REMOVAL.splitlines(True)[-1], "")),
                        (FILTER, FILTER.replace('"${updates_paths[@]}")',
                                                '"${updates_paths[@]}" | grep -v \'\\.%s$\')' % ending)),
                        (SKILL_FOLDER_PROOF, "if false; then\n"))
                self.assertEqual([old == new for old, new in kept], [False] * 3)
                self.assert_refused(self.package(root, kept), root,
                                    "release-package: the skill zip must hold no program")

    def test_the_files_in_the_flat_zip_are_refused_by_its_own_checks(self):
        """With the same 2 reverts and both checks of the skill zip reverted, the files reach the flat
        zip of a version that is due, and its check for the folder refuses the build; with that check
        reverted too, its check for a program does."""
        root = self.plant("flat-zip")
        version = self.version(root)
        reverted = ((REMOVAL, ""), (FILTER, ""), (SKILL_FOLDER_PROOF, "if false; then\n"),
                    (SKILL_ENDING_PROOF, "if false; then\n"))
        self.assert_refused(self.package(root, reverted, latch=version), root,
                            "release-package: the flat zip must hold no file of updates/")
        self.assert_refused(self.package(root, reverted + ((FLAT_FOLDER_PROOF, "  if false; then\n"),),
                                         latch=version), root,
                            "release-package: the flat zip must hold no program")

    def test_each_file_missing_in_the_plugin_zip_is_refused(self):
        """With a file of the table removed from the plugin layout and filtered from the expected list
        of the plugin zip, the check of its required entries refuses the build."""
        root = self.plant("plugin-zip")
        for name in self.names:
            with self.subTest(name=name):
                path = "%s/%s" % (UPDATES, name)
                reverted = ((PLUGIN_EXTRACT, PLUGIN_EXTRACT + 'rm "${work}/plugin/%s"\n' % path),
                            (PLUGIN_EXPECTED, PLUGIN_EXPECTED.replace(
                                "| LC_ALL=C sort", "| grep -Fvx '%s' | LC_ALL=C sort" % path)))
                self.assert_refused(self.package(root, reverted), root,
                                    "release-package: the plugin archive is missing %s" % path)


class SwapTest(Planted, unittest.TestCase):
    """New files for the folder are the files and the lines of the table, and no other change."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_made_up_files_and_their_lines_pass_the_check_and_build(self):
        held = [name for _, name in table_rows(REPO)]
        # A stem for the 2 further files that no file of the table has, so that the case holds for
        # any table, also one that names a .sh and a .ps1 file itself.
        stem = "made-up"
        while stem + ".sh" in held or stem + ".ps1" in held:
            stem += "-more"
        files = {name: b"made-up bytes for " + name.encode("ascii") + b"\n" for name in held}
        files[stem + ".sh"] = b"#!/bin/sh\n# made up\n"
        files[stem + ".ps1"] = b"# made up\r\n"
        self.assertEqual(len(files), len(held) + 2)

        def swap(root: Path, named: dict = files):
            for name, data in files.items():
                (root / UPDATES / name).write_bytes(data)
            write_table(root, named)
            shutil.copyfile(REPO / CHECK, root / CHECK)

        root = self.plant("swap", swap)
        # Nothing but the files and the table differs from this checkout.
        differing = []
        for folder, dirs, names in os.walk(root):
            dirs[:] = [d for d in dirs if d not in (".git", "dist")]
            for entry in names:
                rel = (Path(folder) / entry).relative_to(root).as_posix()
                if not (REPO / rel).is_file() or (root / rel).read_bytes() != (REPO / rel).read_bytes():
                    differing.append(rel)
        self.assertEqual(sorted(differing), sorted([TABLE] + ["%s/%s" % (UPDATES, name) for name in files]))
        code, out, err = run([sys.executable, "-I", str(root / CHECK)], root)
        self.assertEqual((code, err), (0, ""), out)
        self.assertIn("holds the %d files of" % len(files), out)
        version = self.version(root)
        code, out, err = self.package(root, latch=version)
        self.assertEqual(code, 0, out + err)
        plugin = self.entries(root / "dist" / ("cleanlanguage-plugin-%s.zip" % version))
        self.assertEqual({name[len(UPDATES) + 1:]: data for name, data in plugin.items()
                          if name.startswith(UPDATES + "/")}, files)
        for zip_name in ("cleanlanguage.zip", "cleanlanguage-flat-%s.zip" % version):
            with self.subTest(zip_name):
                entries = self.entries(root / "dist" / zip_name)
                self.assertEqual([name for name in entries if "updates/" in name
                                  or name.rsplit("/", 1)[-1] in files], [])
        # With 1 of the new files not in the table, the check and the packager both refuse.
        short = {name: data for name, data in files.items() if name != stem + ".ps1"}
        root = self.plant("swap-short", lambda root: swap(root, short))
        code, out, err = run([sys.executable, "-I", str(root / CHECK)], root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("FAIL PU2: %s/%s.ps1 is not named" % (UPDATES, stem), out)
        self.assert_refused(self.package(root), root, "release-package: paths outside the package allowlist:\n"
                            "%s/%s.ps1\n" % (UPDATES, stem))


if __name__ == "__main__":
    unittest.main()
