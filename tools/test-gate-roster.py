#!/usr/bin/env python3
"""Test tools/gate_roster.py: the roster, the policy, the partition and the plan.

The test loads tools/gate_roster.py and tools/test-run-all-checks.py by their paths, so neither
needs its folder on the module search path, and runs these cases.

Roster. The validations of plugin_manifests and the units, in source order, equal the command lines
that tools/test-run-all-checks.py reads from the committed tools/run_all_checks.sh, so the roster
and that test cannot read the script differently; the units are the lines that start with "run ",
plugin_manifests among them, and every unit that the committed policy names is one of them. A
script that holds no unit, a unit that repeats, a unit or a validation with a carriage return, a
tab or a vertical tab, plugin_manifests with no validation and validations with no plugin_manifests
are each refused, and roster reads the bytes of a file, so a carriage return before a line feed is
refused, never translated away.

Policy. The committed policy names, as exclusive, the live release checksum check, which calls gh
over the network, and the 2 units that make temporary git worktrees of the checkout, and holds no
serial group. A policy is refused when it names a unit that is not in the roster, names a unit a
second time in 1 list or across both, repeats a key, holds a key that is not read or a value of
another type, lacks a reason, has a reason that is blank or holds a line feed, or holds a serial
group of fewer than 2 units; the lists it returns keep source order.

Partition. For 1 to 8 shards, on the committed roster, with no weights and with varied weights,
every unit lands in exactly 1 shard, each shard in source order, and the same input gives the same
partition, whatever the order of the weight table. Worked examples pin the packing: heaviest first,
each to the lightest shard; ties by source order and to the lowest index; a unit missing from the
table weighing the largest weight it holds; a serial group packed as 1 unit; and decimal sums, so
0.7 and 0.1 weigh exactly 0.8, where binary floats would weigh less. A weight that is negative,
NaN, infinite, not a Decimal or keyed by a name that is not a unit is refused.

Plan. For 1 to 8 jobs the plan places every unit exactly once and no exclusive unit in a parallel
shard, the exclusive units in source order; a shard that receives no unit is left out; and a
partition that loses a unit makes the plan refuse. default_jobs gives the CPU count divided by 12,
rounded down, at least 1 and at most 8.

Command line. Each run of tools/gate_roster.py is a separate process with a time bound of
RUN_TIMEOUT seconds. --list prints the units, --check passes the committed files, --plan prints
every unit once, and a stale policy name and a --jobs of 0 each exit 2.

Residual: the cases read the roster and the policy, not the time a unit takes or whether a unit is
safe to run beside another; a reason in the policy is text that a reviewer reads.

Exit 0 when every case passes; 1 otherwise, naming each failing case.
"""

from __future__ import annotations

import importlib.util
import json
import random
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
MODULE_PATH = REPO_ROOT / "tools" / "gate_roster.py"
RUN_ALL_CHECKS_TEST = REPO_ROOT / "tools" / "test-run-all-checks.py"
SCRIPT = REPO_ROOT / "tools" / "run_all_checks.sh"
POLICY = REPO_ROOT / "tools" / "run-all-checks-parallel.json"
# The time bound of each run of tools/gate_roster.py, in seconds.
RUN_TIMEOUT = 60
EXCLUSIVE = (
    "python3 -I tools/check-release-checksum-live.py",
    "python3 -I tools/test-skill-version-consumers.py",
    "tools/release-dry-run.sh",
)


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


roster_module = load("gate_roster", MODULE_PATH)
RosterError = roster_module.RosterError
D = Decimal


def script(*lines: str) -> str:
    """A script text with a plugin_manifests function of 1 validation and the given lines."""
    return "\n".join(("plugin_manifests() {", "  claude plugin validate . --strict || status=1", "}",
                      *lines, ""))


def run_tool(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", "-B", str(MODULE_PATH), *args], stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=RUN_TIMEOUT)


class Roster(unittest.TestCase):
    def test_roster_equals_the_command_lines_of_the_battery_test(self):
        try:
            battery = load("test_run_all_checks", RUN_ALL_CHECKS_TEST)
        except SystemExit as error:
            self.fail(f"loading {RUN_ALL_CHECKS_TEST.name} exited {error.code}")
        text = SCRIPT.read_bytes().decode("utf-8")
        lines = [line for _, line in roster_module.source_lines(text)]
        self.assertEqual(lines, battery.command_lines(text))
        units = roster_module.roster(SCRIPT)
        self.assertEqual(units, [line[4:] for line in text.split("\n") if line.startswith("run ")])
        self.assertIn("plugin_manifests", units)
        self.assertGreater(len(units), 1)

    def test_committed_policy_names_units(self):
        units = roster_module.roster(SCRIPT)
        rules = roster_module.policy(units)
        self.assertEqual(rules["exclusive"], sorted(EXCLUSIVE, key=units.index))
        self.assertEqual(rules["serial_groups"], [])

    def test_units_in_source_order(self):
        self.assertEqual(roster_module.roster_of(script("run b", "run a", "run plugin_manifests", "  run c")),
                         ["b", "a", "plugin_manifests"])

    def test_refused_scripts(self):
        cases = {
            "no unit": "#!/usr/bin/env bash\n  run a\n",
            "a repeated unit": script("run a", "run plugin_manifests", "run a"),
            "a carriage return": script("run a\r", "run plugin_manifests"),
            "a tab": script("run a\tb", "run plugin_manifests"),
            "a vertical tab": script("run a\x0bb", "run plugin_manifests"),
            "a validation with a tab": script("run plugin_manifests").replace(". --strict", ".\t--strict"),
            "plugin_manifests with no validation": "plugin_manifests() {\n}\nrun a\nrun plugin_manifests\n",
            "validations with no plugin_manifests": script("run a"),
        }
        for label, text in cases.items():
            with self.subTest(label):
                with self.assertRaises(RosterError):
                    roster_module.roster_of(text)

    def test_roster_reads_bytes(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "run_all_checks.sh"
            path.write_bytes(script("run a", "run plugin_manifests").replace("\n", "\r\n").encode("utf-8"))
            with self.assertRaises(RosterError):
                roster_module.roster(path)
            path.write_bytes(b"run \xff\n")
            with self.assertRaises(RosterError):
                roster_module.roster(path)


UNITS = ["a", "b", "c", "d"]


def policy_text(exclusive=(), groups=(), **extra) -> str:
    data = {"exclusive": [{"unit": u, "reason": "r"} for u in exclusive],
            "serial_groups": [{"units": list(g), "reason": "r"} for g in groups], **extra}
    return json.dumps(data)


class Policy(unittest.TestCase):
    def test_policy_order_and_groups(self):
        rules = roster_module.policy_of(policy_text(exclusive=["c", "a"], groups=[["d", "b"]]), UNITS)
        self.assertEqual(rules, {"exclusive": ["a", "c"], "serial_groups": [["b", "d"]]})

    def test_refused_policies(self):
        cases = {
            "a stale exclusive name": policy_text(exclusive=["x"]),
            "a stale group name": policy_text(groups=[["a", "x"]]),
            "a name twice in exclusive": policy_text(exclusive=["a", "a"]),
            "a name in exclusive and in a group": policy_text(exclusive=["a"], groups=[["a", "b"]]),
            "a name twice in a group": policy_text(groups=[["a", "a"]]),
            "a name in 2 groups": policy_text(groups=[["a", "b"], ["b", "c"]]),
            "a group of 1": policy_text(groups=[["a"]]),
            "an unread key": policy_text(extra=[]),
            "a repeated key": '{"exclusive": [], "exclusive": [], "serial_groups": []}',
            "no reason": '{"exclusive": [{"unit": "a"}], "serial_groups": []}',
            "an empty reason": '{"exclusive": [{"unit": "a", "reason": " "}], "serial_groups": []}',
            "a reason with a line feed": '{"exclusive": [{"unit": "a", "reason": "r\\ns"}], "serial_groups": []}',
            "a unit that is not text": '{"exclusive": [{"unit": 1, "reason": "r"}], "serial_groups": []}',
            "exclusive not a list": '{"exclusive": {}, "serial_groups": []}',
            "serial_groups not a list": '{"exclusive": [], "serial_groups": {}}',
            "not JSON": "{",
            "not an object": "[]",
        }
        for label, text in cases.items():
            with self.subTest(label):
                with self.assertRaises(RosterError):
                    roster_module.policy_of(text, UNITS)


def weighted(names: list, seed: int) -> dict:
    rng = random.Random(seed)
    return {name: D(rng.randint(0, 400)) / 4 for name in names if rng.random() < 0.9}


class Partition(unittest.TestCase):
    def test_every_unit_once_in_source_order(self):
        units = roster_module.roster(SCRIPT)
        for weights in ({}, weighted(units, 1), weighted(units, 2)):
            for shards in range(1, 9):
                with self.subTest(shards=shards, weights=len(weights)):
                    parts = roster_module.partition(units, shards, weights)
                    self.assertEqual(len(parts), shards)
                    placed = [u for part in parts for u in part]
                    self.assertEqual(sorted(placed), sorted(units))
                    for part in parts:
                        self.assertEqual(part, sorted(part, key=units.index))

    def test_deterministic(self):
        units = roster_module.roster(SCRIPT)
        weights = weighted(units, 3)
        shuffled = list(weights.items())
        random.Random(4).shuffle(shuffled)
        first = roster_module.partition(units, 5, weights)
        self.assertEqual(first, roster_module.partition(units, 5, weights))
        self.assertEqual(first, roster_module.partition(units, 5, dict(shuffled)))

    def test_heaviest_first_to_the_lightest_shard(self):
        weights = {"a": D(5), "b": D(4), "c": D(3), "d": D(3), "e": D(3)}
        self.assertEqual(roster_module.partition(list("abcde"), 2, weights), [["a", "d"], ["b", "c", "e"]])

    def test_ties_by_source_order_and_lowest_index(self):
        self.assertEqual(roster_module.partition(list("abcd"), 2, {}), [["a", "c"], ["b", "d"]])
        self.assertEqual(roster_module.partition(list("dcba"), 2, {}), [["d", "b"], ["c", "a"]])

    def test_unweighted_unit_weighs_the_largest_weight(self):
        weights = {"a": D(10), "b": D(1)}
        self.assertEqual(roster_module.partition(list("abc"), 2, weights), [["a", "b"], ["c"]])

    def test_serial_group_is_one_unit(self):
        self.assertEqual(roster_module.partition(list("abcd"), 2, {}, [["a", "d"]]), [["a", "d"], ["b", "c"]])

    def test_decimal_sums(self):
        weights = {"p": D("0.8"), "q": D("0.7"), "r": D("0.1"), "s": D("0.05")}
        self.assertEqual(roster_module.partition(list("pqrs"), 2, weights), [["p", "s"], ["q", "r"]])

    def test_refused_weights(self):
        cases = {"negative": {"a": D(-1)}, "NaN": {"a": D("NaN")}, "infinite": {"a": D("Infinity")},
                 "a float": {"a": 1.5}, "an integer": {"a": 1}, "a stale name": {"x": D(1)}}
        for label, weights in cases.items():
            with self.subTest(label):
                with self.assertRaises(RosterError):
                    roster_module.check_weights(weights, UNITS)
        for shards in (0, -1, True, 1.0):
            with self.subTest(shards=shards):
                with self.assertRaises(RosterError):
                    roster_module.partition(UNITS, shards, {})


class Plan(unittest.TestCase):
    def test_every_unit_once_and_exclusive_alone(self):
        units = roster_module.roster(SCRIPT)
        rules = roster_module.policy(units)
        for jobs in range(1, 9):
            with self.subTest(jobs=jobs):
                shards, exclusive = roster_module.plan(units, jobs, weighted(units, jobs), rules)
                self.assertEqual(exclusive, sorted(EXCLUSIVE, key=units.index))
                parallel = [u for shard in shards for u in shard]
                self.assertEqual(sorted(parallel + exclusive), sorted(units))
                self.assertFalse(set(parallel) & set(EXCLUSIVE))
                self.assertEqual(len(shards), jobs)

    def test_empty_shards_left_out(self):
        rules = {"exclusive": ["d"], "serial_groups": []}
        weights = {name: D(0) for name in UNITS}
        self.assertEqual(roster_module.plan(UNITS, 4, weights, rules), ([["a", "b", "c"]], ["d"]))

    def test_lost_unit_refused(self):
        real = roster_module.partition

        def losing(*args, **kwargs):
            parts = real(*args, **kwargs)
            return [part[1:] if index == 0 else part for index, part in enumerate(parts)]

        rules = {"exclusive": [], "serial_groups": []}
        with mock.patch.object(roster_module, "partition", losing):
            with self.assertRaises(RosterError):
                roster_module.plan(UNITS, 2, {}, rules)

    def test_default_jobs(self):
        for cpus, jobs in ((96, 8), (200, 8), (24, 2), (12, 1), (11, 1), (1, 1), (0, 1)):
            with self.subTest(cpus=cpus):
                self.assertEqual(roster_module.default_jobs(cpus), jobs)


class CommandLine(unittest.TestCase):
    def test_list_check_and_plan(self):
        units = roster_module.roster(SCRIPT)
        listed = run_tool("--list")
        self.assertEqual((listed.returncode, listed.stdout.split("\n")[:-1]), (0, units))
        checked = run_tool("--check")
        self.assertEqual(checked.returncode, 0, checked.stderr)
        planned = run_tool("--plan", "--jobs", "3")
        self.assertEqual(planned.returncode, 0, planned.stderr)
        rows = [line.split("\t") for line in planned.stdout.split("\n")[:-1]]
        self.assertEqual(sorted(row[-1] for row in rows), sorted(units))
        self.assertEqual({row[1] for row in rows if row[0] == "shard"}, {"01", "02", "03"})
        self.assertEqual([row[1] for row in rows if row[0] == "exclusive"], sorted(EXCLUSIVE, key=units.index))

    def test_refusals_exit_2(self):
        with tempfile.TemporaryDirectory() as name:
            stale = Path(name) / "policy.json"
            stale.write_text(policy_text(exclusive=["python3 -I tools/no-such-check.py"]), encoding="utf-8")
            for args in (("--check", "--policy", str(stale)), ("--plan", "--policy", str(stale)),
                         ("--plan", "--jobs", "0"), ("--list", "--script", str(Path(name) / "missing.sh"))):
                with self.subTest(args=args):
                    result = run_tool(*args)
                    self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                    self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    result = unittest.main(exit=False, verbosity=1).result
    sys.exit(0 if result.wasSuccessful() else 1)
