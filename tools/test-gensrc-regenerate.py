#!/usr/bin/env python3
"""Tests that each regenerate command of .aiqt/gensrc.json runs, and that CI runs these tests.

RegenerateTest runs each entry's regenerate command, as written, in a fresh copy of the repository
under $TMPDIR, 1 copy for each entry, and requires it to exit 0, so a command that names a mode its
tool refuses fails, and the failure message holds the command's exit status, standard output and
standard error. <version> and <sha256> take the values of site-src/release.json, and <date> the
Released line of the skill. A command whose first word is python3 runs as this interpreter with -I,
as the workflows launch Python, so no PYTHON* environment variable and no file beside the tool
steers it; any other command, such as tools/check-portable-text-sync.sh --update, runs as written,
with no shell. The copy leaves out .git and the entries of .gitignore (IGNORED, which must equal
that file's lines, each in a form that ignored_form reads as git does, or the test fails), so local
folders such as dist/ and .orch are not copied.

WorkflowPathsTest requires both triggers of .github/workflows/gensrc-regenerate.yml, the workflow
that runs this file, to list a path filter for .aiqt/gensrc.json, for this file, for that workflow,
for each path of FURTHER_INPUTS, and, for each registry entry, for each source that its sources list
declares (a file as itself, a folder, written with a trailing slash, as the folder followed by /**)
and for every repository file its command runs: the script after python3 or bash, or the command
word itself when it is a path. A python3 -m command is refused: this test runs python3 with -I, as
the workflows launch Python, and -I keeps the working folder off the module path, so such a command
could not import a module of the repository. An entry fails when its sources are not a nonempty list
of such paths, or when its command runs no such file or names a target or an option the test cannot
resolve; so does a path that holds a .. part, a backslash or a character that a path filter reads as
a pattern (* ? + [ ] !), or that is or passes through a symbolic link, since a filter on a link does
not cover the file it leads to. Each path of FURTHER_INPUTS must be a plain path or a plain folder
followed by /**, and none may match a path that the registry gives: it may not be that path, a
folder followed by /** that holds it, or a path inside a folder followed by /** that the registry
gives, so the registry, not this file, keeps the inputs it lists. The test reads the list items under
paths: of each trigger as whole lines, so a commented filter does not count, and requires them to
equal the lists that PyYAML reads there; a negated filter (one that starts with !) under either
trigger fails, since it can cancel a filter that the test requires.

GateTest parses the workflow with the UniqueKeyLoader of tools/test-workflow-launch-isolation.py, as
tools/test-portable-text-sync-workflow.py does, and requires, besides a name, exactly: the plain
top-level keys name, on, permissions and jobs, in that order; under on:, a pull_request trigger that
holds only paths and a push trigger that holds only branches, exactly [main], and paths, so
branches, types, tags, paths-ignore or any other key under either trigger, or another trigger,
fails; permissions of contents: read; and 1 job, check, that holds only runs-on: ubuntu-latest and
steps, which are exactly 3 mappings: a checkout of actions/checkout, then python3 -I
tools/check-python-version.py, then python3 -I tools/test-gensrc-regenerate.py, each with nothing
besides its name, uses or shell: bash and run. So an if: or continue-on-error on the job or on a
step, a time limit, an environment, a working folder, another job or step, or a removed or altered
run of this file fails, and the job runs this file, whose unittest.main() runs every test here.

Residuals: a mode that runs but does not regenerate its target, such as --check, passes; the drift
gate of each target holds its bytes. The copy holds no repository metadata folder, so a precondition
that reads git, such as the refusal of tools/check-portable-text-sync.sh --update to record a new
skill-source hash while a hand-maintained file is unchanged, cannot fire in the copy, and that
command can pass here and still be refused in a working tree. FURTHER_INPUTS is kept by hand for the
inputs that the registry does not list: a tool that starts to read a new input passes until that
input is added to its entry's sources or to FURTHER_INPUTS, and to the workflow. GateTest and the
paths check read the workflow as PyYAML reads it; that GitHub Actions reads it the same way is an
inference, not checked. A pull request can edit the workflow and this file together, which only
review catches. The workflow is path-filtered, so it reports nothing on a pull request outside its
paths.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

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
# The lines of .gitignore. ignored_form reads each as git does: a pattern with no slash before its end
# matches a name at any depth, one with a slash at its start or in its middle matches the path from the
# repository root, and a trailing slash matches folders only. A line in any other form, such as one that
# holds a glob character, a backslash or a leading !, fails. A change to .gitignore fails until this
# follows it.
IGNORED = (".claude/settings.local.json", ".orch", "__pycache__/", "dist/")
# The files and folders that each must have a path filter in both triggers of WORKFLOW besides those that
# the registry gives (its sources and the files its commands run): the files that the regenerate tools
# import, load or run and the inputs they read; the files that the steps of WORKFLOW run before this file
# and the input they read; the scan that this file loads its loader from; and .gitignore, which this file
# reads. Each is a plain path or a plain folder followed by /**, and none may be, hold or lie inside a path
# that the registry gives, as repeated_inputs reads them: the skill's SKILL.md and references/ are its
# sources there, so the skill folder is not listed here.
FURTHER_INPUTS = (
    "tools/web_metadata.py",
    "tools/build-site.py",
    "tools/check-install-page.py",
    "tools/check-headers.py",
    "tools/vendor/**",
    "tools/skill-version.py",
    "tools/skill-release-date.py",
    "tools/skill-release-date-client.py",
    "tools/release-notes-text.py",
    "tools/portable-text-skill-source.sha256",
    "release-notes/**",
    "site/**",
    "site-src/**",
    ".baseline/pin.toml",
    "tools/check-python-version.py",
    ".python-version",
    ISOLATION_SCAN,
    ".gitignore",
)
# The options a regenerate command may give its interpreter before the script; any other option fails.
PYTHON_OPTIONS = ("-I", "-B", "-E", "-P", "-s", "-S", "-u")
BASH_OPTIONS = ("-e", "-u", "-x", "-eu", "--norc", "--noprofile")
# The characters that a path filter reads as a pattern, and the backslash; a path that holds one fails.
PATTERN_CHARACTERS = frozenset("*?+[]!\\")
# A path filter: a list item of a paths list, as a whole line.
PATH_ITEM = re.compile(r'      - "([^"\\]+)"')
TRIGGERS = ("pull_request", "push")
# The keys of each trigger, and the branches of push.
TRIGGER_KEYS = {"pull_request": {"paths"}, "push": {"branches", "paths"}}
TOP_KEYS = ["name", "on", "permissions", "jobs"]
# The steps of the job check, in order, each besides its name: the checkout, whose uses must start with
# CHECKOUT and which holds nothing else, then the 2 runs.
CHECKOUT = "actions/checkout@"
STEPS = ({"uses": CHECKOUT},
         {"shell": "bash", "run": "python3 -I tools/check-python-version.py"},
         {"shell": "bash", "run": f"python3 -I {THIS_FILE}"})


def entries() -> list:
    return json.loads((REPO / REGISTRY).read_text(encoding="utf-8"))["generated"]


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
    repository file, or names an option or a target that does not resolve."""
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


def registry_paths(found: list, root: Path = REPO) -> list:
    """The path filters that the registry entries found give: the sources of each and the files its command
    runs. Raises ValueError, naming the entry, when an entry is not a mapping or a path does not resolve."""
    paths = []
    for index, entry in enumerate(found):
        try:
            if not isinstance(entry, dict):
                raise ValueError("it is not a mapping")
            paths.extend(source_filters(entry, root))
            paths.extend(command_files(entry.get("regenerate"), root))
        except ValueError as error:
            raise ValueError(f"entry {index}: {error}") from None
    return list(dict.fromkeys(paths))


def filter_form(path: str) -> tuple:
    """(folder, plain path) for a path filter written as a plain path or as a plain folder followed by /**, the
    forms of FURTHER_INPUTS and of registry_paths. Raises ValueError for any other form: an empty, . or .. part,
    a leading or trailing slash, a backslash or a character of PATTERN_CHARACTERS besides the final /**."""
    folder = path.endswith("/**")
    body = path[:-3] if folder else path
    if not body or any(part in ("", ".", "..") for part in body.split("/")) or PATTERN_CHARACTERS & set(body):
        raise ValueError(f"{path!r} is neither a plain path nor a plain folder followed by /**")
    return folder, body


def overlaps(first: str, second: str) -> bool:
    """Whether path filters first and second, as filter_form reads them, can match a common path: they name the
    same path, or one is a folder followed by /** and the other names that folder or a path inside it."""
    (first_folder, first_body), (second_folder, second_body) = filter_form(first), filter_form(second)
    return (first_body == second_body or (first_folder and second_body.startswith(first_body + "/"))
            or (second_folder and first_body.startswith(second_body + "/")))


def repeated_inputs(found: list, root: Path = REPO, further: tuple = FURTHER_INPUTS) -> list:
    """Each path of further that overlaps a path that the registry entries found give: the same path, a folder
    followed by /** that holds it, or a path inside a folder followed by /** that the registry gives. Raises
    ValueError when a path of further is not in a form that filter_form reads."""
    given = registry_paths(found, root)
    return [path for path in further if any(overlaps(path, other) for other in given)]


def parse(text: str) -> dict:
    """The workflow, parsed with UniqueKeyLoader. Raises ValueError for a character other than a line feed
    outside printable ASCII, text that is not 1 YAML document that the loader accepts, or top-level keys
    other than the plain keys of TOP_KEYS in that order."""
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
    return listed


def required_paths(found: list, root: Path = REPO) -> list:
    """The path filters that each trigger must list: the registry, this file, the workflow, each path of
    FURTHER_INPUTS, and the paths that the registry entries found give."""
    return list(dict.fromkeys([REGISTRY, THIS_FILE, WORKFLOW, *FURTHER_INPUTS, *registry_paths(found, root)]))


def missing_paths(text: str, found: list, root: Path = REPO) -> list:
    """(trigger, path) for each path of required_paths that a trigger of the workflow text does not list.
    Raises ValueError when an entry gives a path that does not resolve, or workflow_filters refuses the text."""
    required = required_paths(found, root)
    listed = workflow_filters(text)
    return [(trigger, path) for trigger in TRIGGERS for path in required if path not in listed[trigger]]


def gate_problems(doc: dict) -> list:
    """What keeps the parsed workflow from being exactly the gate: a name, permissions of exactly contents:
    read, and exactly 1 job, check, holding only runs-on: ubuntu-latest and steps, which are exactly the 3
    mappings of STEPS in order, each besides its name, the checkout's uses starting with CHECKOUT."""
    problems = []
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
            held = set(rest) == {"uses"} and isinstance(rest["uses"], str) and rest["uses"].startswith(CHECKOUT)
        else:
            held = rest == wanted
        if not held:
            problems.append(f"step {index} holds {rest!r}, not exactly {wanted!r}")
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


def edited(text: str, old: str, new: str) -> str:
    if old not in text:
        raise AssertionError(f"{old!r} is not in the workflow")
    return text.replace(old, new, 1)


class RegenerateTest(unittest.TestCase):

    def setUp(self):
        # The commands that assert_runs has been called with in this test, in the order of the calls.
        self.runs = []

    def test_ignored_matches_gitignore(self):
        lines = [line.strip() for line in (REPO / ".gitignore").read_text(encoding="utf-8").split("\n")]
        self.assertEqual(sorted(line for line in lines if line and not line.startswith("#")), sorted(IGNORED))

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
        found = entries()
        self.assertTrue(found)
        release = json.loads((REPO / "site-src/release.json").read_text(encoding="utf-8"))
        skill = (REPO / "cleanlanguage/skills/cleanlanguage/SKILL.md").read_text(encoding="utf-8")
        released = re.search(r"^Released: (\d{4}-\d{2}-\d{2})", skill, re.MULTILINE | re.ASCII)
        self.assertIsNotNone(released)
        values = {"<version>": release["version"], "<sha256>": release["checksum"], "<date>": released.group(1)}
        for index, entry in enumerate(found):
            command = entry["regenerate"]
            for placeholder, value in values.items():
                command = command.replace(placeholder, value)
            with self.subTest(index=index, target=entry["target"], command=command):
                self.assert_runs(command)
        # assert_runs was called with the command of each entry of a fresh read of the registry, its placeholders
        # filled, in registry order: a skipped call, a shortened loop or another command fails here.
        expected = []
        for entry in entries():
            command = entry["regenerate"]
            for placeholder, value in values.items():
                command = command.replace(placeholder, value)
            expected.append(command)
        self.assertTrue(expected)
        self.assertEqual(self.runs, expected)

    def test_control_refused_command_fails(self):
        # Negative control: a command that names a mode its tool refuses fails the same runner, and the failure
        # message holds the exit status and the tool's standard error.
        with self.assertRaises(self.failureException) as caught:
            self.assert_runs("python3 tools/build-portable-text.py --embed")
        self.assertIn(" exited 1\n", str(caught.exception))
        self.assertIn("unknown arguments --embed", str(caught.exception))

    def assert_runs(self, command: str):
        """Runs command in a fresh copy of the repository, a first word python3 as this interpreter with -I, and
        fails unless it exits 0."""
        self.runs.append(command)
        argv = shlex.split(command)
        if argv[:1] == ["python3"]:
            argv = [sys.executable, "-I", *argv[1:]]
        with tempfile.TemporaryDirectory() as name:
            root = Path(name) / "repo"
            shutil.copytree(REPO, root, symlinks=True, ignore=ignore)
            run = subprocess.run(argv, cwd=root, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                 timeout=600)
        self.assertEqual(run.returncode, 0, f"{argv!r} exited {run.returncode}\n--- stdout ---\n"
                                            f"{run.stdout}\n--- stderr ---\n{run.stderr}")


class WorkflowPathsTest(unittest.TestCase):

    def test_each_further_input_exists(self):
        for path in FURTHER_INPUTS:
            with self.subTest(path=path):
                self.assertTrue((REPO / path.removesuffix("/**")).exists(), path)

    def test_each_trigger_covers_the_registry_its_tools_and_their_inputs(self):
        text = (REPO / WORKFLOW).read_text(encoding="utf-8")
        found = entries()
        self.assertTrue(found)
        self.assertEqual(missing_paths(text, found), [])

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
        # registry path does not; and a path in a form that filter_form does not read fails closed.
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
            with self.subTest(path=path), self.assertRaises(ValueError):
                repeated_inputs(entries(), REPO, FURTHER_INPUTS + (path,))

    def test_control_gitignore_is_required(self):
        # Negative control: without its .gitignore filters, the workflow fails the pin in both triggers.
        text = (REPO / WORKFLOW).read_text(encoding="utf-8").replace('      - ".gitignore"\n', "")
        self.assertEqual(missing_paths(text, entries()), [("pull_request", ".gitignore"), ("push", ".gitignore")])

    def test_control_registry_test_and_workflow_are_required(self):
        # Negative control: without its filters for the registry, this file and the workflow, the workflow fails
        # the pin for each of them in both triggers.
        pinned = (".aiqt/gensrc.json", "tools/test-gensrc-regenerate.py", ".github/workflows/gensrc-regenerate.yml")
        text = (REPO / WORKFLOW).read_text(encoding="utf-8")
        for path in pinned:
            line = f'      - "{path}"\n'
            self.assertEqual(text.count(line), 2, path)
            text = text.replace(line, "")
        self.assertEqual(missing_paths(text, entries()), [(trigger, path) for trigger in TRIGGERS for path in pinned])

    def test_control_each_registry_source_is_required(self):
        # Negative control: without its filters for a source that only the registry gives, a file and a folder,
        # the workflow fails the pin for each in both triggers.
        pinned = ("cleanlanguage/skills/cleanlanguage/SKILL.md", "cleanlanguage/skills/cleanlanguage/references/**")
        self.assertTrue(set(pinned) <= set(registry_paths(entries())))
        self.assertFalse(set(pinned) & set(FURTHER_INPUTS))
        text = (REPO / WORKFLOW).read_text(encoding="utf-8")
        for path in pinned:
            line = f'      - "{path}"\n'
            self.assertEqual(text.count(line), 2, path)
            text = text.replace(line, "")
        self.assertEqual(missing_paths(text, entries()), [(trigger, path) for trigger in TRIGGERS for path in pinned])

    def test_control_each_entry_pins_the_files_its_command_runs(self):
        # Negative control: each entry must name a repository file that it runs, wherever it lies, and an
        # entry whose command runs none, runs a python3 -m module, or names a target or an option that does
        # not resolve, fails closed.
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            for path in ("scripts/regen.py", "tools/mod.py", "tools/pkg/__main__.py", "tools/sub/regen.sh",
                         "tools/build-portable-text.py"):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text("", encoding="utf-8")
            for command, files in (("python3 scripts/regen.py", ["scripts/regen.py"]),
                                   ("python3 -I -B tools/mod.py --write", ["tools/mod.py"]),
                                   ("bash -e tools/sub/regen.sh --update", ["tools/sub/regen.sh"]),
                                   ("./tools/sub/regen.sh", ["tools/sub/regen.sh"])):
                with self.subTest(command=command):
                    self.assertEqual(command_files(command, root), files)
            for command in ("", "python3 -c pass", "bash -c 'cd tools && ./sub/regen.sh'", "python3 -m json.tool",
                            "python3 -m tools.mod", "python3 -I -m tools.pkg --write",
                            "python3 -X utf8 scripts/regen.py", "python3 scripts/absent.py", "python3 ../regen.py",
                            "python3 tools/../scripts/regen.py", "python3 scripts/*.py", "make site", "python3", None):
                with self.subTest(command=command):
                    with self.assertRaises(ValueError):
                        command_files(command, root)
            text = (REPO / WORKFLOW).read_text(encoding="utf-8")
            listed = {"regenerate": "python3 tools/build-portable-text.py", "sources": ["tools/build-portable-text.py"]}
            self.assertEqual(missing_paths(text, [listed, {"regenerate": "python3 scripts/regen.py",
                                                           "sources": ["tools/build-portable-text.py"]}], root),
                             [("pull_request", "scripts/regen.py"), ("push", "scripts/regen.py")])
            for entry in ({"regenerate": "python3 -c pass", "sources": ["tools/build-portable-text.py"]},
                          {"regenerate": "python3 -m tools.mod", "sources": ["tools/build-portable-text.py"]},
                          {"sources": ["tools/build-portable-text.py"]}, "python3 tools/build-portable-text.py"):
                with self.subTest(entry=entry), self.assertRaises(ValueError):
                    missing_paths(text, [listed, entry], root)

    def test_control_each_entry_pins_its_sources(self):
        # Negative control: each source that an entry declares, a file or a folder, must be a filter of both
        # triggers, and sources that are not a nonempty list of plain repository paths fail closed.
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            for path in ("docs/new-input.md", "docs/inputs/a.md", "tools/build-portable-text.py"):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text("", encoding="utf-8")
            text = (REPO / WORKFLOW).read_text(encoding="utf-8")
            entry = {"regenerate": "python3 tools/build-portable-text.py",
                     "sources": ["docs/new-input.md", "docs/inputs/", "tools/build-portable-text.py"]}
            added = ("docs/new-input.md", "docs/inputs/**")
            self.assertEqual(missing_paths(text, [entry], root),
                             [(trigger, path) for trigger in TRIGGERS for path in added])
            for sources in (None, [], "docs/new-input.md", [1], ["docs/absent.md"], ["docs/inputs"],
                            ["docs/new-input.md/"], ["../docs/new-input.md"], ["/docs/new-input.md"], ["docs/*.md"],
                            ["docs/inputs/**"], ["!docs/new-input.md"]):
                with self.subTest(sources=sources), self.assertRaises(ValueError):
                    missing_paths(text, [{"regenerate": "python3 tools/build-portable-text.py", "sources": sources}],
                                  root)

    def test_control_a_symbolic_link_does_not_count_as_a_repository_file(self):
        # Negative control: a path that is, or passes through, a symbolic link fails, whether the link leads
        # inside the repository or outside it, as a command target and as a source.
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
                self.assertEqual(missing_paths(head + commented + tail, entries()),
                                 [("push", "tools/web_metadata.py")])

    def test_control_a_negated_or_unread_filter_fails(self):
        # Negative control: a negated filter, which can cancel a required one, fails in any form and at any place
        # in either trigger, and so does a filter written in a form that the whole-line reading does not read.
        text = (REPO / WORKFLOW).read_text(encoding="utf-8")
        last = '      - ".gitignore"\n'
        self.assertEqual(text.count(last), 2)
        head, _, tail = text.rpartition(last)
        for added in ('      - "!tools/build-portable-text.py"\n', "      - '!tools/build-portable-text.py'\n",
                      "      - !tools/build-portable-text.py\n", '      - "!**"\n', "      - 'tools/extra.py'\n"):
            for mutated in (head + last + added + tail, edited(text, last, last + added)):
                with self.subTest(added=added, mutated=mutated == head + last + added + tail):
                    with self.assertRaises(ValueError):
                        missing_paths(mutated, entries())


class GateTest(unittest.TestCase):
    PULL = "  pull_request:\n"
    MAIN = "      - main\n"
    RUNS_ON = "    runs-on: ubuntu-latest\n"
    RUN = f"        run: python3 -I {THIS_FILE}\n"
    VERSION = ("      - name: Check that python3 is the release that .python-version names\n"
               "        shell: bash\n        run: python3 -I tools/check-python-version.py\n")

    def text(self) -> str:
        return (REPO / WORKFLOW).read_text(encoding="utf-8")

    def test_the_workflow_is_exactly_the_gate(self):
        text = self.text()
        self.assertEqual(sorted(workflow_filters(text)), sorted(TRIGGERS))
        self.assertEqual(gate_problems(parse(text)), [])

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
        # another job, a removed, reordered or altered run, or wider permissions each fail.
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
                         ("        uses: actions/checkout@", "        with:\n          ref: other\n"
                                                           "        uses: actions/checkout@")):
            with self.subTest(new=new):
                self.assertNotEqual(gate_problems(parse(edited(text, old, new))), [])
        swapped = edited(text, self.VERSION + "\n", "")
        swapped = edited(swapped, self.RUN, self.RUN + "\n" + self.VERSION)
        self.assertNotEqual(gate_problems(parse(swapped)), [])


if __name__ == "__main__":
    unittest.main()
