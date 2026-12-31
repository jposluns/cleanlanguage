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
line of the script that starts with it, or the text before " || status=1" on a line of the
function plugin_manifests of tools/plugin-manifests.sh that starts with "  claude ", a line being
the text between line feeds, as bash
reads the script, so a carriage return or another character that Python reads as a line end stays in
it; a reading case requires that. A command line that is neither such a run text nor the stand-in of
an exception fails, so does a command line that repeats, and so does an entry of EXCEPTIONS that
names no step of a selected workflow.

Header. Each entry of EXCEPTIONS holds the words with which the header of the script names its
step, the comment lines after the script's first line and before its first line that is no
comment. 4 header cases require that header, with every run of white space made 1 space, to hold
the words of every entry, and that header without each of the 3 distinct words in turn to fail,
naming them. So a step added to EXCEPTIONS fails until the header names it in the words that the
entry gives; the cases read those words alone, not the rest of the header.

Install step. The exception for the install step of plugin-validate.yml is keyed on its whole run
text, INSTALL_RUN, so a step that differs from it in any way fails as a run text that the script
does not run. INSTALL_GUARDS writes out each check of that step a second time, as a label and its
lines: set -euo pipefail, the Linux x86_64 check, the sha512 form check, the npm pack of each tarball
with its file check, the hash comparison, the 2 fetch_checked calls, the new empty cache folder, the
offline install line with its 2 tarball path arguments, the installed folders, the check that the
@anthropic-ai folder holds the 2 checked packages alone, the check that the wrapper holds no
node_modules folder, the check that install.cjs is a regular file, the install.cjs call, the cmp of
bin/claude.exe with the checked platform binary, the check that the claude of the npm global bin
folder resolves into the wrapper, the version read through it, the version comparison and the check
that the first claude on PATH, as PATH stands during the step, resolves to that same file.
INSTALL_RUN must hold the lines of each guard together, exactly once and in that order, and no line
that no guard holds. The install step cases hold this: INSTALL_RUN must meet it, and each run text
of install_variants must fail it: INSTALL_RUN without each guard, without each line of a guard of
more than 1 line, with each guard moved after the next, and with a registry install of the wrapper
by name added at the end. So no check can be dropped from INSTALL_RUN and the workflow together, and
no line added to both, without a failure, unless INSTALL_GUARDS changes in the same commit.

Behaviour. Each case copies the script into a temporary tree whose tools/ folder holds a stub in
place of each script a command line names, apart from tools/plugin-manifests.sh, which is copied
whole, beside a copy of plugin-validate.yml and a skill folder
for the staged validation, and runs it with bash as a separate process in a session of its own
(start_new_session), so a stub that kills its process group cannot reach this test, with
RUN_ALL_CHECKS_JOBS set to the job count of the case, or left unset in the default-count case; the
tree's TMPDIR is a folder beside the tree, since the script refuses one inside the repository. A
stub records its name, its arguments, and whether its standard output and standard error are pipes,
writes 1 output line unique to its command, and exits with the code the case sets; a stub claude on
PATH answers --version with the version the case sets, and records a call of its own when the
staged folder that it is to validate lacks the skill file of the tree, so a case that pins the
calls and reaches that validation fails when tools/plugin-manifests.sh stages nothing; a stub named in RUN_ALL_CHECKS_KILL writes a
line of partial output and kills its own process group after recording its call; a stub named in
RUN_ALL_CHECKS_BAD_RECEIPT writes the text of RUN_ALL_CHECKS_BAD_RECEIPT_VALUE, its \\n and \\0
pairs turned into a line feed and a NUL byte, with a line feed appended unless
RUN_ALL_CHECKS_BAD_RECEIPT_RAW is nonempty, as a status receipt for its own command and kills its
own process group; a stub named in RUN_ALL_CHECKS_STOP stops its own process group after recording
its call; a stub named in RUN_ALL_CHECKS_READONLY leaves a read-only folder holding a file in its
private TMPDIR; a stub named in RUN_ALL_CHECKS_DIR_OUT replaces its own captured-output file with a
folder; a stub named in RUN_ALL_CHECKS_GONE_OUT deletes its own captured-output file and exits 0, so
a status is recorded but the output file is gone at replay; a stub named in RUN_ALL_CHECKS_SYMLINK_OUT
moves that file to a regular file inside the work folder and leaves a symlink to it in its place,
one named in RUN_ALL_CHECKS_SYMLINK_OUT_OUTSIDE does the same with a regular file outside the work
folder, one named in RUN_ALL_CHECKS_DANGLING_OUT replaces it with a
symlink naming no entry, and one named in RUN_ALL_CHECKS_FIFO_OUT with a FIFO; a stub named in
RUN_ALL_CHECKS_DANGLING_STATUS writes a symlink naming no entry as the status receipt of its own
command and kills its own process group; a stub named in RUN_ALL_CHECKS_SYMLINK_STATUS writes 0 to
a regular file outside the work folder, symlinks that receipt to it and kills its own process
group; a stub named in RUN_ALL_CHECKS_SYMLINK_CMD replaces the command receipt of its own command
with a symlink to a regular file inside the work folder holding that same line; a stub named in
RUN_ALL_CHECKS_OTHER_CMD replaces the
command receipt of its own command with a line naming another command; a stub named in
RUN_ALL_CHECKS_SLEEP sleeps 6 seconds after writing its output line, so a case can signal the
script while that stub still runs; a stub named in RUN_ALL_CHECKS_BAD_CMD
appends a second line to the command receipt of its own command; a stub named in
RUN_ALL_CHECKS_GONE_CMD deletes that receipt; a stub named in RUN_ALL_CHECKS_PAD writes, after its
unique line, a padding line longer than any pipe buffer; a stub named in RUN_ALL_CHECKS_LINGER
forks a child inside its job's process group, before recording its call, that sleeps, then writes a
marker file under RUN_ALL_CHECKS_LINGER_DIR, so a marker that appears proves a child outlived its
job's reap or the cleanup of a signalled run; in the
serial case a probe stub stands in for the script of each serial_class command and, when its
arguments are those of a serial_class command of that script, holds an exclusive nonblocking flock on
1 shared lock file for its whole run, so of 2 such runs that overlap the kernel refuses the second
acquire, which that probe records as an overlap, as each such run records the lock that it took;
the lock is atomic in the kernel, so no listing
window remains. The script puts the output of
each command on a regular file of its own and replays it when every command has finished, and its
own output goes to regular files, so a stub sees a pipe only when the script or
tools/plugin-manifests.sh makes one. PATH holds
only links to the commands the script and the stubs use, and to cat and tee, so a claude installed
on this machine never takes part. In every case no stub's standard output or standard error is a pipe, apart from those of
claude --version, whose output tools/plugin-manifests.sh reads, not the script. The cases at 1 job,
where the script runs the
commands 1 at a time in the order of their run lines: the command lines each run once, in order, and
the script exits 0, with each stubbed command's unique output line replayed under its own banner,
in the order of the run lines; the same holds, the replay content check included, when the script
is started by a relative path with CDPATH naming
another folder that holds a tools folder; a stub exiting 1, 2 or 3 (the first, a middle and the last
of the uniquely named stubs, so exactly 1 command fails and the summary names 1 failed command)
leaves the later commands running and the script exiting 1, naming that command; a stub claude
whose validation of the repository root, of ./cleanlanguage or of the staged skills folder exits 1
makes the script exit 1, naming bash tools/plugin-manifests.sh, while the other validations and the
other commands
each run once, in order; a claude that reports another version, or no claude, makes the script exit
1, naming bash tools/plugin-manifests.sh, without any validation, while the other commands each run
once, in
order. The cases at 4 jobs, where the script starts jobs longest first and up to 4 at a time, so the
multiset of the calls, not their order, is pinned: every command passing runs each command exactly
once, with the 4 claude calls in the order of tools/plugin-manifests.sh, and the script exits 0,
while the
replay still holds each stubbed command's banner and unique output line in the order of the run
lines, since the replay order is the declared order whatever the start order was; a middle
stub exiting 2 leaves every other command running exactly once and the script exiting 1, naming that
command and its exit status; a stub that kills its own process group makes the script exit 1, naming
that command with no exit status was recorded, while its partial output appears and every other
command runs exactly once; a stub that records a malformed exit status, of junk, of
99999999999999999999 and of 256 in turn, makes the script exit 1, naming it, while the later
commands still replay, the failure summary appears and every command runs exactly once; a status
receipt of 2 lines, one holding a NUL byte and a raw one of a terminated first line of 0 and an
unterminated second line, a case that fails without the unterminated-tail test of read_receipt,
whose first line would otherwise read back as a pass, are each named as a malformed status
receipt, while the replay continues the same way; a command receipt that its own stub corrupts with a second
line, and one that its own stub deletes, are each named as no whole command receipt, while the
replay continues and every command runs exactly once; a command receipt that its own stub replaces
with one naming another command is named as another command was recorded, while the replay
continues and every command runs exactly once, a case that fails without the recorded-command
mismatch guard; a captured output that its own stub replaces with a symlink to a regular file
inside the work folder, with one to a regular file outside it, with a
symlink naming no entry or with a FIFO, which an open would block on, is named with its output
could not be replayed, with no symlink followed and the FIFO never opened, while the replay
continues and every command runs exactly once, where the 2 regular-file symlink cases fail without
the symlink test on the captured output, since cat could read their targets back; a status receipt
that its own stub replaces with a
symlink naming no entry is named as a malformed status receipt, never as no exit status was
recorded, so the look for the receipt did not follow the symlink, while the replay continues and
every command runs exactly once; a status receipt that its own stub replaces with a symlink to a
regular file holding an exit status of 0, and a command receipt that its own stub replaces with a
symlink to a regular file holding the declared command, are each named as malformed or not whole,
cases that fail without the symlink test of read_receipt, whose targets would otherwise read back
as valid receipts; a captured output deleted while the status receipt of the same command is a
symlink naming no entry is named with its captured output is missing, so the look for the missing
output saw the dangling receipt as an entry, while the replay continues and every command runs
exactly once; a TERM sent to the script while a stub sleeps makes the script
exit 1, naming the trapped signal, with no success line and with the work folder removed, which
the TMPDIR check after the case requires; a TERM sent while a stub that forked a background
grandchild into its job's process group sleeps leaves no marker from that grandchild, a case that
fails without the process-group kill in cleanup; with cleanup's checked removal of the work folder
edited to report failure, a TERM makes the script exit 1 naming the work folder that could not be
removed, so that removal's failure path is exercised; with the post-replay checked removal edited
to report failure, an otherwise passing run exits 1 naming the work folder that could not be
removed, with no success line, a case that fails without that checked removal, which alone turns
a would-be pass into a failure; the
serial_class commands run without overlap, in the order of serial_class, each taking the lock of
the probe, while every command runs
exactly once; of 3 probes that this test starts itself, the second, started with the arguments
of its serial_class line while the first holds the lock, records an overlap, and the third,
started with another argument, records neither a lock nor an overlap; a tree whose tools/ folder
lacks the file of a directly run command
makes the script exit 1, naming that command with exit 127, while every other command runs exactly
once; with the script's standard output on /dev/full the script exits 1, naming the failed write;
with that output a pipe that this test closes after reading exactly the line of the first replay
banner of a .py stub, and one it closes after exactly the last such, while the matched command's padded output
overfills any pipe buffer, so the close always lands before the script can pass the matched
banner, the script exits 1, naming the failed write, with every command run exactly once; the
padded replay's cat fails on the closed pipe, and exactly 1 write of the runner's own output
fails, after which the run stops at once; a stub that stops its own process
group, the third of the uniquely named stubs, makes the script exit 1, naming a pool in which no job is running and none has ended, while
every command runs exactly once and cleanup still reaps the stopped group and removes the work
folder, and the case runs with a time bound of 120 seconds, so a pool that looped on its stopped
job would fail it by that bound; a stub
that leaves a read-only folder holding a file in its private TMPDIR still ends in exit 0, since the
script makes the work folder writable before removing it; a stub whose captured output is a folder
at replay is named with its output could not be replayed, while the replay continues, the failure
summary appears and every command runs exactly once; a stub whose captured output is deleted by its
own command is named with its captured output is missing, while the replay continues, the failure
summary appears and every command runs exactly once; a TMPDIR of ., with the script started from
the repository root, and a TMPDIR set but empty each make the script exit 1 with no command run; a
TMPDIR of ., with the script started from a working directory outside the repository, resolves
outside it, so every command runs exactly once and the script exits 0; a TMPDIR naming no entry
and one naming a regular file each make the script exit 1 with no command run, named as not an
enterable folder; a TMPDIR whose folder name ends in a newline keeps that newline through the
resolution, so a folder beside the repository whose newline-stripped name would be the repository
root itself is still accepted and the script exits 0 naming every command passed, where a
resolution that dropped the newline would refuse it as inside the repository; a TMPDIR of - is
read as the folder named - in the working directory, never as OLDPWD, which the case points into
the repository, so every command runs exactly once and the script exits 0; a background child
that a stub leaves in its job's process group is killed when that job is reaped, so the marker
its survival would write never appears, every command runs exactly once and the script exits 0;
a $0 that starts with a dash still resolves the repository root, through dirname -- and cd --,
so every command runs exactly once and the script exits 0; a copy of the script in which 1 run
line is replaced by a direct append to the declared array exits 1 with no command run, naming
the run-line count mismatch, a case that fails without the script's count of its own run lines;
RUN_ALL_CHECKS_JOBS set to 0, to empty, to 65 or to abc makes the script exit 1 with no command run,
naming the refused job count; 9 copies of the script, each with 1 edit that trips 1 guard, exit 1
with no command run, naming that guard: a run line with no command, with an empty argument and
with an argument holding white space, a start-order entry that no run line declares, that 2 run
lines declare and that is named twice, python3 failing on the default job count and printing 9
for it, both with RUN_ALL_CHECKS_JOBS unset, and the bash floor raised to 99, a case that holds
the message and the exit of the floor and not its comparison with 5.1, since BASH_VERSINFO
cannot be set; 2 copies of the script, 1 that writes the list of each look of the pool to
/dev/full, and 1 whose look leaves out its end line, exit 1
with no replay, naming a job table that could not be written and one that does not close with
its end line;
with RUN_ALL_CHECKS_JOBS unset, the default job count runs every command exactly once and the script
exits 0. No case trips these guards of the script: the bash floor on a bash older than 5.1, a
failed read of the script's own file for the count of run lines, a failed dirname, cd or pwd on
the way to the repository root, a work folder, a pause FIFO or a private TMPDIR that cannot be
made, a fork that starts no new background job, a job table that cannot be read back
or that holds a line that is no process id, a pause of the pool that ends otherwise than at its
time limit, a
receipt write that fails inside a job, and, in tools/plugin-manifests.sh, a plugin-validate.yml that
pins
no CLAUDE_CODE_VERSION, a claude --version that fails and a staging folder that cannot be made.
A case whose script does not exit within a wait's time bound has the process group the
script leads killed and the timeout named as that case's failure, with the bash version the script
ran under and the process state of the hung script, its State line of /proc/<pid>/status and its
wchan, each read before that kill, in the failure text, so a blocked child in that
group, as the replay's cat on the open of a FIFO, does not outlive the case and the later cases
still run; a pool job runs under set -m in a process group of its own, which that kill does not
reach, and the bound covers the waits alone, so the mid-run TERM cases' poll and wait each take
up to the time bound, and the close-after cases' read of the script's standard output, before the
wait, has no bound of its own. After every case, the
folder that served as the script's TMPDIR, the scratch beside the
tree or, in the newline and dash cases, that case's own folder, checked with the scratch, must
hold nothing, so a leaked work folder fails that case. The cases read plugin-validate.yml once, for that copy and
for the version that its CLAUDE_CODE_VERSION line pins, matched as the sed of tools/plugin-manifests.sh
matches it, on each line between line feeds, so a line that ends in a carriage return is not such a
line; when it cannot be read or holds no such line or more than 1, the test fails, naming it and the
cause, and runs none of these cases, and 5 reading cases require that failure of a folder, of a file
with no such line, of a file with carriage returns, of a version that starts with a dot and of a
file with 2 such lines.

Hung evidence. 28 hung evidence cases run the read of that evidence with its bash --version read,
kill and reap replaced, with its /proc reads or its pipe close replaced, or wait_bounded with the
evidence read replaced: a read that raises a MemoryError must still have the bash's process group
killed, its pipe closed and the bash reaped, and name the MemoryError; a bash that communicate
reaped before the read's MemoryError must not be killed, since a reaped pid may name a reused
group, and the MemoryError must still be named; a read that times out and whose reap times out
must name the bash as killed and unreaped when the kill succeeds, and name the failed kill and its
error instead when the kill raises; a kill that raises before a reap that succeeds must name the
failed kill together with the read's error; a /proc read that raises a MemoryError must be named
in the evidence, not raised; a KeyboardInterrupt out of the read must propagate after the kill,
the close and the bounded reap; a pipe close that raises must not skip the reap; and an evidence
read that raises must still leave the hung script's group killed and the script reaped by
wait_bounded. Compound faults lose nothing: the first KeyboardInterrupt out of the read, the
kill, the pipe close or the reap still propagates when another cleanup step raises an Exception
or a second interrupt, or when the reap times out; a kill that raises stays named together with
the read's error when the pipe close or the reap then raises an Exception, unless the reap times
out, which names the failed kill and the unreaped bash in place of the read's error. Inside
wait_bounded, an exception the evidence read raised is re-raised with its chain intact after the
kill and the reap; a kill or reap Exception propagates over a read Exception but is named in a
note added to a read interrupt, which propagates in its place with its cause and context
untouched; a kill or reap interrupt propagates itself, the read's exception its context; and a
kill that fails is never followed by the unbounded wait for a script that was never killed.

Cleanup waits. 15 cleanup wait cases compare the script with CLEANUP_TEXT, the whole text of its
cleanup function as this test records it, since a bare wait there can loop forever after a
trapped signal. The committed script must pass cleanup_wait_failures, which states the 3
conditions and what still passes: the script holds the recorded text exactly once, starting at
the start of a line; it holds exactly 1 definition of cleanup, in any spelling that the check
counts; and the line trap cleanup EXIT stands in it exactly once, after that text. Nothing inside
the function is parsed, so a change to cleanup fails until CLEANUP_TEXT changes with it. 14
altered copies of the script, each written to a temporary folder, must each fail: a bare wait in
place of the reaping loop, no reaping loop, the reaping loop before the loops that send TERM and
KILL, a bare wait after a brace group whose first line ends in a comment that holds "; }" and
whose closing brace stands in column 0, a bare wait after an expansion over 2 lines with a quoted
closing brace on its first line and its own closing brace in column 0, a second cleanup function
in each of 3 spellings, no cleanup function, a script cut off inside cleanup, the recorded text
after false && on its first line, no line trap cleanup EXIT, that line twice, and that line
before the function alone.

Pool waits. The summary counts 12 pool wait cases. 8 read the script for a wait with the option n,
which on bash 5.3.9 can miss the exit of a job that ends as the wait begins and then block: the
committed script must hold none on a line that is no comment line, and 7 altered copies must each
fail, naming the line: 6 in which such a wait stands in place of the pool's first look, as 3 plain
forms, the option p with a name before the option n, the option in quotes, and a wait that a
backslash splits over 2 lines, and 1 that ends in such a wait and a backslash with no line feed;
pool_wait_failures says what still passes. The ninth, the race
case, runs a copy of the script in which a delay makes a job end about when the pool begins to
reap, beside 1 long command, 6 times at 2 jobs, each within 90 seconds; pool_race_case says what
it requires, how often it failed on the earlier pool and that a pass is no proof. The tenth, the
terminal case, runs a copy on a pty and writes the interrupt character to it during a pause of the
pool, the eleventh, the start case, while a mkdir on the stub PATH that writes a marker and waits
makes the private TMPDIR folder of the command, and the twelfth, the quit case, writes the quit
character during a pause; pool_tty_case says what they require.

Parts. 24 parts cases hold the rule for a test file that the script runs in parts, on run lines
that name test classes of the file. The test loads such a file with python3 -I -B in a process of
its own, as a module that is not the main module, and takes every class of which unittest's
loader loads at least 1 test case from it, whatever its base and under every name that the module
binds to it. The file may bind load_tests to nothing but None, each such class must be named
exactly once over the run lines of the file, each of
those lines must be python3 -I, the file and such names with 1 blank between them, and no run
line may run the file whole beside them; tools/test-gensrc-regenerate.py, which runs whole and
once more for GateTest, is the 1 listed exception. A run line through
tools/test-fleetcheck-table.py, the guard of .fleetcheck.toml, counts as a run line of the test
file after the guard, which it runs whole. The committed script and test files must pass,
with at least 1 file in parts, and each of 23 planted sets of run lines for 3 temporary files must
give exactly the failures that its entry names, none for the 3 sound sets: for the first file a
class named twice on 1 line, a class in 2 parts, a class in no part, a word that is no class, a
class that is no test class, the whole file beside its parts, a file that is missing, a test
method in place of its class, and a run line without -I, with an option before the file, with an
option after it and with 2 blanks; for the second a class in no part whose
base is an aliased
module, an imported name, an assigned name or IsolatedAsyncioTestCase, and a class named under 2
of its names; for the third, which defines load_tests, every class named once; and, with the
first file listed as running whole and for 1 class, the whole file
beside another class and that class without the whole file.

The cases pin the commands, not the script's other shell text, so the test also fails unless the
sha256 of the committed script is SCRIPT_SHA256 and that of tools/plugin-manifests.sh is
MANIFESTS_SHA256. To change either, read the whole change,
confirm that it still runs every command line unpiped and exactly once, keeps going after a failure,
and exits 1 for a command with no recorded exit status, then record the new digest
in the same pull request.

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
compared, so the script is not required to run what they run.

Exit 0 when every case passes; 1 otherwise, naming each failing case. An error outside the reading
of a workflow file, such as a missing tools/run_all_checks.sh, ends the test with a traceback and
exit 1, after the failures found before it are printed.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

try:
    import yaml
except ImportError:
    print("FAIL: PyYAML is required to read the workflows")
    sys.exit(1)

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "tools" / "run_all_checks.sh"
# The sha256 of the committed bytes of SCRIPT; a reviewer records a new digest only after reading
# the change to SCRIPT.
SCRIPT_SHA256 = "76e953416a19cf708da71fa78739f484a1a547af784270dcfcc969eb6ba605d2"
# The script of the Plugin manifests job, which the run line MANIFESTS_RUN of SCRIPT runs, and the
# sha256 of its committed bytes, which a reviewer records as for SCRIPT.
MANIFESTS = REPO_ROOT / "tools" / "plugin-manifests.sh"
MANIFESTS_RUN = "bash tools/plugin-manifests.sh"
MANIFESTS_SHA256 = "ce5ab64a09cefa331bf78564d7dc3ec6970de87506d64d87c29628e455d5e46b"
WORKFLOWS = REPO_ROOT / ".github" / "workflows"
PIN_WORKFLOW = WORKFLOWS / "plugin-validate.yml"
STAGED_RUN = "\n".join((
    "set -euo pipefail",
    'staged="$(mktemp -d)"',
    'mkdir -p "${staged}/skills"',
    'cp -r cleanlanguage/skills/. "${staged}/skills/"',
    'claude plugin validate "${staged}/skills" --strict',
))
# The install step of plugin-validate.yml, which the exception below is keyed on: it installs the
# pinned version only from the wrapper and linux-x64 tarballs whose sha512 equals
# CLAUDE_CODE_INTEGRITY and CLAUDE_CODE_LINUX_X64_INTEGRITY, offline from a new empty cache and with
# --ignore-scripts, checks that the @anthropic-ai folder of npm root -g holds those 2 packages alone
# and the wrapper no node_modules folder, runs node on install.cjs of the installed wrapper, checks
# that bin/claude.exe is byte-equal to the checked platform binary, and reads the version through the
# claude of the npm global bin folder after checking that it resolves into the wrapper, then checks
# that the first claude on PATH, as PATH stands during the step, resolves to that same file. A
# workflow step that differs from this text is a run text that the script does not run, and fails;
# that this text itself holds each check is what INSTALL_GUARDS holds.
INSTALL_RUN = "\n".join((
    "set -euo pipefail",
    'if [ "$(uname -s) $(uname -m)" != "Linux x86_64" ]; then',
    '  echo "only the linux-x64 package is pinned, and this runner is $(uname -s) $(uname -m), so nothing is '
    'installed" >&2',
    "  exit 1",
    "fi",
    'for pinned in "${CLAUDE_CODE_INTEGRITY}" "${CLAUDE_CODE_LINUX_X64_INTEGRITY}"; do',
    '  if ! [[ "${pinned}" =~ ^sha512-[A-Za-z0-9+/]{85}[AQgw]==$ ]]; then',
    '    echo "a pinned integrity is not a sha512 integrity value, so nothing is installed" >&2',
    "    exit 1",
    "  fi",
    "done",
    'packed="$(mktemp -d)"',
    "fetch_checked() {",
    '  local file="$2-${CLAUDE_CODE_VERSION}.tgz" actual',
    '  npm pack "$1@${CLAUDE_CODE_VERSION}" --ignore-scripts --pack-destination "${packed}"',
    '  if [ ! -f "${packed}/${file}" ]; then',
    '    echo "npm pack left no ${file}, so nothing is installed" >&2',
    "    exit 1",
    "  fi",
    '  actual="sha512-$(openssl dgst -sha512 -binary "${packed}/${file}" | base64 -w 0)"',
    '  if [ "${actual}" != "$3" ]; then',
    '    echo "${file} hashes to ${actual}, not the pinned $3, so nothing is installed" >&2',
    "    exit 1",
    "  fi",
    "}",
    'fetch_checked @anthropic-ai/claude-code anthropic-ai-claude-code "${CLAUDE_CODE_INTEGRITY}"',
    "fetch_checked @anthropic-ai/claude-code-linux-x64 anthropic-ai-claude-code-linux-x64 "
    '"${CLAUDE_CODE_LINUX_X64_INTEGRITY}"',
    'cache="$(mktemp -d)"',
    'npm install -g --offline --cache "${cache}" --ignore-scripts --omit=optional --no-audit --no-fund \\',
    '  "${packed}/anthropic-ai-claude-code-${CLAUDE_CODE_VERSION}.tgz" \\',
    '  "${packed}/anthropic-ai-claude-code-linux-x64-${CLAUDE_CODE_VERSION}.tgz"',
    'scope="$(npm root -g)/@anthropic-ai"',
    'wrapper="${scope}/claude-code"',
    'platform="${scope}/claude-code-linux-x64"',
    "held=\"$(LC_ALL=C ls -A \"${scope}\" | tr '\\n' ' ')\"",
    'if [ "${held}" != "claude-code claude-code-linux-x64 " ]; then',
    '  echo "${scope} holds ${held}and not only claude-code and claude-code-linux-x64, so a package that was '
    'not checked is installed" >&2',
    "  exit 1",
    "fi",
    'if [ -e "${wrapper}/node_modules" ] || [ -L "${wrapper}/node_modules" ]; then',
    '  echo "${wrapper} holds a node_modules folder, so a package that was not checked is installed under it" >&2',
    "  exit 1",
    "fi",
    'if [ -L "${wrapper}/install.cjs" ] || [ ! -f "${wrapper}/install.cjs" ]; then',
    '  echo "${wrapper}/install.cjs is missing or not a regular file, so the platform binary is not linked" >&2',
    "  exit 1",
    "fi",
    '(cd "${wrapper}" && node install.cjs)',
    'if ! cmp -s "${wrapper}/bin/claude.exe" "${platform}/claude"; then',
    '  echo "${wrapper}/bin/claude.exe is not byte-equal to the checked ${platform}/claude" >&2',
    "  exit 1",
    "fi",
    'claude="$(npm prefix -g)/bin/claude"',
    'resolved="$(readlink -f "${claude}")"',
    'wrapper_real="$(readlink -f "${wrapper}")"',
    'if [ "${resolved#"${wrapper_real}"/}" = "${resolved}" ]; then',
    '  echo "${claude} resolves to ${resolved}, which is not in ${wrapper_real}" >&2',
    "  exit 1",
    "fi",
    'installed="$("${claude}" --version)"',
    'case "${installed}" in',
    '  "${CLAUDE_CODE_VERSION}" | "${CLAUDE_CODE_VERSION} "*) ;;',
    "  *)",
    '    echo "${claude} --version reports ${installed:-nothing}, not the pinned ${CLAUDE_CODE_VERSION}" >&2',
    "    exit 1",
    "    ;;",
    "esac",
    'on_path="$(command -v claude)" || { echo "a lookup on the PATH of this step yields no claude" >&2; exit 1; }',
    'if [ "$(readlink -f "${on_path}")" != "${resolved}" ]; then',
    '  echo "claude on PATH is ${on_path}, which does not resolve to the checked ${resolved}, so a lookup on the '
    'PATH of this step yields another claude" >&2',
    "  exit 1",
    "fi",
))
# The checks of the install step, each a label and the lines that make it up, written out here a
# second time and not taken from INSTALL_RUN, so that a line dropped from INSTALL_RUN and the
# workflow together is still named here. install_problems requires INSTALL_RUN to hold the lines of
# each guard together, exactly once and in this order, and to hold no line that no guard names, so a
# line added to the step fails too. A change of the step therefore changes INSTALL_RUN, the workflow
# and this tuple in 1 commit, which the reviewer of that commit reads.
INSTALL_GUARDS = (
    ("set -euo pipefail, so a failed command stops the step", ("set -euo pipefail",)),
    ("the Linux x86_64 check", (
        'if [ "$(uname -s) $(uname -m)" != "Linux x86_64" ]; then',
        '  echo "only the linux-x64 package is pinned, and this runner is $(uname -s) $(uname -m), so nothing is '
        'installed" >&2',
        "  exit 1",
        "fi",
    )),
    ("the sha512 form check", (
        'for pinned in "${CLAUDE_CODE_INTEGRITY}" "${CLAUDE_CODE_LINUX_X64_INTEGRITY}"; do',
        '  if ! [[ "${pinned}" =~ ^sha512-[A-Za-z0-9+/]{85}[AQgw]==$ ]]; then',
        '    echo "a pinned integrity is not a sha512 integrity value, so nothing is installed" >&2',
        "    exit 1",
        "  fi",
        "done",
    )),
    ("the npm pack of each tarball and its file check", (
        'packed="$(mktemp -d)"',
        "fetch_checked() {",
        '  local file="$2-${CLAUDE_CODE_VERSION}.tgz" actual',
        '  npm pack "$1@${CLAUDE_CODE_VERSION}" --ignore-scripts --pack-destination "${packed}"',
        '  if [ ! -f "${packed}/${file}" ]; then',
        '    echo "npm pack left no ${file}, so nothing is installed" >&2',
        "    exit 1",
        "  fi",
    )),
    ("the hash comparison", (
        '  actual="sha512-$(openssl dgst -sha512 -binary "${packed}/${file}" | base64 -w 0)"',
        '  if [ "${actual}" != "$3" ]; then',
        '    echo "${file} hashes to ${actual}, not the pinned $3, so nothing is installed" >&2',
        "    exit 1",
        "  fi",
        "}",
    )),
    ("the fetch_checked call for the wrapper",
     ('fetch_checked @anthropic-ai/claude-code anthropic-ai-claude-code "${CLAUDE_CODE_INTEGRITY}"',)),
    ("the fetch_checked call for the platform package",
     ("fetch_checked @anthropic-ai/claude-code-linux-x64 anthropic-ai-claude-code-linux-x64 "
      '"${CLAUDE_CODE_LINUX_X64_INTEGRITY}"',)),
    ("the new empty cache folder", ('cache="$(mktemp -d)"',)),
    ("the offline install line and its 2 tarball path arguments", (
        'npm install -g --offline --cache "${cache}" --ignore-scripts --omit=optional --no-audit --no-fund \\',
        '  "${packed}/anthropic-ai-claude-code-${CLAUDE_CODE_VERSION}.tgz" \\',
        '  "${packed}/anthropic-ai-claude-code-linux-x64-${CLAUDE_CODE_VERSION}.tgz"',
    )),
    ("the installed folders that the checks read", (
        'scope="$(npm root -g)/@anthropic-ai"',
        'wrapper="${scope}/claude-code"',
        'platform="${scope}/claude-code-linux-x64"',
    )),
    ("the check that @anthropic-ai holds the 2 checked packages alone", (
        "held=\"$(LC_ALL=C ls -A \"${scope}\" | tr '\\n' ' ')\"",
        'if [ "${held}" != "claude-code claude-code-linux-x64 " ]; then',
        '  echo "${scope} holds ${held}and not only claude-code and claude-code-linux-x64, so a package that was '
        'not checked is installed" >&2',
        "  exit 1",
        "fi",
    )),
    ("the check that the wrapper holds no node_modules folder", (
        'if [ -e "${wrapper}/node_modules" ] || [ -L "${wrapper}/node_modules" ]; then',
        '  echo "${wrapper} holds a node_modules folder, so a package that was not checked is installed under it" >&2',
        "  exit 1",
        "fi",
    )),
    ("the check that install.cjs is a regular file", (
        'if [ -L "${wrapper}/install.cjs" ] || [ ! -f "${wrapper}/install.cjs" ]; then',
        '  echo "${wrapper}/install.cjs is missing or not a regular file, so the platform binary is not linked" >&2',
        "  exit 1",
        "fi",
    )),
    ("the install.cjs call", ('(cd "${wrapper}" && node install.cjs)',)),
    ("the cmp of bin/claude.exe with the checked platform binary", (
        'if ! cmp -s "${wrapper}/bin/claude.exe" "${platform}/claude"; then',
        '  echo "${wrapper}/bin/claude.exe is not byte-equal to the checked ${platform}/claude" >&2',
        "  exit 1",
        "fi",
    )),
    ("the check that the global bin claude resolves into the wrapper", (
        'claude="$(npm prefix -g)/bin/claude"',
        'resolved="$(readlink -f "${claude}")"',
        'wrapper_real="$(readlink -f "${wrapper}")"',
        'if [ "${resolved#"${wrapper_real}"/}" = "${resolved}" ]; then',
        '  echo "${claude} resolves to ${resolved}, which is not in ${wrapper_real}" >&2',
        "  exit 1",
        "fi",
    )),
    ("the version read", ('installed="$("${claude}" --version)"',)),
    ("the version comparison", (
        'case "${installed}" in',
        '  "${CLAUDE_CODE_VERSION}" | "${CLAUDE_CODE_VERSION} "*) ;;',
        "  *)",
        '    echo "${claude} --version reports ${installed:-nothing}, not the pinned ${CLAUDE_CODE_VERSION}" >&2',
        "    exit 1",
        "    ;;",
        "esac",
    )),
    ("the check that the first claude on PATH resolves to the checked claude", (
        'on_path="$(command -v claude)" || { echo "a lookup on the PATH of this step yields no claude" >&2; exit 1; }',
        'if [ "$(readlink -f "${on_path}")" != "${resolved}" ]; then',
        '  echo "claude on PATH is ${on_path}, which does not resolve to the checked ${resolved}, so a lookup on the '
        'PATH of this step yields another claude" >&2',
        "  exit 1",
        "fi",
    )),
)


def install_variants() -> tuple:
    """Install steps that install_problems must refuse, each a label and the run text, all made from
    INSTALL_RUN: for each guard, INSTALL_RUN without its lines, and for a guard of more than 1 line,
    without each of its lines in turn; for each 2 guards next to each other, INSTALL_RUN with the
    first moved after the second; and INSTALL_RUN with a registry install of the wrapper by name
    added after its last line. A guard that INSTALL_RUN does not hold gives no variant, and is
    reported by install_problems(INSTALL_RUN) instead."""
    lines, spans, variants = INSTALL_RUN.split("\n"), [], []
    for label, block in INSTALL_GUARDS:
        starts = [i for i in range(len(lines)) if tuple(lines[i:i + len(block)]) == block]
        spans.append((label, starts[0], starts[0] + len(block)) if len(starts) == 1 else None)
    for span in spans:
        if span is None:
            continue
        label, start, end = span
        variants.append((f"no {label}", lines[:start] + lines[end:]))
        if end - start > 1:
            for at in range(start, end):
                variants.append((f"{label} without its line {lines[at]!r}", lines[:at] + lines[at + 1:]))
    for first, second in zip(spans, spans[1:]):
        if first is None or second is None:
            continue
        (label, start, end), (later, _, after) = first, second
        variants.append((f"{label} after {later}",
                         lines[:start] + lines[end:after] + lines[start:end] + lines[after:]))
    variants.append(("a registry install of the wrapper by name added at the end",
                     lines + ['npm install -g "@anthropic-ai/claude-code@${CLAUDE_CODE_VERSION}"']))
    return tuple((label, "\n".join(run)) for label, run in variants)


# The words with which the header of the script names the steps of the Plugin manifests job.
MANIFESTS_WORDS = "the 5 run texts of the Plugin manifests job"
# (workflow, run text): the command line of the script that stands in for that step, why, and the
# words with which the header of the script names the step, which header_failures requires of it.
EXCEPTIONS = {
    ("plugin-validate.yml", INSTALL_RUN):
        (MANIFESTS_RUN, "the script installs nothing and runs no install.cjs; tools/plugin-manifests.sh checks "
         "the pinned version instead, the shape check of tools/test-ci-status.sh reads the 3 pins, and "
         "install_cases reads the checks of this step", MANIFESTS_WORDS),
    ("plugin-validate.yml", "claude --version"):
        (MANIFESTS_RUN, "tools/plugin-manifests.sh reads claude --version and compares it with the pin",
         MANIFESTS_WORDS),
    ("plugin-validate.yml", STAGED_RUN):
        ('claude plugin validate "${staged}/skills" --strict',
         "tools/plugin-manifests.sh stages every skill the same way", MANIFESTS_WORDS),
    ("pr-text.yml", 'python3 -I tools/check-pr-text.py --event "$GITHUB_EVENT_PATH"'):
        ("python3 -I tools/test-check-pr-text.py",
         "the suite runs the gate's --event mode on payload fixtures, not on the pull request's own payload",
         "the event step of pr-text.yml"),
    ("workflow-isolation.yml", "bash --version"):
        ("python3 -I tools/test-run-all-checks.py",
         "the step only prints the runner's bash version, as evidence for a run in which the step after "
         "it times out; it checks nothing, and this test reports the same version in a timed-out "
         "behaviour case's failure text",
         "The bash --version step of workflow-isolation.yml"),
}
RUN_LINE = re.compile(r"run (.+)")
CLAUDE_LINE = re.compile(r"  (claude .+) \|\| status=1")
# The line of plugin-validate.yml that pins the CLI, as the sed of plugin_manifests matches it: a
# whole line between line feeds, so a carriage return before the line feed is part of the line.
PIN_LINE = re.compile(r'  CLAUDE_CODE_VERSION: "([0-9][0-9.]*)"')
# The commands the script and the stubs need on PATH, and cat and tee, so a script that pipes a
# command through either still runs and the pipe check, not a missing command, is what refuses it.
NEEDED = ("bash", "python3", "sed", "mktemp", "mkdir", "mkfifo", "mv", "cp", "rm", "chmod", "dirname", "env", "cat",
          "tee")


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


def command_lines(text: str) -> list:
    """The command lines of the script, in order, each line being the text between line feeds, as
    bash reads it."""
    found, inside = [], False
    for line in text.split("\n"):
        if line.startswith("plugin_manifests() {"):
            inside = True
        elif inside and line == "}":
            inside = False
        elif inside:
            m = CLAUDE_LINE.fullmatch(line)
            if m:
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


def serial_class_lines(path: Path = SCRIPT) -> list:
    """The entries of the script's serial_class array, in order, each the exact text of 1 run
    line; an empty list when the script declares no such array."""
    match = re.search(r'^serial_class=\(\n((?:  "[^"\n]*"\n)+)\)\n', path.read_text(encoding="utf-8"), re.M)
    if match is None:
        return []
    return re.findall(r'  "([^"\n]*)"', match.group(1))


# The whole text of the cleanup function of the script, every byte from the line cleanup() { to
# its closing brace, a comment in it included, as cleanup_wait_failures requires the script to
# hold it. This text reaps each recorded job leader with a wait that names its pid, since a bare
# wait was seen to loop forever after a trapped signal interrupted the wait -n -p of the earlier
# pool, and no run has shown it safe with the pool that looks at the job table. A change to
# cleanup in the script needs a reviewed change of this text in the same pull request.
CLEANUP_TEXT = """cleanup() {
  trap '' HUP INT TERM QUIT PIPE
  local pid
  for pid in $(jobs -r -p) $(jobs -s -p); do
    live[$pid]=1
  done
  if [ "${!:-}" != "$prev_bg" ]; then
    live[$!]=1
  fi
  for pid in "${!live[@]}"; do
    kill -s TERM -- "-$pid" 2>/dev/null
    kill -s CONT -- "-$pid" 2>/dev/null
  done
  if [ "${#live[@]}" -gt 0 ]; then
    python3 -I -c 'import time; time.sleep(1)' 2>/dev/null
  fi
  for pid in "${!live[@]}"; do
    kill -s KILL -- "-$pid" 2>/dev/null
    kill -s CONT -- "-$pid" 2>/dev/null
  done
  for pid in "${!live[@]}"; do
    wait -- "$pid" 2>/dev/null
  done
  if [ -n "${work:-}" ]; then
    chmod -R u+rwx "$work" 2>/dev/null
    rm -rf "$work" || { echo "run_all_checks: the work folder could not be removed" >&2; exit 1; }
  fi
}
"""
# The line of the script that sets the exit trap to cleanup.
CLEANUP_TRAP = "trap cleanup EXIT"
# What a failure of cleanup_wait_failures ends with: one on the recorded text or on the count of
# the definitions with CLEANUP_WHY, one on the line of the exit trap with CLEANUP_TRAP_WHY.
CLEANUP_WHY = ("the recorded text reaps each recorded job leader with a wait that names its pid, "
               "since a bare wait can loop forever after a trapped signal, so a change to cleanup "
               "needs a reviewed change of CLEANUP_TEXT in tools/test-run-all-checks.py too")
CLEANUP_TRAP_WHY = ("this check passes only a script that sets its exit trap to cleanup with that "
                    "1 line, so a change to it needs a reviewed change of this check too")
# The reaping loop of CLEANUP_TEXT and the lines before it that send the signals;
# CLEANUP_WAIT_EDITS alters them.
CLEANUP_LOOP = (
    '  for pid in "${!live[@]}"; do\n'
    '    wait -- "$pid" 2>/dev/null\n'
    '  done\n'
)
CLEANUP_SIGNALS = (
    '  for pid in "${!live[@]}"; do\n'
    '    kill -s TERM -- "-$pid" 2>/dev/null\n'
    '    kill -s CONT -- "-$pid" 2>/dev/null\n'
    '  done\n'
    '  if [ "${#live[@]}" -gt 0 ]; then\n'
    "    python3 -I -c 'import time; time.sleep(1)' 2>/dev/null\n"
    '  fi\n'
    '  for pid in "${!live[@]}"; do\n'
    '    kill -s KILL -- "-$pid" 2>/dev/null\n'
    '    kill -s CONT -- "-$pid" 2>/dev/null\n'
    '  done\n'
)
# The altered copies of the script that cleanup_wait_cases requires to fail. Each entry is a
# label, the edits that make the copy, applied in order, and a text that 1 failure of the copy
# must hold. An edit is a text that the script must hold exactly once and the text that replaces
# it in the copy, or None for a copy cut off after that text.
CLEANUP_DIFFERS = "differs from the recorded text, which the script holds 0 times"
CLEANUP_SECOND = "holds 2 definitions of a cleanup function"
CLEANUP_HEAD_LINE = "\ncleanup() {\n"
CLEANUP_TRAP_LINE = "\n" + CLEANUP_TRAP + "\n"
CLEANUP_WAIT_EDITS = (
    ("a bare wait in place of the reaping loop", ((CLEANUP_LOOP, "  wait\n"),), CLEANUP_DIFFERS),
    ("no reaping loop", ((CLEANUP_LOOP, ""),), CLEANUP_DIFFERS),
    ("the reaping loop before the loops that send TERM and KILL",
     ((CLEANUP_SIGNALS + CLEANUP_LOOP, CLEANUP_LOOP + CLEANUP_SIGNALS),), CLEANUP_DIFFERS),
    ("a bare wait after a brace group whose first line ends in a comment that holds a "
     "semicolon and a closing brace", ((CLEANUP_LOOP, CLEANUP_LOOP + "  { : # ; }\n}\n  wait\n"),),
     CLEANUP_DIFFERS),
    ("a bare wait after an expansion over 2 lines with a quoted closing brace on its first line",
     ((CLEANUP_LOOP, CLEANUP_LOOP + "  : ${x:-'}'\n}\n  wait\n"),), CLEANUP_DIFFERS),
    ("a second cleanup function later in the script",
     ((CLEANUP_TRAP_LINE, "\ncleanup () {\n  wait\n}" + CLEANUP_TRAP_LINE),), CLEANUP_SECOND),
    ("a second cleanup function after the word function",
     ((CLEANUP_TRAP_LINE, "\nfunction cleanup {\n  wait\n}" + CLEANUP_TRAP_LINE),), CLEANUP_SECOND),
    ("a second cleanup function whose name a backslash and a line feed split",
     ((CLEANUP_TRAP_LINE, "\nclean\\\nup() {\n  wait\n}" + CLEANUP_TRAP_LINE),), CLEANUP_SECOND),
    ("no cleanup function", ((CLEANUP_HEAD_LINE, "\ntidy() {\n"),),
     "holds 0 definitions of a cleanup function"),
    ("a script cut off inside cleanup", ((CLEANUP_LOOP, None),), CLEANUP_DIFFERS),
    ("the recorded text after false && on its first line",
     ((CLEANUP_HEAD_LINE, "\nfalse && cleanup() {\n"),), "but not from the start of a line"),
    ("no line that sets the exit trap to cleanup", ((CLEANUP_TRAP_LINE, "\n"),),
     f"holds the line {CLEANUP_TRAP} 0 times"),
    ("the line that sets the exit trap to cleanup twice",
     ((CLEANUP_TRAP_LINE, CLEANUP_TRAP_LINE + CLEANUP_TRAP + "\n"),),
     f"holds the line {CLEANUP_TRAP} 2 times"),
    ("the line that sets the exit trap to cleanup before the function alone",
     ((CLEANUP_TRAP_LINE, "\n"), (CLEANUP_HEAD_LINE, CLEANUP_TRAP_LINE + "cleanup() {\n")),
     "before the end of the recorded text"),
)


def cleanup_wait_failures(path: Path = SCRIPT) -> list:
    """The ways in which the script at path fails the comparison of its cleanup function with
    CLEANUP_TEXT, as a list of failure texts, empty when it passes. A bare wait, which names no
    pid, was seen to loop forever after a trapped signal interrupted the wait -n -p of the
    earlier pool, printing that a pid is not a child of this shell and never returning, and no
    run has shown it safe with the pool that looks at the job table, so the recorded text
    reaps each recorded job leader with a wait of its own.
    tools/test-run-all-checks-term-stress.py is the manual tool that reproduced that hang on
    the earlier pool; this check is the deterministic guard that the
    battery runs. It compares text and parses nothing inside the function. The script passes
    only when all 3 of these hold:

    - It holds CLEANUP_TEXT, the whole function from the line cleanup() { to its closing brace,
      exactly once, and that 1 copy starts at the start of a line.
    - It holds exactly 1 definition of cleanup. Once each backslash that a line feed follows is
      taken out with that line feed, a definition is counted wherever the word function, white
      space and the word cleanup stand, or the word cleanup and a pair of parentheses, with or
      without white space.
    - The line trap cleanup EXIT stands in it exactly once, after that copy.

    A failure of the first 2 conditions says how cleanup differs from the recorded text, why
    that text waits for each named pid, and that a change to cleanup needs a reviewed change of
    CLEANUP_TEXT too; a failure of the third names the count or the place of that line.

    Residual: the check closes a change to the text that it compares and nothing else. Text
    outside the function that changes what runs still passes, such as a later definition of
    cleanup that a sourced file makes, or that eval makes from text in which the count above
    finds no definition, another exit trap, or a redefined kill or wait."""
    name = path.name
    text = path.read_bytes().decode("utf-8")
    found = []
    held = text.count(CLEANUP_TEXT)
    start = text.find(CLEANUP_TEXT)
    if held != 1:
        found.append(f"cleanup in {name} differs from the recorded text, which the script holds "
                     f"{held} times, not exactly once; {CLEANUP_WHY}")
    elif start > 0 and text[start - 1] != "\n":
        found.append(f"cleanup in {name} differs from the recorded text, which the script holds "
                     f"once, but not from the start of a line; {CLEANUP_WHY}")
    spelled = len(re.findall(r"\bfunction\s+cleanup\b|\bcleanup\s*\(\s*\)",
                             text.replace("\\\n", "")))
    if spelled != 1:
        found.append(f"{name} holds {spelled} definitions of a cleanup function, not the 1 of the "
                     f"recorded text; {CLEANUP_WHY}")
    traps = [match.start() for match in re.finditer(f"^{re.escape(CLEANUP_TRAP)}$", text, re.M)]
    if len(traps) != 1:
        found.append(f"{name} holds the line {CLEANUP_TRAP} {len(traps)} times, not exactly once "
                     f"after the recorded text of cleanup; {CLEANUP_TRAP_WHY}")
    elif held == 1 and traps[0] < start + len(CLEANUP_TEXT):
        found.append(f"{name} holds the line {CLEANUP_TRAP} before the end of the recorded text "
                     f"of cleanup, not after it; {CLEANUP_TRAP_WHY}")
    return found


def cleanup_wait_cases(failures: list) -> int:
    """The cleanup wait cases. The committed script must pass cleanup_wait_failures, and each
    altered copy of CLEANUP_WAIT_EDITS, written in turn to a temporary folder, must fail it with
    the failure that its entry names; a copy that cannot be made, because the script no longer
    holds a text to alter exactly once, fails its case too. Returns the count of the cases, 1 for
    the committed script and 1 for each altered copy, whatever they find."""
    failures.extend(cleanup_wait_failures())
    text = SCRIPT.read_bytes().decode("utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / SCRIPT.name
        for label, edits, want in CLEANUP_WAIT_EDITS:
            altered = text
            for old, new in edits:
                if text.count(old) != 1 or altered.count(old) != 1:
                    failures.append(f"cleanup wait, {label}: tools/run_all_checks.sh holds the text "
                                    f"{old!r} {text.count(old)} times, not once, or an earlier "
                                    "edit of the entry changed that, so no altered copy was made")
                    altered = None
                    break
                if new is None:
                    altered = altered[:altered.index(old) + len(old)]
                else:
                    altered = altered.replace(old, new)
            if altered is None:
                continue
            copy.write_bytes(altered.encode("utf-8"))
            found = cleanup_wait_failures(copy)
            if not any(want in failure for failure in found):
                failures.append(f"cleanup wait, {label}: the altered copy gave the failures "
                                f"{found!r}, none of which holds {want!r}")
    return 1 + len(CLEANUP_WAIT_EDITS)


# A wait with the option n: the word wait and, later on the line, a word that starts with 1 dash
# and holds the letter n after letters only.
POOL_WAIT = re.compile(r"\bwait\b.*\s-[A-Za-z]*n")
# The altered copies of the script that pool_wait_cases requires to fail: a label and the text
# that replaces POOL_LOOK in the copy.
POOL_LOOK = "    job_table -r\n"
POOL_WAIT_EDITS = (
    ("the wait -n -p of the earlier pool", "    wait -n -p reaped\n"),
    ("a bare wait -n", "    wait -n\n"),
    ("a wait with the letters p and n in 1 option", "    wait -pn reaped\n"),
    ("the option p with a name before the option n", "    wait -p reaped -n\n"),
    ("the option n in quotes", '    wait "-n"\n'),
    ("a wait that a backslash splits over 2 lines", "    wait \\\n      -n\n"),
)
# What 1 more altered copy holds after the last line feed of the script.
POOL_WAIT_LAST = "wait -n \\"


def pool_wait_failures(path: Path = SCRIPT) -> list:
    """A failure for each line of the script at path that is no comment line, a line whose first
    character after its leading white space is a number sign, and that holds a wait with the
    option n, as POOL_WAIT reads it. A line that ends in an odd count of backslashes, is no
    comment line and has a line feed after it is read as 1 line with the next, and quotes, a
    dollar sign before a quote and
    backslashes are taken out before the match. On bash 5.3.9 such a wait can miss the exit of
    a job that ends as the wait begins and then block, which pool_race_case shows on the
    earlier pool. The check reads text: a wait -n inside a quoted text or after a comment sign
    later on a code line, and a wait before another command's such option on its line, fail
    it too, safe failures. It still passes a wait whose option an expansion writes, as wait
    $option or wait -{n,p}, and one whose words do not stand on 1 line of this file, as one
    that eval puts together or that a sourced file holds."""
    found, held, first = [], "", 0
    lines = path.read_bytes().decode("utf-8").split("\n")
    for number, line in enumerate(lines, 1):
        if not held:
            first = number
        if ((len(line) - len(line.rstrip("\\"))) % 2 and number < len(lines)
                and not (held + line).lstrip().startswith("#")):
            held += line[:-1]
            continue
        whole, held = held + line, ""
        if not whole.lstrip().startswith("#") and POOL_WAIT.search(re.sub(r"\$?['\"]|\\", "", whole)):
            found.append(f"line {first} of {path.name} holds a wait with the option n, which can miss the "
                         f"exit of a job that ends as the wait begins: {whole.strip()!r}")
    return found


def pool_wait_cases(failures: list) -> int:
    """The pool wait cases. The committed script must pass pool_wait_failures, and each altered
    copy of POOL_WAIT_EDITS, in which the pool's first look is replaced by a wait with the option
    n, must fail it once, with the number of the line of that look, and so must a copy with
    POOL_WAIT_LAST after its last line feed, with the number of that last line; the count of
    the cases."""
    failures.extend(pool_wait_failures())
    text = SCRIPT.read_bytes().decode("utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / SCRIPT.name
        copy.write_bytes((text + POOL_WAIT_LAST).encode("utf-8"))
        found = pool_wait_failures(copy)
        want = f"line {text.count(chr(10)) + 1} of "
        if len(found) != 1 or not found[0].startswith(want):
            failures.append(f"pool wait, a wait and a backslash after the last line feed: the altered copy gave "
                            f"the failures {found!r}, not 1 that starts with {want!r}")
        for label, new in POOL_WAIT_EDITS:
            if text.count(POOL_LOOK) != 1:
                failures.append(f"pool wait, {label}: tools/run_all_checks.sh holds the text {POOL_LOOK!r} "
                                f"{text.count(POOL_LOOK)} times, not once, so no altered copy was made")
                continue
            copy.write_bytes(text.replace(POOL_LOOK, new).encode("utf-8"))
            found = pool_wait_failures(copy)
            want = f"line {text[:text.index(POOL_LOOK)].count(chr(10)) + 1} of "
            if len(found) != 1 or not found[0].startswith(want):
                failures.append(f"pool wait, {label}: the altered copy gave the failures {found!r}, not 1 "
                                f"that starts with {want!r}")
    return 2 + len(POOL_WAIT_EDITS)


# The race case: RACE_TRIES runs, at 2 jobs and each within RACE_LIMIT seconds, of a copy of the
# script whose run lines are 1 long command, RACE_JOBS lines of the builtin true and 1 last
# command. The long command ends only when the last one has written a marker file, or at its own
# bound of RACE_LONG_BOUND seconds, so a pool that misses the exit of a job while the long
# command runs starts no further job and can end only by that bound or by the time limit.
RACE_JOBS = 150
RACE_TRIES = 6
RACE_LIMIT = 90
RACE_LONG_BOUND = 300
RACE_LONG = ("import os, sys, time\n"
             "limit = time.monotonic() + {bound}\n"
             "while not os.path.exists(os.environ['RUN_ALL_CHECKS_RACE_MARKER']) and time.monotonic() < limit:\n"
             "    time.sleep(0.02)\n"
             "sys.exit(0 if os.path.exists(os.environ['RUN_ALL_CHECKS_RACE_MARKER']) else 1)\n")
RACE_LAST = "import os\nopen(os.environ['RUN_ALL_CHECKS_RACE_MARKER'], 'w').close()\n"
# Where the delay goes into the copy: straight before what the pool does when it can start no job.
RACE_ANCHOR = "    running=$((running + 1))\n  else\n"
# The delay: until the status receipt of the job that the pool started last stands, which that job
# writes as its last act, and then for 0 to 399 turns of an empty loop, so that job ends about
# when the pool begins to reap.
RACE_DELAY = ('    while [ ! -e "$work/status.${free_queue[$((free_next - 1))]}" ]; do :; done\n'
              "    for ((race_turn = RANDOM % 400; race_turn > 0; race_turn--)); do :; done\n")


def plain_script(text: str, runs: list) -> str:
    """The text of the script with its 2 start-order arrays emptied, so that the commands start
    in the order of their run lines, and its run lines, from the first to the last, replaced by
    the lines of runs. A ValueError when the text holds no such array or no run line."""
    lines = text.split("\n")
    for name in ("serial_class", "longest_first"):
        start = lines.index(name + "=(")
        end = lines.index(")", start)
        lines[start:end + 1] = [name + "=()"]
    held = [index for index, line in enumerate(lines) if line.startswith("run ")]
    if not held:
        raise ValueError("the script holds no run line")
    lines[held[0]:held[-1] + 1] = runs
    return "\n".join(lines)


def race_script(text: str) -> str:
    """plain_script of the text with the long command, RACE_JOBS run lines of the builtin true
    and the last command as its run lines, and RACE_DELAY put after RACE_ANCHOR. A ValueError
    when plain_script raises one or the text holds the anchor otherwise than exactly once."""
    text = plain_script(text, ["run python3 -I tools/race-long.py"] + ["run true"] * RACE_JOBS
                        + ["run python3 -I tools/race-last.py"])
    if text.count(RACE_ANCHOR) != 1:
        raise ValueError(f"the script holds the text {RACE_ANCHOR!r} {text.count(RACE_ANCHOR)} times, not once")
    return text.replace(RACE_ANCHOR, RACE_ANCHOR + RACE_DELAY)


def pool_race_case(failures: list, script: Path = SCRIPT) -> int:
    """The race case: a job that ends as the pool begins to reap, while another job still runs,
    must still be reaped. It runs a copy of the script at path script, made by race_script,
    RACE_TRIES times at 2 jobs, in a session of its own with only the commands of NEEDED on
    PATH, and each run must exit 0 within RACE_LIMIT seconds, name every command as passed and
    print 1 progress line for each of its RACE_JOBS + 2 jobs. The long command holds 1 of the 2
    slots until the last command has run, so the other jobs run 1 at a time beside it, and a
    pool that misses the exit of 1 of them and waits for another job to end waits for the long
    command, which waits for a job that the pool never starts; the time limit names that. The
    delay of RACE_DELAY changes when the pool begins to reap, not what it does. This is a
    race, so the figures are counts, not bounds, all on bash 5.3.9 at niceness 19. On a copy
    of the earlier script, whose pool reaps with wait -n -p, 22 tries hung 6 times, each
    until the time limit, and of 3 runs of this case 2 failed, at their tries 1 and 4, and 1
    passed. A pool that paused with a read in its own shell and read only bash's job table
    hung in 2 of 24 tries; with the status receipts read too, 46 tries hung 0 times. On the
    script as first committed with this case, whose pool paused in a subshell under job
    control, 18 tries with a time limit of 30 seconds each hung 0 times, and with job
    control off for that pause the 6 tries of this case passed in each of 4 runs of this
    test. So a pass does not show the miss absent, here or on another bash or under
    another load, and since the delay waits for the status receipt, this case reaches the
    pool through that receipt and not through the job table alone. After each run this case
    writes the marker file itself and sleeps 0.5 seconds, in which a long command that
    outlived a killed script, and looks for the marker every 0.02 seconds, can end; the case
    does not check that it did. The case stops at its first failing try. Returns 1."""
    try:
        text = race_script(script.read_bytes().decode("utf-8"))
    except ValueError as error:
        failures.append(f"the race case: no copy of the script could be made: {error}")
        return 1
    total = RACE_JOBS + 2
    for attempt in range(1, RACE_TRIES + 1):
        with tempfile.TemporaryDirectory() as name:
            base = Path(name)
            tree, scratch, marker = base / "tree", base / "tmp", base / "marker"
            tree.mkdir()
            scratch.mkdir()
            env = make_tree(tree, [], False, b"")
            env["TMPDIR"] = str(scratch)
            env["RUN_ALL_CHECKS_JOBS"] = "2"
            env["RUN_ALL_CHECKS_RACE_MARKER"] = str(marker)
            copy = tree / "tools" / "run_all_checks.sh"
            copy.write_bytes(text.encode("utf-8"))
            (tree / "tools" / "race-long.py").write_text(RACE_LONG.format(bound=RACE_LONG_BOUND), encoding="utf-8")
            (tree / "tools" / "race-last.py").write_text(RACE_LAST, encoding="utf-8")
            before = len(failures)
            try:
                with open(base / "out", "wb") as out, open(base / "err", "wb") as err:
                    child = subprocess.Popen(["bash", str(copy)], cwd="/", env=env, stdin=subprocess.DEVNULL,
                                             stdout=out, stderr=err, start_new_session=True)
                    code = wait_bounded(child, RACE_LIMIT, failures,
                                        f"the race case, try {attempt} of {RACE_TRIES}, {total} jobs at 2 jobs")
            finally:
                # The long command of a killed script runs in a process group of its own, which
                # the kill does not reach; the marker ends it within about 0.02 seconds.
                marker.write_bytes(b"")
                time.sleep(0.5)
            output = ((base / "out").read_bytes() + (base / "err").read_bytes()).decode("utf-8", "replace")
            last = f"run_all_checks: {total} of {total} jobs have finished\n"
            if code is not None and (code != 0 or "==> every command passed\n" not in output
                                     or output.count(" jobs have finished\n") != total or last not in output):
                failures.append(f"the race case, try {attempt} of {RACE_TRIES}: the script exits {code}, not 0 "
                                f"with {total} progress lines and every command passed\n{output[-1000:]}")
            leftover = sorted(entry.name for entry in scratch.iterdir())
            if leftover:
                failures.append(f"the race case, try {attempt} of {RACE_TRIES}: the run left {leftover!r} in "
                                "the folder that served as the script's TMPDIR")
            if len(failures) != before:
                break
    return 1


# The terminal case: the 1 command of its copy of the script writes a first marker, sleeps
# TTY_SLEEP seconds and writes a second, which a job that cleanup killed never does.
TTY_SLEEP = 3
TTY_LIMIT = 60
TTY_COMMAND = ("import os, time\n"
               "open(os.environ['RUN_ALL_CHECKS_TTY_MARKER'], 'w').close()\n"
               f"time.sleep({TTY_SLEEP})\n"
               "open(os.environ['RUN_ALL_CHECKS_TTY_MARKER'] + '.late', 'w').close()\n")
# The start case: the mkdir on its PATH writes the first marker, waits TTY_SLEEP seconds with INT
# at its default, as a mkdir has it, and then runs the mkdir that RUN_ALL_CHECKS_TTY_MKDIR names.
TTY_MKDIR = ("#!/usr/bin/env bash\n"
             "exec python3 -I -c 'import os, signal, sys, time\n"
             "signal.signal(signal.SIGINT, signal.SIG_DFL)\n"
             'open(os.environ["RUN_ALL_CHECKS_TTY_MARKER"], "w").close()\n'
             f"time.sleep({TTY_SLEEP})\n"
             'os.execv(os.environ["RUN_ALL_CHECKS_TTY_MKDIR"], ["mkdir"] + sys.argv[1:])\' "$@"\n')


def pool_tty_case(failures: list, script: Path = SCRIPT, start: bool = False, quit_key: bool = False) -> int:
    """The terminal case: the interrupt character of a terminal during a pause of the pool must
    end the run through the trap. A copy of the script at path script, made by plain_script with
    TTY_COMMAND as its 1 command, runs at 2 jobs as the leader of a session whose terminal is a
    new pty, so with its job started the pool only looks and pauses. 0.3 seconds after the
    first marker stands this case writes the byte 3 to the pty, which the terminal turns into
    an INT for its foreground process group. The script must exit 1 within TTY_LIMIT seconds
    of its start, name the trapped signal, print no replay banner and leave nothing in its
    TMPDIR, and the second marker must not stand TTY_SLEEP + 1 seconds after this case saw
    the first, so the job was killed. On the script whose pause was a foreground job of its
    own under job control this case failed in 11 of 12 runs, the replay running with no trap
    message, and on the script with job control off for the pause in 0 of 12, on bash 5.3.9
    at niceness 19: counts of a race, not bounds, and of runs of this case, while the 0 of
    30 of the pull request counts tries of 85 stub commands at 4 jobs. A script that is
    still running at the time
    limit has its process group killed; its job, in a group of its own, then ends by itself
    after TTY_SLEEP seconds. With start, the start case: the same while the private TMPDIR
    folder of the command is made. TTY_MKDIR stands as mkdir on PATH and writes the first
    marker, so the byte 3 arrives while that mkdir waits, and the same is required. On the
    script whose start_job ran mkdir as a foreground job the start case failed in 6 of 6
    runs, bash leaving the loop of the pool for the replay with no trap message, and on the
    script that makes the folders before set -m in 0 of 6. With quit_key, the quit case: the
    terminal case with the byte 28, which the terminal turns into a QUIT, and the output
    must hold no Quit, the word with which bash names a subshell that the QUIT killed. On a
    copy without the trap in the subshell of the pause the quit case failed in 12 of 12 runs
    with that word, and on the script in 0 of 12. The terminal case passed in 10 of 10 runs
    on that copy, so no case holds that the subshell ignores INT. Returns 1."""
    import pty
    import select
    label = "the start case" if start else "the quit case" if quit_key else "the terminal case"
    try:
        text = plain_script(script.read_bytes().decode("utf-8"), ["run python3 -I tools/tty-command.py"])
    except ValueError as error:
        failures.append(f"{label}: no copy of the script could be made: {error}")
        return 1
    with tempfile.TemporaryDirectory() as name:
        base = Path(name)
        tree, scratch, marker = base / "tree", base / "tmp", base / "marker"
        tree.mkdir()
        scratch.mkdir()
        env = make_tree(tree, [], False, b"")
        env.update(TMPDIR=str(scratch), RUN_ALL_CHECKS_JOBS="2", RUN_ALL_CHECKS_TTY_MARKER=str(marker))
        copy = tree / "tools" / "run_all_checks.sh"
        copy.write_bytes(text.encode("utf-8"))
        (tree / "tools" / "tty-command.py").write_text(TTY_COMMAND, encoding="utf-8")
        if start:
            stub = tree / "bin" / "mkdir"
            env["RUN_ALL_CHECKS_TTY_MKDIR"] = os.path.realpath(stub)
            stub.unlink()
            stub.write_text(TTY_MKDIR, encoding="utf-8")
            stub.chmod(0o755)
        bash = os.path.realpath(shutil.which("bash"))
        try:
            pid, master = pty.fork()
        except OSError as error:
            failures.append(f"{label}: no pty could be opened: {error}")
            return 1
        if pid == 0:
            try:
                os.chdir("/")
                os.execve(bash, ["bash", str(copy)], env)
            finally:
                os._exit(127)
        output, status, sent, seen = b"", None, False, None
        limit = time.monotonic() + TTY_LIMIT
        try:
            while status is None and time.monotonic() < limit:
                if select.select([master], [], [], 0.02)[0]:
                    try:
                        output += os.read(master, 65536)
                    except OSError:
                        pass
                if seen is None and marker.exists():
                    seen = time.monotonic()
                if seen is not None and not sent and time.monotonic() - seen >= 0.3:
                    os.write(master, b"\x1c" if quit_key else b"\x03")
                    sent = True
                done, ended = os.waitpid(pid, os.WNOHANG)
                if done:
                    status = os.waitstatus_to_exitcode(ended)
        finally:
            if status is None:
                os.killpg(pid, signal.SIGKILL)
                os.waitpid(pid, 0)
            os.close(master)
        shown = output.decode("utf-8", "replace")
        if not sent:
            failures.append(f"{label}: the first marker was never written, so no key was sent\n{shown[-1000:]}")
        else:
            wrong = [text for text, bad in (
                ("it does not exit 1", status != 1),
                ("it does not name the trapped signal", "stopped by HUP, INT, TERM, QUIT or PIPE" not in shown),
                ("it prints a replay banner", "==> " in shown),
                ("bash names a killed subshell with Quit", quit_key and "Quit" in shown)) if bad]
            if wrong:
                ended = "was killed at the time limit" if status is None else f"ends with {status}"
                failures.append(f"{label}: the script {ended}: {'; '.join(wrong)}\n{shown[-1000:]}")
        leftover = sorted(entry.name for entry in scratch.iterdir())
        if leftover:
            failures.append(f"{label}: the run left {leftover!r} in the folder that served as the script's TMPDIR")
        if seen is not None:
            time.sleep(max(0.0, seen + TTY_SLEEP + 1 - time.monotonic()))
            if Path(str(marker) + ".late").exists():
                failures.append(f"{label}: the command wrote its second marker, so its job outlived the run")
    return 1


# The test files that the script runs whole and, on another run line, in the named classes too.
WHOLE_AND_PART = {"tools/test-gensrc-regenerate.py": ("GateTest",)}
# The guard through which the script runs a narrowed test file whole: on such a run line it
# stands between -I and the test file, and the run line counts as a run line of that test file.
AUDIT_GUARD = "tools/test-fleetcheck-table.py"


# What python3 -I -c runs on a test file, its path the 1 argument: it loads the file as a module
# that is not the main module and prints, for each name that the module binds to a class of which
# unittest's loader loads at least 1 test case from that module, the name, a tab and a number
# that 2 names share only when they are bound to 1 class. It exits 1 when the module binds
# load_tests to anything but None, or when the loader names an error.
PARTS_LOADER = """import importlib.util, sys, unittest
spec = importlib.util.spec_from_file_location("parts_under_test", sys.argv[1])
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)
if getattr(module, "load_tests", None) is not None:
    sys.exit("the file binds load_tests to something other than None, which unittest calls for the whole file, "
             "not for named classes")
loader = unittest.TestLoader()
pending, numbers = [loader.loadTestsFromModule(module)], {}
while pending:
    test = pending.pop()
    if isinstance(test, unittest.TestSuite):
        pending.extend(test)
    else:
        numbers.setdefault(id(type(test)), len(numbers))
if loader.errors:
    sys.exit("unittest could not load the file: " + loader.errors[0][-300:])
for name in dir(module):
    if id(getattr(module, name)) in numbers:
        print(name, numbers[id(getattr(module, name))], sep="\\t")
"""
PARTS_LIMIT = 120


def case_classes(path: Path, root: Path = REPO_ROOT) -> dict:
    """The test classes of the Python file at path as PARTS_LOADER prints them, run with this
    Python, -I and -B from root within PARTS_LIMIT seconds: each name mapped to the number of
    its class. A ValueError when that run does not exit 0 or prints another line, a
    subprocess.TimeoutExpired when it does not end in time. The file is loaded, not run as
    the main module, so a class that it makes only as the main module is not seen. With -B
    the imports of that run write no bytecode below a __pycache__ folder, unless the file
    sets sys.dont_write_bytecode back or starts a Python of its own."""
    done = subprocess.run([sys.executable, "-I", "-B", "-c", PARTS_LOADER, str(path)], cwd=root,
                          stdin=subprocess.DEVNULL, capture_output=True, timeout=PARTS_LIMIT)
    if done.returncode != 0:
        raise ValueError(f"loading it exits {done.returncode}: "
                         f"{' '.join(done.stderr.decode('utf-8', 'replace').split())[-300:]}")
    found = {}
    for line in done.stdout.decode("utf-8").split("\n")[:-1]:
        name, number = line.split("\t")
        found[name] = int(number)
    return found


def part_runs(lines: list) -> dict:
    """For each word tools/test-<name>.py that is the first such word of a command line: those
    command lines, each as the line, its words before that word and its words after it. The
    word AUDIT_GUARD is passed over when the next word is such a word too."""
    runs = {}
    for line in lines:
        parts = line.split()
        for index, word in enumerate(parts):
            if word.startswith("tools/test-") and word.endswith(".py"):
                after = parts[index + 1] if index + 1 < len(parts) else ""
                if word == AUDIT_GUARD and after.startswith("tools/test-") and after.endswith(".py"):
                    continue
                runs.setdefault(word, []).append((line, parts[:index], parts[index + 1:]))
                break
    return runs


def part_failures(lines: list, root: Path = REPO_ROOT, whole_and_part: dict = WHOLE_AND_PART) -> list:
    """A failure for each way in which the command lines break the rule of the parts. A file of
    part_runs that none of its command lines follows with a further word is not read. Of any
    other, each command line must be python3 -I, the file and the further words with 1 blank
    between them, and each further word must be a name of case_classes. A file of
    whole_and_part must have exactly the 2 command lines that its entry gives, the whole file
    and its named classes. Any other such file runs in parts: no command line may run it whole,
    and every class of case_classes must be named exactly once over all of its command lines,
    under any of its names. A file that binds load_tests to anything but None, by a def, an
    assignment or an import, is refused as one whose classes cannot be read, since unittest
    calls load_tests for the whole file alone, where it can leave a class out; a file that
    binds it to None, which unittest does not call, passes, and a load_tests that the file
    binds only as the main module is not seen, as case_classes says of such a class.
    unittest runs every test of a class named on its command line, those
    that it inherits from another class of the file included, as it does for the whole file;
    a class that the file binds to 2 names runs once so, and twice in the whole file. A test
    that 2 named classes inherit from 1 class that is no test class runs in each, and this
    rule gives no failure for it."""
    failures = []
    for name, runs in sorted(part_runs(lines).items()):
        if all(not words for _, _, words in runs):
            continue
        for line, before, words in runs:
            if line != " ".join(["python3", "-I", name] + words):
                failures.append(f"{name}: the run line {line!r} is not python3 -I, the file and class names "
                                "with 1 blank between them")
        try:
            classes = case_classes(root / name, root)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            failures.append(f"{name}: its test classes cannot be read: {type(error).__name__}: {error}")
            continue
        named = [word for _, _, words in runs for word in words]
        for word in sorted(set(named) - set(classes)):
            failures.append(f"{name}: the run lines name {word}, which is no class with test cases that "
                            "unittest loads from the file")
        if name in whole_and_part:
            if sorted(words for _, _, words in runs) != sorted([[], list(whole_and_part[name])]):
                failures.append(f"{name}: its run lines are not the whole file and {whole_and_part[name]!r}")
            continue
        if any(not words for _, _, words in runs):
            failures.append(f"{name}: a run line of the whole file stands beside its parts")
        for number in sorted(set(classes.values())):
            names = sorted(word for word in classes if classes[word] == number)
            count = sum(named.count(word) for word in names)
            if count != 1:
                failures.append(f"{name}: the class {' or '.join(names)} is named {count} times in its run "
                                "lines, not once" + ("" if count else ", so not all of its cases would run"))
    return failures


# 3 test files for the planted faults of parts_cases. The first: 3 test classes, 1 of them through
# another, and 1 class that is no test class. The second: 4 test classes whose bases are an
# aliased module, an imported name, an assigned name and IsolatedAsyncioTestCase, and a second
# name for the first of them. The third: the first with a load_tests that returns its tests.
PARTS_FILE = ("import unittest\nfrom unittest import TestCase\n\n\nclass Helper:\n    pass\n\n\n"
              "class First(unittest.TestCase):\n    def test_a(self):\n        pass\n\n\n"
              "class Second(First):\n    def test_b(self):\n        pass\n\n\n"
              "class Third(TestCase):\n    def test_c(self):\n        pass\n")
PARTS_BASES = ("import unittest as u\nfrom unittest import IsolatedAsyncioTestCase, TestCase as Base\n\n"
               "Assigned = u.TestCase\n\n\n"
               "class ViaAlias(u.TestCase):\n    def test_a(self):\n        pass\n\n\n"
               "class ViaImport(Base):\n    def test_b(self):\n        pass\n\n\n"
               "class ViaAssigned(Assigned):\n    def test_c(self):\n        pass\n\n\n"
               "class Async(IsolatedAsyncioTestCase):\n    async def test_d(self):\n        pass\n\n\n"
               "Bound = ViaAlias\n")
PARTS_LOADS = PARTS_FILE + "\n\ndef load_tests(loader, tests, pattern):\n    return tests\n"
PARTS_RUN = "python3 -I tools/test-parts.py"
BASES_RUN = "python3 -I tools/test-bases.py"
LOADS_RUN = "python3 -I tools/test-loads.py"
NO_CLASS = "which is no class with test cases"
NOT_PLAIN = "is not python3 -I, the file and class names with 1 blank between them"
# Each planted set: a label, the command lines, and the words of its failures, 1 text for each
# failure that it must give and no other; an entry with no words is sound.
PARTS_FAULTS = (
    ("every class once, over 2 run lines", (PARTS_RUN + " First Third", PARTS_RUN + " Second"), ()),
    ("a class named twice on 1 run line", (PARTS_RUN + " First First Second Third",),
     ("the class First is named 2 times",)),
    ("a class named in 2 parts", (PARTS_RUN + " First Second", PARTS_RUN + " Second Third"),
     ("the class Second is named 2 times",)),
    ("a class in no part", (PARTS_RUN + " First", PARTS_RUN + " Third"),
     ("the class Second is named 0 times",)),
    ("a word that is no class of the file", (PARTS_RUN + " First Second Third Fourth",),
     ("name Fourth, " + NO_CLASS,)),
    ("a class that is no test class", (PARTS_RUN + " First Second Third Helper",),
     ("name Helper, " + NO_CLASS,)),
    ("the whole file beside its parts", (PARTS_RUN, PARTS_RUN + " First Second Third"),
     ("a run line of the whole file stands beside its parts",)),
    ("a file that is missing", ("python3 -I tools/test-absent.py First",), ("its test classes cannot be read",)),
    ("a test method in place of its class", (PARTS_RUN + " First.test_a Second Third",),
     ("name First.test_a, " + NO_CLASS, "the class First is named 0 times")),
    ("a run line without -I", ("python3 tools/test-parts.py Third", PARTS_RUN + " First Second"),
     ("'python3 tools/test-parts.py Third' " + NOT_PLAIN,)),
    ("a run line with a further option before the file",
     ("python3 -I -B tools/test-parts.py Third", PARTS_RUN + " First Second"),
     ("'python3 -I -B tools/test-parts.py Third' " + NOT_PLAIN,)),
    ("a run line with an option after the file", (PARTS_RUN + " -v First Second Third",),
     ("name -v, " + NO_CLASS,)),
    ("a run line with 2 blanks", ("python3 -I  tools/test-parts.py Third", PARTS_RUN + " First Second"),
     ("'python3 -I  tools/test-parts.py Third' " + NOT_PLAIN,)),
    ("every class of the second file once", (BASES_RUN + " ViaAlias ViaImport", BASES_RUN + " ViaAssigned Async"),
     ()),
    ("a class in no part whose base is an aliased module", (BASES_RUN + " ViaImport ViaAssigned Async",),
     ("the class Bound or ViaAlias is named 0 times",)),
    ("a class in no part whose base is an imported name", (BASES_RUN + " ViaAlias ViaAssigned Async",),
     ("the class ViaImport is named 0 times",)),
    ("a class in no part whose base is an assigned name", (BASES_RUN + " ViaAlias ViaImport Async",),
     ("the class ViaAssigned is named 0 times",)),
    ("a class in no part that is an IsolatedAsyncioTestCase", (BASES_RUN + " ViaAlias ViaImport ViaAssigned",),
     ("the class Async is named 0 times",)),
    ("a class named under 2 of its names", (BASES_RUN + " ViaAlias ViaImport ViaAssigned Async Bound",),
     ("the class Bound or ViaAlias is named 2 times",)),
    ("a file that defines load_tests, every class once", (LOADS_RUN + " First Second Third",),
     ("its test classes cannot be read: ValueError: loading it exits 1: the file binds load_tests",)),
)
# The same for a file that runs whole and in part, with PARTS_WHOLE in place of WHOLE_AND_PART.
PARTS_WHOLE = {"tools/test-parts.py": ("First",)}
NOT_WHOLE = "its run lines are not the whole file and ('First',)"
PARTS_WHOLE_FAULTS = (
    ("the whole file and its named class", (PARTS_RUN, PARTS_RUN + " First"), ()),
    ("the whole file and another class", (PARTS_RUN, PARTS_RUN + " Third"), (NOT_WHOLE,)),
    ("the named class without the whole file", (PARTS_RUN + " First",), (NOT_WHOLE,)),
)


def parts_cases(failures: list, lines: list) -> int:
    """The parts cases. The command lines of the committed script must pass part_failures
    against the committed test files, and at least 1 of those files must run in parts, so the
    check is not empty. In a temporary tree that holds PARTS_FILE, PARTS_BASES and PARTS_LOADS,
    each entry of PARTS_FAULTS and, with PARTS_WHOLE, of PARTS_WHOLE_FAULTS must give as many
    failures as it has words, each word in exactly 1 failure and each failure with exactly 1
    of the words. The count of the cases, 1 for the committed script and 1 for each entry."""
    failures.extend(part_failures(lines))
    in_parts = sorted(name for name, runs in part_runs(lines).items()
                      if name not in WHOLE_AND_PART and any(words for _, _, words in runs))
    if not in_parts:
        failures.append("parts: no test file of tools/run_all_checks.sh runs in parts, so the committed "
                        "script does not exercise part_failures")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "tools").mkdir()
        (root / "tools" / "test-parts.py").write_text(PARTS_FILE, encoding="utf-8")
        (root / "tools" / "test-bases.py").write_text(PARTS_BASES, encoding="utf-8")
        (root / "tools" / "test-loads.py").write_text(PARTS_LOADS, encoding="utf-8")
        for faults, whole in ((PARTS_FAULTS, WHOLE_AND_PART), (PARTS_WHOLE_FAULTS, PARTS_WHOLE)):
            for label, planted, wants in faults:
                found = part_failures(list(planted), root, whole)
                if (len(found) != len(wants)
                        or any(sum(want in failure for failure in found) != 1 for want in wants)
                        or any(sum(want in failure for want in wants) != 1 for failure in found)):
                    failures.append(f"parts, {label}: the failures {found!r} are not 1 for each of {wants!r}")
    return 1 + len(PARTS_FAULTS) + len(PARTS_WHOLE_FAULTS)


def coverage(failures: list) -> tuple:
    steps, count = workflow_steps(failures)
    held = (("tools/plugin-manifests.sh", script_lines(MANIFESTS)), ("tools/run_all_checks.sh", script_lines()))
    lines = held[0][1] + held[1][1]
    home = {line: " and ".join(name for name, own in held if line in own) for line in lines}
    mirrored = set(lines)
    for line in sorted({l for l in lines if lines.count(l) > 1}):
        failures.append(f"the command line {line!r} stands {lines.count(line)} times in {home[line]}")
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
            failures.append(f"the command line {line!r} of {home[line]} is no run text of a selected workflow")
    return count, len(steps), lines, len(held[0][1])


def header_text(text: str) -> str:
    """The header of the script text: its comment lines after the first line and before the first
    line that is no comment, each without its number sign, with every run of white space made 1
    space, so words that the header wraps over 2 lines are found."""
    header = []
    for line in text.split("\n")[1:]:
        if not line.startswith("#"):
            break
        header.append(line[1:])
    return " ".join(" ".join(header).split())


def header_failures(header: str) -> list:
    """A failure for each entry of EXCEPTIONS whose header words header does not hold."""
    return [f"the header of tools/run_all_checks.sh lacks the words {words!r}, with which it names the "
            f"exception for {key[0]} {key[1][:40]!r}"
            for key, (_, _, words) in EXCEPTIONS.items() if words not in header]


def header_cases(failures: list) -> int:
    """The header cases. The header of the committed script must hold the header words of every
    entry of EXCEPTIONS, and that header without each of those words in turn must fail, naming the
    words; the count of cases."""
    header = header_text(SCRIPT.read_bytes().decode("utf-8"))
    failures += header_failures(header)
    each = sorted({words for _, _, words in EXCEPTIONS.values()})
    for words in each:
        if not any(repr(words) in failure for failure in header_failures(header.replace(words, ""))):
            failures.append(f"header, without the words {words!r}: header_failures does not name them")
    return 1 + len(each)


def install_problems(run: str) -> list:
    """The ways in which the install step run text breaks INSTALL_GUARDS, a line being the text
    between line feeds: a guard whose lines it does not hold together exactly once, a guard that
    comes before the guard it must follow, and a line that no guard holds."""
    lines, problems, at, held = run.split("\n"), [], -1, set()
    for label, block in INSTALL_GUARDS:
        starts = [i for i in range(len(lines)) if tuple(lines[i:i + len(block)]) == block]
        if len(starts) != 1:
            problems.append(f"the install step holds {label} {len(starts)} times, not once")
            continue
        if starts[0] <= at:
            problems.append(f"the install step holds {label} before the check it must follow")
        at = max(at, starts[0] + len(block) - 1)
        held.update(range(starts[0], starts[0] + len(block)))
    for index, line in enumerate(lines):
        if index not in held:
            problems.append(f"the install step holds the line {line!r}, which no guard holds")
    return problems


def install_cases(failures: list) -> int:
    """Check INSTALL_RUN against INSTALL_GUARDS, and that install_problems refuses each run text of
    install_variants; the count of cases."""
    failures += install_problems(INSTALL_RUN)
    variants = install_variants()
    for label, run in variants:
        if run == INSTALL_RUN or not install_problems(run):
            failures.append(f"an install step with {label}: install_problems finds nothing wrong with it")
    return 1 + len(variants)


PY_STUB = '''import os, stat, sys, time
NAME = {name!r}
def pipe(fd):
    try:
        return stat.S_ISFIFO(os.fstat(fd).st_mode)
    except OSError:
        return False
if NAME in os.environ.get("RUN_ALL_CHECKS_LINGER", "").split():
    if os.fork() == 0:
        time.sleep(4)
        with open(os.path.join(os.environ["RUN_ALL_CHECKS_LINGER_DIR"], "survived"), "w") as mark:
            mark.write("a child outlived its job's reap\\n")
        os._exit(0)
with open(os.environ["RUN_ALL_CHECKS_LOG"], "a") as log:
    log.write("%s|%s|%d%d\\n" % (NAME, " ".join(sys.argv[1:]), pipe(1), pipe(2)))
sys.stdout.write("the one output line of %s %s\\n" % (NAME, " ".join(sys.argv[1:])))
sys.stdout.flush()
if NAME in os.environ.get("RUN_ALL_CHECKS_PAD", "").split():
    sys.stdout.write("p" * 2097152 + "\\n")
    sys.stdout.flush()
if NAME in os.environ.get("RUN_ALL_CHECKS_BAD_CMD", "").split():
    tmp = os.environ["TMPDIR"]
    index = os.path.basename(tmp).split(".", 1)[1]
    with open(os.path.join(os.path.dirname(tmp), "cmd." + index), "a") as receipt:
        receipt.write("a second receipt line\\n")
if NAME in os.environ.get("RUN_ALL_CHECKS_GONE_CMD", "").split():
    tmp = os.environ["TMPDIR"]
    index = os.path.basename(tmp).split(".", 1)[1]
    os.unlink(os.path.join(os.path.dirname(tmp), "cmd." + index))
if NAME in os.environ.get("RUN_ALL_CHECKS_BAD_RECEIPT", "").split():
    tmp = os.environ["TMPDIR"]
    index = os.path.basename(tmp).split(".", 1)[1]
    value = os.environ.get("RUN_ALL_CHECKS_BAD_RECEIPT_VALUE", "junk")
    value = value.replace("\\\\n", "\\n").replace("\\\\0", "\\0")
    if not os.environ.get("RUN_ALL_CHECKS_BAD_RECEIPT_RAW", ""):
        value += "\\n"
    with open(os.path.join(os.path.dirname(tmp), "status." + index), "w") as receipt:
        receipt.write(value)
    os.killpg(0, 9)
if NAME in os.environ.get("RUN_ALL_CHECKS_KILL", "").split():
    sys.stdout.write("partial output before the kill\\n")
    sys.stdout.flush()
    os.killpg(0, 9)
if NAME in os.environ.get("RUN_ALL_CHECKS_STOP", "").split():
    os.killpg(0, 19)
if NAME in os.environ.get("RUN_ALL_CHECKS_READONLY", "").split():
    keep = os.path.join(os.environ["TMPDIR"], "keep")
    os.mkdir(keep)
    with open(os.path.join(keep, "file"), "w") as held:
        held.write("kept\\n")
    os.chmod(keep, 0o500)
if NAME in os.environ.get("RUN_ALL_CHECKS_DIR_OUT", "").split():
    tmp = os.environ["TMPDIR"]
    index = os.path.basename(tmp).split(".", 1)[1]
    out = os.path.join(os.path.dirname(tmp), "out." + index)
    os.unlink(out)
    os.mkdir(out)
if NAME in os.environ.get("RUN_ALL_CHECKS_GONE_OUT", "").split():
    tmp = os.environ["TMPDIR"]
    index = os.path.basename(tmp).split(".", 1)[1]
    os.unlink(os.path.join(os.path.dirname(tmp), "out." + index))
if NAME in os.environ.get("RUN_ALL_CHECKS_SYMLINK_OUT", "").split():
    tmp = os.environ["TMPDIR"]
    index = os.path.basename(tmp).split(".", 1)[1]
    out = os.path.join(os.path.dirname(tmp), "out." + index)
    os.replace(out, out + ".target")
    os.symlink(out + ".target", out)
if NAME in os.environ.get("RUN_ALL_CHECKS_SYMLINK_OUT_OUTSIDE", "").split():
    tmp = os.environ["TMPDIR"]
    index = os.path.basename(tmp).split(".", 1)[1]
    out = os.path.join(os.path.dirname(tmp), "out." + index)
    target = os.path.join(os.path.dirname(os.environ["RUN_ALL_CHECKS_LOG"]), "out-target." + index)
    os.replace(out, target)
    os.symlink(target, out)
if NAME in os.environ.get("RUN_ALL_CHECKS_DANGLING_OUT", "").split():
    tmp = os.environ["TMPDIR"]
    index = os.path.basename(tmp).split(".", 1)[1]
    out = os.path.join(os.path.dirname(tmp), "out." + index)
    os.unlink(out)
    os.symlink(out + ".names-nothing", out)
if NAME in os.environ.get("RUN_ALL_CHECKS_FIFO_OUT", "").split():
    tmp = os.environ["TMPDIR"]
    index = os.path.basename(tmp).split(".", 1)[1]
    out = os.path.join(os.path.dirname(tmp), "out." + index)
    os.unlink(out)
    os.mkfifo(out)
if NAME in os.environ.get("RUN_ALL_CHECKS_OTHER_CMD", "").split():
    tmp = os.environ["TMPDIR"]
    index = os.path.basename(tmp).split(".", 1)[1]
    path = os.path.join(os.path.dirname(tmp), "cmd." + index)
    with open(path + ".other", "w") as receipt:
        receipt.write("another command\\n")
    os.replace(path + ".other", path)
if NAME in os.environ.get("RUN_ALL_CHECKS_DANGLING_STATUS", "").split():
    tmp = os.environ["TMPDIR"]
    index = os.path.basename(tmp).split(".", 1)[1]
    os.symlink("status-target-that-names-nothing", os.path.join(os.path.dirname(tmp), "status." + index))
    os.killpg(0, 9)
if NAME in os.environ.get("RUN_ALL_CHECKS_SYMLINK_STATUS", "").split():
    tmp = os.environ["TMPDIR"]
    index = os.path.basename(tmp).split(".", 1)[1]
    target = os.path.join(os.path.dirname(os.environ["RUN_ALL_CHECKS_LOG"]), "status-target." + index)
    with open(target, "w") as held:
        held.write("0\\n")
    os.symlink(target, os.path.join(os.path.dirname(tmp), "status." + index))
    os.killpg(0, 9)
if NAME in os.environ.get("RUN_ALL_CHECKS_SYMLINK_CMD", "").split():
    tmp = os.environ["TMPDIR"]
    index = os.path.basename(tmp).split(".", 1)[1]
    path = os.path.join(os.path.dirname(tmp), "cmd." + index)
    with open(path) as receipt:
        held = receipt.read()
    with open(path + ".target", "w") as copy:
        copy.write(held)
    os.unlink(path)
    os.symlink(path + ".target", path)
if NAME in os.environ.get("RUN_ALL_CHECKS_SLEEP", "").split():
    time.sleep(6)
codes = dict(item.split("=", 1) for item in os.environ.get("RUN_ALL_CHECKS_CODES", "").split())
sys.exit(int(codes.get(NAME, "0")))
'''
SH_STUB = '''#!/usr/bin/env bash
out=0; err=0
[ -p /dev/stdout ] && out=1
[ -p /dev/stderr ] && err=1
printf '%s|%s|%s%s\\n' {name} "$*" "$out" "$err" >> "$RUN_ALL_CHECKS_LOG"
printf 'the one output line of %s %s\\n' {name} "$*"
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
case "${3:-}" in
  */skills) [ -f "$3/cleanlanguage/SKILL.md" ] || printf 'claude|a staged folder without the skill|00\\n' >> "$RUN_ALL_CHECKS_LOG" ;;
esac
if [ "${1:-}" = plugin ] && [ -n "${CLAUDE_STUB_FAIL:-}" ]; then
  case "${3:-}" in $CLAUDE_STUB_FAIL) exit 1 ;; esac
fi
exit 0
'''
# The stub of the script of a serial_class command in the serial case, run either through python3
# -I or directly through its shebang. SERIAL holds the arguments of each serial_class command of
# that script: run with such arguments, it takes a nonblocking exclusive flock on the 1 shared lock
# file of RUN_ALL_CHECKS_SERIAL_DIR and holds it until it exits; every run sleeps so that it has
# width, 0.3 seconds or the seconds of RUN_ALL_CHECKS_SERIAL_HOLD. The kernel grants the lock to
# at most 1 holder, so of 2 such runs that overlap the later
# acquire always fails at once, and that stub records the overlap; no window remains between a
# listing and a marker removal, as the lock is released only when the process exits. After its
# call the stub records the lock that it took, only once flock has returned, or the overlap. A
# run with other arguments takes no lock and records neither: a run line outside serial_class
# that starts the script of a serial_class command may overlap that command.
SERIAL_STUB = '''#!/usr/bin/env python3
import fcntl, os, stat, sys, time
NAME = {name!r}
SERIAL = {serial!r}
def pipe(fd):
    try:
        return stat.S_ISFIFO(os.fstat(fd).st_mode)
    except OSError:
        return False
lock = open(os.path.join(os.environ["RUN_ALL_CHECKS_SERIAL_DIR"], "lock"), "a")
state = ""
if sys.argv[1:] in SERIAL:
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        state = "serial-lock|%s took the serial lock|00\\n"
    except OSError:
        state = "serial-overlap|%s found the serial lock held|00\\n"
with open(os.environ["RUN_ALL_CHECKS_LOG"], "a") as log:
    log.write("%s|%s|%d%d\\n" % (NAME, " ".join(sys.argv[1:]), pipe(1), pipe(2)))
    if state:
        log.write(state % NAME)
time.sleep(float(os.environ.get("RUN_ALL_CHECKS_SERIAL_HOLD", "0.3")))
sys.exit(0)
'''
# The validations of plugin_manifests, each a label and the pattern of its folder argument that
# CLAUDE_STUB_FAIL gives the stub claude, so that exactly that validation exits 1.
VALIDATIONS = (("the repository root", "."), ("./cleanlanguage", "./cleanlanguage"),
               ("the staged skills folder", "*/skills"))


def stub_name(line: str):
    """The tools/ script a command line runs and its arguments, or None for MANIFESTS_RUN, whose
    script is copied and not stubbed, and for the claude lines."""
    if line == MANIFESTS_RUN:
        return None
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
        if line == MANIFESTS_RUN:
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
                        "between line feeds as the sed of tools/plugin-manifests.sh reads it, not 1, so the "
                        "behaviour cases cannot run")
        return None
    return data, pins[0]


def make_tree(tmp: Path, lines: list, claude: bool, pin_bytes: bytes) -> dict:
    (tmp / "tools").mkdir()
    (tmp / ".github" / "workflows").mkdir(parents=True)
    (tmp / "cleanlanguage" / "skills" / "cleanlanguage").mkdir(parents=True)
    (tmp / "cleanlanguage" / "skills" / "cleanlanguage" / "SKILL.md").write_text("stub\n", encoding="utf-8")
    shutil.copy2(SCRIPT, tmp / "tools" / "run_all_checks.sh")
    shutil.copy2(MANIFESTS, tmp / "tools" / "plugin-manifests.sh")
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


def hung_evidence(pid: int) -> str:
    """The process state of the hung script at pid, its State line of /proc/<pid>/status and its
    wchan, each read at the timeout, before the version read and before wait_bounded's kill, so a
    slow version read cannot turn the captured state into a later one, and the bash version the
    script ran under, for a timeout's failure text, so an intermittent timeout leaves in the log
    what a rerun may not show again. The version is read from the resolved bash that make_tree
    links onto each case's PATH, with stdin on /dev/null so it cannot wait on this test's stdin;
    one that exits nonzero is named with its exit status and one that a signal ends is named with
    that signal; a read that fails with an Exception is named in its place, so no Exception
    escapes and the text adds to an already failing case alone, changing no case's outcome. A
    BaseException that is no Exception, such as KeyboardInterrupt, is not caught: it propagates
    to the caller, after a bash started here and not yet reaped has had its process group killed,
    its pipe closed and its reap bounded by 10 seconds, and wait_bounded then kills the hung
    script's group and reaps it before the exception propagates, unless its kill fails with an
    error other than ProcessLookupError or the reap itself raises: a failed kill skips the
    reap, with no unbounded wait for a script that was never killed, and either path leaves
    the script unreaped."""
    try:
        lines = Path(f"/proc/{pid}/status").read_text(encoding="utf-8", errors="replace").split("\n")
        state = next((" ".join(line.split()) for line in lines if line.startswith("State:")),
                     "status line holds no State:")
    except Exception as error:
        state = f"State: could not be read ({type(error).__name__}: {error})"
    try:
        wchan = Path(f"/proc/{pid}/wchan").read_text(encoding="utf-8", errors="replace").strip() or "0"
    except Exception as error:
        wchan = f"could not be read ({type(error).__name__}: {error})"
    try:
        proc = subprocess.Popen([os.path.realpath(shutil.which("bash")), "--version"],
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, encoding="utf-8", errors="replace",
                                start_new_session=True)
        try:
            out = proc.communicate(timeout=10)[0]
        except BaseException as read_error:
            # Any exception out of the read, a timeout or another such as a MemoryError, kills,
            # closes and reaps here. Bound this read by communicate's 10 seconds plus the reap's
            # 10, 20 in the worst case. Only a bash that communicate has not already reaped is
            # killed: a reaped pid may name a reused process group, whose kill could reach an
            # unrelated process or raise a ProcessLookupError that would displace the read's
            # exception. The bash leads its own session, so killing its group also reaches a
            # process it started that stayed in that group, and the close and the reap always
            # run, each with its exception caught, so an exception from one step never skips a
            # later one. An interrupt or exit, a BaseException that is no Exception, out of the
            # read, the kill, the close or the reap is re-raised after this cleanup, even when
            # another step raises an Exception, never turned into the reap-timeout RuntimeError.
            # With no interrupt pending, a kill that raises is kept and named after the reap,
            # together with the read's exception, which stays named, even when the close or the
            # reap also raises an Exception, on every path but one: a reap that times out is
            # named by the reap-timeout RuntimeError instead, together with the failed kill.
            # With no interrupt, no failed kill and no reap timeout, an Exception out of the
            # reap, or else one out of the close, is named in the read's place. Residuals remain,
            # for example a group member that SIGKILL cannot end within the reap bound, such as
            # one in an uninterruptible sleep: when that member is the bash, the bash is left
            # unreaped and named below as unreaped, in place of the exception out of the read;
            # any other such member outlives this read, which reaps the bash alone.
            kill_error = None
            if proc.returncode is None:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except BaseException as error:
                    kill_error = error
            close_error = None
            try:
                proc.stdout.close()
            except BaseException as error:
                close_error = error
            reap_error = None
            try:
                proc.wait(timeout=10)
            except BaseException as error:
                reap_error = error
            interrupt = next((error for error in (read_error, kill_error, close_error, reap_error)
                              if error is not None and not isinstance(error, Exception)), None)
            if interrupt is not None:
                raise interrupt
            if isinstance(reap_error, subprocess.TimeoutExpired):
                if kill_error is None:
                    raise RuntimeError("the bash was killed but stayed unreaped after 10 more "
                                       "seconds") from None
                raise RuntimeError("the kill of the bash's process group failed "
                                   f"({type(kill_error).__name__}: {kill_error}) and the bash "
                                   "stayed unreaped after 10 more seconds") from None
            if kill_error is not None:
                raise RuntimeError("the kill of the bash's process group failed "
                                   f"({type(kill_error).__name__}: {kill_error}) after the read "
                                   f"raised {type(read_error).__name__}: {read_error}") from None
            if reap_error is not None:
                raise reap_error
            if close_error is not None:
                raise close_error
            raise
        if proc.returncode < 0:
            version = f"a bash whose --version was killed by signal {-proc.returncode}"
        elif proc.returncode != 0:
            version = f"a bash whose --version exited {proc.returncode}"
        else:
            first = out.split("\n", 1)[0]
            version = first if first else "a bash whose --version printed nothing"
    except Exception as error:
        version = f"a bash whose --version could not be read ({type(error).__name__}: {error})"
    return f"the script ran under {version}; before the kill the hung script's {state}, wchan {wchan}"


def wait_bounded(child, timeout: int, failures: list, what: str):
    """child's exit status, or None when it does not exit within timeout seconds: the timeout is
    then appended to failures as that case's named failure, not raised as an error that would end
    this test with the later cases unrun, together with hung_evidence read before the kill, and
    the whole process group that child leads through start_new_session is killed with KILL, so a
    blocked process, such as a cat whose open of a FIFO never returns, does not outlive the case.
    The kill and the reap run even when the evidence read raises, such as a KeyboardInterrupt
    that hung_evidence re-raises, so the group is still killed and child reaped before the
    exception propagates. The reap runs only after a kill that succeeded or found no process
    group: a kill that fails with any other error leaves child unreaped, since a child the kill
    did not end may never exit, so a wait for it, which has no bound, could block this test
    indefinitely; on every path, a failed kill skips that unbounded wait.
    What propagates: when the evidence read returned, an error out of the kill or the reap
    propagates as itself. When the evidence read raised, its exception is re-raised bare after
    the kill and the reap, so the __context__, __cause__ and __suppress_context__ it arrived
    with stay untouched, and a kill or reap error joins in without displacing it: an interrupt
    out of the kill or the reap, a BaseException that is no Exception, propagates itself, the
    read's exception its __context__; an Exception out of the kill or the reap propagates with
    the read's Exception as its __context__, or, when the read raised an interrupt, is named,
    with its type and text, in a note that add_note adds to that interrupt, and the interrupt
    propagates in its place, never raised from that Exception, so no cause is assigned, no
    context is suppressed and no cause cycle is formed, and the rendered traceback shows the
    note, the interrupt and every exception in its own chain. So on every path no exception
    already raised is dropped: each one propagates, sits in the propagating exception's
    __context__ or __cause__, or is named in its note, and an interrupt is never demoted below
    an Exception.
    The group still runs while hung_evidence reads, so a member may exit or act between the read
    and the kill and change the evidence text of a case that has already failed, never its
    outcome; stopping the group first would replace the very State and wchan being read with the
    stop's own."""
    try:
        return child.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            evidence = hung_evidence(child.pid)
        except BaseException as read_error:
            try:
                try:
                    os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                child.wait()
            except Exception as cleanup_error:
                if isinstance(read_error, Exception):
                    raise
                read_error.add_note("the kill or reap of the hung script's group also raised "
                                    f"{type(cleanup_error).__name__}: {cleanup_error}")
            raise
        try:
            os.killpg(child.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        code = child.wait()
        failures.append(f"{what}: the script did not exit within {timeout} seconds, so its process group was "
                        f"killed, after which it exited {code}; {evidence}")
        return None


def run_case(lines: list, pinned: tuple, failures: list, codes: str = "", version=None, claude: bool = True,
             cdpath: bool = False, fail: str = "", jobs="1", kill: str = "", remove: str = "",
             bad_receipt: str = "", bad_receipt_value: str = "junk", bad_receipt_raw: bool = False,
             serial=(), full_stdout: bool = False,
             stop: str = "", readonly: str = "", dir_out: str = "", gone_out: str = "", tmpdir=None,
             in_tree: bool = False, in_scratch: bool = False, close_stdout_after: str = "",
             bad_cmd: str = "", gone_cmd: str = "", pad: str = "", linger: str = "",
             tmpdir_kind: str = "", dash_zero: bool = False, script_sub=None,
             symlink_out: str = "", symlink_out_outside: str = "", dangling_out: str = "",
             fifo_out: str = "", dangling_status: str = "", symlink_status: str = "",
             symlink_cmd: str = "", other_cmd: str = "", term_mid_run: str = "",
             timeout: int = 300):
    """Run the script in a stub tree: (exit status, log lines, script output). jobs sets
    RUN_ALL_CHECKS_JOBS in the child environment; None leaves it unset, so the script computes its
    default job count. The script runs in a session of its own, so a stub that kills or stops its
    process group cannot reach this test, and its TMPDIR is a folder beside the tree, which the
    script accepts, since it refuses one inside the repository; tmpdir, when not None, replaces that
    folder with the given text, such as . or the empty text, in_tree starts the script from the
    tree itself, so a relative tmpdir resolves inside the repository, and in_scratch starts the
    script from the folder beside the tree, so a relative tmpdir resolves outside it. With cdpath,
    the script is started by a relative path from the tree, with CDPATH naming another folder that
    holds a tools folder, where a cd that consulted CDPATH would land. With fail, the validation of the stub
    claude whose folder argument matches that pattern exits 1. With kill, the stub of that name
    writes a line of partial output and kills its own process group after recording its call. With
    remove, the stub file of that name is deleted before the run. With bad_receipt, the stub of
    that name writes bad_receipt_value as a malformed status receipt for its own command and kills
    its own process group, with a line feed appended unless bad_receipt_raw is true, so a raw
    value can end in an unterminated line. With stop, the stub of that name stops its own process group after
    recording its call, so once the other jobs have ended the pool holds a job that is neither
    running nor ended. With readonly, the stub of that name
    leaves a read-only folder holding a file in its private TMPDIR. With dir_out, the stub of that
    name replaces its own captured-output file with a folder, which cat cannot read back. With
    gone_out, the stub of that name deletes its own captured-output file and exits 0, so a status
    is recorded but the output file is gone at replay. With symlink_out or symlink_out_outside,
    the stub of that name moves its own captured-output file to a regular file inside or outside
    the work folder and leaves a symlink to it in its place; with dangling_out or fifo_out, the
    stub of that name replaces that file with a symlink naming no entry or a FIFO; with
    dangling_status, the stub of that name writes a symlink
    naming no entry as its own status receipt and kills its own process group; with symlink_status,
    the stub of that name writes 0 to a regular file outside the work folder, symlinks its own
    status receipt to it and kills its own process group; with symlink_cmd, the stub of that name
    replaces the command receipt of its own command with a symlink to a regular file inside the
    work folder holding that same line; with other_cmd, the
    stub of that name replaces the command receipt of its own command with a line naming another
    command. With term_mid_run, the stub of that name sleeps 6 seconds after recording its call,
    and this test sends the script TERM as soon as that call is recorded, so the signal lands while
    the pool still runs; a script that exits before recording that call gets no signal, which is
    that case's named failure, not a wait until the time bound. timeout bounds each wait for the
    script's exit in seconds: a script that does not exit in time has the process group it leads
    killed and the timeout is that case's named failure, so a blocked child in that group, as the
    replay's cat on the open of a FIFO, does not outlive the case and the later cases still run,
    while a pool job, which set -m starts in a process group of its own, is outside that kill and
    ends on its own. The bound covers the waits alone: with term_mid_run the poll loop and the
    wait after it each take up to timeout seconds, and with close_stdout_after the read of the
    script's standard output before the wait has no bound of its own and ends only at the matched
    line or when every holder of that pipe has exited. With
    bad_cmd, the stub of that name appends
    a second line to the command receipt of its own command; with gone_cmd, the stub of that name
    deletes that receipt. With pad, the stub of that name writes a padding line of 2 MiB after its
    unique output line, more than any Linux pipe buffer holds. With linger, the stub of that name
    forks a child inside its job's process group, before recording its call, that sleeps 4 seconds
    and then writes a marker file; after the run this case waits past that sleep and fails when
    the marker appeared, since the reap of that job, or cleanup on a run this test signals, must
    have killed the child. serial
    lists command lines whose stubs become serial probe stubs: run with the arguments of a listed
    line of that stub, a probe holds an exclusive nonblocking flock and records it after its call, or
    records an acquire that the kernel refuses as an overlapping run. A probe is a Python file,
    which a listed line that starts
    through bash cannot run. With
    full_stdout, the script's standard output is /dev/full, so its every write to it fails. With
    close_stdout_after, the script's standard output is a pipe that this test stops reading, and
    closes, as soon as the read line is exactly that text, with SIGPIPE ignored at the script's
    start, so bash cannot trap PIPE and a write to that pipe after the matched
    line fails with an error instead of a signal; the caller pads the matched command's stub, so
    the script is still blocked on that command's captured output when the close lands, never past
    it, and the race on the pipe buffer is gone; what was read stands in for the captured output.
    tmpdir_kind of missing or file points TMPDIR at a path naming no entry or a regular file;
    newline points it at a folder beside the tree whose name is the tree's name plus a line feed,
    which only a resolution that keeps the trailing newline tells apart from the tree; dash sets
    TMPDIR=- with OLDPWD pointing into the tree and starts the script from a folder holding a
    subfolder named -, so the - must name that subfolder, never OLDPWD. With dash_zero, the script
    runs by a relative $0 that starts with a dash, from a copy in a folder of the tree named -x.
    With script_sub, a pair (old, new), the tree's copy of the script has the 1 occurrence of old
    replaced by new before the run. After every case, the
    folder that served as the script's TMPDIR must hold nothing, so a leaked work folder is a
    failure of that case: the scratch beside the tree and, with tmpdir_kind of newline or dash,
    also the newline or dash folder of that case, which is the folder the script actually used."""
    with tempfile.TemporaryDirectory() as name:
        base = Path(name)
        tmp = base / "tree"
        tmp.mkdir()
        scratch = base / "tmp"
        scratch.mkdir()
        env = make_tree(tmp, lines, claude, pinned[0])
        env["TMPDIR"] = str(scratch) if tmpdir is None else tmpdir
        linger_dir = base / "linger"
        checked_tmpdirs = [scratch]
        if tmpdir_kind == "missing":
            env["TMPDIR"] = str(base / "missing")
        elif tmpdir_kind == "file":
            (base / "tmp-file").write_text("not a folder\n", encoding="utf-8")
            env["TMPDIR"] = str(base / "tmp-file")
        elif tmpdir_kind == "newline":
            newline_dir = base / "tree\n"
            newline_dir.mkdir()
            env["TMPDIR"] = str(newline_dir)
            checked_tmpdirs.append(newline_dir)
        elif tmpdir_kind == "dash":
            dash_dir = base / "dashdir" / "-"
            dash_dir.mkdir(parents=True)
            env["TMPDIR"] = "-"
            env["OLDPWD"] = str(tmp)
            checked_tmpdirs.append(dash_dir)
        if script_sub:
            script_copy = tmp / "tools" / "run_all_checks.sh"
            text = script_copy.read_text(encoding="utf-8")
            if text.count(script_sub[0]) != 1:
                failures.append(f"a case's script edit matches {text.count(script_sub[0])} times, not once: "
                                f"{script_sub[0]!r}")
            script_copy.write_text(text.replace(script_sub[0], script_sub[1], 1), encoding="utf-8")
        if remove:
            (tmp / remove).unlink()
        if serial:
            serial_dir = base / "serial"
            serial_dir.mkdir()
            env["RUN_ALL_CHECKS_SERIAL_DIR"] = str(serial_dir)
            for line in serial:
                stub = tmp / stub_name(line)[0]
                held = [stub_name(l)[1] for l in serial if stub_name(l)[0] == stub_name(line)[0]]
                stub.write_text(SERIAL_STUB.format(name=stub_name(line)[0], serial=held), encoding="utf-8")
                stub.chmod(0o755)
        env["RUN_ALL_CHECKS_CODES"] = codes
        if jobs is not None:
            env["RUN_ALL_CHECKS_JOBS"] = str(jobs)
        env["RUN_ALL_CHECKS_KILL"] = kill
        env["RUN_ALL_CHECKS_BAD_RECEIPT"] = bad_receipt
        env["RUN_ALL_CHECKS_BAD_RECEIPT_VALUE"] = bad_receipt_value
        env["RUN_ALL_CHECKS_BAD_RECEIPT_RAW"] = "1" if bad_receipt_raw else ""
        env["RUN_ALL_CHECKS_STOP"] = stop
        env["RUN_ALL_CHECKS_READONLY"] = readonly
        env["RUN_ALL_CHECKS_DIR_OUT"] = dir_out
        env["RUN_ALL_CHECKS_GONE_OUT"] = gone_out
        env["RUN_ALL_CHECKS_BAD_CMD"] = bad_cmd
        env["RUN_ALL_CHECKS_GONE_CMD"] = gone_cmd
        env["RUN_ALL_CHECKS_SYMLINK_OUT"] = symlink_out
        env["RUN_ALL_CHECKS_SYMLINK_OUT_OUTSIDE"] = symlink_out_outside
        env["RUN_ALL_CHECKS_DANGLING_OUT"] = dangling_out
        env["RUN_ALL_CHECKS_FIFO_OUT"] = fifo_out
        env["RUN_ALL_CHECKS_DANGLING_STATUS"] = dangling_status
        env["RUN_ALL_CHECKS_SYMLINK_STATUS"] = symlink_status
        env["RUN_ALL_CHECKS_SYMLINK_CMD"] = symlink_cmd
        env["RUN_ALL_CHECKS_OTHER_CMD"] = other_cmd
        env["RUN_ALL_CHECKS_SLEEP"] = term_mid_run
        env["RUN_ALL_CHECKS_PAD"] = pad
        env["RUN_ALL_CHECKS_LINGER"] = linger
        if linger:
            linger_dir.mkdir()
            env["RUN_ALL_CHECKS_LINGER_DIR"] = str(linger_dir)
        env["CLAUDE_STUB_VERSION"] = version if version is not None else pinned[1]
        env["CLAUDE_STUB_FAIL"] = fail
        (tmp / "log").write_text("", encoding="utf-8")
        argv, cwd = ["bash", str(tmp / "tools" / "run_all_checks.sh")], "/"
        if cdpath:
            (tmp / "elsewhere" / "tools").mkdir(parents=True)
            env["CDPATH"] = str(tmp / "elsewhere")
            argv, cwd = ["bash", "tools/run_all_checks.sh"], str(tmp)
        if in_tree:
            cwd = str(tmp)
        if in_scratch:
            cwd = str(scratch)
        if tmpdir_kind == "dash":
            cwd = str(base / "dashdir")
        if dash_zero:
            (tmp / "-x").mkdir()
            shutil.copy2(tmp / "tools" / "run_all_checks.sh", tmp / "-x" / "run_all_checks.sh")
            argv, cwd = ["bash", "--", "-x/run_all_checks.sh"], str(tmp)
        if close_stdout_after:
            read_fd, write_fd = os.pipe()
            with open(tmp / "err", "wb") as err:
                child = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=write_fd,
                                         stderr=err, start_new_session=True,
                                         preexec_fn=lambda: signal.signal(signal.SIGPIPE, signal.SIG_IGN))
                os.close(write_fd)
                pieces = []
                with os.fdopen(read_fd, "rb") as reader:
                    for piece in reader:
                        pieces.append(piece)
                        if piece == close_stdout_after.encode("utf-8"):
                            break
                code = wait_bounded(child, timeout, failures,
                                    "a close of the script's standard output mid-replay")
            captured = b"".join(pieces)
        elif term_mid_run:
            # The targeted stub records its call and then sleeps 6 seconds, so once its log line
            # stands the pool is still running when the TERM below reaches the script; the signal
            # is sent only then, and only while the script still runs, so a script that exits
            # early is a named failure, never a stray TERM or a wait until the time bound.
            with open(tmp / "out", "wb") as out, open(tmp / "err", "wb") as err:
                child = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=out,
                                         stderr=err, start_new_session=True)
                try:
                    deadline = time.time() + timeout
                    signalled = False
                    while child.poll() is None and time.time() < deadline:
                        if f"{term_mid_run}|" in (tmp / "log").read_text(encoding="utf-8"):
                            try:
                                os.kill(child.pid, signal.SIGTERM)
                            except ProcessLookupError:
                                failures.append("a TERM to the script: the script exited between the call of "
                                                f"{term_mid_run} and the signal, so no signal was sent mid-run")
                            signalled = True
                            break
                        time.sleep(0.05)
                    if not signalled:
                        failures.append(f"a TERM to the script: the stub {term_mid_run} never recorded its call "
                                        "while the script ran, so no signal was sent mid-run")
                    what = (f"a TERM to the script while {term_mid_run} runs" if signalled
                            else f"a run that was to get a TERM while {term_mid_run} runs, where no "
                                 "TERM was sent")
                    code = wait_bounded(child, timeout, failures, what)
                finally:
                    if child.poll() is None:
                        os.killpg(child.pid, signal.SIGKILL)
                        child.wait()
            captured = (tmp / "out").read_bytes()
        else:
            out_path = "/dev/full" if full_stdout else str(tmp / "out")
            with open(out_path, "wb") as out, open(tmp / "err", "wb") as err:
                child = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=out,
                                         stderr=err, start_new_session=True)
                code = wait_bounded(child, timeout, failures, f"a case run at {jobs!r} jobs")
            captured = b"" if full_stdout else (tmp / "out").read_bytes()
        log = (tmp / "log").read_text(encoding="utf-8").splitlines()
        output = (captured + (tmp / "err").read_bytes()).decode("utf-8", "replace")
        log = [re.sub(r"plugin validate \S+/skills --strict", "plugin validate STAGED --strict", l) for l in log]
        leftover = sorted(entry.name for folder in checked_tmpdirs for entry in folder.iterdir())
        if leftover:
            failures.append(f"a case left {leftover!r} in the folder that served as the script's TMPDIR")
        if linger:
            # The lingering child writes its marker 4 seconds after its stub started, and its stub
            # started before the script exited, so after this wait a child that the reap kill, or
            # cleanup's process-group kill on a signalled run, missed has always written it; a
            # killed child never does.
            time.sleep(5)
            if (linger_dir / "survived").exists():
                failures.append(f"a background child of {linger} left in its job's process group outlived "
                                "the run and wrote its marker file, so that job's group was not killed")
        return code, log, output


def calls(log: list) -> list:
    return [entry.rsplit("|", 1)[0] for entry in log]


def piped(log: list) -> list:
    """The calls whose standard output or standard error was a pipe, apart from claude --version,
    whose output tools/plugin-manifests.sh reads."""
    return [e.rsplit("|", 1)[0] for e in log if e.rsplit("|", 1)[1] != "00" and not e.startswith("claude|--version|")]


def probe_pair_case(serial: list, failures: list) -> None:
    """The pair of serial probes that must be seen as an overlap, started by this test with no
    script between. The probe of the first line of serial starts with the arguments of that line
    and stays until this case kills it. Once its call is recorded, the probe of the second line
    runs with the arguments of that line, and then the first probe runs once more with 1 argument
    that is none of its line. The log must then hold, in this order, the first call and its lock,
    the second call and its overlap, and the third call alone. A probe that takes no lock, 1 that
    records a lock that it did not take and 1 that locks whatever its arguments each fail here.
    With fewer than 2 stubbed lines the case starts nothing; the serial case names that."""
    label, limit = "a pair of serial probes that overlap", 60
    if len(serial) < 2 or any(stub_name(line) is None for line in serial[:2]):
        return
    (first, first_args), (second, second_args) = stub_name(serial[0]), stub_name(serial[1])
    other = "an-argument-of-no-serial-line"
    want = [f"{first}|{' '.join(first_args)}", f"serial-lock|{first} took the serial lock",
            f"{second}|{' '.join(second_args)}", f"serial-overlap|{second} found the serial lock held",
            f"{first}|{other}"]
    with tempfile.TemporaryDirectory() as name:
        base = Path(name)
        (base / "serial").mkdir()
        (base / "log").write_text("", encoding="utf-8")
        probes = []
        for number, (script, args) in enumerate(((first, first_args), (second, second_args))):
            probes.append(base / f"probe-{number}.py")
            probes[-1].write_text(SERIAL_STUB.format(name=script, serial=[args]), encoding="utf-8")

        def start(number: int, args: list, hold: str):
            env = {"RUN_ALL_CHECKS_LOG": str(base / "log"), "RUN_ALL_CHECKS_SERIAL_DIR": str(base / "serial"),
                   "RUN_ALL_CHECKS_SERIAL_HOLD": hold}
            return subprocess.Popen([sys.executable, "-I", str(probes[number]), *args], cwd=base, env=env,
                                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        holder = start(0, first_args, str(10 * limit))
        try:
            deadline = time.time() + limit
            while not (base / "log").read_text(encoding="utf-8") and holder.poll() is None and time.time() < deadline:
                time.sleep(0.05)
            if holder.poll() is not None:
                failures.append(f"{label}: the first probe ended with {holder.returncode} before this case killed it")
            for number, args in ((1, second_args), (0, [other])):
                later = start(number, args, "0")
                try:
                    code = later.wait(timeout=limit)
                except subprocess.TimeoutExpired:
                    later.kill()
                    later.wait()
                    failures.append(f"{label}: a probe started while the first holds did not end in {limit} seconds")
                    continue
                if code != 0:
                    failures.append(f"{label}: a probe started while the first holds exits {code}, not 0")
        finally:
            holder.kill()
            holder.wait()
        got = calls((base / "log").read_text(encoding="utf-8").splitlines())
    if got != want:
        failures.append(f"{label}: the probes record {got!r}, not {want!r}")


def behaviour(lines: list, failures: list, pinned: tuple) -> int:
    cases = 0
    stubs = [l for l in lines if stub_name(l) is not None]
    if not stubs:
        failures.append("tools/run_all_checks.sh has no command line to stub")
        return 0
    want = expected_calls(lines)
    declared = [l for l in lines if not l.startswith("claude ")]
    # The stubbed .py commands whose tools/ script no other command line shares, so an
    # environment keyed on the stub's name reaches exactly 1 command.
    unique_py = [l for l in stubs if stub_name(l)[0].endswith(".py")
                 and sum(1 for other in stubs if stub_name(other)[0] == stub_name(l)[0]) == 1]
    if len(unique_py) < 8:
        failures.append(f"only {len(unique_py)} command lines run a uniquely named .py stub, fewer than the "
                        "8 the exit-code, receipt, output, signal and self-count cases need")
        return 0

    def replay_in_order(output: str, label: str):
        """Require the replay to hold, for each stubbed command in run-line order, its banner and,
        under it before the next banner, the 1 output line its stub wrote, so a replay that drops,
        reorders or detaches a command's captured output fails."""
        at = 0
        for line in stubs:
            name, args = stub_name(line)
            banner = f"==> {line}\n"
            found = output.find(banner, at)
            if found < 0:
                failures.append(f"{label}: the banner of {line!r} is missing or out of the declared order")
                return
            after = found + len(banner)
            nxt = output.find("\n==> ", after - 1)
            end = len(output) if nxt < 0 else nxt + 1
            if output.find(f"the one output line of {name} {' '.join(args)}\n", after, end) < 0:
                failures.append(f"{label}: the output line of {line!r} is not replayed under its banner")
                return
            at = after

    cases += 1
    code, log, output = run_case(lines, pinned, failures)
    if code != 0:
        failures.append(f"every command passing: the script exits {code}, not 0\n{output[-2000:]}")
    if calls(log) != want:
        failures.append(f"every command passing: the calls are {calls(log)!r}, not {want!r}")
    replay_in_order(output, "every command passing")
    if piped(log):
        failures.append(f"every command passing: a pipe reached {piped(log)!r}")

    cases += 1
    code, log, output = run_case(lines, pinned, failures, cdpath=True)
    label = "a CDPATH naming another tools folder"
    if code != 0 or calls(log) != want:
        failures.append(f"{label}: the script exits {code} with the calls "
                        f"{calls(log)!r}, not 0 with every command once in order\n{output[-2000:]}")
    replay_in_order(output, label)
    if piped(log):
        failures.append(f"{label}: a pipe reached {piped(log)!r}")

    # Each failing stub's script is run by exactly 1 command line, so exactly 1 command fails and
    # the summary must name 1, which an exit code shared through a shared script would not give.
    for status, line in ((1, unique_py[0]), (2, unique_py[len(unique_py) // 2]), (3, unique_py[-1])):
        cases += 1
        name = stub_name(line)[0]
        code, log, output = run_case(lines, pinned, failures, codes=f"{name}={status}")
        label = f"{name} exiting {status}"
        if code != 1:
            failures.append(f"{label}: the script exits {code}, not 1")
        if calls(log) != want:
            failures.append(f"{label}: the calls are {calls(log)!r}, not every command once in order")
        if f"==> exit {status}: {line}" not in output or f"  {line} (exit {status})" not in output:
            failures.append(f"{label}: the output does not name the failed command {line!r}")
        if "==> 1 of the commands failed:" not in output:
            failures.append(f"{label}: the summary does not name exactly 1 failed command, so the exit code "
                            f"reached a command line other than {line!r}")
        if piped(log):
            failures.append(f"{label}: a pipe reached {piped(log)!r}")

    plugin = [l for l in lines if l == MANIFESTS_RUN]
    for folder, pattern in VALIDATIONS:
        cases += 1
        code, log, output = run_case(lines, pinned, failures, fail=pattern)
        label = f"a validation of {folder} exiting 1"
        if code != 1:
            failures.append(f"{label}: the script exits {code}, not 1")
        if calls(log) != want or not plugin:
            failures.append(f"{label}: the calls are {calls(log)!r}, not every command and validation once in "
                            f"order, or no run line is {MANIFESTS_RUN}")
        if f"==> exit 1: {MANIFESTS_RUN}" not in output or f"  {MANIFESTS_RUN} (exit 1)" not in output:
            failures.append(f"{label}: the output does not name {MANIFESTS_RUN} as failed")
        if piped(log):
            failures.append(f"{label}: a pipe reached {piped(log)!r}")

    for label, kwargs in (("a claude reporting another version", {"version": pinned[1] + "1"}),
                          ("no claude", {"claude": False})):
        cases += 1
        code, log, output = run_case(lines, pinned, failures, **kwargs)
        validations = [c for c in calls(log) if c.startswith("claude|plugin validate")]
        if code != 1:
            failures.append(f"{label}: the script exits {code}, not 1")
        if validations or not plugin:
            failures.append(f"{label}: the script ran {validations!r}, or no run line is {MANIFESTS_RUN}")
        if f"==> exit 1: {MANIFESTS_RUN}" not in output:
            failures.append(f"{label}: the output does not name {MANIFESTS_RUN} as failed")
        others = [c for c in calls(log) if not c.startswith("claude|")]
        if others != [c for c in want if not c.startswith("claude|")]:
            failures.append(f"{label}: the other commands did not all run once in order")
        if piped(log):
            failures.append(f"{label}: a pipe reached {piped(log)!r}")

    claude_want = [c for c in want if c.startswith("claude|")]

    cases += 1
    code, log, output = run_case(lines, pinned, failures, jobs=4)
    label = "every command passing at 4 jobs"
    if code != 0:
        failures.append(f"{label}: the script exits {code}, not 0\n{output[-2000:]}")
    if sorted(calls(log)) != sorted(want):
        failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")
    if [c for c in calls(log) if c.startswith("claude|")] != claude_want:
        failures.append(f"{label}: the claude calls are {[c for c in calls(log) if c.startswith('claude|')]!r}, "
                        f"not {claude_want!r} in that order")
    replay_in_order(output, label)
    if piped(log):
        failures.append(f"{label}: a pipe reached {piped(log)!r}")

    cases += 1
    line = stubs[len(stubs) // 2]  # any stubbed line: each stub reads the codes, and no count is held
    name = stub_name(line)[0]
    code, log, output = run_case(lines, pinned, failures, codes=f"{name}=2", jobs=4)
    label = f"{name} exiting 2 at 4 jobs"
    if code != 1:
        failures.append(f"{label}: the script exits {code}, not 1")
    if sorted(calls(log)) != sorted(want):
        failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")
    if f"==> exit 2: {line}" not in output or f"  {line} (exit 2)" not in output:
        failures.append(f"{label}: the output does not name the failed command {line!r}")
    if piped(log):
        failures.append(f"{label}: a pipe reached {piped(log)!r}")

    cases += 1
    line = unique_py[0]  # a .py stub, since only PY_STUB kills its group
    name = stub_name(line)[0]
    code, log, output = run_case(lines, pinned, failures, jobs=4, kill=name)
    label = f"{name} killing its process group at 4 jobs"
    if code != 1:
        failures.append(f"{label}: the script exits {code}, not 1")
    if (f"==> no exit status was recorded: {line}" not in output
            or f"  {line} (no exit status was recorded)" not in output):
        failures.append(f"{label}: the output does not name {line!r} as recording no exit status")
    if "partial output before the kill" not in output:
        failures.append(f"{label}: the killed job's partial output does not appear in the replay")
    if sorted(calls(log)) != sorted(want):
        failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")
    if piped(log):
        failures.append(f"{label}: a pipe reached {piped(log)!r}")

    for value in ("junk", "99999999999999999999", "256"):
        cases += 1
        line = unique_py[1]  # a stub that 1 command line runs, so 1 command fails
        name = stub_name(line)[0]
        code, log, output = run_case(lines, pinned, failures, jobs=4, bad_receipt=name, bad_receipt_value=value)
        label = f"{name} recording a malformed exit status of {value} at 4 jobs"
        if code != 1:
            failures.append(f"{label}: the script exits {code}, not 1")
        if (f"==> the recorded exit status is {value}, not an exit status from 0 to 255: {line}" not in output
                or f"  {line} (a malformed exit status was recorded)" not in output):
            failures.append(f"{label}: the output does not name {line!r} as recording a malformed exit status")
        if f"==> {declared[-1]}\n" not in output or "==> 1 of the commands failed:" not in output:
            failures.append(f"{label}: the replay or the failure summary stopped at the malformed receipt")
        if sorted(calls(log)) != sorted(want):
            failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")
        if piped(log):
            failures.append(f"{label}: a pipe reached {piped(log)!r}")

    # The raw receipt holds a terminated first line of 0 and then an unterminated second line, so
    # only the unterminated-tail test of read_receipt, the [ -n "$extra" ] after the failed second
    # read, refuses it; without that test the first line would read back as a pass of 0.
    for kind, value, raw in (("2 lines", "0\\njunk", False), ("a NUL byte", "0\\0", False),
                             ("a terminated first line of 0 and an unterminated second line",
                              "0\\njunk", True)):
        cases += 1
        line = unique_py[1]  # a stub that 1 command line runs, so 1 command fails
        name = stub_name(line)[0]
        code, log, output = run_case(lines, pinned, failures, jobs=4, bad_receipt=name, bad_receipt_value=value,
                                     bad_receipt_raw=raw)
        label = f"{name} recording a status receipt of {kind} at 4 jobs"
        if code != 1:
            failures.append(f"{label}: the script exits {code}, not 1")
        if (f"==> the status receipt of {line} is not 1 whole line on a regular file" not in output
                or f"  {line} (a malformed status receipt was recorded)" not in output):
            failures.append(f"{label}: the output does not name {line!r} as recording a malformed status receipt")
        if f"==> {declared[-1]}\n" not in output or "==> 1 of the commands failed:" not in output:
            failures.append(f"{label}: the replay or the failure summary stopped at the malformed receipt")
        if sorted(calls(log)) != sorted(want):
            failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")
        if piped(log):
            failures.append(f"{label}: a pipe reached {piped(log)!r}")

    for kind, kwargs, line in (("corrupted with a second line", {"bad_cmd": stub_name(unique_py[4])[0]},
                                unique_py[4]),
                               ("deleted by its own command", {"gone_cmd": stub_name(unique_py[5])[0]},
                                unique_py[5])):
        cases += 1
        name = stub_name(line)[0]
        code, log, output = run_case(lines, pinned, failures, jobs=4, **kwargs)
        label = f"the command receipt of {name} {kind} at 4 jobs"
        if code != 1:
            failures.append(f"{label}: the script exits {code}, not 1")
        if (f"==> the command receipt of {line} is missing or not 1 whole line on a regular file" not in output
                or f"  {line} (no whole command receipt was recorded)" not in output):
            failures.append(f"{label}: the output does not name {line!r} as holding no whole command receipt")
        if f"==> {declared[-1]}\n" not in output or "==> 1 of the commands failed:" not in output:
            failures.append(f"{label}: the replay or the failure summary stopped at the bad command receipt")
        if sorted(calls(log)) != sorted(want):
            failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")
        if piped(log):
            failures.append(f"{label}: a pipe reached {piped(log)!r}")

    cases += 1
    # A line that starts its tools/ script directly, and whose script no other command line runs.
    direct = [l for l in stubs if l.split()[0].startswith("tools/")
              and sum(1 for other in stubs if stub_name(other)[0] == stub_name(l)[0]) == 1]
    if direct:
        line = direct[0]
        name = stub_name(line)[0]
        code, log, output = run_case(lines, pinned, failures, jobs=4, remove=name)
        label = f"{name} deleted from the tree at 4 jobs"
        if code != 1:
            failures.append(f"{label}: the script exits {code}, not 1")
        if f"==> exit 127: {line}" not in output or f"  {line} (exit 127)" not in output:
            failures.append(f"{label}: the output does not name the command that could not start")
        removed_call = f"{name}|{' '.join(stub_name(line)[1])}"
        if sorted(calls(log)) != sorted(c for c in want if c != removed_call):
            failures.append(f"{label}: the calls are {calls(log)!r}, not every other command exactly once")
        if piped(log):
            failures.append(f"{label}: a pipe reached {piped(log)!r}")
    else:
        failures.append("no command line runs directly a tools/ script that no other command line runs, so no "
                        "deleted-stub case can run")

    cases += 1
    serial = serial_class_lines()
    label = "the serial class at 4 jobs"
    if len(serial) < 2 or not all(l in lines and stub_name(l) is not None for l in serial):
        failures.append(f"{label}: the script declares no serial_class of 2 or more stubbed run lines, "
                        f"but {serial!r}")
    else:
        code, log, output = run_case(lines, pinned, failures, jobs=4, serial=serial)
        want_serial = [f"{stub_name(l)[0]}|{' '.join(stub_name(l)[1])}" for l in serial]
        got_serial = [c for c in calls(log) if c in want_serial]
        overlaps = [c for c in calls(log) if c.startswith("serial-overlap|")]
        want_locks = [f"serial-lock|{stub_name(l)[0]} took the serial lock" for l in serial]
        locks = [c for c in calls(log) if c.startswith("serial-lock|")]
        if code != 0:
            failures.append(f"{label}: the script exits {code}, not 0\n{output[-2000:]}")
        if overlaps:
            failures.append(f"{label}: serial commands overlapped: {overlaps!r}")
        if got_serial != want_serial:
            failures.append(f"{label}: the serial calls are {got_serial!r}, not {want_serial!r} in that order")
        if locks != want_locks:
            failures.append(f"{label}: the locks taken are {locks!r}, not {want_locks!r} in that order, 1 for "
                            "each serial start")
        if sorted(c for c in calls(log) if c not in locks) != sorted(want):
            failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")
        if piped(log):
            failures.append(f"{label}: a pipe reached {piped(log)!r}")

    cases += 1
    probe_pair_case(serial, failures)

    cases += 1
    code, log, output = run_case(lines, pinned, failures, jobs=4, full_stdout=True)
    label = "the script's standard output on /dev/full"
    if code != 1:
        failures.append(f"{label}: the script exits {code}, not 1")
    if "the runner output could not be written" not in output:
        failures.append(f"{label}: the output does not name the failed write\n{output[-2000:]}")

    # The close lands after the test reads exactly the matched banner line, and the matched
    # command's stub is padded, so the script is still blocked writing that command's captured
    # output when its standard output closes: that write fails, and so does the runner's next
    # write to it, whatever the pipe buffer held, with no timing left in the case. Only PY_STUB
    # pads, so the 2 targets are the first and the last declared line that runs a .py stub.
    padded = [l for l in stubs if stub_name(l)[0].endswith(".py")]
    for label, target in (("a write failing after the first replay banner of a .py stub", padded[0]),
                          ("a write failing after the last replay banner of a .py stub", padded[-1])):
        cases += 1
        code, log, output = run_case(lines, pinned, failures, jobs=4, pad=stub_name(target)[0],
                                     close_stdout_after=f"==> {target}\n")
        if code != 1:
            failures.append(f"{label}: the script exits {code}, not 1")
        if "the runner output could not be written" not in output:
            failures.append(f"{label}: the output does not name the failed write\n{output[-2000:]}")
        if output.lower().count("printf: write error") != 1:
            failures.append(f"{label}: the run reports {output.lower().count('printf: write error')} failed "
                            f"writes of the runner's own output, not exactly 1, so the first failed runner "
                            f"write did not stop the run at once\n{output[-2000:]}")
        if sorted(calls(log)) != sorted(want):
            failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")

    cases += 1
    code, log, output = run_case(lines, pinned, failures, jobs=4, tmpdir=".", in_tree=True)
    label = "a TMPDIR of . resolving to the repository root"
    if code != 1 or log:
        failures.append(f"{label}: the script exits {code} with the calls {calls(log)!r}, "
                        "not 1 with no command run")
    if "inside the repository" not in output:
        failures.append(f"{label}: the output does not name the refused TMPDIR\n{output[-2000:]}")

    cases += 1
    code, log, output = run_case(lines, pinned, failures, jobs=4, tmpdir=".", in_scratch=True)
    label = "a TMPDIR of . resolving outside the repository, from a working directory outside it"
    if code != 0:
        failures.append(f"{label}: the script exits {code}, not 0\n{output[-2000:]}")
    if sorted(calls(log)) != sorted(want):
        failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")
    if piped(log):
        failures.append(f"{label}: a pipe reached {piped(log)!r}")

    cases += 1
    code, log, output = run_case(lines, pinned, failures, jobs=4, tmpdir="")
    label = "a TMPDIR set but empty"
    if code != 1 or log:
        failures.append(f"{label}: the script exits {code} with the calls {calls(log)!r}, "
                        "not 1 with no command run")
    if "set but empty" not in output:
        failures.append(f"{label}: the output does not name the empty TMPDIR\n{output[-2000:]}")

    cases += 1
    line = unique_py[2]  # a stub that 1 command line runs, so 1 job stops
    name = stub_name(line)[0]
    code, log, output = run_case(lines, pinned, failures, jobs=4, stop=name, timeout=120)
    label = f"{name} stopping its own process group at 4 jobs"
    if code != 1:
        failures.append(f"{label}: the script exits {code}, not 1")
    if "no job of the pool is running and none has ended, so a job was lost or stopped" not in output:
        failures.append(f"{label}: the output does not name the pool that holds no running and no ended "
                        f"job\n{output[-2000:]}")
    if "no exit status was recorded" in output or "==> " in output:
        failures.append(f"{label}: the run went on to its replay, so the stopped job was taken as ended"
                        f"\n{output[-2000:]}")
    if sorted(calls(log)) != sorted(want):
        failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")
    if piped(log):
        failures.append(f"{label}: a pipe reached {piped(log)!r}")

    cases += 1
    line = unique_py[3]  # a .py stub, since only PY_STUB leaves the folder
    name = stub_name(line)[0]
    code, log, output = run_case(lines, pinned, failures, jobs=4, readonly=name)
    label = f"{name} leaving a read-only folder in its TMPDIR at 4 jobs"
    if code != 0:
        failures.append(f"{label}: the script exits {code}, not 0\n{output[-2000:]}")
    if sorted(calls(log)) != sorted(want):
        failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")
    if piped(log):
        failures.append(f"{label}: a pipe reached {piped(log)!r}")

    cases += 1
    line = unique_py[4]  # a stub that 1 command line runs, so 1 command fails
    name = stub_name(line)[0]
    code, log, output = run_case(lines, pinned, failures, jobs=4, dir_out=name)
    label = f"the captured output of {name} unreadable at replay at 4 jobs"
    if code != 1:
        failures.append(f"{label}: the script exits {code}, not 1")
    if (f"==> the output of {line} could not be replayed" not in output
            or f"  {line} (its output could not be replayed)" not in output):
        failures.append(f"{label}: the output does not name {line!r} as not replayed")
    if f"==> {declared[-1]}\n" not in output or "==> 1 of the commands failed:" not in output:
        failures.append(f"{label}: the replay or the failure summary stopped at the unreadable output")
    if sorted(calls(log)) != sorted(want):
        failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")
    if piped(log):
        failures.append(f"{label}: a pipe reached {piped(log)!r}")

    cases += 1
    line = unique_py[5]  # a stub that 1 command line runs, so 1 command fails
    name = stub_name(line)[0]
    code, log, output = run_case(lines, pinned, failures, jobs=4, gone_out=name)
    label = f"the captured output of {name} deleted by its own command at 4 jobs"
    if code != 1:
        failures.append(f"{label}: the script exits {code}, not 1")
    if (f"==> the captured output of {line} is missing" not in output
            or f"  {line} (its captured output is missing)" not in output):
        failures.append(f"{label}: the output does not name {line!r} as missing its captured output")
    if f"==> {declared[-1]}\n" not in output or "==> 1 of the commands failed:" not in output:
        failures.append(f"{label}: the replay or the failure summary stopped at the missing output")
    if sorted(calls(log)) != sorted(want):
        failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")
    if piped(log):
        failures.append(f"{label}: a pipe reached {piped(log)!r}")

    # The 2 regular-file symlink targets, inside and outside the work folder, hold the stub's real
    # output, which cat could read back, so those 2 cases fail without the symlink test on the
    # captured output; the dangling and FIFO entries fail the type tests even without it.
    for kind_label, kwargs, line in (
            ("a symlink to a regular file inside the work folder",
             {"symlink_out": stub_name(unique_py[0])[0]}, unique_py[0]),
            ("a symlink to a regular file outside the work folder",
             {"symlink_out_outside": stub_name(unique_py[7])[0]}, unique_py[7]),
            ("a symlink naming no entry", {"dangling_out": stub_name(unique_py[1])[0]}, unique_py[1]),
            ("a FIFO, which an open would block on", {"fifo_out": stub_name(unique_py[2])[0], "timeout": 60},
             unique_py[2])):
        cases += 1
        name = stub_name(line)[0]
        code, log, output = run_case(lines, pinned, failures, jobs=4, **kwargs)
        label = f"the captured output of {name} replaced by {kind_label} at 4 jobs"
        if code != 1:
            failures.append(f"{label}: the script exits {code}, not 1")
        if (f"==> the output of {line} could not be replayed" not in output
                or f"  {line} (its output could not be replayed)" not in output):
            failures.append(f"{label}: the output does not name {line!r} as not replayed")
        if f"==> {declared[-1]}\n" not in output or "==> 1 of the commands failed:" not in output:
            failures.append(f"{label}: the replay or the failure summary stopped at the non-regular output")
        if sorted(calls(log)) != sorted(want):
            failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")
        if piped(log):
            failures.append(f"{label}: a pipe reached {piped(log)!r}")

    cases += 1
    line = unique_py[3]
    name = stub_name(line)[0]
    code, log, output = run_case(lines, pinned, failures, jobs=4, dangling_status=name)
    label = f"the status receipt of {name} replaced by a symlink naming no entry at 4 jobs"
    if code != 1:
        failures.append(f"{label}: the script exits {code}, not 1")
    if (f"==> the status receipt of {line} is not 1 whole line on a regular file" not in output
            or f"  {line} (a malformed status receipt was recorded)" not in output):
        failures.append(f"{label}: the output does not name {line!r} as recording a malformed status receipt")
    if f"==> no exit status was recorded: {line}" in output:
        failures.append(f"{label}: the dangling symlink was read as no receipt at all, so the look for the "
                        "receipt followed the symlink")
    if f"==> {declared[-1]}\n" not in output or "==> 1 of the commands failed:" not in output:
        failures.append(f"{label}: the replay or the failure summary stopped at the malformed receipt")
    if sorted(calls(log)) != sorted(want):
        failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")
    if piped(log):
        failures.append(f"{label}: a pipe reached {piped(log)!r}")

    # The symlinked status target holds a valid receipt of 0 outside the work folder, so only the
    # symlink test of read_receipt refuses it; without that test the command would pass.
    cases += 1
    line = unique_py[6]
    name = stub_name(line)[0]
    code, log, output = run_case(lines, pinned, failures, jobs=4, symlink_status=name)
    label = f"the status receipt of {name} replaced by a symlink to a regular file at 4 jobs"
    if code != 1:
        failures.append(f"{label}: the script exits {code}, not 1")
    if (f"==> the status receipt of {line} is not 1 whole line on a regular file" not in output
            or f"  {line} (a malformed status receipt was recorded)" not in output):
        failures.append(f"{label}: the output does not name {line!r} as recording a malformed status receipt, "
                        "so the receipt was read through the symlink")
    if f"==> {declared[-1]}\n" not in output or "==> 1 of the commands failed:" not in output:
        failures.append(f"{label}: the replay or the failure summary stopped at the symlinked receipt")
    if sorted(calls(log)) != sorted(want):
        failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")
    if piped(log):
        failures.append(f"{label}: a pipe reached {piped(log)!r}")

    # The symlinked command target inside the work folder holds the declared command line itself,
    # so only the symlink test of read_receipt refuses it; without that test the command would pass.
    cases += 1
    line = unique_py[7]
    name = stub_name(line)[0]
    code, log, output = run_case(lines, pinned, failures, jobs=4, symlink_cmd=name)
    label = f"the command receipt of {name} replaced by a symlink to a regular file at 4 jobs"
    if code != 1:
        failures.append(f"{label}: the script exits {code}, not 1")
    if (f"==> the command receipt of {line} is missing or not 1 whole line on a regular file" not in output
            or f"  {line} (no whole command receipt was recorded)" not in output):
        failures.append(f"{label}: the output does not name {line!r} as holding no whole command receipt, "
                        "so the receipt was read through the symlink")
    if f"==> {declared[-1]}\n" not in output or "==> 1 of the commands failed:" not in output:
        failures.append(f"{label}: the replay or the failure summary stopped at the symlinked receipt")
    if sorted(calls(log)) != sorted(want):
        failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")
    if piped(log):
        failures.append(f"{label}: a pipe reached {piped(log)!r}")

    # The out entry is gone and the status entry a dangling symlink, so only the -L beside the -e
    # in the missing-output look sees the receipt entry; without it the case would be named as a
    # malformed status receipt instead of a missing captured output.
    cases += 1
    line = unique_py[1]
    name = stub_name(line)[0]
    code, log, output = run_case(lines, pinned, failures, jobs=4, gone_out=name, dangling_status=name)
    label = f"the captured output of {name} deleted and its status receipt a symlink naming no entry at 4 jobs"
    if code != 1:
        failures.append(f"{label}: the script exits {code}, not 1")
    if (f"==> the captured output of {line} is missing" not in output
            or f"  {line} (its captured output is missing)" not in output):
        failures.append(f"{label}: the output does not name {line!r} as missing its captured output, so the "
                        "look for the missing output did not see the dangling status symlink as an entry")
    if f"==> {declared[-1]}\n" not in output or "==> 1 of the commands failed:" not in output:
        failures.append(f"{label}: the replay or the failure summary stopped at the missing output")
    if sorted(calls(log)) != sorted(want):
        failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")
    if piped(log):
        failures.append(f"{label}: a pipe reached {piped(log)!r}")

    cases += 1
    line = unique_py[4]
    name = stub_name(line)[0]
    code, log, output = run_case(lines, pinned, failures, jobs=4, other_cmd=name)
    label = f"the command receipt of {name} naming another command at 4 jobs"
    if code != 1:
        failures.append(f"{label}: the script exits {code}, not 1")
    if (f"==> the recorded command another command is not the declared: {line}" not in output
            or f"  {line} (another command was recorded)" not in output):
        failures.append(f"{label}: the output does not name {line!r} as recording another command")
    if f"==> {declared[-1]}\n" not in output or "==> 1 of the commands failed:" not in output:
        failures.append(f"{label}: the replay or the failure summary stopped at the mismatched receipt")
    if sorted(calls(log)) != sorted(want):
        failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")
    if piped(log):
        failures.append(f"{label}: a pipe reached {piped(log)!r}")

    cases += 1
    line = unique_py[5]
    name = stub_name(line)[0]
    code, log, output = run_case(lines, pinned, failures, jobs=4, term_mid_run=name)
    label = f"a TERM to the script while {name} runs at 4 jobs"
    if code != 1:
        failures.append(f"{label}: the script exits {code}, not 1\n{output[-2000:]}")
    if "stopped by HUP, INT, TERM, QUIT or PIPE" not in output:
        failures.append(f"{label}: the output does not name the trapped signal\n{output[-2000:]}")
    if "==> every command passed" in output:
        failures.append(f"{label}: the script still printed the success line")

    # The grandchild is forked into the job's process group before the TERM lands and would write
    # its marker 4 seconds later, so a marker that never appears, checked inside run_case, proves
    # cleanup killed the whole group: this case fails without the -$pid form of cleanup's kills.
    cases += 1
    line = unique_py[6]
    name = stub_name(line)[0]
    code, log, output = run_case(lines, pinned, failures, jobs=4, term_mid_run=name, linger=name)
    label = f"a TERM to the script while {name} runs with a background grandchild in its job's group at 4 jobs"
    if code != 1:
        failures.append(f"{label}: the script exits {code}, not 1\n{output[-2000:]}")
    if "stopped by HUP, INT, TERM, QUIT or PIPE" not in output:
        failures.append(f"{label}: the output does not name the trapped signal\n{output[-2000:]}")
    if "==> every command passed" in output:
        failures.append(f"{label}: the script still printed the success line")

    # The edit makes cleanup's checked removal report failure after removing the work folder, so
    # the handler's message and exit are exercised while run_case's leftover check still finds
    # nothing; the edit itself fails the suite when the checked form of that removal is gone.
    cases += 1
    line = unique_py[4]
    name = stub_name(line)[0]
    code, log, output = run_case(lines, pinned, failures, jobs=4, term_mid_run=name,
                                 script_sub=('rm -rf "$work" || { echo',
                                             'rm -rf "$work" && false || { echo'))
    label = "cleanup's checked removal of the work folder reporting failure on a TERM at 4 jobs"
    if code != 1:
        failures.append(f"{label}: the script exits {code}, not 1\n{output[-2000:]}")
    if "the work folder could not be removed" not in output:
        failures.append(f"{label}: the output does not name the work folder that could not be removed"
                        f"\n{output[-2000:]}")

    # The edit makes the post-replay checked removal report failure on an otherwise passing run,
    # where that check alone turns the would-be 0 exit into 1; the edit itself fails the suite
    # when the checked form of that removal is gone.
    cases += 1
    code, log, output = run_case(lines, pinned, failures, jobs=4,
                                 script_sub=('rm -rf "$work" || structural',
                                             'rm -rf "$work" && false || structural'))
    label = "the post-replay checked removal of the work folder reporting failure at 4 jobs"
    if code != 1:
        failures.append(f"{label}: the script exits {code}, not 1\n{output[-2000:]}")
    if "the work folder could not be removed" not in output:
        failures.append(f"{label}: the output does not name the work folder that could not be removed"
                        f"\n{output[-2000:]}")
    if "==> every command passed" in output:
        failures.append(f"{label}: the script still printed the success line, so the failed removal did not "
                        "turn the would-be pass into a failure")
    if sorted(calls(log)) != sorted(want):
        failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")

    for label, kind in (("a TMPDIR naming no entry", "missing"), ("a TMPDIR naming a regular file", "file")):
        cases += 1
        code, log, output = run_case(lines, pinned, failures, jobs=4, tmpdir_kind=kind)
        if code != 1 or log:
            failures.append(f"{label}: the script exits {code} with the calls {calls(log)!r}, "
                            "not 1 with no command run")
        if "not an enterable folder" not in output:
            failures.append(f"{label}: the output does not name the unenterable TMPDIR\n{output[-2000:]}")

    cases += 1
    code, log, output = run_case(lines, pinned, failures, jobs=4, tmpdir_kind="newline")
    label = "a TMPDIR whose folder name ends in a newline, beside the repository"
    # The newline rides from TMPDIR into the staged mktemp path of plugin_manifests and so into 1
    # log line, which the line-keyed log reading cannot hold, so this case asserts the exit status
    # and the summary, which a pass reaches only through every receipt: a resolution that dropped
    # the newline would read the repository root and refuse it with exit 1 and no command run.
    if code != 0 or "==> every command passed" not in output or "inside the repository" in output:
        failures.append(f"{label}: the script exits {code}, not 0 with every command passed, so the "
                        f"resolution lost the trailing newline and read another entry\n{output[-2000:]}")

    cases += 1
    code, log, output = run_case(lines, pinned, failures, jobs=4, tmpdir_kind="dash")
    label = "a TMPDIR of -, with OLDPWD pointing into the repository"
    if code != 0:
        failures.append(f"{label}: the script exits {code}, not 0, so - was not read as the folder named "
                        f"-\n{output[-2000:]}")
    if sorted(calls(log)) != sorted(want):
        failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")
    if piped(log):
        failures.append(f"{label}: a pipe reached {piped(log)!r}")

    cases += 1
    line = unique_py[6]
    name = stub_name(line)[0]
    code, log, output = run_case(lines, pinned, failures, jobs=4, linger=name)
    label = f"{name} leaving a background child in its job's process group at 4 jobs"
    if code != 0:
        failures.append(f"{label}: the script exits {code}, not 0\n{output[-2000:]}")
    if sorted(calls(log)) != sorted(want):
        failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")
    if piped(log):
        failures.append(f"{label}: a pipe reached {piped(log)!r}")

    cases += 1
    code, log, output = run_case(lines, pinned, failures, jobs=4, dash_zero=True)
    label = "a $0 that starts with a dash"
    if code != 0:
        failures.append(f"{label}: the script exits {code}, not 0, so dirname or cd read the path as an "
                        f"option\n{output[-2000:]}")
    if sorted(calls(log)) != sorted(want):
        failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")
    if piped(log):
        failures.append(f"{label}: a pipe reached {piped(log)!r}")

    cases += 1
    line = unique_py[7]
    code, log, output = run_case(lines, pinned, failures, jobs=4,
                                 script_sub=(f"run {line}\n", f'declared+=("{line}")\n'))
    label = "a run line replaced by a direct append to the declared array"
    if code != 1 or log:
        failures.append(f"{label}: the script exits {code} with the calls {calls(log)!r}, "
                        "not 1 with no command run, so the self count of run lines caught nothing")
    if "commands are declared" not in output:
        failures.append(f"{label}: the output does not name the run-line count mismatch\n{output[-2000:]}")

    for label, value in (("RUN_ALL_CHECKS_JOBS set to 0", "0"), ("RUN_ALL_CHECKS_JOBS set to empty", ""),
                         ("RUN_ALL_CHECKS_JOBS set to 65", "65"), ("RUN_ALL_CHECKS_JOBS set to abc", "abc")):
        cases += 1
        code, log, output = run_case(lines, pinned, failures, jobs=value)
        if code != 1 or log:
            failures.append(f"{label}: the script exits {code} with the calls {calls(log)!r}, "
                            "not 1 with no command run")
        # Without the job-count guard a count of 0, of empty or of abc still ends in exit 1 with no
        # command run, through the pool, so the guard's own words are required too.
        if "not an integer from 1 to 64" not in output:
            failures.append(f"{label}: the output does not name the refused job count\n{output[-2000:]}")

    # Guards that end the run before any command starts, each as a label, the job count, the edit
    # of the script copy that trips the guard, and the words with which the script must name it:
    # the 3 refusals of the function run, on 1 run line; the 3 refusals of the start-order check,
    # on the first serial_class entry or on its run line; the 2 checks of the default job count,
    # with RUN_ALL_CHECKS_JOBS unset and the text that python3 runs replaced; and the bash floor.
    # BASH_VERSINFO cannot be set, so the floor case raises the floor in the script copy to 99
    # and holds only the message and the exit of that guard, not its comparison with 5.1.
    line = unique_py[7]
    entry = serial[0] if serial else ""
    count = "print(min(os.cpu_count() or 1, 8))"
    for label, value, edit, words in (
            ("a run line with no command", 4, (f"run {line}\n", "run\n"), "a run line declares no command"),
            ("a run line with an empty argument", 4, (f"run {line}\n", f"run {line} ''\n"),
             "a run line holds an empty argument"),
            ("a run line with an argument holding white space", 4, (f"run {line}\n", f"run {line} 'a b'\n"),
             "the run argument a b holds white space"),
            ("a start-order entry that no run line declares", 4, (f'  "{entry}"\n', f'  "{entry} --absent"\n'),
             f"the start order names {entry} --absent, which no run line declares"),
            ("a start-order entry that 2 run lines declare", 4, (f"run {entry}\n", f"run {entry}\nrun {entry}\n"),
             f"the start order names {entry}, which more than 1 run line declares"),
            ("a start-order entry named twice", 4, (f'  "{entry}"\n', f'  "{entry}"\n  "{entry}"\n'),
             f"the start order names {entry} twice"),
            ("python3 failing on the default job count", None, (count, "raise SystemExit(1)"),
             "python3 reported no processor count for the default job count"),
            ("python3 printing 9 as the default job count", None, (count, "print(9)"),
             "python3 printed 9, not a default job count from 1 to 8"),
            ("the bash floor raised to 99", 4,
             ('[ "${BASH_VERSINFO[0]:-0}" -lt 5 ]', '[ "${BASH_VERSINFO[0]:-0}" -lt 99 ]'),
             "bash 5.1 or later is required")):
        cases += 1
        code, log, output = run_case(lines, pinned, failures, jobs=value, script_sub=edit)
        if code != 1 or log:
            failures.append(f"{label}: the script exits {code} with the calls {calls(log)!r}, "
                            "not 1 with no command run")
        if words not in output:
            failures.append(f"{label}: the output does not hold {words!r}\n{output[-2000:]}")

    # The builtin jobs returns 0 when its write fails, so the first edit, which sends the list
    # of each look to /dev/full, is refused only because the write of the end line after the
    # list fails too, and nothing is read back; the second leaves that line out.
    for label, edit, words in (
            ("the list of a look written to /dev/full", ('> "$work/look" ||', '> /dev/full && : > "$work/look" ||'),
             "the job table could not be written to the work folder"),
            ("the list of a look without its end line", (" && printf 'end\\n'; }", "; }"),
             "the job table read back from the work folder does not close with its end line")):
        cases += 1
        code, log, output = run_case(lines, pinned, failures, jobs=4, script_sub=edit)
        if code != 1 or words not in output or "==> " in output:
            failures.append(f"{label}: the script exits {code}, not 1 with {words!r} and no replay\n{output[-2000:]}")

    cases += 1
    code, log, output = run_case(lines, pinned, failures, jobs=None)
    label = "RUN_ALL_CHECKS_JOBS unset, so the default job count"
    if code != 0:
        failures.append(f"{label}: the script exits {code}, not 0\n{output[-2000:]}")
    if sorted(calls(log)) != sorted(want):
        failures.append(f"{label}: the calls are {calls(log)!r}, not every command exactly once")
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


# The hung evidence cases, each a label, the exception the version read raises, the exception the
# kill raises or None, whether the reap times out, whether communicate reaps the bash before its
# raise, and the version text the evidence must hold.
EVIDENCE_CASES = (
    ("a read that raises a MemoryError", MemoryError("stub read"), None, False, False,
     "a bash whose --version could not be read (MemoryError: stub read)"),
    ("a read that raises a MemoryError after communicate reaped the bash, which must not be killed",
     MemoryError("stub read after reap"), ProcessLookupError("stub lookup"), False, True,
     "a bash whose --version could not be read (MemoryError: stub read after reap)"),
    ("a read that times out, a kill that succeeds and a reap that times out, a pin of behaviour "
     "that already passes before this change",
     subprocess.TimeoutExpired("bash", 10), None, True, False,
     "a bash whose --version could not be read (RuntimeError: the bash was killed but stayed unreaped "
     "after 10 more seconds)"),
    ("a read that times out, a kill that raises and a reap that times out",
     subprocess.TimeoutExpired("bash", 10), PermissionError("stub kill"), True, False,
     "a bash whose --version could not be read (RuntimeError: the kill of the bash's process group failed "
     "(PermissionError: stub kill) and the bash stayed unreaped after 10 more seconds)"),
    ("a read that times out, a kill that raises and a reap that succeeds",
     subprocess.TimeoutExpired("bash", 10), PermissionError("stub kill"), False, False,
     "a bash whose --version could not be read (RuntimeError: the kill of the bash's process group failed "
     "(PermissionError: stub kill) after the read raised TimeoutExpired: Command 'bash' timed out after "
     "10 seconds)"),
)


def evidence_cases(failures: list) -> int:
    """Run hung_evidence on this test's own pid with the bash --version read, the kill and the reap
    replaced as each case of EVIDENCE_CASES sets: the process group of a bash that communicate has
    not reaped must be killed once and a reaped bash not at all, the pipe closed, the bash reaped
    unless the reap times out, and the version text named."""
    real_popen, real_killpg = subprocess.Popen, os.killpg
    for label, read_error, kill_error, reap_hangs, reaped_first, want in EVIDENCE_CASES:
        made, kills = [], []

        class Stub(real_popen):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                made.append(self)

            def communicate(self, input=None, timeout=None):
                if reaped_first:
                    real_popen.wait(self)
                raise read_error

            def wait(self, timeout=None):
                if reap_hangs and timeout is not None:
                    raise subprocess.TimeoutExpired(self.args, timeout)
                return super().wait(timeout)

        def killpg(pid, sig):
            kills.append((pid, sig))
            if kill_error is not None:
                raise kill_error

        subprocess.Popen, os.killpg = Stub, killpg
        try:
            got = hung_evidence(os.getpid())
        except Exception as error:
            got = f"an error, {type(error).__name__}: {error}"
        finally:
            subprocess.Popen, os.killpg = real_popen, real_killpg
        reaped = [proc.returncode is not None for proc in made]
        closed = [proc.stdout.closed for proc in made]
        for proc in made:
            proc.stdout.close()
            real_popen.wait(proc)
        if len(made) != 1:
            failures.append(f"hung evidence, {label}: {len(made)} bash --version processes, not 1")
            continue
        if kills != ([] if reaped_first else [(made[0].pid, signal.SIGKILL)]):
            failures.append(f"hung evidence, {label}: the kills were {kills!r}, not "
                            + ("none, of a bash already reaped" if reaped_first
                               else "1 SIGKILL of the bash's group"))
        if not closed[0]:
            failures.append(f"hung evidence, {label}: the pipe of the bash was left open")
        if reaped[0] == reap_hangs:
            failures.append(f"hung evidence, {label}: the bash was {'' if reaped[0] else 'not '}reaped")
        if f"the script ran under {want};" not in got:
            failures.append(f"hung evidence, {label}: the evidence is {got!r}, which does not name {want!r}")
    return len(EVIDENCE_CASES)


def evidence_escape_cases(failures: list) -> int:
    """Run hung_evidence on paths where a /proc read, the version read or the pipe close raises,
    and wait_bounded with an evidence read that raises: a MemoryError out of a /proc read is named
    in the evidence, never raised; a KeyboardInterrupt out of the version read propagates after
    the kill, the close and the bounded reap; a pipe close that raises does not skip the reap; and
    wait_bounded kills and reaps the hung script even when the evidence read raises."""
    global Path, hung_evidence
    real_popen, real_killpg = subprocess.Popen, os.killpg
    real_path, real_evidence = Path, hung_evidence

    label = "a /proc read that raises a MemoryError"

    def proc_stub(text):
        raise MemoryError("stub proc read")

    Path = proc_stub
    try:
        got = hung_evidence(os.getpid())
    except BaseException as error:
        got = f"an error, {type(error).__name__}: {error}"
    finally:
        Path = real_path
    if "State: could not be read (MemoryError: stub proc read)" not in got:
        failures.append(f"hung evidence, {label}: the evidence is {got!r}, which does not name the MemoryError")

    label = "an interrupt out of the version read whose reap times out"
    made, kills = [], []

    class InterruptStub(real_popen):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            made.append(self)

        def communicate(self, input=None, timeout=None):
            raise KeyboardInterrupt("stub interrupt")

        def wait(self, timeout=None):
            if timeout is not None:
                raise subprocess.TimeoutExpired(self.args, timeout)
            return super().wait(timeout)

    def record_kill(pid, sig):
        kills.append((pid, sig))

    subprocess.Popen, os.killpg = InterruptStub, record_kill
    got, interrupted = None, False
    try:
        got = hung_evidence(os.getpid())
    except KeyboardInterrupt:
        interrupted = True
    except BaseException as error:
        got = f"an error, {type(error).__name__}: {error}"
    finally:
        subprocess.Popen, os.killpg = real_popen, real_killpg
    reaped = [proc.returncode is not None for proc in made]
    closed = [proc.stdout.closed for proc in made]
    for proc in made:
        proc.stdout.close()
        real_popen.wait(proc)
    if not interrupted:
        failures.append(f"hung evidence, {label}: the KeyboardInterrupt did not propagate, the "
                        f"evidence is {got!r}")
    if len(made) != 1 or kills != [(made[0].pid, signal.SIGKILL)]:
        failures.append(f"hung evidence, {label}: the kills were {kills!r}, not 1 SIGKILL of the bash's group")
    if made and not closed[0]:
        failures.append(f"hung evidence, {label}: the pipe of the bash was left open")
    if made and reaped[0]:
        failures.append(f"hung evidence, {label}: the bash was reaped although its reap timed out")

    label = "a pipe close that raises"
    made_close, kills_close = [], []

    class ClosePipe:
        def __init__(self, real):
            self.real = real
            self.raised = False

        def close(self):
            if not self.raised:
                self.raised = True
                raise MemoryError("stub close")
            self.real.close()

        @property
        def closed(self):
            return self.real.closed

    class CloseStub(real_popen):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            made_close.append(self)
            self.stdout = ClosePipe(self.stdout)

        def communicate(self, input=None, timeout=None):
            raise subprocess.TimeoutExpired(self.args, timeout)

    def record_kill_close(pid, sig):
        kills_close.append((pid, sig))

    subprocess.Popen, os.killpg = CloseStub, record_kill_close
    try:
        got = hung_evidence(os.getpid())
    except Exception as error:
        got = f"an error, {type(error).__name__}: {error}"
    finally:
        subprocess.Popen, os.killpg = real_popen, real_killpg
    reaped_close = [proc.returncode is not None for proc in made_close]
    for proc in made_close:
        proc.stdout.close()
        real_popen.wait(proc)
    if len(made_close) != 1 or kills_close != [(made_close[0].pid, signal.SIGKILL)]:
        failures.append(f"hung evidence, {label}: the kills were {kills_close!r}, not 1 SIGKILL of "
                        "the bash's group")
    if made_close and not reaped_close[0]:
        failures.append(f"hung evidence, {label}: the bash was not reaped after the close raised")
    if "a bash whose --version could not be read (MemoryError: stub close)" not in got:
        failures.append(f"hung evidence, {label}: the evidence is {got!r}, which does not name the close's "
                        "MemoryError")

    label = "an evidence read that raises during wait_bounded"
    kills_bound, waits = [], []

    class HungScript:
        pid = 424242

        def wait(self, timeout=None):
            waits.append(timeout)
            if timeout is not None:
                raise subprocess.TimeoutExpired("script", timeout)
            return -9

    def record_kill_bound(pid, sig):
        kills_bound.append((pid, sig))

    def raising_evidence(pid):
        raise KeyboardInterrupt("stub evidence")

    hung_evidence, os.killpg = raising_evidence, record_kill_bound
    interrupted = False
    try:
        wait_bounded(HungScript(), 1, [], "stub case")
    except KeyboardInterrupt:
        interrupted = True
    except Exception as error:
        failures.append(f"hung evidence, {label}: wait_bounded raised {type(error).__name__}: {error}")
    finally:
        hung_evidence, os.killpg = real_evidence, real_killpg
    if not interrupted:
        failures.append(f"hung evidence, {label}: the KeyboardInterrupt did not propagate out of wait_bounded")
    if kills_bound != [(424242, signal.SIGKILL)]:
        failures.append(f"hung evidence, {label}: the kills were {kills_bound!r}, not 1 SIGKILL of "
                        "the script's group")
    if waits != [1, None]:
        failures.append(f"hung evidence, {label}: the waits were {waits!r}, not a bounded wait then a reap")
    return 4


# The compound hung evidence cases, each a label, the exception the version read raises, the
# exception the kill raises or None, the exception the pipe close raises once or None, the
# exception the bounded reap raises or None, and the outcome: None for a KeyboardInterrupt of the
# case that must propagate, the first in step order when two steps raise one, or the version text
# the evidence must hold.
COMPOUND_CASES = (
    ("an interrupt out of the read whose pipe close raises",
     KeyboardInterrupt("stub interrupt"), None, MemoryError("stub close"), None, None),
    ("an interrupt out of the read whose reap raises a MemoryError",
     KeyboardInterrupt("stub interrupt"), None, None, MemoryError("stub reap"), None),
    ("an interrupt out of the kill whose pipe close raises",
     subprocess.TimeoutExpired("bash", 10), KeyboardInterrupt("stub kill interrupt"),
     MemoryError("stub close"), None, None),
    ("an interrupt out of the pipe close whose reap times out",
     subprocess.TimeoutExpired("bash", 10), None, KeyboardInterrupt("stub close interrupt"),
     subprocess.TimeoutExpired("bash", 10), None),
    ("an interrupt out of the reap after a kill that raises",
     subprocess.TimeoutExpired("bash", 10), PermissionError("stub kill"), None,
     KeyboardInterrupt("stub reap interrupt"), None),
    ("an interrupt out of the read whose reap raises a second interrupt",
     KeyboardInterrupt("stub read interrupt"), None, None,
     KeyboardInterrupt("stub reap interrupt"), None),
    ("a kill and a pipe close that both raise",
     subprocess.TimeoutExpired("bash", 10), PermissionError("stub kill"),
     MemoryError("stub close"), None,
     "a bash whose --version could not be read (RuntimeError: the kill of the bash's process "
     "group failed (PermissionError: stub kill) after the read raised TimeoutExpired: Command "
     "'bash' timed out after 10 seconds)"),
    ("a kill and a reap that both raise",
     subprocess.TimeoutExpired("bash", 10), PermissionError("stub kill"), None,
     MemoryError("stub reap"),
     "a bash whose --version could not be read (RuntimeError: the kill of the bash's process "
     "group failed (PermissionError: stub kill) after the read raised TimeoutExpired: Command "
     "'bash' timed out after 10 seconds)"),
)


def evidence_compound_cases(failures: list) -> int:
    """Run hung_evidence on the compound faults of COMPOUND_CASES, where a later step raises
    after the read, the kill or the close already raised, the reap being the last step: the
    first interrupt out of the read, the kill, the pipe close or the reap propagates even when
    another step raises an Exception or a second interrupt, and with no interrupt pending a
    kill that raises stays named together with the read's error even when the pipe close or the
    reap then raises, unless the reap times out, which names the failed kill and the unreaped
    bash in place of the read's error; and run wait_bounded on its own compound faults: a kill
    of the hung script's group that fails when the evidence read returned propagates without
    the unbounded reap of a script that was never killed, and an exception the evidence read
    raised is re-raised with its chain intact, a kill or reap Exception propagating over a read
    Exception but named in a note added to a read interrupt, which propagates in its place with
    its cause and context untouched, and a kill or reap interrupt propagating over the read's
    exception, still with no reap after a failed kill."""
    global hung_evidence
    real_popen, real_killpg, real_evidence = subprocess.Popen, os.killpg, hung_evidence
    for label, read_error, kill_error, close_error, reap_error, want in COMPOUND_CASES:
        made, kills = [], []
        interrupt = next((error for error in (read_error, kill_error, close_error, reap_error)
                          if isinstance(error, KeyboardInterrupt)), None)

        class Pipe:
            def __init__(self, real):
                self.real = real
                self.raised = False

            def close(self):
                if close_error is not None and not self.raised:
                    self.raised = True
                    raise close_error
                self.real.close()

            @property
            def closed(self):
                return self.real.closed

        class Stub(real_popen):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                made.append(self)
                self.stdout = Pipe(self.stdout)

            def communicate(self, input=None, timeout=None):
                raise read_error

            def wait(self, timeout=None):
                if reap_error is not None and timeout is not None:
                    raise reap_error
                return super().wait(timeout)

        def killpg(pid, sig):
            kills.append((pid, sig))
            if kill_error is not None:
                raise kill_error

        subprocess.Popen, os.killpg = Stub, killpg
        got, caught = None, None
        try:
            got = hung_evidence(os.getpid())
        except KeyboardInterrupt as error:
            caught = error
        except BaseException as error:
            got = f"an error, {type(error).__name__}: {error}"
        finally:
            subprocess.Popen, os.killpg = real_popen, real_killpg
        reaped = [proc.returncode is not None for proc in made]
        closed = [proc.stdout.closed for proc in made]
        for proc in made:
            proc.stdout.real.close()
            real_popen.wait(proc)
        if len(made) != 1 or kills != [(made[0].pid, signal.SIGKILL)]:
            failures.append(f"hung evidence, {label}: the kills were {kills!r}, not 1 SIGKILL of "
                            "the bash's group")
            continue
        if closed[0] != (close_error is None):
            failures.append(f"hung evidence, {label}: the pipe of the bash was "
                            f"{'closed although its close raised' if closed[0] else 'left open'}")
        if reaped[0] != (reap_error is None):
            failures.append(f"hung evidence, {label}: the bash was "
                            f"{'reaped although its reap raised' if reaped[0] else 'not reaped'}")
        if want is None and caught is not interrupt:
            failures.append(f"hung evidence, {label}: the KeyboardInterrupt did not propagate, "
                            f"the evidence is {got!r}")
        if want is not None and (got is None or want not in got):
            failures.append(f"hung evidence, {label}: the evidence is {got!r}, which does not "
                            f"name {want!r}")

    label = "a kill of the hung script that fails during wait_bounded"
    kills_fail, waits_fail, found = [], [], []

    class HungScript:
        pid = 424243

        def wait(self, timeout=None):
            waits_fail.append(timeout)
            if timeout is not None:
                raise subprocess.TimeoutExpired("script", timeout)
            return -9

    def failing_kill(pid, sig):
        kills_fail.append((pid, sig))
        raise PermissionError("stub kill")

    def quiet_evidence(pid):
        return "stub evidence"

    hung_evidence, os.killpg = quiet_evidence, failing_kill
    raised = False
    try:
        wait_bounded(HungScript(), 1, found, "stub case")
    except PermissionError:
        raised = True
    except BaseException as error:
        failures.append(f"hung evidence, {label}: wait_bounded raised {type(error).__name__}: {error}")
    finally:
        hung_evidence, os.killpg = real_evidence, real_killpg
    if not raised:
        failures.append(f"hung evidence, {label}: the kill's PermissionError did not propagate "
                        "out of wait_bounded")
    if kills_fail != [(424243, signal.SIGKILL)]:
        failures.append(f"hung evidence, {label}: the kills were {kills_fail!r}, not 1 SIGKILL of "
                        "the script's group")
    if waits_fail != [1]:
        failures.append(f"hung evidence, {label}: the waits were {waits_fail!r}, not the bounded "
                        "wait alone, with no wait after the failed kill")
    if found:
        failures.append(f"hung evidence, {label}: failures {found!r} were recorded although the "
                        "kill error propagated")

    label = "an interrupt out of the evidence read during wait_bounded whose kill then fails"
    kills_both, waits_both, found_both = [], [], []

    class HungScriptBoth:
        pid = 424244

        def wait(self, timeout=None):
            waits_both.append(timeout)
            if timeout is not None:
                raise subprocess.TimeoutExpired("script", timeout)
            return -9

    def failing_kill_both(pid, sig):
        kills_both.append((pid, sig))
        raise PermissionError("stub kill")

    def interrupting_evidence(pid):
        raise KeyboardInterrupt("stub evidence interrupt")

    hung_evidence, os.killpg = interrupting_evidence, failing_kill_both
    caught_both = None
    try:
        wait_bounded(HungScriptBoth(), 1, found_both, "stub case")
    except BaseException as error:
        caught_both = error
    finally:
        hung_evidence, os.killpg = real_evidence, real_killpg
    if not isinstance(caught_both, KeyboardInterrupt):
        failures.append(f"hung evidence, {label}: wait_bounded raised "
                        f"{type(caught_both).__name__}: {caught_both}, not the KeyboardInterrupt")
    elif caught_both.__cause__ is not None or caught_both.__suppress_context__:
        failures.append(f"hung evidence, {label}: the interrupt's cause is "
                        f"{caught_both.__cause__!r} and its __suppress_context__ is "
                        f"{caught_both.__suppress_context__!r}, not an unassigned cause with "
                        "the context unsuppressed")
    elif not any("PermissionError: stub kill" in note
                 for note in getattr(caught_both, "__notes__", [])):
        failures.append(f"hung evidence, {label}: no note names the failed kill, the notes are "
                        f"{getattr(caught_both, '__notes__', [])!r}")
    if kills_both != [(424244, signal.SIGKILL)]:
        failures.append(f"hung evidence, {label}: the kills were {kills_both!r}, not 1 SIGKILL of "
                        "the script's group")
    if waits_both != [1]:
        failures.append(f"hung evidence, {label}: the waits were {waits_both!r}, not the bounded "
                        "wait alone, with no wait after the failed kill")
    if found_both:
        failures.append(f"hung evidence, {label}: failures {found_both!r} were recorded although "
                        "the interrupt propagated")

    # The case above and every chain case below exercise wait_bounded with an evidence read
    # that raises. The COMPOUND_CASES rows "an interrupt out of the reap after a kill that
    # raises" and "an interrupt out of the read whose reap raises a second interrupt" exercise
    # hung_evidence directly and never call wait_bounded, so no wait_bounded body makes them
    # fail. On the wait_bounded body that predates this chain preservation, whose cleanup set
    # a kill or reap Exception as a read interrupt's __cause__, five cases fail and prove the
    # preservation: the case above, "an interrupt out of the read whose reap raises after the
    # kill succeeded", "an interrupt out of the read that keeps its context when the kill
    # fails", and the last two chain cases. The other five chain cases pass on that body and
    # only pin: "an interrupt out of the read that keeps its context through the kill and the
    # reap", "an Exception out of the read whose kill raises an interrupt", "interrupts out of
    # both the read and the kill", and the two rows labelled a pin of behaviour that already
    # passes before this change.
    # Each chain case: a label, the exception the evidence read raises, the MemoryError the read
    # is handling when it raises or None, the cause the read's exception arrives with or None,
    # the exception the kill raises or None, the exception the reap raises or None, then the
    # exception that must propagate out of wait_bounded, the required __cause__ of that
    # exception or None for an unassigned cause, the text its one required note must hold or
    # None for no notes, its required __suppress_context__, its required __context__ or None to
    # leave the context unchecked (the bounded wait's own TimeoutExpired, which this table
    # cannot hold), and the expected wait timeouts.
    read_ki, reap_os = KeyboardInterrupt("stub read interrupt"), OSError("stub reap failure")
    ctx_ki, ctx_inner = KeyboardInterrupt("stub chained interrupt"), MemoryError("stub inner failure")
    both_ki, both_inner = KeyboardInterrupt("stub chained interrupt"), MemoryError("stub inner failure")
    both_pe = PermissionError("stub kill")
    exc_me, exc_ki = MemoryError("stub read failure"), KeyboardInterrupt("stub kill interrupt")
    two_read, two_kill = KeyboardInterrupt("stub read interrupt"), KeyboardInterrupt("stub kill interrupt")
    pair_kill_me, pair_kill_pe = MemoryError("stub read failure"), PermissionError("stub kill failure")
    pair_reap_me, pair_reap_os = MemoryError("stub read failure"), OSError("stub reap failure")
    note_ki, note_inner = KeyboardInterrupt("stub noted interrupt"), MemoryError("stub inner failure")
    note_os = OSError("stub reap failure")
    kept_ki, kept_cause = KeyboardInterrupt("stub read interrupt"), ValueError("stub arrived cause")
    kept_pe = PermissionError("stub kill failure")
    chain_cases = (
        ("an interrupt out of the read whose reap raises after the kill succeeded",
         read_ki, None, None, None, reap_os, read_ki, None, "OSError: stub reap failure",
         False, None, [1, None]),
        ("an interrupt out of the read that keeps its context through the kill and the reap",
         ctx_ki, ctx_inner, None, None, None, ctx_ki, None, None, False, ctx_inner, [1, None]),
        ("an interrupt out of the read that keeps its context when the kill fails",
         both_ki, both_inner, None, both_pe, None, both_ki, None, "PermissionError: stub kill",
         False, both_inner, [1]),
        ("an Exception out of the read whose kill raises an interrupt",
         exc_me, None, None, exc_ki, None, exc_ki, None, None, False, exc_me, [1]),
        ("interrupts out of both the read and the kill",
         two_read, None, None, two_kill, None, two_kill, None, None, False, two_read, [1]),
        ("an Exception out of the read whose kill raises an Exception, a pin of behaviour "
         "that already passes before this change",
         pair_kill_me, None, None, pair_kill_pe, None, pair_kill_pe, None, None, False,
         pair_kill_me, [1]),
        ("an Exception out of the read whose reap raises an Exception, a pin of behaviour "
         "that already passes before this change",
         pair_reap_me, None, None, None, pair_reap_os, pair_reap_os, None, None, False,
         pair_reap_me, [1, None]),
        ("an interrupt out of the read whose reap raises an Exception, which one note names "
         "with no cause assigned and the context unsuppressed",
         note_ki, note_inner, None, None, note_os, note_ki, None, "OSError: stub reap failure",
         False, note_inner, [1, None]),
        ("an interrupt out of the read that keeps the cause it arrived with when the kill fails",
         kept_ki, None, kept_cause, kept_pe, None, kept_ki, kept_cause,
         "PermissionError: stub kill failure", True, None, [1]),
    )
    for (label, read_exc, inner_exc, arrived_cause, kill_exc, reap_exc, want_top, want_cause,
         want_note, want_suppress, want_context, want_waits) in chain_cases:
        kills_chain, waits_chain, found_chain = [], [], []

        class HungScriptChain:
            pid = 424245

            def wait(self, timeout=None):
                waits_chain.append(timeout)
                if timeout is not None:
                    raise subprocess.TimeoutExpired("script", timeout)
                if reap_exc is not None:
                    raise reap_exc
                return -9

        def chain_kill(pid, sig):
            kills_chain.append((pid, sig))
            if kill_exc is not None:
                raise kill_exc

        def chain_evidence(pid):
            if arrived_cause is not None:
                raise read_exc from arrived_cause
            if inner_exc is not None:
                try:
                    raise inner_exc
                except MemoryError:
                    raise read_exc
            raise read_exc

        hung_evidence, os.killpg = chain_evidence, chain_kill
        caught_chain = None
        try:
            wait_bounded(HungScriptChain(), 1, found_chain, "stub case")
        except BaseException as error:
            caught_chain = error
        finally:
            hung_evidence, os.killpg = real_evidence, real_killpg
        if caught_chain is not want_top:
            failures.append(f"hung evidence, {label}: wait_bounded raised {caught_chain!r}, "
                            f"not {want_top!r}")
        else:
            if caught_chain.__cause__ is not want_cause:
                failures.append(f"hung evidence, {label}: the cause is "
                                f"{caught_chain.__cause__!r}, not {want_cause!r}")
            notes = list(getattr(caught_chain, "__notes__", []))
            if want_note is None:
                if notes:
                    failures.append(f"hung evidence, {label}: the notes are {notes!r}, not none")
            elif len(notes) != 1 or want_note not in notes[0]:
                failures.append(f"hung evidence, {label}: the notes are {notes!r}, not 1 note "
                                f"naming {want_note!r}")
            if caught_chain.__suppress_context__ is not want_suppress:
                failures.append(f"hung evidence, {label}: __suppress_context__ is "
                                f"{caught_chain.__suppress_context__!r}, not {want_suppress!r}")
            if want_context is not None and caught_chain.__context__ is not want_context:
                failures.append(f"hung evidence, {label}: the context is "
                                f"{caught_chain.__context__!r}, not {want_context!r}")
        if kills_chain != [(424245, signal.SIGKILL)]:
            failures.append(f"hung evidence, {label}: the kills were {kills_chain!r}, not 1 "
                            "SIGKILL of the script's group")
        if waits_chain != want_waits:
            failures.append(f"hung evidence, {label}: the waits were {waits_chain!r}, not "
                            f"{want_waits!r}")
        if found_chain:
            failures.append(f"hung evidence, {label}: failures {found_chain!r} were recorded "
                            "although the read's exception propagated")
    return len(COMPOUND_CASES) + 2 + len(chain_cases)


def main() -> int:
    failures = []
    try:
        digest = hashlib.sha256(SCRIPT.read_bytes()).hexdigest()
        if digest != SCRIPT_SHA256:
            failures.append(f"tools/run_all_checks.sh has sha256 {digest}, not the reviewed {SCRIPT_SHA256}")
        digest = hashlib.sha256(MANIFESTS.read_bytes()).hexdigest()
        if digest != MANIFESTS_SHA256:
            failures.append(f"tools/plugin-manifests.sh has sha256 {digest}, not the reviewed {MANIFESTS_SHA256}")
        waits = cleanup_wait_cases(failures)
        pool = pool_wait_cases(failures)
        headers = header_cases(failures)
        reads = reading(failures)
        installs = install_cases(failures)
        count, steps, lines, staged = coverage(failures)
        parts = parts_cases(failures, lines)
        pinned = read_pin(failures)
        cases = behaviour(lines, failures, pinned) if pinned is not None else 0
        pool += (pool_race_case(failures) + pool_tty_case(failures)
                 + pool_tty_case(failures, start=True) + pool_tty_case(failures, quit_key=True))
        evidence = (evidence_cases(failures) + evidence_escape_cases(failures)
                    + evidence_compound_cases(failures))
    finally:
        # The failures found so far print also when an error ends the test, so none is lost.
        for failure in failures:
            print(f"FAIL: {failure}", flush=True)
    if failures:
        return 1
    print(f"OK: {count} workflows, {steps} run steps, {len(lines) - staged} command lines in tools/run_all_checks.sh "
          f"and {staged} in tools/plugin-manifests.sh, {cases} behaviour cases, {reads} reading cases, {installs} install step cases, "
          f"{evidence} hung evidence cases, {waits} cleanup wait cases, {headers} header cases, "
          f"{pool} pool wait cases, {parts} parts cases")
    return 0


if __name__ == "__main__":
    sys.exit(main())
