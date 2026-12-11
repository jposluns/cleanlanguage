#!/usr/bin/env python3
"""Tests that each regenerate command of .aiqt/gensrc.json runs, and that CI runs these tests.

RegenerateTest runs each entry's regenerate command, as written, in a fresh copy of the repository
under $TMPDIR, 1 copy for each entry, and requires it to exit 0, so a command that names a mode its
tool refuses fails, and the failure message holds the command's exit status, standard output and
standard error. <version> and <sha256> take the values of site-src/release.json, and <date> the
Released line of the skill. A command whose first word is python3 runs as this interpreter with -I,
as the workflows launch Python, so no PYTHON* environment variable and no file beside the tool
steers it; any other command, such as tools/check-portable-text-sync.sh --update, runs as written,
with no shell. The copy leaves out .git and the entries of .gitignore (IGNORED, which must equal
that file's lines), so local folders such as dist/ and .orch are not copied.

WorkflowPathsTest requires both triggers of .github/workflows/gensrc-regenerate.yml, the workflow
that runs this file, to list a path filter for .aiqt/gensrc.json, for this file, for that workflow,
for each path of FURTHER_INPUTS (the files the regenerate tools import, load or run, the inputs they
read, and .gitignore, which this file reads), and, for each registry entry, for every repository
file its command runs: the script after python3 or bash, the file of a python3 -m module, or the
command word itself when it is a path. An entry whose command runs no such file, or names a target
or an option the test cannot resolve, fails. The test reads the list items under paths: of each
trigger as whole lines, so a commented filter does not count.

Residuals: a mode that runs but does not regenerate its target, such as --check, passes; the drift
gate of each target holds its bytes. The copy holds no repository metadata folder, so a precondition
that reads git, such as the refusal of tools/check-portable-text-sync.sh --update to record a new
skill-source hash while a hand-maintained file is unchanged, cannot fire in the copy, and that
command can pass here and still be refused in a working tree. FURTHER_INPUTS is kept by hand: a
tool that starts to read a new input passes until that input is added there and to the workflow.
The workflow is path-filtered, so it reports nothing on a pull request outside its paths.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
REGISTRY = ".aiqt/gensrc.json"
WORKFLOW = ".github/workflows/gensrc-regenerate.yml"
THIS_FILE = "tools/test-gensrc-regenerate.py"
# The lines of .gitignore, each matched by name at any depth, as git matches a pattern without a slash
# before its end; a trailing slash matches folders only. A change to .gitignore fails until this follows it.
IGNORED = (".claude/settings.local.json", ".orch", "__pycache__/", "dist/")
# The files and folders that the regenerate tools import, load or run, and the inputs they read, besides
# the files the registry commands run, and .gitignore, which this file reads: each must have a path filter
# in both triggers of WORKFLOW.
FURTHER_INPUTS = (
    "tools/web_metadata.py",
    "tools/sitemap_engine.py",
    "tools/sitemap-config.json",
    "tools/build-site.py",
    "tools/check-install-page.py",
    "tools/check-headers.py",
    "tools/vendor/**",
    "tools/skill-version.py",
    "tools/skill-release-date.py",
    "tools/skill-release-date-client.py",
    "tools/release-notes-text.py",
    "tools/portable-text-skill-source.sha256",
    "cleanlanguage/skills/cleanlanguage/**",
    "release-notes/**",
    "site/**",
    "site-src/**",
    ".baseline/pin.toml",
    ".gitignore",
)
# The options a regenerate command may give its interpreter before the script; any other option fails.
PYTHON_OPTIONS = ("-I", "-B", "-E", "-P", "-s", "-S", "-u")
BASH_OPTIONS = ("-e", "-u", "-x", "-eu", "--norc", "--noprofile")
# A path filter: a list item of a paths list, as a whole line.
PATH_ITEM = re.compile(r'      - "([^"\\]+)"')
TRIGGERS = ("pull_request", "push")


def entries() -> list:
    return json.loads((REPO / REGISTRY).read_text(encoding="utf-8"))["generated"]


def repository_file(word: str, root: Path) -> str:
    """The path of word relative to root, which must name a file inside root; raises ValueError otherwise."""
    path = os.path.normpath(word)
    if os.path.isabs(path) or path == ".." or path.startswith("../") or not (root / path).is_file():
        raise ValueError(f"{word!r} is not a file in the repository")
    return Path(path).as_posix()


def module_file(name: str, root: Path) -> str:
    """The file under root that python3 -m name runs; raises ValueError when none resolves."""
    parts = name.split(".")
    if not all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", part, re.ASCII) for part in parts):
        raise ValueError(f"{name!r} is not a module name")
    for candidate in ("/".join(parts) + ".py", "/".join(parts) + "/__main__.py"):
        if (root / candidate).is_file():
            return candidate
    raise ValueError(f"module {name!r} resolves to no file in the repository")


def command_files(command: str, root: Path = REPO) -> list:
    """The repository files that command runs: the script after python3 or bash, the file of a python3 -m
    module, or the command word itself when it is a path. Raises ValueError when the command runs no
    repository file, or names an option or a target that does not resolve."""
    argv = shlex.split(command)
    if not argv:
        raise ValueError("empty command")
    if argv[0] not in ("python3", "bash"):
        if "/" not in argv[0]:
            raise ValueError(f"{argv[0]!r} is neither python3, bash nor a repository path")
        return [repository_file(argv[0], root)]
    options = PYTHON_OPTIONS if argv[0] == "python3" else BASH_OPTIONS
    rest = argv[1:]
    while rest and rest[0] in options:
        rest = rest[1:]
    if argv[0] == "python3" and rest[:1] == ["-m"] and len(rest) > 1:
        return [module_file(rest[1], root)]
    if not rest or rest[0].startswith("-"):
        raise ValueError(f"{command!r} runs no repository file that this test can resolve")
    return [repository_file(rest[0], root)]


def trigger_paths(text: str) -> dict:
    """The path filters of each trigger of the workflow text: the list items under the trigger's paths:
    line, each a whole line, skipping blank and comment lines and ending at the first line of another
    form. Raises ValueError when the on: block, a trigger or its paths line is missing or repeated."""
    lines = text.split("\n")
    starts = [index for index, line in enumerate(lines) if line == "on:"]
    if len(starts) != 1:
        raise ValueError(f"{len(starts)} lines 'on:'")
    block = lines[starts[0] + 1:]
    end = next((index for index, line in enumerate(block) if line and not line.startswith((" ", "#"))), len(block))
    block = block[:end]
    found = {}
    for trigger in TRIGGERS:
        heads = [index for index, line in enumerate(block) if line == f"  {trigger}:"]
        if len(heads) != 1:
            raise ValueError(f"{len(heads)} lines '  {trigger}:'")
        body = block[heads[0] + 1:]
        end = next((index for index, line in enumerate(body)
                    if line.strip() and not line.lstrip().startswith("#") and not line.startswith("    ")), len(body))
        body = body[:end]
        heads = [index for index, line in enumerate(body) if line == "    paths:"]
        if len(heads) != 1:
            raise ValueError(f"{len(heads)} lines '    paths:' under {trigger}")
        items = []
        for line in body[heads[0] + 1:]:
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            item = PATH_ITEM.fullmatch(line)
            if item is None:
                break
            items.append(item.group(1))
        found[trigger] = items
    return found


def missing_paths(text: str, found: list, root: Path = REPO) -> list:
    """(trigger, path) for each path that a trigger of the workflow text does not list: the registry, this
    file, the workflow, each path of FURTHER_INPUTS, and every repository file that each command of the
    registry entries found runs. Raises ValueError when an entry runs no file that resolves."""
    required = [REGISTRY, THIS_FILE, WORKFLOW, *FURTHER_INPUTS]
    for index, entry in enumerate(found):
        try:
            required.extend(command_files(entry["regenerate"], root))
        except ValueError as error:
            raise ValueError(f"entry {index}: {error}") from None
    listed = trigger_paths(text)
    return [(trigger, path) for trigger in TRIGGERS for path in dict.fromkeys(required)
            if path not in listed[trigger]]


def ignore(directory: str, names: list) -> set:
    """The names in directory that the copy leaves out: .git, and each entry of IGNORED."""
    skip = set()
    relative = Path(directory).resolve().relative_to(REPO).as_posix()
    for name in names:
        is_dir = os.path.isdir(os.path.join(directory, name)) and not os.path.islink(os.path.join(directory, name))
        for pattern in (".git", *IGNORED):
            if "/" in pattern.rstrip("/"):
                parent, _, leaf = pattern.rstrip("/").rpartition("/")
                if relative == parent and name == leaf and (is_dir or not pattern.endswith("/")):
                    skip.add(name)
            elif name == pattern.rstrip("/") and (is_dir or not pattern.endswith("/")):
                skip.add(name)
    return skip


class RegenerateTest(unittest.TestCase):

    def setUp(self):
        # The commands that assert_runs has been called with in this test, in the order of the calls.
        self.runs = []

    def test_ignored_matches_gitignore(self):
        lines = [line.strip() for line in (REPO / ".gitignore").read_text(encoding="utf-8").split("\n")]
        self.assertEqual(sorted(line for line in lines if line and not line.startswith("#")), sorted(IGNORED))

    def test_every_regenerate_command_runs(self):
        found = entries()
        self.assertTrue(found)
        release = json.loads((REPO / "site-src/release.json").read_text(encoding="utf-8"))
        skill = (REPO / "cleanlanguage/skills/cleanlanguage/SKILL.md").read_text(encoding="utf-8")
        released = re.search(r"^Released: (\d{4}-\d{2}-\d{2})", skill, re.MULTILINE | re.ASCII)
        self.assertIsNotNone(released)
        values = {"<version>": release["version"], "<sha256>": release["checksum"], "<date>": released.group(1)}
        for index, entry in enumerate(found):
            command = entry["regenerate"]
            for placeholder, value in values.items():
                command = command.replace(placeholder, value)
            with self.subTest(index=index, target=entry["target"], command=command):
                self.assert_runs(command)
        # assert_runs was called with the command of each entry of a fresh read of the registry, its placeholders
        # filled, in registry order: a skipped call, a shortened loop or another command fails here.
        expected = []
        for entry in entries():
            command = entry["regenerate"]
            for placeholder, value in values.items():
                command = command.replace(placeholder, value)
            expected.append(command)
        self.assertTrue(expected)
        self.assertEqual(self.runs, expected)

    def test_control_refused_command_fails(self):
        # Negative control: a command that names a mode its tool refuses fails the same runner, and the failure
        # message holds the exit status and the tool's standard error.
        with self.assertRaises(self.failureException) as caught:
            self.assert_runs("python3 tools/build-portable-text.py --embed")
        self.assertIn(" exited 1\n", str(caught.exception))
        self.assertIn("unknown arguments --embed", str(caught.exception))

    def assert_runs(self, command: str):
        """Runs command in a fresh copy of the repository, a first word python3 as this interpreter with -I, and
        fails unless it exits 0."""
        self.runs.append(command)
        argv = shlex.split(command)
        if argv[:1] == ["python3"]:
            argv = [sys.executable, "-I", *argv[1:]]
        with tempfile.TemporaryDirectory() as name:
            root = Path(name) / "repo"
            shutil.copytree(REPO, root, symlinks=True, ignore=ignore)
            run = subprocess.run(argv, cwd=root, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                 timeout=600)
        self.assertEqual(run.returncode, 0, f"{argv!r} exited {run.returncode}\n--- stdout ---\n"
                                            f"{run.stdout}\n--- stderr ---\n{run.stderr}")


class WorkflowPathsTest(unittest.TestCase):

    def test_each_further_input_exists(self):
        for path in FURTHER_INPUTS:
            with self.subTest(path=path):
                self.assertTrue((REPO / path.removesuffix("/**")).exists(), path)

    def test_each_trigger_covers_the_registry_its_tools_and_their_inputs(self):
        text = (REPO / WORKFLOW).read_text(encoding="utf-8")
        self.assertIn("\n  push:\n    branches:\n      - main\n    paths:\n", text)
        found = entries()
        self.assertTrue(found)
        self.assertEqual(missing_paths(text, found), [])

    def test_control_gitignore_is_required(self):
        # Negative control: without its .gitignore filters, the workflow fails the pin in both triggers.
        text = (REPO / WORKFLOW).read_text(encoding="utf-8").replace('      - ".gitignore"\n', "")
        self.assertEqual(missing_paths(text, entries()), [("pull_request", ".gitignore"), ("push", ".gitignore")])

    def test_control_registry_test_and_workflow_are_required(self):
        # Negative control: without its filters for the registry, this file and the workflow, the workflow fails
        # the pin for each of them in both triggers.
        pinned = (".aiqt/gensrc.json", "tools/test-gensrc-regenerate.py", ".github/workflows/gensrc-regenerate.yml")
        text = (REPO / WORKFLOW).read_text(encoding="utf-8")
        for path in pinned:
            line = f'      - "{path}"\n'
            self.assertEqual(text.count(line), 2, path)
            text = text.replace(line, "")
        self.assertEqual(missing_paths(text, entries()), [(trigger, path) for trigger in TRIGGERS for path in pinned])

    def test_control_each_entry_pins_the_files_its_command_runs(self):
        # Negative control: each entry must name a repository file that it runs, wherever it lies, and an
        # entry whose command runs none, or names a target or an option that does not resolve, fails closed.
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            for path in ("scripts/regen.py", "tools/mod.py", "tools/pkg/__main__.py", "tools/sub/regen.sh",
                         "tools/build-portable-text.py"):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text("", encoding="utf-8")
            for command, files in (("python3 scripts/regen.py", ["scripts/regen.py"]),
                                   ("python3 -I -m tools.pkg --write", ["tools/pkg/__main__.py"]),
                                   ("python3 -m tools.mod", ["tools/mod.py"]),
                                   ("bash -e tools/sub/regen.sh --update", ["tools/sub/regen.sh"]),
                                   ("./tools/sub/regen.sh", ["tools/sub/regen.sh"])):
                with self.subTest(command=command):
                    self.assertEqual(command_files(command, root), files)
            for command in ("", "python3 -c pass", "bash -c 'cd tools && ./sub/regen.sh'", "python3 -m json.tool",
                            "python3 -X utf8 scripts/regen.py", "python3 scripts/absent.py", "python3 ../regen.py",
                            "make site", "python3"):
                with self.subTest(command=command):
                    with self.assertRaises(ValueError):
                        command_files(command, root)
            text = (REPO / WORKFLOW).read_text(encoding="utf-8")
            listed = {"regenerate": "python3 tools/build-portable-text.py"}
            self.assertEqual(missing_paths(text, [listed, {"regenerate": "python3 scripts/regen.py"}], root),
                             [("pull_request", "scripts/regen.py"), ("push", "scripts/regen.py")])
            with self.assertRaises(ValueError):
                missing_paths(text, [listed, {"regenerate": "python3 -c pass"}], root)

    def test_control_commented_filter_does_not_count(self):
        # Negative control: a filter that is commented out, in either form, is not a filter.
        text = (REPO / WORKFLOW).read_text(encoding="utf-8")
        line = '      - "tools/web_metadata.py"\n'
        self.assertEqual(text.count(line), 2)
        head, _, tail = text.rpartition(line)
        for commented in ("#" + line, '      # - "tools/web_metadata.py"\n'):
            with self.subTest(commented=commented):
                self.assertEqual(missing_paths(head + commented + tail, entries()),
                                 [("push", "tools/web_metadata.py")])


if __name__ == "__main__":
    unittest.main()
