#!/usr/bin/env python3
"""Test tools/affected-tests.py, the selector of the checks a change affects.

Fixture cases. Each case builds a fixture tree in a temporary folder: a tools/run_all_checks.sh
whose run lines name small fixture scripts, the fixture scripts and data files, and a
tools/affected-tests.json with 1 scanner. A case that reads a change set makes the tree a git
repository, with git's local environment removed, no system or global configuration, a branch
named base at the first commit and an empty author email, so no account or address is named.

Contrast. Every rule of RULES has a case that requires the exact selection the rule makes and then
the same selection with only that rule disabled, through the selector's internal disabled=
parameter, to differ: the unit leaves the selection, or the selection becomes the whole suite (r1
to r4, where r7 then fails closed), or stops being the whole suite (r6 and r7). RulesMetaCheck fails
when a rule of RULES has no such case, so a new rule needs one.

The cases: r1 a command argument; r2 an ast import, a dynamic loader constant (a stem), a
subprocess path and a bash source, a chain of 3 hops selected and a chain of 4 that falls to r7; r3
a path reference, and a bare word that is no reference; r4 a changed test; r5 a scanner, selected
for every change and for no empty change; r6 once for each path of the whole_suite list; r7 an
unknown path, a deleted file, a rename, whose both names count, and an untracked file; a control
character in a changed path, given in-process and as a real file name, which exits 2; a variable of
REFUSED_GIT_VARS or a GIT_CONFIG_KEY_<n>, which exits 2 before any git call; the listing, which is
in roster order, with reasons under --verbose and 1 object under --json; config errors (an unknown
key, a repeated key, a scanner that no run line is), which exit 2; default_jobs; and --run on a
fixture runner that implements the select mode that the plan gives tools/run_all_checks.sh, for a
pass, a failure, a runner with no select mode, a shard that records no result, a bad first record,
an exclusive unit that must run alone, a shard killed at its time bound and a TMPDIR inside the
checkout.

Real-tree cases. Every unit's script exists; changing tools/check-palette.py selects
python3 -I tools/check-palette.py and python3 -I tools/test-check-palette.py; the scanners of
tools/affected-tests.json are exactly the units that the structural scan finds; the exclusive
entries hold the live release checksum check and the 2 worktree checks; and the whole_suite list
holds the runner and the selector.

Every subprocess this test starts has a time bound. Exit 0 when every case passes, 1 otherwise.

Usage:
  python3 -I tools/test-affected-tests.py
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SELECTOR = REPO / "tools" / "affected-tests.py"
spec = importlib.util.spec_from_file_location("affected_tests", SELECTOR)
at = importlib.util.module_from_spec(spec)
spec.loader.exec_module(at)

TIMEOUT = 120

# The fixture's run lines, in roster order.
CHECK_A = "python3 -I tools/check-a.py data/conf.json"
TEST_A = "python3 -I tools/test-a.py"
TEST_IMP = "python3 -I tools/test-imp.py"
TEST_SUB = "python3 -I tools/test-sub.py"
TEST_SRC = "bash tools/test-src.sh"
TEST_DATA = "python3 -I tools/test-data.py"
TEST_CHAIN = "python3 -I tools/test-chain.py"
TEST_DEEP = "python3 -I tools/test-deep.py"
CHECK_SCAN = "python3 -I tools/check-scan.py"
CHECK_LIVE = "python3 -I tools/check-live.py"
ROSTER = [CHECK_A, TEST_A, TEST_IMP, TEST_SUB, TEST_SRC, TEST_DATA, TEST_CHAIN, TEST_DEEP, CHECK_SCAN, CHECK_LIVE]

# Each fixture script adds 1 to a counter of running scripts, under a lock, waits a little, takes
# the 1 off again, and exits with the code that FIXTURE_CODES gives its name; the exclusive
# script exits 9 when the counter shows another script running. No script lists a folder, so the
# structural scan reads only check-scan.py as a scanner.
BODY = '''import fcntl, os, sys, time
name = os.path.basename(__file__)
marks = os.environ.get("FIXTURE_MARKS")
def count(step):
    with open(os.path.join(marks, "count"), "a+") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        handle.seek(0)
        value = int(handle.read() or "0") + step
        handle.seek(0)
        handle.truncate()
        handle.write(str(value))
        return value
if marks:
    others = count(1) - 1
    if name == os.environ.get("FIXTURE_ALONE") and others:
        print(name, "ran beside", others, "other scripts")
        sys.exit(9)
    time.sleep(float(os.environ.get("FIXTURE_SLEEP", "0.2")))
    count(-1)
codes = dict(item.split("=", 1) for item in os.environ.get("FIXTURE_CODES", "").split())
if name in os.environ.get("FIXTURE_HANG", "").split():
    time.sleep(600)
sys.exit(int(codes.get(name, "0")))
'''


def imports(module: str) -> str:
    """An import that the syntax tree reads and that a python3 -I run, which has no script folder on
    its module path, survives."""
    return f"try:\n    import {module}\nexcept ImportError:\n    pass\n"


FILES = {
    "tools/check-a.py": BODY,
    # The loader's path is built from the stem, so only the dynamic loader edge of r2 reads it.
    "tools/test-a.py": ('import importlib.util\nNAME = "check-a"\n'
                        'SPEC = importlib.util.spec_from_file_location("check_a", NAME + ".py") if False else None\n'
                        + BODY),
    "tools/helper_mod.py": "VALUE = 1\n",
    "tools/test-imp.py": imports("helper_mod") + BODY,
    "tools/sub-tool.py": BODY,
    "tools/test-sub.py": 'import subprocess\nCOMMAND = ["python3", "-I", "tools/sub-tool.py"]\n' + BODY,
    # An extensionless library, so its basename is no path reference and only the bash source
    # edge of r2 reads it.
    "tools/lib-common": "#!/usr/bin/env bash\ncommon=1\n",
    "tools/test-src.sh": '#!/usr/bin/env bash\n. "$(dirname "$0")/lib-common"\nexit 0\n',
    "tools/test-data.py": '# reads the table and the guide\nTABLE = "data/table.tsv"\n' + BODY,
    "tools/hop0.py": "ZERO = 0\n",
    "tools/hop1.py": "import hop0\n",
    "tools/hop2.py": "import hop1\n",
    "tools/test-chain.py": imports("hop2") + BODY,
    "tools/deep0.py": "ZERO = 0\n",
    "tools/deep1.py": "import deep0\n",
    "tools/deep2.py": "import deep1\n",
    "tools/deep3.py": "import deep2\n",
    "tools/test-deep.py": imports("deep3") + BODY,
    "tools/check-scan.py": "import os\nFOUND = list(os.walk('.'))\n" + BODY,
    "tools/check-live.py": BODY,
    "data/conf.json": "{}\n",
    "data/table.tsv": "a\tb\n",
    "docs/guide.md": "A guide.\n",
}
# The fixture runner: the select mode that the plan gives tools/run_all_checks.sh, in bash
# builtins, with the variant hooks the --run cases use (FIXTURE_DROP leaves out the result of a
# command, FIXTURE_BAD_MODE writes another first record).
RUNNER = r'''#!/usr/bin/env bash
cd "$(dirname "$0")/.." || exit 1
failed=0
declare -A wanted=()
if [ -n "${RUN_ALL_CHECKS_SELECT:-}" ]; then
  while IFS= read -r line; do wanted["$line"]=1; done < "$RUN_ALL_CHECKS_SELECT"
  if [ -n "${FIXTURE_BAD_MODE:-}" ]; then printf 'mode\tother\n' > "$RUN_ALL_CHECKS_STATUS"
  else printf 'mode\tselect-v1\n' > "$RUN_ALL_CHECKS_STATUS"; fi
fi
run() {
  if [ -z "${RUN_ALL_CHECKS_SELECT:-}" ]; then "$@" || failed=1; return; fi
  printf 'seen\t%s\n' "$*" >> "$RUN_ALL_CHECKS_STATUS"
  [ -n "${wanted["$*"]:-}" ] || return 0
  local status=0
  "$@" || status=$?
  [ "$status" -eq 0 ] || failed=1
  [ "$*" = "${FIXTURE_DROP:-}" ] && return 0
  printf 'result\t%s\t%s\t0\n' "$*" "$status" >> "$RUN_ALL_CHECKS_STATUS"
}
''' + "".join(f"run {line}\n" for line in ROSTER) + r'''
if [ -n "${RUN_ALL_CHECKS_SELECT:-}" ]; then
  [ "$failed" -eq 0 ] && exit 3
  exit 1
fi
exit "$failed"
'''
CONFIG = {
    "whole_suite": json.loads((REPO / "tools" / "affected-tests.json").read_text(encoding="utf-8"))["whole_suite"],
    "scanners": {CHECK_SCAN: "tools/check-scan.py calls walk"},
    "exclusive": {CHECK_LIVE: "it stands in for a check that calls the network"},
}


def clean_env(tmp: Path) -> dict:
    """The environment of every subprocess: no GIT_ variable, and no system or global git config."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(HOME=str(tmp), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, TMPDIR=str(tmp / "t"),
               LC_ALL="C")
    return env


def build(tmp: Path, config: dict = CONFIG, runner: str = RUNNER) -> Path:
    root = tmp / "repo"
    (tmp / "t").mkdir(parents=True, exist_ok=True)
    for rel, text in FILES.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")
    (root / "tools" / "run_all_checks.sh").write_text(runner, encoding="utf-8")
    (root / "tools" / "affected-tests.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    return root


def git(root: Path, env: dict, *args) -> str:
    proc = subprocess.run(["git", "-C", str(root), "-c", "user.name=fixture", "-c", "user.email=",
                           "-c", "commit.gpgsign=false", *args], capture_output=True, text=True, env=env,
                          timeout=TIMEOUT)
    if proc.returncode:
        raise AssertionError(f"git {args}: {proc.stderr}")
    return proc.stdout


def make_repo(tmp: Path, **kwargs) -> tuple:
    root = build(tmp, **kwargs)
    env = clean_env(tmp)
    git(root, env, "init", "-q", "-b", "main")
    (root / ".gitignore").write_text("ignored/\n", encoding="utf-8")
    git(root, env, "add", "-A")
    git(root, env, "commit", "-q", "-m", "base")
    git(root, env, "branch", "base")
    return root, env


def cli(root: Path, env: dict, *args) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", "-B", str(SELECTOR), "--repo", str(root), "--base", "base", *args],
                          capture_output=True, text=True, env=env, timeout=TIMEOUT, cwd=str(root))


class Fixture(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.root = build(self.tmp)
        self.tree = at.Tree(self.root)

    def tearDown(self):
        self._tmp.cleanup()

    def pick(self, changed, disabled=()):
        result = at.select(self.tree, changed, disabled=disabled)
        return result, [c for c, _ in result["selected"]]

    def contrast(self, changed, want, rule):
        """want is the exact selection; with only rule disabled the selection must differ."""
        result, got = self.pick(changed)
        self.assertFalse(result["whole_suite"], result["whole_reasons"])
        self.assertEqual(got, want)
        off, got_off = self.pick(changed, disabled=(rule,))
        self.assertTrue(off["whole_suite"] or got_off != want,
                        f"disabling {rule} left the selection {got_off!r} unchanged")
        return result, off


# The case that shows each rule of RULES selecting what it must, and that disabling it changes that.
CONTRAST = {"r1": "test_r1_command_argument", "r2": "test_r2_spec_constant", "r3": "test_r3_path_reference",
            "r4": "test_r4_changed_test", "r5": "test_r5_scanner", "r6": "test_r6_whole_suite_paths",
            "r7": "test_r7_unknown_path"}


class RulesMetaCheck(unittest.TestCase):
    def test_every_rule_has_a_contrast_case(self):
        self.assertEqual(sorted(CONTRAST), sorted(at.RULES))
        for rule, method in CONTRAST.items():
            self.assertTrue(callable(getattr(RuleCases, method, None)), f"{rule}: no case {method}")


class RuleCases(Fixture):
    def test_r1_command_argument(self):
        result, off = self.contrast(["data/conf.json"], [CHECK_A, CHECK_SCAN], "r1")
        self.assertTrue(off["whole_suite"])
        self.assertIn("r7: data/conf.json", " ".join(off["whole_reasons"]))

    def test_r2_spec_constant(self):
        self.contrast(["tools/check-a.py"], [CHECK_A, TEST_A, CHECK_SCAN], "r2")

    def test_r2_ast_import(self):
        self.contrast(["tools/helper_mod.py"], [TEST_IMP, CHECK_SCAN], "r2")

    def test_r2_subprocess_path(self):
        self.contrast(["tools/sub-tool.py"], [TEST_SUB, CHECK_SCAN], "r2")

    def test_r2_bash_source(self):
        self.contrast(["tools/lib-common"], [TEST_SRC, CHECK_SCAN], "r2")

    def test_r2_hop_3_selected(self):
        result, _ = self.contrast(["tools/hop0.py"], [TEST_CHAIN, CHECK_SCAN], "r2")
        self.assertIn("in 3 hops", " ".join(dict(result["selected"])[TEST_CHAIN]))

    def test_r2_hop_4_falls_to_r7(self):
        result, got = self.pick(["tools/deep0.py"])
        self.assertTrue(result["whole_suite"])
        self.assertEqual(got, ROSTER)
        self.assertEqual(result["whole_reasons"], ["r7: tools/deep0.py is traced to no unit, so the selector fails closed"])
        self.assertNotIn(TEST_DEEP, {c for c, r in result["selected"] if any(x.startswith("r2") for x in r)})

    def test_r3_path_reference(self):
        self.contrast(["data/table.tsv"], [TEST_DATA, CHECK_SCAN], "r3")

    def test_r3_bare_word_is_no_reference(self):
        result, _ = self.pick(["docs/guide.md"])
        self.assertTrue(result["whole_suite"])
        self.assertEqual(result["whole_reasons"], ["r7: docs/guide.md is traced to no unit, so the selector fails closed"])

    def test_r4_changed_test(self):
        self.contrast(["tools/test-a.py"], [TEST_A, CHECK_SCAN], "r4")

    def test_r5_scanner(self):
        result, off = self.contrast(["tools/helper_mod.py"], [TEST_IMP, CHECK_SCAN], "r5")
        self.assertEqual([c for c, _ in off["selected"]], [TEST_IMP])
        empty, got = self.pick([])
        self.assertEqual((empty["whole_suite"], got), (False, []))

    def test_r6_whole_suite_paths(self):
        self.assertIn("tools/run_all_checks.sh", CONFIG["whole_suite"])
        self.assertIn("tools/affected-tests.py", CONFIG["whole_suite"])
        for path in CONFIG["whole_suite"]:
            with self.subTest(path=path):
                result, got = self.pick([path])
                self.assertTrue(result["whole_suite"])
                self.assertEqual(got, ROSTER)
                self.assertTrue(result["whole_reasons"][0].startswith(f"r6: {path} changed"))
                off, _ = self.pick([path], disabled=("r6",))
                self.assertFalse(off["whole_suite"], off["whole_reasons"])

    def test_r7_unknown_path(self):
        result, got = self.pick(["elsewhere/new.txt"])
        self.assertTrue(result["whole_suite"])
        self.assertEqual(got, ROSTER)
        self.assertEqual(result["whole_reasons"], ["r7: elsewhere/new.txt is traced to no unit, so the selector fails closed"])
        off, got_off = self.pick(["elsewhere/new.txt"], disabled=("r7",))
        self.assertFalse(off["whole_suite"])
        self.assertEqual(got_off, [CHECK_SCAN])

    def test_r7_names_only_the_untraced_path(self):
        result, _ = self.pick(["data/table.tsv", "elsewhere/new.txt"])
        self.assertEqual(result["whole_reasons"], ["r7: elsewhere/new.txt is traced to no unit, so the selector fails closed"])

    def test_control_character_is_a_usage_error(self):
        for path in ("tools/a\x01b.py", "tools/a\nb.py", "tools/a b.py", "tools/a\udcffb.py"):
            with self.subTest(path=repr(path)):
                with self.assertRaises(at.UsageError):
                    at.select(self.tree, [path])

    def test_unknown_rule_in_disabled_is_refused(self):
        with self.assertRaises(ValueError):
            at.select(self.tree, ["data/conf.json"], disabled=("r9",))


class ConfigCases(unittest.TestCase):
    def tree_with(self, raw: str):
        with tempfile.TemporaryDirectory() as name:
            root = build(Path(name))
            (root / "tools" / "affected-tests.json").write_text(raw, encoding="utf-8")
            return at.Tree(root)

    def test_good_config_loads(self):
        self.assertEqual(self.tree_with(json.dumps(CONFIG)).config["scanners"], CONFIG["scanners"])

    def test_bad_configs_are_refused(self):
        stale = dict(CONFIG, scanners={"python3 -I tools/gone.py": "gone"})
        missing = {k: v for k, v in CONFIG.items() if k != "exclusive"}
        extra = dict(CONFIG, other={})
        no_reason = dict(CONFIG, exclusive={CHECK_LIVE: " "})
        repeated = json.dumps(CONFIG)[:-1] + ', "exclusive": {}}'
        for label, raw in (("stale", json.dumps(stale)), ("missing", json.dumps(missing)),
                           ("extra", json.dumps(extra)), ("no reason", json.dumps(no_reason)),
                           ("repeated", repeated), ("not json", "{")):
            with self.subTest(label):
                with self.assertRaises(at.UsageError):
                    self.tree_with(raw)

    def test_repeated_run_line_is_refused(self):
        with tempfile.TemporaryDirectory() as name:
            root = build(Path(name), runner=RUNNER + f"run {TEST_A}\n")
            with self.assertRaises(at.UsageError):
                at.Tree(root)

    def test_default_jobs(self):
        self.assertEqual([at.default_jobs(n) for n in (1, 11, 12, 36, 96, 200)], [1, 1, 1, 3, 8, 8])


class ChangeSetCases(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.root, self.env = make_repo(self.tmp)

    def tearDown(self):
        self._tmp.cleanup()

    def listing(self, *args):
        proc = cli(self.root, self.env, "--json", *args)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def test_committed_staged_unstaged_and_untracked_changes_count(self):
        (self.root / "data" / "conf.json").write_text('{"a": 1}\n', encoding="utf-8")
        git(self.root, self.env, "commit", "-q", "-am", "committed")
        (self.root / "tools" / "helper_mod.py").write_text("VALUE = 2\n", encoding="utf-8")
        git(self.root, self.env, "add", "tools/helper_mod.py")
        (self.root / "tools" / "lib-common").write_text("#!/usr/bin/env bash\ncommon=2\n", encoding="utf-8")
        (self.root / "ignored").mkdir()
        (self.root / "ignored" / "x.txt").write_text("x\n", encoding="utf-8")
        out = self.listing()
        self.assertEqual(out["changed"], ["data/conf.json", "tools/helper_mod.py", "tools/lib-common"])
        self.assertFalse(out["whole_suite"])
        self.assertEqual([s["command"] for s in out["selected"]], [CHECK_A, TEST_IMP, TEST_SRC, CHECK_SCAN])
        (self.root / "notes.txt").write_text("untracked\n", encoding="utf-8")
        out = self.listing()
        self.assertIn("notes.txt", out["changed"])
        self.assertTrue(out["whole_suite"])
        self.assertEqual(out["whole_suite_reasons"], ["r7: notes.txt is traced to no unit, so the selector fails closed"])

    def test_deleted_file_is_traced_from_its_readers(self):
        git(self.root, self.env, "rm", "-q", "data/table.tsv")
        out = self.listing()
        self.assertEqual(out["changed"], ["data/table.tsv"])
        self.assertEqual([s["command"] for s in out["selected"]], [TEST_DATA, CHECK_SCAN])

    def test_deleted_extensionless_code_keeps_its_kind(self):
        (self.root / "tools" / "runner-x").write_text("#!/usr/bin/env python3\nVALUE = 1\n", encoding="utf-8")
        (self.root / "tools" / "test-a.py").write_text(FILES["tools/test-a.py"] + 'X = "tools/runner-x"\n',
                                                       encoding="utf-8")
        git(self.root, self.env, "add", "-A")
        git(self.root, self.env, "commit", "-q", "-m", "add runner-x")
        git(self.root, self.env, "branch", "-f", "base")
        git(self.root, self.env, "rm", "-q", "tools/runner-x")
        out = self.listing("--verbose")
        self.assertEqual([s["command"] for s in out["selected"]], [TEST_A, CHECK_SCAN])
        self.assertIn("r2:", " ".join(out["selected"][0]["reasons"]))

    def test_rename_counts_both_names(self):
        git(self.root, self.env, "mv", "tools/sub-tool.py", "tools/sub-tool2.py")
        out = self.listing()
        self.assertEqual(out["changed"], ["tools/sub-tool.py", "tools/sub-tool2.py"])
        self.assertTrue(out["whole_suite"])
        self.assertEqual(out["whole_suite_reasons"],
                         ["r7: tools/sub-tool2.py is traced to no unit, so the selector fails closed"])
        reasons = {s["command"]: s["reasons"] for s in out["selected"]}
        self.assertIn("r2: tools/test-sub.py reaches tools/sub-tool.py in 1 hop", reasons[TEST_SUB])

    def test_listing_is_in_roster_order_with_reasons(self):
        for rel in ("tools/test-src.sh", "tools/helper_mod.py", "data/conf.json"):
            with open(self.root / rel, "a", encoding="utf-8") as handle:
                handle.write("\n")
        proc = cli(self.root, self.env)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.splitlines(), [CHECK_A, TEST_IMP, TEST_SRC, CHECK_SCAN])
        self.assertIn("4 of 10 units selected", proc.stderr)
        proc = cli(self.root, self.env, "--verbose")
        lines = proc.stdout.splitlines()
        self.assertEqual(lines[0], CHECK_A)
        self.assertEqual(lines[1], "    # r1: data/conf.json is named by its command word data/conf.json")
        self.assertEqual([l for l in lines if not l.startswith("    # ")], [CHECK_A, TEST_IMP, TEST_SRC, CHECK_SCAN])

    def test_control_character_in_a_file_name_exits_2(self):
        (self.root / "data" / "bad\tname.txt").write_text("x\n", encoding="utf-8")
        proc = cli(self.root, self.env)
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertIn("control character", proc.stderr)
        self.assertEqual(proc.stdout, "")

    def test_base_starting_with_a_dash_exits_2(self):
        proc = subprocess.run([sys.executable, "-I", "-B", str(SELECTOR), "--repo", str(self.root), "--base=-x"],
                              capture_output=True, text=True, env=self.env, timeout=TIMEOUT)
        self.assertEqual(proc.returncode, 2, proc.stderr)

    def test_repo_selecting_git_variables_exit_2_before_git(self):
        self.assertEqual(cli(self.root, self.env).returncode, 0)
        for name, value in (("GIT_DIR", str(self.tmp / "nowhere")), ("GIT_INDEX_FILE", str(self.tmp / "i")),
                            ("GIT_CONFIG_COUNT", "1"), ("GIT_CONFIG_KEY_0", "core.x"), ("GIT_NAMESPACE", "n")):
            with self.subTest(name=name):
                proc = cli(self.root, dict(self.env, **{name: value}), "--run")
                self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
                self.assertIn(f"{name} set", proc.stderr)
                self.assertNotIn("failed (exit", proc.stderr)


class RunCases(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def run_with(self, change, *args, runner=RUNNER, **env):
        root, base_env = make_repo(self.tmp, runner=runner)
        (self.tmp / "marks").mkdir()
        for rel in change:
            with open(root / rel, "a", encoding="utf-8") as handle:
                handle.write("\n")
        full = dict(base_env, FIXTURE_MARKS=str(self.tmp / "marks"), **env)
        return cli(root, full, "--run", *args)

    def test_pass(self):
        proc = self.run_with(["data/conf.json", "tools/test-a.py"], "--jobs", "2")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("==> running 3 of 10 units in 2 shards;", proc.stdout)
        self.assertIn("==> every selected command passed: 3 of 10 units", proc.stdout)

    def test_failure_is_named(self):
        proc = self.run_with(["data/conf.json"], FIXTURE_CODES="check-a.py=4")
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn(f"  {CHECK_A} (exit 4)", proc.stdout)

    def test_whole_suite_runs_every_unit(self):
        proc = self.run_with(["elsewhere.txt"], "--jobs", "3")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("==> every selected command passed: 10 of 10 units (the whole suite)", proc.stdout)

    def test_runner_without_select_mode_is_refused(self):
        runner = RUNNER.replace("RUN_ALL_CHECKS_SELECT", "NO_SELECT")
        proc = self.run_with(["data/conf.json"], runner=runner)
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertIn("has no select mode", proc.stderr)
        self.assertNotIn("==> running", proc.stdout)

    def test_missing_result_is_gate_not_run(self):
        proc = self.run_with(["data/conf.json"], FIXTURE_DROP=CHECK_A)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn(f"==> GATE-NOT-RUN: {CHECK_A}", proc.stdout)

    def test_bad_first_record_fails(self):
        proc = self.run_with(["data/conf.json"], FIXTURE_BAD_MODE="1")
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("its first record is not mode<TAB>select-v1", proc.stdout)

    def test_exclusive_unit_runs_alone_after_the_others(self):
        proc = self.run_with(["elsewhere.txt"], "--jobs", "8", FIXTURE_SLEEP="1", FIXTURE_ALONE="check-live.py")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("in 8 shards and 1 exclusive shard", proc.stdout)

    def test_shard_past_its_time_bound_is_killed(self):
        started = time.monotonic()
        proc = self.run_with(["data/conf.json"], "--timeout", "3", FIXTURE_HANG="check-a.py")
        self.assertLess(time.monotonic() - started, 60)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("ran past 3 seconds and was killed", proc.stdout)
        self.assertIn(f"==> GATE-NOT-RUN: {CHECK_A}", proc.stdout)

    def test_tmpdir_inside_the_checkout_is_refused(self):
        proc = self.run_with(["data/conf.json"], TMPDIR=str(self.tmp / "repo" / "data"))
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertIn("lies inside the checkout", proc.stderr)


class VerdictCases(unittest.TestCase):
    ROSTER = ["a", "b", "c"]

    def records(self, *results, mode=("mode", "select-v1"), seen=None):
        out = [list(mode)] + [["seen", c] for c in (self.ROSTER if seen is None else seen)]
        return out + [["result", c, str(rc), "0"] for c, rc in results]

    def test_good_shards(self):
        self.assertEqual(at.verdict(self.ROSTER, ["a", "c"], 3, self.records(("a", 0), ("c", 0))),
                         ({"a": 0, "c": 0}, []))
        self.assertEqual(at.verdict(self.ROSTER, ["a"], 1, self.records(("a", 2))), ({"a": 2}, []))

    def test_bad_shards(self):
        cases = {
            "exit 0": (0, self.records(("a", 0))),
            "duplicate result": (3, self.records(("a", 0), ("a", 0))),
            "extra result": (3, self.records(("a", 0), ("b", 0))),
            "missing result": (3, self.records()),
            "missing seen": (3, self.records(("a", 0), seen=["a", "b"])),
            "seen out of order": (3, self.records(("a", 0), seen=["b", "a", "c"])),
            "bad first record": (3, self.records(("a", 0), mode=("mode", "v0"))),
            "exit disagrees": (3, self.records(("a", 1))),
            "exit disagrees the other way": (1, self.records(("a", 0))),
            "unreadable": (3, None),
        }
        for label, (code, records) in cases.items():
            with self.subTest(label):
                results, problems = at.verdict(self.ROSTER, ["a"], code, records)
                self.assertEqual(results, {})
                self.assertTrue(problems)


class RealTree(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree = at.Tree(REPO)

    def test_every_unit_script_exists(self):
        for unit in self.tree.units:
            if unit["script"] is not None:
                self.assertTrue((REPO / unit["script"]).is_file(), unit["command"])
        self.assertIn("plugin_manifests", self.tree.commands)

    def test_check_palette_change_selects_its_check_and_test(self):
        result = at.select(self.tree, ["tools/check-palette.py"])
        got = [c for c, _ in result["selected"]]
        self.assertFalse(result["whole_suite"], result["whole_reasons"])
        self.assertIn("python3 -I tools/check-palette.py", got)
        self.assertIn("python3 -I tools/test-check-palette.py", got)
        self.assertLess(len(got), len(self.tree.commands))

    def test_scanner_list_matches_the_structural_scan(self):
        self.assertEqual(sorted(self.tree.config["scanners"]), sorted(self.tree.scanners()))

    def test_exclusive_and_whole_suite_entries(self):
        self.assertEqual(sorted(self.tree.config["exclusive"]),
                         sorted(["python3 -I tools/check-release-checksum-live.py",
                                 "python3 -I tools/test-skill-version-consumers.py", "tools/release-dry-run.sh"]))
        for path in ("tools/run_all_checks.sh", "tools/affected-tests.py", "tools/affected-tests.json"):
            self.assertIn(path, self.tree.config["whole_suite"])

    def test_runner_and_selector_changes_select_the_whole_suite(self):
        for path in ("tools/run_all_checks.sh", "tools/affected-tests.py"):
            result = at.select(self.tree, [path])
            self.assertTrue(result["whole_suite"])
            self.assertEqual(len(result["selected"]), len(self.tree.commands))


if __name__ == "__main__":
    if shutil.which("git") is None:
        print("FAIL: git is required")
        sys.exit(1)
    program = unittest.main(exit=False, verbosity=1)
    sys.exit(0 if program.result.wasSuccessful() else 1)
