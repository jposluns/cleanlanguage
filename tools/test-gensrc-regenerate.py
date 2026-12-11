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
for each tools/ path that a regenerate command names (read from the registry, so a new entry's tool
must be added), and for each path of FURTHER_INPUTS: the files those tools import, load or run, and
the inputs they read.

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
# the tools the registry names: each must have a path filter in both triggers of WORKFLOW.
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
)
TOOL_WORD = re.compile(r"tools/[A-Za-z0-9_.-]+")


def entries() -> list:
    return json.loads((REPO / REGISTRY).read_text(encoding="utf-8"))["generated"]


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
            argv = shlex.split(command)
            if argv[:1] == ["python3"]:
                argv = [sys.executable, "-I", *argv[1:]]
            with self.subTest(index=index, target=entry["target"], command=command):
                with tempfile.TemporaryDirectory() as name:
                    root = Path(name) / "repo"
                    shutil.copytree(REPO, root, symlinks=True, ignore=ignore)
                    run = subprocess.run(argv, cwd=root, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                         timeout=600)
                self.assertEqual(run.returncode, 0, f"{argv!r} exited {run.returncode}\n--- stdout ---\n"
                                                    f"{run.stdout}\n--- stderr ---\n{run.stderr}")


class WorkflowPathsTest(unittest.TestCase):

    def required(self) -> list:
        tools = sorted({word for entry in entries() for word in TOOL_WORD.findall(entry["regenerate"])})
        self.assertTrue(tools)
        for tool in tools:
            self.assertTrue((REPO / tool).is_file(), tool)
        return [REGISTRY, THIS_FILE, WORKFLOW, *tools, *FURTHER_INPUTS]

    def test_each_further_input_exists(self):
        for path in FURTHER_INPUTS:
            with self.subTest(path=path):
                self.assertTrue((REPO / path.removesuffix("/**")).exists(), path)

    def test_each_trigger_covers_the_registry_its_tools_and_their_inputs(self):
        text = (REPO / WORKFLOW).read_text(encoding="utf-8")
        # Each part keeps the line feed that ends its last line, which the split takes from the first.
        triggers = [part + "\n" for part in text.split("\n  push:\n")]
        self.assertEqual(len(triggers), 2)
        self.assertIn("\n  pull_request:\n    paths:\n", triggers[0])
        self.assertTrue(triggers[1].startswith("    branches:\n      - main\n    paths:\n"))
        for name, part in zip(("pull_request", "push"), triggers):
            for path in self.required():
                with self.subTest(trigger=name, path=path):
                    self.assertIn(f'      - "{path}"\n', part)


if __name__ == "__main__":
    unittest.main()
