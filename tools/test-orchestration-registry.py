#!/usr/bin/env python3
"""Tests for tools/check-orchestration-registry.py.

Pins the structural gate on `.aiqt/orchestration.json`: the committed registry must
stay valid, and every malformation class the hook would classify `bad` (a corrupt
registry has divergent, partly fail-open orchestrator outcomes once armed, and its
`orch_yield_tool` denies scheduling fail-closed even unarmed) must be rejected before
it lands. Runs offline with the standard library; the CI workflow invokes it after the
check itself.
"""

from __future__ import annotations

import ast
import contextlib
import copy
import errno
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
VALIDATOR = HERE / "check-orchestration-registry.py"
REPO_ROOT = HERE.parent
REAL_REGISTRY = REPO_ROOT / ".aiqt" / "orchestration.json"
REAL_HOOKS_JSON = REPO_ROOT / "plugin" / "aiqt-guardrails-hooks" / "hooks" / "hooks.json"
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "orchestration-registry.yml"
CONFIG_MD = REPO_ROOT / ".aiqt" / "config.md"
CLAUDE_MD = REPO_ROOT / ".claude" / "CLAUDE.md"
HOOK_PY = REPO_ROOT / "plugin" / "aiqt-guardrails-hooks" / "hooks" / "scripts" / "aiqt_hooks.py"
# The Python interpreter running these tests. It always resolves to a real interpreter, so a fixture whose
# argv[0] is PY is hermetic: it does not depend on /usr/bin/python3 existing on the test host. It is held
# in a plain name so the LaunchIsolation scan below (which looks for sys.executable list displays) judges
# only real gate launches, not enumerator fixtures that deliberately omit "-I".
PY = sys.executable
# The machine-state basenames the hooks write or read inside state_dir, transcribed from the sites in
# plugin/aiqt-guardrails-hooks/hooks/scripts/aiqt_hooks.py: `guard-events.jsonl` 22306,
# `turn-state.json` 22342, `_orch_save_turn_state` 22362, `dispatch-ledger.jsonl` 22858,
# `attestations-validated.json` 22932, `backlog-checkpoint.json` 23318-23319,
# `_orch_write_json_atomic` 23376, `_orch_write_json_atomic` 23392, `escape-spoof.json` 23513,
# `forced-exit.jsonl` 23551, `pending-asks.jsonl` 23832, `dispatch-ledger.jsonl` 27083,
# `attestations-validated.json` 33093,
# `forced-exit-surfaced.json` 33170, `os.replace` 33219, `resume-barrier.json` 33315-33317,
# `escape-spoof.json.surfaced` 33409, `resume-barrier.json` 33566, `lease-heartbeat.json` 33684,
# `write-scope.json` 36630; plus the "<name>.tmp" form of each file _orch_write_json_atomic replaces
# through a temporary sibling (22266-22287). Kept independent of the gate constant on purpose, so a name
# dropped from the gate list fails here; HookStateFileScan below also derives the set from the hook source
# and requires all three to agree.
HOOK_STATE_FILES = (
    "guard-events.jsonl", "turn-state.json", "backlog-checkpoint.json", "checkpoint-init.marker",
    "escape-spoof.json", "escape-spoof.json.surfaced", "forced-exit.jsonl", "pending-asks.jsonl",
    "dispatch-ledger.jsonl", "attestations-validated.json", "forced-exit-surfaced.json",
    "resume-barrier.json", "resume-barrier.json.unused", "write-scope.json",
    "backlog-checkpoint.json.tmp", "checkpoint-init.marker.tmp",
    "attestations-validated.json.tmp", "forced-exit-surfaced.json.tmp",
    "lease-heartbeat.json", "turn-state.json.tmp",
)

# A full stage-1 registry with every optional arming key present, used as the accept fixture. The
# paths are illustrative absolutes (the gate validates STRUCTURE, not existence), so this stays
# independent of any one machine's store layout.
STAGE1 = {
    "version": 1,
    "companion_stores": ["/opt/x/private"],
    "record": {
        "findings": "/opt/x/private/open-findings.md",
        "pending_decisions": "/opt/x/private/pending-decisions.md",
        "handoff": "/opt/x/private/session-handoff.md",
    },
    "lease": {"path": "/opt/x/private/session-state.md", "max_age_hours": 24},
    "state_dir": "/opt/x/private/orch-state",
    "dispatch_tools": [],
}

# The full stage-2 registry: STAGE1 plus the stage-2 arming keys, in the shape the plan proposes. Like
# STAGE1 its paths are illustrative absolutes; the yield_tools roster is checked against the real
# hooks.json of this checkout. `escape` is left undeclared here, so the hook uses its default sentinel
# name (`_ORCH_ESCAPE_NAME` at aiqt_hooks.py:22704-22705); ESCAPE_DECLARED is the one declared shape the
# gate admits, and the planned stage-2 value declares it (test_planned_stage2_value_accepted).
STAGE2 = {
    **STAGE1,
    "enumerator": {
        "argv": [PY, "-I", "tools/orch-enumerate-backlog.py", "/opt/x/private/backlog.md"],
        "timeout": 5,
    },
    "yield_tools": ["ScheduleWakeup", "CronCreate"],
    "mode": {"path": "/opt/x/private/operating-mode.md"},
    "staleness": {"task_hours": 24, "external_hours": 72},
    "attestations": "/opt/x/private/attestations.jsonl",
    "mistakes_register": "/opt/x/private/mistakes-register.jsonl",
}
ESCAPE_DECLARED = {"path": "ESCAPE-ALLOW-YIELD"}

# Class record: every key the gate accepts as OPTIONAL, at any nesting level, classified by what the
# hook in plugin/aiqt-guardrails-hooks/hooks/scripts/aiqt_hooks.py does when the key is absent. Each entry
# is (category, required_with, reason):
#   "b"            absence is a deliberate, meaningful state: an arming key left undeclared arms nothing,
#                  or the hook falls back to the stricter or the visibly fail-closed outcome;
#   "conditional"  absence is meaningful only while none of `required_with` is declared; alongside any of
#                  them the hook would silently default (category a), so the gate requires the key there.
# A key whose absence silently defaults a control the project relies on, whenever its parent is declared
# (category a), is not listed: the gate requires it (lease.max_age_hours, enumerator.argv,
# enumerator.timeout, staleness.task_hours, staleness.external_hours, mode.path, escape.path, lease.path).
# OptionalKeyClassProbe derives the optional set from the gate and requires it to equal this table, so a key
# the gate newly treats as optional is a red test until it is classified here.
# Not listed because the gate rejects it outright (LEASE_KEYS): lease.holder_is_session_id. Its absence keeps
# the default holder model (aiqt_hooks.py:22633, 22651), an open maintainer decision.
OPTIONAL_KEY_CLASSIFICATION = {
    "companion_stores": ("b", (), "absent, _wrtscp_companion_stores returns no store (aiqt_hooks.py:"
                         "36932-36934), so no cross-repository exemption is granted: the stricter state"),
    "record": ("b", (), "an arming key: absent, the resume audit runs no record probe "
               "(`_orch_record_block` at aiqt_hooks.py:32752, "
               "`_orch_merge_pending_findings` at 32833-32836) and the barrier allowlist keeps only "
               "state_dir and the registry files (`allow_prefixes` at aiqt_hooks.py:33580-33587)"),
    "lease": ("b", (), "an arming key: absent, scope is live only through a mode record "
              "(`_orch_scope_live` at aiqt_hooks.py:22611-22613, `_orch_mode` at 22654) and the "
              "resume audit runs no lease probe (`_orch_resume_probes` at aiqt_hooks.py:32794-32795)"),
    "state_dir": ("conditional",
                  ("record", "lease", "enumerator", "yield_tools", "mode", "escape", "attestations",
                   "mistakes_register"),
                  "absent, the hooks use the per-user XDG default (aiqt_hooks.py:22142-22146), which this gate "
                  "never sees; harmless only while no declared path or control writes or reads there"),
    "dispatch_tools": ("b", (), "absent, the hook reads an empty list (aiqt_hooks.py:27060-27061), the one "
                       "value the gate admits, so only a run_in_background Bash call is a dispatch (27062)"),
    "enumerator": ("b", (), "an arming key: absent, _orch_enumerate returns NO_ENUMERATOR (aiqt_hooks.py:"
                   "22819-22823) and an in-scope Stop is denied on it "
                   "(`enum_status` at aiqt_hooks.py:23067-23100), the stage-1 "
                   "state .aiqt/config.md documents"),
    "yield_tools": ("b", (), "an arming key: absent, orch_yield_tool allows every scheduling call as out of "
                    "roster (aiqt_hooks.py:23688-23690), as .aiqt/config.md documents"),
    "mode": ("b", (), "an arming key: absent, _orch_mode returns None (aiqt_hooks.py:22522-22525), scope rests "
             "on the lease alone (`_orch_mode` at 22654), and orch_ask_guard allows with a fail-open "
             "audit event (aiqt_hooks.py:23815-23818), as .aiqt/config.md documents"),
    "attestations": ("b", (), "absent, _orch_attestation_refs returns None (aiqt_hooks.py:22929-22931), which "
                     "keeps the free-text blocker evidence path unchanged (aiqt_hooks.py:22967-22968); adoption "
                     "is an open maintainer decision (.aiqt/config.md)"),
    "mistakes_register": ("b", (), "absent, the resume audit runs no mistakes-register chain check "
                          "(aiqt_hooks.py:33132-33133); adoption is an open maintainer decision "
                          "(.aiqt/config.md)"),
    "staleness": ("conditional", ("enumerator", "attestations"),
                  "absent, the hook applies 24 hours to both horizons "
                  "(`_schema_staleness` at aiqt_hooks.py:23245-23249); harmless only while neither "
                  "reader is declared: the enumerated-backlog classification "
                  "(`classify_backlog` at aiqt_hooks.py:23418-23437) and the attestation derivation "
                  "(`_orch_attestation_derive` at aiqt_hooks.py:33049, "
                  "`_orch_validate_attestations` at 33111)"),
    "escape": ("b", (), "absent, the hook uses its default sentinel name in the state_dir anchor "
               "(`_ORCH_ESCAPE_NAME` at aiqt_hooks.py:22704-22705, "
               "the name `ESCAPE-ALLOW-YIELD` at 21689)"),
    "record.findings": ("b", (), "an arming key for its probes: absent, the resume audit skips the findings "
                        "readability probe and the in-hook merge_pending drift probe "
                        "(`_orch_record_surface_read` at aiqt_hooks.py:32787-32793, "
                        "`_orch_merge_pending_findings` at 32833-32836); tools/check_record_drift.py "
                        "stays the authoritative drift gate (32827-32828)"),
    "record.pending_decisions": ("b", (), "absent, _orch_pending_haystack returns None (aiqt_hooks.py:"
                                 "22901-22904) and a human-decision item is held as cannot-evaluate "
                                 "(`pending_haystack` at aiqt_hooks.py:23000), which denies a stop: "
                                 "fail-closed and visible, not a silent default"),
    "record.handoff": ("b", (), "an arming key for its probes: absent, the resume audit skips the handoff "
                       "branch and gate-marker probes (`handoff_path` at aiqt_hooks.py:32758-32786) and the "
                       "barrier allowlist omits it (`allow_prefixes` at aiqt_hooks.py:33582-33585), the "
                       "stricter "
                       "direction"),
}


def _with_required_params(payload):
    """Fixture isolation: give a dict fixture the parameter keys the gate requires alongside a
    declared control (lease.max_age_hours with a lease object, staleness with enumerator or attestations)
    when it omits them, so only the rule a reject fixture targets can reject it. The gate checks those
    parameters last, so this changes no verdict a targeted rule reaches first; it keeps a regressed
    targeted rule from hiding behind a parameter rejection."""
    if not isinstance(payload, dict):
        return payload
    payload = dict(payload)
    lease = payload.get("lease")
    if isinstance(lease, dict) and "max_age_hours" not in lease:
        payload["lease"] = {**lease, "max_age_hours": 24}
    if "staleness" not in payload and any(key in payload for key in ("enumerator", "attestations")):
        payload["staleness"] = dict(STAGE2["staleness"])
    return payload


def _run_full(path) -> subprocess.CompletedProcess:
    """Run the validator against `path`; return the completed process (exit code and stderr)."""
    return subprocess.run(
        [sys.executable, "-I", str(VALIDATOR), str(path)],
        capture_output=True, text=True,
    )


def _run(path) -> int:
    """Run the validator against `path`; return its exit code."""
    return _run_full(path).returncode


def _make_exe(directory, name, target=None) -> str:
    """Create `name` in `directory`: a symlink to `target` when given, else a small executable regular
    file that is not a Python interpreter. Return its absolute path."""
    p = Path(directory) / name
    if target is None:
        p.write_text("#!/bin/false\n", encoding="utf-8")
        p.chmod(0o755)
    else:
        os.symlink(target, str(p))
    return str(p)


def _gate_copy(tree, hooks_json=None) -> Path:
    """Copy the gate to <tree>/tools, so its ROOT (and so its HOOKS_JSON and the checkout it inspects for
    the enumerator script) is <tree>. When `hooks_json` is given it is written at the plugin path under
    <tree>; otherwise none exists. Return the copied gate path."""
    tools_dir = Path(tree) / "tools"
    tools_dir.mkdir(parents=True, exist_ok=True)
    gate = tools_dir / "check-orchestration-registry.py"
    shutil.copyfile(VALIDATOR, gate)
    if hooks_json is not None:
        hp = Path(tree) / "plugin" / "aiqt-guardrails-hooks" / "hooks" / "hooks.json"
        hp.parent.mkdir(parents=True, exist_ok=True)
        hp.write_text(hooks_json, encoding="utf-8")
    return gate


def _write(tmpdir, payload) -> Path:
    """Write `payload` (a str written verbatim, or any object dumped as JSON) to a temp file."""
    p = Path(tmpdir) / "orchestration.json"
    if isinstance(payload, str):
        p.write_text(payload, encoding="utf-8")
    else:
        p.write_text(json.dumps(payload), encoding="utf-8")
    return p


class RealRegistry(unittest.TestCase):
    def test_committed_registry_is_valid(self):
        # The actual committed registry must always pass; this is the regression guard.
        # A missing committed registry is a failure, not a skip: this is the regression guard
        # on the committed file, so its absence must be visible in the test result.
        if not REAL_REGISTRY.exists():
            self.fail("no committed .aiqt/orchestration.json; the regression guard has nothing to check")
        self.assertEqual(_run(REAL_REGISTRY), 0)

    def test_committed_registry_is_stage1_armed(self):
        # The change-carries-check on the REAL file: the committed stage-1 registry must carry the
        # recorder/audit arming keys AND validate. This assertion is RED on a tree that still ships the
        # two-key registry (record/lease/state_dir absent) and green only once the arming change lands,
        # so the gate's own test suite fails without the flip it guards.
        if not REAL_REGISTRY.exists():
            self.fail("committed .aiqt/orchestration.json is missing; the stage-1 arming registry "
                      "must be present and armed")
        obj = json.loads(REAL_REGISTRY.read_text(encoding="utf-8"))
        for key in ("record", "lease", "state_dir", "dispatch_tools"):
            self.assertIn(key, obj, "committed registry is missing the stage-1 arming key {!r}".format(key))
        self.assertIn("path", obj["lease"])
        self.assertEqual(_run(REAL_REGISTRY), 0)


class Accepts(unittest.TestCase):
    def test_absent_is_ok(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(_run(Path(d) / "does-not-exist.json"), 0)

    def test_minimal_companion_store(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(_run(_write(d, {"version": 1, "companion_stores": ["/opt/x/private"]})), 0)

    def test_version_only(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(_run(_write(d, {"version": 1})), 0)

    def test_empty_companion_list(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(_run(_write(d, {"version": 1, "companion_stores": []})), 0)

    def test_full_stage1_fixture(self):
        # A full stage-1 registry with every optional arming key present must validate.
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(_run(_write(d, STAGE1)), 0)

    def test_dispatch_tools_empty_list_accepted(self):
        # The committed shape: an empty list stays valid (it still requires a readable hooks.json).
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(_run(_write(d, {"version": 1, "dispatch_tools": []})), 0)


    def test_record_sibling_of_state_dir_accepted(self):
        # A record path that is a SIBLING of state_dir (shares a parent but is NOT inside it) is not a
        # collision and must still validate. The containment check compares component-wise (commonpath),
        # so "/opt/x/orch-state-extra/..." must not be read as inside "/opt/x/orch-state" (their commonpath
        # is /opt/x, not the state_dir).
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(_run(_write(d, {
                "version": 1, "state_dir": "/opt/x/orch-state",
                "record": {"handoff": "/opt/x/orch-state-extra/session-handoff.md"},
            })), 0)

    def test_absent_state_dir_path_accepted(self):
        # The best-effort non-directory check must NOT fire when the path does not exist:
        # the gate cannot verify a not-yet-created directory, so an absent state_dir path stays valid.
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(_run(_write(d, {
                "version": 1, "state_dir": str(Path(d) / "not-created-yet")})), 0)

    def test_existing_directory_state_dir_accepted(self):
        # A state_dir that EXISTS as a real directory passes the best-effort gate-time type check.
        with tempfile.TemporaryDirectory() as d:
            sd = Path(d) / "orch-state"
            sd.mkdir()
            self.assertEqual(_run(_write(d, {"version": 1, "state_dir": str(sd)})), 0)

    def test_symlink_record_resolving_outside_state_dir_accepted(self):
        # Over-rejection guard for the resolved-path check: a record path through a symlink that resolves
        # OUTSIDE state_dir must still be ACCEPTED. real dir D is state_dir; a SEPARATE real dir E; sibling
        # symlink L -> E; record.handoff = "<L>/session-handoff.md" resolves to E/session-handoff.md, which
        # is not on or inside D. Both the lexical and the resolved-path checks must accept (exit 0), so the
        # new resolved-path containment does not over-reject a legitimate symlinked record location.
        with tempfile.TemporaryDirectory() as d:
            state_dir = Path(d) / "state"
            state_dir.mkdir()
            elsewhere = Path(d) / "elsewhere"
            elsewhere.mkdir()
            alias = Path(d) / "alias"
            os.symlink(str(elsewhere), str(alias))
            reg = _write(d, {
                "version": 1, "state_dir": str(state_dir),
                "record": {"handoff": str(alias / "session-handoff.md")},
            })
            self.assertEqual(_run(reg), 0)

    def test_absent_state_dir_deep_path_accepted(self):
        # Over-rejection guard for the state_dir type check: a GENUINELY-ABSENT state_dir (missing leaf AND
        # missing parent) raises FileNotFoundError on lstat, which is absence -> accept (the not-yet-created
        # residual stays disclosed). Only a NON-FileNotFound OSError (ENOTDIR/ENAMETOOLONG/...) is the
        # known-unusable case the classification rejects, so this genuinely-absent path must stay
        # GREEN after that change. RED would signal the classification over-rejects real absence.
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(_run(_write(d, {
                "version": 1, "state_dir": str(Path(d) / "absent-parent" / "state")})), 0)

    # --- stage-2 arming keys ------------------------------------------------------------------------
    def test_full_stage2_fixture(self):
        # The full stage-2 registry validates, including the yield_tools roster against the real
        # orch_yield_tool matcher in hooks.json. Every stage-2 reject fixture is derived from this one.
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(_run(_write(d, STAGE2)), 0)

    def test_escape_undeclared_accepted(self):
        # An escape-undeclared registry: no `escape` key, so the hook uses its default name
        # (`_ORCH_ESCAPE_NAME` at aiqt_hooks.py:22704-22705).
        self.assertNotIn("escape", STAGE2)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(_run(_write(d, {"version": 1, "state_dir": "/opt/x/orch-state"})), 0)

    def test_escape_bare_names_accepted(self):
        # A bare file name joins directly onto the anchor (`os.path.join` at aiqt_hooks.py:22703), so it is
        # admitted, the default name included, on its own and in the full stage-2 fixture.
        for name in ("ESCAPE-ALLOW-YIELD", "operator-release", ".escape", "e" * 64):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as d:
                self.assertEqual(_run(_write(d, {"version": 1, "state_dir": "/opt/x/orch-state",
                                                 "escape": {"path": name}})), 0)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(_run(_write(d, {**STAGE2, "escape": ESCAPE_DECLARED})), 0)

    def test_enumerator_and_yield_tools_without_registers_accepted(self):
        # attestations and mistakes_register are optional: the stop and yield guards arm without them. The
        # declared enumerator requires staleness, so both horizons are declared.
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(_run(_write(d, {
                "version": 1, "state_dir": "/opt/x/orch-state", "staleness": STAGE2["staleness"],
                "enumerator": STAGE2["enumerator"], "yield_tools": STAGE2["yield_tools"]})), 0)


class Rejects(unittest.TestCase):
    # Test isolation: the gate rule "a declared record/lease requires
    # state_dir" rejects ANY record/lease fixture that omits state_dir, regardless of whether the fixture's
    # OWN targeted check fires -- so a regression of that targeted check would go undetected (proven by
    # mutation). For a reject fixture that declares record/lease but no state_dir, inject a DISJOINT (no
    # collision with the fixture's paths) and ABSENT (the gate's lstat type check stays inert) state_dir, so
    # that rule is inert here and ONLY the fixture's targeted check can reject it. The two
    # test_*_without_state_dir_rejected tests, whose target IS the rule, opt out with add_state_dir=False.
    _ISO_STATE_DIR = "/opt/orch-isolate-sd"

    def _reject(self, payload, add_state_dir=True, add_params=True):
        if add_params:
            payload = _with_required_params(payload)
        if (add_state_dir and isinstance(payload, dict)
                and ("record" in payload or "lease" in payload) and "state_dir" not in payload):
            payload = {**payload, "state_dir": self._ISO_STATE_DIR}
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(_run(_write(d, payload)), 1)

    def test_invalid_json(self):
        self._reject("{ not json")

    def test_top_level_not_object(self):
        self._reject([1, 2, 3])

    def test_version_missing(self):
        self._reject({"companion_stores": ["/opt/x"]})

    def test_version_two(self):
        self._reject({"version": 2})

    def test_version_bool(self):
        # bool is a subclass of int; it must be rejected, mirroring the hook's `type(v) is int`.
        self._reject({"version": True})

    def test_version_string(self):
        self._reject({"version": "1"})

    def test_companion_not_a_list(self):
        self._reject({"version": 1, "companion_stores": "/opt/x"})

    def test_companion_relative_path(self):
        self._reject({"version": 1, "companion_stores": ["relative/path"]})

    def test_companion_empty_string(self):
        self._reject({"version": 1, "companion_stores": [""]})

    def test_companion_non_string(self):
        self._reject({"version": 1, "companion_stores": [123]})

    def test_companion_control_char_low(self):
        self._reject({"version": 1, "companion_stores": ["/opt/x\nevil"]})

    def test_companion_control_char_del(self):
        # 0x7f (DEL) is >= 0x20 but the hook rejects it too; the gate must match.
        self._reject({"version": 1, "companion_stores": ["/opt/x\u007f"]})

    def test_present_but_unreadable_dangling_symlink(self):
        # A dangling registry symlink is present (lstat succeeds) but unreadable (open follows to a
        # missing target); the hook classifies this bad, so the gate must fail, not treat it as absent.
        with tempfile.TemporaryDirectory() as d:
            link = Path(d) / "orchestration.json"
            os.symlink(str(Path(d) / "missing-target.json"), str(link))
            self.assertEqual(_run(link), 1)

    def test_invalid_utf8(self):
        # A non-UTF-8 registry must fail CLEANLY: a FAIL diagnostic on stderr, no traceback. Asserting
        # only exit 1 would pass even without the decode handler (an uncaught traceback also exits 1),
        # so this checks stderr and therefore fails without the handler that catches the read-time
        # UnicodeError.
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "orchestration.json"
            p.write_bytes(b"\xff\xfe\x00")
            r = subprocess.run(
                [sys.executable, "-I", str(VALIDATOR), str(p)], capture_output=True, text=True,
            )
            self.assertEqual(r.returncode, 1)
            self.assertIn("FAIL", r.stderr)
            self.assertNotIn("Traceback", r.stderr)

    def test_deeply_nested_json_is_clean_fail(self):
        # Deeply-nested JSON overflows json's recursive scanner with RecursionError, which is NOT a
        # ValueError. Without RecursionError in the parse except it would escape as an uncaught traceback
        # (still exit 1, but an ugly diagnostic); with it the gate emits a clean FAIL. Assert exit 1, a
        # FAIL diagnostic, and NO traceback. The payload is written as raw bytes, not via the dict-based
        # _write helper (which would round-trip through json.dumps).
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "orchestration.json"
            p.write_bytes(b"[" * 100000 + b"]" * 100000)
            r = subprocess.run(
                [sys.executable, "-I", str(VALIDATOR), str(p)], capture_output=True, text=True,
            )
            self.assertEqual(r.returncode, 1)
            self.assertIn("FAIL", r.stderr)
            self.assertNotIn("Traceback", r.stderr)

    # --- stage-1 arming keys ------------------------------------------------------------------------
    def test_unknown_top_level_key(self):
        # A key outside the allowlist lands only with its own gate extension, so it is rejected rather than
        # shipping an ahead-of-gate registry an installed reader would act on. Before stage 2 this case
        # used `enumerator`, which is now allowlisted and covered by its own reject tests below.
        self._reject({"version": 1, "bogus_arming_key": {"argv": ["true"]}})

    def test_record_not_a_dict(self):
        self._reject({"version": 1, "record": "/opt/x/findings.md"})

    def test_record_empty(self):
        self._reject({"version": 1, "record": {}})

    def test_record_unknown_subkey(self):
        self._reject({"version": 1, "record": {"bogus": "/opt/x/findings.md"}})

    def test_record_empty_path(self):
        self._reject({"version": 1, "record": {"findings": ""}})

    def test_record_relative_path(self):
        self._reject({"version": 1, "record": {"findings": "relative/findings.md"}})

    def test_record_control_char_path(self):
        self._reject({"version": 1, "record": {"findings": "/opt/x/find\nings.md"}})

    def test_record_nul_in_path(self):
        # A NUL in a declared record path is the load-bearing case: it would raise inside the hook's
        # orch_resume_barrier realpath walk (aiqt_hooks.py:33588) on a PreToolUse event, and that
        # dispatcher fails closed exit 2 on a handler crash. The gate rejects it here.
        self._reject({"version": 1, "record": {"findings": "/opt/x/find" + chr(0) + "ings.md"}})

    def test_lease_missing_path(self):
        self._reject({"version": 1, "lease": {"max_age_hours": 24}})

    def test_lease_max_age_bool(self):
        # bool is a subclass of int; True/False are not durations.
        self._reject({"version": 1, "lease": {"path": "/opt/x/lease", "max_age_hours": True}})

    def test_lease_max_age_zero(self):
        self._reject({"version": 1, "lease": {"path": "/opt/x/lease", "max_age_hours": 0}})

    def test_lease_max_age_negative(self):
        self._reject({"version": 1, "lease": {"path": "/opt/x/lease", "max_age_hours": -1}})

    def test_lease_max_age_string(self):
        self._reject({"version": 1, "lease": {"path": "/opt/x/lease", "max_age_hours": "24"}})

    def test_lease_max_age_over_horizon(self):
        self._reject({"version": 1, "lease": {"path": "/opt/x/lease", "max_age_hours": 9999}})

    def test_lease_unknown_subkey(self):
        # holder_is_session_id is the settled omission: an unknown lease key is rejected, mechanically
        # keeping it out of the committed registry.
        self._reject({"version": 1, "lease": {"path": "/opt/x/lease", "holder_is_session_id": True}})

    def test_state_dir_control_char(self):
        self._reject({"version": 1, "state_dir": "/opt/x/orch\tstate"})

    def test_state_dir_relative(self):
        self._reject({"version": 1, "state_dir": "orch-state"})

    def test_dispatch_tools_not_a_list(self):
        self._reject({"version": 1, "dispatch_tools": "Workflow"})

    def test_dispatch_tools_non_string_entry(self):
        self._reject({"version": 1, "dispatch_tools": [123]})

    def test_dispatch_tools_outside_matcher(self):
        # Workflow is not in the orch_dispatch_ledger PostToolUse matcher ("Bash|TaskOutput",
        # hooks.json:353), so the hook never sees that tool and the entry would be a silent no-op.
        self._reject({"version": 1, "dispatch_tools": ["Workflow"]})

    def test_dispatch_tools_bash_rejected(self):
        # "Bash" is inside the matcher, but listing it makes the hook treat every Bash call,
        # foreground included, as a dispatch and record it (`is_dispatch` at aiqt_hooks.py:27062-27063).
        # The rejection names that hook line, so this cannot pass on some other rule.
        with tempfile.TemporaryDirectory() as d:
            r = _run_full(_write(d, {"version": 1, "dispatch_tools": ["Bash"]}))
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("aiqt_hooks.py:27062-27063", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_dispatch_tools_taskoutput_rejected(self):
        # "TaskOutput" is inside the matcher, but the hook routes it to its completion branch
        # (aiqt_hooks.py:27047) before it reads the list (aiqt_hooks.py:27060), so the entry is inert.
        with tempfile.TemporaryDirectory() as d:
            r = _run_full(_write(d, {"version": 1, "dispatch_tools": ["TaskOutput"]}))
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("aiqt_hooks.py:27047", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    # --- record/lease path colliding with state_dir -------------------------------------------------
    # A declared record/lease path ON or INSIDE state_dir collides with the machine-state files the hooks
    # write there: orch_resume_audit replaces <state_dir>/resume-barrier.json unconditionally through
    # _orch_barrier_write, which writes a temporary file beside it and then calls os.replace
    # (aiqt_hooks.py:33315, 33324-33325), so such a path would be clobbered by that hook write. The gate
    # rejects the dangerous config. These are RED without the cross-field collision check (the per-key
    # validation accepts each path in isolation).
    def test_record_path_inside_state_dir_rejected(self):
        self._reject({"version": 1, "state_dir": "/opt/x/orch-state",
                      "record": {"handoff": "/opt/x/orch-state/resume-barrier.json"}})

    def test_lease_path_inside_state_dir_rejected(self):
        self._reject({"version": 1, "state_dir": "/opt/x/orch-state",
                      "lease": {"path": "/opt/x/orch-state/session-state.md"}})

    def test_record_path_equal_to_state_dir_rejected(self):
        self._reject({"version": 1, "state_dir": "/opt/x/orch-state",
                      "record": {"handoff": "/opt/x/orch-state"}})

    def test_record_without_state_dir_rejected(self):
        # A declared `record` with NO `state_dir` must be rejected. Without state_dir
        # the hooks fall back to the XDG-default orch state dir (aiqt_hooks.py:22133-22146) that this gate never
        # sees, and orch_resume_audit clobbers a record path landing inside it. RED before the co-requirement
        # (the gate exited 0 accepting record-without-state_dir).
        self._reject({"version": 1, "record": {
            "handoff": "/home/x/.local/state/aiqt-guardrails/orch/deadbeef/resume-barrier.json"}},
            add_state_dir=False)

    def test_lease_without_state_dir_rejected(self):
        # Sibling of the record case: a declared `lease` with NO `state_dir` must be rejected for the
        # same reason -- lease.path can land in the same unseen XDG-default state dir. RED before the fix.
        self._reject({"version": 1, "lease": {"path": "/opt/x/lease.md", "max_age_hours": 24}},
                     add_state_dir=False)

    # --- path-spelling ALIASES, over-long paths, non-dir state_dir ----------------------------------
    # These are RED against an earlier normpath+startswith collision check (which accepted the aliases)
    # and against an earlier path validation (which had no length or state_dir-type check).
    def test_state_dir_root_alias_collision_rejected(self):
        # A state_dir "/" + a record path directly under it. That earlier check accepted this because
        # norm_state_dir "/" + os.sep = "//", which "/resume-barrier.json" does not start with. The
        # commonpath check rejects it (commonpath(["/resume-barrier.json","/"]) == "/" == state_dir).
        self._reject({"version": 1, "state_dir": "/",
                      "record": {"handoff": "/resume-barrier.json"}})

    def test_double_slash_collision_in_record_rejected(self):
        # A leading-double-slash spelling of an inside-state_dir record path. POSIX normpath
        # PRESERVES a leading "//", so the earlier startswith missed it; _norm_pathspell collapses it.
        self._reject({"version": 1, "state_dir": "/opt/x/orch-state",
                      "record": {"handoff": "//opt/x/orch-state/resume-barrier.json"}})

    def test_double_slash_collision_in_state_dir_rejected(self):
        # The double-slash on the state_dir side instead; both spellings must reject.
        self._reject({"version": 1, "state_dir": "//opt/x/orch-state",
                      "lease": {"path": "/opt/x/orch-state/session-state.md"}})

    def test_lexical_collision_branch_symlink_out_of_state_dir(self):
        # change-carries-check for the LEXICAL containment branch.
        # Disabling the lexical branch while keeping the realpath branch leaves the other collision fixtures
        # green, because os.path.realpath already normalizes their "//"/".." aliases, so the resolved branch
        # subsumes them. THIS fixture rejects ONLY via the lexical branch: a record path lexically INSIDE
        # state_dir but whose symlink component RESOLVES OUTSIDE it. The lexical check (no symlink resolution)
        # sees it inside and rejects; the realpath check resolves the symlink out and would accept. So the
        # gate exits 1 here only while the lexical branch is present -- reverting that branch flips this RED.
        with tempfile.TemporaryDirectory() as sd, \
                tempfile.TemporaryDirectory() as outside, \
                tempfile.TemporaryDirectory() as reg:
            os.symlink(outside, os.path.join(sd, "link-out"))
            payload = {"version": 1, "state_dir": sd,
                       "record": {"handoff": os.path.join(sd, "link-out", "f")}}
            self.assertEqual(_run(_write(reg, payload)), 1)

    def test_overlong_state_dir_component_rejected(self):
        # A path component over NAME_MAX (255) bytes. At runtime, lstat(<state_dir>/write-scope.json)
        # would raise ENAMETOOLONG, the write-scope reader would classify it 'bad', and an armed session
        # would deny every covered write persistently; the gate rejects the over-long string at author time.
        self._reject({"version": 1, "state_dir": "/opt/" + "a" * 256})

    def test_overlong_record_component_rejected(self):
        # The same over-long component in a record path.
        self._reject({"version": 1, "record": {"findings": "/opt/" + "a" * 256}})

    def test_overlong_component_with_backslash_rejected(self):
        # On POSIX a backslash is a VALID filename character, so
        # "a"*150 + "\\" + "a"*150 is ONE 301-byte POSIX component, over NAME_MAX (255). A split AT
        # the backslash once wrongly accepted it. Now the Windows-shape rule rejects any
        # backslash before the length checks run, so this fixture now pins that an over-long backslash
        # component can never be accepted by either route.
        comp = "a" * 150 + "\\" + "a" * 150  # 301 bytes, ONE POSIX component
        self.assertEqual(len(comp.encode()), 301, "fixture must be a 301-byte single POSIX component")
        self._reject({"version": 1, "record": {"findings": "/opt/x/" + comp}})

    def test_lease_path_at_path_max_rejected(self):
        # PATH_MAX (4096) INCLUDES the NUL, so a path of exactly 4096 bytes is UNUSABLE
        # (os.stat -> ENAMETOOLONG at runtime). The whole-path check must reject >= PATH_MAX, not just
        # > PATH_MAX. Every component is <= NAME_MAX and state_dir is explicit+disjoint, so ONLY the
        # whole-path length check can reject. RED against the `> PATH_MAX` check (exit 0).
        base = "/" + "".join("a" * 255 + "/" for _ in range(15))  # 3841 bytes, ends with "/"
        p4096 = base + "a" * (4096 - len(base.encode()))
        self.assertEqual(len(p4096.encode()), 4096, "fixture must be exactly PATH_MAX bytes")
        self._reject({"version": 1, "state_dir": "/opt/orch-isolate-sd",
                      "lease": {"path": p4096, "max_age_hours": 24}})

    def test_lease_path_one_below_path_max_accepted(self):
        # The true maximum usable path is PATH_MAX - 1 (4095) bytes; it must still be ACCEPTED (not
        # over-rejected by the >= change). Same shape, one byte shorter.
        base = "/" + "".join("a" * 255 + "/" for _ in range(15))
        p4095 = base + "a" * (4095 - len(base.encode()))
        self.assertEqual(len(p4095.encode()), 4095)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(_run(_write(d, {"version": 1, "state_dir": "/opt/orch-isolate-sd",
                                             "lease": {"path": p4095, "max_age_hours": 24}})), 0)

    def test_state_dir_existing_non_directory_rejected(self):
        # Best-effort type check: a state_dir that EXISTS at gate time as a regular file (the "/etc/passwd"
        # shape) is rejected. A real temp regular file is created and state_dir points at it. At runtime
        # write_scope_guard._load_write_scope would read <file>/write-scope.json -> ENOTDIR -> 'bad' -> a
        # persistent covered-write denial; the gate catches the gate-time type. RED without the fix.
        with tempfile.TemporaryDirectory() as d:
            real_file = Path(d) / "state-is-a-file"
            real_file.write_text("not a directory\n", encoding="utf-8")
            self.assertEqual(_run(_write(d, {"version": 1, "state_dir": str(real_file)})), 1)

    # --- derived-path reserve and known-unusable state_dir ----------------------------------------------
    def test_state_dir_derived_path_reserve_rejected(self):
        # A state_dir WITHIN PATH_MAX whose length leaves no room for the machine-state files the
        # hooks WRITE under it. Every component is <= NAME_MAX and the whole path <= PATH_MAX, so the
        # per-component and whole-path checks BOTH pass; only the state_dir-specific reserve check rejects.
        # At runtime lstat(<state_dir>/write-scope.json) would raise ENAMETOOLONG, classify the write-scope
        # declaration 'bad', and drive a persistent covered-write denial. RED without STATE_DERIVED_RESERVE.
        seg = "a" * 255  # NAME_MAX
        sd = "/" + "/".join([seg] * 15) + "/" + "a" * 244  # 4085 bytes
        self.assertLessEqual(len(sd.encode()), 4096, "fixture must stay within PATH_MAX")
        self.assertGreater(len(sd.encode()) + 1 + 64, 4096, "fixture must overflow the derived reserve")
        self._reject({"version": 1, "state_dir": sd})

    def test_state_dir_path_through_regular_file_rejected(self):
        # A state_dir whose path runs THROUGH a regular file (the "/etc/passwd/state" shape). lstat
        # raises ENOTDIR (a NON-FileNotFound OSError), which was once SWALLOWED as absence and accepted. The
        # classification treats any non-FileNotFound stat fault as known-unusable and rejects, since
        # the hook would hit the same ENOTDIR at runtime reading <state_dir>/write-scope.json -> 'bad' -> a
        # persistent covered-write denial. RED without the fix. Hermetic: a real temp regular file stands in
        # for /etc/passwd (verified at source: os.lstat("/etc/passwd/state") raises ENOTDIR).
        with tempfile.TemporaryDirectory() as d:
            real_file = Path(d) / "passwd"
            real_file.write_text("root:x:0:0:root:/root:/bin/sh\n", encoding="utf-8")
            self.assertEqual(_run(_write(d, {
                "version": 1, "state_dir": str(real_file / "state")})), 1)

    def test_state_dir_trailing_slash_on_regular_file_rejected(self):
        # The "/etc/passwd/" shape -- a trailing separator on a path that IS a regular file also
        # makes lstat raise ENOTDIR, not FileNotFoundError, so it was once swallowed as absence too. The
        # gate rejects it. RED without the fix. (verified at source: os.lstat("/etc/passwd/") raises ENOTDIR.)
        with tempfile.TemporaryDirectory() as d:
            real_file = Path(d) / "passwd"
            real_file.write_text("root:x:0:0:root:/root:/bin/sh\n", encoding="utf-8")
            self.assertEqual(_run(_write(d, {
                "version": 1, "state_dir": str(real_file) + "/"})), 1)

    # --- existing symlink alias defeats the LEXICAL containment check --------------------------------
    def test_symlink_alias_record_into_state_dir_rejected(self):
        # An EXISTING symlink makes two DIFFERENT spellings resolve to the same
        # file, so a record path that LEXICALLY looks like a sibling of state_dir actually resolves ONTO a
        # machine-state file inside it. Hermetic reproduction: real dir D is state_dir; sibling symlink
        # L -> D; record.handoff = "<L>/resume-barrier.json". Lexically norm(L/...) and norm(D) share only
        # their parent tmp dir (commonpath != state_dir), so the lexical check ACCEPTS. The resolved-path
        # check realpath's both -- realpath(L/resume-barrier.json) == realpath(D)/resume-barrier.json,
        # inside realpath(D) -- and REJECTS. RED without the resolved-path check (gate would exit 0).
        with tempfile.TemporaryDirectory() as d:
            real_dir = Path(d) / "state"
            real_dir.mkdir()
            alias = Path(d) / "alias"
            os.symlink(str(real_dir), str(alias))
            reg = _write(d, {
                "version": 1, "state_dir": str(real_dir),
                "record": {"handoff": str(alias / "resume-barrier.json")},
            })
            self.assertEqual(_run(reg), 1)

    # --- lone surrogate code points (unencodable to UTF-8) ------------------------------------------
    # A lone surrogate (0xD800 to 0xDFFF) passes an ord()<0x20-or-0x7f control-char test but CANNOT be
    # UTF-8 encoded. When the hook resolves a declared path that holds one outside 0xDC80 to 0xDCFF
    # (os.path.realpath in orch_resume_barrier, aiqt_hooks.py:33590, a PreToolUse event) the encode
    # to the filesystem encoding raises UnicodeEncodeError and the PreToolUse dispatcher fails closed
    # exit 2 (aiqt_hooks.py:38262-38334), the route that the rejection of a NUL also closes. On a POSIX
    # host the surrogateescape handler encodes 0xDC80 to 0xDCFF without raising, and the gate refuses
    # that subrange as well, so it refuses more surrogates than crash the hook. The gate must reject
    # surrogates in every declared-path surface; the cases below feed 0xD800, outside that subrange.
    def test_record_surrogate_path(self):
        self._reject({"version": 1, "record": {"findings": "/opt/x/find" + chr(0xD800) + "ings.md"}})

    def test_companion_surrogate(self):
        self._reject({"version": 1, "companion_stores": ["/opt/x/" + chr(0xD800) + "store"]})

    def test_state_dir_surrogate(self):
        self._reject({"version": 1, "state_dir": "/opt/x/" + chr(0xD800) + "state"})

    def test_lease_path_surrogate(self):
        self._reject({"version": 1, "lease": {"path": "/opt/x/" + chr(0xD800) + "lease"}})

    def test_dispatch_tools_surrogate(self):
        self._reject({"version": 1, "dispatch_tools": ["Ba" + chr(0xD800) + "sh"]})

    # --- stage-2 arming keys ------------------------------------------------------------------------
    # Each fixture is the full STAGE2 registry (which the gate accepts, see Accepts.test_full_stage2_fixture)
    # with exactly one key replaced or dropped, so only the targeted stage-2 rule can reject it. On the
    # stage-1 gate every one of these exits 1 for the wrong reason (unknown top-level key); with the key
    # allowlisted but its rule absent, each exits 0 or crashes, so each is RED without its own rule. These
    # use the stricter _reject_clean, so a traceback from later code can never stand in for the rule.
    _DROP = object()

    def _reject_clean(self, payload, add_state_dir=True, add_params=True):
        # Stricter than _reject: exit 1 with a clean FAIL diagnostic and no traceback.
        if add_params:
            payload = _with_required_params(payload)
        if (add_state_dir and isinstance(payload, dict)
                and ("record" in payload or "lease" in payload) and "state_dir" not in payload):
            payload = {**payload, "state_dir": self._ISO_STATE_DIR}
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, "-I", str(VALIDATOR), str(_write(d, payload))],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn("FAIL", r.stderr)
            self.assertNotIn("Traceback", r.stderr)

    def _reject_stage2(self, changes):
        payload = copy.deepcopy(STAGE2)
        for key, value in changes.items():
            if value is self._DROP:
                payload.pop(key, None)
            else:
                payload[key] = value
        self._reject_clean(payload)

    def _enum(self, argv=None, **extra):
        spec = {"argv": list(STAGE2["enumerator"]["argv"]) if argv is None else argv, "timeout": 5}
        spec.update(extra)
        return spec

    def test_enumerator_not_an_object(self):
        # A list holding the key names passes the subkey and argv-presence checks, so only the object
        # type check rejects it cleanly.
        self._reject_stage2({"enumerator": ["argv", "timeout"]})

    def test_enumerator_argv_empty(self):
        self._reject_stage2({"enumerator": self._enum(argv=[])})

    def test_enumerator_argv_not_a_list(self):
        self._reject_stage2({"enumerator": self._enum(argv="/usr/bin/python3 tools/x.py")})

    def test_enumerator_argv_contains_empty_string(self):
        self._reject_stage2({"enumerator": self._enum(argv=["/usr/bin/python3", "-I", "", "tools/x.py"])})

    def test_enumerator_argv0_relative(self):
        # The hook runs argv with no shell (`subprocess.run` at aiqt_hooks.py:22833); a bare interpreter
        # name resolves through the session PATH, an ambient binding the registry cannot pin.
        self._reject_stage2({"enumerator": self._enum(argv=["python3", "-I", "tools/x.py"])})

    def test_enumerator_argv_control_char(self):
        self._reject_stage2({"enumerator": self._enum(argv=["/usr/bin/python3", "-I", "tools/x\n.py"])})

    def _run_stage2_enum(self, argv):
        # Run the gate on STAGE2 with only the enumerator argv replaced; return the completed process, so a
        # test can assert which rule rejected the fixture, not only that something did.
        payload = copy.deepcopy(STAGE2)
        payload["enumerator"] = self._enum(argv=argv)
        with tempfile.TemporaryDirectory() as d:
            return _run_full(_write(d, payload))

    def _assert_enum_rejected_by(self, argv, needle):
        r = self._run_stage2_enum(argv)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn(needle, r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_enumerator_python_without_isolation(self):
        # A Python argv[0] must be followed by exactly "-I"; a missing flag, a different flag,
        # or no argv[1] at all is rejected. Each fixture is otherwise valid. The interpreters are the test
        # interpreter itself and temporary symlinks to it named python3.12 and python, so every argv[0]
        # resolves on any host and only the isolation rule can reject it.
        with tempfile.TemporaryDirectory() as d:
            py312 = _make_exe(d, "python3.12", os.path.realpath(PY))
            pybare = _make_exe(d, "python", os.path.realpath(PY))
            for argv in ([PY, "tools/x.py", "/opt/x/private/backlog.md"],
                         [py312, "-E", "tools/x.py"],
                         [pybare, "-P", "-I", "tools/x.py"],
                         [PY]):
                with self.subTest(argv=argv):
                    self._assert_enum_rejected_by(argv, "is a Python interpreter")

    def test_enumerator_symlink_alias_requires_isolation(self):
        # Kept under the interpreter allowlist: a symlink alias of the Python interpreter whose
        # own name is not an interpreter name is judged by what it resolves to. Without "-I" it is
        # rejected; with "-I" it is accepted.
        with tempfile.TemporaryDirectory() as d:
            alias = _make_exe(d, "enumerate-runner", os.path.realpath(PY))
            self.assertFalse(os.path.basename(alias).startswith("python"))
            self._assert_enum_rejected_by([alias, "tools/x.py", "/opt/x/private/backlog.md"],
                                          "is a Python interpreter")
            r = self._run_stage2_enum([alias, "-I", "tools/x.py", "/opt/x/private/backlog.md"])
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_enumerator_launchers_rejected(self):
        # The gate admits only an isolated Python interpreter as argv[0], so a launcher that
        # would run Python for it (env, nice, timeout) is rejected by its resolved name, however the Python
        # launch behind it is spelled, including one with no *.py operand, which the withdrawn wrapper-name
        # blocklist admitted. Each launcher is a temporary regular file and a temporary symlink to it under
        # a neutral name; the real host binaries are checked too where the host has them.
        with tempfile.TemporaryDirectory() as d:
            cases = []
            for name in ("env", "nice", "timeout"):
                exe = _make_exe(d, name)
                alias = _make_exe(d, "runner-" + name, exe)
                cases.append([exe, PY, "-I", "tools/x.py"])
                cases.append([alias, PY, "tools/enumerate"])
                host = os.path.join("/usr/bin", name)
                if os.path.exists(host):
                    cases.append([host, PY, "tools/enumerate"])
            cases.append([os.path.join(d, "timeout"), "5", PY, "tools/enumerate"])
            for argv in cases:
                with self.subTest(argv=argv):
                    self._assert_enum_rejected_by(argv, "is not a Python interpreter")

    def test_enumerator_shells_rejected(self):
        # A shell argv[0] runs a script whose own interpreter launch the gate cannot see.
        with tempfile.TemporaryDirectory() as d:
            for name in ("sh", "bash", "dash", "zsh", "ksh"):
                shell = _make_exe(d, name)
                with self.subTest(shell=name):
                    self._assert_enum_rejected_by([shell, "tools/enumerate.sh", "/opt/x/private/backlog.md"],
                                                  "is not a Python interpreter")

    def test_enumerator_renamed_shell_script_rejected(self):
        # A shell script under a neutral name, which could itself start Python unisolated, is
        # rejected whatever follows it, and so is a script named *.py run directly through its shebang.
        with tempfile.TemporaryDirectory() as d:
            script = Path(d) / "enumerate-backlog"
            script.write_text("#!/bin/sh\nexec python3 tools/orch-enumerate-backlog.py\n", encoding="utf-8")
            script.chmod(0o755)
            shebang_py = _make_exe(d, "enumerate.py")
            for argv in ([str(script)],
                         [str(script), "-I", "tools/x.py"],
                         [str(script), "/opt/x/private/backlog.md"],
                         [shebang_py, "/opt/x/private/backlog.md"]):
                with self.subTest(argv=argv):
                    self._assert_enum_rejected_by(argv, "is not a Python interpreter")

    def test_enumerator_script_operand_required(self):
        # After "-I", argv[2] must be a script path ending in ".py" that is not an option, so
        # "-c", "-m", a further option, a script not named *.py, or no script at all is rejected. The
        # control, the same interpreter running a *.py script, is accepted, so only this rule rejects them.
        cases = ([PY, "-I"],
                 [PY, "-I", "-c", "print(1)"],
                 [PY, "-I", "-m", "json.tool"],
                 [PY, "-I", "-mtools.py"],
                 [PY, "-I", "-E", "tools/x.py"],
                 [PY, "-I", "tools/enumerate"],
                 [PY, "-I", "tools/enumerate.pyc"])
        for argv in cases:
            with self.subTest(argv=argv):
                self._assert_enum_rejected_by(argv, "must be a script path ending in")
        r = self._run_stage2_enum([PY, "-I", "tools/x.py", "/opt/x/private/backlog.md"])
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_enumerator_interpreter_name_allowlist(self):
        # The resolved basename of argv[0] must fully match python, python3, or python3.N with
        # an optional one-letter build suffix. The fixtures are regular files the gate never executes, which
        # also pins the disclosed residual: a file under an allowlisted name is admitted on that name.
        with tempfile.TemporaryDirectory() as d:
            for name in ("python", "python3", "python3.12", "python3.13t"):
                exe = _make_exe(d, name)
                with self.subTest(accepted=name):
                    r = self._run_stage2_enum([exe, "-I", "tools/x.py", "/opt/x/private/backlog.md"])
                    self.assertEqual(r.returncode, 0, r.stderr)
            for name in ("pypy3", "python2.7", "python3-config", "ipython3", "python3.12.sh", "pythonw"):
                exe = _make_exe(d, name)
                with self.subTest(rejected=name):
                    self._assert_enum_rejected_by([exe, "-I", "tools/x.py"], "is not a Python interpreter")

    def test_enumerator_argv0_not_a_regular_file_rejected(self):
        # A DIRECTORY under an allowlisted interpreter name resolves (realpath succeeds) and its resolved
        # basename matches the allowlist, so only the file-type rule can reject it: the hook's exec of
        # argv[0] (`subprocess.run` at aiqt_hooks.py:22833) fails closed on a non-regular file at run
        # time, and the gate refuses it too instead of passing a registry the hook cannot run. A FIFO
        # under the same name is refused by the same rule.
        with tempfile.TemporaryDirectory() as d:
            impostor_dir = Path(d) / "dir" / "python3"
            impostor_dir.mkdir(parents=True)
            fifo = Path(d) / "python3"
            os.mkfifo(fifo)
            for argv0 in (str(impostor_dir), str(fifo)):
                with self.subTest(argv0=argv0):
                    self._assert_enum_rejected_by([argv0, "-I", "tools/x.py", "/opt/x/private/backlog.md"],
                                                  "is not a regular file")

    def test_enumerator_argv0_without_execute_bit_rejected(self):
        # A regular file named python3 with mode 0644 resolves, is a regular file, and matches the name
        # allowlist, so only the execute-bit rule can reject it: execve of a regular file whose mode has
        # no execute bit fails for every caller, so the hook cannot run it (`subprocess.run` at
        # aiqt_hooks.py:22833). The accept controls pin the rule to the MODE BITS, not to os.access for
        # the gate's own user: mode 0744 (an owner execute bit) is accepted, and so is mode 0655 (group
        # and other execute only, which os.access(X_OK) denies to a non-root owner running this gate),
        # because the gate and the hook can run as different users.
        with tempfile.TemporaryDirectory() as d:
            impostor = Path(d) / "python3"
            impostor.write_text("#!/bin/false\n", encoding="utf-8")
            impostor.chmod(0o644)
            self._assert_enum_rejected_by([str(impostor), "-I", "tools/x.py", "/opt/x/private/backlog.md"],
                                          "has no execute bit")
            # The mode judged is that of the RESOLVED file, not of the declared name: a symbolic link
            # named python3.12 to that 0644 file is refused by the same rule, and the refusal names the
            # resolved file. lstat of a link reports the link's own mode, which carries execute bits on
            # Linux (0777), so a gate that read the mode of the declared name with lstat would accept
            # this link.
            link = _make_exe(d, "python3.12", str(impostor))
            with self.subTest(argv0="a link to the 0644 file"):
                self._assert_enum_rejected_by([link, "-I", "tools/x.py", "/opt/x/private/backlog.md"],
                                              "resolves to {!r}, a regular file whose mode (644) has no "
                                              "execute bit".format(os.path.realpath(str(impostor))))
            for mode in (0o744, 0o655):
                impostor.chmod(mode)
                with self.subTest(accepted_mode=oct(mode)):
                    r = self._run_stage2_enum([str(impostor), "-I", "tools/x.py",
                                               "/opt/x/private/backlog.md"])
                    self.assertEqual(r.returncode, 0, r.stderr)

    def test_enumerator_unresolvable_argv0_rejected(self):
        # An argv[0] that cannot be resolved (absent, or a dangling symlink) is a
        # cannot-evaluate, so the gate rejects it rather than guess whether it is a Python interpreter.
        with tempfile.TemporaryDirectory() as d:
            dangling = _make_exe(d, "enumerate-runner", os.path.join(d, "missing-target"))
            for argv in (["/opt/x/does-not-exist/python3", "-I", "tools/x.py"],
                         [dangling, "-I", "tools/x.py"]):
                with self.subTest(argv=argv):
                    self._assert_enum_rejected_by(argv, "cannot be resolved")

    def test_enumerator_windows_shaped_operands(self):
        # The hook runs argv verbatim on POSIX with cwd at the repository root
        # (`subprocess.run` at aiqt_hooks.py:22833), so a Windows-shaped operand is a relative POSIX name,
        # not the path it spells. A drive-relative "C:backlog.md" and a backslash relative path are not
        # absolute, so only the Windows-shape rule can reject them. (A drive-absolute operand such as
        # "C:/backlog/backlog.md" was already rejected: it joins the state_dir collision list, where mixing it
        # with the POSIX state_dir makes commonpath raise, which the gate treats as a collision.)
        for argv in (["/usr/bin/python3", "-I", "tools/x.py", "C:backlog.md"],
                     ["/usr/bin/python3", "-I", "tools/x.py", "backlog\\backlog.md"],
                     ["/usr/bin/python3", "-I", "tools\\x.py"],
                     ["C:\\Python\\python.exe", "-I", "tools/x.py"]):
            with self.subTest(argv=argv):
                self._reject_stage2({"enumerator": self._enum(argv=argv)})

    def test_enumerator_timeout_absent(self):
        spec = self._enum()
        del spec["timeout"]
        self._reject_stage2({"enumerator": spec})

    def test_enumerator_timeout_60(self):
        # 60 is inside the hook window (0, 600] but overruns the 10 second hook budget in hooks.json.
        self._reject_stage2({"enumerator": self._enum(timeout=60)})

    def test_enumerator_timeout_bool(self):
        self._reject_stage2({"enumerator": self._enum(timeout=True)})

    def test_enumerator_timeout_zero(self):
        self._reject_stage2({"enumerator": self._enum(timeout=0)})

    def test_enumerator_unknown_subkey(self):
        self._reject_stage2({"enumerator": self._enum(shell=True)})

    def test_enumerator_backlog_operand_inside_state_dir(self):
        # An absolute operand (the backlog file) joins the state_dir collision list.
        self._reject_stage2({"enumerator": self._enum(argv=[
            "/usr/bin/python3", "-I", "tools/x.py", "/opt/x/private/orch-state/backlog.md"])})

    def test_enumerator_without_state_dir(self):
        # Opts out of the injected isolation state_dir: the target here IS the state_dir requirement. The
        # enumerator is otherwise valid, so only that requirement can reject it.
        self._reject_clean({"version": 1, "enumerator": self._enum()}, add_state_dir=False)

    def test_other_stage2_keys_without_state_dir(self):
        # The same requirement for every other STATE_DIR_REQUIRED_BY key, each otherwise valid.
        for key in ("yield_tools", "mode", "escape", "attestations", "mistakes_register"):
            value = ESCAPE_DECLARED if key == "escape" else STAGE2[key]
            with self.subTest(key=key):
                self._reject_clean({"version": 1, key: value}, add_state_dir=False)

    def test_yield_tools_not_a_list(self):
        # The string case is also caught by the matcher check (each character is no tool name); the
        # integer case is caught only by the list type check.
        for value in ("ScheduleWakeup", 5):
            with self.subTest(value=value):
                self._reject_stage2({"yield_tools": value})

    def test_yield_tools_outside_matcher(self):
        # Bash is not in the orch_yield_tool matcher, so the hook would never judge it as a yield.
        self._reject_stage2({"yield_tools": ["ScheduleWakeup", "Bash"]})

    def test_yield_tools_duplicate(self):
        self._reject_stage2({"yield_tools": ["ScheduleWakeup", "ScheduleWakeup"]})

    def test_mode_not_an_object(self):
        # The string case is also caught by the subkey check; the list holding "path" only by the object
        # type check.
        for value in ("/opt/x/private/operating-mode.md", ["path"]):
            with self.subTest(value=value):
                self._reject_stage2({"mode": value})

    def test_mode_without_path(self):
        self._reject_stage2({"mode": {}})

    def test_mode_extra_key(self):
        self._reject_stage2({"mode": {"path": "/opt/x/private/operating-mode.md", "default": "attended"}})

    def test_mode_path_relative(self):
        self._reject_stage2({"mode": {"path": "private/operating-mode.md"}})

    def test_mode_path_inside_state_dir(self):
        self._reject_stage2({"mode": {"path": "/opt/x/private/orch-state/operating-mode.md"}})

    def test_attestations_not_a_string(self):
        self._reject_stage2({"attestations": {"path": "/opt/x/private/attestations.jsonl"}})

    def test_attestations_relative(self):
        self._reject_stage2({"attestations": "private/attestations.jsonl"})

    def test_attestations_inside_state_dir(self):
        self._reject_stage2({"attestations": "/opt/x/private/orch-state/attestations.jsonl"})

    def test_attestations_anchor_component_overlong(self):
        # A 250-byte final component is within NAME_MAX, but the <path>.anchor file the hook opens adds 7
        # bytes and exceeds it; only the anchor length check rejects this.
        self._reject_stage2({"attestations": "/opt/x/private/" + "a" * 250})

    def test_attestations_anchor_on_state_dir(self):
        # The register itself sits outside state_dir, but its <path>.anchor authority
        # (`_orch_register_authority` at aiqt_hooks.py:32962) lands exactly on it; only the anchor entry in
        # the collision list can reject this.
        self._reject_stage2({"state_dir": "/opt/x/private/at.anchor",
                             "attestations": "/opt/x/private/at"})

    def test_mistakes_register_not_a_string(self):
        self._reject_stage2({"mistakes_register": 5})

    def test_mistakes_register_inside_state_dir(self):
        self._reject_stage2({"mistakes_register": "/opt/x/private/orch-state/mistakes-register.jsonl"})

    def test_staleness_not_an_object(self):
        # The string "24" is also caught by the subkey check; the list holding "task_hours" only by the
        # object type check.
        for value in ("24", ["task_hours"]):
            with self.subTest(value=value):
                self._reject_stage2({"staleness": value})

    def test_staleness_task_hours_negative(self):
        self._reject_stage2({"staleness": {"task_hours": -1, "external_hours": 72}})

    def test_staleness_external_hours_9000(self):
        self._reject_stage2({"staleness": {"task_hours": 24, "external_hours": 9000}})

    def test_staleness_bool(self):
        # bool is a subclass of int; True would read as one hour.
        self._reject_stage2({"staleness": {"task_hours": True, "external_hours": 72}})

    def test_staleness_unknown_subkey(self):
        self._reject_stage2({"staleness": {"task_hours": 24, "lease_hours": 24}})

    def test_staleness_huge_integer_rejected_cleanly(self):
        # An integer literal too large for a float once made math.isfinite raise OverflowError,
        # an uncaught traceback. Each horizon given such a value is rejected by the range rule, named in
        # the diagnostic, with no traceback; a non-finite float is still rejected by the same rule.
        huge = int("1" + "0" * 400)
        cases = [{"task_hours": huge, "external_hours": 72}, {"task_hours": 24, "external_hours": huge},
                 {"task_hours": -huge, "external_hours": 72}]
        for value in cases:
            with self.subTest(value={k: (v if abs(v) < 10 ** 6 else "huge") for k, v in value.items()}):
                payload = copy.deepcopy(STAGE2)
                payload["staleness"] = value
                with tempfile.TemporaryDirectory() as d:
                    r = _run_full(_write(d, payload))
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn("must be a finite number of hours", r.stderr)
                self.assertNotIn("Traceback", r.stderr)
                self.assertNotIn("OverflowError", r.stderr)
        with tempfile.TemporaryDirectory() as d:
            reg = Path(d) / "orchestration.json"
            text = json.dumps(STAGE2).replace(
                '"task_hours": 24', '"task_hours": Infinity')
            self.assertIn("Infinity", text, "precondition: the fixture carries a non-finite horizon")
            reg.write_text(text, encoding="utf-8")
            r = _run_full(reg)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("must be a finite number of hours", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_staleness_partial_or_empty_rejected(self):
        # The hook silently substitutes 24 hours for a missing field
        # (`_schema_staleness` at aiqt_hooks.py:23245-23249),
        # so a declared staleness object must carry both horizons; {} and either field alone are rejected
        # by the both-fields rule, named in the diagnostic.
        for value in ({}, {"task_hours": 24}, {"external_hours": 72}):
            with self.subTest(value=value):
                payload = copy.deepcopy(STAGE2)
                payload["staleness"] = value
                with tempfile.TemporaryDirectory() as d:
                    r = _run_full(_write(d, payload))
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn("must declare both", r.stderr)
                self.assertNotIn("Traceback", r.stderr)

    def test_escape_not_an_object(self):
        # The string case is also caught by the subkey check; the list holding "path" only by the object
        # type check.
        for value in ("ESCAPE-ALLOW-YIELD", ["path"]):
            with self.subTest(value=value):
                self._reject_stage2({"escape": value})

    def test_escape_without_path(self):
        self._reject_stage2({"escape": {}})

    def test_escape_empty_string(self):
        # The hook disables the release with no record on an empty path
        # (`(False, None)` at aiqt_hooks.py:22700-22701).
        self._reject_stage2({"escape": {"path": ""}})

    def test_escape_non_string(self):
        self._reject_stage2({"escape": {"path": 5}})

    def _assert_escape_rejected_by(self, path, needle):
        payload = copy.deepcopy(STAGE2)
        payload["escape"] = {"path": path}
        with tempfile.TemporaryDirectory() as d:
            r = _run_full(_write(d, payload))
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn(needle, r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_escape_multi_component_rejected(self):
        # The gate pins the sentinel to a bare file name directly in the anchor, so an
        # absolute or multi-component path is rejected by the bare-name rule, whether or not the hook would
        # contain it (`_orch_escape_active` at aiqt_hooks.py:22703-22721). The first three were accepted by
        # an earlier gate.
        for path in ("operator/ESCAPE-ALLOW-YIELD", "/opt/x/private/orch-state/ESCAPE-ALLOW-YIELD",
                     "sub/../ESCAPE-ALLOW-YIELD", "../ESCAPE-ALLOW-YIELD", "/opt/x/private/ESCAPE-ALLOW-YIELD",
                     "./ESCAPE-ALLOW-YIELD", "ESCAPE-ALLOW-YIELD/"):
            with self.subTest(path=path):
                self._assert_escape_rejected_by(path, "must be a bare file name with no")

    def test_escape_hook_state_basename(self):
        # The escape sentinel must not share a name with a file the hooks write in state_dir.
        for name in HOOK_STATE_FILES:
            with self.subTest(name=name):
                self._assert_escape_rejected_by(name, "must not collide with machine state")

    def test_escape_overlong_name_rejected(self):
        # A bare name longer than the 64-byte state_dir reserve could overflow PATH_MAX under state_dir.
        self._assert_escape_rejected_by("e" * 65, "longer than 64 bytes")

    def test_escape_windows_shaped(self):
        # The hook joins the escape path onto the anchor with POSIX semantics
        # (`os.path.join` at aiqt_hooks.py:22702-22703). "C:ESCAPE" joined there is a valid POSIX path under
        # the anchor, so only the Windows-shape rule rejects it.
        for path in ("operator\\ESCAPE-ALLOW-YIELD", "C:ESCAPE-ALLOW-YIELD"):
            with self.subTest(path=path):
                self._reject_stage2({"escape": {"path": path}})

    def test_escape_onto_or_above_state_dir(self):
        # "." names the anchor directory itself and ".." leaves it; neither is the regular-file sentinel.
        for path in (".", ".."):
            with self.subTest(path=path):
                self._assert_escape_rejected_by(path, "must be a bare file name, not")

    def test_truth_present(self):
        # `truth` has no reader in the vendored hook, so it stays outside the allowlist.
        self._reject_stage2({"truth": {"changelog": "changelog.toml", "merged_pr_history": True}})

    def test_windows_shaped_declared_paths(self):
        # The hook resolves a declared path with POSIX os.path.isabs (aiqt_hooks.py:22126-22130),
        # so a Windows spelling on a POSIX host is joined onto the repository root and a backslash is an
        # ordinary filename character. Each STAGE2 fixture replaces one declared path with a value that is
        # absolute to the gate predicate ("C:\\x" and "C:/x" through its Windows branch, a backslash POSIX
        # path through its POSIX branch) and collides with nothing, so only the Windows-shape rule rejects
        # it. (A drive-letter record, lease, mode, or register path was already rejected whenever
        # a POSIX state_dir is declared, because commonpath raises on the mixed pair and the gate treats
        # that as a collision; the backslash POSIX forms below are the ones that previously passed.)
        cases = [
            ("companion_stores", ["C:\\repo"]),
            ("companion_stores", ["C:/repo"]),
            ("companion_stores", ["/opt/x\\private"]),
            ("record", {"findings": "/opt/x/private\\open-findings.md"}),
            ("lease", {"path": "/opt/x/private\\session-state.md", "max_age_hours": 24}),
            ("mode", {"path": "/opt/x/private\\operating-mode.md"}),
            ("attestations", "/opt/x/private\\attestations.jsonl"),
            ("mistakes_register", "/opt/x/private\\mistakes-register.jsonl"),
        ]
        for key, value in cases:
            with self.subTest(key=key, value=value):
                self._reject_stage2({key: value})
        # A Windows-shaped state_dir with no other declared path to mix with is accepted without the rule.
        for state_dir in ("C:/x/orch-state", "C:\\x\\orch-state", "/opt/x\\orch-state"):
            with self.subTest(state_dir=state_dir):
                self._reject_clean({"version": 1, "state_dir": state_dir})

    # --- hooks.json as a guard input: unreadable or malformed fails, never skips ------------------------
    def _run_gate_copy(self, tree, payload, hooks_json=None):
        # Run a copy of the gate from <tree>/tools (see _gate_copy), against a registry written in <tree>.
        gate = _gate_copy(tree, hooks_json)
        reg = _write(tree, payload)
        return subprocess.run([sys.executable, "-I", str(gate), str(reg)], capture_output=True, text=True)

    def test_yield_tools_with_absent_hooks_json_rejected(self):
        payload = {"version": 1, "state_dir": "/opt/x/orch-state", "yield_tools": ["ScheduleWakeup"]}
        with tempfile.TemporaryDirectory() as d:
            r = self._run_gate_copy(d, payload)
            self.assertEqual(r.returncode, 1)
            self.assertIn("hooks.json", r.stderr)
            self.assertNotIn("Traceback", r.stderr)
        # Control: the same gate copy with the real hooks.json in place accepts the same registry, so the
        # rejection above is caused by the missing hooks.json and nothing else.
        with tempfile.TemporaryDirectory() as d:
            r = self._run_gate_copy(d, payload, REAL_HOOKS_JSON.read_text(encoding="utf-8"))
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_yield_tools_with_hooks_json_lacking_the_entry_rejected(self):
        payload = {"version": 1, "state_dir": "/opt/x/orch-state", "yield_tools": ["ScheduleWakeup"]}
        with tempfile.TemporaryDirectory() as d:
            r = self._run_gate_copy(d, payload, json.dumps({"hooks": {"PreToolUse": []}}))
            self.assertEqual(r.returncode, 1)
            self.assertIn("orch_yield_tool", r.stderr)

    def test_yield_tools_with_non_json_hooks_json_rejected(self):
        payload = {"version": 1, "state_dir": "/opt/x/orch-state", "yield_tools": []}
        with tempfile.TemporaryDirectory() as d:
            r = self._run_gate_copy(d, payload, "{ not json")
            self.assertEqual(r.returncode, 1)
            self.assertNotIn("Traceback", r.stderr)

    def test_dispatch_tools_with_absent_hooks_json_rejected(self):
        # dispatch_tools, even the empty list, is checked against hooks.json, so a missing
        # hooks.json is a cannot-evaluate gate failure, never a skip.
        payload = {"version": 1, "dispatch_tools": []}
        with tempfile.TemporaryDirectory() as d:
            r = self._run_gate_copy(d, payload)
            self.assertEqual(r.returncode, 1)
            self.assertIn("hooks.json", r.stderr)
            self.assertNotIn("Traceback", r.stderr)
        # Control: with the real hooks.json in place the same registry is accepted.
        with tempfile.TemporaryDirectory() as d:
            r = self._run_gate_copy(d, payload, REAL_HOOKS_JSON.read_text(encoding="utf-8"))
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_dispatch_tools_with_hooks_json_lacking_the_entry_rejected(self):
        payload = {"version": 1, "dispatch_tools": []}
        with tempfile.TemporaryDirectory() as d:
            r = self._run_gate_copy(d, payload, json.dumps({"hooks": {"PreToolUse": [], "PostToolUse": []}}))
            self.assertEqual(r.returncode, 1)
            self.assertIn("orch_dispatch_ledger", r.stderr)
            self.assertNotIn("Traceback", r.stderr)

    def test_dispatch_tools_under_a_widened_matcher(self):
        # Under the real matcher ("Bash|TaskOutput") no non-empty dispatch_tools value is valid, so the
        # matcher-accept and duplicate paths are exercised against a hooks.json whose orch_dispatch_ledger
        # matcher also routes "Workflow": that name is accepted, its duplicate is rejected, and "Bash" stays
        # rejected however the matcher reads.
        hooks = json.loads(REAL_HOOKS_JSON.read_text(encoding="utf-8"))
        widened = 0
        for entry in hooks["hooks"]["PostToolUse"]:
            if any("orch_dispatch_ledger" in h.get("args", []) for h in entry.get("hooks", [])):
                entry["matcher"] += "|Workflow"
                widened += 1
        self.assertEqual(widened, 1, "expected exactly one orch_dispatch_ledger entry in hooks.json")
        cases = ((["Workflow"], 0, None), (["Workflow", "Workflow"], 1, "duplicate"),
                 (["Workflow", "Bash"], 1, "aiqt_hooks.py:27062-27063"))
        for tools, code, needle in cases:
            with self.subTest(tools=tools), tempfile.TemporaryDirectory() as d:
                r = self._run_gate_copy(d, {"version": 1, "dispatch_tools": tools}, json.dumps(hooks))
                self.assertEqual(r.returncode, code, r.stderr)
                if needle:
                    self.assertIn(needle, r.stderr)


# --- the hook state-file set, derived from the hook source -------------------------------------------------
_STATE_EXTS = (".json", ".jsonl", ".marker", ".unused")
_STATE_DIR_CALLS = frozenset(("_orch_state_dir_for_root", "_state_dir_from_registry"))
_STATE_DIR_NAMES = frozenset(("sd", "state_dir"))
_ATOMIC_WRITERS = frozenset(("_orch_write_json_atomic",))


def _call_name(node):
    if isinstance(node, ast.Call):
        f = node.func
        if isinstance(f, ast.Name):
            return f.id
        if isinstance(f, ast.Attribute):
            return f.attr
    return None


def _is_path_join(node):
    f = node.func if isinstance(node, ast.Call) else None
    return (isinstance(f, ast.Attribute) and f.attr == "join" and isinstance(f.value, ast.Attribute)
            and f.value.attr == "path" and isinstance(f.value.value, ast.Name) and f.value.value.id == "os")


def scan_hook_state_files(source):
    """Derive, from hook source text, every machine-state basename joined onto state_dir.

    A state-dir join is os.path.join(<base>, <name>) where <name> is a string literal or a module-level
    string constant (such as _WRTSCP_DECL_REL) ending in one of _STATE_EXTS, and <base> is sd or state_dir,
    a call to _orch_state_dir_for_root or _state_dir_from_registry, or a local assigned from such a call.
    Within the same function, a variable holding a state-dir join that is extended with a "." suffix
    literal (barrier_path + ".unused", path + ".surfaced") adds that derived name, and one passed to
    _orch_write_json_atomic adds its "<name>.tmp" sibling. Returns (names, unclassified), where
    unclassified lists every join of such a name onto a base the scan cannot classify as either the state
    dir or the repository root, so a new join form fails the test rather than slipping past the scan."""
    tree = ast.parse(source)
    consts = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            consts[node.targets[0].id] = node.value.value
    names, unclassified = set(), []
    for fn in ast.walk(tree):
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        nodes = list(ast.walk(fn))
        sd_vars = set(_STATE_DIR_NAMES)
        for node in nodes:
            if isinstance(node, ast.Assign) and _call_name(node.value) in _STATE_DIR_CALLS:
                sd_vars.update(t.id for t in node.targets if isinstance(t, ast.Name))

        def state_join(expr):
            # The state basename `expr` joins onto state_dir, or None when it is no such join.
            if not _is_path_join(expr) or len(expr.args) != 2:
                return None
            base, leaf = expr.args
            if isinstance(leaf, ast.Constant) and isinstance(leaf.value, str):
                name = leaf.value
            elif isinstance(leaf, ast.Name) and leaf.id in consts:
                name = consts[leaf.id]
            else:
                return None
            if not name.endswith(_STATE_EXTS):
                return None
            if (isinstance(base, ast.Name) and base.id in sd_vars) or _call_name(base) in _STATE_DIR_CALLS:
                return name
            if isinstance(base, ast.Name) and base.id == "root":
                return None  # an in-tree file under the repository root, not state_dir
            unclassified.append("line {}: os.path.join({}, {!r})".format(
                expr.lineno, ast.unparse(base), name))
            return None

        held = {}
        for node in nodes:
            if isinstance(node, ast.Call):
                name = state_join(node)
                if name:
                    names.add(name)
            if isinstance(node, ast.Assign):
                name = state_join(node.value)
                if name:
                    held.update((t.id, name) for t in node.targets if isinstance(t, ast.Name))

        def held_name(expr):
            if isinstance(expr, ast.Name) and expr.id in held:
                return held[expr.id]
            return state_join(expr)

        for node in nodes:
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add) \
                    and isinstance(node.right, ast.Constant) and isinstance(node.right.value, str) \
                    and node.right.value.startswith("."):
                name = held_name(node.left)
                if name:
                    names.add(name + node.right.value)
            if _call_name(node) in _ATOMIC_WRITERS and node.args:
                name = held_name(node.args[0])
                if name:
                    names.add(name + ".tmp")
    return names, sorted(set(unclassified))


def _load_gate_module():
    spec = importlib.util.spec_from_file_location("check_orchestration_registry_under_test", str(VALIDATOR))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class EnumeratorOperandShape(unittest.TestCase):
    # The gate no longer joins a relative enumerator operand onto a root it guesses from the
    # registry location, because the hook joins it onto the HOST session root
    # (`subprocess.run` at aiqt_hooks.py:22833, with _orch_root at 21723-21728), so a gate verdict that
    # depended on where the checkout sits let CI and the host disagree. The script (argv[2]) is pinned to
    # a canonical relative path, inspected only in the checkout content, and every later operand must be
    # absolute.
    ENUM_SCRIPT = REPO_ROOT / "tools" / "orch-enumerate-backlog.py"

    @staticmethod
    def _enum_payload(state_dir, argv_tail):
        return {"version": 1, "state_dir": str(state_dir), "staleness": dict(STAGE2["staleness"]),
                "enumerator": {"argv": [PY, "-I"] + list(argv_tail), "timeout": 5}}

    def _assert_rejected_by(self, payload, needle):
        with tempfile.TemporaryDirectory() as d:
            r = _run_full(_write(d, payload))
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn(needle, r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_relative_backlog_operand_rejected(self):
        # Each operand after the script must be absolute. An earlier gate joined these onto a root and
        # accepted them when the joined path missed state_dir; an option-shaped operand is rejected too.
        for operand in ("backlog.md", "private/backlog.md", "../orch-state/resume-barrier.json",
                        "--out=/opt/x/private/backlog.md"):
            with self.subTest(operand=operand):
                self._assert_rejected_by(
                    self._enum_payload("/opt/x/orch-state", ["tools/x.py", operand]),
                    "must be an absolute path")

    def test_script_shape_rejected(self):
        # The script must be relative, free of "..", and canonical. Each case names the rule it hits.
        cases = (("/opt/x/tools/x.py", "must be a path relative to the repository root"),
                 ("../tools/x.py", "component; the script must stay inside"),
                 ("tools/../x.py", "component; the script must stay inside"),
                 ("./tools/x.py", "is not in canonical form"),
                 ("tools//x.py", "is not in canonical form"),
                 ("tools/./x.py", "is not in canonical form"))
        for script, needle in cases:
            with self.subTest(script=script):
                self._assert_rejected_by(self._enum_payload("/opt/x/orch-state", [script]), needle)

    def test_script_inspected_in_checkout(self):
        # In the checkout running the gate, a present script must be a regular file reached through no
        # symlinked component; an absent one is accepted. Each case runs a gate copy whose ROOT is a fresh
        # temporary tree, so only the tree content differs between cases.
        payload = self._enum_payload("/opt/x/orch-state", ["tools/enum/x.py", "/opt/x/private/backlog.md"])

        def regular(tree):
            (tree / "tools" / "enum").mkdir(parents=True)
            (tree / "tools" / "enum" / "x.py").write_text("print(1)\n", encoding="utf-8")

        def link_leaf(tree):
            (tree / "tools" / "enum").mkdir(parents=True)
            (tree / "real.py").write_text("print(1)\n", encoding="utf-8")
            os.symlink(str(tree / "real.py"), str(tree / "tools" / "enum" / "x.py"))

        def link_dir(tree):
            (tree / "elsewhere").mkdir()
            (tree / "elsewhere" / "x.py").write_text("print(1)\n", encoding="utf-8")
            (tree / "tools").mkdir(parents=True, exist_ok=True)
            os.symlink(str(tree / "elsewhere"), str(tree / "tools" / "enum"))

        def directory(tree):
            (tree / "tools" / "enum" / "x.py").mkdir(parents=True)

        cases = ((None, 0, None), (regular, 0, None), (link_leaf, 1, "reaches a symlink"),
                 (link_dir, 1, "reaches a symlink"), (directory, 1, "is not a regular file"))
        for build, code, needle in cases:
            with self.subTest(case=build.__name__ if build else "absent"), tempfile.TemporaryDirectory() as d:
                tree = Path(d) / "checkout"
                tree.mkdir()
                if build:
                    build(tree)
                gate = _gate_copy(tree)
                reg = _write(d, payload)
                r = subprocess.run([sys.executable, "-I", str(gate), str(reg)], capture_output=True, text=True)
                self.assertEqual(r.returncode, code, r.stderr)
                if needle:
                    self.assertIn(needle, r.stderr)
                self.assertNotIn("Traceback", r.stderr)

    def test_same_verdict_at_two_checkout_depths(self):
        # The same registry, committed at <checkout>/.aiqt/orchestration.json in two checkouts of different
        # depth, gets the same verdict from each checkout gate. The rejected registry names a relative
        # backlog operand that, joined onto the shallow checkout, would land in state_dir but, joined onto
        # the deep one, would not: an earlier gate rejected it in one checkout and accepted it in the other.
        hooks = REAL_HOOKS_JSON.read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            shallow = base / "a"
            deep = base / "a" / "b" / "c"
            state_dir = base / "orch-state"
            registries = {
                "relative-operand": (self._enum_payload(state_dir, [
                    "tools/orch-enumerate-backlog.py", "../orch-state/resume-barrier.json"]), 1),
                "absolute-operand": ({**self._enum_payload(state_dir, [
                    "tools/orch-enumerate-backlog.py", str(base / "private" / "backlog.md")]),
                    "yield_tools": ["ScheduleWakeup", "CronCreate"],
                    "staleness": {"task_hours": 24, "external_hours": 72}}, 0),
            }
            for name, (payload, expected) in registries.items():
                codes = []
                for checkout in (shallow, deep):
                    gate = _gate_copy(checkout, hooks)
                    shutil.copyfile(self.ENUM_SCRIPT, checkout / "tools" / "orch-enumerate-backlog.py")
                    reg = checkout / ".aiqt" / "orchestration.json"
                    reg.parent.mkdir(parents=True, exist_ok=True)
                    reg.write_text(json.dumps(payload), encoding="utf-8")
                    r = subprocess.run([sys.executable, "-I", str(gate), str(reg)],
                                       capture_output=True, text=True)
                    self.assertNotIn("Traceback", r.stderr)
                    codes.append(r.returncode)
                with self.subTest(registry=name):
                    self.assertEqual(codes[0], codes[1], "the verdict depends on the checkout depth")
                    self.assertEqual(codes[0], expected)

    def test_planned_stage2_value_accepted(self):
        # The planned stage-2 value added to the committed registry is accepted: the enumerator argv with
        # timeout 5, the yield_tools roster, the mode path, both staleness horizons, and the escape
        # declaration {"path": "ESCAPE-ALLOW-YIELD"} (the planned value declares escape).
        # The test interpreter stands in for argv[0]; the literal /usr/bin/python3 is checked as well
        # wherever this host has it.
        interpreters = [PY] + (["/usr/bin/python3"] if os.path.exists("/usr/bin/python3") else [])
        for interp in interpreters:
            payload = json.loads(REAL_REGISTRY.read_text(encoding="utf-8"))
            payload.update({
                "enumerator": {"argv": [interp, "-I", "tools/orch-enumerate-backlog.py",
                                        "/opt/cleanlanguage/private/backlog.md"], "timeout": 5},
                "yield_tools": ["ScheduleWakeup", "CronCreate"],
                "mode": {"path": "/opt/cleanlanguage/private/operating-mode.md"},
                "staleness": {"task_hours": 24, "external_hours": 72},
                "escape": ESCAPE_DECLARED,
            })
            self.assertEqual(payload["escape"], {"path": "ESCAPE-ALLOW-YIELD"})
            with self.subTest(interpreter=interp), tempfile.TemporaryDirectory() as d:
                r = _run_full(_write(d, payload))
                self.assertEqual(r.returncode, 0, r.stderr)


class SpecialFileInputs(unittest.TestCase):
    # Every file the gate itself opens must be a regular file. A FIFO with no writer used to
    # block the gate forever, so each run here carries a timeout and a timeout is a failure.
    # The bound covers the whole gate run, interpreter start-up included, which a loaded host can
    # stretch, so it is 60 seconds, not 20. A run that ends at this bound shows only that the gate
    # did not exit in time, not why.
    TIMEOUT = 60

    def _run_bounded(self, gate, reg):
        try:
            return subprocess.run([sys.executable, "-I", str(gate), str(reg)], capture_output=True, text=True,
                                  timeout=self.TIMEOUT)
        except subprocess.TimeoutExpired:
            self.fail("the gate did not exit within {} s for {!r}".format(self.TIMEOUT, str(reg)))

    def _assert_refused(self, r):
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("is not a regular file", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_fifo_registry_fails_promptly(self):
        with tempfile.TemporaryDirectory() as d:
            fifo = Path(d) / "orchestration.json"
            os.mkfifo(str(fifo))
            self._assert_refused(self._run_bounded(VALIDATOR, fifo))

    def test_directory_and_device_registry_refused(self):
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d) / "orchestration.json"
            directory.mkdir()
            self._assert_refused(self._run_bounded(VALIDATOR, directory))
        if os.path.exists("/dev/null"):
            self._assert_refused(self._run_bounded(VALIDATOR, "/dev/null"))

    def test_fifo_hooks_json_fails_promptly(self):
        payload = {"version": 1, "state_dir": "/opt/x/orch-state", "yield_tools": ["ScheduleWakeup"]}
        with tempfile.TemporaryDirectory() as d:
            gate = _gate_copy(d)
            hp = Path(d) / "plugin" / "aiqt-guardrails-hooks" / "hooks" / "hooks.json"
            hp.parent.mkdir(parents=True)
            os.mkfifo(str(hp))
            self._assert_refused(self._run_bounded(gate, _write(d, payload)))


class CommandLineOperands(unittest.TestCase):
    # main() used to read argv[1] as the registry path unconditionally, so an option-shaped operand
    # such as "-c" or "--help" was read as the path of an absent optional registry and the gate
    # printed "no -c (optional); nothing to validate." and exited 0: one flag added to a caller's
    # command line would silently disable the gate while reporting success, and a second operand was
    # silently ignored. The gate takes no options, so every operand that begins with "-" is refused
    # with exit 1 naming the operand, as is every operand beyond the one registry path. The same
    # silent-disable route is closed for an empty operand (the residue of an unset shell variable),
    # an operand whose first character is a Unicode dash (category Pd, or the minus sign U+2212),
    # and a relative operand that does not exist from the current directory (the in-tree callers
    # pass ".aiqt/orchestration.json" from the repository root, so a missing relative operand means
    # a wrong-directory launch). A nonexistent plain ABSOLUTE operand keeps reading as absent; a
    # nonexistent absolute operand ending with "/", "/.", or "/.." is refused, because that
    # spelling can never name a regular file; a nonexistent absolute operand containing a ".."
    # component is refused, because the literal path lstat walks and the path the spelling
    # textually resolves to differ, so a present registry at the resolved path would go
    # unvalidated behind an "absent" verdict; and an operand containing a NUL is refused before
    # os.lstat can raise an uncaught ValueError on it.
    def _assert_cli_refused(self, operands, needle, named=None):
        # `named` is the operand the refusal must name; by default the last operand.
        if named is None:
            named = operands[-1]
        r = subprocess.run([sys.executable, "-I", str(VALIDATOR)] + list(operands),
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("FAIL", r.stderr)
        self.assertIn(needle, r.stderr)
        self.assertIn(repr(named), r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertNotIn("nothing to validate", r.stdout)

    # The ASCII "-" rule and the Unicode-dash rule both print "takes no options", and "-" (U+002D)
    # is itself category Pd, so that phrase alone cannot tell which rule refused: with the ASCII
    # rule removed, the Unicode-dash rule refuses "-c" with the same exit and the same phrase. The
    # four ASCII cases therefore match the wording that only the ASCII rule prints.
    ASCII_OPTION_NEEDLE = 'begins with "-"; this gate takes no options'

    def test_option_c_operand_refused(self):
        self._assert_cli_refused(["-c"], self.ASCII_OPTION_NEEDLE)

    def test_help_operand_refused(self):
        self._assert_cli_refused(["--help"], self.ASCII_OPTION_NEEDLE)

    def test_bare_dash_operand_refused(self):
        self._assert_cli_refused(["-"], self.ASCII_OPTION_NEEDLE)

    def test_glued_option_operand_refused(self):
        self._assert_cli_refused(["-x.json"], self.ASCII_OPTION_NEEDLE)

    def test_empty_operand_refused(self):
        self._assert_cli_refused([""], "is empty")

    # The next 2 cases put a character outside ASCII on a command line, so they need a file
    # system encoding that can encode it, UTF-8 for example. With ASCII, subprocess raises
    # UnicodeEncodeError before the gate starts.
    def test_en_dash_operand_refused(self):
        self._assert_cli_refused(["\u2013c"], "Unicode dash")

    def test_minus_sign_operand_refused(self):
        self._assert_cli_refused(["\u2212c"], "Unicode dash")

    def test_relative_operand_missing_from_cwd_refused(self):
        # Launched from a directory where the relative operand does not exist, the gate must refuse
        # the operand as a wrong-directory launch, never read it as an absent optional registry.
        # The rule covers every operand that is not absolute, so the bare name orchestration.json,
        # which holds no "/", is refused from the same empty folder; a gate that applied the rule
        # only to an operand holding a "/" would read that name as an absent optional registry.
        with tempfile.TemporaryDirectory() as d:
            for operand in (".aiqt/orchestration.json", "orchestration.json"):
                with self.subTest(operand=operand):
                    r = subprocess.run([sys.executable, "-I", str(VALIDATOR), operand],
                                       capture_output=True, text=True, cwd=d)
                    self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                    self.assertIn("FAIL", r.stderr)
                    self.assertIn("wrong directory", r.stderr)
                    self.assertIn(repr(operand), r.stderr)
                    self.assertNotIn("Traceback", r.stderr)
                    self.assertNotIn("nothing to validate", r.stdout)

    def test_relative_operand_existing_still_accepted(self):
        # The relative caller shape (the workflow's explicit step and run_all_checks.sh, both run
        # from the repository root) must keep passing when the operand exists from the current
        # directory. Exit 0 alone does not show that: a gate that read the operand as an absent
        # optional registry, or that validated another file in its place, exits 0 too. The output
        # must say OK and name the operand as it was passed.
        with tempfile.TemporaryDirectory() as d:
            operand = _write(d, {"version": 1}).name
            self.assertFalse(os.path.isabs(operand))
            r = subprocess.run([sys.executable, "-I", str(VALIDATOR), operand],
                               capture_output=True, text=True, cwd=d)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("check-orchestration-registry: OK ({}: ".format(operand), r.stdout)
            self.assertNotIn("nothing to validate", r.stdout)

    # The refusal of a missing relative operand names the current directory, and os.getcwd()
    # raises when that directory cannot be named, as it does once the directory was removed. The
    # gate used to call it with no handler while it prepared the refusal text, before validate()
    # looked at the operand, so from such a directory a relative operand that reached that line
    # ended in an uncaught traceback there, whether it named a valid registry or nothing. Not
    # every relative operand reached it: the rules on an empty operand, a NUL, a leading dash,
    # and a second operand ran first and refused cleanly, as they do from any folder. The 3
    # cases below hold that the name of the directory decides nothing: an operand that exists
    # is judged by validate(), and a missing one is refused by name, with words for the directory
    # that cannot be named. The first 2 start the gate as a process and expect exit 1, which an
    # uncaught exception gives as well, so each requires its own message and no traceback, not
    # the exit alone. The third calls main() in this process and expects exit 0 with the OK
    # line; an uncaught exception there would end the case as an error.
    def _run_from_removed_folder(self, operand):
        # Run the gate as a child whose current directory was removed before the child started.
        # The child inherits the current directory of this process, which moves into a new empty
        # folder, removes it, and moves back on every path out.
        d = tempfile.mkdtemp()
        before = os.getcwd()
        os.chdir(d)
        try:
            os.rmdir(d)
            with self.assertRaises(OSError, msg="precondition: the removed folder cannot be named"):
                os.getcwd()
            return subprocess.run([sys.executable, "-I", str(VALIDATOR), operand],
                                  capture_output=True, text=True)
        finally:
            os.chdir(before)
            shutil.rmtree(d, ignore_errors=True)

    def test_removed_current_folder_dot_operand_judged_by_validate(self):
        # "." is relative and names the removed folder itself, which lstat on Linux still finds
        # for as long as a process stays in it, so the operand exists and validate() must judge
        # it: a folder is not a regular file. That is the verdict "." gets from a folder that can
        # be named. Whether lstat finds such a folder on another system was not observed.
        r = self._run_from_removed_folder(".")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("FAIL: the registry (.) is not a regular file", r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertNotIn("nothing to validate", r.stdout)

    def test_removed_current_folder_missing_operand_refused_by_name(self):
        # A removed folder holds nothing and takes no new entry, so the 2 relative names that this
        # case uses are missing from it. The gate must refuse the operand by name
        # as a wrong-directory launch, and say that the current directory cannot be named where
        # it would otherwise print its path.
        for operand in (".aiqt/orchestration.json", "orchestration.json"):
            with self.subTest(operand=operand):
                r = self._run_from_removed_folder(operand)
                self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                self.assertIn("FAIL: relative operand {!r} does not exist from the current directory "
                              "(which cannot be named: ".format(operand), r.stderr)
                self.assertIn("wrong directory", r.stderr)
                self.assertNotIn("Traceback", r.stderr)
                self.assertNotIn("nothing to validate", r.stdout)

    def test_existing_relative_operand_validated_when_folder_cannot_be_named(self):
        # A removed folder takes no new file, so from one a relative operand reaches a registry
        # only by leaving the folder through "..". A run on Linux found a registry that way;
        # other systems were not tried. The verdict on a valid registry named by a relative
        # operand is therefore held in-process, where it rests on neither: this process moves
        # into a folder that holds the registry, and os.getcwd raises FileNotFoundError with
        # ENOENT, the error a removed folder gave on Linux, for as long as the gate runs. The
        # registry must be read and validated, exit 0 with an output that says OK and names the
        # operand.
        gate = _load_gate_module()
        real_getcwd = os.getcwd

        def failing_getcwd():
            raise FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT))

        out, err = io.StringIO(), io.StringIO()
        with tempfile.TemporaryDirectory() as d:
            operand = _write(d, {"version": 1}).name
            before = real_getcwd()
            os.chdir(d)
            gate.os.getcwd = failing_getcwd
            try:
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    try:
                        gate.main(["check-orchestration-registry.py", operand])
                        code = 0
                    except SystemExit as exc:
                        code = exc.code if exc.code is not None else 0
            finally:
                gate.os.getcwd = real_getcwd
                os.chdir(before)
        self.assertEqual(code, 0, out.getvalue() + err.getvalue())
        self.assertIn("check-orchestration-registry: OK ({}: ".format(operand), out.getvalue())

    def test_absolute_nonexistent_operand_still_absent(self):
        # A plain ABSOLUTE operand naming a nonexistent path keeps passing as an absent optional
        # registry: absence keeps the suite inert by design, and the absolute default path relies
        # on exactly this reading.
        with tempfile.TemporaryDirectory() as d:
            r = _run_full(Path(d) / "no-such-registry.json")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("nothing to validate", r.stdout)

    def test_absolute_nonexistent_operand_with_dots_inside_a_name_still_absent(self):
        # The ".." rule judges whole path components, the operand split on "/", not its text. The
        # file name no..such.json holds 2 dots in a row but is no ".." component, so an absolute
        # path to that missing file in an existing folder passes as an absent optional registry,
        # as any plain absolute missing path does. A gate that looked for ".." anywhere in the
        # operand would refuse it. The folder path is required to hold no ".." of its own, so the
        # file name is the only place where the 2 readings differ.
        with tempfile.TemporaryDirectory() as d:
            self.assertNotIn("..", d, "precondition: the temporary folder path holds no \"..\"")
            operand = str(Path(d) / "no..such.json")
            self.assertNotIn("..", operand.split("/"))
            r = _run_full(operand)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("nothing to validate", r.stdout)

    def test_second_operand_refused(self):
        # Both operands are plain paths to valid registries, so only the operand-count rule can
        # refuse the pair; the message names the extra operand.
        with tempfile.TemporaryDirectory() as d:
            first = str(_write(d, {"version": 1}))
            second = str(Path(d) / "second.json")
            Path(second).write_text(json.dumps({"version": 1}), encoding="utf-8")
            self._assert_cli_refused([first, second], "at most one operand")

    def test_shape_rules_judge_every_operand(self):
        # The shape rules run on every operand, the first and the last alike: beside a valid
        # registry path, an option-shaped or empty operand is refused by its own shape rule, with
        # that rule's wording and naming that operand, whichever of the 2 places it takes. The
        # operand-count rule would also exit 1 for every pair here, so the exit alone cannot show
        # which rule refused; the needle can. A gate that judged only the first operand passes
        # the pairs with the valid path first on to the count rule, and a gate that judged only
        # the last operand does the same with the pairs that end with the valid path.
        with tempfile.TemporaryDirectory() as d:
            good = str(_write(d, {"version": 1}))
            for bad, needle in (("-c", self.ASCII_OPTION_NEEDLE), ("", "is empty")):
                for place, operands in (("last", [good, bad]), ("first", [bad, good])):
                    with self.subTest(operand=bad, place=place):
                        self._assert_cli_refused(operands, needle, named=bad)

    def test_shape_rules_judge_a_middle_operand(self):
        # With 3 operands, a valid registry path first and last, the operand in the middle is
        # still refused by its own shape rule, with that rule's wording and naming that operand.
        # The operand-count rule would also exit 1 for each triple here, and it names the second
        # operand, which is the middle one, so neither the exit nor the named operand can show
        # which rule refused; the needle can. A gate that judged only the first and the last
        # operand passes both triples on to the count rule.
        with tempfile.TemporaryDirectory() as d:
            good = str(_write(d, {"version": 1}))
            for bad, needle in (("-c", self.ASCII_OPTION_NEEDLE), ("", "is empty")):
                with self.subTest(operand=bad):
                    self._assert_cli_refused([good, bad, good], needle, named=bad)

    def test_one_plain_operand_still_accepted(self):
        # The single-path caller shape (the workflow and run_all_checks.sh) must keep passing: exit
        # 0, with an output that says OK and names the operand as it was passed. Exit 0 alone
        # would also pass a gate that validated another file in place of the operand.
        with tempfile.TemporaryDirectory() as d:
            operand = str(_write(d, {"version": 1}))
            r = _run_full(operand)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("check-orchestration-registry: OK ({}: ".format(operand), r.stdout)
            self.assertNotIn("nothing to validate", r.stdout)

    def test_absolute_missing_trailing_slash_operand_refused(self):
        # An absolute nonexistent operand ending with "/", "/.", or "/.." can never name a regular
        # file, so it is a mangled caller line (a "$DIR/" join whose tail went missing), never a
        # deliberately named absent registry; the gate must refuse it rather than pass it as
        # absent. The plain absolute spelling keeps passing as absent
        # (test_absolute_nonexistent_operand_still_absent above).
        with tempfile.TemporaryDirectory() as d:
            for tail in ("/", "/.", "/.."):
                with self.subTest(tail=tail):
                    self._assert_cli_refused([str(Path(d) / "no-such-registry.json") + tail],
                                             "can never name a regular registry file")

    def test_absolute_missing_dotdot_operand_refused(self):
        # An absolute operand with a ".." component after a missing hop fails lstat ENOENT on the
        # literal spelling while textually resolving somewhere else, so the gate used to report a
        # PRESENT registry absent with exit 0: here <d>/no-such-dir/../orchestration.json resolves
        # to a valid committed registry that would go unvalidated. The gate must refuse the
        # operand, never read it as an absent optional registry.
        with tempfile.TemporaryDirectory() as d:
            present = _write(d, {"version": 1})
            operand = str(Path(d) / "no-such-dir" / ".." / present.name)
            self.assertTrue(present.is_file())
            self._assert_cli_refused([operand], '".." component')

    def test_absolute_existing_dotdot_operand_still_accepted(self):
        # The refusal is scoped to a MISSING literal path: a valid registry named through an
        # existing ".." hop still reaches validate() and passes, so the rule refuses only the
        # undecidable spelling, not every ".." spelling.
        with tempfile.TemporaryDirectory() as d:
            present = _write(d, {"version": 1})
            (Path(d) / "sub").mkdir()
            operand = str(Path(d) / "sub" / ".." / present.name)
            r = _run_full(operand)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("OK", r.stdout)


class NulOperand(unittest.TestCase):
    # An operand containing a NUL raised an uncaught ValueError out of os.lstat (the operand
    # handlers catch only FileNotFoundError and OSError), so an in-process main() or validate()
    # call ended in a traceback rather than a verdict. The kernel refuses a NUL inside argv at
    # exec time, so the route is in-process only, and these tests call the gate module directly.
    # Both entry points must refuse the operand cleanly: SystemExit(1), a FAIL line naming the
    # operand repr-escaped, and no ValueError. Each entry point has its own rule and its own
    # wording ("operand ..." in main(), "registry path ..." in validate()), and for the operand fed
    # here main() would still end in validate()'s refusal with its own rule removed, so each case
    # matches the wording of the rule it pins through `subject`.
    def _assert_clean_nul_refusal(self, call, subject):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as caught:
                call()
        self.assertEqual(caught.exception.code, 1, err.getvalue())
        self.assertIn("FAIL", err.getvalue())
        self.assertIn("NUL", err.getvalue())
        self.assertIn(repr("a\0b.json"), err.getvalue())
        self.assertIn("{} {!r} contains a NUL character".format(subject, "a\0b.json"), err.getvalue())
        self.assertNotIn("\0", err.getvalue())

    def test_nul_operand_refused_cleanly_by_main(self):
        gate = _load_gate_module()
        self._assert_clean_nul_refusal(lambda: gate.main(["check-orchestration-registry.py",
                                                          "a\0b.json"]), "operand")

    def test_nul_path_refused_cleanly_by_validate(self):
        gate = _load_gate_module()
        self._assert_clean_nul_refusal(lambda: gate.validate("a\0b.json"), "registry path")

    def test_unencodable_surrogate_path_refused_cleanly(self):
        # A str path can hold a lone surrogate that the filesystem encoding cannot encode.
        # os.lstat raises UnicodeEncodeError on it, a ValueError like the one for the NUL, which
        # no handler in the gate catches, so the call ended in a traceback. validate() must
        # refuse it as it refuses the NUL: SystemExit(1) and a FAIL line that names the path
        # repr-escaped, for validate() and for main() with a relative and an absolute operand.
        # 0xD800 is no form os.fsdecode gives; 0xDC41 is in the low half but outside 0xDC80 to
        # 0xDCFF, the forms that stand for a byte on POSIX. The case requires as a precondition
        # that the encoding of this host refuses both, so it rests on no encoding by name. A
        # path holding 0xDCFF, the form of the byte 0xff, can be encoded and keeps its verdict:
        # absent, exit 0. That last part needs a host whose encoding gives the surrogate back as
        # a byte and whose file system looks up a name holding the byte 0xff, as on Linux.
        gate = _load_gate_module()

        def outcome(call):
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                try:
                    call()
                    code = 0
                except SystemExit as exc:
                    code = exc.code if exc.code is not None else 0
            return code, out.getvalue(), err.getvalue()

        with tempfile.TemporaryDirectory() as d:
            for char in ("\ud800", "\udc41"):
                name = "s{}.json".format(char)
                absolute = os.path.join(d, name)
                with self.assertRaises(UnicodeEncodeError, msg="precondition: cannot be encoded"):
                    os.fsencode(absolute)
                for kind, call, text in (
                        ("validate", lambda: gate.validate(absolute), absolute),
                        ("main, relative", lambda: gate.main(["gate", name]), name),
                        ("main, absolute", lambda: gate.main(["gate", absolute]), absolute)):
                    with self.subTest(char=ascii(char), kind=kind):
                        code, out, err = outcome(call)
                        self.assertEqual(code, 1, out + err)
                        self.assertIn("check-orchestration-registry: FAIL: registry path {!r} cannot "
                                      "be encoded for the file system".format(text), err)
                        self.assertNotIn(char, err)
                        self.assertEqual(out, "")
            escaped = os.path.join(d, "s\udcff.json")
            self.assertEqual(os.fsdecode(os.fsencode(escaped)), escaped,
                             "precondition: 0xDCFF stands for a byte and can be encoded")
            code, out, err = outcome(lambda: gate.validate(escaped))
            self.assertEqual((code, err), (0, ""), out + err)
            self.assertIn("no {!r} (optional); nothing to validate.".format(escaped), out)

    def test_plain_str_path_with_the_byte_0xff_reaches_its_own_file(self):
        # A file name can hold the byte 0xff, which is not valid UTF-8. os.fsdecode gives the
        # plain str for such a name, and the os calls encode that str back to the same bytes.
        # 2 such files, a valid registry and a broken one, are written into 1 folder before
        # either path is judged, and validate() must give each path the verdict of its own
        # content: OK with exit 0, and not valid JSON with exit 1. The case is skipped, with a
        # message, when writing the first file raises OSError; an OSError on the second, after
        # the first was written, is raised and fails the case.
        gate = _load_gate_module()
        with tempfile.TemporaryDirectory() as d:
            written = []
            for stem, content, verdict, needle in (
                    (b"valid", json.dumps({"version": 1}), 0, "check-orchestration-registry: OK ("),
                    (b"broken", "{", 1, "is not valid JSON")):
                raw = os.path.join(os.fsencode(d), stem + b"\xff.json")
                try:
                    with open(raw, "w", encoding="utf-8") as handle:
                        handle.write(content)
                except OSError as exc:
                    if written:
                        raise
                    self.skipTest("writing a file whose name holds the byte 0xff raised OSError: "
                                  "{}".format(exc))
                path = os.fsdecode(raw)
                self.assertIs(type(path), str)
                written.append((stem, path, verdict, needle))
            for stem, path, verdict, needle in written:
                with self.subTest(file=stem.decode("ascii")):
                    out, err = io.StringIO(), io.StringIO()
                    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                        try:
                            gate.validate(path)
                            code = 0
                        except SystemExit as exc:
                            code = exc.code if exc.code is not None else 0
                    self.assertEqual(code, verdict, out.getvalue() + err.getvalue())
                    self.assertIn(needle, out.getvalue() + err.getvalue())

    def test_empty_path_refused_cleanly_by_validate(self):
        # os.lstat raises FileNotFoundError on an empty path, which validate() read as an absent
        # optional registry, exit 0. main() refuses an empty operand first, so the route is
        # in-process only: validate("") must exit 1 with its own wording and nothing on stdout.
        gate = _load_gate_module()
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as caught:
                gate.validate("")
        self.assertEqual(caught.exception.code, 1, out.getvalue() + err.getvalue())
        self.assertIn("check-orchestration-registry: FAIL: registry path '' is empty", err.getvalue())
        self.assertEqual(out.getvalue(), "")


class PlainStrOnly(unittest.TestCase):
    # validate() takes its registry path, and main() each operand, as a plain str and nothing
    # else. Any other object can answer str(), repr(), format(), os.fspath(), or decode() with a
    # text that names another file than the one the os calls read, so the gate could judge one
    # path, open a second, and name a third. Each entry point refuses such an object by its type
    # before it asks the object anything, and names the type only.
    def test_object_that_is_no_plain_str_refused_by_its_type(self):
        # Bytes, a pathlib path, a path object, an instance of a str subclass, and an instance
        # of a bytes subclass with its own decode() are each handed to validate() and, as the
        # operand, to main(). Each spells the path of a valid registry wherever it answers
        # truly, so a gate that read it would pass it, and the 2 subclass instances answer
        # str(), repr(), format(), and decode() with the path of a broken registry. Every one
        # must be refused: exit 1, nothing on stdout, and on stderr the wording of the rule of
        # that entry point with the name of the type, and with neither path. No os.lstat and no
        # os.open may be made, and no method that the classes of this case record may be
        # called: __fspath__, __str__, __repr__, __format__, decode(), and __name__ on the
        # metaclass. The case sees no other method of an object. Each object is also handed to
        # main() as the second operand, after the plain str of the valid registry, and the
        # refusal by type must then be for the second. The plain str of the
        # same path is run first as the precondition: it is accepted, and the watch sees its
        # lstat and its open, so an empty list is not the answer of a watch that sees nothing.
        # 2 more objects hold the name itself: one whose metaclass answers __name__ with "str",
        # and one whose class was named by an instance of a str subclass holding an ESC. The
        # refusal must give the name the interpreter holds, with the ESC escaped.
        # Last, main() gets an argv of a list subclass whose slice iterates as the valid
        # registry and indexes as the broken one. The case then requires exit 0, the OK line
        # that names the valid registry, 1 lstat and 1 open.
        gate = _load_gate_module()
        self.assertIs(gate.os, os, "precondition: the gate uses the os module watched here")
        asked, looks = [], []
        real_lstat, real_open = os.lstat, os.open

        def watched_lstat(*args, **kwargs):
            looks.append("os.lstat")
            return real_lstat(*args, **kwargs)

        def watched_open(*args, **kwargs):
            looks.append("os.open")
            return real_open(*args, **kwargs)

        def outcome(call):
            out, err = io.StringIO(), io.StringIO()
            del asked[:], looks[:]
            os.lstat, os.open = watched_lstat, watched_open
            try:
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    try:
                        call()
                        code = 0
                    except SystemExit as exc:
                        code = exc.code if exc.code is not None else 0
            finally:
                os.lstat, os.open = real_lstat, real_open
            return code, out.getvalue(), err.getvalue(), list(looks), list(asked)

        with tempfile.TemporaryDirectory() as d:
            good = str(_write(d, {"version": 1}))
            bad = str(Path(d) / "bad.json")
            Path(bad).write_text("{", encoding="utf-8")

            class PathObject:
                def __fspath__(self):
                    asked.append("__fspath__")
                    return good

            class LoudStr(str):
                def __str__(self):
                    asked.append("__str__")
                    return bad

                def __repr__(self):
                    asked.append("__repr__")
                    return repr(bad)

                def __format__(self, spec):
                    asked.append("__format__")
                    return bad

            class LoudBytes(bytes):
                def decode(self, *args, **kwargs):
                    asked.append("decode")
                    return bad

            class NameMeta(type):
                @property
                def __name__(cls):
                    asked.append("__name__ of the metaclass")
                    return "str"

            class Disguised(PathObject, metaclass=NameMeta):
                pass

            OddlyNamed = type(LoudStr("Odd\x1bName"), (PathObject,), {})

            code, out, err, seen, _ = outcome(lambda: gate.validate(good))
            self.assertEqual((code, err), (0, ""), out + err)
            self.assertIn("check-orchestration-registry: OK ({}: ".format(good), out)
            self.assertEqual(seen, ["os.lstat", "os.open"], "precondition: the watch sees the gate")

            for kind, path, name in (
                    ("bytes", os.fsencode(good), "'bytes'"),
                    ("pathlib path", Path(good), repr(type(Path(good)).__name__)),
                    ("path object", PathObject(), "'PathObject'"),
                    ("instance of a str subclass", LoudStr(good), "'LoudStr'"),
                    ("instance of a bytes subclass with its own decode",
                     LoudBytes(os.fsencode(good)), "'LoudBytes'"),
                    ("metaclass that answers __name__", Disguised(), "'Disguised'"),
                    ("class named by an instance of a str subclass", OddlyNamed(),
                     "'Odd\\x1bName'")):
                for entry, call, subject in (
                        ("validate", lambda: gate.validate(path), "registry path"),
                        ("main", lambda: gate.main(["gate", path]), "operand"),
                        ("main, second operand", lambda: gate.main(["gate", good, path]),
                         "operand")):
                    with self.subTest(kind=kind, entry=entry):
                        code, out, err, seen, called = outcome(call)
                        self.assertEqual(code, 1, out + err)
                        self.assertEqual(out, "")
                        self.assertTrue(err.startswith(
                            "check-orchestration-registry: FAIL: {} is an object of the type named "
                            "{}, not a plain str; ".format(subject, name)), err)
                        self.assertNotIn(good, err)
                        self.assertNotIn(bad, err)
                        self.assertNotIn("\x1b", err)
                        self.assertEqual(seen, [], "the gate looked at a file before it refused")
                        self.assertEqual(called, [], "the gate asked the object for its text")

            class TwoFaced(list):
                def __getitem__(self, index):
                    if isinstance(index, slice):
                        return TwoFaced(list.__getitem__(self, index))
                    return bad

            argv = TwoFaced(["gate", good])
            self.assertEqual((list(argv[1:]), argv[1:][0]), ([good], bad),
                             "precondition: the slice iterates as 1 path and indexes as another")
            code, out, err, seen, _ = outcome(lambda: gate.main(argv))
            self.assertEqual((code, err), (0, ""), out + err)
            self.assertIn("check-orchestration-registry: OK ({}: ".format(good), out)
            self.assertEqual(seen, ["os.lstat", "os.open"])

    def test_argv_that_is_no_list_or_tuple_refused_by_its_type(self):
        # main() slices its argv into operands. None, a generator, and a dict cannot be sliced
        # that way, and each ended main() in a traceback. Each must be refused by its type: exit
        # 1, the name of the type, and nothing on stdout. A tuple that holds the path of a valid
        # registry must pass as a list does.
        gate = _load_gate_module()
        with tempfile.TemporaryDirectory() as d:
            good = str(_write(d, {"version": 1}))
            for argv, name in ((None, "'NoneType'"), ((part for part in ("gate", good)), "'generator'"),
                               ({0: "gate", 1: good}, "'dict'")):
                with self.subTest(type=name):
                    out, err = io.StringIO(), io.StringIO()
                    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                        with self.assertRaises(SystemExit) as caught:
                            gate.main(argv)
                    self.assertEqual(caught.exception.code, 1, out.getvalue() + err.getvalue())
                    self.assertIn("check-orchestration-registry: FAIL: argv is an object of the type "
                                  "named {}, not a list or a tuple".format(name), err.getvalue())
                    self.assertEqual(out.getvalue(), "")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                gate.main(("gate", good))
            self.assertIn("check-orchestration-registry: OK ({}: ".format(good), out.getvalue())

    def test_type_name_outside_ascii_reaches_a_stream_of_ascii(self):
        # A class can be named with a printable letter outside ASCII, which repr() leaves as it
        # is, so the refusal by type raised UnicodeEncodeError on a stream that writes ASCII alone
        # and fails on any other character. The refusal must reach such a stream: exit 1, and the
        # name of the type with that letter escaped.
        gate = _load_gate_module()
        raw = io.BytesIO()
        stream = io.TextIOWrapper(raw, encoding="ascii", errors="strict")
        with contextlib.redirect_stderr(stream):
            with self.assertRaises(SystemExit) as caught:
                gate.validate(type("Caf\u00e9", (), {})())
            stream.flush()
        self.assertEqual(caught.exception.code, 1)
        self.assertIn(b"the type named 'Caf\\xe9', not a plain str", raw.getvalue())


class ControlCharacterMessages(unittest.TestCase):
    # The absence, cannot-stat, not-valid-JSON, and OK messages formatted the path with plain {},
    # so a control character in the operand reached stdout or stderr raw (a CR there could forge a
    # log line, and an ESC could carry a terminal control sequence). Every message that names the
    # path must escape it when it is unsafe to echo; a control-free path keeps its verbatim
    # spelling. This file pins that unquoted spelling for the OK message only, in
    # test_control_free_messages_keep_verbatim_spelling. It is not pinned for the other messages
    # that can name such a path: absence, cannot-stat, present but unreadable, not a regular file, not
    # valid UTF-8, not valid JSON, and top level must be a JSON object. A gate that quoted the
    # path in any of those for a control-free path would pass this file.
    def _run_and_require_escaped(self, operand):
        r = subprocess.run([sys.executable, "-I", str(VALIDATOR), str(operand)],
                           capture_output=True, text=True)
        self.assertNotIn("\x01", r.stdout + r.stderr, "raw control byte in gate output")
        self.assertIn("\\x01", r.stdout + r.stderr, "escaped spelling missing from gate output")
        self.assertNotIn("Traceback", r.stderr)
        return r

    def test_absence_message_escapes_control_character(self):
        with tempfile.TemporaryDirectory() as d:
            r = self._run_and_require_escaped(Path(d) / ("no-such\x01dir") / "reg.json")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("nothing to validate", r.stdout)

    def test_cannot_stat_message_escapes_control_character(self):
        # A regular file used as a directory: lstat fails with ENOTDIR, which is not absence, so
        # the cannot-stat path names the operand.
        with tempfile.TemporaryDirectory() as d:
            plain = Path(d) / "plain.json"
            plain.write_text(json.dumps({"version": 1}), encoding="utf-8")
            r = self._run_and_require_escaped(str(plain) + "/\x01x")
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("cannot stat", r.stderr)

    def test_invalid_json_message_escapes_control_character(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "bad\x01name.json"
            bad.write_text("{", encoding="utf-8")
            r = self._run_and_require_escaped(bad)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("is not valid JSON", r.stderr)

    def test_ok_message_escapes_control_character(self):
        with tempfile.TemporaryDirectory() as d:
            good = Path(d) / "good\x01name.json"
            good.write_text(json.dumps({"version": 1}), encoding="utf-8")
            r = self._run_and_require_escaped(good)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("OK", r.stdout)

    # The five cases below pin the remaining messages that name the path through _display: the
    # two "present but unreadable" handlers (a failed open, and a fault after the open), "not a
    # regular file", "not valid UTF-8", and "top level must be a JSON object". Each case fails when
    # its message prints the path verbatim. 2 more messages name the path, the refusals in
    # validate() of a NUL character and of a path that cannot be encoded; each always prints the
    # repr, and NulOperand pins both.
    def test_unreadable_message_escapes_control_character(self):
        # A dangling symlink is present to lstat but fails the open, so the open handler names
        # the path.
        with tempfile.TemporaryDirectory() as d:
            link = Path(d) / "dangling\x01link.json"
            os.symlink(str(Path(d) / "missing-target.json"), str(link))
            r = self._run_and_require_escaped(link)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("is present but unreadable", r.stderr)

    def test_not_a_regular_file_message_escapes_control_character(self):
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d) / "dir\x01name.json"
            directory.mkdir()
            r = self._run_and_require_escaped(directory)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("is not a regular file", r.stderr)

    def test_read_fault_message_escapes_control_character(self):
        # The handler for a fault after a successful open (the fstat or the read). This case
        # arranges no real file whose read fails once it is open; whether one can be arranged
        # from another process is not tested here. The read is made to fail in-process instead:
        # os.read raises OSError once the registry is open, and the injected error text in the
        # message shows that this handler, not the open handler, printed it.
        gate = _load_gate_module()
        real_read = os.read

        def failing_read(fd, count):
            raise OSError(5, "injected read fault")

        err = io.StringIO()
        with tempfile.TemporaryDirectory() as d:
            good = Path(d) / "good\x01name.json"
            good.write_text(json.dumps({"version": 1}), encoding="utf-8")
            gate.os.read = failing_read
            try:
                with contextlib.redirect_stderr(err):
                    with self.assertRaises(SystemExit) as caught:
                        gate.validate(str(good))
            finally:
                gate.os.read = real_read
        self.assertEqual(caught.exception.code, 1, err.getvalue())
        self.assertIn("is present but unreadable", err.getvalue())
        self.assertIn("injected read fault", err.getvalue())
        self.assertNotIn("\x01", err.getvalue(), "raw control byte in gate output")
        self.assertIn("\\x01", err.getvalue(), "escaped spelling missing from gate output")

    def test_invalid_utf8_message_escapes_control_character(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "bad\x01name.json"
            bad.write_bytes(b"\xff\xfe\x00")
            r = self._run_and_require_escaped(bad)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("is not valid UTF-8", r.stderr)

    def test_top_level_not_object_message_escapes_control_character(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "list\x01name.json"
            bad.write_text("[]", encoding="utf-8")
            r = self._run_and_require_escaped(bad)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("top level must be a JSON object", r.stderr)

    def _assert_char_escaped(self, ch):
        # The absence message (missing path containing `ch`) and the OK message (valid registry
        # whose filename contains `ch`) must escape the character: no raw occurrence in gate
        # output, the repr spelling present, and the verdicts unchanged. A `ch` outside ASCII
        # needs a file system encoding that can encode it, UTF-8 for example, and a file system
        # that takes it in a file name. With ASCII, subprocess raises UnicodeEncodeError on the
        # missing path before the gate starts.
        escaped = repr(ch).strip("'")
        with tempfile.TemporaryDirectory() as d:
            missing = Path(d) / ("no-such" + ch + "dir") / "reg.json"
            r = subprocess.run([sys.executable, "-I", str(VALIDATOR), str(missing)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("nothing to validate", r.stdout)
            self.assertNotIn(ch, r.stdout + r.stderr, "raw U+%04X in gate output" % ord(ch))
            self.assertIn(escaped, r.stdout, "escaped spelling of U+%04X missing" % ord(ch))
            good = Path(d) / ("good" + ch + "name.json")
            good.write_text(json.dumps({"version": 1}), encoding="utf-8")
            r = subprocess.run([sys.executable, "-I", str(VALIDATOR), str(good)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("OK", r.stdout)
            self.assertNotIn(ch, r.stdout + r.stderr, "raw U+%04X in gate output" % ord(ch))
            self.assertIn(escaped, r.stdout, "escaped spelling of U+%04X missing" % ord(ch))

    def test_c1_control_characters_escaped(self):
        # Category Cc holds the control range 0x80 to 0x9f as well as the controls below 0x20;
        # U+009B is the 8-bit CSI, which some UTF-8 terminals honour as the start of a control
        # sequence, so that range is the same escape-injection class as ESC, not a cosmetic gap.
        for ch in ("\x85", "\x9b"):
            with self.subTest(codepoint="U+%04X" % ord(ch)):
                self._assert_char_escaped(ch)

    def test_cr_esc_and_del_escaped(self):
        # A CR (U+000D) can forge a log line, an ESC (U+001B) starts a terminal control sequence,
        # and DEL (U+007F) is the lowest character of the control range 0x7f to 0x9f. All 3 are
        # category Cc, and each must print escaped in the absence message and in the OK message.
        # _assert_char_escaped reads the gate output as text, which turns a raw CR into a line
        # feed, so its check for a raw character cannot see a raw CR; its check for the escaped
        # spelling does see a CR that was not escaped. The second run in each subTest reads the
        # output of the absence message as bytes, where a raw CR, ESC, or DEL stays as it is.
        for ch in ("\r", "\x1b", "\x7f"):
            with self.subTest(codepoint="U+%04X" % ord(ch)):
                self._assert_char_escaped(ch)
                with tempfile.TemporaryDirectory() as d:
                    missing = Path(d) / ("no-such" + ch + "dir") / "reg.json"
                    r = subprocess.run([sys.executable, "-I", str(VALIDATOR), str(missing)],
                                       capture_output=True)
                    self.assertEqual(r.returncode, 0, repr(r.stdout + r.stderr))
                    self.assertIn(b"nothing to validate", r.stdout)
                    self.assertNotIn(ch.encode("ascii"), r.stdout + r.stderr,
                                     "raw U+%04X byte in gate output" % ord(ch))

    def test_bidi_and_zero_width_characters_escaped(self):
        # A bidirectional override or isolate can visually reorder a printed path and a zero-width
        # character can hide a component, so a crafted filename could spoof which path a log line
        # names; both are format characters (category Cf) and must print escaped.
        for ch in ("\u202e", "\u2066", "\u200b", "\u200d", "\ufeff"):
            with self.subTest(codepoint="U+%04X" % ord(ch)):
                self._assert_char_escaped(ch)

    def test_line_and_paragraph_separators_escaped(self):
        # U+2028 (line separator, the only Zl character) and U+2029 (paragraph separator, the only
        # Zp character) are not C-category, so a test on the C categories alone misses them; a terminal
        # does not break on them, but a Unicode-conformant log viewer renders either as a mandatory
        # line break (UAX #14 class BK), so a crafted path could forge a log line boundary, the same
        # class as a raw CR. Both must print escaped.
        for ch in ("\u2028", "\u2029"):
            with self.subTest(codepoint="U+%04X" % ord(ch)):
                self._assert_char_escaped(ch)

    def test_lone_surrogate_from_undecodable_byte_escaped(self):
        # An operand byte that is not valid UTF-8 reaches the gate as a lone surrogate (category
        # Cs): argv is decoded with the surrogateescape handler, so the byte 0x9b arrives as
        # U+DC9B. Printed raw to a stream that uses the same handler, the surrogate leaves as
        # the byte 0x9b again, a raw 8-bit control byte (the 8-bit CSI), so the path must print
        # escaped. The child runs in UTF-8 mode (-X utf8), which sets that argv decoding and that
        # handler on stdout independently of the locale. Its output is read as bytes and decoded
        # the same way, so a raw byte 0x9b reads back as U+DC9B, while a 0x9b inside a
        # well-formed UTF-8 sequence (part of a non-ASCII name in the path of the temporary
        # directory) does not. The operand names a missing path, so no file with such a name
        # has to be created.
        with tempfile.TemporaryDirectory() as d:
            operand = os.fsencode(d) + b"/no\x9bsuch.json"
            r = subprocess.run([sys.executable, "-I", "-X", "utf8", str(VALIDATOR), operand],
                               capture_output=True)
        out = r.stdout.decode("utf-8", "surrogateescape")
        err = r.stderr.decode("utf-8", "surrogateescape")
        self.assertEqual(r.returncode, 0, out + err)
        self.assertIn("nothing to validate", out)
        self.assertNotIn("\udc9b", out + err, "raw byte 0x9b in gate output")
        self.assertIn("no\\udc9bsuch.json", out, "escaped spelling of U+DC9B missing from gate output")
        self.assertNotIn("Traceback", err)

    def test_control_free_messages_keep_verbatim_spelling(self):
        # The escape is reserved for an unsafe path: a normal absolute path must keep printing
        # unquoted, byte-identical to the long-standing message spelling.
        with tempfile.TemporaryDirectory() as d:
            good = _write(d, {"version": 1})
            r = subprocess.run([sys.executable, "-I", str(VALIDATOR), str(good)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("OK ({}: ".format(good), r.stdout)
            self.assertNotIn(repr(str(good)), r.stdout)


class OperandPresenceRace(unittest.TestCase):
    # The relative, trailing, and ".." operand rules do not lstat the operand themselves. A rule that did,
    # and let validate() lstat it again (check-then-use), would read an operand present at its own lstat
    # but removed before validate()'s as an absent optional registry with exit 0, the silent-disable
    # outcome those rules exist to refuse. Presence is decided by 1 lstat of the operand, the one
    # in validate(), so there is no second look that could differ from the first. Nothing is
    # removed in these cases. They simulate a second look in-process. A look is a call of
    # os.lstat, os.stat, os.access, os.path.exists, or os.path.lexists on the operand: on a path
    # spelled as the operand, or on any other spelling behind which the real os.lstat or os.stat
    # finds the same file (the same st_dev and st_ino), such as the absolute or the normalized
    # form of the operand. The first look is answered by the real function; every later one
    # finds nothing (FileNotFoundError from os.lstat and os.stat, False from the other 3), so a
    # second look, if the gate took one, would differ from the first. _run_racing requires
    # exactly 1 look, by os.lstat on the spelling that was passed, so on the real gate nothing is
    # injected, and it requires that the output never holds "nothing to validate". The gate
    # module is loaded after the 5 names are replaced, so a name it binds at import is replaced
    # too. A call made by one of the 5 functions for its own work is part of that look, not a
    # further one.
    # What these cases still do not see:
    #   - a look that reaches the file through none of the 5 names: os.open (the gate opens the
    #     operand to read it after the decision, so an open is not counted, and neither is an
    #     open that probed for presence before it), os.scandir or os.listdir on the folder that
    #     holds the operand, os.readlink, a function of the posix module called directly, a
    #     helper that kept its own reference to one of the real functions, or a child process;
    #   - a look by a file descriptor, or by a path relative to a directory descriptor (dir_fd);
    #   - a look by another spelling at a moment when the file is not there: another spelling
    #     is known only by the file found behind it;
    #   - an operand that really vanished after the 1 lstat: the gate would fail at the open,
    #     with "is present but unreadable" and exit 1.
    def _run_racing(self, operand):
        real_lstat, real_stat = os.lstat, os.stat
        target = real_lstat(operand)
        looks = []
        answering = []

        def names_operand(path):
            if isinstance(path, int):
                return False
            try:
                if os.fsdecode(os.fspath(path)) == operand:
                    return True
            except TypeError:
                return False
            for probe in (real_lstat, real_stat):
                try:
                    if os.path.samestat(probe(path), target):
                        return True
                except (OSError, ValueError):
                    pass
            return False

        def gone_error(path):
            raise FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT),
                                    os.fsdecode(os.fspath(path)))

        def gone_false(path):
            return False

        def racing(name, real_call, gone):
            def look(path, *args, **kwargs):
                if answering or not names_operand(path):
                    return real_call(path, *args, **kwargs)
                looks.append((name, os.fsdecode(os.fspath(path))))
                if len(looks) > 1:
                    return gone(path)
                answering.append(name)
                try:
                    return real_call(path, *args, **kwargs)
                finally:
                    answering.pop()
            return look

        replaced = [(os, "lstat", gone_error), (os, "stat", gone_error), (os, "access", gone_false),
                    (os.path, "exists", gone_false), (os.path, "lexists", gone_false)]
        real = [(holder, attr, getattr(holder, attr)) for holder, attr, _ in replaced]
        out, err = io.StringIO(), io.StringIO()
        for (holder, attr, gone), (_, _, real_call) in zip(replaced, real):
            name = ("os." if holder is os else "os.path.") + attr
            setattr(holder, attr, racing(name, real_call, gone))
        try:
            gate = _load_gate_module()
            self.assertIs(gate.os, os, "precondition: the gate uses the os module replaced here")
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                try:
                    gate.main(["check-orchestration-registry.py", operand])
                    code = 0
                except SystemExit as exc:
                    code = exc.code if exc.code is not None else 0
        finally:
            for holder, attr, real_call in real:
                setattr(holder, attr, real_call)
        self.assertEqual(looks, [("os.lstat", operand)],
                         "the gate must look at the operand exactly once, by os.lstat on the spelling "
                         "it was passed, or the rules race validate()")
        self.assertNotIn("nothing to validate", out.getvalue(),
                         "a second look at the operand found nothing, and the gate read the operand "
                         "as an absent optional registry")
        return code, out.getvalue(), err.getvalue()

    def test_dotdot_operand_single_lstat_still_validated(self):
        # A valid registry named through an EXISTING ".." hop. The gate looks at the operand
        # once, so the simulated second look, which would find nothing, is never taken: the
        # registry is read and validated, never reported absent.
        with tempfile.TemporaryDirectory() as d:
            present = _write(d, {"version": 1})
            (Path(d) / "sub").mkdir()
            operand = str(Path(d) / "sub" / ".." / present.name)
            code, out, err = self._run_racing(operand)
            self.assertEqual(code, 0, out + err)
            self.assertIn("OK", out)

    def test_relative_operand_single_lstat_still_validated(self):
        # A valid registry named by a RELATIVE operand. The gate looks at the operand once, so the
        # simulated second look, which would find nothing, is never taken: the registry is read
        # and validated, exit 0 with OK. The gate reads a relative operand from the current
        # directory of this process, and _run_racing requires the 1 look to be spelled exactly
        # as the operand, so the case moves into the temporary folder and passes
        # the bare file name. The earlier current directory is restored on every path out, before
        # the temporary folder is removed.
        with tempfile.TemporaryDirectory() as d:
            present = _write(d, {"version": 1})
            operand = present.name
            self.assertFalse(os.path.isabs(operand))
            before = os.getcwd()
            os.chdir(d)
            try:
                code, out, err = self._run_racing(operand)
            finally:
                os.chdir(before)
            self.assertEqual(code, 0, out + err)
            self.assertIn("OK", out)

    def test_trailing_slash_operand_single_lstat_not_read_as_absent(self):
        # The trailing rule shares the pattern: an existing directory operand spelled with a
        # trailing slash. The gate looks at the operand once, so the simulated second look, which
        # would find nothing, is never taken, and the folder, which is still there, must end in a
        # refusal (here the regular-file check), never in "nothing to validate" with exit 0.
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "sub").mkdir()
            operand = str(Path(d) / "sub") + "/"
            code, out, err = self._run_racing(operand)
            self.assertEqual(code, 1, out + err)
            self.assertIn("FAIL", err)


class HookStateFileScan(unittest.TestCase):
    # The escape.path basename rule is only as complete as the gate HOOK_STATE_FILES set, so
    # the set is derived here from the hook source and must equal both the gate constant and the
    # transcribed list at the top of this file. A state file the hook gains, or one the gate drops, is red.
    def test_scanner_finds_a_new_state_file(self):
        # The scanner itself is exercised on a small synthetic source, so a scan that silently found
        # nothing could not pass the equality test below by accident of an empty gate set.
        source = ("def f(root):\n"
                  "    sd = _orch_state_dir_for_root(root)\n"
                  "    p = os.path.join(sd, \"new-state.json\")\n"
                  "    _orch_write_json_atomic(p, {})\n"
                  "    os.replace(p, p + \".done\")\n"
                  "    q = os.path.join(root, \".aiqt\", \"x.json\")\n"
                  "    r = os.path.join(elsewhere, \"other.json\")\n")
        names, unclassified = scan_hook_state_files(source)
        self.assertEqual(names, {"new-state.json", "new-state.json.tmp", "new-state.json.done"})
        self.assertEqual(len(unclassified), 1, unclassified)

    def test_gate_set_matches_the_hook_source(self):
        names, unclassified = scan_hook_state_files(HOOK_PY.read_text(encoding="utf-8"))
        self.assertEqual(unclassified, [], "joins the scan cannot classify; extend the scan")
        self.assertGreaterEqual(len(names), 18, sorted(names))
        gate = _load_gate_module()
        self.assertEqual(sorted(names), sorted(gate.HOOK_STATE_FILES),
                         "the gate HOOK_STATE_FILES set differs from the state files the hook source joins "
                         "onto state_dir")
        self.assertEqual(sorted(names), sorted(HOOK_STATE_FILES))


class LaunchIsolation(unittest.TestCase):
    # Every Python launch of the gate runs isolated (-I), so a file beside a script cannot
    # shadow a standard library import and an ambient PYTHON* variable cannot steer it. These read the
    # sources statically and fail if any launch drops the flag.
    def test_workflow_python_launches_are_isolated(self):
        runs = [line.strip() for line in WORKFLOW.read_text(encoding="utf-8").splitlines()
                if line.strip().startswith("run:") and "python" in line]
        self.assertGreaterEqual(len(runs), 7, "expected every workflow step to launch Python")
        for run in runs:
            with self.subTest(run=run):
                self.assertTrue(run.startswith("run: python3 -I "), run)

    def test_gate_subprocess_launches_are_isolated(self):
        # Every list display in this file whose first element is sys.executable must have "-I" second.
        tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
        launches = []
        for node in ast.walk(tree):
            if isinstance(node, ast.List) and node.elts:
                head = node.elts[0]
                if isinstance(head, ast.Attribute) and head.attr == "executable" \
                        and isinstance(head.value, ast.Name) and head.value.id == "sys":
                    launches.append(node)
        self.assertGreaterEqual(len(launches), 5, "expected at least five gate launches")
        for node in launches:
            with self.subTest(line=node.lineno):
                second = node.elts[1] if len(node.elts) > 1 else None
                self.assertTrue(isinstance(second, ast.Constant) and second.value == "-I",
                                "line {} launches Python without -I".format(node.lineno))


class RequiredParameterKeys(unittest.TestCase):
    # A key that PARAMETERIZES a declared control is required whenever that
    # control is declared, because its absence leaves the control armed with a silent hook default.
    def _gate(self, payload):
        with tempfile.TemporaryDirectory() as d:
            r = _run_full(_write(d, payload))
        self.assertNotIn("Traceback", r.stderr)
        return r

    def test_lease_without_max_age_rejected(self):
        # The hook treats a present, non-empty lease with no max_age_hours as fresh forever
        # (aiqt_hooks.py:22618-22630), and the resume audit never reports it stale (aiqt_hooks.py:32797-32809).
        # RED before the rule: the gate accepted this registry.
        r = self._gate({"version": 1, "state_dir": "/opt/x/orch-state", "lease": {"path": "/opt/x/lease"}})
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("`lease.max_age_hours` is required", r.stderr)

    def test_lease_with_max_age_accepted(self):
        r = self._gate({"version": 1, "state_dir": "/opt/x/orch-state",
                        "lease": {"path": "/opt/x/lease", "max_age_hours": 24}})
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_staleness_required_with_each_reader(self):
        # Without staleness the hook applies 24 hour horizons nobody declared
        # (`_schema_staleness` at aiqt_hooks.py:23245-23249) to the enumerated-backlog classification and
        # the attestation derivation. RED before the rule: both registries without staleness were accepted.
        for key in ("enumerator", "attestations"):
            base = {"version": 1, "state_dir": "/opt/x/orch-state", key: copy.deepcopy(STAGE2[key])}
            with self.subTest(key=key):
                r = self._gate(base)
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn("declared without `staleness`", r.stderr)
                r = self._gate({**base, "staleness": dict(STAGE2["staleness"])})
                self.assertEqual(r.returncode, 0, r.stderr)

    def test_staleness_not_required_without_a_reader(self):
        # A yield roster, a mode record, or a lease alone never reaches a staleness reader, so staleness
        # stays optional there (the boundary OptionalKeyClassProbe also derives).
        for key in ("yield_tools", "mode", "lease"):
            with self.subTest(key=key):
                r = self._gate({"version": 1, "state_dir": "/opt/x/orch-state",
                                key: copy.deepcopy(STAGE2[key])})
                self.assertEqual(r.returncode, 0, r.stderr)


class OptionalKeyClassProbe(unittest.TestCase):
    # Class probe. The optional set is DERIVED from the gate, not from a hand list: the key-set
    # constants name every key the gate admits at each level, and running the gate with each key removed
    # shows which removals it accepts. Every key so derived must be classified in OPTIONAL_KEY_CLASSIFICATION
    # with its reason, so a key the gate newly treats as optional is a red test until it is classified.
    KEY_SET_CONSTANTS = {"ALLOWED_KEYS": "", "RECORD_KEYS": "record", "LEASE_KEYS": "lease",
                         "ENUMERATOR_KEYS": "enumerator", "STALENESS_KEYS": "staleness",
                         "MODE_KEYS": "mode", "ESCAPE_KEYS": "escape"}

    @classmethod
    def setUpClass(cls):
        cls.gate = _load_gate_module()
        cls.full = copy.deepcopy(STAGE2)
        cls.full["escape"] = dict(ESCAPE_DECLARED)
        cls.key_sets = {parent: frozenset(getattr(cls.gate, name))
                        for name, parent in cls.KEY_SET_CONSTANTS.items()}

    def _accepts(self, payload):
        # Run the gate in process: True on a pass, False on a clean FAIL exit; anything else is an error.
        out, err = io.StringIO(), io.StringIO()
        with tempfile.TemporaryDirectory() as d:
            path = str(_write(d, payload))
            try:
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    self.gate.validate(path)
            except SystemExit as exc:
                self.assertEqual(exc.code, 1, err.getvalue())
                self.assertIn("FAIL", err.getvalue())
                return False
        self.assertIn("OK", out.getvalue())
        return True

    def _value(self, key):
        return copy.deepcopy(self.full[key])

    def test_key_set_constants_are_mapped(self):
        # Every key-set constant the gate defines is mapped to the level it governs, so a level the gate
        # starts to admit cannot escape the probe.
        found = {name for name, value in vars(self.gate).items()
                 if name.endswith("_KEYS") and isinstance(value, (set, frozenset))}
        self.assertEqual(found, set(self.KEY_SET_CONSTANTS))

    def test_full_fixture_covers_every_admitted_key(self):
        # The probe removes keys from a registry that declares every admitted key, and the gate accepts it.
        self.assertEqual(set(self.full), set(self.key_sets[""]))
        self.assertEqual({k for k, v in self.full.items() if isinstance(v, dict)},
                         {parent for parent in self.key_sets if parent})
        for parent, keys in self.key_sets.items():
            if parent:
                with self.subTest(parent=parent):
                    self.assertEqual(set(self.full[parent]), set(keys))
        self.assertTrue(self._accepts(self.full))

    def _derive_optional(self):
        optional = set()
        # Top level: the version-only registry omits every other admitted key and is accepted, so each of
        # them is optional somewhere; version is not, since no registry without it is accepted.
        self.assertTrue(self._accepts({"version": 1}))
        self.assertFalse(self._accepts({k: v for k, v in self._full_copy().items() if k != "version"}))
        optional.update(k for k in self.key_sets[""] if k != "version")
        # Nested: a key is optional when removing it from its object is accepted, in the full registry or
        # in a minimal registry that declares only that object plus the state_dir and staleness the
        # cross-field rules need.
        for parent, keys in self.key_sets.items():
            if not parent:
                continue
            for key in sorted(keys):
                obj = {k: v for k, v in self._value(parent).items() if k != key}
                in_full = {**self._full_copy(), parent: obj}
                minimal = {"version": 1, "state_dir": self.full["state_dir"], parent: copy.deepcopy(obj)}
                if parent != "staleness":
                    minimal["staleness"] = self._value("staleness")
                if self._accepts(in_full) or self._accepts(minimal):
                    optional.add("{}.{}".format(parent, key))
        return optional

    def _full_copy(self):
        return copy.deepcopy(self.full)

    def test_every_optional_key_is_classified(self):
        derived = self._derive_optional()
        recorded = set(OPTIONAL_KEY_CLASSIFICATION)
        self.assertEqual(derived, recorded, "unclassified optional key(s) {}; table entries the gate now "
                         "requires {}".format(sorted(derived - recorded), sorted(recorded - derived)))
        for key, (category, required_with, reason) in OPTIONAL_KEY_CLASSIFICATION.items():
            with self.subTest(key=key):
                self.assertIn(category, ("b", "conditional"))
                self.assertIn("aiqt_hooks.py:", reason)
                self.assertEqual(bool(required_with), category == "conditional")
                if "." in key:
                    self.assertEqual(category, "b")

    def test_category_matches_the_full_registry(self):
        # A category-b top-level key may be dropped from the full registry; a conditional one may not,
        # because the full registry declares the keys that require it.
        for key, (category, _required_with, _reason) in OPTIONAL_KEY_CLASSIFICATION.items():
            if "." in key:
                continue
            with self.subTest(key=key):
                dropped = {k: v for k, v in self._full_copy().items() if k != key}
                self.assertEqual(self._accepts(dropped), category == "b")

    def test_conditional_keys_are_required_exactly_with_their_readers(self):
        # For each conditional key and every other top-level key, a registry declaring that other key (plus
        # the remaining conditional keys, so their own rules stay inert) without the conditional key is
        # rejected exactly when the other key is recorded as requiring it, and accepted once it is added.
        conditional = [k for k, v in OPTIONAL_KEY_CLASSIFICATION.items() if v[0] == "conditional"]
        for key in conditional:
            required_with = set(OPTIONAL_KEY_CLASSIFICATION[key][1])
            for other in sorted(self.key_sets[""] - {"version", key}):
                payload = {"version": 1, other: self._value(other)}
                for c in conditional:
                    if c not in (key, other):
                        payload[c] = self._value(c)
                with self.subTest(key=key, declared=other):
                    self.assertEqual(self._accepts(payload), other not in required_with)
                    self.assertTrue(self._accepts({**payload, key: self._value(key)}))


# The barrier modes 0666, 0600 and 0644 in every octal spelling the config might give them: with any
# number of leading zeros, after 0o or 0O or not, with the regular-file type bits (100644) or not; and
# as rw-rw-rw-, rw------- and rw-r--r--. BARRIER_MODES gives them as numbers, for a symbolic mode.
BARRIER_MODE_TOKEN = re.compile(r"(?<![0-9A-Za-z])(?:0[oO])?(?:10)?0*(?:666|600|644)(?![0-9])"
                                r"|rw-rw-rw-|rw-------|rw-r--r--")
BARRIER_MODES = {0o666, 0o600, 0o644}
# A symbolic mode as chmod takes it: 1 or more clauses, joined by commas, each of 1 or more of u, g, o
# and a, then =, + or -, then the permissions that the clause sets, adds or takes away.
SYMBOLIC_MODE = re.compile(r"(?<![\w=+,-])[ugoa]+[=+-][rwxXst]*(?:,[ugoa]+[=+-][rwxXst]*)*(?![\w=+,-])")
# A sentence names the barrier when it holds "barrier" in any letter case, alone or inside a longer
# word or name such as `resume-barrier.json` or `orch_resume_barrier`.
BARRIER_WORD = re.compile(r"(?i)barrier")


def symbolic_modes(sentence):
    """The mode that each symbolic mode of sentence (SYMBOLIC_MODE) gives, in order: its clauses applied
    in turn to a mode whose 9 permission bits are all unknown, each = setting every bit of its classes,
    each + setting and each - clearing the bits that it names; None where a bit stays unknown, or where
    the mode holds X, s or t, which no mode of BARRIER_MODES holds."""
    bits = {"r": 4, "w": 2, "x": 1}
    shift = {"u": 6, "g": 3, "o": 0}
    modes = []
    for match in SYMBOLIC_MODE.finditer(sentence):
        known = {(cls, bit): None for cls in shift for bit in bits.values()}
        special = False
        for clause in match.group(0).split(","):
            who, op, perms = re.fullmatch(r"([ugoa]+)([=+-])(.*)", clause).groups()
            special = special or bool(set(perms) - set(bits))
            named = {bits[p] for p in perms if p in bits}
            for cls in ("ugo" if "a" in who else who):
                for bit in bits.values():
                    if op == "=":
                        known[cls, bit] = bit in named
                    elif bit in named:
                        known[cls, bit] = op == "+"
        if special or None in known.values():
            modes.append(None)
        else:
            modes.append(sum(bit << shift[cls] for (cls, bit), on in known.items() if on))
    return modes


def barrier_mode_sentences(text):
    """The sentences of text, split after each '.', '!' or '?' that whitespace follows, that name the
    barrier (BARRIER_WORD) or give a mode of BARRIER_MODES, in order: each sentence that holds
    BARRIER_WORD, whatever else it says, and each other sentence that holds a mode of
    BARRIER_MODE_TOKEN or a symbolic mode that gives one of BARRIER_MODES."""
    return [sentence for sentence in re.split(r"(?<=[.!?])\s+", text)
            if BARRIER_WORD.search(sentence)
            or BARRIER_MODE_TOKEN.search(sentence) or BARRIER_MODES & set(symbolic_modes(sentence))]


class ConfigDisclosure(unittest.TestCase):
    # The adoption config states every exit of the stop decision, including the loop bound
    # (`_ORCH_LOOP_BOUND` at aiqt_hooks.py:23063-23066) and the fail-open on an unsaved denial counter
    # (`_orch_record_denial` at aiqt_hooks.py:23590-23596).
    def test_stop_decision_exits_are_disclosed(self):
        text = " ".join(CONFIG_MD.read_text(encoding="utf-8").split())
        for phrase in ("the loop bound", "denial counter cannot be saved", "guard fails open instead"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_json_mode_record_is_stated_as_readable_but_not_declared(self):
        # The refreshed reader accepts a structured JSON mode record (`_ORCH_MODE_RECORD_KEYS` in the
        # vendored hook, read here from its source), so the config must not say that orch_ask_guard
        # cannot read the host's JSON file or that an upstream fix is still to come; it must say that
        # the hook can read the record and that the registry declares no mode record.
        tree = ast.parse(HOOK_PY.read_text(encoding="utf-8"))
        keys = [node.value for node in tree.body if isinstance(node, ast.Assign)
                and [getattr(t, "id", None) for t in node.targets] == ["_ORCH_MODE_RECORD_KEYS"]]
        self.assertEqual(len(keys), 1, "aiqt_hooks.py must assign _ORCH_MODE_RECORD_KEYS exactly once")
        self.assertEqual(set(ast.literal_eval(keys[0].args[0])), {"mode", "phase", "set_by", "set_at"})
        self.assertNotIn("mode", json.loads(REAL_REGISTRY.read_text(encoding="utf-8")),
                         "the committed registry declares a mode record, which the config says it does not")
        text = " ".join(CONFIG_MD.read_text(encoding="utf-8").split())
        for stale in ("which `orch_ask_guard` cannot read", "until the upstream fix is re-vendored",
                      "after an upstream fix lets a re-vendored `orch_ask_guard` read the JSON file"):
            with self.subTest(stale=stale):
                self.assertNotIn(stale, text)
        for phrase in ("The refreshed `orch_ask_guard` can read a JSON mode record of that form, an object "
                       "whose keys are `mode` and, optionally, `phase`, `set_by` and `set_at`",
                       "this repository's registry declares no `mode` record, so the hook never reads the "
                       "host's file"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_barrier_mode_residual_is_disclosed(self):
        # The vendored barrier writer replaces the barrier with a new file, so an audit does not keep
        # the barrier's mode (tools/test-orch-stage2-hooks.py,
        # test_resume_audit_rewrite_takes_a_new_file_mode_today); the config must say so. A default
        # ACL on the folder overrides the umask for a new file (the stage 2 run under a TMPDIR whose
        # default ACL has the mask r-x gave 0640), so the config must not give the umask rule alone.
        # Every sentence of the config that holds the word barrier (BARRIER_WORD), whatever its verb,
        # and every other sentence that gives 0666, 0600 or 0644 in a spelling of BARRIER_MODE_TOKEN or
        # as a symbolic mode that gives one of them (such as u=rw,go=r) (barrier_mode_sentences), must
        # be 1 of the 4 whole sentences below, in that order: the 3 that state the barrier mode, so the
        # config gives 0644 only for a folder without such an ACL, and the 1 that says that the resume
        # audit reads the registry, which names the barrier but states no barrier mode. Beyond this
        # check: a sentence that refers to the barrier without that word (by a pronoun or a synonym)
        # and gives none of those modes in those spellings, such as one that states the mode in
        # decimal (420) or by a symbolic mode that leaves a bit unknown.
        text = " ".join(CONFIG_MD.read_text(encoding="utf-8").split())
        phrases = ("each audit gives the barrier the mode of a new file in `state_dir`, not the mode of "
                   "the file it replaces: 0666 less the umask, or, where `state_dir` has a default ACL, "
                   "the mode that the ACL gives a new file",
                   "Without such an ACL, a barrier restricted to 0600 is 0644 after an audit under "
                   "umask 022",
                   "until a re-vendored hook keeps the mode, the permissions of `state_dir` and the "
                   "directories above it, not those of the barrier file, decide who can read it")
        for phrase in phrases:
            with self.subTest(phrase=phrase):
                self.assertEqual(text.count(phrase), 1)
        self.assertNotIn("the mode of a new file, 0666 less the umask, not the mode", text)
        sentences = [
            "`orch_resume_audit` reads the registry at every SessionStart and writes `resume-barrier.json` "
            "under `state_dir`, arming the barrier only when it finds divergence; while a barrier is armed, "
            "`orch_resume_barrier` surfaces a one-time warning on a mutation outside the record surfaces "
            "and blocks nothing.",
            "The refreshed hook writes the barrier to a new temporary file and replaces the old file "
            "with it, so " + phrases[0] + ".",
            phrases[1] + ", and so readable by every user who can reach `state_dir`.",
            "The writer, `_orch_barrier_write`, is the pack's and is not edited here; " + phrases[2] + "."]
        self.assertEqual(barrier_mode_sentences(text), sentences,
                         "a barrier mode stated outside the conditioned sentences")
        # The check refuses each of these added sentences: a stated barrier mode in each octal
        # spelling and each symbolic form, sentences with the words of a mode or of reading, a
        # sentence that names the barrier with none of those words, and sentences that hold barrier
        # only inside a longer word or name, with no mode.
        for added in ("A barrier is 0644 after every audit.", "A barrier is 644 after every audit.",
                      "A barrier is 0o644 after every audit.", "The barrier ends as rw-r--r--.",
                      "Every audit leaves the barrier readable by every user, whatever the ACL.",
                      "Its mode is 0600 again after an audit.",
                      "The barrier keeps the permissions it had.",
                      "The barrier is 00644 after every audit.", "An audit leaves 0O600 on it.",
                      "A barrier is 0o0644 after every audit.", "Its file is 100644 after every audit.",
                      "After every audit the barrier is u=rw,go=r.", "Every audit leaves it a=rw.",
                      "Every audit leaves it u=rw,go-rwx.", "Each audit gives the barrier o+r.",
                      "Every user reads the barrier after each audit.",
                      "Any process can be reading the barrier after an audit.",
                      "Every user is a reader of the barrier.", "The barrier is chmodded after an audit.",
                      "Any user can open the barrier after an audit.",
                      "`orch_resume_barrier` leaves the file world-readable.",
                      "Both barriers are world-readable after an audit.",
                      "A ResumeBarrier file is world-readable."):
            with self.subTest(added=added):
                self.assertEqual(len(barrier_mode_sentences(text + " " + added)), 5)

    def test_lease_liveness_states_the_non_empty_condition(self):
        # The lease makes scope live only when its file is non-empty as well as present and
        # fresh (aiqt_hooks.py:22632, st.st_size > 0).
        text = " ".join(CONFIG_MD.read_text(encoding="utf-8").split())
        self.assertIn("while the lease file is present, non-empty, and fresh", text)

    def test_claude_md_defers_the_orchestrator_hook_account_to_config(self):
        # .claude/CLAUDE.md must not claim that only 2 orchestrator hooks are armed, since the stop guard
        # also denies on NO_ENUMERATOR while the lease is live (config.md); it points there. The count in
        # the sentence is checked against the vendored hooks by HookCountDisclosure.
        text = " ".join(CLAUDE_MD.read_text(encoding="utf-8").split())
        self.assertNotRegex(text, r"arms two of the \d+ orchestrator hooks")
        self.assertRegex(text, re.escape("A minimal orchestration registry is declared; what each of the ")
                         + r"\d+" + re.escape(" orchestrator hooks does under it today, including the stop "
                                              "guard denial and the operator escape that releases it, is "
                                              "described in [`../.aiqt/config.md`](../.aiqt/config.md)."))


class HookCountDisclosure(unittest.TestCase):
    """The hook counts that .aiqt/config.md and .claude/CLAUDE.md state equal the hooks the vendored
    plugin registers. The counts are derived from the vendored files: every registration in hooks.json
    names its handler as the last argument, each handler is a key of the HANDLERS table in aiqt_hooks.py,
    and the orchestrator hooks are the registered handlers whose names begin with orch_. Each document
    sentence that states a count is anchored, its integers are read from the text, and each must equal
    the derived count, so a re-vendor that adds or removes a hook, or a document whose count moves, turns
    this red until the 2 documents and the hooks agree. The Bash handler count is the number of
    PreToolUse registrations whose matcher names Bash. The handlers that this project
    deliberately leaves out of hooks.json are named in UNWIRED; every other handler must stay
    registered, and WIRED pins each registration that stays, so a change to either tuple is a
    change to this gate and needs review.

    A sentence that states a count of hooks it lists by name is checked against its own list: each count
    must equal the number of names listed, no name may be listed twice, each name must be a registered
    handler, and a name counted as an orchestrator hook must begin with orch_. That the refresh added
    the hooks .aiqt/config.md lists is not checked here, since the hooks before the refresh are not in
    the tree.

    The clock hooks are the registered handlers whose names begin with clock_. The sentence of
    .aiqt/config.md that states their count must state that count, and must name each of them once."""

    # (document, anchored pattern, the derived count each group must equal)
    SENTENCES = (
        (CONFIG_MD, r"The plugin registers (\d+) hooks: (\d+) orchestrator hooks and (\d+) others\.",
         ("total", "orch", "other")),
        (CONFIG_MD, r"\d+ of the (\d+) orchestrator hooks deny on the presence of the registry alone",
         ("orch",)),
        (CONFIG_MD, r"got no decision from any of the (\d+) Bash handlers", ("bash",)),
        (CONFIG_MD, r"The (\d+) clock hooks refuse nothing", ("clock",)),
        (CLAUDE_MD, r"The plugin registers (\d+) hooks, (\d+) orchestrator hooks and (\d+) others \(",
         ("total", "orch", "other")),
        (CLAUDE_MD, r"what each of the (\d+) orchestrator hooks does under it today", ("orch",)),
    )
    ADDED = (r"The refresh to pack commit [0-9a-f]+ added (\d+) of them: (\d+) orchestrator hooks "
             r"\(([^)]*)\) and (\d+) others \(([^)]*)\)\.")
    REGISTRY_ALONE = r"(\d+) of the \d+ orchestrator hooks deny on the presence of the registry alone: ([^.]*)\."
    CLOCK = r"The (\d+) clock hooks refuse nothing: by the hook source, ([^;]*);"

    # Handlers that the vendored aiqt_hooks.py defines and this project deliberately leaves out of
    # hooks.json: git_discard (prsunc), by a maintainer decision that the 2026-12-10 note in
    # .aiqt/pin.toml records with the steps that restore it. Every other handler must stay
    # registered, with its event and matcher unchanged.
    UNWIRED = ("git_discard",)
    # (event, matcher, handler) of every registration that must stay, in hooks.json file order; a
    # registration with no matcher has None.
    WIRED = (
        ('PreToolUse', 'Read|Write|Edit|MultiEdit|NotebookEdit|Glob|Grep', 'absolute_paths'),
        ('PreToolUse', 'Bash', 'bash_absolute_paths'),
        ('PreToolUse', 'Bash', 'branch_root'),
        ('PreToolUse', 'Bash', 'commit_identity'),
        ('PreToolUse', 'Bash', 'commit_msg_subst'),
        ('PreToolUse', 'Bash', 'diff_source_pretool'),
        ('PreToolUse', 'Bash', 'gate_weakening'),
        ('PreToolUse', 'Write|Edit|MultiEdit|Bash', 'gensrc_guard'),
        ('PreToolUse', 'Bash', 'git_explicit_binding'),
        ('PreToolUse', 'Bash', 'git_stash_ref'),
        ('PreToolUse', 'Bash', 'inline_errexit'),
        ('PreToolUse', 'AskUserQuestion', 'orch_ask_guard'),
        ('PreToolUse', 'Write|Edit|MultiEdit|NotebookEdit|Bash', 'orch_resume_barrier'),
        ('PreToolUse', 'Bash', 'orch_truncation_guard'),
        ('PreToolUse', 'Bash', 'orch_untracked_wait_loop'),
        ('PreToolUse', 'ScheduleWakeup|CronCreate', 'orch_yield_tool'),
        ('PreToolUse', 'Bash', 'pgrep_self_match'),
        ('PreToolUse', 'Bash', 'protected_line'),
        ('PreToolUse', 'Bash', 'review_dispatch_pin'),
        ('PreToolUse', 'Bash', 'review_workdir_hold'),
        ('PreToolUse', 'Write|Edit|MultiEdit|Bash', 'secrets_shift_left'),
        ('PreToolUse', 'Write|Edit|MultiEdit', 'write_scope_guard'),
        ('PostToolUse', '.*', 'clock_inject_post'),
        ('PostToolUse', 'Bash|TaskOutput', 'orch_dispatch_ledger'),
        ('PostToolUse', '.*', 'orch_lease_heartbeat_post'),
        ('PostToolUseFailure', '.*', 'clock_inject_failure'),
        ('UserPromptSubmit', None, 'orch_prompt_stamp'),
        ('Stop', None, 'diff_wall_stop'),
        ('Stop', None, 'orch_lease_heartbeat_stop'),
        ('Stop', None, 'orch_stop_guard'),
        ('SessionStart', None, 'orch_resume_audit'),
        ('TeammateIdle', None, 'orch_teammate_idle'),
    )

    def _registered(self):
        """The handler name of every registration in the vendored hooks.json, in file order."""
        data = json.loads(REAL_HOOKS_JSON.read_text(encoding="utf-8"))
        names = []
        for groups in data["hooks"].values():
            for group in groups:
                for hook in group["hooks"]:
                    names.append(hook["args"][-1])
        return names

    def _handlers(self):
        """The keys of the HANDLERS table in the vendored aiqt_hooks.py, read from its source."""
        tree = ast.parse(HOOK_PY.read_text(encoding="utf-8"))
        tables = [node.value for node in tree.body if isinstance(node, ast.Assign)
                  and [getattr(t, "id", None) for t in node.targets] == ["HANDLERS"]]
        self.assertEqual(len(tables), 1, "aiqt_hooks.py must assign HANDLERS exactly once")
        self.assertIsInstance(tables[0], ast.Dict)
        return [ast.literal_eval(key) for key in tables[0].keys]

    def _counts(self):
        names = self._registered()
        orch = sum(1 for name in names if name.startswith("orch_"))
        data = json.loads(REAL_HOOKS_JSON.read_text(encoding="utf-8"))
        bash = sum(len(group["hooks"]) for group in data["hooks"].get("PreToolUse", [])
                   if "Bash" in group.get("matcher", "").split("|"))
        clock = sum(1 for name in names if name.startswith("clock_"))
        return {"total": len(names), "orch": orch, "other": len(names) - orch, "bash": bash,
                "clock": clock}

    def _config_text(self):
        return " ".join(CONFIG_MD.read_text(encoding="utf-8").split())

    def _listed(self, text):
        """The backquoted hook names in a list such as "`a`, `b` and `c`"."""
        return re.findall(r"`(\w+)`", text)

    def test_added_hooks_sentence_counts_the_hooks_it_lists(self):
        found = re.findall(self.ADDED, self._config_text())
        self.assertEqual(len(found), 1, "the anchored sentence must appear exactly once")
        total, orch_count, orch_list, other_count, other_list = found[0]
        orch_names, other_names = self._listed(orch_list), self._listed(other_list)
        registered = set(self._registered())
        handlers = set(self._handlers())
        self.assertEqual(int(orch_count), len(orch_names))
        self.assertEqual(int(other_count), len(other_names))
        self.assertEqual(int(total), len(orch_names) + len(other_names))
        self.assertEqual(len(set(orch_names + other_names)), len(orch_names + other_names))
        for name in orch_names + other_names:
            with self.subTest(hook=name):
                self.assertIn(name, registered)
                self.assertIn(name, handlers)
                self.assertEqual(name.startswith("orch_"), name in orch_names)

    def _registry_alone_problems(self, text):
        """Each way the registry-alone sentence of text fails to count the distinct registered
        orchestrator hooks it lists; empty when it counts them."""
        found = re.findall(self.REGISTRY_ALONE, text)
        if len(found) != 1:
            return ["the anchored sentence must appear exactly once, found {}".format(len(found))]
        count, listed = found[0]
        names = self._listed(listed)
        problems = []
        if int(count) != len(names):
            problems.append("count {} but {} names listed".format(count, len(names)))
        if len(set(names)) != len(names):
            problems.append("a hook is listed more than once: {}".format(names))
        registered = set(self._registered())
        for name in names:
            if name not in registered:
                problems.append("{} is not a registered handler".format(name))
            if not name.startswith("orch_"):
                problems.append("{} is not an orchestrator hook".format(name))
        return problems

    def test_registry_alone_sentence_counts_the_hooks_it_lists(self):
        self.assertEqual(self._registry_alone_problems(self._config_text()), [])

    def test_registry_alone_check_refuses_a_hook_listed_twice(self):
        # 1 hook listed twice must not count as 2 hooks.
        text = self._config_text()
        match = re.search(self.REGISTRY_ALONE, text)
        self.assertIsNotNone(match, "the anchored sentence is missing")
        twice = text[:match.start(2)] + "`orch_truncation_guard` and `orch_truncation_guard`" + text[match.end(2):]
        self.assertIn("a hook is listed more than once: ['orch_truncation_guard', 'orch_truncation_guard']",
                      self._registry_alone_problems(twice))

    def test_registry_alone_check_refuses_a_wrong_count(self):
        # A count 1 higher or 1 lower than the number of hooks listed must be refused.
        text = self._config_text()
        match = re.search(self.REGISTRY_ALONE, text)
        self.assertIsNotNone(match, "the anchored sentence is missing")
        listed = len(self._listed(match.group(2)))
        for count in (listed + 1, listed - 1):
            with self.subTest(count=count):
                wrong = text[:match.start(1)] + str(count) + text[match.end(1):]
                self.assertIn("count {} but {} names listed".format(count, listed),
                              self._registry_alone_problems(wrong))

    def test_registry_alone_check_refuses_a_name_that_is_not_a_registered_handler(self):
        # A listed name that no registration holds must be refused, although it begins with orch_ and
        # the count still equals the number of names listed.
        text = self._config_text()
        match = re.search(self.REGISTRY_ALONE, text)
        self.assertIsNotNone(match, "the anchored sentence is missing")
        names = self._listed(match.group(2))
        self.assertGreaterEqual(len(names), 1, "the anchored sentence lists no hook")
        unregistered = "orch_not_a_registered_hook"
        self.assertNotIn(unregistered, self._registered())
        listed = match.group(2).replace("`{}`".format(names[-1]), "`{}`".format(unregistered))
        changed = text[:match.start(2)] + listed + text[match.end(2):]
        self.assertEqual(self._registry_alone_problems(changed),
                         ["{} is not a registered handler".format(unregistered)])

    def test_registry_alone_check_refuses_clock_hooks_as_orchestrator_hooks(self):
        # The registered clock hooks listed in place of the orchestrator hooks must be refused, although
        # each is a registered handler and the count equals the number of names listed.
        text = self._config_text()
        match = re.search(self.REGISTRY_ALONE, text)
        self.assertIsNotNone(match, "the anchored sentence is missing")
        clocks = sorted(name for name in self._registered() if name.startswith("clock_"))
        self.assertGreaterEqual(len(clocks), 2, "listing the clock hooks needs 2 registered")
        listed = " and ".join("`{}`".format(name) for name in clocks)
        changed = (text[:match.start(1)] + str(len(clocks)) + text[match.end(1):match.start(2)] + listed
                   + text[match.end(2):])
        problems = self._registry_alone_problems(changed)
        for name in clocks:
            with self.subTest(hook=name):
                self.assertIn("{} is not an orchestrator hook".format(name), problems)

    def _clock_problems(self, text):
        """Each way the clock-hook sentence of text fails to state and name the registered clock hooks;
        empty when it states their count and names each once."""
        found = re.findall(self.CLOCK, text)
        if len(found) != 1:
            return ["the anchored sentence must appear exactly once, found {}".format(len(found))]
        count, listed = found[0]
        names = [name for name in self._listed(listed) if name.startswith("clock_")]
        clocks = sorted(name for name in self._registered() if name.startswith("clock_"))
        problems = []
        if int(count) != len(clocks):
            problems.append("count {} but {} clock hooks registered".format(count, len(clocks)))
        if int(count) != len(names):
            problems.append("count {} but {} names listed".format(count, len(names)))
        if sorted(names) != clocks:
            problems.append("names {} but registered {}".format(sorted(names), clocks))
        return problems

    def test_clock_sentence_counts_and_names_the_clock_hooks(self):
        self.assertEqual(self._clock_problems(self._config_text()), [])

    def test_clock_check_refuses_a_changed_count(self):
        # "The 2 clock hooks" changed to 3 must be refused, as must a count of 1, by each count check:
        # the count against the registered clock hooks and the count against the names listed.
        text = self._config_text()
        match = re.search(self.CLOCK, text)
        self.assertIsNotNone(match, "the anchored sentence is missing")
        registered = self._counts()["clock"]
        for wrong in (registered + 1, registered - 1):
            with self.subTest(count=wrong):
                changed = text[:match.start(1)] + str(wrong) + text[match.end(1):]
                self.assertIn("count {} but {} clock hooks registered".format(wrong, registered),
                              self._clock_problems(changed))
                self.assertIn("count {} but {} names listed".format(wrong, registered),
                              self._clock_problems(changed))

    def test_clock_check_refuses_a_clock_hook_named_twice(self):
        # 1 clock hook named twice must be refused, although the stated count and the number of
        # names listed both still equal the registered count.
        text = self._config_text()
        match = re.search(self.CLOCK, text)
        self.assertIsNotNone(match, "the anchored sentence is missing")
        clocks = sorted(name for name in self._registered() if name.startswith("clock_"))
        self.assertGreaterEqual(len(clocks), 2, "naming 1 clock hook twice needs 2 registered")
        twice = re.sub(r"`clock_\w+`", "`{}`".format(clocks[0]), match.group(2))
        self.assertEqual(self._listed(twice).count(clocks[0]), len(clocks))
        changed = text[:match.start(2)] + twice + text[match.end(2):]
        self.assertIn("names {} but registered {}".format([clocks[0]] * len(clocks), clocks),
                      self._clock_problems(changed))

    def test_each_registration_names_a_distinct_handler(self):
        names = self._registered()
        handlers = self._handlers()
        self.assertEqual(sorted(set(names)), sorted(names), "a handler is registered more than once")
        self.assertEqual(sorted(set(names) - set(handlers)), [], "a registration names no handler")
        self.assertEqual(sorted(set(handlers) - set(names)), sorted(self.UNWIRED),
                         "the unregistered handlers differ from UNWIRED")
        self.assertEqual(sum(1 for h in handlers if h.startswith("orch_")), self._counts()["orch"])

    def test_documents_state_the_registered_hook_counts(self):
        counts = self._counts()
        for path, pattern, keys in self.SENTENCES:
            with self.subTest(document=path.name, sentence=pattern):
                text = " ".join(path.read_text(encoding="utf-8").split())
                found = re.findall(pattern, text)
                self.assertEqual(len(found), 1, "the anchored sentence must appear exactly once")
                stated = found[0] if isinstance(found[0], tuple) else (found[0],)
                self.assertEqual({k: int(v) for k, v in zip(keys, stated)},
                                 {k: counts[k] for k in keys})

    def test_git_discard_is_unregistered_and_every_other_hook_stays(self):
        # Fails on the tree before this change (git_discard is registered, 33 rows), and fails
        # again if a re-vendor restores the git_discard entry or drops, moves or re-matches any
        # other hook.
        data = json.loads(REAL_HOOKS_JSON.read_text(encoding="utf-8"))
        rows = tuple((event, group.get("matcher"), hook["args"][-1])
                     for event, groups in data["hooks"].items() for group in groups
                     for hook in group["hooks"])
        self.assertNotIn("git_discard", [row[2] for row in rows])
        self.assertIn("git_discard", self._handlers(), "the handler itself stays vendored")
        self.assertEqual(rows, self.WIRED)


if __name__ == "__main__":
    unittest.main()
