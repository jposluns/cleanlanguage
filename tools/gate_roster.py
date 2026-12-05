#!/usr/bin/env python3
"""The check roster of tools/run_all_checks.sh and its weighted partition.

Roster. The roster is the list of units that tools/run_all_checks.sh runs, read from the script
itself, so no second list of checks is committed beside it. A unit is the text after "run " on a
line of the script that starts with it, a line being the text between line feeds, as bash reads the
script and as tools/test-run-all-checks.py reads its command lines, and the units keep the order of
their lines. The unit plugin_manifests stands for the function of that name, whose lines that start
with "  claude " and end in " || status=1" are its validations; they are part of that 1 unit and
never a unit of their own. source_lines gives the validations and the units together, each where it
stands in the script, and tools/test-gate-roster.py requires that list to equal the command lines
that tools/test-run-all-checks.py reads, so the 2 readings cannot drift apart. The roster is
refused, with no unit returned, when the script cannot be read or decoded as UTF-8, holds no unit,
holds a unit that repeats or one with a control character (a tab, a carriage return or another
character of Unicode category Cc), or holds plugin_manifests without validations or validations
without that unit.

Policy. tools/run-all-checks-parallel.json holds 2 lists, and nothing else. "exclusive" names the
units that must run with no other unit running beside them, each with a reason; a driver runs them
1 at a time, after every parallel shard has ended. "serial_groups" names sets of units that must
share a shard, each with a reason; a group is packed as 1 unit. Each unit that the policy names
must be a unit of the roster, and no unit may be named twice, in 1 list or across both, so a stale
or repeated name refuses the policy. Each entry needs a reason, a nonempty string with no control
character, and a serial group needs at least 2 units. The file is refused when it repeats a key or
holds a key other than those this docstring names, or a value of another type, such as a number.

Partition. partition is longest-processing-time packing with decimal weights: the units, a group
counting as 1 unit weighted by the sum of its members, are taken by weight descending, ties by the
source order of their first member, and each goes to the shard whose load is lightest, ties to the
lowest index. A unit that the weight table does not name gets the largest weight the table holds,
and every unit weighs 1 when the table is empty, so a new unit is never treated as cheap. Each
shard lists its units in source order. The same roster, shard count, weights and groups always give
the same partition. Weights change only how the units are spread, never which units run: plan
proves, before it returns, that every unit of the roster is placed exactly once, in a parallel
shard or in the exclusive list, and refuses otherwise. A weight must be a finite Decimal of at
least 0 and must name a unit of the roster. plan leaves out the shards that receive no unit, which
a table with weights of 0 can leave.

Jobs. default_jobs gives the shard count to use when none is asked for: the CPU count divided by
12, rounded down, at least 1 and at most 8.

Command line, with --script and --policy defaulting to the committed files:

  python3 -I tools/gate_roster.py --list           # the units, 1 per line, in source order
  python3 -I tools/gate_roster.py --check          # read the roster and the policy, print a count
  python3 -I tools/gate_roster.py --plan [--jobs N]

--plan prints, for each shard in order, a line "shard", a tab, the 2-digit shard number, a tab and
the unit, then a line "exclusive", a tab and the unit for each exclusive unit. This command line
has no weight table yet, so --plan weighs every unit 1. Exit 0 on success and 2 on a refused
roster, a refused policy, a failed placement proof or bad arguments.

Residual: the roster reads the text of the script, not what bash runs. A command that the script
runs other than through a column-zero "run " line, such as one written on an indented line, is not
a unit; tools/test-run-all-checks.py, which reads the same lines, requires every workflow run text
to be one of them. Nothing here runs a check, so a reason in the policy is text that a reviewer
reads, not a measured fact.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "run_all_checks.sh"
POLICY = HERE / "run-all-checks-parallel.json"
RUN_LINE = re.compile(r"run (.+)")
CLAUDE_LINE = re.compile(r"  (claude .+) \|\| status=1")
GROUP_UNIT = "plugin_manifests"
GROUP_START = "plugin_manifests() {"
POLICY_KEYS = ("exclusive", "serial_groups")
EXCLUSIVE_KEYS = ("unit", "reason")
GROUP_KEYS = ("units", "reason")
MAX_DEFAULT_JOBS = 8
CPUS_PER_JOB = 12


class RosterError(Exception):
    """The roster, the policy, the weights or the placement is refused."""


def _control(text: str) -> bool:
    return any(unicodedata.category(ch) == "Cc" for ch in text)


def source_lines(text: str) -> list:
    """(kind, line) for each validation of plugin_manifests and each unit, in source order, kind
    being "validation" or "unit"; each line is the text between line feeds."""
    found, inside = [], False
    for line in text.split("\n"):
        if line.startswith(GROUP_START):
            inside = True
        elif inside and line == "}":
            inside = False
        elif inside:
            m = CLAUDE_LINE.fullmatch(line)
            if m:
                found.append(("validation", m.group(1)))
        else:
            m = RUN_LINE.fullmatch(line)
            if m:
                found.append(("unit", m.group(1)))
    return found


def roster_of(text: str) -> list:
    """The units of the script text, in source order, or RosterError."""
    lines = source_lines(text)
    units = [line for kind, line in lines if kind == "unit"]
    validations = [line for kind, line in lines if kind == "validation"]
    if not units:
        raise RosterError("the script holds no line that starts with 'run '")
    repeated = sorted({u for u in units if units.count(u) > 1})
    if repeated:
        raise RosterError("these units repeat: " + ", ".join(repr(u) for u in repeated))
    bad = [u for u in units + validations if _control(u)]
    if bad:
        raise RosterError("these lines hold a control character: " + ", ".join(repr(u) for u in bad))
    if GROUP_UNIT in units and not validations:
        raise RosterError(f"the unit {GROUP_UNIT} runs no validation: its function holds no claude line")
    if validations and GROUP_UNIT not in units:
        raise RosterError(f"the function {GROUP_UNIT} holds validations, but no line runs {GROUP_UNIT}")
    return units


def roster(path: Path = SCRIPT) -> list:
    """The units of the script at path, read from its bytes, so no line end is translated."""
    try:
        text = Path(path).read_bytes().decode("utf-8")
    except (OSError, UnicodeError) as error:
        raise RosterError(f"cannot read {path}: {type(error).__name__}: {error}") from None
    return roster_of(text)


def _unique_keys(pairs):
    keys = [key for key, _ in pairs]
    repeated = sorted({key for key in keys if keys.count(key) > 1})
    if repeated:
        raise ValueError("repeated key: " + ", ".join(repeated))
    return dict(pairs)


def _keys(value, keys: tuple, what: str) -> dict:
    if not isinstance(value, dict):
        raise RosterError(f"{what} is a {type(value).__name__}, not an object")
    if set(value) != set(keys):
        raise RosterError(f"{what} has the keys {sorted(value)!r}, not {list(keys)!r}")
    return value


def _reason(value, what: str) -> str:
    if not isinstance(value, str) or not value.strip() or _control(value):
        raise RosterError(f"{what} needs a reason: a nonempty string with no control character")
    return value


def policy_of(text: str, units: list) -> dict:
    """{"exclusive": units, "serial_groups": lists of units} from the policy text, each list in
    source order, or RosterError."""
    try:
        data = json.loads(text, object_pairs_hook=_unique_keys)
    except (ValueError, RecursionError) as error:
        raise RosterError(f"the policy is not valid JSON: {error}") from None
    data = _keys(data, POLICY_KEYS, "the policy")
    order = {unit: index for index, unit in enumerate(units)}
    named = []

    def unit_name(value, what: str) -> str:
        if not isinstance(value, str):
            raise RosterError(f"{what} is a {type(value).__name__}, not a unit")
        if value not in order:
            raise RosterError(f"{what} names {value!r}, which is no unit of the roster")
        if value in named:
            raise RosterError(f"{what} names {value!r} a second time")
        named.append(value)
        return value

    if not isinstance(data["exclusive"], list):
        raise RosterError("exclusive is not a list")
    exclusive = []
    for index, entry in enumerate(data["exclusive"]):
        what = f"exclusive entry {index}"
        entry = _keys(entry, EXCLUSIVE_KEYS, what)
        _reason(entry["reason"], what)
        exclusive.append(unit_name(entry["unit"], what))
    if not isinstance(data["serial_groups"], list):
        raise RosterError("serial_groups is not a list")
    groups = []
    for index, entry in enumerate(data["serial_groups"]):
        what = f"serial group {index}"
        entry = _keys(entry, GROUP_KEYS, what)
        _reason(entry["reason"], what)
        members = entry["units"]
        if not isinstance(members, list) or len(members) < 2:
            raise RosterError(f"{what}: units is not a list of at least 2 units")
        groups.append(sorted((unit_name(m, f"{what} member {i}") for i, m in enumerate(members)),
                             key=order.__getitem__))
    return {"exclusive": sorted(exclusive, key=order.__getitem__), "serial_groups": groups}


def policy(units: list, path: Path = POLICY) -> dict:
    try:
        text = Path(path).read_bytes().decode("utf-8")
    except (OSError, UnicodeError) as error:
        raise RosterError(f"cannot read {path}: {type(error).__name__}: {error}") from None
    return policy_of(text, units)


def check_weights(weights: dict, units: list) -> None:
    """RosterError unless each key of weights is a unit and each value a finite Decimal >= 0."""
    known = set(units)
    for name, value in weights.items():
        if name not in known:
            raise RosterError(f"the weight of {name!r} names no unit of the roster")
        try:
            ok = isinstance(value, Decimal) and value.is_finite() and value >= 0
        except ArithmeticError:
            ok = False
        if not ok:
            raise RosterError(f"the weight of {name!r} is {value!r}, not a finite Decimal of at least 0")


def partition(names: list, shards: int, weights: dict, groups=()) -> list:
    """The units of names in shards lists, each in source order: longest-processing-time packing.

    A name that weights does not hold weighs the largest weight it holds, or 1 when it holds none.
    Each list of groups is packed as 1 unit, weighted by the sum of its members in names."""
    if isinstance(shards, bool) or not isinstance(shards, int) or shards < 1:
        raise RosterError(f"the shard count must be an integer of at least 1, not {shards!r}")
    default = max(weights.values()) if weights else Decimal(1)
    cost = [weights.get(name, default) for name in names]
    index = {name: i for i, name in enumerate(names)}
    packs, grouped = [], set()
    for group in groups:
        members = sorted(index[name] for name in group if name in index)
        if grouped & set(members):
            raise RosterError(f"a unit of the group {group!r} is in another group")
        if members:
            packs.append(members)
            grouped.update(members)
    packs += [[i] for i in range(len(names)) if i not in grouped]
    pack_cost = [sum((cost[i] for i in pack), Decimal(0)) for pack in packs]
    loads = [Decimal(0)] * shards
    members = [[] for _ in range(shards)]
    for p in sorted(range(len(packs)), key=lambda p: (-pack_cost[p], packs[p][0])):
        lightest = min(range(shards), key=lambda s: (loads[s], s))
        loads[lightest] += pack_cost[p]
        members[lightest].extend(packs[p])
    return [[names[i] for i in sorted(part)] for part in members]


def plan(units: list, jobs: int, weights: dict, rules: dict) -> tuple:
    """(parallel shards with at least 1 unit, exclusive units), or RosterError when the placement
    does not hold every unit of units exactly once."""
    check_weights(weights, units)
    exclusive = list(rules["exclusive"])
    alone = set(exclusive)
    parallel = [u for u in units if u not in alone]
    shards = [s for s in partition(parallel, jobs, weights, rules["serial_groups"]) if s]
    placed = [u for shard in shards for u in shard] + exclusive
    if sorted(placed) != sorted(units) or len(set(placed)) != len(placed):
        raise RosterError("the plan does not place every unit exactly once")
    return shards, exclusive


def default_jobs(cpus=None) -> int:
    """The CPU count divided by 12, rounded down, at least 1 and at most 8."""
    if cpus is None:
        cpus = os.cpu_count() or 1
    return max(1, min(MAX_DEFAULT_JOBS, cpus // CPUS_PER_JOB))


def positive(value: str) -> int:
    try:
        number = int(value, 10)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{value!r} is not a whole number") from None
    if number < 1:
        raise argparse.ArgumentTypeError(f"{value!r} is below 1")
    return number


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="The check roster of tools/run_all_checks.sh and its partition.")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--list", action="store_true", help="print the units in source order")
    action.add_argument("--check", action="store_true", help="read the roster and the policy")
    action.add_argument("--plan", action="store_true", help="print the shards and the exclusive units")
    parser.add_argument("--jobs", type=positive, default=None, help="the shard count for --plan")
    parser.add_argument("--script", type=Path, default=SCRIPT)
    parser.add_argument("--policy", type=Path, default=POLICY)
    args = parser.parse_args(argv)
    try:
        units = roster(args.script)
        if args.list:
            for unit in units:
                print(unit)
            return 0
        rules = policy(units, args.policy)
        if args.check:
            print(f"OK: {len(units)} units, {len(rules['exclusive'])} exclusive, "
                  f"{len(rules['serial_groups'])} serial groups")
            return 0
        jobs = args.jobs if args.jobs is not None else default_jobs()
        shards, exclusive = plan(units, jobs, {}, rules)
    except RosterError as error:
        print(f"gate_roster: refused: {error}", file=sys.stderr)
        return 2
    for number, shard in enumerate(shards, 1):
        for unit in shard:
            print(f"shard\t{number:02d}\t{unit}")
    for unit in exclusive:
        print(f"exclusive\t{unit}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
