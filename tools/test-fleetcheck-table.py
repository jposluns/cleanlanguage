#!/usr/bin/env python3
"""Hold .fleetcheck.toml against the run lines of tools/run_all_checks.sh, and audit each narrowed check.

.fleetcheck.toml tells a shared check selector which files each check of the battery reads. No
selector reads it yet: tools/run_all_checks.sh runs every run line on every change. This guard
keeps the table true until one does, and after. It catches an honest test that reads a file
which its entry does not name. It is no fence against a test that wants to deceive.

With no argument (the parity run and the self-test, on the kind all). It fails when:
- the table cannot be read as TOML, as when 1 of its tables holds a key 2 times, or a value is
  not of the type that TYPES names for its key, such as always = "false";
- the table, a kind or a check holds a key outside KEYS, such as literals, tests or parts_file,
  or lacks a key that KEYS requires, 2 kinds or 2 checks have 1 name, or a check names a kind
  that the table does not define; after a problem of this line or of the line above, the guard
  reads no more of the table;
- the run lines of the runner and the commands of the table differ as multisets of text, where
  the text of a run line is what follows "run " on its line and the text of a command is its
  words with 1 blank between them;
- a command word is empty or holds white space, in every check, always = true or not, so that
  2 words written as 1 text, or the whole run line as 1 text, do not pass as the words of that
  line. White space is what the class [[:space:]] of the runner, which refuses such a run
  argument, holds in the C locale: a blank, a TAB, a line feed, a vertical tab, a form feed
  and a carriage return. In another locale that class may hold more, which this guard does
  not refuse;
- the table lacks the kind all with the 1 glob **, or select_all does not name the runner, this
  guard and the table;
- a command holds a word beside python3 -I or bash, 1 script of tools/ and files that the kinds
  of its check hold, such as an option or a class name, and the check is not always = true;
- a command lies outside the narrowing grammar of fleetcheck version 1, as far as this table can
  hold it, and the check is not always = true. Inside it lies python3 -I or bash, then 1 script,
  then files that the kinds of the check hold, where the script and each file is spelled as a
  plain path, is tracked, and is a regular file behind no symlink. A plain path is relative, has
  no empty part and no part . or .., holds no backslash and no control character, and has no -
  or + in front;
- git ls-files does not list the tracked files of the tree, as outside a repository or when git
  cannot start. Git starts without the variables of the caller whose names start with GIT_, so
  neither GIT_INDEX_FILE nor GIT_DIR names another index or repository to it, and a sound tree
  that git lists only with such a variable, as one that only the environment makes safe to git
  or joins to its repository, fails here;
- a command starts with a word that is neither python3, bash nor a relative path that holds a /,
  or holds a word with {files}, {base} or {merge_base} in it;
- a check outside the arrays longest_first and serial_class names another kind than all;
- a narrowed check (one that does not name all) is always = true, is not python3 -I, this
  guard and 1 tools/test-<name>.py, has kinds that do not name that test file, or has a
  glob that is neither a plain path nor FOLDER/**, or that matches no file of the tree;
- a check that names all runs through this guard, so an audited run and a narrowed check are
  the same set;
- alone = true differs from membership in serial_class;
- an entry of CLOCK_REVIEWED no longer equals a whole line of its file;
- a self-test case does not end as it must. 87 must fail: an undeclared read of a file, a
  listing of a folder, a path in the words of a child, a read through a folder descriptor, a
  module loaded from cached bytecode, a child program outside CHILD_PROGRAMS, a clock word
  outside the reviewed list, a test that exits 3, a test that a signal ends, a call of
  sqlite3.connect for a file of the kind and 1 for a database in memory, a declared link to an
  undeclared file, a file renamed out and back, a hard link made outside the tree, a worker of
  a multiprocessing Pool, a fork, a file named <unknown>, a test that an uncaught exception
  ends and a test that leaves with a text, each of these 2 with its output before those last
  words, the child word with a file outside tools/, a reviewed clock line that is gone, a
  narrowed quick check, a missing entry, an entry too many, a glob that matches no file, a
  check in a wrong order list, 2 ways, each of the keys alwyas, literals, tests and
  parts_file, a missing key, 2 checks of 1 name, a kind defined 2 times, an undefined kind, a
  word that names no file, without always, a number for kinds, for globs and for select_all, a
  command of numbers, kind as a text and as 1 table, a number as an entry and as a name,
  always and alone as a text, a table with a key 2 times, a file that is no TOML, a script
  that its command starts with no interpreter, a script that is not tracked, 1 that is a link,
  1 that is tracked and gone, and 1 each spelled through .., with a backslash, with a character
  of the C0 range, with DEL, with a character of the C1 range, with U+2028, with U+2029 and
  with an empty part, a word that UTF-8 cannot hold, a word that names a file which is not
  tracked, 1 that names a link, 1 that names a file behind a folder that is a link, 1 that
  names a file outside the kinds of its check, and 1 each spelled with
  ./, with - in front and with + in front, 2 command words written as 1 text, the whole run
  line written as 1 text and an empty command word, each in a check that is always = true, a
  word that names a tracked file of the kinds with a blank in its name, a command word with a
  TAB, with a line feed, with a vertical tab, with a form feed and with a carriage return, a
  wrapper in front of the interpreter, an
  interpreter by its absolute path, the words {files}, {base} and {merge_base}, tracked files
  that git did not list, a folder that is absent, for which git lists none, git that cannot
  start, and a script that is tracked only in the index that GIT_INDEX_FILE names and 1 only
  in the repository that GIT_DIR names. 5 sound cases must pass beside them: a probe that reads
  what its kind declares, a probe whose clock line is reviewed, a probe that formats a
  traceback and reads this guard, a table that equals its run lines, and a command with a
  tracked file of its kinds as a word.

The selector: fleetcheck version 1 is the first program that is to read the table. It is not in
this repository, and this guard does not run it. The rules on commands above are written from
its manual and are narrower than it: the program also narrows a command of python, sh or dash,
with other flags, with options that a key script_options lists and with the word {files}, and
takes git, true and false as the first word of a check that is always = true; this guard
refuses each of those or asks for always = true. Of the rules of the program, this guard holds
the grammar of the commands only. The other rules of the program on the form of the table are
not held here, though a rule above may refuse what one of them refuses. The program refuses,
for example, a schema other than 1, a kind that no check names, a glob of select_all that
matches no tracked file and, in a check that is always = true, a command word that holds a
NUL, and this guard has no rule against any of them. Whether the program takes a table, its
lint decides.

With 1 test file (an audited run). It is the run line of a narrowed check, in place of the
plain line, so the test runs once. The guard starts itself as a child with python3 -I, which
installs an audit hook and then runs the test file as the main module, with the same standard
streams and the same working folder. argv 0 is the absolute path of the test file, where a
plain run has the path of the run line. The output of the test is not captured: it goes where
the output of the guard goes. The hook records each file of the repository that the test opens,
renames or links, under the name as written and under the name that it resolves to, each
folder that it lists, the program name of each child process, each word of a child's command
that names an entry of the repository, and the audit event sqlite3.connect. A fork and a
start of multiprocessing count as children outside CHILD_PROGRAMS. A module loaded from
__pycache__ counts as its source file. The hook stays until the Python of the test ends, so it
records what an atexit handler reads.

The audited run ends with the exit status that a plain run of the test has, when that is not
0: sys.exit(300) gives 44 and sys.exit(256) gives 0 in both. 3 ends differ. An uncaught
exception gives 1 also when it is an interrupt, which ends a plain run by its signal. A signal
that ends the test gives 128 plus its number. TERM or HUP sent only to the process of the
guard ends the guard, leaves the test running and the folder of its record in TMPDIR, where a
plain run ends. The limit of that third: the runner signals the whole process group of a job,
the test included, and removes the TMPDIR of the job with its work folder. A thread that ends
by an exception leaves status 0, as in a plain run. With status 0 the audited run ends with 1
when a record lies outside the kinds of the check, a child is not in CHILD_PROGRAMS, the hook
saw the audit event sqlite3.connect, a tools/ file that was read, this guard apart, holds a
clock word outside CLOCK_REVIEWED, or the record is not whole.

Why this keeps a narrowed entry true: a change that makes a test read a new file is mostly a
change to the test file or to a file that it already reads. Such a change selects the check,
and the audited run then fails when the hook sees the new read.

Sound tests that the audited run refuses:
- A test for which the hook sees the audit event sqlite3.connect, whatever the argument of the
  call, a database in memory included. The guard cannot follow what sqlite3 opens: ATTACH
  DATABASE, for 1, raises no audit event. The check of such a test stays on the kind all.
- A test that forks or starts a process of multiprocessing. Its check stays on the kind all.
- A test that makes Python open a made-up name below the repository, as Python 3.14.4 opens
  the relative file name for which compile() raises a SyntaxError. That is a read outside the
  kinds, unless a FOLDER/** of them holds the name or the open is the one of <unknown> that
  the list below names: a plain glob must match a file.

What the guard cannot see:
- Bash programs. A narrowed check must be a Python test file.
- What a child process opens. Of a child the guard knows its program name and its words only.
  A path that a child builds, or that stands inside a longer word, is not seen, and neither is
  what a child reads through its working folder. A test file that starts itself again is such
  a child, so it cannot be audited as a whole.
- A test of existence or of type (exists, is_dir) and a stat. They raise no audit event.
- A database that a test opens with no sqlite3.connect event. dbm.gnu.open and dbm.ndbm.open
  raised no audit event on Python 3.14.4; other such ways may exist.
- What a subinterpreter of the test does. On Python 3.14.4 the hook saw neither an open nor a
  sqlite3.connect that an interpreter of concurrent.interpreters made.
- A clock read. The word scan reads whole files, not classes, and only the words of
  CLOCK_WORDS; a clock read written another way passes.
- The environment, the network, and a folder descriptor that neither os.open nor
  /proc/self/fd can resolve; the last is reported and fails the run.
- A test that writes its own record, or that writes the end line and leaves by os._exit(0).
- A run line that bash does not run, in a false condition or a here-document, and a run line
  that stands 2 times with 2 entries.
- The open of the name <unknown> in binary mode with no flags, as Python 3.14 makes it when it
  formats a traceback.
- A program that stands first in PATH under the name git and is not git: the parity run takes
  the files that it lists. An index that GIT_INDEX_FILE names and that lacks a script of the
  table: the parity run reads the index of the tree.

3 cases that, once a selector skips checks by this table, only a full run of the battery each
day finds:
1. A gate starts to read a new file only inside a child process. The change selects the check
   and its audited run, but the hook sees the words of the child alone.
2. A test comes to depend only on whether a file exists. No audit event fires.
3. A change weakens this guard, so the audited runs pass falsely. The self-test catches the
   cases that it holds and no others.

Usage: python3 -I tools/test-fleetcheck-table.py [tools/test-<name>.py]
Exit 0 when nothing fails; otherwise as above, each problem on a line that starts with FAIL.
The word --audit-child is the guard's own, for the child that it starts: with it the guard runs
only a tools/test-<name>.py, and tools/test-workflow-launch-isolation.py refuses the word in
every run line of a workflow.
"""

from __future__ import annotations

import collections
import json
import os
import py_compile
import re
import runpy
import subprocess
import sys
import tempfile
import threading
import tomllib
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GUARD = "tools/test-fleetcheck-table.py"
RUNNER = "tools/run_all_checks.sh"
TABLE = ".fleetcheck.toml"
AUDIT = ["python3", "-I", GUARD]
CHILD_MARK = "--audit-child"
TEST_FILE = re.compile(r"tools/test-[a-z0-9-]+\.py")

# For the table, a kind and a check: the keys that it may hold, and those that it must hold.
KEYS = {"table": ({"schema", "project", "select_all", "kind", "check"}, {"kind", "check"}),
        "kind": ({"name", "globs"}, {"name", "globs"}),
        "check": ({"name", "command", "kinds", "always", "alone"}, {"name", "command", "kinds"})}

# For the table, a kind and a check: the type of the value of each key that the guard reads, where
# [str] is a list of texts and [dict] a list of tables. It reads neither schema nor project.
TYPES = {"table": {"select_all": [str], "kind": [dict], "check": [dict]},
         "kind": {"name": str, "globs": [str]},
         "check": {"name": str, "command": [str], "kinds": [str], "always": bool, "alone": bool}}
TYPE_NAMES = {str: "a text", dict: "a table", bool: "true or false"}

# The narrowing grammar of fleetcheck version 1, as far as this table can hold it: the starts of a
# command inside it, the words that a selector replaces and the runner does not, the characters
# that no plain path holds, and the seconds that git has to list the tracked files.
STARTS = (["python3", "-I"], ["bash"])
PLACEHOLDERS = ("{files}", "{base}", "{merge_base}")
UNSAFE = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]")
GIT_LIMIT = 120

# The white space that no command word may hold: what the class [[:space:]], with which the
# function run of the runner refuses a run argument, holds in the C locale.
WHITE = re.compile(r"[ \t\n\v\f\r]")

# The program names that a child of an audited test may have. python3 stands for the Python that
# runs the guard, under any name. A name is added only after the checks that start it were read.
CHILD_PROGRAMS = ("python3",)

# The words that the scan of a tools/ file reads as a read of the wall clock.
CLOCK_WORDS = re.compile(r"time\.time\(|time\.time_ns\(|datetime\.now\(|\.utcnow\(|\.today\(|time\.localtime\("
                         r"|time\.gmtime\(|time\.strftime\(|time\.ctime\(|\.fromtimestamp\(|\bdate [+-]|\$\(date\b")

# The reviewed lines that hold a clock word and read no clock: (file, whole line) and the reason.
CLOCK_REVIEWED = {
    ("tools/test-release-package-dist.py", "        stamp = time.gmtime(epoch + epoch % 2)[:6]"):
        "it turns the time of a commit into a tuple and reads no clock; it stands in DistTests",
}


def covers(globs, path: str) -> bool:
    """True when a glob of globs, each **, a plain path or FOLDER/**, holds the file at path."""
    return any(glob == "**" or glob == path or (glob.endswith("/**") and path.startswith(glob[:-2]))
               for glob in globs)


def covers_folder(globs, folder: str) -> bool:
    """True when a glob of globs holds every file below folder; only ** holds the root."""
    return any(glob == "**" or (folder and glob.endswith("/**") and (folder + "/").startswith(glob[:-2]))
               for glob in globs)


def run_lines(text: str) -> list:
    """The text after "run " of each run line of the runner, a line being the text between line feeds."""
    return [line[4:] for line in text.split("\n") if line.startswith("run ")]


def order_list(text: str, name: str):
    """The entries of the array name of the runner, or None when the runner holds no such array."""
    match = re.search(r"^" + name + r'=\(\n((?:  "[^"\n]*"\n)*)\)\n', text, re.M)
    return None if match is None else re.findall(r'  "([^"\n]*)"', match.group(1))


def read_table(path: Path) -> tuple:
    """(table, problems): the table of the file at path, or {} and 1 problem when it is no TOML."""
    try:
        return tomllib.loads(path.read_bytes().decode("utf-8")), []
    except (OSError, ValueError, RecursionError) as error:
        return {}, [f"{TABLE} cannot be read as TOML: {type(error).__name__}: {' '.join(str(error).split())[:300]}"]


def types(table: dict) -> list:
    """A problem for each value of the table, of a kind or of a check that is not of the type that
    TYPES names for its key. An entry that is no table is a problem of the list that holds it."""
    problems = []
    for what in ("table", "kind", "check"):
        entries = [table] if what == "table" else table.get(what, [])
        for number, entry in enumerate(entries if isinstance(entries, list) else [], 1):
            if not isinstance(entry, dict):
                continue
            where = "the table" if what == "table" else f"{what} {entry.get('name', number)!r}"
            for key in sorted(set(TYPES[what]) & set(entry)):
                want, value = TYPES[what][key], entry[key]
                if isinstance(want, list):
                    good = isinstance(value, list) and all(type(item) is want[0] for item in value)
                    name = f"a list in which each entry is {TYPE_NAMES[want[0]]}"
                else:
                    good, name = type(value) is want, TYPE_NAMES[want]
                if not good:
                    problems.append(f"{where} holds the key {key} with a value that is not {name}")
    return problems


def shape(table: dict) -> list:
    """The problems of the value types of the table or, when it has none, those of its keys, its
    names and its named kinds."""
    problems, names = types(table), {}
    if problems:
        return problems
    for what, entries in (("table", [table]), ("kind", table.get("kind", [])), ("check", table.get("check", []))):
        allowed, needed = KEYS[what]
        names[what] = [entry.get("name") for entry in entries]
        for number, entry in enumerate(entries, 1):
            where = "the table" if what == "table" else f"{what} {entry.get('name', number)!r}"
            problems += [f"{where} holds the unknown key {key}" for key in sorted(set(entry) - allowed)]
            problems += [f"{where} lacks the key {key}" for key in sorted(needed - set(entry))]
        for name in sorted({str(name) for name in names[what] if names[what].count(name) > 1}):
            problems.append(f"more than 1 entry of {what} holds the name {name}")
    for check in table.get("check", []):
        for kind in check.get("kinds", []):
            if kind not in names["kind"]:
                problems.append(f"the check {check.get('name')!r} names the undefined kind {kind}")
    return problems


def loose(root: Path, words: list, globs: list) -> list:
    """The words of a command beside python3 -I or bash, 1 script of tools/ and the files that globs hold."""
    for start in (["python3", "-I"], ["bash"], []):
        rest = words[len(start):]
        if words[:len(start)] == start and rest and rest[0].startswith("tools/"):
            return [word for word in rest[1:] if not ((root / word).is_file() and covers(globs, word))]
    return list(words)


def git_env(environ) -> dict:
    """environ without each variable whose name starts with GIT_, so that none of them, such as
    GIT_INDEX_FILE or GIT_DIR, points git at another index or repository."""
    return {name: value for name, value in environ.items() if not name.startswith("GIT_")}


def tracked_files(root: Path, environ=None):
    """The paths that git ls-files lists from root, the index, as texts relative to root; None
    when git does not list them. Git starts with git_env of environ, or of os.environ."""
    try:
        done = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--cached"], capture_output=True,
                              timeout=GIT_LIMIT, env=git_env(os.environ if environ is None else environ))
    except (OSError, subprocess.TimeoutExpired):
        return None
    return None if done.returncode != 0 else {os.fsdecode(path) for path in done.stdout.split(b"\0") if path}


def plain(word: str) -> bool:
    """True when word is spelled as a plain path of the grammar: a text that UTF-8 can hold,
    relative, with no empty part and no part . or .., no backslash, no control character and no -
    or + in front, and not a word of PLACEHOLDERS."""
    try:
        word.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return (bool(word) and word[0] not in "/-+" and "\\" not in word and UNSAFE.search(word) is None
            and word not in PLACEHOLDERS and all(part not in ("", ".", "..") for part in word.split("/")))


def outside(root: Path, words: list, globs: list, tracked: set) -> str:
    """Why the command words lies outside the narrowing grammar, or "" when it lies inside: a start
    of STARTS, 1 script, then files that globs hold, where the script and each file is spelled as
    a plain path, is in tracked, and is a regular file below root behind no symlink."""
    for start in STARTS:
        if words[:len(start)] == start and len(words) > len(start):
            break
    else:
        return "it does not start with python3 -I or bash and then 1 script"
    for place, word in enumerate(words[len(start):]):
        what = "word" if place else "script"
        parts = word.split("/")
        if not plain(word):
            return f"the {what} {word} is not spelled as a plain path"
        if word not in tracked:
            return f"the {what} {word} is no tracked file"
        if any((root / "/".join(parts[:count])).is_symlink() for count in range(1, len(parts) + 1)):
            return f"the {what} {word} lies behind a symlink"
        if not (root / word).is_file():
            return f"the {what} {word} is no regular file"
        if place and not covers(globs, word):
            return f"the word {word} is no file of the kinds of the check"
    return ""


def clock_stale(root: Path, reviewed: dict) -> list:
    """A problem for each entry of reviewed whose line is no whole line of its file."""
    problems = []
    for (name, line), _ in sorted(reviewed.items()):
        try:
            held = (root / name).read_bytes().decode("utf-8").split("\n")
        except (OSError, UnicodeDecodeError) as error:
            problems.append(f"the reviewed clock line of {name} cannot be held against it: {type(error).__name__}")
            continue
        if line not in held:
            problems.append(f"the reviewed clock line of {name} no longer stands in it: {line.strip()[:80]}")
    return problems


def parity(root: Path, runner: str, table: dict, reviewed: dict, tracked) -> list:
    """The problems of the table against the text of the runner, the tree at root and its tracked
    files, which are None when git did not list them."""
    problems = shape(table)
    if problems:
        return problems
    if tracked is None:
        problems.append("git does not list the tracked files of the tree, so no command is held against the "
                        "narrowing grammar")
    lines = run_lines(runner)
    serial, longest = order_list(runner, "serial_class"), order_list(runner, "longest_first")
    if serial is None or longest is None:
        return ["the runner holds no serial_class or no longest_first array that this guard can read"]
    kinds = {kind["name"]: list(kind["globs"]) for kind in table["kind"]}
    checks = table["check"]
    if kinds.get("all") != ["**"]:
        problems.append("the table holds no kind all with the 1 glob **")
    for name in (RUNNER, GUARD, TABLE):
        if name not in table.get("select_all", []):
            problems.append(f"select_all does not name {name}")
    texts = [" ".join(check["command"]) for check in checks]
    want, have = collections.Counter(lines), collections.Counter(texts)
    for line in sorted(want):
        if want[line] > have[line]:
            problems.append(f"run line with no table entry: {line}")
    for text in sorted(have):
        if have[text] > want[text]:
            problems.append(f"table entry with no run line: {text}")
    for check, text in zip(checks, texts):
        name, named, words = check["name"], list(check["kinds"]), list(check["command"])
        globs = [glob for kind in named for glob in kinds[kind]]
        audited = words[:3] == AUDIT and len(words) > 3
        for word in words:
            if not word or WHITE.search(word):
                problems.append(f"the check {name} holds the command word {word!r}, which is empty or holds white "
                                "space, so its words are not those of a run line")
        if bool(check.get("alone", False)) != (text in serial):
            problems.append(f"the check {name} is in a wrong order list: alone = true and membership in "
                            "serial_class differ")
        if loose(root, words, globs) and not check.get("always", False):
            problems.append(f"the check {name} holds the word {loose(root, words, globs)[0]}, which names no file "
                            "of its kinds, and is not always = true")
        why = "" if tracked is None else outside(root, words, globs, tracked)
        if why and not check.get("always", False):
            problems.append(f"the check {name} lies outside the narrowing grammar, since {why}, and is not "
                            "always = true")
        if words[:1] not in (["python3"], ["bash"]) and ("/" not in "".join(words[:1]) or words[0].startswith("/")):
            problems.append(f"the check {name} starts with {''.join(words[:1])!r}, which is neither python3, bash "
                            "nor a relative path that holds a /")
        held = [word for word in words if any(mark in word for mark in PLACEHOLDERS)]
        if held:
            problems.append(f"the check {name} holds the word {held[0]}, which a selector replaces and the runner "
                            "does not")
        if named == ["all"]:
            if audited:
                problems.append(f"the check {name} names the kind all but runs through the guard")
            continue
        if "all" in named or not named:
            problems.append(f"the check {name} names the kind all beside another kind, or no kind")
        if text not in serial and text not in longest:
            problems.append(f"the check {name} is narrowed, but its run line is in neither longest_first nor "
                            "serial_class")
        if check.get("always", False):
            problems.append(f"the check {name} is narrowed and always = true")
        if not audited or len(words) != 4 or TEST_FILE.fullmatch(words[3]) is None:
            problems.append(f"the check {name} is narrowed, but its command is not the audited run of 1 "
                            "tools/test-<name>.py through the guard")
        elif words[3] not in globs:
            problems.append(f"the kinds of the check {name} do not name its test file {words[3]}")
        for glob in globs:
            plain = glob[:-3] if glob.endswith("/**") else glob
            if not plain or re.search(r"[*?\[\]\\]", plain) or plain.startswith("/") or ".." in plain.split("/"):
                problems.append(f"the glob {glob} of the check {name} is neither a plain path nor FOLDER/**")
            elif glob.endswith("/**"):
                if not (root / plain).is_dir() or not any(path.is_file() for path in (root / plain).rglob("*")):
                    problems.append(f"the glob {glob} of the check {name} matches no file")
            elif not (root / plain).is_file():
                problems.append(f"the glob {glob} of the check {name} matches no file")
    return problems + clock_stale(root, reviewed)


def install(report: int, root: str) -> None:
    """Install the audit hook of the child: each record goes to the descriptor report as 1 JSON
    line, once. os.open and os.close are wrapped, so that a name opened below a folder
    descriptor, which reaches the hook as a bare name, is resolved against that folder."""
    real_open, real_close = os.open, os.close
    folders, seen, local, python = {}, set(), threading.local(), os.path.realpath(sys.executable)

    def note(kind: str, text: str) -> None:
        if (kind, text) not in seen:
            seen.add((kind, text))
            try:
                os.write(report, json.dumps([kind, text]).encode("utf-8") + b"\n")
            except OSError:
                pass  # the record then lacks its end line, which fails the run

    def inside(path, base=None) -> list:
        """The path as written and what it resolves to, each as text relative to root when it lies in root."""
        path = os.fsdecode(path)
        if not os.path.isabs(path):
            path = os.path.join(os.getcwd() if base is None else base, path)
        found = []
        for full in (os.path.abspath(path), os.path.realpath(path)):
            if full == root or full.startswith(root + os.sep):
                found.append(full[len(root) + 1:].replace(os.sep, "/"))
        return found[:1] if found[1:] == found[:1] else found

    def folder_of(descriptor: int):
        try:
            return os.readlink(f"/proc/self/fd/{descriptor}")
        except OSError:
            return folders.get(descriptor)

    def opened(path, base) -> None:
        for found in inside(path, base):
            parent, _, name = found.rpartition("/")
            if parent == "__pycache__" or parent.endswith("/__pycache__"):
                stem = re.sub(r"\.(cpython|pypy)[^/]*$", "", name)
                found = parent[:-len("__pycache__")] + stem + ".py"
                note("bytecode", found)
            note("open", found)

    def child(program, words, cwd) -> None:
        program = os.fsdecode(program if program else words[0])
        name = os.path.basename(program)
        if os.path.realpath(program) == python or re.fullmatch(r"python3(\.[0-9]+)?", name):
            name = "python3"
        note("child", name)
        base = None if cwd is None else os.path.abspath(os.fsdecode(cwd))
        for word in words:
            word = os.fsdecode(word)
            if word.startswith("-"):
                word = word.partition("=")[2]
            if not word:
                continue
            for found in inside(word, base):
                full = os.path.join(root, found)
                if os.path.isdir(full):
                    note("word-folder", found)
                elif os.path.lexists(full):
                    note("word-file", found)

    def hook(event: str, args: tuple) -> None:
        if getattr(local, "busy", False):
            return
        local.busy = True
        try:
            if event == "open":
                base = getattr(local, "base", False)
                if isinstance(args[0], int) or args == ("<unknown>", "rb", 0):
                    pass  # a descriptor, or what Python 3.14 opens when it formats a traceback
                elif base is None:
                    note("lost", "an open below a folder descriptor that the guard could not resolve")
                else:
                    opened(args[0], base or None)
            elif event in ("os.listdir", "os.scandir"):
                path = "." if args[0] is None else args[0]
                if isinstance(path, int):
                    path = folder_of(path)
                if path is None:
                    note("lost", "a listing of a folder descriptor that the guard could not resolve")
                else:
                    for found in inside(path):
                        note("list", found)
            elif event in ("os.rename", "os.link"):  # the test can read the source under its new name
                base = None if args[2] == -1 else folder_of(args[2])
                if args[2] != -1 and base is None:
                    note("lost", "a rename or a link below a folder descriptor that the guard could not resolve")
                for found in inside(args[0], base):
                    if os.path.isdir(os.path.join(root, found)):
                        note("list", found)
                    else:
                        opened(os.path.join(root, found), None)
            elif event == "sqlite3.connect":  # whatever its argument: the guard reads no database name
                note("sqlite3", "a call")
            elif event == "subprocess.Popen":
                child(args[0], list(args[1]), args[2])
            elif event in ("os.exec", "os.posix_spawn"):
                child(args[0], list(args[1]), None)
            elif event == "os.spawn":
                child(args[1], list(args[2]), None)
            elif event == "os.system":
                child("sh", os.fsdecode(args[0]).split(), None)
            elif event in ("os.fork", "os.forkpty"):
                note("child", event)
            elif event == "_posixsubprocess.fork_exec":  # subprocess.Popen reports its own children above
                if any("multiprocessing" in os.fsdecode(word) for word in args[1]):
                    note("child", "multiprocessing")
        except Exception as error:  # fail closed: a record that cannot be made fails the run
            note("lost", f"the event {event} could not be recorded: {type(error).__name__}: {error}")
        finally:
            local.busy = False

    def audited_open(path, flags, mode=0o777, *, dir_fd=None):
        if dir_fd is not None:
            local.base = folder_of(dir_fd)
        try:
            descriptor = real_open(path, flags, mode, dir_fd=dir_fd)
        finally:
            base, local.base = getattr(local, "base", False), False
        if not isinstance(path, int):
            try:
                folders[descriptor] = os.path.abspath(os.path.join(base or os.getcwd(), os.fsdecode(path)))
            except Exception:
                folders.pop(descriptor, None)
        return descriptor

    def audited_close(descriptor):
        folders.pop(descriptor, None)
        return real_close(descriptor)

    os.open, os.close = audited_open, audited_close
    sys.addaudithook(hook)


def child_main(report_path: str, root: str, script: str) -> int:
    """Run the test file script as the main module under the hook; the exit status of the test."""
    report = os.open(report_path, os.O_WRONLY | os.O_APPEND)
    sys.argv = [script]
    install(report, os.path.realpath(root))
    code = 0
    try:
        runpy.run_path(os.path.abspath(script), run_name="__main__")
    except SystemExit as stop:
        code = stop.code
    except BaseException:
        sys.stdout.flush()
        traceback.print_exc()
        code = 1
    if code is None:
        code = 0
    elif not isinstance(code, int):
        sys.stdout.flush()
        print(code, file=sys.stderr)
        code = 1
    try:
        os.write(report, json.dumps(["end", str(int(code))]).encode("utf-8") + b"\n")
    except OSError:
        pass
    return int(code)


def audit(root: Path, script: str, globs: list, programs: tuple, reviewed: dict, out=None) -> tuple:
    """Run the test file under the hook from root. (status, problems, record): the exit status of
    the audited run, the problems, and the records by kind. out, when given, takes the output."""
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / "record"
        report.write_bytes(b"")
        done = subprocess.run([sys.executable, "-I", str(Path(__file__).resolve()), CHILD_MARK, str(report),
                               str(root), script], cwd=root, stdout=out, stderr=out)
        notes = [json.loads(line) for line in report.read_bytes().decode("utf-8").split("\n") if line]
    record = collections.defaultdict(list)
    for kind, text in notes:
        record[kind].append(text)
    problems = []
    if done.returncode < 0:
        problems.append(f"the test ended by signal {-done.returncode}, which is a failure")
    elif not record["end"]:
        problems.append("the record of the audited run is not whole: the test did not return to the guard")
    allowed = list(globs) + [script, GUARD]
    for path in sorted(record["open"]):
        if not (root / path).is_dir() and not covers(allowed, path):
            problems.append(f"a read outside the table: {path}")
    for path in sorted(record["list"]):
        if not covers_folder(allowed, path):
            problems.append(f"a listing outside the table: {path}/")
    for path in sorted(record["word-file"]):
        if not covers(allowed, path):
            problems.append(f"a path in the words of a child, outside the table: {path}")
    for path in sorted(record["word-folder"]):
        if not covers_folder(allowed, path):
            problems.append(f"a path in the words of a child, outside the table: {path}/")
    for name in sorted(record["child"]):
        if name not in programs:
            problems.append(f"a child program outside the reviewed list: {name}")
    if record["sqlite3"]:
        problems.append("the audit event sqlite3.connect: the guard cannot follow what sqlite3 opens, so the "
                        "check stays on the kind all")
    problems += sorted(record["lost"])
    for path in sorted((set(record["open"]) | {script}) - {GUARD}):
        if not path.startswith("tools/") or not (root / path).is_file():
            continue
        try:
            held = (root / path).read_bytes().decode("utf-8").split("\n")
        except (OSError, UnicodeDecodeError) as error:
            problems.append(f"{path} cannot be read for clock words: {type(error).__name__}")
            continue
        for number, line in enumerate(held, 1):
            if CLOCK_WORDS.search(line) and (path, line) not in reviewed:
                problems.append(f"a clock word outside the reviewed list: {path} line {number}")
    if done.returncode < 0:
        status = 128 - done.returncode
    else:
        status = done.returncode if done.returncode != 0 else (1 if problems else 0)
    return status, problems, record


# The tree of the self-test: a gate, 2 data files, a link to the second of them, a file named
# <unknown>, a file in the place of this guard that holds a clock word and, for each case, the
# probe that is audited.
PROBE = "tools/test-probe.py"
SOUND = "print('the output of the probe')\nopen('data/a.txt').close()\n"
TRACE = ("import traceback\ntry:\n    raise ValueError\nexcept ValueError:\n    traceback.format_exc()\n"
         f"open('{GUARD}').close()\n")
MOVED = "import os, tempfile\nwith tempfile.TemporaryDirectory() as tmp:\n    os.{}('data/secret.txt', tmp + '/s')\n"
FAULTS = (
    ("an undeclared read of a file", "open('data/secret.txt').close()\n", 1, "a read outside the table: data/secret.txt"),
    ("a listing of a folder", "import os\nos.listdir('data')\n", 1, "a listing outside the table: data/"),
    ("a path in the words of a child",
     "import subprocess, sys\nsubprocess.run([sys.executable, '-I', '-c', 'pass', 'data/secret.txt'], check=True)\n",
     1, "a path in the words of a child, outside the table: data/secret.txt"),
    ("a read through a folder descriptor",
     "import os\nfolder = os.open('data', os.O_RDONLY)\nos.close(os.open('secret.txt', os.O_RDONLY, dir_fd=folder))\n"
     "os.close(folder)\n", 1, "a read outside the table: data/secret.txt"),
    ("a module loaded from cached bytecode",
     "import importlib.util\nspec = importlib.util.spec_from_file_location('gate', 'tools/gate.py')\n"
     "module = importlib.util.module_from_spec(spec)\nspec.loader.exec_module(module)\n",
     1, "a read outside the table: tools/gate.py"),
    ("a child program outside the list",
     "import subprocess\ntry:\n    subprocess.run(['no-such-program-of-the-self-test'])\n"
     "except FileNotFoundError:\n    pass\n", 1, "a child program outside the reviewed list: no-such-program-of-the-self-test"),
    ("a clock word outside the reviewed list", "import time\nstamp = time.gmtime(0)\n", 1,
     "a clock word outside the reviewed list: tools/test-probe.py line 4"),
    ("a test that exits 3", "import sys\nprint('the output of the probe')\nsys.exit(3)\n", 3, None),
    ("a test that a signal ends", "import os, signal\nos.kill(os.getpid(), signal.SIGKILL)\n", 137,
     "the test ended by signal 9"),
    ("a call of sqlite3.connect for a file of the kind", "import sqlite3\nsqlite3.connect('data/a.txt').close()\n", 1,
     "the audit event sqlite3.connect"),
    ("a call of sqlite3.connect for a database in memory", "import sqlite3\nsqlite3.connect(':memory:').close()\n",
     1, "the audit event sqlite3.connect"),
    ("a declared link to an undeclared file", "open('data/link.txt').close()\n", 1,
     "a read outside the table: data/secret.txt"),
    ("a file renamed out and back",
     MOVED.format("rename") + "    open(tmp + '/s').close()\n    os.rename(tmp + '/s', 'data/secret.txt')\n", 1,
     "a read outside the table: data/secret.txt"),
    ("a hard link made outside the tree", MOVED.format("link") + "    open(tmp + '/s').close()\n", 1,
     "a read outside the table: data/secret.txt"),
    ("a worker of a multiprocessing Pool",
     "import multiprocessing\nif __name__ == '__main__':\n    with multiprocessing.Pool(1) as pool:\n"
     "        pool.map(abs, [1])\n", 1, "a child program outside the reviewed list: multiprocessing"),
    ("a fork", "import os\nchild = os.fork()\nif child == 0:\n    os._exit(0)\nos.waitpid(child, 0)\n", 1,
     "a child program outside the reviewed list: os.fork"),
    ("a file named <unknown>", "open('<unknown>', 'rb').close()\n", 1, "a read outside the table: <unknown>"),
    ("a test that an uncaught exception ends", "raise ValueError('the last words of the probe')\n", 1, None),
    ("a test that leaves with a text", "import sys\nsys.exit('the last words of the probe')\n", 1, None),
)
PLANTED_RUNNER = ('serial_class=(\n  "python3 -I tools/test-serial.py"\n)\nlongest_first=(\n'
                  '  "python3 -I tools/test-fleetcheck-table.py tools/test-probe.py"\n)\n'
                  "run python3 -I tools/test-quick.py\nrun python3 -I tools/test-fleetcheck-table.py tools/test-probe.py\n"
                  "run python3 -I tools/test-serial.py\nrun python3 -I tools/test-quick.py --check\n")


def planted_table() -> dict:
    """A sound table for PLANTED_RUNNER: a quick check, a narrowed slow check, a serial check and
    a quick check with an option."""
    return {"select_all": [RUNNER, GUARD, TABLE],
            "kind": [{"name": "all", "globs": ["**"]}, {"name": "probe", "globs": [PROBE, "data/a.txt"]}],
            "check": [{"name": "quick", "command": ["python3", "-I", "tools/test-quick.py"], "kinds": ["all"]},
                      {"name": "probe", "command": AUDIT + [PROBE], "kinds": ["probe"]},
                      {"name": "serial", "command": ["python3", "-I", "tools/test-serial.py"], "kinds": ["all"],
                       "alone": True},
                      {"name": "option", "command": ["python3", "-I", "tools/test-quick.py", "--check"],
                       "kinds": ["all"], "always": True}]}


def planted_faults() -> list:
    """(label, table, words that a problem must hold) for each planted fault of the table."""
    faults = []
    table = planted_table()
    table["check"][0]["kinds"] = ["probe"]
    faults.append(("a narrowed quick check", table, "is narrowed, but its run line is in neither"))
    table = planted_table()
    del table["check"][0]
    faults.append(("a missing entry", table, "run line with no table entry: python3 -I tools/test-quick.py"))
    table = planted_table()
    table["check"].append({"name": "more", "command": ["python3", "-I", "tools/test-more.py"], "kinds": ["all"]})
    faults.append(("an entry too many", table, "table entry with no run line: python3 -I tools/test-more.py"))
    table = planted_table()
    table["kind"][1]["globs"].append("data/absent.txt")
    faults.append(("a glob that matches no file", table, "the glob data/absent.txt of the check probe matches no file"))
    table = planted_table()
    table["check"][2]["alone"] = False
    faults.append(("a serial check that is not alone", table, "the check serial is in a wrong order list"))
    table = planted_table()
    table["check"][0]["alone"] = True
    faults.append(("an alone check outside serial_class", table, "the check quick is in a wrong order list"))
    for key in ("alwyas", "literals", "tests", "parts_file"):
        table = planted_table()
        table["check"][0][key] = True
        faults.append((f"the key {key}", table, f"check 'quick' holds the unknown key {key}"))
    table = planted_table()
    del table["check"][0]["kinds"]
    faults.append(("a missing key", table, "check 'quick' lacks the key kinds"))
    table = planted_table()
    table["check"][2]["name"] = "quick"
    faults.append(("2 checks of 1 name", table, "more than 1 entry of check holds the name quick"))
    table = planted_table()
    table["kind"].append({"name": "probe", "globs": [PROBE]})
    faults.append(("a kind defined 2 times", table, "more than 1 entry of kind holds the name probe"))
    table = planted_table()
    table["check"][0]["kinds"] = ["all", "none"]
    faults.append(("an undefined kind", table, "the check 'quick' names the undefined kind none"))
    table = planted_table()
    del table["check"][3]["always"]
    faults.append(("a word that names no file, without always", table, "the check option holds the word --check"))
    for label, what, key, value, name in (("a number for kinds", "check", "kinds", 1, "a list"),
                                          ("a number for globs", "kind", "globs", 1, "a list"),
                                          ("a command of numbers", "check", "command", [1, 2], "a list"),
                                          ("a number as a name", "check", "name", 1, "a text"),
                                          ("always as a text", "check", "always", "false", "true or false"),
                                          ("alone as a text", "check", "alone", "true", "true or false")):
        table = planted_table()
        table[what][0][key] = value
        where = f"{what} {table[what][0]['name']!r}"
        faults.append((label, table, f"{where} holds the key {key} with a value that is not {name}"))
    for label, key, value in (("a number for select_all", "select_all", 1), ("kind as a text", "kind", "all"),
                              ("kind as 1 table", "kind", {"name": "all", "globs": ["**"]}),
                              ("a number as an entry", "check", [1])):
        table = planted_table()
        table[key] = value
        faults.append((label, table, f"the table holds the key {key} with a value that is not a list"))
    return faults


# The files of the self-test tree that count as tracked. data/secret.txt and tools/test-new.py
# stand in the tree and are not among them; tools/test-gone.py is among them and not in the tree.
PLANTED_TRACKED = frozenset({GUARD, PROBE, "tools/test-quick.py", "tools/test-serial.py", "tools/test-link.py",
                             "tools/test-gone.py", "data/a.txt", "data/a b.txt", "data/link.txt", "linked/a.txt",
                             "-a.txt", "+a.txt"})
QUICK = ["python3", "-I", "tools/test-quick.py"]
GRAMMAR_FAULTS = (
    ("a script that its command starts with no interpreter", ["tools/test-quick.py"], False,
     "it does not start with python3 -I or bash"),
    ("a script that is not tracked", ["python3", "-I", "tools/test-new.py"], False,
     "the script tools/test-new.py is no tracked file"),
    ("a script that is a link", ["python3", "-I", "tools/test-link.py"], False,
     "the script tools/test-link.py lies behind a symlink"),
    ("a script that is tracked and gone", ["python3", "-I", "tools/test-gone.py"], False,
     "the script tools/test-gone.py is no regular file"),
    ("a script spelled through ..", ["python3", "-I", "tools/../tools/test-quick.py"], False,
     "the script tools/../tools/test-quick.py is not spelled as a plain path"),
    ("a script spelled with a backslash", ["python3", "-I", "tools/test\\quick.py"], False,
     "the script tools/test\\quick.py is not spelled as a plain path"),
    ("a script spelled with a character of the C0 range", ["python3", "-I", "tools/test\x1fquick.py"], False,
     "the script tools/test\x1fquick.py is not spelled as a plain path"),
    ("a script spelled with DEL", ["python3", "-I", "tools/test\x7fquick.py"], False,
     "the script tools/test\x7fquick.py is not spelled as a plain path"),
    ("a script spelled with a character of the C1 range", ["python3", "-I", "tools/test\x9fquick.py"], False,
     "the script tools/test\x9fquick.py is not spelled as a plain path"),
    ("a script spelled with U+2028", ["python3", "-I", "tools/test\u2028quick.py"], False,
     "the script tools/test\u2028quick.py is not spelled as a plain path"),
    ("a script spelled with U+2029", ["python3", "-I", "tools/test\u2029quick.py"], False,
     "the script tools/test\u2029quick.py is not spelled as a plain path"),
    ("a script spelled with an empty part", ["python3", "-I", "tools//test-quick.py"], False,
     "the script tools//test-quick.py is not spelled as a plain path"),
    ("a word that names a file which is not tracked", QUICK + ["data/secret.txt"], False,
     "the word data/secret.txt is no tracked file"),
    ("a word that names a link", QUICK + ["data/link.txt"], False, "the word data/link.txt lies behind a symlink"),
    ("a word that names a file behind a folder that is a link", QUICK + ["linked/a.txt"], False,
     "the word linked/a.txt lies behind a symlink"),
    ("a word spelled with ./", QUICK + ["./data/a.txt"], False,
     "the word ./data/a.txt is not spelled as a plain path"),
    ("a word with - in front", QUICK + ["-a.txt"], False, "the word -a.txt is not spelled as a plain path"),
    ("a word with + in front", QUICK + ["+a.txt"], False, "the word +a.txt is not spelled as a plain path"),
    ("2 command words written as 1 text", ["python3", "-I", "tools/test-quick.py --main"], True,
     "the check quick holds the command word 'tools/test-quick.py --main', which is empty or holds white space"),
    ("the whole run line written as 1 text", ["python3 -I tools/test-quick.py --main"], True,
     "the check quick holds the command word 'python3 -I tools/test-quick.py --main', which is empty or holds "
     "white space"),
    ("an empty command word", QUICK + ["", "--main"], True,
     "the check quick holds the command word '', which is empty or holds white space"),
    ("a word that names a tracked file of the kinds with a blank in its name", QUICK + ["data/a b.txt"], False,
     "the check quick holds the command word 'data/a b.txt', which is empty or holds white space"),
    ("a wrapper in front of the interpreter", ["env"] + QUICK, True, "starts with 'env'"),
    ("an interpreter by its absolute path", ["/usr/bin/python3", "-I", "tools/test-quick.py"], True,
     "starts with '/usr/bin/python3'"),
    ("the word {files}", QUICK + ["{files}"], True, "holds the word {files}"),
    ("the word {base}", QUICK + ["{base}"], True, "holds the word {base}"),
    ("the word {merge_base}", QUICK + ["{merge_base}"], True, "holds the word {merge_base}"),
)


def grammar_case(command: list, always: bool) -> tuple:
    """(runner, table): the planted runner and its table with command as the first run line and
    as the first check, so that the table equals its run lines."""
    table = planted_table()
    table["check"][0]["command"] = list(command)
    if always:
        table["check"][0]["always"] = True
    return PLANTED_RUNNER.replace("run python3 -I tools/test-quick.py\n", f"run {' '.join(command)}\n"), table


def self_test(failures: list) -> int:
    """The self-test cases; each failure is added to failures. The count of the cases."""
    cases = 0
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve() / "tree"
        (root / "tools").mkdir(parents=True)
        (root / "data").mkdir()
        (root / "data" / "a.txt").write_text("a\n", encoding="utf-8")
        (root / "data" / "secret.txt").write_text("secret\n", encoding="utf-8")
        (root / "data" / "link.txt").symlink_to("secret.txt")
        (root / "<unknown>").write_text("a real file\n", encoding="utf-8")
        (root / GUARD).write_text("stamp = time.gmtime(0)\n", encoding="utf-8")
        (root / "tools" / "gate.py").write_text("VALUE = 1\n", encoding="utf-8")
        py_compile.compile(str(root / "tools" / "gate.py"), doraise=True)
        globs = [PROBE, "data/a.txt", "data/link.txt"]

        def probe(source: str, reviewed: dict) -> tuple:
            (root / PROBE).write_text(source, encoding="utf-8")
            with open(Path(tmp) / "out", "wb") as out:
                status, problems, record = audit(root, PROBE, globs, CHILD_PROGRAMS, reviewed, out)
            return status, problems, record, (Path(tmp) / "out").read_text(encoding="utf-8")

        cases += 1
        status, problems, record, output = probe(SOUND, {})
        if status != 0 or problems or "the output of the probe\n" not in output or "data/a.txt" not in record["open"]:
            failures.append(f"self-test, a sound probe: status {status}, problems {problems!r}, output {output!r}")
        cases += 1
        clock = FAULTS[6][1]
        status, problems, record, output = probe(clock, {(PROBE, "stamp = time.gmtime(0)"): "reads no clock"})
        if status != 0 or problems:
            failures.append(f"self-test, a reviewed clock line: status {status}, problems {problems!r}")
        cases += 1
        status, problems, record, output = probe(TRACE, {})
        if status != 0 or problems or GUARD not in record["open"]:
            failures.append(f"self-test, a traceback and a read of the guard: status {status}, problems {problems!r}")
        for label, source, want, words in FAULTS:
            cases += 1
            status, problems, record, output = probe(SOUND + source, {})
            if status != want or (words is not None and not any(words in problem for problem in problems)):
                failures.append(f"self-test, {label}: status {status} and problems {problems!r}, not status {want} "
                                f"and a problem that holds {words!r}")
            if label == "a module loaded from cached bytecode" and "tools/gate.py" not in record["bytecode"]:
                failures.append(f"self-test, {label}: the module was not loaded from its cached bytecode")
            if label == "a test that exits 3" and "the output of the probe\n" not in output:
                failures.append(f"self-test, {label}: the output of the failing test did not come through")
            before, last, _ = output.partition("the last words of the probe")
            if "the last words of the probe" in source and not (last and "the output of the probe\n" in before):
                failures.append(f"self-test, {label}: the output {output!r} does not hold the output of the test "
                                "before its last words")
        cases += 1
        (root / "data" / "run.py").write_text("print('the file ran')\n", encoding="utf-8")
        done = subprocess.run([sys.executable, "-I", str(Path(__file__).resolve()), CHILD_MARK,
                               str(Path(tmp) / "out"), str(root), "data/run.py"], cwd=root, capture_output=True)
        if done.returncode != 1 or b"the file ran" in done.stdout:
            failures.append(f"self-test, the child word with a file outside tools/: status {done.returncode} and "
                            f"output {done.stdout!r}, not status 1 and a file that did not run")
        (root / PROBE).write_text(SOUND, encoding="utf-8")
        for name in ("quick", "serial", "new"):
            (root / "tools" / f"test-{name}.py").write_text("", encoding="utf-8")
        (root / "tools" / "test-link.py").symlink_to("test-quick.py")
        (root / "linked").symlink_to("data")
        for name in ("-a.txt", "+a.txt", "data/a b.txt"):
            (root / name).write_text("a\n", encoding="utf-8")
        tracked = set(PLANTED_TRACKED)
        cases += 1
        found = parity(root, PLANTED_RUNNER, planted_table(), {}, tracked)
        if found:
            failures.append(f"self-test, a sound table: parity finds {found!r}")
        cases += 1
        found = parity(root, *grammar_case(QUICK + ["data/a.txt"], False), {}, tracked)
        if found:
            failures.append(f"self-test, a word that names a tracked file of the kinds: parity finds {found!r}")
        for label, table, words in planted_faults():
            cases += 1
            found = parity(root, PLANTED_RUNNER, table, {}, tracked)
            if not any(words in problem for problem in found):
                failures.append(f"self-test, {label}: parity finds {found!r}, no problem that holds {words!r}")
        for label, command, always, words in GRAMMAR_FAULTS:
            cases += 1
            found = parity(root, *grammar_case(command, always), {}, tracked)
            if len(found) != 1 or words not in found[0]:
                failures.append(f"self-test, {label}: parity finds {found!r}, not 1 problem that holds {words!r}")
        # A line feed ends a run line, so its case holds 2 problems of the multisets beside its own.
        for label, mark in (("a TAB", "\t"), ("a line feed", "\n"), ("a vertical tab", "\v"), ("a form feed", "\f"),
                            ("a carriage return", "\r")):
            cases += 1
            word = f"--ma{mark}in"
            words = f"the check quick holds the command word {word!r}, which is empty or holds white space"
            found = parity(root, *grammar_case(QUICK + [word], True), {}, tracked)
            if not any(words in problem for problem in found):
                failures.append(f"self-test, a command word with {label}: parity finds {found!r}, no problem that "
                                f"holds {words!r}")
        cases += 1
        if plain("tools/test-\udc80quick.py") or not plain("tools/test-quick.py"):
            failures.append("self-test, a word that UTF-8 cannot hold: plain takes it, or refuses "
                            "tools/test-quick.py")
        cases += 1
        why = outside(root, QUICK + ["tools/test-serial.py"], [PROBE], tracked)
        if why != "the word tools/test-serial.py is no file of the kinds of the check":
            failures.append(f"self-test, a word that names a file outside the kinds of its check: outside gives "
                            f"{why!r}")
        cases += 1
        found = parity(root, PLANTED_RUNNER, planted_table(), {}, None)
        if len(found) != 1 or "git does not list the tracked files" not in found[0]:
            failures.append(f"self-test, tracked files that git did not list: parity finds {found!r}")
        cases += 1
        if tracked_files(root / "absent") is not None:
            failures.append("self-test, a folder that is absent: tracked_files gives a list")
        for label, text in (("a table with a key 2 times", '[[kind]]\nname = "all"\nname = "all"\n'),
                            ("a file that is no TOML", "this is no TOML\n")):
            cases += 1
            (Path(tmp) / "table").write_text(text, encoding="utf-8")
            table, found = read_table(Path(tmp) / "table")
            if table or len(found) != 1 or "cannot be read as TOML" not in found[0]:
                failures.append(f"self-test, {label}: read_table gives {table!r} and {found!r}, not no table and "
                                "1 problem")
        cases += 1
        found = parity(root, PLANTED_RUNNER, planted_table(), {(PROBE, "a line that is gone"): "none"}, tracked)
        if not any("no longer stands in it" in problem for problem in found):
            failures.append(f"self-test, a reviewed clock line that is gone: parity finds {found!r}")
        # The tree becomes a repository that tracks own. Another index, and the index of a twin
        # repository, track tools/test-new.py too, and no variable may point git at either.
        own = [GUARD, PROBE, "tools/test-quick.py", "tools/test-serial.py", "data/a.txt"]
        elsewhere = {"GIT_INDEX_FILE": str(Path(tmp) / "index"), "GIT_DIR": str(Path(tmp) / "twin" / ".git")}
        steps = [(["init"], {}), (["add", "--", *own], {}), (["init", str(Path(tmp) / "twin")], {})]
        steps += [(["add", "--", *own, "tools/test-new.py"], {name: value}) for name, value in elsewhere.items()]
        quiet = {**git_env(os.environ), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        try:
            for words, more in steps:
                subprocess.run(["git", "-C", str(root), *words], check=True, capture_output=True, timeout=GIT_LIMIT,
                               env={**quiet, **more})
        except (OSError, subprocess.SubprocessError) as error:
            failures.append(f"self-test, git did not make the repositories of the last 3 cases: {type(error).__name__}")
        # Git that cannot start, in a tree that is now a repository, where a git that starts gives a list.
        cases += 1
        if tracked_files(root) is None or tracked_files(root, {"PATH": str(root / "absent")}) is not None:
            failures.append("self-test, git that cannot start: tracked_files gives no list with the PATH of the "
                            "caller, or a list with a PATH that holds no git")
        for name, value in elsewhere.items():
            cases += 1
            found = parity(root, *grammar_case(["python3", "-I", "tools/test-new.py"], False), {},
                           tracked_files(root, {**os.environ, name: value}))
            if len(found) != 1 or "the script tools/test-new.py is no tracked file" not in found[0]:
                failures.append(f"self-test, a script that is tracked only where {name} names: parity finds "
                                f"{found!r}, not 1 problem that holds 'tools/test-new.py is no tracked file'")
    return cases


def main(argv: list) -> int:
    if argv[:1] == [CHILD_MARK]:
        if len(argv) != 4 or TEST_FILE.fullmatch(argv[3]) is None:
            print(f"FAIL: {CHILD_MARK} takes a record, a folder and 1 tools/test-<name>.py", flush=True)
            return 1
        return child_main(*argv[1:])
    table, problems = read_table(ROOT / TABLE)
    if not argv:
        failures = problems or parity(ROOT, (ROOT / RUNNER).read_bytes().decode("utf-8"), table, CLOCK_REVIEWED,
                                      tracked_files(ROOT))
        cases = self_test(failures)
        for failure in failures:
            print(f"FAIL: {failure}", flush=True)
        if failures:
            return 1
        narrowed = sum(1 for check in table["check"] if check["kinds"] != ["all"])
        print(f"OK: {len(table['check'])} table entries equal the run lines of {RUNNER}, {narrowed} narrowed "
              f"checks, {cases} self-test cases")
        return 0
    words = AUDIT + argv
    problems = problems or shape(table)
    entries = [check for check in ([] if problems else table["check"]) if check["command"] == words]
    if not problems and len(entries) != 1:
        problems = [f"{len(entries)} entries of {TABLE} hold the command {' '.join(words)}, not 1"]
    for problem in problems:
        print(f"FAIL: {problem}", flush=True)
    if problems:
        return 1
    kinds = {kind["name"]: list(kind["globs"]) for kind in table["kind"]}
    globs = [glob for kind in entries[0]["kinds"] for glob in kinds[kind]]
    sys.stdout.flush()
    status, problems, record = audit(ROOT, argv[0], globs, CHILD_PROGRAMS, CLOCK_REVIEWED)
    for problem in problems:
        print(f"FAIL: {' '.join(argv)}: {problem}", flush=True)
    files = sorted(path for path in set(record["open"]) if (ROOT / path).is_file())
    print(f"AUDIT: {' '.join(argv)}: exit status {status}; files read: {' '.join(files) or 'none'}; "
          f"folders listed: {' '.join(path + '/' for path in sorted(record['list'])) or 'none'}; child programs: "
          f"{' '.join(sorted(record['child'])) or 'none'}; paths in the words of a child: "
          f"{' '.join(sorted(record['word-file'] + [path + '/' for path in record['word-folder']])) or 'none'}",
          flush=True)
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
