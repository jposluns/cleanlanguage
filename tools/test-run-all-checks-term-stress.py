"""Stress test: tools/run_all_checks.sh must exit promptly after a TERM.

Builds a stub battery from the real script: every run line is replaced by a
stub line, 1 slow stub that records its call and then sleeps beside 10
quick stubs whose exits keep SIGCHLD traffic high, and the serial_class and
longest_first arrays become empty, so no real check ever runs. The test then
repeatedly starts the stub battery at 4 jobs with a private scratch TMPDIR,
looks every 0.002 seconds for the record of the slow stub's call, sleeps a
random time of 0 to 0.2 seconds once it sees that record, or once 10 seconds
have passed with no such record, then sends the battery SIGTERM, so the
signal comes later after the record than that sleep by up to 1 look and by
what the machine adds, and requires,
within a 20 second bound, exit through the script's own signal path (status
1 and the trap's stopped-by message), no "is not a child of this shell" on
stderr, and a scratch TMPDIR holding nothing afterward. The quick stubs run
for 0.03 to 0.3 seconds each, so some signals arrive before the first of
them exits and the others while they exit.

What it guards: when the TERM trap interrupted the wait -n -p of the
script's earlier pool while bash was reaping a job, a later bare wait (no
operands) in the EXIT trap's cleanup could loop forever printing
    wait: pid N is not a child of this shell
and never reach the removal of the work folder, so the script neither exited
nor cleaned up; seen on bash 5.3.9 with no added load. Cleanup therefore
reaps each recorded job leader with a wait of its own, which returns at once
for a pid that bash already reaped. The pool now holds no wait -n: it looks
at bash's job table, pauses about 0.05 seconds and takes each ended job with
a wait of its own pid, so the TERM of this test lands in a look, a pause or
such a wait, and this test was not run on a copy of that script with a bare
wait, so whether a bare wait can still hang there is not known. The
collision depends on timing, so this
test is probabilistic: on the earlier script with a bare wait and no added
load, 1 run
of an earlier version of this test passed 200 attempts and the next failed
at attempt 383, so a pass, above all at the default cap, does not show the
defect absent. A failure quotes what it saw; the repeated message above is
the mark of this hang, while a missed bound without it can also come from a
stalled machine.

This test is a manual tool: no suite or workflow runs it. The deterministic
guard that the battery runs is in tools/test-run-all-checks.py, which fails
on a bare wait in the script's cleanup function and on a missing per-leader
wait. This test adds no load of its own; its only children are the stub
batteries of the attempts.

Which attempts count. Each attempt falls into 1 of 3 classes. Certain: the
TERM reached a script that still ran, which this test knows when the script
still runs at the first look after the kill call, when its error output
holds the stopped-by message, or when the TERM itself killed it. Only a
certain attempt counts toward a pass, and it must meet every requirement
above. Skipped: the script had exited before the signal was due, so no TERM
is sent. Doubtful: the script is found exited at the first look after the
kill call, shows no stopped-by message and was not killed by the TERM
itself. A script that exits between the last look before the kill call and
that call is a zombie, on which the call succeeds, and a script that the
TERM reached can end before the first look after it, so this test cannot
know which of the 2 it sees. It then checks what holds for both: the
repeated message above, a scratch TMPDIR that still holds something, and an
exit status other than 0 and 1, the only 2 with which the script ends by
itself, each fail the attempt. An attempt that passes those 3 checks is
counted apart as doubtful, never as a pass, so a signal path that fails
fast with status 0 or 1 is neither counted as good nor dropped. The summary
names the skipped and the doubtful attempts with their exit statuses, and a
run with no certain attempt ends with a failure. Limit: a script that is
alive at the kill call but already inside its own cleanup ignores the TERM,
as the script's cleanup is written to do, and ends with its own status and
no stopped-by message; this test cannot tell that from a signal path that
failed, so a certain attempt of that kind fails, and its failure text says
so, while one found exited at the first look is doubtful. A script that the
TERM itself killed, with status -15, was not inside its cleanup: either its
signal path failed or it had not yet set its traps, as on a slow machine
after the 10 seconds with no record of the slow stub's call, and the
failure text of that status names these 2 causes.

Error output. The script's standard error goes to a file in the scratch
folder of the attempt and its standard output to the null device. The test
reads at most the first and the last 1048576 bytes of that file, searches
those bytes for the 2 messages, and quotes at most the last 500 characters,
so a message that stands only between those 2 parts is not seen. The file
itself has no size limit: a hang can write to it for the 20 seconds of the
bound, and the file is removed with the scratch folder of the attempt.

A TERM for this test. From the start of main on, a SIGTERM is only
recorded by its handler, which raises nothing, so it cannot cut a clean-up
step short. The record is read before each attempt that follows no failure
and during the body of an attempt, between its waits of at most 0.2
seconds, and ends the run there with SystemExit and status 143, with no
summary line: the attempt in flight sends its
battery a TERM, so that the script's own cleanup ends the jobs, which run
in process groups of their own, kills the script's process group when the
script has not exited after 10 seconds, and the temporary tree is removed
on that exit. A TERM that arrives while such a clean-up step runs never
cuts it short: the step runs to its end. Once the waits of an attempt are
over, the record is not read again in that attempt. So a TERM that arrives
after the waits of an attempt that fails, or of the last attempt that the
attempt cap allows, changes nothing: the summary and the status are those
of the run. A TERM during the clean-up that follows an earlier TERM changes
nothing either: the run still ends with status 143 and no summary line. A
TERM after the waits of any other attempt is read before the next attempt
would start, and before the time budget is compared with the clock, so it
ends the run with status 143 and no summary line even where the budget
would have ended the run with a summary.

Limits of that ending. A KILL, a HUP or a QUIT ends this test at once, with
no clean-up. An INT raises KeyboardInterrupt wherever it arrives: in the
body of an attempt the same clean-up runs, but an INT during a clean-up
step cuts that step short, and an INT while a stub battery is being started
can leave a battery that this test never learns of. In each of these cases
the temporary tree can stay, and so can the battery in flight: a sound
script ends by itself with its stubs within about 10 seconds, but a script
that hangs stays until it is killed by hand. On every path, a script that
hangs or dies before its cleanup has ended its jobs can leave stub jobs
behind, since the KILL reaches the script's own process group only; each
such job ends by itself within about 10 seconds.

The attempt cap and the time budget are the first and second positional
arguments after the script path (defaults 40 attempts within 90 seconds).
The run ends at whichever cap is reached first, or at the first failure,
and the summary says which. The time budget is compared with the clock only
before an attempt starts, so a run can pass it by the length of 1 attempt,
about 30 seconds at most.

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
READ_CAP = 1048576
QUOTE_CAP = 500
NOT_A_CHILD = b"is not a child of this shell"
STOPPED = b"stopped by HUP, INT, TERM, QUIT or PIPE"

SLOW_STUB = """#!/usr/bin/env bash
printf 'called\\n' > "$STRESS_MARKER_FILE"
sleep 10
exit 0
"""

QUICK_STUB = """#!/usr/bin/env bash
sleep "$1"
exit 0
"""

# The signal numbers of the TERMs that reached this test, in order.
term_seen: list = []


def note_term(signum, frame):
    """Record a TERM for this test and return. Nothing is raised from here,
    so a TERM cannot cut short the step it arrives in; stop_if_term turns
    the record into SystemExit at the points where no clean-up step runs."""
    term_seen.append(signum)


def stop_if_term() -> None:
    """End the run with SystemExit when a TERM for this test was recorded.
    Called before an attempt and from the body of an attempt only, never
    from a clean-up step."""
    if term_seen:
        raise SystemExit(128 + term_seen[0])


def end_battery(child) -> None:
    """End a stub battery that still runs: a TERM first, since its jobs run
    in process groups of their own, which only the script's cleanup knows,
    then a KILL of the script's own group when it has not exited in time."""
    os.kill(child.pid, signal.SIGTERM)
    try:
        child.wait(timeout=END_BOUND)
    except subprocess.TimeoutExpired:
        os.killpg(child.pid, signal.SIGKILL)
        child.wait()


def wait_exit(child, bound: float) -> bool:
    """Wait up to bound seconds for the script to exit, in waits of at most
    0.05 seconds, between which a TERM for this test ends the run; True
    when the script exited."""
    limit = time.monotonic() + bound
    while True:
        try:
            child.wait(timeout=0.05)
            return True
        except subprocess.TimeoutExpired:
            pass
        stop_if_term()
        if time.monotonic() >= limit:
            return False


def error_output(path: Path) -> bytes:
    """At most the first and the last READ_CAP bytes of the error output
    file, with a marker line between them where bytes were left out."""
    with open(path, "rb") as handle:
        size = os.fstat(handle.fileno()).st_size
        head = handle.read(READ_CAP)
        handle.seek(max(len(head), size - READ_CAP))
        tail = handle.read(READ_CAP)
    if len(head) + len(tail) < size:
        return head + b"\n[bytes left out]\n" + tail
    return head + tail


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


def one_attempt(tree: Path, scratch: Path, failures: list, skipped: list,
                doubtful: list, n: int) -> bool:
    """Run 1 attempt; True when its TERM is certain to have reached a
    script that still ran. False in 2 cases, each with the exit status of
    the script added to a list: to skipped when the script had exited
    before the signal was due, so that no TERM was sent, and to doubtful
    when this test cannot know whether the script still ran at the kill
    call. A doubtful attempt is still checked for what is wrong on either
    reading, and can add a failure."""
    marker = scratch / "marker"
    tmp = scratch / "t"
    tmp.mkdir()
    err_path = scratch / "stderr"
    env = dict(os.environ)
    env["TMPDIR"] = str(tmp)
    env["STRESS_MARKER_FILE"] = str(marker)
    env["RUN_ALL_CHECKS_JOBS"] = "4"
    with open(err_path, "wb") as err_file:
        child = subprocess.Popen(
            ["bash", str(tree / "tools" / "run_all_checks.sh")],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=err_file, env=env, start_new_session=True,
            cwd=str(tree))
    hung = None
    try:
        stop_if_term()
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and not marker.exists():
            if child.poll() is not None:
                break
            stop_if_term()
            time.sleep(0.002)
        # The skew spreads the TERM from before the first quick stub exits
        # across the window in which the quick stubs exit, so some signals
        # land while the pool looks at the job table or reaps an ended job,
        # and the others in its pause.
        time.sleep(random.uniform(0.0, 0.2))
        stop_if_term()
        if child.poll() is not None:
            # The stub battery exited before the signal was due, so no
            # TERM is sent and the attempt shows nothing of the TERM
            # path; it is skipped, with its exit status in the summary.
            skipped.append(child.returncode)
            return False
        os.kill(child.pid, signal.SIGTERM)
        # A look that does not reap. A script found exited here was a
        # zombie at the kill call, or was alive at it and ended before
        # this look; the look alone cannot tell which.
        gone = os.waitid(os.P_PID, child.pid,
                         os.WEXITED | os.WNOHANG | os.WNOWAIT) is not None
        if not wait_exit(child, BOUND):
            try:
                state = Path(f"/proc/{child.pid}/stat").read_text()
                state = state.rsplit(")", 1)[1].split()[0]
                wchan = Path(f"/proc/{child.pid}/wchan").read_text()
            except OSError:
                state, wchan = "unknown", "unknown"
            os.killpg(child.pid, signal.SIGKILL)
            child.wait()
            hung = f"state {state}, wchan {wchan}"
    finally:
        if child.poll() is None:
            end_battery(child)
    data = error_output(err_path)
    tail = data[-4 * QUOTE_CAP:].decode(errors="replace")[-QUOTE_CAP:]
    if hung is not None:
        failures.append(
            f"attempt {n}: the script did not exit within {BOUND} s of "
            f"a TERM ({hung}); stderr tail: {tail!r}")
        return True
    handled = STOPPED in data
    # The script is known to have run at the kill call when it still ran
    # at the first look after it, when its trap wrote the stopped-by
    # message, or when the TERM itself killed it. Otherwise it was found
    # exited at that look with neither sign: it had exited by itself
    # before the call, or the TERM reached it and its signal path ended
    # at once without the message, and this test cannot know which.
    certain = not gone or handled or child.returncode == -signal.SIGTERM
    # The repeated message and a work folder left behind are wrong on
    # either reading, so they fail a doubtful attempt too.
    if NOT_A_CHILD in data:
        failures.append(
            f"attempt {n}: cleanup's wait reported a pid that is not a "
            f"child of this shell; stderr tail: {tail!r}")
    if certain:
        if child.returncode == -signal.SIGTERM:
            # The TERM itself killed the script, so the script did not
            # ignore it and was not inside its cleanup.
            failures.append(
                f"attempt {n}: the TERM itself ended the script, with status "
                f"{child.returncode}, not with status 1 and its trap's "
                "stopped-by message, so it was not inside its own cleanup, "
                "which ignores a TERM; either its signal path failed or it "
                "had not yet set its traps, as on a slow machine after the "
                "10 seconds with no record of the slow stub's call, and this "
                f"test cannot tell which; stderr tail: {tail!r}")
        elif child.returncode != 1 or not handled:
            failures.append(
                f"attempt {n}: after the TERM the script ended with status "
                f"{child.returncode}, not with status 1 and its trap's "
                "stopped-by message; either its signal path failed or it "
                "was already inside its own cleanup, which ignores a TERM, "
                f"and this test cannot tell which; stderr tail: {tail!r}")
    elif child.returncode not in (0, 1):
        # By itself the script ends with status 0 or 1 only, so another
        # status is wrong whether or not the TERM reached it.
        failures.append(
            f"attempt {n}: the script was found exited at the first look "
            "after the kill call with no stopped-by message and status "
            f"{child.returncode}, which is neither 0 nor 1, the only 2 "
            "with which it ends by itself, so the status is wrong whether "
            f"or not it still ran at the kill call; stderr tail: {tail!r}")
    leftover = sorted(p.name for p in tmp.iterdir())
    if leftover:
        failures.append(
            f"attempt {n}: the scratch TMPDIR still holds {leftover} after "
            "the exit, so cleanup never removed the work folder")
    if not certain:
        doubtful.append(child.returncode)
    return certain


def main() -> int:
    script = Path(sys.argv[1]) if len(sys.argv) > 1 else (
        Path(__file__).resolve().parent / "run_all_checks.sh")
    attempts = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    budget = float(sys.argv[3]) if len(sys.argv) > 3 else 90.0
    failures: list = []
    skipped: list = []
    doubtful: list = []
    signal.signal(signal.SIGTERM, note_term)
    stop_at = time.monotonic() + budget
    done = 0
    ended = f"the attempt cap of {attempts}"
    with tempfile.TemporaryDirectory() as name:
        base = Path(name)
        tree = build_tree(script, base)
        for n in range(1, attempts + 1):
            if failures:
                break
            stop_if_term()
            if time.monotonic() > stop_at:
                ended = f"the time budget of {budget:g} seconds"
                break
            scratch = base / f"attempt{n}"
            scratch.mkdir()
            certain = one_attempt(tree, scratch, failures, skipped,
                                  doubtful, n)
            shutil.rmtree(scratch, ignore_errors=True)
            if certain:
                done += 1
    if failures:
        ended = "the first failure"
    note = f"the run ended at {ended}"
    if doubtful:
        note = (f"{len(doubtful)} attempt(s) doubtful, whose script was "
                "found exited at the first look after the kill call with "
                "no stopped-by message and status "
                f"{sorted(set(doubtful))}, so whether its TERM reached a "
                "script that still ran is unknown; " + note)
    if skipped:
        note = (f"{len(skipped)} attempt(s) skipped with no TERM sent, "
                "whose script had exited by itself with status "
                f"{sorted(set(skipped))}; " + note)
    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        print(f"{len(failures)} failure(s) in {done} certain and "
              f"{len(doubtful)} doubtful attempt(s) on {script}; {note}")
        return 1
    if done == 0:
        print(f"no attempt on {script} is certain to have sent its TERM to "
              f"a script that still ran, so the run shows nothing; {note}")
        return 1
    print(f"every one of {done} attempt(s) on {script} whose TERM is certain "
          "to have reached a script that still ran exited promptly and "
          f"cleanly (probabilistic pass); {note}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
