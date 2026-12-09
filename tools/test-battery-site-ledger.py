#!/usr/bin/env python3
"""Tests for tools/battery-site-ledger.py, the runtime site ledger of the battery.

Each test runs a fresh create in a temporary folder, inside a stub tree that holds a copy of
the tool, its own allowlist and an anchor file, and launches children only through that
fresh venv's own bin, so a ledger armed around this suite stays clean. The argv vectors that
carry -I without -S are built from parts at run time, as tools/test-child-launch-site.py
does, so the launch lint does not read them in this file's string constants.

test_realpath_child_is_not_recorded is a characterization, not an undo detector: it
documents the residual that an interpreter reached outside the venv bin (through realpath)
loads site unrecorded, and is expected to be inverted when that residual closes.

Residuals, named here because no test can observe them: a hook import of a module that the
plain child's start up also loads (os, sys and stat, already loaded when the hook runs, or
importlib.util, which the system site .pth files load later in the same start up) leaves
both children with the same sys.modules and the planted probe at 97, so it has no detector.
test_hook_write_failure_stops_child launches with the ledger already past the file size
cap, so it never sees the truncated first line that a capped child leaves when the ledger
is empty at launch; that line fails check's parse.
test_duplicate_site_pass_leaves_one_record fails when the hook stops caching, but on a
venv whose start up passes the .pth more than once the failure surfaces earlier, in
setUp's create (an unrecorded arming canary), not as a second record.

HookErrorTests pin the plan's fail-closed hook: each hook error ends the child with exit 97,
no program output and the stderr line of the layer that failed (the .pth guard's or the
module handler's), and leaves no record. Each allowlist validator has a test of its own
with one fault in an otherwise valid row, so dropping any one validator fails one test.
test_every_bad_row_is_named_and_no_record_is_matched pins that check names every bad row
and reports no listed launch as unlisted when the allowlist is malformed.
test_relative_backlog_row_holds_at_any_checkout_depth runs the real allowlist row for the
relative backlog path against checkouts at several depths, and
test_relative_backlog_row_is_not_widened pins the whole shape of the one <reltmp> row and
shows that a relative path that does not lead to that row's backlog file (the checkout
itself, a sibling folder, another file in a random folder) still matches no row.
test_reltmp_reads_only_mkdtemp_folders_never_the_checkout covers checkouts inside and
outside the temporary directory, DEPTHS adds a temporary directory inside the checkout, and
test_symlinked_tmp_keeps_the_folder_that_holds_the_checkout compares through a symlinked
temporary directory, and test_check_reads_its_own_temporary_root_not_its_tmpdir pins, through
check, that the root is the folder that holds DIR, never check's TMPDIR, and that a
folder name with a space, an apostrophe and a letter outside ASCII reads <tmp> at the start
of an element. SplitBatteryTests run job 0 and one job K of the build
host's split of tools/run_all_checks.sh, as the host builds them, and pin that each checks
its own ledger: a clean job removes it and a job with an unlisted launch fails; the
relative TMPDIR case pins that the venv bin on PATH is absolute. The stub tree's runner (STUB_RUNNER) gives
check the run lines its rows are judged against. test_top_level_exemption_compares_like_with_like pins that the run
line's mark, the "$*" text that run gives it, is compared with the record's raw argv joined by one space.
test_pythonpath_stub_module_does_not_replace_the_hook and
test_foreign_cached_module_stops_child pin that the hook loads only the module create wrote.
LaunchLinkTests pin that a checkout script reached through a link in a random folder, at any
depth, reads as <repo>/... from the path the hook resolved at launch, with the link kept or
removed before check, and that a link which stays inside the root keeps its text.
LocalizeTests also pin that <tmp> reads the random folder name alone, never code after a
temporary path, and that the longest host path is read first; NormalizeTests pin the
interpreter options as CPython parses them, attached arguments included, and one of them
launches the venv interpreter so CPython itself confirms the parse.
"""

from __future__ import annotations

import contextlib
import glob
import hashlib
import importlib.util
import io
import json
import os
import resource
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TOOL = REPO / "tools" / "battery-site-ledger.py"
ALLOWLIST = REPO / "tools" / "battery-site-ledger.tsv"
RUN_ALL = REPO / "tools" / "run_all_checks.sh"

FLAG_I = "-" + "I"
FLAG_S = "-" + "S"
PY_WORD = "python" + "3"
BATTERY_PID = 4194999
WRITE_LINE = "        _written = os.write(_fd, _data)\n"
ANCHOR_TEXT = PY_WORD + " one\n" + PY_WORD + " two\n" + PY_WORD + " three\nfi\n"
GUARD_LINE = "cl-site-ledger: hook import failed\n"
RECORD_LINE = "cl-site-ledger: record failed\n"
MODULES_PROGRAM = "import sys; print('\\n'.join(sorted(sys.modules)))"
# The stub tree's runner: the run lines that the rows of these tests name, and one comment
# line and one function head that are not run lines.
STUB_RUNNER = (
    "# run run-z is a comment, not a run line\n"
    "run() {\n  \"$@\"\n}\n"
    "run run-a\nrun run-b\nrun run-c  # a trailing comment\n"
    "run " + PY_WORD + " " + FLAG_I + " tools/x.py\n"
)


def load_tool():
    spec = importlib.util.spec_from_file_location("battery_site_ledger", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def cap_file_size() -> None:
    signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
    resource.setrlimit(resource.RLIMIT_FSIZE, (16, 16))


class LedgerCase(unittest.TestCase):
    rows = ""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.tree = self.tmp / "tree"
        (self.tree / "tools").mkdir(parents=True)
        self.tool = self.tree / "tools" / "battery-site-ledger.py"
        shutil.copyfile(TOOL, self.tool)
        (self.tree / "tools" / "anchor.txt").write_text(ANCHOR_TEXT, encoding="utf-8")
        (self.tree / "tools" / "run_all_checks.sh").write_text(STUB_RUNNER, encoding="utf-8")
        self.write_rows(self.rows)
        self.dir = self.tmp / "ledger"
        result = self.tool_run("create", str(self.dir))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.py = str(self.dir) + "/venv/bin/python3"
        self.ledger = self.dir / "ledger.jsonl"

    def write_rows(self, rows: str) -> None:
        (self.tree / "tools" / "battery-site-ledger.tsv").write_text(
            "# test allowlist\n" + rows, encoding="utf-8"
        )

    def tool_run(
        self, *args: str, tool: Path | None = None, cwd: Path | None = None,
        env: dict | None = None,
    ) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, "-I", "-S", str(tool or self.tool), *args],
            capture_output=True,
            text=True,
            check=False,
            cwd=None if cwd is None else str(cwd),
            env=env,
        )

    def child(self, args: list, **kwargs) -> subprocess.CompletedProcess:
        return subprocess.run([self.py, *args], capture_output=True, check=False, **kwargs)

    def records(self) -> list[dict]:
        out = []
        for line in self.ledger.read_text(encoding="ascii").splitlines():
            obj = json.loads(line)
            if obj["kind"] == "record":
                out.append(obj)
        return out

    def norm(self, record: dict) -> list[str]:
        tool = load_tool()
        return tool.normalize(record["argv"], tool.venv_bin(self.dir))

    def module_path(self, directory: Path | None = None) -> Path:
        base = str(directory or self.dir)
        found = glob.glob(base + "/venv/lib/python*/site-packages/_cl_site_ledger.py")
        self.assertEqual(len(found), 1, found)
        return Path(found[0])

    def append(self, obj: dict) -> None:
        with open(self.ledger, "a", encoding="ascii") as handle:
            handle.write(json.dumps(obj, separators=(",", ":")) + "\n")

    def check(self, battery_pid: int = BATTERY_PID) -> subprocess.CompletedProcess:
        return self.tool_run("check", str(self.dir), str(battery_pid))

    def mark(self, *args: str) -> None:
        result = self.tool_run("mark", str(self.dir), *args)
        self.assertEqual(result.returncode, 0, result.stderr)


class RecordTests(LedgerCase):
    def test_isolated_child_is_recorded(self) -> None:
        before = len(self.records())
        result = self.child([FLAG_I, "-c", "pass"])
        self.assertEqual(result.returncode, 0, result.stderr)
        records = self.records()
        self.assertEqual(len(records), before + 1)
        self.assertEqual(records[-1]["argv"], [self.py, FLAG_I, "-c", "pass"])
        argv = self.norm(records[-1])
        self.assertEqual(argv[:3], ["<venv>/python3", FLAG_I, "-c"])
        self.assertTrue(argv[3].startswith("<c:"))

    def test_no_site_child_is_not_recorded(self) -> None:
        before = len(self.records())
        result = self.child([FLAG_I, FLAG_S, "-c", "pass"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(self.records()), before)

    def test_stdin_here_document_child_is_recorded(self) -> None:
        before = len(self.records())
        script = "python3 " + FLAG_I + " -<<'EOF'\nimport os\nEOF\n"
        env = {"PATH": str(self.dir) + "/venv/bin:" + os.environ.get("PATH", "/usr/bin:/bin")}
        bash = shutil.which("bash")
        self.assertIsNotNone(bash)
        result = subprocess.run([bash, "-c", script], env=env, capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        records = self.records()
        self.assertEqual(len(records), before + 1)
        self.assertEqual(records[-1]["argv"], [PY_WORD, FLAG_I, "-"])

    def test_cleared_environment_child_is_recorded(self) -> None:
        before = len(self.records())
        result = self.child([FLAG_I, "-c", "pass"], env={})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(self.records()), before + 1)

    def test_site_main_under_no_site_is_recorded(self) -> None:
        before = len(self.records())
        result = self.child([FLAG_I, FLAG_S, "-c", "import site; site.main()"])
        self.assertEqual(result.returncode, 0, result.stderr)
        records = self.records()
        self.assertEqual(len(records), before + 1)
        self.assertEqual(self.norm(records[-1])[:3], ["<venv>/python3", FLAG_I, FLAG_S])

    def test_long_c_program_is_digested(self) -> None:
        program = "x = 1\n" * 100
        long_arg = "a" * 300
        result = self.child([FLAG_I, "-c", program, long_arg])
        self.assertEqual(result.returncode, 0, result.stderr)
        record = self.records()[-1]
        self.assertEqual(record["argv"][3:], [program, long_arg])
        argv = self.norm(record)
        self.assertEqual(len(argv), 5)
        self.assertRegex(argv[3], r"^<c:[0-9a-f]{12}>$")
        self.assertRegex(argv[4], r"^<long:[0-9a-f]{12}>$")

    def test_non_utf8_element_is_recorded(self) -> None:
        before = len(self.records())
        result = self.child([FLAG_I, "-c", "pass", b"\xff" * 300])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.ledger.read_bytes().decode("ascii")
        records = self.records()
        self.assertEqual(len(records), before + 1)
        self.assertEqual(records[-1]["argv"][4], "\udcff" * 300)
        self.assertRegex(self.norm(records[-1])[4], r"^<long:[0-9a-f]{12}>$")

    def test_realpath_child_is_not_recorded(self) -> None:
        """Characterization of the realpath residual; expected to invert when it closes."""
        before = len(self.records())
        real = os.path.realpath(self.py)
        self.assertNotEqual(os.path.dirname(real), str(self.dir) + "/venv/bin")
        result = subprocess.run([real, FLAG_I, "-c", "pass"], capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(self.records()), before)

    def test_duplicate_site_pass_leaves_one_record(self) -> None:
        lib = str(self.module_path().parent)
        before = len(self.records())
        program = "import site, sys; site.addsitedir(sys.argv[1])"
        result = self.child([FLAG_I, "-c", program, lib], text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual(len(self.records()), before + 1)

    def test_planted_module_still_shadows_stdlib_under_the_hook(self) -> None:
        tooldir = self.tmp / "tooldir"
        tooldir.mkdir()
        (tooldir / "json.py").write_text("raise SystemExit(97)\n", encoding="utf-8")
        (tooldir / "probe.py").write_text("import json\n", encoding="utf-8")
        env = dict(os.environ)
        env.pop("PYTHONSAFEPATH", None)
        before = len(self.records())
        result = subprocess.run(
            [self.py, str(tooldir / "probe.py")], capture_output=True, text=True, env=env,
            check=False,
        )
        self.assertEqual(result.returncode, 97, result.stderr)
        self.assertEqual(len(self.records()), before + 1)

    def test_hook_adds_nothing_to_sys_modules_but_its_own_name(self) -> None:
        base = self.tmp / "baseline"
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(load_tool().main(["create", str(base)]), 0, err.getvalue())
        module = self.module_path(base)
        (module.parent / "00-cl-site-ledger.pth").write_text("# unarmed\n", encoding="utf-8")
        module.unlink()
        base_py = str(base) + "/venv/bin/python3"
        runs = {}
        for name, python in (("armed", self.py), ("baseline", base_py)):
            result = subprocess.run(
                [python, FLAG_I, "-c", MODULES_PROGRAM], capture_output=True, text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, "")
            runs[name] = set(result.stdout.split())
        self.assertEqual(sorted(runs["armed"] - runs["baseline"]), ["_cl_site_ledger"])
        self.assertEqual(runs["baseline"] - runs["armed"], set())


class HookErrorTests(LedgerCase):
    """A hook error fails closed: no program text, exit 97, one stderr line, no record."""

    PROGRAM = "print('program ran')"

    def assert_stopped(self, result: subprocess.CompletedProcess, line: str) -> None:
        self.assertEqual(result.returncode, 97, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, line)

    def test_hook_write_failure_stops_child(self) -> None:
        before = self.ledger.read_bytes()
        self.assertGreater(len(before), 16)
        result = self.child([FLAG_I, "-c", self.PROGRAM], text=True, preexec_fn=cap_file_size)
        self.assert_stopped(result, RECORD_LINE)
        self.assertEqual(self.ledger.read_bytes(), before)

    def test_missing_module_stops_child(self) -> None:
        self.module_path().unlink()
        before = self.ledger.read_bytes()
        result = self.child([FLAG_I, "-c", self.PROGRAM], text=True)
        self.assert_stopped(result, GUARD_LINE)
        self.assertEqual(self.ledger.read_bytes(), before)

    def test_missing_ledger_stops_child(self) -> None:
        self.ledger.unlink()
        result = self.child([FLAG_I, "-c", self.PROGRAM], text=True)
        self.assert_stopped(result, RECORD_LINE)
        self.assertFalse(self.ledger.exists())

    def test_hook_error_stops_child(self) -> None:
        module = self.module_path()
        text = module.read_text(encoding="utf-8")
        self.assertIn(WRITE_LINE, text)
        module.write_text(text.replace(WRITE_LINE, "        raise RuntimeError('planted')\n"),
                          encoding="utf-8")
        before = self.ledger.read_bytes()
        result = self.child([FLAG_I, "-c", self.PROGRAM], text=True)
        self.assert_stopped(result, RECORD_LINE)
        self.assertEqual(self.ledger.read_bytes(), before)

    def test_hook_error_with_stderr_closed_stops_child(self) -> None:
        """Marked: a closed fd 2 writes nothing, so these legs cannot credit the stderr line."""
        bash = shutil.which("bash")
        self.assertIsNotNone(bash)
        script = 'exec 2>&-; exec "$0" ' + FLAG_I + ' -c "print(\'program ran\')"'
        for remove in ("ledger", "module"):
            with self.subTest(remove=remove):
                (self.ledger if remove == "ledger" else self.module_path()).unlink()
                result = subprocess.run(
                    [bash, "-c", script, self.py], capture_output=True, text=True, check=False
                )
                self.assertEqual(result.returncode, 97)
                self.assertEqual(result.stdout, "")

    def test_symlinked_ledger_stops_child(self) -> None:
        """The child's append does not follow a symlink: exit 97 and the target is unchanged."""
        target = self.dir / "real.jsonl"
        self.ledger.rename(target)
        self.ledger.symlink_to(target)
        before = target.read_bytes()
        result = self.child([FLAG_I, "-c", self.PROGRAM], text=True)
        self.assert_stopped(result, RECORD_LINE)
        self.assertEqual(target.read_bytes(), before)

    def test_pythonpath_stub_module_does_not_replace_the_hook(self) -> None:
        """A module of the hook's name on PYTHONPATH, ahead of the purelib, never runs."""
        stub = self.tmp / "stub"
        stub.mkdir()
        (stub / "_cl_site_ledger.py").write_text("print('stub ran')\n", encoding="utf-8")
        env = dict(os.environ, PYTHONPATH=str(stub))
        env.pop("PYTHONSAFEPATH", None)
        before = len(self.records())
        result = self.child(["-c", self.PROGRAM], text=True, env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "program ran\n")
        records = self.records()
        self.assertEqual(len(records), before + 1)
        self.assertEqual(records[-1]["argv"], [self.py, "-c", self.PROGRAM])

    def test_foreign_cached_module_stops_child(self) -> None:
        """A _cl_site_ledger already in sys.modules from another file fails the hook."""
        lib = self.module_path().parent
        (lib / "00+foreign.pth").write_text(
            "import sys; sys.modules['_cl_site_ledger'] = type(sys)('_cl_site_ledger')\n",
            encoding="utf-8",
        )
        before = self.ledger.read_bytes()
        result = self.child([FLAG_I, "-c", self.PROGRAM], text=True)
        self.assert_stopped(result, GUARD_LINE)
        self.assertEqual(self.ledger.read_bytes(), before)

    def test_hostile_dir_name_records_and_stops(self) -> None:
        hostile = self.tmp / "o'ha\\bck"
        result = self.tool_run("create", str(hostile))
        self.assertEqual(result.returncode, 0, result.stderr)
        python = str(hostile) + "/venv/bin/python3"
        child = subprocess.run([python, FLAG_I, "-c", self.PROGRAM], capture_output=True,
                               text=True, check=False)
        self.assertEqual(child.returncode, 0, child.stderr)
        self.assertEqual(child.stdout, "program ran\n")
        lines = (hostile / "ledger.jsonl").read_text(encoding="ascii").splitlines()
        self.assertEqual(len(lines), 2, lines)
        self.module_path(hostile).unlink()
        child = subprocess.run([python, FLAG_I, "-c", self.PROGRAM], capture_output=True,
                               text=True, check=False)
        self.assert_stopped(child, GUARD_LINE)


class CreateTests(unittest.TestCase):
    def test_create_fails_when_canary_unrecorded(self) -> None:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "tools").mkdir()
        tool = tmp / "tools" / "battery-site-ledger.py"
        source = TOOL.read_text(encoding="utf-8")
        self.assertIn(WRITE_LINE, source)
        tool.write_text(
            source.replace(WRITE_LINE, "        _written = len(_data)\n"), encoding="utf-8"
        )
        result = subprocess.run(
            [sys.executable, "-I", "-S", str(tool), "create", str(tmp / "ledger")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("arming canary unrecorded", result.stderr)

    def test_create_fails_on_hook_error_exit(self) -> None:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        directory = tmp / "ledger"
        tool = load_tool()

        def stub_canary(where: Path, nonce: str) -> list[str]:
            return [sys.executable, "-I", "-S", "-c", "import os; os._exit(97)"]

        tool.canary_argv = stub_canary
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            status = tool.main(["create", str(directory)])
        self.assertEqual(status, 1)
        lines = err.getvalue().splitlines()
        self.assertEqual(len(lines), 1, lines)
        self.assertEqual(lines[0], "battery-site-ledger: arming canary exited 97")

    def test_create_refuses_nonempty_dir(self) -> None:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "x").write_text("x", encoding="utf-8")
        result = subprocess.run(
            [sys.executable, "-I", "-S", str(TOOL), "create", str(tmp)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("nonempty", result.stderr)

    def test_create_names_a_dir_that_holds_the_path_separator(self) -> None:
        """venv refuses a folder whose path holds a colon; create names it, no traceback."""
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        result = subprocess.run(
            [sys.executable, "-I", "-S", str(TOOL), "create", str(tmp / "a:b")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("cannot build the venv", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_purelib_program_names_the_venv_folder_without_site(self) -> None:
        """The program names the venv's purelib from its argument, never from the prefix of
        the interpreter that runs it. Before Python 3.14 a venv interpreter under -S keeps
        the base prefix, which site would have replaced; the base interpreter under -S here
        has that same prefix on any version, so it stands in for it."""
        tool = load_tool()
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        root = str(tmp / "venv")
        result = subprocess.run(
            [sys.executable, "-I", "-S", "-c", tool.PURELIB_PROGRAM, root],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        lib = result.stdout.strip()
        self.assertTrue(lib.startswith(root + "/lib/"), lib)
        self.assertTrue(lib.endswith("/site-packages"), lib)

    def test_create_refuses_a_purelib_outside_the_venv(self) -> None:
        """A purelib that is not inside DIR/venv is refused before the hook is written."""
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        outside = tmp / "outside"
        outside.mkdir()
        tool = load_tool()
        tool.PURELIB_PROGRAM = "print(" + repr(str(outside)) + ")"
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            status = tool.main(["create", str(tmp / "ledger")])
        self.assertEqual(status, 1)
        self.assertIn("refusing a purelib outside the venv", err.getvalue())
        self.assertEqual(sorted(os.listdir(outside)), [])


class CheckTests(LedgerCase):
    rows = "run-a\t'<venv>/python3' -I -c '<c:[0-9a-f]{12}>'\ttools/anchor.txt:2\tPROBE\ta probe\n"

    def assert_fails(self, cause: str) -> None:
        result = self.check()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(cause, result.stderr)
        self.assertIn("ledger kept at", result.stderr)
        self.assertTrue(self.dir.exists())

    def run_listed(self, status: str = "0") -> None:
        self.mark("begin", "run-a")
        result = self.child([FLAG_I, "-c", "pass"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.mark("end", status, "run-a")

    def test_check_passes_and_removes_dir(self) -> None:
        self.run_listed()
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.dir.exists())

    def test_check_accepts_a_relative_dir(self) -> None:
        """check makes a relative DIR absolute, so its closing canary reads as the canary."""
        self.run_listed()
        result = self.tool_run("check", self.dir.name, str(BATTERY_PID), cwd=self.dir.parent)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.dir.exists())

    def test_top_level_launch_is_exempt(self) -> None:
        self.write_rows("")
        self.mark("begin", "python3 -I tools/x.py")
        self.append({"kind": "record", "pid": 7, "ppid": BATTERY_PID, "executable": "e",
                     "argv": [PY_WORD, FLAG_I, "tools/x.py"]})
        self.mark("end", "1", "python3 -I tools/x.py")
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_top_level_exemption_needs_battery_ppid(self) -> None:
        self.write_rows("")
        self.mark("begin", "python3 -I tools/x.py")
        self.append({"kind": "record", "pid": 7, "ppid": BATTERY_PID + 1, "executable": "e",
                     "argv": [PY_WORD, FLAG_I, "tools/x.py"]})
        self.mark("end", "1", "python3 -I tools/x.py")
        self.assert_fails("unlisted record")

    def test_top_level_exemption_needs_matching_argv(self) -> None:
        self.write_rows("")
        self.mark("begin", "python3 -I tools/x.py")
        self.append({"kind": "record", "pid": 7, "ppid": BATTERY_PID, "executable": "e",
                     "argv": [PY_WORD, FLAG_I, "tools/y.py"]})
        self.mark("end", "1", "python3 -I tools/x.py")
        self.assert_fails("unlisted record")

    def test_top_level_record_is_still_matched_against_rows(self) -> None:
        line = PY_WORD + " " + FLAG_I + " tools/x.py"
        self.write_rows(line + "\t" + PY_WORD + r"\ \-I\ tools/x\.py"
                        + "\ttools/anchor.txt:1\tPROBE\ta row for the run line's own launch\n")
        self.mark("begin", line)
        self.append({"kind": "record", "pid": 7, "ppid": BATTERY_PID, "executable": "e",
                     "argv": [PY_WORD, FLAG_I, "tools/x.py"]})
        self.mark("end", "0", line)
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_top_level_exemption_compares_like_with_like(self) -> None:
        """The run line reads as its record does: a host path, a -c program, a long element.

        Each mark is the text that run gives it, "$*": the words bash ran, joined by one
        space, so a quoted -c program with a space loses its quotes. Each run line passes
        only if check compares the record's raw argv joined the same way, never a shell
        parse of the mark, which splits that program in two.
        """
        self.write_rows("")
        repo = str(self.tree.resolve())
        program = "import sys"
        long_arg = "a" * 300
        cases = (
            [PY_WORD, FLAG_I, repo + "/tools/x.py"],
            [PY_WORD, FLAG_I, "-c", program],
            [PY_WORD, FLAG_I, "tools/x.py", long_arg],
            [PY_WORD, FLAG_I, "tools/x.py", str(self.dir) + "/in.json"],
        )
        for pid, argv in enumerate(cases, 10):
            line = " ".join(argv)
            self.mark("begin", line)
            self.append({"kind": "record", "pid": pid, "ppid": BATTERY_PID, "executable": "e",
                         "argv": argv})
            self.mark("end", "1", line)
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_top_level_exemption_still_needs_the_same_program(self) -> None:
        self.write_rows("")
        line = " ".join([PY_WORD, FLAG_I, "-c", "import sys"])
        self.mark("begin", line)
        self.append({"kind": "record", "pid": 7, "ppid": BATTERY_PID, "executable": "e",
                     "argv": [PY_WORD, FLAG_I, "-c", "import os"]})
        self.mark("end", "1", line)
        self.assert_fails("unlisted record")

    def test_check_fails_on_row_whose_run_line_is_not_in_the_runner(self) -> None:
        """A row is stale when its run line is no run line of the runner, marked or not.

        run-z appears in the stub runner only in a comment, so it is not a run line.
        """
        self.write_rows(self.rows.replace("run-a", "run-z"))
        self.mark("begin", "run-z")
        self.mark("end", "1", "run-z")
        self.assert_fails(
            "its run line 'run-z' is not a run line of tools/run_all_checks.sh"
        )

    def test_row_of_a_runner_line_not_run_in_this_ledger_is_not_stale(self) -> None:
        """A job of a split battery runs another run line; the rows of run-a are not judged."""
        self.mark("begin", "run-b")
        self.mark("end", "0", "run-b")
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_ledger_with_only_canaries_passes(self) -> None:
        """A job that runs no run line (job 0 of a split battery) holds no launch to list."""
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.dir.exists())

    def test_check_fails_on_missing_runner(self) -> None:
        (self.tree / "tools" / "run_all_checks.sh").unlink()
        self.run_listed()
        self.assert_fails("runner unreadable")

    def test_check_fails_on_runner_line_that_is_not_shell_words(self) -> None:
        (self.tree / "tools" / "run_all_checks.sh").write_text(
            STUB_RUNNER + "run 'unclosed\n", encoding="utf-8"
        )
        self.run_listed()
        self.assert_fails("is not shell words")

    def test_runner_lines_are_read_as_bash_reads_them(self) -> None:
        """Only a line feed ends a runner line, only a # at the start of a word starts a
        comment, only a space or a tab splits words, and only a line that starts with run
        and a space (the splitter's pattern, unindented) is a run line."""
        tool = load_tool()
        runner = self.tmp / "runner.sh"
        for text, expected in (
            ("# disabled:\rrun x removed\n", set()),
            ("run a#b c\n", {"a#b c"}),
            ("run a #b c\n", {"a"}),
            ("run 'a #b' c\n", {"a #b c"}),
            ("run a\\ #b\n", {"a #b"}),
            ("run a\rb\n", {"a\rb"}),
            ("  run indented\n", set()),
            ("\trun indented\n", set()),
        ):
            with self.subTest(text=text):
                runner.write_bytes(text.encode("utf-8"))
                self.assertEqual(set(tool.runner_run_lines(runner)), expected)

    def test_check_reads_its_own_temporary_root_not_its_tmpdir(self) -> None:
        """check folds the folder that holds DIR, the root that the runner exports as
        TMPDIR, whatever TMPDIR check runs with.

        A folder under that root named as the release package suite names its own (a space,
        an apostrophe and a letter outside ASCII) reads <tmp> and matches the row; the same
        script under the folder given to check as TMPDIR keeps its text and is unlisted.
        """
        other = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, other, True)
        self.write_rows("run-c\t" + PY_WORD + r" -I '<tmp>/tools/x\.py'"
                        + "\ttools/anchor.txt:1\tPROBE\ta script in a temporary folder\n")
        self.mark("begin", "run-c")
        odd = "release-package-dist it's " + chr(0xE9) + " ab12cd34"
        for pid, script in ((8, self.dir.parent / odd / "tools" / "x.py"),
                            (9, other / "tmpabcd1234" / "tools" / "x.py")):
            self.append({"kind": "record", "pid": pid, "ppid": 1, "executable": "e",
                         "argv": [PY_WORD, FLAG_I, str(script)]})
        self.mark("end", "0", "run-c")
        result = self.tool_run("check", str(self.dir), str(BATTERY_PID),
                               env=dict(os.environ, TMPDIR=str(other)))
        self.assertEqual(result.returncode, 1, result.stderr)
        unlisted = [line for line in result.stderr.splitlines() if "unlisted record" in line]
        self.assertEqual(len(unlisted), 1, result.stderr)
        # check prints the argv shlex-joined, so the path appears quoted as shlex quotes it.
        self.assertIn(shlex.quote(str(other / "tmpabcd1234" / "tools" / "x.py")), unlisted[0])
        self.assertNotIn("stale row", result.stderr)

    def test_commented_row_after_a_carriage_return_stays_a_comment(self) -> None:
        """Only a line feed ends an allowlist line, so text after a carriage return or a
        Unicode line break inside a comment stays in that comment and lists nothing."""
        spec = importlib.util.spec_from_file_location("stub_ledger", self.tool)
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
        allowlist = self.tree / "tools" / "battery-site-ledger.tsv"
        self.assertEqual(len(tool.load_allowlist(allowlist)), 1)
        for brk in ("\r", "\x0c", "\u2028"):
            with self.subTest(brk=repr(brk)):
                self.write_rows("# disabled:" + brk + self.rows)
                self.assertEqual(tool.load_allowlist(allowlist), [])
        self.write_rows("# disabled:\r" + self.rows)
        self.run_listed()
        self.assert_fails("unlisted record under 'run-a'")

    def test_check_names_an_overflowing_repeat_and_a_nul_anchor_and_goes_on(self) -> None:
        """A repeat count past the C limit and a NUL in an ANCHOR path are bad rows, never a
        traceback, and the rows after them are still read."""
        overflow = self.rows.replace("'<venv>/python3'", "a{999999999999}")
        nul = self.rows.replace("tools/anchor.txt:2", "tools/anc\x00hor.txt:2").replace(
            "PROBE\ta probe", "PROBE\tanother probe")
        unknown = ("run-a\t" + PY_WORD + r"\ \-I\ y" + "\ttools/anchor.txt:1\tNOPE\tclass\n")
        self.write_rows(overflow + nul + unknown)
        self.run_listed()
        result = self.check()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("allowlist row 2: pattern does not compile", result.stderr)
        self.assertIn("allowlist row 3: ANCHOR file unreadable", result.stderr)
        self.assertIn("allowlist row 4: unknown CLASS 'NOPE'", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_self_reexec_is_not_exempt(self) -> None:
        self.write_rows("")
        self.mark("begin", "python3 -I tools/x.py")
        record = {"kind": "record", "pid": 7, "ppid": BATTERY_PID, "executable": "e",
                  "argv": [PY_WORD, FLAG_I, "tools/x.py"]}
        self.append(record)
        self.append(record)
        self.mark("end", "1", "python3 -I tools/x.py")
        self.assert_fails("unlisted record")

    def test_host_paths_read_as_fixed_tokens(self) -> None:
        repo = str(self.tree.resolve())
        # A folder that a child made under the battery's temporary root, the folder that
        # holds DIR.
        temp = str(self.dir.parent / "cl-ledger-ab12cd34")
        long_tail = "a" * 300
        # The long element reads <tmp> before its digest; = stands before the temporary path
        # because a name character there keeps the text (TMP_START).
        long_digest = hashlib.sha256((long_tail + "=<tmp>/x").encode()).hexdigest()[:12]
        row = ("run-c\t" + PY_WORD + " -I '<repo>/tools/x.py' '<tmp>/in.json' "
               "'<ledger>/venv/bin/python3' '<long:" + long_digest + ">'"
               "\ttools/anchor.txt:1\tPROBE\thost paths\n")
        self.write_rows(row)
        self.mark("begin", "run-c")
        self.append({"kind": "record", "pid": 8, "ppid": 1, "executable": "e",
                     "argv": [PY_WORD, FLAG_I, repo + "/tools/x.py", temp + "/in.json",
                              str(self.dir) + "/venv/bin/python3",
                              long_tail + "=" + temp + "/x"]})
        self.mark("end", "0", "run-c")
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_host_path_tokens_do_not_widen_a_row(self) -> None:
        """A token reads a whole path, never the start of a sibling (<checkout>x, <ledger>x).

        The row has a wildcard after the token, so it matches the two records only if the
        boundary after the repository root and the ledger folder is dropped.
        """
        self.write_rows("run-c\t" + PY_WORD + r"\ \-I\ '<(repo|ledger)>[^']*'"
                        + "\ttools/anchor.txt:1\tPROBE\tp\n")
        self.mark("begin", "run-c")
        for pid, sibling in ((8, str(self.tree.resolve()) + "x/tools/x.py"),
                             (9, str(self.dir) + "x/in.json")):
            self.append({"kind": "record", "pid": pid, "ppid": 1, "executable": "e",
                         "argv": [PY_WORD, FLAG_I, sibling]})
        self.mark("end", "1", "run-c")
        result = self.check()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stderr.count("unlisted record under 'run-c'"), 2, result.stderr)

    def test_pid_reused_in_a_later_run_line_is_exempt(self) -> None:
        """The first-record rule counts per run line, so a reused pid is a new top-level launch."""
        self.write_rows("")
        for script in ("tools/a.py", "tools/b.py"):
            line = PY_WORD + " " + FLAG_I + " " + script
            self.mark("begin", line)
            self.append({"kind": "record", "pid": 7, "ppid": BATTERY_PID, "executable": "e",
                         "argv": [PY_WORD, FLAG_I, script]})
            self.mark("end", "1", line)
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_check_fails_on_missing_nonce_file_as_itself(self) -> None:
        self.run_listed()
        (self.dir / "nonce").unlink()
        result = self.check()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("nonce file unreadable", result.stderr)
        self.assertNotIn("arming canary lost", result.stderr)
        self.assertNotIn("no enclosing begin mark", result.stderr)

    def test_check_fails_on_undecodable_nonce_file_as_itself(self) -> None:
        self.run_listed()
        (self.dir / "nonce").write_bytes(b"\xff" * 32 + b"\n")
        result = self.check()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("nonce file unreadable", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertNotIn("arming canary lost", result.stderr)

    def test_check_fails_on_malformed_nonce_file(self) -> None:
        self.run_listed()
        (self.dir / "nonce").write_text("abc\n", encoding="ascii")
        result = self.check()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("nonce file malformed", result.stderr)
        self.assertNotIn("arming canary lost", result.stderr)

    def test_mark_does_not_follow_a_symlinked_ledger(self) -> None:
        target = self.dir / "real.jsonl"
        self.ledger.rename(target)
        self.ledger.symlink_to(target)
        before = target.read_bytes()
        result = self.tool_run("mark", str(self.dir), "begin", "run-a")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(target.read_bytes(), before)

    def test_check_fails_on_missing_ledger(self) -> None:
        self.ledger.unlink()
        self.assert_fails("ledger missing")

    def test_check_fails_on_symlinked_ledger(self) -> None:
        target = self.dir / "real.jsonl"
        self.ledger.rename(target)
        self.ledger.symlink_to(target)
        self.assert_fails("symlink")

    def test_check_fails_on_unparsable_line(self) -> None:
        with open(self.ledger, "a", encoding="ascii") as handle:
            handle.write("not json\n")
        self.assert_fails("is not JSON")

    def test_check_fails_on_unknown_shape(self) -> None:
        self.append({"kind": "record", "pid": 1})
        self.assert_fails("known shape")

    def test_check_fails_on_a_boolean_pid_ppid_or_status(self) -> None:
        """JSON true is a Python bool, which isinstance(..., int) accepts; is_int refuses it."""
        record = {"kind": "record", "pid": 1, "ppid": 1, "executable": "e", "argv": ["x"]}
        for bad in (dict(record, pid=True), dict(record, ppid=False),
                    {"kind": "mark", "mark": "end", "status": True, "text": "run-a"}):
            with self.subTest(bad=bad):
                lines = self.ledger.read_bytes()
                self.append(bad)
                self.assert_fails("known shape")
                self.ledger.write_bytes(lines)

    def test_check_fails_on_undecodable_bytes(self) -> None:
        with open(self.ledger, "ab") as handle:
            handle.write(b"\xff\n")
        self.assert_fails("undecodable")

    def test_check_fails_on_partial_last_line(self) -> None:
        with open(self.ledger, "a", encoding="ascii") as handle:
            handle.write('{"kind":"mark"')
        self.assert_fails("partial record")

    def test_check_fails_on_lost_arming_canary(self) -> None:
        self.ledger.write_text("", encoding="ascii")
        self.assert_fails("arming canary lost")

    def test_check_fails_on_failed_closing_canary(self) -> None:
        self.module_path().unlink()
        self.assert_fails("closing canary")

    def test_check_fails_on_closing_canary_with_another_nonce(self) -> None:
        """A last record of the canary's shape but not the closing nonce is not the canary."""
        self.run_listed()
        tool = load_tool()
        entries = tool.read_ledger(self.ledger)
        entries.append({"kind": "record", "pid": 9, "ppid": 1, "executable": "e",
                        "argv": tool.canary_argv(self.dir, "0" * 32)})
        causes = tool.check_entries(self.dir, BATTERY_PID, entries, None, "f" * 32, frozenset())
        self.assertIn("closing canary unrecorded: the last ledger line is not its record", causes)

    def test_check_fails_on_unbalanced_marks(self) -> None:
        self.mark("begin", "run-a")
        self.assert_fails("unbalanced marks")

    def test_check_fails_on_nested_begin_mark(self) -> None:
        self.mark("begin", "run-a")
        self.mark("begin", "run-b")
        self.mark("end", "0", "run-b")
        self.assert_fails("unbalanced marks: begin of 'run-b' inside 'run-a'")

    def test_check_fails_on_record_without_begin(self) -> None:
        self.child([FLAG_I, "-c", "pass"])
        self.assert_fails("no enclosing begin mark")

    def test_check_fails_on_unlisted_record(self) -> None:
        self.mark("begin", "run-b")
        self.child([FLAG_I, "-c", "pass"])
        self.mark("end", "0", "run-b")
        self.assert_fails("unlisted record")

    def test_check_fails_on_stale_row_after_passing_run_line(self) -> None:
        self.mark("begin", "run-a")
        self.mark("end", "0", "run-a")
        self.assert_fails("stale row")

    def test_stale_row_allowed_after_failing_run_line(self) -> None:
        self.mark("begin", "run-a")
        self.mark("end", "1", "run-a")
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_check_fails_on_hook_error_in_closing_canary(self) -> None:
        self.run_listed()
        self.ledger.chmod(0o400)
        self.addCleanup(self.ledger.chmod, 0o600)
        if os.access(self.ledger, os.W_OK):
            self.skipTest("the ledger stays writable for this user (root)")
        self.assert_fails("closing canary exited 97")

    def test_check_fails_on_duplicate_row(self) -> None:
        self.write_rows(self.rows + self.rows)
        self.run_listed()
        self.assert_fails("duplicate row")

    def assert_row_fails(self, row: str, cause: str) -> None:
        """One fault per row, every other field valid, so each validator is credited alone."""
        self.write_rows(row)
        self.run_listed()
        self.assert_fails(cause)

    def test_check_fails_on_uncompilable_pattern(self) -> None:
        self.assert_row_fails("run-a\t(\ttools/anchor.txt:2\tPROBE\ta probe\n",
                              "pattern does not compile")

    def test_check_fails_on_wrong_field_count(self) -> None:
        self.assert_row_fails("run-a\tx\ttools/anchor.txt:2\tPROBE\n", "expected 5 tab-separated")

    def test_check_fails_on_unknown_class(self) -> None:
        self.assert_row_fails(self.rows.replace("\tPROBE\t", "\tNOPE\t"), "unknown CLASS 'NOPE'")

    def test_check_fails_on_empty_reason(self) -> None:
        self.assert_row_fails(self.rows.replace("\ta probe\n", "\t  \n"), "empty REASON")

    def test_check_fails_on_anchor_line_past_end(self) -> None:
        self.assert_row_fails(self.rows.replace("anchor.txt:2", "anchor.txt:5"),
                              "ANCHOR line missing")

    def test_check_fails_on_anchor_file_missing(self) -> None:
        self.assert_row_fails(self.rows.replace("anchor.txt:2", "absent.txt:2"),
                              "ANCHOR file missing")

    def test_check_fails_on_anchor_file_unreadable(self) -> None:
        (self.tree / "tools" / "adir").mkdir()
        self.assert_row_fails(self.rows.replace("anchor.txt:2", "adir:2"),
                              "ANCHOR file unreadable: tools/adir")

    def test_check_fails_on_stale_anchor(self) -> None:
        self.assert_row_fails(self.rows.replace("anchor.txt:2", "anchor.txt:4"),
                              "stale ANCHOR tools/anchor.txt:4")

    def test_check_fails_on_absolute_anchor_path(self) -> None:
        absolute = str(self.tree / "tools" / "anchor.txt")
        self.assert_row_fails(self.rows.replace("tools/anchor.txt", absolute),
                              "ANCHOR path is not repo-relative")

    def test_check_fails_on_parent_anchor_path(self) -> None:
        parent = "tools/../tools/anchor.txt"
        self.assert_row_fails(self.rows.replace("tools/anchor.txt", parent),
                              "ANCHOR path is not repo-relative")

    def test_anchor_on_last_line_without_line_feed_loads(self) -> None:
        (self.tree / "tools" / "nofeed.txt").write_text("fi\n" + PY_WORD + " last",
                                                        encoding="utf-8")
        self.write_rows(self.rows.replace("anchor.txt:2", "nofeed.txt:2"))
        self.run_listed()
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_check_fails_on_function_head_anchor(self) -> None:
        heads = ("def run_child(argv):", "async def run_" + PY_WORD + "(argv):",
                 "run_" + PY_WORD + "() {", "function run_" + PY_WORD + " {",
                 "    def run_child(argv):", "\tasync def run_" + PY_WORD + "(argv):",
                 "  run_" + PY_WORD + "() {", "    function run_" + PY_WORD + " {")
        (self.tree / "tools" / "heads.txt").write_text("\n".join(heads) + "\n",
                                                       encoding="utf-8")
        tool = load_tool()
        for head in heads:
            with self.subTest(head=head):
                self.assertIsNotNone(tool.ANCHOR_LAUNCH.search(head))
                self.assertIsNotNone(tool.FUNCTION_HEAD.match(head))
        # The claim is narrowed to these shapes: a name() line with no brace is a Python call
        # as often as a shell head, so it stays a launch line.
        for call in ("run_" + PY_WORD + "()", "    run_" + PY_WORD + "()"):
            with self.subTest(call=call):
                self.assertIsNone(tool.FUNCTION_HEAD.match(call))
        self.assert_row_fails(self.rows.replace("anchor.txt:2", "heads.txt:1"),
                              "stale ANCHOR tools/heads.txt:1: the line is a function head")
        self.assert_row_fails(self.rows.replace("anchor.txt:2", "heads.txt:7"),
                              "stale ANCHOR tools/heads.txt:7: the line is a function head")

    def test_check_names_a_non_ascii_digit_anchor_and_goes_on(self) -> None:
        """A superscript digit is no line number; check names that row and the next bad one."""
        bad = self.rows.replace("anchor.txt:2", "anchor.txt:²")
        unknown = ("run-a\t" + PY_WORD + r"\ \-I\ y" + "\ttools/anchor.txt:1\tNOPE\tclass\n")
        self.write_rows(bad + unknown)
        self.run_listed()
        result = self.check()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("allowlist row 2: ANCHOR is not path:line", result.stderr)
        self.assertIn("allowlist row 3: unknown CLASS 'NOPE'", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertNotIn("closing canary", result.stderr)

    def test_check_names_an_oversized_anchor_number_and_goes_on(self) -> None:
        """A line number longer than int converts is a bad row, never a traceback."""
        bad = self.rows.replace("anchor.txt:2", "anchor.txt:" + "9" * 4301)
        unknown = ("run-a\t" + PY_WORD + r"\ \-I\ y" + "\ttools/anchor.txt:1\tNOPE\tclass\n")
        self.write_rows(bad + unknown)
        self.run_listed()
        result = self.check()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("allowlist row 2: ANCHOR is not path:line", result.stderr)
        self.assertIn("allowlist row 3: unknown CLASS 'NOPE'", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertNotIn("closing canary", result.stderr)

    def test_every_bad_row_is_named_and_no_record_is_matched(self) -> None:
        """A bad allowlist fails as itself: each bad row is named, no launch reads unlisted."""
        stale = ("run-a\t" + PY_WORD + r"\ \-I\ x" + "\ttools/anchor.txt:4\tPROBE\tstale\n")
        unknown = ("run-a\t" + PY_WORD + r"\ \-I\ y" + "\ttools/anchor.txt:1\tNOPE\tclass\n")
        self.write_rows(self.rows + stale + unknown)
        self.run_listed()
        result = self.check()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("allowlist row 3: stale ANCHOR tools/anchor.txt:4", result.stderr)
        self.assertIn("allowlist row 4: unknown CLASS 'NOPE'", result.stderr)
        self.assertIn("no record matched: the allowlist is malformed (2 cause(s)", result.stderr)
        self.assertNotIn("unlisted record", result.stderr)
        self.assertNotIn("stale row", result.stderr)
        self.assertEqual(len(result.stderr.splitlines()), 4, result.stderr)
        self.assertTrue(self.dir.exists())

    def test_bad_allowlist_still_checks_marks(self) -> None:
        self.write_rows(self.rows.replace("anchor.txt:2", "anchor.txt:4"))
        self.child([FLAG_I, "-c", "pass"])
        self.assert_fails("no enclosing begin mark")


class LocalizeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tool = load_tool()

    def local(self, element: str) -> str:
        return self.tool.localize(element, Path("/ledger-x"), Path("/repo-x"), "/tmp")

    def test_random_folder_reads_tmp(self) -> None:
        self.assertEqual(self.local("/tmp/tmpab12cd/in.json"), "<tmp>/in.json")
        self.assertEqual(self.local("/tmp/tmp.Ab12Cd34Ef/x"), "<tmp>/x")
        self.assertEqual(self.local("/tmp/pré-ab12cd_9/x"), "<tmp>/x")

    def test_tmp_reads_the_folder_name_alone(self) -> None:
        """<tmp> never takes in code after a temporary path, so distinct programs stay distinct."""
        for one, two in (
            ("print(open(/tmp/x).read()); y=1/2", "print(open(/tmp/x).read()); y=3/2"),
            ("print(open('/tmp/x').read()); print('a/b')",
             "print(open('/tmp/x').read()); print('c/b')"),
            ("open('/tmp/x' if a else 'b/c')", "open('/tmp/x' if a else 'd/c')"),
        ):
            with self.subTest(one=one):
                self.assertEqual(self.local(one), one)
                self.assertNotEqual(self.local(one), self.local(two))
                bin_path = "/ledger-x/venv/bin"
                first = self.tool.normalize([PY_WORD, FLAG_I, "-c", one], bin_path, self.local)
                second = self.tool.normalize([PY_WORD, FLAG_I, "-c", two], bin_path, self.local)
                self.assertNotEqual(first[3], second[3])
        self.assertEqual(self.local("open('/tmp/tmpab12cd/x'); y=1/2"), "open('<tmp>/x'); y=1/2")

    def test_folder_name_with_any_character_reads_tmp_only_at_an_element_start(self) -> None:
        """An element that starts with the root and one folder name is a path, so the name
        may hold a space, an apostrophe, a shell metacharacter, a line feed or a letter
        outside ASCII (the release package suite's own prefix); inside other text such a name
        is kept, so a match never crosses a quote into code. A . or .. segment, and a name
        with a colon (a path list), are kept everywhere."""
        odd = "release-package-dist it's " + chr(0xE9) + " 2ji5lr4h"
        for element in ("/tmp/" + odd + "/oracle-plant", "/tmp/a b/x", "/tmp/it's/x",
                        "/tmp/a;$(b)`c`|&/x", "/tmp/a\nb/x", "/tmp/" + chr(0x10000) + "/x"):
            with self.subTest(element=element):
                self.assertEqual(self.local(element), "<tmp>/" + element.rsplit("/", 1)[1])
        for element in ("/tmp/../x", "/tmp/./x", "/tmp/a:b/x", "open('/tmp/a b/x')",
                        "--out=/tmp/" + odd + "/x", "x /tmp/a b/x"):
            with self.subTest(element=element):
                self.assertEqual(self.local(element), element)

    def test_paths_inside_json_text_read_their_tokens(self) -> None:
        """A path inside JSON text (json.dumps escapes a letter outside ASCII, a quote and a
        backslash) reads its token as it does in its own spelling, so an argv list that a hook
        suite passes as JSON reads alike under a root of any name."""
        odd = "/w/t it's " + chr(0xE9) + ' "q" \\'
        directory = odd + "/cl-ledger-ab12cd34"
        # The root is the folder that holds DIR, as the runner exports it.
        repo, tmp = odd + "/wt", odd
        element = json.dumps([tmp + "/orch-enum-ab12cd34/TODO.md", directory + "/venv/bin/python3",
                              repo + "/tools/x.py"])
        self.assertNotEqual(element, json.dumps(json.loads(element), ensure_ascii=False))
        self.assertEqual(
            self.tool.localize(element, Path(directory), Path(repo), tmp),
            json.dumps(["<tmp>/TODO.md", "<ledger>/venv/bin/python3", "<repo>/tools/x.py"]),
        )
        self.assertEqual(
            self.tool.localize(json.dumps("/other " + chr(0xE9) + "/orch-enum-ab12cd34/x"),
                               Path(directory), Path(repo), tmp),
            json.dumps("/other " + chr(0xE9) + "/orch-enum-ab12cd34/x"),
        )

    def test_longest_host_path_is_read_first(self) -> None:
        """TMPDIR inside the checkout still reads <tmp>; a checkout inside it reads <repo>."""
        self.assertEqual(
            self.tool.localize("/repo-x/.tmp/tmpab12cd34/TODO.md", Path("/ledger-x"),
                               Path("/repo-x"), "/repo-x/.tmp"),
            "<tmp>/TODO.md",
        )
        self.assertEqual(
            self.tool.localize("/tmp/a/wt/tools/x.py", Path("/ledger-x"), Path("/tmp/a/wt"),
                               "/tmp"),
            "<repo>/tools/x.py",
        )

    def test_repo_and_ledger_read_only_at_a_path_start(self) -> None:
        """A longer path that ends with the repository or ledger path keeps its text."""
        for element in ("/x/repo-x/tools/a.py", "a/repo-x/b", "x./repo-x/b",
                        "/x/ledger-x/in.json", "<tmp>/repo-x/a", "open('/x/repo-x/a')"):
            with self.subTest(element=element):
                self.assertEqual(self.local(element), element)
        self.assertEqual(self.local("/repo-x/tools/a.py"), "<repo>/tools/a.py")
        self.assertEqual(self.local("--path=/repo-x/a"), "--path=<repo>/a")
        self.assertEqual(self.local("open('/ledger-x/in.json')"), "open('<ledger>/in.json')")

    def test_repo_and_ledger_end_at_a_path_list_delimiter(self) -> None:
        """A colon, comma, semicolon or bracket ends <repo> and <ledger>; a name character
        does not, and a folder of the mkdtemp shape keeps its narrower end."""
        for element, expected in (
            ("/repo-x:/other", "<repo>:/other"),
            ("/repo-x,/other", "<repo>,/other"),
            ("/ledger-x;x", "<ledger>;x"),
            ("PYTHONPATH=/repo-x:/ledger-x/a", "PYTHONPATH=<repo>:<ledger>/a"),
            ("f(/repo-x)", "f(<repo>)"),
            ("{/repo-x}", "{<repo>}"),
            ("/repo-x/a:/repo-x/b", "<repo>/a:<repo>/b"),
            ("/repo-xy/a", "/repo-xy/a"),
            ("/repo-x.old/a", "/repo-x.old/a"),
            ("/repo-x-2/a", "/repo-x-2/a"),
            ("/repo-x_2:/a", "/repo-x_2:/a"),
            ("/repo-x+2/a", "/repo-x+2/a"),
            ("/repo-x@b/a", "/repo-x@b/a"),
            ("/ledger-x~/a", "/ledger-x~/a"),
            ("/ledger-x+2/x.py", "/ledger-x+2/x.py"),
            ("/tmp/tmpab12cd34:/a", "/tmp/tmpab12cd34:/a"),
        ):
            with self.subTest(element=element):
                self.assertEqual(self.local(element), expected)

    def test_tmp_keeps_a_folder_that_links_to_the_checkout_or_ledger(self) -> None:
        """A folder directly under the temporary directory that is a symlink to the checkout
        or the ledger DIR keeps its text, so a checkout file reached through it never merges
        with a file in a random folder."""
        base = Path(os.path.realpath(tempfile.mkdtemp()))
        self.addCleanup(shutil.rmtree, base, True)
        repo = base / "wt"
        ledger = base / "ledger"
        tmp = base / "t"
        for folder in (repo, ledger, tmp / "tmpzz99yy88"):
            folder.mkdir(parents=True)
        os.symlink(str(repo), str(tmp / "wt_link"))
        os.symlink(str(repo), str(tmp / "orch-enum-ab12cd34"))
        os.symlink(str(ledger), str(tmp / "tmpab12cd34"))
        for name in ("wt_link/TODO.md", "orch-enum-ab12cd34/TODO.md", "orch-enum-ab12cd34",
                     "tmpab12cd34/ledger.jsonl"):
            element = str(tmp / name)
            with self.subTest(element=element):
                self.assertEqual(self.tool.localize(element, ledger, repo, str(tmp)), element)
        self.assertEqual(
            self.tool.localize(str(tmp / "tmpzz99yy88" / "TODO.md"), ledger, repo, str(tmp)),
            "<tmp>/TODO.md",
        )

    def test_tmp_and_ledger_also_read_as_resolved(self) -> None:
        """The temporary directory, the ledger DIR and the checkout given through a symlink
        still read their tokens when a child spells them resolved."""
        base = Path(os.path.realpath(tempfile.mkdtemp()))
        self.addCleanup(shutil.rmtree, base, True)
        links = {}
        for name in ("t", "ledger", "wt"):
            (base / ("real-" + name)).mkdir()
            os.symlink(str(base / ("real-" + name)), str(base / name))
            links[name] = base / name
        for element, expected in (
            (str(base / "real-t" / "tmpab12cd34" / "x"), "<tmp>/x"),
            (str(base / "real-ledger" / "venv" / "bin" / "x"), "<ledger>/venv/bin/x"),
            (str(base / "real-wt" / "tools" / "x.py"), "<repo>/tools/x.py"),
        ):
            with self.subTest(element=element):
                got = self.tool.localize(element, links["ledger"], links["wt"], str(links["t"]))
                self.assertEqual(got, expected)

    def test_tmp_linked_to_the_root_spells_the_checkout_with_its_slash(self) -> None:
        """With the temporary directory a symlink to /, the checkout spelled through it is
        the link, a slash and the checkout's path, and reads <repo>."""
        base = Path(os.path.realpath(tempfile.mkdtemp()))
        self.addCleanup(shutil.rmtree, base, True)
        repo = base / "wt"
        repo.mkdir()
        link = base / "rootlink"
        os.symlink("/", str(link))
        spellings = dict(self.tool.host_paths("/ledger-x", str(repo), str(link)))
        through = str(link) + str(repo)
        self.assertEqual(spellings.get(through), ("<repo>",), spellings)
        self.assertEqual(
            self.tool.localize(through + "/tools/x.py", Path("/ledger-x"), repo, str(link)),
            "<repo>/tools/x.py",
        )

    def test_tmp_spelled_as_the_checkout_or_ledger_never_reads_tmp(self) -> None:
        """On a tie (TMPDIR set to the checkout), every path reads the
        checkout's or the ledger's token and nothing reads <tmp>, so a checkout or ledger
        folder of the mkdtemp shape (or a link of that name to either) never merges with a
        random folder."""
        for directory, repo, token in (("/ledger-x", "/t", "<repo>"),
                                       ("/t", "/repo-x", "<ledger>")):
            def local(element: str) -> str:
                return self.tool.localize(element, Path(directory), Path(repo), "/t")

            with self.subTest(token=token):
                spellings = dict(self.tool.host_paths(directory, repo, "/t"))
                self.assertEqual(spellings["/t"], (token,), spellings)
                self.assertEqual(local("/t/tmpab12cd34/x"), token + "/tmpab12cd34/x")
                self.assertEqual(local("/t/orch-enum-ab12cd34"), token + "/orch-enum-ab12cd34")
                self.assertEqual(local("/t/a b/x"), token + "/a b/x")
                self.assertEqual(local("/t/tools/x.py"), token + "/tools/x.py")
                self.assertEqual(local("/t/venv/bin/x"), token + "/venv/bin/x")
                self.assertEqual(local("/t/ledger.jsonl"), token + "/ledger.jsonl")
                self.assertEqual(local("/t/tmp.Ab12Cd34Ef/x"), token + "/tmp.Ab12Cd34Ef/x")
                self.assertNotEqual(local("/t/tools/a.py"), local("/t/site/a.py"))

    def test_symlinked_tmp_keeps_the_folder_that_holds_the_checkout(self) -> None:
        """The relative folder is compared through symlinks with the checkout and the ledger."""
        base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, base, True)
        real = base / "real"
        link = base / "link"
        repo = real / "orch-enum-ab12cd34" / "wt"
        repo.mkdir(parents=True)
        (real / "tmpzz99yy88").mkdir()
        os.symlink(str(real), str(link))
        repo = Path(os.path.realpath(str(repo)))
        for target, ledger, expected in (
            # The folder that holds the checkout, spelled through the link: kept.
            ("orch-enum-ab12cd34/TODO.md", "/ledger-x", None),
            # The ledger folder, given through the link as check reads it (made absolute, not
            # resolved), while the relative folder joins the resolved checkout: kept only
            # because holds_path resolves both, so a normpath of OWN fails this leg.
            ("tmpzz99yy88/ledger.jsonl", str(link / "tmpzz99yy88"), None),
            # A random folder beside them: <reltmp>.
            ("orch-enum-zz99yy88/TODO.md", "/ledger-x", "<reltmp>/TODO.md"),
        ):
            element = os.path.relpath(str(link / target), str(repo))
            with self.subTest(element=element):
                got = self.tool.localize(element, Path(ledger), repo, str(link))
                self.assertEqual(got, element if expected is None else expected)

    def test_files_under_tmp_stay_distinct(self) -> None:
        self.assertNotEqual(self.local("/tmp/a.py"), self.local("/tmp/b.py"))
        self.assertEqual(self.local("/tmp/a.py"), "/tmp/a.py")
        self.assertNotEqual(self.local("/tmp/x1/a.py"), self.local("/tmp/x2/b.py"))

    def test_c_program_paths_stay_distinct(self) -> None:
        one = "open('/tmp/a.py'); open('/tmp/b.py')"
        two = "open('/tmp/c.py'); open('/tmp/b.py')"
        self.assertNotEqual(self.local(one), self.local(two))
        bin_path = "/ledger-x/venv/bin"
        argv = [PY_WORD, FLAG_I, "-c", "import sys; sys.argv[1]"]
        first = self.tool.normalize(argv + ["/tmp/a.py"], bin_path, self.local)
        second = self.tool.normalize(argv + ["/tmp/b.py"], bin_path, self.local)
        self.assertNotEqual(first, second)

    def test_mkdtemp_folder_named_whole_reads_tmp(self) -> None:
        self.assertEqual(self.local("/tmp/orch-enum-iaq891o8"), "<tmp>")
        self.assertEqual(self.local("/tmp/tmpab12cd_9"), "<tmp>")
        self.assertEqual(self.local("/tmp/orch-stage2-starts-ab12cd34"), "<tmp>")
        self.assertEqual(self.local("open('/tmp/orch-enum-ab12cd34')"), "open('<tmp>')")
        real = tempfile.mkdtemp(prefix="orch-enum-")
        self.addCleanup(os.rmdir, real)
        tmp = os.path.dirname(real)
        self.assertEqual(
            self.tool.localize(real, Path("/ledger-x"), Path("/repo-x"), tmp), "<tmp>"
        )

    def test_mkdtemp_shape_does_not_merge_distinct_scripts(self) -> None:
        self.assertNotEqual(self.local("/tmp/a.py"), self.local("/tmp/b.py"))
        self.assertEqual(self.local("/tmp/tmpab12cd34.py"), "/tmp/tmpab12cd34.py")
        self.assertNotEqual(self.local("/tmp/tmpab12cd34.py"), self.local("/tmp/tmpef56gh78.py"))
        self.assertEqual(self.local("/tmp/orch-enum-ab12cd3"), "/tmp/orch-enum-ab12cd3")
        self.assertEqual(self.local("/tmp/orch-enum-ab12cd345"), "/tmp/orch-enum-ab12cd345")
        self.assertEqual(self.local("/tmp/build-artifact"), "/tmp/build-artifact")
        self.assertNotEqual(self.local("/tmp/build-artifact"), self.local("/tmp/build-compiled"))
        one = "open('/tmp/a.py'); open('/tmp/orch-enum-ab12cd34')"
        two = "open('/tmp/b.py'); open('/tmp/orch-enum-ab12cd34')"
        self.assertNotEqual(self.local(one), self.local(two))
        bin_path = "/ledger-x/venv/bin"
        argv = [PY_WORD, FLAG_I, "-c", "import sys; sys.argv[1]"]
        first = self.tool.normalize(argv + ["/tmp/a.py"], bin_path, self.local)
        second = self.tool.normalize(argv + ["/tmp/b.py"], bin_path, self.local)
        self.assertNotEqual(first, second)

    # Checkouts one and two levels below the temporary directory, one outside it, and one
    # that holds it (TMPDIR=<checkout>/.tmp), each with the temporary directory and the
    # relative path from that checkout to the same file under the temporary directory.
    DEPTHS = (
        ("/tmp/wt", "../", "/tmp"),
        ("/tmp/a/wt", "../../", "/tmp"),
        ("/home/u/src/wt", "../../../../tmp/", "/tmp"),
        ("/home/u/src/wt", ".tmp/", "/home/u/src/wt/.tmp"),
    )
    BACKLOG = "orch-enum-ab12cd34/TODO.md"

    def test_relative_tmp_reads_the_same_at_any_checkout_depth(self) -> None:
        """The relative prefix and the random folder name read <reltmp>, as <tmp> does."""
        for repo, prefix, tmp in self.DEPTHS:
            with self.subTest(repo=repo, tmp=tmp):
                for backlog in (self.BACKLOG, "orch-enum-zz99yy88/TODO.md"):
                    got = self.tool.localize(
                        prefix + backlog, Path("/ledger-x"), Path(repo), tmp
                    )
                    self.assertEqual(got, "<reltmp>/TODO.md")
                got = self.tool.localize(
                    prefix + "orch-enum-ab12cd34", Path("/ledger-x"), Path(repo), tmp
                )
                self.assertEqual(got, "<reltmp>")

    def test_reltmp_reads_only_mkdtemp_folders_never_the_checkout(self) -> None:
        """With the checkout inside or outside the temporary directory, <repo> and <ledger> win."""
        cases = (
            # A checkout directly under the temporary directory (relative ..).
            ("/tmp/wt", "/ledger-x", "../wt/TODO.md", "../wt/TODO.md"),
            ("/tmp/wt", "/ledger-x", "../sibling/TODO.md", "../sibling/TODO.md"),
            ("/tmp/wt", "/ledger-x", "../tmp.x/TODO.md", "../tmp.x/TODO.md"),
            ("/tmp/wt", "/ledger-x", "../" + self.BACKLOG, "<reltmp>/TODO.md"),
            ("/tmp/tmpab12cd34", "/ledger-x", "../tmpab12cd34/TODO.md",
             "../tmpab12cd34/TODO.md"),
            ("/tmp/wt", "/tmp/tmpzz99yy88", "../tmpzz99yy88/ledger.jsonl",
             "../tmpzz99yy88/ledger.jsonl"),
            ("/tmp/orch-enum-ab12cd34/wt", "/ledger-x", "../../" + self.BACKLOG,
             "../../" + self.BACKLOG),
            # A checkout outside the temporary directory.
            ("/home/u/src/wt", "/ledger-x", "../../../../tmp/sibling/TODO.md",
             "../../../../tmp/sibling/TODO.md"),
            ("/home/u/src/wt", "/ledger-x", "../../../../tmp/" + self.BACKLOG,
             "<reltmp>/TODO.md"),
        )
        for repo, ledger, element, expected in cases:
            with self.subTest(repo=repo, element=element):
                got = self.tool.localize(element, Path(ledger), Path(repo), "/tmp")
                self.assertEqual(got, expected)

    def test_code_shaped_like_a_temporary_path_keeps_its_text(self) -> None:
        """A name character before the temporary directory spelling keeps the text as is."""
        for element in ("x = a/tmp/b/2", "/private/tmp/b/x", "<repo>/tmp/b/x",
                        "x = a.b/tmp/c/2"):
            with self.subTest(element=element):
                self.assertEqual(self.local(element), element)
        self.assertNotEqual(self.local("x = a/tmp/b/2"), self.local("x = a/tmp/c/2"))
        self.assertEqual(self.local("y = '/tmp/tmpab12cd/x'"), "y = '<tmp>/x'")
        self.assertEqual(self.local("file:///tmp/tmpab12cd/x"), "file://<tmp>/x")

    def test_relative_tmp_reads_only_the_exact_prefix(self) -> None:
        repo = Path("/tmp/a/wt")
        for element in ("../" + self.BACKLOG, "x/../../" + self.BACKLOG, "../..x/a",
                        "../../x.py", "import a; open('../../" + self.BACKLOG + "')"):
            with self.subTest(element=element):
                got = self.tool.localize(element, Path("/ledger-x"), repo, "/tmp")
                self.assertEqual(got, element)

    def enumerator_rows_matching(self, repo: str, path: str, tmp: str = "/tmp") -> list:
        rows = self.tool.load_allowlist(ALLOWLIST)
        bin_path = "/ledger-x/venv/bin"
        script = repo + "/tools/orch-enumerate-backlog.py"
        argv = [bin_path + "/" + PY_WORD, FLAG_I, script, path]

        def local(element: str) -> str:
            return self.tool.localize(element, Path("/ledger-x"), Path(repo), tmp)

        text = shlex.join(self.tool.normalize(argv, bin_path, local))
        run_line = PY_WORD + " " + FLAG_I + " tools/test-orch-enumerate-backlog.py"
        return [row[3] for row in rows if row[0] == run_line and row[2].fullmatch(text)]

    def test_relative_backlog_row_holds_at_any_checkout_depth(self) -> None:
        """The allowlist row for the relative backlog path matches it from every depth."""
        for repo, prefix, tmp in self.DEPTHS:
            with self.subTest(repo=repo, tmp=tmp):
                self.assertEqual(
                    self.enumerator_rows_matching(repo, prefix + self.BACKLOG, tmp),
                    ["tools/test-orch-enumerate-backlog.py:295"],
                )

    # The whole shape of the one <reltmp> row: any widening of its pattern fails the pin.
    BACKLOG_ROW = (
        PY_WORD + " " + FLAG_I + " tools/test-orch-enumerate-backlog.py",
        "'<venv>/" + PY_WORD + "'\\ \\" + FLAG_I
        + "\\ '<repo>/tools/orch\\-enumerate\\-backlog\\.py'\\ '<reltmp>/TODO\\.md'",
        "tools/test-orch-enumerate-backlog.py:295",
        "RECORD",
    )

    def test_relative_backlog_row_is_not_widened(self) -> None:
        """The <reltmp> row keeps its full shape, and no other relative path matches a row."""
        rows = self.tool.load_allowlist(ALLOWLIST)
        reltmp_rows = [row[:2] + row[3:5] for row in rows if "<reltmp>" in row[1]]
        self.assertEqual(reltmp_rows, [self.BACKLOG_ROW])
        for repo, path in (
            ("/tmp/a/wt", "../" + self.BACKLOG),
            ("/tmp/wt", "../../" + self.BACKLOG),
            ("/tmp/wt", "../wt/TODO.md"),
            ("/tmp/wt", "../sibling/TODO.md"),
            ("/tmp/wt", "../orch-enum-ab12cd34/OTHER.md"),
            ("/tmp/wt", "../orch-enum-ab12cd34/TODO.md.bak"),
            ("/tmp/wt", "../orch-enum-ab12cd34/a/TODO.md"),
        ):
            with self.subTest(repo=repo, path=path):
                self.assertEqual(self.enumerator_rows_matching(repo, path), [])


class NormalizeTests(unittest.TestCase):
    """The options are read as CPython's getopt reads them, attached arguments included."""

    BIN = "/ledger-x/venv/bin"

    def setUp(self) -> None:
        self.tool = load_tool()

    def c(self, program: str) -> str:
        return "<c:" + self.tool.digest(program) + ">"

    def test_option_forms(self) -> None:
        pass_c = self.c("pass")
        cases = (
            (["-Xtracemalloc", "-c", "pass"], ["-Xtracemalloc", "-c", pass_c]),
            (["-X", "dev", "-c", "pass"], ["-X", "dev", "-c", pass_c]),
            ([FLAG_I + "X", "dev", "-c", "pass"], [FLAG_I + "X", "dev", "-c", pass_c]),
            (["-Wdefault", "-c", "pass"], ["-Wdefault", "-c", pass_c]),
            (["-W", "error", "-c", "pass"], ["-W", "error", "-c", pass_c]),
            ([FLAG_I + "W", "error", "-c", "pass"], [FLAG_I + "W", "error", "-c", pass_c]),
            (["-cpass", "x"], ["-c" + pass_c, "x"]),
            ([FLAG_I + "cpass"], [FLAG_I + "c" + pass_c]),
            ([FLAG_I + "c", "pass", "-c", "y"], [FLAG_I + "c", pass_c, "-c", "y"]),
            (["-mmod", "-c", "cfg.ini"], ["-mmod", "-c", "cfg.ini"]),
            (["-mpydoc", "x"], ["-mpydoc", "x"]),
            (["-m", "pytest", "-c", "cfg.ini"], ["-m", "pytest", "-c", "cfg.ini"]),
            ([FLAG_I + "mmod", "-c", "x"], [FLAG_I + "mmod", "-c", "x"]),
            (["--", "-c", "pass"], ["--", "-c", "pass"]),
            (["--check-hash-based-pycs", "always", "-c", "pass"],
             ["--check-hash-based-pycs", "always", "-c", pass_c]),
            (["--help-env", "-c", "pass"], ["--help-env", "-c", pass_c]),
            (["script.py", "-c", "pass"], ["script.py", "-c", "pass"]),
            (["-", "-c", "pass"], ["-", "-c", "pass"]),
        )
        for args, expected in cases:
            with self.subTest(args=args):
                got = self.tool.normalize([PY_WORD, *args], self.BIN)
                self.assertEqual(got, [PY_WORD, *expected])

    def test_long_attached_program_is_digested_not_shortened(self) -> None:
        program = "x = 1\n" * 100
        got = self.tool.normalize([PY_WORD, "-c" + program], self.BIN)
        self.assertEqual(got, [PY_WORD, "-c" + self.c(program)])


class AttachedOptionRecordTests(LedgerCase):
    def test_attached_options_match_what_cpython_runs(self) -> None:
        """CPython runs the attached program, and the record reads it as that program's digest."""
        program = "import sys; print(sys.flags.utf8_mode, sys.argv[1:])"
        result = self.child([FLAG_I + "Xutf8", "-c" + program, "-Xdev"], text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "1 ['-Xdev']\n")
        argv = self.norm(self.records()[-1])
        tool = load_tool()
        self.assertEqual(
            argv, ["<venv>/python3", FLAG_I + "Xutf8", "-c<c:" + tool.digest(program) + ">", "-Xdev"]
        )


class LaunchLinkTests(LedgerCase):
    """The hook resolves, at launch, an argv path under the temporary root that a symlink
    leads out of the root or into the repository root or DIR, so a script of the checkout
    reached through a link that a test made in a random folder, at any depth, never shares
    the row of a fixture of the same name, whether or not the link is still there when check
    runs. A link that stays inside the root and leads to neither keeps its text."""

    rows = ("run-c\t'<venv>/python3' '<tmp>/sub/tooldir/x\\.py'\ttools/anchor.txt:1\tPROBE\t"
            "a fixture in a random folder\n")

    def launch_through_link(self, remove: bool) -> subprocess.CompletedProcess:
        root = self.dir.parent
        (self.tree / "tools" / "x.py").write_text("pass\n", encoding="utf-8")
        fixture = Path(tempfile.mkdtemp(prefix="orch-enum-", dir=str(root))) / "sub" / "tooldir"
        fixture.mkdir(parents=True)
        (fixture / "x.py").write_text("pass\n", encoding="utf-8")
        link = Path(tempfile.mkdtemp(prefix="orch-enum-", dir=str(root))) / "sub" / "tooldir"
        link.parent.mkdir()
        os.symlink(str(self.tree / "tools"), str(link))
        self.mark("begin", "run-c")
        for script in (fixture / "x.py", link / "x.py"):
            result = self.child([str(script)])
            self.assertEqual(result.returncode, 0, result.stderr)
        if remove:
            os.unlink(str(link))
        self.mark("end", "0", "run-c")
        records = self.records()
        self.assertNotIn("resolved", records[-2])
        self.assertEqual(records[-1]["resolved"], [[1, os.path.realpath(str(self.tree / "tools" / "x.py"))]])
        return self.check()

    def assert_reads_the_checkout_script(self, result: subprocess.CompletedProcess) -> None:
        self.assertEqual(result.returncode, 1, result.stderr)
        unlisted = [line for line in result.stderr.splitlines() if "unlisted record" in line]
        self.assertEqual(len(unlisted), 1, result.stderr)
        self.assertIn("'<venv>/python3' '<repo>/tools/x.py'", unlisted[0])
        self.assertNotIn("stale row", result.stderr)

    def test_a_nested_link_to_the_checkout_reads_as_the_checkout_script(self) -> None:
        self.assert_reads_the_checkout_script(self.launch_through_link(remove=False))

    def test_a_link_removed_before_check_still_reads_as_the_checkout_script(self) -> None:
        self.assert_reads_the_checkout_script(self.launch_through_link(remove=True))

    def test_a_link_inside_the_root_or_dir_keeps_its_text(self) -> None:
        """A link to a file of the same random folder, as the enumerator and migrator suites
        pass, and the ledger venv's own interpreter, which links to the base interpreter
        outside the root, as the stage 2 suite passes it, both keep their text."""
        folder = Path(tempfile.mkdtemp(prefix="orch-enum-", dir=str(self.dir.parent)))
        (folder / "TODO.md").write_text("", encoding="utf-8")
        os.symlink(str(folder / "TODO.md"), str(folder / "link.md"))
        self.assertFalse(os.path.realpath(self.py).startswith(str(self.dir.parent) + "/"))
        result = self.child([FLAG_I, "-c", "pass", str(folder / "link.md"), "TODO.md", self.py],
                            cwd=str(folder))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("resolved", self.records()[-1])

    def test_record_shape_reads_the_resolved_member(self) -> None:
        tool = load_tool()
        base = {"kind": "record", "pid": 1, "ppid": 2, "executable": "e", "argv": ["a", "b", "c"]}
        self.assertTrue(tool.known_shape(base))
        self.assertTrue(tool.known_shape(dict(base, resolved=[[1, "/x"], [2, "/y"]])))
        for bad in ([], [[0, "/x"]], [[3, "/x"]], [[True, "/x"]], [[2, "/x"], [1, "/y"]],
                    [[1, "/x"], [1, "/y"]], [[1, 2]], [[1]], "/x", [[1, "/x", 3]]):
            self.assertFalse(tool.known_shape(dict(base, resolved=bad)), bad)
        self.assertEqual(tool.launch_argv(dict(base, resolved=[[2, "/y"]])), ["a", "b", "/y"])


class SplitBatteryTests(unittest.TestCase):
    """The build host's required battery splits tools/run_all_checks.sh into jobs.

    Job 0 is the runner with every line that starts with "run " replaced by a colon, every
    other line kept; job K is the prelude (every line before the first run line), run line K
    and the host's fixed tail, JOB_TAIL, and never the check after the last run line. Each
    job runs as bash -c SCRIPT RUNNER from the repository root with stdin closed and a
    TMPDIR of its own, as the host runs it. Each job must check its own ledger: a clean job
    passes that check, which removes the ledger folder, and a job with an unlisted launch
    fails it. Job K reaches the check only through the EXIT trap that the prelude sets.
    """

    JOB_TAIL = '[ "${#failed[@]}" -eq 0 ]\n'
    # A launch that no row lists: a shell that starts python3 through PATH, so the child is
    # the ledger venv's interpreter and loads site.
    UNLISTED = "bash -c '" + PY_WORD + " -c pass'"

    # A run line that passes only when TMPDIR is absolute and physical (no symlink and no ..
    # component) and is the folder that holds the job's own ledger folder.
    ROOT_GATE = ("run bash -c 'test \"$TMPDIR\" = \"$(cd -P -- \"$TMPDIR\" && pwd -P)\" "
                 "&& set -- \"$TMPDIR\"/tmp.*/ledger.jsonl && test \"$#\" = 1 && test -f \"$1\"'\n")

    def run_job(self, text: str, relative: bool = False, through_link: bool = False) -> tuple:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        tmpdir = os.path.relpath(str(tmp), str(REPO)) if relative else str(tmp)
        if through_link:
            # A symlink, then .., which the kernel and mktemp read through the link's target
            # (tmp/deep) and a lexical normpath reads as tmp itself.
            (tmp / "deep" / "sub").mkdir(parents=True)
            os.symlink(str(tmp / "deep" / "sub"), str(tmp / "lnk"))
            tmpdir = str(tmp / "lnk") + "/.."
        result = subprocess.run(
            ["bash", "-c", text, str(RUN_ALL)],
            cwd=str(REPO),
            env=dict(os.environ, TMPDIR=tmpdir),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=False,
        )
        ledgers = glob.glob(str(tmp) + "/*/ledger.jsonl") + glob.glob(
            str(tmp) + "/deep/*/ledger.jsonl")
        return result, result.stdout + result.stderr, ledgers

    def runner_lines(self) -> list[str]:
        return RUN_ALL.read_text(encoding="utf-8").splitlines(keepends=True)

    def job_zero(self, extra: str = "") -> str:
        """Job 0, with EXTRA (a plain command) put right after the last run line."""
        lines = self.runner_lines()
        last = max(index for index, line in enumerate(lines) if line.startswith("run "))
        text = "".join(":\n" if line.startswith("run ") else line for line in lines[: last + 1])
        text += extra + "".join(lines[last + 1:])
        self.assertNotIn("\nrun ", text)
        return text

    def job_k(self, gate: str) -> str:
        lines = self.runner_lines()
        first = min(index for index, line in enumerate(lines) if line.startswith("run "))
        return "".join(lines[:first]) + gate + self.JOB_TAIL

    def test_job_zero_passes_and_removes_its_ledger(self) -> None:
        result, output, ledgers = self.run_job(self.job_zero())
        self.assertEqual(result.returncode, 0, output)
        self.assertNotIn("site ledger check", output, output)
        self.assertEqual(ledgers, [], output)

    def test_job_zero_fails_on_an_unlisted_launch(self) -> None:
        result, output, ledgers = self.run_job(self.job_zero(self.UNLISTED + "\n"))
        self.assertEqual(result.returncode, 1, output)
        self.assertIn("record with no enclosing begin mark", output)
        self.assertEqual(len(ledgers), 1, output)

    def test_one_gate_job_checks_and_removes_its_ledger(self) -> None:
        """The Python version check launches no child; whether it passes on this host is
        not the ledger's concern, so only the gate's run and the ledger's removal are pinned."""
        target = "run " + PY_WORD + " " + FLAG_I + " tools/check-python-version.py\n"
        self.assertIn(target, self.runner_lines())
        result, output, ledgers = self.run_job(self.job_k(target))
        self.assertIn("==> " + target[4:-1] + "\n", result.stdout, output)
        self.assertNotIn("site ledger", output, output)
        self.assertEqual(ledgers, [], output)

    def test_one_gate_job_fails_on_an_unlisted_launch(self) -> None:
        result, output, ledgers = self.run_job(self.job_k("run " + self.UNLISTED + "\n"))
        self.assertEqual(result.returncode, 1, output)
        self.assertIn("unlisted record under", output)
        self.assertIn("==> site ledger check (exit 1)", output)
        self.assertEqual(len(ledgers), 1, output)

    def test_one_gate_job_with_a_relative_tmpdir_records_a_child_in_another_folder(self) -> None:
        """A relative TMPDIR still puts an absolute venv bin on PATH, so a child that changes
        its folder and starts python3 through PATH is recorded and fails as unlisted."""
        gate = "run bash -c 'cd / && " + PY_WORD + " -c pass'\n"
        result, output, ledgers = self.run_job(self.job_k(gate), relative=True)
        self.assertEqual(result.returncode, 1, output)
        self.assertIn("unlisted record under", output)
        self.assertEqual(len(ledgers), 1, output)

    def test_one_gate_job_exports_its_ledger_root_as_a_physical_tmpdir(self) -> None:
        """Under a relative TMPDIR, and under one spelled through a symlink and then .., the
        run line gets the folder that holds the ledger folder as TMPDIR, absolute and
        physical, and create,
        mark and check name one folder, so the job passes and removes its ledger."""
        for relative, through_link in ((True, False), (False, True), (False, False)):
            with self.subTest(relative=relative, through_link=through_link):
                result, output, ledgers = self.run_job(
                    self.job_k(self.ROOT_GATE), relative=relative, through_link=through_link)
                self.assertEqual(result.returncode, 0, output)
                self.assertNotIn("site ledger", output, output)
                self.assertEqual(ledgers, [], output)


class AllowlistTests(unittest.TestCase):
    def test_allowlist_rows_are_well_formed(self) -> None:
        spec = importlib.util.spec_from_file_location("battery_site_ledger", TOOL)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        rows = module.load_allowlist(ALLOWLIST)
        # The run lines as check reads them, so an indented line that the build host's
        # splitter and check do not take as a run line fails here too.
        run_lines = module.runner_run_lines(RUN_ALL)
        for row in rows:
            self.assertIn(row[0], run_lines, f"row run line not in run_all_checks.sh: {row[0]}")


if __name__ == "__main__":
    unittest.main()
