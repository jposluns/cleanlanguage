"""Stress test: tools/run_all_checks.sh must exit promptly after a TERM.

Builds a stub battery from the real script: every run line is replaced by a
stub line, 1 slow stub that records its call and then sleeps beside 10
quick stubs whose exits keep SIGCHLD traffic high, and the serial_class and
longest_first arrays become empty, so no real check ever runs. The test then
repeatedly starts the stub battery at 4 jobs with a private scratch TMPDIR,
sends it SIGTERM at a random moment within 0.2 seconds after the slow stub
records its call, or after 10 seconds with no such record, and requires,
within a 20 second bound, exit through the script's own signal path (status
1 and the trap's stopped-by message), no "is not a child of this shell" on
stderr, and a scratch TMPDIR holding nothing afterward.

What it guards: when the TERM trap interrupts the pool's wait -n -p while
bash is reaping a job, a later bare wait (no operands) in the EXIT trap's
cleanup can loop forever printing
    wait: pid N is not a child of this shell
and never reach the removal of the work folder, so the script neither exits
nor cleans up; seen on bash 5.3.9 with no added load. Cleanup therefore
reaps each recorded job leader with a wait of its own, which returns at once
for a pid that bash already reaped. The collision depends on timing, so this
test is probabilistic: on a script with a bare wait and no added load, 1 run
passed 200 attempts and the next failed at attempt 383, so a pass, above all
at the default cap, does not show the defect absent. A failure quotes what
it saw; the repeated message above is the mark of this hang, while a
missed bound without it can also come from a stalled machine.

This test is a manual tool: no suite or workflow runs it. The deterministic
guard that the battery runs is in tools/test-run-all-checks.py, which fails
on a bare wait in the script's cleanup function and on a missing per-leader
wait. This test adds no load of its own; its only children are the stub
batteries of the attempts. From the start of main's attempts on, the first
external SIGTERM is converted to SystemExit and later ones are ignored; a
SIGTERM that arrives while a stub battery is being started is held until
that battery is known. The attempt in flight then sends its battery a TERM, so
that the script's own cleanup ends the jobs, which run in process groups of
their own, and kills the script when it has not exited after 10 seconds;
the temporary tree is removed on that exit too. Residual: a KILL of this
test, or a script that hangs or dies before its cleanup has ended the jobs,
can leave stub jobs behind, each of which ends by itself within about 10
seconds, and a KILL of this test leaves the temporary tree. The summary
counts only attempts whose TERM was delivered; an attempt whose stub battery
exited before the signal is skipped and never counted. The attempt cap and
the time budget are the first and second positional arguments after the
script path (defaults 40 attempts within 90 seconds); the run ends at
whichever cap is reached first, or at the first failure.

Usage: python3 -I tools/test-run-all-checks-term-stress.py \
           [script-path [attempts seconds]]
"""
import os
import random
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

BOUND = 20.0
END_BOUND = 10.0

SLOW_STUB = """#!/usr/bin/env bash
printf 'called\\n' > "$STRESS_MARKER_FILE"
sleep 10
exit 0
"""

QUICK_STUB = """#!/usr/bin/env bash
sleep "$1"
exit 0
"""


def raise_term(signum, frame):
    """Turn the first external TERM into SystemExit, so the finally blocks
    and the temporary tree's removal run, and ignore later ones, which could
    otherwise cut those steps short."""
    signal.signal(signum, signal.SIG_IGN)
    raise SystemExit(128 + signum)


def end_battery(child) -> None:
    """End a stub battery that still runs: a TERM first, since its jobs run
    in process groups of their own, which only the script's cleanup knows,
    then a KILL of the script's own group when it has not exited in time."""
    os.kill(child.pid, signal.SIGTERM)
    try:
        child.communicate(timeout=END_BOUND)
    except subprocess.TimeoutExpired:
        os.killpg(child.pid, signal.SIGKILL)
        child.communicate()


def build_tree(script: Path, base: Path) -> Path:
    """Copy the script into a stub tree with its run lines replaced."""
    tree = base / "tree"
    (tree / "tools").mkdir(parents=True)
    (tree / "tools" / "stub-slow.sh").write_text(SLOW_STUB)
    (tree / "tools" / "stub-quick.sh").write_text(QUICK_STUB)
    for name in ("stub-slow.sh", "stub-quick.sh"):
        (tree / "tools" / name).chmod(0o755)
    lines = script.read_text().split("\n")

    def empty_array(name: str) -> None:
        start = lines.index(name + "=(")
        end = start
        while lines[end] != ")":
            end += 1
        lines[start:end + 1] = [name + "=()"]

    empty_array("serial_class")
    empty_array("longest_first")
    run_indexes = [i for i, ln in enumerate(lines) if ln.startswith("run ")]
    stub_lines = ["run bash tools/stub-slow.sh"]
    for i in range(10):
        stub_lines.append("run bash tools/stub-quick.sh 0.%02d" % (3 + 3 * i))
    lines[run_indexes[0]:run_indexes[-1] + 1] = stub_lines
    text = "\n".join(lines)
    for ln in text.split("\n"):
        if ln.startswith("run "):
            assert ln in stub_lines, "a real run line survived the stubbing"
    out = tree / "tools" / "run_all_checks.sh"
    out.write_text(text)
    out.chmod(0o755)
    return tree


def one_attempt(tree: Path, scratch: Path, failures: list, n: int) -> bool:
    """Run 1 attempt; True when a TERM was delivered, False when the attempt
    was skipped because the stub battery exited before the signal."""
    marker = scratch / "marker"
    tmp = scratch / "t"
    tmp.mkdir()
    env = dict(os.environ)
    env["TMPDIR"] = str(tmp)
    env["STRESS_MARKER_FILE"] = str(marker)
    env["RUN_ALL_CHECKS_JOBS"] = "4"
    # A TERM that arrives while the battery is being started is held until
    # the try below stands, so its finally can end that battery.
    held: list = []
    signal.signal(signal.SIGTERM, lambda signum, frame: held.append(signum))
    child = subprocess.Popen(
        ["bash", str(tree / "tools" / "run_all_checks.sh")],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, env=env, start_new_session=True,
        cwd=str(tree))
    try:
        signal.signal(signal.SIGTERM, raise_term)
        if held:
            raise_term(held[0], None)
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and not marker.exists():
            if child.poll() is not None:
                break
            time.sleep(0.002)
        # The skew spreads the TERM across the window in which the quick
        # stubs exit, so some signals land exactly while wait -n -p is
        # reaping one; without it the TERM tends to arrive before the churn.
        time.sleep(random.uniform(0.0, 0.2))
        if child.poll() is not None:
            # The stub battery exited before the signal; not a defect of the
            # TERM path, so the attempt is skipped and not counted.
            child.communicate()
            return False
        os.kill(child.pid, signal.SIGTERM)
        try:
            _, err = child.communicate(timeout=BOUND)
        except subprocess.TimeoutExpired:
            try:
                state = Path(f"/proc/{child.pid}/stat").read_text()
                state = state.rsplit(")", 1)[1].split()[0]
                wchan = Path(f"/proc/{child.pid}/wchan").read_text()
            except OSError:
                state, wchan = "unknown", "unknown"
            os.killpg(child.pid, signal.SIGKILL)
            _, err = child.communicate()
            tail = err.decode(errors="replace")[-500:]
            failures.append(
                f"attempt {n}: the script did not exit within {BOUND} s of "
                f"a TERM (state {state}, wchan {wchan}); stderr tail: {tail!r}")
            return True
    finally:
        if child.poll() is None:
            end_battery(child)
    text = err.decode(errors="replace")
    if "is not a child of this shell" in text:
        failures.append(
            f"attempt {n}: cleanup's wait reported a pid that is not a "
            f"child of this shell; stderr tail: {text[-500:]!r}")
    if child.returncode != 1 or "stopped by HUP, INT, TERM, QUIT or PIPE" not in text:
        failures.append(
            f"attempt {n}: the TERM ended the script with status "
            f"{child.returncode} instead of 1 through its signal trap; "
            f"stderr tail: {text[-500:]!r}")
    leftover = sorted(p.name for p in tmp.iterdir())
    if leftover:
        failures.append(
            f"attempt {n}: the scratch TMPDIR still holds {leftover} after "
            "the exit, so cleanup never removed the work folder")
    return True


def main() -> int:
    script = Path(sys.argv[1]) if len(sys.argv) > 1 else (
        Path(__file__).resolve().parent / "run_all_checks.sh")
    attempts = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    budget = float(sys.argv[3]) if len(sys.argv) > 3 else 90.0
    failures: list = []
    signal.signal(signal.SIGTERM, raise_term)
    stop_at = time.monotonic() + budget
    done = 0
    with tempfile.TemporaryDirectory() as name:
        base = Path(name)
        tree = build_tree(script, base)
        for n in range(1, attempts + 1):
            if time.monotonic() > stop_at or failures:
                break
            scratch = base / f"attempt{n}"
            scratch.mkdir()
            delivered = one_attempt(tree, scratch, failures, n)
            shutil.rmtree(scratch, ignore_errors=True)
            if delivered:
                done += 1
    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        print(f"{len(failures)} failure(s) in {done} delivered TERM attempt(s) on {script}")
        return 1
    if done == 0:
        print(f"no attempt on {script} delivered a TERM, so the run shows nothing")
        return 1
    print(f"every one of {done} delivered TERM attempt(s) on {script} exited "
          "promptly and cleanly (probabilistic pass)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
