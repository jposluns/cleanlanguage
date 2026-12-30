#!/usr/bin/env python3
"""Tests that each regenerate command of .aiqt/gensrc.json runs, and that CI runs these tests.

RegenerateTest runs each entry's regenerate command, with its placeholders filled, in a fresh copy of
the repository under $TMPDIR, 1 copy for each entry, and requires it to exit 0, so a command that
names a mode its tool refuses fails, and the failure message holds the command's exit status, standard
output and standard error. <version> and <sha256> take the values of site-src/release.json, and <date>
the date that extract of tools/skill-release-date.py, which this file loads by its path, reads from the
skill: the Released line directly after its first Version: line, under every rule of that extractor.
Only a command that takes <date> requires it. A command whose first word is python3 runs as this
interpreter with -I, whether or not the registry writes -I, as the workflows launch Python, so no
PYTHON* environment variable and no file beside the tool steers it; any other command, such as
tools/check-portable-text-sync.sh --update, runs as written, with no shell. A run must observe an input
only when its command's first word is python3, so a script run without python3 that launches no
python3 and reads only paths of PINNED_READS passes. The copy leaves out .git and the patterns of
.gitignore (IGNORED, which must equal the patterns that gitignore_patterns reads from that file, each in
a form that ignored_form reads as git does; gitignore_patterns refuses any line whose reading by git it
does not follow, such as one that starts or ends with a space), so local folders such as dist/ and
.orch are not copied.

Each run is observed in 2 ways. First, a python3 on the front of PATH, the shim, execs this interpreter
with -I (and -S when the launch asks for it) on OBSERVER, a stdlib script that adds a sys.addaudithook
hook, sets sys.executable to the shim, so a child that a tool starts as sys.executable is observed too,
and runs the launched script with runpy, or the -c code with exec, under the same -I isolation. A
python3 launch reaches the shim only when its lookup of python3 finds the shim; one that resolves
python3 elsewhere, such as after a PATH reset, through command -p or hash -p, or at an absolute path,
is not observed by the hook. The hook records each open event that reads a path (an open for writing
only is not an input; an open with O_PATH counts as a read), and each open of a folder, by its path
joined to the working folder with its .. parts kept and by that path with its symbolic links resolved,
each os.listdir and os.scandir, a listing through a file descriptor as the folder that /proc/self/fd
names for it, and each process that Python starts, including through _posixsubprocess.fork_exec, with a
program that subprocess or os.posix_spawnp names without a slash as the PATH lookup finds it, so a child
started as the bare python3 that finds the shim is observed. Second, within the limits that the
residuals below state (the kernel sees no read of a file opened for writing too and read only through a
memory map, no read made after the command exits, and no read of a file opened read-only and read only
through a memory map unless that open file is released before the watch stops), KernelReads watches
each folder and each regular file of the copy through the Linux inotify interface, from just before the
command starts until it exits, and sees each of those files that a process reads, or opens without
writing, other than with O_PATH, and closes with that open file released before the watch stops, and
each of those folders that a process lists, whatever process it is and whether or not the hook saw it;
a watch follows its inode, so a read through a hard link made in the run, or after a rename, is seen as
a read of the file's path in the copy. The test keeps, as observed inputs, each regular file and
folder of the copy that existed before the command ran and that the hook saw the command read or list by
that path (a listed folder as the folder followed by /**). Each file that the kernel saw read must be an
observed input itself, the file that the command runs or covered by a path of PINNED_READS for the script
that it runs without python3, and each folder that it saw listed must be an observed listing or covered
by such a path, so an observed listing of a folder accounts for no read of a file in it; any other read
or listing fails the run, and so does a listing of the repository root that the kernel sees, by any
process. So, within the limits that the residuals below state, a launch that resolves python3 outside
the shim fails the run when a file or folder of the copy that it reads, its script included, is one that
nothing else accounts for. The residuals below are the forms of escape known when this was written; a
tool written to evade these checks can escape them in forms that the residuals do not name. When the
hook sees it in a process that it observes, short of the forms that the residuals below name (a read
relative to a folder descriptor that the launch did not open itself, or to one opened through it, among
them) and of forms that they do not name, each of these fails the run: a read through a
symbolic link of the copy, one whose path leaves the copy through 1 or more .. parts after a link of the
copy included; a change of the working folder, by os.chdir or as the working folder of a process that
subprocess starts, through such a link, or through a link outside the copy that resolves into it; a
read of a path of the checkout that the copy was made from, other than one in the folder that holds the
copy or in the installation of this interpreter; an open of a folder of the copy, one made in the run
included, or of a folder that holds the copy, by its path or by its resolution; a program other than
the shim that Python starts through subprocess, an exec, a spawn or a fork_exec call; a call of
os.system; a ctypes operation that raises an audit event; an import of _ctypes; an import of
_interpreters, _testcapi or _testinternalcapi, each of which can start a new interpreter that runs
without the hook; a fresh import of _posixsubprocess; and a listing through a descriptor that
/proc/self/fd does not name. A lost kernel event and a launch of the shim without -I or with an option
other than -I and -S fail the run too. The command runs with the environment of the test, except that
the shim leads PATH, no variable whose name starts with GIT_ is kept, and GIT_CEILING_DIRECTORIES names
the folder that holds the copy. Where the inotify interface is missing, as on a system other than
Linux, where inotify_init1 fails, or where a file or folder of the copy cannot be watched, every run
raises, and a run raises when the thread that reads the kernel events stops on an error, so it is
never judged on part of them. A command whose first word is not python3
runs a program that the hook cannot see into; PINNED_READS lists by hand the files that such a script
reads itself, and the kernel check requires it to cover each file and folder that the kernel sees the
run read and that no observed input or command file accounts for. The test also compares PINNED_READS
both ways with the repository paths that the script names in its code, at the root or in a folder. Its
code is each line with its comment removed, a comment starting at a # that is outside quotes and starts a
word, and with the text of each quoted string that holds a space or a tab left out, apart from each
command substitution, $( ) or ` `, in it, so a message does not name a path; a word with a slash names a
file or a folder. A path directly after a braced variable expansion, one of the special parameters $@,
$*, $#, $?, $$ or $!, or a command substitution, such as ${root}/a.txt or $(pwd)/a.txt, names nothing
when the slash directly follows the expansion; an ASCII letter or digit, an underscore, a dot or a
hyphen directly after the expansion starts a word that is read as a path, such as x/a.txt in
${root}x/a.txt, which is compared only when that path exists. A path directly after an unbraced
expansion of a name, a digit or the special parameter $-, such as $root/a.txt, $1/a.txt or $-/a.txt, is
read as the path root/a.txt, 1/a.txt or -/a.txt, the word after the $, up to the slash, taken as a
folder, which, compared only when that path exists, can give a false refusal or a coincidental match. A
word with no slash names only a file at the root, or raises when it names a symbolic link, so the bare
name of a folder, as in prose, names nothing.
Each named path must be the script itself, a script it launches as python3 -I that an observed run of it
reads, a path of PINNED_READS, or a path of SHELL_NAMED_UNREAD, the named paths that the regenerate mode
does not read; each script it launches as python3 -I must be read by an observed run of it or be in
SHELL_NAMED_UNREAD; and each path of those 2 lists must be named.

Each registry entry must declare as sources what its command reads: source_problems requires each
observed input of the entry's run, the file its command runs and each path of PINNED_READS for its
script to be covered by a source of the entry or by a path of UNDECLARED_READS for its target, the reads
that are not hand-edited inputs of that target. A path of UNDECLARED_READS covers a read only when it is
that read, so a folder followed by /** there stands for a listing of that folder and not for the files
in it, except a folder of WHOLE_FOLDERS, which covers each path in it but those of HAND_EDITED. The
folders of WHOLE_FOLDERS are tools/vendor, each file of which tools/build-site.py checks against its
SHA256SUMS, and site/downloads, which holds the hand-maintained 11k and 8k renderings of the skill, the
files of HAND_EDITED, besides the downloads that the release tools and the registry's commands build. So
a new read of a file, in a folder that a listing names or a file of HAND_EDITED included, fails until
the entry declares it or UNDECLARED_READS lists it. source_problems also requires each key of
UNDECLARED_READS to be the target of an entry, each of its paths to cover a read of that entry's run,
each folder of WHOLE_FOLDERS to be a path of UNDECLARED_READS, each path of HAND_EDITED to be a regular
file in a folder of WHOLE_FOLDERS, and no path of UNDECLARED_READS for a target to be covered by a
source of its entry, or, for a folder of WHOLE_FOLDERS, to overlap one. So a source dropped from an
entry whose command reads it fails, even when another entry still declares it and the path filters
still cover it, and a stale key or path of UNDECLARED_READS fails.

WorkflowPathsTest requires both triggers of .github/workflows/gensrc-regenerate.yml, the workflow
that runs this file, to cover with their path filters .aiqt/gensrc.json, this file, that workflow,
SKILL, which this file reads for <date>, whether or not the registry gives it, each path of
FURTHER_INPUTS, each observed input of each run, each path of PINNED_READS for each
script that an entry runs without python3, and, for each registry entry, each source that its sources
list declares (a file as itself, a folder, written with a trailing slash, as the folder followed by
/**) and every repository file its command runs: the script after python3 or bash, or the command word
itself when it is a path. A filter covers a path when it names that file, or when it is a folder
followed by /** that holds the path. It also requires, in each trigger, that each filter covers at
least 1 of those paths, and that no filter is repeated or covered by another filter, so a filter that
no input explains, or a broad filter that would make a narrower one irrelevant, fails. A python3 -m
command is refused: this test runs python3 with -I, as the workflows launch Python, and -I keeps the
working folder off the module path, so such a command could not import a module of the repository. An
entry fails when its kind is not file, block or tree, the kinds that the registry's reader in
plugin/aiqt-guardrails-hooks/hooks/scripts/aiqt_hooks.py accepts, when its target is not a regular file
of the repository for a file or block entry, or a folder of it written with a trailing slash for a
tree entry, when its sources are not a nonempty list of plain repository paths, or when its command
runs no repository file or names a script or an option the test cannot resolve; so does a path that
holds a .. part, a backslash or a character that a path filter reads as a pattern (* ? + [ ] !), or
that is or passes through a symbolic link, since a filter on a link does not cover the file it leads
to. Each path of FURTHER_INPUTS must be a plain file of the repository or a plain folder of it
followed by /**, with no symbolic link on the way, and none may match a path that the registry gives:
it may not be that path, a folder followed by /** that holds it, or a path inside a folder followed by
/** that the registry gives, so the registry, not this file, keeps the inputs it lists. The test reads
the list items under paths: of each trigger as whole lines, so a commented filter does not count, and
requires them to equal the lists that PyYAML reads there; a negated filter (one that starts with !)
under either trigger fails, since it can cancel a filter that the test requires, and so does a filter
in a form other than a plain path or a plain folder followed by /**.

GateTest parses the workflow with the UniqueKeyLoader of tools/test-workflow-launch-isolation.py, as
tools/test-portable-text-sync-workflow.py does, and requires, besides a name, exactly: the plain
top-level keys name, on, permissions and jobs, in that order; under on:, a pull_request trigger that
holds only paths and a push trigger that holds only branches, exactly [main], and paths, so
branches, types, tags, paths-ignore or any other key under either trigger, or another trigger,
fails; permissions of contents: read; and 1 job, check, that holds only runs-on: ubuntu-latest and
steps, which are exactly 3 mappings: a checkout of actions/checkout pinned to a full 40-character
commit SHA with persist-credentials: false, then python3 -I tools/check-python-version.py, then python3
-I tools/test-gensrc-regenerate.py, each with nothing besides its name, uses and with or shell: bash
and run. It also requires every uses value at any depth of the workflow to be pinned to a full
40-character commit SHA. In the workflow and in UNFILTERED, it refuses each form that yaml11_forms
finds, on which PyYAML, a YAML 1.1 reader, and a YAML 1.2 reader differ as far as this file checks: a
mapping key that PyYAML does not read as a string, other than the plain top-level on, and a plain
value that PyYAML reads as a boolean but YAML 1.2 does not, such as yes, no, on or off. So an if: or
continue-on-error on the job or on a step, a time limit, an environment, a working folder, another
job or step, a checkout that keeps its credentials, takes another input or gives persist-credentials
as no or as a string, a uses value pinned to a tag, a branch or a short SHA, or a removed or altered
run of this file fails, and the job runs this file, whose unittest.main() runs every test here.
GateTest also requires the paths of both triggers to cover the paths that required_paths gives with
no observed input (the registry, this file, the workflow, SKILL, FURTHER_INPUTS, the paths that the
registry gives and PINNED_READS), which it checks with no command run. It requires UNFILTERED, a
workflow with no paths filter, to hold exactly the plain top-level keys name, on, permissions and
jobs, in that order, under exactly a bare pull_request and a push on main, and to run GateTest
(GATE_RUN) in exactly 1 step that holds nothing besides its name, shell: bash and run, in a job that
holds only runs-on: ubuntu-latest and steps. So a needs:, a strategy or matrix, an if:, a
continue-on-error, a time limit, an environment, defaults or concurrency on that job, an env,
defaults or concurrency on UNFILTERED, any key besides its name, shell and run on that step, and a
YAML 1.1 boolean key such as yes: in place of on: each fail. tools/run_all_checks.sh runs GATE_RUN
too. So a pull request that edits the workflow alone, whose paths may then leave that edit out, still
meets GateTest there, within the residuals below on UNFILTERED.

The purpose of these checks is to catch an accidental omission: a regenerate tool that starts reading a
file that the workflow does not cover, or a declared source dropped from the registry. They are not a
defence against a tool written to evade them. Residuals, each a path that passes:
- A mode that runs but does not regenerate its target, such as --check, passes; the drift gate of each
  target holds its bytes. The test does not require a command to write its target, since some tools
  leave an unchanged target unwritten and the shell writes its target by redirection.
- The copy holds no repository metadata folder, and the command runs with no GIT_ variable of the
  test's environment and with GIT_CEILING_DIRECTORIES naming the folder that holds the copy, which, as
  git's documentation states (not checked here), stops git's search for a repository above the copy,
  so a precondition that reads git, such as the refusal of tools/check-portable-text-sync.sh --update
  to record a new skill-source hash while a hand-maintained file or the short skill is unchanged, cannot
  fire in the copy. That command asks git only when the recorded hash differs from the skill source:
  while the 2 agree it passes here, and when they differ it fails here, since git finds no commit at
  HEAD, whatever a working tree would answer. tools/test-portable-text-release-date.sh tests the
  question in a repository of its own.
- Observation sees what a run reads with the repository as it stands: a file that a tool reads only on
  another branch of its code, a file that a tool only tests for with os.path.exists, os.stat or a
  similar call that opens nothing, and a file that does not exist yet are not observed.
- The kernel sees no read of a file that a process opens for writing too and reads only through a memory
  map. The hook records such an open by an observed launch when it names a path of the copy, and refuses
  an open of a folder of the copy, of one made in the run or of one that holds the copy, but it does not
  see such an open that reaches the file through a hard link or a new name made in the run, that a file
  action of os.posix_spawn or os.posix_spawnp makes, as the residual on those says, or relative to a
  folder descriptor that the launch did not open itself, such as one it inherits, or that it opened on a
  folder that, by its path and by its resolution, lies outside the copy and does not hold it, or through
  such a descriptor. A read through os.open with dir_fd relative to such a descriptor, such as one that
  an observed launch inherits or one that it opens through an inherited one, raises an open audit event
  that carries no dir_fd, so the hook records it by its path joined to the working folder and checks it
  as that path: such a read through a symbolic link of the copy, one whose .. parts leave the copy, or
  one of the checkout, and an open of a folder of the copy through such a descriptor, are not refused;
  the kernel still sees what it reads in the copy, within the limits above.
- An open that os.posix_spawn or os.posix_spawnp makes for the child through POSIX_SPAWN_OPEN in its
  file_actions raises no open audit event, and the hook reads only the program of such a call, so it does
  not see that open: a read through the descriptor that it gives the child, of a path through a symbolic
  link of the copy, of a path outside the copy or of the checkout, or of a file of the copy opened for
  writing too and read through a memory map, and a folder of the copy opened that way, are neither
  recorded nor refused; the kernel still sees what such a descriptor reads in the copy, within the limits
  above.
- The kernel sees no read made after the command exits, by a process that the command left running. It
  reports a file opened read-only and read only through a memory map only when it releases that open
  file, which it does not do while a descriptor or a map of that open file remains, or while a
  descriptor of it is in flight on a Unix socket, so not at a close call while a map of that open file
  remains: the open raises only IN_OPEN, which the watch does not ask for, and a read through the map
  raises no event. So a process that the command leaves running, that opens a file of the copy
  read-only and maps it while the command runs, and holds a descriptor or a map of that open file until
  the watch stops, reads the file unseen through a map of that open file, while the command runs and
  after it exits. Holding the map is enough: the process may close every descriptor of that open file
  while the command runs. Holding neither is enough too: a process that reads the file through a map
  of that open file while the command runs, releases the map, and sends a descriptor of that open file
  over a Unix socket with SCM_RIGHTS and closes it holds no descriptor or map of that open file, yet
  reads the file unseen when that descriptor stays in flight until the watch stops.
- The hook counts an open with O_PATH as a read, but on Linux 7.0.0-48-generic, the kernel on which it
  was observed, such an open raised no event that the watch saw, even when that open file was released
  before the watch stopped, so the kernel did not see a file that a process opened with O_PATH and
  closed. Such an open gives a descriptor with no access to the file's content, and a read of the file
  needs a new open of it.
- The kernel does not say which process made a read, so a read by the shell, by a program it runs or by
  a python3 that resolves outside the shim, of a file that an observed launch of the same run reads
  too, of the file that the command runs or of a path that PINNED_READS covers, is accounted for and
  passes; such a read adds no input that the filters must cover. A python3 launch that resolves outside
  the shim and reads nothing else of the copy is therefore not detected. A program started through a
  copy of _posixsubprocess made without the import system is not seen by the hook; the kernel still
  sees what it reads in the copy, within the limits above.
- A new interpreter runs without the hook when a module that the hook does not refuse starts it, such
  as a third-party extension module, or when an observed launch obtains _interpreters, _testcapi or
  _testinternalcapi without an import that raises the import audit event; the hook refuses each such
  import that it sees, by its name, so a subinterpreter started through _testcapi.run_in_subinterp or
  _testinternalcapi.run_in_subinterp_with_config fails only when that import is seen. The reads that
  such an interpreter makes outside the copy and the programs that it starts are not seen; the kernel
  still sees what it reads in the copy, within the limits above.
- The hook does not refuse sys.remote_exec, which Python 3.14 adds to ask another Python process to run a
  script, and records no such call: an observed launch can aim it at a process that the hook does not
  observe, such as the process that runs this file, so that, where the system lets 1 process trace
  another, the script runs there without the hook. That such a call succeeds where tracing is allowed is
  an inference, not verified here.
- A command whose first word is python3 runs here with -I whether or not the registry writes -I, so a
  command written without -I that fails when a maintainer runs it as written, because a file beside its
  tool shadows an import or a PYTHON* variable steers it, can pass here.
- Each observed process writes its records through a descriptor to its own log file, which the test
  reads after the run: a process that closes or replaces that descriptor, or removes or rewrites a
  log, hides the records it keeps out, such as a start or a refusal; the kernel still sees what it
  reads in the copy, within the limits above.
- The shim and OBSERVER are written for each run to a folder that the command can write to, and the test
  checks only that each program that Python starts is the shim by its path: a run that rewrites or
  replaces the shim or the observer script, such as to exec the interpreter without the hook, makes each
  later python3 launch that finds the shim run without the hook, as a python3 that resolves outside the
  shim does; the kernel still sees what it reads in the copy, within the limits above.
- A read of a path outside the copy that passes through no symbolic link of the copy is not checked,
  except a read by an observed launch of a path of the checkout that the copy was made from, outside
  the folder that holds the copy and the installation of this interpreter. The environment that the
  command inherits can name that checkout, as GITHUB_WORKSPACE does on GitHub, and the kernel watches
  only the copy, so a read of the checkout by a process that the hook does not observe, such as the
  shell, a program it runs or a python3 that resolves outside the shim, is not seen. The links that a
  path is checked against are those of the copy before the run, so a read through a link made in the
  run is refused when the path or its resolution lies in the copy, but not when .. parts after the link
  lead outside the copy.
- A write is not checked: the hook records no open for writing only, no removal and no rename, and the
  kernel sees only the reads and listings of the copy, so a run that writes, removes or renames a file
  outside the copy passes, a file of the checkout that the copy was made from included, which the
  environment can name, as GITHUB_WORKSPACE does on GitHub. The checks of this file that read the
  checkout after such a run, such as the registry, which each check reads afresh, and the workflow, which
  WorkflowPathsTest reads, then read what the run left there; the run of GateTest from UNFILTERED runs no
  command.
- A read through a symbolic link of the copy that leads outside the copy is refused only when the hook
  sees it: the kernel watches no link and nothing outside the copy, so such a read by a process that the
  hook does not observe, such as the shell or a program it runs, is not seen, and no path filter is
  required for the link itself, so a change of its target is not caught.
- A working folder that a process the hook does not observe enters through a symbolic link of the copy,
  such as by the shell's cd, that an observed launch enters through a descriptor that it did not open
  itself, such as one it inherits, or that it opened on a folder that, by its path and by its resolution,
  lies outside the copy and does not hold it, or through such a descriptor, or that an observed launch
  gives a process that it starts by calling _posixsubprocess.fork_exec itself, whose working folder the
  hook does not read, is seen only as its resolution, so a later read relative to it is recorded by its
  resolved path and is not refused.
- The shell and the programs it runs that are not python3 (dirname, find, sort, sha256sum, cut, tr, git,
  head, cmp, wc) are not observed by the hook; the kernel check holds their reads in the run, within the
  limits above, to the reads that it accounts for, as the residual on the kernel above says. A path that
  such a script reads only on another branch, builds at run time from a variable or a pattern without
  naming it, names only inside a quoted string that holds a space or a tab, outside a command
  substitution, or names as a folder with no slash is not compared. A path directly after a braced
  variable expansion, one of the special parameters $@, $*, $#, $?, $$ or $!, or a command substitution,
  such as ${root}/a.txt or $(pwd)/a.txt, names nothing when the slash directly follows the expansion; an
  ASCII letter or digit, an underscore, a dot or a hyphen directly after the expansion starts a word that
  is read as a path, such as x/a.txt in ${root}x/a.txt, which is compared only when that path exists. A
  path that such a script names directly after an unbraced expansion of a name, a digit or the special
  parameter $-, such as $root/a.txt, $1/a.txt or $-/a.txt, is compared as another path only when that
  path exists, the word after the $, up to the slash, taken as a folder; a path named in a here-document,
  in a quoted string that spans lines or in unquoted prose counts as named.
- A source that an entry declares and that its command does not read in the run can be dropped from
  the entry without failing. UNDECLARED_READS, WHOLE_FOLDERS, HAND_EDITED and PINNED_READS are kept by
  hand, so a pull request that moves a source from an entry to UNDECLARED_READS passes, and so does a
  new read of a file in a folder of WHOLE_FOLDERS other than a file of HAND_EDITED, such as a
  hand-maintained file added to site/downloads and not added to HAND_EDITED, which only review catches.
- GateTest and the paths check read the workflow and UNFILTERED as PyYAML, a YAML 1.1 reader, reads
  them, and refuse the key and boolean forms that yaml11_forms finds; that GitHub Actions reads them as
  YAML 1.2 does, and as PyYAML does in every other respect, such as a plain number that YAML 1.1 reads
  in base 60, is an inference, not checked. A pull request can edit the workflow, UNFILTERED and this
  file together, which only review catches.
- Of UNFILTERED, GateTest reads only its top-level keys, its triggers, the job that holds the GATE_RUN
  step and that step. An earlier step of that job runs first and can change the checkout, such as by
  restoring an older workflow or this file, or set the environment of the GATE_RUN step through
  GITHUB_ENV or GITHUB_PATH, such as a BASH_ENV or a PATH that leads to another python3, so that GateTest
  checks other files or does not run; only review catches such a step.
- The workflow is path-filtered, so it reports nothing on a pull request outside its paths, and the
  checks here that run the registry's commands run in CI only there. GateTest, which runs no command,
  runs from UNFILTERED as well and requires the paths to cover the workflow itself, so a pull request
  that edits the workflow is taken to start its run, as the GitHub residuals below say.
- What GitHub does is not checked here; each of these is an inference or GitHub's documentation, not
  verified: a workflow with no paths filter, such as UNFILTERED, runs on every pull request and push to
  main whatever files they change, and a path-filtered one runs when a changed file matches a filter of
  the version of the workflow that the pull request or push holds; a pull request's paths filter is
  compared with at most the first 300 changed files of its diff, so a pull request that changes more
  files can change a covered input without running the workflow; a skip directive such as [skip ci] in
  the head commit message skips the runs of the workflow and of UNFILTERED on pull_request and on push;
  a job or step that a condition, a needs: on a job that does not run or an empty matrix skips reports
  as skipped, which a required status check may count as passing, so GateTest refuses those forms on
  the job and the step that run GateTest in UNFILTERED; the job is named check, as the jobs of other
  workflows are, so a required status check named check may not single this gate out; a uses value
  pinned to a commit SHA can name a commit that exists only in a fork of the action's repository, and
  that the checkout's SHA is the release its comment names is not checked; a path filter that ends in
  /** is taken to match a path in its folder whose name starts with a dot; and persist-credentials:
  false is taken to keep the token out of the checkout's git configuration.
"""

from __future__ import annotations

import functools
import importlib.util
import json
import os
import re
import select
import shlex
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
REGISTRY = ".aiqt/gensrc.json"
WORKFLOW = ".github/workflows/gensrc-regenerate.yml"
THIS_FILE = "tools/test-gensrc-regenerate.py"
# The scan whose loader GateTest uses, loaded by its explicit path; it exits if PyYAML is missing.
ISOLATION_SCAN = "tools/test-workflow-launch-isolation.py"
spec = importlib.util.spec_from_file_location("workflow_launch_isolation", REPO / ISOLATION_SCAN)
isolation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(isolation)
yaml, UniqueKeyLoader = isolation.yaml, isolation.UniqueKeyLoader
# The extractor of the Released line, loaded by its explicit path, whose extract gives <date>.
RELEASE_DATE = "tools/skill-release-date.py"
spec = importlib.util.spec_from_file_location("skill_release_date", REPO / RELEASE_DATE)
release_date = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release_date)
# The patterns of .gitignore, as gitignore_patterns reads them. ignored_form reads each as git does: a
# pattern with no slash before its end matches a name at any depth, one with a slash at its start or in its
# middle matches the path from the repository root, and a trailing slash matches folders only. A line in any
# other form, such as one that holds a glob character, a backslash or a leading !, or one that starts or ends
# with a space, fails. A change to .gitignore fails until this follows it.
IGNORED = (".claude/settings.local.json", ".orch", "__pycache__/", "dist/")
# The files that each must have a path filter in both triggers of WORKFLOW besides the registry, this file,
# the workflow, the paths that the registry gives (its sources and the files its commands run), the observed
# inputs of each run and PINNED_READS: the files that the steps of WORKFLOW run before this file and the input
# they read; the scan that this file loads its loader from; the extractor that this file loads for <date>;
# .gitignore, which this file reads to copy the repository; site-src/release.json, which this file reads to
# fill the placeholders; and UNFILTERED, which GateTest reads to check that it runs GateTest. Each is a plain
# file of the repository or a plain folder of it followed by /**, with no symbolic link on the way, and none
# may be, hold or lie inside a path that the registry gives, as repeated_inputs reads them. This file also
# reads SKILL, for <date>; required_paths requires it in both triggers whether or not the registry gives it, so
# it is not here, where a path that the registry gives would fail.
SKILL = "cleanlanguage/skills/cleanlanguage/SKILL.md"
# The workflow with no paths filter that runs GateTest on every pull request and push to main, so that a pull
# request that edits WORKFLOW alone, whose paths filter may then leave that edit out, is still checked; and the
# exact run text of its step, which tools/run_all_checks.sh runs too.
UNFILTERED = ".github/workflows/workflow-isolation.yml"
GATE_RUN = f"python3 -I {THIS_FILE} GateTest"
FURTHER_INPUTS = (
    "tools/check-python-version.py",
    ".python-version",
    ISOLATION_SCAN,
    RELEASE_DATE,
    ".gitignore",
    "site-src/release.json",
    UNFILTERED,
)
# For each script that a registry command runs without python3, so that the observer sees only the python3
# launches it makes, the paths that the script reads itself or through the programs it runs that are not
# python3, as path filters: tools/check-portable-text-sync.sh --update hashes SKILL.md and the .md files that
# find lists under references/, reads the recorded hash with tr, and reads the 4 size-labelled files with head,
# cmp and wc; when the source hash has changed and --force is not given, git diff reads the 2 hand-maintained
# files and the short skill.
PINNED_READS = {
    "tools/check-portable-text-sync.sh": (
        "cleanlanguage/skills/cleanlanguage/SKILL.md",
        "cleanlanguage/skills/cleanlanguage-8k/SKILL.md",
        "cleanlanguage/skills/cleanlanguage/references/**",
        "tools/portable-text-skill-source.sha256",
        "site/downloads/cleanlanguage-instructions.md",
        "site/downloads/cleanlanguage-instructions-29k.md",
        "site/downloads/cleanlanguage-instructions-11k.md",
        "site/downloads/cleanlanguage-instructions-8k.md",
    ),
}
# For each script of PINNED_READS, the repository paths that its code, as code_lines reads it, names but that
# its regenerate mode does not read itself: release-notes/ and tools/release-notes-text.py, the checker that
# the script launches on them, are read only in the check mode, after --update has exited. A script that the
# code launches as python3 -I and that no observed run of it reads must be here.
SHELL_NAMED_UNREAD = {
    "tools/check-portable-text-sync.sh": (
        "release-notes/**",
        "tools/release-notes-text.py",
    ),
}
# The folders, as path filters, that a path of them in UNDECLARED_READS covers whole, each path in the folder
# but those of HAND_EDITED: the third-party code that the site tools load, each file of which tools/build-site.py
# checks against its SHA256SUMS, and the release downloads, which the release tools and the registry's commands
# build, apart from the files of HAND_EDITED.
WHOLE_FOLDERS = ("tools/vendor/**", "site/downloads/**")
# The hand-maintained files in a folder of WHOLE_FOLDERS, as tools/check-portable-text-sync.sh names them: the
# condensed renderings of the skill. No folder of WHOLE_FOLDERS covers them, so a read of one is covered only
# by a source of the entry or by UNDECLARED_READS naming it. Each must be a regular file in such a folder.
HAND_EDITED = ("site/downloads/cleanlanguage-instructions-11k.md", "site/downloads/cleanlanguage-instructions-8k.md")
# What the runs of tools/set-release-links.py and of tools/check-portable-text-sync.sh --update both read, through
# tools/build-site.py, which the first loads and the second runs, to build and check the site: that code and the
# checker it loads, the site's settings, release values and pin, the pages of site-src/pages/, the release
# downloads other than those of HAND_EDITED, and the vendored HTML parser. The site has no stylesheet of its own;
# a site-src/assets/site.css added later is a new read, which fails until a path here or a source names it.
SITE_BUILD_READS = (
    "tools/build-site.py",
    "tools/check-install-page.py",
    "tools/sitemap-config.json",
    ".baseline/pin.toml",
    "site-src/site.json",
    "site-src/release.json",
    "site-src/examples-commentary.json",
    "site-src/pages/home.html",
    "site-src/pages/about.html",
    "site-src/pages/standard.html",
    "site-src/pages/examples.html",
    "site-src/pages/patterns.html",
    "site-src/pages/install.html",
    "site-src/pages/verify.html",
    "site-src/pages/instructions.html",
    "site-src/pages/channels.html",
    "site-src/pages/checklist.html",
    "site-src/pages/demo.html",
    "site-src/pages/disclosure.html",
    "site-src/pages/license.html",
    "site-src/pages/404.html",
    "site/downloads/**",
    "tools/vendor/**",
)
# The pages of site/ that tools/build-site.py generates from site-src/pages/ and that the sitemap lists; the run
# of tools/set-release-links.py reads these and site/404.html.
SITE_PAGES = (
    "site/index.html",
    "site/about/index.html",
    "site/details/index.html",
    "site/examples/index.html",
    "site/patterns/index.html",
    "site/install/index.html",
    "site/verify/index.html",
    "site/for-ai/index.html",
    "site/channels/index.html",
    "site/checklist/index.html",
    "site/use/index.html",
    "site/disclosure/index.html",
    "site/license/index.html",
)
# For each registry target, as path filters, what the run of its entry's command reads (its observed inputs, the
# file it runs and the paths of PINNED_READS for a script run without python3) that the entry does not declare as
# a source: the code that the tool loads besides its own file, the files it reads that other tools generate or
# that only feed a check, and the target itself. Each path covers only the read that it is, a folder followed by
# /** standing for a listing of that folder, except a folder of WHOLE_FOLDERS, which covers each path in it but
# those of HAND_EDITED. source_problems requires each such read to be covered by a source of the entry or by a
# path here, each key here to be a registry target, each path here to cover a read of the run of its entry, and
# no path here to be covered by a source of the entry (or, for a folder of WHOLE_FOLDERS, to overlap one), so a
# source dropped from an entry whose command reads it fails, and so does a new read that nothing here names. A
# target that is not here has no such read.
UNDECLARED_READS = {
    "site/_redirects": (
        *SITE_BUILD_READS,
        *SITE_PAGES,
        "site/404.html",
        "site/_redirects",
        "site/_headers",
        "INSTALL.md",
        "tools/check-headers.py",
        "cleanlanguage/skills/cleanlanguage/SKILL.md",
        "cleanlanguage/skills/cleanlanguage/references/examples.md",
        "cleanlanguage/skills/cleanlanguage/references/context-modes.md",
        "cleanlanguage/skills/cleanlanguage/references/qa-checklist.md",
    ),
    "site/sitemap.xml": (
        *SITE_PAGES,
        "site/**",
        "site/sitemap.xml",
        "site-src/site.json",
        "tools/web_metadata.py",
    ),
    "tools/portable-text-skill-source.sha256": (
        *SITE_BUILD_READS,
        *HAND_EDITED,
        "cleanlanguage/skills/cleanlanguage-8k/SKILL.md",
        "tools/portable-text-skill-source.sha256",
        "tools/build-portable-text.py",
        "tools/skill-version.py",
        "tools/skill-release-date.py",
        "tools/skill-release-date-client.py",
    ),
}
# The options a regenerate command may give its interpreter before the script: those that OBSERVER follows,
# which refuses a launch with any other option. command_files refuses any other option too.
PYTHON_OPTIONS = ("-I", "-S")
BASH_OPTIONS = ("-e", "-u", "-x", "-eu", "--norc", "--noprofile")
# The characters that a path filter reads as a pattern, and the backslash; a path that holds one fails.
PATTERN_CHARACTERS = frozenset("*?+[]!\\")
# A path filter: a list item of a paths list, as a whole line.
PATH_ITEM = re.compile(r'      - "([^"\\]+)"')
TRIGGERS = ("pull_request", "push")
# The keys of each trigger, and the branches of push.
TRIGGER_KEYS = {"pull_request": {"paths"}, "push": {"branches", "paths"}}
TOP_KEYS = ["name", "on", "permissions", "jobs"]
# The tags that PyYAML gives a string and a boolean, and the spellings that YAML 1.2 also reads as a boolean.
STRING_TAG, BOOLEAN_TAG = "tag:yaml.org,2002:str", "tag:yaml.org,2002:bool"
YAML12_BOOLEANS = frozenset(("true", "True", "TRUE", "false", "False", "FALSE"))
# A uses value pinned to a full 40-character commit SHA, and the checkout that the first step must hold.
PINNED_USES = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_./-]+)?@[0-9a-f]{40}")
CHECKOUT = re.compile(r"actions/checkout@[0-9a-f]{40}")
# The steps of the job check, in order, each besides its name: the checkout, whose uses must match CHECKOUT
# and which holds nothing else but with: persist-credentials: false, as the sibling workflows set it, then the
# 2 runs.
STEPS = ({"uses": CHECKOUT.pattern, "with": {"persist-credentials": False}},
         {"shell": "bash", "run": "python3 -I tools/check-python-version.py"},
         {"shell": "bash", "run": f"python3 -I {THIS_FILE}"})
# A repository path that a line of a shell script names, at the root or in a folder, and a script that it
# launches as python3 -I.
# A launch gives python3 the options of PYTHON_OPTIONS in any order, -I among them, and may quote the script.
NAMED = re.compile(r"(?<![A-Za-z0-9_./-])[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]*)*")
LAUNCHED = re.compile(r"(?<![A-Za-z0-9_./-])python3((?: -[IS])+) (['\"]?)([A-Za-z0-9_.][A-Za-z0-9_.-]*"
                      r"(?:/[A-Za-z0-9_.-]+)*)\2(?![A-Za-z0-9_./-])")
# The inotify interface of Linux, through which observed_run sees, while the command runs, the reads of the files
# and the listings of the folders that the copy held before it, by any process and through any name, within the
# limits that the module docstring states: an event mask bit for a read of a file or a listing of a folder
# (IN_ACCESS), for a file opened without writing and closed (IN_CLOSE_NOWRITE), for a lost event (IN_Q_OVERFLOW)
# and for a folder (IN_ISDIR), the flags of each watch, and the fixed head of each event.
IN_ACCESS, IN_CLOSE_NOWRITE, IN_Q_OVERFLOW, IN_ISDIR = 0x1, 0x10, 0x4000, 0x40000000
IN_ONLYDIR, IN_DONT_FOLLOW = 0x01000000, 0x02000000
INOTIFY_EVENT = struct.Struct("iIII")
# The script that each observed python3 launch runs, after a first line that sets LOG, SHIM and REAL. It
# writes 1 JSON line for each event to its own log, LOG followed by a dot and its process id, so a file size
# limit that a tool sets for its children (tools/skill-release-date-client.py sets one) bounds only the log of
# that child: ["read", path], ["folder", path] for an open of a folder, and ["list", path], with path joined
# to the working folder and its .. parts kept, followed by real, the same path with each symbolic link on the
# way resolved as os.path.realpath gives it, when that differs from path with its .. parts applied (a listing
# through a descriptor as the path that /proc/self/fd gives for it); an open with O_PATH counts as a read,
# since its descriptor can lead to reads relative to it, and an open is of a folder when it names one and is
# read only with no O_CREAT or O_TRUNC, or has O_PATH, the opens that a folder admits; ["chdir", path], with
# real as above, for each change of the working folder by a path, through os.chdir or as the working folder of
# a process that subprocess starts; ["start", program] for each process that Python starts, including one
# that _posixsubprocess.fork_exec starts, with a program that subprocess or os.posix_spawnp names without a
# slash looked up on the PATH that they search (a name that is also a path in the working folder is kept as
# that path, so a posix_spawn of it is not taken for the shim), and, of the paths that fork_exec may try, the
# first that is an executable file; and ["unfollowed", reason] for a launch or a call that it cannot follow: a
# ctypes call, an import of _ctypes, an import of _interpreters, _testcapi or _testinternalcapi (each can start
# a new interpreter, which runs without the hook) or a fresh import of _posixsubprocess, os.system, and a
# listing through a descriptor that /proc/self/fd does not name.
OBSERVER = r'''
import _posixsubprocess, json, os, runpy, sys
args = sys.argv[1:]
options = []
while args and args[0].startswith("-") and args[0] != "-c":
    options.append(args.pop(0))
log = os.open(f"{LOG}.{os.getpid()}", os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)


def note(*record):
    os.write(log, (json.dumps(record) + "\n").encode("ascii"))


if "-I" not in options or not set(options) <= {"-I", "-S"} or not args or (args[0] == "-c" and len(args) < 2):
    note("unfollowed", "a python3 launch with the arguments " + repr(sys.argv[1:]))
    sys.exit(125)
if "-S" in options and not sys.flags.no_site:
    os.execv(REAL, [REAL, "-I", "-S", sys.argv[0], *sys.argv[1:]])


def located(value):
    value = os.fsdecode(value)
    path = os.path.join(os.getcwd(), value)
    try:
        real = os.path.realpath(value)
    except (OSError, ValueError):
        real = os.path.normpath(path)
    return (path,) if real == os.path.normpath(path) else (path, real)


def runnable(program):
    return os.path.isfile(program) and os.access(program, os.X_OK)


def found(word, env=None):
    word = os.fsdecode(word)
    if "/" in word:
        return word
    candidates = (os.path.join(os.fsdecode(folder), word) for folder in os.get_exec_path(env))
    return next((candidate for candidate in candidates if runnable(candidate)), word)


flagged = set()


def unfollowed(reason):
    if reason not in flagged:
        flagged.add(reason)
        note("unfollowed", reason)


fork_exec = _posixsubprocess.fork_exec


def observed_fork_exec(*arguments, **keywords):
    programs = arguments[1] if len(arguments) > 1 else None
    if not isinstance(programs, (list, tuple)) or not programs:
        unfollowed("a call of _posixsubprocess.fork_exec whose program it cannot read")
    else:
        programs = [os.fsdecode(program) for program in programs]
        note("start", next((program for program in programs if runnable(program)), programs[0]))
    return fork_exec(*arguments, **keywords)


_posixsubprocess.fork_exec = observed_fork_exec


def hook(event, details):
    if event == "open" and not isinstance(details[0], int):
        flags = details[2] if isinstance(details[2], int) else os.O_RDONLY
        opath = flags & getattr(os, "O_PATH", 0)
        if flags & os.O_ACCMODE != os.O_WRONLY or opath:
            folder = (opath or flags & os.O_ACCMODE == os.O_RDONLY and not flags & (os.O_CREAT | os.O_TRUNC)
                      ) and os.path.isdir(details[0])
            note("folder" if folder else "read", *located(details[0]))
    elif event in ("os.listdir", "os.scandir") and isinstance(details[0], int):
        try:
            named = os.readlink(f"/proc/self/fd/{details[0]}")
        except OSError:
            unfollowed("a listing through a file descriptor that /proc/self/fd does not name")
        else:
            note("list", named)
    elif event in ("os.listdir", "os.scandir"):
        note("list", *located("." if details[0] is None else details[0]))
    elif event.startswith("ctypes."):
        unfollowed("a call that raises the audit event " + event)
    elif event == "import" and details[0] in ("_ctypes", "_posixsubprocess", "_interpreters", "_testcapi",
                                              "_testinternalcapi"):
        unfollowed("an import of " + details[0])
    elif event == "os.chdir" and not isinstance(details[0], int):
        note("chdir", *located(details[0]))
    elif event == "subprocess.Popen":
        executable, argv = details[0], details[1]
        first = argv if isinstance(argv, (str, bytes)) else (argv[0] if argv else "")
        note("start", found(first if executable is None else executable, details[3]))
        if details[2] is not None and not isinstance(details[2], int):
            note("chdir", *located(details[2]))
    elif event == "os.posix_spawn":
        program = os.fsdecode(details[0])
        note("start", program if "/" in program or os.path.lexists(program) else found(program))
    elif event == "os.exec":
        note("start", os.fsdecode(details[0]))
    elif event == "os.spawn":
        note("start", os.fsdecode(details[1]))
    elif event == "os.system":
        note("unfollowed", "a call that raises the audit event " + event)


sys.executable = SHIM
sys.addaudithook(hook)
if args[0] == "-c":
    sys.argv = ["-c", *args[2:]]
    exec(compile(args[1], "<string>", "exec"), {"__name__": "__main__", "__builtins__": __builtins__})
else:
    sys.argv = args
    runpy.run_path(args[0], run_name="__main__")
'''


def entries() -> list:
    return json.loads((REPO / REGISTRY).read_text(encoding="utf-8"))["generated"]


def released_date(skill: str) -> str | None:
    """The date of the Released line of the skill text, the line directly after its first Version: line, as
    extract of tools/skill-release-date.py reads it, or None when no line looks like a Released key. Raises
    ValueError, as that extractor does, for a text that breaks its rules, such as a date that is not a real
    calendar date, a second Released line or a Version: line that is not a bare X.Y.Z."""
    return release_date.extract(skill)


def filled_commands(found: list | None = None, skill: str | None = None) -> list:
    """The regenerate command of each entry of found, by default a fresh read of the registry, in order, with
    <version> and <sha256> taken from site-src/release.json and <date> from the skill text, by default SKILL
    read with universal newlines, as released_date reads it. Raises ValueError when a command takes <date> and
    the skill has no such line, which tools/check-portable-text-sync.sh allows at or below its undated
    baseline, or a Released line that released_date refuses."""
    release = json.loads((REPO / "site-src/release.json").read_text(encoding="utf-8"))
    values = {"<version>": release["version"], "<sha256>": release["checksum"]}
    try:
        released = released_date((REPO / SKILL).read_text(encoding="utf-8") if skill is None else skill)
        reason = "the skill has no Released line"
    except ValueError as error:
        released, reason = None, f"the skill's Released line is refused: {error}"
    if released is not None:
        values["<date>"] = released
    commands = []
    for entry in entries() if found is None else found:
        command = entry["regenerate"]
        for placeholder, value in values.items():
            command = command.replace(placeholder, value)
        if "<date>" in command:
            raise ValueError(f"{entry['regenerate']!r} takes <date>, but {reason}")
        commands.append(command)
    return commands


def repository_path(word: str, root: Path = REPO, folder: bool = False) -> str:
    """The path of word relative to root, which must name a file, or with folder a folder, inside root: word
    holds no .. part, no backslash and no character of PATTERN_CHARACTERS, and neither the path nor any folder
    on the way to it is a symbolic link. Raises ValueError otherwise."""
    parts = [part for part in word.split("/") if part not in ("", ".")]
    if not parts or word.startswith("/") or ".." in parts or PATTERN_CHARACTERS & set(word):
        raise ValueError(f"{word!r} is not a plain path inside the repository")
    current = root
    for index, part in enumerate(parts):
        current = current / part
        if current.is_symlink():
            raise ValueError(f"{word!r} passes through the symbolic link {'/'.join(parts[:index + 1])!r}")
    if not (current.is_dir() if folder else current.is_file()):
        raise ValueError(f"{word!r} is not a {'folder' if folder else 'file'} in the repository")
    try:
        current.resolve().relative_to(root.resolve())
    except ValueError:
        raise ValueError(f"{word!r} resolves outside the repository") from None
    return "/".join(parts)


def command_files(command, root: Path = REPO) -> list:
    """The repository files that command runs: the script after python3 or bash, or the command word itself
    when it is a path. Raises ValueError when the command is not a string, runs a python3 -m module, runs no
    repository file, or names an option or a script that does not resolve."""
    if not isinstance(command, str):
        raise ValueError(f"the command {command!r} is not a string")
    argv = shlex.split(command)
    if not argv:
        raise ValueError("empty command")
    if argv[0] not in ("python3", "bash"):
        if "/" not in argv[0]:
            raise ValueError(f"{argv[0]!r} is neither python3, bash nor a repository path")
        return [repository_path(argv[0], root)]
    options = PYTHON_OPTIONS if argv[0] == "python3" else BASH_OPTIONS
    rest = argv[1:]
    while rest and rest[0] in options:
        rest = rest[1:]
    if argv[0] == "python3" and rest[:1] == ["-m"]:
        raise ValueError(f"{command!r} runs a python3 -m module, which the -I launch cannot import from the "
                         "repository")
    if not rest or rest[0].startswith("-"):
        raise ValueError(f"{command!r} runs no repository file that this test can resolve")
    return [repository_path(rest[0], root)]


def source_filters(entry: dict, root: Path = REPO) -> list:
    """The path filter for each source that entry declares: a file as itself, and a folder, written with a
    trailing slash, as the folder followed by /**. Raises ValueError when sources is not a nonempty list of
    strings or a source does not resolve as repository_path requires."""
    sources = entry.get("sources")
    if not isinstance(sources, list) or not sources or not all(isinstance(source, str) for source in sources):
        raise ValueError(f"sources {sources!r} is not a nonempty list of paths")
    return [repository_path(source, root, folder=True) + "/**" if source.endswith("/")
            else repository_path(source, root) for source in sources]


def entry_target(entry: dict, root: Path = REPO) -> str:
    """The target of entry, as repository_path requires it: for an entry of kind file or block, a regular file
    of the repository, and for one of kind tree, a folder of it written with a trailing slash, returned with
    that slash. These are the kinds and target forms that the registry's reader accepts. Raises ValueError
    otherwise."""
    kind, target = entry.get("kind"), entry.get("target")
    if kind not in ("file", "block", "tree"):
        raise ValueError(f"the kind {kind!r} is not file, block or tree")
    if not isinstance(target, str):
        raise ValueError(f"the target {target!r} is not a path")
    if (kind == "tree") != target.endswith("/"):
        raise ValueError(f"the target {target!r} of a {kind} entry {'lacks' if kind == 'tree' else 'has'} a "
                         "trailing slash")
    if kind == "tree":
        return repository_path(target[:-1], root, folder=True) + "/"
    return repository_path(target, root)


def registry_paths(found: list, root: Path = REPO) -> list:
    """The path filters that the registry entries found give: the sources of each and the files its command
    runs. Raises ValueError, naming the entry, when an entry is not a mapping, its kind or target is not one
    that entry_target accepts, another entry has the same target, or a path does not resolve."""
    paths, targets = [], []
    for index, entry in enumerate(found):
        try:
            if not isinstance(entry, dict):
                raise ValueError("it is not a mapping")
            target = entry_target(entry, root)
            if target in targets:
                raise ValueError(f"the target {target!r} is the target of an earlier entry")
            targets.append(target)
            paths.extend(source_filters(entry, root))
            paths.extend(command_files(entry.get("regenerate"), root))
        except ValueError as error:
            raise ValueError(f"entry {index}: {error}") from None
    return list(dict.fromkeys(paths))


def filter_form(path: str) -> tuple:
    """(folder, plain path) for a path filter written as a plain path or as a plain folder followed by /**, the
    forms of FURTHER_INPUTS and of registry_paths. Raises ValueError for any other form: an empty, . or .. part,
    a leading or trailing slash, a backslash or a character of PATTERN_CHARACTERS besides the final /**."""
    if not isinstance(path, str):
        raise ValueError(f"{path!r} is not a path")
    folder = path.endswith("/**")
    body = path[:-3] if folder else path
    if not body or any(part in ("", ".", "..") for part in body.split("/")) or PATTERN_CHARACTERS & set(body):
        raise ValueError(f"{path!r} is neither a plain path nor a plain folder followed by /**")
    return folder, body


def covers(wider: str, path: str) -> bool:
    """Whether the path filter wider matches every path that path, a file or a folder followed by /**, stands
    for: wider names that file, or wider is a folder followed by /** that holds path."""
    (wider_folder, wider_body), (path_folder, path_body) = filter_form(wider), filter_form(path)
    if wider_folder:
        return path_body.startswith(wider_body + "/") or (path_folder and path_body == wider_body)
    return not path_folder and path_body == wider_body


def overlaps(first: str, second: str) -> bool:
    """Whether path filters first and second, as filter_form reads them, can match a common path: they name the
    same path, or one is a folder followed by /** and the other names that folder or a path inside it."""
    (first_folder, first_body), (second_folder, second_body) = filter_form(first), filter_form(second)
    return (first_body == second_body or (first_folder and second_body.startswith(first_body + "/"))
            or (second_folder and first_body.startswith(second_body + "/")))


def repeated_inputs(found: list, root: Path = REPO, further: tuple = FURTHER_INPUTS) -> list:
    """Each path of further that overlaps a path that the registry entries found give: the same path, a folder
    followed by /** that holds it, or a path inside a folder followed by /** that the registry gives. Raises
    ValueError when any path of further is not in a form that filter_form reads, whatever the registry gives."""
    for path in further:
        filter_form(path)
    given = registry_paths(found, root)
    return [path for path in further if any(overlaps(path, other) for other in given)]


def further_input(path: str, root: Path = REPO) -> str:
    """path, a path of FURTHER_INPUTS, when it is a regular file of root, or a folder of root followed by /**,
    with no symbolic link on the way, as repository_path requires. Raises ValueError otherwise, so a link, a
    folder written without /** and a file written with /** each fail."""
    folder, body = filter_form(path)
    repository_path(body, root, folder=folder)
    return path


def command_scripts(found: list, root: Path = REPO) -> list:
    """The script of each entry whose command does not start with python3, which the observer does not follow
    itself, in registry order."""
    scripts = []
    for entry in found:
        command = entry.get("regenerate") if isinstance(entry, dict) else None
        if isinstance(command, str) and shlex.split(command)[:1] != ["python3"]:
            scripts.extend(command_files(command, root))
    return list(dict.fromkeys(scripts))


def pinned_reads(found: list, root: Path = REPO, pinned: dict = PINNED_READS) -> list:
    """The paths of pinned for each script that the entries found run without python3. Raises ValueError when
    pinned does not list such a script."""
    paths = []
    for script in command_scripts(found, root):
        if script not in pinned:
            raise ValueError(f"{script} runs without python3, so the observer does not see what it reads itself, "
                             "and PINNED_READS does not list it")
        paths.extend(pinned[script])
    return list(dict.fromkeys(paths))


def code_text(line: str, start: int = 0, close: str | None = None) -> tuple:
    """(code, end) for a line of a shell script from start: the line with its comment left out, a comment
    starting at a # outside quotes that starts a word, and with the text of each quoted string that holds a
    space or a tab left out, apart from each command substitution, $( ) or ` `, in a double-quoted string,
    which is read as code; end is the index after close, the parenthesis or backquote that ends a command
    substitution, or the length of the line. A quoted string that does not end on the line runs to its end."""
    out, index, depth = [], start, 0
    while index < len(line):
        char = line[index]
        if close and char == close and not depth:
            return "".join(out), index + 1
        if char == "#" and (index == 0 or line[index - 1] in " \t;&|()"):
            break
        if char == "\\":
            out.append(line[index:index + 2])
            index += 2
            continue
        if char in "'\"":
            quoted, index = quoted_text(line, index)
            out.append(quoted)
            continue
        depth += (char == "(") - (char == ")" and depth > 0)
        out.append(char)
        index += 1
    return "".join(out), len(line)


def quoted_text(line: str, start: int) -> tuple:
    """(text, end) for the quoted string that opens at start of line: the string, quotes included, when it
    holds no space or tab outside a command substitution, and otherwise only the code of each command
    substitution in it; end is the index after its closing quote, or the length of the line."""
    quote, index, literal, body, substitutions = line[start], start + 1, [], [], []
    while index < len(line) and line[index] != quote:
        if quote == '"' and (line.startswith("$(", index) or line[index] == "`"):
            opening, close = ("$(", ")") if line[index] == "$" else ("`", "`")
            code, index = code_text(line, index + len(opening), close)
            substitutions.append(code)
            body.append(f"{opening}{code}{close}")
            continue
        step = 2 if quote == '"' and line[index] == "\\" else 1
        literal.append(line[index:index + step])
        body.append(line[index:index + step])
        index += step
    if set(" \t") & set("".join(literal)):
        return "".join(f" {code} " for code in substitutions), index + 1
    return quote + "".join(body) + quote, index + 1


def code_lines(text: str) -> list:
    """The code of each line of a shell script text, as code_text reads it."""
    return [code_text(line)[0] for line in text.split("\n")]


def named_paths(text: str, root: Path = REPO) -> set:
    """The path filters for the files and folders of root that the shell script text names in its code, as
    code_lines reads it, at the root or in a folder: a file as itself and a folder as the folder followed by
    /**. A named path that does not exist in root, a word with no slash that names a folder that is not a
    symbolic link, such as a folder's name in prose, and a word that names the working folder itself, such as
    ., do not count; one that holds a .. part or is or passes through a symbolic link raises ValueError."""
    found = set()
    for line in code_lines(text):
        for word in NAMED.findall(line):
            bare = "/" not in word
            word = word.rstrip("/")
            if not [part for part in word.split("/") if part not in ("", ".")] or not os.path.lexists(root / word):
                continue
            if bare and (root / word).is_dir() and not (root / word).is_symlink():
                continue
            folder = (root / word).is_dir() and not (root / word).is_symlink()
            path = repository_path(word, root, folder=folder)
            found.add(path + "/**" if folder else path)
    return found


def shell_problems(script: str, text: str, root: Path = REPO, pinned: tuple = (), unread: tuple = (),
                   observed: tuple = ()) -> list:
    """What keeps pinned, the reads listed for script, and unread, its named paths that it does not read, from
    accounting exactly for the text of script, given observed, the observed inputs of the runs of script: each
    path that the text names must be script itself, a script that it launches as python3 -I and that observed
    holds, a path of pinned or a path of unread; each script that it launches as python3 -I must be in observed
    or in unread, so a launch that resolves python3 outside the observer fails; each path of pinned and of
    unread must be named; and pinned and unread must not share a path."""
    named = named_paths(text, root)
    launched = {repository_path(word, root) for line in code_lines(text)
                for options, _, word in LAUNCHED.findall(line) if "-I" in options.split()}
    for path in (*pinned, *unread):
        filter_form(path)
    followed = launched & set(observed)
    problems = [f"{script} names {path}, which is neither the script, a python3 -I launch that a run of it is "
                "observed to make, a path of PINNED_READS nor a path of SHELL_NAMED_UNREAD"
                for path in sorted(named - followed - {script} - set(pinned) - set(unread))]
    problems += [f"{script} launches {path} as python3 -I, but no observed run of it reads {path}, so the launch "
                 "either resolves python3 outside the observer or is not made in the regenerate mode, and "
                 "SHELL_NAMED_UNREAD does not list it" for path in sorted(launched - set(observed) - set(unread))]
    problems += [f"{path} is listed for {script}, which does not name it" for path in sorted(
        (set(pinned) | set(unread)) - named)]
    problems += [f"{path} is in both PINNED_READS and SHELL_NAMED_UNREAD for {script}"
                 for path in sorted(set(pinned) & set(unread))]
    return problems


def undeclared_covers(path: str, read: str, whole: tuple = WHOLE_FOLDERS, hand: tuple = HAND_EDITED) -> bool:
    """Whether path, a path of UNDECLARED_READS, covers read, an observed input or a path filter of a read: a
    folder of whole covers each path in it but those of hand, as covers reads it, and any other path covers only
    the read that it is, so a folder followed by /** stands for a listing of that folder and not for the files
    in it."""
    if path in whole:
        return covers(path, read) and read not in hand
    return filter_form(path) == filter_form(read)


def source_problems(found: list, runs: tuple, root: Path = REPO, undeclared: dict = UNDECLARED_READS,
                    pinned: dict = PINNED_READS, whole: tuple = WHOLE_FOLDERS,
                    hand_edited: tuple = HAND_EDITED) -> list:
    """What keeps the sources that each registry entry of found declares from accounting for what its command
    reads, given runs, the observed runs of found in the same order: each observed input of the run, the file
    that the command runs and each path of pinned for the script that it runs without python3 must be covered by
    a source of the entry or, as undeclared_covers reads it with hand_edited, by a path of undeclared for its
    target; each key of undeclared must be the target of an entry, each of its paths must cover such a read of
    that entry's run, each folder of whole must be a path of undeclared, and each path of hand_edited must be a
    regular file of root in a folder of whole, with no symbolic link on the way, as plain_file reads it; and no
    path of undeclared for a target may be covered by a source of its entry, or, for a folder of whole, overlap
    one. Raises ValueError when found and runs differ in length or an entry does not resolve as registry_paths
    requires."""
    if len(found) != len(runs):
        raise ValueError(f"{len(found)} entries but {len(runs)} observed runs")
    problems, targets = [], []
    for entry, run in zip(found, runs):
        target, sources = entry_target(entry, root), source_filters(entry, root)
        targets.append(target)
        own = command_files(entry.get("regenerate"), root)
        hand = pinned.get(own[0], ()) if shlex.split(entry["regenerate"])[:1] != ["python3"] else ()
        other = undeclared.get(target, ())
        reads = list(dict.fromkeys([*run["reads"], *own, *hand]))
        problems += [f"UNDECLARED_READS lists {path} for {target}, whose entry declares the source {source}"
                     for path in other for source in sources
                     if (overlaps(path, source) if path in whole else covers(source, path))]
        problems += [f"UNDECLARED_READS lists {path} for {target}, which covers no read of the run of its entry"
                     for path in other if not any(undeclared_covers(path, read, whole, hand_edited) for read in reads)]
        problems += [f"the command of the entry for {target} reads {path}, which neither a source of that entry "
                     f"nor UNDECLARED_READS for {target} covers" for path in reads
                     if not any(covers(source, path) for source in sources)
                     and not any(undeclared_covers(wider, path, whole, hand_edited) for wider in other)]
    problems += [f"UNDECLARED_READS lists {target}, which is not the target of a registry entry"
                 for target in undeclared if target not in targets]
    problems += [f"WHOLE_FOLDERS lists {path}, which no path of UNDECLARED_READS is" for path in whole
                 if not any(path in paths for paths in undeclared.values())]
    problems += [f"HAND_EDITED lists {path}, which is not a regular file in a folder of WHOLE_FOLDERS"
                 for path in hand_edited if not (any(covers(folder, path) for folder in whole)
                                                 and plain_file(path, root))]
    return problems


def plain_file(path: str, root: Path = REPO) -> bool:
    """Whether path is a regular file of root as repository_path requires, with no symbolic link on the way to
    it, a folder on the way included."""
    try:
        repository_path(path, root)
    except ValueError:
        return False
    return True


def yaml11_forms(node, top: bool = True, seen: set | None = None) -> list:
    """Each form in the composed YAML node on which PyYAML, which reads YAML 1.1, and a YAML 1.2 reader may
    differ, of those this file checks: a mapping key that PyYAML does not read as a string, such as yes, a
    number or a merge key, other than the plain top-level key on, and a plain value that PyYAML reads as a
    boolean but that is not spelled as a YAML 1.2 boolean (true or false, in lower, title or upper case), such
    as yes, no, on or off."""
    seen = set() if seen is None else seen
    if id(node) in seen:
        return []
    seen.add(id(node))
    found = []
    if isinstance(node, yaml.MappingNode):
        for key, value in node.value:
            plain_on = top and isinstance(key, yaml.ScalarNode) and key.value == "on" and key.style is None
            if not (isinstance(key, yaml.ScalarNode) and key.tag == STRING_TAG or plain_on):
                found.append(f"the key {getattr(key, 'value', key)!r}, which PyYAML reads as {key.tag}, not a string")
            found.extend(yaml11_forms(value, False, seen))
    elif isinstance(node, yaml.SequenceNode):
        for item in node.value:
            found.extend(yaml11_forms(item, False, seen))
    elif node.tag == BOOLEAN_TAG and node.style is None and node.value not in YAML12_BOOLEANS:
        found.append(f"the value {node.value!r}, which PyYAML reads as a boolean and YAML 1.2 as a string")
    return found


def parse(text: str) -> dict:
    """The workflow, parsed with UniqueKeyLoader. Raises ValueError for a character other than a line feed
    outside printable ASCII, text that is not 1 YAML document that the loader accepts, top-level keys other
    than the plain keys of TOP_KEYS in that order, or a form that yaml11_forms finds."""
    bad = re.search(r"[^\x20-\x7e\n]", text)
    if bad:
        raise ValueError(f"the workflow holds {bad.group()!r}, outside printable ASCII")
    try:
        doc = yaml.load(text, Loader=UniqueKeyLoader)
        node = yaml.compose(text, Loader=UniqueKeyLoader)
    except yaml.YAMLError as error:
        raise ValueError(f"the workflow cannot be parsed: {error}") from None
    keys = [(key.value, key.style) for key, _ in node.value] if isinstance(node, yaml.MappingNode) else None
    if keys != [(key, None) for key in TOP_KEYS]:
        raise ValueError(f"the top-level keys are {keys}, not the plain keys {TOP_KEYS}")
    forms = yaml11_forms(node)
    if forms:
        raise ValueError(f"the workflow holds {forms}, on which YAML 1.1 and YAML 1.2 differ")
    return doc


def trigger_paths(text: str) -> dict:
    """The path filters of each trigger of the workflow text: the list items under the trigger's paths:
    line, each a whole line, skipping blank and comment lines and ending at the first line of another
    form. Raises ValueError when the on: block, a trigger or its paths line is missing or repeated."""
    lines = text.split("\n")
    starts = [index for index, line in enumerate(lines) if line == "on:"]
    if len(starts) != 1:
        raise ValueError(f"{len(starts)} lines 'on:'")
    block = lines[starts[0] + 1:]
    end = next((index for index, line in enumerate(block) if line and not line.startswith((" ", "#"))), len(block))
    block = block[:end]
    found = {}
    for trigger in TRIGGERS:
        heads = [index for index, line in enumerate(block) if line == f"  {trigger}:"]
        if len(heads) != 1:
            raise ValueError(f"{len(heads)} lines '  {trigger}:'")
        body = block[heads[0] + 1:]
        end = next((index for index, line in enumerate(body)
                    if line.strip() and not line.lstrip().startswith("#") and not line.startswith("    ")), len(body))
        body = body[:end]
        heads = [index for index, line in enumerate(body) if line == "    paths:"]
        if len(heads) != 1:
            raise ValueError(f"{len(heads)} lines '    paths:' under {trigger}")
        items = []
        for line in body[heads[0] + 1:]:
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            item = PATH_ITEM.fullmatch(line)
            if item is None:
                break
            items.append(item.group(1))
        found[trigger] = items
    return found


def workflow_filters(text: str) -> dict:
    """The path filters of each trigger of the workflow text, as trigger_paths reads them. Raises ValueError
    unless, as parse reads the text, on: holds exactly the triggers of TRIGGERS, each holding exactly the keys
    of TRIGGER_KEYS, the branches of push are exactly [main], and the paths of each trigger are a list equal
    to the items that trigger_paths reads, none of them negated."""
    on = parse(text)[True]
    if not isinstance(on, dict) or set(on) != set(TRIGGERS):
        raise ValueError(f"on: is {on!r}, not exactly the triggers {list(TRIGGERS)}")
    listed = trigger_paths(text)
    for trigger in TRIGGERS:
        value = on[trigger]
        if not isinstance(value, dict) or set(value) != TRIGGER_KEYS[trigger]:
            raise ValueError(f"{trigger} is {value!r}, not exactly the keys {sorted(TRIGGER_KEYS[trigger])}")
        if trigger == "push" and value["branches"] != ["main"]:
            raise ValueError(f"the branches of push are {value['branches']!r}, not exactly [main]")
        if value["paths"] != listed[trigger]:
            raise ValueError(f"the paths of {trigger}, {value['paths']!r}, are not its list items read as whole "
                             f"lines, {listed[trigger]!r}")
        negated = [path for path in listed[trigger] if path.startswith("!")]
        if negated:
            raise ValueError(f"{trigger} holds the negated filters {negated!r}, which can cancel a required filter")
        for path in listed[trigger]:
            filter_form(path)
    return listed


def required_paths(found: list, root: Path = REPO, observed: tuple = ()) -> list:
    """The paths that each trigger must cover: the registry, this file, the workflow, SKILL, each path of
    FURTHER_INPUTS, the paths that the registry entries found give, the paths of PINNED_READS for each script
    that they run without python3, and the observed inputs observed."""
    return list(dict.fromkeys([REGISTRY, THIS_FILE, WORKFLOW, SKILL, *FURTHER_INPUTS, *registry_paths(found, root),
                               *pinned_reads(found, root), *observed]))


def missing_paths(text: str, found: list, root: Path = REPO, observed: tuple = ()) -> list:
    """(trigger, path) for each path of required_paths that no filter of a trigger of the workflow text covers.
    Raises ValueError when an entry gives a path that does not resolve, workflow_filters refuses the text, or a
    filter is not in a form that filter_form reads."""
    required = required_paths(found, root, observed)
    listed = workflow_filters(text)
    return [(trigger, path) for trigger in TRIGGERS for path in required
            if not any(covers(wider, path) for wider in listed[trigger])]


def unexplained_filters(text: str, found: list, root: Path = REPO, observed: tuple = ()) -> list:
    """(trigger, filter, reason) for each filter of a trigger of the workflow text that is repeated, that
    another filter of the trigger covers, or that covers no path of required_paths."""
    required = required_paths(found, root, observed)
    listed = workflow_filters(text)
    problems = []
    for trigger in TRIGGERS:
        filters = listed[trigger]
        for index, path in enumerate(filters):
            wider = [other for other in filters if other != path and covers(other, path)]
            if path in filters[:index]:
                problems.append((trigger, path, "repeated"))
            elif wider:
                problems.append((trigger, path, f"covered by {wider[0]}"))
            elif not any(covers(path, need) for need in required):
                problems.append((trigger, path, "covers no required path"))
    return problems


def unpinned_uses(node) -> list:
    """Each uses value at any depth of the parsed workflow node that is not a string pinned to a full
    40-character commit SHA, as PINNED_USES reads it."""
    found = []
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "uses" and not (isinstance(value, str) and PINNED_USES.fullmatch(value)):
                found.append(value)
            found.extend(unpinned_uses(value))
    elif isinstance(node, list):
        for item in node:
            found.extend(unpinned_uses(item))
    return found


def gate_problems(doc: dict) -> list:
    """What keeps the parsed workflow from being exactly the gate: a name, permissions of exactly contents:
    read, every uses value pinned to a full 40-character commit SHA, and exactly 1 job, check, holding only
    runs-on: ubuntu-latest and steps, which are exactly the 3 mappings of STEPS in order, each besides its name,
    the checkout's uses matching CHECKOUT and its with holding only persist-credentials: false."""
    problems = [f"the uses value {value!r} is not pinned to a full 40-character commit SHA"
                for value in unpinned_uses(doc)]
    if not isinstance(doc.get("name"), str):
        problems.append(f"the name is {doc.get('name')!r}, not a string")
    if doc.get("permissions") != {"contents": "read"}:
        problems.append(f"the permissions are {doc.get('permissions')!r}, not exactly contents: read")
    jobs = doc.get("jobs")
    if not isinstance(jobs, dict) or list(jobs) != ["check"]:
        return problems + [f"the jobs are {jobs!r}, not exactly check"]
    job = jobs["check"]
    if not isinstance(job, dict) or set(job) != {"runs-on", "steps"}:
        return problems + [f"the job check is {job!r}, not exactly runs-on and steps"]
    if job["runs-on"] != "ubuntu-latest":
        problems.append(f"the job check runs on {job['runs-on']!r}, not ubuntu-latest")
    steps = job["steps"]
    if not isinstance(steps, list) or len(steps) != len(STEPS) or not all(isinstance(step, dict) for step in steps):
        return problems + [f"the steps are {steps!r}, not exactly {len(STEPS)} mappings"]
    for index, (step, wanted) in enumerate(zip(steps, STEPS)):
        rest = {key: value for key, value in step.items() if key != "name"}
        if not isinstance(step.get("name"), str):
            problems.append(f"step {index} has the name {step.get('name')!r}, not a string")
        if "uses" in wanted:
            held = (set(rest) == {"uses", "with"} and isinstance(rest["uses"], str)
                    and CHECKOUT.fullmatch(rest["uses"]) is not None and isinstance(rest["with"], dict)
                    and set(rest["with"]) == {"persist-credentials"} and rest["with"]["persist-credentials"] is False)
        else:
            held = rest == wanted
        if not held:
            problems.append(f"step {index} holds {rest!r}, not exactly {wanted!r}")
    return problems


def unfiltered_problems(text: str) -> list:
    """What keeps the workflow text of UNFILTERED from running GateTest on every pull request and push to main:
    it must hold exactly the plain top-level keys of TOP_KEYS, in that order, so no env, defaults or
    concurrency; its triggers must be exactly a bare pull_request and a push on branch main, with no paths or
    other filter; exactly 1 step must hold, besides its name, only shell: bash and run: GATE_RUN, so it holds
    no if:, continue-on-error, env or working folder; the job that holds that step must hold only runs-on:
    ubuntu-latest and steps, so no needs:, strategy or matrix, if:, continue-on-error, time limit, env,
    defaults or concurrency, any of which can skip, cancel or alter it; and it must hold no form that
    yaml11_forms finds, such as a yes: that PyYAML reads as on:. Raises ValueError when the text is not 1 YAML
    document that UniqueKeyLoader accepts."""
    try:
        doc = yaml.load(text, Loader=UniqueKeyLoader)
        node = yaml.compose(text, Loader=UniqueKeyLoader)
    except yaml.YAMLError as error:
        raise ValueError(f"{UNFILTERED} cannot be parsed: {error}") from None
    if not isinstance(doc, dict) or not isinstance(node, yaml.MappingNode):
        return [f"{UNFILTERED} is not a mapping"]
    problems = [f"{UNFILTERED} holds {form}" for form in yaml11_forms(node)]
    keys = [(getattr(key, "value", None), getattr(key, "style", None)) for key, _ in node.value]
    if keys != [(key, None) for key in TOP_KEYS]:
        problems.append(f"the top-level keys of {UNFILTERED} are {keys}, not the plain keys {TOP_KEYS}")
    if doc.get(True) != {"pull_request": None, "push": {"branches": ["main"]}}:
        problems.append(f"the triggers of {UNFILTERED} are {doc.get(True)!r}, not exactly a bare pull_request and "
                        "a push on main")
    jobs = doc.get("jobs") if isinstance(doc.get("jobs"), dict) else {}
    holding = [(name, job) for name, job in jobs.items() if isinstance(job, dict) and isinstance(job.get("steps"), list)
               for step in job["steps"] if isinstance(step, dict)
               and {key: value for key, value in step.items() if key != "name"} == {"shell": "bash", "run": GATE_RUN}]
    if len(holding) != 1:
        problems.append(f"{UNFILTERED} holds {len(holding)} steps that run {GATE_RUN!r} with only a name, shell: "
                        "bash and run, not exactly 1")
    for name, job in holding:
        if set(job) != {"runs-on", "steps"} or job["runs-on"] != "ubuntu-latest":
            problems.append(f"the job {name!r} of {UNFILTERED}, which runs {GATE_RUN!r}, holds "
                            f"{ {key: value for key, value in job.items() if key != 'steps'}!r}, not only runs-on: "
                            "ubuntu-latest and steps")
    return problems


def ignored_form(pattern: str) -> tuple:
    """(anchored, path, folders only) for a line of .gitignore, read as git reads it: anchored when a slash
    stands at its start or in its middle, and folders only when it ends in a slash. Raises ValueError for a
    form that this does not read: an empty path, a leading !, a backslash, a glob character, or an empty,
    . or .. part."""
    if not pattern or pattern.startswith("!") or set("\\*?[") & set(pattern):
        raise ValueError(f"{pattern!r} is not a .gitignore form that this test reads")
    folders = pattern.endswith("/")
    body = pattern[:-1] if folders else pattern
    anchored = "/" in body
    path = body[1:] if body.startswith("/") else body
    if not path or any(part in ("", ".", "..") for part in path.split("/")):
        raise ValueError(f"{pattern!r} is not a .gitignore form that this test reads")
    return anchored, path, folders


def gitignore_patterns(text: str) -> list:
    """The patterns of a .gitignore text, in order, read as git reads them: each line ends at a line feed, a
    line whose first character is # is a comment, and an empty line matches nothing. Raises ValueError for a
    text whose reading by git this does not follow exactly: a last line with no line feed, a character outside
    printable ASCII, a line that starts or ends with a space, or a pattern that ignored_form refuses."""
    if text and not text.endswith("\n"):
        raise ValueError("the last line of .gitignore has no line feed")
    patterns = []
    for number, line in enumerate(text.split("\n")[:-1], 1):
        bad = re.search(r"[^\x20-\x7e]", line)
        if bad:
            raise ValueError(f".gitignore line {number} holds {bad.group()!r}, outside printable ASCII")
        if line != line.strip(" "):
            raise ValueError(f".gitignore line {number}, {line!r}, starts or ends with a space")
        if line and not line.startswith("#"):
            ignored_form(line)
            patterns.append(line)
    return patterns


def ignore(directory: str, names: list, patterns: tuple = IGNORED, base: Path = REPO) -> set:
    """The names in directory that the copy of base leaves out: .git at any depth, and each name that a
    pattern of patterns matches, as ignored_form reads it."""
    forms = [ignored_form(pattern) for pattern in patterns]
    relative = Path(directory).resolve().relative_to(base)
    skip = set()
    for name in names:
        full = os.path.join(directory, name)
        is_dir = os.path.isdir(full) and not os.path.islink(full)
        path = (relative / name).as_posix()
        if name == ".git":
            skip.add(name)
        for anchored, matched, folders in forms:
            if (is_dir or not folders) and (path == matched if anchored else name == matched):
                skip.add(name)
    return skip


def tree(root: Path) -> tuple:
    """(regular files, folders, symbolic links) of root, as paths relative to root; the folders hold ''."""
    files, folders, links = set(), {""}, set()
    for directory, subfolders, names in os.walk(root):
        relative = Path(directory).relative_to(root).as_posix()
        prefix = "" if relative == "." else relative + "/"
        for name in subfolders + names:
            full = os.path.join(directory, name)
            if os.path.islink(full):
                links.add(prefix + name)
            elif os.path.isdir(full):
                folders.add(prefix + name)
            elif os.path.isfile(full):
                files.add(prefix + name)
    return files, folders, links


class KernelReads:
    """The reads that any process makes of the files and folders of root that exist at construction, seen through
    the Linux inotify interface from construction until stop: each file read, or opened without writing, other
    than with O_PATH, and closed with that open file released before stop, and each folder listed, as paths
    relative to root (the root as ''). Its watches ask for neither IN_OPEN nor IN_CLOSE_WRITE, a read through a
    memory map raises no event, and IN_CLOSE_NOWRITE comes only when the kernel releases an open file, which it
    does not do while a descriptor or a map of that open file remains, or while a descriptor of it is in flight
    on a Unix socket, so it sees no read of a file opened for writing too and read only through a memory map, and
    sees a read of a file opened read-only and read only through a memory map only when that open file is
    released before stop. It watches each of folders, which must be the folders of root, and each of files, which
    must be its regular files; a watch follows its inode, so a read through a hard link made later or after a rename
    is seen as a read of the path that the file had at construction. It reads its events on a thread, so the queue
    is drained while the run goes on. Raises OSError when inotify is not available or a folder or file cannot be
    watched."""

    def __init__(self, root: Path, folders: set, files: set):
        import ctypes
        libc = ctypes.CDLL(None, use_errno=True)
        try:
            init, add = libc.inotify_init1, libc.inotify_add_watch
        except AttributeError:
            raise OSError("the inotify interface is not available, so the reads of a run cannot be seen") from None
        self.fd = init(os.O_CLOEXEC)
        if self.fd < 0:
            raise OSError(ctypes.get_errno(), "inotify_init1 failed")
        self.paths, self.watched, self.files, self.folders, self.overflow = {}, {}, set(), set(), False
        self.failure = None
        try:
            for folder in sorted(folders):
                wd = add(self.fd, os.fsencode(root / folder), IN_ACCESS | IN_CLOSE_NOWRITE | IN_ONLYDIR | IN_DONT_FOLLOW)
                if wd < 0:
                    raise OSError(ctypes.get_errno(), f"inotify_add_watch failed for {folder or '.'!r}")
                self.paths[wd] = folder
            for path in sorted(files):
                wd = add(self.fd, os.fsencode(root / path), IN_ACCESS | IN_CLOSE_NOWRITE | IN_DONT_FOLLOW)
                if wd < 0:
                    raise OSError(ctypes.get_errno(), f"inotify_add_watch failed for {path!r}")
                self.watched[wd] = path
            self.stop_read, self.stop_write = os.pipe()
        except BaseException:
            os.close(self.fd)
            raise
        self.thread = threading.Thread(target=self.drain, daemon=True)
        self.thread.start()

    def drain(self):
        try:
            poller = select.poll()
            for fd in (self.fd, self.stop_read):
                poller.register(fd, select.POLLIN)
            while True:
                ready = {fd for fd, _ in poller.poll()}
                if self.fd in ready:
                    self.parse(os.read(self.fd, 1 << 16))
                elif self.stop_read in ready:
                    return
        except BaseException as error:
            self.failure = error

    def parse(self, data: bytes):
        offset = 0
        while offset < len(data):
            wd, mask, _, length = INOTIFY_EVENT.unpack_from(data, offset)
            name = os.fsdecode(data[offset + INOTIFY_EVENT.size:offset + INOTIFY_EVENT.size + length].rstrip(b"\0"))
            offset += INOTIFY_EVENT.size + length
            folder = self.paths.get(wd)
            if mask & IN_Q_OVERFLOW:
                self.overflow = True
            elif wd in self.watched:
                if mask & (IN_ACCESS | IN_CLOSE_NOWRITE):
                    self.files.add(self.watched[wd])
            elif folder is None:
                continue
            elif not name and mask & IN_ISDIR and mask & IN_ACCESS:
                self.folders.add(folder)
            elif name and not mask & IN_ISDIR:
                self.files.add(f"{folder}/{name}" if folder else name)

    def stop(self) -> tuple:
        """(files read, folders listed, whether an event was lost), once every event has been read. Raises OSError
        when the thread that reads the events stopped on an error, so a run is never judged on part of them."""
        os.write(self.stop_write, b"x")
        self.thread.join()
        for fd in (self.fd, self.stop_read, self.stop_write):
            os.close(fd)
        if self.failure is not None:
            raise OSError(f"the inotify reader stopped on {self.failure!r}, so the reads of the run cannot be checked")
        return self.files, self.folders, self.overflow


def link_on_the_way(path: str, root: Path, links: set) -> str | None:
    """The first symbolic link of links, a path relative to root, that path, an absolute path whose .. parts are
    kept, passes on its way, reading each leading part of it with its .. parts applied, or None. So a path that
    leaves the copy through .. after a link of the copy names the link, wherever its .. parts lead."""
    parts = path.split("/")
    for end in range(2, len(parts) + 1):
        prefix = Path(os.path.normpath("/".join(parts[:end])))
        if root in prefix.parents and prefix.relative_to(root).as_posix() in links:
            return prefix.relative_to(root).as_posix()
    return None


def observed_run(command: str, base: Path = REPO, pinned: dict = PINNED_READS) -> dict:
    """Runs command in a fresh copy of base, as the module docstring says, with each python3 launch that finds
    the shim observed and the reads in the copy that KernelReads sees. Returns the command, the argv run, the
    exit status, standard output and standard error, the observed inputs as path filters in the order of the
    logs, and the problems that the observation finds, among them each file or folder that the kernel saw read
    and that neither an observed input, the file that the command runs nor a path of pinned for the script that
    it runs without python3 covers."""
    base = base.resolve()
    argv = shlex.split(command)
    try:
        own = command_files(command, base)
    except ValueError:
        own = []
    hand = pinned.get(own[0], ()) if own and argv[:1] != ["python3"] else ()
    with tempfile.TemporaryDirectory() as name:
        place = Path(name).resolve()
        root = place / "repo"
        shutil.copytree(base, root, symlinks=True, ignore=lambda directory, names: ignore(directory, names,
                                                                                        IGNORED, base))
        files, folders, links = tree(root)
        watch = place / "observe"
        watch.mkdir()
        log, script, shim = watch / "log", watch / "observe.py", watch / "python3"
        script.write_text(f"LOG, SHIM, REAL = {str(log)!r}, {str(shim)!r}, {sys.executable!r}\n{OBSERVER}",
                          encoding="utf-8")
        shim.write_text(f'#!/bin/sh\nexec {shlex.quote(sys.executable)} -I {shlex.quote(str(script))} "$@"\n',
                        encoding="utf-8")
        shim.chmod(0o755)
        if argv[:1] == ["python3"]:
            argv = [str(shim), *argv[1:]] if argv[1:2] == ["-I"] else [str(shim), "-I", *argv[1:]]
        env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        env.update(PATH=f"{watch}{os.pathsep}{os.environ.get('PATH', os.defpath)}", GIT_CEILING_DIRECTORIES=str(place))
        kernel = KernelReads(root, folders, files)
        try:
            run = subprocess.run(argv, cwd=root, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                 timeout=600)
        finally:
            seen_files, seen_folders, overflow = kernel.stop()
        events = [json.loads(line) for each in sorted(watch.glob("log.*"))
                  for line in each.read_text(encoding="ascii").splitlines()]
    reads, problems = [], []
    # The folders whose paths a read of the checkout may name without failing: the folder that holds the copy, in
    # case it lies in the checkout, and the installation of this interpreter, whose files every launch reads.
    prefixes = (sys.prefix, sys.exec_prefix, sys.base_prefix, sys.base_exec_prefix)
    exempt = [place, *{Path(prefix) for prefix in prefixes}, *{Path(prefix).resolve() for prefix in prefixes}]
    if overflow:
        problems.append(f"{command!r} lost kernel read events, so its reads cannot be checked")
    for kind, path, *real in events:
        if kind == "unfollowed":
            problems.append(f"{command!r} made {path}, which the observer does not follow")
            continue
        if kind == "start":
            if path != str(shim):
                problems.append(f"{command!r} started {path!r} from Python, which the observer does not follow")
            continue
        verb = "enters" if kind == "chdir" else "reads"
        through = link_on_the_way(path, root, links)
        if through:
            shown = path[len(str(root)) + 1:] if path.startswith(f"{root}/") else path
            problems.append(f"{command!r} {verb} {shown} through the symbolic link {through}")
            continue
        value = os.path.normpath(path)
        real = real[0] if real else value
        inside = [each for each in (value, real) if Path(each) == root or root in Path(each).parents]
        if not inside:
            if kind == "folder" and any(root.is_relative_to(each) for each in (value, real)):
                problems.append(f"{command!r} opens the folder {value}, which holds the copy, through which the "
                                "observer does not follow reads relative to a descriptor")
            elif kind != "chdir" and any(Path(each).is_relative_to(base) and not any(
                    Path(each).is_relative_to(other) for other in exempt) for each in (value, real)):
                problems.append(f"{command!r} reads {value}, a path of the checkout that the copy was made from, "
                                "which the kernel does not watch")
            continue
        word = Path(value).relative_to(root).as_posix() if value in inside else value
        if real != value:
            problems.append(f"{command!r} {verb} {word} through a symbolic link, which resolves to {real}")
        elif kind == "read" and word in files:
            reads.append(word)
        elif kind == "folder" or (kind == "read" and (word == "." or word in folders)):
            problems.append(f"{command!r} opens the folder {word}, through which the observer does not follow "
                            "reads relative to a descriptor")
        elif kind == "list" and word in folders:
            reads.append(word + "/**")
    # An observed read accounts only for itself, so a listing that an observed launch makes does not account for a
    # read of a file in the folder; a path of hand accounts for each path that it covers.
    for path in sorted(seen_files & files):
        if path not in reads and path not in own and not any(covers(wider, path) for wider in hand):
            problems.append(f"{command!r} reads {path}, which neither an observed python3 launch, the file that "
                            "the command runs nor PINNED_READS accounts for")
    for folder in sorted(seen_folders & folders):
        if not folder:
            problems.append(f"{command!r} lists the repository root, which no path filter covers")
        elif folder + "/**" not in reads and not any(covers(wider, folder + "/**") for wider in hand):
            problems.append(f"{command!r} lists {folder}, which neither an observed python3 launch nor "
                            "PINNED_READS accounts for")
    return {"command": command, "argv": argv, "returncode": run.returncode, "stdout": run.stdout,
            "stderr": run.stderr, "reads": list(dict.fromkeys(reads)), "problems": list(dict.fromkeys(problems))}


@functools.cache
def observations() -> tuple:
    """The observed run of each regenerate command, in registry order, run once for every test here."""
    return tuple(observed_run(command) for command in filled_commands())


def observed_paths() -> tuple:
    """The observed inputs of every regenerate command."""
    return tuple(dict.fromkeys(path for run in observations() for path in run["reads"]))


def script_reads(script: str) -> tuple:
    """The observed inputs of the regenerate commands that run script."""
    return tuple(dict.fromkeys(path for run in observations() if command_files(run["command"]) == [script]
                               for path in run["reads"]))


def edited(text: str, old: str, new: str) -> str:
    if old not in text:
        raise AssertionError(f"{old!r} is not in the workflow")
    return text.replace(old, new, 1)


def without(text: str, path: str) -> str:
    """The workflow text with the filter for path removed from both triggers; fails unless it is in both."""
    line = f'      - "{path}"\n'
    if text.count(line) != 2:
        raise AssertionError(f"{path!r} is not a filter of both triggers")
    return text.replace(line, "")


def run_problems(run: dict) -> list:
    """What fails an observed run of a regenerate command: a nonzero exit status, each problem that the
    observation finds, and, for a command whose first word is python3, no observed input, since the shim then
    read nothing, not even the script; a script run without python3 may launch no python3 and observe none."""
    problems = [f"exit status {run['returncode']}"] if run["returncode"] != 0 else []
    problems += run["problems"]
    if shlex.split(run["command"])[:1] == ["python3"] and not run["reads"]:
        problems.append(f"{run['command']!r} runs python3, but no input of it is observed")
    return problems


def failure(run: dict) -> str:
    return (f"{run['argv']!r} exited {run['returncode']}\n--- stdout ---\n{run['stdout']}\n--- stderr ---\n"
            f"{run['stderr']}")


class RegenerateTest(unittest.TestCase):

    def test_ignored_matches_gitignore(self):
        text = (REPO / ".gitignore").read_text(encoding="utf-8")
        self.assertEqual(sorted(gitignore_patterns(text)), sorted(IGNORED))

    def test_control_gitignore_is_read_exactly(self):
        # Negative control: a line whose reading by git this test does not follow fails, a line whose first
        # character is # is a comment, and an added pattern no longer equals IGNORED.
        text = (REPO / ".gitignore").read_text(encoding="utf-8")
        for mutated in (" " + text.replace("\n", "\n ", text.count("\n") - 1), text + "  #site/\n",
                        text + "site/ \n", text + "site/\r\n", text + "\tsite/\n", text.rstrip("\n"),
                        text + "*.log\n", text + "\\#site/\n"):
            with self.subTest(mutated=mutated), self.assertRaises(ValueError):
                gitignore_patterns(mutated)
        self.assertEqual(gitignore_patterns(text + "#site/\n\n"), gitignore_patterns(text))
        self.assertNotEqual(sorted(gitignore_patterns(text + "site/\n")), sorted(IGNORED))

    def test_each_ignored_line_is_a_form_that_ignore_reads(self):
        for pattern in IGNORED:
            with self.subTest(pattern=pattern):
                ignored_form(pattern)

    def test_control_ignore_reads_each_form_as_git_does(self):
        # Negative control: a form that ignored_form does not read fails, and a pattern anchored at the root, one
        # with a slash in its middle, a folder pattern and a name pattern each match only what git matches.
        for pattern in ("", "!keep", "*.log", "a\\b", "a[bc]", "/", "a//b", "a/../b", "./a"):
            with self.subTest(pattern=pattern), self.assertRaises(ValueError):
                ignored_form(pattern)
        with tempfile.TemporaryDirectory() as name:
            base = Path(name).resolve()
            for folder in ("dist", "sub/dist", "sub/build", ".git", ".claude", "sub/.claude"):
                (base / folder).mkdir(parents=True)
            for path in ("build", "x.txt", "sub/x.txt", ".claude/settings.local.json",
                         "sub/.claude/settings.local.json"):
                (base / path).write_text("", encoding="utf-8")
            patterns = ("/dist/", "build/", ".claude/settings.local.json", "x.txt")
            for folder, skipped in (("", {"dist", "x.txt", ".git"}), ("sub", {"build", "x.txt"}),
                                    (".claude", {"settings.local.json"}), ("sub/.claude", set())):
                directory = base / folder
                with self.subTest(folder=folder):
                    self.assertEqual(ignore(str(directory), os.listdir(directory), patterns, base), skipped)

    def test_every_regenerate_command_runs(self):
        runs = observations()
        self.assertTrue(runs)
        for index, run in enumerate(runs):
            with self.subTest(index=index, command=run["command"]):
                self.assertEqual(run_problems(run), [], failure(run))
        # The runs are those of the command of each entry of a fresh read of the registry, its placeholders
        # filled, in registry order: a skipped entry or another command fails here.
        expected = filled_commands()
        self.assertTrue(expected)
        self.assertEqual([run["command"] for run in runs], expected)

    def test_control_the_date_is_the_released_line_after_the_version_line(self):
        # Negative control: <date> is the Released line directly after the first Version: line, read as
        # tools/skill-release-date.py reads it: a Released line elsewhere, a second one, a key spelled otherwise, a
        # date that is not a real calendar date and a Version: line that is not a bare X.Y.Z each raise, and a line
        # break that only str.splitlines reads, such as a vertical tab, ends no line, so the text has no Released
        # line. A skill with no such line, or with one that is refused, fails only a command that takes <date>.
        skill = "# Skill\nVersion: 1.0.0  \nReleased: 2002-02-02\n"
        self.assertEqual(released_date(skill), "2002-02-02")
        for text in ("Version: 1.0.0\n", "Version: 1.0.0\x0bReleased: 2002-02-02\n",
                     "Version: 1.0.0\x1cReleased: 2002-02-02\n"):
            with self.subTest(text=text):
                self.assertIsNone(released_date(text))
        refused = ("Released: 2001-01-01\nVersion: 1.0.0\n", "Version: 1.0.0\n\nReleased: 2002-02-02\n",
                   "No version\nReleased: 2002-02-02\n", "Version: 1.0.0\nReleased: 2026-02-30\n",
                   "Version: 1.0\nReleased: 2002-02-02\n",
                   "Version: 1.0.0\nReleased: 2002-02-02\nReleased: 2003-03-03\n",
                   "Version: 1.0.0\nreleased: 2002-02-02\n")
        for text in refused:
            with self.subTest(text=text), self.assertRaises(ValueError):
                released_date(text)
        dated = {"regenerate": "python3 tools/set-release-links.py --date <date>"}
        plain = {"regenerate": "python3 tools/build-portable-text.py"}
        self.assertEqual(filled_commands([dated], skill), ["python3 tools/set-release-links.py --date 2002-02-02"])
        for text in ("Version: 1.0.0\n", *refused):
            with self.subTest(text=text):
                self.assertEqual(filled_commands([plain], text), [plain["regenerate"]])
                with self.assertRaises(ValueError):
                    filled_commands([plain, dated], text)

    def test_each_entry_declares_the_sources_that_its_command_reads(self):
        self.assertEqual(source_problems(entries(), observations()), [])

    def test_control_a_source_dropped_from_its_entry_fails(self):
        # Negative control: SKILL.md and references/ dropped from the sources of the 29k entry, which other entries
        # still declare, and tools/sitemap_engine.py dropped from the sources of its entry each pass the workflow
        # pin and fail here; so does a read that UNDECLARED_READS no longer lists, a path of UNDECLARED_READS that
        # a source of its entry covers, and a folder of WHOLE_FOLDERS there that overlaps a source.
        found, runs = entries(), observations()
        text = (REPO / WORKFLOW).read_text(encoding="utf-8")
        skill = "cleanlanguage/skills/cleanlanguage/"
        twin = "site/downloads/cleanlanguage-instructions-29k.md"
        for target, dropped, needles in (
                (twin, (skill + "SKILL.md", skill + "references/"),
                 (f"reads {skill}SKILL.md, ", f"reads {skill}references/**, ")),
                ("site/sitemap.xml", ("tools/sitemap_engine.py",), ("reads tools/sitemap_engine.py, ",))):
            with self.subTest(target=target):
                mutated = [dict(entry, sources=[source for source in entry["sources"] if source not in dropped])
                           if entry["target"] == target else entry for entry in found]
                self.assertNotEqual(mutated, found)
                self.assertEqual(missing_paths(text, mutated, REPO, observed_paths()), [])
                problems = source_problems(mutated, runs)
                for needle in needles:
                    self.assertTrue(any(needle in problem for problem in problems), problems)
        redirects = tuple(path for path in UNDECLARED_READS["site/_redirects"] if path != "tools/build-site.py")
        for undeclared, whole, needle in (
                (dict(UNDECLARED_READS, **{"site/_redirects": redirects}), WHOLE_FOLDERS,
                 "reads tools/build-site.py, "),
                (dict(UNDECLARED_READS, **{twin: (skill + "SKILL.md",)}), WHOLE_FOLDERS,
                 f"UNDECLARED_READS lists {skill}SKILL.md for {twin}, whose entry"),
                (dict(UNDECLARED_READS, **{twin: (skill + "**",)}), WHOLE_FOLDERS + (skill + "**",),
                 f"UNDECLARED_READS lists {skill}** for {twin}, whose entry")):
            with self.subTest(needle=needle):
                problems = source_problems(found, runs, REPO, undeclared, PINNED_READS, whole)
                self.assertTrue(any(needle in problem for problem in problems), problems)

    def test_control_undeclared_reads_name_each_read_and_nothing_stale(self):
        # Negative control: a new read of a file in a folder that UNDECLARED_READS lists only as a listing, or that
        # held hand-edited files and was once listed whole, fails, and the real reads of the files of HAND_EDITED
        # by the run of tools/check-portable-text-sync.sh --update are covered only by UNDECLARED_READS naming
        # them, never by their folder of WHOLE_FOLDERS, while a read of another file in such a folder passes, as
        # the residuals say; a key that is not a registry target, a path that covers no read of its entry's run, a
        # folder of WHOLE_FOLDERS that no entry lists, and a path of HAND_EDITED that is not a file in such a folder
        # each fail; and a source in a folder whose listing UNDECLARED_READS names, or one moved there from
        # UNDECLARED_READS, passes.
        found, runs = entries(), observations()
        targets = [entry["target"] for entry in found]
        for target, read, fails in (("site/_redirects", "site-src/new-redirect-input.json", True),
                                    ("site/_redirects", "site/robots.txt", True),
                                    ("site/sitemap.xml", "site/robots.txt", True),
                                    ("tools/portable-text-skill-source.sha256", "site-src/pages/new.html", True),
                                    ("site/_redirects", "site/downloads/new-release.zip", False),
                                    ("site/_redirects", "tools/vendor/new.py", False)):
            with self.subTest(target=target, read=read):
                index = targets.index(target)
                mutated = tuple(dict(run, reads=[*run["reads"], read]) if number == index else run
                                for number, run in enumerate(runs))
                problems = source_problems(found, mutated)
                self.assertEqual(any(f"reads {read}, " in problem for problem in problems), fails, problems)
        recorded = "tools/portable-text-skill-source.sha256"
        unlisted = dict(UNDECLARED_READS, **{recorded: tuple(
            path for path in UNDECLARED_READS[recorded] if path not in HAND_EDITED)})
        for undeclared, whole, hand, needle in (
                (unlisted, WHOLE_FOLDERS, HAND_EDITED, f"reads {HAND_EDITED[0]}, "),
                (unlisted, WHOLE_FOLDERS, HAND_EDITED, f"reads {HAND_EDITED[1]}, "),
                (dict(UNDECLARED_READS, **{"site/old.xml": ("site/old.xml",)}), WHOLE_FOLDERS, HAND_EDITED,
                 "UNDECLARED_READS lists site/old.xml, which is not the target of a registry entry"),
                (dict(UNDECLARED_READS, **{"site/sitemap.xml": (*UNDECLARED_READS["site/sitemap.xml"],
                                                                "tools/check-headers.py")}), WHOLE_FOLDERS, HAND_EDITED,
                 "UNDECLARED_READS lists tools/check-headers.py for site/sitemap.xml, which covers no read"),
                (UNDECLARED_READS, WHOLE_FOLDERS + ("site-src/pages/**",), HAND_EDITED,
                 "WHOLE_FOLDERS lists site-src/pages/**, which no path"),
                (UNDECLARED_READS, WHOLE_FOLDERS, HAND_EDITED + ("site-src/site.json",),
                 "HAND_EDITED lists site-src/site.json, which is not a regular file in a folder"),
                (UNDECLARED_READS, WHOLE_FOLDERS, HAND_EDITED + ("site/downloads/absent.md",),
                 "HAND_EDITED lists site/downloads/absent.md, which is not a regular file in a folder")):
            with self.subTest(needle=needle):
                problems = source_problems(found, runs, REPO, undeclared, PINNED_READS, whole, hand)
                self.assertTrue(any(needle in problem for problem in problems), problems)
        release, headers = "site-src/release.json", "site/_headers"
        moved = dict(UNDECLARED_READS, **{"site/_redirects": tuple(
            path for path in UNDECLARED_READS["site/_redirects"] if path != release)})
        declared = [dict(entry, sources=[*entry["sources"], release]) if entry["target"] == "site/_redirects"
                    else dict(entry, sources=[*entry["sources"], headers]) if entry["target"] == "site/sitemap.xml"
                    else entry for entry in found]
        self.assertEqual(source_problems(declared, runs, REPO, moved), [])
        problems = source_problems(declared, runs)
        self.assertTrue(any(f"lists {release} for site/_redirects, whose entry" in problem for problem in problems),
                        problems)

    def test_control_a_hand_edited_file_behind_a_folder_link_fails(self):
        # Negative control: a path of HAND_EDITED that reaches a regular file through a symbolic link to a folder
        # fails, though Path.is_file() accepts it and the path itself is not a link, while the same file reached
        # with no link on the way passes.
        with tempfile.TemporaryDirectory() as name:
            root = Path(name).resolve()
            (root / "site/downloads/real").mkdir(parents=True)
            (root / "site/downloads/real/a.md").write_text("", encoding="utf-8")
            (root / "site/downloads/linked").symlink_to("real", target_is_directory=True)
            whole = ("site/downloads/**",)
            for path, fails in (("site/downloads/real/a.md", False), ("site/downloads/linked/a.md", True)):
                with self.subTest(path=path):
                    self.assertTrue((root / path).is_file() and not (root / path).is_symlink())
                    problems = source_problems([], (), root, {"site/out.txt": whole}, {}, whole, (path,))
                    needle = f"HAND_EDITED lists {path}, which is not a regular file"
                    self.assertEqual(any(needle in problem for problem in problems), fails, problems)

    def test_each_interpreter_option_that_a_command_may_give_is_followed(self):
        # Each option that command_files accepts before the script is one that the observer follows.
        with tempfile.TemporaryDirectory() as name:
            base = Path(name).resolve()
            (base / "tools").mkdir()
            (base / "tools/mod.py").write_text("", encoding="utf-8")
            for option in PYTHON_OPTIONS:
                with self.subTest(option=option):
                    command = f"python3 {option} tools/mod.py"
                    self.assertEqual(command_files(command, base), ["tools/mod.py"])
                    run = observed_run(command, base, {})
                    self.assertEqual((run["returncode"], run["problems"]), (0, []), failure(run))

    def test_control_refused_command_fails(self):
        # Negative control: a command that names a mode its tool refuses fails the same runner, and the failure
        # message holds the exit status and the tool's standard error.
        with self.assertRaises(self.failureException) as caught:
            self.assert_runs("python3 tools/build-portable-text.py --embed")
        self.assertIn(" exited 1\n", str(caught.exception))
        self.assertIn("unknown arguments --embed", str(caught.exception))

    def test_control_the_observer_follows_each_python3_launch_that_finds_the_shim(self):
        # Negative control: the observer records a file that a tool reads, a folder it lists, a module it loads
        # by its path, and the reads of a child that it starts as sys.executable, of a child with -I -S -c, of a
        # child under a file size limit below the size of its parent's log, of a python3 that a shell script
        # launches, and of a child that Python starts by the bare name python3, which its PATH lookup finds as the
        # shim, or that os.posix_spawnp starts by that name; it leaves out a file that the run wrote first; and a
        # launch without -I, a python3 -m launch, a process that Python starts other than python3, through
        # os.posix_spawnp included, os.system, a new interpreter, which runs without the hook, and a read through
        # a symbolic link each fail the run.
        with tempfile.TemporaryDirectory() as name:
            base = Path(name).resolve()
            files = {
                "data/a.txt": "", "data/b.txt": "", "data/c.txt": "", "data/d.txt": "", "data/e.txt": "",
                "tools/helper.py": "VALUE = 1\n",
                "tools/reader.py": (
                    "import importlib.util, os, subprocess, sys\n"
                    "open('data/a.txt').read()\n"
                    "os.listdir('data')\n"
                    "spec = importlib.util.spec_from_file_location('helper', 'tools/helper.py')\n"
                    "spec.loader.exec_module(importlib.util.module_from_spec(spec))\n"
                    "open('made.txt', 'w').write('x')\n"
                    "open('made.txt').read()\n"
                    "subprocess.run([sys.executable, '-I', 'tools/child.py'], check=True)\n"
                    "subprocess.run([sys.executable, '-I', '-S', '-c', 'open(\"data/d.txt\").read()'], check=True)\n"),
                "tools/child.py": "open('data/b.txt').read()\n",
                "tools/bare.py": "import subprocess\nsubprocess.run(['python3', '-I', 'tools/child.py'], check=True)\n",
                "tools/interpreter.py": ("from concurrent import interpreters\n"
                                         "interpreters.create().exec('import subprocess; subprocess.run([\"true\"])')\n"),
                "tools/capped.py": (
                    "import resource, subprocess, sys\n"
                    "for _ in range(64):\n    open('data/a.txt').read()\n"
                    "limit = lambda: resource.setrlimit(resource.RLIMIT_FSIZE, (2048, 2048))\n"
                    "subprocess.run([sys.executable, '-I', 'tools/child.py'], preexec_fn=limit, check=True)\n"),
                "tools/run.sh": "#!/bin/sh\nset -e\npython3 -I tools/shell-child.py\n",
                "tools/shell-child.py": "open('data/c.txt').read()\n",
                "tools/unisolated.sh": "#!/bin/sh\npython3 tools/shell-child.py\n",
                "tools/module.sh": "#!/bin/sh\npython3 -I -m json.tool data/a.txt\n",
                "tools/starts.py": "import subprocess\nsubprocess.run(['true'])\n",
                "tools/system.py": "import os\nos.system('true')\n",
                "tools/execs.py": "import os, shutil\nos.execv(shutil.which('true'), ['true'])\n",
                "tools/linked.py": "open('link/e.txt').read()\n",
                "tools/spawnp.py": ("import os\nos.waitpid(os.posix_spawnp('python3', ['python3', '-I', "
                                    "'tools/child.py'], os.environ), 0)\n"),
                "tools/spawntrue.py": "import os\nos.waitpid(os.posix_spawnp('true', ['true'], os.environ), 0)\n",
            }
            for path, text in files.items():
                (base / path).parent.mkdir(parents=True, exist_ok=True)
                (base / path).write_text(text, encoding="utf-8")
            for script in ("tools/run.sh", "tools/unisolated.sh", "tools/module.sh"):
                (base / script).chmod(0o755)
            (base / "link").symlink_to("data", target_is_directory=True)
            run = observed_run("python3 tools/reader.py", base)
            self.assertEqual(run["returncode"], 0, failure(run))
            self.assertEqual(run["problems"], [])
            self.assertEqual(set(run["reads"]), {"tools/reader.py", "data/a.txt", "data/**", "tools/helper.py",
                                                 "tools/child.py", "data/b.txt", "data/d.txt"})
            run = observed_run("tools/run.sh", base)
            self.assertEqual((run["returncode"], run["problems"]), (0, []), failure(run))
            self.assertEqual(set(run["reads"]), {"tools/shell-child.py", "data/c.txt"})
            # A child that runs under a file size limit below the size of its parent's log is still observed.
            run = observed_run("python3 tools/capped.py", base)
            self.assertEqual((run["returncode"], run["problems"]), (0, []), failure(run))
            self.assertEqual(set(run["reads"]), {"tools/capped.py", "data/a.txt", "tools/child.py", "data/b.txt"})
            # A child that Python starts by the bare name python3 is the shim, and only the shim is named as started.
            run = observed_run("python3 tools/bare.py", base)
            self.assertEqual((run["returncode"], run["problems"]), (0, []), failure(run))
            self.assertEqual(set(run["reads"]), {"tools/bare.py", "tools/child.py", "data/b.txt"})
            # So is a child that os.posix_spawnp starts by the bare name python3.
            run = observed_run("python3 tools/spawnp.py", base)
            self.assertEqual((run["returncode"], run["problems"]), (0, []), failure(run))
            self.assertEqual(set(run["reads"]), {"tools/spawnp.py", "tools/child.py", "data/b.txt"})
            for command, text in (("tools/unisolated.sh", "a python3 launch with the arguments ['tools/"),
                                  ("tools/module.sh", "a python3 launch with the arguments ['-I', '-m'"),
                                  ("python3 tools/starts.py", "true' from Python"),
                                  ("python3 tools/spawntrue.py", "true' from Python"),
                                  ("python3 tools/interpreter.py", "an import of _interpreters"),
                                  ("python3 tools/system.py", "the audit event os.system"),
                                  ("python3 tools/execs.py", "true' from Python"),
                                  ("python3 tools/linked.py", "reads link/e.txt through the symbolic link link")):
                with self.subTest(command=command):
                    run = observed_run(command, base)
                    self.assertTrue(any(text in problem for problem in run["problems"]), run["problems"])

    def test_control_a_read_that_the_observer_does_not_attribute_fails(self):
        # Negative control: the kernel sees the reads of each file of the copy by any process and through any name,
        # so a python3 that resolves outside the shim (a PATH reset, hash -p or an absolute path; command -p has its
        # own test), a read through a descriptor relative to an opened folder, a program that ctypes or
        # _posixsubprocess.fork_exec starts, a read by the shell of a file that PINNED_READS does not list, at the
        # root or in a folder, in a folder that an observed launch lists included, a listing of the repository
        # root by Python or by the shell, and a read through a hard link in a folder made in the run, by Python or
        # by the shell, or after a rename, each fail the run; the observer itself refuses an opened folder, one
        # opened with O_PATH, one made in the run and the folder that holds the copy included, by its path or
        # through a link made outside the copy, a read through a symbolic link and 1 or 2 .. parts that lead
        # outside the copy, a change of the working folder through a link of the copy, by os.chdir or as a child's
        # working folder, or through a link outside the copy that resolves into it, a read of the checkout that
        # the copy was made from, named by an inherited variable, a ctypes call, a program that fork_exec starts
        # and a fresh import of _posixsubprocess, and names a listing through a descriptor by its folder. A read
        # by the shell that PINNED_READS lists passes, and the command runs with no GIT_ variable of the test but
        # GIT_CEILING_DIRECTORIES, which names the folder that holds the copy.
        real = shlex.quote(sys.executable)
        folder = shlex.quote(os.path.dirname(sys.executable))
        with tempfile.TemporaryDirectory() as name, tempfile.TemporaryDirectory() as away:
            base = Path(name).resolve()
            (Path(away) / "sub/inner").mkdir(parents=True)
            (Path(away) / "secret.txt").write_text("", encoding="utf-8")
            (base / "away").symlink_to(Path(away).resolve() / "sub", target_is_directory=True)
            (base / "deep").symlink_to(Path(away).resolve() / "sub/inner", target_is_directory=True)
            (base / "inner").symlink_to("data", target_is_directory=True)
            files = {
                "data/a.txt": "", "data/e.txt": "", "data/m.txt": "x", "top.txt": "",
                "tools/hardlink.py": "import os\nos.mkdir('fresh')\nos.link('data/e.txt', 'fresh/e')\nopen('fresh/e').read()\n",
                "tools/hardlink.sh": "#!/usr/bin/env bash\nmkdir fresh\nln data/e.txt fresh/e\ncat fresh/e >/dev/null\n",
                "tools/renamed.py": "import os\nos.rename('data/e.txt', 'data/z.txt')\nopen('data/z.txt').read()\n",
                "tools/opath.py": ("import mmap, os\nd = os.open('data', os.O_PATH | os.O_WRONLY)\n"
                                   "mmap.mmap(os.open('m.txt', os.O_RDWR, dir_fd=d), 0)[:]\n"),
                "tools/escape.py": "open('away/../secret.txt').read()\n",
                "tools/escape2.py": "open('deep/../../secret.txt').read()\n",
                "tools/parentfd.py": ("import mmap, os\nd = os.open('..', os.O_RDONLY)\n"
                                      "mmap.mmap(os.open('repo/data/m.txt', os.O_RDWR, dir_fd=d), 0)[:]\n"),
                "tools/madefd.py": ("import mmap, os\nos.mkdir('made')\nd = os.open('made', os.O_RDONLY)\n"
                                    "mmap.mmap(os.open('../data/m.txt', os.O_RDWR, dir_fd=d), 0)[:]\n"),
                "tools/aliasfd.py": ("import mmap, os\nos.symlink('.', '../alias')\n"
                                     "d = os.open('../alias', os.O_RDONLY)\n"
                                     "mmap.mmap(os.open('repo/data/m.txt', os.O_RDWR, dir_fd=d), 0)[:]\n"),
                "tools/chdiraway.py": "import os\nos.chdir('away')\nopen('../secret.txt').read()\n",
                "tools/chdirinner.py": "import os\nos.chdir('inner')\nopen('m.txt').read()\n",
                "tools/cwdinner.py": ("import subprocess, sys\n"
                                      "subprocess.run([sys.executable, '-I', '-c', 'open(\"m.txt\").read()'],"
                                      " cwd='inner', check=True)\n"),
                "tools/chdiralias.py": ("import os\nos.symlink('repo/data', '../alias2')\nos.chdir('../alias2')\n"
                                        "open('m.txt').read()\n"),
                "tools/checkout.py": ("import os\n"
                                     "open(os.path.join(os.environ['GITHUB_WORKSPACE'], 'top.txt')).read()\n"),
                "tools/gitenv.py": ("import json, os\nprint(json.dumps([os.getcwd(), {key: value for key, value in "
                                    "os.environ.items() if key.startswith('GIT_')}]))\n"),
                "tools/shell-child.py": "open('data/a.txt').read()\n",
                "tools/reset.sh": f"#!/usr/bin/env bash\nPATH={folder}:/usr/bin:/bin python3 -I tools/shell-child.py\n",
                "tools/hashed.sh": f"#!/usr/bin/env bash\nhash -p {real} python3\npython3 -I tools/shell-child.py\n",
                "tools/absolute.sh": f"#!/usr/bin/env bash\n{real} -I tools/shell-child.py\n",
                "tools/cat.sh": "#!/usr/bin/env bash\ncat data/e.txt top.txt >/dev/null\n",
                "tools/fdread.py": "import os\nos.read(os.open('a.txt', os.O_RDONLY, dir_fd=os.open('data', os.O_RDONLY)), 1)\n",
                "tools/fdlist.py": "import os\nos.listdir(os.open('data', os.O_RDONLY))\n",
                "tools/viactypes.py": "import ctypes\nctypes.CDLL(None).system(b'cat data/e.txt >/dev/null')\n",
                "tools/forkexec.py": ("import multiprocessing.util, os\n"
                                      "pid = multiprocessing.util.spawnv_passfds(b'/bin/cat', [b'cat', b'data/e.txt'], [])\n"
                                      "os.waitpid(pid, 0)\n"),
                "tools/fresh.py": "import sys\ndel sys.modules['_posixsubprocess']\nimport _posixsubprocess\n",
                "tools/lister.py": "import os\nos.listdir('data')\n",
                "tools/listed.sh": "#!/usr/bin/env bash\npython3 -I tools/lister.py\ncat data/e.txt >/dev/null\n",
                "tools/root.py": "import os\nos.listdir('.')\n",
                "tools/root.sh": "#!/usr/bin/env bash\nls >/dev/null\n",
            }
            for path, text in files.items():
                (base / path).parent.mkdir(parents=True, exist_ok=True)
                (base / path).write_text(text, encoding="utf-8")
                if path.endswith(".sh"):
                    (base / path).chmod(0o755)
            unattributed = "which neither an observed python3 launch, the file that the command runs nor PINNED_READS"
            for command, needles in (
                    ("tools/reset.sh", ("reads tools/shell-child.py, " + unattributed, "reads data/a.txt, ")),
                    ("tools/hashed.sh", ("reads tools/shell-child.py, " + unattributed, "reads data/a.txt, ")),
                    ("tools/absolute.sh", ("reads tools/shell-child.py, " + unattributed, "reads data/a.txt, ")),
                    ("tools/cat.sh", ("reads data/e.txt, " + unattributed, "reads top.txt, " + unattributed)),
                    ("tools/listed.sh", ("reads data/e.txt, " + unattributed,)),
                    ("python3 tools/root.py", ("lists the repository root",)),
                    ("tools/root.sh", ("lists the repository root",)),
                    ("python3 tools/fdread.py", ("opens the folder data", "reads data/a.txt, " + unattributed)),
                    ("python3 tools/fdlist.py", ("opens the folder data",)),
                    ("python3 tools/viactypes.py", ("the audit event ctypes.dlopen", "reads data/e.txt, " + unattributed)),
                    ("python3 tools/forkexec.py", ("started '/bin/cat' from Python", "reads data/e.txt, " + unattributed)),
                    ("python3 tools/fresh.py", ("an import of _posixsubprocess",)),
                    ("python3 tools/hardlink.py", ("reads data/e.txt, " + unattributed,)),
                    ("tools/hardlink.sh", ("reads data/e.txt, " + unattributed,)),
                    ("python3 tools/renamed.py", ("reads data/e.txt, " + unattributed,)),
                    ("python3 tools/opath.py", ("opens the folder data",)),
                    ("python3 tools/escape.py", ("reads away/../secret.txt through the symbolic link away",)),
                    ("python3 tools/escape2.py", ("reads deep/../../secret.txt through the symbolic link deep",)),
                    ("python3 tools/parentfd.py", ("which holds the copy, through which the observer",)),
                    ("python3 tools/madefd.py", ("opens the folder made,",)),
                    ("python3 tools/aliasfd.py", ("alias, which holds the copy, through which the observer",)),
                    ("python3 tools/chdiraway.py", ("enters away through the symbolic link away",)),
                    ("python3 tools/chdirinner.py", ("enters inner through the symbolic link inner",)),
                    ("python3 tools/cwdinner.py", ("enters inner through the symbolic link inner",)),
                    ("python3 tools/chdiralias.py", ("alias2 through a symbolic link, which resolves to",))):
                with self.subTest(command=command):
                    run = observed_run(command, base, {})
                    self.assertEqual(run["returncode"], 0, failure(run))
                    for needle in needles:
                        self.assertTrue(any(needle in problem for problem in run["problems"]), run["problems"])
            run = observed_run("python3 tools/fdlist.py", base, {})
            self.assertIn("data/**", run["reads"])
            run = observed_run("tools/cat.sh", base, {"tools/cat.sh": ("data/**", "top.txt")})
            self.assertEqual((run["returncode"], run["problems"]), (0, []), failure(run))
            with mock.patch.dict(os.environ, {"GITHUB_WORKSPACE": str(base), "GIT_DIR": str(base / ".git"),
                                              "GIT_WORK_TREE": str(base)}):
                run = observed_run("python3 tools/checkout.py", base, {})
                self.assertEqual(run["returncode"], 0, failure(run))
                self.assertTrue(any("top.txt, a path of the checkout that the copy was made from" in problem
                                    for problem in run["problems"]), run["problems"])
                run = observed_run("python3 tools/gitenv.py", base, {})
                self.assertEqual((run["returncode"], run["problems"]), (0, []), failure(run))
                folder, variables = json.loads(run["stdout"])
                self.assertEqual(variables, {"GIT_CEILING_DIRECTORIES": str(Path(folder).parent)})

    def test_control_a_python3_through_command_p_is_attributed(self):
        # Negative control: command -p looks python3 up on the default path of the system, outside the shim, and
        # the kernel sees the read of the script that it runs. Where that path holds no python3, no launch can
        # resolve there, and the test is skipped, not passed.
        default = subprocess.run(["bash", "-c", "command -p -v python3"], stdin=subprocess.DEVNULL,
                                 capture_output=True, text=True)
        if default.returncode != 0 or not default.stdout.strip():
            self.skipTest("the default path of the system holds no python3")
        with tempfile.TemporaryDirectory() as name:
            base = Path(name).resolve()
            for path, text in (("data/a.txt", ""), ("tools/shell-child.py", "open('data/a.txt').read()\n"),
                               ("tools/default.sh", "#!/usr/bin/env bash\ncommand -p python3 -I tools/shell-child.py\n")):
                (base / path).parent.mkdir(parents=True, exist_ok=True)
                (base / path).write_text(text, encoding="utf-8")
            (base / "tools/default.sh").chmod(0o755)
            run = observed_run("tools/default.sh", base, {})
            self.assertEqual(run["returncode"], 0, failure(run))
            unattributed = "which neither an observed python3 launch, the file that the command runs nor PINNED_READS"
            for needle in ("reads tools/shell-child.py, " + unattributed, "reads data/a.txt, " + unattributed):
                self.assertTrue(any(needle in problem for problem in run["problems"]), run["problems"])

    def test_control_a_kernel_reader_that_stops_on_an_error_fails_closed(self):
        # Negative control: when the thread that reads the inotify events stops on an error, stop raises, so a run
        # is never judged on part of its kernel reads.
        with tempfile.TemporaryDirectory() as name:
            root = Path(name).resolve()
            (root / "a.txt").write_text("x", encoding="utf-8")
            kernel = KernelReads(root, {""}, {"a.txt"})

            def broken(data: bytes):
                raise ValueError("an event that cannot be read")

            kernel.parse = broken
            (root / "a.txt").read_text(encoding="utf-8")
            with self.assertRaises(OSError):
                kernel.stop()

    def test_control_a_lost_event_or_a_missing_watch_fails_closed(self):
        # Negative control: a lost-event record from the kernel marks the reads as incomplete, and a run whose
        # reader reports a lost event fails; a system without the inotify interface, an inotify_init1 that fails
        # and a file that cannot be watched each raise, and so does a run where the interface is missing.
        with tempfile.TemporaryDirectory() as name:
            root = Path(name).resolve()
            (root / "a.txt").write_text("x", encoding="utf-8")
            kernel = KernelReads(root, {""}, {"a.txt"})
            kernel.parse(INOTIFY_EVENT.pack(-1, IN_Q_OVERFLOW, 0, 0))
            self.assertTrue(kernel.stop()[2])
            (root / "tools").mkdir()
            (root / "tools/a.py").write_text("open('a.txt').read()\n", encoding="utf-8")
            stop = KernelReads.stop

            def lossy(reader):
                files, folders, _ = stop(reader)
                return files, folders, True

            with mock.patch.object(KernelReads, "stop", lossy):
                run = observed_run("python3 tools/a.py", root, {})
            self.assertEqual(run["returncode"], 0, failure(run))
            self.assertTrue(any("lost kernel read events" in problem for problem in run["problems"]), run["problems"])

            class Failing:
                def inotify_init1(self, flags):
                    return -1

                def inotify_add_watch(self, fd, path, mask):
                    return 1

            for libc in (object(), Failing()):
                with self.subTest(libc=type(libc).__name__), mock.patch("ctypes.CDLL", return_value=libc):
                    with self.assertRaises(OSError):
                        KernelReads(root, {""}, {"a.txt"})
            with self.assertRaises(OSError):
                KernelReads(root, {""}, {"absent.txt"})
            with mock.patch("ctypes.CDLL", return_value=object()), self.assertRaises(OSError):
                observed_run("python3 tools/a.py", root, {})

    def test_control_a_read_only_map_held_past_the_watch_is_unseen(self):
        # Negative control for a residual that the module docstring and the KernelReads docstring name: a process
        # that opens a file read-only, maps it and reads through the map while the watch runs is seen when it
        # releases the last descriptor and the last map of that open file before the watch stops, even while it
        # holds a descriptor of a separate open of the file (separate), and is not seen when it holds the map
        # (hold) or a descriptor of that open file (descriptor) past the stop, after which it reads the file
        # through a map of that open file again. The case fails when KernelReads starts to see that read, so that
        # the residual is corrected with it, and when either docstring no longer states the residual.
        for doc, residual in (
                (__doc__, "no read of a file opened read-only and read only through a memory map unless that open "
                          "file is released before the watch stops"),
                (__doc__, "or opens without writing, other than with O_PATH, and closes with that open file released "
                          "before the watch stops"),
                (__doc__, "It reports a file opened read-only and read only through a memory map only when it "
                          "releases that open file, which it does not do while a descriptor or a map of that open "
                          "file remains, or while a descriptor of it is in flight on a Unix socket, so not at a close "
                          "call while a map of that open file remains: the open raises only IN_OPEN, which the watch "
                          "does not ask for, and a read through the map raises no event."),
                (__doc__, "So a process that the command leaves running, that opens a file of the copy read-only and "
                          "maps it while the command runs, and holds a descriptor or a map of that open file until "
                          "the watch stops, reads the file unseen through a map of that open file, while the command "
                          "runs and after it exits. Holding the map is enough: the process may close every "
                          "descriptor of that open file while the command runs."),
                (__doc__, "Holding neither is enough too: a process that reads the file through a map of that open "
                          "file while the command runs, releases the map, and sends a descriptor of that open file "
                          "over a Unix socket with SCM_RIGHTS and closes it holds no descriptor or map of that open "
                          "file, yet reads the file unseen when that descriptor stays in flight until the watch "
                          "stops."),
                (__doc__, "The hook counts an open with O_PATH as a read, but on Linux 7.0.0-48-generic, the kernel on "
                          "which it was observed, such an open raised no event that the watch saw, even when that "
                          "open file was released before the watch stopped, so the kernel did not see a file that a "
                          "process opened with O_PATH and closed. Such an open gives a descriptor with no access to "
                          "the file's content, and a read of the file needs a new open of it."),
                (KernelReads.__doc__, "or opened without writing, other than with O_PATH, and closed with that open "
                                      "file released before stop"),
                (KernelReads.__doc__, "Its watches ask for neither IN_OPEN nor IN_CLOSE_WRITE, a read through a "
                                      "memory map raises no event, and IN_CLOSE_NOWRITE comes only when the kernel "
                                      "releases an open file, which it does not do while a descriptor or a map of "
                                      "that open file remains, or while a descriptor of it is in flight on a Unix "
                                      "socket, so it sees no read of a file opened for writing too and read only "
                                      "through a memory map, and sees a read of a file opened read-only and read only "
                                      "through a memory map only when that open file is released before stop.")):
            self.assertTrue(residual in " ".join(doc.split()), f"a docstring no longer states {residual!r}")
        reader = ("import mmap, os, sys\n"
                  "mode = sys.argv[1]\n"
                  "f = os.open('a.txt', os.O_RDONLY)\n"
                  "other = os.open('a.txt', os.O_RDONLY) if mode == 'separate' else None\n"
                  "m = mmap.mmap(f, 0, prot=mmap.PROT_READ, trackfd=False)\n"
                  "if mode != 'descriptor':\n"
                  "    os.close(f)\n"
                  "first = m[:]\n"
                  "if mode != 'hold':\n"
                  "    m.close()\n"
                  "print('mapped', flush=True)\n"
                  "sys.stdin.readline()\n"
                  "if mode == 'descriptor':\n"
                  "    m = mmap.mmap(f, 0, prot=mmap.PROT_READ, trackfd=False)\n"
                  "sys.stdout.write(m[:].decode() if mode in ('hold', 'descriptor') else first.decode())\n")
        for mode, seen in (("release", {"a.txt"}), ("separate", {"a.txt"}), ("hold", set()), ("descriptor", set())):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as name:
                root = Path(name).resolve()
                (root / "a.txt").write_text("content\n", encoding="utf-8")
                kernel, child = KernelReads(root, {""}, {"a.txt"}), None
                try:
                    try:
                        child = subprocess.Popen([sys.executable, "-I", "-c", reader, mode], cwd=root,
                                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
                        ready = child.stdout.readline()
                    finally:
                        files, folders, overflow = kernel.stop()
                    later = child.communicate("\n", timeout=60)[0]
                finally:
                    if child is not None and child.poll() is None:
                        child.kill()
                        child.communicate()
                self.assertEqual(ready, "mapped\n")
                self.assertEqual((files, folders, overflow), (seen, set(), False))
                self.assertEqual((child.returncode, later), (0, "content\n"))

    def test_control_an_import_of_a_test_capi_module_fails(self):
        # Negative control: an import of _testcapi or of _testinternalcapi, whose run_in_subinterp and
        # run_in_subinterp_with_config start a new interpreter that runs without the hook, fails the run, whether
        # or not the module is installed.
        with tempfile.TemporaryDirectory() as name:
            base = Path(name).resolve()
            (base / "tools").mkdir()
            for module in ("_testcapi", "_testinternalcapi"):
                with self.subTest(module=module):
                    (base / "tools/a.py").write_text(f"try:\n    import {module}\nexcept ImportError:\n    pass\n",
                                                     encoding="utf-8")
                    run = observed_run("python3 tools/a.py", base, {})
                    self.assertEqual(run["returncode"], 0, failure(run))
                    self.assertIn(f"{'python3 tools/a.py'!r} made an import of {module}, which the observer does not "
                                  "follow", run["problems"])

    def test_control_a_script_run_without_python3_needs_no_observed_input(self):
        # Negative control: a script that a registry command runs without python3, that launches no python3 and
        # reads only a path of its pinned reads, exits 0 with no problem and no observed input, which run_problems
        # accepts, though it refuses such a run of a python3 command, and its pinned reads account for its text
        # both ways; a read that they do not cover still fails the run.
        with tempfile.TemporaryDirectory() as name:
            base = Path(name).resolve()
            script = "tools/regen.sh"
            for path, text in (("data/a.txt", "x\n"), ("data/b.txt", "y\n"),
                               (script, "#!/usr/bin/env bash\ncat data/a.txt >/dev/null\n")):
                (base / path).parent.mkdir(parents=True, exist_ok=True)
                (base / path).write_text(text, encoding="utf-8")
            (base / script).chmod(0o755)
            pinned = {script: ("data/a.txt",)}
            run = observed_run(script, base, pinned)
            self.assertEqual((run_problems(run), run["reads"]), ([], []), failure(run))
            self.assertNotEqual(run_problems(dict(run, command="python3 tools/regen.py")), [])
            text = (base / script).read_text(encoding="utf-8")
            self.assertEqual(shell_problems(script, text, base, pinned[script], (), ()), [])
            (base / script).write_text(text + "cat data/b.txt >/dev/null\n", encoding="utf-8")
            run = observed_run(script, base, pinned)
            self.assertTrue(any("reads data/b.txt, " in problem for problem in run["problems"]), run["problems"])

    def assert_runs(self, command: str) -> dict:
        """Runs command as observed_run does, and fails unless it exits 0 and is observed fully."""
        run = observed_run(command)
        self.assertEqual(run["returncode"], 0, failure(run))
        self.assertEqual(run["problems"], [])
        return run


class WorkflowPathsTest(unittest.TestCase):

    def test_each_further_input_is_a_plain_repository_path(self):
        for path in FURTHER_INPUTS:
            with self.subTest(path=path):
                self.assertEqual(further_input(path), path)

    def test_control_a_further_input_of_another_kind_or_behind_a_link_fails(self):
        # Negative control: a further input that is or passes through a symbolic link, a folder written without
        # /**, a file written with /**, a missing path and a pattern each fail, though Path.exists() accepts the
        # first 5 of them.
        with tempfile.TemporaryDirectory() as name:
            root = Path(name) / "repo"
            (root / "tools/sub").mkdir(parents=True)
            (root / "tools/real.py").write_text("", encoding="utf-8")
            (Path(name) / "outside.py").write_text("", encoding="utf-8")
            (root / "tools/out.py").symlink_to(Path(name) / "outside.py")
            (root / "linked").symlink_to("tools", target_is_directory=True)
            self.assertEqual(further_input("tools/real.py", root), "tools/real.py")
            self.assertEqual(further_input("tools/sub/**", root), "tools/sub/**")
            for path in ("tools/out.py", "linked/real.py", "linked/**", "tools/sub", "tools/real.py/**",
                         "tools/absent.py", "tools/*.py"):
                with self.subTest(path=path), self.assertRaises(ValueError):
                    further_input(path, root)

    def test_each_trigger_covers_the_registry_its_tools_and_their_inputs(self):
        text = (REPO / WORKFLOW).read_text(encoding="utf-8")
        found = entries()
        self.assertTrue(found)
        observed = observed_paths()
        self.assertTrue(observed)
        self.assertEqual(missing_paths(text, found, REPO, observed), [])

    def test_each_filter_covers_a_required_path_and_no_other_filter(self):
        text = (REPO / WORKFLOW).read_text(encoding="utf-8")
        self.assertEqual(unexplained_filters(text, entries(), REPO, observed_paths()), [])

    def test_control_an_input_that_a_command_reads_is_required(self):
        # Negative control: tools/sitemap-config.json, dropped from the sources of its entry and from both
        # triggers, still fails the pin, because the observed runs read it; with no observation it would pass.
        found = entries()
        dropped = [dict(entry, sources=[source for source in entry["sources"] if source != "tools/sitemap-config.json"])
                   for entry in found]
        self.assertNotEqual(dropped, found)
        self.assertIn("tools/sitemap-config.json", observed_paths())
        text = without((REPO / WORKFLOW).read_text(encoding="utf-8"), "tools/sitemap-config.json")
        self.assertEqual(missing_paths(text, dropped, REPO, ()), [])
        self.assertEqual(missing_paths(text, dropped, REPO, observed_paths()),
                         [(trigger, "tools/sitemap-config.json") for trigger in TRIGGERS])

    def test_control_each_observed_input_is_required(self):
        # Negative control: without its filter, each path that only observation requires fails the pin in both
        # triggers.
        text = (REPO / WORKFLOW).read_text(encoding="utf-8")
        for path in ("tools/web_metadata.py", "tools/build-site.py", "tools/check-install-page.py",
                     "tools/check-headers.py", "tools/vendor/**", "tools/skill-version.py",
                     "tools/skill-release-date-client.py", ".baseline/pin.toml"):
            with self.subTest(path=path):
                self.assertFalse(any(overlaps(path, other) for other in [*FURTHER_INPUTS, *registry_paths(entries()),
                                                                          *pinned_reads(entries())]))
                self.assertEqual(missing_paths(without(text, path), entries(), REPO, ()), [])
                self.assertNotEqual(missing_paths(without(text, path), entries(), REPO, observed_paths()), [])

    def test_control_an_unexplained_or_covered_filter_fails(self):
        # Negative control: a filter that no input explains, such as the release notes and their checker that
        # only the check mode of the sync script reads, a filter that a broader filter covers, such as SKILL.md
        # under the skill folder followed by /**, and a repeated filter each fail.
        text = (REPO / WORKFLOW).read_text(encoding="utf-8")
        last = '      - ".gitignore"\n'
        skill = '      - "cleanlanguage/skills/cleanlanguage/SKILL.md"\n'
        for old, new, expected in (
                (last, last + '      - "release-notes/**"\n', [("release-notes/**", "covers no required path")]),
                (last, last + '      - "tools/release-notes-text.py"\n',
                 [("tools/release-notes-text.py", "covers no required path")]),
                (skill, '      - "cleanlanguage/skills/cleanlanguage/**"\n' + skill,
                 [("cleanlanguage/skills/cleanlanguage/SKILL.md", "covered by cleanlanguage/skills/cleanlanguage/**"),
                  ("cleanlanguage/skills/cleanlanguage/references/**",
                   "covered by cleanlanguage/skills/cleanlanguage/**")]),
                (last, last + last, [(".gitignore", "repeated")])):
            with self.subTest(new=new):
                mutated = text.replace(old, new)
                self.assertEqual(unexplained_filters(mutated, entries(), REPO, observed_paths()),
                                 [(trigger, *problem) for trigger in TRIGGERS for problem in expected])

    def test_pinned_reads_list_exactly_the_scripts_run_without_python3(self):
        self.assertEqual(set(PINNED_READS), set(command_scripts(entries())))
        self.assertEqual(set(SHELL_NAMED_UNREAD), set(PINNED_READS))

    def test_each_pinned_script_is_accounted_for_both_ways(self):
        for script, pinned in PINNED_READS.items():
            with self.subTest(script=script):
                text = (REPO / script).read_text(encoding="utf-8")
                observed = script_reads(script)
                # A run of the script is observed, though it may launch no python3 and so observe no input.
                self.assertTrue(any(command_files(run["command"]) == [script] for run in observations()))
                self.assertEqual(shell_problems(script, text, REPO, pinned, SHELL_NAMED_UNREAD[script], observed), [])

    def test_control_pinned_reads_are_compared_both_ways(self):
        # Negative control: a path that the script names and that neither list accounts for, in a folder or at the
        # repository root, a listed path that the script does not name, a path in both lists, a script that the
        # registry runs without python3 and that PINNED_READS does not list, a python3 launch at an absolute path,
        # which the observer would not follow, and a python3 -I launch of a script that no observed run reads,
        # such as one after a PATH reset or through command -p, or one dropped from SHELL_NAMED_UNREAD, each fail,
        # and so does a path read in a command substitution, $( ) or ` `, inside a message. Each mutation adds a
        # line, so none needs the text of a line of the script.
        script = "tools/check-portable-text-sync.sh"
        text = (REPO / script).read_text(encoding="utf-8")
        pinned, unread = PINNED_READS[script], SHELL_NAMED_UNREAD[script]
        observed = script_reads(script)
        for mutated, lists, needle in (
                (text + "cat tools/sitemap-config.json\n", (pinned, unread), "names tools/sitemap-config.json"),
                (text + "cat README.md\n", (pinned, unread), "names README.md,"),
                (text + "cat ./NOTICE.md\n", (pinned, unread), "names NOTICE.md,"),
                (text + "cat site/robots.txt # a comment\n", (pinned, unread), "names site/robots.txt,"),
                (text + 'echo "the notice: $(cat NOTICE.md)" >&2\n', (pinned, unread), "names NOTICE.md,"),
                (text + 'echo "the notice: `cat NOTICE.md`" >&2\n', (pinned, unread), "names NOTICE.md,"),
                (text, (pinned[1:], unread), f"names {pinned[0]}"),
                (text, (pinned + ("tools/sitemap-config.json",), unread), "tools/sitemap-config.json is listed"),
                (text, (pinned, unread + (pinned[0],)), "in both PINNED_READS and SHELL_NAMED_UNREAD"),
                (text + "/usr/bin/python3 -I tools/check-install-page.py\n", (pinned, unread),
                 "names tools/check-install-page.py,"),
                (text + "PATH=/usr/bin:/bin python3 -I tools/sitemap_engine.py\n",
                 (pinned, unread), "launches tools/sitemap_engine.py as python3 -I, but no observed run"),
                (text + "command -p python3 -I tools/sitemap_engine.py\n",
                 (pinned, unread), "launches tools/sitemap_engine.py as python3 -I, but no observed run"),
                (text + "python3 -S tools/check-install-page.py\n", (pinned, unread),
                 "names tools/check-install-page.py,"),
                (text, (pinned, tuple(path for path in unread if path != "tools/release-notes-text.py")),
                 "launches tools/release-notes-text.py as python3 -I, but no observed run")):
            with self.subTest(needle=needle, mutated=mutated[len(text):]):
                problems = shell_problems(script, mutated, REPO, *lists, observed)
                self.assertTrue(any(needle in problem for problem in problems), problems)
        self.assertEqual(shell_problems(script, text, REPO, pinned, unread, observed), [])
        with self.assertRaises(ValueError):
            pinned_reads(entries(), REPO, {})
        # A launch with -S as well as -I, in either order, or with its script quoted, is one that the observer
        # follows and passes, as is a script that an observed run reads and that the text does not name otherwise;
        # an inline comment, a quoted message and the bare name of a folder name no path.
        self.assertIn("tools/check-install-page.py", observed)
        for added in ("python3 -I -S tools/check-install-page.py\n", 'python3 -S -I "tools/check-install-page.py"\n',
                      "python3 -I 'tools/check-install-page.py'\n", ": # see README.md, LICENSE and tools/x.py\n",
                      'echo "Run tools/build-site.py, or see README.md and LICENSE." >&2  # site/\n',
                      "echo 'Read site/_headers and NOTICE.md' >&2\n", "echo the site and tools folders >&2\n"):
            with self.subTest(added=added):
                self.assertEqual(shell_problems(script, text + added, REPO, pinned, unread, observed), [])

    def test_control_a_bare_name_of_a_folder_link_fails(self):
        # Negative control: a word with no slash that names a symbolic link to a folder raises, while the bare name
        # of a folder that is not a link names nothing.
        with tempfile.TemporaryDirectory() as name:
            root = Path(name).resolve()
            (root / "tools").mkdir()
            (root / "linked").symlink_to("tools", target_is_directory=True)
            self.assertEqual(named_paths("echo the tools folder\n", root), set())
            with self.assertRaises(ValueError):
                named_paths("ls linked\n", root)

    def test_no_further_input_repeats_a_registry_path(self):
        self.assertEqual(repeated_inputs(entries()), [])

    def test_control_a_registry_path_kept_by_hand_fails(self):
        # Negative control: a path that the registry gives, kept in FURTHER_INPUTS as well, fails.
        given = registry_paths(entries())
        self.assertIn("tools/sitemap_engine.py", given)
        self.assertEqual(repeated_inputs(entries(), REPO, FURTHER_INPUTS + ("tools/sitemap_engine.py",)),
                         ["tools/sitemap_engine.py"])

    def test_control_a_further_input_that_holds_or_lies_inside_a_registry_path_fails(self):
        # Negative control: a folder followed by /** that holds a registry file or folder, and a path or folder
        # inside a registry folder, kept in FURTHER_INPUTS, each fail; a sibling whose name only starts like a
        # registry path does not; and a path in a form that filter_form does not read fails closed, whatever the
        # registry gives.
        given = registry_paths(entries())
        self.assertIn("cleanlanguage/skills/cleanlanguage/SKILL.md", given)
        self.assertIn("cleanlanguage/skills/cleanlanguage/references/**", given)
        for path in ("cleanlanguage/skills/cleanlanguage/**", "cleanlanguage/**", "tools/**",
                     "cleanlanguage/skills/cleanlanguage/references/examples.md",
                     "cleanlanguage/skills/cleanlanguage/references/sub/**",
                     "cleanlanguage/skills/cleanlanguage/references"):
            with self.subTest(path=path):
                self.assertEqual(repeated_inputs(entries(), REPO, FURTHER_INPUTS + (path,)), [path])
        for path in ("cleanlanguage/skills/cleanlanguage/SKILL.mdx",
                     "cleanlanguage/skills/cleanlanguage/references-old/**", "cleanlanguage/skills/other/**",
                     "tools/sitemap_engine"):
            with self.subTest(path=path):
                self.assertEqual(repeated_inputs(entries(), REPO, FURTHER_INPUTS + (path,)), [])
        for path in ("", "tools/", "/tools/x.py", "tools//x.py", "tools/../x.py", "tools/*.py", "**/SKILL.md",
                     "cleanlanguage/**/SKILL.md", "tools/**/**", "!tools/sitemap_engine.py", "tools\\x.py"):
            for found in (entries(), []):
                with self.subTest(path=path, found=bool(found)), self.assertRaises(ValueError):
                    repeated_inputs(found, REPO, FURTHER_INPUTS + (path,))

    def test_control_gitignore_is_required(self):
        # Negative control: without its .gitignore filters, the workflow fails the pin in both triggers.
        text = without((REPO / WORKFLOW).read_text(encoding="utf-8"), ".gitignore")
        self.assertEqual(missing_paths(text, entries(), REPO, observed_paths()),
                         [("pull_request", ".gitignore"), ("push", ".gitignore")])

    def test_control_the_skill_that_this_file_reads_is_required(self):
        # Negative control: SKILL, which this file reads for <date>, must be a filter of both triggers even when no
        # registry entry gives it.
        text = without((REPO / WORKFLOW).read_text(encoding="utf-8"), SKILL)
        self.assertEqual(missing_paths(text, [], REPO, ()), [(trigger, SKILL) for trigger in TRIGGERS])

    def test_control_registry_test_and_workflow_are_required(self):
        # Negative control: without its filters for the registry, this file and the workflow, the workflow fails
        # the pin for each of them in both triggers.
        pinned = (".aiqt/gensrc.json", "tools/test-gensrc-regenerate.py", ".github/workflows/gensrc-regenerate.yml")
        text = (REPO / WORKFLOW).read_text(encoding="utf-8")
        for path in pinned:
            text = without(text, path)
        self.assertEqual(missing_paths(text, entries(), REPO, observed_paths()),
                         [(trigger, path) for trigger in TRIGGERS for path in pinned])

    def test_control_each_registry_source_is_required(self):
        # Negative control: without its filters for a declared folder source that only the registry and the pinned
        # reads give and a declared file source that only the registry gives, the workflow fails the pin for each in
        # both triggers; no broader filter covers them. The file is not SKILL, which required_paths gives whatever
        # the registry holds, so the file half fails when required_paths stops taking a declared file source.
        pinned = ("cleanlanguage/skills/cleanlanguage/references/**", "tools/sitemap_engine.py")
        self.assertTrue(set(pinned) <= set(registry_paths(entries())))
        self.assertFalse(set(pinned) & {REGISTRY, THIS_FILE, WORKFLOW, SKILL, *FURTHER_INPUTS})
        self.assertNotIn(pinned[1], pinned_reads(entries()))
        text = (REPO / WORKFLOW).read_text(encoding="utf-8")
        for path in pinned:
            text = without(text, path)
        self.assertEqual(missing_paths(text, entries(), REPO, ()),
                         [(trigger, path) for trigger in TRIGGERS for path in pinned])

    def test_control_each_entry_pins_the_files_its_command_runs(self):
        # Negative control: each entry must name a repository file that it runs, wherever it lies, and an
        # entry whose command runs none, runs a python3 -m module, or names a script or an option that does
        # not resolve, fails closed.
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            for path in ("scripts/regen.py", "tools/mod.py", "tools/pkg/__main__.py", "tools/sub/regen.sh",
                         "tools/build-portable-text.py", "site/out.txt", "site/other.txt"):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text("", encoding="utf-8")
            for command, files in (("python3 scripts/regen.py", ["scripts/regen.py"]),
                                   ("python3 -I -S tools/mod.py --write", ["tools/mod.py"]),
                                   ("bash -e tools/sub/regen.sh --update", ["tools/sub/regen.sh"]),
                                   ("./tools/sub/regen.sh", ["tools/sub/regen.sh"])):
                with self.subTest(command=command):
                    self.assertEqual(command_files(command, root), files)
            for command in ("", "python3 -c pass", "bash -c 'cd tools && ./sub/regen.sh'", "python3 -m json.tool",
                            "python3 -m tools.mod", "python3 -I -m tools.pkg --write",
                            "python3 -X utf8 scripts/regen.py", "python3 -B scripts/regen.py",
                            "python3 -I -u tools/mod.py", "python3 scripts/absent.py", "python3 ../regen.py",
                            "python3 tools/../scripts/regen.py", "python3 scripts/*.py", "make site", "python3", None):
                with self.subTest(command=command):
                    with self.assertRaises(ValueError):
                        command_files(command, root)
            text = (REPO / WORKFLOW).read_text(encoding="utf-8")
            listed = {"kind": "file", "target": "site/out.txt", "regenerate": "python3 tools/build-portable-text.py",
                      "sources": ["tools/build-portable-text.py"]}
            self.assertEqual(missing_paths(text, [listed, {"kind": "file", "target": "site/other.txt",
                                                           "regenerate": "python3 scripts/regen.py",
                                                           "sources": ["tools/build-portable-text.py"]}], root),
                             [("pull_request", "scripts/regen.py"), ("push", "scripts/regen.py")])
            for entry in (dict(listed, target="site/other.txt", regenerate="python3 -c pass"),
                          dict(listed, target="site/other.txt", regenerate="python3 -m tools.mod"),
                          {"kind": "file", "target": "site/other.txt", "sources": ["tools/build-portable-text.py"]},
                          "python3 tools/build-portable-text.py",
                          dict(listed, target="site/other.txt", regenerate="bash tools/sub/regen.sh")):
                with self.subTest(entry=entry), self.assertRaises(ValueError):
                    missing_paths(text, [listed, entry], root)

    def test_control_each_entry_has_a_regular_file_as_its_target(self):
        # Negative control: an entry whose kind is not file, block or tree, whose target is missing, not a string,
        # absent from the repository, outside it, behind a symbolic link or the target of an earlier entry, a
        # folder for a file or block entry, or not a folder written with a trailing slash for a tree entry, fails
        # closed; a block entry and a tree entry in the forms that the registry's reader accepts pass.
        with tempfile.TemporaryDirectory() as name:
            root = Path(name) / "repo"
            for path in ("tools/build-portable-text.py", "site/out.txt"):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text("", encoding="utf-8")
            (Path(name) / "outside.txt").write_text("", encoding="utf-8")
            (root / "site/link.txt").symlink_to(Path(name) / "outside.txt")
            listed = {"kind": "file", "target": "site/out.txt", "regenerate": "python3 tools/build-portable-text.py",
                      "sources": ["tools/build-portable-text.py"]}
            self.assertEqual(registry_paths([listed], root), ["tools/build-portable-text.py"])
            for changed in ({"kind": "block"}, {"kind": "tree", "target": "site/"}):
                with self.subTest(changed=changed):
                    self.assertEqual(registry_paths([dict(listed, **changed)], root), ["tools/build-portable-text.py"])
            self.assertEqual(entry_target(dict(listed, kind="tree", target="site/"), root), "site/")
            for changed in ({"kind": "folder"}, {"kind": None}, {"target": None}, {"target": ["site/out.txt"]},
                            {"target": "site/absent.txt"}, {"target": "site"}, {"target": "site/"},
                            {"target": "../outside.txt"}, {"target": "site/link.txt"}, {"kind": "tree"},
                            {"kind": "tree", "target": "site"}, {"kind": "tree", "target": "site/out.txt/"},
                            {"kind": "tree", "target": "site/absent/"}, {"kind": "tree", "target": "/"},
                            {"kind": "block", "target": "site/"}):
                with self.subTest(changed=changed), self.assertRaises(ValueError):
                    registry_paths([dict(listed, **changed)], root)
            without_target = {key: value for key, value in listed.items() if key != "target"}
            for found in ([without_target], [listed, listed]):
                with self.subTest(found=found), self.assertRaises(ValueError):
                    registry_paths(found, root)

    def test_control_each_entry_pins_its_sources(self):
        # Negative control: each source that an entry declares, a file or a folder, must be a filter of both
        # triggers, and sources that are not a nonempty list of plain repository paths fail closed.
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            for path in ("docs/new-input.md", "docs/inputs/a.md", "tools/build-portable-text.py", "site/out.txt"):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text("", encoding="utf-8")
            text = (REPO / WORKFLOW).read_text(encoding="utf-8")
            entry = {"kind": "file", "target": "site/out.txt", "regenerate": "python3 tools/build-portable-text.py",
                     "sources": ["docs/new-input.md", "docs/inputs/", "tools/build-portable-text.py"]}
            added = ("docs/new-input.md", "docs/inputs/**")
            self.assertEqual(missing_paths(text, [entry], root),
                             [(trigger, path) for trigger in TRIGGERS for path in added])
            for sources in (None, [], "docs/new-input.md", [1], ["docs/absent.md"], ["docs/inputs"],
                            ["docs/new-input.md/"], ["../docs/new-input.md"], ["/docs/new-input.md"], ["docs/*.md"],
                            ["docs/inputs/**"], ["!docs/new-input.md"]):
                with self.subTest(sources=sources), self.assertRaises(ValueError):
                    missing_paths(text, [dict(entry, sources=sources)], root)

    def test_control_a_symbolic_link_does_not_count_as_a_repository_file(self):
        # Negative control: a path that is, or passes through, a symbolic link fails, whether the link leads
        # inside the repository or outside it, as a command script and as a source.
        with tempfile.TemporaryDirectory() as name:
            root = Path(name) / "repo"
            (root / "tools").mkdir(parents=True)
            (root / "tools/real.py").write_text("", encoding="utf-8")
            (Path(name) / "outside.py").write_text("", encoding="utf-8")
            (root / "tools/inside.py").symlink_to("real.py")
            (root / "tools/out.py").symlink_to(Path(name) / "outside.py")
            (root / "linked").symlink_to("tools", target_is_directory=True)
            self.assertEqual(command_files("python3 tools/real.py", root), ["tools/real.py"])
            for word in ("tools/inside.py", "tools/out.py", "linked/real.py"):
                with self.subTest(word=word):
                    with self.assertRaises(ValueError):
                        command_files(f"python3 {word}", root)
                    with self.assertRaises(ValueError):
                        source_filters({"sources": [word]}, root)
            with self.assertRaises(ValueError):
                source_filters({"sources": ["linked/"]}, root)

    def test_control_commented_filter_does_not_count(self):
        # Negative control: a filter that is commented out, in either form, is not a filter.
        text = (REPO / WORKFLOW).read_text(encoding="utf-8")
        line = '      - "tools/web_metadata.py"\n'
        self.assertEqual(text.count(line), 2)
        head, _, tail = text.rpartition(line)
        for commented in ("#" + line, '      # - "tools/web_metadata.py"\n'):
            with self.subTest(commented=commented):
                self.assertEqual(missing_paths(head + commented + tail, entries(), REPO, observed_paths()),
                                 [("push", "tools/web_metadata.py")])

    def test_control_a_negated_or_unread_filter_fails(self):
        # Negative control: a negated filter, which can cancel a required one, fails in any form and at any place
        # in either trigger, and so does a filter written in a form that the whole-line reading does not read, or
        # in a form other than a plain path or a plain folder followed by /**.
        text = (REPO / WORKFLOW).read_text(encoding="utf-8")
        last = '      - ".gitignore"\n'
        self.assertEqual(text.count(last), 2)
        head, _, tail = text.rpartition(last)
        for added in ('      - "!tools/build-portable-text.py"\n', "      - '!tools/build-portable-text.py'\n",
                      "      - !tools/build-portable-text.py\n", '      - "!**"\n', "      - 'tools/extra.py'\n",
                      '      - "tools/*.py"\n', '      - "**"\n'):
            for mutated in (head + last + added + tail, edited(text, last, last + added)):
                with self.subTest(added=added, mutated=mutated == head + last + added + tail):
                    with self.assertRaises(ValueError):
                        missing_paths(mutated, entries())


class GateTest(unittest.TestCase):
    PULL = "  pull_request:\n"
    MAIN = "      - main\n"
    RUNS_ON = "    runs-on: ubuntu-latest\n"
    RUN = f"        run: python3 -I {THIS_FILE}\n"
    WITH = "        with:\n          # The test needs no credentials after checkout, so none are kept.\n"
    CREDENTIALS = "          persist-credentials: false\n"
    VERSION = ("      - name: Check that python3 is the release that .python-version names\n"
               "        shell: bash\n        run: python3 -I tools/check-python-version.py\n")

    def text(self) -> str:
        return (REPO / WORKFLOW).read_text(encoding="utf-8")

    def test_the_workflow_is_exactly_the_gate(self):
        text = self.text()
        self.assertEqual(sorted(workflow_filters(text)), sorted(TRIGGERS))
        self.assertEqual(gate_problems(parse(text)), [])

    def test_each_trigger_covers_the_inputs_named_without_a_run(self):
        # The paths that required_paths gives with no observed input, which this class checks with no command run,
        # so the run of it in UNFILTERED catches a workflow whose paths leave out the workflow itself.
        self.assertEqual(missing_paths(self.text(), entries(), REPO, ()), [])

    def test_control_an_input_named_without_a_run_is_required(self):
        # Negative control: without its filters, the workflow, the registry, this file, SKILL, UNFILTERED and a
        # source of an entry each fail the check above in both triggers.
        for path in (WORKFLOW, REGISTRY, THIS_FILE, SKILL, UNFILTERED, "tools/sitemap_engine.py"):
            with self.subTest(path=path):
                self.assertEqual(missing_paths(without(self.text(), path), entries(), REPO, ()),
                                 [(trigger, path) for trigger in TRIGGERS])

    def test_the_unfiltered_workflow_runs_this_class(self):
        self.assertEqual(unfiltered_problems((REPO / UNFILTERED).read_text(encoding="utf-8")), [])

    def test_control_an_unfiltered_run_removed_or_narrowed_fails(self):
        # Negative control: the step that runs this class removed, repeated, changed or given a condition, a
        # continue-on-error, an env or a working folder; on its job, a needs: on a job that never runs, a strategy
        # with a matrix that is empty or with no matrix, a condition, a continue-on-error, a time limit, an env,
        # defaults, concurrency or another runner; on the workflow, an env, defaults or concurrency; a paths filter
        # or another branch on a trigger; on: spelled yes:, which PyYAML reads as on:, and a key that PyYAML reads
        # as a boolean anywhere, each fail.
        text = (REPO / UNFILTERED).read_text(encoding="utf-8")
        steps = re.findall(rf"      - name: [^\n]*\n        shell: bash\n        run: {re.escape(GATE_RUN)}\n", text)
        self.assertEqual(len(steps), 1)
        step, run, job = steps[0], f"        run: {GATE_RUN}\n", "    runs-on: ubuntu-latest\n"
        never = "\n  never:\n    if: false\n    runs-on: ubuntu-latest\n    steps:\n      - run: exit 0\n"
        self.assertTrue(text.endswith(step))
        self.assertEqual(unfiltered_problems(text + never), [])
        self.assertNotEqual(unfiltered_problems(edited(text, job, "    needs: never\n" + job) + never), [])
        for old, new in ((step, ""), (step, step + "\n" + step),
                         (run, f"        run: python3 -I {THIS_FILE} WorkflowPathsTest\n"),
                         (run, run + "        if: false\n"),
                         (run, run + "        continue-on-error: true\n"),
                         (run, run + "        env:\n          PATH: /nowhere\n"),
                         (run, run + "        working-directory: tools\n"),
                         (job, "    strategy:\n      matrix:\n        x: []\n" + job),
                         (job, "    strategy:\n      fail-fast: false\n" + job),
                         (job, "    if: false\n" + job),
                         (job, "    continue-on-error: true\n" + job),
                         (job, "    timeout-minutes: 0\n" + job),
                         (job, "    env:\n      BASH_ENV: /dev/null\n" + job),
                         (job, "    defaults:\n      run:\n        working-directory: /tmp\n" + job),
                         (job, "    concurrency: gate\n" + job),
                         (job, "    runs-on: self-hosted\n"),
                         ("\njobs:\n", "\nenv:\n  BASH_ENV: /dev/null\n\njobs:\n"),
                         ("\njobs:\n", "\ndefaults:\n  run:\n    working-directory: /tmp\n\njobs:\n"),
                         ("\njobs:\n", "\nconcurrency: gate\n\njobs:\n"),
                         ("  pull_request:\n", "  pull_request:\n    paths:\n      - \"tools/**\"\n"),
                         ("      - main\n", "      - dev\n"),
                         ("\non:\n", "\nyes:\n"),
                         ("  contents: read\n", "  contents: read\n  yes: read\n")):
            with self.subTest(new=new):
                self.assertNotEqual(unfiltered_problems(edited(text, old, new)), [])

    def test_control_a_name_runner_or_character_change_fails(self):
        # Negative control: a workflow name or a step name that is not a string, a step with no name, another
        # runner, and a character outside printable ASCII, in a comment included, each fail.
        text = self.text()
        name = re.search(r"^name: [^\n]*\n", text, re.MULTILINE).group()
        step = re.search(r"      - name: [^\n]*\n(?=        uses: )", text).group()
        for old, new in ((name, "name: [1]\n"), (step + "        uses: ", "      - uses: "), (step, "      - name: 1\n"),
                         (self.RUNS_ON, "    runs-on: windows-latest\n")):
            with self.subTest(new=new):
                self.assertNotEqual(gate_problems(parse(edited(text, old, new))), [])
        for added in ("# caf\u00e9\n", "# a\tb\n", "# a\rb\n"):
            with self.subTest(added=added), self.assertRaises(ValueError):
                parse(text + added)

    def test_control_a_narrowed_trigger_fails(self):
        # Negative control: a key under either trigger besides its paths and the push branch main, another branch,
        # or another trigger fails.
        text = self.text()
        for old, new in ((self.PULL, self.PULL + "    branches:\n      - no-such-branch\n"),
                         (self.PULL, self.PULL + "    branches-ignore: [main]\n"),
                         (self.PULL, self.PULL + "    types: [labeled]\n"),
                         (self.PULL, self.PULL + "    paths-ignore:\n      - \"tools/**\"\n"),
                         (self.MAIN, "      - dev\n"),
                         (self.MAIN, self.MAIN + "      - dev\n"),
                         (self.MAIN, self.MAIN + "    tags: [v*]\n"),
                         (self.MAIN, self.MAIN + "    paths-ignore: [tools/**]\n"),
                         ("on:\n", "on:\n  workflow_dispatch:\n")):
            with self.subTest(new=new), self.assertRaises(ValueError):
                workflow_filters(edited(text, old, new))

    def test_control_an_unexpected_shape_fails(self):
        # Negative control: a quoted or repeated on:, or a flow form of the triggers, fails.
        text = self.text()
        for old, new in (("on:\n", '"on":\n'), ("on:\n", "on: [pull_request, push]\n"),
                         ("permissions:\n", "on:\n  push:\npermissions:\n"), ("jobs:\n", "jobs: [\n")):
            with self.subTest(new=new), self.assertRaises(ValueError):
                workflow_filters(edited(text, old, new))

    def test_control_a_disabled_or_altered_gate_fails(self):
        # Negative control: a condition or continue-on-error on the job or a step, a time limit, an environment,
        # another job, a removed, reordered or altered run, wider permissions, or a checkout that keeps its
        # credentials, holds another input or gives persist-credentials as a string each fail.
        text = self.text()
        for old, new in ((self.RUNS_ON, "    if: false\n" + self.RUNS_ON),
                         (self.RUNS_ON, "    continue-on-error: true\n" + self.RUNS_ON),
                         (self.RUNS_ON, "    timeout-minutes: 1\n" + self.RUNS_ON),
                         (self.RUN, self.RUN + "        if: false\n"),
                         (self.RUN, self.RUN + "        continue-on-error: true\n"),
                         (self.RUN, self.RUN + "        env:\n          PYTHONPATH: x\n"),
                         (self.RUN, self.RUN + "        working-directory: tools\n"),
                         (self.RUN, f"        run: python3 {THIS_FILE}\n"),
                         (self.RUN, f"        run: python3 -I {THIS_FILE} RegenerateTest\n"),
                         (self.RUN, f"        run: python3 -I {THIS_FILE} || true\n"),
                         (self.VERSION, ""),
                         (self.VERSION + "\n", ""),
                         ("    steps:\n", "    steps:\n      - shell: bash\n        run: rm -rf tools\n"),
                         ("jobs:\n", "jobs:\n  other:\n    runs-on: ubuntu-latest\n    steps: []\n"),
                         ("  contents: read\n", "  contents: write\n"),
                         (self.CREDENTIALS, self.CREDENTIALS + "          ref: other\n"),
                         (self.CREDENTIALS, "          persist-credentials: true\n"),
                         (self.CREDENTIALS, '          persist-credentials: "false"\n'),
                         (self.WITH + self.CREDENTIALS, "")):
            with self.subTest(new=new):
                self.assertNotEqual(gate_problems(parse(edited(text, old, new))), [])
        swapped = edited(text, self.VERSION + "\n", "")
        swapped = edited(swapped, self.RUN, self.RUN + "\n" + self.VERSION)
        self.assertNotEqual(gate_problems(parse(swapped)), [])

    def test_control_a_yaml11_form_fails(self):
        # Negative control: persist-credentials given as no, No or off, which PyYAML reads as false and YAML 1.2 as a
        # string, fails, and so does a mapping key that PyYAML reads as a boolean, a number or a merge key, at any
        # depth below the top level; a YAML 1.2 boolean in any of its spellings, a quoted yes: key and the plain
        # top-level on: pass.
        text = self.text()
        for value in ("no", "No", "off"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse(edited(text, self.CREDENTIALS, f"          persist-credentials: {value}\n"))
        for document in ("a:\n  yes: 1\n", "a:\n  on: 1\n", "a:\n  1: x\n", "a:\n  <<: {b: 1}\n", "a: [{b: off}]\n",
                         "a: &x [*x, yes]\n"):
            with self.subTest(document=document):
                self.assertNotEqual(yaml11_forms(yaml.compose(document, Loader=UniqueKeyLoader)), [])
        for document in ("on: 1\n", '"yes": 1\n', "a:\n  'on': 1\n", "a: [x, 'no']\n",
                         *(f"a: {value}\n" for value in sorted(YAML12_BOOLEANS))):
            with self.subTest(document=document):
                self.assertEqual(yaml11_forms(yaml.compose(document, Loader=UniqueKeyLoader)), [])

    def test_control_a_uses_value_not_pinned_to_a_full_commit_sha_fails(self):
        # Negative control: the checkout pinned to a tag, a branch, an empty ref, a short, uppercase or 41-character
        # SHA, a docker image or another action, and a uses value anywhere else in the workflow that is not pinned
        # to a full 40-character commit SHA, each fail.
        text = self.text()
        pinned = re.search(r"uses: (actions/checkout@[0-9a-f]{40})", text).group(1)
        sha = pinned.partition("@")[2]
        for value in ("actions/checkout@v4", "actions/checkout@", "actions/checkout@main", f"actions/checkout@{sha[:7]}",
                      f"actions/checkout@{sha.upper()}", f"actions/checkout@{sha}0", "docker://alpine:3",
                      f"actions/setup-python@{sha}", f"./.github/actions/x@{sha}", "actions/checkout"):
            with self.subTest(value=value):
                self.assertNotEqual(gate_problems(parse(edited(text, pinned, value))), [])
        for doc in ({"jobs": {"x": {"uses": "owner/repo/.github/workflows/w.yml@main"}}},
                    {"jobs": {"x": {"steps": [{"uses": "owner/action@v1"}, {"uses": f"owner/action@{sha}"}]}}},
                    {"uses": None}):
            with self.subTest(doc=doc):
                self.assertEqual(len(unpinned_uses(doc)), 1)
        self.assertEqual(unpinned_uses({"jobs": {"x": {"uses": f"owner/repo/.github/workflows/w.yml@{sha}"}}}), [])


if __name__ == "__main__":
    unittest.main()
