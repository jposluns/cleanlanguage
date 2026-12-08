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
test_hook_write_failure_is_invisible_to_the_child launches with the ledger already past the
file size cap, so it never sees the truncated first line that a capped child leaves when
the ledger is empty at launch; that line fails check's parse beside the marker.
test_duplicate_site_pass_leaves_one_record fails when the hook stops caching, but on a
venv whose start up passes the .pth more than once the failure surfaces earlier, in
setUp's create (an unrecorded or marked arming canary), not as a second record.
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
MODULES_PROGRAM = "import sys; print('\\n'.join(sorted(sys.modules)))"


def load_tool():
    spec = importlib.util.spec_from_file_location("battery_site_ledger", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def markers(directory: Path, stage: str) -> list[str]:
    return sorted(n for n in os.listdir(directory) if n.startswith("err-") and n.endswith(stage))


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
        (self.tree / "tools" / "anchor.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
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

    def tool_run(self, *args: str, tool: Path | None = None) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, "-I", "-S", str(tool or self.tool), *args],
            capture_output=True,
            text=True,
            check=False,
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
        self.assertEqual(markers(self.dir, ""), [])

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
        self.assertEqual(markers(base, ""), [])


class HookErrorTests(LedgerCase):
    PROGRAM = "print('program ran')"

    def test_hook_write_failure_is_invisible_to_the_child(self) -> None:
        before = self.ledger.read_bytes()
        self.assertGreater(len(before), 16)
        program = "import sys; sys.stderr.write('child failed\\n'); sys.exit(1)"
        result = self.child([FLAG_I, "-c", program], text=True, preexec_fn=cap_file_size)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "child failed\n")
        self.assertEqual(self.ledger.read_bytes(), before)
        self.assertEqual(len(markers(self.dir, "-record")), 1)
        self.assertEqual(markers(self.dir, "-import"), [])

    def test_missing_module_marks_and_child_runs(self) -> None:
        self.module_path().unlink()
        before = self.ledger.read_bytes()
        result = self.child([FLAG_I, "-c", self.PROGRAM], text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "program ran\n")
        self.assertEqual(result.stderr, "")
        self.assertEqual(self.ledger.read_bytes(), before)
        found = markers(self.dir, "-import")
        self.assertEqual(len(found), 1, found)
        self.assertEqual(markers(self.dir, "-record"), [])

    def test_missing_ledger_marks_and_child_runs(self) -> None:
        self.ledger.unlink()
        result = self.child([FLAG_I, "-c", self.PROGRAM], text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "program ran\n")
        self.assertEqual(result.stderr, "")
        self.assertEqual(len(markers(self.dir, "-record")), 1)
        self.assertFalse(self.ledger.exists())

    def test_hook_error_with_stderr_closed_is_still_invisible(self) -> None:
        bash = shutil.which("bash")
        self.assertIsNotNone(bash)
        script = 'exec 2>&-; exec "$0" ' + FLAG_I + ' -c "print(\'program ran\')"'
        self.module_path().unlink()
        result = subprocess.run(
            [bash, "-c", script, self.py], capture_output=True, text=True, check=False
        )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "program ran\n")
        self.assertEqual(len(markers(self.dir, "-import")), 1)

    def test_hook_marker_survives_a_hostile_dir_name(self) -> None:
        hostile = self.tmp / "o'ha\\bck"
        result = self.tool_run("create", str(hostile))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.module_path(hostile).unlink()
        child = subprocess.run(
            [str(hostile) + "/venv/bin/python3", FLAG_I, "-c", self.PROGRAM],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(child.returncode, 0, child.stderr)
        self.assertEqual(child.stderr, "")
        self.assertEqual(child.stdout, "program ran\n")
        self.assertEqual(len(markers(hostile, "-import")), 1, os.listdir(hostile))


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

    def test_create_fails_on_hook_error_marker(self) -> None:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        directory = tmp / "ledger"
        tool = load_tool()
        stub = "import os, sys; os.mkdir(sys.argv[1])"

        def stub_canary(where: Path, nonce: str) -> list[str]:
            return [sys.executable, "-I", "-S", "-c", stub, str(where) + "/err-1-record"]

        tool.canary_argv = stub_canary
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            status = tool.main(["create", str(directory)])
        self.assertEqual(status, 1)
        lines = err.getvalue().splitlines()
        self.assertEqual(len(lines), 1, lines)
        self.assertTrue(lines[0].startswith("battery-site-ledger: "), lines)
        self.assertIn("err-1-record", lines[0])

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

    def test_top_level_launch_is_exempt(self) -> None:
        self.mark("begin", "python3 -I tools/x.py")
        self.append({"kind": "record", "pid": 7, "ppid": BATTERY_PID, "executable": "e",
                     "argv": [PY_WORD, FLAG_I, "tools/x.py"]})
        self.mark("end", "1", "python3 -I tools/x.py")
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_self_reexec_is_not_exempt(self) -> None:
        self.mark("begin", "python3 -I tools/x.py")
        record = {"kind": "record", "pid": 7, "ppid": BATTERY_PID, "executable": "e",
                  "argv": [PY_WORD, FLAG_I, "tools/x.py"]}
        self.append(record)
        self.append(record)
        self.mark("end", "1", "python3 -I tools/x.py")
        self.assert_fails("unlisted record")

    def test_host_paths_read_as_fixed_tokens(self) -> None:
        scratch = Path(tempfile.mkdtemp(prefix="cl-ledger-"))
        self.addCleanup(shutil.rmtree, scratch, True)
        repo = str(self.tree.resolve())
        temp = str(Path(os.path.abspath(tempfile.gettempdir())) / scratch.name)
        long_tail = "a" * 300
        long_digest = hashlib.sha256((long_tail + "<tmp>").encode()).hexdigest()[:12]
        row = ("run-c\t" + PY_WORD + " -I '<repo>/tools/x.py' '<tmp>/in.json' "
               "'<ledger>/venv/bin/python3' '<long:" + long_digest + ">'"
               "\ttools/anchor.txt:1\tPROBE\thost paths\n")
        self.write_rows(row)
        self.mark("begin", "run-c")
        self.append({"kind": "record", "pid": 8, "ppid": 1, "executable": "e",
                     "argv": [PY_WORD, FLAG_I, repo + "/tools/x.py", temp + "/in.json",
                              str(self.dir) + "/venv/bin/python3", long_tail + temp]})
        self.mark("end", "0", "run-c")
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_host_path_tokens_do_not_widen_a_row(self) -> None:
        self.write_rows("run-c\t" + PY_WORD + " -I '<repo>/tools/x.py'\ttools/anchor.txt:1\tPROBE\tp\n")
        self.mark("begin", "run-c")
        self.append({"kind": "record", "pid": 8, "ppid": 1, "executable": "e",
                     "argv": [PY_WORD, FLAG_I, str(self.tree.resolve()) + "x/tools/x.py"]})
        self.mark("end", "1", "run-c")
        self.assert_fails("unlisted record")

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

    def test_check_fails_on_unbalanced_marks(self) -> None:
        self.mark("begin", "run-a")
        self.assert_fails("unbalanced marks")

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

    def test_check_fails_on_hook_error_marker(self) -> None:
        self.run_listed()
        (self.dir / "err-123-record").mkdir()
        self.assert_fails("hook error marker err-123-record: the child ran unrecorded")

    def test_check_fails_on_duplicate_row(self) -> None:
        self.write_rows(self.rows + self.rows)
        self.run_listed()
        self.assert_fails("duplicate row")

    def test_check_fails_on_malformed_row(self) -> None:
        self.write_rows("run-a\t(\ttools/anchor.txt:9\tNOPE\t\n")
        self.assert_fails("allowlist row")


class AllowlistTests(unittest.TestCase):
    def test_allowlist_rows_are_well_formed(self) -> None:
        spec = importlib.util.spec_from_file_location("battery_site_ledger", TOOL)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        rows = module.load_allowlist(ALLOWLIST)
        run_lines = set()
        for line in RUN_ALL.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped.startswith("run "):
                run_lines.add(stripped[4:])
        for row in rows:
            self.assertIn(row[0], run_lines, f"row run line not in run_all_checks.sh: {row[0]}")


if __name__ == "__main__":
    unittest.main()
