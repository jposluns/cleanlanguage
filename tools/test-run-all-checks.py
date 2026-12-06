#!/usr/bin/env python3
"""Test that tools/run_all_checks.sh covers the run text read here and fails on a failure.

Coverage. The test reads each file directly under .github/workflows whose name ends in .yml or .yaml
with PyYAML's safe loader (which reads the key on as True). From the on: value of each it selects
those that a pull request or a push to main triggers: a pull_request or pull_request_target trigger,
or a push trigger whose branches name main or hold a pattern (an entry with any of the characters *
? [ ] + !), which counts as matching main whatever it matches, or that has no branches,
branches-ignore or tags filter, or whose branches-ignore does not name main. Of a selected workflow
it reads the defaults and jobs keys, the uses, defaults and steps keys of each job, and the run and
working-directory keys of each step. Each run text, with surrounding white space stripped, must be a
command line of the script or one of EXCEPTIONS, and a failure names the workflow and the step. A
file whose reading raises an error fails, naming the file, and its steps are not compared. Such
files include one that cannot be opened, decoded as UTF-8 or loaded as 1 YAML document, and one in
which the document, jobs, a job or a step is not a mapping, steps is not a list, or the on: value is
none of a string, a list and a mapping; a jobs, job or steps value that is null, false, zero or
empty is read as holding nothing. 9 reading cases require this of 1 file of each of those kinds. A
folder that the test cannot list fails, naming it, and the comparison reads none of it, since a glob
of such a folder finds no file; 2 reading cases require this of a path that names nothing and of a
file. The behaviour cases below open plugin-validate.yml by its path, which needs no listing of the
folder, so a folder that can be entered but not listed still gives them that file. Since the script
runs each command from the repository root, a job with a uses key, which calls a reusable workflow
whose steps the test does not read, a run step with a working-directory, and a defaults key on the
workflow or on a job each fail, naming the workflow. A command line is the text after "run " on a
line of the script that starts with it, or the text before " || status=1" on a line of
plugin_manifests that starts with "  claude ", a line being the text between line feeds, as bash
reads the script, so a carriage return or another character that Python reads as a line end stays in
it; a reading case requires that. A command line that is neither such a run text nor the stand-in of
an exception fails, so does a command line that repeats, and so does an entry of EXCEPTIONS that
names no step of a selected workflow. The step of workflow-isolation.yml that runs this test gives it
REQUIRE_FLAG, and its run text with that flag is an entry of EXCEPTIONS, so a workflow that drops
the flag leaves that entry naming no step, and the coverage fails; a gating case requires that. Of
that step and its job the coverage reads every key. The step may carry no key but name, shell with
the value bash, and run, and its job no key but name, runs-on and steps, so an if:,
continue-on-error, timeout-minutes, env, needs, environment or other key that can stop the step
running or hide its failure fails the coverage, naming the key; 10 gating cases require that, 1 for
each of 10 such keys on the step or its job.

Behaviour. Each case copies the script into a temporary tree whose tools/ folder holds a stub in
place of each script a command line names, beside a copy of plugin-validate.yml and a skill folder
for the staged validation, and runs it with bash as a separate process. A stub records its name, its
arguments, and whether its standard output and standard error are pipes, and exits with the code the
case sets; a stub claude on PATH answers --version with the version the case sets. The script's own
output goes to regular files, so a stub sees a pipe only when the script makes one. PATH holds only
links to the commands the script and the stubs use, and to cat and tee, so a claude installed on
this machine never takes part. In every case no stub's standard output or standard error is a pipe,
apart from those of claude --version, whose output the script reads. A run line is a command line
other than the claude validations of plugin_manifests. The cases: the command lines each run once,
in order, and the script exits 0; the same holds when the script is started by a relative path with
CDPATH naming another folder that holds a tools folder; a stub exiting 1, 2 or 3 (the first, a
middle and the last stub) leaves the later commands running and the script exiting 1, naming that
command; a stub claude whose validation of the repository root, of ./cleanlanguage or of the staged
skills folder exits 1 makes the script exit 1, naming plugin_manifests, while the other validations
and the other commands each run once, in order; a claude that reports another version, or no
claude, makes the script exit 1, naming plugin_manifests, without any validation, while the other
commands each run once, in order. As on main, a case in which a command fails looks for the lines
that name it, "==> exit RC: CMD" and, but for the cases of another version and of no claude,
"  CMD (exit RC)", in the standard output and the standard error together, their bytes joined and
then decoded, and a failure shows the end of that text. A Python stub notes its file descriptors
above 2 only for a case that asks for them, so with no argument no stub calls fstat on them, as on
main. With REQUIRE_FLAG each
case also requires that the standard output is exactly what the script printed before select mode:
1 line "==> CMD" per run line, in order, after a failed one "==> exit RC: CMD", and then "==> every
command passed" or the count of failed commands and 1 line "  CMD (exit RC)" for each; and that the
standard error is empty, or exactly the 1 line of plugin_manifests that names the missing claude or
the version it reports. The cases read plugin-validate.yml once, for that copy and for the version
that its CLAUDE_CODE_VERSION line pins, matched as the sed of plugin_manifests matches it, on each
line between line feeds, so a line that ends in a carriage return is not such a line; when it
cannot be read or holds no such line or more than 1, the test fails, naming it and the cause, and
runs none of these cases, and 5 reading cases require that failure of a folder, of a file with no
such line, of a file with carriage returns, of a version that starts with a dot and of a file with
2 such lines.

Select mode. The select-mode cases run only with REQUIRE_FLAG (see below). They run the script in
the same stub tree, from its folder unless the case says otherwise, with the arguments select and
the run lines that the case names, and with TMPDIR naming an empty folder of its own. In the cases
that run, the stubs record exactly the calls of the selected run lines, in script order, with no
pipe; the standard output is exactly "==> CMD" for each selected command, the lines that name what
failed, the summary and last the fixed line, "run_all_checks: select-v1: N of N selected commands
passed" with exit 3, or "run_all_checks: select-v1: F of N selected commands failed: " and the
failed entries, separated by "; ", with exit 1; and the standard error is empty. The cases: each
run line alone runs that command and no other and exits 3 with the pass form "1 of 1", since
select mode has no mandatory checks; every run line, given in reverse order, runs each in script
order and exits 3; 3 lines, 2 of whose stubs exit 1 and 2, exit 1, naming both in the summary and
in the last line; 2 lines run and exit 3 on a PATH that holds only bash and python3, since select
mode itself runs only bash builtins and python3 -I, and when the script is started from the folder
/ by its absolute path, from its own folder as run_all_checks.sh, and as tools/run_all_checks.sh
with CDPATH naming another folder that holds a tools folder; 1 line runs and exits 3 with a copy of
the script whose last line ends in no line feed. A run of 1 line started from an empty working
folder leaves that folder, its temporary folder and the tree with exactly the entries that each
had before, each with the modification time that the case gave it before the run, the folders
included, since select mode writes no file, not even one that it removes again before it ends. A
selected stub that prints the exact pass form of its selection and exits 7 makes the script exit
1, its last line the failure form naming that stub, though the pass form stands earlier in its
output. A copy of the script with 2 spaces in 1 run line, whose argument names that line as
written, which the command's "$*" never equals, exits 1 with no call, naming the line as never
run, also when the environment presets select_ran with that line. With its standard output a pipe
whose reading end is closed, a run of 1 line exits 1 with SIGPIPE ignored, since the summary
cannot be written, and is ended by SIGPIPE at its default, never exiting 3. 2 cases preset in the
environment each variable of the state of select mode, select_mode, a name of that form that the
script does not use, an exported function of select mode and the 2 variables RUN_ALL_CHECKS_SELECT
and RUN_ALL_CHECKS_STATUS of an earlier draft of select mode, which the script does not read: a
run with no argument runs every command once, in order, with the exact output above, and exits 0,
and each Python stub inherits each of those names with the value that a Python stub run by bash -c
in the same environment inherits, as a command did before select mode; a select-mode run of 2
lines passes as above, no Python stub inherits a variable of that state or the exported function,
and each inherits the 2 variables unchanged; and in both no Python stub inherits any file
descriptor above 2. A run with no argument, with a function [ that a file named by BASH_ENV defines,
which notes each call that the script makes, passes as above, and the function notes exactly the
calls that the script made before select mode: for each run line the test of its exit status, and
before it, for plugin_manifests, the test of the pin, and then the test of the failures at the end.
Each of these refusals exits 2 before any call, with no output, exactly 1 line
"run_all_checks: select mode refused: CAUSE" on standard error, its cause pinned, and no argument
run as shell text: select alone, which selects no run line; a first argument other than select, a
run line given without select, and an empty first argument; select given twice; an unknown
argument after a valid one; an argument that repeats an earlier one; an empty argument; a claude
validation of plugin_manifests; a run line ending in a space or a carriage return, starting with
the word run, or holding a line feed and a second run line; arguments that a shell would expand;
an unknown argument that the environment presets in select_roster; a PATH that holds only bash; a
script read from standard input; a script sourced by bash -c with $0 set to /dev/null, which it
then opens as its own file, a character device, from which a read gets no byte, so that without
the check of a regular file the cause would be that it read no run line; a copy of the script with
no run line, and one with a NUL byte; a read of the script's own file that fails after 5 bytes,
given by a function python3 in a file that BASH_ENV names, which prints that many bytes and
returns 1, as a read that fails part way does; and a cd that fails, given by a function cd in such
a file.

The cases pin the commands, not the script's other shell text, so the test also fails unless the
sha256 of the committed script is SCRIPT_SHA256. To change the script, read the whole change,
confirm that it still runs every command line unpiped and keeps going after a failure, then record
the new digest in SCRIPT_SHA256 in the same pull request.

Residual: the test reads the run text, not what each command does. A key that the test does not
read, on the workflow, a job or a step, can set what a step runs in, or whether, when or for how
long it runs, such as its shell, runner, container, condition, environment (GH_TOKEN for the live
release checksum check), time limit or paths filter; the script runs the run text with bash, from
the repository root, in this machine's environment and on every change, whatever such a key sets,
and the test passes it. On the step that gives this test REQUIRE_FLAG and on its job, only the
keys named above pass; a key of workflow-isolation.yml itself is not read here, and
tools/test-portable-text-sync-workflow.py pins its top-level keys.
A run text is compared whole, so the same command written another way in a
workflow is reported as missing, a safe failure. A pull_request trigger selects its workflow
whatever its filters. The selection reads only which filters a push trigger holds and, of branches
and branches-ignore, their entries as text, so the test also selects a class of workflows whatever
their push filters match, such as one whose branches hold a pattern, one whose branches-ignore holds
ma*, a pattern that excludes main, and one whose push trigger holds only tags-ignore; the run text
of a workflow of that class must then be a command line, a safe failure where neither a pull request
nor a push to main triggers it. A file that the test does not read, a step without run text, such as
one that runs a gate through an action (uses: rather than run:), and a workflow that the selection
above does not select, such as one that only another workflow's run triggers (workflow_run), are not
compared, so the script is not required to run what they run. The select-mode cases reach a real
read error of the script's own file only where it cannot be opened; a read error after some bytes
is given by a function that stands in for python3. The environment cases inspect only the Python
stubs. The case of an empty working folder sees only the entries of the 3 folders that it watches,
so a file that a run writes in another folder, such as one named by a fixed path rather than
TMPDIR, is not found. 18 gating cases run the probe, the phase, the ledger, the coverage and the
printing of this test in its own process; the 8 others run the whole test, or a copy of it, again,
with a bash that differs from the one on this PATH only in its answer to BASH_PROBE and, for 2 of
them, in exiting SABOTAGE for a select-mode run of a script named run_all_checks.sh. The
positive-path case reads only 2 of the failures that the select-mode cases then print, and the
select-mode cases that start the script through bash -s or bash -c are not spoiled. The ledger
counts a case once it has run, whatever its result, so it shows that each case ran, not that it
checks what its label says. A change that made main ignore REQUIRE_FLAG wherever it reads it would
run the test as with no argument, which prints main's output, and a change that removed both the
ledger and the gating cases of SKIPS would leave no case to catch it; only the pinned run text and
review cover them.

The host and the gate. With no argument, as the run with no argument of tools/run_all_checks.sh
starts it, the test runs what it ran on main and no more: the digest, the reading cases, the
coverage and the 10 behaviour cases with the checks of main. It runs no probe, no select-mode case
and no gating case, so a host where the probe fails or prints absent gives the output and the exit
status of main. With REQUIRE_FLAG, which the CI step gives, the behaviour cases also pin their
whole output, and the test runs select_probe once and the select-mode cases: they run where the
probe finds a bash on PATH that runs BASH_PROBE to its end and prints present, as a bash with += on
arrays and printf -v does, bash 3.1 and later, and a python3 on PATH that runs PYTHON_PROBE to its
end and prints present, as one with os.pread does. A probe that runs to its end and prints absent
is a failure that names the phase and the flag. A probe whose command is not on PATH, cannot be
started, does not end within 60 seconds, is ended by a signal, writes anything to its standard
error, exits with another status or prints anything else is a failure that names the probe. A
phase that runs and counts no case is a failure. The phase, the ledger and the gating cases read
that 1 result of the probe, so no later probe decides anything.

The ledger. SELECT_CASES is the 1 table of the select-mode cases, each by the identity that it
records once it has run; its entry ONLY_EACH stands for 1 case per run line, so the registry has 37
cases and 1 per run line. Each select-mode case adds its identity to the ledger when its run has
ended, whatever its result. Under REQUIRE_FLAG, where the probe finds select mode runnable and the
pin is read, main compares the ledger with the registry whether or not it called the phase, and the
test fails with 1 line, naming the phase and the case, for each registered case that did not run,
each case that ran but is not registered, and each case that ran more than once. main reads that
from argv, not from the value of required that it gives the phase, so a test that skips 1 case,
every case after the first, or the whole phase, or that stops honouring required, fails, naming
each case that did not run.

The gating cases run under REQUIRE_FLAG where the probe finds select mode runnable, since 8 of them
start the test again. 26 gating cases require these: a probe whose bash names an interpreter that
is missing, one whose bash is ended by SIGKILL, and one whose bash or whose python3 prints present
and writes a line to its standard error, each fail, naming the probe; a probe that prints absent
fails the phase with REQUIRE_FLAG, naming the phase, and leaves it silent without it; a phase that
counts no case fails; the ledger gives no failure when every registered case ran once, exactly 1
failure naming the case when 1 case did not run, when a case that the registry does not hold ran
and when a case ran twice, and 1 failure for each case when none ran, and the registry names each
case and each run line once; the coverage of a copy of the workflows whose step of this test lacks
REQUIRE_FLAG fails, naming that entry of EXCEPTIONS, while the coverage of the unchanged copy
passes; the coverage of a copy whose step of this test or its job carries 1 of the 10 keys of
REFUSED_KEYS gives exactly 1 failure, naming that key; the test run with no argument on a PATH
whose bash exits 1 for BASH_PROBE exits 0, printing only the summary line; the test run with
REQUIRE_FLAG on a PATH whose bash prints absent for it exits 1, printing only the line that names
the phase and the flag, which a main that stopped passing the flag through to select_phase would
not print; the positive-path case, the test run with REQUIRE_FLAG on a PATH whose bash prints
present for the first BASH_PROBE and, for each later one, writes a line to its standard error and
exits 23, and which exits SABOTAGE for each select-mode run of the script, exits 1 with an empty
standard error, prints the failures of the select-mode case of the first run line alone and of the
refusal of select alone and the failure of a gating case of the CLI reached inside it, and names no
failure of the phase as a whole, so a test whose select-mode cases did not run, or that let a
later probe decide whether the gating cases run, fails it; and for each of the 5 changes of SKIPS,
a copy of the test with it, run on a PATH whose bash answers the probe in the same way, exits 1
with an empty standard error, and its failures that name the phase are exactly 1 for each case
that the change skips, naming it as a case that did not run: the case of every run line in reverse
order removed; a return after the first case that passes; the call of select_phase removed;
select_behaviour returning 1 before any case; and required set to False after the check of the
arguments. A gating case reached inside a run of the test that a gating case starts fails rather
than starting it again.

Exit 0 when every case passes, printing 1 summary line of the form that it had on main, which counts
the workflows, run steps, command lines, behaviour cases and reading cases and no select-mode or
gating case, since the run with no argument prints it through its last run line; 1 otherwise,
naming each failing case in a "FAIL:" line, as on main; 2, with 1 "FAIL:" line, for an argument
other than REQUIRE_FLAG. An error outside the reading of a workflow file, such as a missing
tools/run_all_checks.sh, ends the test with a traceback and exit 1, after the failures found before
it are printed.
"""

from __future__ import annotations

import contextlib
import hashlib
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

try:
    import yaml
except ImportError:
    print("FAIL: PyYAML is required to read the workflows")
    sys.exit(1)

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "tools" / "run_all_checks.sh"
# The sha256 of the committed bytes of SCRIPT; a reviewer records a new digest only after reading
# the change to SCRIPT.
SCRIPT_SHA256 = "e3f51d5b5f00792ce99be134c6cf50e27eab9421b27ea99ba4cd2ad39713579a"
WORKFLOWS = REPO_ROOT / ".github" / "workflows"
PIN_WORKFLOW = WORKFLOWS / "plugin-validate.yml"
# The argument with which CI runs this test, under which the select-mode cases are required, and the
# run text of that step.
REQUIRE_FLAG = "--require-select"
SELF_RUN = "python3 -I tools/test-run-all-checks.py"
FLAGGED_RUN = f"{SELF_RUN} {REQUIRE_FLAG}"
# The workflow whose step runs FLAGGED_RUN; the keys that such a step may carry, each with the value
# that it must have, or None for any value; and the keys that its job may carry. Any other key on
# the step or its job fails the coverage, since if, continue-on-error, timeout-minutes, env, needs,
# environment and such keys can stop the step running or hide its failure.
FLAGGED_WORKFLOW = "workflow-isolation.yml"
FLAGGED_STEP_KEYS = {"name": None, "shell": "bash", "run": None}
FLAGGED_JOB_KEYS = ("name", "runs-on", "steps")
STAGED_RUN = "\n".join((
    "set -euo pipefail",
    'staged="$(mktemp -d)"',
    'mkdir -p "${staged}/skills"',
    'cp -r cleanlanguage/skills/cleanlanguage "${staged}/skills/cleanlanguage"',
    'claude plugin validate "${staged}/skills" --strict',
))
# (workflow, run text): the command line of the script that stands in for that step, and why.
EXCEPTIONS = {
    ("plugin-validate.yml", 'npm install -g "@anthropic-ai/claude-code@${CLAUDE_CODE_VERSION}"'):
        ("plugin_manifests", "the script installs nothing; it checks the pinned version instead"),
    ("plugin-validate.yml", "claude --version"):
        ("plugin_manifests", "the script reads claude --version and compares it with the pin"),
    ("plugin-validate.yml", STAGED_RUN):
        ('claude plugin validate "${staged}/skills" --strict', "the script stages the skill the same way"),
    ("pr-text.yml", 'python3 -I tools/check-pr-text.py --event "$GITHUB_EVENT_PATH"'):
        ("python3 -I tools/test-check-pr-text.py",
         "the suite runs the gate's --event mode on payload fixtures, not on the pull request's own payload"),
    (FLAGGED_WORKFLOW, FLAGGED_RUN):
        (SELF_RUN, "CI requires the select-mode cases through the flag; the script runs this test as on main"),
}
RUN_LINE = re.compile(r"run (.+)")
CLAUDE_LINE = re.compile(r"  (claude .+) \|\| status=1")
# The line of plugin-validate.yml that pins the CLI, as the sed of plugin_manifests matches it: a
# whole line between line feeds, so a carriage return before the line feed is part of the line.
PIN_LINE = re.compile(r'  CLAUDE_CODE_VERSION: "([0-9][0-9.]*)"')
# The commands the script and the stubs need on PATH, and cat and tee, so a script that pipes a
# command through either still runs and the pipe check, not a missing command, is what refuses it.
NEEDED = ("bash", "python3", "sed", "mktemp", "mkdir", "cp", "rm", "dirname", "env", "cat", "tee")


# The characters of GitHub's branch filter patterns; a branches entry holding any of them counts as
# matching main, a safe failure when it does not.
PATTERN = set("*?[]+!")


def names_main(branches) -> bool:
    """True when a branches filter names main or holds a pattern."""
    if isinstance(branches, str):
        branches = [branches]
    return any(b == "main" or (isinstance(b, str) and PATTERN & set(b)) for b in branches or [])


def selected(on) -> bool:
    """True when a pull request or a push to main triggers a workflow with this on: value."""
    if isinstance(on, str):
        on = {on: None}
    elif isinstance(on, list):
        on = {name: None for name in on}
    if not isinstance(on, dict):
        return False
    if "pull_request" in on or "pull_request_target" in on:
        return True
    if "push" not in on:
        return False
    push = on["push"] or {}
    if not isinstance(push, dict):
        return True
    if "branches" in push:
        return names_main(push["branches"])
    if "branches-ignore" in push:
        ignore = push["branches-ignore"]
        if isinstance(ignore, str):
            ignore = [ignore]
        return "main" not in (ignore or [])
    return "tags" not in push


def need(value, kinds: tuple, what: str):
    """value, or a TypeError naming what when value is none of kinds."""
    if not isinstance(value, kinds):
        raise TypeError(f"{what} is of type {type(value).__name__}, not {' or '.join(k.__name__ for k in kinds)}")
    return value


def flagged_keys(workflow: str, job_id, job: dict, index: int, step: dict) -> list:
    """The failures for the step of FLAGGED_WORKFLOW at index of job job_id that runs FLAGGED_RUN:
    1 for each key of its job outside FLAGGED_JOB_KEYS, and 1 for each key of the step outside
    FLAGGED_STEP_KEYS or with another value than the one it names."""
    found = []
    for key in job:
        if key not in FLAGGED_JOB_KEYS:
            found.append(f"{workflow} job {job_id}: the job of the step that gives this test {REQUIRE_FLAG} carries "
                         f"the key {key!r}, which can stop the step running or hide its failure; it may carry only "
                         f"{', '.join(FLAGGED_JOB_KEYS)}")
    for key, value in step.items():
        if key not in FLAGGED_STEP_KEYS or FLAGGED_STEP_KEYS[key] not in (None, value):
            found.append(f"{workflow} job {job_id} step {index}: the step that gives this test {REQUIRE_FLAG} carries "
                         f"the key {key!r} with the value {value!r:.100}, which can stop it running or hide its "
                         "failure; it may carry only name, shell: bash and run")
    return found


def read_workflow(path: Path):
    """None when the workflow at path is not selected; otherwise (failures, run steps) for it. It
    raises on a file that it cannot read; a document, jobs value or job that is not a mapping raises
    where this function reads it as one, and a steps value that is not a list raises when iterated
    or yields an item that is not a mapping, which need refuses. A step of FLAGGED_WORKFLOW that
    runs FLAGGED_RUN adds the failures of flagged_keys."""
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not selected(need(doc.get(True, doc.get("on")), (str, list, dict), "the on: value")):
        return None
    failures, steps = [], []
    if "defaults" in doc:
        failures.append(f"{path.name}: a defaults key, which can move its run steps out of the repository root")
    for job_id, job in (doc.get("jobs") or {}).items():
        job = job or {}
        if "uses" in job:
            failures.append(f"{path.name} job {job_id}: it calls the reusable workflow {job['uses']!r}, whose "
                            "steps this test does not read")
        if "defaults" in job:
            failures.append(f"{path.name} job {job_id}: a defaults key, which can move its run steps out of the "
                            "repository root")
        for index, step in enumerate(job.get("steps") or []):
            if "run" in need(step, (dict,), f"step {index} of job {job_id}"):
                if "working-directory" in step:
                    failures.append(f"{path.name} job {job_id} step {index}: it runs in "
                                    f"{step['working-directory']!r}, not the repository root")
                steps.append((path.name, job_id, index, str(step["run"]).strip()))
                if path.name == FLAGGED_WORKFLOW and steps[-1][3] == FLAGGED_RUN:
                    failures += flagged_keys(path.name, job_id, job, index, step)
    return failures, steps


def workflow_steps(failures: list, folder: Path = WORKFLOWS):
    """(workflow, job, step index, run text) for each run step of each selected workflow of folder,
    and the count of selected workflows. A reusable workflow call, a working-directory or a defaults
    key in a selected workflow is added to failures, and so is each file that cannot be read. A
    folder that cannot be listed is added to failures, and nothing of it is read, since a glob of
    such a folder finds no file and raises nothing."""
    steps, count = [], 0
    try:
        os.listdir(folder)
    except OSError as error:  # fail closed: a folder that cannot be listed fails, named
        failures.append(f"{folder}: this test cannot list the folder, so it fails closed: {type(error).__name__}: "
                        f"{' '.join(str(error).split())[:300]}")
        return steps, count
    for path in sorted([*folder.glob("*.yml"), *folder.glob("*.yaml")]):
        try:
            found = read_workflow(path)
        except Exception as error:  # fail closed: a file that cannot be read fails, named
            failures.append(f"{path.name}: this test cannot read it, so it fails closed: {type(error).__name__}: "
                            f"{' '.join(str(error).split())[:300]}")
            continue
        if found is not None:
            count += 1
            failures += found[0]
            steps += found[1]
    return steps, count


def command_lines(text: str, validations: bool = True) -> list:
    """The command lines of the script, in order, each line being the text between line feeds, as
    bash reads it; without validations, only the run lines, without the claude lines."""
    found, inside = [], False
    for line in text.split("\n"):
        if line.startswith("plugin_manifests() {"):
            inside = True
        elif inside and line == "}":
            inside = False
        elif inside:
            m = CLAUDE_LINE.fullmatch(line)
            if m and validations:
                found.append(m.group(1))
        else:
            m = RUN_LINE.fullmatch(line)
            if m:
                found.append(m.group(1))
    return found


def script_lines(path: Path = SCRIPT) -> list:
    """The command lines of the script at path, read from its bytes, so that no line end is
    translated before command_lines splits them."""
    return command_lines(path.read_bytes().decode("utf-8"))


def coverage(failures: list, folder: Path = WORKFLOWS) -> tuple:
    steps, count = workflow_steps(failures, folder)
    lines = script_lines()
    mirrored = set(lines)
    for line in sorted({l for l in lines if lines.count(l) > 1}):
        failures.append(f"the command line {line!r} repeats in tools/run_all_checks.sh")
    used = set()
    for workflow, job, index, run in steps:
        key = (workflow, run)
        if run in mirrored:
            used.add(run)
        elif key in EXCEPTIONS:
            stand_in = EXCEPTIONS[key][0]
            if stand_in not in mirrored:
                failures.append(f"{workflow} job {job} step {index}: its stand-in {stand_in!r} is not a command line")
            used.add(stand_in)
        else:
            failures.append(f"{workflow} job {job} step {index}: the run text {run!r} is not run by "
                            "tools/run_all_checks.sh")
    for key in EXCEPTIONS:
        if not any((w, r) == key for w, _, _, r in steps):
            failures.append(f"the exception for {key[0]} {key[1][:40]!r} names no step of a selected workflow")
    for line in lines:
        if line not in used:
            failures.append(f"the command line {line!r} of tools/run_all_checks.sh is no run text of a "
                            "selected workflow")
    return count, len(steps), lines


# The Python stub. Only with RUN_ALL_CHECKS_PROBE set, before it opens a file, it notes its open
# file descriptors above 2, so a stub of a run that asks for no probe calls fstat on no descriptor
# above 2, as on main; it then appends to that file its name, those descriptors and, for each of
# the names in RUN_ALL_CHECKS_PROBE_NAMES that its environment holds, the name and its value in
# hex. With RUN_ALL_CHECKS_SAY set to its name, an equals sign and a text, it writes that text to
# its standard output.
PY_STUB = '''import os, stat, sys
NAME = {name!r}
probe = os.environ.get("RUN_ALL_CHECKS_PROBE")
fds = []
for fd in range(3, 1024) if probe else ():
    try:
        os.fstat(fd)
    except OSError:
        continue
    fds.append(fd)
def pipe(fd):
    try:
        return stat.S_ISFIFO(os.fstat(fd).st_mode)
    except OSError:
        return False
with open(os.environ["RUN_ALL_CHECKS_LOG"], "a") as log:
    log.write("%s|%s|%d%d\\n" % (NAME, " ".join(sys.argv[1:]), pipe(1), pipe(2)))
if probe:
    names = os.environ.get("RUN_ALL_CHECKS_PROBE_NAMES", "").split()
    held = [n + "=" + os.environb[n.encode()].hex() for n in names if n.encode() in os.environb]
    with open(probe, "a") as out:
        out.write("%s|%s|%s\\n" % (NAME, ",".join(map(str, fds)), ",".join(held)))
say = os.environ.get("RUN_ALL_CHECKS_SAY", "").split("=", 1)
if say[0] == NAME and len(say) == 2:
    sys.stdout.write(say[1])
    sys.stdout.flush()
codes = dict(item.split("=", 1) for item in os.environ.get("RUN_ALL_CHECKS_CODES", "").split())
sys.exit(int(codes.get(NAME, "0")))
'''
SH_STUB = '''#!/usr/bin/env bash
out=0; err=0
[ -p /dev/stdout ] && out=1
[ -p /dev/stderr ] && err=1
printf '%s|%s|%s%s\\n' {name} "$*" "$out" "$err" >> "$RUN_ALL_CHECKS_LOG"
code=0
for item in ${{RUN_ALL_CHECKS_CODES:-}}; do
  if [ "${{item%%=*}}" = {name} ]; then code="${{item#*=}}"; fi
done
exit "$code"
'''
CLAUDE_STUB = '''#!/usr/bin/env bash
out=0; err=0
[ -p /dev/stdout ] && out=1
[ -p /dev/stderr ] && err=1
printf 'claude|%s|%s%s\\n' "$*" "$out" "$err" >> "$RUN_ALL_CHECKS_LOG"
if [ "${1:-}" = --version ]; then printf '%s (Claude Code)\\n' "$CLAUDE_STUB_VERSION"; fi
if [ "${1:-}" = plugin ] && [ -n "${CLAUDE_STUB_FAIL:-}" ]; then
  case "${3:-}" in $CLAUDE_STUB_FAIL) exit 1 ;; esac
fi
exit 0
'''
# The validations of plugin_manifests, each a label and the pattern of its folder argument that
# CLAUDE_STUB_FAIL gives the stub claude, so that exactly that validation exits 1.
VALIDATIONS = (("the repository root", "."), ("./cleanlanguage", "./cleanlanguage"),
               ("the staged skills folder", "*/skills"))


def stub_name(line: str):
    """The tools/ script a command line runs and its arguments, or None for the plugin_manifests
    and claude lines."""
    words = line.split()
    if words[:2] == ["python3", "-I"] and len(words) > 2:
        return words[2], words[3:]
    if words[0] == "bash" and len(words) > 1:
        return words[1], words[2:]
    if words[0].startswith("tools/"):
        return words[0], words[1:]
    return None


def expected_calls(lines: list) -> list:
    """The calls the stubs record when every command passes, in order."""
    out = []
    for line in lines:
        if line == "plugin_manifests":
            out += ["claude|--version", "claude|plugin validate . --strict",
                    "claude|plugin validate ./cleanlanguage --strict", "claude|plugin validate STAGED --strict"]
        elif not line.startswith("claude "):
            name, args = stub_name(line)
            out.append(f"{name}|{' '.join(args)}")
    return out


def read_pin(failures: list, path: Path = PIN_WORKFLOW):
    """(bytes, version) of plugin-validate.yml, or of path, for the behaviour cases: its bytes and
    the version that its 1 CLAUDE_CODE_VERSION line pins, read as the sed of plugin_manifests reads
    it. None, with a failure that names the file and the cause, when it cannot be read or holds no
    such line or more than 1, where that sed would find no pin or more than 1."""
    try:
        data = path.read_bytes()
        text = data.decode("utf-8")
    except Exception as error:  # fail closed: a file that cannot be read fails, named
        failures.append(f"{path.name}: this test cannot read it for the behaviour cases, so it fails closed: "
                        f"{type(error).__name__}: {' '.join(str(error).split())[:300]}")
        return None
    pins = [m.group(1) for m in map(PIN_LINE.fullmatch, text.split("\n")) if m]
    if len(pins) != 1:
        failures.append(f"{path.name}: it holds {len(pins)} lines '  CLAUDE_CODE_VERSION: \"<version>\"', each read "
                        "between line feeds as the sed of tools/run_all_checks.sh reads it, not 1, so the "
                        "behaviour cases cannot run")
        return None
    return data, pins[0]


def make_tree(tmp: Path, lines: list, claude: bool, pin_bytes: bytes, script=None) -> dict:
    """Build the stub tree in tmp, with a copy of the script, or with the bytes script in its
    place, and return the environment of a run in it."""
    (tmp / "tools").mkdir()
    (tmp / ".github" / "workflows").mkdir(parents=True)
    (tmp / "cleanlanguage" / "skills" / "cleanlanguage").mkdir(parents=True)
    (tmp / "cleanlanguage" / "skills" / "cleanlanguage" / "SKILL.md").write_text("stub\n", encoding="utf-8")
    if script is None:
        shutil.copy2(SCRIPT, tmp / "tools" / "run_all_checks.sh")
    else:
        (tmp / "tools" / "run_all_checks.sh").write_bytes(script)
    (tmp / ".github" / "workflows" / "plugin-validate.yml").write_bytes(pin_bytes)
    for line in lines:
        stub = stub_name(line)
        if stub is None:
            continue
        path = tmp / stub[0]
        if path.suffix == ".py":
            path.write_text(PY_STUB.format(name=stub[0]), encoding="utf-8")
        else:
            path.write_text(SH_STUB.format(name=stub[0]), encoding="utf-8")
            path.chmod(0o755)
    bin_dir = tmp / "bin"
    bin_dir.mkdir()
    for name in NEEDED:
        found = shutil.which(name)
        if found is None:
            raise RuntimeError(f"{name} is not on PATH")
        (bin_dir / name).symlink_to(os.path.realpath(found))
    if claude:
        (bin_dir / "claude").write_text(CLAUDE_STUB, encoding="utf-8")
        (bin_dir / "claude").chmod(0o755)
    return {"PATH": str(bin_dir), "HOME": str(tmp), "TMPDIR": str(tmp), "RUN_ALL_CHECKS_LOG": str(tmp / "log")}


def run_case(lines: list, pinned: tuple, codes: str = "", version=None, claude: bool = True,
             cdpath: bool = False, fail: str = "", extra=None, probe=()):
    """Run the script with no argument in a stub tree: (exit status, log lines, standard output,
    standard error, probe lines, output), where output is the bytes of the standard output and the
    standard error joined and then decoded, as on main, so a character whose bytes the 2 streams
    split decodes as on main. With cdpath, the script is started by a relative path from the
    tree, with CDPATH naming another folder that holds a tools folder, where a cd that consulted
    CDPATH would land. With fail, the validation of the stub claude whose folder argument matches
    that pattern exits 1. extra maps further variables of the environment to their values; probe
    names the variables whose presence each Python stub records, with its open file descriptors
    above 2."""
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        env = make_tree(tmp, lines, claude, pinned[0])
        env["RUN_ALL_CHECKS_CODES"] = codes
        env["CLAUDE_STUB_VERSION"] = version if version is not None else pinned[1]
        env["CLAUDE_STUB_FAIL"] = fail
        env.update(extra or {})
        if probe:
            env["RUN_ALL_CHECKS_PROBE"] = str(tmp / "probe")
            env["RUN_ALL_CHECKS_PROBE_NAMES"] = " ".join(probe)
        (tmp / "log").write_text("", encoding="utf-8")
        argv, cwd = ["bash", str(tmp / "tools" / "run_all_checks.sh")], "/"
        if cdpath:
            (tmp / "elsewhere" / "tools").mkdir(parents=True)
            env["CDPATH"] = str(tmp / "elsewhere")
            argv, cwd = ["bash", "tools/run_all_checks.sh"], str(tmp)
        with open(tmp / "out", "wb") as out, open(tmp / "err", "wb") as err:
            code = subprocess.run(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                  timeout=300).returncode
        log = (tmp / "log").read_text(encoding="utf-8").splitlines()
        log = [re.sub(r"plugin validate \S+/skills --strict", "plugin validate STAGED --strict", l) for l in log]
        probed = (tmp / "probe").read_text(encoding="utf-8").splitlines() if (tmp / "probe").exists() else []
        output = ((tmp / "out").read_bytes() + (tmp / "err").read_bytes()).decode("utf-8", "replace")
        return (code, log, (tmp / "out").read_bytes().decode("utf-8", "replace"),
                (tmp / "err").read_bytes().decode("utf-8", "replace"), probed, output)


def reference_probe(lines: list, pinned: tuple, stub: str, extra: dict, probe: tuple) -> list:
    """The probe line of the Python stub stub run by bash -c, a shell that neither sets nor unsets
    a name of probe, in a stub tree with the environment of run_case and extra: what a command
    inherits from a script that leaves those names alone, as the script did before select mode."""
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        env = make_tree(tmp, lines, True, pinned[0])
        env.update({"RUN_ALL_CHECKS_CODES": "", "CLAUDE_STUB_VERSION": pinned[1], "CLAUDE_STUB_FAIL": ""})
        env.update(extra)
        env["RUN_ALL_CHECKS_PROBE"] = str(tmp / "probe")
        env["RUN_ALL_CHECKS_PROBE_NAMES"] = " ".join(probe)
        (tmp / "log").write_text("", encoding="utf-8")
        subprocess.run(["bash", "-c", f"python3 -I {stub}"], cwd=tmp, env=env, stdin=subprocess.DEVNULL,
                       capture_output=True, timeout=300)
        return (tmp / "probe").read_text(encoding="utf-8").splitlines() if (tmp / "probe").exists() else []


def calls(log: list) -> list:
    return [entry.rsplit("|", 1)[0] for entry in log]


def piped(log: list) -> list:
    """The calls whose standard output or standard error was a pipe, apart from claude --version,
    whose output the script reads."""
    return [e.rsplit("|", 1)[0] for e in log if e.rsplit("|", 1)[1] != "00" and not e.startswith("claude|--version|")]


def script_units(path: Path = SCRIPT) -> list:
    """The run lines of the script at path, in order: its command lines but the claude validations
    of plugin_manifests, for which the run line plugin_manifests stands."""
    return command_lines(path.read_bytes().decode("utf-8"), validations=False)


def serial_output(run_lines: list, rcs: dict) -> str:
    """The standard output of a run with no argument in which each run line exits with its status
    in rcs, or 0, and prints nothing: what the script printed before select mode."""
    out, failed = [], []
    for line in run_lines:
        out.append(f"==> {line}\n")
        if rcs.get(line, 0):
            out.append(f"==> exit {rcs[line]}: {line}\n")
            failed.append(f"  {line} (exit {rcs[line]})\n")
    if failed:
        return "".join(out) + f"==> {len(failed)} of the commands failed:\n" + "".join(failed)
    return "".join(out) + "==> every command passed\n"


# The variables of the state of select mode, which the script unsets before it sets them, and the
# environment name of an exported function of select mode.
STATE_NAMES = ("select_roster", "select_chosen", "select_ran", "select_text", "select_name", "select_entry",
               "select_rc", "select_py")
EXPORTED_FUNCTION = "BASH_FUNC_select_run%%"
# The names that no command of the script may inherit in select mode.
PROBED = (*STATE_NAMES, EXPORTED_FUNCTION)
# The variables of an earlier draft of select mode, which the script does not read: set, they change
# nothing, and each command inherits them unchanged.
LEGACY = ("RUN_ALL_CHECKS_SELECT", "RUN_ALL_CHECKS_STATUS")
# The names whose values a command of the script must inherit unchanged with no argument, as it did
# before select mode: those of PROBED, of LEGACY and select_mode, a name of the form select_ and a
# word that the script does not use.
DEFAULT_PROBED = ("select_mode", *PROBED, *LEGACY)
# A file that BASH_ENV names, whose function python3 stands in for the command when the script runs
# python3 -I -c with the action and the path that the case pattern WHICH matches, as
# "read:*/run_all_checks.sh": it prints 5 bytes and returns 1, as a read that fails after 5 bytes
# does; it runs python3 otherwise, as for a command of a run line.
READ_FAILS = (
    "python3() {\n"
    "  case ${1-}:${2-}:${4-}:${5-} in\n"
    "    -I:-c:WHICH) builtin printf '%s' 12345; return 1 ;;\n"
    "  esac\n"
    "  command python3 \"$@\"\n"
    "}\n"
)
# A file that BASH_ENV names, whose function cd fails.
CD_FAILS = "cd() { return 1; }\n"
# A file that BASH_ENV names, whose function [ appends the arguments of each call that the script
# makes, not a stub, as 1 line to the file that RUN_ALL_CHECKS_BRACKETS names, then runs the builtin [.
BRACKETS = (
    "[() {\n"
    "  case $0 in\n"
    "    */run_all_checks.sh) builtin printf '%s\\n' \"$*\" >> \"$RUN_ALL_CHECKS_BRACKETS\" ;;\n"
    "  esac\n"
    "  builtin [ \"$@\"\n"
    "}\n"
)


def pass_line(total: int) -> str:
    """The fixed last line of a select-mode run that exits 3."""
    return f"run_all_checks: select-v1: {total} of {total} selected commands passed\n"


def fail_line(entries: list, total: int) -> str:
    """The fixed last line of a select-mode run that exits 1, naming the failed entries."""
    return f"run_all_checks: select-v1: {len(entries)} of {total} selected commands failed: {'; '.join(entries)}\n"


def select_output(chosen: list, rcs: dict, never=(), says=None) -> str:
    """The standard output of a select-mode run in which the run lines of chosen ran, in order,
    each exiting with its status in rcs, or 0, and printing its text in says, or nothing, and the
    lines of never were selected and never ran."""
    out, failed = [], []
    for line in chosen:
        out.append(f"==> {line}\n")
        out.append((says or {}).get(line, ""))
        if rcs.get(line, 0):
            out.append(f"==> exit {rcs[line]}: {line}\n")
            failed.append(f"{line} (exit {rcs[line]})")
    out += [f"==> never run: {line}\n" for line in never]
    failed += [f"{line} (selected, never run)" for line in never]
    total = len(chosen) + len(never)
    if failed:
        return ("".join(out) + f"==> {len(failed)} of the commands failed:\n" + "".join(f"  {f}\n" for f in failed)
                + fail_line(failed, total))
    return "".join(out) + "==> every selected command passed\n" + pass_line(total)


def bash_q(text: str) -> str:
    """text as bash's printf %q writes the arguments of these cases."""
    if text == "":
        return "''"
    if any(ord(c) < 32 or ord(c) == 127 for c in text):
        body = text.replace("\\", "\\\\").replace("'", "\\'")
        body = body.replace("\t", "\\t").replace("\r", "\\r").replace("\n", "\\n")
        return f"$'{body}'"
    return "".join("\\" + c if c in " '\"\\|&;()<>!{}*[?]^$`," else c for c in text)


# The time, in nanoseconds since the epoch, that run_select gives each watched entry before a run,
# so that an entry created, removed or renamed in a folder during the run, even one removed again
# before the run ends, leaves that folder with another modification time.
PAST_NS = 1_000_000_000 * 10 ** 9


def entries(folder: Path, settle: bool = False) -> dict:
    """The modification time in nanoseconds of folder, as ".", and of each path below it, relative
    to it, symbolic links not followed. With settle, each of them is first given PAST_NS."""
    found = {}
    for root, dirs, files in os.walk(folder):
        for name in [".", *dirs, *files] if root == str(folder) else [*dirs, *files]:
            path = os.path.join(root, name)
            if settle:
                os.utime(path, ns=(PAST_NS, PAST_NS), follow_symlinks=False)
            found[os.path.relpath(path, folder)] = os.lstat(path).st_mtime_ns
    return found


def run_select(lines: list, pinned: tuple, args: tuple, codes: str = "", script=None, extra=None, bare=(),
               start: str = "root", from_stdin: bool = False, probe=(), bash_env=None, say=None,
               stdout_closed: bool = False, sigpipe: str = "default") -> SimpleNamespace:
    """Run the script with the arguments args in a stub tree and return its result: code (the exit
    status, negative for a signal, or "timed out"), log, out, err, probed (the probe lines),
    injected (whether a file named injected appeared in the tree or the working folder) and changed
    (for the tree, the working folder and the temporary folder, the entries that the run added,
    removed or gave another modification time, the folder itself as "."). Before the run, the tree,
    the working folder and the temporary folder and every entry below them get the modification
    time PAST_NS, so a file that the run creates and removes again in 1 of those folders still
    changes the time of that folder. The log, the output and the file that BASH_ENV names are kept
    in a folder of their own, outside the tree, and TMPDIR names an empty folder of its own.

    script is the bytes to run in place of the script; extra maps further variables of the
    environment to their values; bare, when not empty, names the only commands that PATH holds;
    start is where the script is started from: root, the tree, by its absolute path; slash, the
    folder /, by its absolute path; tools, the tools folder, as run_all_checks.sh; cdpath, the tree,
    as tools/run_all_checks.sh, with CDPATH naming another folder that holds a tools folder;
    scratch, an empty folder of its own, by its absolute path; or devnull, the tree, through bash -c
    with $0 set to /dev/null, a character device, which sources the script by its absolute path, so
    that the script opens /dev/null as its own file. With from_stdin, bash reads the
    script from its standard input, given args through -s. probe is as for run_case; bash_env is
    the text of a file that BASH_ENV names; say maps a run line to the text that its stub prints.
    With stdout_closed, the standard output is a pipe whose reading end is closed, and SIGPIPE is
    at its default or, with sigpipe ignore, ignored."""
    with tempfile.TemporaryDirectory() as name, tempfile.TemporaryDirectory() as held_name, \
            tempfile.TemporaryDirectory() as work_name, tempfile.TemporaryDirectory() as temp_name:
        tmp, held, work, temp = Path(name), Path(held_name), Path(work_name), Path(temp_name)
        env = make_tree(tmp, lines, True, pinned[0], script)
        env.update({"RUN_ALL_CHECKS_CODES": codes, "CLAUDE_STUB_VERSION": pinned[1], "CLAUDE_STUB_FAIL": "",
                    "RUN_ALL_CHECKS_LOG": str(held / "log"), "TMPDIR": str(temp)})
        if bare:
            (held / "bare").mkdir()
            for command in bare:
                (held / "bare" / command).symlink_to(os.path.realpath(tmp / "bin" / command))
            env["PATH"] = str(held / "bare")
        env.update(extra or {})
        if probe:
            env["RUN_ALL_CHECKS_PROBE"] = str(held / "probe")
            env["RUN_ALL_CHECKS_PROBE_NAMES"] = " ".join(probe)
        if say:
            line, text = next(iter(say.items()))
            env["RUN_ALL_CHECKS_SAY"] = f"{stub_name(line)[0]}={text}"
        if bash_env is not None:
            (held / "bash-env").write_text(bash_env, encoding="utf-8")
            env["BASH_ENV"] = str(held / "bash-env")
        (held / "log").write_text("", encoding="utf-8")
        argv, cwd = ["bash", str(tmp / "tools" / "run_all_checks.sh"), *args], tmp
        if from_stdin:
            argv = ["bash", "-s", *args]
        elif start == "slash":
            cwd = Path("/")
        elif start == "tools":
            argv, cwd = ["bash", "run_all_checks.sh", *args], tmp / "tools"
        elif start == "cdpath":
            (tmp / "elsewhere" / "tools").mkdir(parents=True)
            env["CDPATH"] = str(tmp / "elsewhere")
            argv = ["bash", "tools/run_all_checks.sh", *args]
        elif start == "scratch":
            cwd = work
        elif start == "devnull":
            argv = ["bash", "-c", f'. {shlex.quote(str(tmp / "tools" / "run_all_checks.sh"))} "$@"', "/dev/null",
                    *args]
        watched = {"the tree": tmp, "the working folder": work, "the temporary folder": temp}
        before = {where: entries(folder, settle=True) for where, folder in watched.items()}

        def limit():
            if stdout_closed and sigpipe == "ignore":
                signal.signal(signal.SIGPIPE, signal.SIG_IGN)
            else:
                signal.signal(signal.SIGPIPE, signal.SIG_DFL)

        with open(held / "out", "wb") as out, open(held / "err", "wb") as err, \
                open(tmp / "tools" / "run_all_checks.sh", "rb") if from_stdin else open(os.devnull, "rb") as stdin:
            try:
                if stdout_closed:
                    reader, writer = os.pipe()
                    os.close(reader)
                    try:
                        code = subprocess.run(argv, cwd=cwd, env=env, stdin=stdin, stdout=writer, stderr=err,
                                              timeout=300, preexec_fn=limit).returncode
                    finally:
                        os.close(writer)
                else:
                    code = subprocess.run(argv, cwd=cwd, env=env, stdin=stdin, stdout=out, stderr=err,
                                          timeout=300, preexec_fn=limit).returncode
            except subprocess.TimeoutExpired:
                code = "timed out"
        after = {where: entries(folder) for where, folder in watched.items()}
        log = (held / "log").read_text(encoding="utf-8").splitlines()
        log = [re.sub(r"plugin validate \S+/skills --strict", "plugin validate STAGED --strict", l) for l in log]
        return SimpleNamespace(
            code=code, log=log,
            out=(held / "out").read_bytes().decode("utf-8", "replace"),
            err=(held / "err").read_bytes().decode("utf-8", "replace"),
            probed=(held / "probe").read_text(encoding="utf-8").splitlines() if (held / "probe").exists() else [],
            injected=(tmp / "injected").exists() or (work / "injected").exists(),
            changed={where: (sorted(after[where].keys() - before[where].keys()),
                             sorted(before[where].keys() - after[where].keys()),
                             sorted(p for p in after[where].keys() & before[where].keys()
                                    if after[where][p] != before[where][p]))
                     for where in before if after[where] != before[where]})


def select_refusals(first: str, middle: str, claude_line: str) -> tuple:
    """The select-mode invocations that the script must refuse before it runs anything: (label,
    keyword arguments of run_select, the cause that it must give)."""
    unknown = "python3 -I tools/no-such-check.py"
    original = SCRIPT.read_bytes()
    no_run = original.replace(b"\nrun ", b"\n#run ")
    # A NUL byte in the comment line before "# Select mode.", which bash reads past, as it runs a
    # script that starts with #! when its first 2 lines hold no NUL byte.
    with_nul = original.replace(b"\n#\n# Select mode.", b"\n# \0\n# Select mode.", 1)
    selects = ("select", middle)
    return (
        ("select alone, which selects no run line", {"args": ("select",)}, "it selects no run line"),
        ("a first argument other than select", {"args": ("selected", middle)}, "argument 1 is selected, not select"),
        ("a run line given without select", {"args": (middle,)}, f"argument 1 is {bash_q(middle)}, not select"),
        ("an empty first argument", {"args": ("", middle)}, "argument 1 is '', not select"),
        ("select given twice", {"args": ("select", "select")}, "argument 2 is no run line of this script: select"),
        ("an unknown argument after a valid one", {"args": (*selects, unknown)},
         f"argument 3 is no run line of this script: {bash_q(unknown)}"),
        ("an argument that repeats an earlier one", {"args": (*selects, first, middle)},
         f"argument 4 repeats an earlier argument: {bash_q(middle)}"),
        ("an empty argument", {"args": (*selects, "")}, "argument 3 is no run line of this script: ''"),
        ("a claude validation of plugin_manifests, which is no run line", {"args": ("select", claude_line)},
         f"argument 2 is no run line of this script: {bash_q(claude_line)}"),
        ("a run line ending in a space", {"args": ("select", middle + " ")},
         f"argument 2 is no run line of this script: {bash_q(middle + ' ')}"),
        ("a run line ending in a carriage return", {"args": ("select", middle + "\r")},
         f"argument 2 is no run line of this script: {bash_q(middle + chr(13))}"),
        ("a run line with its word run", {"args": ("select", "run " + middle)},
         f"argument 2 is no run line of this script: {bash_q('run ' + middle)}"),
        ("a run line, a line feed and another run line in 1 argument", {"args": ("select", f"{first}\n{middle}")},
         f"argument 2 is no run line of this script: {bash_q(first + chr(10) + middle)}"),
        ("arguments that a shell would expand", {"args": ("select", "$(: > injected)", "`: > injected`")},
         f"argument 2 is no run line of this script: {bash_q('$(: > injected)')}"),
        ("an unknown argument that the environment presets as a run line",
         {"args": ("select", unknown), "extra": {"select_roster": unknown}},
         f"argument 2 is no run line of this script: {bash_q(unknown)}"),
        ("a PATH without python3, which select mode needs", {"args": selects, "bare": ("bash",)},
         "it cannot run python3 -I, which select mode needs"),
        ("a script read from standard input, which has no file of its own", {"args": selects, "from_stdin": True},
         "it cannot read this script's own file"),
        # A read of /dev/null gets no byte, so without the check of a regular file the cause would be
        # that it read no run line; a pipe or a folder fails its read with or without that check.
        ("a script whose $0 names /dev/null, which is not a regular file", {"args": selects, "start": "devnull"},
         "it cannot read this script's own file"),
        ("a script with no run line", {"args": selects, "script": no_run},
         "it read no run line from this script's own file"),
        ("a script with a NUL byte", {"args": selects, "script": with_nul}, "it cannot read this script's own file"),
        ("a read of the script's own file that fails after 5 bytes",
         {"args": selects, "bash_env": READ_FAILS.replace("WHICH", "read:*/run_all_checks.sh")},
         "it cannot read this script's own file"),
        ("a cd that fails", {"args": selects, "bash_env": CD_FAILS}, "it cannot enter the repository root"),
    )


# The entry of SELECT_CASES that stands for 1 case per run line of the script, the run line alone,
# whose identity is "select mode with only " and the line as Python writes it with repr.
ONLY_EACH = "select mode with only each run line"
# Every select-mode case, by the identity that it records in the ledger when it has run: the 1 table
# of them. Under REQUIRE_FLAG, where the probe finds select mode runnable, the test fails unless the
# cases that ran are exactly these, each once, and names each case that did not run.
SELECT_CASES = (
    ONLY_EACH,
    "select mode with every run line, in reverse order",
    "select mode with 3 lines, 2 of them failing",
    "select mode on a PATH that holds only bash and python3, as select mode runs builtins and python3 -I only",
    "select mode started from the folder / by its absolute path",
    "select mode started from its own folder as run_all_checks.sh",
    "select mode started as tools/run_all_checks.sh with CDPATH naming another tools folder",
    "select mode with a copy of the script whose last line ends in no line feed",
    "select mode started from an empty working folder",
    "select mode where a selected stub prints the pass form and exits 7",
    "select mode where a selected line never runs",
    "select mode with a standard output that nothing reads, SIGPIPE ignore",
    "select mode with a standard output that nothing reads, SIGPIPE default",
    "variables of select mode and of its earlier draft preset in the environment of a run with no argument",
    "a function [ that BASH_ENV defines, in a run with no argument",
    "variables of select mode and of its earlier draft preset in the environment of a select-mode run",
    "select mode refusing select alone, which selects no run line",
    "select mode refusing a first argument other than select",
    "select mode refusing a run line given without select",
    "select mode refusing an empty first argument",
    "select mode refusing select given twice",
    "select mode refusing an unknown argument after a valid one",
    "select mode refusing an argument that repeats an earlier one",
    "select mode refusing an empty argument",
    "select mode refusing a claude validation of plugin_manifests, which is no run line",
    "select mode refusing a run line ending in a space",
    "select mode refusing a run line ending in a carriage return",
    "select mode refusing a run line with its word run",
    "select mode refusing a run line, a line feed and another run line in 1 argument",
    "select mode refusing arguments that a shell would expand",
    "select mode refusing an unknown argument that the environment presets as a run line",
    "select mode refusing a PATH without python3, which select mode needs",
    "select mode refusing a script read from standard input, which has no file of its own",
    "select mode refusing a script whose $0 names /dev/null, which is not a regular file",
    "select mode refusing a script with no run line",
    "select mode refusing a script with a NUL byte",
    "select mode refusing a read of the script's own file that fails after 5 bytes",
    "select mode refusing a cd that fails",
)


def select_registry(run_lines: list) -> list:
    """The identities of SELECT_CASES, ONLY_EACH given as 1 identity per run line of run_lines."""
    return [identity for entry in SELECT_CASES
            for identity in ([f"select mode with only {line!r}" for line in run_lines] if entry == ONLY_EACH
                             else [entry])]


def select_ledger(failures: list, executed: list, run_lines: list) -> None:
    """Compare executed, the identities of the select-mode cases that ran, with select_registry of
    run_lines, adding 1 failure, which names the phase and the case, for each registered case that
    did not run, for each case that ran but is not registered, and for each case that ran more than
    once."""
    registered = select_registry(run_lines)
    for identity in registered:
        if identity not in executed:
            failures.append(f"{SELECT_LABEL}: {REQUIRE_FLAG} requires each case of SELECT_CASES, but this one did "
                            f"not run: {identity}")
    for identity in dict.fromkeys(executed):
        if identity not in registered:
            failures.append(f"{SELECT_LABEL}: this case ran, but SELECT_CASES does not hold it: {identity}")
        elif executed.count(identity) > 1:
            failures.append(f"{SELECT_LABEL}: this case ran {executed.count(identity)} times, not once: {identity}")


def select_behaviour(lines: list, failures: list, pinned: tuple, executed: list) -> int:
    """The select-mode cases, and the cases of variables of select mode preset in the environment,
    each adding its identity to executed once it has run; the count of cases run."""
    run_lines = script_units()
    stubs = [line for line in run_lines if stub_name(line) is not None]
    claude = [line for line in lines if line.startswith("claude ")]
    if not stubs or not claude or "plugin_manifests" not in run_lines:
        failures.append("tools/run_all_checks.sh has no run line to stub, no claude validation or no "
                        "plugin_manifests, so the select-mode cases cannot run")
        return 0
    first, middle, last = stubs[0], stubs[len(stubs) // 2], stubs[-1]
    before = len(executed)

    def check(label, result, chosen, rcs=None, exit_code=3, never=(), says=None):
        # The case has run: result holds what the script did.
        executed.append(label)
        rcs = rcs or {}
        ordered = [line for line in run_lines if line in chosen]
        want = expected_calls(ordered)
        if result.code != exit_code:
            failures.append(f"{label}: the script exits {result.code}, not {exit_code}\n"
                            f"{(result.out + result.err)[-2000:]}")
        if calls(result.log) != want:
            failures.append(f"{label}: the calls are {calls(result.log)!r}, not {want!r}")
        if piped(result.log):
            failures.append(f"{label}: a pipe reached {piped(result.log)!r}")
        wanted = select_output(ordered, rcs, never, says)
        if result.out != wanted:
            failures.append(f"{label}: the standard output is {result.out[-2000:]!r}, not {wanted[-2000:]!r}")
        if result.err:
            failures.append(f"{label}: the standard error is {result.err[-2000:]!r}, not empty")

    # Select mode has no mandatory checks: each run line alone runs that command and no other, and
    # the last line is the pass form of 1 selected command.
    for line in run_lines:
        check(f"select mode with only {line!r}", run_select(lines, pinned, ("select", line)), [line])

    check("select mode with every run line, in reverse order",
          run_select(lines, pinned, ("select", *reversed(run_lines))), run_lines)

    chosen = [first, "plugin_manifests", last]
    result = run_select(lines, pinned, ("select", *chosen), codes=f"{stub_name(first)[0]}=1 {stub_name(last)[0]}=2")
    check("select mode with 3 lines, 2 of them failing", result, chosen, {first: 1, last: 2}, exit_code=1)

    check("select mode on a PATH that holds only bash and python3, as select mode runs builtins and python3 -I only",
          run_select(lines, pinned, ("select", first, last), bare=("bash", "python3")), [first, last])

    for start, how in (("slash", "from the folder / by its absolute path"),
                       ("tools", "from its own folder as run_all_checks.sh"),
                       ("cdpath", "as tools/run_all_checks.sh with CDPATH naming another tools folder")):
        check(f"select mode started {how}", run_select(lines, pinned, ("select", first, last), start=start),
              [first, last])

    check("select mode with a copy of the script whose last line ends in no line feed",
          run_select(lines, pinned, ("select", middle), script=SCRIPT.read_bytes().rstrip(b"\n")), [middle])

    # Select mode writes no file: a run from an empty working folder leaves that folder, its
    # temporary folder and the tree as they were, the modification time of each folder included, so
    # a file created and removed again during the run is found too.
    label = "select mode started from an empty working folder"
    result = run_select(lines, pinned, ("select", middle), start="scratch")
    check(label, result, [middle])
    if result.changed:
        failures.append(f"{label}: the run added, removed or changed these entries (added, removed, changed): "
                        f"{result.changed!r:.1000}")

    # The verdict is the exit status: a stub that prints the pass form and fails leaves the
    # failure form as the last line, while a search of the output would find the pass form.
    label = "select mode where a selected stub prints the pass form and exits 7"
    result = run_select(lines, pinned, ("select", middle), codes=f"{stub_name(middle)[0]}=7",
                        say={middle: pass_line(1)})
    check(label, result, [middle], {middle: 7}, exit_code=1, says={middle: pass_line(1)})
    tail = result.out.splitlines(True)[-1:] or [""]
    if tail[0] != fail_line([f"{middle} (exit 7)"], 1) or pass_line(1) not in result.out.splitlines(True):
        failures.append(f"{label}: the last line is {tail[0]!r}, not the failure form naming {middle!r}, or the "
                        "output does not hold the pass form that the stub printed")

    label = "select mode where a selected line never runs"
    spaced = first.replace(" ", "  ", 1)
    original = SCRIPT.read_bytes()
    script = original.replace(f"\nrun {first}\n".encode(), f"\nrun {spaced}\n".encode(), 1)
    if script == original:
        failures.append(f"{label}: the run line {first!r} is not in the script, so the case cannot run")
    else:
        # A preset select_ran naming the line would hide that it never ran.
        result = run_select(lines, pinned, ("select", spaced), script=script, extra={"select_ran": spaced})
        check(label, result, [], exit_code=1, never=(spaced,))

    # The pass needs its last line: a run whose output cannot be written never exits 3. With SIGPIPE
    # ignored, bash names each write that fails on standard error, and that is all it holds.
    for sigpipe, wanted_code, wanted_calls in (("ignore", 1, expected_calls([middle])), ("default", -signal.SIGPIPE, [])):
        label = f"select mode with a standard output that nothing reads, SIGPIPE {sigpipe}"
        result = run_select(lines, pinned, ("select", middle), stdout_closed=True, sigpipe=sigpipe)
        executed.append(label)
        noted = result.err.splitlines()
        if sigpipe == "ignore":
            unexpected = [l for l in noted if not l.endswith(": printf: write error: Broken pipe")]
        else:
            unexpected = noted
        if result.code != wanted_code or calls(result.log) != wanted_calls or unexpected:
            failures.append(f"{label}: the script exits {result.code} with the calls {calls(result.log)!r} and the "
                            f"standard error {result.err[-500:]!r}, not {wanted_code} with {wanted_calls!r} and "
                            f"{'only failed writes' if sigpipe == 'ignore' else 'none'}")

    preset = {name: "preset" for name in STATE_NAMES}
    preset.update({"select_mode": "1", "select_chosen": first, "select_ran": first, EXPORTED_FUNCTION: "() { :; }",
                   "RUN_ALL_CHECKS_SELECT": "/no-such-folder/select", "RUN_ALL_CHECKS_STATUS": "/no-such-folder/status"})
    python = [l for l in run_lines if stub_name(l) is not None and stub_name(l)[0].endswith(".py")]

    label = "variables of select mode and of its earlier draft preset in the environment of a run with no argument"
    code, log, out, err, probed, _ = run_case(lines, pinned, extra=preset, probe=DEFAULT_PROBED)
    executed.append(label)
    if code != 0 or calls(log) != expected_calls(lines) or out != serial_output(run_lines, {}) or err or piped(log):
        failures.append(f"{label}: the script exits {code} with the calls {calls(log)!r}, not 0 with every command "
                        f"once in order and the output of a run with no argument\n{(out + err)[-2000:]}")
    reference = reference_probe(lines, pinned, stub_name(python[0])[0], preset, DEFAULT_PROBED)
    seen = reference[0].split("|", 1)[1] if len(reference) == 1 else None
    every = sorted(n for n in DEFAULT_PROBED if n in preset)
    if seen is None or sorted(e.split("=")[0] for e in seen.split("|")[1].split(",") if e) != every \
            or seen.split("|")[0]:
        failures.append(f"{label}: a stub run by bash -c noted {reference!r:.500}, not each preset name, so the "
                        "comparison cannot run")
    elif len(probed) != len(python) or any(e.split("|", 1)[1] != seen for e in probed):
        changed = [e for e in probed if e.split("|", 1)[1] != seen]
        failures.append(f"{label}: the Python stubs inherited {changed[:3]!r:.1000}, or {len(probed)} probe lines, "
                        f"not {len(python)}, were written, where a stub run by bash -c inherits {seen!r:.500}")

    # With no argument, a function [ sees exactly the calls that the script made before select mode:
    # the test of each run line's status, the test of the pin in plugin_manifests and the test of
    # the failures at the end, so the tests of the mode make no call of [.
    label = "a function [ that BASH_ENV defines, in a run with no argument"
    wanted = [entry for line in run_lines
              for entry in ([f"-z {pinned[1]} ]"] if line == "plugin_manifests" else []) + ["0 -ne 0 ]"]]
    wanted.append("0 -gt 0 ]")
    with tempfile.TemporaryDirectory() as name:
        (Path(name) / "bash-env").write_text(BRACKETS, encoding="utf-8")
        (Path(name) / "brackets").write_text("", encoding="utf-8")
        code, log, out, err, _, _ = run_case(lines, pinned, extra={
            "BASH_ENV": str(Path(name) / "bash-env"), "RUN_ALL_CHECKS_BRACKETS": str(Path(name) / "brackets")})
        noted = (Path(name) / "brackets").read_text(encoding="utf-8").splitlines()
    executed.append(label)
    if code != 0 or calls(log) != expected_calls(lines) or out != serial_output(run_lines, {}) or err \
            or noted != wanted:
        failures.append(f"{label}: the script exits {code} with the calls {calls(log)[:3]!r} and the function [ "
                        f"notes {noted[:3]!r:.300} ... {noted[-3:]!r:.300} ({len(noted)} calls), not 0 with every "
                        f"command once in order, the output of a run with no argument and the {len(wanted)} calls "
                        f"{wanted[:3]!r} ... {wanted[-3:]!r} that the script made before select mode\n"
                        f"{(out + err)[-1000:]}")

    label = "variables of select mode and of its earlier draft preset in the environment of a select-mode run"
    result = run_select(lines, pinned, ("select", first, last), extra=preset, probe=(*PROBED, *LEGACY))
    check(label, result, [first, last])
    kept = ",".join(f"{n}={preset[n].encode().hex()}" for n in LEGACY)
    ran = [l for l in (first, last) if l in python]
    wrong = [e for e in result.probed if e.split("|", 1)[1] != f"|{kept}"]
    if len(result.probed) != len(ran) or wrong:
        failures.append(f"{label}: the Python stubs noted {wrong!r:.1000}, or {len(result.probed)} probe lines, not "
                        f"{len(ran)}, were written, where each must inherit no file descriptor above 2, no name of "
                        f"{PROBED!r} and each of {LEGACY!r} unchanged")

    for label, kwargs, cause in select_refusals(first, middle, claude[0]):
        label = f"select mode refusing {label}"
        result = run_select(lines, pinned, **kwargs)
        executed.append(label)
        if result.code != 2 or calls(result.log) or result.out:
            failures.append(f"{label}: the script exits {result.code} with the calls {calls(result.log)!r} and the "
                            f"output {result.out[-500:]!r}, not 2 with neither\n{result.err[-2000:]}")
        wanted_err = f"run_all_checks: select mode refused: {cause}\n"
        if result.err != wanted_err:
            failures.append(f"{label}: the standard error is {result.err[-2000:]!r}, not {wanted_err!r}")
        if result.injected:
            failures.append(f"{label}: an argument was run as shell text")
    return len(executed) - before


def behaviour(lines: list, failures: list, pinned: tuple, strict: bool = False) -> int:
    """The 10 behaviour cases, with the checks of main, which look for the lines that name a failed
    command in the standard output and the standard error together; with strict, as under
    REQUIRE_FLAG, each case also requires the whole standard output and standard error."""
    cases = 0
    stubs = [l for l in lines if stub_name(l) is not None]
    if not stubs:
        failures.append("tools/run_all_checks.sh has no command line to stub")
        return 0
    want = expected_calls(lines)
    run_lines = script_units()

    def exact(label, out, err, rcs, wanted_err=""):
        if not strict:
            return
        wanted = serial_output(run_lines, rcs)
        if out != wanted:
            failures.append(f"{label}: the standard output is {out[-2000:]!r}, not {wanted[-2000:]!r}")
        if err != wanted_err:
            failures.append(f"{label}: the standard error is {err[-2000:]!r}, not {wanted_err!r}")

    cases += 1
    code, log, out, err, _, output = run_case(lines, pinned)
    if code != 0:
        failures.append(f"every command passing: the script exits {code}, not 0\n{output[-2000:]}")
    if calls(log) != want:
        failures.append(f"every command passing: the calls are {calls(log)!r}, not {want!r}")
    exact("every command passing", out, err, {})
    if piped(log):
        failures.append(f"every command passing: a pipe reached {piped(log)!r}")

    cases += 1
    code, log, out, err, _, output = run_case(lines, pinned, cdpath=True)
    label = "a CDPATH naming another tools folder"
    if code != 0 or calls(log) != want:
        failures.append(f"{label}: the script exits {code} with the calls "
                        f"{calls(log)!r}, not 0 with every command once in order\n{output[-2000:]}")
    exact(label, out, err, {})
    if piped(log):
        failures.append(f"{label}: a pipe reached {piped(log)!r}")

    for status, line in ((1, stubs[0]), (2, stubs[len(stubs) // 2]), (3, stubs[-1])):
        cases += 1
        name = stub_name(line)[0]
        code, log, out, err, _, output = run_case(lines, pinned, codes=f"{name}={status}")
        label = f"{name} exiting {status}"
        if code != 1:
            failures.append(f"{label}: the script exits {code}, not 1")
        if calls(log) != want:
            failures.append(f"{label}: the calls are {calls(log)!r}, not every command once in order")
        if f"==> exit {status}: {line}" not in output or f"  {line} (exit {status})" not in output:
            failures.append(f"{label}: the output does not name the failed command {line!r}")
        exact(label, out, err, {line: status})
        if piped(log):
            failures.append(f"{label}: a pipe reached {piped(log)!r}")

    plugin = [l for l in lines if l == "plugin_manifests"]
    for folder, pattern in VALIDATIONS:
        cases += 1
        code, log, out, err, _, output = run_case(lines, pinned, fail=pattern)
        label = f"a validation of {folder} exiting 1"
        if code != 1:
            failures.append(f"{label}: the script exits {code}, not 1")
        if calls(log) != want or not plugin:
            failures.append(f"{label}: the calls are {calls(log)!r}, not every command and validation once in "
                            "order, or no plugin_manifests runs")
        if "==> exit 1: plugin_manifests" not in output or "  plugin_manifests (exit 1)" not in output:
            failures.append(f"{label}: the output does not name plugin_manifests as failed")
        exact(label, out, err, {"plugin_manifests": 1})
        if piped(log):
            failures.append(f"{label}: a pipe reached {piped(log)!r}")

    for label, kwargs, wanted_err in (
            ("a claude reporting another version", {"version": pinned[1] + "1"},
             f"run_all_checks: claude --version reports {pinned[1]}1 (Claude Code), not the pinned {pinned[1]}\n"),
            ("no claude", {"claude": False},
             f"run_all_checks: claude is not installed; install @anthropic-ai/claude-code@{pinned[1]}\n")):
        cases += 1
        code, log, out, err, _, output = run_case(lines, pinned, **kwargs)
        validations = [c for c in calls(log) if c.startswith("claude|plugin validate")]
        if code != 1:
            failures.append(f"{label}: the script exits {code}, not 1")
        if validations or not plugin:
            failures.append(f"{label}: the script ran {validations!r}, or runs no plugin_manifests")
        if "==> exit 1: plugin_manifests" not in output:
            failures.append(f"{label}: the output does not name plugin_manifests as failed")
        exact(label, out, err, {"plugin_manifests": 1}, wanted_err)
        others = [c for c in calls(log) if not c.startswith("claude|")]
        if others != [c for c in want if not c.startswith("claude|")]:
            failures.append(f"{label}: the other commands did not all run once in order")
        if piped(log):
            failures.append(f"{label}: a pipe reached {piped(log)!r}")
    return cases


# Files that this test cannot read, 1 of each kind: (file name, its bytes, or None for a folder of
# that name). Each must add exactly 1 failure, which names it, and no run step.
UNREADABLE = (
    ("folder.yml", None),
    ("not-utf-8.yml", b"on: pull_request\njobs: {}\n# \xff\n"),
    ("not-yaml.yml", b"on: [pull_request\n"),
    ("document-list.yml", b"- on: pull_request\n"),
    ("no-on.yml", b"jobs: {}\n"),
    ("jobs-list.yml", b"on: pull_request\njobs:\n  - check\n"),
    ("job-list.yml", b"on: pull_request\njobs:\n  check:\n    - run: x\n"),
    ("steps-text.yml", b"on: pull_request\njobs:\n  check:\n    steps: echo x\n"),
    ("step-text.yml", b"on: pull_request\njobs:\n  check:\n    steps:\n      - echo x\n"),
)
# Files of UNREADABLE from which read_pin must take no pin: a folder, which it cannot read, and a
# file with no CLAUDE_CODE_VERSION line. Each must add exactly 1 failure, which names it.
NO_PIN = ("folder.yml", "no-on.yml")
# Files from which the sed of plugin_manifests takes no pin or 2, though a reading that ignored a
# carriage return, took a version that starts with a dot or took the first match would take 1, each
# a file name and its bytes. read_pin must take no pin from each, adding exactly 1 failure, which
# names the file.
SED_NO_PIN = (
    ("crlf.yml", b'env:\r\n  CLAUDE_CODE_VERSION: "2.1.310"\r\n'),
    ("dot-first.yml", b'env:\n  CLAUDE_CODE_VERSION: ".2.1"\n'),
    ("two-pins.yml", b'env:\n  CLAUDE_CODE_VERSION: "2.1.310"\n  CLAUDE_CODE_VERSION: "2.1.311"\n'),
)
# A script whose lines hold a carriage return and a vertical tab, which bash keeps inside a line,
# and the command lines that script_lines must read from it.
SCRIPT_CASE = (b"run python3 -I tools/x.py\r\nrun bash tools/y.sh\x0bz\n",
               ["python3 -I tools/x.py\r", "bash tools/y.sh\x0bz"])
# Paths that workflow_steps cannot list as a folder, 1 of each kind: (name, the bytes of a file of
# that name, or None for a path that names nothing). Each must add exactly 1 failure, which names
# it, and no run step.
UNLISTABLE = (("no-folder", None), ("file-folder", b"on: pull_request\n"))
READING_CASES = len(UNREADABLE) + len(NO_PIN) + len(SED_NO_PIN) + len(UNLISTABLE) + 1


def reading(failures: list) -> int:
    """Run workflow_steps on a folder that holds the files of UNREADABLE and on each path of
    UNLISTABLE in a folder below it, read_pin on each file of NO_PIN in it and of SED_NO_PIN in
    another folder below it, and script_lines on the script of SCRIPT_CASE."""
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        for file_name, data in UNREADABLE:
            if data is None:
                (folder / file_name).mkdir()
            else:
                (folder / file_name).write_bytes(data)
        (folder / "pins").mkdir()
        for file_name, data in SED_NO_PIN:
            (folder / "pins" / file_name).write_bytes(data)
        for path in [*(folder / f for f in NO_PIN), *(folder / "pins" / f for f, _ in SED_NO_PIN)]:
            file_name, found = path.name, []
            try:
                pinned = read_pin(found, path)
            except Exception as error:
                failures.append(f"no pin in {file_name}: reading it raised {type(error).__name__}: {error}")
                continue
            if pinned is not None or len(found) != 1 or not found[0].startswith(f"{file_name}: "):
                failures.append(f"no pin in {file_name}: read_pin gave {pinned!r} and the failures {found!r}, "
                                "not None and 1 failure naming it")
        (folder / "unlisted").mkdir()
        for path_name, data in UNLISTABLE:
            path, found = folder / "unlisted" / path_name, []
            if data is not None:
                path.write_bytes(data)
            try:
                steps, count = workflow_steps(found, path)
            except Exception as error:
                failures.append(f"a folder that cannot be listed, {path_name}: reading it raised "
                                f"{type(error).__name__}: {error}")
                continue
            if steps or count or len(found) != 1 or not found[0].startswith(f"{path}: this test cannot list"):
                failures.append(f"a folder that cannot be listed, {path_name}: {count} selected, {len(steps)} run "
                                f"steps, failures {found!r}, not 1 failure naming it")
        (folder / "script.sh").write_bytes(SCRIPT_CASE[0])
        try:
            got = script_lines(folder / "script.sh")
        except Exception as error:
            got = f"an error, {type(error).__name__}: {error}"
        if got != SCRIPT_CASE[1]:
            failures.append(f"script lines holding a carriage return and a vertical tab: script_lines gave {got!r}, "
                            f"not {SCRIPT_CASE[1]!r}")
        found = []
        try:
            steps, count = workflow_steps(found, folder)
        except Exception as error:
            failures.append(f"files that cannot be read: reading them raised {type(error).__name__}: {error}")
            return READING_CASES
        for file_name, _ in UNREADABLE:
            named = [f for f in found if f.startswith(f"{file_name}: this test cannot read it")]
            if len(named) != 1:
                failures.append(f"a file that cannot be read, {file_name}: {len(named)} failures name it, not 1")
        if steps or count or len(found) != len(UNREADABLE):
            failures.append(f"files that cannot be read: {count} selected, {len(steps)} run steps, failures {found!r}")
    return READING_CASES


# The label of the select-mode cases as a whole.
SELECT_LABEL = "the select-mode cases"
# What select mode needs of bash, which the probe runs in a subshell, so that a bash without it
# prints absent rather than ending: += on arrays and printf -v, which bash 3.1 added.
BASH_PROBE = ("if ( eval 'a=(x); a+=(y); printf -v b %s \"${a[1]}\"; [ \"$b\" = y ] && [ \"${#a[@]}\" -eq 2 ]' ) "
              ">/dev/null 2>&1; then echo present; else echo absent; fi")
# What select mode needs of python3 -I: os.pread.
PYTHON_PROBE = "import os\nprint('present' if hasattr(os, 'pread') else 'absent')"
# The form of the summary line that this test printed on main. The run with no argument prints this
# test's output through its last run line, so a summary of another form, such as one that counts the
# select-mode cases, changes the output of that run.
MAIN_SUMMARY = re.compile(r"OK: [0-9]+ workflows, [0-9]+ run steps, [0-9]+ command lines in "
                          r"tools/run_all_checks\.sh, [0-9]+ behaviour cases, [0-9]+ reading cases")


def select_probe(bash=None, python=None) -> tuple:
    """(skip, error) for bash and python3, found on PATH as the cases find them unless given: (None,
    None) when both run their probe to its end and print present; (the reason, None) when 1 runs
    it to its end and prints absent, the only skip; (None, the cause, naming the probe) when 1 is
    not on PATH, cannot be started, does not end within 60 seconds, is ended by a signal, writes
    anything to its standard error, exits with another status or prints anything else, which is a
    failure, never a skip."""
    for name, given, argv in (("bash", bash, ["-c", BASH_PROBE]), ("python3", python, ["-I", "-c", PYTHON_PROBE])):
        found = given or shutil.which(name)
        if found is None:
            return None, f"the probe of {name} cannot run: {name} is not on PATH"
        try:
            done = subprocess.run([found, *argv], stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
        except (OSError, subprocess.SubprocessError) as error:
            return None, f"the probe of {name} cannot be run to its end: {type(error).__name__}"
        if done.stderr:
            return None, (f"the probe of {name} exits {done.returncode} and prints {done.stdout[:200]!r} and "
                          f"{done.stderr[:200]!r} on standard error, which it must leave empty")
        if done.returncode == 0 and done.stdout == b"absent\n":
            return f"{name} lacks what select mode needs, as its probe reports", None
        if done.returncode != 0 or done.stdout != b"present\n":
            return None, (f"the probe of {name} exits {done.returncode} and prints {done.stdout[:200]!r}, not "
                          "present or absent")
    return None, None


def select_phase(lines: list, failures: list, pinned, probe: tuple, required: bool, executed: list,
                 behave=None) -> int:
    """Run the select-mode cases through behave, select_behaviour unless given, which adds the
    identity of each case that has run to executed, and return the count of cases run. A probe
    error is a failure that names the probe; a skip runs no case and is a failure that names the
    phase and REQUIRE_FLAG only when required; a phase that runs and counts no case is a failure.
    main runs the probe once and this phase only under REQUIRE_FLAG, passing required through, so a
    skip that says nothing is reached only by a gating case, and a main that no longer passed
    required through would make a gating case of the CLI fail. Whether every case ran is for
    select_ledger, which main calls whether or not this phase ran."""
    skip, error = probe
    if error is not None:
        failures.append(f"{SELECT_LABEL}: {error}, which is a failure, not a skip")
        return 0
    if skip is not None:
        if required:
            failures.append(f"{SELECT_LABEL}: {REQUIRE_FLAG} requires them, but they cannot run here: {skip}")
        return 0
    ran = (behave or select_behaviour)(lines, failures, pinned, executed)
    if not ran:
        failures.append(f"{SELECT_LABEL}: the phase ran and counted no case")
    return ran


def report(failures: list, summary) -> tuple:
    """The lines that main prints, in order, and its exit status: a FAIL line for each failure, as on
    main, and status 1; or, with no failure, the summary line, of the form that it had on main, and
    status 0, unless the line has another form."""
    printed = [f"FAIL: {failure}" for failure in failures]
    if failures or summary is None:
        return printed, 1
    if not MAIN_SUMMARY.fullmatch(summary):
        return [f"FAIL: the summary {summary!r} does not have the form of the summary on main"], 1
    return [summary], 0


# A variable that the gating cases of the CLI set for the run of this test that they start, so that
# a gating case reached inside that run fails rather than starting this test again.
CLI_CHILD = "RUN_ALL_CHECKS_GATE_CHILD"
# The exit status of the bash of cli_start, with sabotage, for a run of a script named
# run_all_checks.sh whose first argument is select, as each select-mode case that starts the
# script by its path runs it, so that each such case fails.
SABOTAGE = 97
# Changes of this test that skip select-mode cases under REQUIRE_FLAG on a host where the probe
# succeeds, each (label, the text that it replaces, its replacement, whether the run of the copy
# spoils each select-mode run of the script, which cases it skips: "one", the case of every run line
# in reverse order; "after first", every case after the first, which passes; or "all"). A gating
# case for each runs a copy of this test with it and requires that the ledger names exactly the
# cases that the change skips, each as a case that did not run.
SKIPS = (
    ("1 select-mode case skipped",
     '    check("select mode with every run line, in reverse order",\n'
     '          run_select(lines, pinned, ("select", *reversed(run_lines))), run_lines)\n',
     "    pass\n", True, "one"),
    ("every select-mode case after the first success skipped",
     '        check(f"select mode with only {line!r}", run_select(lines, pinned, ("select", line)), [line])\n',
     '        check(f"select mode with only {line!r}", run_select(lines, pinned, ("select", line)), [line])\n'
     "        if not failures:\n            return len(executed) - before\n", False, "after first"),
    ("the select-mode phase skipped",
     "            select_phase(lines, failures, pinned, probe, required, executed)\n",
     "            pass\n", False, "all"),
    ("select_behaviour() returning 1 before any case",
     '    each adding its identity to executed once it has run; the count of cases run."""\n',
     '    each adding its identity to executed once it has run; the count of cases run."""\n    return 1\n',
     False, "all"),
    ("required ignored after the argument check",
     "    required = REQUIRE_FLAG in argv\n",
     "    required = REQUIRE_FLAG in argv\n    required = False\n", False, "all"),
)
# Keys that the coverage refuses on the step of FLAGGED_WORKFLOW that runs FLAGGED_RUN, or on its
# job, each (the key, where, the text of the workflow that the case replaces, its replacement).
FLAGGED_STEP_TEXT = f"        shell: bash\n        run: {FLAGGED_RUN}\n"
FLAGGED_JOB_TEXT = "  check:\n    runs-on:"
REFUSED_KEYS = (
    ("if", "step", FLAGGED_STEP_TEXT, "        if: ${{ false }}\n" + FLAGGED_STEP_TEXT),
    ("continue-on-error", "step", FLAGGED_STEP_TEXT, FLAGGED_STEP_TEXT + "        continue-on-error: true\n"),
    ("timeout-minutes", "step", FLAGGED_STEP_TEXT, FLAGGED_STEP_TEXT + "        timeout-minutes: 1\n"),
    ("env", "step", FLAGGED_STEP_TEXT, FLAGGED_STEP_TEXT + "        env:\n          PYTHONWARNINGS: ignore\n"),
    ("shell", "step", FLAGGED_STEP_TEXT, FLAGGED_STEP_TEXT.replace("shell: bash", 'shell: "true {0}"')),
    ("if", "job", FLAGGED_JOB_TEXT, "  check:\n    if: ${{ false }}\n    runs-on:"),
    ("continue-on-error", "job", FLAGGED_JOB_TEXT, "  check:\n    continue-on-error: true\n    runs-on:"),
    ("needs", "job", FLAGGED_JOB_TEXT, "  check:\n    needs: other\n    runs-on:"),
    ("timeout-minutes", "job", FLAGGED_JOB_TEXT, "  check:\n    timeout-minutes: 1\n    runs-on:"),
    ("environment", "job", FLAGGED_JOB_TEXT, "  check:\n    environment: release\n    runs-on:"),
)


def cli_start(folder: Path, args: tuple, answer: str, test=None, sabotage: bool = False):
    """Start this test, or the copy of it at test, as a separate process with the arguments args,
    as CI and the run with no argument start it, on a PATH whose bash runs the shell text answer
    for the command line of BASH_PROBE and runs every other command line as the bash of this
    machine does; with sabotage, that bash exits SABOTAGE for a script named run_all_checks.sh
    whose first argument is select. The other commands of the PATH are those of NEEDED, as the stub
    trees link them. The process, which cli_end waits for."""
    real = os.path.realpath(shutil.which("bash") or "/bin/bash")
    bin_dir = folder / "bin"
    bin_dir.mkdir()
    for name in NEEDED:
        found = shutil.which(name)
        if found is None:
            raise RuntimeError(f"{name} is not on PATH")
        if name != "bash":
            (bin_dir / name).symlink_to(os.path.realpath(found))
    spoil = f'case ${{1-}}:${{2-}} in *run_all_checks.sh:select) exit {SABOTAGE} ;; esac\n' if sabotage else ""
    (bin_dir / "bash").write_text(
        f'#!{real}\nif [ "$#" -eq 2 ] && [ "$1" = -c ] && [ "$2" = {shlex.quote(BASH_PROBE)} ]; then\n'
        f'  {answer}\nfi\n{spoil}exec {shlex.quote(real)} "$@"\n', encoding="utf-8")
    (bin_dir / "bash").chmod(0o755)
    (folder / "tmp").mkdir()
    env = {"PATH": str(bin_dir), "HOME": str(folder), "TMPDIR": str(folder / "tmp"), CLI_CHILD: "1"}
    return subprocess.Popen([sys.executable, "-I", str(test or Path(__file__).resolve()), *args], cwd=folder,
                            env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            start_new_session=True)


def cli_end(child) -> tuple:
    """(exit status, or "timed out", standard output, standard error) of a process of cli_start."""
    try:
        out, err = child.communicate(timeout=900)
    except subprocess.TimeoutExpired:
        os.killpg(child.pid, signal.SIGKILL)
        child.communicate()
        return "timed out", "", ""
    return child.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace")


def mutated_copy(folder: Path, old: str, new: str):
    """A tree in folder with a copy of this test in which old, at its first place, is replaced by
    new, beside copies of the script and of the workflows, so the copy reads them as this test
    reads its own; the path of that copy, or None when this test does not hold old."""
    source = Path(__file__).read_text(encoding="utf-8")
    if old not in source:
        return None
    (folder / "tree" / "tools").mkdir(parents=True)
    shutil.copy2(SCRIPT, folder / "tree" / "tools" / "run_all_checks.sh")
    shutil.copytree(WORKFLOWS, folder / "tree" / ".github" / "workflows")
    test = folder / "tree" / "tools" / "test-run-all-checks.py"
    test.write_text(source.replace(old, new, 1), encoding="utf-8")
    return test


# The end of the failure of a gating case of the CLI reached inside a run that such a case started.
INSIDE = ": it was reached inside the run of this test that such a case starts"
# The shell text with which the bash of cli_start answers BASH_PROBE where the probe succeeds: present
# the first time, and for each later probe a line on standard error and exit 23, so a run in which
# a later probe decided anything would not reach the gating cases or would fail, naming the probe.
PRESENT_ONCE = ('if [ -e "$HOME/probed" ]; then echo "a later probe" >&2; exit 23; fi; : > "$HOME/probed"; '
                "echo present; exit 0")


def reached(result: tuple, first: str) -> bool:
    """Whether a run of this test with REQUIRE_FLAG, started by cli_start with sabotage and a probe
    that succeeds only the first time, reached and checked real select-mode cases and the gating
    cases: it exits 1 with an empty standard error, names no failure of the phase as a whole,
    prints the failures of the case of the run line first alone and of the refusal of select alone,
    each with the script exiting SABOTAGE, and prints the failure of a gating case of the CLI
    reached inside it."""
    code, out, err = result
    printed = out.splitlines()
    return (code == 1 and not err and not any(l.startswith(f"FAIL: {SELECT_LABEL}:") for l in printed)
            and f"FAIL: select mode with only {first!r}: the script exits {SABOTAGE}, not 3" in printed
            and any(l.startswith("FAIL: select mode refusing select alone, which selects no run line: the script "
                                 f"exits {SABOTAGE} with") for l in printed)
            and any(l.startswith("FAIL: this test's gate, for a run of ") and l.endswith(INSIDE) for l in printed))


def gating(failures: list) -> int:
    """The gating cases: probes that cannot be started, are ended by a signal or write to their
    standard error, a probe that prints absent with and without REQUIRE_FLAG, a phase that counts
    no case, the ledger of the select-mode cases, the coverage of copies of the workflows whose step
    of this test lacks REQUIRE_FLAG or carries a key of REFUSED_KEYS, and runs of this test, or of a
    copy of it, as separate processes: with no argument on a PATH whose bash fails the probe; with
    REQUIRE_FLAG on a PATH whose bash prints absent for it; as the positive-path case, with
    REQUIRE_FLAG on a PATH whose bash prints present for the first probe only and spoils each
    select-mode run of the script; and, on such a PATH, a copy with each change of SKIPS, whose
    ledger must name exactly the cases that the change skips. The count of cases run."""
    summary = ("OK: 19 workflows, 88 run steps, 77 command lines in tools/run_all_checks.sh, 10 behaviour cases, "
               "17 reading cases")
    cases = 0

    def phase(probe, required, counted=1):
        found, behaved = [], []
        ran = select_phase([], found, None, probe, required, [],
                           behave=lambda *args: behaved.append(1) or counted)
        return found, behaved, ran

    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        sh = shutil.which("sh") or "/bin/sh"
        missing = folder / "missing-interpreter"
        missing.write_text(f"#!{name}/no-such-interpreter\n", encoding="utf-8")
        missing.chmod(0o755)
        killed = folder / "killed"
        killed.write_text(f"#!{sh}\nkill -KILL $$\n", encoding="utf-8")
        killed.chmod(0o755)
        absent = folder / "absent"
        absent.write_text(f"#!{sh}\necho absent\n", encoding="utf-8")
        absent.chmod(0o755)
        warned = folder / "warned"
        warned.write_text(f"#!{sh}\necho present\necho probe warning >&2\n", encoding="utf-8")
        warned.chmod(0o755)
        probes = {what: select_probe(bash=str(path)) for what, path in
                  (("missing", missing), ("killed", killed), ("absent", absent), ("warned", warned))}
        probes["warned python3"] = select_probe(python=str(warned))

        for what, start, how in (
                ("missing", "the probe of bash cannot be run to its end: ", "whose bash names an interpreter that is "
                 "missing"),
                ("killed", f"the probe of bash exits {-signal.SIGKILL} and prints b''", "whose bash is ended by SIGKILL"),
                ("warned", "the probe of bash exits 0 and prints b'present\\n' and b'probe warning\\n' on standard "
                 "error", "whose bash prints present and writes a line to its standard error"),
                ("warned python3", "the probe of python3 exits 0 and prints b'present\\n' and b'probe warning\\n' on "
                 "standard error", "whose python3 prints present and writes a line to its standard error")):
            cases += 1
            label = f"this test's gate, for a probe {how}"
            found, behaved, ran = phase(probes[what], False)
            printed, code = report(found, summary)
            wanted = f"FAIL: {SELECT_LABEL}: {start}"
            if probes[what][0] is not None or code != 1 or behaved or ran or len(printed) != 1 \
                    or not printed[0].startswith(wanted):
                failures.append(f"{label}: the probe gives {probes[what]!r}, and the test prints {printed!r} and exits "
                                f"{code}, the phase running {len(behaved)} times, not 1 line starting {wanted!r} "
                                "and exit 1")

        cases += 1
        label = "this test's gate, for a probe that prints absent"
        skip = probes["absent"][0]
        for required in (True, False):
            found, behaved, ran = phase(probes["absent"], required)
            printed, code = report(found, summary)
            wanted = ([f"FAIL: {SELECT_LABEL}: {REQUIRE_FLAG} requires them, but they cannot run here: {skip}"], 1) \
                if required else ([summary], 0)
            if skip is None or probes["absent"][1] is not None or (printed, code) != wanted or behaved or ran:
                failures.append(f"{label}, {'with' if required else 'without'} {REQUIRE_FLAG}: the probe gives "
                                f"{probes['absent']!r}, and the test prints {printed!r} and exits {code}, the phase "
                                f"running {len(behaved)} times, not {wanted!r}")

    cases += 1
    label = "this test's gate, for a phase that counts no case"
    for required in (True, False):
        found, behaved, ran = phase((None, None), required, counted=0)
        printed, code = report(found, summary)
        if code != 1 or printed != [f"FAIL: {SELECT_LABEL}: the phase ran and counted no case"] or len(behaved) != 1:
            failures.append(f"{label}, {'with' if required else 'without'} {REQUIRE_FLAG}: the test prints "
                            f"{printed!r} and exits {code}, not 1 line naming the phase and exit 1")

    # The ledger: the registry names each case once; every case run once gives no failure; a case
    # that did not run, a case that the registry does not hold and a case run twice each give
    # exactly 1 failure, naming the phase and the case.
    cases += 1
    label = "this test's gate, for the ledger of the select-mode cases"
    run_lines = script_units()
    registered = select_registry(run_lines)
    stranger = "select mode with a case that SELECT_CASES does not hold"
    unrun = f"{SELECT_LABEL}: {REQUIRE_FLAG} requires each case of SELECT_CASES, but this one did not run: "
    for what, executed, wanted in (
            ("every case run once", registered, []),
            ("1 case not run", registered[:-1], [unrun + registered[-1]]),
            ("a case that the registry does not hold", [*registered, stranger],
             [f"{SELECT_LABEL}: this case ran, but SELECT_CASES does not hold it: {stranger}"]),
            ("a case run twice", [*registered, registered[0]],
             [f"{SELECT_LABEL}: this case ran 2 times, not once: {registered[0]}"]),
            ("no case run", [], [unrun + identity for identity in registered])):
        found = []
        select_ledger(found, list(executed), run_lines)
        if found != wanted or len(set(registered)) != len(registered) \
                or len(registered) != len(SELECT_CASES) - 1 + len(run_lines):
            failures.append(f"{label}, {what}: the ledger gives {found!r:.1000}, not {wanted!r:.1000}, or the registry "
                            f"of {len(registered)} identities, {len(set(registered))} of them distinct, does not name "
                            f"each of the {len(SELECT_CASES) - 1} cases and of the {len(run_lines)} run lines once")

    with tempfile.TemporaryDirectory() as name:
        folder = Path(name) / "workflows"
        shutil.copytree(WORKFLOWS, folder)
        found_as_is = []
        coverage(found_as_is, folder)
        isolation = folder / FLAGGED_WORKFLOW
        text = isolation.read_text(encoding="utf-8")

        cases += 1
        label = f"this test's gate, for a workflow step of this test without {REQUIRE_FLAG}"
        dropped = text.replace(f"run: {FLAGGED_RUN}\n", f"run: {SELF_RUN}\n")
        if dropped == text:
            failures.append(f"{label}: {FLAGGED_WORKFLOW} holds no line 'run: {FLAGGED_RUN}', so the case cannot run")
        else:
            isolation.write_text(dropped, encoding="utf-8")
            found = []
            coverage(found, folder)
            wanted = f"the exception for {FLAGGED_WORKFLOW} {FLAGGED_RUN[:40]!r} names no step of a selected workflow"
            if found_as_is or found != [wanted]:
                failures.append(f"{label}: the coverage of the copy as it is gives {found_as_is!r}, and of the copy "
                                f"without the flag {found!r}, not none and then only {wanted!r}")

        # A key on the step or its job that can stop the step running or hide its failure fails the
        # coverage, with 1 failure that names the key; the copy as it is gives none.
        for key, where, old, new in REFUSED_KEYS:
            cases += 1
            label = f"this test's gate, for a key {key!r} on the {where} of the workflow step of this test"
            changed = text.replace(old, new, 1)
            if old not in text or changed == text:
                failures.append(f"{label}: {FLAGGED_WORKFLOW} does not hold {old!r}, so the case cannot run")
                continue
            isolation.write_text(changed, encoding="utf-8")
            found = []
            coverage(found, folder)
            start = f"{FLAGGED_WORKFLOW} job check{' step ' if where == 'step' else ': '}"
            if found_as_is or len(found) != 1 or not found[0].startswith(start) \
                    or f"carries the key {key!r}" not in found[0]:
                failures.append(f"{label}: the coverage of the copy as it is gives {found_as_is!r}, and of the copy "
                                f"with the key {found!r:.1000}, not none and then 1 failure starting {start!r} that "
                                f"names the key")

    # The CLI as a whole, each run started at once and then waited for: with no argument the test
    # runs no probe, so a bash that fails it leaves main's output and exit 0; with REQUIRE_FLAG a
    # bash that prints absent fails the test, naming the phase, which it does only while main passes
    # the flag through to select_phase; with REQUIRE_FLAG, a bash that prints present for the first
    # probe only and spoils each select-mode run of the script, the test fails the select-mode cases
    # and reaches the gating cases, which it does only while main reaches select_phase, honours the
    # flag, select_behaviour runs its cases and no later probe decides anything; and a copy of this
    # test with each change of SKIPS fails, its ledger naming exactly the cases that it skips.
    skip_line = (f"FAIL: {SELECT_LABEL}: {REQUIRE_FLAG} requires them, but they cannot run here: bash lacks what "
                 "select mode needs, as its probe reports\n")
    first = script_units()[0]
    skipped = {"one": ["select mode with every run line, in reverse order"],
               "after first": [i for i in registered if i != f"select mode with only {first!r}"],
               "all": registered}
    runs = [((), "exit 1", None, False, "no argument", None,
             f"this test's gate, for a run of this test with no argument where the probe of bash fails"),
            ((REQUIRE_FLAG,), "echo absent; exit 0", None, False, "absent", None,
             f"this test's gate, for a run of this test with {REQUIRE_FLAG} where the probe of bash prints absent"),
            ((REQUIRE_FLAG,), PRESENT_ONCE, None, True, "reached", None,
             f"this test's gate, for a run of this test with {REQUIRE_FLAG} where the probe of bash prints present "
             f"the first time and fails each later time, and each select-mode run of the script exits {SABOTAGE}")]
    runs += [((REQUIRE_FLAG,), PRESENT_ONCE, (old, new), sabotage, "skip", [f"FAIL: {unrun}{i}" for i in skipped[which]],
              f"this test's gate, for a run of a copy of this test with {what}, with {REQUIRE_FLAG}, where the probe "
              "of bash prints present the first time" + (f" and each select-mode run of the script exits {SABOTAGE}"
                                                         if sabotage else ""))
             for what, old, new, sabotage, which in SKIPS]
    with contextlib.ExitStack() as stack:
        started = []
        for args, answer, mutation, sabotage, kind, ledger, label in runs:
            cases += 1
            if os.environ.get(CLI_CHILD):
                failures.append(f"{label}{INSIDE}")
                continue
            folder = Path(stack.enter_context(tempfile.TemporaryDirectory()))
            test = None
            if mutation is not None:
                test = mutated_copy(folder, *mutation)
                if test is None:
                    failures.append(f"{label}: this test does not hold {mutation[0]!r}, so the change cannot be "
                                    "made")
                    continue
            started.append((kind, ledger, label, cli_start(folder, args, answer, test, sabotage)))
        for kind, ledger, label, child in started:
            result = cli_end(child)
            code, out, err = result
            if kind == "no argument":
                good = code == 0 and out.endswith("\n") and MAIN_SUMMARY.fullmatch(out[:-1]) is not None and not err
                wanted = "exit 0 and only the summary line of main's form"
            elif kind == "absent":
                good = code == 1 and out == skip_line and not err
                wanted = f"exit 1 and only {skip_line!r}"
            elif kind == "reached":
                good = reached(result, first)
                wanted = (f"exit 1 with an empty standard error, the failures of the select-mode cases of {first!r} "
                          "alone and of select alone, a failure of a gating case of the CLI reached inside it, and no "
                          "failure of the phase as a whole")
            else:
                named = [l for l in out.splitlines() if l.startswith(f"FAIL: {SELECT_LABEL}:")]
                good = code == 1 and not err and named == ledger
                wanted = (f"exit 1, an empty standard error and, of the failures that name the phase, exactly the "
                          f"{len(ledger)} that name each case that the change skips as a case that did not run, "
                          f"starting {ledger[:1]!r:.300}")
            if not good:
                failures.append(f"{label}: the test exits {code} and prints {out[-1500:]!r} and {err[-500:]!r} on "
                                f"standard error, not {wanted}")
    return cases


def main(argv: list) -> int:
    unknown = [arg for arg in argv if arg != REQUIRE_FLAG]
    if unknown:
        print(f"FAIL: this test takes no argument but {REQUIRE_FLAG}, not {unknown[0]!r}", flush=True)
        return 2
    required = REQUIRE_FLAG in argv
    failures, summary = [], None
    try:
        digest = hashlib.sha256(SCRIPT.read_bytes()).hexdigest()
        if digest != SCRIPT_SHA256:
            failures.append(f"tools/run_all_checks.sh has sha256 {digest}, not the reviewed {SCRIPT_SHA256}")
        reads = reading(failures)
        count, steps, lines = coverage(failures)
        pinned = read_pin(failures)
        cases = behaviour(lines, failures, pinned, strict=required) if pinned is not None else 0
        # With no argument the test runs what it ran on main and no more: no probe, no select-mode
        # case and no gating case, so a host where the probe fails gives main's output and status.
        # With REQUIRE_FLAG the probe runs once, and the phase, the ledger and the gating cases all
        # read that 1 result, so no later probe can decide anything on its own.
        probe = select_probe() if REQUIRE_FLAG in argv else None
        executed = []
        if required and pinned is not None:
            select_phase(lines, failures, pinned, probe, required, executed)
        # The ledger reads argv, not required, and does not depend on the phase having been called,
        # so a test that skips 1 case, every case after the first, or the whole phase, or that stops
        # honouring required, fails, naming each case that did not run. Where the probe does not
        # find select mode runnable, or there is no pin, the test already fails, naming the cause.
        if REQUIRE_FLAG in argv and pinned is not None and probe == (None, None):
            select_ledger(failures, executed, script_units())
        # The gating cases run this test again; where the probe does not find select mode runnable,
        # the test already fails, and a run of them would start it once more.
        if REQUIRE_FLAG in argv and probe == (None, None):
            gating(failures)
        # The line has the form of the line of this test on main, since the run with no argument
        # prints it through its last run line, so it counts no select-mode or gating case.
        summary = (f"OK: {count} workflows, {steps} run steps, {len(lines)} command lines in "
                   f"tools/run_all_checks.sh, {cases} behaviour cases, {reads} reading cases")
    finally:
        # The failures found so far print also when an error ends the test, so none is lost.
        if summary is None:
            for failure in failures:
                print(f"FAIL: {failure}", flush=True)
    printed, code = report(failures, summary)
    for line in printed:
        print(line, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
