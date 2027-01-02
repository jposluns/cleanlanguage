#!/usr/bin/env python3
"""Behavioural tests for the release-date logic in the release workflow.

3 pieces of release-date shell stand in
``.github/workflows/release-skill.yml``: the step that determines the expected
release date, the packaging step that passes it on, and the publication-time
checks in the publish step (the publication-window check immediately before
the create call, and the publication readback on every path that ends a
release run green: the first creation and a re-run at the same commit). These
tests EXTRACT each step script from the real workflow file and run it with
bash, the way the runner does, against fake ``gh``,
``git`` and ``date`` commands on PATH and a throwaway working directory holding
the real ``tools/skill-release-date.py`` and the real
``tools/skill-release-date-client.py``, through which every step reads it.
The fakes record every call in
order, so the tests pin both the verdicts and the ordering: the binding window
check runs after every tag operation and before the create call, the readback
runs after it, and an undated release (``RELEASE_DATED=0``) checks no date at
all, though its readback still requires the release to be immutable.
The fake ``date`` refuses any call without ``-u``, so a clock read in
local time goes red.

The fakes of ``git`` and ``gh`` answer only the calls listed in
``CALL_FORMS``, a table of the exact call shapes the workflow makes, each
with its kind (a read, or the change it makes). The fakes and the call
predicates find the row of a call through the same function, ``row_of``.
A call that matches no row is recorded by the fake that refused it, and the
run that made it fails, whatever the exit code of the step, unless the case
opts out and gives its reason as a text that is not empty or white space, so
an unknown call is never counted as harmless.
The table lists call shapes; it does not model how ``git`` or ``gh`` read
their options.

The workflow is parsed with ``yaml.safe_load`` (PyYAML, the same dependency
the release packager already relies on in the same CI job), so the step names,
the keys of each step and every ``env:`` mapping are read as the runner reads
them, not by line patterns that a blank line or a reordered key could defeat.
The environment of each step is built the way the runner builds it, from the
workflow itself: the variables the runner sets, the job ``env:`` keys, the
step ``env:`` keys (their expressions resolved from the test inputs), and the
values earlier steps wrote to ``GITHUB_ENV``. The test supplies no step
variable of its own, and it asserts that every variable a step script reads is
declared by 1 of those sources, so deleting a declaration goes red. 1
chained test runs the determine, package and publish steps in sequence,
carrying ``GITHUB_ENV`` forward.

The structure the harness models is pinned on the parsed data: the exact list
of steps; the key set of every step; ``shell: bash`` on every modelled step;
the ``env:`` key set of the job and of every modelled step; no step or job
``env:`` key overlapping a key an earlier step writes to ``GITHUB_ENV`` (so no
result depends on the precedence the runner gives the 2, which these tests
do not model); no step other than the validate and determine steps naming
``GITHUB_ENV`` in any form, and every mention in those 2 being a write in
the 1 form the harness reads; no step naming ``GITHUB_PATH``; no duplicate
mapping key anywhere in the file (``safe_load`` would otherwise keep the last
silently); and no read of the repository immutable-releases setting, which the
workflow token cannot read, so the publication readback is the only
immutability check. Mutation tests apply defects to the real workflow text,
among them a blank line before an ``env:`` override, an unmodelled step
writing ``RELEASE_DATED=0``, and other forms of those defects, and require the
structural checks to name each one. Residual: a write to the runner command
files that never names ``GITHUB_ENV`` (for example a path built from pieces,
or a write from inside an action) is not detected; the pinned step list and
key sets are what keep such a step out.

No path re-uploads the assets of a published release.
This workflow never republishes a published release, so the force input is
refused against one and only moves the tag of a release that is not yet
published. The
ImmutableReleaseTest cases pin that behaviour and the wording of every
published-release refusal, and a structural check names any return of an
asset upload, of a clobbering call other than the verification download, of
the old step name or the old republish wording, and any change to the 1
readback per success path. Residual: the wording check is a list of known
strings, so a new wording that offers a republish in other words is not
caught; the behavioural cases are the guard that does not depend on wording.

The public release notes are the committed file ``release-notes/<version>.md``,
which the create call passes with ``--notes-file``; the workflow never asks
GitHub to generate notes. The publish step requires the notes only where it
would publish: after its published-release branch, which ends every run on a
published release, and before any tag operation or release creation, it runs
the release notes checker, ``tools/release-notes-text.py``, which refuses a
file that is missing, is not a regular file, lies behind a symbolic link, or
does not follow the release notes format: a first line that names its
version, then empty lines and bullet lines of plain text from a closed set
of characters, each with a letter and no version number other than the
version of the file. NotesStepTest pins that refusal for
each form in NOTES_REFUSED, checking each run before the next one starts and
starting each from the same state; a witness case shows that every form
passes the step once the check is replaced by a no-op, and another shows that
a tag pushed in one form that is not the last is seen there and in no other
form. The refusal ends with the recovery lines of
notes_recovery for the state the run read: the tag not on origin, on origin
at the built commit after a tag push, or on origin at another commit; a case
shows that each way they name publishes a new commit from the state a
refused tag push leaves, and that a dispatch from main without the force
input does not. NotesVersionTest runs the publish step at SECOND_VERSION, so
a notes path written out for the fixture version 1.0.15 fails there, and the
notes of 1.0.15 copied under the name of SECOND_VERSION are refused, with
their own version line or with the version line of SECOND_VERSION.
ChainedRunTest shows that a dispatch at the tag of a published release
verifies it with no notes file, and that a re-run of a refused run on a
later UTC day stops at an earlier check. NotesTextTest pins the checker on
its own, each refusal with its reason, on NOTES_REFUSED_CHARACTERS too, and
the whole set of characters a bullet line may hold (NOTES_TEXT_CHARACTERS).
tools/check-portable-text-sync.sh runs the same checker on the notes of the
SKILL.md version on every pull request and push to main. Residual: the
checker reads the shape of the notes, not what the text says, and binds the
file to its version only through its name, its first line and the version
numbers its bullet lines may name; its content is reviewed with the version
bump.

They run offline: nothing reaches GitHub or any network.
"""

from __future__ import annotations

import difflib
import hashlib
import importlib.util
import inspect
import itertools
import json
import math
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
WORKFLOW = REPO / ".github" / "workflows" / "release-skill.yml"
EXTRACTOR = REPO / "tools" / "skill-release-date.py"
CLIENT = REPO / "tools" / "skill-release-date-client.py"
NOTES_CHECKER = REPO / "tools" / "release-notes-text.py"

# The extractor file name. Each caller reaches the extractor only
# through tools/skill-release-date-client.py, whose name does not contain
# it, so in a caller the lines that name it are only the messages and
# comments listed with the caller (none, in the release workflow, which
# has no line naming a .py file outside a launch); any other
# line that names it, a launch in any form among them (any interpreter,
# quoted or not, any options, a continuation line, or the script run by
# its shebang), fails the launch test. Residual: a launch that builds the
# name from parts or reads it from a variable is not seen.
EXTRACTOR_NAME = 'skill-release-date.py'


def extractor_mentions(text: str) -> list:
    """Each line of ``text`` that names the extractor, once per mention."""
    return [line for line in text.split("\n") for _ in range(line.count(EXTRACTOR_NAME))]


# The forms a direct launch could take; each must fail the launch test.
LAUNCH_PROBES = (
    'python3 -X utf8 tools/skill-release-date.py --baseline',
    'python3 -I \\\n  tools/skill-release-date.py --baseline',
    'tools/skill-release-date.py --baseline',
    '"${PYTHON:-python3}" tools/skill-release-date.py --baseline',
    '"python3" tools/skill-release-date.py --baseline',
)

# The client file name, checked the same way. In a caller, the
# lines that name it are only the comments and the launches listed with
# the caller (only launches, in the release workflow), each launch
# exactly "python3 -I tools/skill-release-date-client.py" and its
# arguments, so any other line that names it fails:
# a launch without -I, with another interpreter word, quoted or from a
# variable, over a continuation line, by its shebang, or 1 more launch in
# the listed form. Residual: a launch that builds the name from parts or
# reads it from a variable is not seen.
CLIENT_NAME = 'skill-release-date-client.py'


def client_mentions(text: str) -> list:
    """Each line of ``text`` that names the client, once per mention."""
    return [line for line in text.split("\n") for _ in range(line.count(CLIENT_NAME))]


# The forms another client launch could take; each must fail the check.
CLIENT_LAUNCH_PROBES = (
    'python3 tools/skill-release-date-client.py baseline',
    '"python3" -I tools/skill-release-date-client.py baseline',
    'python3 -X utf8 tools/skill-release-date-client.py baseline',
    'python3 -I \\\n  tools/skill-release-date-client.py baseline',
    'tools/skill-release-date-client.py baseline',
    '"${PYTHON:-python3}" -I tools/skill-release-date-client.py baseline',
    'python3 -I tools/skill-release-date-client.py baseline',
)

# The lines of the release workflow that name the client: its launches
# only; no comment there names it.
WORKFLOW_CLIENT_MENTIONS = (
    '          baseline="$(python3 -I tools/skill-release-date-client.py baseline)" || prc=$?',
    '          released="$(python3 -I tools/skill-release-date-client.py extract-file cleanlanguage/skills/cleanlanguage/SKILL.md)" || rc=$?',
    '              requirement="$(python3 -I tools/skill-release-date-client.py requires-date "${VERSION}")" || rc=$?',
    '                python3 -I tools/skill-release-date-client.py publish-window "${released}" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >/dev/null || rc=$?',
    '              release_date="$(python3 -I tools/skill-release-date-client.py published-day "${published_at}")" || rc=$?',
    '                python3 -I tools/skill-release-date-client.py confirm-published "${released}" "${published_at}" >/dev/null || rc=$?',
    '            python3 -I tools/skill-release-date-client.py publish-window "${RELEASE_DATE}" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >/dev/null || rc=$?',
    '            python3 -I tools/skill-release-date-client.py confirm-published "${RELEASE_DATE}" "${published_at}" >/dev/null || rc=$?',
    '            baseline="$(python3 -I tools/skill-release-date-client.py baseline)" || prc=$?',
)

# The lines of the release workflow that name the extractor: none. Its
# failure messages and comments name "the release-date
# extractor", so any line that names the file is a new mention.
WORKFLOW_MENTIONS = ()
VCS = "git"
COMMIT = "c" * 40
OTHER_COMMIT = "d" * 40
def notes_text(version: str, body: str = "- Updated the skill.\n") -> str:
    """Release notes of version: the first line that names the version, as
    the release notes checker requires, then body."""
    return f"<!-- Release notes of version {version} -->\n{body}"


# The release notes of the fixture release, kept as release-notes/1.0.15.md
# in the working directory of every step run.
NOTES_TEXT = notes_text("1.0.15")
# A second release version, which NotesVersionTest runs the publish step at,
# so a notes path written out for the fixture version 1.0.15 in place of the
# version of the run fails there.
SECOND_VERSION = "2.3.7"


def notes_refusal(version: str) -> str:
    """The refusal line of the publish step for a release notes file that the
    release notes checker refuses, at version and its tag."""
    return (f"Refusing to publish v{version}: the release notes file release-notes/{version}.md is missing, is"
            " not a regular file, or does not follow the release notes format, whose first line names version"
            f" {version} (see the reason above). No release was created.")


# The refusal line at the fixture version.
NOTES_REFUSAL = notes_refusal("1.0.15")


def notes_recovery(version: str, remote_tag: str = "", released: str = "2026-11-15") -> list[str]:
    """The recovery lines that follow the refusal line, in order, for a run at
    version that built COMMIT, with the tag on origin at remote_tag (empty
    when it is not on origin) and the Released date released (empty for an
    undated release). Each way it names works from that state: a re-run of
    the refused run builds the same commit and cannot publish. On a UTC day
    that the Released line admits it stops at the notes check unless an
    earlier check stops it first, and for a dated release on any other UTC
    day, and once the release is published, an earlier check stops it: the
    Released date check, or the check of the published release
    (ChainedRunTest runs these cases). So each way
    releases a new commit on main under the same tag, and a tag that is on
    origin is first deleted or moved with the force input."""
    tag, notes = f"v{version}", f"release-notes/{version}.md"
    recover = (" To recover, first land a commit on main that adds the high-level notes for version"
               f" {version} as {notes}.")
    if released:
        lines = [f"A re-run of this run builds the same commit {COMMIT} and cannot publish. On a UTC day that its"
                 f" Released line ({released}) admits it stops at this notes check again unless an earlier check"
                 " stops it first. On any other UTC day, and once the release is published, an earlier check"
                 " stops it before this one: the Released date check, or the check of the published release."
                 + recover,
                 f"If you will publish on a UTC day that the Released line ({released}) does not admit, re-stamp"
                 " the Released line of SKILL.md and of the short skill (and the renderings) for that day in the"
                 " same commit."]
    else:
        lines = [f"A re-run of this run builds the same commit {COMMIT} and stops at this notes check again unless"
                 " an earlier check stops it first." + recover]
    if not remote_tag:
        lines.append(f"The tag {tag} is not on origin, so then dispatch this workflow from main with tag {tag},"
                     f" or push {tag} at the new commit (git tag -f {tag} <commit>, then git push origin"
                     f" refs/tags/{tag}).")
    else:
        lines += [f"The tag {tag} is on origin at {remote_tag}, so then do one of these:",
                  f"  - delete the remote tag (git push origin --delete refs/tags/{tag}) and release again,"
                  f" either by pushing {tag} at the new commit (git tag -f {tag} <commit>, then git push origin"
                  f" refs/tags/{tag}) or by dispatching this workflow from main with tag {tag};",
                  f"  - or dispatch this workflow from main with tag {tag} and the force input; with no"
                  " published release, force only moves the unpublished tag to the new commit, and without it"
                  " that dispatch refuses to move the tag."]
    return lines


# The prefix of every reason the release notes checker prints.
NOTES_REASON = "release-notes-text: "

# The variables the runner itself sets for every step, which a step may read
# without declaring them.
RUNNER_VARIABLES = ("GITHUB_ENV", "GITHUB_REPOSITORY", "GITHUB_SHA", "GITHUB_EVENT_NAME")

RELEASE_TAG_EXPRESSION = (
    "${{ github.event_name == 'workflow_dispatch' && inputs.tag || github.ref_name }}"
)


VALIDATE = "Read and validate the version"
PUBLISH = "Create or verify GitHub Release"
DETERMINE = "Determine the expected release date"
PACKAGE = "Validate, package, and verify the skill zip"
CHECKOUT = "Check out repository"
MODELLED = (VALIDATE, DETERMINE, PACKAGE, PUBLISH)
JOB = "package-and-release"

# The exact steps of the release job, in order.
EXPECTED_STEPS = [CHECKOUT, VALIDATE, DETERMINE, PACKAGE, PUBLISH]

# The keys of the release job, and of each of its steps. The step keys the
# harness models are name, env, shell and run; any other key on a modelled
# step, for example a step-level if or continue-on-error, changes what the
# runner does without the harness seeing it, so it fails the suite until the
# harness models it.
JOB_KEYS = {"runs-on", "env", "steps"}
MODELLED_STEP_KEYS = {"name", "env", "shell", "run"}
STEP_KEYS = {
    CHECKOUT: {"name", "uses", "with"},
    VALIDATE: {"name", "shell", "run"},
    DETERMINE: {"name", "env", "shell", "run"},
    PACKAGE: {"name", "shell", "run"},
    PUBLISH: {"name", "env", "shell", "run"},
}

# The env: keys the job and each modelled step declare, and the keys the
# steps before each named step write to GITHUB_ENV.
JOB_ENV_KEYS = {"RELEASE_TAG", "OLDER_TAG_ADVICE", "TAG_GONE_ADVICE", "SUPERSEDED_RELEASE_ADVICE"}
STEP_ENV_KEYS = {VALIDATE: set(), DETERMINE: {"GH_TOKEN"}, PACKAGE: set(), PUBLISH: {"GH_TOKEN", "FORCE"}}
GITHUB_ENV_WRITES = {
    VALIDATE: set(),
    DETERMINE: {"VERSION"},
    PACKAGE: {"VERSION", "RELEASE_DATED", "RELEASE_DATE"},
    PUBLISH: {"VERSION", "RELEASE_DATED", "RELEASE_DATE"},
}

# The only steps that may write GITHUB_ENV, and the 1 form of write the
# harness reads. Every mention of GITHUB_ENV in those steps must be such a
# write; any mention in any other step fails, whatever its form.
GITHUB_ENV_WRITERS = (VALIDATE, DETERMINE)
CANONICAL_WRITE = re.compile(r"echo \"([A-Z_][A-Z0-9_]*)=[^\"]*\" >> \"\$\{GITHUB_ENV\}\"")


def env_mapping(value, where: str) -> dict[str, str]:
    """An env: mapping as parsed, checked to hold only string keys and values,
    the only form the harness models."""
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise AssertionError(f"the env: of {where} is not a mapping: {value!r}")
    for key, item in value.items():
        if not isinstance(key, str) or not isinstance(item, str):
            raise AssertionError(f"the env: of {where} has a non-string entry {key!r}: {item!r}")
    return dict(value)


def dumped(value) -> str:
    return json.dumps(value, default=str)


class Workflow:
    """The release workflow, parsed with yaml.safe_load."""

    def __init__(self, text: str):
        self.text = text
        self.data = yaml.safe_load(text)
        self.job = self.data["jobs"][JOB]
        self.steps = self.job["steps"]

    def step_names(self) -> list:
        return [step.get("name") for step in self.steps]

    def step(self, name: str) -> dict:
        matches = [step for step in self.steps if step.get("name") == name]
        if len(matches) != 1:
            raise AssertionError(f"the workflow has {len(matches)} steps named {name!r}")
        return matches[0]

    def step_script(self, name: str) -> str:
        """The run: script of the step ``name``."""
        run = self.step(name).get("run")
        if not isinstance(run, str):
            raise AssertionError(f"step {name!r} has no run block")
        script = run.rstrip() + "\n"
        if "${{" in script:
            raise AssertionError(f"step {name!r} uses an expression the test cannot supply")
        return script

    def step_env(self, name: str) -> dict[str, str]:
        """The env: keys the workflow declares for the step ``name``, raw."""
        return env_mapping(self.step(name).get("env"), f"step {name!r}")

    def step_keys(self, name: str) -> set[str]:
        return set(self.step(name))

    def job_env(self) -> dict[str, str]:
        """The env: keys the workflow declares for the release job, raw."""
        return env_mapping(self.job.get("env"), f"job {JOB!r}")

    def github_env_writes(self, name: str) -> set[str]:
        """The keys the steps before ``name`` write to GITHUB_ENV."""
        written = set()
        for earlier in self.steps[: self.step_names().index(name)]:
            run = earlier.get("run")
            if isinstance(run, str):
                written |= set(CANONICAL_WRITE.findall(run))
        return written


def problems_layout(wf: Workflow) -> list[str]:
    problems = []
    jobs = sorted(wf.data["jobs"])
    if jobs != [JOB]:
        problems.append(f"the workflow jobs are {jobs}, not [{JOB!r}]")
    for key in ("env", "defaults"):
        if key in wf.data:
            problems.append(f"the workflow carries a top-level {key}: key the harness does not model")
    if set(wf.job) != JOB_KEYS:
        problems.append(f"job {JOB!r} carries the keys {sorted(wf.job)}, not {sorted(JOB_KEYS)}")
    return problems


def problems_step_list(wf: Workflow) -> list[str]:
    names = wf.step_names()
    if names != EXPECTED_STEPS:
        return [f"the workflow steps are {names}, not the pinned list {EXPECTED_STEPS}"]
    return []


def problems_step_keys(wf: Workflow) -> list[str]:
    problems = []
    for step in wf.steps:
        name = step.get("name")
        keys = set(step)
        if name in STEP_KEYS and keys != STEP_KEYS[name]:
            problems.append(f"step {name!r} carries the keys {sorted(keys)}, not {sorted(STEP_KEYS[name])}")
        if name in MODELLED:
            if not keys <= MODELLED_STEP_KEYS:
                problems.append(f"step {name!r} carries keys the harness does not model: {sorted(keys - MODELLED_STEP_KEYS)}")
            shell = step.get("shell")
            if shell != "bash":
                problems.append(f"step {name!r} runs under shell {shell!r}, not bash")
    return problems


def problems_env(wf: Workflow) -> list[str]:
    problems = []
    job = wf.job_env()
    if set(job) != JOB_ENV_KEYS:
        problems.append(f"job {JOB!r} declares env keys {sorted(job)}, not {sorted(JOB_ENV_KEYS)}")
    for name in MODELLED:
        declared = wf.step_env(name)
        if set(declared) != STEP_ENV_KEYS[name]:
            problems.append(f"step {name!r} declares env keys {sorted(declared)}, not {sorted(STEP_ENV_KEYS[name])}")
        written = wf.github_env_writes(name)
        if written != GITHUB_ENV_WRITES[name]:
            problems.append(f"the steps before {name!r} write {sorted(written)} to GITHUB_ENV, not {sorted(GITHUB_ENV_WRITES[name])}")
        overlap = set(job).union(declared).intersection(written)
        if overlap:
            problems.append(f"step {name!r} declares env keys an earlier step writes to GITHUB_ENV: {sorted(overlap)}")
    return problems


def problems_runner_files(wf: Workflow) -> list[str]:
    problems = []
    outside = dumped({key: value for key, value in wf.job.items() if key != "steps"})
    for token in ("GITHUB_ENV", "GITHUB_PATH"):
        if token in outside:
            problems.append(f"job {JOB!r} names {token} outside its steps")
    for step in wf.steps:
        name = step.get("name")
        if "GITHUB_PATH" in dumped(step):
            problems.append(f"step {name!r} names GITHUB_PATH, which no step may write")
        if name not in GITHUB_ENV_WRITERS:
            if "GITHUB_ENV" in dumped(step):
                problems.append(f"step {name!r} names GITHUB_ENV, which only {list(GITHUB_ENV_WRITERS)} may write")
            continue
        run = step.get("run") if isinstance(step.get("run"), str) else ""
        if "GITHUB_ENV" in dumped({key: value for key, value in step.items() if key != "run"}):
            problems.append(f"step {name!r} names GITHUB_ENV outside its run: script")
        mentions, writes = run.count("GITHUB_ENV"), len(CANONICAL_WRITE.findall(run))
        if mentions != writes:
            problems.append(f"step {name!r} names GITHUB_ENV {mentions} times but makes {writes} writes in the modelled form")
    return problems


def problems_setting_endpoint(wf: Workflow) -> list[str]:
    # GitHub documents the immutable-releases setting endpoint as needing
    # administration read access, which the workflow token cannot be granted.
    if "immutable-releases" in wf.text:
        return ["the workflow names the immutable-releases setting endpoint, which the workflow token cannot read"]
    return []


def problems_duplicate_keys(wf: Workflow) -> list[str]:
    """Every mapping key repeated within 1 mapping, from the composed node
    tree (no object is constructed), since safe_load keeps the last silently."""
    problems = []
    pending = [yaml.compose(wf.text, Loader=yaml.SafeLoader)]
    while pending:
        node = pending.pop()
        if isinstance(node, yaml.MappingNode):
            seen = set()
            for key, value in node.value:
                label = key.value if isinstance(key, yaml.ScalarNode) else None
                if label in seen:
                    problems.append(f"line {key.start_mark.line + 1} repeats the key {label!r}")
                seen.add(label)
                pending.extend((key, value))
        elif isinstance(node, yaml.SequenceNode):
            pending.extend(node.value)
    return problems


# Text the workflow carried while it offered a force republish of a
# published release or re-uploaded its assets, and the old step name; none of
# it may return.
STALE_REPUBLISH_TEXT = (
    "Overwrite an already published release",
    "force is enabled; overwriting",
    "Republish deliberately with a manual dispatch",
    "republish deliberately with a manual dispatch",
    "force input to overwrite",
    "deliberate force republish",
    "except by a deliberate manual dispatch",
    "force dispatch",
    "after a force",
    "Force readback",
    "Create or update GitHub Release",
)

# The publication readback labels of the publish step, in order: 1 for each
# path that ends a run green, dated or not (a re-run at the same commit, and
# the first creation).
READBACK_LABELS = ["Re-run readback", "First-publication readback"]
READBACK_CALL = re.compile(r"confirm_published_release \"([^\"]+)\"")


def problems_republish(wf: Workflow) -> list[str]:
    """No asset upload, no clobbering call but the verification
    download, none of the old republish wording, and exactly 1 readback per
    success path of the publish step."""
    problems = []
    for number, line in enumerate(wf.text.split("\n"), 1):
        if "release upload" in line:
            problems.append(f"line {number} uploads release assets, which a published release cannot take")
        if "--clobber" in line and "release download" not in line:
            problems.append(f"line {number} clobbers outside the verification download")
    for stale in STALE_REPUBLISH_TEXT:
        if stale in wf.text:
            problems.append(f"the workflow carries the stale republish text {stale!r}")
    if PUBLISH in wf.step_names():
        labels = READBACK_CALL.findall(wf.step_script(PUBLISH))
        if labels != READBACK_LABELS:
            problems.append(f"the publish step reads back under the labels {labels}, not {READBACK_LABELS}")
    return problems


def problems_superseded_advice(wf: Workflow) -> list[str]:
    """The superseded-release note has 1 source, the job env value
    SUPERSEDED_RELEASE_ADVICE, and the force input description repeats it
    once, verbatim. In the determine and publish steps every remedy line (an
    echo line naming a corrective new version, or the OLDER_TAG_ECHO or
    TAG_GONE_ECHO line) is followed, before its block ends at exit 1, else,
    fi or }, by exactly 1 SUPERSEDED_ECHO, the note prints nowhere else,
    and no script carries the note's words inline. The remedy and print
    counts are pinned, so the probe cannot pass empty. Residual: a remedy
    phrased without the word corrective is not found, the same residual as
    test_every_remedy_names_a_corrective_new_version; the behavioural tests
    are the guard that does not depend on wording. The constants it reads
    are declared with the other advice constants below; every call runs
    after import."""
    problems = []
    key = "SUPERSEDED_RELEASE_ADVICE"
    value = wf.job_env().get(key)
    if value != SUPERSEDED_RELEASE_ADVICE:
        problems.append(f"job {JOB!r} declares {key} as {value!r}, not the pinned note")
    copies = wf.text.count(SUPERSEDED_RELEASE_ADVICE)
    if copies != 2:
        problems.append(f"the note {key} appears {copies} times in the workflow, not 2 (the job env and the force input description)")
    description = wf.data.get("on", wf.data.get(True))["workflow_dispatch"]["inputs"]["force"]["description"]
    in_description = description.count(SUPERSEDED_RELEASE_ADVICE)
    if in_description != 1:
        problems.append(f"the force input description carries the note {key} {in_description} times, not once")
    close = "\" >" + chr(38) + "2"
    for name, (expected_remedies, expected_prints) in SUPERSEDED_SITES.items():
        script = wf.step_script(name)
        for phrase in SUPERSEDED_PHRASES:
            if phrase in script:
                problems.append(f"step {name!r} carries the note's words {phrase!r} inline; it prints {key} only through {SUPERSEDED_ECHO!r}")
        lines = script.splitlines()
        remedies = [i for i, line in enumerate(lines)
                    if ("echo " in line and "corrective" in line) or line.strip() in (OLDER_TAG_ECHO, TAG_GONE_ECHO)]
        if len(remedies) != expected_remedies:
            problems.append(f"step {name!r} names {len(remedies)} remedy lines, not the pinned {expected_remedies}")
        covered = set()
        for i in remedies:
            # The rest of the remedy line after its own echo, then each line
            # to the end of its block (that line included).
            tail = lines[i].split(close, 1)
            pieces = [tail[1] if len(tail) == 2 else ""]
            j = i
            while "exit 1" not in pieces[-1] and pieces[-1].strip() not in ("else", "fi", "}"):
                j += 1
                if j >= len(lines):
                    break
                pieces.append(lines[j])
            prints = "\n".join(pieces).count(SUPERSEDED_ECHO)
            if prints != 1:
                problems.append(f"step {name!r} line {i + 1} names a remedy that is followed by {prints} prints of {key}, not 1")
            covered.update(range(i, j + 1))
        total = script.count(SUPERSEDED_ECHO)
        inside = sum(lines[i].count(SUPERSEDED_ECHO) for i in covered)
        if total != inside:
            problems.append(f"step {name!r} prints {key} {total - inside} times outside a remedy block")
        if total != expected_prints:
            problems.append(f"step {name!r} prints {key} {total} times, not the pinned {expected_prints}")
    return problems


STRUCTURAL_CHECKS = (
    problems_layout, problems_step_list, problems_step_keys, problems_env,
    problems_runner_files, problems_setting_endpoint, problems_duplicate_keys,
    problems_republish, problems_superseded_advice,
)


def structural_problems(wf: Workflow) -> list[str]:
    return [problem for check in STRUCTURAL_CHECKS for problem in check(wf)]


WORKFLOW_TEXT = WORKFLOW.read_text(encoding="utf-8")
WF = Workflow(WORKFLOW_TEXT)
step_names = WF.step_names
step_script = WF.step_script
step_env = WF.step_env
step_keys = WF.step_keys
job_env = WF.job_env
github_env_writes = WF.github_env_writes


def script_reads(script: str) -> set[str]:
    """The upper-case variables a step script reads and does not set itself."""
    read = set(re.findall(r"\$\{?([A-Z_][A-Z0-9_]*)", script))
    assigned = set(re.findall(r"(?m)^\s*(?:local\s+|export\s+)?([A-Z_][A-Z0-9_]*)=", script))
    return read - assigned


# CALL_FORMS: every git and gh call the release workflow makes, by its
# exact shape, as 1 row each: the row name, the program, the arguments after
# the program, and the kind of the call. The kind is "read" for a call that
# changes neither a tag nor a release, and otherwise names the change: "tag"
# for a local tag, "push" for a push of the tag to origin, "create" for a
# release creation. Each argument is a template: its text matches only
# itself, and each slot of SLOTS in it matches the slot's pattern. A call
# matches a row only when it names the row's program and has exactly as many
# arguments as the row, each matching its template in full, so a call that
# adds an argument to a row, drops 1 or joins 2 does not match that row.
# The fakes of git and gh answer a call by the row it matches, and the call
# predicates below read a recorded call by the same row, so the routing is
# written once, here. A call that matches no row is off the table: the fake
# records it in the state file "unmodelled", gives no answer and exits 97,
# and run_step fails the run that made it, whatever the exit code of the
# step, unless the case opts out with a reason. The
# table states the call shapes of the workflow only; it does not model how
# git or gh read their options.
CALL_FORMS = (
    ("fetch", "git", ("fetch", "--quiet", "origin", "main"), "read"),
    ("show", "git", ("show", "FETCH_HEAD:cleanlanguage/skills/cleanlanguage/SKILL.md"), "read"),
    ("status", "gh", ("api", "--include", "--silent", "repos/<REPO>/releases/tags/<TAG>"), "read"),
    ("published_at", "gh", ("api", "repos/<REPO>/releases/tags/<TAG>", "--jq", ".published_at"), "read"),
    ("lookup", "git", ("ls-remote", "origin", "refs/tags/<TAG>^{}", "refs/tags/<TAG>"), "read"),
    ("immutable", "gh", ("api", "repos/<REPO>/releases/tags/<TAG>", "--jq", ".immutable"), "read"),
    ("rev-parse", "git", ("rev-parse", "<COMMIT>^{commit}"), "read"),
    ("view", "gh", ("release", "view", "<TAG>", "--json", "assets", "--jq", ".assets[].name"), "read"),
    ("download", "gh", ("release", "download", "<TAG>", "--dir", "<DIR>", "--clobber",
                        "--pattern", "cleanlanguage.zip", "--pattern", "cleanlanguage.zip.sha256",
                        "--pattern", "cleanlanguage-<VERSION>.zip", "--pattern", "cleanlanguage-<VERSION>.zip.sha256",
                        "--pattern", "cleanlanguage-plugin-<VERSION>.zip",
                        "--pattern", "cleanlanguage-plugin-<VERSION>.zip.sha256", "--pattern", "SHA256SUMS"),
     "read"),
    ("download-flat", "gh", ("release", "download", "<TAG>", "--dir", "<DIR>", "--clobber",
                             "--pattern", "cleanlanguage.zip", "--pattern", "cleanlanguage.zip.sha256",
                             "--pattern", "cleanlanguage-<VERSION>.zip",
                             "--pattern", "cleanlanguage-<VERSION>.zip.sha256",
                             "--pattern", "cleanlanguage-plugin-<VERSION>.zip",
                             "--pattern", "cleanlanguage-plugin-<VERSION>.zip.sha256",
                             "--pattern", "cleanlanguage-flat-<VERSION>.zip",
                             "--pattern", "cleanlanguage-flat-<VERSION>.zip.sha256", "--pattern", "SHA256SUMS"),
     "read"),
    ("tag", "git", ("tag", "<TAG>", "<COMMIT>"), "tag"),
    ("push", "git", ("push", "origin", "refs/tags/<TAG>"), "push"),
    ("tag-force", "git", ("tag", "-f", "<TAG>", "<COMMIT>"), "tag"),
    ("push-force", "git", ("push", "--force", "origin", "refs/tags/<TAG>"), "push"),
    ("create", "gh", ("release", "create", "<TAG>", "--verify-tag", "dist/cleanlanguage.zip",
                      "dist/cleanlanguage.zip.sha256", "dist/cleanlanguage-<VERSION>.zip",
                      "dist/cleanlanguage-<VERSION>.zip.sha256", "dist/cleanlanguage-plugin-<VERSION>.zip",
                      "dist/cleanlanguage-plugin-<VERSION>.zip.sha256", "dist/SHA256SUMS",
                      "--title", "Clean Language <TAG>",
                      "--notes-file", "release-notes/<VERSION>.md"), "create"),
    ("create-flat", "gh", ("release", "create", "<TAG>", "--verify-tag", "dist/cleanlanguage.zip",
                           "dist/cleanlanguage.zip.sha256", "dist/cleanlanguage-<VERSION>.zip",
                           "dist/cleanlanguage-<VERSION>.zip.sha256", "dist/cleanlanguage-plugin-<VERSION>.zip",
                           "dist/cleanlanguage-plugin-<VERSION>.zip.sha256", "dist/cleanlanguage-flat-<VERSION>.zip",
                           "dist/cleanlanguage-flat-<VERSION>.zip.sha256", "dist/SHA256SUMS",
                           "--title", "Clean Language <TAG>",
                           "--notes-file", "release-notes/<VERSION>.md"), "create"),
)
# The slots of the templates. No slot pattern matches a text that starts
# with -, so no slot takes an option. Each character that a pattern names,
# such as the v and the dots of a tag, matches only itself, and each class
# matches only its own characters. SLOT_RULES states each pattern again in
# plain Python, and test_each_slot_matches_exactly_the_values_its_rule_allows
# requires the pattern and the rule to agree on every value 1 character
# from the sample of the slot. test_each_predicate_reads_only_the_calls_of_its_rows
# puts each value of SLOT_NEAR_MISSES in place of each slot of each row.
SLOTS = {
    "<TAG>": r"v[0-9]+\.[0-9]+\.[0-9]+",
    "<VERSION>": r"[0-9]+\.[0-9]+\.[0-9]+",
    "<COMMIT>": r"[0-9a-f]{40}",
    "<REPO>": r"[A-Za-z0-9_.]+/[A-Za-z0-9_.]+",
    "<DIR>": r"/[^\n]*",
}
# The kind of each row, and the programs whose calls the table covers.
ROW_KINDS = {name: kind for name, _program, _template, kind in CALL_FORMS}
TABLE_PROGRAMS = ("git", "gh")


def token_matches(template, arg):
    """Whether arg matches the argument template in full: each slot by its
    pattern in SLOTS, and every other character as itself."""
    pattern = "".join(SLOTS.get(piece, re.escape(piece)) for piece in re.split(r"(<[A-Z]+>)", template))
    return re.fullmatch(pattern, arg) is not None


def row_of(program, args):
    """The name of the row of CALL_FORMS that the call of program with args
    matches, or None when it matches no row."""
    for name, row_program, template, _kind in CALL_FORMS:
        if row_program != program:
            continue
        if len(template) != len(args):
            continue
        if all(token_matches(piece, arg) for piece, arg in zip(template, args)):
            return name
    return None


# Every fake records its call in calls.log and reads its state files.
FAKE_COMMON = """
import hashlib, json, os, re, sys
STATE = os.environ["FAKE_STATE"]
NAME = os.path.basename(sys.argv[0])
ARGS = sys.argv[1:]
with open(os.path.join(STATE, "calls.log"), "a", encoding="utf-8") as log:
    log.write(json.dumps([NAME, ARGS]) + "\\n")
def read(name, default=""):
    path = os.path.join(STATE, name)
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as handle:
        return handle.read()
"""

# The fakes of git and gh then find the row of their call with the same
# CALL_FORMS, SLOTS and functions the predicates use. Each fake matches by
# the program it stands for, not by its file name, so a copy of the fake gh
# under another name answers as gh. A call that matches no row is recorded in
# "unmodelled" and refused with exit 97, with no answer and no other change.
FAKE_TABLE = """
CALL_FORMS = """ + repr(CALL_FORMS) + """
SLOTS = """ + repr(SLOTS) + "\n" + "".join(inspect.getsource(function) for function in (token_matches, row_of)) + """
ROW = row_of(PROGRAM, ARGS)
if ROW is None:
    with open(os.path.join(STATE, "unmodelled"), "a", encoding="utf-8") as handle:
        handle.write(json.dumps([NAME, ARGS]) + "\\n")
    print("fake " + PROGRAM + ": call off the table CALL_FORMS: " + json.dumps(ARGS), file=sys.stderr)
    sys.exit(97)
"""

# The state files through which the fakes model a change: the local tag, the
# tag on origin, every release creation, which the fake gh appends to
# gh_writes, and every call off CALL_FORMS, which the fakes of git and gh
# append to unmodelled. A step that changed nothing and made no call off the
# table leaves all 4 as they were.
FAKE_WRITE_STATE = ("local_tag", "remote_tag", "gh_writes", "unmodelled")
# The seconds a step run allows the step, and every process that still holds
# the output of the step, to exit before the run fails its test, so a step
# that hangs, or that leaves a process holding its output, cannot hang the
# suite (see run_step). A case may lower it through step_run_limit.
STEP_RUN_LIMIT = 60
# The seconds a step run allows, counted from the moment the step itself
# exits, for the processes that still hold the pipe the step inherited to
# exit before the run fails its test, however long another process holds the
# output of the step. Bytes written to the pipe do not end the wait; only
# its end of file does. A process that closes the descriptors it inherited
# no longer holds the pipe, so it is not waited for, and a change it makes
# after the step exits is missed (see pipe_ended_within_wait). A case may
# lower it through step_process_wait.
STEP_PROCESS_WAIT = 60


# The wait after the exit of the step is pipe_ended_within_wait. All that
# it uses is an argument, and run_step calls it with the real parts.
# test_the_whole_wait_on_a_scripted_clock_gives_its_exact_verdict drives it
# through a table on a scripted clock, in no real time.
# test_run_step_hands_the_real_parts_to_the_wait_and_uses_its_verdict
# drives the call in run_step, and
# test_the_threads_of_the_wait_start_and_wait_as_asked the 2 small
# functions below. The 2 cases in real time,
# test_a_process_still_holding_the_pipe_after_the_wait_fails_its_test and
# test_the_wait_after_the_step_exits_counts_from_its_exit, drive the real
# parts on a real step.
# What stays open: the host may let a thread note its moment late, and a
# process that closes the pipe but lives on is not waited for.
def start_thread(work):
    """Start work() in a daemon thread and return the thread."""
    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    return thread


def join_thread(thread, seconds):
    """Wait for the thread to end, for seconds at most, or without a limit
    when seconds is None."""
    thread.join(seconds)


def pipe_ended_within_wait(wait_for_exit, read_piece, close_pipe, read_output, wait, clock, start, join):
    """Whether the pipe that a step inherited reached its end of file at
    most wait seconds after the step exited.

    wait_for_exit() returns once the step has exited. read_piece() returns
    the next piece of the pipe, empty at its end of file. close_pipe()
    closes its read end. read_output() returns once the output of the step
    has ended, or raises. clock() gives the moment. start(work) starts
    work() in a thread and returns it; join(thread, seconds) waits for it,
    for seconds at most or without a limit when seconds is None.

    1 thread stores the moment at which the step exits. Another reads the
    pipe to its end of file, stores that moment and then closes the read
    end. Both run while read_output() reads the output here. The limit is
    the exit plus wait. The wait for the second thread lasts until the
    limit, and what it stored is read after that wait."""
    moments = {}

    def note_exit():
        wait_for_exit()
        moments["exit"] = clock()

    def note_end():
        try:
            while read_piece():
                pass
            moments["end"] = clock()
        finally:
            close_pipe()

    exit_thread, end_thread = start(note_exit), start(note_end)
    read_output()
    join(exit_thread, None)
    limit = moments["exit"] + wait
    join(end_thread, max(limit - clock(), 0))
    end = moments.get("end")
    return end is not None and end <= limit

FAKE_GH = FAKE_COMMON + "PROGRAM = \"gh\"\n" + FAKE_TABLE + """
# Each API row is answered from the same state, so the exact path each call
# names is logged for ApiPathTest to pin: the status probe prints its status
# line, and a field read prints the value of its field.
if ROW == "status":
    with open(os.path.join(STATE, "api.log"), "a", encoding="utf-8") as log:
        log.write(json.dumps(["status", [ARGS[-1]]]) + "\\n")
    status = read("status", "404")
    print("HTTP/2.0 " + status + " Fake")
    sys.exit(0 if status == "200" else 1)
if ROW in ("published_at", "immutable"):
    with open(os.path.join(STATE, "api.log"), "a", encoding="utf-8") as log:
        log.write(json.dumps(["." + ROW, [ARGS[1]]]) + "\\n")
    value = read(ROW, "null")
    if value == "FAIL":
        sys.exit(1)
    print(value)
    sys.exit(0)
# Every release row is logged with its arguments after the subcommand, so the
# tag each release read and the create call name is pinned by ApiPathTest.
with open(os.path.join(STATE, "release.log"), "a", encoding="utf-8") as log:
    log.write(json.dumps([ARGS[1], ARGS[2:]]) + "\\n")
VERSION = os.environ.get("VERSION", "")
ASSETS = ["cleanlanguage.zip", "cleanlanguage.zip.sha256",
          "cleanlanguage-" + VERSION + ".zip", "cleanlanguage-" + VERSION + ".zip.sha256",
          "cleanlanguage-plugin-" + VERSION + ".zip", "cleanlanguage-plugin-" + VERSION + ".zip.sha256",
          "SHA256SUMS"]
# The state file "missing" names assets the published release lacks,
# "corrupt" names zips whose published bytes no longer match their manifest,
# and "differ" names zips published with other bytes and a manifest that
# matches them, so the 2 zips differ while each manifest stays valid.
# SHA256SUMS is the manifests of the version-named skill zip and of the
# plugin zip joined, the skill zip's first;
# the state file "sums" set to "swapped" publishes them in the other order,
# and set to "stable" publishes the stable zip's manifest in place of the
# skill zip's versioned one.
# The state file "shape" publishes a manifest in another byte layout:
# "skill-nolf" or "plugin-nolf" drops the final LF of that versioned
# manifest, "both-nolf" drops both, so SHA256SUMS joins them into 1 line,
# "crlf" ends the skill zip's versioned manifest with CR LF, and "third"
# appends the stable zip's manifest to SHA256SUMS as a 3rd line.
MISSING = read("missing").split()
SUMS = read("sums")
SHAPE = read("shape")
# "extra" is a count of further assets listed after the
# required ones. Each name is about 200 bytes, so 1000 of them overflow a
# 64 KiB pipe buffer many times over and a reader that exits on its first
# match always leaves its writer with bytes still to write.
EXTRA = ["extra-asset-%04d-" % index + "x" * 180 + ".txt" for index in range(int(read("extra", "0")))]
CORRUPT = read("corrupt").split()
DIFFER = read("differ").split()
# The state file "flat" names further assets of the published release. After
# a create call the release also has each file with a flat zip name that the
# call uploaded. The release lists each of them after the 7, and a download
# serves only those its call names as a pattern.
PUBLISHED = os.path.join(STATE, "published")
FLAT = read("flat").split()
if os.path.isdir(PUBLISHED):
    FLAT += sorted(name for name in os.listdir(PUBLISHED)
                   if name.startswith("cleanlanguage-flat-") and name not in FLAT)
if ROW == "view":
    print("\\n".join([asset for asset in ASSETS + FLAT if asset not in MISSING] + EXTRA))
    sys.exit(0)
SERVED = ASSETS + [name for name in FLAT if name in ARGS]
if ROW in ("download", "download-flat") and os.path.isdir(PUBLISHED):
    # After a create call, the release serves the bytes that call uploaded
    # (kept in the state folder "published"), less the assets "missing"
    # names, with " altered" appended to each asset "corrupt" names.
    target = ARGS[ARGS.index("--dir") + 1]
    for asset in SERVED:
        if asset in MISSING or not os.path.isfile(os.path.join(PUBLISHED, asset)):
            continue
        with open(os.path.join(PUBLISHED, asset), "rb") as source, open(os.path.join(target, asset), "wb") as handle:
            handle.write(source.read() + (b" altered" if asset in CORRUPT else b""))
    sys.exit(0)
if ROW in ("download", "download-flat"):
    target = ARGS[ARGS.index("--dir") + 1]
    lines = {}
    for asset in SERVED:
        if asset == "SHA256SUMS":
            continue
        zip_name = asset[: -len(".sha256")] if asset.endswith(".sha256") else asset
        data = b"published zip bytes" + (b" differ" if zip_name in DIFFER else b"")
        with open(os.path.join(target, asset), "wb") as handle:
            if asset.endswith(".sha256"):
                lines[zip_name] = (hashlib.sha256(data).hexdigest() + "  " + zip_name + "\\n").encode("utf-8")
                kind = {"cleanlanguage-" + VERSION + ".zip": "skill",
                        "cleanlanguage-plugin-" + VERSION + ".zip": "plugin"}.get(zip_name)
                if kind is not None and SHAPE in (kind + "-nolf", "both-nolf"):
                    lines[zip_name] = lines[zip_name][:-1]
                elif kind == "skill" and SHAPE == "crlf":
                    lines[zip_name] = lines[zip_name][:-1] + b"\\r\\n"
                handle.write(lines[zip_name])
            else:
                handle.write(data + (b" altered" if asset in CORRUPT else b""))
    sums = [lines["cleanlanguage-" + VERSION + ".zip"], lines["cleanlanguage-plugin-" + VERSION + ".zip"]]
    if SUMS == "swapped":
        sums.reverse()
    elif SUMS == "stable":
        sums[0] = lines["cleanlanguage.zip"]
    if SHAPE == "third":
        sums.append(lines["cleanlanguage.zip"])
    with open(os.path.join(target, "SHA256SUMS"), "wb") as handle:
        handle.write(b"".join(sums))
    sys.exit(0)
if ROW in ("create", "create-flat"):
    # The release creation is appended to gh_writes, whatever the call log
    # holds, so a no-change assertion can read the fake's own state.
    with open(os.path.join(STATE, "gh_writes"), "a", encoding="utf-8") as writes:
        writes.write(json.dumps(ARGS) + "\\n")
    # The uploaded bytes of each dist/ file the call names are kept in the
    # state folder "published", which later downloads serve.
    os.makedirs(PUBLISHED, exist_ok=True)
    for upload in ARGS:
        if upload.startswith("dist/") and os.path.isfile(upload):
            with open(upload, "rb") as source, open(os.path.join(PUBLISHED, upload[len("dist/"):]), "wb") as kept:
                kept.write(source.read())
    # The text of the notes file the call names, read from the working
    # directory as gh reads it, is kept in the state file "notes", so a case
    # can read the notes the release was created with.
    notes = ARGS[ARGS.index("--notes-file") + 1]
    if os.path.isfile(notes):
        with open(notes, "rb") as source, open(os.path.join(STATE, "notes"), "wb") as kept:
            kept.write(source.read())
sys.exit(0)
"""

FAKE_VCS = FAKE_COMMON + "PROGRAM = \"git\"\n" + FAKE_TABLE + """
# The fetch row has no answer and no effect.
if ROW == "show":
    # The state file "main_skill" is the SKILL.md of main.
    print(read("main_skill"), end="")
elif ROW == "lookup":
    # The state file "ls_remote" set to FAIL makes the lookup itself fail.
    if read("ls_remote") == "FAIL":
        sys.exit(128)
    tag = read("remote_tag")
    if tag:
        print(tag + "\\t" + ARGS[-1])
elif ROW == "rev-parse":
    print(read("commit"))
elif ROW in ("tag", "tag-force"):
    # The local tag points at the commit named last.
    with open(os.path.join(STATE, "local_tag"), "w", encoding="utf-8") as handle:
        handle.write(ARGS[-1])
elif ROW in ("push", "push-force"):
    # The push moves the tag on origin to the local tag, so a later run reads
    # the tag where an earlier run left it.
    with open(os.path.join(STATE, "remote_tag"), "w", encoding="utf-8") as handle:
        handle.write(read("local_tag"))
sys.exit(0)
"""

FAKE_DATE = FAKE_COMMON + """
if "-u" not in ARGS:
    sys.exit("fake date: called without -u, so it would read local time, not UTC")
clock = read("clock").split()
used = int(read("clock_used", "0"))
now = clock[min(used, len(clock) - 1)]
with open(os.path.join(STATE, "clock_used"), "w", encoding="utf-8") as handle:
    handle.write(str(used + 1))
fmt = [a for a in ARGS if a.startswith("+")][0]
if fmt == "+%F":
    print(now[:10])
elif fmt == "+%Y-%m-%dT%H:%M:%SZ":
    print(now)
else:
    sys.exit("fake date: unsupported format " + fmt)
"""

FAKE_PACKAGER = FAKE_COMMON

# A copy of the real extractor that crashes inside extract, after the probe
# has passed, to show an internal error is reported as the extractor failing.
CRASH_HOOK = (
    "import unicodedata as _crash_mod\n"
    "def _crash(*args, **kwargs):\n"
    "    raise RuntimeError(\"injected internal error\")\n"
    "_crash_mod.category = _crash\n"
)

# A copy of the real extractor whose --json mode breaks for 1 op
# only, in the way the mode names, while every other op still answers, and
# whose CLI content modes exit 1, so the probe passes and a step that still
# read the CLI would take the content as malformed.
BROKEN_HOOK = """
_real_json_main = json_main
def json_main():
    data = sys.stdin.buffer.read()
    request = json.loads(data.decode("utf-8"))
    if request["op"] != {op!r}:
        sys.stdin = io.TextIOWrapper(io.BytesIO(data), encoding="utf-8")
        return _real_json_main()
{body}
_real_main = main
def main(argv):
    if argv[1:] in (["--baseline"], ["--json"]):
        return _real_main(argv)
    return 1
"""
BROKEN_MODES = {
    "exit1": "    raise SystemExit(1)",
    "notjson": "    print(\"not json\")\n    return 0",
    "otherop": "    print(json.dumps({\"op\": \"baseline\", \"outcome\": \"value\", \"value\": \"1.0.14\"}))\n    return 0",
    "badvalue": "    print(json.dumps({\"op\": request[\"op\"], \"outcome\": \"value\", \"value\": \"2026-11-15 \"}))\n    return 0",
    "refused": "    print(json.dumps({\"op\": request[\"op\"], \"outcome\": \"refused\", \"message\": \"x\"}))\n    return 0",
}

# What a step that still read the CLI would print for the broken copy.
VERDICT_TEXTS = ("is malformed", "Could not read", "rejected the version", "unexpected answer",
                 "not a usable UTC instant", "Refusing to publish", "Refusing to release", "IS PUBLISHED on")


class WorkflowStepTest(unittest.TestCase):
    step_run_limit = STEP_RUN_LIMIT
    step_process_wait = STEP_PROCESS_WAIT

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        self.root = root
        self.work = root / "work"
        self.state = root / "state"
        self.bin = root / "bin"
        for path in (self.work / "tools", self.work / "cleanlanguage" / "skills" / "cleanlanguage", self.state, self.bin):
            path.mkdir(parents=True)
        shutil.copy2(EXTRACTOR, self.work / "tools" / "skill-release-date.py")
        shutil.copy2(CLIENT, self.work / "tools" / "skill-release-date-client.py")
        shutil.copy2(NOTES_CHECKER, self.work / "tools" / "release-notes-text.py")
        for name, body in (("gh", FAKE_GH), (VCS, FAKE_VCS), ("date", FAKE_DATE)):
            self.write_exec(self.bin / name, body)
        self.write_exec(self.work / "tools" / "release-package.sh", FAKE_PACKAGER)
        self.env_file = root / "github-env"
        self.set_state(commit=COMMIT, clock="2026-11-15T12:00:00Z",
                       published_at="2026-11-15T12:00:03Z", immutable="true")
        self.skill("Version: 1.0.15  \nReleased: 2026-11-15  \n")
        self.notes("1.0.15", NOTES_TEXT)
        # The runner, the dispatch inputs, and the values earlier steps wrote
        # to GITHUB_ENV; no step variable is supplied directly.
        self.runner = {
            "GITHUB_REPOSITORY": "jposluns/cleanlanguage",
            "GITHUB_SHA": COMMIT,
            "GITHUB_EVENT_NAME": "workflow_dispatch",
        }
        self.ref_name = "v1.0.15"
        self.inputs = {"tag": "v1.0.15", "force": "false"}
        self.carried = {"VERSION": "1.0.15", "RELEASE_DATED": "1", "RELEASE_DATE": "2026-11-15"}

    def tearDown(self):
        self._tmp.cleanup()

    @staticmethod
    def write_exec(path: Path, body: str):
        path.write_text(f"#!{sys.executable} -I\n" + body, encoding="utf-8")
        path.chmod(0o755)

    def set_state(self, **values):
        for key, value in values.items():
            if value is None:
                (self.state / key).unlink(missing_ok=True)
            else:
                (self.state / key).write_text(value, encoding="utf-8")

    def skill(self, text: str):
        (self.work / "cleanlanguage" / "skills" / "cleanlanguage" / "SKILL.md").write_text(text, encoding="utf-8")

    def stage_dist(self, version: str):
        """Write each of the 7 staged release files of version that dist/ does
        not yet hold, as the package step leaves them, so the fake create call
        uploads them and the first-publication asset readback can compare."""
        dist = self.work / "dist"
        dist.mkdir(exist_ok=True)
        lines = {}
        for zip_name in ("cleanlanguage.zip", f"cleanlanguage-{version}.zip", f"cleanlanguage-plugin-{version}.zip"):
            data = b"staged zip bytes" + (b" plugin" if "plugin" in zip_name else b"")
            lines[zip_name] = f"{hashlib.sha256(data).hexdigest()}  {zip_name}\n".encode("ascii")
            for name, body in ((zip_name, data), (zip_name + ".sha256", lines[zip_name])):
                if not (dist / name).exists():
                    (dist / name).write_bytes(body)
        if not (dist / "SHA256SUMS").exists():
            (dist / "SHA256SUMS").write_bytes(lines[f"cleanlanguage-{version}.zip"]
                                              + lines[f"cleanlanguage-plugin-{version}.zip"])

    def stage_flat(self, version: str) -> list[str]:
        """Write the flat zip of version and its .sha256 into dist/, as the
        package step leaves them for a version that is due, and return the 2
        names."""
        dist = self.work / "dist"
        dist.mkdir(exist_ok=True)
        zip_name = f"cleanlanguage-flat-{version}.zip"
        data = b"staged zip bytes flat"
        (dist / zip_name).write_bytes(data)
        (dist / (zip_name + ".sha256")).write_bytes(f"{hashlib.sha256(data).hexdigest()}  {zip_name}\n".encode("ascii"))
        return [zip_name, zip_name + ".sha256"]

    def notes(self, version: str, text: str | None):
        """Write the release notes file of version, or remove it when text is None."""
        path = self.work / "release-notes" / f"{version}.md"
        if text is None:
            path.unlink(missing_ok=True)
            return
        path.parent.mkdir(exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def crash_extractor(self):
        target = self.work / "tools" / "skill-release-date.py"
        text = target.read_text(encoding="utf-8")
        anchor = "from pathlib import Path\n"
        self.assertEqual(text.count(anchor), 1)
        target.write_text(text.replace(anchor, anchor + CRASH_HOOK), encoding="utf-8")

    def break_extractor(self, op: str, mode: str):
        target = self.work / "tools" / "skill-release-date.py"
        text = EXTRACTOR.read_text(encoding="utf-8")
        guard = "\nif __name__ == \"__main__\":\n"
        self.assertEqual(text.count(guard), 1)
        target.write_text(text.replace(guard, BROKEN_HOOK.format(op=op, body=BROKEN_MODES[mode]) + guard),
                          encoding="utf-8")

    def resolve(self, value: str) -> str:
        """Resolve a declared env value the way the runner would."""
        if "${{" not in value:
            return value
        dispatch = self.runner["GITHUB_EVENT_NAME"] == "workflow_dispatch"
        known = {
            "${{ github.token }}": "fake-token",
            "${{ inputs.force }}": self.inputs.get("force", "") if dispatch else "",
            RELEASE_TAG_EXPRESSION: self.inputs["tag"] if dispatch else self.ref_name,
        }
        if value not in known:
            raise AssertionError(f"the workflow declares an expression the test cannot resolve: {value}")
        return known[value]

    def step_environment(self, name: str) -> dict[str, str]:
        script = step_script(name)
        job, step = job_env(), step_env(name)
        written = github_env_writes(name)
        declared = set(RUNNER_VARIABLES) | set(job) | set(step) | written
        undeclared = script_reads(script) - declared
        self.assertFalse(undeclared, f"step {name!r} reads variables nothing declares: {sorted(undeclared)}")
        # The runner precedence between a step or job env: key and a value an
        # earlier step wrote to GITHUB_ENV is not modelled here, so no such
        # overlap is allowed: the order of the updates below cannot matter.
        overlap = set(job).union(step).intersection(written)
        self.assertFalse(overlap, f"step {name!r} declares env keys an earlier step writes to GITHUB_ENV: {sorted(overlap)}")
        env = {
            "PATH": f"{self.bin}{os.pathsep}{os.environ.get('PATH', '/usr/bin:/bin')}",
            "HOME": str(self.root),
            "TMPDIR": str(self.root),
            "FAKE_STATE": str(self.state),
            "GITHUB_ENV": str(self.env_file),
        }
        env.update(self.runner)
        env.update({key: self.resolve(value) for key, value in job.items()})
        env.update({key: self.resolve(value) for key, value in step.items()})
        env.update({key: value for key, value in self.carried.items() if key in written})
        return env

    def fake_write_state(self):
        """The fakes' tag, write and off-table state (FAKE_WRITE_STATE), each
        file's text or None."""
        return {name: (self.state / name).read_text(encoding="utf-8") if (self.state / name).exists() else None
                for name in FAKE_WRITE_STATE}

    def run_step(self, name: str, script_text: str | None = None, bash_options: tuple = (),
                 off_table: str | None = None):
        """Run the step name, or script_text in its place, and return its exit
        code, output and error output. A run in which the fake git or gh
        records a call off CALL_FORMS fails its test, whatever the step's exit
        code, unless the case opts out by giving off_table, the reason it
        makes such a call on purpose. An off_table that is not a text with a
        character other than white space raises ValueError before the step
        runs, so an empty reason cannot opt out."""
        if off_table is not None and (not isinstance(off_table, str) or not off_table.strip()):
            raise ValueError(f"run_step: off_table must be a reason with text, not {off_table!r}")
        env = self.step_environment(name)
        self.stage_dist(self.carried.get("VERSION", ""))
        self.env_file.write_text("", encoding="utf-8")
        # The fake state as the run found it, for a later no-change assertion.
        self.state_before_run = self.fake_write_state()
        script = self.state / "step.sh"
        script.write_text(step_script(name) if script_text is None else script_text, encoding="utf-8")
        # The step and the processes it starts inherit the write end of this
        # pipe, so its read end reaches end of file only when every process
        # holding that end has exited: a change that such a process, left
        # running in the background, makes after the step exits is in the
        # state a later assertion reads. Such a process may also write to
        # the pipe, so the wait reads the pipe until its end of file: a byte
        # that makes it readable does not end the wait. The run itself ends
        # at step_run_limit: a step that is still running then, or that has
        # left a process still holding its output, fails the test rather
        # than hanging the suite or passing once that process exits.
        done_read, done_write = os.pipe()
        try:
            proc = subprocess.Popen(
                ["bash", "--noprofile", "--norc", *bash_options, "-eo", "pipefail", str(script)],
                cwd=self.work, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                pass_fds=(done_write,),
            )
        except BaseException:
            os.close(done_read)
            raise
        finally:
            # Only the step and its processes hold the write end from here on.
            os.close(done_write)
        # The whole wait is pipe_ended_within_wait, which gets the real
        # parts here: the wait for the exit of the step, the read and the
        # close of the pipe, communicate with the step limit, the length of
        # the wait, the host clock and the 2 functions for its threads. Its
        # thread that reads the pipe closes the read end at the end of file,
        # so a run that fails while a process still holds the pipe leaves
        # that thread waiting for it.
        output = []
        try:
            in_time = pipe_ended_within_wait(
                proc.wait, lambda: os.read(done_read, 4096), lambda: os.close(done_read),
                lambda: output.append(proc.communicate(timeout=self.step_run_limit)),
                self.step_process_wait, time.monotonic, start_thread, join_thread)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
            proc.stdout.close()
            proc.stderr.close()
            raise self.failureException(
                f"step {name!r}, or a process it left holding its output, was still running"
                f" {self.step_run_limit} s after the step started") from None
        self.assertTrue(in_time, f"step {name!r} left a process running {self.step_process_wait} s after it exited")
        stdout, stderr = output[0]
        # An unknown call is never harmless: a call off the table, recorded by
        # the fake that refused it, fails the run unless the case opted out.
        unmodelled = self.fake_write_state()["unmodelled"]
        if unmodelled != self.state_before_run["unmodelled"] and off_table is None:
            raise self.failureException(f"step {name!r} made a call off the table CALL_FORMS: {unmodelled}")
        if proc.returncode == 0:
            self.carried.update(self.env_values())
        return proc.returncode, stdout, stderr

    def calls(self):
        path = self.state / "calls.log"
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]

    def reset_calls(self):
        (self.state / "calls.log").unlink(missing_ok=True)
        self.set_state(clock_used="0")

    def index_of(self, calls, predicate, last=False):
        hits = [i for i, call in enumerate(calls) if predicate(call)]
        self.assertTrue(hits, f"no matching call in {calls}")
        return hits[-1] if last else hits[0]

    def env_values(self):
        return dict(line.split("=", 1) for line in self.env_file.read_text(encoding="utf-8").splitlines())

    def assert_superseded_advice(self, text: str, times: int = 1):
        """The note follows a corrective-version remedy exactly once,
        and never prints on a path that names no such remedy (times=0)."""
        self.assertEqual(text.count(SUPERSEDED_RELEASE_ADVICE), times, text)


# An unconditional claim that a release or its assets are immutable, or that
# nothing (or no workflow) can republish one. Its close variants count too:
# up to 3 words (an adverb such as always, permanently or forever) may
# stand between the verb and the adjective, the verb may be stay or remain,
# never mutable or not mutable counts as immutable, no one and nobody count as
# nothing, and can not and can't count as cannot. A pair of commas may
# set off an aside of up to 3 words right after the verb (a single comma
# elsewhere ends the claim, so "is published, but its immutable field" is not
# one), and up to 3 words may follow the aside, no-one counts as no one, and
# could not, couldn't, will not, won't and can, could or will never count as
# cannot, and 1 word (such as ever or again) may stand before be republished.
IMMUTABILITY_CLAIM = re.compile(
    r"\b(releases?|assets?)\b[^.;:]*\b(is|are|stays?|remains?)"
    r"(\s+(\w+\s+){0,3}?|\s*,\s*(\w+\s+){0,2}\w+\s*,\s*(\w+\s+){0,3}?)"
    r"(immutable|never\s+mutable|not\s+mutable)\b"
    r"|\b(nothing|no[\s-]+one|nobody|no\s+(other\s+)?workflow|no\s+run)\b[^.;]*\brepublish"
    r"|\b(can(\s*not|\Wt)|could(\s*not|n\Wt)|will\s+not|won\Wt|(can|could|will)\s+never)"
    r"\s+(\w+\s+)?be\s+republished\b",
    re.IGNORECASE)
# The printed lines whose truth the workflow establishes first, by their exact
# text: the readback line printed after the immutable check, the day-mismatch
# line printed only after it, and the conditional re-stamping line.
IMMUTABILITY_CLAIM_ALLOWED = (
    "echo \"$1: release ${RELEASE_TAG} is immutable; it carries no Released line, so no publication day is checked.\"",
    "echo \"The published zip carries Released: ${RELEASE_DATE}, and an immutable release cannot be republished,"
    " so the remedy is a corrective new version whose Released line names its own publication day."
    " The live release checksum check compares a Released date with a publication day only for the"
    " version that cleanlanguage/skills/cleanlanguage/SKILL.md names in the checkout the check runs from,"
    " so it checks the date of ${RELEASE_TAG} only while that file names that version, and it reports a"
    " mismatch whenever it compares the 2 days and the Released line does not admit the publication day"
    " (see the exit codes listed in the module docstring of that check for its other outcomes).\" >"
    + chr(38) + "2",
    "echo \"Re-stamping the Released line cannot fix this: the published zip carries the Released line of the"
    " commit it was built from, and an immutable release cannot be republished. If the line at this commit"
    " was edited after the release, restore the value the published zip carries; otherwise the remedy is a"
    " corrective new version whose Released line names its own publication day.\" >" + chr(38) + "2",
)
CLAIM_MUTANT = "echo \"Every published release is immutable, so no workflow can republish it.\" >" + chr(38) + "2"


def immutability_claims(text: str) -> list[str]:
    """The lines of text, comments excluded, that make an immutability claim
    and are not allowed by their exact text."""
    found = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#") or stripped in IMMUTABILITY_CLAIM_ALLOWED:
            continue
        if IMMUTABILITY_CLAIM.search(stripped):
            found.append(stripped)
    return found


def ignore_lookup_failure(script: str) -> str:
    """The mutant that appends || true to the 1 tag lookup in a step."""
    lookup = [l for l in script.splitlines() if l.strip().startswith("remote_tag_sha=\"$(" + VCS + " ls-remote ")]
    assert len(lookup) == 1, lookup
    return script.replace(lookup[0], lookup[0] + " || true", 1)


# Each predicate of a git or gh call reads a recorded call by the row of
# CALL_FORMS it matches, through row_of, the function the fakes use, so a
# call off the table is no tag, push, create, lookup or field read. is_date
# reads only the command name, since the table does not cover date.
def row_of_call(call):
    return row_of(call[0], call[1])


def kind_of(call):
    """The kind of the row of a recorded call, or None for a call off the table."""
    return ROW_KINDS.get(row_of_call(call))


def is_push(call):
    return kind_of(call) == "push"


def is_create(call):
    return kind_of(call) == "create"


def is_tag(call):
    return kind_of(call) == "tag"


def is_lookup(call):
    return row_of_call(call) == "lookup"


def is_mutation(call):
    """A git or gh call that is not a read of the table: a change, or a call
    off the table, which is never counted as harmless."""
    return call[0] in TABLE_PROGRAMS and kind_of(call) != "read"


def is_date(call):
    return call[0] == "date"


def is_field_read(field):
    """A gh api call of the row that reads field (published_at or immutable)."""
    def reads(call):
        return row_of_call(call) == field
    return reads


def is_tag_operation(call):
    return is_tag(call) or is_push(call)


# Each predicate that reads a call through the table, by name, and the rows
# whose calls it reads as true. The rows are written out here, not taken
# from the kinds of CALL_FORMS, so a predicate that reads a row it should
# not, or misses one, fails test_each_predicate_reads_only_the_calls_of_its_rows.
PREDICATE_ROWS = (
    ("is_tag", is_tag, {"tag", "tag-force"}),
    ("is_push", is_push, {"push", "push-force"}),
    ("is_create", is_create, {"create", "create-flat"}),
    ("is_lookup", is_lookup, {"lookup"}),
    ("is_field_read published_at", is_field_read("published_at"), {"published_at"}),
    ("is_field_read immutable", is_field_read("immutable"), {"immutable"}),
    ("is_tag_operation", is_tag_operation, {"tag", "tag-force", "push", "push-force"}),
    ("is_mutation", is_mutation, {"tag", "tag-force", "push", "push-force", "create", "create-flat"}),
)
# A value for each slot of SLOTS, from which the call of each row is built.
SLOT_SAMPLES = {"<TAG>": "v1.0.15", "<VERSION>": "1.0.15", "<COMMIT>": COMMIT,
                "<REPO>": "jposluns/cleanlanguage", "<DIR>": "/d"}
# For each slot, values that its pattern must not match, each 1 change from
# its value in SLOT_SAMPLES, or an option, where a change is a character
# replaced, added or dropped, or a repeated part emptied: the option -x;
# the value with - added before it; each character that the pattern names
# (the v and the dots of a tag, the dots of a version, the slash of a
# repository and the leading slash of a directory) replaced by X (the v by
# Y) and dropped, and the v also in its other case; a digit of each part of
# a tag or a version replaced by X, and the first character of the commit
# replaced by -, g and C and dropped; each part of a tag, a version or a
# repository emptied; and a character added that the pattern does not take
# where it stands. No value replaces a character of a repository or a
# directory by one outside its class;
# test_each_slot_matches_exactly_the_values_its_rule_allows checks the
# classes of every slot (see SLOTS). The values are written out here, not
# derived from SLOTS, and test_each_predicate_reads_only_the_calls_of_its_rows
# puts each in place of its slot in each row.
SLOT_NEAR_MISSES = {
    "<TAG>": ("-x", "-v1.0.15", "Y1.0.15", "1.0.15", "V1.0.15", "v1X0.15", "v10.15", "v1.0X15", "v1.015",
              "vX.0.15", "v1.X.15", "v1.0.1X", "v.0.15", "v1..15", "v1.0.", "v1.0.15X"),
    "<VERSION>": ("-x", "-1.0.15", "1X0.15", "10.15", "1.0X15", "1.015", "X.0.15", "1.X.15", "1.0.1X",
                  ".0.15", "1..15", "1.0.", "v1.0.15", "1.0.15X"),
    "<COMMIT>": ("-x", "-" + COMMIT[1:], "-" + COMMIT, "g" + COMMIT[1:], "C" + COMMIT[1:], COMMIT[1:],
                 COMMIT + "c"),
    "<REPO>": ("-x", "-jposluns/cleanlanguage", "jposlunsXcleanlanguage", "jposlunscleanlanguage",
               "jpos luns/cleanlanguage", "jposluns/clean language", "/cleanlanguage", "jposluns/",
               "jposluns/clean/language"),
    "<DIR>": ("-x", "-/d", "Xd", "d", "/d\n"),
}
# Each slot pattern of SLOTS stated again in plain Python, written out here,
# not derived from SLOTS: the values each slot must match, and no other.
DIGITS = "0123456789"
NAME_CHARACTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz" + DIGITS + "_."


def version_rule(value):
    parts = value.split(".")
    return len(parts) == 3 and all(part and all(char in DIGITS for char in part) for part in parts)


def repo_rule(value):
    parts = value.split("/")
    return len(parts) == 2 and all(part and all(char in NAME_CHARACTERS for char in part) for part in parts)


SLOT_RULES = {
    "<TAG>": lambda value: value[:1] == "v" and version_rule(value[1:]),
    "<VERSION>": version_rule,
    "<COMMIT>": lambda value: len(value) == 40 and all(char in "0123456789abcdef" for char in value),
    "<REPO>": repo_rule,
    "<DIR>": lambda value: value[:1] == "/" and "\n" not in value,
}
# The characters each value 1 character from a sample is built with: every
# printable ASCII character, the ASCII white space and line breaks, the
# null character, and 3 others that a wider pattern may take: a letter
# outside ASCII, an Arabic-Indic digit, which \d matches, and a no-break
# space, which \s matches.
PROBE_CHARACTERS = "".join(map(chr, range(0x20, 0x7F))) + "\t\n\r\x0b\x0c\x00" + "".join(map(chr, (0xE9, 0x661, 0xA0)))


def one_character_changes(sample):
    """Every value 1 character from sample: each character dropped, each
    replaced by each character of PROBE_CHARACTERS, and each character of
    PROBE_CHARACTERS added at each place, the start and the end included."""
    values = {sample[:index] + sample[index + 1:] for index in range(len(sample))}
    for char in PROBE_CHARACTERS:
        values.update(sample[:index] + char + sample[index + 1:] for index in range(len(sample)))
        values.update(sample[:index] + char + sample[index:] for index in range(len(sample) + 1))
    values.discard(sample)
    return sorted(values)


def row_call(template):
    """The arguments of the call built from template, each slot replaced by
    its value in SLOT_SAMPLES."""
    return [re.sub(r"<[A-Z]+>", lambda slot: SLOT_SAMPLES[slot.group(0)], piece) for piece in template]


def near_misses(program, template):
    """The calls that differ from the call of a row by 1 change each, as a
    label and the call: 1 argument added after the others, 1 option added
    before them, the last argument dropped, the arguments given to the other
    program of the table, a line break added before and after each argument,
    each character of the template outside its slots replaced by X (or Y in
    place of an X) and each letter there by its other case, and each value
    of SLOT_NEAR_MISSES for a slot in place of that slot. None of them
    matches a row."""
    args = row_call(template)
    other = [name for name in TABLE_PROGRAMS if name != program][0]
    calls = [("an argument added", [program, [*args, "x"]]),
             ("an option before the arguments", [program, ["--x", *args]]),
             ("the last argument dropped", [program, args[:-1]]),
             ("the arguments given to " + other, [other, args])]
    for index, arg in enumerate(args):
        for label, changed in (("before", "\n" + arg), ("after", arg + "\n")):
            calls.append((f"a line break added {label} argument {index}",
                          [program, [*args[:index], changed, *args[index + 1:]]]))
    for index, piece in enumerate(template):
        parts = re.split(r"(<[A-Z]+>)", piece)
        for part_index, part in enumerate(parts):
            if part in SLOTS:
                for value in SLOT_NEAR_MISSES[part]:
                    changed = row_call(["".join(parts[:part_index] + [value] + parts[part_index + 1:])])[0]
                    calls.append((f"{value!r} in place of {part} in argument {index}",
                                  [program, [*args[:index], changed, *args[index + 1:]]]))
                continue
            for char_index, char in enumerate(part):
                for other_char in sorted({"Y" if char == "X" else "X", char.swapcase()} - {char}):
                    changed_part = part[:char_index] + other_char + part[char_index + 1:]
                    changed = row_call(["".join(parts[:part_index] + [changed_part] + parts[part_index + 1:])])[0]
                    calls.append((f"character {char_index} of {part!r} in argument {index} replaced by {other_char!r}",
                                  [program, [*args[:index], changed, *args[index + 1:]]]))
    return calls


# Extractors that cannot run at all: the interpreter fails before main, on a
# SyntaxError or on an import that raises ModuleNotFoundError.
BROKEN_EXTRACTORS = (
    ("syntax-broken", "def broken(:\n"),
    ("import-broken", EXTRACTOR.read_text(encoding="utf-8").replace(
        "from pathlib import Path\n", "from pathlib import Path\nimport cleanlanguage_no_such_module\n", 1)),
)

# The remedy the not-immutable readback refusal names.
REMEDY_NOT_IMMUTABLE = "Turn on immutable releases for the repository, then cut a corrective new version."

# The next step the unreadable readback refusals name (the
# determine-step refusal among them), and the verification path the force
# refusal names. The force and moved-tag refusals name that
# verifying dispatch first, and a corrective new version only if the
# verification fails. Repeating a run keeps its
# force input and run ref, so each names a fresh dispatch without force at
# the tag itself.
REMEDY_UNREADABLE = ("Once the release record is readable, dispatch this workflow again with the force input"
                     " unchecked and the tag v1.0.15 itself selected as the run ref, not main, to verify the"
                     " published release.")
VERIFY_BY_DISPATCH = ("To verify the published release, first check that .github/workflows/release-skill.yml"
                      " at the tag v1.0.15 has the step " + PUBLISH + ". If it does, dispatch this"
                      " workflow again with the force input unchecked and the tag v1.0.15 itself selected as"
                      " the run ref, not main; cut a corrective new version only if that verification fails.")

# A dispatch at the tag runs the workflow stored at the tag, and a
# workflow without the publish step name above can
# republish. So the refusals of a run that is not at the tag name the
# verifying dispatch only for a tag carrying that step, and for any other tag
# forbid a dispatch at it and name a read-only check. The readback refusals
# (REMEDY_UNREADABLE) run at the tag commit, which carries this workflow.
# OLDER_TAG_ADVICE is the single advice text for such a tag, declared once
# in the job env, printed by both sites and repeated in the description. It
# names the authority, the release step of the workflow at that tag, and no
# procedure: no command, file or path.
OLDER_TAG_ADVICE = ("A tag without the step " + PUBLISH + " carries an older workflow that can"
                    " republish a published release, so never dispatch this workflow at such a tag, or repeat"
                    " any of its runs, with or without the force input; its step texts that advise a republish"
                    " do not apply. Check such a release by hand, read-only: it passes only if it is immutable,"
                    " it has every asset the workflow at that tag publishes, each published checksum matches its"
                    " asset, and each asset passes the checks that workflow made on it, in its packaging steps as"
                    " well as its release step. The check is against what that workflow verified when it"
                    " published, never against a fresh rebuild: a rebuild with another toolchain can differ, so"
                    " a mismatch proves nothing. A command that fails to run is run again and says"
                    " nothing about the release. If the release fails that check, turn on immutable releases if"
                    " they are off, then cut a corrective new version.")
# Each condition the advice states, pinned by its words; the
# advice reaches all 3 sites from 1 source, so each is pinned at each.
ADVICE_CONDITIONS = (
    "never dispatch this workflow at such a tag, or repeat any of its runs, with or without the force input",
    "its step texts that advise a republish do not apply",
    "Check such a release by hand, read-only",
    "it passes only if it is immutable",
    "it has every asset the workflow at that tag publishes",
    "each published checksum matches its asset",
    "each asset passes the checks that workflow made on it",
    "in its packaging steps as well as its release step",
    "The check is against what that workflow verified when it published, never against a fresh rebuild:"
    " a rebuild with another toolchain can differ, so a mismatch proves nothing.",
    "A command that fails to run is run again and says nothing about the release.",
    "If the release fails that check, turn on immutable releases if they are off, then cut a corrective new"
    " version.",
)
NEVER_AT_OLDER_TAG = OLDER_TAG_ADVICE
OLDER_TAG_ECHO = "echo \"${OLDER_TAG_ADVICE}\" >" + chr(38) + "2"
# The tag-gone text, declared once in the job env and printed by
# both steps with <tag> replaced.
TAG_GONE_ADVICE = ("The tag <tag> is no longer on origin, so no dispatch can select it as the run ref to"
                   " verify the published release; cut a corrective new version.")
TAG_GONE_ECHO = "echo \"${TAG_GONE_ADVICE//<tag>/${RELEASE_TAG}}\" >" + chr(38) + "2"
# The 1 note every corrective-version remedy a run can reach for
# an older release prints after it. Declared once in the job env, printed by
# both steps only through SUPERSEDED_ECHO, and repeated verbatim at the end
# of the force input description, as OLDER_TAG_ADVICE is. It is conditional
# in its own words, so the first-publication readback prints it too.
SUPERSEDED_RELEASE_ADVICE = ("A corrective new version repairs only the latest release. If a later version"
                             " supersedes the release that failed, report the failure of that older release"
                             " to the maintainer.")
SUPERSEDED_ECHO = "echo \"${SUPERSEDED_RELEASE_ADVICE}\" >" + chr(38) + "2"
# Words of the note that no step script may carry inline, so a reworded copy
# is caught as well as a verbatim one. None appears in either script today.
SUPERSEDED_PHRASES = ("latest release", "older release", "to the maintainer")
# Per step: the remedy lines the note follows (an echo line that names a
# corrective new version, or the OLDER_TAG_ECHO or TAG_GONE_ECHO line) and
# the prints of the note. Pinned so the probe cannot pass empty.
SUPERSEDED_SITES = {DETERMINE: (4, 3), PUBLISH: (16, 15)}
# A command name, or a file name, path or archive the advice must not carry.
ADVICE_NAMES_A_PROCEDURE = re.compile(
    r"\b(gh|git|sha256sum|cmp|unzip|zip|curl)\b|\.(zip|sha256|md|ya?ml)\b|/|--")
DETERMINE_UNREADABLE = ("Once the release record is readable, check that .github/workflows/release-skill.yml"
                        " at the tag v1.0.15 has the step " + PUBLISH + ". If it does, dispatch this"
                        " workflow again with the force input unchecked and the tag v1.0.15 itself selected"
                        " as the run ref, not main, to verify the published release; cut a corrective"
                        " new version only if that verification fails.")

# A published release whose publication day is not its Released
# day is refused in the determine step, naming the remedy, not the packager
# re-stamp advice, which leads back to the same verifying dispatch.
PUBLISHED_ON_ANOTHER_DAY = ("Re-stamping the Released line cannot fix this: the published zip carries the"
                            " Released line of the commit it was built from, and an immutable release"
                            " cannot be republished. If the line at this commit was edited after the"
                            " release, restore the value the published zip carries; otherwise the remedy"
                            " is a corrective new version whose Released line names its own publication"
                            " day.")

# The remedy both refusals name when the tag of a published
# release is no longer on origin, so no dispatch can select it.
TAG_GONE = ("The tag v1.0.15 is no longer on origin, so no dispatch can select it as the run ref to"
            " verify the published release; cut a corrective new version.")

# The readback outcomes that must fail a dated run on any path.
BAD_READBACKS = (
    ("immutable false", {"immutable": "false"}, "immutable field reads false"),
    ("immutable null", {"immutable": "null"}, "immutable field reads null"),
    ("immutable missing", {"immutable": None}, "immutable field reads null"),
    ("immutable empty", {"immutable": ""}, "immutable field reads empty"),
    ("immutable unreadable", {"immutable": "FAIL"}, "immutable field could not be read back"),
    ("wrong day", {"published_at": "2026-11-17T00:00:02Z"},
     "IS PUBLISHED on a UTC day that its Released line does not admit"),
    ("wrong day, 2 days before", {"published_at": "2026-11-13T23:59:59Z"},
     "IS PUBLISHED on a UTC day that its Released line does not admit"),
)


class HarnessTest(WorkflowStepTest):
    """The harness itself is as strict as the runner."""

    def test_every_extractor_launch_goes_through_the_client(self):
        # No step runs the extractor CLI; each of the 9 calls runs
        # the client, isolated. 2 of them are the day checks of the
        # determine step: the clock of a new release and the published_at
        # of an existing one, each against the Released line.
        self.assertNotIn(EXTRACTOR_NAME, "tools/skill-release-date-client.py")
        self.assertEqual(extractor_mentions(WORKFLOW_TEXT), list(WORKFLOW_MENTIONS))
        self.assertEqual(WORKFLOW_TEXT.count("python3 -I tools/skill-release-date-client.py"), 9)
        for probe in LAUNCH_PROBES:
            with self.subTest(probe=probe):
                injected = WORKFLOW_TEXT + "".join("          " + line + "\n" for line in probe.split("\n"))
                self.assertNotEqual(extractor_mentions(injected), list(WORKFLOW_MENTIONS))

    def test_every_other_client_launch_fails_the_check(self):
        self.assertEqual(client_mentions(WORKFLOW_TEXT), list(WORKFLOW_CLIENT_MENTIONS))
        for probe in CLIENT_LAUNCH_PROBES:
            with self.subTest(probe=probe):
                injected = WORKFLOW_TEXT + "".join("          " + line + "\n" for line in probe.split("\n"))
                self.assertNotEqual(client_mentions(injected), list(WORKFLOW_CLIENT_MENTIONS))

    def test_fake_date_refuses_a_call_without_utc(self):
        proc = subprocess.run([str(self.bin / "date"), "+%F"], env={"FAKE_STATE": str(self.state)},
                              capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("without -u", proc.stderr)

    def test_each_row_changes_the_fake_state_exactly_when_its_kind_is_a_change(self):
        # The fakes answer a call by its row, and the predicates count it by
        # the kind of that row. For each row, a call built from its template
        # matches that row, and the fake changes the tag or write state for
        # it exactly when the kind of the row is not read, as is_mutation
        # counts it, so a change labelled as a read, or a read labelled as a
        # change, fails here. No call of this case is off the table.
        target = self.root / "download"
        target.mkdir()
        sample = {"<TAG>": "v1.0.15", "<VERSION>": "1.0.15", "<COMMIT>": COMMIT,
                  "<REPO>": "jposluns/cleanlanguage", "<DIR>": str(target)}
        self.assertEqual(set(sample), set(SLOTS))
        for name, program, template, kind in CALL_FORMS:
            with self.subTest(row=name):
                args = [re.sub(r"<[A-Z]+>", lambda slot: sample[slot.group(0)], piece) for piece in template]
                self.assertEqual(row_of(program, args), name)
                self.set_state(local_tag=None, remote_tag=OTHER_COMMIT, gh_writes=None, unmodelled=None,
                               status="200")
                before = self.fake_write_state()
                subprocess.run([str(self.bin / program), *args],
                               env={"FAKE_STATE": str(self.state), "VERSION": "1.0.15"},
                               capture_output=True, text=True)
                after = self.fake_write_state()
                self.assertIsNone(after["unmodelled"], after)
                self.assertEqual(after != before, kind != "read", (before, after))
                self.assertEqual(is_mutation([program, args]), kind != "read")

    def test_each_predicate_reads_only_the_calls_of_its_rows(self):
        # Each predicate of PREDICATE_ROWS is true on the call of each row in
        # its set and false on the call of every other row. Each near miss of
        # each row (near_misses) matches no row and has no kind; every
        # predicate reads it as false except is_mutation, which counts it as
        # a change. So a predicate that reads a call by its first or last
        # words, a character of a template that matches more than itself, a
        # matcher that takes an argument followed or led by a line break, or
        # a slot pattern that matches a value of SLOT_NEAR_MISSES, fails here.
        self.assertEqual(set(SLOT_SAMPLES), set(SLOTS))
        self.assertEqual(set(SLOT_NEAR_MISSES), set(SLOTS))
        for name, program, template, _kind in CALL_FORMS:
            call = [program, row_call(template)]
            with self.subTest(row=name):
                self.assertEqual(row_of_call(call), name)
                self.assertEqual({label for label, predicate, _rows in PREDICATE_ROWS if predicate(call)},
                                 {label for label, _predicate, rows in PREDICATE_ROWS if name in rows})
            for change, miss in near_misses(program, template):
                with self.subTest(row=name, near_miss=change):
                    self.assertIsNone(row_of_call(miss), miss)
                    self.assertIsNone(kind_of(miss), miss)
                    self.assertEqual({label for label, predicate, _rows in PREDICATE_ROWS if predicate(miss)},
                                     {"is_mutation"}, miss)

    def test_each_slot_matches_exactly_the_values_its_rule_allows(self):
        # For each slot, every value 1 character from its sample in
        # SLOT_SAMPLES (one_character_changes) must match the slot, through
        # token_matches, the matcher of the rows, exactly when SLOT_RULES
        # allows it. So a slot pattern that reads a named character, such as
        # the v or a dot of a tag, as any letter or punctuation, that widens
        # or narrows a class, such as digits read as hexadecimal or a
        # repository name that takes - or :, or a matcher that takes a value
        # followed by a line break, fails here.
        self.assertEqual(set(SLOT_RULES), set(SLOTS))
        for slot, sample in SLOT_SAMPLES.items():
            with self.subTest(slot=slot):
                self.assertTrue(SLOT_RULES[slot](sample))
                self.assertTrue(token_matches(slot, sample))
                values = one_character_changes(sample)
                self.assertTrue(any(SLOT_RULES[slot](value) for value in values))
                self.assertTrue(any(not SLOT_RULES[slot](value) for value in values))
                wrong = [value for value in values if token_matches(slot, value) != SLOT_RULES[slot](value)]
                self.assertEqual(wrong, [])

    def test_every_row_of_the_table_is_a_call_the_workflow_makes(self):
        # The runs below take the paths on which the workflow makes its git
        # and gh calls: the validate step, the determine step on a published
        # release, and the publish step on a first publication by dispatch,
        # on a forced move of the tag of an unpublished release, on a
        # re-run, and on a first publication with the 2 flat files staged in
        # dist/. Each run fails if a call it makes is off the table, and the
        # rows its calls match, together, are exactly the rows of CALL_FORMS,
        # so a row that no run reaches fails here.
        shutil.copy2(REPO / "tools" / "skill-version.py", self.work / "tools" / "skill-version.py")
        self.set_state(main_skill="Version: 1.0.15  \n")
        runs = (
            (VALIDATE, {}, "false", False),
            (DETERMINE, {"status": "200"}, "false", False),
            (PUBLISH, {"status": "404", "remote_tag": None}, "false", False),
            (PUBLISH, {"status": "404", "remote_tag": OTHER_COMMIT}, "true", False),
            (PUBLISH, {"status": "200", "remote_tag": COMMIT}, "false", False),
            (PUBLISH, {"status": "404", "remote_tag": None}, "false", True),
        )
        rows = set()
        for name, state, force, flat in runs:
            self.reset_calls()
            self.set_state(**state)
            self.inputs["force"] = force
            if flat:
                self.stage_flat("1.0.15")
            code, _out, err = self.run_step(name)
            self.assertEqual(code, 0, err)
            rows |= {row_of_call(call) for call in self.calls() if call[0] in TABLE_PROGRAMS}
        self.assertEqual(rows, set(ROW_KINDS))

    def test_a_step_still_running_at_the_limit_fails_its_test(self):
        # With the limit lowered to 1 s, a step that runs for 5 s fails its
        # test at the limit with a message naming the step. The step is the
        # sleep itself, through exec, so the run stops it and leaves no
        # process behind.
        self.step_run_limit = 1
        start = time.monotonic()
        with self.assertRaises(self.failureException) as raised:
            self.run_step(PUBLISH, "exec sleep 5\n")
        self.assertLess(time.monotonic() - start, 4)
        self.assertEqual(str(raised.exception),
                         f"step {PUBLISH!r}, or a process it left holding its output, was still running"
                         " 1 s after the step started")

    def test_a_process_still_holding_the_pipe_after_the_wait_fails_its_test(self):
        # With the wait lowered to 1 s, a step that exits at once but leaves
        # a background process holding the pipe for about 2.7 s fails its test
        # once that 1 s has passed in all, with a message naming the step.
        # The process is a Python child that writes 1 byte to each descriptor
        # from 3 to 254 that it can write, every 0.3 s, so the pipe becomes
        # readable many times during the wait: a wait that restarts its limit
        # on each read, or that has no limit, would pass once the process
        # exits. Its output goes to /dev/null, so it does not hold the output
        # of the step, and the step limit does not apply.
        # No bound in seconds stands round the run: on a busy host the set-up
        # and the start of the step take as long as they take. The bound is
        # an event. About 2.4 s after its start the child makes its last
        # write and then leaves the file last_write, and the failure must
        # come while that file does not exist. A wait that gives its verdict
        # only once the process has exited fails here by that file. A wait
        # that ends at 3 times its limit passes once the process exits, so
        # it fails here too, unless the host starts the child more than 0.6 s
        # late: a busy host can hide that fault but cannot plant it. What a
        # busy host can still do to a sound wait, in 3 ways: hold this
        # process up for more than 1.4 s after the wait ends while the child
        # runs on; let the exit of the step be noted late, since the wait
        # counts from that note; or hold bash between the start of the
        # child and its own exit, since the wait counts from that exit.
        # With the note 1.8 s late, in 2 of 3 runs the wait ended after the
        # process did, no failure was raised, and the case failed. With
        # bash held 2 s there, no failure was raised in 3 of 3 runs.
        # This case runs in real time, on the real parts of the wait: bytes
        # on the real pipe do not end the wait, and the verdict comes when
        # the wait ends, not when the process exits. It does not show how
        # long the wait is: the table in
        # test_the_whole_wait_on_a_scripted_clock_gives_its_exact_verdict
        # does, for waits of 0, 1, 3 and 60 s, in no real time.
        self.step_process_wait = 1
        writer = ("import os, time\n"
                  "for turn in range(9):\n"
                  "    for fd in range(3, 255):\n"
                  "        try:\n"
                  "            os.write(fd, b\"x\")\n"
                  "        except OSError:\n"
                  "            pass\n"
                  "    if turn == 8:\n"
                  "        open(os.environ[\"FAKE_STATE\"] + \"/last_write\", \"w\").close()\n"
                  "    time.sleep(0.3)\n")
        script = "\"" + sys.executable + "\" -I -c '" + writer + "' >/dev/null 2>&1 &\nexit 0\n"
        with self.assertRaises(self.failureException) as raised:
            self.run_step(PUBLISH, script)
        self.assertFalse((self.state / "last_write").exists(),
                         "the failure came only after the last write of the process")
        self.assertIn(f"step {PUBLISH!r} left a process running 1 s after it exited", str(raised.exception))

    def test_the_wait_after_the_step_exits_counts_from_its_exit(self):
        # With the wait lowered to 3 s, a step exits at once and leaves 2
        # background processes: a Python child that closes every descriptor
        # from 3 to 254, so it holds the output of the step but not the
        # pipe, for 6 s, and a sleep whose output goes to /dev/null, so it
        # holds the pipe but not the output, for 5.2 s. The run fails its
        # test with the message naming the step: the pipe reaches its end of
        # file after the wait, though before the output ends, so a wait that
        # counted from the end of the output, or that took any end of file
        # before the output ends as in time, would pass. In the second run
        # the first child holds the output for 4 s, and a second Python
        # child, whose output goes to /dev/null, holds the pipe for 0.9 s:
        # the pipe reaches its end of file within the wait, so the run
        # passes, though the output ends after the wait. Last, a step runs
        # for 2.9 s before it exits and leaves that second child holding the
        # pipe for 0.9 s: the pipe reaches its end of file 0.9 s after the
        # step exits but about 3.8 s after it started, so the run passes,
        # and a wait counted from the start of the step would fail it. The
        # first child holds the pipe from its start until it has closed its
        # descriptors, so the step waits for that before it goes on: the
        # child then opens a FIFO to write and the step opens it to read,
        # and each open waits for the other. However late a busy host starts
        # the child, the wait of 3 s then holds no part of that start. A
        # child that ends before it opens the FIFO leaves the step waiting,
        # and the run fails at the step limit. The second child was a sleep
        # of 0.3 s under a wait of 1 s: made to start 0.8 s late, it held
        # the pipe past the wait and failed a sound wait. So the step waits
        # for the second child at a FIFO of its own in the same way, and its
        # 0.9 s start only once it runs.
        # The margins, inferred from the times. The first run fails a sound
        # wait when the pipe ends within the wait: the sleep holds the pipe
        # for 5.2 s from its start and the wait is 3 s, so the exit of the
        # step may be noted up to 2.2 s late, or the host may hold bash
        # for up to 2.2 s between the start of the sleep and its exit. With
        # the pipe held for 1.5 s and a wait of 1 s that margin was 0.5 s.
        # The other 2 runs fail a sound wait when the pipe ends after the
        # wait: the second child ends 0.9 s after its open of the FIFO, so
        # the host may hold it for up to 2.1 s between that open and its
        # end, and a late note of the exit only gives these runs more time.
        # What the margin of the first run costs: a wait that ends up to
        # 2.2 s late passes it, as a sound wait with a late note does. A
        # wait that ends at 2 times its limit, 6 s after the exit, still
        # fails it, unless the host ends the sleep more than 0.8 s late; a
        # wait that takes any end of file before the output ends as in time
        # fails it too, unless the pipe ends after the output, which the
        # first child holds 0.8 s longer. A busy host can hide these 2
        # faults but cannot plant them.
        # This case runs in real time, on the real parts of the wait: on a
        # real step the limit counts from its exit, not from its start or
        # from the end of its output, and an end of the pipe after the limit
        # fails the run. With its margins it does not show how long the wait
        # is: the table in
        # test_the_whole_wait_on_a_scripted_clock_gives_its_exact_verdict
        # does, for waits of 0, 1, 3 and 60 s, in no real time.
        # A run that fails at the step limit can leave a child at its open
        # of a FIFO, which no step will open again. So, however the case
        # ends, it opens both FIFOs to read, without a wait, and closes them
        # only after the folder is gone: an open to write then returns, and
        # the child ends after its sleep, of 6 s at most; a child that comes
        # to its open later finds no FIFO and ends.
        self.step_process_wait = 3
        child = ("\"" + sys.executable + "\" -I -c 'import os, time; {}"
                 "open(os.environ[\"FAKE_STATE\"] + \"/{}\", \"w\").close(); time.sleep({})' {}&\n"
                 ": <\"$FAKE_STATE/{}\"\n")
        first = "os.closerange(3, 255); "
        long_holder = child.format(first, "closed", 6, "", "closed")
        holder = child.format(first, "closed", 4, "", "closed")
        short = child.format("", "held", 0.9, ">/dev/null 2>&1 ", "held")
        for name in ("closed", "held"):
            os.mkfifo(self.state / name)
        try:
            with self.assertRaises(self.failureException) as raised:
                self.run_step(PUBLISH, long_holder + "sleep 5.2 >/dev/null 2>&1 &\nexit 0\n")
            self.assertIn(f"step {PUBLISH!r} left a process running 3 s after it exited", str(raised.exception))
            start = time.monotonic()
            self.assertEqual(self.run_step(PUBLISH, holder + short + "exit 0\n"), (0, "", ""))
            self.assertGreater(time.monotonic() - start, 3.9)
            start = time.monotonic()
            self.assertEqual(self.run_step(PUBLISH, "sleep 2.9\n" + short + "exit 0\n"), (0, "", ""))
            self.assertGreater(time.monotonic() - start, 2.9)
        finally:
            for name in ("closed", "held"):
                self.addCleanup(os.close, os.open(self.state / name, os.O_RDONLY | os.O_NONBLOCK))

    def test_the_whole_wait_on_a_scripted_clock_gives_its_exact_verdict(self):
        # Each row runs pipe_ended_within_wait 1 time on a script, in no
        # real time. The script gives the moment at which the step exits,
        # the pieces on the pipe and their moments, the moment of its end
        # of file, the seconds that the close takes and the moment at which
        # the output ends. The step starts at 8.0. The clock is the script:
        # a wait for the exit, a read, a close and the read of the output
        # each move it for the 1 that waits. A thread starts at the moment
        # of its start and runs when it is waited for; when it is not back
        # as that wait ends, it is left where it is, with what it stored.
        # It is back when its moment comes no longer after the start of
        # that wait than the wait lasts.
        # A row holds the verdict; the seconds asked for in the 2 waits;
        # each reading of the clock, by whom and at which moment; that
        # thread 1 waits for the exit and the caller reads the output; and
        # the close, by the reader at the end of file, or none when the
        # reader is left at a read. Beside the table: a read of the pipe
        # that fails, and a read of the output that fails.
        # 3 rows have the wait of 60 s that the steps use, 2 with the end
        # at the limit and 1 with it just after. Their step exits at
        # 10.3017, a moment that no rounding to eighths of a second, or to
        # any part of it down to a thousandth, keeps. Such a moment is no
        # exact binary fraction, so no sum of fractions written out here
        # decides these rows. Their limit is the sum that the function
        # takes, of the exit that the clock of the script gives and the
        # wait. In the 2 rows with the end at the limit, the seconds of
        # the second wait are the difference that it takes, of that limit
        # and the moment that the clock gives the caller, and the script
        # takes that same difference to tell whether a thread is back. In
        # 1 of the 2 the output ends at the exit and that difference is
        # the whole wait. In the other the output ends at 12.6, between
        # the exit and the limit, and that difference is shorter than the
        # whole wait and longer than 3 s: a second wait that is capped at
        # 3 s when it is shorter than the whole wait fails that row and
        # no other. In the row with the end just after the limit that
        # difference is below 0, as its output ends at 74.6, after the
        # limit, and the second wait is 0 s.
        # The table does not drive the real threads, the real pipe or the
        # host clock.
        never = float("inf")

        class NotBack(Exception):
            pass

        class OutputFails(Exception):
            pass

        class Script:
            def __init__(self, exit_at, reads, close_takes, output_at):
                self.at, self.who, self.since, self.lasts, self.left = 8.0, "caller", 8.0, never, False
                self.exit_at, self.reads = exit_at, list(reads)
                self.close_takes, self.output_at = close_takes, output_at
                self.threads, self.readings, self.asked, self.closed = [], [], [], []
                self.waited, self.output_read = [], []

            def clock(self):
                self.readings.append((self.who, self.at))
                return self.at

            def move(self, moment):
                if moment - self.since > self.lasts:
                    self.left = True
                    raise NotBack()
                self.at = max(self.at, moment)

            def wait_for_exit(self):
                self.waited.append(self.who)
                self.move(self.exit_at)

            def read_piece(self):
                moment, piece = self.reads.pop(0)
                self.move(moment)
                if piece is None:
                    raise OSError("a read that fails")
                return piece

            def close_pipe(self):
                if not self.left:
                    self.closed.append((self.who, self.at))
                    self.move(self.at + self.close_takes)

            def read_output(self):
                self.output_read.append(self.who)
                if self.output_at is None:
                    raise OutputFails()
                self.move(self.output_at)

            def start(self, work):
                self.threads.append((work, self.at))
                return len(self.threads)

            def join(self, thread, seconds):
                self.asked.append((thread, seconds))
                work, started = self.threads[thread - 1]
                back = self.at
                self.who, self.at, self.left = f"thread {thread}", started, False
                self.since, self.lasts = back, never if seconds is None else seconds
                try:
                    work()
                except NotBack:
                    self.at = back + seconds
                except OSError:
                    pass
                self.who, self.at, self.lasts = "caller", max(back, self.at), never

            def run(self, wait):
                return pipe_ended_within_wait(self.wait_for_exit, self.read_piece, self.close_pipe,
                                              self.read_output, wait, self.clock, self.start, self.join)

        # label, wait, exit, pieces, end, seconds of the close, end of the
        # output; then the verdict and the seconds asked for in the second
        # wait. The 3 pieces of 1 row are 2, 3 and 4096 bytes long, the
        # last as long as the longest read of run_step.
        exit_60 = 10.3017
        limit_60 = exit_60 + 60
        three = ((11.0, b"xy"), (11.5, b"xyz"), (12.0, b"x" * 4096))
        rows = [
            ("end at the limit", 3, 10.375, (), 13.375, 0, 10.375, True, 3),
            ("end just after the limit, output ends later", 3, 10.375, (), math.nextafter(13.375, never), 0, 14.5,
             False, 0),
            ("1 byte, then the end in time", 3, 10.375, ((12.0, b"x"),), 13.25, 0, 10.375, True, 3),
            ("pieces of 2, 3 and 4096 bytes in time, the end late", 3, 10.375, three, 13.875, 0, 10.375, False, 3),
            ("end in time, close held past the limit", 1, 10.375, (), 11.25, 0.8, 10.375, True, 1),
            ("end before the exit", 3, 10.375, (), 9.0, 0, 10.375, True, 3),
            ("end in time, output ends after the limit", 3, 10.375, (), 10.875, 0, 14.5, True, 0),
            ("0.125 s left when the output ends", 3, 10.375, (), 13.3125, 0, 13.25, True, 0.125),
            ("wait of 0, end after the exit", 0, 10.375, (), 10.5, 0, 10.375, False, 0),
            ("output ends after the limit, no end by then", 3, 10.375, (), 15.0, 0, 14.5, False, 0),
            ("wait of 60, end at the limit", 60, exit_60, (), limit_60, 0, exit_60,
             True, limit_60 - exit_60),
            ("wait of 60, end just after the limit, output ends later", 60, exit_60, (),
             math.nextafter(limit_60, never), 0, 74.6, False, 0),
            ("wait of 60, end at the limit, output ends between exit and limit", 60, exit_60, (), limit_60, 0,
             12.6, True, limit_60 - 12.6),
        ]
        for label, wait, exit_at, pieces, end_at, close_takes, output_at, verdict, asked in rows:
            with self.subTest(label):
                script = Script(exit_at, pieces + ((end_at, b""),), close_takes, output_at)
                self.assertIs(script.run(wait), verdict)
                self.assertEqual(script.asked, [(1, None), (2, asked)])
                ended = [("thread 2", end_at)] if end_at - output_at <= asked else []
                self.assertEqual(script.readings, [("thread 1", exit_at), ("caller", output_at)] + ended)
                self.assertEqual(script.closed, ended)
                self.assertEqual((script.waited, script.output_read), (["thread 1"], ["caller"]))
        with self.subTest("a read of the pipe that fails"):
            script = Script(10.375, [(10.5, b"x"), (11.0, None)], 0, 10.375)
            self.assertIs(script.run(3), False)
            self.assertEqual(script.asked, [(1, None), (2, 3)])
            self.assertEqual(script.readings, [("thread 1", 10.375), ("caller", 10.375)])
            self.assertEqual(script.closed, [("thread 2", 11.0)])
        with self.subTest("a read of the output that fails"):
            script = Script(10.375, [(10.5, b"")], 0, None)
            with self.assertRaises(OutputFails):
                script.run(3)
            self.assertEqual((len(script.threads), script.asked), (2, []))

    def test_the_threads_of_the_wait_start_and_wait_as_asked(self):
        # start_thread and join_thread are the real threads of the wait,
        # which the table does not run. The work here waits for an event: a
        # wait of 0 s for its thread comes back with the work not done, and
        # once the event is set a wait without a limit comes back with it
        # done. The thread is a daemon thread. Then a stand-in for the
        # thread notes the seconds that its join is given, for None, 0, 2.5
        # and 60.
        release, done = threading.Event(), []
        thread = start_thread(lambda: done.append(release.wait(30)))
        self.assertTrue(thread.daemon)
        join_thread(thread, 0)
        self.assertEqual(done, [])
        release.set()
        join_thread(thread, None)
        self.assertEqual(done, [True])

        class Thread:
            def __init__(self):
                self.given = []

            def join(self, seconds):
                self.given.append(seconds)

        for seconds in (None, 0, 2.5, 60):
            with self.subTest(seconds=seconds):
                thread = Thread()
                join_thread(thread, seconds)
                self.assertEqual(thread.given, [seconds])

    def test_run_step_hands_the_real_parts_to_the_wait_and_uses_its_verdict(self):
        # A stand-in takes the place of pipe_ended_within_wait while
        # run_step runs a step 2 times. The step starts a Python child that
        # writes the 4 bytes "mark" to each descriptor from 3 to 254 that it
        # can write, waits for it and exits with 3. The stand-in calls 4 of
        # the parts that it is handed, the read of the output, the wait for
        # the exit and the read and the close of the pipe, and notes what
        # they gave. The other 3, the clock and the 2 functions for the
        # threads, it does not call: it notes them and the wait as they
        # are, and the case compares them. Then it returns the verdict of
        # that run: True the first time, False the second. So
        # run_step must hand over, in this order and with no other
        # argument: the wait of the process of the step itself, which gives
        # its exit code of 3; a read that gives the bytes of the child and
        # then the end of file, so it reads the pipe that the step
        # inherited; a close after which that read fails, so it closes that
        # read end; the read of the output, without which run_step has no
        # output to return; its own wait of 50 s, which nothing waits for
        # here; the host clock; and start_thread and join_thread. And
        # run_step must use the verdict that comes back: True returns the
        # exit code and the output, and False fails the test with the
        # message that names the step and its own wait.
        marker = ("import os\n"
                  "for fd in range(3, 255):\n"
                  "    try:\n"
                  "        os.write(fd, b\"mark\")\n"
                  "    except OSError:\n"
                  "        pass\n")
        script = "\"" + sys.executable + "\" -I -c '" + marker + "'\nexit 3\n"
        real, seen, verdicts = pipe_ended_within_wait, [], [True, False]

        def stand_in(*parts, **named):
            wait_for_exit, read_piece, close_pipe, read_output, wait, clock, start, join = parts
            read_output()
            code, pieces = wait_for_exit(), []
            while True:
                piece = read_piece()
                if not piece:
                    break
                pieces.append(piece)
            close_pipe()
            try:
                closed = read_piece()
            except OSError:
                closed = "closed"
            seen.append((named, wait_for_exit, code, b"".join(pieces), closed, wait, clock, start, join))
            return verdicts.pop(0)

        self.addCleanup(globals().__setitem__, "pipe_ended_within_wait", real)
        globals()["pipe_ended_within_wait"] = stand_in
        self.step_process_wait = 50
        self.assertEqual(self.run_step(PUBLISH, script), (3, "", ""))
        with self.assertRaises(self.failureException) as raised:
            self.run_step(PUBLISH, script)
        globals()["pipe_ended_within_wait"] = real
        self.assertIn(f"step {PUBLISH!r} left a process running 50 s after it exited", str(raised.exception))
        self.assertEqual(len(seen), 2)
        for named, wait_for_exit, code, pieces, closed, wait, clock, start, join in seen:
            self.assertEqual(named, {})
            self.assertIs(getattr(wait_for_exit, "__func__", None), subprocess.Popen.wait)
            self.assertEqual((code, pieces, closed, wait), (3, b"mark", "closed", 50))
            self.assertIs(clock, time.monotonic)
            self.assertIs(start, start_thread)
            self.assertIs(join, join_thread)

    def test_an_opt_out_without_a_reason_is_refused(self):
        # off_table opts a run out of the off-table check only with a reason.
        # An empty text, a text of white space only, or a value that is not a
        # text raises ValueError before the step runs, so the step makes no
        # call, here a release deletion, and the state of the fakes is
        # unchanged.
        for reason in ("", " ", "\t\n", True, b"on purpose"):
            with self.subTest(reason=reason):
                self.reset_calls()
                self.set_state(status="404", remote_tag=OTHER_COMMIT, local_tag=None, gh_writes=None,
                               unmodelled=None)
                before = self.fake_write_state()
                with self.assertRaises(ValueError) as raised:
                    self.run_step(PUBLISH, "gh release delete v1.0.15 --yes\n", off_table=reason)
                self.assertEqual(str(raised.exception),
                                 f"run_step: off_table must be a reason with text, not {reason!r}")
                self.assertEqual(self.calls(), [])
                self.assertEqual(self.fake_write_state(), before)

    def test_every_variable_a_step_reads_is_declared(self):
        for name in (VALIDATE, DETERMINE, PACKAGE, PUBLISH):
            with self.subTest(name):
                self.step_environment(name)

    def test_the_declarations_the_steps_rely_on_are_in_the_workflow(self):
        self.assertEqual(set(job_env()), {"RELEASE_TAG", "OLDER_TAG_ADVICE", "TAG_GONE_ADVICE", "SUPERSEDED_RELEASE_ADVICE"})
        self.assertEqual(set(step_env(VALIDATE)), set())
        self.assertEqual(set(step_env(DETERMINE)), {"GH_TOKEN"})
        self.assertEqual(set(step_env(PACKAGE)), set())
        self.assertEqual(set(step_env(PUBLISH)), {"GH_TOKEN", "FORCE"})
        self.assertEqual(github_env_writes(DETERMINE), {"VERSION"})
        self.assertEqual(github_env_writes(PACKAGE), {"VERSION", "RELEASE_DATED", "RELEASE_DATE"})

    def test_no_env_key_overlaps_an_earlier_github_env_write(self):
        # The result must not depend on runner precedence between a step
        # or job env: key and GITHUB_ENV, which these tests do not model.
        for name in MODELLED:
            with self.subTest(name):
                written = github_env_writes(name)
                self.assertEqual(set(job_env()).union(step_env(name)).intersection(written), set())

    def test_modelled_steps_carry_only_modelled_keys(self):
        # A step-level if or continue-on-error is not modelled, so it fails.
        self.assertEqual(step_keys(VALIDATE), {"name", "shell", "run"})
        self.assertEqual(step_keys(DETERMINE), {"name", "env", "shell", "run"})
        self.assertEqual(step_keys(PACKAGE), {"name", "shell", "run"})
        self.assertEqual(step_keys(PUBLISH), {"name", "env", "shell", "run"})
        for name in MODELLED:
            with self.subTest(name):
                keys = step_keys(name)
                self.assertFalse(keys.intersection({"if", "continue-on-error"}), f"step {name!r} carries {sorted(keys)}")
                self.assertLessEqual(keys, MODELLED_STEP_KEYS)

    def test_the_workflow_has_exactly_the_pinned_steps(self):
        self.assertEqual(step_names(), EXPECTED_STEPS)
        self.assertEqual(problems_step_list(WF), [])

    def test_every_step_carries_its_pinned_keys(self):
        self.assertEqual(problems_step_keys(WF), [])
        self.assertEqual(problems_layout(WF), [])

    def test_modelled_steps_run_under_bash(self):
        for name in MODELLED:
            with self.subTest(name):
                self.assertEqual(WF.step(name)["shell"], "bash")

    def test_env_declarations_and_writes_hold_on_the_parsed_data(self):
        self.assertEqual(problems_env(WF), [])

    def test_only_the_writer_steps_name_github_env(self):
        self.assertEqual(problems_runner_files(WF), [])
        self.assertEqual(len(CANONICAL_WRITE.findall(step_script(VALIDATE))), 1)
        self.assertEqual(len(CANONICAL_WRITE.findall(step_script(DETERMINE))), 4)

    def test_the_workflow_has_no_duplicate_key(self):
        self.assertEqual(problems_duplicate_keys(WF), [])

    def test_every_structural_check_passes(self):
        self.assertEqual(structural_problems(WF), [])


# The 2 events that can start the run of a new release, each with the tag
# that origin holds when the publish step starts: a dispatch with no tag on
# origin, which pushes it, and a push of the tag, with the tag on origin at
# the built commit.
NEW_RELEASE_EVENTS = (("workflow_dispatch", None), ("push", COMMIT))

# The events of the window rows of the publish step, each with the tag on
# origin and the force input: those 2, a dispatch that finds the tag at the
# built commit and leaves it in place, and a forced dispatch that finds it
# at another commit and moves it.
WINDOW_EVENTS = (*((event, remote_tag, "false") for event, remote_tag in NEW_RELEASE_EVENTS),
                 ("workflow_dispatch", COMMIT, "false"), ("workflow_dispatch", OTHER_COMMIT, "true"))


class PublishStepTest(WorkflowStepTest):
    """The publication-time checks of the publish step."""

    def test_dispatch_checks_the_window_after_the_tag_push_and_reads_back(self):
        code, out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 0, err)
        calls = self.calls()
        push = self.index_of(calls, is_push)
        last_date = self.index_of(calls, is_date, last=True)
        create = self.index_of(calls, is_create)
        readback = self.index_of(calls, is_field_read("published_at"))
        immutable = self.index_of(calls, is_field_read("immutable"))
        self.assertLess(push, last_date)
        self.assertLess(last_date, create)
        self.assertLess(create, readback)
        self.assertLess(create, immutable)
        self.assertIn("First-publication readback: release v1.0.15 published_at 2026-11-15T12:00:03Z", out)

    def test_first_publication_reads_every_asset_back_against_dist(self):
        code, out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 0, err)
        calls = self.calls()
        create = self.index_of(calls, is_create)
        downloads = [index for index, call in enumerate(calls)
                     if call[0] == "gh" and call[1][:2] == ["release", "download"]]
        self.assertTrue(any(index > create for index in downloads), calls)
        self.assertIn("First-publication asset readback: the 7 published assets of v1.0.15 are byte-equal", out)

    def test_first_publication_refuses_an_asset_that_reads_back_altered_or_missing(self):
        for asset in ("cleanlanguage.zip", "cleanlanguage-1.0.15.zip.sha256", "cleanlanguage-plugin-1.0.15.zip",
                      "cleanlanguage-plugin-1.0.15.zip.sha256", "SHA256SUMS"):
            for state in ("corrupt", "missing"):
                with self.subTest(asset=asset, state=state):
                    self.set_state(local_tag=None, remote_tag=None, gh_writes=None, corrupt=None, missing=None)
                    shutil.rmtree(self.state / "published", ignore_errors=True)
                    self.set_state(**{state: asset})
                    code, _out, err = self.run_step(PUBLISH)
                    self.assertEqual(code, 1, err)
                    self.assertIn(f"its asset {asset} does not read back as a regular file byte-equal to the "
                                  f"staged dist/{asset}", err)

    def test_first_publication_refuses_a_stable_zip_that_differs_from_the_version_named_zip(self):
        # Each asset reads back equal to its staged file, but the staged stable zip is not the alias of the
        # version-named zip, so the first-publication readback refuses the release.
        (self.work / "dist").mkdir(exist_ok=True)
        (self.work / "dist" / "cleanlanguage.zip").write_bytes(b"another stable zip")
        code, _out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 1, err)
        self.assertIn("The published stable and version-named zips of v1.0.15 differ.", err)

    def test_the_release_is_created_with_the_notes_file_of_its_version(self):
        # The public release notes are the committed file, passed with
        # --notes-file; the create call never asks GitHub to generate notes
        # from the pull request titles, and the workflow names no such option.
        code, _out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 0, err)
        creates = [c for c in self.calls() if is_create(c)]
        self.assertEqual(len(creates), 1, self.calls())
        args = creates[0][1]
        self.assertEqual(args[args.index("--notes-file") + 1:], ["release-notes/1.0.15.md"], args)
        self.assertNotIn("--generate-notes", args)
        self.assertEqual((self.state / "notes").read_text(encoding="utf-8"), NOTES_TEXT)
        self.assertNotIn("generate-notes", WORKFLOW_TEXT)

    # The Released day of these cases is 2026-11-15, so the last day that it
    # admits is 2026-11-16: the margin stands at the end of that day, and the
    # first day after it is refused.
    def test_rollover_during_the_tag_push_is_refused_before_create(self):
        self.set_state(clock="2026-11-16T23:45:00Z 2026-11-17T00:00:05Z")
        code, _out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 1, err)
        calls = self.calls()
        self.assertTrue(any(is_push(c) for c in calls), calls)
        self.assertFalse(any(is_create(c) for c in calls), calls)
        self.assertIn("the UTC day is now 2026-11-17", err)
        self.assertIn("No release was created", err)

    def test_fewer_than_ten_minutes_left_is_refused_before_create(self):
        self.set_state(clock="2026-11-16T23:45:00Z 2026-11-16T23:55:00Z")
        code, _out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 1, err)
        self.assertFalse(any(is_create(c) for c in self.calls()))
        self.assertIn("only 300 seconds remain in the UTC day 2026-11-16", err)
        self.assertIn("skill-release-date: refusing to start publishing: only 300 seconds remain", err)

    def test_one_second_left_is_refused_in_the_singular(self):
        self.set_state(clock="2026-11-16T23:59:59Z")
        code, _out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 1, err)
        self.assertIn("only 1 second remains in the UTC day 2026-11-16", err)

    def test_the_window_admits_the_day_before_the_day_and_the_day_after(self):
        # The window check of the publish step alone, at the first and the
        # last second it admits on each of the 3 days and at the seconds
        # next to them. The margin stands at the end of the day after the
        # Released day only: the last second of the day before and of the
        # day itself pass, and a creation that slips past that midnight
        # lands on a day the line admits (the published_at of each row).
        # Each row runs for the 4 events of WINDOW_EVENTS.
        for (label, clock, published_at, expected), (event, remote_tag, force) in itertools.product((
            ("2 days before, last second", "2026-11-13T23:59:59Z", "2026-11-13T23:59:59Z", 1),
            ("1 day before, first second", "2026-11-14T00:00:00Z", "2026-11-14T00:00:03Z", 0),
            ("1 day before, last second", "2026-11-14T23:59:59Z", "2026-11-15T00:00:02Z", 0),
            ("the day, first second", "2026-11-15T00:00:00Z", "2026-11-15T00:00:03Z", 0),
            ("the day, last second", "2026-11-15T23:59:59Z", "2026-11-16T00:00:02Z", 0),
            ("1 day after, first second", "2026-11-16T00:00:00Z", "2026-11-16T00:00:03Z", 0),
            ("1 day after, 600 seconds left", "2026-11-16T23:50:00Z", "2026-11-16T23:50:03Z", 0),
            ("1 day after, 599 seconds left", "2026-11-16T23:50:01Z", "2026-11-16T23:50:04Z", 1),
            ("2 days after, first second", "2026-11-17T00:00:00Z", "2026-11-17T00:00:03Z", 1),
        ), WINDOW_EVENTS):
            with self.subTest(label, event=event, remote_tag=remote_tag, force=force):
                self.reset_calls()
                self.runner["GITHUB_EVENT_NAME"] = event
                self.inputs["force"] = force
                self.set_state(clock=clock, published_at=published_at, local_tag=None, remote_tag=remote_tag,
                               gh_writes=None)
                shutil.rmtree(self.state / "published", ignore_errors=True)
                code, out, err = self.run_step(PUBLISH)
                self.assertEqual(code, expected, err)
                calls = self.calls()
                self.assertEqual(any(is_create(c) for c in calls), expected == 0, calls)
                if expected == 0:
                    self.assertIn("Release v1.0.15 was published on a UTC day that its Released line admits: "
                                  f"Released 2026-11-15, published_at {published_at}.", out)
                else:
                    # The early window check refuses before any tag operation.
                    # This is asked only where the step can make one: on a
                    # dispatch that does not find the tag at the built commit.
                    if event == "workflow_dispatch" and remote_tag != COMMIT:
                        self.assertFalse(any(is_tag_operation(c) for c in calls), calls)
                    self.assertIn("Refusing to publish v1.0.15 with its Released line (2026-11-15) at this UTC time "
                                  "(see the reason above). No release was created.", err)
                    self.assertNotIn("was published on", out)

    def test_refusal_names_the_recovery_for_both_paths(self):
        self.runner["GITHUB_EVENT_NAME"] = "push"
        self.set_state(remote_tag=COMMIT, clock="2026-11-16T23:55:00Z")
        code, _out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 1, err)
        self.assertIn(VCS + " push origin --delete refs/tags/v1.0.15", err)
        self.assertIn("To recover now, first land a commit on main that re-stamps the Released line", err)
        self.assertIn("pushing v1.0.15 at the new commit", err)
        self.assertIn("dispatching this workflow from main with tag v1.0.15", err)
        self.assertIn("force input; with no published release, force only moves the unpublished tag", err)
        self.assertNotIn("Nothing was tagged", err)
        self.assert_superseded_advice(err, 0)

    def test_readback_of_a_different_day_fails_loudly_naming_both_days(self):
        # Published 2 days after the Released day: the clock was on the day
        # after it, and the creation landed past the next midnight.
        self.runner["GITHUB_EVENT_NAME"] = "push"
        self.set_state(remote_tag=COMMIT, published_at="2026-11-17T00:00:02Z")
        code, _out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 1, err)
        self.assertTrue(any(is_create(c) for c in self.calls()))
        self.assertIn("published on 2026-11-17", err)
        self.assertIn("names 2026-11-15", err)
        self.assertIn("::error::Release v1.0.15 IS PUBLISHED on a UTC day that its Released line does not admit: "
                      "Released 2026-11-15, published_at 2026-11-17T00:00:02Z (see the days above).", err)
        self.assertIn("skill-release-date: the release was published on 2026-11-17 (UTC; published_at "
                      "2026-11-17T00:00:02Z), but its Released line names 2026-11-15, more than 1 day away", err)
        self.assertIn("The live release checksum check compares a Released date with a publication day only for "
                      "the version that cleanlanguage/skills/cleanlanguage/SKILL.md names in the checkout the check "
                      "runs from, so it checks the date of v1.0.15 only while that file names that version, and it "
                      "reports a mismatch whenever it compares the 2 days and the Released line does not admit the "
                      "publication day (see the exit codes listed in the module docstring of that check for its "
                      "other outcomes).",
                      err)

    def test_the_readback_admits_the_day_before_and_the_day_after_and_no_day_further(self):
        # The first-publication readback against Released 2026-11-15, with
        # the clock on that day: a published_at on the day before, on the
        # day or on the day after ends the run green, and one 2 days off, on
        # either side, fails it after the release was created.
        for published_at, expected in (
            ("2026-11-13T23:59:59Z", 1), ("2026-11-14T00:00:00Z", 0), ("2026-11-15T12:00:03Z", 0),
            ("2026-11-16T23:59:59Z", 0), ("2026-11-17T00:00:00Z", 1),
        ):
            for event, remote_tag in (("workflow_dispatch", None), ("push", COMMIT)):
                with self.subTest(published_at=published_at, event=event):
                    self.reset_calls()
                    self.runner["GITHUB_EVENT_NAME"] = event
                    self.set_state(published_at=published_at, local_tag=None, remote_tag=remote_tag, gh_writes=None)
                    shutil.rmtree(self.state / "published", ignore_errors=True)
                    code, out, err = self.run_step(PUBLISH)
                    self.assertEqual(code, expected, err)
                    self.assertTrue(any(is_create(c) for c in self.calls()), self.calls())
                    self.assertIn(f"First-publication readback: release v1.0.15 published_at {published_at}.", out)
                    admitted = ("Release v1.0.15 was published on a UTC day that its Released line admits: "
                                f"Released 2026-11-15, published_at {published_at}.")
                    refused = ("::error::Release v1.0.15 IS PUBLISHED on a UTC day that its Released line does not "
                               f"admit: Released 2026-11-15, published_at {published_at} (see the days above).")
                    if expected == 0:
                        self.assertIn(admitted, out)
                        self.assertNotIn("IS PUBLISHED on", err)
                        self.assert_superseded_advice(err, 0)
                    else:
                        self.assertNotIn("was published on", out)
                        self.assertIn(refused, err)
                        self.assertIn("more than 1 day away", err)
                        self.assert_superseded_advice(err)

    def test_readback_mismatch_names_a_corrective_new_version_and_no_republish(self):
        # An immutable release cannot be republished.
        self.set_state(published_at="2026-11-17T00:00:02Z")
        code, _out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 1, err)
        self.assertIn("the remedy is a corrective new version", err)
        self.assert_superseded_advice(err)
        self.assertNotIn("force", err)
        self.assertNotIn("republish with", err)

    def test_unreadable_readback_fails_loudly(self):
        self.set_state(published_at="FAIL")
        code, _out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 1, err)
        self.assertIn("could not be read back", err)
        self.assertIn(REMEDY_UNREADABLE, err)
        self.assert_superseded_advice(err, 0)

    def test_an_unusable_published_at_fails_the_first_publication_readback(self):
        # A published_at that is no UTC instant is the malformed verdict of
        # the reading back (exit 11): the run fails after the release was
        # created and names the value, and never ends green.
        for value in ("null", "2026-11-15T12:00:03"):
            with self.subTest(value):
                self.reset_calls()
                self.set_state(published_at=value, local_tag=None, remote_tag=None, gh_writes=None)
                shutil.rmtree(self.state / "published", ignore_errors=True)
                code, out, err = self.run_step(PUBLISH)
                self.assertEqual(code, 1, err)
                self.assertTrue(any(is_create(c) for c in self.calls()), self.calls())
                self.assertIn(f"::error::Release v1.0.15 is published, but its published_at ({value}) is not a "
                              "usable UTC instant, so its publication day is unconfirmed against Released: "
                              "2026-11-15.", err)
                self.assertNotIn("unavailable or crashed", err)
                self.assertNotIn("was published on", out)

    def test_a_malformed_clock_reading_is_refused_before_create(self):
        # A clock reading that is no UTC instant is the malformed verdict of
        # the window check (exit 11), at the early check and at the binding
        # one: the step stops, names the reading and creates no release.
        for label, clock in (("the early check", "2026-11-15T12:00:00"),
                             ("the binding check", "2026-11-15T12:00:00Z 2026-11-15T12:00:05")):
            with self.subTest(label):
                self.reset_calls()
                self.set_state(clock=clock, local_tag=None, remote_tag=None, gh_writes=None)
                shutil.rmtree(self.state / "published", ignore_errors=True)
                code, _out, err = self.run_step(PUBLISH)
                self.assertEqual(code, 1, err)
                self.assertFalse(any(is_create(c) for c in self.calls()), self.calls())
                self.assertIn("skill-release-date: the current instant is not a YYYY-MM-DDTHH:MM:SSZ instant: "
                              + repr(clock.split()[-1]), err)
                self.assertIn("The expected release date 2026-11-15 or the clock reading is malformed (see the "
                              "error above).", err)
                self.assertNotIn("unavailable or crashed", err)

    def test_a_release_that_is_not_immutable_fails(self):
        # With no pre-check, the first-publication readback is the only
        # immutability check, and every value but exactly true refuses.
        for event, remote_tag in (("workflow_dispatch", ""), ("push", COMMIT)):
            for value in ("false", "null", None, "", "True", "TRUE", "1", " true", "true false", "FAIL"):
                with self.subTest(event=event, value=value):
                    self.reset_calls()
                    self.runner["GITHUB_EVENT_NAME"] = event
                    self.set_state(immutable=value, remote_tag=remote_tag)
                    code, out, err = self.run_step(PUBLISH)
                    self.assertEqual(code, 1, err)
                    if value == "FAIL":
                        self.assertIn("immutable field could not be read back", err)
                        self.assertIn(REMEDY_UNREADABLE, err)
                        self.assert_superseded_advice(err, 0)
                    else:
                        self.assertIn("immutable field reads ", err)
                        self.assertIn(REMEDY_NOT_IMMUTABLE, err)
                        self.assertNotIn(REMEDY_UNREADABLE, err)
                        self.assert_superseded_advice(err)
                    self.assertNotIn("a UTC day that its Released line admits", out)
                    calls = self.calls()
                    self.assertLess(self.index_of(calls, is_create), self.index_of(calls, is_field_read("immutable")))
                    self.assertFalse(any(is_field_read("published_at")(c) for c in calls), calls)

    def undated(self):
        self.carried["RELEASE_DATED"] = "0"
        self.carried["RELEASE_DATE"] = ""
        # A clock and a published_at that a dated release at the fixture
        # Released day, 2026-11-15, would be refused on.
        self.set_state(clock="2026-11-16T23:59:59Z", published_at="2026-11-17T00:00:02Z")

    def test_undated_release_checks_no_date_but_reads_back_immutability(self):
        # An undated release checks no date, but its first
        # publication still ends green only on an immutable record.
        for event, remote_tag in (("workflow_dispatch", ""), ("push", COMMIT)):
            with self.subTest(event):
                self.reset_calls()
                self.runner["GITHUB_EVENT_NAME"] = event
                self.undated()
                self.set_state(remote_tag=remote_tag)
                code, out, err = self.run_step(PUBLISH)
                self.assertEqual(code, 0, err)
                calls = self.calls()
                self.assertLess(self.index_of(calls, is_create), self.index_of(calls, is_field_read("immutable")))
                self.assertFalse(any(is_date(c) for c in calls), calls)
                self.assertFalse(any(is_field_read("published_at")(c) for c in calls), calls)
                self.assertIn("First-publication readback: release v1.0.15 is immutable", out)

    def test_undated_release_that_is_not_immutable_fails(self):
        # The immutable readback fails closed on an undated release
        # exactly as on a dated one.
        for event, remote_tag in (("workflow_dispatch", ""), ("push", COMMIT)):
            for value in ("false", "null", None, "", "True", "1", "FAIL"):
                with self.subTest(event=event, value=value):
                    self.reset_calls()
                    self.runner["GITHUB_EVENT_NAME"] = event
                    self.undated()
                    self.set_state(immutable=value, remote_tag=remote_tag)
                    code, out, err = self.run_step(PUBLISH)
                    self.assertEqual(code, 1, err)
                    if value == "FAIL":
                        self.assertIn("immutable field could not be read back", err)
                        self.assertIn(REMEDY_UNREADABLE, err)
                        self.assert_superseded_advice(err, 0)
                    else:
                        self.assertIn("immutable field reads ", err)
                        self.assertIn(REMEDY_NOT_IMMUTABLE, err)
                        self.assertNotIn(REMEDY_UNREADABLE, err)
                        self.assert_superseded_advice(err)
                    self.assertNotIn("is immutable", out)
                    calls = self.calls()
                    self.assertLess(self.index_of(calls, is_create), self.index_of(calls, is_field_read("immutable")))
                    self.assertFalse(any(is_field_read("published_at")(c) for c in calls), calls)

    def test_unavailable_extractor_is_reported_as_unavailable(self):
        (self.work / "tools" / "skill-release-date.py").unlink()
        code, _out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 1, err)
        self.assertIn("unavailable or crashed (exit 16) while probing it", err)
        self.assertIn("exited 2 in baseline", err)
        self.assertFalse(any(is_create(c) for c in self.calls()))

    def test_a_missing_or_broken_client_is_reported_by_the_probe(self):
        # A client that is missing (exit 2) or does not compile
        # (exit 1) fails the probe, before any tag operation.
        for label, code_expected in (("missing", 2), ("broken", 1)):
            with self.subTest(label):
                self.reset_calls()
                client = self.work / "tools" / "skill-release-date-client.py"
                if label == "missing":
                    client.unlink(missing_ok=True)
                else:
                    client.write_text("def broken(:\n", encoding="utf-8")
                code, _out, err = self.run_step(PUBLISH)
                self.assertEqual(code, 1, err)
                self.assertIn(f"unavailable or crashed (exit {code_expected}) while probing it", err)
                calls = self.calls()
                self.assertFalse(any(is_tag_operation(c) or is_create(c) for c in calls), calls)

    def test_a_broken_extractor_reply_is_unavailable_at_each_publish_check(self):
        # An extractor that passes the probe but breaks the contract
        # for the window check or the readback is the tool failing, never a
        # refusal, a malformed clock reading or another publication day.
        for op, what, created in (
            ("publish_window", "while checking the publication window", False),
            ("confirm_published", "while confirming the publication day of v1.0.15", True),
        ):
            for mode in ("exit1", "notjson", "otherop", "badvalue"):
                with self.subTest(op=op, mode=mode):
                    self.reset_calls()
                    self.break_extractor(op, mode)
                    code, out, err = self.run_step(PUBLISH)
                    self.assertEqual(code, 1, err)
                    self.assertIn(f"The release-date extractor is unavailable or crashed (exit 16) {what}.", err)
                    self.assertIn("so the extractor is unavailable", err)
                    for text in VERDICT_TEXTS:
                        self.assertNotIn(text, err)
                    self.assertNotIn("was published on", out)
                    self.assertEqual(any(is_create(c) for c in self.calls()), created, self.calls())

    def test_broken_extractor_is_reported_by_the_probe_on_first_publication(self):
        # The probe at the start of the step reports a crashed extractor
        # as that, never as a malformed clock reading.
        for label, body in BROKEN_EXTRACTORS:
            with self.subTest(label):
                self.reset_calls()
                (self.work / "tools" / "skill-release-date.py").write_text(body, encoding="utf-8")
                code, _out, err = self.run_step(PUBLISH)
                self.assertEqual(code, 1, err)
                self.assertIn("unavailable or crashed (exit 16) while probing it", err)
                self.assertIn("exited 1 in baseline", err)
                self.assertIn("ModuleNotFoundError" if label == "import-broken" else "SyntaxError", err)
                self.assertNotIn("malformed", err)
                calls = self.calls()
                self.assertFalse(any(is_tag_operation(c) or is_create(c) for c in calls), calls)


class NoSettingPreCheckTest(WorkflowStepTest):
    """The workflow never reads the repository immutable-releases setting,
    whose endpoint the workflow token cannot read; a dated first publication
    relies on the readback alone."""

    def test_workflow_never_calls_the_immutable_releases_endpoint(self):
        self.assertNotIn("immutable-releases", WORKFLOW_TEXT)
        for step in WF.steps:
            with self.subTest(step.get("name")):
                self.assertNotIn("immutable-releases", dumped(step))

    def test_no_run_calls_the_immutable_releases_endpoint(self):
        for event, remote_tag, status in (
            ("workflow_dispatch", "", "404"), ("push", COMMIT, "404"), ("workflow_dispatch", COMMIT, "200"),
        ):
            with self.subTest(event=event, status=status):
                self.reset_calls()
                self.runner["GITHUB_EVENT_NAME"] = event
                self.set_state(remote_tag=remote_tag, status=status)
                code, _out, err = self.run_step(PUBLISH)
                self.assertEqual(code, 0, err)
                calls = self.calls()
                self.assertTrue(calls)
                self.assertFalse(
                    any(c[0] == "gh" and any("immutable-releases" in a for a in c[1]) for c in calls), calls
                )

    def test_first_publication_proceeds_to_the_readback(self):
        code, out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 0, err)
        self.assert_superseded_advice(out + err, 0)
        calls = self.calls()
        self.assertLess(self.index_of(calls, is_tag_operation), self.index_of(calls, is_create))
        self.assertLess(self.index_of(calls, is_create), self.index_of(calls, is_field_read("immutable")))


# The events that can start a re-run at the same commit: a dispatch, and a
# re-run of a tag-push run, which keeps the push event.
RERUN_EVENTS = ("workflow_dispatch", "push")


def assert_readback_ran(test, calls, out):
    """The dated publication readback ran on a re-run: its label, and the
    immutable read before the published_at read."""
    immutable = test.index_of(calls, is_field_read("immutable"))
    published_at = test.index_of(calls, is_field_read("published_at"))
    test.assertLess(immutable, published_at)
    test.assertIn("Re-run readback: release v1.0.15 published_at 2026-11-15T12:00:03Z", out)


class RerunTest(WorkflowStepTest):
    """A re-run at the same commit ends green only on the same publication
    readback as the first creation, on each event that can start one. There
    is no force upload path."""

    def rerun(self, event="workflow_dispatch"):
        self.runner["GITHUB_EVENT_NAME"] = event
        self.set_state(status="200", remote_tag=COMMIT)

    def test_rerun_at_the_same_commit_runs_the_readback(self):
        for event in RERUN_EVENTS:
            with self.subTest(event):
                self.reset_calls()
                self.rerun(event)
                code, out, err = self.run_step(PUBLISH)
                self.assertEqual(code, 0, err)
                calls = self.calls()
                self.assertFalse(any(is_mutation(c) for c in calls), calls)
                assert_readback_ran(self, calls, out)
                self.assertIn("kept its assets", out)

    def test_rerun_fails_when_the_readback_does_not_hold(self):
        for event in RERUN_EVENTS:
            for label, state, message in BAD_READBACKS:
                with self.subTest(event=event, readback=label):
                    self.reset_calls()
                    self.set_state(immutable="true", published_at="2026-11-15T12:00:03Z")
                    self.rerun(event)
                    self.set_state(**state)
                    code, out, err = self.run_step(PUBLISH)
                    self.assertEqual(code, 1, err)
                    self.assertIn(message, err)
                    self.assert_superseded_advice(err, 0 if label == "immutable unreadable" else 1)
                    self.assertNotIn("kept its assets", out)

    def test_broken_extractor_is_reported_by_the_probe_on_a_rerun(self):
        # A re-run reports a crashed extractor as that, never as an
        # unusable published_at.
        for event in RERUN_EVENTS:
            for label, body in BROKEN_EXTRACTORS:
                with self.subTest(event=event, extractor=label):
                    self.reset_calls()
                    self.rerun(event)
                    (self.work / "tools" / "skill-release-date.py").write_text(body, encoding="utf-8")
                    code, out, err = self.run_step(PUBLISH)
                    self.assertEqual(code, 1, err)
                    self.assertIn("unavailable or crashed (exit 16) while probing it", err)
                    self.assertIn("exited 1 in baseline", err)
                    self.assertIn("ModuleNotFoundError" if label == "import-broken" else "SyntaxError", err)
                    self.assertNotIn("not a usable UTC instant", err)
                    self.assertNotIn("kept its assets", out)
                    calls = self.calls()
                    self.assertFalse(any(is_mutation(c) for c in calls), calls)
                    self.assertFalse(any(is_field_read("published_at")(c) for c in calls), calls)

    def test_undated_rerun_reads_back_immutability_only(self):
        # An undated re-run reads back no publication day, but ends
        # green only on an immutable record, on each event.
        for event in RERUN_EVENTS:
            for value, expected in (("true", 0), ("false", 1), ("FAIL", 1)):
                with self.subTest(event=event, immutable=value):
                    self.reset_calls()
                    self.carried["RELEASE_DATED"] = "0"
                    self.carried["RELEASE_DATE"] = ""
                    self.set_state(immutable=value, published_at="2026-11-17T00:00:02Z")
                    self.rerun(event)
                    code, out, err = self.run_step(PUBLISH)
                    self.assertEqual(code, expected, err)
                    self.assert_superseded_advice(err, 1 if value == "false" else 0)
                    calls = self.calls()
                    self.assertTrue(any(is_field_read("immutable")(c) for c in calls), calls)
                    self.assertFalse(any(is_field_read("published_at")(c) for c in calls), calls)
                    if expected == 0:
                        self.assertIn("Re-run readback: release v1.0.15 is immutable", out)
                        self.assertIn("kept its assets", out)
                    else:
                        self.assertNotIn("kept its assets", out)


# The tag check of the push branch of the publish step, each line stripped of
# its indentation, as the witness that replaces it requires it to read.
TAG_PUSH_CHECK = (
    "if [ \"${remote_tag_sha}\" != \"${built_commit}\" ]; then",
    "echo \"Tag ${RELEASE_TAG} resolves to ${remote_tag_sha:-nothing} on origin, not the built commit"
    " ${built_commit}; refusing to publish mismatched bytes.\" >" + chr(38) + "2",
    "exit 1",
    "fi",
)

# The release notes check of the publish step, each line stripped of its
# indentation, which the witness of the notes case replaces with :.
NOTES_CHECK = (
    "if ! python3 -I tools/release-notes-text.py \"${notes}\"; then",
    "echo \"Refusing to publish ${RELEASE_TAG}: the release notes file ${notes} is missing, is not a regular"
    " file, or does not follow the release notes format, whose first line names version ${VERSION} (see the"
    " reason above). No release was created.\" >"
    + chr(38) + "2",
    "notes_recovery",
    "exit 1",
    "fi",
)

# Calls that match no row of CALL_FORMS, each as a label, its program and its
# arguments: an option before the subcommand, a method or body option that
# the table does not hold, a release deletion or upload, a ref update, a row
# with 1 argument more or fewer, a push with an option after the ref or of
# the bare tag, the arguments of a git row given to gh, an option in each
# slot, and a slot with text after its pattern.
RELEASES_PATH = "repos/jposluns/cleanlanguage/releases"
DOWNLOAD_PATTERNS = ["--pattern", "cleanlanguage.zip", "--pattern", "cleanlanguage.zip.sha256",
                     "--pattern", "cleanlanguage-1.0.15.zip", "--pattern", "cleanlanguage-1.0.15.zip.sha256",
                     "--pattern", "cleanlanguage-plugin-1.0.15.zip",
                     "--pattern", "cleanlanguage-plugin-1.0.15.zip.sha256", "--pattern", "SHA256SUMS"]
OFF_TABLE_CALLS = (
    ("a git option before tag", VCS, ["-c", "user.name=x", "tag", "v1.0.15", COMMIT]),
    ("git --attr-source before tag", VCS, ["--attr-source", "HEAD", "tag", "v1.0.15", COMMIT]),
    ("gh -R before release create", "gh", ["-R", "jposluns/cleanlanguage", "release", "create", "v1.0.15"]),
    ("a method before api", "gh", ["-X", "POST", "api", RELEASES_PATH]),
    ("a joined method", "gh", ["api", "-XPOST", RELEASES_PATH]),
    ("a method after =", "gh", ["api", "--method=POST", RELEASES_PATH]),
    ("a long body option", "gh", ["api", "--field", "tag_name=v1.0.15", RELEASES_PATH]),
    ("an include with nothing after =", "gh",
     ["api", "--include=", "--silent", RELEASES_PATH + "/tags/v1.0.15"]),
    ("a release deletion", "gh", ["release", "delete", "v1.0.15", "--yes"]),
    ("a release upload", "gh", ["release", "upload", "v1.0.15", "dist/cleanlanguage.zip", "--clobber"]),
    ("a ref update", VCS, ["update-ref", "refs/tags/v1.0.15", COMMIT]),
    ("a row with 1 more argument", VCS, ["tag", "v1.0.15", COMMIT, "HEAD"]),
    ("a row with 1 argument fewer", VCS, ["tag", "v1.0.15"]),
    ("a push with an option after the ref", VCS, ["push", "origin", "refs/tags/v1.0.15", "--force"]),
    ("a push of the bare tag", VCS, ["push", "origin", "v1.0.15"]),
    ("a git row given to gh", "gh", ["tag", "v1.0.15", COMMIT]),
    ("an option in the tag slot", VCS, ["tag", "-x", COMMIT]),
    ("an option in the commit slot", VCS, ["tag", "v1.0.15", "-x"]),
    ("an option in the repository slot", "gh", ["api", "repos/-x/y/releases/tags/v1.0.15", "--jq", ".immutable"]),
    ("an option in the directory slot", "gh",
     ["release", "download", "v1.0.15", "--dir", "-x", "--clobber", *DOWNLOAD_PATTERNS]),
    ("an option in the version slot", "gh",
     ["release", "download", "v1.0.15", "--dir", "/d", "--clobber", *DOWNLOAD_PATTERNS[:5],
      "cleanlanguage--x.zip", *DOWNLOAD_PATTERNS[6:]]),
    ("text after the tag slot", VCS, ["tag", "v1.0.15-x", COMMIT]),
)


class ImmutableReleaseTest(WorkflowStepTest):
    """This workflow never republishes a published release. The force
    input is refused against a published release and only moves the tag of a release that is not
    yet published; there is no path that re-uploads published assets, and every
    published-release refusal names a corrective new version, never the force
    input as a remedy. The fake gh proves the shell logic only, never what
    GitHub itself enforces."""

    def published(self, remote_tag=COMMIT, force="false"):
        self.inputs["force"] = force
        self.set_state(status="200", remote_tag=remote_tag)

    def assert_no_mutation(self, calls):
        # No git or gh call in the log is a change or off the table.
        self.assertFalse([c for c in calls if is_mutation(c)], calls)
        # The fakes' own state as well as the call log, so a change or an
        # off-table call that the log does not show still fails this
        # assertion.
        self.assertEqual(self.fake_write_state(), self.state_before_run, calls)

    def test_force_against_a_published_release_is_refused(self):
        # The same commit, force set.
        self.published(force="true")
        code, out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 1, err)
        self.assertIn("this workflow never republishes a published release", err)
        # No unconditional corrective-version remedy ahead of the
        # verifying dispatch.
        self.assertNotIn("The remedy for a published release is a corrective new version", err)
        self.assertIn("only moves the tag of a release that is not yet published", err)
        # The refusal names the fresh dispatch that verifies the
        # published release.
        self.assertIn(VERIFY_BY_DISPATCH, err)
        # It names that dispatch only for a tag carrying this workflow.
        self.assertIn(NEVER_AT_OLDER_TAG, err)
        self.assert_superseded_advice(err)
        # A re-run keeps the force input, so no re-run is advised.
        self.assertNotIn("re-run", err.lower())
        self.assertNotIn("to verify this one", err)
        self.assertNotIn("overwriting", out + err)
        self.assertNotIn("kept its assets", out)
        self.assert_no_mutation(self.calls())

    def test_the_named_dispatch_verifies_a_release_published_under_force(self):
        # A force run publishes, then its readback fails for a
        # transient reason. Repeating that run keeps force and is refused; the
        # fresh dispatch both refusals name (force unchecked, the tag as the run
        # ref, so the built commit is the tag commit) ends green on the readback.
        self.inputs["force"] = "true"
        self.set_state(status="404", remote_tag=OTHER_COMMIT, immutable="FAIL")
        code, _out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 1, err)
        calls = self.calls()
        # The forced run moved the tag to the commit it built and
        # pushed it before the create call, so the later runs read the tag
        # where this run left it, not where the test put it.
        move = self.index_of(calls, lambda c: c == [VCS, ["tag", "-f", "v1.0.15", COMMIT]])
        push = self.index_of(calls, lambda c: is_push(c) and "--force" in c[1] and c[1][-1] == "refs/tags/v1.0.15")
        self.assertLess(move, push)
        self.assertLess(push, self.index_of(calls, is_create))
        self.assertEqual((self.state / "remote_tag").read_text(encoding="utf-8"), COMMIT)
        self.assertIn(REMEDY_UNREADABLE, err)
        self.assert_superseded_advice(err, 0)
        self.reset_calls()
        self.set_state(immutable="true", status="200")
        self.inputs["force"] = "true"
        code, _out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 1, err)
        self.assertIn(VERIFY_BY_DISPATCH, err)
        self.assert_superseded_advice(err)
        self.reset_calls()
        self.inputs["force"] = "false"
        code, out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 0, err)
        self.assertIn("kept its assets", out)
        self.assert_superseded_advice(out + err, 0)
        calls = self.calls()
        self.assert_no_mutation(calls)
        assert_readback_ran(self, calls, out)

    def test_force_against_a_published_release_never_moves_its_tag(self):
        # The damaging case, a tag at another commit and force set.
        self.published(remote_tag=OTHER_COMMIT, force="true")
        code, _out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 1, err)
        self.assertIn("this workflow never republishes a published release", err)
        self.assert_superseded_advice(err)
        self.assert_no_mutation(self.calls())

    def test_force_is_refused_for_an_undated_published_release_too(self):
        self.carried["RELEASE_DATED"] = "0"
        self.carried["RELEASE_DATE"] = ""
        self.published(remote_tag=OTHER_COMMIT, force="true")
        code, _out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 1, err)
        self.assertIn("this workflow never republishes a published release", err)
        self.assert_superseded_advice(err)
        self.assert_no_mutation(self.calls())

    def test_rerun_without_force_verifies_and_keeps_the_assets(self):
        # Regression guard for the verification branch, on both events,
        # each of which must also run the readback.
        for event in RERUN_EVENTS:
            with self.subTest(event):
                self.reset_calls()
                self.runner["GITHUB_EVENT_NAME"] = event
                self.published()
                code, out, err = self.run_step(PUBLISH)
                self.assertEqual(code, 0, err)
                self.assertIn("kept its assets", out)
                self.assertNotIn("Refusing the force input", err)
                self.assert_superseded_advice(out + err, 0)
                calls = self.calls()
                self.assert_no_mutation(calls)
                assert_readback_ran(self, calls, out)

    def test_missing_asset_names_a_corrective_new_version_not_the_force_input(self):
        self.published()
        self.set_state(missing="cleanlanguage.zip.sha256")
        code, out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 1, err)
        self.assertIn("is missing the asset cleanlanguage.zip.sha256", err)
        self.assertIn("cannot be completed in place; cut a corrective new version", err)
        self.assert_superseded_advice(err)
        self.assertNotIn("force", err)
        self.assertNotIn("kept its assets", out)
        self.assert_no_mutation(self.calls())

    def test_a_long_asset_list_never_reads_a_present_asset_as_missing(self):
        # grep -q exits on its first match, so a printf
        # pipe into it took SIGPIPE (141) on a long asset list, and pipefail
        # then reported a present asset as missing. Here the 7 required
        # assets come first and 1000 long names follow them.
        self.published()
        self.set_state(extra="1000")
        code, out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 0, err)
        self.assertNotIn("is missing the asset", err)
        self.assertIn("kept its assets", out)
        self.assert_superseded_advice(out + err, 0)
        calls = self.calls()
        self.assert_no_mutation(calls)
        assert_readback_ran(self, calls, out)

    def test_a_long_asset_list_still_names_a_missing_asset(self):
        # The membership check still refuses an absent
        # asset when the list is long.
        self.published()
        self.set_state(extra="1000", missing="cleanlanguage-1.0.15.zip.sha256")
        code, out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 1, err)
        self.assertIn("is missing the asset cleanlanguage-1.0.15.zip.sha256", err)
        self.assert_superseded_advice(err)
        self.assertNotIn("kept its assets", out)
        self.assert_no_mutation(self.calls())

    def test_checksum_mismatch_names_a_corrective_new_version_not_the_force_input(self):
        # For each of the 2 skill zips, each checked by its own line; the
        # plugin zip has a case of its own below.
        for zip_name in ("cleanlanguage.zip", "cleanlanguage-1.0.15.zip"):
            with self.subTest(zip_name):
                self.reset_calls()
                self.published()
                self.set_state(corrupt=zip_name)
                code, out, err = self.run_step(PUBLISH)
                self.assertEqual(code, 1, err)
                self.assertIn("Published " + zip_name + " (", err)
                self.assertIn("does not match its published checksum", err)
                self.assertIn("fails verification against its own published checksums", err)
                self.assertIn("cut a corrective new version", err)
                self.assert_superseded_advice(err)
                self.assertNotIn("force", err)
                self.assertNotIn("kept its assets", out)
                self.assert_no_mutation(self.calls())

    def test_differing_zips_name_a_corrective_new_version_not_the_force_input(self):
        # Each zip matches its own published manifest, but the 2 differ.
        for zip_name in ("cleanlanguage.zip", "cleanlanguage-1.0.15.zip"):
            with self.subTest(zip_name):
                self.reset_calls()
                self.published()
                self.set_state(differ=zip_name)
                code, out, err = self.run_step(PUBLISH)
                self.assertEqual(code, 1, err)
                self.assertNotIn("does not match its published checksum", err)
                self.assertIn("The published stable and version-named zips of v1.0.15 differ.", err)
                self.assertIn("This workflow never republishes a published release; cut a corrective new version", err)
                self.assert_superseded_advice(err)
                self.assertNotIn("force", err)
                self.assertNotIn("kept its assets", out)
                self.assert_no_mutation(self.calls())

    def test_missing_plugin_asset_or_sums_is_named(self):
        # Each of the 3 assets the plugin release adds is required on a re-run.
        for asset in ("cleanlanguage-plugin-1.0.15.zip", "cleanlanguage-plugin-1.0.15.zip.sha256", "SHA256SUMS"):
            with self.subTest(asset):
                self.reset_calls()
                self.published()
                self.set_state(missing=asset)
                code, out, err = self.run_step(PUBLISH)
                self.assertEqual(code, 1, err)
                self.assertIn("is missing the asset " + asset + ".", err)
                self.assertIn("cannot be completed in place; cut a corrective new version", err)
                self.assertNotIn("kept its assets", out)
                self.assert_no_mutation(self.calls())

    def test_plugin_checksum_mismatch_is_refused(self):
        self.published()
        self.set_state(corrupt="cleanlanguage-plugin-1.0.15.zip")
        code, out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 1, err)
        self.assertIn("Published cleanlanguage-plugin-1.0.15.zip (", err)
        self.assertIn("does not match its published checksum", err)
        self.assertIn("fails verification against its own published checksums", err)
        self.assertNotIn("kept its assets", out)
        self.assert_no_mutation(self.calls())

    def test_sums_that_disagree_with_the_manifests_are_refused(self):
        # Each manifest is valid, but SHA256SUMS lists them in the other
        # order, or lists the stable zip in place of the versioned one.
        for sums in ("swapped", "stable"):
            with self.subTest(sums):
                self.reset_calls()
                self.published()
                self.set_state(sums=sums)
                code, out, err = self.run_step(PUBLISH)
                self.assertEqual(code, 1, err)
                self.assertNotIn("does not match its published checksum", err)
                self.assertIn("The published SHA256SUMS of v1.0.15 is not exactly the published checksums of the "
                              "version-named skill zip and the plugin zip.", err)
                self.assertIn("cut a corrective new version", err)
                self.assert_superseded_advice(err)
                self.assertNotIn("kept its assets", out)
                self.assert_no_mutation(self.calls())

    def test_canonical_manifests_and_sums_are_accepted(self):
        # The bytes sha256sum writes: each manifest 1 line ended by LF, and
        # SHA256SUMS the manifests of the version-named skill zip and of the
        # plugin zip joined.
        self.published()
        code, out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 0, err)
        self.assertNotIn("Manifest ", err)
        self.assertIn("kept its assets", out)
        self.assert_no_mutation(self.calls())

    def test_manifests_not_in_sha256sum_bytes_are_refused(self):
        # mapfile accepts a last line with no LF, so a manifest is held to the
        # exact bytes sha256sum writes; SHA256SUMS, compared with the
        # manifests of the version-named skill zip and of the plugin zip
        # joined, is then 2 LF-ended lines.
        skill, plugin = "cleanlanguage-1.0.15.zip", "cleanlanguage-plugin-1.0.15.zip"
        no_lf = "Manifest {}.sha256 does not end with the 1 LF sha256sum writes."
        cases = (
            ("skill-nolf", no_lf.format(skill)),
            ("plugin-nolf", no_lf.format(plugin)),
            ("both-nolf", no_lf.format(skill)),
            ("crlf", f"Manifest {skill}.sha256 is not exactly '<digest>  {skill}'."),
            ("third", "The published SHA256SUMS of v1.0.15 is not exactly the published checksums of the "
                      "version-named skill zip and the plugin zip."),
        )
        for shape, message in cases:
            with self.subTest(shape):
                self.reset_calls()
                self.published()
                self.set_state(shape=shape)
                code, out, err = self.run_step(PUBLISH)
                self.assertEqual(code, 1, err)
                self.assertIn(message, err)
                self.assertIn("cut a corrective new version", err)
                self.assert_superseded_advice(err)
                self.assertNotIn("kept its assets", out)
                self.assert_no_mutation(self.calls())

    def test_moved_tag_of_a_published_release_offers_no_force_remedy(self):
        # The test also keeps the former check that FORCE reaches the script
        # only through the declared input: without it the run is refused.
        self.published(remote_tag=OTHER_COMMIT)
        code, _out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 1, err)
        self.assertIn("This workflow never republishes a published release, with or without the force input.", err)
        # A release whose create call failed after GitHub published
        # it is probably correct, so the refusal names the verifying dispatch
        # first, and a corrective new version only if that verification fails.
        self.assertIn(VERIFY_BY_DISPATCH, err)
        self.assertIn(NEVER_AT_OLDER_TAG, err)
        self.assert_superseded_advice(err)
        self.assertNotIn("with or without the force input; cut a corrective new version", err)
        self.assertNotIn("to overwrite", err)
        self.assertNotIn("Refusing the force input", err)
        self.assert_no_mutation(self.calls())

    def test_a_published_release_whose_tag_is_gone_names_a_corrective_new_version(self):
        # With the tag gone from origin, no dispatch can select
        # it as the run ref, so neither refusal names the verifying dispatch;
        # each names a corrective new version and changes nothing.
        for force in ("false", "true"):
            with self.subTest(force=force):
                self.reset_calls()
                self.published(remote_tag="", force=force)
                code, out, err = self.run_step(PUBLISH)
                self.assertEqual(code, 1, err)
                self.assertIn(TAG_GONE, err)
                self.assertNotIn("dispatch this workflow again", err)
                self.assert_superseded_advice(err)
                self.assertNotIn("kept its assets", out)
                self.assert_no_mutation(self.calls())

    def test_a_dropped_note_leaves_the_refusal_without_it(self):
        # A deliberate flip. With 1 print of the note replaced by
        # the no-op :, the refusal it followed no longer carries the note, so
        # the behavioural pins above fail without the change. The publish
        # step prints the note after, in order from 0: the not-immutable
        # remedy, the day-mismatch remedy, the tag-gone remedy, the older-tag
        # advice, the missing-asset remedy, the stray flat asset remedy of
        # the re-run, the 3 checksum remedies, the flat zip checksum remedy,
        # the SHA256SUMS remedy, the differing-zips remedy, the stray flat
        # asset remedy of the first publication, the first-publication asset
        # remedy and its differing-zips remedy; site 2 and site 6 are
        # dropped here.
        script = step_script(PUBLISH)
        self.assertEqual(script.count(SUPERSEDED_ECHO), 15)
        self.published(remote_tag="")
        code, _out, err = self.run_step(PUBLISH, replace_nth(script, SUPERSEDED_ECHO, 2, ":"))
        self.assertEqual(code, 1, err)
        self.assertIn(TAG_GONE, err)
        self.assert_superseded_advice(err, 0)
        self.reset_calls()
        self.published()
        self.set_state(corrupt="cleanlanguage.zip")
        code, _out, err = self.run_step(PUBLISH, replace_nth(script, SUPERSEDED_ECHO, 6, ":"))
        self.assertEqual(code, 1, err)
        self.assertIn("fails verification against its own published checksums", err)
        self.assert_superseded_advice(err, 0)

    def test_every_remedy_names_a_corrective_new_version(self):
        # The remedy lines, found by their wording (an echo line that
        # carries corrective or new version), all read corrective new version,
        # and no echo line carries a retired wording. The count is reconciled
        # against the workflow, so the probe cannot pass empty. Residual: a
        # remedy phrased without either word is neither counted nor checked.
        echoes = [line for line in WORKFLOW_TEXT.splitlines() if "echo " in line]
        remedies = [line for line in echoes if "corrective" in line or "new version" in line]
        # The 2 tag-gone lines print TAG_GONE_ADVICE from
        # the job env, so this count excludes them; the job env values are
        # pinned by test_the_older_tag_advice_and_the_tag_gone_text_each_have_one_source.
        self.assertEqual(len(remedies), 16, remedies)
        for value in (job_env()["OLDER_TAG_ADVICE"], job_env()["TAG_GONE_ADVICE"],
                      job_env()["SUPERSEDED_RELEASE_ADVICE"]):
            self.assertIn("corrective new version", value)
            self.assertNotRegex(value, r"(?<!corrective )new version")
        for line in echoes:
            with self.subTest(line.strip()):
                self.assertNotRegex(line, r"(?<!corrective )new version")
                self.assertNotIn("corrective version", line)
                self.assertNotIn("re-run without", line)

    def test_no_test_name_carries_the_retired_wording(self):
        # A search for the retired wording finds no test name.
        names = [name for value in list(globals().values())
                 if isinstance(value, type) and issubclass(value, unittest.TestCase)
                 for name in vars(value) if name.startswith("test_")]
        self.assertGreater(len(names), 50, names)
        self.assertEqual([name for name in names if "corrective_version" in name], [])

    def test_force_still_moves_the_tag_of_an_unpublished_release(self):
        # The useful path survives, and its run reads back.
        self.inputs["force"] = "true"
        self.set_state(status="404", remote_tag=OTHER_COMMIT)
        code, out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 0, err)
        calls = self.calls()
        move = self.index_of(calls, lambda c: is_tag(c) and c[1][:2] == ["tag", "-f"])
        push = self.index_of(calls, lambda c: is_push(c) and "--force" in c[1])
        create = self.index_of(calls, is_create)
        self.assertLess(move, push)
        self.assertLess(push, create)
        self.assertLess(create, self.index_of(calls, is_field_read("immutable")))
        self.assertEqual([row_of_call(c) for c in calls if is_mutation(c)], ["tag-force", "push-force", "create"], calls)
        self.assertIn("First-publication readback", out)

    def test_moved_tag_of_an_unpublished_release_needs_the_force_input(self):
        self.set_state(status="404", remote_tag=OTHER_COMMIT)
        code, _out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 1, err)
        self.assertIn("refusing to move it without the force input", err)
        self.assert_superseded_advice(err, 0)
        self.assert_no_mutation(self.calls())

    def test_tag_push_of_a_new_release_creates_it(self):
        self.runner["GITHUB_EVENT_NAME"] = "push"
        self.set_state(status="404", remote_tag=COMMIT)
        code, out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 0, err)
        calls = self.calls()
        self.assertTrue(any(is_create(c) for c in calls), calls)
        self.assertEqual([row_of_call(c) for c in calls if is_mutation(c)], ["create"], calls)
        self.assertIn("First-publication readback", out)

    # The tag-push runs of an unpublished release whose tag on origin is not
    # the built commit: dated and undated, with the tag at another commit and
    # with no tag, each with the value the refusal names for that tag.
    TAG_PUSH_MISMATCHES = tuple((dated, remote_tag, shown) for dated in (True, False)
                                for remote_tag, shown in ((OTHER_COMMIT, OTHER_COMMIT), ("", "nothing")))

    def tag_push_mismatch(self, dated, remote_tag):
        self.reset_calls()
        self.runner["GITHUB_EVENT_NAME"] = "push"
        self.carried["RELEASE_DATED"] = "1" if dated else "0"
        self.carried["RELEASE_DATE"] = "2026-11-15" if dated else ""
        self.set_state(status="404", remote_tag=remote_tag, local_tag=None, gh_writes=None, unmodelled=None)

    def test_tag_push_of_an_unpublished_release_refuses_mismatched_bytes(self):
        # A tag-triggered run publishes only the commit that its tag names on
        # origin. With the tag at another commit or gone when the step reads
        # it, the run refuses before any tag operation or create call, on a
        # dated release (past the early window check) and an undated one.
        for dated, remote_tag, shown in self.TAG_PUSH_MISMATCHES:
            with self.subTest(dated=dated, remote_tag=shown):
                self.tag_push_mismatch(dated, remote_tag)
                code, out, err = self.run_step(PUBLISH)
                self.assertEqual(code, 1, err)
                self.assertIn("Tag v1.0.15 resolves to " + shown + " on origin, not the built commit "
                              + COMMIT, err)
                self.assertIn("refusing to publish mismatched bytes", err)
                self.assertNotIn("Refusing to publish v1.0.15", err)
                # No release is published, so no text names a corrective
                # version: neither the superseded-release advice nor any line
                # holding the word corrective or the words new version.
                self.assert_superseded_advice(out + err, 0)
                for marker in ("corrective", "new version"):
                    self.assertNotIn(marker, (out + err).lower())
                calls = self.calls()
                # The fakes' tag and write state is the state this case set,
                # whatever the call log shows. It is compared with that state
                # as written here, before assert_no_mutation compares it with
                # the copy run_step took, so a hidden change fails here naming
                # the expected state, and so does a reading of the state that
                # drops 1 of its files, which the comparison of 2 readings by
                # the same function cannot see.
                self.assertEqual(self.fake_write_state(),
                                 {"local_tag": None, "remote_tag": remote_tag, "gh_writes": None, "unmodelled": None},
                                 calls)
                self.assert_no_mutation(calls)
                self.assertEqual(len([c for c in calls if is_lookup(c)]), 1, calls)
                # Only the early window check reads the clock; the binding
                # check before the create call is never reached.
                self.assertEqual(len([c for c in calls if is_date(c)]), 1 if dated else 0, calls)
                self.assertFalse(any(is_field_read("immutable")(c) for c in calls), calls)

    def test_without_its_tag_check_a_tag_push_publishes_mismatched_bytes(self):
        # The witness for the case above: with the tag check of the push
        # branch replaced by the no-op :, each of the 4 runs of that case
        # exits 0 and creates the release, which shows that the case above
        # fails whenever the check is dropped. The check is found by its
        # refusal line, which must occur on exactly 1 line, and each of its
        # 4 lines, stripped of indentation, must equal TAG_PUSH_CHECK, so a
        # changed check fails this test rather than letting it pass on a
        # script it no longer changes.
        lines = step_script(PUBLISH).splitlines(keepends=True)
        hits = [i for i, line in enumerate(lines) if "refusing to publish mismatched bytes" in line]
        self.assertEqual(len(hits), 1, hits)
        start = hits[0] - 1
        block = [line.strip() for line in lines[start:start + 4]]
        self.assertEqual(block, list(TAG_PUSH_CHECK), block)
        mutant = "".join(lines[:start]) + ":\n" + "".join(lines[start + 4:])
        for dated, remote_tag, shown in self.TAG_PUSH_MISMATCHES:
            with self.subTest(dated=dated, remote_tag=shown):
                self.tag_push_mismatch(dated, remote_tag)
                code, _out, err = self.run_step(PUBLISH, mutant)
                self.assertEqual(code, 0, err)
                self.assertNotIn("mismatched bytes", err)
                calls = self.calls()
                self.assertEqual(len([c for c in calls if is_create(c)]), 1, calls)
                writes = [json.loads(line)[:3] for line in (self.fake_write_state()["gh_writes"] or "").splitlines()]
                self.assertEqual(writes, [["release", "create", "v1.0.15"]], calls)

    def test_a_tag_written_in_the_background_after_the_step_exits_is_seen(self):
        # A step run waits for every process that still holds the pipe it
        # inherited from the step, so a tag that such a background process
        # writes after the step has exited is in the call log and the state
        # that assert_no_mutation reads. A process that closes the
        # descriptors it inherited is not waited for (see run_step).
        self.tag_push_mismatch(True, OTHER_COMMIT)
        script = "( sleep 1; " + VCS + " tag v1.0.15 " + COMMIT + " ) >/dev/null 2>&1 &\nexit 1\n"
        code, _out, err = self.run_step(PUBLISH, script)
        self.assertEqual(code, 1, err)
        self.assertEqual(self.fake_write_state()["local_tag"], COMMIT)
        self.assertEqual(len([c for c in self.calls() if is_tag(c)]), 1, self.calls())
        with self.assertRaises(AssertionError):
            self.assert_no_mutation(self.calls())

    def test_a_byte_written_to_the_pipe_does_not_end_the_wait(self):
        # A background process that writes to the pipe it inherited makes
        # the pipe readable while it still holds it. The step run reads the
        # pipe until its end of file, so a tag that such a process writes
        # 1 s later is still in the call log and the state that
        # assert_no_mutation reads. The bytes are written by a Python child
        # of that process, which inherits no descriptor that bash keeps for
        # itself, so the pipe is the only one from 3 up that it can write;
        # it counts the descriptors it wrote to, and exactly 1 shows that
        # the byte reached the pipe.
        self.tag_push_mismatch(True, OTHER_COMMIT)
        writer = ("import os\n"
                  "count = 0\n"
                  "for fd in range(3, 255):\n"
                  "    try:\n"
                  "        os.write(fd, b\"x\")\n"
                  "        count += 1\n"
                  "    except OSError:\n"
                  "        pass\n"
                  "with open(os.path.join(os.environ[\"FAKE_STATE\"], \"pipe_writes\"), \"w\") as handle:\n"
                  "    handle.write(str(count))\n")
        script = ("( \"" + sys.executable + "\" -I -c '" + writer + "'; sleep 1; "
                  + VCS + " tag v1.0.15 " + COMMIT + " ) >/dev/null 2>&1 &\nexit 1\n")
        code, _out, err = self.run_step(PUBLISH, script)
        self.assertEqual(code, 1, err)
        self.assertEqual(self.fake_write_state()["local_tag"], COMMIT)
        self.assertEqual(len([c for c in self.calls() if is_tag(c)]), 1, self.calls())
        with self.assertRaises(AssertionError):
            self.assert_no_mutation(self.calls())
        self.assertEqual((self.state / "pipe_writes").read_text(encoding="utf-8"), "1")

    # The ends of the step scripts of test_a_call_off_the_table_fails_the_run,
    # each after the call: exit 0, exit 1 as the refusals of the workflow do,
    # or no further command, so that bash -e exits with the exit code of the
    # call itself.
    OFF_TABLE_STEP_ENDS = (
        ("exit 0", " || true\nexit 0\n"),
        ("exit 1", " || true\nexit 1\n"),
        ("the exit code of the call", "\n"),
    )

    def test_a_call_off_the_table_fails_the_run(self):
        # Each call of OFF_TABLE_CALLS matches no row of CALL_FORMS. A step
        # that makes it fails its run, whatever the step's exit code: 0 or 1
        # after the call, or the exit code of the call itself. Run again with
        # the opt-out, a step that ends with the exit code of the call exits
        # 97 with no output and only the message of the fake on its error
        # output, so the fake refused the call with exit 97 and gave no
        # answer; it recorded the call in unmodelled and changed nothing
        # else; the predicates read the call as no row and as a change; and
        # assert_no_mutation fails on the state of the fakes alone, given an
        # empty call log.
        for label, program, args in OFF_TABLE_CALLS:
            call = shlex.join([program, *args])
            recorded = json.dumps([program, args]) + "\n"
            for ends, end in self.OFF_TABLE_STEP_ENDS:
                with self.subTest(label, step_ends_with=ends):
                    self.tag_push_mismatch(True, OTHER_COMMIT)
                    self.set_state(local_tag=COMMIT)
                    with self.assertRaises(self.failureException) as raised:
                        self.run_step(PUBLISH, call + end)
                    self.assertEqual(str(raised.exception),
                                     f"step {PUBLISH!r} made a call off the table CALL_FORMS: {recorded}")
            with self.subTest(label, step_ends_with="the exit code of the call, opted out"):
                self.tag_push_mismatch(True, OTHER_COMMIT)
                self.set_state(local_tag=COMMIT)
                result = self.run_step(
                    PUBLISH, call + "\n",
                    off_table="the case makes this call on purpose, to show that the fake refuses and records it")
                refusal = "fake " + program + ": call off the table CALL_FORMS: " + json.dumps(args) + "\n"
                self.assertEqual(result, (97, "", refusal))
                self.assertEqual(self.fake_write_state(),
                                 {"local_tag": COMMIT, "remote_tag": OTHER_COMMIT, "gh_writes": None,
                                  "unmodelled": recorded})
                self.assertEqual((row_of_call([program, args]), is_mutation([program, args])), (None, True))
                with self.assertRaises(AssertionError):
                    self.assert_no_mutation([])

    def test_each_change_alone_fails_the_no_change_assertion(self):
        # For each row of CALL_FORMS whose kind is a change, and for a call
        # off the table, a step makes that 1 call from a state in which it
        # changes exactly 1 file of FAKE_WRITE_STATE: a tag moves the local
        # tag, a push moves the tag on origin to the local tag, a creation is
        # appended to gh_writes, which already holds the record of the same
        # creation, and the call off the table is appended to unmodelled,
        # which already holds the record of the same call. Run without the
        # opt-out, the call off the table fails its run. Each run must leave
        # the other 3 files as they were and that file as stated, a record
        # appended once more, and assert_no_mutation must fail when given an
        # empty call log, so on that file alone. So a no-change assertion
        # that leaves out any of the 4 files, or a fake that writes its
        # record over the file in place of appending it, so that a repeated
        # change leaves the file as it was, fails here.
        changes = [(name, program, row_call(template), kind)
                   for name, program, template, kind in CALL_FORMS if kind != "read"]
        changes.append(("a release deletion, off the table", "gh", ["release", "delete", "v1.0.15", "--yes"], "off"))
        files = {"tag": "local_tag", "push": "remote_tag", "create": "gh_writes", "off": "unmodelled"}
        self.assertEqual(sorted(files.values()), sorted(FAKE_WRITE_STATE))
        self.assertEqual(sorted(kind for _name, _program, _args, kind in changes),
                         ["create", "create", "off", "push", "push", "tag", "tag"])
        reason = "the case makes this call on purpose, to show that the fake appends its record"
        for name, program, args, kind in changes:
            record = json.dumps(args if kind == "create" else [program, args]) + "\n"
            script = shlex.join([program, *args]) + "\n"
            with self.subTest(row=name):
                self.tag_push_mismatch(True, OTHER_COMMIT)
                self.set_state(local_tag=OTHER_COMMIT if kind == "tag" else COMMIT,
                               gh_writes=record if kind == "create" else None,
                               unmodelled=record if kind == "off" else None)
                expected = self.fake_write_state()
                expected[files[kind]] = COMMIT if kind in ("tag", "push") else record + record
                if kind == "off":
                    with self.assertRaises(self.failureException) as raised:
                        self.run_step(PUBLISH, script)
                    self.assertEqual(str(raised.exception),
                                     f"step {PUBLISH!r} made a call off the table CALL_FORMS: {record + record}")
                    self.set_state(unmodelled=record)
                code, _out, err = self.run_step(PUBLISH, script, off_table=reason if kind == "off" else None)
                self.assertEqual(code, 97 if kind == "off" else 0, err)
                self.assertEqual(self.fake_write_state(), expected, self.calls())
                with self.assertRaises(AssertionError):
                    self.assert_no_mutation([])

    def test_every_gh_call_of_the_publish_step_reaches_the_fake_gh(self):
        # The pin counts the text gh api, the text gh release and the word gh
        # in the publish step, so a gh call added in those forms fails it. A
        # call that bash runs as gh but that is written otherwise, such as g\h
        # or "g"h, escapes the pin; the runs below catch it on the paths they
        # take. Each renames every gh word of the step gh-text, a copy of the
        # fake gh, which matches its calls as gh, so each call written as the
        # word gh reaches the fake by that name, and a call that bash still
        # runs as gh reaches it as gh and fails here. This holds on the 3
        # paths these runs take (a re-run, a first publication, and the
        # refusal of a tag push at another commit), not on a path none of
        # them reaches.
        script = step_script(PUBLISH)
        self.assertEqual((script.count("gh api "), script.count("gh release "), len(re.findall(r"\bgh\b", script))),
                         (3, 5, 8))
        self.write_exec(self.bin / "gh-text", FAKE_GH)
        renamed = re.sub(r"\bgh\b", "gh-text", script)
        for path in ("200", "404", "push"):
            with self.subTest(renamed=path):
                if path == "push":
                    self.tag_push_mismatch(True, OTHER_COMMIT)
                else:
                    self.reset_calls()
                    self.set_state(status=path, remote_tag=COMMIT, local_tag=None, gh_writes=None)
                code, _out, err = self.run_step(PUBLISH, renamed)
                self.assertEqual(code, 1 if path == "push" else 0, err)
                if path == "push":
                    self.assertIn("refusing to publish mismatched bytes", err)
                names = [call[0] for call in self.calls()]
                self.assertIn("gh-text", names, self.calls())
                self.assertNotIn("gh", names, self.calls())

    def test_unknown_release_status_fails_closed_before_any_mutation(self):
        for force in ("false", "true"):
            with self.subTest(force=force):
                self.reset_calls()
                self.inputs["force"] = force
                self.set_state(status="500", remote_tag=OTHER_COMMIT)
                code, _out, err = self.run_step(PUBLISH)
                self.assertEqual(code, 1, err)
                self.assertIn("Could not determine whether v1.0.15 is already published (HTTP 500)", err)
                self.assertIn("Refusing to proceed rather than act on a release whose state is unknown.", err)
                self.assertNotIn("overwriting", err)
                self.assert_superseded_advice(err, 0)
                self.assert_no_mutation(self.calls())

    def test_no_text_or_path_offers_a_republish(self):
        """Structural: problems_republish holds on the real workflow, the
        force input describes only a tag move, and the extractor docstring no
        longer describes a re-upload. Residual: the wording checks are a list
        of known strings; the behavioural cases above are the guard that does
        not depend on wording."""
        self.assertEqual(problems_republish(WF), [])
        description = WF.data.get("on", WF.data.get(True))["workflow_dispatch"]["inputs"]["force"]["description"]
        self.assertTrue(description.startswith("Move the tag of a release that is not yet published"), description)
        # A statement about this workflow, not a claim that
        # every published release is immutable, which an older workflow can
        # make false.
        self.assertIn("This workflow never republishes a published release, so this input never overwrites"
                      " one.", description)
        self.assertNotIn("A published release is immutable", description)
        self.assertNotIn("byte for byte", description)
        # For a published release the description names the
        # verifying dispatch first, and a corrective new version only if that
        # verification fails or the tag is gone.
        self.assertNotIn("the remedy for a published release is a corrective new version", description)
        # The description ends with the shared advice, then 1 sentence
        # naming the 2 remaining cases (so no condition is stated twice),
        # then the superseded-release advice; the endswith assertion below
        # checks all 3, in that order.
        # The sentence after the advice (last): the advice names 2
        # remedies, so this sentence names its own remedy rather than
        # pointing back at one.
        last = ("A corrective new version is also the remedy if the dispatch at the tag fails its"
                " verification, or if the tag is no longer on origin.")
        # The shared superseded-release note closes the description.
        self.assertTrue(description.endswith(OLDER_TAG_ADVICE + " " + last + " " + SUPERSEDED_RELEASE_ADVICE), description)
        self.assertEqual(description.count(SUPERSEDED_RELEASE_ADVICE), 1, description)
        self.assertNotIn("The same remedy", description)
        sentences = [s for s in re.split(r"(?<=[.;])\s+", description) if s]
        self.assertEqual(len(sentences), len(set(sentences)), sentences)
        self.assertNotIn("only if that verification fails", description)
        self.assertLess(description.index("To verify a release that is already published"),
                        description.index("corrective new version"))
        # A run that failed before it published is finished by a
        # re-run or a fresh dispatch from main, and the tag as the run ref is
        # named only to verify a release that is already published. A run
        # can fail after its tag push (the binding window check, or the
        # create call), so the tag may already be on origin; once main has
        # moved, an unforced dispatch from main refuses to move it, and the
        # description names this input for that case. The behavioural
        # pair is test_force_still_moves_the_tag_of_an_unpublished_release
        # and test_moved_tag_of_an_unpublished_release_needs_the_force_input.
        # Re-run advice: a re-run executes the workflow at the run commit,
        # so the advice is limited to a commit carrying the publish step,
        # consistent with the ban on repeating the runs of an older tag.
        self.assertIn("To finish a run that failed before it published, re-run it only if its commit carries"
                      " the step " + PUBLISH + ", and otherwise dispatch this workflow again from main with the"
                      " same tag.", description)
        self.assertNotIn("re-run it or dispatch", description)
        self.assertIn("or repeat any of its runs", description)
        # The subject of the remedy is the release, not a command.
        self.assertNotIn("If it fails", description)
        self.assertIn("If that tag is already on origin at another commit, for example because the failed"
                      " run pushed it and main has moved since, check this input on that dispatch from"
                      " main.", description)
        # The verifying dispatch is named only for a tag whose
        # workflow has the publish step, and a dispatch at any other tag is
        # forbidden, since an older workflow can republish.
        self.assertIn("To verify a release that is already published, first check that"
                      " .github/workflows/release-skill.yml at the tag has the step " + PUBLISH + "; if it"
                      " does, dispatch this workflow again with this input unchecked and the tag itself"
                      " selected as the run ref, not main", description)
        # The description carries the shared advice verbatim.
        self.assertIn(OLDER_TAG_ADVICE, description)
        # The description covers every era of tag, so it names
        # no asset file and no fixed path inside the zip.
        self.assertNotIn("cleanlanguage.zip", description)
        self.assertNotIn("clean-language", description)
        self.assertNotIn("unzip -p cleanlanguage.zip SKILL.md", description)
        # gh release view names the field isImmutable; immutable is the REST field.
        self.assertNotIn("--json immutable", WORKFLOW_TEXT)
        self.assertNotIn("failed before it published, dispatch this workflow again with the tag", description)
        extractor = EXTRACTOR.read_text(encoding="utf-8")
        for stale in ("release upload", "force dispatch", "--clobber"):
            with self.subTest(stale):
                self.assertNotIn(stale, extractor)

    def test_every_dispatch_at_the_tag_is_conditional_outside_the_readback(self):
        # Every echo line naming a dispatch at the tag as the run
        # ref either sits in confirm_published_release, which runs only at the
        # tag commit and so under this workflow, or names the publish step the
        # tag must carry and is followed by the line forbidding a dispatch at an
        # older tag. The count is reconciled, so the probe cannot pass empty.
        lines = WORKFLOW_TEXT.splitlines()
        start = lines.index("          confirm_published_release() { # label")
        end = lines.index("          }", start)
        at_tag = [i for i, line in enumerate(lines)
                  if "echo " in line and "selected as the run ref, not main" in line]
        self.assertEqual(len(at_tag), 4, at_tag)
        inside = [i for i in at_tag if start < i < end]
        self.assertEqual(len(inside), 2, inside)
        for i in at_tag:
            if i in inside:
                continue
            with self.subTest(line=i + 1):
                self.assertIn("has the step " + PUBLISH + ". If it does, dispatch", lines[i])
                self.assertEqual(lines[i + 1].strip(), OLDER_TAG_ECHO)

    def test_the_older_tag_advice_and_the_tag_gone_text_each_have_one_source(self):
        # The job env declares each text once and each step
        # prints it through 1 line; the description repeats the advice
        # verbatim. The advice names no command, file or path, and no
        # sentence repeats.
        self.assertEqual(job_env()["OLDER_TAG_ADVICE"], OLDER_TAG_ADVICE)
        self.assertEqual(job_env()["TAG_GONE_ADVICE"], TAG_GONE_ADVICE)
        self.assertEqual(TAG_GONE, TAG_GONE_ADVICE.replace("<tag>", "v1.0.15"))
        for name in (DETERMINE, PUBLISH):
            with self.subTest(name):
                stripped = [l.strip() for l in step_script(name).splitlines()]
                self.assertEqual(stripped.count(OLDER_TAG_ECHO), 1)
                self.assertEqual(stripped.count(TAG_GONE_ECHO), 1)
                self.assertNotIn("older workflow", step_script(name))
                self.assertNotIn("is no longer on origin", step_script(name))
        self.assertIsNone(ADVICE_NAMES_A_PROCEDURE.search(OLDER_TAG_ADVICE), OLDER_TAG_ADVICE)
        for bad in ("gh release view", "sha256sum -c", "cmp a b", "unzip -p", "x.zip", "y.sha256",
                    "SKILL.md", "release-skill.yml", "a/b", "--json"):
            with self.subTest(probe=bad):
                self.assertIsNotNone(ADVICE_NAMES_A_PROCEDURE.search(bad))
        # Each stated condition, in the 1 source and in the
        # verbatim repeat; the 2 steps print the 1 source (above).
        description = WF.data.get("on", WF.data.get(True))["workflow_dispatch"]["inputs"]["force"]["description"]
        for condition in ADVICE_CONDITIONS:
            with self.subTest(condition=condition):
                self.assertIn(condition, OLDER_TAG_ADVICE)
                self.assertIn(condition, job_env()["OLDER_TAG_ADVICE"])
                self.assertIn(condition, description)
        sentences = [s for s in re.split(r"(?<=[.;])\s+", OLDER_TAG_ADVICE) if s]
        self.assertEqual(len(sentences), len(set(sentences)), sentences)

    def test_the_superseded_release_advice_has_one_source_and_follows_every_remedy(self):
        # The job env declares the note once; each step prints it
        # only through SUPERSEDED_ECHO, after every remedy line and nowhere
        # else; the description ends with it verbatim; it names no command,
        # file or path, makes no immutability claim, carries none of the
        # words the refusal tests forbid, and is 2 sentences.
        self.assertEqual(problems_superseded_advice(WF), [])
        self.assertEqual(job_env()["SUPERSEDED_RELEASE_ADVICE"], SUPERSEDED_RELEASE_ADVICE)
        self.assertEqual(WORKFLOW_TEXT.count(SUPERSEDED_RELEASE_ADVICE), 2)
        self.assertEqual(WORKFLOW_TEXT.count(SUPERSEDED_ECHO), 18)
        for name, (_remedies, prints) in SUPERSEDED_SITES.items():
            with self.subTest(name):
                script = step_script(name)
                self.assertEqual(script.count(SUPERSEDED_ECHO), prints)
                self.assertNotIn(SUPERSEDED_RELEASE_ADVICE, script)
                for phrase in SUPERSEDED_PHRASES:
                    self.assertNotIn(phrase, script)
        self.assertIsNone(ADVICE_NAMES_A_PROCEDURE.search(SUPERSEDED_RELEASE_ADVICE), SUPERSEDED_RELEASE_ADVICE)
        self.assertEqual(immutability_claims(SUPERSEDED_RELEASE_ADVICE), [])
        self.assertIn("corrective new version", SUPERSEDED_RELEASE_ADVICE)
        self.assertNotRegex(SUPERSEDED_RELEASE_ADVICE, r"(?<!corrective )new version")
        for word in ("force", "re-run", "dispatch this workflow", "immutable", "republish", "overwriting"):
            self.assertNotIn(word, SUPERSEDED_RELEASE_ADVICE.lower())
        for dash in (chr(8212), chr(8211)):
            self.assertNotIn(dash, SUPERSEDED_RELEASE_ADVICE)
        description = WF.data.get("on", WF.data.get(True))["workflow_dispatch"]["inputs"]["force"]["description"]
        self.assertTrue(description.endswith(" " + SUPERSEDED_RELEASE_ADVICE), description)
        self.assertEqual(description.count(SUPERSEDED_RELEASE_ADVICE), 1)
        sentences = [s for s in re.split(r"(?<=[.;])\s+", SUPERSEDED_RELEASE_ADVICE) if s]
        self.assertEqual(len(sentences), 2, sentences)

    def test_a_failed_tag_lookup_stops_the_publish_step_with_no_tag_gone_advice(self):
        # A failed lookup is not a tag gone from origin. The
        # mutant that ignores the failure (|| true) reads it as gone, so this
        # test distinguishes the 2.
        self.published()
        self.set_state(ls_remote="FAIL")
        code, _out, err = self.run_step(PUBLISH)
        self.assertNotEqual(code, 0, err)
        self.assertNotIn(TAG_GONE, err)
        self.assertNotIn("dispatch this workflow", err)
        self.assert_superseded_advice(err, 0)
        self.assert_no_mutation(self.calls())
        self.reset_calls()
        code, _out, err = self.run_step(PUBLISH, ignore_lookup_failure(step_script(PUBLISH)))
        self.assertEqual(code, 1, err)
        self.assertIn(TAG_GONE, err)
        self.assert_superseded_advice(err)

    def test_no_printed_text_claims_every_published_release_is_immutable(self):
        # An older workflow can republish, so no printed line,
        # job env value or input description states, unconditionally, that a
        # release or its assets are immutable, or that nothing (or no
        # workflow) can republish one. The allowed lines are the ones whose
        # truth the workflow establishes first (the readback lines after the
        # immutable check) and the conditional re-stamping line. Residual:
        # this is a pattern over known phrasings, including the close
        # variants above, and a claim whose
        # subject is "it", a claim split across sentences, or another
        # wording can still slip past it.
        self.assertEqual(immutability_claims(WORKFLOW_TEXT), [])
        # Each allowed line occurs exactly once in the workflow text. A pin
        # left behind after its line changes fails the assertion above if
        # immutability_claims() reports the new line, and fails here if it
        # does not, as when the new line has its own pin or words a claim in
        # a way the guard misses. This counts lines of the text, not prints:
        # a function that runs more than once prints its line more than
        # once, and a second copy of an allowed line, even an honest one,
        # fails here. The subtest names each entry by its index in the
        # allowed tuple.
        stripped = [line.strip() for line in WORKFLOW_TEXT.splitlines()]
        for index, allowed in enumerate(IMMUTABILITY_CLAIM_ALLOWED):
            with self.subTest(entry=index, allowed=allowed[:60]):
                self.assertEqual(stripped.count(allowed), 1)
        description = WF.data.get("on", WF.data.get(True))["workflow_dispatch"]["inputs"]["force"]["description"]
        for value in list(job_env().values()) + [description]:
            with self.subTest(value=value[:60]):
                self.assertEqual(immutability_claims(value), [])
        anchor = "              published_release_remedy\n"
        mutant = WORKFLOW_TEXT.replace(anchor, anchor + "              " + CLAIM_MUTANT + "\n", 1)
        self.assertNotEqual(mutant, WORKFLOW_TEXT)
        self.assertEqual(len(immutability_claims(mutant)), 1)
        for probe in ("Every published release is immutable.", "The published assets are immutable.",
                      "Nothing can republish it.", "No workflow republishes a release.",
                      "A release cannot be republished.",
                      # Close variants of the claims above.
                      "Every published release is always immutable.",
                      "Releases stay immutable once published.",
                      "No one can republish a published release.",
                      "A published release can" + chr(39) + "t be republished.",
                      "Published releases are permanently immutable.",
                      "A release can not be republished.",
                      "Published assets are never mutable.",
                      "Nobody can republish it.",
                      "A release remains immutable forever.",
                      # 1 probe per alternative the guard lacked or
                      # left unprobed, each caught by that alternative alone.
                      "Releases are, once published, immutable.",
                      "Releases are, once published, always immutable.",
                      "No-one can republish a published release.",
                      "A release can never be republished.",
                      "A release could never be republished.",
                      "A release will never be republished.",
                      "A release will not be republished.",
                      "A release won" + chr(39) + "t be republished.",
                      "A release could not be republished.",
                      "A release couldn" + chr(39) + "t be republished.",
                      "Published assets are not mutable.",
                      "A release cannot ever be republished.",
                      "A release will never again be republished."):
            with self.subTest(probe=probe):
                self.assertNotEqual(immutability_claims(probe), [])

    def test_every_success_path_reads_back(self):
        # 1 readback per remaining success path, dated or not.
        self.assertEqual(READBACK_CALL.findall(step_script(PUBLISH)), READBACK_LABELS)


# The 7 asset names of a release of 1.0.15 with no flat zip, in the order of
# the create call, and the 2 flat names, which that call puts before
# SHA256SUMS.
RELEASE_ASSETS = ["cleanlanguage.zip", "cleanlanguage.zip.sha256", "cleanlanguage-1.0.15.zip",
                  "cleanlanguage-1.0.15.zip.sha256", "cleanlanguage-plugin-1.0.15.zip",
                  "cleanlanguage-plugin-1.0.15.zip.sha256", "SHA256SUMS"]
FLAT_ASSETS = ["cleanlanguage-flat-1.0.15.zip", "cleanlanguage-flat-1.0.15.zip.sha256"]
# 6 states of the 2 flat names in dist/, none of which is both as regular
# files or both absent.
HALF_STAGED = ("the zip alone", "the .sha256 alone", "the zip as a symbolic link", "the .sha256 as a folder",
               "the .sha256 as a symbolic link", "the zip as a dangling symbolic link alone")
FLAT_DIST_REFUSAL = ("dist/ holds cleanlanguage-flat-1.0.15.zip or cleanlanguage-flat-1.0.15.zip.sha256, but not"
                     " both as regular files; the packager writes both or neither.")


class FlatZipTest(WorkflowStepTest):
    """The publish step reads from dist/ alone whether the release has a flat
    zip. With both flat files of the version staged there, a first
    publication uploads and reads back 9 assets, and a re-run requires 9 and
    holds the flat zip to its published .sha256; with neither, each list is
    the 7 names. Each state of HALF_STAGED is refused before the step calls
    git or gh. A published asset with a flat zip name that dist/ does not
    hold for the version fails both readbacks. The fake gh proves the shell
    logic only."""

    def fresh(self, status="404", remote_tag=""):
        """Start the next run from a release that no earlier run of the case
        created, with no flat file in dist/."""
        self.reset_calls()
        shutil.rmtree(self.state / "published", ignore_errors=True)
        self.set_state(status=status, remote_tag=remote_tag, local_tag=None, gh_writes=None, missing=None,
                       corrupt=None, flat=None, immutable="true")
        for path in (self.work / "dist").glob("cleanlanguage-flat-*"):
            if path.is_dir() and not path.is_symlink():
                path.rmdir()
            else:
                path.unlink()

    def half_stage(self, state: str):
        dist = self.work / "dist"
        dist.mkdir(exist_ok=True)
        zip_path, sums_path = (dist / name for name in FLAT_ASSETS)
        if state == "the zip alone":
            zip_path.write_bytes(b"staged zip bytes flat")
        elif state == "the .sha256 alone":
            sums_path.write_bytes(b"0" * 64 + b"  " + FLAT_ASSETS[0].encode("ascii") + b"\n")
        elif state == "the zip as a symbolic link":
            self.stage_flat("1.0.15")
            zip_path.replace(self.root / "elsewhere.zip")
            zip_path.symlink_to(self.root / "elsewhere.zip")
        elif state == "the .sha256 as a folder":
            self.stage_flat("1.0.15")
            sums_path.unlink()
            sums_path.mkdir()
        elif state == "the .sha256 as a symbolic link":
            self.stage_flat("1.0.15")
            sums_path.replace(self.root / "elsewhere.sha256")
            sums_path.symlink_to(self.root / "elsewhere.sha256")
        elif state == "the zip as a dangling symbolic link alone":
            zip_path.symlink_to(self.root / "absent.zip")
        else:
            raise AssertionError(state)

    def uploads(self):
        """The dist/ paths each create call names, in order."""
        return [[arg for arg in call[1] if arg.startswith("dist/")] for call in self.calls() if is_create(call)]

    def download_rows(self):
        return [row_of_call(call) for call in self.calls()
                if call[0] == "gh" and call[1][:2] == ["release", "download"]]

    def assert_nothing_changed(self):
        calls = self.calls()
        self.assertFalse([call for call in calls if is_mutation(call)], calls)
        self.assertEqual(self.fake_write_state(), self.state_before_run, calls)

    def test_first_publication_reads_back_9_assets(self):
        # The create call uploads the 2 flat files after the plugin pair and
        # before SHA256SUMS, the download names them, and the readback
        # counts 9, on each event.
        for event, remote_tag in (("workflow_dispatch", ""), ("push", COMMIT)):
            with self.subTest(event):
                self.runner["GITHUB_EVENT_NAME"] = event
                self.fresh(remote_tag=remote_tag)
                self.assertEqual(self.stage_flat("1.0.15"), FLAT_ASSETS)
                code, out, err = self.run_step(PUBLISH)
                self.assertEqual(code, 0, err)
                self.assertEqual(self.uploads(),
                                 [["dist/" + name for name in RELEASE_ASSETS[:6] + FLAT_ASSETS + RELEASE_ASSETS[6:]]])
                self.assertEqual([row_of_call(call) for call in self.calls() if is_create(call)], ["create-flat"])
                self.assertEqual(self.download_rows(), ["download-flat"])
                self.assertEqual(sorted(os.listdir(self.state / "published")), sorted(RELEASE_ASSETS + FLAT_ASSETS))
                self.assertIn("First-publication asset readback: the 9 published assets of v1.0.15 are byte-equal"
                              " to the staged dist/ files.", out)
                self.assertIn("First-publication readback: release v1.0.15 published_at 2026-11-15T12:00:03Z", out)
                self.assert_superseded_advice(out + err, 0)

    def test_a_release_with_no_flat_zip_due_keeps_7(self):
        # With no flat name in dist/, the first publication uploads and
        # reads back the 7 assets in their order, and a re-run of it
        # downloads and verifies the 7.
        self.fresh()
        code, out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.uploads(), [["dist/" + name for name in RELEASE_ASSETS]])
        self.assertEqual([row_of_call(call) for call in self.calls() if is_create(call)], ["create"])
        self.assertEqual(self.download_rows(), ["download"])
        self.assertEqual(sorted(os.listdir(self.state / "published")), sorted(RELEASE_ASSETS))
        self.assertIn("First-publication asset readback: the 7 published assets of v1.0.15 are byte-equal"
                      " to the staged dist/ files.", out)
        self.reset_calls()
        self.set_state(status="200")
        code, out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.download_rows(), ["download"])
        self.assertIn("kept its assets", out)
        self.assert_nothing_changed()

    def test_a_flat_file_of_another_version_in_dist_is_not_published(self):
        # The 2 flat files of SECOND_VERSION in dist/ are in no list of a
        # release of 1.0.15: the 7 assets are uploaded and read back.
        self.fresh()
        self.stage_flat(SECOND_VERSION)
        code, out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.uploads(), [["dist/" + name for name in RELEASE_ASSETS]])
        self.assertEqual(self.download_rows(), ["download"])
        self.assertEqual(sorted(os.listdir(self.state / "published")), sorted(RELEASE_ASSETS))
        self.assertIn("First-publication asset readback: the 7 published assets of v1.0.15 are byte-equal", out)

    def test_a_flat_file_in_dist_without_its_pair_is_refused_before_any_call(self):
        # Each state of HALF_STAGED stops the step with no call of git or gh
        # and no change, whether the release is published or not.
        for state in HALF_STAGED:
            for status, remote_tag in (("404", ""), ("200", COMMIT)):
                with self.subTest(state=state, status=status):
                    self.fresh(status=status, remote_tag=remote_tag)
                    self.half_stage(state)
                    code, out, err = self.run_step(PUBLISH)
                    self.assertEqual(code, 1, err)
                    self.assertIn(FLAT_DIST_REFUSAL, err)
                    self.assertIn("Refusing to go on with v1.0.15: this step has read or changed no tag and no"
                                  " release.", err)
                    self.assertEqual([call for call in self.calls() if call[0] in TABLE_PROGRAMS], [])
                    self.assertEqual(self.fake_write_state(), self.state_before_run)
                    self.assert_superseded_advice(out + err, 0)

    def test_a_missing_published_flat_asset_is_named(self):
        # With both flat files in dist/, each of them is required on the
        # release: by the first-publication asset readback, and by a re-run.
        for asset in FLAT_ASSETS:
            with self.subTest(asset=asset, path="first publication"):
                self.fresh()
                self.stage_flat("1.0.15")
                self.set_state(missing=asset)
                code, out, err = self.run_step(PUBLISH)
                self.assertEqual(code, 1, err)
                self.assertIn(f"its asset {asset} does not read back as a regular file byte-equal to the "
                              f"staged dist/{asset}", err)
                self.assert_superseded_advice(err)
                self.assertNotIn("First-publication readback", out)
            with self.subTest(asset=asset, path="re-run"):
                self.fresh(status="200", remote_tag=COMMIT)
                self.stage_flat("1.0.15")
                self.set_state(flat=" ".join(name for name in FLAT_ASSETS if name != asset))
                code, out, err = self.run_step(PUBLISH)
                self.assertEqual(code, 1, err)
                self.assertIn("is missing the asset " + asset + ".", err)
                self.assertIn("cannot be completed in place; cut a corrective new version", err)
                self.assert_superseded_advice(err)
                self.assertNotIn("kept its assets", out)
                self.assert_nothing_changed()

    def test_a_stray_published_flat_asset_fails(self):
        # A published asset with a flat zip name that dist/ does not hold
        # for the version fails the first-publication asset readback and the
        # re-run: with no flat file in dist/, and, with both in dist/, a
        # flat zip of another version.
        cases = (
            ("no flat file in dist/, the zip published", False, FLAT_ASSETS[0]),
            ("no flat file in dist/, the .sha256 published", False, FLAT_ASSETS[1]),
            ("both in dist/, a flat zip of another version published", True,
             f"cleanlanguage-flat-{SECOND_VERSION}.zip"),
        )
        for label, staged, stray in cases:
            for status, remote_tag in (("404", ""), ("200", COMMIT)):
                with self.subTest(label, status=status):
                    self.fresh(status=status, remote_tag=remote_tag)
                    self.set_state(flat=" ".join([stray] + (self.stage_flat("1.0.15") if staged else [])))
                    code, out, err = self.run_step(PUBLISH)
                    self.assertEqual(code, 1, err)
                    self.assertIn(f"carries the asset {stray}, which is not a flat file that dist/ holds for"
                                  " version 1.0.15.", err)
                    self.assertIn("cannot be corrected in place; cut a corrective new version", err)
                    self.assert_superseded_advice(err)
                    self.assertEqual(len(self.uploads()), 1 if status == "404" else 0, self.calls())
                    self.assertEqual(self.download_rows(), [])
                    for passed in ("asset readback", "readback: release", "kept its assets"):
                        self.assertNotIn(passed, out)

    def test_a_rerun_holds_the_flat_zip_to_its_manifest(self):
        # A re-run with both flat files in dist/ downloads the 2 published
        # flat assets and holds the zip to its own published .sha256, as it
        # does the other 3 zips; the published bytes are not those of dist/.
        self.fresh(status="200", remote_tag=COMMIT)
        self.set_state(flat=" ".join(self.stage_flat("1.0.15")))
        code, out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.download_rows(), ["download-flat"])
        self.assertIn("kept its assets", out)
        self.assert_nothing_changed()
        assert_readback_ran(self, self.calls(), out)
        self.reset_calls()
        self.set_state(corrupt=FLAT_ASSETS[0])
        code, out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 1, err)
        self.assertIn("Published " + FLAT_ASSETS[0] + " (", err)
        self.assertIn("does not match its published checksum", err)
        self.assertIn("fails verification against its own published checksums", err)
        self.assert_superseded_advice(err)
        self.assertNotIn("kept its assets", out)
        self.assert_nothing_changed()

    def test_a_run_again_after_a_half_finished_publication_changes_nothing(self):
        # A first publication with both flat files in dist/ ends red, and the
        # run is started again. When the release lacks the flat .sha256, the
        # second run names it and creates nothing. When the release has the 9
        # assets and only the immutable field could not be read, the second
        # run verifies the 9 and ends green with no change.
        self.fresh()
        self.stage_flat("1.0.15")
        self.set_state(missing=FLAT_ASSETS[1])
        code, _out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 1, err)
        self.assertIn(f"its asset {FLAT_ASSETS[1]} does not read back", err)
        self.reset_calls()
        self.set_state(status="200")
        code, out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 1, err)
        self.assertIn("is missing the asset " + FLAT_ASSETS[1] + ".", err)
        self.assertNotIn("kept its assets", out)
        self.assert_nothing_changed()
        self.fresh()
        self.stage_flat("1.0.15")
        self.set_state(immutable="FAIL")
        code, _out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 1, err)
        self.assertIn("immutable field could not be read back", err)
        self.assertEqual(len(self.uploads()), 1, self.calls())
        self.reset_calls()
        self.set_state(status="200", immutable="true")
        code, out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.download_rows(), ["download-flat"])
        self.assertIn("kept its assets", out)
        self.assert_nothing_changed()


class ValidateStepTest(WorkflowStepTest):
    """The version mismatch refusal cannot tell whether the
    tag is already published, so its advice holds in both cases."""

    def test_mismatch_advice_holds_whether_or_not_the_tag_is_published(self):
        shutil.copy2(REPO / "tools" / "skill-version.py", self.work / "tools" / "skill-version.py")
        self.skill("Version: 1.0.15  \nReleased: 2026-11-15  \n")
        self.inputs["tag"] = "v1.0.14"
        code, _out, err = self.run_step(VALIDATE)
        self.assertEqual(code, 1, err)
        self.assertIn("SKILL.md version (1.0.15) does not match the release tag (v1.0.14).", err)
        self.assertIn("This step does not check whether v1.0.14 is already published. If it is not, set the"
                      " Version line in cleanlanguage/skills/cleanlanguage/SKILL.md, and with it the short skill"
                      " and the 2 plugin manifests, to match the tag, or cut the matching tag.", err)
        self.assertIn("If it is, do not change the Version line: this workflow never republishes a published release."
                      " See the description of the force input of this workflow.", err)
        self.assert_superseded_advice(err, 0)
        self.assertFalse(any(c[0] == "gh" for c in self.calls()), self.calls())

    def test_a_release_ahead_of_main_is_refused(self):
        # The step reads the version on main through the fetch and show rows
        # of CALL_FORMS, and refuses a release whose version main lacks.
        shutil.copy2(REPO / "tools" / "skill-version.py", self.work / "tools" / "skill-version.py")
        self.set_state(main_skill="Version: 1.0.14  \n")
        code, _out, err = self.run_step(VALIDATE)
        self.assertEqual(code, 1, err)
        self.assertIn("main names version 1.0.14, older than the release 1.0.15.", err)
        self.assertEqual([row_of_call(c) for c in self.calls() if c[0] == VCS], ["fetch", "show"], self.calls())


def fixture_notes(body: str) -> bytes:
    """The bytes of release notes of the fixture version 1.0.15 with body."""
    return notes_text("1.0.15", body).encode("utf-8")


# The contents of a release notes file that the release notes checker
# refuses, each with its bytes and a part of the reason the checker gives,
# so each rule of the format refuses at least 1 form on its own: the first
# line (none, another version's, one after another line, one after a byte
# order mark, and one ended by a carriage return), the line feed at the end
# of every line, a line that is neither empty nor a bullet line (among them
# a hyphen with no space after it), the single space after the bullet
# marker, a bullet line with no letter, a bullet line that names another
# version, a file with no bullet line, and bytes that are not UTF-8, on the
# first line and after it. The version number rule has 5 forms: another
# version alone, after the version of the file, right after a letter, as a
# longer number that starts with the version of the file, and as 4 numbers
# that start with it, so a rule that reads only the first version number,
# needs a word boundary, compares by prefix or reads 3 numbers only fails a
# form; the reason names the whole number. 2 forms break the first line and
# also a later line, so the reason must name line 1, the first line that
# breaks a rule.
NOTES_REFUSED_TEXTS = (
    ("empty", b"", "line 1 is not '<!-- Release notes of version 1.0.15 -->'"),
    ("no version line", b"- Updated the skill.\n", "line 1 is not"),
    ("the version line of another version", notes_text("1.0.14").encode("utf-8"), "line 1 is not"),
    ("a version line after another line", b"\n" + fixture_notes("- Updated the skill.\n"), "line 1 is not"),
    ("a byte order mark before the version line", b"\xef\xbb\xbf" + fixture_notes("- Updated the skill.\n"),
     "line 1 is not"),
    ("carriage return and line feed line ends", fixture_notes("- Updated the skill.\n").replace(b"\n", b"\r\n"),
     "line 1 is not"),
    ("carriage return line ends", fixture_notes("- Updated the skill.\n").replace(b"\n", b"\r"),
     "line 1 has no line feed at its end"),
    ("no line feed at the end", fixture_notes("- Updated the skill."), "line 2 has no line feed at its end"),
    ("no version line and no line feed at the end", b"- Updated the skill.\n- Fixed 2 links.",
     "line 1 is not '<!-- Release notes of version 1.0.15 -->'"),
    ("no version line and bytes that are not UTF-8 after it", b"- Updated the skill.\n- Fixed \xff\n",
     "line 1 is not '<!-- Release notes of version 1.0.15 -->'"),
    ("the version line alone", fixture_notes(""), "has no bullet line"),
    ("empty lines alone", fixture_notes("\n\n"), "has no bullet line"),
    ("white space alone", fixture_notes(" \n\t\n"), "line 2 is neither empty nor a bullet line"),
    ("a paragraph line", fixture_notes("Updated the skill.\n"), "line 2 is neither empty nor a bullet line"),
    ("another bullet marker", fixture_notes("* Updated the skill.\n"), "line 2 is neither empty nor a bullet line"),
    ("an indented bullet line", fixture_notes("  - Updated the skill.\n"),
     "line 2 is neither empty nor a bullet line"),
    ("a line that continues a bullet", fixture_notes("- Updated the skill\n  and the guides.\n"),
     "line 3 is neither empty nor a bullet line"),
    ("an HTML comment line", fixture_notes("<!-- - Updated the skill. -->\n"),
     "line 2 is neither empty nor a bullet line"),
    ("a hyphen with no space after it", fixture_notes("-Updated the skill.\n"),
     "line 2 is neither empty nor a bullet line"),
    ("2 spaces after the bullet marker", fixture_notes("-  Updated the skill.\n"),
     "line 2 has more than 1 space after its bullet marker"),
    ("a bullet marker alone", fixture_notes("- \n"), "line 2 is a bullet line with no letter"),
    ("a bullet line with no letter", fixture_notes("- Updated the skill.\n- 1.0.16\n"),
     "line 3 is a bullet line with no letter"),
    ("a bullet line that names another version", fixture_notes("- Updated the skill.\n- Release 1.0.14.\n"),
     "line 3 names version 1.0.14, but the file holds the notes of version 1.0.15"),
    ("another version after the version of the file", fixture_notes("- Version 1.0.15 replaces 1.0.14.\n"),
     "line 2 names version 1.0.14, but the file holds the notes of version 1.0.15"),
    ("another version right after a letter", fixture_notes("- See v1.0.14 for details.\n"),
     "line 2 names version 1.0.14, but the file holds the notes of version 1.0.15"),
    ("a longer version that starts with the version of the file", fixture_notes("- Built from 1.0.150.\n"),
     "line 2 names version 1.0.150, but the file holds the notes of version 1.0.15"),
    ("a version of 4 numbers that starts with the version of the file", fixture_notes("- Built from 1.0.15.1.\n"),
     "line 2 names version 1.0.15.1, but the file holds the notes of version 1.0.15"),
    ("a bullet line of Hangul fillers", fixture_notes("- ㅤﾠᅟᅠ\n"),
     "line 2 holds 'ㅤ' (U+3164)"),
    ("not UTF-8 after the version line", fixture_notes("- Updated the skill.\n- Fixed ") + b"\xff\n",
     "line 3 is not valid UTF-8"),
    ("not UTF-8", b"\xff\xfe- Updated the skill.\n", "line 1 is not valid UTF-8"),
)

# Bullet lines that hold a letter a reader sees and also at least 1
# character that is not in the closed set of the format, each refused for
# the first such character, which its row names: the forms that hid text
# from the earlier checker, and white space, format characters and letters
# outside ASCII. NotesTextTest runs the checker on each, after the line that
# names 1.0.15, and NOTES_TEXT_CHARACTERS pins the whole set.
NOTES_REFUSED_CHARACTERS = (
    ("an HTML comment", "- Updated <!-- the skill. -->\n", "<"),
    ("an HTML element", "- Updated <span hidden>the skill.</span>\n", "<"),
    ("a character reference", "- Updated &#x8A;&#x9A;\n", "&"),
    ("inline math", "- Updated $\\phantom{the skill}$\n", "$"),
    ("display math", "- Updated $$\\phantom{the skill}$$\n", "$"),
    ("a code span", "- Updated `the skill`\n", "`"),
    ("a link", "- Updated [the skill](https://example.com/a)\n", "["),
    ("an empty link", "- Updated [](https://example.com/a(b)the)\n", "["),
    ("a backslash", "- Updated \\the skill\n", "\\"),
    ("emphasis", "- Updated *the* skill\n", "*"),
    ("a strikethrough", "- Updated ~~the skill~~\n", "~"),
    ("an emoji shortcode", "- Updated :white_check_mark:\n", ":"),
    ("a table", "- Updated | the skill\n", "|"),
    ("a heading marker", "- Updated # the skill\n", "#"),
    ("a mention sign", "- Updated by a@b\n", "@"),
    ("a letter outside ASCII", "- Mise à jour du guide.\n", "à"),
    ("a non-breaking space", "- Updated the skill.\n", " "),
    ("a zero width space", "- Updated​the skill.\n", "​"),
    ("a byte order mark in a line", "- Updated﻿ the skill.\n", "﻿"),
    ("a tab", "- Updated\tthe skill.\n", "\t"),
    ("a carriage return in a bullet line", "- Updated the skill.\r\n", "\r"),
)

# The characters that a bullet line may hold, written out here apart from
# TEXT_CHARACTERS of the checker, so a checker that adds or drops 1
# character fails NotesTextTest: the ASCII letters and digits, the space and
# 13 punctuation marks.
NOTES_TEXT_CHARACTERS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 .,;'\"()-/?!%+")

# The contents that the checker accepts: the version line, then empty lines
# and bullet lines of the format, among them a bullet line that names the
# version of the file twice and one with a number of 2 parts, which is not a
# version number.
NOTES_ACCEPTED_TEXTS = (
    ("a line of notes", NOTES_TEXT),
    ("2 bullet lines with an empty line between", notes_text("1.0.15", "- Fixed 2 links.\n\n- Updated the guide.\n")),
    ("empty lines after the version line and at the end", notes_text("1.0.15", "\n- Updated the skill.\n\n")),
    ("every punctuation mark of the format",
     notes_text("1.0.15", "- Version 1.0.15 updated 4 guides (QA, examples); 100% new? Yes! A/B +1 \"it's\".\n")),
    ("the version of the file after a word", notes_text("1.0.15", "- Version 1.0.15\n")),
    ("the version of the file twice", notes_text("1.0.15", "- Version 1.0.15 sets the skill to 1.0.15.\n")),
    ("a number of 2 parts", notes_text("1.0.15", "- Fixed section 4.2 of the guide.\n")),
    ("a bullet line whose letters are all capitals", notes_text("1.0.15", "- QA\n")),
    ("a list marker at the start of the text", notes_text("1.0.15", "- - Fixed 2 links.\n")),
)


def write_notes_bytes(data: bytes):
    return lambda case: case.notes_path().write_bytes(data)


def notes_in_a_linked_folder(case):
    other = case.work / "other-notes"
    other.mkdir()
    (other / "1.0.15.md").write_text(NOTES_TEXT, encoding="utf-8")
    folder = case.work / "release-notes"
    folder.rmdir()
    folder.symlink_to("other-notes")


def notes_through_a_link(case):
    (case.work / "release-notes" / "elsewhere.md").write_text(NOTES_TEXT, encoding="utf-8")
    case.notes_path().symlink_to("elsewhere.md")


class NotesStepTest(WorkflowStepTest):
    """The publish step requires the release notes file only where it would
    publish, and refuses one that a reader would not see as notes before any
    tag operation or release creation."""

    # The release notes the publish step refuses, each made by a function of
    # the case in an empty release-notes folder: no file, each content of
    # NOTES_REFUSED_TEXTS, a folder, a symbolic link to a file with notes, a
    # symbolic link that leads nowhere, and a file with notes in a folder
    # reached through a symbolic link.
    NOTES_REFUSED = (
        (("missing", lambda case: None),)
        + tuple((form, write_notes_bytes(data)) for form, data, _reason in NOTES_REFUSED_TEXTS)
        + (("a folder", lambda case: case.notes_path().mkdir()),
           ("a link to notes", notes_through_a_link),
           ("a link to nothing", lambda case: case.notes_path().symlink_to("absent.md")),
           ("notes in a linked folder", notes_in_a_linked_folder))
    )

    def notes_path(self):
        return self.work / "release-notes" / "1.0.15.md"

    def clear_notes(self):
        """Leave an empty release-notes folder and no other notes."""
        folder = self.work / "release-notes"
        if folder.is_symlink():
            folder.unlink()
        elif folder.exists():
            shutil.rmtree(folder)
        other = self.work / "other-notes"
        if other.exists():
            shutil.rmtree(other)
        folder.mkdir()

    def notes_runs(self, script_text=None):
        """Run the publish step, or script_text in its place, on a release
        that is not yet published, once for each form of NOTES_REFUSED. Yield
        (form, code, out, err) after each run, so the caller checks the call
        log and the fake state of that run before the next run resets them.
        Each run starts from the same state: no release, no tag on origin or
        in the checkout, no release write and no kept notes, so a form that
        wrongly pushes a tag or creates a release cannot change what a later
        form reads."""
        for form, make in self.NOTES_REFUSED:
            self.reset_calls()
            self.set_state(status="404", remote_tag=None, local_tag=None, gh_writes=None, notes=None)
            self.clear_notes()
            make(self)
            code, out, err = self.run_step(PUBLISH, script_text)
            yield form, code, out, err

    def refusal_problems(self, code, err, version="1.0.15", remote_tag="", released="2026-11-15"):
        """What the run just made did wrong for a refused notes file, as a
        list of texts, empty when it refused as it should: the error output
        must hold a reason of the checker and end with the refusal line and
        exactly the recovery lines of notes_recovery for the state of the run."""
        problems = []
        if code != 1:
            problems.append(f"exit {code}, not 1")
        if NOTES_REASON not in err:
            problems.append(f"no {NOTES_REASON!r} in the error output")
        expected = [notes_refusal(version), *notes_recovery(version, remote_tag, released)]
        ending = err.splitlines()[-len(expected):]
        if ending != expected:
            problems.append(f"the error output ends {ending}, not {expected}")
        calls = self.calls()
        if any(is_mutation(c) for c in calls):
            problems.append(f"a tag operation or a release creation: {calls}")
        if self.fake_write_state() != self.state_before_run:
            problems.append(f"the fake state changed: {self.fake_write_state()} from {self.state_before_run}")
        return problems

    def check_block(self):
        """The publish step script as lines, and the index of the first line
        of its notes check, whose 5 lines, stripped of indentation, must equal
        NOTES_CHECK, so a changed check fails a witness rather than letting
        it pass on a script it no longer changes."""
        lines = step_script(PUBLISH).splitlines(keepends=True)
        hits = [i for i, line in enumerate(lines) if "the release notes file ${notes} is missing" in line]
        self.assertEqual(len(hits), 1, hits)
        start = hits[0] - 1
        block = [line.strip() for line in lines[start:start + 5]]
        self.assertEqual(block, list(NOTES_CHECK), block)
        return lines, start

    def test_each_refused_form_stops_the_run_before_any_tag_operation(self):
        # Each form is checked right after its own run, so a tag operation, a
        # release creation or a change of the fake state in any form fails
        # its subtest.
        for form, code, _out, err in self.notes_runs():
            with self.subTest(form=form):
                self.assertEqual(self.refusal_problems(code, err), [], err)

    def test_without_its_notes_check_the_publish_step_passes_every_refused_form(self):
        # The witness for the case above: with the notes check replaced by
        # the no-op :, the publish step exits 0 and creates the release for
        # every form that case refuses, which shows that the case fails
        # whenever the check is dropped.
        lines, start = self.check_block()
        mutant = "".join(lines[:start]) + ":\n" + "".join(lines[start + 5:])
        for form, code, _out, err in self.notes_runs(mutant):
            with self.subTest(form=form):
                self.assertEqual(code, 0, err)
                self.assertNotIn(NOTES_REFUSAL, err)
                self.assertTrue(any(is_create(c) for c in self.calls()), self.calls())

    def test_a_change_in_a_form_that_is_not_the_last_is_seen(self):
        # The witness that each form is checked on its own run, from its own
        # state: a mutant that writes the tag and pushes it to origin before
        # the check, for the folder form only, which is not the last form,
        # is seen in that form and in no other. A helper that ran every form
        # before the checks read the state would read only the state of the
        # last form, and miss it; a helper that kept the tag on origin from
        # one form to the next would fail every later form on its recovery
        # lines, which name the tag as on origin.
        forms = [form for form, _make in self.NOTES_REFUSED]
        self.assertNotEqual(forms[-1], "a folder")
        lines, start = self.check_block()
        tag_first = ("if [ -d \"${notes}\" ] && [ ! -L \"${notes}\" ]; then git tag \"${RELEASE_TAG}\""
                     " \"${built_commit}\"; git push origin \"refs/tags/${RELEASE_TAG}\"; fi\n")
        mutant = "".join(lines[:start]) + tag_first + "".join(lines[start:])
        seen = {form: bool(self.refusal_problems(code, err)) for form, code, _out, err in self.notes_runs(mutant)}
        self.assertEqual(seen, {form: form == "a folder" for form in forms}, seen)

    def test_the_notes_file_is_named_by_the_version_of_the_tag(self):
        # The notes of another version do not stand in for the notes of the
        # version the tag names.
        self.set_state(status="404")
        self.notes("1.0.15", None)
        self.notes("1.0.14", NOTES_TEXT)
        code, _out, err = self.run_step(PUBLISH)
        self.assertEqual(self.refusal_problems(code, err), [], err)

    def test_each_accepted_text_is_published_as_the_notes(self):
        for form, text in NOTES_ACCEPTED_TEXTS:
            with self.subTest(form=form):
                self.reset_calls()
                self.set_state(status="404", remote_tag=None, local_tag=None)
                self.notes("1.0.15", text)
                code, _out, err = self.run_step(PUBLISH)
                self.assertEqual(code, 0, err)
                self.assertNotIn(NOTES_REFUSAL, err)
                self.assertEqual((self.state / "notes").read_text(encoding="utf-8"), text)

    def test_the_recovery_fits_where_the_tag_is_on_origin(self):
        # The recovery names the ways that work from the state the run read:
        # the tag not on origin, on a dispatch; on origin at the built
        # commit, on a tag push; and on origin at another commit, on a
        # dispatch after an earlier run pushed it. refusal_problems requires
        # the error output to end with exactly the lines for that state.
        for event, remote_tag in (("workflow_dispatch", ""), ("push", COMMIT), ("workflow_dispatch", OTHER_COMMIT)):
            with self.subTest(event=event, remote_tag=remote_tag):
                self.reset_calls()
                self.runner["GITHUB_EVENT_NAME"] = event
                self.set_state(status="404", remote_tag=remote_tag or None, local_tag=None)
                self.notes("1.0.15", None)
                code, _out, err = self.run_step(PUBLISH)
                self.assertEqual(self.refusal_problems(code, err, remote_tag=remote_tag), [], err)

    def test_an_undated_release_is_not_told_to_re_stamp(self):
        # An undated release has no Released line, so its recovery names no
        # re-stamp.
        self.carried.update(RELEASE_DATED="0", RELEASE_DATE="")
        self.set_state(status="404")
        self.notes("1.0.15", None)
        code, _out, err = self.run_step(PUBLISH)
        self.assertEqual(self.refusal_problems(code, err, released=""), [], err)
        self.assertNotIn("re-stamp", err)

    def test_each_way_the_recovery_names_publishes_a_new_commit(self):
        # From the state a refused tag push leaves, the tag on origin at the
        # built commit and no release, each way the recovery names publishes
        # a new commit that carries the notes under the same tag, and the
        # dispatch from main without the force input, which the recovery
        # warns against, refuses to move the tag. Each row: the way, the
        # event of the run that follows it, where the tag is on origin when
        # that run starts (the user's push of the tag at the new commit
        # started the run of the first way), the force input, and the exit.
        new = "e" * 40
        ways = (
            ("delete the tag, then push it at the new commit", "push", new, "false", 0),
            ("delete the tag, then dispatch from main", "workflow_dispatch", None, "false", 0),
            ("dispatch from main with the force input", "workflow_dispatch", COMMIT, "true", 0),
            ("dispatch from main without the force input", "workflow_dispatch", COMMIT, "false", 1),
        )
        for way, event, remote_tag, force, expected in ways:
            with self.subTest(way):
                self.reset_calls()
                self.runner.update(GITHUB_EVENT_NAME=event, GITHUB_SHA=new)
                self.inputs["force"] = force
                self.notes("1.0.15", NOTES_TEXT)
                self.set_state(status="404", commit=new, remote_tag=remote_tag, local_tag=None, notes=None)
                code, _out, err = self.run_step(PUBLISH)
                self.assertEqual(code, expected, err)
                creates = [c for c in self.calls() if is_create(c)]
                self.assertEqual(len(creates), 1 - expected, self.calls())
                if expected == 0:
                    self.assertEqual((self.state / "remote_tag").read_text(encoding="utf-8"), new)
                    self.assertEqual((self.state / "notes").read_text(encoding="utf-8"), NOTES_TEXT)
                else:
                    self.assertIn("refusing to move it without the force input", err)
                    self.assertEqual((self.state / "remote_tag").read_text(encoding="utf-8"), COMMIT)


# The notes of the release at SECOND_VERSION, unlike NOTES_TEXT.
SECOND_NOTES_TEXT = notes_text(SECOND_VERSION, "- Updated the examples guide.\n")


class NotesVersionTest(WorkflowStepTest):
    """The publish step at SECOND_VERSION, a version other than the fixture
    version 1.0.15 of every other step run, on a dispatch and on a tag push.
    A notes path written out for 1.0.15 in place of the version of the run,
    in the notes check or in the --notes-file argument of the create call,
    fails here."""

    EVENTS = (("workflow_dispatch", None), ("push", COMMIT))

    def setUp(self):
        super().setUp()
        tag = "v" + SECOND_VERSION
        self.skill(f"Version: {SECOND_VERSION}  \nReleased: 2026-11-15  \n")
        self.ref_name = tag
        self.inputs = {"tag": tag, "force": "false"}
        self.carried = {"VERSION": SECOND_VERSION, "RELEASE_DATED": "1", "RELEASE_DATE": "2026-11-15"}

    def run_at(self, event, remote_tag):
        self.reset_calls()
        self.runner["GITHUB_EVENT_NAME"] = event
        self.set_state(status="404", remote_tag=remote_tag, local_tag=None, notes=None)
        return self.run_step(PUBLISH)

    def test_the_release_is_created_with_the_notes_file_of_its_version(self):
        self.notes("1.0.15", NOTES_TEXT)
        self.notes(SECOND_VERSION, SECOND_NOTES_TEXT)
        for event, remote_tag in self.EVENTS:
            with self.subTest(event):
                code, _out, err = self.run_at(event, remote_tag)
                self.assertEqual(code, 0, err)
                creates = [c for c in self.calls() if is_create(c)]
                self.assertEqual(len(creates), 1, self.calls())
                args = creates[0][1]
                self.assertEqual(args[args.index("--notes-file") + 1:], [f"release-notes/{SECOND_VERSION}.md"], args)
                self.assertEqual((self.state / "notes").read_text(encoding="utf-8"), SECOND_NOTES_TEXT)

    def test_the_notes_of_another_version_do_not_stand_in(self):
        # With the notes of 1.0.15 present and those of the run's version
        # missing, the run is refused, and the refusal and the recovery name
        # the run's version.
        self.notes("1.0.15", NOTES_TEXT)
        self.notes(SECOND_VERSION, None)
        for event, remote_tag in self.EVENTS:
            with self.subTest(event):
                code, _out, err = self.run_at(event, remote_tag)
                problems = NotesStepTest.refusal_problems(self, code, err, version=SECOND_VERSION,
                                                          remote_tag=remote_tag or "")
                self.assertEqual(problems, [], err)

    def test_the_notes_of_another_version_under_its_name_are_refused(self):
        # The notes of 1.0.15, version line and words, copied to the file of
        # the run's version: the name is right, but the first line names
        # another version, so the run is refused, naming the run's version.
        self.notes(SECOND_VERSION, notes_text("1.0.15", "Release 1.0.15.\n"))
        for event, remote_tag in self.EVENTS:
            with self.subTest(event):
                code, _out, err = self.run_at(event, remote_tag)
                problems = NotesStepTest.refusal_problems(self, code, err, version=SECOND_VERSION,
                                                          remote_tag=remote_tag or "")
                self.assertEqual(problems, [], err)
                self.assertIn(f"does not name version {SECOND_VERSION} as its own", err)

    def test_a_bullet_line_that_names_another_version_is_refused(self):
        # The file of the run's version, with its own version line, holding
        # the words of the notes of 1.0.15: the bullet line names 1.0.15, so
        # the run is refused on that line, naming the run's version.
        self.notes(SECOND_VERSION, notes_text(SECOND_VERSION, "- Release 1.0.15.\n"))
        for event, remote_tag in self.EVENTS:
            with self.subTest(event):
                code, _out, err = self.run_at(event, remote_tag)
                problems = NotesStepTest.refusal_problems(self, code, err, version=SECOND_VERSION,
                                                          remote_tag=remote_tag or "")
                self.assertEqual(problems, [], err)
                self.assertIn(f"release-notes/{SECOND_VERSION}.md line 2 names version 1.0.15, but the file holds"
                              f" the notes of version {SECOND_VERSION}", err)


class NotesTextTest(unittest.TestCase):
    """The release notes checker on its own, run as the workflow runs it."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.work = Path(self._tmp.name)
        (self.work / "release-notes").mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def check(self, *args):
        result = subprocess.run([sys.executable, "-I", str(NOTES_CHECKER), *args], cwd=self.work,
                                capture_output=True, text=True, timeout=60)
        return result.returncode, result.stderr

    def test_each_refused_text_exits_1_with_its_reason(self):
        # Each form is refused by its own rule, which its reason names, so a
        # rule that is undone fails its form here even where a later rule
        # would refuse the file for another reason.
        for form, data, reason in NOTES_REFUSED_TEXTS:
            with self.subTest(form=form):
                (self.work / "release-notes" / "1.0.15.md").write_bytes(data)
                code, err = self.check("release-notes/1.0.15.md")
                self.assertEqual(code, 1, err)
                self.assertTrue(err.startswith(NOTES_REASON + "release-notes/1.0.15.md "), err)
                self.assertIn(reason, err)
                self.assertEqual(len(err.splitlines()), 1, err)

    def test_each_character_outside_the_set_is_refused_on_its_line(self):
        # Each line holds a letter, so only the closed set of characters
        # refuses it, naming the line and the first character outside it.
        for form, body, character in NOTES_REFUSED_CHARACTERS:
            with self.subTest(form=form):
                (self.work / "release-notes" / "1.0.15.md").write_bytes(fixture_notes(body))
                code, err = self.check("release-notes/1.0.15.md")
                self.assertEqual(code, 1, err)
                self.assertIn(f"release-notes/1.0.15.md line 2 holds {character!r} (U+{ord(character):04X}), which"
                              " is not one of the characters release notes may hold", err)

    def test_exactly_the_characters_of_the_format_pass(self):
        # Every code point that UTF-8 can encode, between 2 letters of a
        # bullet line: the checker's format_problem, read from its file,
        # accepts exactly NOTES_TEXT_CHARACTERS, so a set that adds or drops
        # 1 character fails here.
        spec = importlib.util.spec_from_file_location("release_notes_text", NOTES_CHECKER)
        checker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(checker)
        head = notes_text("1.0.15", "")
        accepted = set()
        for point in range(0x110000):
            if 0xD800 <= point <= 0xDFFF:
                continue
            data = (head + "- a" + chr(point) + "b\n").encode("utf-8")
            if checker.format_problem("release-notes/1.0.15.md", "1.0.15", data) is None:
                accepted.add(chr(point))
        self.assertEqual(accepted, set(NOTES_TEXT_CHARACTERS),
                         (sorted(accepted - NOTES_TEXT_CHARACTERS), sorted(NOTES_TEXT_CHARACTERS - accepted)))

    def test_each_accepted_text_exits_0_in_silence(self):
        for form, text in NOTES_ACCEPTED_TEXTS:
            with self.subTest(form=form):
                (self.work / "release-notes" / "1.0.15.md").write_text(text, encoding="utf-8")
                self.assertEqual(self.check("release-notes/1.0.15.md"), (0, ""))

    def test_the_version_line_names_the_version_of_the_file_name(self):
        # The version comes from the file name, so the same line passes in
        # the file of its version and fails in the file of another.
        (self.work / "release-notes" / f"{SECOND_VERSION}.md").write_text(SECOND_NOTES_TEXT, encoding="utf-8")
        self.assertEqual(self.check(f"release-notes/{SECOND_VERSION}.md"), (0, ""))
        (self.work / "release-notes" / f"{SECOND_VERSION}.md").write_text(NOTES_TEXT, encoding="utf-8")
        code, err = self.check(f"release-notes/{SECOND_VERSION}.md")
        self.assertEqual(code, 1, err)
        self.assertIn(f"does not name version {SECOND_VERSION} as its own", err)

    def test_a_file_not_named_for_a_version_is_refused(self):
        # Each file's first line names the stem of its name, so only the
        # rule on the name refuses it: a version is numbers joined by dots.
        for name in ("1.0.15.txt", "1.0.15", ".md", "v1.0.15.md", "1.md", "1.0.x.md", "1.0.15 -->.md"):
            with self.subTest(name=name):
                (self.work / "release-notes" / name).write_text(notes_text(Path(name).stem), encoding="utf-8")
                code, err = self.check(f"release-notes/{name}")
                self.assertEqual(code, 1, err)
                self.assertIn("is not named <version>.md", err)

    def test_a_linked_folder_is_refused(self):
        (self.work / "other-notes").mkdir()
        (self.work / "other-notes" / "1.0.15.md").write_text(NOTES_TEXT, encoding="utf-8")
        (self.work / "release-notes").rmdir()
        (self.work / "release-notes").symlink_to("other-notes")
        code, err = self.check("release-notes/1.0.15.md")
        self.assertEqual(code, 1, err)
        self.assertIn("release-notes is a symbolic link", err)

    def test_a_path_outside_the_repository_is_refused(self):
        (self.work / "release-notes" / "1.0.15.md").write_text(NOTES_TEXT, encoding="utf-8")
        for name in (str(self.work / "release-notes" / "1.0.15.md"), "release-notes/../release-notes/1.0.15.md", "."):
            with self.subTest(name=name):
                code, err = self.check(name)
                self.assertEqual(code, 1, err)
                self.assertIn("is not a relative path inside the repository", err)

    def test_a_usage_error_exits_2(self):
        for args in ((), ("a", "b")):
            with self.subTest(args=args):
                code, err = self.check(*args)
                self.assertEqual(code, 2, err)


# The lines of the step scripts that touch a day. The forms of a comparison
# have no end, and neither have the branches times the days, so no pattern
# and no set of rows can show that no step compares 2 days by itself. The
# lines that touch a day are few and fixed, so DAY_LINES holds them as an
# exact list: from the script of each step of MODELLED, in order, each line,
# stripped, that is no comment and holds released, release_date,
# RELEASE_DATE (not RELEASE_DATED) or published_at as a whole word, or the
# word date, by which a step reads the clock. ONLY_PRINTS leaves out a line
# that only prints: an echo of 1 double-quoted string with no command
# substitution in it, after at most the label of a case branch, with nothing
# after it but the redirection to stderr and ;;.
# What the list does not see: a day that reaches a step under another name,
# for example in a variable that a line outside the list sets, or from
# another program, for example one that reads the Released line or the clock
# by itself.
DAY_WORD = re.compile(r"(?<!\w)(?:released|release_date|RELEASE_DATE|published_at)(?!\w)|(?<![\w-])date(?!\w)")
ONLY_PRINTS = re.compile(r"(?!.*\$\()(?:(?:[0-9]+|\*)\) )?echo \"[^\"`]*\"(?: >&2)?(?: ;;)?")
DAY_LINES = (
    (VALIDATE, ()),
    (DETERMINE, (
        'released="$(python3 -I tools/skill-release-date-client.py extract-file cleanlanguage/skills/cleanlanguage/SKILL.md)" || rc=$?',
        'if ! [[ "${released}" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]]; then',
        'echo "RELEASE_DATE=" >> "${GITHUB_ENV}"',
        'if [ -z "${released}" ]; then',
        'release_date="$(date -u +%F)"',
        'python3 -I tools/skill-release-date-client.py publish-window "${released}" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >/dev/null || rc=$?',
        '0) release_date="${released}" ;;',
        '11) echo "The Released line ${released} or the clock reading is malformed (see the error above)." >&2; exit 1 ;;',
        'if ! published_at="$(gh api "repos/${GITHUB_REPOSITORY}/releases/tags/${RELEASE_TAG}" --jq .published_at)"; then',
        'release_date="$(python3 -I tools/skill-release-date-client.py published-day "${published_at}")" || rc=$?',
        'if ! [[ "${release_date}" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]]; then',
        '*) release_date_tool_failed "${rc}" "reading the published_at of ${RELEASE_TAG}" ;;',
        'if [ -n "${released}" ]; then',
        'python3 -I tools/skill-release-date-client.py confirm-published "${released}" "${published_at}" >/dev/null || rc=$?',
        '0) release_date="${released}" ;;',
        '11) echo "The Released line ${released} or the published_at of ${RELEASE_TAG} (${published_at:-empty}) is malformed (see the error above)." >&2; exit 1 ;;',
        '*) release_date_tool_failed "${rc}" "checking the published_at of ${RELEASE_TAG} against the Released line" ;;',
        'echo "RELEASE_DATE=${release_date}" >> "${GITHUB_ENV}"',
    )),
    (PACKAGE, (
        'tools/release-package.sh --tag "${RELEASE_TAG}" --release-date "${RELEASE_DATE}"',
    )),
    (PUBLISH, (
        'python3 -I tools/skill-release-date-client.py publish-window "${RELEASE_DATE}" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >/dev/null || rc=$?',
        '11) echo "The expected release date ${RELEASE_DATE} or the clock reading is malformed (see the error above)." >&2; exit 1 ;;',
        'local immutable published_at rc=0',
        'if ! published_at="$(gh api "repos/${GITHUB_REPOSITORY}/releases/tags/${RELEASE_TAG}" --jq .published_at)"; then',
        'python3 -I tools/skill-release-date-client.py confirm-published "${RELEASE_DATE}" "${published_at}" >/dev/null || rc=$?',
    )),
)


def day_lines(script: str) -> list[str]:
    """Each line of ``script``, stripped, that touches a day."""
    return [line for line in (raw.strip() for raw in script.split("\n"))
            if DAY_WORD.search(line) and not line.startswith("#") and not ONLY_PRINTS.fullmatch(line)]


class DetermineStepTest(WorkflowStepTest):
    """The step that fixes the expected release date."""

    def test_undated_release_at_the_baseline_checks_no_date(self):
        self.carried["VERSION"] = "1.0.14"
        self.skill("Version: 1.0.14  \nAuthor: x\n")
        code, _out, err = self.run_step(DETERMINE)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.env_values(), {"RELEASE_DATED": "0", "RELEASE_DATE": ""})
        self.assertFalse(any(c[0] in ("gh", "date") for c in self.calls()), self.calls())

    def test_new_dated_release_expects_today(self):
        self.set_state(status="404", clock="2026-11-15T10:00:00Z")
        code, _out, err = self.run_step(DETERMINE)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.env_values(), {"RELEASE_DATED": "1", "RELEASE_DATE": "2026-11-15"})

    def test_undated_release_above_the_baseline_is_still_dated(self):
        self.skill("Version: 1.0.15  \nAuthor: x\n")
        self.set_state(status="404", clock="2026-11-15T10:00:00Z")
        code, _out, err = self.run_step(DETERMINE)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.env_values()["RELEASE_DATED"], "1")

    def test_existing_release_expects_its_publication_day(self):
        self.skill("Version: 1.0.15  \nReleased: 2026-11-14  \n")
        self.set_state(status="200", published_at="2026-11-14T08:00:00Z")
        code, _out, err = self.run_step(DETERMINE)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.env_values()["RELEASE_DATE"], "2026-11-14")

    def test_unusable_published_at_is_named_as_such(self):
        self.set_state(status="200", published_at="null")
        code, _out, err = self.run_step(DETERMINE)
        self.assertEqual(code, 1, err)
        self.assertIn("is not a usable UTC instant", err)
        self.assertIn("skill-release-date: published_at is not a YYYY-MM-DDTHH:MM:SSZ instant: " + repr("null"), err)
        self.assert_superseded_advice(err, 0)

    def test_a_malformed_clock_reading_is_named_as_such(self):
        # A clock reading that is no UTC instant is the malformed verdict of
        # the window check (exit 11), never a crashed extractor.
        self.set_state(status="404", clock="2026-11-15T12:00:00")
        code, _out, err = self.run_step(DETERMINE)
        self.assertEqual(code, 1, err)
        self.assertIn("skill-release-date: the current instant is not a YYYY-MM-DDTHH:MM:SSZ instant: "
                      + repr("2026-11-15T12:00:00"), err)
        self.assertIn("The Released line 2026-11-15 or the clock reading is malformed (see the error above).", err)
        self.assertNotIn("unavailable or crashed", err)
        self.assertEqual(self.env_values(), {})

    def test_unreadable_published_at_names_the_verifying_dispatch(self):
        # Like the publish-step readback refusals, the refusal names
        # the next step.
        self.set_state(status="200", published_at="FAIL", remote_tag=COMMIT)
        code, _out, err = self.run_step(DETERMINE)
        self.assertEqual(code, 1, err)
        self.assertIn("Could not read published_at for the existing release v1.0.15.", err)
        self.assertNotIn(TAG_GONE, err)
        # This step may run away from the tag, so the dispatch
        # at the tag is named only for a tag carrying this workflow.
        self.assertIn(DETERMINE_UNREADABLE, err)
        self.assertIn(NEVER_AT_OLDER_TAG, err)
        self.assert_superseded_advice(err)
        self.assertNotIn(REMEDY_UNREADABLE, err)

    def test_unreadable_published_at_with_the_tag_gone_names_a_corrective_new_version(self):
        # As in the publish step, a tag gone from origin cannot
        # be selected as the run ref, so no dispatch is named.
        self.set_state(status="200", published_at="FAIL", remote_tag="")
        code, _out, err = self.run_step(DETERMINE)
        self.assertEqual(code, 1, err)
        self.assertIn("Could not read published_at for the existing release v1.0.15.", err)
        self.assertIn(TAG_GONE, err)
        self.assert_superseded_advice(err)
        self.assertNotIn("dispatch this workflow", err)
        self.assertTrue(any(c[0] == VCS and c[1][:1] == ["ls-remote"] for c in self.calls()), self.calls())

    def test_a_failed_tag_lookup_stops_the_determine_step_with_no_tag_gone_advice(self):
        # As in the publish step, and the || true mutant is killed.
        self.set_state(status="200", published_at="FAIL", ls_remote="FAIL")
        code, _out, err = self.run_step(DETERMINE)
        self.assertNotEqual(code, 0, err)
        self.assertIn("Could not read published_at for the existing release v1.0.15.", err)
        self.assertNotIn(TAG_GONE, err)
        self.assertNotIn("dispatch this workflow", err)
        self.assert_superseded_advice(err, 0)
        self.assertEqual(self.env_values(), {})
        code, _out, err = self.run_step(DETERMINE, ignore_lookup_failure(step_script(DETERMINE)))
        self.assertEqual(code, 1, err)
        self.assertIn(TAG_GONE, err)
        self.assert_superseded_advice(err)

    def test_a_dated_release_with_no_released_line_reaches_the_packager(self):
        # A version above the undated baseline with no Released
        # line, and a published release. The determine step must not refuse
        # it with the day mismatch (the line is absent, not wrong); the
        # packager refuses the absent line. The mutant that drops the
        # non-empty guard asks the extractor to hold the publication day to
        # an empty day, which it answers as malformed, so the step stops.
        self.skill("Version: 1.0.15  \nAuthor: x\n")
        self.set_state(status="200", published_at="2026-11-14T08:00:00Z")
        code, _out, err = self.run_step(DETERMINE)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.env_values(), {"RELEASE_DATED": "1", "RELEASE_DATE": "2026-11-14"})
        self.assertNotIn("IS PUBLISHED on", err)
        code, _out, err = self.run_step(PACKAGE)
        self.assertEqual(code, 0, err)
        self.assertIn(["--tag", "v1.0.15", "--release-date", "2026-11-14"],
                      [c[1] for c in self.calls() if c[0] == "release-package.sh"])
        guard = "if [ -n \"${released}\" ]; then"
        script = step_script(DETERMINE)
        self.assertEqual(script.count(guard), 1)
        code, _out, err = self.run_step(DETERMINE, script.replace(guard, "if true; then"))
        self.assertEqual(code, 1, err)
        self.assertIn("skill-release-date: not a bare YYYY-MM-DD date: ''", err)
        self.assertIn("The Released line  or the published_at of v1.0.15 (2026-11-14T08:00:00Z) is malformed", err)
        self.assertEqual(self.env_values(), {})

    def test_a_new_release_with_no_released_line_reads_the_clock_day_alone(self):
        # The same absent line, and no published release: there is no day to
        # hold to the clock, so the step asks the extractor for no window and
        # reads the clock for its day only, whatever that day is, and the
        # packager refuses the absent line. The mutant that drops the empty
        # guard holds the clock to an empty day, which stops the step.
        self.skill("Version: 1.0.15  \nAuthor: x\n")
        self.set_state(status="404", clock="2026-11-19T23:59:59Z")
        code, _out, err = self.run_step(DETERMINE)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.env_values(), {"RELEASE_DATED": "1", "RELEASE_DATE": "2026-11-19"})
        self.assertEqual([c[1] for c in self.calls() if is_date(c)], [["-u", "+%F"]])
        guard = "if [ -z \"${released}\" ]; then"
        script = step_script(DETERMINE)
        self.assertEqual(script.count(guard), 1)
        code, _out, err = self.run_step(DETERMINE, script.replace(guard, "if false; then"))
        self.assertEqual(code, 1, err)
        self.assertIn("skill-release-date: not a bare YYYY-MM-DD date: ''", err)
        self.assertEqual(self.env_values(), {})

    def test_published_release_on_another_day_names_a_corrective_new_version(self):
        # The UTC day rolled over between the window check and
        # publication, past the last day that the Released line admits, so
        # published_at names a day 2 days after it. The verifying run
        # must name the remedy, not the packager re-stamp advice, which would
        # lead back to this same run.
        self.set_state(status="200", published_at="2026-11-17T00:00:02Z")
        code, _out, err = self.run_step(DETERMINE)
        self.assertEqual(code, 1, err)
        self.assertIn("Release v1.0.15 IS PUBLISHED on 2026-11-17 (UTC, published_at 2026-11-17T00:00:02Z),"
                      " but the Released line at this commit names 2026-11-15.", err)
        self.assertIn(PUBLISHED_ON_ANOTHER_DAY, err)
        self.assert_superseded_advice(err)
        self.assertNotIn("dispatch this workflow", err)
        self.assertEqual(self.env_values(), {})

    # The refusal of a new release at an instant that the window check
    # refuses, for the fixture line 2026-11-15 and tag v1.0.15. The reason
    # stands on the line above it, so these lines are the same before the
    # first admitted day, in the margin of the last one and after it.
    DETERMINE_REFUSAL = (
        "Refusing to release v1.0.15 with its Released line (2026-11-15) at this UTC time (see the reason"
        " above). Nothing was packaged and no release was created.",
        "A re-run of this run passes this check only if the reason above no longer holds then. To release"
        " after the last UTC day that the line admits, or with fewer than 10 minutes of it left, first land a"
        " commit on main that re-stamps the Released"
        " line of SKILL.md and of the short skill (and the renderings) for the UTC day you will publish on."
        " Before the first UTC day that the line admits, either wait for that day and re-run this run, or land"
        " such a commit first."
        " The tag v1.0.15 may already be on origin: a tag push started this run, or an earlier run pushed it."
        " So then do 1 of these:",
        "  - delete the remote tag if it is on origin (git push origin --delete refs/tags/v1.0.15) and release"
        " again, either by pushing v1.0.15 at the new commit or by dispatching this workflow from main with tag"
        " v1.0.15;",
        "  - or dispatch this workflow from main with tag v1.0.15 and the force input; with no published"
        " release, force only moves the unpublished tag to the new commit.",
    )

    def test_a_new_release_is_held_to_the_clock_before_anything_is_packaged(self):
        # A new release (HTTP 404) with Released 2026-11-15: on the day
        # before, on the day and on the day after, the expected date is the
        # day the line names, whatever the clock day, so the packager holds
        # the line at HEAD to it. 2 days off, on either side, and inside the
        # margin at the end of the day after, the step refuses, writes
        # nothing to GITHUB_ENV and names the re-stamp. No margin stands at
        # the end of the day before or of the day itself. The clock is read
        # once, as an instant. Each row gives the UTC clock itself, and the
        # whole of stderr is held in each of the 3 situations that refuse:
        # before the first admitted day, in the margin of the last one and
        # after it. Each row runs for both events of NEW_RELEASE_EVENTS.
        far = ", more than 1 day from 2026-11-15, the day the Released line names"
        margin = ("; publishing is refused within 10 minutes of the UTC midnight that ends the last day on which"
                  " a release with Released: 2026-11-15 may be published")
        for (label, clock, reason), (event, remote_tag) in itertools.product((
            ("2 days before, last second", "2026-11-13T23:59:59Z",
             "the UTC day is now 2026-11-13 (2026-11-13T23:59:59Z)" + far),
            ("1 day before, first second", "2026-11-14T00:00:00Z", None),
            ("1 day before, last second", "2026-11-14T23:59:59Z", None),
            ("the day", "2026-11-15T10:00:00Z", None),
            ("the day, last second", "2026-11-15T23:59:59Z", None),
            ("1 day after, first second", "2026-11-16T00:00:00Z", None),
            ("1 day after, 601 seconds left", "2026-11-16T23:49:59Z", None),
            ("1 day after, 600 seconds left", "2026-11-16T23:50:00Z", None),
            ("1 day after, 599 seconds left", "2026-11-16T23:50:01Z",
             "only 599 seconds remain in the UTC day 2026-11-16 (2026-11-16T23:50:01Z)" + margin),
            ("1 day after, last second", "2026-11-16T23:59:59Z",
             "only 1 second remains in the UTC day 2026-11-16 (2026-11-16T23:59:59Z)" + margin),
            ("2 days after, first second", "2026-11-17T00:00:00Z",
             "the UTC day is now 2026-11-17 (2026-11-17T00:00:00Z)" + far),
        ), NEW_RELEASE_EVENTS):
            with self.subTest(label, event=event):
                self.reset_calls()
                self.runner["GITHUB_EVENT_NAME"] = event
                self.set_state(status="404", clock=clock, remote_tag=remote_tag)
                code, out, err = self.run_step(DETERMINE)
                calls = self.calls()
                self.assertEqual([c[1] for c in calls if is_date(c)], [["-u", "+%Y-%m-%dT%H:%M:%SZ"]])
                self.assertFalse(any(is_mutation(c) for c in calls), calls)
                if reason is None:
                    self.assertEqual(code, 0, err)
                    self.assertEqual(self.env_values(), {"RELEASE_DATED": "1", "RELEASE_DATE": "2026-11-15"})
                    self.assertIn("Expected release date 2026-11-15 (UTC) for v1.0.15.", out)
                    self.assertNotIn("Refusing to release", err)
                else:
                    self.assertEqual(code, 1, err)
                    self.assertEqual(self.env_values(), {})
                    self.assertNotIn("Expected release date", out)
                    self.assertEqual(
                        err,
                        "\n".join((f"skill-release-date: refusing to start publishing: {reason}",
                                   *self.DETERMINE_REFUSAL)) + "\n")
                    self.assert_superseded_advice(err, 0)

    def test_a_second_run_is_held_to_published_at_before_anything_is_packaged(self):
        # An existing release (HTTP 200) with Released 2026-11-15: published
        # on the day before, on the day or on the day after, the expected
        # date is the day the line names; published 2 days off, on either
        # side, the step refuses and names the corrective new version. The
        # clock is not read.
        for published_at, published_day, admitted in (
            ("2026-11-13T23:59:59Z", "2026-11-13", False),
            ("2026-11-14T00:00:00Z", "2026-11-14", True),
            ("2026-11-15T12:00:03Z", "2026-11-15", True),
            ("2026-11-16T23:59:59Z", "2026-11-16", True),
            ("2026-11-17T00:00:00Z", "2026-11-17", False),
        ):
            with self.subTest(published_at):
                self.reset_calls()
                self.set_state(status="200", published_at=published_at, clock="2026-11-30T12:00:00Z")
                code, out, err = self.run_step(DETERMINE)
                self.assertFalse(any(is_date(c) for c in self.calls()), self.calls())
                if admitted:
                    self.assertEqual(code, 0, err)
                    self.assertEqual(self.env_values(), {"RELEASE_DATED": "1", "RELEASE_DATE": "2026-11-15"})
                    self.assertNotIn("IS PUBLISHED on", err)
                else:
                    self.assertEqual(code, 1, err)
                    self.assertEqual(self.env_values(), {})
                    self.assertIn(f"skill-release-date: the release was published on {published_day} (UTC; "
                                  f"published_at {published_at}), but its Released line names 2026-11-15, more "
                                  "than 1 day away", err)
                    self.assertIn(f"Release v1.0.15 IS PUBLISHED on {published_day} (UTC, published_at "
                                  f"{published_at}), but the Released line at this commit names 2026-11-15.", err)
                    self.assertIn(PUBLISHED_ON_ANOTHER_DAY, err)
                    self.assert_superseded_advice(err)

    def test_the_3_days_around_a_turn_of_the_month_are_admitted(self):
        # Released 2026-12-01, so the day before lies in another month. A
        # new release at noon of each of the 3 days, and a second run of a
        # release published then, end with the day the line names.
        self.skill("Version: 1.0.15  \nReleased: 2026-12-01  \n")
        for day in ("2026-11-30", "2026-12-01", "2026-12-02"):
            for status, clock in (("404", f"{day}T12:00:00Z"), ("200", "2026-12-15T12:00:00Z")):
                with self.subTest(day=day, status=status):
                    self.reset_calls()
                    self.set_state(status=status, clock=clock, published_at=f"{day}T12:00:00Z")
                    code, _out, err = self.run_step(DETERMINE)
                    self.assertEqual(code, 0, err)
                    self.assertEqual(self.env_values(), {"RELEASE_DATED": "1", "RELEASE_DATE": "2026-12-01"})

    def test_the_lines_of_the_steps_that_touch_a_day_are_those_of_the_list(self):
        # A line that touches a day and is added, changed, lost or moved to
        # another step fails here, and the message names it.
        listed = [f"{name}: {line}" for name, lines in DAY_LINES for line in lines]
        found = [f"{name}: {line}" for name in MODELLED for line in day_lines(step_script(name))]
        if found != listed:
            self.fail("\n".join((
                "The lines of the step scripts that touch a day are not those of DAY_LINES. A line after - is in"
                " the list alone (lost, changed or moved), a line after + in the workflow alone (added, changed"
                " or moved):",
                *difflib.unified_diff(listed, found, "DAY_LINES", WORKFLOW.name, n=0, lineterm=""),
                "Before DAY_LINES is changed, check that no step compares 2 days by itself: the publish_window"
                " and confirm_published ops of the release-date extractor are the only places that do.")))

    def test_broken_extractor_is_unavailable_not_malformed(self):
        (self.work / "tools" / "skill-release-date.py").write_text("def broken(:\n", encoding="utf-8")
        code, _out, err = self.run_step(DETERMINE)
        self.assertEqual(code, 1, err)
        self.assertIn("unavailable or crashed", err)
        self.assertNotIn("malformed", err)

    def test_extractor_internal_error_is_a_failure_not_an_unreadable_file(self):
        # An internal error has its own exit (6), never the unreadable 4.
        self.crash_extractor()
        code, _out, err = self.run_step(DETERMINE)
        self.assertEqual(code, 1, err)
        self.assertIn("unavailable or crashed (exit 16)", err)
        self.assertIn("failed unexpectedly (internal error) in extract", err)
        self.assertNotIn("Could not read", err)

    def test_malformed_line_is_named_as_such(self):
        self.skill("Version: 1.0.15  \nReleased: soon\n")
        code, _out, err = self.run_step(DETERMINE)
        self.assertEqual(code, 1, err)
        self.assertIn("is malformed", err)
        self.assertIn("skill-release-date: the first Released line is not a bare YYYY-MM-DD date: "
                      + repr("Released: soon"), err)

    def test_a_broken_extractor_reply_is_unavailable_at_each_determine_call(self):
        # An extractor that passes the probe but breaks the contract
        # for 1 call is the tool failing at that call, never a verdict on
        # the content, the version or published_at.
        sites = (
            ("extract", "reading the Released line of cleanlanguage/skills/cleanlanguage/SKILL.md",
             "Version: 1.0.15  \nReleased: 2026-11-15  \n", "1.0.15", {"status": "404"}),
            ("requires_release_date", "deciding whether 1.0.14 needs a Released line",
             "Version: 1.0.14  \nAuthor: x\n", "1.0.14", {"status": "404"}),
            ("release_day_from_published_at", "reading the published_at of v1.0.15",
             "Version: 1.0.15  \nReleased: 2026-11-15  \n", "1.0.15", {"status": "200"}),
            ("publish_window", "checking the Released line against the UTC clock",
             "Version: 1.0.15  \nReleased: 2026-11-15  \n", "1.0.15", {"status": "404"}),
            ("confirm_published", "checking the published_at of v1.0.15 against the Released line",
             "Version: 1.0.15  \nReleased: 2026-11-15  \n", "1.0.15", {"status": "200"}),
        )
        for op, what, skill, version, state in sites:
            for mode in BROKEN_MODES:
                if mode == "refused" and op in ("publish_window", "confirm_published"):
                    # A refusal is a reply of the 2 day checks, so it is a
                    # verdict there, not a breach of the contract.
                    continue
                with self.subTest(op=op, mode=mode):
                    self.reset_calls()
                    self.skill(skill)
                    self.carried["VERSION"] = version
                    self.set_state(**state)
                    self.break_extractor(op, mode)
                    code, _out, err = self.run_step(DETERMINE)
                    self.assertEqual(code, 1, err)
                    self.assertIn(f"The release-date extractor is unavailable or crashed (exit 16) while {what}, "
                                  "so the release date cannot be checked.", err)
                    self.assertIn("so the extractor is unavailable", err)
                    for text in VERDICT_TEXTS:
                        self.assertNotIn(text, err)
                    self.assertEqual(self.env_values(), {})


class PackageStepTest(WorkflowStepTest):
    """The packager gets --release-date only for a dated release."""

    def packager_args(self):
        return [c[1] for c in self.calls() if c[0] == "release-package.sh"]

    def test_dated_release_passes_the_date(self):
        code, _out, err = self.run_step(PACKAGE)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.packager_args(), [["--tag", "v1.0.15", "--release-date", "2026-11-15"]])

    def test_undated_release_passes_no_date(self):
        self.carried["RELEASE_DATED"] = "0"
        self.carried["RELEASE_DATE"] = ""
        code, _out, err = self.run_step(PACKAGE)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.packager_args(), [["--tag", "v1.0.15"]])


# The 2 ways errexit can be inherited by a command substitution.
INHERITED_ERREXIT = (("inherit_errexit", ("-O", "inherit_errexit")), ("posix", ("-o", "posix")))

# A stand-in client whose baseline is a version followed by another
# line, and which runs the real client for every other word.
TWO_LINE_BASELINE_CLIENT = (
    "import os, sys\n"
    "if sys.argv[1:] == [\"baseline\"]:\n"
    "    print(\"1.0.14\")\n"
    "    print(\"noise\")\n"
    "    raise SystemExit(0)\n"
    "real = os.path.join(os.path.dirname(os.path.abspath(__file__)), \"real-client.py\")\n"
    "os.execv(sys.executable, [sys.executable, \"-I\", real, *sys.argv[1:]])\n"
)


class InheritedErrexitStepTest(WorkflowStepTest):
    """The Determine and Publish steps keep every result of the
    client when errexit is inherited by command substitutions, by shopt -s
    inherit_errexit or in POSIX mode."""

    def test_the_steps_give_the_same_verdicts(self):
        for label, options in INHERITED_ERREXIT:
            with self.subTest(label, case="a new dated release expects today"):
                self.reset_calls()
                self.set_state(status="404", clock="2026-11-15T10:00:00Z")
                code, _out, err = self.run_step(DETERMINE, bash_options=options)
                self.assertEqual(code, 0, err)
                self.assertEqual(self.env_values(), {"RELEASE_DATED": "1", "RELEASE_DATE": "2026-11-15"})
            with self.subTest(label, case="a broken extractor is unavailable"):
                self.reset_calls()
                self.break_extractor("extract", "exit1")
                code, _out, err = self.run_step(DETERMINE, bash_options=options)
                shutil.copy2(EXTRACTOR, self.work / "tools" / "skill-release-date.py")
                self.assertEqual(code, 1, err)
                self.assertIn("unavailable or crashed (exit 16) while reading the Released line", err)
                self.assertIn("exited 1 in extract, so the extractor is unavailable", err)
            with self.subTest(label, case="a first publication ends green"):
                self.reset_calls()
                self.set_state(status="404", clock="2026-11-15T12:00:00Z")
                code, _out, err = self.run_step(PUBLISH, bash_options=options)
                self.assertEqual(code, 0, err)
            with self.subTest(label, case="the window refusal is named"):
                self.reset_calls()
                self.set_state(clock="2026-11-16T23:55:00Z")
                code, _out, err = self.run_step(PUBLISH, bash_options=options)
                self.assertEqual(code, 1, err)
                self.assertIn("Refusing to publish v1.0.15", err)
                self.set_state(clock="2026-11-15T12:00:00Z")


# A stand-in client that, for 1 word, prints a valid value and then
# a second line at exit 0, and runs the real client for every other word.
VALUE_AND_A_LINE_CLIENT = (
    "import os, sys\n"
    "if sys.argv[1:2] == [{word!r}]:\n"
    "    print({value!r})\n"
    "    print(\"X=1\")\n"
    "    raise SystemExit(0)\n"
    "real = os.path.join(os.path.dirname(os.path.abspath(__file__)), \"real-client.py\")\n"
    "os.execv(sys.executable, [sys.executable, \"-I\", real, *sys.argv[1:]])\n"
)


class WholeValueTest(WorkflowStepTest):
    """At each capture of a client value in the Determine step, a
    valid value followed by a second line at exit 0 is refused before
    GITHUB_ENV is written, so no extra line can reach it."""

    def stand_in(self, word: str, value: str):
        tools = self.work / "tools"
        shutil.move(str(tools / "skill-release-date-client.py"), str(tools / "real-client.py"))
        (tools / "skill-release-date-client.py").write_text(
            VALUE_AND_A_LINE_CLIENT.format(word=word, value=value), encoding="utf-8")

    def assert_refused(self, message: str):
        code, out, err = self.run_step(DETERMINE)
        self.assertEqual(code, 1, err)
        self.assertIn(message, err)
        self.assertEqual(self.env_values(), {})
        self.assertNotIn("Expected release date", out)

    def test_extract_file_value_with_a_second_line(self):
        self.set_state(status="404")
        self.stand_in("extract-file", "2026-11-15")
        self.assert_refused("The release-date extractor gave an unexpected answer (2026-11-15\nX=1) for the Released "
                            "line of cleanlanguage/skills/cleanlanguage/SKILL.md.")

    def test_requires_date_value_with_a_second_line(self):
        self.carried["VERSION"] = "1.0.14"
        self.skill("Version: 1.0.14  \nAuthor: x\n")
        self.stand_in("requires-date", "optional")
        self.assert_refused("The release-date extractor gave an unexpected answer (optional\nX=1) for 1.0.14.")

    def test_published_day_value_with_a_second_line(self):
        # A version above the baseline with no Released line, and a published
        # release: released is empty, so only the check of release_date stands
        # between the value and GITHUB_ENV.
        self.skill("Version: 1.0.15  \nAuthor: x\n")
        self.set_state(status="200", published_at="2026-11-15T12:00:03Z")
        self.stand_in("published-day", "2026-11-15")
        self.assert_refused("The release-date extractor gave an unexpected answer (2026-11-15\nX=1) for the "
                            "published_at of v1.0.15.")


class WholeBaselineTest(WorkflowStepTest):
    """Each baseline probe of the workflow checks the value as a
    whole string, so a version followed by another line is refused."""

    def test_a_baseline_with_another_line_is_refused_by_each_probe(self):
        tools = self.work / "tools"
        shutil.move(str(tools / "skill-release-date-client.py"), str(tools / "real-client.py"))
        (tools / "skill-release-date-client.py").write_text(TWO_LINE_BASELINE_CLIENT, encoding="utf-8")
        for step in (DETERMINE, PUBLISH):
            with self.subTest(step):
                self.reset_calls()
                self.set_state(status="404")
                code, _out, err = self.run_step(step)
                self.assertEqual(code, 1, err)
                self.assertIn("The release-date extractor is unavailable or crashed (exit 0) while probing it", err)
                self.assertFalse(any(is_tag_operation(c) or is_create(c) for c in self.calls()), self.calls())


class ChainedRunTest(WorkflowStepTest):
    """The determine, package and publish steps in sequence, each reading
    what the earlier ones wrote to GITHUB_ENV, from only the VERSION the
    validate step writes."""

    def setUp(self):
        super().setUp()
        self.carried = {"VERSION": "1.0.15"}

    def chain(self):
        results = []
        for name in (DETERMINE, PACKAGE, PUBLISH):
            code, out, err = self.run_step(name)
            results.append((name, code, out, err))
            if code != 0:
                break
        return results

    def test_first_publication_in_sequence(self):
        self.set_state(status="404", clock="2026-11-15T12:00:00Z")
        results = self.chain()
        self.assertEqual([r[1] for r in results], [0, 0, 0], results)
        self.assertEqual(self.carried, {"VERSION": "1.0.15", "RELEASE_DATED": "1", "RELEASE_DATE": "2026-11-15"})
        calls = self.calls()
        package = self.index_of(calls, lambda c: c[0] == "release-package.sh")
        self.assertEqual(calls[package][1], ["--tag", "v1.0.15", "--release-date", "2026-11-15"])
        self.assertLess(package, self.index_of(calls, is_create))
        self.assertIn("First-publication readback", results[-1][2])
        self.assertNotIn(SUPERSEDED_RELEASE_ADVICE, results[-1][2] + results[-1][3])

    def test_rerun_in_sequence_takes_the_first_publication_day(self):
        self.skill("Version: 1.0.15  \nReleased: 2026-11-14  \n")
        self.set_state(status="200", remote_tag=COMMIT, published_at="2026-11-14T08:00:00Z")
        results = self.chain()
        self.assertEqual([r[1] for r in results], [0, 0, 0], results)
        self.assertEqual(self.carried["RELEASE_DATE"], "2026-11-14")
        self.assertIn("Re-run readback: release v1.0.15 published_at 2026-11-14T08:00:00Z", results[-1][2])

    def test_rerun_in_sequence_stops_before_the_packager_on_another_day(self):
        # The determine step refuses, so the packager re-stamp
        # advice is never reached.
        self.set_state(status="200", remote_tag=COMMIT, published_at="2026-11-17T00:00:02Z")
        results = self.chain()
        self.assertEqual([r[1] for r in results], [1], results)
        self.assertIn(PUBLISHED_ON_ANOTHER_DAY, results[0][3])
        self.assertEqual(results[0][3].count(SUPERSEDED_RELEASE_ADVICE), 1, results)
        self.assertFalse(any(c[0] == "release-package.sh" for c in self.calls()), self.calls())

    def test_rerun_in_sequence_fails_on_a_mutable_release(self):
        self.skill("Version: 1.0.15  \nReleased: 2026-11-14  \n")
        self.set_state(status="200", remote_tag=COMMIT, published_at="2026-11-14T08:00:00Z", immutable="false")
        results = self.chain()
        self.assertEqual([r[1] for r in results], [0, 0, 1], results)
        self.assertIn("immutable field reads false", results[-1][3])
        self.assertEqual(results[-1][3].count(SUPERSEDED_RELEASE_ADVICE), 1, results)

    def test_a_later_day_rerun_of_a_refused_run_stops_before_the_notes_check(self):
        # The first line of the notes recovery: a re-run, on a UTC day that
        # the Released line does not admit, of a run that the notes check
        # refused (Released 2026-11-15, built COMMIT, no notes file) stops
        # at an earlier check. While the release is not published, the
        # determine step refuses the day, here 2 days after the Released
        # day, before the packager runs. Once the recovery has published
        # the release on a day that the line admits from a new commit, the
        # published-release branch of the publish step stops it, on any
        # day; published on a day that the line does not admit, the determine
        # step does (test_rerun_in_sequence_stops_before_the_packager_on_another_day).
        self.notes("1.0.15", None)
        self.set_state(status="404", clock="2026-11-17T12:00:00Z")
        results = self.chain()
        self.assertEqual([r[1] for r in results], [1], results)
        self.assertIn("the UTC day is now 2026-11-17 (2026-11-17T12:00:00Z), more than 1 day from 2026-11-15",
                      results[0][3])
        self.assertIn("Refusing to release v1.0.15", results[0][3])
        self.assertNotIn("RELEASE_DATE", self.carried)
        self.assertFalse(any(c[0] == "release-package.sh" for c in self.calls()), self.calls())
        for published_at in ("2026-11-14T12:00:03Z", "2026-11-15T12:00:03Z", "2026-11-16T12:00:03Z"):
            with self.subTest(published_at=published_at):
                self.reset_calls()
                self.carried = {"VERSION": "1.0.15"}
                self.set_state(status="200", remote_tag=OTHER_COMMIT, published_at=published_at,
                               clock="2026-11-17T12:00:00Z")
                results = self.chain()
                self.assertEqual([r[1] for r in results], [0, 0, 1], results)
                self.assertIn(f"Release v1.0.15 is already published, but its tag now resolves to {OTHER_COMMIT},"
                              f" not {COMMIT}.", results[-1][3])
                self.assertNotIn(NOTES_REFUSAL, results[-1][3])
                self.assertFalse(any(is_mutation(c) for c in self.calls()), self.calls())

    def test_a_rerun_on_an_admitted_day_of_a_refused_run_stops_at_the_notes_check_again(self):
        # The other half of that line: on the day before the Released day,
        # on the day and on the day after, a re-run of the run that the
        # notes check refused passes the date checks with the day the
        # Released line names and stops at the notes check again, before
        # any tag operation.
        self.notes("1.0.15", None)
        for clock in ("2026-11-14T12:00:00Z", "2026-11-15T12:00:00Z", "2026-11-16T12:00:00Z"):
            with self.subTest(clock=clock):
                self.reset_calls()
                self.carried = {"VERSION": "1.0.15"}
                self.set_state(status="404", clock=clock)
                results = self.chain()
                self.assertEqual([r[1] for r in results], [0, 0, 1], results)
                self.assertEqual(self.carried["RELEASE_DATE"], "2026-11-15")
                calls = self.calls()
                package = self.index_of(calls, lambda c: c[0] == "release-package.sh")
                self.assertEqual(calls[package][1], ["--tag", "v1.0.15", "--release-date", "2026-11-15"])
                self.assertIn(NOTES_REFUSAL, results[-1][3])
                self.assertFalse(any(is_mutation(c) for c in calls), calls)

    def test_a_new_release_in_sequence_on_each_day_around_the_released_day(self):
        # Released 2026-11-15, no release yet. On the day before, on the day
        # and on the day after, the 3 steps end green: the packager is asked
        # to hold the line at HEAD to the day it names, whatever the clock
        # day, the release is created, and the readback accepts the
        # published_at of that clock day. 2 days off, on either side, the
        # determine step refuses before the packager runs and before any
        # call that changes a tag or a release. At the end of the day after,
        # the margin refuses in the same place, and at the end of the day
        # before and of the day itself no margin stands, although the
        # creation then lands on the next day. Each row runs for both events
        # of NEW_RELEASE_EVENTS.
        for (label, clock, published_at, exits), (event, remote_tag) in itertools.product((
            ("2 days before", "2026-11-13T12:00:00Z", "2026-11-13T12:00:03Z", [1]),
            ("1 day before", "2026-11-14T12:00:00Z", "2026-11-14T12:00:03Z", [0, 0, 0]),
            ("1 day before, last second", "2026-11-14T23:59:59Z", "2026-11-15T00:00:02Z", [0, 0, 0]),
            ("the day", "2026-11-15T12:00:00Z", "2026-11-15T12:00:03Z", [0, 0, 0]),
            ("the day, last second", "2026-11-15T23:59:59Z", "2026-11-16T00:00:02Z", [0, 0, 0]),
            ("1 day after", "2026-11-16T12:00:00Z", "2026-11-16T12:00:03Z", [0, 0, 0]),
            ("1 day after, 600 seconds left", "2026-11-16T23:50:00Z", "2026-11-16T23:50:03Z", [0, 0, 0]),
            ("1 day after, 599 seconds left", "2026-11-16T23:50:01Z", "2026-11-16T23:50:04Z", [1]),
            ("2 days after", "2026-11-17T12:00:00Z", "2026-11-17T12:00:03Z", [1]),
        ), NEW_RELEASE_EVENTS):
            with self.subTest(label, event=event):
                self.reset_calls()
                self.carried = {"VERSION": "1.0.15"}
                self.runner["GITHUB_EVENT_NAME"] = event
                self.set_state(status="404", clock=clock, published_at=published_at, local_tag=None,
                               remote_tag=remote_tag, gh_writes=None)
                shutil.rmtree(self.state / "published", ignore_errors=True)
                results = self.chain()
                self.assertEqual([r[1] for r in results], exits, results)
                calls = self.calls()
                packager = [c[1] for c in calls if c[0] == "release-package.sh"]
                if exits == [1]:
                    self.assertIn("Refusing to release v1.0.15", results[0][3])
                    self.assertEqual(packager, [])
                    self.assertFalse(any(is_mutation(c) for c in calls), calls)
                    self.assertNotIn("RELEASE_DATE", self.carried)
                else:
                    self.assertEqual(self.carried["RELEASE_DATE"], "2026-11-15")
                    self.assertEqual(packager, [["--tag", "v1.0.15", "--release-date", "2026-11-15"]])
                    self.assertLess(self.index_of(calls, lambda c: c[0] == "release-package.sh"),
                                    self.index_of(calls, is_create))
                    self.assertIn(f"First-publication readback: release v1.0.15 published_at {published_at}.",
                                  results[-1][2])
                    self.assertIn("Release v1.0.15 was published on a UTC day that its Released line admits: "
                                  f"Released 2026-11-15, published_at {published_at}.", results[-1][2])

    def test_a_second_run_in_sequence_on_each_publication_day_around_the_released_day(self):
        # Released 2026-11-15, and the release exists at this commit.
        # Published on the day before, on the day or on the day after, a
        # second run ends green on the asset verification and the same
        # readback, on any later clock day, and changes nothing. Published 2
        # days off, on either side, the determine step refuses it before
        # the packager runs.
        for published_at, exits in (
            ("2026-11-13T23:59:59Z", [1]), ("2026-11-14T00:00:00Z", [0, 0, 0]), ("2026-11-15T12:00:03Z", [0, 0, 0]),
            ("2026-11-16T23:59:59Z", [0, 0, 0]), ("2026-11-17T00:00:00Z", [1]),
        ):
            for event in RERUN_EVENTS:
                with self.subTest(published_at=published_at, event=event):
                    self.reset_calls()
                    self.carried = {"VERSION": "1.0.15"}
                    self.runner["GITHUB_EVENT_NAME"] = event
                    self.set_state(status="200", remote_tag=COMMIT, published_at=published_at,
                                   clock="2026-11-30T12:00:00Z")
                    results = self.chain()
                    self.assertEqual([r[1] for r in results], exits, results)
                    calls = self.calls()
                    self.assertFalse(any(is_mutation(c) for c in calls), calls)
                    self.assertFalse(any(is_date(c) for c in calls), calls)
                    if exits == [1]:
                        self.assertIn(PUBLISHED_ON_ANOTHER_DAY, results[0][3])
                        self.assertFalse(any(c[0] == "release-package.sh" for c in calls), calls)
                    else:
                        self.assertEqual(self.carried["RELEASE_DATE"], "2026-11-15")
                        self.assertIn(["--tag", "v1.0.15", "--release-date", "2026-11-15"],
                                      [c[1] for c in calls if c[0] == "release-package.sh"])
                        self.assertIn(f"Re-run readback: release v1.0.15 published_at {published_at}.",
                                      results[-1][2])
                        self.assertIn("Release v1.0.15 was published on a UTC day that its Released line admits: "
                                      f"Released 2026-11-15, published_at {published_at}.", results[-1][2])
                        self.assertIn("kept its assets", results[-1][2])

    def test_a_day_that_turns_between_the_determine_step_and_the_window(self):
        # The determine step reads the clock once and each window check of
        # the publish step reads it again, so the UTC day can turn between
        # them. Each row: the 3 readings, the exits of the 3 steps, and
        # whether the release is created. A turn onto a day that the
        # Released line (2026-11-15) admits changes nothing: the expected
        # date stays the day the line names. A turn past the last admitted
        # day is refused by the window, before a tag operation when the
        # early check reads it and after the tag push when only the binding
        # check does, and never after the create call. The last row reaches
        # the margin of the last admitted day between the 2 window checks,
        # so the binding check alone refuses it. Each row runs for both
        # events of NEW_RELEASE_EVENTS; a push of the tag makes no tag
        # operation in this step.
        for (label, clock, exits, created), (event, remote_tag) in itertools.product((
            ("from the day before onto the day", "2026-11-14T23:59:59Z 2026-11-15T00:00:01Z", [0, 0, 0], True),
            ("from the day onto the day after", "2026-11-15T23:59:59Z 2026-11-16T00:00:01Z", [0, 0, 0], True),
            ("onto the day after, between the 2 windows",
             "2026-11-15T23:59:58Z 2026-11-15T23:59:59Z 2026-11-16T00:00:01Z", [0, 0, 0], True),
            ("from the day after onto the day 2 days after", "2026-11-16T23:49:59Z 2026-11-17T00:00:01Z",
             [0, 0, 1], False),
            ("onto the day 2 days after, between the 2 windows",
             "2026-11-16T23:49:58Z 2026-11-16T23:49:59Z 2026-11-17T00:00:01Z", [0, 0, 1], False),
            ("into the margin of the day after", "2026-11-16T23:49:59Z 2026-11-16T23:50:01Z", [0, 0, 1], False),
            ("into the margin of the day after, between the 2 windows",
             "2026-11-16T23:49:58Z 2026-11-16T23:49:59Z 2026-11-16T23:50:01Z", [0, 0, 1], False),
        ), NEW_RELEASE_EVENTS):
            with self.subTest(label, event=event):
                self.reset_calls()
                self.carried = {"VERSION": "1.0.15"}
                self.runner["GITHUB_EVENT_NAME"] = event
                self.set_state(status="404", clock=clock, published_at=clock.split()[-1], local_tag=None,
                               remote_tag=remote_tag, gh_writes=None)
                shutil.rmtree(self.state / "published", ignore_errors=True)
                results = self.chain()
                self.assertEqual([r[1] for r in results], exits, results)
                self.assertEqual(self.carried["RELEASE_DATE"], "2026-11-15")
                calls = self.calls()
                self.assertEqual([c[1] for c in calls if c[0] == "release-package.sh"],
                                 [["--tag", "v1.0.15", "--release-date", "2026-11-15"]])
                self.assertEqual(any(is_create(c) for c in calls), created, calls)
                if not created:
                    self.assertIn("Refusing to publish v1.0.15 with its Released line (2026-11-15) at this UTC time",
                                  results[-1][3])
                    self.assertEqual(any(is_tag_operation(c) for c in calls),
                                     event == "workflow_dispatch" and "between the 2 windows" in label, calls)

    def test_verifying_a_published_release_needs_no_notes_file(self):
        # A dispatch at the tag of a published release, or a re-run of its
        # tag push, verifies it from the validate step to the readback with
        # no release notes file in the checkout: the notes are required only
        # where a run would publish, and it would not publish here.
        shutil.copy2(REPO / "tools" / "skill-version.py", self.work / "tools" / "skill-version.py")
        for event in RERUN_EVENTS:
            with self.subTest(event):
                self.reset_calls()
                self.carried = {"VERSION": "1.0.15"}
                self.runner["GITHUB_EVENT_NAME"] = event
                self.skill("Version: 1.0.15  \nReleased: 2026-11-14  \n")
                self.set_state(status="200", remote_tag=COMMIT, published_at="2026-11-14T08:00:00Z",
                               main_skill="Version: 1.0.15  \n")
                self.notes("1.0.15", None)
                results = []
                for name in (VALIDATE, DETERMINE, PACKAGE, PUBLISH):
                    code, out, err = self.run_step(name)
                    results.append((name, code, out, err))
                    if code != 0:
                        break
                self.assertEqual([r[1] for r in results], [0, 0, 0, 0], results)
                self.assertIn("kept its assets", results[-1][2])
                self.assertNotIn(NOTES_REFUSAL, results[-1][3])
                self.assertFalse(any(is_mutation(c) for c in self.calls()), self.calls())


FORCE_LINE = "          FORCE: ${{ inputs.force }}\n"
PACKAGE_LINE = "      - name: Validate, package, and verify the skill zip\n"
PACKAGE_BODY = "          # The packager always refuses a malformed Released line, and a\n"
PUBLISH_SHELL = "          FORCE: ${{ inputs.force }}\n        shell: bash\n"


def unmodelled_step(line: str) -> str:
    return (
        "      - name: Unmodelled step\n"
        "        shell: bash\n"
        "        run: |\n"
        "          " + line + "\n"
        "\n"
    )


def replace_nth(text: str, old: str, k: int, new: str) -> str:
    """text with its k-th occurrence (from 0) of old replaced by new; raises
    ValueError when there are fewer than k + 1 occurrences, so a loop over
    sites cannot pass empty."""
    start = -1
    for _ in range(k + 1):
        start = text.index(old, start + 1)
    return text[:start] + new + text[start + len(old):]


class MutationTest(unittest.TestCase):
    """Each defect, and other forms of it, applied to the real workflow
    text, must be named by the structural checks."""

    @staticmethod
    def mutated(old: str, new: str) -> Workflow:
        if WORKFLOW_TEXT.count(old) != 1:
            raise AssertionError(f"mutation anchor not unique: {old!r}")
        return Workflow(WORKFLOW_TEXT.replace(old, new))

    def assertNamed(self, wf: Workflow, *fragments: str):
        problems = structural_problems(wf)
        for fragment in fragments:
            self.assertTrue(any(fragment in problem for problem in problems), (fragment, problems))

    def test_blank_line_before_an_env_override_is_caught(self):
        # Valid YAML with a blank line before an env override. A reader
        # matching line patterns could end the env: block at the blank line
        # and miss the override; this test pins that the override is read
        # and that the structural checks name it.
        wf = self.mutated(FORCE_LINE, FORCE_LINE + "\n          RELEASE_DATED: \"0\"\n")
        self.assertEqual(wf.step_env(PUBLISH)["RELEASE_DATED"], "0")
        self.assertNamed(
            wf,
            "step " + repr(PUBLISH) + " declares env keys an earlier step writes to GITHUB_ENV: " + repr(["RELEASE_DATED"]),
            f"step {PUBLISH!r} declares env keys",
        )

    def test_unmodelled_step_writing_release_dated_is_caught(self):
        # An extra step overriding RELEASE_DATED.
        wf = self.mutated(PACKAGE_LINE, unmodelled_step("echo \"RELEASE_DATED=0\" >> \"${GITHUB_ENV}\"") + PACKAGE_LINE)
        self.assertNamed(wf, "the workflow steps are", "step " + repr("Unmodelled step") + " names GITHUB_ENV")

    def test_every_form_of_a_github_env_reference_is_caught(self):
        forms = (
            ("braced", "echo \"RELEASE_DATED=0\" >> \"${GITHUB_ENV}\""),
            ("unbraced", "echo RELEASE_DATED=0 >> \"$GITHUB_ENV\""),
            ("via a variable", "target=\"$GITHUB_ENV\"; echo RELEASE_DATED=0 >> \"$target\""),
        )
        for label, line in forms:
            with self.subTest(label, place="modelled step"):
                wf = self.mutated(PACKAGE_BODY, "          " + line + "\n" + PACKAGE_BODY)
                self.assertNamed(wf, "step " + repr(PACKAGE) + " names GITHUB_ENV")
            with self.subTest(label, place="unmodelled step"):
                wf = self.mutated(PACKAGE_LINE, unmodelled_step(line) + PACKAGE_LINE)
                self.assertNamed(wf, "step " + repr("Unmodelled step") + " names GITHUB_ENV")

    def test_a_writer_step_writing_in_another_form_is_caught(self):
        anchor = "          echo \"Releasing version ${version} as ${RELEASE_TAG}.\"\n"
        wf = self.mutated(anchor, anchor + "          echo RELEASE_DATED=0 >> \"$GITHUB_ENV\"\n")
        self.assertNamed(wf, "step " + repr(VALIDATE) + " names GITHUB_ENV 2 times but makes 1 writes")

    def test_a_shell_other_than_bash_is_caught(self):
        wf = self.mutated(PUBLISH_SHELL, PUBLISH_SHELL.replace("shell: bash", "shell: sh"))
        self.assertNamed(wf, "step " + repr(PUBLISH) + " runs under shell " + repr("sh") + ", not bash")

    def test_a_duplicate_env_key_is_caught(self):
        wf = self.mutated(PUBLISH_SHELL, PUBLISH_SHELL + "        env:\n          RELEASE_DATED: \"0\"\n")
        self.assertNamed(wf, "repeats the key " + repr("env"))

    def test_a_step_level_condition_is_caught(self):
        wf = self.mutated(PUBLISH_SHELL, PUBLISH_SHELL + "        if: false\n")
        self.assertNamed(wf, "carries keys the harness does not model: [" + repr("if") + "]")

    def test_the_old_step_name_is_caught(self):
        # The step no longer promises an update.
        # The other structural checks look the publish step up by its name
        # and raise when it is missing, so the 2 that name this defect are
        # called directly.
        wf = self.mutated("      - name: " + PUBLISH + "\n", "      - name: Create or update GitHub Release\n")
        problems = problems_step_list(wf) + problems_republish(wf)
        for fragment in ("the workflow steps are", "stale republish text " + repr("Create or update GitHub Release")):
            self.assertTrue(any(fragment in problem for problem in problems), (fragment, problems))
        with self.assertRaisesRegex(AssertionError, "0 steps named " + repr(PUBLISH)):
            structural_problems(wf)

    def test_a_restored_asset_upload_is_caught(self):
        anchor = "          gh release create \"${RELEASE_TAG}\" --verify-tag \\\n"
        upload = "          gh release upload \"${RELEASE_TAG}\" dist/cleanlanguage.zip --clobber\n"
        wf = self.mutated(anchor, upload + anchor)
        self.assertNamed(wf, "uploads release assets", "clobbers outside the verification download")

    def test_a_restored_force_bypass_is_caught(self):
        anchor = "              echo \"Refusing the force input: release ${RELEASE_TAG} is already published"
        bypass = "              echo \"force is enabled; overwriting the published release ${RELEASE_TAG}.\"\n"
        wf = self.mutated(anchor, bypass + anchor)
        self.assertNamed(wf, "stale republish text " + repr("force is enabled; overwriting"))

    def test_a_restored_force_readback_is_caught(self):
        anchor = "          confirm_published_release \"First-publication readback\"\n"
        wf = self.mutated(anchor, anchor + "          confirm_published_release \"Force readback\"\n")
        self.assertNamed(wf, "stale republish text " + repr("Force readback"), "reads back under the labels")

    def test_a_dropped_rerun_readback_is_caught(self):
        anchor = "              confirm_published_release \"Re-run readback\"\n"
        wf = self.mutated(anchor, "              :\n")
        self.assertNamed(wf, "reads back under the labels " + repr(["First-publication readback"]))

    def test_a_setting_read_is_caught(self):
        anchor = "          confirm_published_release() { # label\n"
        wf = self.mutated(anchor, "          gh api \"repos/${GITHUB_REPOSITORY}/immutable-releases\" --jq .enabled\n" + anchor)
        self.assertNamed(wf, "immutable-releases setting endpoint")

    def test_a_note_dropped_from_one_remedy_is_caught(self):
        # Each print of the note replaced in turn by the no-op :,
        # whole-line sites and inline sites alike.
        self.assertEqual(WORKFLOW_TEXT.count(SUPERSEDED_ECHO), 18)
        for k in range(18):
            with self.subTest(site=k):
                wf = Workflow(replace_nth(WORKFLOW_TEXT, SUPERSEDED_ECHO, k, ":"))
                self.assertNamed(wf, "followed by 0 prints of SUPERSEDED_RELEASE_ADVICE", "not the pinned")

    def test_an_inline_copy_of_the_note_is_caught(self):
        # The note's text written where the echo of the env value
        # belongs, verbatim at each site and reworded at 1.
        inline = "echo \"" + SUPERSEDED_RELEASE_ADVICE + "\" >" + chr(38) + "2"
        for k in range(11):
            with self.subTest(site=k):
                wf = Workflow(replace_nth(WORKFLOW_TEXT, SUPERSEDED_ECHO, k, inline))
                self.assertNamed(wf, "appears 3 times in the workflow", "carries the note's words",
                                 "followed by 0 prints")
        reworded = "echo \"Report the failure of that older release to the maintainer.\" >" + chr(38) + "2"
        wf = Workflow(replace_nth(WORKFLOW_TEXT, SUPERSEDED_ECHO, 0, reworded))
        self.assertNamed(wf, "carries the note's words " + repr("older release"), "followed by 0 prints")

    def test_a_description_without_or_twice_the_note_is_caught(self):
        tail = " " + SUPERSEDED_RELEASE_ADVICE + "\""
        wf = self.mutated(tail, "\"")
        self.assertNamed(wf, "appears 1 times in the workflow",
                         "force input description carries the note SUPERSEDED_RELEASE_ADVICE 0 times")
        wf = self.mutated(tail, tail[:-1] + tail)
        self.assertNamed(wf, "appears 3 times in the workflow", "2 times, not once")

    def test_a_stray_print_of_the_note_is_caught(self):
        # A print after the unreadable-immutable refusal, which names
        # no corrective new version.
        anchor = ("              echo \"::error::Release ${RELEASE_TAG} is published, but its immutable field"
                  " could not be read back.\" >" + chr(38) + "2\n")
        wf = self.mutated(anchor, anchor + "              " + SUPERSEDED_ECHO + "\n")
        self.assertNamed(wf, "1 times outside a remedy block", "16 times, not the pinned 15")

    def test_a_changed_or_dropped_note_declaration_is_caught(self):
        env_line = "      SUPERSEDED_RELEASE_ADVICE: \"" + SUPERSEDED_RELEASE_ADVICE + "\"\n"
        wf = self.mutated(env_line, env_line.replace("latest", "newest", 1))
        self.assertNamed(wf, "not the pinned note", "appears 1 times in the workflow")
        wf = self.mutated(env_line, "")
        self.assertNamed(wf, "declares env keys", "not the pinned note")


# The 1 API path every probe and readback names.
RELEASE_PATH = "repos/jposluns/cleanlanguage/releases/tags/v1.0.15"
# The 1 tag every gh release subcommand names, and the shape of any tag.
PINNED_TAG = "v1.0.15"
TAG_LIKE = re.compile(r"v[0-9]+[.][0-9]+[.][0-9]+")


class ApiPathTest(WorkflowStepTest):
    """The fake gh answers every API path from 1 shared state, so
    the exact path of each status probe and of both readback fields is pinned
    here: the release of RELEASE_TAG, never another release or endpoint.
    The tag of every gh release subcommand (view, download and create) is
    pinned the same way: its first argument is RELEASE_TAG, it names no other
    tag, and it names no other repository."""

    def api_calls(self):
        path = self.state / "api.log"
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]

    def assert_exact_paths(self, kinds):
        calls = self.api_calls()
        self.assertEqual(sorted({kind for kind, _paths in calls}), sorted(kinds), calls)
        for kind, paths in calls:
            with self.subTest(kind=kind):
                self.assertEqual(paths, [RELEASE_PATH], calls)

    def release_calls(self):
        path = self.state / "release.log"
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]

    def assert_release_tag(self, subcommands):
        calls = self.release_calls()
        self.assertEqual(sorted({sub for sub, _rest in calls}), sorted(subcommands), calls)
        for sub, rest in calls:
            with self.subTest(subcommand=sub):
                self.assertEqual(rest[:1], [PINNED_TAG], calls)
                self.assertEqual([arg for arg in rest if TAG_LIKE.fullmatch(arg)], [PINNED_TAG], calls)
                self.assertEqual([arg for arg in rest if arg.startswith(("-R", "--repo"))], [], calls)

    def test_determine_probe_and_published_at_read_name_the_release_tag(self):
        self.set_state(status="200")
        code, _out, err = self.run_step(DETERMINE)
        self.assertEqual(code, 0, err)
        self.assert_exact_paths(["status", ".published_at"])
        self.assert_release_tag([])

    def test_determine_probe_of_an_unpublished_release_names_the_release_tag(self):
        # The probe is pinned on the 404 path too, the first
        # release of a version, where it is the only API call.
        self.set_state(status="404")
        code, _out, err = self.run_step(DETERMINE)
        self.assertEqual(code, 0, err)
        self.assert_exact_paths(["status"])
        self.assert_release_tag([])

    def test_first_publication_probe_and_both_readbacks_name_the_release_tag(self):
        code, _out, err = self.run_step(PUBLISH)
        self.assertEqual(code, 0, err)
        self.assert_exact_paths(["status", ".immutable", ".published_at"])
        # The create call, then the first-publication asset list and
        # download, read the release of RELEASE_TAG.
        self.assert_release_tag(["create", "view", "download"])

    def test_rerun_probe_and_both_readbacks_name_the_release_tag(self):
        for event in RERUN_EVENTS:
            with self.subTest(event):
                (self.state / "api.log").unlink(missing_ok=True)
                (self.state / "release.log").unlink(missing_ok=True)
                self.reset_calls()
                self.runner["GITHUB_EVENT_NAME"] = event
                self.set_state(status="200", remote_tag=COMMIT)
                code, _out, err = self.run_step(PUBLISH)
                self.assertEqual(code, 0, err)
                self.assert_exact_paths(["status", ".immutable", ".published_at"])
                # The asset list and the verification
                # download read the release of RELEASE_TAG.
                self.assert_release_tag(["view", "download"])


if __name__ == "__main__":
    unittest.main()
