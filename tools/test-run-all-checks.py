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
names no step of a selected workflow.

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
commands each run once, in order. In each of these cases the standard output is exactly what the
script printed before select mode: 1 line "==> CMD" per run line, in order, after a failed one
"==> exit RC: CMD", and then "==> every command passed" or the count of failed commands and 1 line
"  CMD (exit RC)" for each; the standard error is empty, or exactly the 1 line of plugin_manifests
that names the missing claude or the version it reports. The cases read plugin-validate.yml once,
for that copy and for the version that its CLAUDE_CODE_VERSION line pins, matched as the sed of
plugin_manifests matches it, on each line between line feeds, so a line that ends in a carriage
return is not such a line; when it cannot be read or holds no such line or more than 1, the test
fails, naming it and the cause, and runs none of these cases, and 5 reading cases require that
failure of a folder, of a file with no such line, of a file with carriage returns, of a version
that starts with a dot and of a file with 2 such lines.

Select mode. The select-mode cases run the script in the same stub tree, from its folder, with
RUN_ALL_CHECKS_SELECT and RUN_ALL_CHECKS_STATUS naming a select file and a status path there. In the
cases that run, the status path names nothing before the run, as select mode requires; in the
refusals below, it holds a known text unless the case says otherwise. Each run has a time limit, so
a script that waits, as on a FIFO, fails its case. In the cases that run, the stubs record exactly
the calls of the selected run lines, in script order, with no pipe; the file published at the status
path holds exactly "mode select-v1", then for each run line in order "seen CMD" and, for a selected
one, "result CMD RC SECONDS", then "never-run CMD" for each selected line that never ran, and last
"exit CODE", the script's exit status, its fields separated by tabs, with the exit status of each
command and a time of 6 decimals, or the exact time of a clock case below; the standard output is
exactly "==> CMD" for each selected command, the lines that name what failed and the summary; the
standard error is empty; and no record file of the publish and no private folder is left beside
the status path, unless the case says otherwise. The cases: an empty select file runs nothing and exits 3; each run line alone runs
that command and no other and exits 3, since select mode has no mandatory checks; 1 line runs that
command and exits 3 also when the environment presets the script's variables select_chosen and
select_broken; 2 lines run and exit 3 on a PATH that holds only bash and python3, since select mode
itself runs only bash builtins and python3 -I; 2 lines run and exit 3 when the script is started from the folder /
by its absolute path, from its own folder as run_all_checks.sh, and as tools/run_all_checks.sh with
CDPATH naming another folder that holds a tools folder, since the script finds the repository root
from its own path and not through CDPATH; 1 line runs and exits 3 with a copy of the script whose
last line ends in no line feed; every run line, listed in reverse order, runs each in script order
and exits 3; 3 lines, 2 of whose stubs exit 1 and 2, exit 1, naming both. 11 clock cases give the
script a clock through a file that BASH_ENV names, whose DEBUG trap, inherited by functions under
set -T, reads
EPOCHREALTIME and SECONDS from a file that the selected stub rewrites, so each time is known: with
EPOCHREALTIME, its microseconds 000009 and 000008 so that a reading as octal fails, the time is
2.999999; with a decimal comma 0.750000; with the same reading at both ends 0.000000; with a failing
command its exit status and 0.099999; and in whole seconds from SECONDS where EPOCHREALTIME is
missing, runs backwards, is missing at the start only or at the end only, or has another form;
where SECONDS also runs backwards, or neither clock can be read, the time is 0.

The status path while the run goes. In 7 cases a stub writes at the status path while the checks
run, and the record published there is still exactly as above, with an exit record of 3: it
replaces the empty file there with another empty file, writes 1 byte X or 1 NUL byte into it, adds
8 bytes, adds many records that end in an exit record of 3, adds those records without their last
line feed, or extends the file with NUL bytes. In 6 cases a DEBUG trap in the file that BASH_ENV
names turns the status path, just before the open of the progress file, into a symbolic link to
/dev/null, a FIFO, a symbolic link or a hard link to this script, which is kept, an empty regular
file, or a symbolic link that names no file, which leaves no file where it points, and the record
is published as above, since the publish renames its file over the path. In 1 such a trap adds
bytes at the status path just before the publish, with the same result. In 1 the standard output is
a pipe that the test has filled, so that the run waits to write its summary, the first line that it
prints with an empty select file; once the progress file holds the last seen record and 0.5 seconds
more have passed, the status path must still hold the empty file, and the test adds there a whole
record of a pass of that selection, which consumer_accepts, the consumer rule of the script, must
not accept while the run is still going, and then reads the pipe: the run exits 3 with the output
of a pass, the record is exactly as above, and the consumer rule accepts it. In 1 a stub replaces
the empty file with a folder, and the script exits 1, its summary being that of a pass and then 1
line naming the record as not published, and the folder stays. In 1 a function python3 in the file
that BASH_ENV names runs the publish with an os.fsync that, once the record file has been written,
renames another file over its name in the private folder: the script exits 1 with the same output,
the status path keeps the empty file, and the private folder stays, holding only that other file,
so the publish renamed nothing that it did not write. In 1 a DEBUG trap moves the private folder
away just before the publish and puts an empty folder in its place: the script exits 1 with the
same output, the status path keeps the empty file, and that folder stays, empty. In 1 the last
part of the status path is as long as a name can be in the temporary folder (NAME_MAX), and the
record is published as above. In 1 the status path is in a folder whose name is the byte 0xff and
-folder, which is not UTF-8, under the first locale of STRICT_LOCALES in which python3 -I writes its
standard output strictly, and the record is published as above, with only the status file left in
that folder; where no such locale is there, that case does not run, with a "SKIP:" line printed as
described at the end of this docstring. In 1, with its standard output a pipe that nothing reads
and SIGPIPE ignored, a stub writes a whole record of a pass at the status path, the summary cannot
be written, and the script exits 1, leaves that record there and nothing beside it, and the
consumer rule does not accept it.

Modes, failures and signals. In 1 the script runs under a umask of 777 and in 1 under a umask of
022, and each passes as above, the published file having the mode 600; in 1, where setfacl can give
a folder a default ACL and a file created in it inherits an ACL, the script runs under a umask of
777 in a tree whose folder has the default ACL DEFAULT_ACL, a named user and a named group entry
with read and write, as the temporary folders of the project host have, and passes as above, the
published file having the mode 600, an access ACL that holds those 2 named entries, so the case
reproduced the default ACL, and an ACL mask that grants nothing, so those entries grant nothing;
where setfacl is missing, cannot be started or fails, or the file inherits no ACL, that case does
not run, and the test prints a "SKIP:" line, with the case and the reason, only as described at the
end of this docstring. In 2 the file size limit stops the records of the progress file after 1000
bytes, with SIGXFSZ ignored and at its default, and in 1 a function printf in the file that
BASH_ENV names fails the write of the first result record and no other; in each the script exits
1, naming a record that could not be written, and publishes nothing, so the status path keeps the
empty file. In 2 the publish fails part way: with a clock as above, the file size limit lets every
record of the progress file through but cuts the published record short, or a function python3 in
the file that BASH_ENV names runs the publish with an os.fchmod that fails; in each the script
exits 1, its summary being that of a pass and then 1 line naming the record as not published, the
status path keeps the empty file and no record file is left. In 1 the script is started with its
standard input closed and passes as above. In 2, with an empty select file, the standard output is
a pipe that nothing reads: with SIGPIPE at its default, the script is killed by SIGPIPE at its
summary with no error, and with SIGPIPE ignored, the summary cannot be written and the script exits
1 and leaves nothing beside the status path; in each the status path keeps the empty file. In 2 a
shell stub notes from /proc/self/status that it was started with SIGXFSZ at its default, or ignored,
as the script was given it, since the script ignores SIGXFSZ only while it writes a record. Where
/proc/self/status or /proc/self/mem is missing, these 2 cases and the refusal through
/proc/self/mem below do not run, each with a "SKIP:" line printed as described at the end of this
docstring; select mode itself reads nothing under /proc.

Runs together, the environment and refusals. In 1 case 2 runs share the status path: the first
creates the empty status file, and while its first stub waits, the status path holds that empty
file, and the second exits 2 with no call, no output and the cause that the status path exists
already, leaving the empty file as it was; then the first exits 3 with its record as above. In 1
case 2 runs start at once on 1 status path that names nothing, and a DEBUG trap in the file that
BASH_ENV names stops each just before its exclusive create of the status file, after every check
before it, until both have stopped, then releases both together: 1 run exits 3 with its record and
output as above, and the other exits 2 with no call, no output and the cause that the status path
exists already. A copy of the script with 2 spaces in 1 run line, whose select file names that line
as written, which the command's "$*" never equals, exits 1 with no call, recording the line as never
run and naming it, also when the environment presets select_ran with that line. 2 cases preset in
the environment each variable of the state of select mode, select_mode, a name of that form that
the script does not use, and an exported function of select mode: a run without select mode runs
every command once, in order, with the exact output of a run without select mode, and exits 0, and
each Python stub inherits each of those names with the value that a Python stub run by bash -c in
the same environment inherits, as a command did before select mode; a select-mode run of 2 lines
passes as above, and no Python stub inherits a variable of that state, the exported function,
RUN_ALL_CHECKS_SELECT or RUN_ALL_CHECKS_STATUS; and in both no Python stub inherits any file
descriptor above 2. A run without select mode given the 2 arguments select and more runs every
command once, in order, with the exact output of a run without select mode, empty standard error
and exit 0, as before select mode, which ignored its arguments. Each of these refusals exits 2
before any call, with no output, exactly 1 line "run_all_checks: select mode refused: CAUSE" on
standard error, its cause pinned, the status file as it was, or as the case leaves it, each file
that the case keeps as it was, nothing left beside the status path, and no shell text run:
only 1 of the 2 variables set; an empty select path with no status path, and an empty status path
with no select path; an empty, relative or missing select path; an empty or relative status path;
a PATH that holds only bash, which leaves no status file; a select path that is a folder or a FIFO;
the 2 variables naming the same path, or the same file through a symbolic link, which leaves the
select file as it was; a status path that is a folder, a FIFO or a symbolic link to /dev/null; a
status path that names a regular file, an empty regular file, this script, the selected check or
plugin-validate.yml, which the run reads, each kept; a status path that is a symbolic link that
names no file, which leaves no file where it points; a status path in a folder that does not exist;
a mode that cannot be set on the progress file, given by a function python3 in the file that
BASH_ENV names, which runs the create with an os.fchmod that fails, after which no status file is
left; the same failure of os.fchmod given by a function python3 that runs the create through
hook.py, which first puts another file at the status path, which is kept; a status path that names
nothing and that a DEBUG trap turns, just before the exclusive create, into an empty regular file,
into a FIFO, into a hard link to this script, which is kept, or into a symbolic link that names no
file, which leaves no file where it points; an open of the progress file that fails, given by a
function exec in the file that BASH_ENV names, after which no status file is left, and the same
failure after a DEBUG trap put another file at the status path just before that open, which is
kept; a file size limit of 0, under which the first record cannot be written to the
progress file, with SIGXFSZ ignored and at its default, and of 5, under which only 5 bytes of it can
be written, each leaving no status file; a cd that fails, given by a function in the file
that BASH_ENV names, which leaves no status file; a select file, and the script's own file, that a
DEBUG trap turns into a symbolic link to /dev/null or into a FIFO just before its read; the script
read from standard input; a copy of the script with no run line, and one with a tab in a run line;
a select file that is a symbolic link to /proc/self/mem, whose read fails at its first byte; a read
of the select file and a read of the script's own file that fail after 5 bytes, each given by a
function python3 in the file that BASH_ENV names, which prints that many bytes and returns 1, as a
read that fails part way does; a select file with a NUL byte, an empty
line, a repeated line, a last line with no line feed, an unknown line after a valid one, a claude
validation line, a run line ending in a carriage return or a space or starting with the word run,
or lines of shell text; an unknown line that the environment presets in select_roster; and, for a
user other than root, which reads any file, a select file of mode 000.

The cases pin the commands, not the script's other shell text, so the test also fails unless the
sha256 of the committed script is SCRIPT_SHA256. To change the script, read the whole change,
confirm that it still runs every command line unpiped and keeps going after a failure, then record
the new digest in SCRIPT_SHA256 in the same pull request.

Residual: the test reads the run text, not what each command does. A key that the test does not
read, on the workflow, a job or a step, can set what a step runs in, or whether, when or for how
long it runs, such as its shell, runner, container, condition, environment (GH_TOKEN for the live
release checksum check), time limit or paths filter; the script runs the run text with bash, from
the repository root, in this machine's environment and on every change, whatever such a key sets,
and the test passes it. A run text is compared whole, so the same command written another way in a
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
read error only at the first byte of a select file; a read error after some bytes is given by a
function that stands in for python3, as described above. They do not reach a time that
EPOCHREALTIME and SECONDS both measure wrongly, a path that changes between the script's steps but
those above, a run killed before its publish other than by SIGPIPE at its summary, a publish
interrupted between its rename and its end, a process that writes into the record file of the
publish, or one that replaces it between the last check and the rename, and as root they do not
reach a select file that cannot be opened. The other file and the other folder of the publish
cases are put there by this user, as another user cannot, since the private folder has the mode
700. That an open for reading told not to wait returns at once on a FIFO holds on Linux, where
these cases run. The case of the blocked standard output waits 0.5 seconds after the last seen
record before it reads the status path, so a script that published more than 0.5 seconds after
that record, but before its summary, would pass it; the case of SIGPIPE at its default still fails
such a script. The environment cases inspect only the Python stubs, apart from the SIGXFSZ cases,
which inspect a shell stub.

The host. The select-mode cases run only where select_skip finds what select mode needs: a bash on
PATH that runs BASH_PROBE, which needs {var} redirections, as bash 4.1 and later have, and a
python3 on PATH that runs PYTHON_PROBE, which needs os.pread and os.open, os.stat, os.unlink and
os.rename that take a folder descriptor. Where either is missing, cannot be run or fails its probe,
as a bash 3.2 does, none of them runs, among them the cases of a run without select mode that this
change adds, and the test prints a "SKIP:" line for them all, as described below, so that such a
host, which main supports, runs the cases of main and prints what main printed. A failing probe is
no failure, so on a host that can run them nothing but the probe makes the select-mode cases
required; CI runs the test on Ubuntu, whose bash and python3 pass both probes.

Exit 0 when every case passes, printing 1 summary line of the form that it had on main, which
counts the workflows, run steps, command lines, behaviour cases and reading cases and no select-mode
case, since the run without select mode prints it through its last run line; 1 otherwise, naming
each failing case in a "FAIL:" line, as on main. A "SKIP:" line for each case that did not run,
with the reason, comes before the "FAIL:" lines or the summary line only when the test is given
the argument --skips, which neither the run without select mode nor the workflow gives; without
it, the test prints only its "FAIL:" lines or its summary line, so where the default ACL case, the
case of a name that is not UTF-8, the cases that read /proc or the select-mode cases cannot run,
its output and exit status, and the output and exit status of the run without select mode, are
those of main for the same result. 4 cases of this output give report, through which main prints,
the skip that default_acl_skip gives where setfacl is missing, the skip that it gives where an
installed setfacl cannot be started, as one whose interpreter is missing, the skip that proc_skip
gives where /proc is missing, given a folder that holds nothing, and the skip that select_skip
gives for a bash that exits 127 at the probe, as a bash 3.2 does, and each requires exactly the
summary line for a pass, the SKIP line and then the summary line with --skips, the FAIL line alone
for a failure, and the SKIP line and then the FAIL line for a failure with --skips. The last of
them also requires that the select-mode phase, given that skip, runs no case, notes only that skip
and holds, and that a phase that runs no case where select mode can run does not hold. An error
outside the reading of a workflow file, such as a missing tools/run_all_checks.sh, ends the test
with a traceback and exit 1, after the failures found before it are printed.
"""

from __future__ import annotations

import errno
import fcntl
import hashlib
import os
import re
import resource
import shutil
import signal
import stat
import struct
import subprocess
import sys
import tempfile
import time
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
SCRIPT_SHA256 = "7813138e5b2d49dada2a1bc76d9d8151222b861c26693bef676deee99cfb200d"
WORKFLOWS = REPO_ROOT / ".github" / "workflows"
PIN_WORKFLOW = WORKFLOWS / "plugin-validate.yml"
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


def read_workflow(path: Path):
    """None when the workflow at path is not selected; otherwise (failures, run steps) for it. It
    raises on a file that it cannot read; a document, jobs value or job that is not a mapping raises
    where this function reads it as one, and a steps value that is not a list raises when iterated
    or yields an item that is not a mapping, which need refuses."""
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


def coverage(failures: list) -> tuple:
    steps, count = workflow_steps(failures)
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


# The Python stub. Before it opens a file it notes its open file descriptors above 2; with
# RUN_ALL_CHECKS_PROBE set it appends to that file its name, those descriptors and, for each of the
# names in RUN_ALL_CHECKS_PROBE_NAMES that its environment holds, the name and its value in hex;
# with RUN_ALL_CHECKS_CLOCK set it writes RUN_ALL_CHECKS_CLOCK_AFTER to that file; with
# RUN_ALL_CHECKS_BREAK set to its name, a kind and a path, it replaces the path with a folder or an
# empty file, or, for the kind overwrite, writes 1 byte X over the first byte of the file there, for
# the kind nul, 1 NUL byte over its first byte, or, for the kind append, adds FOREIGN_TAIL at the end
# of the file there, for the kind unterminated, FOREIGN_TAIL without its last line feed, for the kind
# add, the bytes whose hex is RUN_ALL_CHECKS_BREAK_ARG, and for the kind truncate, cuts or extends
# the file to the size RUN_ALL_CHECKS_BREAK_ARG; with RUN_ALL_CHECKS_HOLD set to its name and a
# path, it creates the path with .held added and waits up to 120 seconds for the path with .release
# added.
# What the kind append adds, and what the case of a blocked standard output adds: many records,
# ending in an exit record of a pass, as another process that wrote a record of its own would.
FOREIGN_TAIL = b"foreign\n" * 2000 + b"exit\t3\n"
PY_STUB = '''import os, stat, sys, time
NAME = {name!r}
fds = []
for fd in range(3, 1024):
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
probe = os.environ.get("RUN_ALL_CHECKS_PROBE")
if probe:
    names = os.environ.get("RUN_ALL_CHECKS_PROBE_NAMES", "").split()
    held = [n + "=" + os.environb[n.encode()].hex() for n in names if n.encode() in os.environb]
    with open(probe, "a") as out:
        out.write("%s|%s|%s\\n" % (NAME, ",".join(map(str, fds)), ",".join(held)))
clock = os.environ.get("RUN_ALL_CHECKS_CLOCK")
if clock:
    with open(clock, "w") as out:
        out.write(os.environ["RUN_ALL_CHECKS_CLOCK_AFTER"])
broken = os.environ.get("RUN_ALL_CHECKS_BREAK", "").split("=", 2)
if broken[0] == NAME:
    if broken[1] in ("overwrite", "nul"):
        with open(broken[2], "r+b") as out:
            out.write(b"X" if broken[1] == "overwrite" else b"\\0")
    elif broken[1] in ("append", "unterminated"):
        with open(broken[2], "ab") as out:
            out.write({tail!r} if broken[1] == "append" else {tail!r}[:-1])
    elif broken[1] == "add":
        with open(broken[2], "ab") as out:
            out.write(bytes.fromhex(os.environ["RUN_ALL_CHECKS_BREAK_ARG"]))
    elif broken[1] == "truncate":
        os.truncate(broken[2], int(os.environ["RUN_ALL_CHECKS_BREAK_ARG"]))
    else:
        os.remove(broken[2])
        if broken[1] == "folder":
            os.mkdir(broken[2])
        else:
            open(broken[2], "w").close()
hold = os.environ.get("RUN_ALL_CHECKS_HOLD", "").split("=", 1)
if hold[0] == NAME:
    open(hold[1] + ".held", "w").close()
    for _ in range(6000):
        if os.path.exists(hold[1] + ".release"):
            break
        time.sleep(0.02)
codes =dict(item.split("=", 1) for item in os.environ.get("RUN_ALL_CHECKS_CODES", "").split())
sys.exit(int(codes.get(NAME, "0")))
'''
# The shell stub. With RUN_ALL_CHECKS_XFSZ set, which only the SIGXFSZ cases set, it also appends to
# that file its name and 1 when the signal mask SigIgn of /proc/self/status has the bit
# RUN_ALL_CHECKS_XFSZ_BIT set, that is when it was started with SIGXFSZ ignored, or 0.
SH_STUB = '''#!/usr/bin/env bash
out=0; err=0
[ -p /dev/stdout ] && out=1
[ -p /dev/stderr ] && err=1
printf '%s|%s|%s%s\\n' {name} "$*" "$out" "$err" >> "$RUN_ALL_CHECKS_LOG"
if [ -n "${{RUN_ALL_CHECKS_XFSZ:-}}" ]; then
  ign=0
  while read -r key value; do
    if [ "$key" = SigIgn: ]; then ign=$(( (16#$value >> RUN_ALL_CHECKS_XFSZ_BIT) & 1 )); fi
  done < /proc/self/status
  printf '%s|%s\\n' {name} "$ign" >> "$RUN_ALL_CHECKS_XFSZ"
fi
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
            path.write_text(PY_STUB.format(name=stub[0], tail=FOREIGN_TAIL), encoding="utf-8")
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
             cdpath: bool = False, fail: str = "", extra=None, probe=(), args=()):
    """Run the script in a stub tree: (exit status, log lines, standard output, standard error,
    probe lines). args are the arguments that the script is given. With cdpath, the script is
    started by a relative path from the tree, with CDPATH naming another folder that holds a tools
    folder, where a cd that consulted CDPATH would land.
    With fail, the validation of the stub claude whose folder argument matches that pattern exits
    1. extra maps further variables of the environment to their values; probe names the variables
    whose presence each Python stub records, with its open file descriptors above 2."""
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
            code = subprocess.run([*argv, *args], cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                  timeout=300).returncode
        log = (tmp / "log").read_text(encoding="utf-8").splitlines()
        log = [re.sub(r"plugin validate \S+/skills --strict", "plugin validate STAGED --strict", l) for l in log]
        probed = (tmp / "probe").read_text(encoding="utf-8").splitlines() if (tmp / "probe").exists() else []
        return (code, log, (tmp / "out").read_bytes().decode("utf-8", "replace"),
                (tmp / "err").read_bytes().decode("utf-8", "replace"), probed)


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
    """The standard output of a run with no select mode in which each run line exits with its
    status in rcs, or 0, and prints nothing: what the script printed before select mode."""
    out, failed = [], []
    for line in run_lines:
        out.append(f"==> {line}\n")
        if rcs.get(line, 0):
            out.append(f"==> exit {rcs[line]}: {line}\n")
            failed.append(f"  {line} (exit {rcs[line]})\n")
    if failed:
        return "".join(out) + f"==> {len(failed)} of the commands failed:\n" + "".join(failed)
    return "".join(out) + "==> every command passed\n"


# The bytes that a case writes to the status file before a select-mode run, so that a run that
# refuses can be seen to leave it as it was.
UNTOUCHED = b"untouched\n"
# The time field of a result record measured by the real EPOCHREALTIME.
EPOCH_TIME = re.compile(r"[0-9]+\.[0-9]{6}")
# The variables of the state of select mode, which the script unsets before it sets them, and the
# environment name of an exported function of select mode.
STATE_NAMES = ("select_file", "select_status", "select_fd", "select_broken", "select_roster", "select_chosen",
               "select_ran", "select_text", "select_name", "select_entry", "select_rc", "select_seconds",
               "select_start_us", "select_start_s", "select_clock_us", "select_clock_s", "select_py", "select_made",
               "select_dir", "select_dir_id")
EXPORTED_FUNCTION = "BASH_FUNC_select_record%%"
# The names that no command of the script may inherit in select mode.
PROBED = (*STATE_NAMES, EXPORTED_FUNCTION, "RUN_ALL_CHECKS_SELECT", "RUN_ALL_CHECKS_STATUS")
# The names whose values a command of the script must inherit unchanged without select mode, as it
# did before select mode: those of PROBED and select_mode, a name of the form select_ and a word that
# the script does not use.
DEFAULT_PROBED = ("select_mode", *PROBED)
# The file that BASH_ENV names in a clock case: before each simple command, functions included under
# set -T, a DEBUG trap reads EPOCHREALTIME and SECONDS, each unset when its line is empty, from the
# file clock of the tree, which the selected stub rewrites while it runs.
CLOCK_ENV = (
    "_clock_file={tmp}/clock\n"
    "unset EPOCHREALTIME SECONDS\n"
    "set -T\n"
    "trap '{ IFS= read -r EPOCHREALTIME; IFS= read -r SECONDS; } < \"$_clock_file\"; "
    "[ -n \"$EPOCHREALTIME\" ] || unset EPOCHREALTIME; [ -n \"$SECONDS\" ] || unset SECONDS' DEBUG\n"
)
# The clock cases: (label, EPOCHREALTIME and SECONDS before the command, after it, the command's exit
# status, the time of its result record).
CLOCKS = (
    ("with EPOCHREALTIME, whose microseconds are no octal number", "1000.000009\n0\n", "1003.000008\n0\n", 0,
     "2.999999"),
    ("with EPOCHREALTIME and a decimal comma", "1000,500000\n0\n", "1001,250000\n0\n", 0, "0.750000"),
    ("with the same EPOCHREALTIME at the start and the end", "1000.000000\n5\n", "1000.000000\n9\n", 0, "0.000000"),
    ("with EPOCHREALTIME and a command exiting 4", "1000.000001\n0\n", "1000.100000\n0\n", 4, "0.099999"),
    ("where bash has no EPOCHREALTIME", "\n7\n", "\n12\n", 0, "5"),
    ("where EPOCHREALTIME runs backwards", "1005.000000\n20\n", "1004.000000\n23\n", 0, "3"),
    ("where EPOCHREALTIME is missing at the start only", "\n40\n", "1001.000000\n42\n", 0, "2"),
    ("where EPOCHREALTIME is missing at the end only", "1000.000000\n50\n", "\n51\n", 0, "1"),
    ("where EPOCHREALTIME has another form", "1000.5\n3\n", "1001.5\n4\n", 0, "1"),
    ("where SECONDS runs backwards and there is no EPOCHREALTIME", "\n30\n", "\n25\n", 0, "0"),
    ("where neither clock can be read", "\n\n", "\n\n", 0, "0"),
)
# A file that BASH_ENV names, whose function python3 stands in for the command when the script runs
# python3 -I -c with the action and the path or descriptor that the case pattern WHICH matches, as
# "read:*/select": it prints 5 bytes and returns 1, as a read that fails after 5 bytes does; it runs
# python3 otherwise, as for a command of a run line.
READ_FAILS = (
    "python3() {\n"
    "  case ${1-}:${2-}:${4-}:${5-} in\n"
    "    -I:-c:WHICH) builtin printf '%s' 12345; return 1 ;;\n"
    "  esac\n"
    "  command python3 \"$@\"\n"
    "}\n"
)
# A file that BASH_ENV names, whose function python3 runs the program of the action WHICH, create or
# publish, with an os.fchmod that fails, as a mode that cannot be set on the progress file or on the
# record file of the publish; it runs python3 otherwise.
FCHMOD_FAILS = (
    "python3() {\n"
    "  case ${1-}:${2-}:${4-} in\n"
    "    -I:-c:WHICH)\n"
    "      command python3 -I -c \"import os\"$'\\n'\"def _refused(*args):\"$'\\n'\"    raise OSError(1, 'refused')\"$'\\n'"
    "\"os.fchmod = _refused\"$'\\n'\"$3\" \"${@:4}\"\n"
    "      return ;;\n"
    "  esac\n"
    "  command python3 \"$@\"\n"
    "}\n"
)
# The simple commands of the script before which a swap case changes a path: the exclusive create
# of the empty status file, the open of the progress file, the read of the select file and the read
# of the script's own file.
CREATE_STATUS = "python3*create*select_status*"
OPEN_PROGRESS = '"exec "*select_dir*'
READ_SELECT = "select_read*select_file*"
READ_SCRIPT = "select_read*\\$1*"
# What a swap case puts at the path: a Python statement on the variable path.
SWAP_TO = {"/dev/null": 'os.symlink("/dev/null", path)', "fifo": "os.mkfifo(path)",
           "script": 'os.symlink(sys.argv[2], path)', "hard link": "os.link(sys.argv[2], path)",
           "nowhere":'os.symlink(os.path.join(os.path.dirname(path), "nowhere"), path)',
           "empty": 'open(path, "x").close()', "other": 'open(path, "x").write(OTHER_RUN.decode())'}
# What another process puts at the status path in the cases that require a refusal to keep it.
OTHER_RUN = b"other run\n"


def swap(command: str, target: str, path: str = "{tmp}/status") -> dict:
    """Keyword arguments of run_select for a file that BASH_ENV names, whose DEBUG trap, inherited
    by functions under set -T, runs before the simple command of the script that the pattern
    command matches a Python file of the tree, which removes what path names, if anything, and puts
    target there in its place; for the target script, a symbolic link to the script, for hard link,
    a hard link to the script, and for nowhere, a symbolic link to the path nowhere beside it, which
    names no file."""
    code = (f"import os, sys\nOTHER_RUN = {OTHER_RUN!r}\npath = sys.argv[1]\nif os.path.lexists(path):\n"
            f"    os.remove(path)\n{SWAP_TO[target]}\n")
    return {"bash_env": f"set -T\ntrap 'case $BASH_COMMAND in {command}) python3 -I {{tmp}}/swap.py {path} "
                        "{tmp}/tools/run_all_checks.sh ;; esac' DEBUG\n",
            "files": {"swap.py": code.encode()}}


# A file that BASH_ENV names, whose DEBUG trap, just before the script publishes the status record,
# runs a Python file of the tree that adds the bytes foreign, with no line feed, at the end of the
# file at the status path, once, as another process that writes there after the run's last record;
# bash can run the trap more than once for that command, so a file added beside the status path
# notes that it ran.
ADD_BEFORE_PUBLISH = ("set -T\ntrap 'case $BASH_COMMAND in *python3*publish*) python3 -I {tmp}/add.py "
                      "{tmp}/status ;; esac' DEBUG\n")
ADD_PY = (b"import os, sys\n"
          b"if not os.path.exists(sys.argv[1] + '.added'):\n"
          b"    open(sys.argv[1] + '.added', 'x').close()\n"
          b"    with open(sys.argv[1], 'ab') as out:\n"
          b"        out.write(b'foreign')\n")
# A file that BASH_ENV names, whose function cd fails.
CD_FAILS = "cd() { return 1; }\n"
# A file that BASH_ENV names, whose function exec fails, as an open of the progress file that fails.
EXEC_FAILS = "exec() { return 1; }\n"
# A file that BASH_ENV names, whose function printf stands in for the builtin: the first time that it
# is given a format of %s alone, or of %s and a line feed, and a text that starts with WHAT and a
# tab, as when the script writes the first result record for result, it writes nothing and returns
# 1, as a failed write does; later writes succeed.
PRINTF_FAILS = (
    "_printf_failed=0\n"
    "printf() {\n"
    "  if [ \"$_printf_failed\" -eq 0 ] && [ \"$#\" -eq 2 ] && { [ \"$1\" = '%s' ] || [ \"$1\" = '%s\\n' ]; }; then\n"
    "    case $2 in\n"
    "      WHAT$'\\t'*) _printf_failed=1; return 1 ;;\n"
    "    esac\n"
    "  fi\n"
    "  builtin printf \"$@\"\n"
    "}\n"
)
# A file that BASH_ENV names, whose DEBUG trap, before the exclusive create of the status file, runs a
# Python file of the tree that notes the run as ready and waits up to 60 seconds for the file go.
BARRIER_ENV = (f"set -T\ntrap 'case $BASH_COMMAND in {CREATE_STATUS}) python3 -I {{tmp}}/barrier.py {{tmp}} ;; "
               "esac' DEBUG\n")
BARRIER_PY = (b"import os, sys, time\n"
              b"open(os.path.join(sys.argv[1], 'ready-%d' % os.getpid()), 'x').close()\n"
              b"for _ in range(6000):\n"
              b"    if os.path.exists(os.path.join(sys.argv[1], 'go')):\n"
              b"        break\n"
              b"    time.sleep(0.01)\n")
# A file that BASH_ENV names, whose function python3 runs the program of the action WHICH, create or
# publish, through the Python file hook.py of the tree, which first runs the statements of the case
# and then the program, with the same arguments; it runs python3 otherwise.
HOOKED = (
    "python3() {\n"
    "  case ${1-}:${2-}:${4-} in\n"
    "    -I:-c:WHICH) command python3 -I {tmp}/hook.py \"$3\" \"${@:4}\"; return ;;\n"
    "  esac\n"
    "  command python3 \"$@\"\n"
    "}\n"
)


def hook(which: str, statements: str) -> dict:
    """Keyword arguments of run_select for HOOKED with the action which and the file hook.py, which
    runs statements, as another process acting inside the action would, and then the program."""
    code = ("import os, stat, sys\nprogram = sys.argv[1]\nsys.argv = ['-c'] + sys.argv[2:]\n"
            f"OTHER_RUN = {OTHER_RUN!r}\n{statements}\n"
            "exec(compile(program, '<string>', 'exec'), {'__name__': '__main__'})\n")
    return {"bash_env": HOOKED.replace("WHICH", which), "files": {"hook.py": code.encode()}}


# The statements of hook.py for the publish: once the record file has been written and its fsync
# called, another file is renamed over the name that the record file has in the private folder, as
# another process would replace it between the write and the rename.
SWAP_RECORD = (
    "_fsync = os.fsync\n"
    "def _fsync_then_swap(fd):\n"
    "    _fsync(fd)\n"
    "    st = os.fstat(fd)\n"
    "    if not stat.S_ISREG(st.st_mode):\n"
    "        return\n"
    "    folder = sys.argv[3]\n"
    "    for entry in os.listdir(folder):\n"
    "        here = os.path.join(folder, entry)\n"
    "        if (os.lstat(here).st_dev, os.lstat(here).st_ino) == (st.st_dev, st.st_ino):\n"
    "            with open(here + '.swap', 'wb') as out:\n"
    "                out.write(OTHER_RUN)\n"
    "            os.rename(here + '.swap', here)\n"
    "os.fsync = _fsync_then_swap\n"
)
# The statements of hook.py for the create: the first os.fchmod, after the create of the empty status
# file, puts another file at the status path in its place and then fails, as a mode that cannot be
# set after another process replaced the empty file.
FCHMOD_FAILS_AFTER_SWAP = (
    "def _swap_then_refuse(*args):\n"
    "    os.remove(sys.argv[2])\n"
    "    with open(sys.argv[2], 'xb') as out:\n"
    "        out.write(OTHER_RUN)\n"
    "    raise OSError(1, 'refused')\n"
    "os.fchmod = _swap_then_refuse\n"
)
# A file that BASH_ENV names, whose DEBUG trap, just before the script publishes the status record,
# runs a Python file of the tree that moves the private folder to the name moved and makes an empty
# folder of mode 700 in its place, once, as another process that replaces the private folder.
MOVE_BEFORE_PUBLISH = ("set -T\ntrap 'case $BASH_COMMAND in *python3*publish*) python3 -I {tmp}/move.py "
                       "{tmp} ;; esac' DEBUG\n")
MOVE_PY = (b"import glob, os, sys\n"
           b"if not os.path.exists(os.path.join(sys.argv[1], 'moved')):\n"
           b"    for folder in glob.glob(os.path.join(sys.argv[1], '.run_all_checks.*')):\n"
           b"        os.rename(folder, os.path.join(sys.argv[1], 'moved'))\n"
           b"        os.mkdir(folder, 0o700)\n")
# The locales in which the case of a status folder whose name is not UTF-8 runs, the first under
# which python3 -I writes its standard output with the strict error handler.
STRICT_LOCALES = ("en_US.UTF-8", "en_GB.UTF-8", "C.UTF-8", "de_DE.UTF-8", "fr_FR.UTF-8")


def strict_locale():
    """The first locale of STRICT_LOCALES under which python3 -I, as the script runs it, writes its
    standard output with the strict error handler, or None."""
    for name in STRICT_LOCALES:
        try:
            done = subprocess.run(["python3", "-I", "-c", "import sys; print(sys.stdout.errors)"],
                                  env={"PATH": os.environ.get("PATH", ""), "LC_ALL": name},
                                  stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
        except (OSError, subprocess.SubprocessError):
            return None
        if done.returncode == 0 and done.stdout == b"strict\n":
            return name
    return None


def forged_record(run_lines: list, chosen: list) -> bytes:
    """A record of the form that a pass of the selection chosen publishes, as another process could
    write it at the status path: what the consumer rule accepts once the script has exited 3."""
    text = "mode\tselect-v1\n"
    for line in run_lines:
        text += f"seen\t{line}\n" + (f"result\t{line}\t0\t1.000000\n" if line in chosen else "")
    return (text + "exit\t3\n").encode()


def consumer_accepts(code, status, run_lines: list, chosen: list) -> bool:
    """The consumer rule of the script: a pass is accepted only when the script has exited, with
    status 3 (code, None while it runs), and status, the bytes read at the status path after that
    exit, is exactly the record of the selection chosen over run_lines, every selected command
    exiting 0. Anything read while the script runs is no pass."""
    return code == 3 and status is not None and not status_problems(status, run_lines, chosen, {}, 3)


def bash_q(text: str) -> str:
    """text as bash's printf %q writes the select lines of these cases."""
    if text == "":
        return "''"
    if any(ord(c) < 32 or ord(c) == 127 for c in text):
        body = text.replace("\\", "\\\\").replace("'", "\\'")
        body = body.replace("\t", "\\t").replace("\r", "\\r").replace("\n", "\\n")
        return f"$'{body}'"
    return "".join("\\" + c if c in " '\"\\|&;()<>!{}*[?]^$`," else c for c in text)


# The default ACL of the ACL case: a named user entry and a named group entry, each with read and
# write, which setfacl gives a mask of read and write, so that a file created in the folder inherits
# them and has group bits whatever the umask, as in a temporary folder of the project host.
DEFAULT_ACL = "u:65534:rw,g:65534:rw"
ACL_TAGS = {0x01: "user_obj", 0x02: "user", 0x04: "group_obj", 0x08: "group", 0x10: "mask", 0x20: "other"}
# The cases that did not run, each with the reason, which main prints as report says.
SKIPS = []
# The default ACL case, and the reason that it cannot run where setfacl is missing.
ACL_LABEL = "select mode under a umask that removes every permission, in a folder with a default ACL"
NO_SETFACL = "setfacl is not installed, so no folder with a default ACL can be made"
SETFACL_UNSTARTED = "setfacl is installed but cannot be run to its end, so no folder with a default ACL can be made"
# The reason that the select-mode cases that read /proc do not run where it is missing: the 2 SIGXFSZ
# cases, whose shell stub reads its signal mask from /proc/self/status, and the refusal of a select
# file whose read fails at its first byte, a symbolic link to /proc/self/mem. Select mode itself
# needs no /proc.
NO_PROC = "/proc/self/status or /proc/self/mem is missing here, so this case, which reads it, cannot run"
# The reason that the case of a status folder whose name is not UTF-8 does not run.
NO_STRICT_LOCALE = ("no locale of STRICT_LOCALES makes python3 -I write its standard output strictly here, so a "
                    "name that is not UTF-8 cannot fail that write")
# The label of the select-mode cases as a whole, which do not run where this host lacks what select
# mode needs, and the start of the reason.
SELECT_LABEL = "the select-mode cases"
NO_SELECT_HOST = "this host lacks what select mode needs, so the select-mode cases cannot run"
# What select mode needs of bash, which the probe runs: {var} redirections, which bash 4.1 added, the
# closing of such a descriptor on 1 command, and printf -v.
BASH_PROBE = 'exec {fd}>/dev/null && [ -n "$fd" ] && : {fd}>&- && exec {fd}>&- && printf -v x %s y && [ "$x" = y ]'
# What select mode needs of python3 -I: os.pread, and os.open, os.stat, os.unlink and os.rename that
# take a folder descriptor, and os.stat that can leave a symbolic link unfollowed.
PYTHON_PROBE = ("import os, sys\n"
                "sys.exit(0 if hasattr(os, 'pread') and {os.open, os.stat, os.unlink, os.rename} <= os.supports_dir_fd"
                " and os.stat in os.supports_follow_symlinks else 1)")


def select_skip(bash=None, python=None):
    """None when bash and python3, found on PATH as the cases find them unless given, have what
    select mode needs, BASH_PROBE and PYTHON_PROBE, or the reason why the select-mode cases cannot
    run: a command that is missing, cannot be started, does not end within 60 seconds or fails its
    probe, as a bash 3.2 does, which has no {var} redirections."""
    for name, given, argv in (("bash", bash, ["-c", BASH_PROBE]), ("python3", python, ["-I", "-c", PYTHON_PROBE])):
        found = given or shutil.which(name)
        if found is None:
            return f"{NO_SELECT_HOST}: {name} is not on PATH"
        try:
            done = subprocess.run([found, *argv], stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
        except (OSError, subprocess.SubprocessError) as error:
            return f"{NO_SELECT_HOST}: {name} cannot be run to its end, {type(error).__name__}"
        if done.returncode != 0:
            return f"{NO_SELECT_HOST}: {name} fails its probe with exit {done.returncode}"
    return None


def select_phase(lines: list, failures: list, pinned, reason, skips: list, behave=None) -> bool:
    """Run the select-mode cases through behave, select_behaviour unless given, or, when reason names
    why this host cannot run them, run none and note the skip in skips. True when a case ran or the
    skip was noted, so that the test passes on such a host as it did on main; False when no case
    ran on a host that can run them."""
    if reason is not None:
        skips.append((SELECT_LABEL, reason))
        return True
    return bool((behave or select_behaviour)(lines, failures, pinned))


def proc_skip(proc: str = "/proc"):
    """None when the files under proc that the cases of NO_PROC read are there, or NO_PROC."""
    status, mem = os.path.join(proc, "self", "status"), os.path.join(proc, "self", "mem")
    return None if os.access(status, os.R_OK) and os.path.exists(mem) else NO_PROC
# The form of the summary line that this test printed on main before select mode. The run without
# select mode prints this test's output through its last run line, so a summary of another form, such
# as one that counts the select-mode cases, changes the output of that run.
MAIN_SUMMARY = re.compile(r"OK: [0-9]+ workflows, [0-9]+ run steps, [0-9]+ command lines in "
                          r"tools/run_all_checks\.sh, [0-9]+ behaviour cases, [0-9]+ reading cases")


def acl_entries(path: Path):
    """The access ACL of path, read from its system.posix_acl_access attribute, as a tuple of
    (tag, id, permission bits), id being None for an entry that names no user or group; or None
    when path has no extended ACL."""
    try:
        data = os.getxattr(path, "system.posix_acl_access", follow_symlinks=False)
    except OSError as error:
        if error.errno in (errno.ENODATA, errno.EOPNOTSUPP):
            return None
        raise
    if len(data) < 4 or (len(data) - 4) % 8 or struct.unpack_from("<I", data)[0] != 2:
        raise ValueError(f"{path}: an access ACL of an unknown form: {data!r}")
    entries = []
    for offset in range(4, len(data), 8):
        tag, perm, ident = struct.unpack_from("<HHI", data, offset)
        entries.append((ACL_TAGS.get(tag, tag), ident if tag in (0x02, 0x08) else None, perm))
    return tuple(entries)


def default_acl_skip(which=shutil.which):
    """None when a folder can be given DEFAULT_ACL here and a file created in it inherits it, or
    the reason why the ACL case cannot run: no setfacl, which finds commands as shutil.which does,
    no os.getxattr, a setfacl that fails, as on a file system without ACLs, or a file that inherits
    no ACL, a setfacl that cannot be started, as one whose interpreter is missing, or one that does
    not end within 60 seconds."""
    setfacl = which("setfacl")
    if setfacl is None:
        return NO_SETFACL
    if not hasattr(os, "getxattr"):
        return "this Python has no os.getxattr, so the ACL of the status file cannot be read"
    with tempfile.TemporaryDirectory() as name:
        try:
            done = subprocess.run([setfacl, "-d", "-m", DEFAULT_ACL, name], stdin=subprocess.DEVNULL,
                                  capture_output=True, timeout=60)
        except (OSError, subprocess.SubprocessError) as error:
            return f"{SETFACL_UNSTARTED}: {type(error).__name__}"
        if done.returncode != 0:
            cause = done.stderr.decode("utf-8", "replace").strip().splitlines()
            return (f"setfacl -d -m {DEFAULT_ACL} exits {done.returncode} on a temporary folder"
                    f"{': ' + cause[0] if cause else ''}")
        probe = Path(name) / "probe"
        probe.write_bytes(b"")
        if acl_entries(probe) is None:
            return "a file created in a temporary folder with a default ACL inherits no ACL here"
    return None


def leftover(tmp: Path) -> list:
    """The names in tmp of a temporary file beside the status path tmp/status, or of a
    private folder that a run made beside it."""
    return sorted(p.name for p in tmp.iterdir() if p.name.startswith((".status.", ".run_all_checks.")))


def run_select(lines: list, pinned: tuple, select, codes: str = "", setting=None, script=None,
               bash_env=None, break_spec=None, from_stdin: bool = False, unreadable: bool = False,
               extra=None, nodes=(), fsize=None, pipes: bool = False, probe=(), clock=None,
               timeout: int = 300, bare=(), status_before=None, files=None, kept=(),
               start: str = "root", xfsz: str = "default", umask=None, default_acl: bool = False,
               stdin_closed: bool = False, stdout_closed: bool = False, sigpipe: str = "default",
               xfsz_probe: bool = False, folders=(), inspect=None):
    """Run the script in select mode in a stub tree, from the tree's folder, and return its
    result: code (the exit status, or "timed out"), log, out, err, status (the bytes of the
    status file, or None when it is no regular file), select (the bytes of the select file, or
    None), injected (whether a file named injected appeared), probed (the probe lines), kept (for
    each path of kept, its bytes before and after the run), xfsz (with xfsz_probe, the lines of the
    SIGXFSZ probe of the shell stubs), status_mode (with umask, the permission bits of the status
    file, or None), status_acl (with default_acl, the access ACL of the status file as acl_entries
    reads it, or None when it has none), status_folder (whether a folder is at the status path) and
    leftover (the names in the tree's folder of a temporary file beside the status path, which start with
    .status., or of a private folder, which start with .run_all_checks.).

    select is the bytes of the file select in the tree, or None for no such file.
    RUN_ALL_CHECKS_SELECT and RUN_ALL_CHECKS_STATUS name the files select and status in the tree,
    unless setting maps either to another value, in which {tmp} stands for the tree, or to None,
    which leaves it unset. The status file holds status_before before the run, or there is none,
    as select mode requires. files maps further paths of the tree to their bytes, {tmp} in them
    standing for the tree. nodes then replace or add paths of the tree: (name, "fifo") or (name,
    "symlink", target). kept names paths of the tree, relative to it, whose bytes, or None where no
    regular file is, are noted before the run and after it. script is the bytes to run in place of
    the script; bash_env is the text of a file that BASH_ENV names, which bash reads before the
    script, {tmp} standing for the tree; break_spec is (stub, kind) or (stub, kind, argument): that
    stub replaces the status file with a folder or an empty file, writes over its first or last
    byte, adds bytes at its end or cuts it short, as PY_STUB describes. With stdin_closed, the
    script is started with its standard input closed; with stdout_closed, its standard output is a
    pipe whose reading end is closed, and SIGPIPE is at its default or, with sigpipe ignore,
    ignored. With from_stdin, bash reads
    the script from its standard input; with unreadable, the select file has mode 000; fsize is a
    file size limit for the run, under which a write past it fails; xfsz is the disposition of
    SIGXFSZ that the script is given, default or ignore; with pipes the script's output goes to
    pipes, not files; clock is (before, after): the clock file of CLOCK_ENV holds before, and the
    first stub rewrites it to after. extra maps further variables of the environment to their
    values; probe is as for run_case; bare, when not empty, names the only commands that PATH holds,
    such as bash and python3; umask is the umask that the script is given; with default_acl, the
    tree's folder gets the default ACL DEFAULT_ACL through setfacl -d -m just before the run, so
    that the status file inherits it, and a setfacl that fails ends the test. start is where
    the script is started from: root, the tree, by its absolute path; slash, the folder /, by its
    absolute path; tools, the tools folder, as run_all_checks.sh; or cdpath, the tree, as
    tools/run_all_checks.sh, with CDPATH naming another folder that holds a tools folder. The run is
    stopped after timeout seconds. folders names further folders of the tree, made before files;
    inspect, when given, is called with the tree's folder after the run, and what it returns is
    inspected."""
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        env = make_tree(tmp, lines, True, pinned[0], script)
        for folder in folders:
            (tmp / folder).mkdir()
        for path, data in (files or {}).items():
            (tmp / path).write_bytes(data.replace(b"{tmp}", str(tmp).encode()))
        if xfsz_probe:
            env["RUN_ALL_CHECKS_XFSZ"] = str(tmp / "xfsz")
            env["RUN_ALL_CHECKS_XFSZ_BIT"] = str(signal.SIGXFSZ - 1)
        if bare:
            (tmp / "bare").mkdir()
            for command in bare:
                (tmp / "bare" / command).symlink_to(os.path.realpath(tmp / "bin" / command))
            env["PATH"] = str(tmp / "bare")
        env["RUN_ALL_CHECKS_CODES"] = codes
        env["CLAUDE_STUB_VERSION"] = pinned[1]
        env["CLAUDE_STUB_FAIL"] = ""
        env.update(extra or {})
        (tmp / "log").write_text("", encoding="utf-8")
        if select is not None:
            (tmp / "select").write_bytes(select)
        if status_before is not None:
            (tmp / "status").write_bytes(status_before)
        for node in nodes:
            path = tmp / node[0]
            if path.is_symlink() or path.exists():
                path.unlink()
            if node[1] == "fifo":
                os.mkfifo(path)
            else:
                path.symlink_to(node[2].replace("{tmp}", str(tmp)))
        values = {"RUN_ALL_CHECKS_SELECT": "{tmp}/select", "RUN_ALL_CHECKS_STATUS": "{tmp}/status"}
        values.update(setting or {})
        for key, value in values.items():
            if value is not None:
                env[key] = value.replace("{tmp}", str(tmp))
        if clock is not None:
            (tmp / "clock").write_text(clock[0], encoding="utf-8")
            env["RUN_ALL_CHECKS_CLOCK"] = str(tmp / "clock")
            env["RUN_ALL_CHECKS_CLOCK_AFTER"] = clock[1]
            bash_env = CLOCK_ENV
        if bash_env is not None:
            (tmp / "bash-env").write_text(bash_env.replace("{tmp}", str(tmp)), encoding="utf-8")
            env["BASH_ENV"] = str(tmp / "bash-env")
        if break_spec:
            env["RUN_ALL_CHECKS_BREAK"] = f"{break_spec[0]}={break_spec[1]}={tmp / 'status'}"
            if len(break_spec) > 2:
                env["RUN_ALL_CHECKS_BREAK_ARG"] = break_spec[2]
        if probe:
            env["RUN_ALL_CHECKS_PROBE"] = str(tmp / "probe")
            env["RUN_ALL_CHECKS_PROBE_NAMES"] = " ".join(probe)
        if unreadable:
            (tmp / "select").chmod(0)
        if default_acl:
            subprocess.run([shutil.which("setfacl") or "setfacl", "-d", "-m", DEFAULT_ACL, str(tmp)],
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=60, check=True)

        def snapshot():
            return {path: (tmp / path).read_bytes() if (tmp / path).is_file() else None for path in kept}

        before = snapshot()

        def limit():
            signal.signal(signal.SIGXFSZ, signal.SIG_IGN if xfsz == "ignore" else signal.SIG_DFL)
            if stdout_closed and sigpipe == "ignore":
                signal.signal(signal.SIGPIPE, signal.SIG_IGN)
            if fsize is not None:
                resource.setrlimit(resource.RLIMIT_FSIZE, (fsize, fsize))
            if umask is not None:
                os.umask(umask)
            if stdin_closed:
                os.close(0)

        argv, cwd = ["bash", str(tmp / "tools" / "run_all_checks.sh")], tmp
        if from_stdin:
            argv = ["bash"]
        elif start == "slash":
            cwd = Path("/")
        elif start == "tools":
            argv, cwd = ["bash", "run_all_checks.sh"], tmp / "tools"
        elif start == "cdpath":
            (tmp / "elsewhere" / "tools").mkdir(parents=True)
            env["CDPATH"] = str(tmp / "elsewhere")
            argv = ["bash", "tools/run_all_checks.sh"]
        with open(tmp / "out", "wb") as out, open(tmp / "err", "wb") as err, \
                open(tmp / "tools" / "run_all_checks.sh", "rb") if from_stdin else open(os.devnull, "rb") as stdin:
            try:
                if pipes:
                    done = subprocess.run(argv, cwd=cwd, env=env, stdin=stdin, capture_output=True,
                                          timeout=timeout, preexec_fn=limit)
                    out.write(done.stdout)
                    err.write(done.stderr)
                elif stdout_closed:
                    reader, writer = os.pipe()
                    os.close(reader)
                    try:
                        done = subprocess.run(argv, cwd=cwd, env=env, stdin=stdin, stdout=writer, stderr=err,
                                              timeout=timeout, preexec_fn=limit)
                    finally:
                        os.close(writer)
                else:
                    done = subprocess.run(argv, cwd=cwd, env=env, stdin=stdin, stdout=out, stderr=err,
                                          timeout=timeout, preexec_fn=limit)
                code = done.returncode
            except subprocess.TimeoutExpired:
                code = "timed out"
        log = (tmp / "log").read_text(encoding="utf-8").splitlines()
        log = [re.sub(r"plugin validate \S+/skills --strict", "plugin validate STAGED --strict", l) for l in log]
        if unreadable:
            (tmp / "select").chmod(0o644)
        # A status file created under a umask that removes its owner's read is made readable here, so
        # that its bytes can be compared; the mode it had is kept in status_mode.
        status_mode = None
        status_acl = acl_entries(tmp / "status") if default_acl and (tmp / "status").is_file() else None
        if umask is not None and (tmp / "status").is_file():
            status_mode = stat.S_IMODE((tmp / "status").stat().st_mode)
            (tmp / "status").chmod(status_mode | 0o600)
        return SimpleNamespace(
            inspected=inspect(tmp) if inspect is not None else None,
            status_mode=status_mode, status_acl=status_acl, leftover=leftover(tmp),
            status_folder=(tmp / "status").is_dir(),
            code=code, log=log, tmp=str(tmp),
            out=(tmp / "out").read_bytes().decode("utf-8", "replace"),
            err=(tmp / "err").read_bytes().decode("utf-8", "replace"),
            status=(tmp / "status").read_bytes() if (tmp / "status").is_file() else None,
            select=(tmp / "select").read_bytes() if (tmp / "select").is_file() else None,
            injected=(tmp / "injected").exists(),
            probed=(tmp / "probe").read_text(encoding="utf-8").splitlines() if (tmp / "probe").exists() else [],
            kept={path: (before[path], after) for path, after in snapshot().items()},
            xfsz=(tmp / "xfsz").read_text(encoding="utf-8").splitlines() if (tmp / "xfsz").exists() else [])


def run_overlapping(lines: list, pinned: tuple, select: bytes, holder: str) -> SimpleNamespace:
    """Run the script in select mode twice in 1 stub tree, both runs naming the same select file
    and the same status path, from the tree's folder: run A, whose stub holder waits until it is
    released, and, while it waits, run B, to its end; then release A. Return held (whether A's stub
    began to wait), the exit status, standard output and standard error of each run (code_a, out_a,
    err_a, code_b, out_b, err_b), the bytes of the status file just before B, just after it and at
    the end (status_mid, status_b, status, each None when no regular file is there), the log of
    both runs and tmp."""
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        env = make_tree(tmp, lines, True, pinned[0])
        env.update({"RUN_ALL_CHECKS_CODES": "", "CLAUDE_STUB_VERSION": pinned[1], "CLAUDE_STUB_FAIL": "",
                    "RUN_ALL_CHECKS_SELECT": str(tmp / "select"), "RUN_ALL_CHECKS_STATUS": str(tmp / "status")})
        (tmp / "log").write_text("", encoding="utf-8")
        (tmp / "select").write_bytes(select)
        argv = ["bash", str(tmp / "tools" / "run_all_checks.sh")]

        def status():
            return (tmp / "status").read_bytes() if (tmp / "status").is_file() else None

        with open(tmp / "out-a", "wb") as out, open(tmp / "err-a", "wb") as err:
            first = subprocess.Popen(argv, cwd=tmp, env={**env, "RUN_ALL_CHECKS_HOLD": f"{holder}={tmp / 'hold'}"},
                                     stdin=subprocess.DEVNULL, stdout=out, stderr=err)
            try:
                for _ in range(6000):
                    if (tmp / "hold.held").exists() or first.poll() is not None:
                        break
                    time.sleep(0.02)
                held = (tmp / "hold.held").exists()
                status_mid = status()
                second = subprocess.run(argv, cwd=tmp, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                                        timeout=300)
                status_b = status()
            finally:
                (tmp / "hold.release").write_text("", encoding="utf-8")
                try:
                    code_a = first.wait(timeout=300)
                except subprocess.TimeoutExpired:
                    first.kill()
                    first.wait()
                    code_a = "timed out"
        log = (tmp / "log").read_text(encoding="utf-8").splitlines()
        log = [re.sub(r"plugin validate \S+/skills --strict", "plugin validate STAGED --strict", l) for l in log]
        return SimpleNamespace(
            held=held, code_a=code_a, code_b=second.returncode, tmp=str(tmp), log=log,
            out_a=(tmp / "out-a").read_bytes().decode("utf-8", "replace"),
            err_a=(tmp / "err-a").read_bytes().decode("utf-8", "replace"),
            out_b=second.stdout.decode("utf-8", "replace"), err_b=second.stderr.decode("utf-8", "replace"),
            status_mid=status_mid, status_b=status_b, status=status())


def run_blocked(lines: list, pinned: tuple, last: str, tail: bytes) -> SimpleNamespace:
    """Run the script in select mode with an empty select file in a stub tree, from the tree's
    folder, its standard output a pipe that this test has filled, so that the write of its summary,
    the first line that it prints, waits. Once its progress file holds the seen record of the last
    run line last, wait 0.5 seconds more, note what the status path holds (status_mid), and add
    tail at the end of the file there, as another process that writes a record of its own while
    the run prints its summary, and note what the status path then holds (status_forged) and
    whether the run was still going (alive); then read the pipe to its end and wait for the run.
    Return reached (whether the progress file got that record), code, out (what the run printed,
    after the bytes that filled the pipe), err, status_mid, status_forged, alive, status (the bytes
    at the status path at the end, or None when no regular file is there), leftover and tmp."""
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        env = make_tree(tmp, lines, True, pinned[0])
        env.update({"RUN_ALL_CHECKS_CODES": "", "CLAUDE_STUB_VERSION": pinned[1], "CLAUDE_STUB_FAIL": "",
                    "RUN_ALL_CHECKS_SELECT": str(tmp / "select"), "RUN_ALL_CHECKS_STATUS": str(tmp / "status")})
        (tmp / "log").write_text("", encoding="utf-8")
        (tmp / "select").write_bytes(b"")
        reader, writer = os.pipe()
        filled = 0
        flags = fcntl.fcntl(writer, fcntl.F_GETFL)
        fcntl.fcntl(writer, fcntl.F_SETFL, flags | os.O_NONBLOCK)
        try:
            while True:
                filled += os.write(writer, b"f" * 4096)
        except BlockingIOError:
            pass
        fcntl.fcntl(writer, fcntl.F_SETFL, flags)
        reached, status_mid, status_forged, alive, data = False, None, None, False, b""
        with open(tmp / "err", "wb") as err:
            try:
                run = subprocess.Popen(["bash", str(tmp / "tools" / "run_all_checks.sh")], cwd=tmp, env=env,
                                       stdin=subprocess.DEVNULL, stdout=writer, stderr=err)
            finally:
                os.close(writer)
            try:
                wanted = f"seen\t{last}\n".encode()
                for _ in range(6000):
                    progress = list(tmp.glob(".run_all_checks.*/progress"))
                    if progress and progress[0].read_bytes().endswith(wanted):
                        reached = True
                        break
                    if run.poll() is not None:
                        break
                    time.sleep(0.01)
                time.sleep(0.5)
                status_mid = (tmp / "status").read_bytes() if (tmp / "status").is_file() else None
                if (tmp / "status").is_file():
                    with open(tmp / "status", "ab") as out:
                        out.write(tail)
                    status_forged = (tmp / "status").read_bytes()
                    alive = run.poll() is None
            finally:
                while True:
                    chunk = os.read(reader, 65536)
                    if not chunk:
                        break
                    data += chunk
                os.close(reader)
                try:
                    code = run.wait(timeout=300)
                except subprocess.TimeoutExpired:
                    run.kill()
                    run.wait()
                    code = "timed out"
        return SimpleNamespace(
            reached=reached, code=code, tmp=str(tmp), status_mid=status_mid, leftover=leftover(tmp),
            status_forged=status_forged, alive=alive,
            out=data[filled:].decode("utf-8", "replace"),
            err=(tmp / "err").read_bytes().decode("utf-8", "replace"),
            status=(tmp / "status").read_bytes() if (tmp / "status").is_file() else None)


def run_racing(lines: list, pinned: tuple, select: bytes) -> SimpleNamespace:
    """Start the script in select mode twice at once in 1 stub tree, both runs naming the same select
    file and the same status path, from the tree's folder, each with BARRIER_ENV, so that each stops
    just before its exclusive create of the status file, after every check before it; once both
    have stopped, or after 60 seconds, release both together and wait for both to end. Return ready
    (how many runs stopped there), codes, outs and errs (of each run, in order), the bytes of the
    status file at the end (status, or None when it is no regular file), the log of both runs and
    tmp."""
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        env = make_tree(tmp, lines, True, pinned[0])
        (tmp / "bash-env").write_text(BARRIER_ENV.replace("{tmp}", str(tmp)), encoding="utf-8")
        (tmp / "barrier.py").write_bytes(BARRIER_PY)
        env.update({"RUN_ALL_CHECKS_CODES": "", "CLAUDE_STUB_VERSION": pinned[1], "CLAUDE_STUB_FAIL": "",
                    "RUN_ALL_CHECKS_SELECT": str(tmp / "select"), "RUN_ALL_CHECKS_STATUS": str(tmp / "status"),
                    "BASH_ENV": str(tmp / "bash-env")})
        (tmp / "log").write_text("", encoding="utf-8")
        (tmp / "select").write_bytes(select)
        argv = ["bash", str(tmp / "tools" / "run_all_checks.sh")]
        runs, codes, streams = [], [], []
        try:
            for index in (0, 1):
                streams += [open(tmp / f"out-{index}", "wb"), open(tmp / f"err-{index}", "wb")]
                runs.append(subprocess.Popen(argv, cwd=tmp, env=env, stdin=subprocess.DEVNULL,
                                             stdout=streams[-2], stderr=streams[-1]))
            for _ in range(6000):
                if len(list(tmp.glob("ready-*"))) >= 2 or any(run.poll() is not None for run in runs):
                    break
                time.sleep(0.01)
            ready = len(list(tmp.glob("ready-*")))
        finally:
            (tmp / "go").write_text("", encoding="utf-8")
            for run in runs:
                try:
                    codes.append(run.wait(timeout=300))
                except subprocess.TimeoutExpired:
                    run.kill()
                    run.wait()
                    codes.append("timed out")
            for stream in streams:
                stream.close()
        log =(tmp / "log").read_text(encoding="utf-8").splitlines()
        log = [re.sub(r"plugin validate \S+/skills --strict", "plugin validate STAGED --strict", l) for l in log]
        return SimpleNamespace(
            ready=ready, codes=codes, tmp=str(tmp), log=log,
            outs=[(tmp / f"out-{i}").read_bytes().decode("utf-8", "replace") for i in (0, 1)],
            errs=[(tmp / f"err-{i}").read_bytes().decode("utf-8", "replace") for i in (0, 1)],
            status=(tmp / "status").read_bytes() if (tmp / "status").is_file() else None)


def status_problems(status, run_lines: list, chosen: list, rcs: dict, code, times=None, never=()) -> list:
    """What is wrong with the bytes status of the status file of a select-mode run over run_lines,
    in which the run lines of chosen ran, each exiting with its status in rcs, or 0, the lines of
    never were selected and never ran, and the script exited with code: the records must be the
    mode record, then for each run line in order its seen record and, when chosen, its result
    record, whose time is that in times or matches EPOCH_TIME, then a never-run record for each
    line of never, and last the exit record."""
    if status is None:
        return ["there is no status file"]
    text = status.decode("utf-8", "replace")
    if not text.endswith("\n"):
        return [f"the status file {text[-200:]!r} does not end in a line feed"]
    records = [record.split("\t") for record in text[:-1].split("\n")]
    want = [["mode", "select-v1"]]
    for line in run_lines:
        want.append(["seen", line])
        if line in chosen:
            want.append(["result", line, str(rcs.get(line, 0))])
    want += [["never-run", line] for line in never]
    want.append(["exit", str(code)])
    got = [record[:3] if record[0] == "result" else record for record in records]
    problems = []
    if got != want:
        at = next((i for i, (g, w) in enumerate(zip(got, want)) if g != w), min(len(got), len(want)))
        problems.append(f"the status file holds {len(got)} records, {len(want)} wanted, and record {at + 1} is "
                        f"{records[at] if at < len(records) else None!r}, not {want[at] if at < len(want) else None!r}")
    for record in records:
        if record[0] != "result":
            continue
        wanted = (times or {}).get(record[1]) if len(record) > 1 else None
        if len(record) != 4 or not (record[3] == wanted if wanted is not None else EPOCH_TIME.fullmatch(record[3])):
            problems.append(f"the result record {record!r} has not 4 fields with the time "
                            f"{wanted if wanted is not None else EPOCH_TIME.pattern}")
    return problems


def select_output(chosen: list, rcs: dict, never=(), notes=(), more_failed=(), after=()) -> str:
    """The standard output of a select-mode run in which the run lines of chosen ran, in order,
    each exiting with its status in rcs, or 0, and printing nothing; the lines of never were
    selected and never ran, notes are the further lines that name what failed, more_failed
    the further entries of the summary, and after the lines after the summary."""
    return _select_output(chosen, rcs, never, notes, more_failed) + "".join(f"==> {line}\n" for line in after)


def _select_output(chosen: list, rcs: dict, never, notes, more_failed) -> str:
    """select_output up to the end of its summary."""
    out, failed = [], []
    for line in chosen:
        out.append(f"==> {line}\n")
        if rcs.get(line, 0):
            out.append(f"==> exit {rcs[line]}: {line}\n")
            failed.append(f"  {line} (exit {rcs[line]})\n")
    out += [f"==> never run: {line}\n" for line in never]
    out += [f"==> {note}\n" for note in notes]
    failed += [f"  {line} (selected, never run)\n" for line in never]
    failed += [f"  {entry}\n" for entry in more_failed]
    if failed:
        return "".join(out) + f"==> {len(failed)} of the commands failed:\n" + "".join(failed)
    return "".join(out) + "==> every selected command passed\n"


def select_refusals(first: str, middle: str, claude_line: str) -> tuple:
    """The select-mode settings that the script must refuse before it runs anything: (label,
    keyword arguments of run_select, the cause it must give, the status bytes it must leave at the
    path status of the tree, or UNTOUCHED when None is not given, or no regular file for "none",
    and whether the select file must stay as given). Each selects the valid line middle, unless it
    sets the select file to bytes of its own. The status file holds UNTOUCHED before the run unless
    the case sets status_before; every path of its kept must hold after the run what it held
    before, a regular file, but for nowhere, which must name nothing before the run and after it."""
    valid = f"{middle}\n".encode()
    unknown = "python3 -I tools/no-such-check.py"
    original = SCRIPT.read_bytes()
    script = "tools/run_all_checks.sh"
    check = stub_name(middle)[0]
    workflow = ".github/workflows/plugin-validate.yml"
    exists = "RUN_ALL_CHECKS_STATUS names a path that exists already"
    other = "RUN_ALL_CHECKS_STATUS names something other than a regular file"
    uncreated = "it cannot create the status file and its progress file"
    tabbed =original.replace(f"\nrun {first}\n".encode(), f"\nrun {first.replace(' ', chr(9), 1)}\n".encode(), 1)
    no_run = original.replace(b"\nrun ", b"\n#run ")
    cases = []
    # Root reads a file of mode 000, so this case runs only for another user.
    if os.geteuid() != 0:
        cases.append(("a select file that cannot be opened", {"select": valid, "unreadable": True},
                      "the select file cannot be read"))
    mem = "a select file whose read fails at its first byte"
    if proc_skip() is not None:
        SKIPS.append((f"select mode refusing {mem}", proc_skip()))
    else:
        cases.append((mem, {"select": valid, "nodes": (("mem", "symlink", "/proc/self/mem"),),
                            "setting": {"RUN_ALL_CHECKS_SELECT": "{tmp}/mem"}}, "the select file cannot be read"))
    cases += [
        ("a read of the select file that fails after 5 bytes",
         {"select": f"{first}\n{middle}\n".encode(), "bash_env": READ_FAILS.replace("WHICH", "read:*/select")},
         "the select file cannot be read"),
        ("a read of the script's own file that fails after 5 bytes",
         {"select": valid, "bash_env": READ_FAILS.replace("WHICH", "read:*/run_all_checks.sh")},
         "it cannot read this script's own file"),
        ("a PATH without python3, which select mode needs",
         {"select": valid, "status_before": None, "bare": ("bash",)},
         "it cannot run python3 -I, which select mode needs", "none"),
        ("a script read from standard input, which has no file of its own", {"select": b"", "from_stdin": True},
         "it cannot read this script's own file"),
        ("a script with no run line", {"select": valid, "script": no_run},
         "it read no run line from this script's own file"),
        ("a script with a tab in a run line", {"select": valid, "script": tabbed},
         "a run line of this script holds a tab, which a record cannot hold: "
         + bash_q("run " + first.replace(" ", "\t", 1))),
        ("only RUN_ALL_CHECKS_SELECT set", {"select": valid, "setting": {"RUN_ALL_CHECKS_STATUS": None}},
         "it needs both RUN_ALL_CHECKS_SELECT and RUN_ALL_CHECKS_STATUS"),
        ("only RUN_ALL_CHECKS_STATUS set", {"select": valid, "setting": {"RUN_ALL_CHECKS_SELECT": None}},
         "it needs both RUN_ALL_CHECKS_SELECT and RUN_ALL_CHECKS_STATUS"),
        ("an empty RUN_ALL_CHECKS_SELECT", {"select": valid, "setting": {"RUN_ALL_CHECKS_SELECT": ""}},
         "RUN_ALL_CHECKS_SELECT is not an absolute path"),
        ("an empty RUN_ALL_CHECKS_SELECT with RUN_ALL_CHECKS_STATUS unset",
         {"select": valid, "setting": {"RUN_ALL_CHECKS_SELECT": "", "RUN_ALL_CHECKS_STATUS": None}},
         "it needs both RUN_ALL_CHECKS_SELECT and RUN_ALL_CHECKS_STATUS"),
        ("an empty RUN_ALL_CHECKS_STATUS with RUN_ALL_CHECKS_SELECT unset",
         {"select": valid, "setting": {"RUN_ALL_CHECKS_SELECT": None, "RUN_ALL_CHECKS_STATUS": ""}},
         "it needs both RUN_ALL_CHECKS_SELECT and RUN_ALL_CHECKS_STATUS"),
        ("an empty RUN_ALL_CHECKS_STATUS", {"select": valid, "setting": {"RUN_ALL_CHECKS_STATUS": ""}},
         "RUN_ALL_CHECKS_STATUS is not an absolute path"),
        ("a relative RUN_ALL_CHECKS_SELECT", {"select": valid, "setting": {"RUN_ALL_CHECKS_SELECT": "select"}},
         "RUN_ALL_CHECKS_SELECT is not an absolute path"),
        ("a relative RUN_ALL_CHECKS_STATUS", {"select": valid, "setting": {"RUN_ALL_CHECKS_STATUS": "status"}},
         "RUN_ALL_CHECKS_STATUS is not an absolute path"),
        ("a select file that does not exist", {"select": None}, "the select file is not a regular file"),
        ("a select file that is a folder", {"select": valid, "setting": {"RUN_ALL_CHECKS_SELECT": "{tmp}/tools"}},
         "the select file is not a regular file"),
        ("a select file that is a FIFO", {"select": None, "nodes": (("select", "fifo"),), "timeout": 30},
         "the select file is not a regular file"),
        ("the 2 variables naming the same path",
         {"select": valid, "setting": {"RUN_ALL_CHECKS_STATUS": "{tmp}/select"}},
         "RUN_ALL_CHECKS_SELECT and RUN_ALL_CHECKS_STATUS name the same file", None, True),
        ("the 2 variables naming the same file through a symbolic link",
         {"select": valid, "nodes": (("alias", "symlink", "{tmp}/select"),),
          "setting": {"RUN_ALL_CHECKS_STATUS": "{tmp}/alias"}},
         "RUN_ALL_CHECKS_SELECT and RUN_ALL_CHECKS_STATUS name the same file", None, True),
        ("a status path that is a folder", {"select": valid, "setting": {"RUN_ALL_CHECKS_STATUS": "{tmp}/tools"}},
         other),
        ("a status path that is a symbolic link to /dev/null",
         {"select": valid, "nodes": (("null", "symlink", "/dev/null"),),
          "setting": {"RUN_ALL_CHECKS_STATUS": "{tmp}/null"}},
         other),
        ("a status path that is a FIFO", {"select": valid, "nodes": (("status", "fifo"),), "timeout": 30},
         other, "none"),
        ("a status path that names a regular file, as an earlier status file", {"select": valid}, exists),
        ("a status path that names an empty regular file", {"select": valid, "status_before": b""}, exists, b""),
        ("a status path that names this script", {"select": valid, "kept": (script,),
                                                   "setting": {"RUN_ALL_CHECKS_STATUS": f"{{tmp}}/{script}"}},
         exists),
        ("a status path that names the selected check", {"select": valid, "kept": (check,),
                                                         "setting": {"RUN_ALL_CHECKS_STATUS": f"{{tmp}}/{check}"}},
         exists),
        ("a status path that names plugin-validate.yml, which the run reads",
         {"select": valid, "kept": (workflow,), "setting": {"RUN_ALL_CHECKS_STATUS": f"{{tmp}}/{workflow}"}},
         exists),
        ("a status path that is a symbolic link that names no file",
         {"select": valid, "nodes": (("status", "symlink", "{tmp}/nowhere"),), "kept": ("nowhere",)},
         exists, "none"),
        ("a status path in a folder that does not exist",
         {"select": valid, "setting": {"RUN_ALL_CHECKS_STATUS": "{tmp}/no-such-folder/status"}}, uncreated),
        ("a mode that cannot be set on the progress file, after which the empty status file is removed",
         {"select": valid, "status_before": None, "bash_env": FCHMOD_FAILS.replace("WHICH", "create")},
         uncreated, "none"),
        ("a status path that becomes an empty regular file just before the create",
         {"select": valid, "status_before": None, **swap(CREATE_STATUS, "empty")}, exists, b""),
        ("a status path that becomes a FIFO just before the create",
         {"select": valid, "status_before": None, "timeout": 30, **swap(CREATE_STATUS, "fifo")}, other, "none"),
        ("a status path that becomes a hard link to this script just before the create",
         {"select": valid, "status_before": None, "kept": (script,), **swap(CREATE_STATUS, "hard link")},
         exists, original),
        ("a status path that becomes a symbolic link that names no file just before the create, which creates "
         "nothing where it points",
         {"select": valid, "status_before": None, "kept": ("nowhere",), **swap(CREATE_STATUS, "nowhere")},
         exists, "none"),
        ("a mode that cannot be set on the progress file after another process put its file at the status path, "
         "which is kept",
         {"select": valid, "status_before": None, **hook("create", FCHMOD_FAILS_AFTER_SWAP)}, uncreated, OTHER_RUN),
        ("an open of the progress file that fails, after which the empty status file is removed",
         {"select": valid, "status_before": None, "bash_env": EXEC_FAILS}, "it cannot open its progress file",
         "none"),
        ("an open of the progress file that fails after another process put its file at the status path, which is "
         "kept",
         {"select": valid, "status_before": None, **swap(OPEN_PROGRESS, "other"),
          "bash_env": EXEC_FAILS + swap(OPEN_PROGRESS, "other")["bash_env"]},
         "it cannot open its progress file", OTHER_RUN),
        ("a first record that cannot be written to the progress file, SIGXFSZ ignored",
         {"select": valid, "status_before": None, "fsize": 0, "pipes": True, "xfsz": "ignore"},
         "it cannot write its progress file", "none"),
        ("a first record that cannot be written to the progress file, SIGXFSZ at its default",
         {"select": valid, "status_before": None, "fsize": 0, "pipes": True},
         "it cannot write its progress file", "none"),
        ("a first record of which only 5 bytes can be written to the progress file",
         {"select": valid, "status_before": None, "fsize": 5, "pipes": True},
         "it cannot write its progress file", "none"),
        ("a cd that fails", {"select": valid, "status_before": None, "bash_env": CD_FAILS},
         "it cannot enter the repository root", "none"),
        ("a select file that becomes a symbolic link to /dev/null just before its read",
         {"select": valid, **swap(READ_SELECT, "/dev/null", "{tmp}/select")}, "the select file is not a regular file"),
        ("a select file that becomes a FIFO just before its read",
         {"select": valid, "timeout": 30, **swap(READ_SELECT, "fifo", "{tmp}/select")},
         "the select file is not a regular file"),
        ("a script whose own file becomes a symbolic link to /dev/null just before its read",
         {"select": valid, **swap(READ_SCRIPT, "/dev/null", f"{{tmp}}/{script}")},
         "it cannot read this script's own file"),
        ("a script whose own file becomes a FIFO just before its read",
         {"select": valid, "timeout": 30, **swap(READ_SCRIPT, "fifo", f"{{tmp}}/{script}")},
         "it cannot read this script's own file"),
        ("a NUL byte in a line", {"select": f"{middle[:6]}\0{middle[6:]}\n".encode()},
         "the select file holds a NUL byte"),
        ("an empty line", {"select": f"{middle}\n\n".encode()},
         "line 2 of the select file is no run line of this script: ''"),
        ("a line that repeats", {"select": f"{middle}\n{first}\n{middle}\n".encode()},
         f"line 3 of the select file repeats an earlier line: {bash_q(middle)}"),
        ("a last line with no line feed", {"select": f"{first}\n{middle}".encode()},
         "the last line of the select file ends in no line feed"),
        ("an unknown line after a valid one", {"select": f"{middle}\n{unknown}\n".encode()},
         f"line 2 of the select file is no run line of this script: {bash_q(unknown)}"),
        ("a claude validation of plugin_manifests, which is no run line", {"select": f"{claude_line}\n".encode()},
         f"line 1 of the select file is no run line of this script: {bash_q(claude_line)}"),
        ("a run line ending in a carriage return", {"select": f"{middle}\r\n".encode()},
         f"line 1 of the select file is no run line of this script: {bash_q(middle + chr(13))}"),
        ("a run line ending in a space", {"select": f"{middle} \n".encode()},
         f"line 1 of the select file is no run line of this script: {bash_q(middle + ' ')}"),
        ("a run line with its word run", {"select": f"run {middle}\n".encode()},
         f"line 1 of the select file is no run line of this script: {bash_q('run ' + middle)}"),
        ("lines that a shell would expand", {"select": b"$(: > injected)\n`: > injected`\n"},
         f"line 1 of the select file is no run line of this script: {bash_q('$(: > injected)')}"),
        ("an unknown line that the environment presets as a run line",
         {"select": f"{unknown}\n".encode(), "extra": {"select_roster": unknown}},
         f"line 1 of the select file is no run line of this script: {bash_q(unknown)}"),
    ]
    return tuple(case + (None, False)[len(case) - 3:] for case in cases)


def select_behaviour(lines: list, failures: list, pinned: tuple) -> int:
    """The select-mode cases, and the cases of variables of select mode preset in the environment;
    the count of cases run."""
    run_lines = script_units()
    stubs = [line for line in run_lines if stub_name(line) is not None]
    claude = [line for line in lines if line.startswith("claude ")]
    if not stubs or not claude or "plugin_manifests" not in run_lines:
        failures.append("tools/run_all_checks.sh has no run line to stub, no claude validation or no "
                        "plugin_manifests, so the select-mode cases cannot run")
        return 0
    first, middle, last = stubs[0], stubs[len(stubs) // 2], stubs[-1]
    cases = 0

    def check(label, result, chosen, rcs=None, times=None, exit_code=3, never=(), notes=(), more_failed=(),
              status=True, after=(), kept_folder=False):
        rcs = rcs or {}
        # No record file of the publish and no private folder is left, published or not, unless
        # the case keeps a folder that the run did not create, which it then checks itself.
        if result.leftover and not kept_folder:
            failures.append(f"{label}: the run left {result.leftover!r} in its temporary folder")
        ordered = [line for line in run_lines if line in chosen]
        want = expected_calls(ordered)
        if result.code != exit_code:
            failures.append(f"{label}: the script exits {result.code}, not {exit_code}\n"
                            f"{(result.out + result.err)[-2000:]}")
        if calls(result.log) != want:
            failures.append(f"{label}: the calls are {calls(result.log)!r}, not {want!r}")
        if piped(result.log):
            failures.append(f"{label}: a pipe reached {piped(result.log)!r}")
        if status:
            failures.extend(f"{label}: {problem}" for problem in
                            status_problems(result.status, run_lines, chosen, rcs, exit_code, times, never))
        wanted = select_output(ordered, rcs, never, notes, more_failed, after)
        if result.out != wanted:
            failures.append(f"{label}: the standard output is {result.out[-2000:]!r}, not {wanted[-2000:]!r}")
        if result.err:
            failures.append(f"{label}: the standard error is {result.err[-2000:]!r}, not empty")

    cases += 1
    check("select mode with an empty select file", run_select(lines, pinned, b""), [])

    # Select mode has no mandatory checks: each run line alone runs that command and no other.
    for line in run_lines:
        cases += 1
        check(f"select mode with only {line!r}", run_select(lines, pinned, f"{line}\n".encode()), [line])

    cases += 1
    check("select mode with 1 line and its state preset in the environment",
          run_select(lines, pinned, f"{middle}\n".encode(), extra={"select_chosen": first, "select_broken": "1"}),
          [middle])

    cases += 1
    check("select mode on a PATH that holds only bash and python3, as select mode runs builtins and python3 -I only",
          run_select(lines, pinned, f"{first}\n{last}\n".encode(), bare=("bash", "python3")), [first, last])

    cases += 1
    every = "".join(f"{line}\n" for line in reversed(run_lines)).encode()
    check("select mode with every run line, in reverse order", run_select(lines, pinned, every), run_lines)

    cases += 1
    chosen = [first, "plugin_manifests", last]
    result = run_select(lines, pinned, "".join(f"{line}\n" for line in chosen).encode(),
                        codes=f"{stub_name(first)[0]}=1 {stub_name(last)[0]}=2")
    check("select mode with 3 lines, 2 of them failing", result, chosen, {first: 1, last: 2}, exit_code=1)

    for label, before, after, rc, time in CLOCKS:
        cases += 1
        result = run_select(lines, pinned, f"{first}\n".encode(), clock=(before, after),
                            codes=f"{stub_name(first)[0]}={rc}" if rc else "")
        check(f"select mode {label}", result, [first], {first: rc}, {first: time}, exit_code=1 if rc else 3)

    unpublished = "the status record could not be published"
    unwritten = "a record could not be written to the progress file"
    unwritten_entry = "the progress file (a record could not be written)"

    # Another process that writes at the status path while the checks run changes nothing in the
    # record: the publish renames a whole file of the run's records over whatever is there.
    for kind, how, arg in (
            ("file", "replaces the empty status file with another empty file", None),
            ("overwrite", "writes 1 byte X into the empty status file", None),
            ("nul", "writes a NUL byte into the empty status file", None),
            ("add", "adds 8 bytes to the empty status file", b"foreign\n".hex()),
            ("append", "adds many records, ending in an exit record of 3, to the empty status file", None),
            ("unterminated", "adds those records without their last line feed to the empty status file", None),
            ("truncate", "extends the empty status file with NUL bytes", "15")):
        cases += 1
        label = f"select mode where a stub {how} during the run, which leaves the published record as it is"
        spec = (stub_name(first)[0], kind) if arg is None else (stub_name(first)[0], kind, arg)
        check(label, run_select(lines, pinned, f"{first}\n{middle}\n".encode(), break_spec=spec), [first, middle])

    # The publish never writes through what is at the status path: it renames its file over it, so
    # a link put there stays as it was where it points.
    script = "tools/run_all_checks.sh"
    for target, kept, what in (
            ("/dev/null", (), "a symbolic link to /dev/null"), ("fifo", (), "a FIFO"),
            ("script", (script,), "a symbolic link to this script, which is kept"),
            ("hard link", (script,), "a hard link to this script, which is kept"),
            ("empty", (), "an empty regular file"),
            ("nowhere", ("nowhere",), "a symbolic link that names no file, which creates nothing where it points")):
        cases += 1
        label = (f"select mode where the status path becomes {what} just before the open of the progress file, "
                 "which leaves the published record as it is")
        result = run_select(lines, pinned, f"{first}\n".encode(), kept=kept, **swap(OPEN_PROGRESS, target))
        check(label, result, [first])
        for path, (before, after) in result.kept.items():
            if after != before:
                failures.append(f"{label}: {path} held {before!r:.200} before the run and {after!r:.200} after it")

    cases += 1
    label = "select mode where bytes are added at the status path just before the publish"
    check(label, run_select(lines, pinned, f"{first}\n".encode(), bash_env=ADD_BEFORE_PUBLISH,
                            files={"add.py": ADD_PY}), [first])

    # A write at the status path while the run waits to write its summary changes nothing either:
    # the publish comes only after the last line of the summary has been written.
    cases += 1
    label = "select mode whose standard output blocks during its summary, while another process writes at the status path"
    blocked = run_blocked(lines, pinned, run_lines[-1], forged_record(run_lines, []))
    # What another process wrote there is a whole record of a pass, which the consumer rule must not
    # accept while the run is still going, and the run's own record after its exit must be accepted.
    if not blocked.alive or consumer_accepts(None, blocked.status_forged, run_lines, []):
        failures.append(f"{label}: while the run was going (alive {blocked.alive}), the consumer rule accepts "
                        f"{blocked.status_forged!r:.300} at the status path, so it reads a pass before the exit")
    if not consumer_accepts(blocked.code, blocked.status, run_lines, []):
        failures.append(f"{label}: after the run exited {blocked.code}, the consumer rule does not accept "
                        f"{blocked.status!r:.300}")
    if not blocked.reached:
        failures.append(f"{label}: the progress file never held the seen record of the last run line\n"
                        f"{(blocked.out + blocked.err)[-2000:]}")
    if blocked.status_mid != b"":
        failures.append(f"{label}: while the summary waited, the status path held {blocked.status_mid!r:.300}, not "
                        "the empty file, so a record was there before the summary was written")
    if blocked.code != 3 or blocked.out != select_output([], {}) or blocked.err or blocked.leftover:
        failures.append(f"{label}: the script exits {blocked.code} with {(blocked.out + blocked.err)[-1000:]!r} and "
                        f"leaves {blocked.leftover!r}, not 3 with the output of a pass and nothing left")
    failures.extend(f"{label}: {problem}" for problem in status_problems(blocked.status, run_lines, [], {}, 3))

    cases += 1
    label = "select mode where a stub replaces the empty status file with a folder, over which no file can be renamed"
    result = run_select(lines, pinned, f"{first}\n{middle}\n".encode(), break_spec=(stub_name(first)[0], "folder"))
    check(label, result, [first, middle], exit_code=1, after=(unpublished,), status=False)
    if result.status is not None or not result.status_folder:
        failures.append(f"{label}: the status path holds {result.status!r:.300}, not the folder")

    def private_folders(tmp: Path) -> dict:
        """For each private folder left in tmp, the names and bytes of what it holds."""
        return {p.name: {q.name: q.read_bytes() for q in p.iterdir()}
                for p in tmp.iterdir() if p.name.startswith(".run_all_checks.")}

    # The publish renames only the file that it wrote: another file renamed over the record file in
    # the private folder between its write and the rename is never published, and stays.
    cases += 1
    label = "select mode where another file replaces the record file in the private folder just before the rename"
    result = run_select(lines, pinned, f"{first}\n".encode(), inspect=private_folders, **hook("publish", SWAP_RECORD))
    check(label, result, [first], exit_code=1, after=(unpublished,), status=False, kept_folder=True)
    if result.status != b"":
        failures.append(f"{label}: the status path holds {result.status!r:.300}, not the empty file, so a file "
                        "that the run did not write was published")
    held = list((result.inspected or {}).values())
    if result.leftover != result.leftover[:1] or held != [{"record": OTHER_RUN}]:
        failures.append(f"{label}: the run left {result.inspected!r:.300}, not 1 private folder that holds only the "
                        "other file, kept")
    if consumer_accepts(result.code, result.status, run_lines, [first]):
        failures.append(f"{label}: the consumer rule accepts what the run left")

    # The publish writes only in the private folder that the run created: a folder put in its place
    # is not written in, and stays.
    cases += 1
    label = "select mode where another folder replaces the private folder just before the publish"
    result = run_select(lines, pinned, f"{first}\n".encode(), bash_env=MOVE_BEFORE_PUBLISH, files={"move.py": MOVE_PY},
                        inspect=private_folders)
    check(label, result, [first], exit_code=1, after=(unpublished,), status=False, kept_folder=True)
    if result.status != b"":
        failures.append(f"{label}: the status path holds {result.status!r:.300}, not the empty file")
    if list((result.inspected or {}).values()) != [{}]:
        failures.append(f"{label}: the private folders left are {result.inspected!r:.300}, not the other folder, "
                        "empty")

    # The record file has a short fixed name in the private folder, so a status path whose last part
    # is as long as the file system allows publishes as any other.
    cases += 1
    longest = os.pathconf(tempfile.gettempdir(), "PC_NAME_MAX")
    label = f"select mode with a status path whose last part has {longest} bytes, the longest that a name can have"
    result = run_select(lines, pinned, f"{first}\n".encode(), setting={"RUN_ALL_CHECKS_STATUS": "{tmp}/" + "s" * longest},
                        kept=("s" * longest,))
    check(label, result, [first], status=False)
    failures.extend(f"{label}: {problem}" for problem in
                    status_problems(result.kept["s" * longest][1], run_lines, [first], {}, 3))

    # The create prints its result as bytes within its cleanup, so a status folder whose name is not
    # UTF-8, under a locale in which python3 -I writes its standard output strictly, still runs.
    label = "select mode with a status path in a folder whose name is not UTF-8, under a strict UTF-8 locale"
    strict = strict_locale()
    if strict is None:
        SKIPS.append((label, NO_STRICT_LOCALE))
    else:
        cases += 1
        odd = os.fsdecode(b"\xff-folder")
        result = run_select(lines, pinned, f"{first}\n".encode(), folders=(odd,), extra={"LC_ALL": strict},
                            setting={"RUN_ALL_CHECKS_STATUS": "{tmp}/" + odd + "/status"}, kept=(f"{odd}/status",),
                            inspect=lambda tmp: sorted(p.name for p in (tmp / odd).iterdir()))
        check(label, result, [first], status=False)
        failures.extend(f"{label}: {problem}" for problem in
                        status_problems(result.kept[f"{odd}/status"][1], run_lines, [first], {}, 3))
        if result.inspected != ["status"]:
            failures.append(f"{label}: the folder of the status path holds {result.inspected!r}, not only the status "
                            "file")

    # A run that does not publish leaves at the status path what another process wrote there, here a
    # whole record of a pass; the consumer rule does not accept it, since the run did not exit 3.
    cases += 1
    label = ("select mode whose summary cannot be written, after a stub wrote a whole record of a pass at the "
             "status path")
    forged = forged_record(run_lines, [first])
    result = run_select(lines, pinned, f"{first}\n".encode(), stdout_closed=True, sigpipe="ignore",
                        break_spec=(stub_name(first)[0], "add", forged.hex()))
    if result.code != 1 or result.status != forged or result.leftover:
        failures.append(f"{label}: the script exits {result.code} with the status path holding "
                        f"{(result.status or b'')[-100:]!r} and leaves {result.leftover!r}, not 1 with the other "
                        "process's record there and nothing left")
    if consumer_accepts(result.code, result.status, run_lines, [first]):
        failures.append(f"{label}: the consumer rule accepts the other process's record after a run that exited "
                        f"{result.code}")

    cases += 1
    label = "select mode under a umask that removes every permission"
    result = run_select(lines, pinned, f"{first}\n".encode(), umask=0o777)
    check(label, result, [first])
    if result.status_mode != 0o600:
        failures.append(f"{label}: the status file has the mode {result.status_mode!r}, not 0o600")

    cases += 1
    label = "select mode under a umask of 022, which leaves read for the group and others"
    result = run_select(lines, pinned, f"{first}\n".encode(), umask=0o022)
    check(label, result, [first])
    if result.status_mode != 0o600:
        failures.append(f"{label}: the status file has the mode {result.status_mode!r}, not 0o600")

    label = ACL_LABEL
    reason = default_acl_skip()
    if reason is not None:
        SKIPS.append((label, reason))
    else:
        cases += 1
        result = run_select(lines, pinned, f"{first}\n".encode(), umask=0o777, default_acl=True)
        check(label, result, [first])
        if result.status_mode != 0o600:
            failures.append(f"{label}: the status file has the mode {result.status_mode!r}, not 0o600")
        named = {(tag, ident) for tag, ident, _ in result.status_acl or ()}
        if not {("user", 65534), ("group", 65534)} <= named:
            failures.append(f"{label}: the status file has the access ACL {result.status_acl!r}, not 1 that "
                            "holds the named entries of the default ACL, so the case did not reproduce it")
        masks = [perm for tag, _, perm in result.status_acl or () if tag == "mask"]
        if masks != [0]:
            failures.append(f"{label}: the status file has the ACL masks {masks!r}, not 1 mask that grants "
                            "nothing, so its named entries still grant access")

    # A record that cannot be written to the progress file means no publish: the status path keeps
    # the empty file, which is no pass.
    for xfsz in ("ignore", "default"):
        cases += 1
        label = f"select mode where the file size limit stops the records of the progress file, SIGXFSZ {xfsz}"
        result = run_select(lines, pinned, f"{first}\n{middle}\n".encode(), fsize=1000, xfsz=xfsz)
        check(label, result, [first, middle], exit_code=1, notes=(unwritten,), more_failed=(unwritten_entry,),
              status=False)
        if result.status != b"":
            failures.append(f"{label}: the status path holds {result.status!r:.300}, not the empty file")

    cases += 1
    label = "select mode where 1 record cannot be written and later writes could be"
    result = run_select(lines, pinned, f"{first}\n{middle}\n".encode(), bash_env=PRINTF_FAILS.replace("WHAT", "result"))
    check(label, result, [first, middle], exit_code=1, notes=(unwritten,), more_failed=(unwritten_entry,),
          status=False)
    if result.status != b"":
        failures.append(f"{label}: the status path holds {result.status!r:.300}, not the empty file")

    # A publish that fails part way leaves no part of the record at the status path and no temporary
    # file: the file size limit lets every record of the progress file through, but not the whole
    # record with its exit record, and a mode that cannot be set fails the publish before its write.
    full = ("mode\tselect-v1\n" + "".join(f"seen\t{line}\n" + (f"result\t{line}\t0\t1.000000\n" if line == first else "")
                                         for line in run_lines)).encode()
    for how, kwargs in (
            ("the file size limit cuts the published record short",
             {"clock": ("1000.000000\n0\n", "1001.000000\n0\n"), "fsize": len(full) + len(b"exit\t3") - 3}),
            ("the mode of the record file of the publish cannot be set",
             {"bash_env": FCHMOD_FAILS.replace("WHICH", "publish")})):
        cases += 1
        label = f"select mode where {how}"
        result = run_select(lines, pinned, f"{first}\n".encode(), **kwargs)
        check(label, result, [first], exit_code=1, after=(unpublished,), status=False)
        if result.status != b"":
            failures.append(f"{label}: the status path holds {result.status!r:.300}, not the empty file")

    cases += 1
    check("select mode with its standard input closed",
          run_select(lines, pinned, f"{first}\n".encode(), stdin_closed=True), [first])

    cases += 1
    label = "select mode whose standard output is a pipe that nothing reads, with SIGPIPE at its default"
    result = run_select(lines, pinned, b"", stdout_closed=True)
    # The summary is the first line printed here, and the publish comes after it.
    if result.code != -signal.SIGPIPE or result.err or result.status != b"":
        failures.append(f"{label}: the script exits {result.code} with the error {result.err[-500:]!r} and the "
                        f"status path holding {(result.status or b'')[-100:]!r}, not killed by SIGPIPE with no "
                        "error and the empty file there")

    cases += 1
    label = "select mode whose standard output is a pipe that nothing reads, with SIGPIPE ignored"
    result = run_select(lines, pinned, b"", stdout_closed=True, sigpipe="ignore")
    # The summary cannot be written, so the run publishes nothing and exits 1.
    if result.code != 1 or result.status != b"" or result.leftover:
        failures.append(f"{label}: the script exits {result.code} with the status path holding "
                        f"{(result.status or b'')[-100:]!r} and leaves {result.leftover!r}, not 1 with the empty "
                        "file there and nothing left")

    shell = next((l for l in run_lines if stub_name(l) is not None and stub_name(l)[0].endswith(".sh")), None)
    if shell is None:
        failures.append("tools/run_all_checks.sh has no run line of a shell script, so the SIGXFSZ cases cannot run")
    else:
        for xfsz, bit in (("default", "0"), ("ignore", "1")):
            label = f"select mode giving a command the disposition of SIGXFSZ that it was given, {xfsz}"
            if proc_skip() is not None:
                SKIPS.append((label, proc_skip()))
                continue
            cases += 1
            result = run_select(lines, pinned, f"{shell}\n".encode(), xfsz=xfsz, xfsz_probe=True)
            check(label, result, [shell])
            if result.xfsz != [f"{stub_name(shell)[0]}|{bit}"]:
                failures.append(f"{label}: the shell stub noted {result.xfsz!r}, not {stub_name(shell)[0]}|{bit}")

    for start, how in (("slash", "from the folder / by its absolute path"),
                       ("tools", "from its own folder as run_all_checks.sh"),
                       ("cdpath", "as tools/run_all_checks.sh with CDPATH naming another tools folder")):
        cases += 1
        check(f"select mode started {how}", run_select(lines, pinned, f"{first}\n{last}\n".encode(), start=start),
              [first, last])

    cases += 1
    check("select mode with a script whose last line ends in no line feed",
          run_select(lines, pinned, f"{middle}\n".encode(), script=SCRIPT.read_bytes().rstrip(b"\n"), timeout=60),
          [middle])

    cases += 1
    label = "select mode with 2 runs that share the status path, the second while the first runs"
    both = run_overlapping(lines, pinned, f"{first}\n{middle}\n".encode(), stub_name(first)[0])
    wanted_err = "run_all_checks: select mode refused: RUN_ALL_CHECKS_STATUS names a path that exists already\n"
    if not both.held:
        failures.append(f"{label}: the stub of the first run never waited\n{(both.out_a + both.err_a)[-2000:]}")
    # While the first run's checks run, the status path holds the empty file, no record.
    if both.status_mid != b"":
        failures.append(f"{label}: while the first run's check ran, the status path held {both.status_mid!r:.300}, "
                        "not the empty file")
    if both.code_b != 2 or both.out_b or both.err_b != wanted_err:
        failures.append(f"{label}: the second run exits {both.code_b} with the output {both.out_b[-500:]!r} and "
                        f"the error {both.err_b[-500:]!r}, not 2 with only {wanted_err!r}")
    if both.status_b != both.status_mid:
        failures.append(f"{label}: the second run changed the status file from {both.status_mid!r:.300} to "
                        f"{both.status_b!r:.300}")
    if both.code_a != 3 or both.out_a != select_output([first, middle], {}) or both.err_a:
        failures.append(f"{label}: the first run exits {both.code_a} with {(both.out_a + both.err_a)[-1000:]!r}, not 3 "
                        "with the output of a pass")
    if calls(both.log) != expected_calls([first, middle]):
        failures.append(f"{label}: the calls are {calls(both.log)!r}, not those of the first run alone")
    failures.extend(f"{label}: {problem}" for problem in
                    status_problems(both.status, run_lines, [first, middle], {}, 3))

    cases += 1
    label = "select mode with 2 runs started at once that both reach the create of 1 missing status path"
    race = run_racing(lines, pinned, f"{first}\n{middle}\n".encode())
    if race.ready != 2:
        failures.append(f"{label}: {race.ready} of the 2 runs stopped just before the create, not 2\n"
                        f"{(race.outs[0] + race.errs[0] + race.outs[1] + race.errs[1])[-2000:]}")
    elif sorted(race.codes, key=str) != [2, 3]:
        failures.append(f"{label}: the runs exit {race.codes!r}, not 2 and 3 in either order\n"
                        f"{(race.outs[0] + race.errs[0] + race.outs[1] + race.errs[1])[-2000:]}")
    else:
        won, lost = (0, 1) if race.codes[0] == 3 else (1, 0)
        if race.outs[lost] or race.errs[lost] != wanted_err:
            failures.append(f"{label}: the refused run prints {race.outs[lost][-500:]!r} and {race.errs[lost][-500:]!r}, "
                            f"not only {wanted_err!r}")
        if race.outs[won] != select_output([first, middle], {}) or race.errs[won]:
            failures.append(f"{label}: the run that passed prints {(race.outs[won] + race.errs[won])[-1000:]!r}, not the "
                            "output of a pass")
        if calls(race.log) != expected_calls([first, middle]):
            failures.append(f"{label}: the calls are {calls(race.log)!r}, not those of 1 run alone")
        failures.extend(f"{label}: {problem}" for problem in
                        status_problems(race.status, run_lines, [first, middle], {}, 3))

    cases += 1
    label = "select mode where a selected line never runs"
    spaced = first.replace(" ", "  ", 1)
    original = SCRIPT.read_bytes()
    script = original.replace(f"\nrun {first}\n".encode(), f"\nrun {spaced}\n".encode(), 1)
    if script == original:
        failures.append(f"{label}: the run line {first!r} is not in the script, so the case cannot run")
    else:
        # A preset select_ran naming the line would hide that it never ran.
        result = run_select(lines, pinned, f"{spaced}\n".encode(), script=script, extra={"select_ran": spaced})
        check(label, result, [], exit_code=1, never=(spaced,))

    preset = {name: "preset" for name in STATE_NAMES}
    preset.update({"select_mode": "1", "select_broken": "1", "select_chosen": first, "select_ran": first,
                   EXPORTED_FUNCTION: "() { :; }"})

    def inherited(label, probed, ran):
        python = [l for l in ran if stub_name(l) is not None and stub_name(l)[0].endswith(".py")]
        leaks = [e for e in probed if e.split("|")[1:] != ["", ""]]
        if len(probed) != len(python) or leaks:
            failures.append(f"{label}: the Python stubs inherited {leaks!r} of the file descriptors above 2 and the "
                            f"names {PROBED!r}, or {len(probed)} probe lines, not {len(python)}, were written")

    cases += 1
    label = "variables of select mode preset in the environment of a run without it"
    code, log, out, err, probed = run_case(lines, pinned, extra=preset, probe=DEFAULT_PROBED)
    if code != 0 or calls(log) != expected_calls(lines) or out != serial_output(run_lines, {}) or err or piped(log):
        failures.append(f"{label}: the script exits {code} with the calls {calls(log)!r}, not 0 with every command "
                        f"once in order and the output of a run without select mode\n{(out + err)[-2000:]}")
    python = [l for l in run_lines if stub_name(l) is not None and stub_name(l)[0].endswith(".py")]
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

    # The run without select mode drops its arguments, which it ignored before select mode, so that
    # no argument puts it in select mode at its end.
    cases += 1
    label = "a run without select mode given 2 arguments, the first of them select"
    code, log, out, err, _ = run_case(lines, pinned, args=("select", "more"))
    if code != 0 or calls(log) != expected_calls(lines) or out != serial_output(run_lines, {}) or err or piped(log):
        failures.append(f"{label}: the script exits {code} with the calls {calls(log)!r}, not 0 with every command "
                        f"once in order and the output of a run without select mode\n{(out + err)[-2000:]}")

    cases += 1
    label = "variables of select mode preset in the environment of a select-mode run"
    result = run_select(lines, pinned, f"{first}\n{last}\n".encode(), extra=preset, probe=PROBED)
    check(label, result, [first, last])
    inherited(label, result.probed, [first, last])

    for label, kwargs, cause, status, keep in select_refusals(first, middle, claude[0]):
        cases += 1
        label = f"select mode refusing {label}"
        result = run_select(lines, pinned, **{"status_before": UNTOUCHED, **kwargs})
        for path, (before, after) in result.kept.items():
            if before is None and path != "nowhere" or after != before:
                failures.append(f"{label}: {path} held {before!r:.200} before the run and {after!r:.200} after it")
        wanted_status = UNTOUCHED if status is None else (None if status == "none" else status)
        if result.code != 2 or calls(result.log) or result.out:
            failures.append(f"{label}: the script exits {result.code} with the calls {calls(result.log)!r} and the "
                            f"output {result.out[-500:]!r}, not 2 with neither\n{result.err[-2000:]}")
        wanted_err = f"run_all_checks: select mode refused: {cause}\n"
        if result.err != wanted_err:
            failures.append(f"{label}: the standard error is {result.err[-2000:]!r}, not {wanted_err!r}")
        if result.status != wanted_status:
            failures.append(f"{label}: the status file holds {result.status!r}, not {wanted_status!r}")
        if keep and result.select != kwargs["select"]:
            failures.append(f"{label}: the select file holds {result.select!r}, not {kwargs['select']!r} as before")
        if result.injected:
            failures.append(f"{label}: a line of the select file was run as shell text")
        if result.leftover:
            failures.append(f"{label}: the run left {result.leftover!r} in its temporary folder")
    return cases


def behaviour(lines: list, failures: list, pinned: tuple) -> int:
    cases = 0
    stubs = [l for l in lines if stub_name(l) is not None]
    if not stubs:
        failures.append("tools/run_all_checks.sh has no command line to stub")
        return 0
    want = expected_calls(lines)
    run_lines = script_units()

    def exact(label, out, err, rcs, wanted_err=""):
        wanted = serial_output(run_lines, rcs)
        if out != wanted:
            failures.append(f"{label}: the standard output is {out[-2000:]!r}, not {wanted[-2000:]!r}")
        if err != wanted_err:
            failures.append(f"{label}: the standard error is {err[-2000:]!r}, not {wanted_err!r}")

    cases += 1
    code, log, out, err, _ = run_case(lines, pinned)
    if code != 0:
        failures.append(f"every command passing: the script exits {code}, not 0\n{(out + err)[-2000:]}")
    if calls(log) != want:
        failures.append(f"every command passing: the calls are {calls(log)!r}, not {want!r}")
    exact("every command passing", out, err, {})
    if piped(log):
        failures.append(f"every command passing: a pipe reached {piped(log)!r}")

    cases += 1
    code, log, out, err, _ = run_case(lines, pinned, cdpath=True)
    label = "a CDPATH naming another tools folder"
    if code != 0 or calls(log) != want:
        failures.append(f"{label}: the script exits {code} with the calls "
                        f"{calls(log)!r}, not 0 with every command once in order\n{(out + err)[-2000:]}")
    exact(label, out, err, {})
    if piped(log):
        failures.append(f"{label}: a pipe reached {piped(log)!r}")

    for status, line in ((1, stubs[0]), (2, stubs[len(stubs) // 2]), (3, stubs[-1])):
        cases += 1
        name = stub_name(line)[0]
        code, log, out, err, _ = run_case(lines, pinned, codes=f"{name}={status}")
        label = f"{name} exiting {status}"
        if code != 1:
            failures.append(f"{label}: the script exits {code}, not 1")
        if calls(log) != want:
            failures.append(f"{label}: the calls are {calls(log)!r}, not every command once in order")
        exact(label, out, err, {line: status})
        if piped(log):
            failures.append(f"{label}: a pipe reached {piped(log)!r}")

    plugin = [l for l in lines if l == "plugin_manifests"]
    for folder, pattern in VALIDATIONS:
        cases += 1
        code, log, out, err, _ = run_case(lines, pinned, fail=pattern)
        label = f"a validation of {folder} exiting 1"
        if code != 1:
            failures.append(f"{label}: the script exits {code}, not 1")
        if calls(log) != want or not plugin:
            failures.append(f"{label}: the calls are {calls(log)!r}, not every command and validation once in "
                            "order, or no plugin_manifests runs")
        exact(label, out, err, {"plugin_manifests": 1})
        if piped(log):
            failures.append(f"{label}: a pipe reached {piped(log)!r}")

    for label, kwargs, wanted_err in (
            ("a claude reporting another version", {"version": pinned[1] + "1"},
             f"run_all_checks: claude --version reports {pinned[1]}1 (Claude Code), not the pinned {pinned[1]}\n"),
            ("no claude", {"claude": False},
             f"run_all_checks: claude is not installed; install @anthropic-ai/claude-code@{pinned[1]}\n")):
        cases += 1
        code, log, out, err, _ = run_case(lines, pinned, **kwargs)
        validations = [c for c in calls(log) if c.startswith("claude|plugin validate")]
        if code != 1:
            failures.append(f"{label}: the script exits {code}, not 1")
        if validations or not plugin:
            failures.append(f"{label}: the script ran {validations!r}, or runs no plugin_manifests")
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


def report(failures: list, skips: list, summary, ran: bool, shown: bool) -> tuple:
    """The lines that main prints, in order, and its exit status. A SKIP line for each case of skips
    that did not run, with its reason, comes first only when shown, which the argument --skips
    gives; then a FAIL line for each failure, as on main. With no failure, the summary line follows,
    of the form that it had on main, and the status is 0, unless the line has another form or the
    select-mode phase did not hold (ran false). So where a case cannot run, as the default ACL case
    where setfacl is missing or every select-mode case where bash has no {var} redirections, the
    test prints exactly the lines that it printed on main for the same failures, or for a pass, and
    the run without select mode, which prints this test's output through its last run line, prints
    what it printed on main."""
    bad = bool(failures) or summary is None or not MAIN_SUMMARY.fullmatch(summary) or not ran
    printed = [f"SKIP: {label}: {reason}" for label, reason in skips] if shown else []
    printed += [f"FAIL: {failure}" for failure in failures]
    if failures or summary is None:
        return printed, 1
    if bad:
        return printed + [f"FAIL: the summary {summary!r} does not have the form of the summary on main, or no "
                          "select-mode case ran"], 1
    return printed + [summary], 0


def output_cases(failures: list) -> int:
    """The cases of this test's own output on a host where a case cannot run: the reason that
    default_acl_skip gives where setfacl is missing and where an installed setfacl cannot be
    started, as one whose interpreter is missing, and the reason that proc_skip gives where /proc
    is missing, given a folder that holds nothing; and for each, the lines and status that report
    gives with that skip, for a pass, a pass with --skips and a failure. The count of cases run."""
    summary = ("OK: 19 workflows, 88 run steps, 77 command lines in tools/run_all_checks.sh, 10 behaviour cases, "
               "17 reading cases")
    with tempfile.TemporaryDirectory() as name:
        broken = Path(name) / "setfacl"
        broken.write_text(f"#!{name}/no-such-interpreter\n", encoding="utf-8")
        broken.chmod(0o755)
        try:
            unstarted = default_acl_skip(which=lambda command: str(broken))
        except Exception as error:  # a launch failure that escapes is the failure this case looks for
            unstarted = f"an error, {type(error).__name__}: {error}"
        no_proc = proc_skip(proc=os.path.join(name, "proc"))
        # A bash that has no {var} redirections, as bash 3.2: it runs exec {fd}>/dev/null as the
        # command {fd}, which is not found, and exits 127.
        old = Path(name) / "bash"
        old.write_text("#!/bin/sh\necho \"bash: line 1: exec: {fd}: not found\" >&2\nexit 127\n", encoding="utf-8")
        old.chmod(0o755)
        no_select = select_skip(bash=str(old))
    # On such a host the select-mode phase runs no case, notes the skip and holds, so the test passes
    # as on main; on a host that can run the cases, a phase that runs none does not hold.
    phase_failures, phase_skips, behaved = [], [], []
    held = select_phase([], phase_failures, None, no_select, phase_skips, behave=lambda *args: behaved.append(1))
    if not held or phase_failures or behaved or phase_skips != [(SELECT_LABEL, no_select)]:
        failures.append(f"this test's output where bash has no {{var}} redirections: the select-mode phase holds "
                        f"{held}, runs {len(behaved)} times and notes {phase_skips!r}, not holding with only the skip")
    if select_phase([], phase_failures, None, None, [], behave=lambda *args: 0):
        failures.append("this test's output: a select-mode phase that runs no case holds where select mode can run")
    reasons = (("where setfacl is missing", ACL_LABEL, default_acl_skip(which=lambda command: None), NO_SETFACL),
               ("where setfacl cannot be started", ACL_LABEL, unstarted, SETFACL_UNSTARTED + ": "),
               ("where /proc is missing", "a case that reads /proc", no_proc, NO_PROC),
               ("where bash has no {var} redirections", SELECT_LABEL, no_select, NO_SELECT_HOST + ": bash fails "))
    for where, label, reason, expected in reasons:
        # The launch failure is named by its class, which the host decides, as FileNotFoundError.
        if not (reason == expected or expected.endswith(" ") and str(reason).startswith(expected)):
            failures.append(f"this test's output {where}: the skip reason is {reason!r}, not {expected!r}")
        skipped = f"SKIP: {label}: {reason}"
        for what, given, wanted in (
                ("a pass, which prints only the summary line, as on main", ([], summary, True, False), ([summary], 0)),
                ("a pass with --skips", ([], summary, True, True), ([skipped, summary], 0)),
                ("a failure, which prints only the FAIL line, as on main", (["a case"], summary, True, False),
                 (["FAIL: a case"], 1)),
                ("a failure with --skips", (["a case"], summary, True, True), ([skipped, "FAIL: a case"], 1))):
            got = report(given[0], [(label, reason)], *given[1:])
            if got != wanted:
                failures.append(f"this test's output {where}, for {what}: report gives {got!r}, not {wanted!r}")
    return len(reasons)


def main() -> int:
    failures, summary, ran = [], None, False
    shown = "--skips" in sys.argv[1:]
    try:
        digest = hashlib.sha256(SCRIPT.read_bytes()).hexdigest()
        if digest != SCRIPT_SHA256:
            failures.append(f"tools/run_all_checks.sh has sha256 {digest}, not the reviewed {SCRIPT_SHA256}")
        reads = reading(failures)
        count, steps, lines = coverage(failures)
        pinned = read_pin(failures)
        cases = behaviour(lines, failures, pinned) if pinned is not None else 0
        held = select_phase(lines, failures, pinned, select_skip(), SKIPS) if pinned is not None else False
        ran = held and bool(output_cases(failures))
        # The line has the form of the line of this test on main, since the run without select mode
        # prints it through its last run line, so it counts no select-mode case.
        summary = (f"OK: {count} workflows, {steps} run steps, {len(lines)} command lines in "
                   f"tools/run_all_checks.sh, {cases} behaviour cases, {reads} reading cases")
    finally:
        # The cases that did not run, and the failures found so far, print also when an error ends the
        # test, so none is lost.
        if summary is None:
            for line in report(failures, SKIPS, None, ran, shown)[0]:
                print(line, flush=True)
    printed, code = report(failures, SKIPS, summary, ran, shown)
    for line in printed:
        print(line, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
