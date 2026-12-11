#!/usr/bin/env python3
"""Behavioural change-carries-check for the stage-1 arming, in the orchestration adoption, of the recorder/audit hooks.

This suite proves that the stage-1 `.aiqt/orchestration.json` arming keys `record`, `lease`, and
`state_dir` actually change the installed hook's behaviour, and that the change adds no unbounded or
fail-closed path beyond the pre-existing bad-registry class. The fourth stage-1 key, `dispatch_tools`,
is NOT behaviourally load-bearing at its committed value `[]`: the recorder reads it as
`reg.get("dispatch_tools") if isinstance(..., list) else []` (aiqt_hooks.py:27060-27063), so declaring
`[]` is identical to omitting the key, and a background Bash or a TaskOutput is recorded regardless of
it. `dispatch_tools` only EXTENDS the dispatch set with extra tool names; the committed `[]` is declared
for honesty and explicitness, not because it flips any assertion here. It does so by
driving the REAL installed hook script directly: per case it builds a throwaway git repo and a
temporary stand-in store, writes a fixture registry into the repo, and invokes

    python3 -I <plugin>/hooks/scripts/aiqt_hooks.py <hook-action>

with a JSON stdin payload, then asserts the exit code, any stdout verdict JSON, and the state files
the hook wrote under the temporary store. It NEVER touches the real /opt/cleanlanguage/private store,
so it runs in CI.

Every armed-behaviour proof runs against BOTH the stage-1 fixture (behaviour PRESENT) and today's
two-key registry (behaviour ABSENT), so each behaviourally load-bearing arming key (`record`, `lease`,
`state_dir`) is shown load-bearing: a recorder that wrote unconditionally, or an audit that read an
undeclared surface, would flip the two-key assertion. That dual run is the change-carries-check.
(`dispatch_tools` is exempt from this contrast, per the note above: its committed `[]` is
behaviourally identical to omitting it, so a two-key contrast on it would prove nothing.)

Grounding: every hook-behaviour assertion below is read from
plugin/aiqt-guardrails-hooks/hooks/scripts/aiqt_hooks.py at source; the cited line numbers are in the
per-test comments. Dispatch-action names are the keys of the dispatch table
`HANDLERS = {` (aiqt_hooks.py:37584-37618), passed as the single argv (`main(sys.argv[1:])` at
aiqt_hooks.py:38363). The repo root is the git top level of
data["cwd"] (_orch_root -> _recovery_toplevel, aiqt_hooks.py:21723-21728, 10532), and scope goes live only
when the declared lease file is present, non-empty and fresh (_orch_scope_live, aiqt_hooks.py:22596-22656).
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
HOOK = REPO_ROOT / "plugin" / "aiqt-guardrails-hooks" / "hooks" / "scripts" / "aiqt_hooks.py"


def _sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _git(repo, *args, extra_env=None):
    env = dict(os.environ)
    if extra_env:
        env.update(extra_env)
    return subprocess.run(["git", "-C", str(repo), *args],
                          capture_output=True, text=True, env=env, check=True)


class HookHarness(unittest.TestCase):
    """A throwaway git repo plus a temporary stand-in store, torn down after each test."""

    def setUp(self):
        if not HOOK.exists():
            self.fail("installed hook not found: {}".format(HOOK))
        self._tmp = Path(tempfile.mkdtemp(prefix="orch-stage1-"))
        self.repo = self._tmp / "repo"
        self.store = self._tmp / "store"
        self.repo.mkdir()
        self.store.mkdir()
        # A hermetic git repo with exactly one commit, so `git rev-parse HEAD` resolves for the resume
        # audit's gate-marker probe and the default branch is a known value ("main").
        subprocess.run(["git", "init", "-b", "main", str(self.repo)],
                       capture_output=True, text=True, check=True)
        _git(self.repo, "-c", "user.email=t@example.invalid", "-c", "user.name=t",
             "commit", "--allow-empty", "-m", "init")

    def tearDown(self):
        # Restore any 0o555 dir written by the unwritable-state-dir case so rmtree can clean up.
        for dirpath, _dirs, _files in os.walk(self._tmp):
            try:
                os.chmod(dirpath, 0o755)
            except OSError:
                pass
        shutil.rmtree(self._tmp, ignore_errors=True)

    # --- registry fixtures ---------------------------------------------------------------------------
    def _p(self, *parts):
        return str(self.store.joinpath(*parts))

    def state_dir(self):
        return self.store / "orch-state"

    def stage1(self, **overrides):
        reg = {
            "version": 1,
            "companion_stores": [str(self.store)],
            "record": {
                "findings": self._p("open-findings.md"),
                "pending_decisions": self._p("pending-decisions.md"),
                "handoff": self._p("session-handoff.md"),
            },
            "lease": {"path": self._p("session-state.md"), "max_age_hours": 24},
            "state_dir": str(self.state_dir()),
            "dispatch_tools": [],
        }
        reg.update(overrides)
        return reg

    def two_key(self):
        return {"version": 1, "companion_stores": [str(self.store)]}

    # --- fixture builders ----------------------------------------------------------------------------
    def write_registry(self, obj):
        aiqt = self.repo / ".aiqt"
        aiqt.mkdir(exist_ok=True)
        path = aiqt / "orchestration.json"
        if isinstance(obj, str):
            path.write_text(obj, encoding="utf-8")
        else:
            path.write_text(json.dumps(obj), encoding="utf-8")

    def arm_lease(self, age_seconds=0):
        """Create a non-empty lease file; age_seconds>0 back-dates its mtime (a stale lease)."""
        lease = Path(self._p("session-state.md"))
        lease.write_text("held by the orchestrator\n", encoding="utf-8")
        if age_seconds:
            t = time.time() - age_seconds
            os.utime(lease, (t, t))
        return lease

    def write_record_files(self, handoff="", findings="", pending=""):
        Path(self._p("session-handoff.md")).write_text(handoff, encoding="utf-8")
        Path(self._p("open-findings.md")).write_text(findings, encoding="utf-8")
        Path(self._p("pending-decisions.md")).write_text(pending, encoding="utf-8")

    def seed_state(self, name, obj):
        sd = self.state_dir()
        sd.mkdir(parents=True, exist_ok=True)
        (sd / name).write_text(json.dumps(obj), encoding="utf-8")

    # --- invocation ----------------------------------------------------------------------------------
    def run_hook(self, action, payload):
        """Invoke `python3 -I aiqt_hooks.py <action>` with the JSON payload on stdin.

        HOME and XDG_STATE_HOME are pinned inside the throwaway tree, so an UNARMED (two-key) run whose
        state_dir falls back to the XDG default writes into the sandbox, never the developer's home; a
        stage-1 run's explicit state_dir (registry wins over XDG) still lands in <store>/orch-state.
        """
        payload = dict(payload)
        payload.setdefault("cwd", str(self.repo))
        env = dict(os.environ)
        env["HOME"] = str(self.store / "home")
        env["XDG_STATE_HOME"] = str(self.store / "xdg")
        result = subprocess.run(
            [sys.executable, "-I", str(HOOK), action],
            input=json.dumps(payload), capture_output=True, text=True, env=env,
        )
        return result

    def stdout_json(self, result):
        out = result.stdout.strip()
        if not out:
            return None
        return json.loads(out.splitlines()[0])

    def read_jsonl(self, name):
        path = self.state_dir() / name
        if not path.exists():
            return None
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def read_json(self, name):
        path = self.state_dir() / name
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def find_anywhere(self, name):
        return [str(p) for p in self.store.rglob(name)]

    def read_json_anywhere(self, name):
        # A bad or two-key registry declares no state_dir, so the hook falls back to the XDG default
        # (pinned inside the sandbox by run_hook); the artefact lands there, not in <store>/orch-state.
        matches = list(self.store.rglob(name))
        if not matches:
            return None
        return json.loads(matches[0].read_text(encoding="utf-8"))


# =====================================================================================================
# 1. orch_dispatch_ledger (PostToolUse recorder; aiqt_hooks.py:27030-27092)
# =====================================================================================================
class DispatchLedger(HookHarness):
    def test_background_bash_synthesized_id_wake_false(self):
        # A background Bash with no observed task id gets a synthesized "disp-" id and wake=False, so it
        # can never be counted as a live task (aiqt_hooks.py:27062-27079).
        self.write_registry(self.stage1())
        self.arm_lease()
        r = self.run_hook("orch_dispatch_ledger", {
            "tool_name": "Bash",
            "tool_input": {"run_in_background": True, "command": "sleep 1"},
            "tool_response": {},
        })
        self.assertEqual(r.returncode, 0, r.stderr)
        rows = self.read_jsonl("dispatch-ledger.jsonl")
        self.assertIsNotNone(rows, "stage-1 must record a launch row")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["event"], "launch")
        self.assertFalse(rows[0]["wake"])
        self.assertTrue(rows[0]["task_id"].startswith("disp-"))

    def test_background_bash_observed_id_wake_true(self):
        # A REAL observed task id (tool_response.task_id) records wake=True (aiqt_hooks.py:27067-27079).
        self.write_registry(self.stage1())
        self.arm_lease()
        r = self.run_hook("orch_dispatch_ledger", {
            "tool_name": "Bash",
            "tool_input": {"run_in_background": True, "command": "sleep 1"},
            "tool_response": {"task_id": "task-abc"},
        })
        self.assertEqual(r.returncode, 0, r.stderr)
        rows = self.read_jsonl("dispatch-ledger.jsonl")
        self.assertEqual(rows[0], {**rows[0], "event": "launch", "task_id": "task-abc", "wake": True})

    def test_taskoutput_with_id_completes(self):
        # TaskOutput carrying a task id appends a complete row, wake=True (aiqt_hooks.py:27047-27050).
        self.write_registry(self.stage1())
        self.arm_lease()
        r = self.run_hook("orch_dispatch_ledger", {
            "tool_name": "TaskOutput", "tool_input": {"task_id": "task-abc"}, "tool_response": {},
        })
        self.assertEqual(r.returncode, 0, r.stderr)
        rows = self.read_jsonl("dispatch-ledger.jsonl")
        self.assertEqual(rows[0]["event"], "complete")
        self.assertEqual(rows[0]["task_id"], "task-abc")
        self.assertTrue(rows[0]["wake"])

    def test_two_key_registry_writes_nothing(self):
        # LOAD-BEARING contrast: with the two-key registry scope is never live (no lease, no mode), so
        # the recorder returns _allow() and writes NO ledger anywhere (aiqt_hooks.py:27040-27042).
        self.write_registry(self.two_key())
        self.arm_lease()  # a lease file exists but the registry declares none, so scope stays inert
        r = self.run_hook("orch_dispatch_ledger", {
            "tool_name": "Bash",
            "tool_input": {"run_in_background": True, "command": "sleep 1"},
            "tool_response": {},
        })
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.find_anywhere("dispatch-ledger.jsonl"), [],
                         "the two-key registry must record nothing")


# =====================================================================================================
# 2. TaskOutput with no id -> unbound systemMessage, no row (aiqt_hooks.py:27056-27058)
# =====================================================================================================
class TaskOutputNoId(HookHarness):
    def test_unbound_taskoutput(self):
        self.write_registry(self.stage1())
        self.arm_lease()
        r = self.run_hook("orch_dispatch_ledger", {
            "tool_name": "TaskOutput", "tool_input": {}, "tool_response": {},
        })
        self.assertEqual(r.returncode, 0, r.stderr)
        out = self.stdout_json(r)
        self.assertIn("UNBOUND", out["systemMessage"])
        self.assertIsNone(self.read_jsonl("dispatch-ledger.jsonl"), "an unbound read records no row")


# =====================================================================================================
# 3. orch_prompt_stamp (UserPromptSubmit recorder; aiqt_hooks.py:32509-32576)
# =====================================================================================================
class PromptStamp(HookHarness):
    def test_human_prompt_stamps_and_zeroes_counters(self):
        # A genuine human prompt stamps last_human_input_utc and zeroes both denial counters
        # (aiqt_hooks.py:32530-32545). LOAD-BEARING: the turn-state is SEEDED with NONZERO stop/schedule
        # denial counters first, so a broken implementation that dropped the reset (preserving the seeded
        # values) would fail these assertions instead of passing on a fresh (absent-key => 0) turn-state.
        # The prompt is not a seeded wake digest, so it is genuine human input, not timer-originated.
        self.write_registry(self.stage1())
        self.arm_lease()
        self.seed_state("turn-state.json", {"stop_denials": 5, "schedule_denials": 7})
        r = self.run_hook("orch_prompt_stamp", {"prompt": "please continue the work"})
        self.assertEqual(r.returncode, 0, r.stderr)
        ts = self.read_json("turn-state.json")
        self.assertIsNotNone(ts, "stage-1 must write turn-state.json")
        self.assertIn("last_human_input_utc", ts)
        self.assertEqual(ts["stop_denials"], 0, "a human prompt must zero a seeded nonzero stop counter")
        self.assertEqual(ts["schedule_denials"], 0,
                         "a human prompt must zero a seeded nonzero schedule counter")

    def test_timer_originated_prompt(self):
        # A prompt whose digest is a seeded wake digest is classified TIMER-ORIGINATED, injects the
        # measured gap, and consumes exactly one digest without resetting the counters
        # (`timer_originated` at aiqt_hooks.py:32528, `wd.remove(digest)` at 32552-32576).
        self.write_registry(self.stage1())
        self.arm_lease()
        prompt = "scheduled wake: recheck ci-7"
        earlier = (_now() - timedelta(minutes=12)).isoformat()
        self.seed_state("turn-state.json", {
            "wake_digests": [_sha256_hex(prompt)],
            "last_human_input_utc": earlier,
            "stop_denials": 1, "schedule_denials": 2,
        })
        r = self.run_hook("orch_prompt_stamp", {"prompt": prompt})
        self.assertEqual(r.returncode, 0, r.stderr)
        out = self.stdout_json(r)
        ctx = out["hookSpecificOutput"]["additionalContext"]
        self.assertIn("TIMER-ORIGINATED", ctx)
        self.assertIn("minutes", ctx)
        ts = self.read_json("turn-state.json")
        self.assertEqual(ts["wake_digests"], [], "the matched wake digest is consumed")
        self.assertEqual(ts["last_human_input_utc"], earlier, "a timer wake never restamps human input")
        self.assertEqual(ts["stop_denials"], 1, "a timer wake never resets the loop counters")

    def test_two_key_registry_writes_nothing(self):
        # LOAD-BEARING contrast: two-key scope is inert, so no turn-state is written anywhere
        # (`_orch_scope_live` at aiqt_hooks.py:32519-32521).
        self.write_registry(self.two_key())
        self.arm_lease()
        r = self.run_hook("orch_prompt_stamp", {"prompt": "please continue"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.find_anywhere("turn-state.json"), [],
                         "the two-key registry must stamp nothing")


# =====================================================================================================
# 4. orch_resume_audit (SessionStart, warn-only; aiqt_hooks.py:33270-33354)
# =====================================================================================================
class ResumeAudit(HookHarness):
    def test_wrong_branch_handoff_arms_barrier(self):
        # A handoff naming a branch other than HEAD is a divergence finding; the audit warns and arms
        # the resume barrier active:true (`_head_branch` at aiqt_hooks.py:32769-32774,
        # `_orch_barrier_write` at 33324-33338).
        self.write_registry(self.stage1())
        self.arm_lease()
        self.write_record_files(handoff="Branch: some-other-branch\n")
        r = self.run_hook("orch_resume_audit", {})
        self.assertEqual(r.returncode, 0, r.stderr)
        out = self.stdout_json(r)
        self.assertIn("resume audit", out["systemMessage"])
        self.assertIn("some-other-branch", out["systemMessage"])
        barrier = self.read_json("resume-barrier.json")
        self.assertTrue(barrier["active"])

    def test_stale_gate_marker_arms_barrier(self):
        # A handoff gate marker citing a commit that is not HEAD is a divergence finding
        # (`sha.startswith(m.group(1))` at aiqt_hooks.py:32775-32786).
        self.write_registry(self.stage1())
        self.arm_lease()
        self.write_record_files(handoff="Gate: green @ deadbeef1234\n")
        r = self.run_hook("orch_resume_audit", {})
        self.assertEqual(r.returncode, 0, r.stderr)
        out = self.stdout_json(r)
        self.assertIn("gate marker", out["systemMessage"])
        self.assertTrue(self.read_json("resume-barrier.json")["active"])

    def test_clean_audit_clears_barrier(self):
        # With readable record surfaces, a fresh lease, and no divergence markers, the audit is clean:
        # a silent allow and resume-barrier.json active:false (aiqt_hooks.py:33324, 33354).
        # LOAD-BEARING: an ACTIVE barrier is SEEDED first (shape grounded at aiqt_hooks.py:33324-33325),
        # so this proves the clean audit CLEARS an existing barrier (overwrites active:true -> false),
        # not merely that a fresh barrier initializes inactive. orch_resume_audit writes the barrier with
        # "active": bool(findings) unconditionally (it replaces the file through _orch_barrier_write,
        # aiqt_hooks.py:33324-33325), so a no-findings
        # audit overwrites the seed; removing that clear-write breaks this test.
        self.write_registry(self.stage1())
        self.arm_lease()
        self.write_record_files(handoff="Session handoff, no markers here.\n")
        self.seed_state("resume-barrier.json", {
            "active": True, "findings": ["seeded"], "ts": _now().isoformat(), "warned": False,
        })
        self.assertTrue(self.read_json("resume-barrier.json")["active"],
                        "precondition: an active barrier is seeded before the clean audit")
        r = self.run_hook("orch_resume_audit", {})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "", "a clean audit is a silent allow")
        self.assertFalse(self.read_json("resume-barrier.json")["active"],
                         "a clean audit clears the seeded active barrier")

    def test_two_key_registry_finds_no_divergence(self):
        # LOAD-BEARING contrast: the same wrong-branch handoff file is on disk, but the two-key registry
        # declares no record surface, so the audit reads nothing and stays clean
        # (`_orch_record_block` at aiqt_hooks.py:32752 and `_orch_record_block(reg)[0]` at 32833)
        # -- proving record.handoff is what makes the finding possible.
        self.write_registry(self.two_key())
        self.arm_lease()
        self.write_record_files(handoff="Branch: some-other-branch\n")
        r = self.run_hook("orch_resume_audit", {})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "")
        # The two-key registry declares no state_dir, so the barrier lands at the XDG default.
        self.assertFalse(self.read_json_anywhere("resume-barrier.json")["active"])


# =====================================================================================================
# 5. orch_resume_barrier (PreToolUse, warn-first BAKE posture; aiqt_hooks.py:33527-33619)
# =====================================================================================================
class ResumeBarrier(HookHarness):
    def _arm_barrier(self, warned=False):
        self.seed_state("resume-barrier.json", {
            "active": True, "warned": warned, "findings": ["a divergence"], "ts": _now().isoformat(),
        })

    def test_first_out_of_allowlist_write_warns_once(self):
        # An active barrier surfaces the first mutation outside the allowlist exactly once, flipping
        # warned:true (`barrier["warned"] = True` at aiqt_hooks.py:33608-33619).
        self.write_registry(self.stage1())
        self._arm_barrier(warned=False)
        r = self.run_hook("orch_resume_barrier", {
            "tool_name": "Write", "tool_input": {"file_path": self._p("some", "unrelated.py")},
        })
        self.assertEqual(r.returncode, 0, r.stderr)
        out = self.stdout_json(r)
        self.assertIn("resume barrier", out["systemMessage"])
        self.assertTrue(self.read_json("resume-barrier.json")["warned"])

    def test_second_write_is_silent(self):
        # Once warned, further out-of-allowlist writes are silent: surface once per arming, never a nag
        # wall (`barrier.get("warned")` at aiqt_hooks.py:33608-33609).
        self.write_registry(self.stage1())
        self._arm_barrier(warned=True)
        r = self.run_hook("orch_resume_barrier", {
            "tool_name": "Write", "tool_input": {"file_path": self._p("some", "unrelated.py")},
        })
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "")

    def test_write_to_record_surface_is_silent(self):
        # The record surfaces stay writable, so the only exit (correcting the record) is never obstructed
        # (`allow_prefixes` at aiqt_hooks.py:33580-33592).
        self.write_registry(self.stage1())
        self._arm_barrier(warned=False)
        self.write_record_files()
        r = self.run_hook("orch_resume_barrier", {
            "tool_name": "Write", "tool_input": {"file_path": self._p("open-findings.md")},
        })
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "", "a write to a record surface passes silently")

    def test_write_to_state_dir_is_silent(self):
        self.write_registry(self.stage1())
        self._arm_barrier(warned=False)
        r = self.run_hook("orch_resume_barrier", {
            "tool_name": "Write", "tool_input": {"file_path": str(self.state_dir() / "scratch.json")},
        })
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "")

    def test_write_to_registry_file_is_silent(self):
        self.write_registry(self.stage1())
        self._arm_barrier(warned=False)
        r = self.run_hook("orch_resume_barrier", {
            "tool_name": "Write",
            "tool_input": {"file_path": str(self.repo / ".aiqt" / "orchestration.json")},
        })
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "")

    def test_record_key_is_load_bearing_for_allowlist(self):
        # LOAD-BEARING contrast: drop only the `record` key (keeping state_dir so the barrier is found).
        # The same write to the former findings surface is now OUTSIDE the allowlist and warns, proving
        # the record key is what keeps the record surfaces writable under the barrier.
        reg = self.stage1()
        findings_path = reg["record"]["findings"]
        del reg["record"]
        self.write_registry(reg)
        self._arm_barrier(warned=False)
        r = self.run_hook("orch_resume_barrier", {
            "tool_name": "Write", "tool_input": {"file_path": findings_path},
        })
        self.assertEqual(r.returncode, 0, r.stderr)
        out = self.stdout_json(r)
        self.assertIsNotNone(out, "without the record key the findings surface is no longer exempt")
        self.assertIn("resume barrier", out["systemMessage"])


# =====================================================================================================
# 6. Adversarial: a corrupted (truncated-JSON) registry -> the bad-registry class (unchanged by stage 1)
# =====================================================================================================
class CorruptedRegistry(HookHarness):
    TRUNCATED = '{ "version": 1, "record": { "findings":'

    def test_dispatch_ledger_silent_allow(self):
        # status != "ok" -> _allow(); no row (aiqt_hooks.py:27038-27039).
        self.write_registry(self.TRUNCATED)
        self.arm_lease()
        r = self.run_hook("orch_dispatch_ledger", {
            "tool_name": "Bash", "tool_input": {"run_in_background": True}, "tool_response": {},
        })
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "")
        self.assertEqual(self.find_anywhere("dispatch-ledger.jsonl"), [])

    def test_prompt_stamp_silent_allow(self):
        # status != "ok" -> _allow() (aiqt_hooks.py:32517-32518).
        self.write_registry(self.TRUNCATED)
        self.arm_lease()
        r = self.run_hook("orch_prompt_stamp", {"prompt": "hello"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "")
        self.assertEqual(self.find_anywhere("turn-state.json"), [])

    def test_resume_audit_warns_naming_the_registry(self):
        # status == "bad" -> a warn naming the unreadable registry and barrier active:true
        # (`_orch_resume_audit_findings` at aiqt_hooks.py:33316-33338).
        self.write_registry(self.TRUNCATED)
        r = self.run_hook("orch_resume_audit", {})
        self.assertEqual(r.returncode, 0, r.stderr)
        out = self.stdout_json(r)
        self.assertIn("registry could not be read", out["systemMessage"])
        # A bad registry declares no state_dir, so the barrier lands at the XDG default.
        self.assertTrue(self.read_json_anywhere("resume-barrier.json")["active"])

    def test_resume_barrier_allows(self):
        # status != "ok" -> _allow(), even with an ACTIVE barrier present (aiqt_hooks.py:33562-33564).
        # LOAD-BEARING: on a BAD registry _orch_state_dir_for_root falls back to
        # the XDG default (aiqt_hooks.py:22153-22154 -> _state_dir_from_registry(root, None)), NOT the
        # registry-declared state_dir, so orch_resume_barrier reads its barrier from the XDG default. We
        # ARM the barrier THERE by running orch_resume_audit first, which on a bad registry writes an
        # active barrier to that XDG default (proven by test_resume_audit_warns_naming_the_registry). The
        # real code takes the `status != "ok"` early-return and allows WITHOUT reading the barrier; a
        # mutant that DELETES that early-return would fall through, read this active barrier, and reach the
        # record-allowlist build where `reg` is the bad-registry detail STRING
        # (`reg.get("record")` at aiqt_hooks.py:33581), changing the observed result (a fail-closed
        # exit 2, not this clean exit-0 allow). The previous version seeded into the DECLARED state_dir,
        # where the fall-through never looks, so the barrier was absent on both paths and the mutant
        # survived.
        self.write_registry(self.TRUNCATED)
        self.run_hook("orch_resume_audit", {})  # arms an active barrier at the XDG default (bad registry)
        self.assertTrue(self.read_json_anywhere("resume-barrier.json")["active"],
                        "precondition: an active barrier is armed at the XDG default the handler reads")
        r = self.run_hook("orch_resume_barrier", {
            "tool_name": "Write", "tool_input": {"file_path": self._p("x.py")},
        })
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "")

    def test_stop_guard_fails_open_warn(self):
        # DURABLE PIN of the fail-OPEN posture, `_stop_warn` at aiqt_hooks.py:23572-23576, not
        # fail-closed: a bad registry warns (exit 0) and blocks NOTHING at the Stop boundary.
        self.write_registry(self.TRUNCATED)
        r = self.run_hook("orch_stop_guard", {})
        self.assertEqual(r.returncode, 0, r.stderr)
        out = self.stdout_json(r)
        self.assertIn("registry could not be read", out["systemMessage"])
        self.assertIn("fails open", out["systemMessage"])

    def test_yield_tool_fails_closed_deny(self):
        # PIN of the PRE-EXISTING fail-closed class (unchanged by stage 1): a bad registry denies a
        # scheduling call. A PreToolUse deny is exit 0 with permissionDecision "deny"
        # (`status != "ok"` at aiqt_hooks.py:23676-23683, `_deny` at :396-403).
        self.write_registry(self.TRUNCATED)
        r = self.run_hook("orch_yield_tool", {
            "tool_name": "ScheduleWakeup", "tool_input": {},
        })
        self.assertEqual(r.returncode, 0, r.stderr)
        out = self.stdout_json(r)
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")


# =====================================================================================================
# 7. Missing / unwritable state_dir (_orch_append_jsonl, aiqt_hooks.py:22161 and 27084-27086)
# =====================================================================================================
class StateDirIO(HookHarness):
    def test_missing_state_dir_is_created_on_demand(self):
        # The recorders makedirs the state dir on demand and the row lands (aiqt_hooks.py:22161).
        self.write_registry(self.stage1())
        self.arm_lease()
        self.assertFalse(self.state_dir().exists(), "precondition: state_dir does not yet exist")
        r = self.run_hook("orch_dispatch_ledger", {
            "tool_name": "Bash", "tool_input": {"run_in_background": True}, "tool_response": {},
        })
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIsNotNone(self.read_jsonl("dispatch-ledger.jsonl"))

    @unittest.skipIf(os.geteuid() == 0, "root bypasses directory write permissions")
    def test_unwritable_state_dir_surfaces_failed_write(self):
        # An unwritable state dir makes the ledger append fail; it surfaces a non-blocking systemMessage
        # and never denies (`_allow_note` at aiqt_hooks.py:27084-27086). The prompt stamp likewise
        # exits 0.
        self.write_registry(self.stage1())
        self.arm_lease()
        sd = self.state_dir()
        sd.mkdir(parents=True)
        os.chmod(sd, 0o555)
        try:
            r = self.run_hook("orch_dispatch_ledger", {
                "tool_name": "Bash", "tool_input": {"run_in_background": True}, "tool_response": {},
            })
            self.assertEqual(r.returncode, 0, r.stderr)
            out = self.stdout_json(r)
            self.assertIn("write failed", out["systemMessage"])
            r2 = self.run_hook("orch_prompt_stamp", {"prompt": "hello"})
            self.assertEqual(r2.returncode, 0, r2.stderr)
        finally:
            os.chmod(sd, 0o755)


# =====================================================================================================
# 8. Stale lease (`_orch_lease_age_class` at aiqt_hooks.py:22619-22630,
#    `age_class == "stale"` at 32808-32809)
# =====================================================================================================
class StaleLease(HookHarness):
    def test_recorders_noop_under_stale_lease(self):
        # A lease older than max_age_hours is not fresh, so scope is not live and the recorders write
        # nothing (aiqt_hooks.py:22630-22632).
        self.write_registry(self.stage1())
        self.arm_lease(age_seconds=2 * 24 * 3600)  # two days old, past the 24h horizon
        r = self.run_hook("orch_dispatch_ledger", {
            "tool_name": "Bash", "tool_input": {"run_in_background": True}, "tool_response": {},
        })
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.find_anywhere("dispatch-ledger.jsonl"), [])

    def test_audit_reports_stale_lease(self):
        # The resume audit surfaces the staleness as a warn-only finding
        # (`age_class == "stale"` at aiqt_hooks.py:32808-32809).
        self.write_registry(self.stage1())
        self.arm_lease(age_seconds=2 * 24 * 3600)
        self.write_record_files(handoff="no markers\n")
        r = self.run_hook("orch_resume_audit", {})
        self.assertEqual(r.returncode, 0, r.stderr)
        out = self.stdout_json(r)
        self.assertIn("stale", out["systemMessage"])
        self.assertTrue(self.read_json("resume-barrier.json")["active"])


# =====================================================================================================
# 9. Stop-family surface: stage-1 fixture, live lease, NO operator sentinel
#    (`ctx["enum_status"]` at aiqt_hooks.py:23067-23100, `decide_yield` at 23061-23100,
#    `_orch_record_forced_exit` at 23535-23559)
# =====================================================================================================
class StopFamilySurface(HookHarness):
    def test_stop_denies_with_no_enumerator(self):
        # With scope live and no enumerator declared, a turn-end Stop is DENIED once (exit 2) with the
        # NO_ENUMERATOR reason (aiqt_hooks.py:22820-22825, `ctx["enum_status"]` at 23067 and
        # 23095-23100 (`cntdef: the backlog is not enumerable`), `verdict == "DENY"` at 23590-23601).
        self.write_registry(self.stage1())
        self.arm_lease()
        r = self.run_hook("orch_stop_guard", {})
        self.assertEqual(r.returncode, 2, "a live-lease no-enumerator Stop denies (exit 2)")
        self.assertIn("NO_ENUMERATOR", r.stderr)

    def test_followup_stop_releases_with_forced_exit_row(self):
        # The follow-up Stop carrying stop_hook_active:true releases as ALLOW_WITH_FINDINGS (exit 0) and
        # appends a forced-exit row (aiqt_hooks.py:23063-23066, 23602-23609, 23535-23554).
        self.write_registry(self.stage1())
        self.arm_lease()
        r = self.run_hook("orch_stop_guard", {"stop_hook_active": True})
        self.assertEqual(r.returncode, 0, r.stderr)
        out = self.stdout_json(r)
        self.assertIn("loop bound", out["systemMessage"])
        rows = self.read_jsonl("forced-exit.jsonl")
        self.assertIsNotNone(rows, "a forced release past an unenumerable backlog is recorded")
        self.assertEqual(rows[0]["event"], "Stop")

    def test_self_owned_sentinel_is_ignored_and_spoof_recorded(self):
        # A sentinel owned by the hook's OWN euid is not the operator's; it is ignored (the Stop still
        # denies) and recorded as a spoof (`os.geteuid()` at aiqt_hooks.py:22736-22737,
        # `_orch_record_escape_spoof` at 23500-23514).
        #
        # NOTE: the sentinel HONOUR leg (a sentinel owned by a DIFFERENT uid opening the clean-ALLOW
        # channel, `if ctx["escape"]` at aiqt_hooks.py:23061-23062) needs a second uid to create a
        # foreign-owned file and cannot run in single-uid CI; it is verified at arming on the host with
        # the root-owned sentinel.
        self.write_registry(self.stage1())
        self.arm_lease()
        sd = self.state_dir()
        sd.mkdir(parents=True, exist_ok=True)
        sentinel = sd / "ESCAPE-ALLOW-YIELD"
        sentinel.write_text("", encoding="utf-8")
        os.chmod(sentinel, 0o644)
        self.assertEqual(os.stat(sentinel).st_uid, os.geteuid(), "precondition: self-owned sentinel")
        r = self.run_hook("orch_stop_guard", {})
        self.assertEqual(r.returncode, 2, "a self-owned sentinel does not open the escape channel")
        spoof = self.read_json("escape-spoof.json")
        self.assertIsNotNone(spoof, "an ignored sentinel is spoof-recorded")
        self.assertIn("uid", (spoof.get("detail") or ""))


# =====================================================================================================
# 10. Citations of a whole hook function in the tools files
# =====================================================================================================
class WholeFunctionCitations(unittest.TestCase):
    """A line range A-B in a tools/*.py file whose B is the last line of a top-level function of the
    vendored hook, and whose A is any line from that function's def line to the first line of its body
    after any docstring (the def line, a line of the signature or the docstring, or the body's first
    line), is a whole-function citation, whatever words stand around it. WHOLE holds, for each
    tools file and hook function, how many such ranges the file holds. The case counts, in each tools
    file, the A-B tokens that are such a range of a hook function, with any of the first lines above,
    and compares the counts with WHOLE. A re-pin that moves or lengthens a cited function lowers its
    count, and a new whole-function citation raises one, so either fails here until the citations and
    WHOLE follow. The case first checks each rule of the count on the fixtures of RANGE_FORMS. Only a
    range written A-B with a hyphen is read; a range that covers part of a function, a range over more
    than 1 whole function (such as A, the def line of 1 function, to B, the last line of a later one), a
    single line and a nested function are not checked."""

    WHOLE = {
        ("check-orchestration-registry.py", "_orch_path"): 2,
        ("check-orchestration-registry.py", "_orch_root"): 1,
        ("check-orchestration-registry.py", "_orch_scope_live"): 1,
        ("check-orchestration-registry.py", "_schema_staleness"): 6,
        ("check-orchestration-registry.py", "_state_dir_from_registry"): 2,
        ("check-orchestration-registry.py", "_v_finite_pos"): 3,
        ("orch-enumerate-backlog.py", "_orch_enumerate"): 1,
        ("orch-enumerate-backlog.py", "_orch_parse_utc"): 1,
        ("orch-enumerate-backlog.py", "validate_enumeration"): 1,
        ("orch_doctor.py", "_orch_barrier_write"): 1,
        ("orch_doctor.py", "_orch_build_ctx"): 2,
        ("orch_doctor.py", "_orch_checkpoint_union"): 1,
        ("orch_doctor.py", "_orch_enumerate"): 4,
        ("orch_doctor.py", "_orch_path"): 1,
        ("orch_doctor.py", "_orch_register_wake"): 3,
        ("orch_doctor.py", "_orch_resume_probes"): 2,
        ("orch_doctor.py", "_orch_root"): 2,
        ("orch_doctor.py", "_orch_save_turn_state"): 2,
        ("orch_doctor.py", "_orch_scope_live"): 2,
        ("orch_doctor.py", "_orch_state_dir_for_root"): 2,
        ("orch_doctor.py", "_orch_stop_family"): 1,
        ("orch_doctor.py", "_orch_write_json_at"): 1,
        ("orch_doctor.py", "_orch_write_json_atomic"): 1,
        ("orch_doctor.py", "orch_resume_audit"): 2,
        ("orch_doctor.py", "orch_yield_tool"): 1,
        ("test-no-qa-labels.py", "_orch_attestation_refs"): 1,
        ("test-no-qa-labels.py", "_orch_checkpoint_union"): 1,
        ("test-no-qa-labels.py", "_orch_escape_active"): 1,
        ("test-no-qa-labels.py", "_orch_record_escape_spoof"): 1,
        ("test-no-qa-labels.py", "_orch_scope_live"): 1,
        ("test-no-qa-labels.py", "_schema_staleness"): 1,
        ("test-no-qa-labels.py", "orch_ask_guard"): 1,
        ("test-no-qa-labels.py", "orch_teammate_idle"): 1,
        ("test-no-qa-labels.py", "orch_yield_tool"): 1,
        ("test-orch-enumerate-backlog.py", "_orch_enumerate"): 1,
        ("test-orch-enumerate-backlog.py", "classify_backlog"): 1,
        ("test-orch-enumerate-backlog.py", "validate_enumeration"): 2,
        ("test-orch-migrate-todo.py", "validate_enumeration"): 1,
        ("test-orch-stage1-hooks.py", "_deny"): 1,
        ("test-orch-stage1-hooks.py", "_orch_record_forced_exit"): 1,
        ("test-orch-stage1-hooks.py", "_orch_root"): 1,
        ("test-orch-stage1-hooks.py", "_orch_scope_live"): 1,
        ("test-orch-stage1-hooks.py", "_orch_state_dir_for_root"): 1,
        ("test-orch-stage1-hooks.py", "orch_dispatch_ledger"): 1,
        ("test-orch-stage1-hooks.py", "orch_prompt_stamp"): 1,
        ("test-orch-stage1-hooks.py", "orch_resume_audit"): 1,
        ("test-orch-stage1-hooks.py", "orch_resume_barrier"): 1,
        ("test-orch-stage2-hooks.py", "_child_status_refusal"): 1,
        ("test-orch-stage2-hooks.py", "_orch_attestation_refs"): 1,
        ("test-orch-stage2-hooks.py", "_orch_barrier_write"): 1,
        ("test-orch-stage2-hooks.py", "_orch_chained_rows"): 1,
        ("test-orch-stage2-hooks.py", "_orch_checkpoint_union"): 1,
        ("test-orch-stage2-hooks.py", "_orch_escape_active"): 1,
        ("test-orch-stage2-hooks.py", "_orch_event_warn"): 1,
        ("test-orch-stage2-hooks.py", "_orch_pointer_resolves"): 1,
        ("test-orch-stage2-hooks.py", "_orch_record_escape_spoof"): 1,
        ("test-orch-stage2-hooks.py", "_orch_register_tip"): 1,
        ("test-orch-stage2-hooks.py", "_orch_register_wake"): 1,
        ("test-orch-stage2-hooks.py", "_orch_resume_probes"): 1,
        ("test-orch-stage2-hooks.py", "_orch_scope_live"): 1,
        ("test-orch-stage2-hooks.py", "_schema_staleness"): 1,
        ("test-orch-stage2-hooks.py", "orch_ask_guard"): 1,
        ("test-orch-stage2-hooks.py", "orch_teammate_idle"): 1,
        ("test-orch-stage2-hooks.py", "orch_yield_tool"): 1,
        ("test-orch-stage2-hooks.py", "validate_enumeration"): 1,
        ("test-orchestration-registry.py", "_orch_path"): 1,
        ("test-orchestration-registry.py", "_orch_root"): 1,
        ("test-orchestration-registry.py", "_schema_staleness"): 3,
        ("test-orchestration-registry.py", "_state_dir_from_registry"): 1,
    }
    RANGE = re.compile(r"(?<![\w.])(\d+)-(\d+)(?![\w.])")
    # 1 entry per rule of the count: (rule, the text of a fixture file a.py, a fixture WHOLE, the
    # mismatches the count must give against FIXTURE_HOOK). FIXTURE_HOOK defines f on its lines 1 to 4,
    # g nested in f on lines 2 and 3, h on lines 5 and 6, and k on lines 7 to 10, with its docstring on
    # line 8 and its body on lines 9 and 10.
    FIXTURE_HOOK = ("def f():\n    def g():\n        pass\n    return g\ndef h():\n    pass\n"
                    "def k():\n    \"\"\"Doc.\"\"\"\n    x = 1\n    return x\n")
    RANGE_FORMS = (
        ("a range in any words is read", "`f` at 1-4; f (aiqt_hooks.py:1-4); lines 1-4 of h",
         {("a.py", "f"): 3}, []),
        ("an unlisted range raises a count", "f, 1-4", {}, [("a.py", "f", 1, 0)]),
        ("a shortened range lowers a count", "f at 1-3", {("a.py", "f"): 1}, [("a.py", "f", 0, 1)]),
        ("a range from the first line of the body after the docstring counts", "k at 9-10, 7-10",
         {("a.py", "k"): 2}, []),
        ("a range from a docstring line counts", "k at 8-10", {("a.py", "k"): 1}, []),
        ("a shortened body range lowers a count", "k at 9-9", {("a.py", "k"): 1}, [("a.py", "k", 0, 1)]),
        ("only a range from the def line to the body's first line, to the last line, counts",
         "f at 1-1, h at 5-5, f at 4-4, f at 3-4, k at 10-10, k at 7-9", {}, []),
        ("only top-level functions count", "g at 2-3", {}, []),
        ("a range over more than 1 function counts for none", "f and h at 1-6", {}, []),
        ("no letter, digit or dot before the range", "v1-4, x.1-4, 11-4", {}, []),
        ("no letter, digit or dot after the range", "1-4a, 1-4.5, 1-44", {}, []),
    )

    @staticmethod
    def functions(source):
        """{(first line, last line): name} for each top-level function of the source, with every
        line from the def line to the first line of the body after any docstring as a first line."""
        spans = {}
        for node in ast.parse(source).body:
            if isinstance(node, ast.FunctionDef):
                body = node.body
                docstring = (isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant)
                             and isinstance(body[0].value.value, str))
                first = body[1] if docstring and len(body) > 1 else body[0]
                for start in range(node.lineno, first.lineno + 1):
                    spans[(start, node.end_lineno)] = node.name
        return spans

    @classmethod
    def mismatches(cls, functions, texts, whole):
        """[(file, function, ranges found, count in whole)] for each file and function whose number of
        A-B ranges equal to the function's range in texts ({file: text}) differs from whole."""
        found = {}
        for file_name, text in texts.items():
            for match in cls.RANGE.finditer(text):
                name = functions.get((int(match.group(1)), int(match.group(2))))
                if name:
                    found[(file_name, name)] = found.get((file_name, name), 0) + 1
        return [(key[0], key[1], found.get(key, 0), whole.get(key, 0))
                for key in sorted(set(found) | set(whole)) if found.get(key, 0) != whole.get(key, 0)]

    def test_whole_function_citations_follow_the_hook(self):
        fixture = self.functions(self.FIXTURE_HOOK)
        for rule, text, whole, expected in self.RANGE_FORMS:
            with self.subTest(rule=rule):
                self.assertEqual(self.mismatches(fixture, {"a.py": text}, whole), expected)
        functions = self.functions(HOOK.read_text(encoding="utf-8"))
        for _file_name, name in self.WHOLE:
            self.assertIn(name, functions.values(), "the hook defines no function {}".format(name))
        texts = {path.name: path.read_text(encoding="utf-8")
                 for path in sorted(Path(__file__).resolve().parent.glob("*.py"))}
        self.assertEqual(self.mismatches(functions, texts, self.WHOLE), [],
                         "(file, function, whole-function ranges found, count in WHOLE)")


if __name__ == "__main__":
    unittest.main()
