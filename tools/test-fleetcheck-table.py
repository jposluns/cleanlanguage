#!/usr/bin/env python3
"""Hold .fleetcheck.toml against the run lines of tools/run_all_checks.sh, and audit each narrowed check.

.fleetcheck.toml tells a shared check selector which files each check of the battery reads. No
selector reads it yet: tools/run_all_checks.sh runs every run line on every change. This guard
keeps the table true until one does, and after.

With no argument (the parity run and the self-test, on the kind all). It fails when:
- the run lines of the runner and the commands of the table differ as multisets of text;
- the table lacks the kind all with the 1 glob **, or select_all does not name the runner, this
  guard and the table;
- a check outside the arrays longest_first and serial_class names another kind than all;
- a narrowed check (one that does not name all) is always = true, is not the audited run of 1
  tools/test-<name>.py through this guard, has kinds that do not name that test file, or has a
  glob that is neither a plain path nor FOLDER/**, or that matches no file of the tree;
- a check that names all runs through this guard, so an audited run and a narrowed check are
  the same set;
- alone = true differs from membership in serial_class;
- an entry of CLOCK_REVIEWED no longer equals a whole line of its file;
- a self-test case does not fail as it must: an undeclared read of a file, a listing of a
  folder, a path in the words of a child, a read through a folder descriptor, a module loaded
  from cached bytecode, a child program outside CHILD_PROGRAMS, a clock word outside the
  reviewed list, a reviewed clock line that is gone, a test that exits 3, a test that a signal
  ends, a narrowed quick check, a missing entry, an entry too many, a glob that matches no
  file, and a check in a wrong order list, 2 ways. 3 sound cases must pass beside them: a probe
  that reads what its kind declares, a probe whose clock line is reviewed, and a table that
  equals its run lines.

With a test file and, for a file that runs in parts, its class names (an audited run). It is
the run line of a narrowed check, in place of the plain line, so the test runs once. The guard
starts itself as a child with python3 -I, which installs an audit hook and then runs the test
file as the main module with the same arguments, the same standard streams and the same
working folder. The output of the test is not captured: it goes where the output of the guard
goes. The hook records each file of the repository that the test opens, each folder that it
lists, the program name of each child process, and each word of a child's command that names
an entry of the repository. A module loaded from __pycache__ counts as its source file. The
audited run ends with the exit status of the test when that is not 0, with 128 plus the signal
number when a signal ended the test, and with 1 when the test passed but a record lies outside
the kinds of the check, a child program is not in CHILD_PROGRAMS, a tools/ file that was read
holds a clock word outside CLOCK_REVIEWED, or the record is not whole.

Why this keeps a narrowed entry true: a test can begin to read a new file only through a
change to itself or to a file that it already reads. That change selects the check, and the
audited run then sees the new read and fails.

What the guard cannot see:
- Bash programs. A narrowed check must be a Python test file.
- What a child process opens. Of a child the guard knows its program name and its words only.
  A path that a child builds, or that stands inside a longer word, is not seen, and neither is
  what a child reads through its working folder.
- A test of existence or of type (exists, is_dir) and a stat. They raise no audit event.
- A clock read. The word scan reads whole files, not classes, and only the words of
  CLOCK_WORDS; a clock read written another way passes.
- The environment, the network, and a folder descriptor that neither os.open nor
  /proc/self/fd can resolve; the last is reported and fails the run.
- What the test does after it has returned to the guard, such as an atexit handler.

3 cases that, once a selector skips checks by this table, only a full run of the battery each
day finds:
1. A gate starts to read a new file only inside a child process. The change selects the check
   and its audited run, but the hook sees the words of the child alone.
2. A test comes to depend only on whether a file exists. No audit event fires.
3. A change weakens this guard, so the audited runs pass falsely. The self-test catches the
   cases that it holds and no others.

Usage: python3 -I tools/test-fleetcheck-table.py [tools/test-<name>.py [CLASS...]]
Exit 0 when nothing fails; otherwise as above, each problem on a line that starts with FAIL.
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


def expanded(check: dict) -> list:
    """The words of the command of a check, its {tests} word replaced by its tests."""
    words = []
    for word in check["command"]:
        words += list(check.get("tests", [])) if word == "{tests}" else [word]
    return words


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


def parity(root: Path, runner: str, table: dict, reviewed: dict) -> list:
    """The problems of the table against the text of the runner and the tree at root."""
    problems = []
    lines = run_lines(runner)
    serial, longest = order_list(runner, "serial_class"), order_list(runner, "longest_first")
    if serial is None or longest is None:
        return ["the runner holds no serial_class or no longest_first array that this guard can read"]
    kinds = {kind["name"]: list(kind["globs"]) for kind in table.get("kind", [])}
    checks = table.get("check", [])
    if kinds.get("all") != ["**"]:
        problems.append("the table holds no kind all with the 1 glob **")
    for name in (RUNNER, GUARD, TABLE):
        if name not in table.get("select_all", []):
            problems.append(f"select_all does not name {name}")
    texts = [" ".join(expanded(check)) for check in checks]
    want, have = collections.Counter(lines), collections.Counter(texts)
    for line in sorted(want):
        if want[line] > have[line]:
            problems.append(f"run line with no table entry: {line}")
    for text in sorted(have):
        if have[text] > want[text]:
            problems.append(f"table entry with no run line: {text}")
    for check, text in zip(checks, texts):
        name, named, words = check["name"], list(check["kinds"]), expanded(check)
        audited = words[:3] == AUDIT and len(words) > 3
        if bool(check.get("alone", False)) != (text in serial):
            problems.append(f"the check {name} is in a wrong order list: alone = true and membership in "
                            "serial_class differ")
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
        globs = [glob for kind in named for glob in kinds.get(kind, [])]
        if not audited or TEST_FILE.fullmatch(words[3]) is None:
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

    def inside(path, base=None):
        """The path as text relative to root when it, or what it resolves to, lies in root."""
        path = os.fsdecode(path)
        if not os.path.isabs(path):
            path = os.path.join(os.getcwd() if base is None else base, path)
        for found in (os.path.abspath(path), os.path.realpath(path)):
            if found == root:
                return ""
            if found.startswith(root + os.sep):
                return found[len(root) + 1:].replace(os.sep, "/")
        return None

    def folder_of(descriptor: int):
        try:
            return os.readlink(f"/proc/self/fd/{descriptor}")
        except OSError:
            return folders.get(descriptor)

    def opened(path, base) -> None:
        found = inside(path, base)
        if found is None:
            return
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
            found = inside(word, base)
            if found is None:
                continue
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
                if isinstance(args[0], int):
                    pass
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
                    found = inside(path)
                    if found is not None:
                        note("list", found)
            elif event == "subprocess.Popen":
                child(args[0], list(args[1]), args[2])
            elif event in ("os.exec", "os.posix_spawn"):
                child(args[0], list(args[1]), None)
            elif event == "os.spawn":
                child(args[1], list(args[2]), None)
            elif event == "os.system":
                child("sh", os.fsdecode(args[0]).split(), None)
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


def child_main(report_path: str, root: str, script: str, words: list) -> int:
    """Run the test file script as the main module under the hook; the exit status of the test."""
    report = os.open(report_path, os.O_WRONLY | os.O_APPEND)
    sys.argv = [script] + words
    install(report, os.path.realpath(root))
    code = 0
    try:
        runpy.run_path(os.path.abspath(script), run_name="__main__")
    except SystemExit as stop:
        code = stop.code
    except BaseException:
        traceback.print_exc()
        code = 1
    if code is None:
        code = 0
    elif not isinstance(code, int):
        print(code, file=sys.stderr)
        code = 1
    try:
        os.write(report, json.dumps(["end", str(int(code))]).encode("utf-8") + b"\n")
    except OSError:
        pass
    return int(code)


def audit(root: Path, script: str, words: list, globs: list, programs: tuple, reviewed: dict, out=None) -> tuple:
    """Run the test file under the hook from root. (status, problems, record): the exit status of
    the audited run, the problems, and the records by kind. out, when given, takes the output."""
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / "record"
        report.write_bytes(b"")
        done = subprocess.run([sys.executable, "-I", str(Path(__file__).resolve()), CHILD_MARK, str(report),
                               str(root), script, *words], cwd=root, stdout=out, stderr=out)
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
    problems += sorted(record["lost"])
    for path in sorted(set(record["open"]) | {script}):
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


# The tree of the self-test: a gate, 2 data files and, for each case, the probe that is audited.
PROBE = "tools/test-probe.py"
SOUND = "print('the output of the probe')\nopen('data/a.txt').close()\n"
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
)
PLANTED_RUNNER = ('serial_class=(\n  "python3 -I tools/test-serial.py"\n)\nlongest_first=(\n'
                  '  "python3 -I tools/test-fleetcheck-table.py tools/test-probe.py"\n)\n'
                  "run python3 -I tools/test-quick.py\nrun python3 -I tools/test-fleetcheck-table.py tools/test-probe.py\n"
                  "run python3 -I tools/test-serial.py\n")


def planted_table() -> dict:
    """A sound table for PLANTED_RUNNER: 1 quick check, 1 narrowed slow check and 1 serial check."""
    return {"select_all": [RUNNER, GUARD, TABLE],
            "kind": [{"name": "all", "globs": ["**"]}, {"name": "probe", "globs": [PROBE, "data/a.txt"]}],
            "check": [{"name": "quick", "command": ["python3", "-I", "tools/test-quick.py"], "kinds": ["all"]},
                      {"name": "probe", "command": AUDIT + [PROBE], "kinds": ["probe"]},
                      {"name": "serial", "command": ["python3", "-I", "tools/test-serial.py"], "kinds": ["all"],
                       "alone": True}]}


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
    return faults


def self_test(failures: list) -> int:
    """The self-test cases; each failure is added to failures. The count of the cases."""
    cases = 0
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve() / "tree"
        (root / "tools").mkdir(parents=True)
        (root / "data").mkdir()
        (root / "data" / "a.txt").write_text("a\n", encoding="utf-8")
        (root / "data" / "secret.txt").write_text("secret\n", encoding="utf-8")
        (root / "tools" / "gate.py").write_text("VALUE = 1\n", encoding="utf-8")
        py_compile.compile(str(root / "tools" / "gate.py"), doraise=True)
        globs = [PROBE, "data/a.txt"]

        def probe(source: str, reviewed: dict) -> tuple:
            (root / PROBE).write_text(source, encoding="utf-8")
            with open(Path(tmp) / "out", "wb") as out:
                status, problems, record = audit(root, PROBE, [], globs, CHILD_PROGRAMS, reviewed, out)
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
        (root / PROBE).write_text(SOUND, encoding="utf-8")
        cases += 1
        found = parity(root, PLANTED_RUNNER, planted_table(), {})
        if found:
            failures.append(f"self-test, a sound table: parity finds {found!r}")
        for label, table, words in planted_faults():
            cases += 1
            found = parity(root, PLANTED_RUNNER, table, {})
            if not any(words in problem for problem in found):
                failures.append(f"self-test, {label}: parity finds {found!r}, no problem that holds {words!r}")
        cases += 1
        found = parity(root, PLANTED_RUNNER, planted_table(), {(PROBE, "a line that is gone"): "none"})
        if not any("no longer stands in it" in problem for problem in found):
            failures.append(f"self-test, a reviewed clock line that is gone: parity finds {found!r}")
    return cases


def main(argv: list) -> int:
    if argv[:1] == [CHILD_MARK]:
        return child_main(argv[1], argv[2], argv[3], argv[4:])
    table = tomllib.loads((ROOT / TABLE).read_bytes().decode("utf-8"))
    if not argv:
        failures = parity(ROOT, (ROOT / RUNNER).read_bytes().decode("utf-8"), table, CLOCK_REVIEWED)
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
    entries = [check for check in table.get("check", []) if expanded(check) == words]
    if len(entries) != 1:
        print(f"FAIL: {len(entries)} entries of {TABLE} hold the command {' '.join(words)}, not 1", flush=True)
        return 1
    kinds = {kind["name"]: list(kind["globs"]) for kind in table.get("kind", [])}
    globs = [glob for kind in entries[0]["kinds"] for glob in kinds[kind]]
    sys.stdout.flush()
    status, problems, record = audit(ROOT, argv[0], argv[1:], globs, CHILD_PROGRAMS, CLOCK_REVIEWED)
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
