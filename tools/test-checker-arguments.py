#!/usr/bin/env python3
"""Test that each checker in tools/ refuses an unknown argument or does what its row says.

A checker that ignores an unknown argument runs its check, so a mistyped
option reads as a pass. This test is a guard against a checker written
without the refusal, with another one, or with a condition put into it, and
no guard against a text made to deceive it: see the rule below. The checkers
are the listing of this folder: each regular file named check-*.py or
check-*.sh that is no symbolic link.

What it verifies
----------------

The text, for each checker that OTHERS does not name: the refusal stands in
it whole, letter for letter, as its last statement or in the place of its
form, with no condition added. It does not show what those lines do when run.

- A Python checker is read as UTF-8 with the ast of the interpreter of this
  test. The test does not pass when that cannot be done, and fails on a
  carriage return, a byte order mark at the start, and a coding line whose
  encoding Python does not read as UTF-8. A statement of its module body is
  1 of 3 forms: LAST or LAST_EMIT as the last statement, or EARLY after only
  the docstring and import statements, with RUN as the last statement. Its
  form apart, the file holds the characters argv and __main__ nowhere.
- tools/check-portable-text-sync.sh: its first line of code is SHELL_SET, and
  at the next one stand the 7 lines of SHELL_REFUSAL with no line between
  them. A line of code is not empty and does not start with #.
- A checker with another text fails, and the failure prints the text to copy;
  another shell checker fails with none, since this test holds no text for
  it. Each checker of the listing is read so or stands in OTHERS.

The starts. Each checker is copied alone into a new folder, alone/, beside 1
empty folder, and started in alone/: a Python checker with the interpreter of
this test and -I, a shell checker with bash. PATH names the empty folder and
is the only variable. Standard input is a file of 1 line; the other 2 streams
are pipes that this test reads. For each checker that OTHERS does not name, a
start with no-such-word or with a row of WORDS shows 6 points, for the words
and the conditions of that start and for no other:

1. the exit status is 2;
2. standard output is empty;
3. standard error is exactly 1 line, which holds the first word that the
   checker does not know, as repr() writes it or, for the shell checker, as
   the %q of bash's printf writes it;
4. that line is the line for no-such-word, which holds that word, so written,
   once, with the word exchanged;
5. the offset of the file that is standard input is 0 afterwards;
6. afterwards this test lists 3 names and no other in the folder of the
   start: alone, in it the checker's name with the checker's bytes, and empty.

Among the rows are -h, -v, -- and --help, and rows of 1, 2, 3 and 5 words.
SHELL_WORDS holds more for the shell checker, whose forms are no argument,
--update, and --update --force: words near those, such as --updat and
--forced, an unknown word at each of its 3 places, --force alone, and the 2
known words as 1 argument. The rows of CI_WORDS and SHELL_CI_WORDS run once
more with CI=true and GITHUB_ACTIONS=true beside PATH and are held to the
same 6. Those of UNWRITABLE_WORDS and SHELL_UNWRITABLE_WORDS run 3 more times
with a standard error that takes no line: closed, on /dev/full, and a pipe
whose reading end is closed. There the shell checker is held to exit 2 and an
empty standard output, another checker to an exit that is not 0, and both to
5 and 6. For a Python checker these starts do not show that the refusal gave
the exit: a check that fails without the files of the repository gives one too.

OTHERS names the 6 checkers that read their arguments today. Each is held not
to the refusal but, for each of the 2 words of OTHER_WORDS, to its row: the
exit status, the stream that names the word, its count of lines, an empty
other stream, and the 3 names of point 6.

What it does not verify
-----------------------

The rule: nothing is held of what code does that runs before the refusal, nor
of code that such code reads. It can end the program, take a word away or
change the arguments, and pass the text and every start. 4 examples, not a
whole list: a parser such as argparse, which reads the arguments itself, that
runs the check for a word that no row has; such a word, as --verbose is,
taken out of the arguments; the arguments emptied where standard error is
closed; and standard input read with os.pread, which leaves the offset at 0.

Beside that rule: the first line of a checker, as each start names the
interpreter; a full pipe as standard error whose reader stays open, where the
refusal waits to write its line; what a checker does without an argument, and
the shell checker with --update or --update --force alone; a checker outside
tools/, in a folder below it, with a name such as check-new.bash or
check_new.py, or behind a symbolic link; and the 6 of OTHERS beyond their rows.

Exit codes, when started without an argument:
  0  every case passes
  1  a case fails or ends with an error, as it does on a host without /dev/full
"""

from __future__ import annotations

import ast
import codecs
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import tokenize
import unittest
from pathlib import Path
from typing import NamedTuple

TOOLS = Path(__file__).resolve().parent
SHELL_CHECKER = "check-portable-text-sync.sh"
BASH = shutil.which("bash")
# The seconds that 1 start of a checker may take.
TIMEOUT = 60
# The line that standard input holds at each start.
GIVEN = b"a line of standard input\n"
# The word of the first start of each checker that OTHERS does not name. The line of its refusal,
# less the word, is the frame that the line of every other row must fill with its own word.
FRAME_WORD = "no-such-word"
# The other words given to each checker that OTHERS does not name, each row with the index of the
# first word that the checker does not know.
WORDS = (
    (("--no-such-option",), 0),
    (("--help",), 0),
    (("-h",), 0),
    (("-v",), 0),
    (("--",), 0),
    (("",), 0),
    (("line\nfeed",), 0),
    (("first", "second"), 0),
    (("first", "second", "third"), 0),
    (("first", "second", "third", "fourth", "fifth"), 0),
)
# More rows for SHELL_CHECKER, which knows --update, and --force after it.
SHELL_WORDS = (
    (("--updat",), 0),
    (("--updates",), 0),
    (("--force",), 0),
    (("--update --force",), 0),
    (("--update", "no-such-word"), 1),
    (("--update", ""), 1),
    (("--update", "--update"), 1),
    (("--update", "--forc"), 1),
    (("--update", "--forced"), 1),
    (("--update", "--force", "no-such-word"), 2),
    (("--update", "--force", ""), 2),
    (("--update", "--force", "no-such-word", "second"), 2),
    (("--update", "--force", "no-such-word", "second", "third"), 2),
)
# The rows that are started once more with CI beside PATH, and what CI adds. The 3 rows of
# SHELL_CHECKER meet the refusal of its first, of its second and of its third word.
CI = {"CI": "true", "GITHUB_ACTIONS": "true"}
CI_WORDS = ((("--no-such-option",), 0),)
SHELL_CI_WORDS = ((("--update", "no-such-word"), 1), (("--update", "--force", "no-such-word"), 2))
# The rows that are started with each standard error of UNWRITABLE, where no line can be written.
UNWRITABLE = ("closed", "on /dev/full", "a pipe that nothing reads")
UNWRITABLE_WORDS = CI_WORDS
SHELL_UNWRITABLE_WORDS = SHELL_CI_WORDS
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
    # Its own parser of options with values, which writes the refusal to standard output.
    "check-pr-text.py": (2, "stdout", 1),
    # argparse, as above.
    "check-skill-consistency.py": (2, "stderr", 2),
}
OTHER_WORDS = (("--no-such-option",), ("no-such-word",))
# The refusal of a Python checker, letter for letter. A new checker ends with LAST.
LAST = '''\
if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(f"{sys.argv[0]}: unknown argument {sys.argv[1]!r}; this check takes no argument", file=sys.stderr)
        sys.exit(2)
    sys.exit(main())'''
# The same for a checker that writes its lines through an emit of its own, as check-plugin-distribution.py does.
LAST_EMIT = '''\
if __name__ == "__main__":
    if len(sys.argv) > 1:
        emit(f"{PROG}: unknown argument {sys.argv[1]!r}; this check takes no argument", sys.stderr)
        sys.exit(2)
    sys.exit(main())'''
# The refusal of a checker that reads modules beside it while it is imported, as check-page-metadata.py does: EARLY
# stands before that reading, after the docstring and import statements only, and RUN is the last statement.
EARLY = '''\
if __name__ == "__main__" and len(sys.argv) > 1:
    print(f"{sys.argv[0]}: unknown argument {sys.argv[1]!r}; this check takes no argument", file=sys.stderr)
    sys.exit(2)'''
RUN = '''\
if __name__ == "__main__":
    sys.exit(main())'''
# The words that stand in a Python checker only where its form holds them.
HELD_WORDS = ("argv", "__main__")
# The refusal of SHELL_CHECKER, letter for letter: SHELL_SET is its first line of code, and the 7 lines of
# SHELL_REFUSAL are the next ones, with only comments and empty lines between the 2.
SHELL_SET = b"set -euo pipefail"
SHELL_REFUSAL = rb'''refuse() {
  (trap "" PIPE; printf 'check-portable-text-sync: unknown argument %q; the forms are no argument, --update, and --update --force\n' "$1" >&2) || :
  exit 2
}
[ "$#" -lt 1 ] || [ "$1" = "--update" ] || refuse "$1"
[ "$#" -lt 2 ] || [ "$2" = "--force" ] || refuse "$2"
[ "$#" -lt 3 ] || refuse "$3"'''.split(b"\n")


class Started(NamedTuple):
    """What 1 start of a checker gave. The 2 streams are written without the path of the folder
    that the start made, so the same line reads the same at every start."""
    status: int
    out: str
    err: str
    left: list[str]
    same: bool
    read: int


def checkers() -> list[str]:
    """The names of the checkers: each regular file of tools/ named check-*.py or check-*.sh."""
    return sorted(path.name for path in TOOLS.iterdir()
                  if path.name.startswith("check-") and path.suffix in (".py", ".sh")
                  and path.is_file() and not path.is_symlink())


def whole(name: str) -> list[str]:
    """The names that the folder of a start holds when the checker wrote nothing."""
    return ["alone", os.path.join("alone", name), "empty"]


def start(name: str, words: tuple[str, ...], more: dict[str, str] | None = None, error: str = "") -> Started | None:
    """Start a copy of the checker, alone in a new folder, with words, with more beside PATH, and
    with the standard error that error names in UNWRITABLE or, without error, a pipe that is read.
    None when the checker did not end in TIMEOUT seconds."""
    with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryFile() as given, contextlib.ExitStack() as opened:
        alone, empty = Path(folder) / "alone", Path(folder) / "empty"
        alone.mkdir()
        empty.mkdir()
        copy = alone / name
        shutil.copyfile(TOOLS / name, copy)
        os.write(given.fileno(), GIVEN)
        os.lseek(given.fileno(), 0, os.SEEK_SET)
        how: dict = {"stderr": subprocess.PIPE}
        if error == "closed":
            # The child closes its descriptor 2 after subprocess has set it, just before the launch.
            how = {"stderr": subprocess.DEVNULL, "preexec_fn": lambda: os.close(2)}
        elif error == "on /dev/full":
            how = {"stderr": opened.enter_context(open("/dev/full", "wb"))}
        elif error:
            reader, writer = os.pipe()
            os.close(reader)
            opened.callback(os.close, writer)
            how = {"stderr": writer}
        launch = [BASH] if name.endswith(".sh") else [sys.executable, "-I"]
        try:
            done = subprocess.run([*launch, str(copy), *words], cwd=str(alone), env={"PATH": str(empty), **(more or {})},
                                  stdin=given, stdout=subprocess.PIPE, encoding="utf-8", errors="backslashreplace",
                                  timeout=TIMEOUT, **how)
        except subprocess.TimeoutExpired:
            return None
        left = sorted(os.path.relpath(os.path.join(top, entry), folder)
                      for top, folders, files in os.walk(folder) for entry in folders + files)
        same = left == whole(name) and copy.read_bytes() == (TOOLS / name).read_bytes()
        return Started(done.returncode, done.stdout.replace(folder, ""), (done.stderr or "").replace(folder, ""),
                       left, same, os.lseek(given.fileno(), 0, os.SEEK_CUR))


def named(name: str, word: str) -> str:
    """The word as the refusal of the checker writes it."""
    return SHELL_QUOTED.get(word, word) if name.endswith(".sh") else repr(word)


def frame_of(name: str, got: Started | None) -> list[str] | None:
    """The 2 parts of the line that the start with FRAME_WORD wrote, before the word and after it;
    None when that standard error is not 1 line that holds the word exactly once."""
    if got is None or got.err.count("\n") != 1 or not got.err.endswith("\n") or got.err.count(named(name, FRAME_WORD)) != 1:
        return None
    return got.err.split(named(name, FRAME_WORD))


def folder_problems(name: str, got: Started) -> list[str]:
    """What a start left behind or took that it may not: conditions 5 and 6 of the docstring."""
    problems = []
    if got.read:
        problems.append(f"{got.read} bytes of standard input were read, not none")
    if got.left != whole(name):
        problems.append(f"the folder of the start holds {got.left!r} afterwards, not {whole(name)!r}")
    elif not got.same:
        problems.append("the copy does not hold the bytes that it had")
    return problems


def refusal_problems(name: str, words: tuple[str, ...], unknown: int, got: Started | None, frame: list[str] | None,
                     label: str = "") -> list[str]:
    """What the start of the checker with words lacks of the refusal; empty when it lacks nothing."""
    if got is None:
        return [f"{words!r}{label}: did not end in {TIMEOUT} seconds"]
    problems = []
    if got.status != 2:
        problems.append(f"exit status {got.status}, not 2")
    if got.out:
        problems.append(f"standard output holds {got.out!r}, not nothing")
    word = named(name, words[unknown])
    if got.err.count("\n") != 1 or not got.err.endswith("\n"):
        problems.append(f"standard error holds {got.err!r}, not exactly 1 line")
    elif frame is None:
        problems.append(f"standard error holds {got.err!r}, and the place of {word} in it is not held, since the line "
                        f"for {FRAME_WORD} is not 1 line that holds {named(name, FRAME_WORD)} once")
    elif got.err != word.join(frame):
        problems.append(f"standard error holds {got.err!r}, not {word.join(frame)!r}, which names {word}")
    problems += folder_problems(name, got)
    return [f"{words!r}{label}: {problem}" for problem in problems]


def unwritable_problems(name: str, words: tuple[str, ...], error: str) -> list[str]:
    """What the start of the checker with words lacks where standard error takes no line."""
    got = start(name, words, error=error)
    label = f" with standard error {error}"
    if got is None:
        return [f"{words!r}{label}: did not end in {TIMEOUT} seconds"]
    problems = []
    if name == SHELL_CHECKER:
        if got.status != 2:
            problems.append(f"exit status {got.status}, not 2")
        if got.out:
            problems.append(f"standard output holds {got.out!r}, not nothing")
    elif got.status == 0:
        problems.append("exit status 0, which reads as a pass")
    problems += folder_problems(name, got)
    return [f"{words!r}{label}: {problem}" for problem in problems]


def python_text_problems(data: bytes) -> list[str]:
    """What the text of a Python checker lacks of the refusal; empty when it lacks nothing."""
    # Python ends a line at a carriage return too, and detect_encoding below does not: the 2 may read other lines.
    if b"\r" in data:
        return ["its text holds a carriage return, so Python and this test may read it as different lines"]
    if data.startswith(codecs.BOM_UTF8):
        return ["its text starts with a byte order mark, which this test does not take: write the file without it"]
    try:
        encoding = tokenize.detect_encoding(io.BytesIO(data).readline)[0]
    except (SyntaxError, LookupError, UnicodeError) as error:
        return [f"the encoding of its text could not be told: {error}"]
    if codecs.lookup(encoding).name != "utf-8":
        return [f"its coding line gives the encoding {encoding}: Python does not read it as UTF-8, and this test does"]
    try:
        source = data.decode("utf-8")
        body = ast.parse(source).body
    except (SyntaxError, ValueError) as error:
        return [f"its text cannot be read as Python in UTF-8: {error}"]
    texts = [ast.get_source_segment(source, node) if isinstance(node, ast.If) else None for node in body]
    if texts[-1:] in ([LAST], [LAST_EMIT]):
        forms = texts[-1:]
    elif texts[-1:] == [RUN] and EARLY in texts:
        forms = [EARLY, RUN]
        before = body[:texts.index(EARLY)]
        if before and isinstance(before[0], ast.Expr) and isinstance(getattr(before[0].value, "value", None), str):
            before = before[1:]
        if not all(isinstance(node, (ast.Import, ast.ImportFrom)) for node in before):
            return ["a statement that is neither the docstring nor an import stands before the refusal"]
    else:
        return ["no form of the refusal is the last statement of its module, letter for letter"]
    held = {word: sum(form.count(word) for form in forms) for word in HELD_WORDS}
    return [f"{word} stands {source.count(word)} times in the file, not only the {count} times of the refusal"
            for word, count in held.items() if source.count(word) != count]


def shell_text_problems(name: str, data: bytes) -> list[str]:
    """What the text of a shell checker lacks of the refusal; empty when it lacks nothing."""
    if name != SHELL_CHECKER:
        return [f"this test holds the text of 1 shell checker, {SHELL_CHECKER}, and none for {name}: add its text here"]
    lines = data.split(b"\n")
    code = [index for index, line in enumerate(lines) if line and not line.startswith(b"#")]
    if not code or lines[code[0]] != SHELL_SET:
        return [f"its first line of code is not {SHELL_SET.decode()}"]
    if len(code) < 2 or lines[code[1]:code[1] + len(SHELL_REFUSAL)] != SHELL_REFUSAL:
        return [f"its next lines of code, after {SHELL_SET.decode()}, are not the refusal, letter for letter"]
    return []


def wanted(name: str) -> str:
    """The text that a checker with this name is to hold, for the failure to print."""
    if name.endswith(".sh") and name != SHELL_CHECKER:
        return f"No text to copy stands here for {name}."
    if name.endswith(".sh"):
        return ("The text that is wanted, before every other line of code:\n"
                + b"\n".join([SHELL_SET, *SHELL_REFUSAL]).decode())
    return ("The text that is wanted, as the last statement of the file, with argv and __main__ in no other place:\n"
            + LAST + "\nLAST_EMIT, and EARLY with RUN, of this test pass as well.")


class CheckerArguments(unittest.TestCase):
    maxDiff = None

    def test_the_folder_holds_checkers_and_each_row_names_one(self) -> None:
        names = checkers()
        self.assertTrue(names, "tools/ holds no checker")
        self.assertIsNotNone(BASH, "bash was not found on PATH")
        for name in (SHELL_CHECKER, *OTHERS):
            self.assertIn(name, names, f"{name} is named here but is no checker of tools/")
        self.assertNotIn(SHELL_CHECKER, OTHERS)

    def test_the_text_of_each_checker_holds_the_refusal(self) -> None:
        names = checkers()
        others = [name for name in names if name in OTHERS]
        read = []
        for name in names:
            if name in OTHERS:
                continue
            with self.subTest(checker=name):
                data = (TOOLS / name).read_bytes()
                problems = shell_text_problems(name, data) if name.endswith(".sh") else python_text_problems(data)
                read.append(name)
                if problems:
                    self.fail(f"{name} does not hold the refusal as this test reads it:\n  " + "\n  ".join(problems)
                              + "\n" + wanted(name))
        self.assertEqual(sorted(read + others), names,
                         f"of the {len(names)} checkers of the listing, {len(read)} were read and OTHERS names {len(others)}")

    def test_each_checker_refuses_an_argument_that_it_does_not_know(self) -> None:
        self.assertIsNotNone(BASH, "bash was not found on PATH")
        for name in checkers():
            if name in OTHERS:
                continue
            shell = name == SHELL_CHECKER
            with self.subTest(checker=name):
                first = start(name, (FRAME_WORD,))
                frame = frame_of(name, first)
                problems = refusal_problems(name, (FRAME_WORD,), 0, first, frame)
                for words, unknown in WORDS + SHELL_WORDS if shell else WORDS:
                    problems += refusal_problems(name, words, unknown, start(name, words), frame)
                for words, unknown in CI_WORDS + SHELL_CI_WORDS if shell else CI_WORDS:
                    problems += refusal_problems(name, words, unknown, start(name, words, more=CI), frame, " with CI set")
                if problems:
                    self.fail(f"{name} does not refuse an argument that it does not know:\n  " + "\n  ".join(problems))

    def test_each_checker_refuses_where_standard_error_takes_no_line(self) -> None:
        self.assertIsNotNone(BASH, "bash was not found on PATH")
        for name in checkers():
            if name in OTHERS:
                continue
            rows = UNWRITABLE_WORDS + SHELL_UNWRITABLE_WORDS if name == SHELL_CHECKER else UNWRITABLE_WORDS
            with self.subTest(checker=name):
                problems = [problem for words, _ in rows for error in UNWRITABLE
                            for problem in unwritable_problems(name, words, error)]
                if problems:
                    self.fail(f"{name} does not refuse where standard error takes no line:\n  " + "\n  ".join(problems))

    def test_each_other_checker_does_what_its_row_says(self) -> None:
        for name, (want_status, stream, lines) in OTHERS.items():
            for words in OTHER_WORDS:
                with self.subTest(checker=name, words=words):
                    got = start(name, words)
                    self.assertIsNotNone(got, f"did not end in {TIMEOUT} seconds")
                    told, quiet = (got.err, got.out) if stream == "stderr" else (got.out, got.err)
                    self.assertEqual(got.status, want_status, got.out + got.err)
                    self.assertEqual(len(told.splitlines()), lines, told)
                    self.assertIn(words[0], told)
                    self.assertEqual(quiet, "")
                    self.assertEqual(got.left, whole(name))


if __name__ == "__main__":
    unittest.main()
