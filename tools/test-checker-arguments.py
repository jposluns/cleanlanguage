#!/usr/bin/env python3
"""Test that every checker in tools/ refuses an argument that it does not know.

A checker that ignores an unknown argument runs its check and ends with its
success line, so a mistyped option reads as a pass. This test starts every
checker with words that it does not know and holds it to 1 refusal.

The table of checkers is the listing of this folder: every regular file named
check-*.py or check-*.sh. This test keeps no list of their names, so a checker
that is added later is tested as soon as it is in the folder, and fails here
until it refuses.

What it verifies
----------------

Each checker is copied alone into a new empty folder and started there, a
Python checker with the interpreter that runs this test and -I, the shell
checker with bash, with a PATH that names 1 empty folder and no other
variable. So no file that a checker reads is there, and no program that it
starts can be found: a checker that needs a file or a program before it
refuses fails on that and does not meet the refusal below.

For each checker that OTHERS does not name, and for each row of WORDS:

1. the exit status is 2;
2. standard output is empty;
3. standard error is exactly 1 line, which holds the first word that the
   checker does not know: for a Python checker as repr() writes it, for the
   shell checker as the %q of bash's printf writes it, so a word that holds a
   line feed still gives 1 line;
4. afterwards the folder holds the copy and nothing else.

tools/check-portable-text-sync.sh knows 3 forms: no argument, --update, and
--update --force. The rows of SHELL_WORDS are for it alone: a word after
--update that is not --force, a word after --update --force, --force without
--update, and the 2 known words written as 1 argument.

OTHERS names the 6 checkers that read their arguments today, the 4 that take
an operand and the 2 that use argparse, each with what it does today with 1
word that it does not know. They are not held to the refusal above. Each is
held to its row, so a change to what one of them does changes its row in the
same commit, and a row that names no checker fails.

What it does not verify
-----------------------

- A read that succeeds where nothing is there, such as a test for whether a
  file exists, or the listing of a folder that may be absent. A refusal that
  stands after such a read passes.
- What a checker does with the arguments that it knows. This test starts no
  checker without an argument, and it does not start the shell checker with
  --update: tools/test-portable-text-release-date.sh does that.
- The words of a refusal, beyond the word that it names.
- A checker outside tools/, in a folder below it, or with another name, and
  the 6 checkers of OTHERS beyond their rows.

Exit codes:
  0  every case passes
  1  a case fails; each failure names its checker and the words given
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
SHELL_CHECKER = "check-portable-text-sync.sh"
BASH = shutil.which("bash")
# The seconds that 1 start of a checker may take.
TIMEOUT = 60
# The words given to each checker that OTHERS does not name, each row with the index of the first
# word that the checker does not know.
WORDS = (
    (("--no-such-option",), 0),
    (("no-such-word",), 0),
    (("--help",), 0),
    (("",), 0),
    (("line\nfeed",), 0),
    (("first", "second"), 0),
)
# More rows for SHELL_CHECKER, which knows --update, and --force after it.
SHELL_WORDS = (
    (("--updat",), 0),
    (("--force",), 0),
    (("--update --force",), 0),
    (("--update", "no-such-word"), 1),
    (("--update", ""), 1),
    (("--update", "--update"), 1),
    (("--update", "--force", "no-such-word"), 2),
    (("--update", "--force", ""), 2),
)
# How the %q of bash's printf writes the words above that it does not write as they are.
SHELL_QUOTED = {"": "''", "line\nfeed": "$'line\\nfeed'", "--update --force": "--update\\ --force"}
# The 6 checkers that read their arguments today. Each row: the exit status after 1 word that the
# checker does not know, the stream that then names the word, and the count of lines on that
# stream; the other stream is empty.
OTHERS = {
    # The word is the folder to check, and its pin cannot be read.
    "check-baseline-pin.py": (3, "stderr", 1),
    # The word is the file to read, which cannot be read.
    "check-flow-mode.py": (1, "stdout", 1),
    # argparse: a usage line, then the line of the error.
    "check-licence-names.py": (2, "stderr", 2),
    # The word is the registry to read; an operand that starts with - or names no file is refused.
    "check-orchestration-registry.py": (1, "stderr", 1),
    # Its own parser, which writes the refusal to standard output.
    "check-pr-text.py": (2, "stdout", 1),
    # argparse, as above.
    "check-skill-consistency.py": (2, "stderr", 2),
}
OTHER_WORDS = (("--no-such-option",), ("no-such-word",))


def checkers() -> list[str]:
    """The names of the checkers: each regular file of tools/ named check-*.py or check-*.sh."""
    return sorted(path.name for path in TOOLS.iterdir()
                  if path.name.startswith("check-") and path.suffix in (".py", ".sh")
                  and path.is_file() and not path.is_symlink())


def start(name: str, words: tuple[str, ...]) -> tuple[int | None, str, str, list[str]]:
    """Start a copy of the checker, alone in a new folder, with words: its exit status, or None
    when it did not end in TIMEOUT seconds, its 2 streams, and the names that the folder then holds."""
    with tempfile.TemporaryDirectory() as folder:
        alone, empty = Path(folder) / "alone", Path(folder) / "empty"
        alone.mkdir()
        empty.mkdir()
        copy = alone / name
        shutil.copyfile(TOOLS / name, copy)
        launch = [BASH] if name.endswith(".sh") else [sys.executable, "-I"]
        try:
            done = subprocess.run([*launch, str(copy), *words], cwd=str(alone), env={"PATH": str(empty)},
                                  stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8",
                                  errors="backslashreplace", timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            return None, "", "", []
        return done.returncode, done.stdout, done.stderr, sorted(entry.name for entry in alone.iterdir())


def named(name: str, word: str) -> str:
    """The word as the refusal of the checker writes it."""
    return SHELL_QUOTED.get(word, word) if name.endswith(".sh") else repr(word)


def refusal_problems(name: str, words: tuple[str, ...], unknown: int) -> list[str]:
    """What the start of the checker with words lacks of the refusal; empty when it lacks nothing."""
    status, out, err, left = start(name, words)
    if status is None:
        return [f"{words!r}: did not end in {TIMEOUT} seconds"]
    problems = []
    if status != 2:
        problems.append(f"exit status {status}, not 2")
    if out:
        problems.append(f"standard output holds {out!r}, not nothing")
    if err.count("\n") != 1 or not err.endswith("\n"):
        problems.append(f"standard error holds {err!r}, not exactly 1 line")
    elif named(name, words[unknown]) not in err:
        problems.append(f"standard error holds {err!r}, which does not name {named(name, words[unknown])}")
    if left != [name]:
        problems.append(f"the folder holds {left!r} afterwards, not the copy alone")
    return [f"{words!r}: {problem}" for problem in problems]


class CheckerArguments(unittest.TestCase):
    maxDiff = None

    def test_the_folder_holds_checkers_and_each_row_names_one(self) -> None:
        names = checkers()
        self.assertTrue(names, "tools/ holds no checker")
        self.assertIsNotNone(BASH, "bash was not found on PATH")
        for name in (SHELL_CHECKER, *OTHERS):
            self.assertIn(name, names, f"{name} is named here but is no checker of tools/")
        self.assertNotIn(SHELL_CHECKER, OTHERS)

    def test_each_checker_refuses_an_argument_that_it_does_not_know(self) -> None:
        self.assertIsNotNone(BASH, "bash was not found on PATH")
        for name in checkers():
            if name in OTHERS:
                continue
            rows = WORDS + SHELL_WORDS if name == SHELL_CHECKER else WORDS
            with self.subTest(checker=name):
                problems = [problem for words, unknown in rows for problem in refusal_problems(name, words, unknown)]
                if problems:
                    self.fail(f"{name} does not refuse an argument that it does not know:\n  " + "\n  ".join(problems))

    def test_each_other_checker_does_what_its_row_says(self) -> None:
        for name, (want_status, stream, lines) in OTHERS.items():
            for words in OTHER_WORDS:
                with self.subTest(checker=name, words=words):
                    status, out, err, left = start(name, words)
                    told, quiet = (err, out) if stream == "stderr" else (out, err)
                    self.assertEqual(status, want_status, out + err)
                    self.assertEqual(len(told.splitlines()), lines, told)
                    self.assertIn(words[0], told)
                    self.assertEqual(quiet, "")
                    self.assertEqual(left, [name])


if __name__ == "__main__":
    unittest.main()
