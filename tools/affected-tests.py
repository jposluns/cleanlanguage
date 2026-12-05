#!/usr/bin/env python3
"""List, and with --run run, the command lines of tools/run_all_checks.sh that a change can affect.

Units. A unit is a line of tools/run_all_checks.sh that starts with "run " outside the function
plugin_manifests, and its name is the text after "run ", the command line, as
tools/test-run-all-checks.py reads it, so no second list of the checks exists. The unit's script is
the tools/ file that its command runs: the third word after "python3 -I", the second word after
"bash", or a first word that starts with tools/. The unit plugin_manifests has no script; its inputs
are the path words of the function body, each a word that holds a "/" or is ".", once a leading "./"
is dropped. A command line that repeats, or a runner that cannot be read, is a usage error.

Change set. The union of git diff --name-only BASE...HEAD, the staged and the unstaged changes, and
the untracked files that the repository's own .gitignore files and info/exclude do not ignore, each
with renames split into a delete and an add, so both names count. --base defaults to origin/main
and must name a commit; a value that starts with "-" is refused. A deleted file keeps its kind: an
extensionless one is read at the merge base to see whether it is code. Every git call runs with
git's local environment removed (GIT_LOCAL_VARS and each GIT_CONFIG_KEY_<n> and
GIT_CONFIG_VALUE_<n>), with a time bound of GIT_TIMEOUT seconds. Before any git call the selector
refuses, with exit 2, when a variable of REFUSED_GIT_VARS, or a GIT_CONFIG_KEY_<n> or
GIT_CONFIG_VALUE_<n>, is set, since the checks it runs would inherit it; the message says to unset
it. A changed path that is not valid UTF-8 or that holds a control character (U+0000 to U+001F,
U+007F to U+009F) or a line or paragraph separator is a usage error, exit 2, as is an unknown
config key or a config entry that names no unit.

Files. Code is a file whose name ends in .py or .sh, or an extensionless file whose first line is a
python, bash or sh shebang. The readers are the code files of the tree, found by a walk that skips
.git and __pycache__ folders and symbolic links, each read up to MAX_BYTES. A path reference to a
file is its repository-relative path, or its basename when that holds an extension, with no letter,
digit, underscore or hyphen next to it (and no "." or "/" before the relative path); a bare word is
no reference. A reader loads a code file when its Python syntax tree imports a module whose name is
the file's stem, when it holds a dynamic loader call (DYNAMIC_LOADERS) and a string constant whose
last path part is the file's basename or stem, when a bash source or . names its basename, or when
its text holds a path reference to it, as a subprocess or command word does.

Rules, each a function in RULES, which an internal disabled= parameter can turn off for a test:

- r1 command: a changed path that is a word of a unit's command after its script, or an input of
  plugin_manifests, or a path inside a folder that such a word names, selects that unit.
- r2 code dependency: a changed code file, and each reader that loads a traced code file, up to
  DEPTH hops, is traced; a unit whose script is traced at hop 1 or more, or that is the changed
  file itself and no test-* file, is selected.
- r3 data path: a changed file that is not code traces each reader whose text holds a path
  reference to it, at hop 1, and r2 goes on from there within the same DEPTH.
- r4 changed test: a changed test-* file that is a unit's script selects that unit.
- r5 whole-tree scanner: a unit whose script calls glob, rglob, iglob, walk (other than ast.walk),
  listdir, scandir or iterdir, holds a string constant ls-files, ls-tree or grep, or, in bash,
  runs find, ls, git ls-files, git grep or grep -r, or holds a path word with a glob character,
  is selected for every change set that holds a path; so is plugin_manifests, which validates
  the repository root. A script whose code does not parse counts as a scanner. The config lists
  these units with reasons; the selector selects the union of that list and what the scan finds,
  and its test requires the 2 to be equal.
- r6 whole suite: a change to a path of the config's whole_suite list (the runner, the selector,
  its config, and the roster module, parallel driver, policy and weights that later pull requests
  add) selects every unit.
- r7 fail closed: a changed path that r1 to r4 trace to no unit selects every unit, naming the
  path. r5 traces nothing, since a scanner selected for every change covers no particular path.

Output. The selected command lines in roster order, 1 per line, then on standard error 1 summary
line. --verbose adds the reasons, each on a line of its own that starts with 4 spaces and a #, under
its command line; --json prints 1 JSON object instead. Listing exit: 0, or 2 on a usage or git error.

--run. The interface of the select mode that the plan gives the runner, written here before that
mode exists: with RUN_ALL_CHECKS_SELECT naming a file of command lines and RUN_ALL_CHECKS_STATUS a
status file, the runner writes "mode<TAB>select-v1" first, then for each unit in order
"seen<TAB>CMD", and for each selected one "result<TAB>CMD<TAB>RC<TAB>SECONDS", and exits 3 when
every selected command passed and 1 otherwise. A runner whose text does not name both variables
has no select mode, and --run refuses it with exit 2. --run runs the selected units that are not
exclusive in up to --jobs shards (default: a twelfth of the usable cores, at least 1 and at most
MAX_DEFAULT_JOBS), dealt in roster order, each 1 bash tools/run_all_checks.sh with its own TMPDIR
outside the checkout, its own select, status and log files, standard input /dev/null and its own
process group; then the exclusive units of the config (the live release checksum check, which
calls gh over the network, and the 2 checks that make temporary worktrees) in 1 shard of their own
after every other shard has ended. Each shard runs within --timeout seconds, after which its
process group is killed. A shard counts only when its exit is 1 or 3, its first record is the mode
record, its seen records are every unit once in roster order, it holds 1 result for each unit it
was given and none for any other, and its exit agrees with its results; any unit without such a
result is reported GATE-NOT-RUN. --run exits 0 when every selected unit has a result of 0, or when
an empty change set selects nothing, 1 when any failed or did not run, and 2 when it refuses,
before any shard starts. SIGINT and SIGTERM kill
every shard's process group and end the run with exit 1. The PR3 driver of the plan is to take over
the sharding; until then this is the plan's verdict on a dealt plan with no weights.

Residual: a reference built at run time (a name assembled from pieces, a path held in a variable of
another file, a folder walk outside the scanned calls), a chain longer than DEPTH hops when another
route covers the changed path, a file read through another file that is no code, and a check that
reads a file only through PATH lookup are not traced; r7 catches such a path only when nothing else
traces it. Read-only in listing and --json modes, standard library only, no network.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNNER = "tools/run_all_checks.sh"
CONFIG = "tools/affected-tests.json"
DEPTH = 3
MAX_BYTES = 4 * 1024 * 1024
GIT_TIMEOUT = 60
DEFAULT_TIMEOUT = 3600
MAX_DEFAULT_JOBS = 8
RUN_LINE = re.compile(r"run (.+)")
CONFIG_KEYS = ("whole_suite", "scanners", "exclusive")
# Variables that make git read another repository, work tree, index, object store, namespace or
# configuration; with one set, the change set and every check that --run starts could read
# something other than this checkout, so the selector refuses rather than strips them.
REFUSED_GIT_VARS = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
                    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_COMMON_DIR", "GIT_NAMESPACE",
                    "GIT_CONFIG", "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT")
GIT_CONFIG_PAIR = re.compile(r"GIT_CONFIG_(?:KEY|VALUE)_[0-9]+")
# git's local environment, removed from every git call this selector makes.
GIT_LOCAL_VARS = REFUSED_GIT_VARS + ("GIT_IMPLICIT_WORK_TREE", "GIT_GRAFT_FILE", "GIT_NO_REPLACE_OBJECTS",
                                     "GIT_REPLACE_REF_BASE", "GIT_PREFIX", "GIT_SHALLOW_FILE")
DYNAMIC_LOADERS = {"import_module", "spec_from_file_location", "SourceFileLoader", "run_path",
                   "run_module", "load_source", "__import__", "spec_from_loader", "load_module"}
SCAN_CALLS = {"glob", "rglob", "iglob", "walk", "listdir", "scandir", "iterdir"}
SCAN_WORDS = {"ls-files", "ls-tree", "grep"}
BASH_SCAN = re.compile(r"(?:^|[\s;&|(`])(?:find|ls)\s|\bls-files\b|\bls-tree\b|\bgit\s+grep\b"
                       r"|\bgrep\s+-[A-Za-z]*[rR]")
BASH_GLOB_WORD = re.compile(r"[^\s\"'=]*/[^\s\"']*[*?][^\s\"']*|[^\s\"'=]*[*?][^\s\"']*/[^\s\"']*")
SOURCE_RE = re.compile(r"(?:^|[;&|({!]|\bthen|\bdo|\belse)\s*(?:source|\.)\s+([^\n;&|]*)", re.MULTILINE)
NAME_RE = re.compile(r"[A-Za-z0-9_.\-]+")
WORD = r"A-Za-z0-9_\-"
UNSAFE = frozenset(map(chr, [*range(0x20), *range(0x7F, 0xA0), 0x2028, 0x2029]))


class UsageError(Exception):
    """A refusal: the selector prints it and exits 2."""


def default_jobs(cpus=None):
    """A twelfth of the usable cores, at least 1 and at most MAX_DEFAULT_JOBS."""
    if cpus is None:
        try:
            cpus = len(os.sched_getaffinity(0))
        except (AttributeError, OSError):
            cpus = os.cpu_count() or 1
    return max(1, min(MAX_DEFAULT_JOBS, cpus // 12))


def refused_git_vars(environ=None):
    """The set variables that make the selector refuse, sorted."""
    environ = os.environ if environ is None else environ
    return sorted(k for k in environ if k in REFUSED_GIT_VARS or GIT_CONFIG_PAIR.fullmatch(k))


def git(root, *args, check=True):
    """Standard output of 1 git call in root, as bytes, without git's local environment."""
    env = {k: v for k, v in os.environ.items() if k not in GIT_LOCAL_VARS and not GIT_CONFIG_PAIR.fullmatch(k)}
    env["GIT_NO_REPLACE_OBJECTS"] = "1"
    try:
        proc = subprocess.run(["git", "-C", str(root), *args], capture_output=True, env=env,
                              stdin=subprocess.DEVNULL, timeout=GIT_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise UsageError(f"cannot run git {' '.join(args)}: {exc}") from None
    if check and proc.returncode != 0:
        raise UsageError(f"git {' '.join(args)} failed (exit {proc.returncode}): "
                         f"{' '.join(proc.stderr.decode(errors='replace').split())[:300]}")
    return proc if not check else proc.stdout


def zlist(raw):
    return [p for p in raw.decode("utf-8", errors="surrogateescape").split("\0") if p]


def escaped(path):
    return repr(path.encode("utf-8", "surrogateescape"))[2:-1]


def check_paths(paths):
    """UsageError for the first path, in sorted order, that is not safe to list or to write."""
    for path in sorted(paths):
        try:
            path.encode("utf-8")
        except UnicodeEncodeError:
            raise UsageError(f"the changed path {escaped(path)} is not valid UTF-8; rename it") from None
        if UNSAFE.intersection(path):
            raise UsageError(f"the changed path {escaped(path)} holds a control character or a line or "
                             "paragraph separator; rename it")


def change_set(root, base):
    """(changed paths, old texts of deleted paths) against base, as the docstring says."""
    if not base or base.startswith("-"):
        raise UsageError(f"--base {base!r} is not a revision (a value that starts with '-' is refused)")
    base_sha = git(root, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{base}^{{commit}}").decode().strip()
    merge_base = git(root, "merge-base", base_sha, "HEAD").decode().strip()
    paths = set(zlist(git(root, "diff", "--name-only", "--no-renames", "-z", f"{base_sha}...HEAD")))
    paths.update(zlist(git(root, "diff", "--name-only", "--no-renames", "-z")))
    paths.update(zlist(git(root, "diff", "--name-only", "--no-renames", "-z", "--cached")))
    excludes = ["--exclude-per-directory=.gitignore"]
    info = git(root, "rev-parse", "--git-path", "info/exclude").decode("utf-8", "surrogateescape").strip()
    info_path = Path(root) / info
    if info_path.is_file():
        excludes.append(f"--exclude-from={info_path}")
    paths.update(zlist(git(root, "ls-files", "-z", "--others", *excludes)))
    check_paths(paths)
    old = {}
    for path in sorted(paths):
        if not (Path(root) / path).exists() and not (Path(root) / path).is_symlink():
            proc = git(root, "show", f"{merge_base}:{path}", check=False)
            if proc.returncode == 0:
                old[path] = decode(proc.stdout[:MAX_BYTES])
    return sorted(paths), old


def decode(data):
    if data is None or b"\0" in data[:8192]:
        return None
    return data.decode("utf-8", errors="replace")


def read_text(path):
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_BYTES:
            return None
        return decode(path.read_bytes())
    except OSError:
        return None


def basename(path):
    return path.rsplit("/", 1)[-1]


def stem(path):
    name = basename(path)
    return name[:name.rindex(".")] if "." in name[1:] else name


def kind(path, text):
    """python, bash, or None for a file that is no code."""
    name = basename(path)
    if name.endswith(".py"):
        return "python"
    if name.endswith(".sh"):
        return "bash"
    if "." in name[1:] or not text or not text.startswith("#!"):
        return None
    first = text.split("\n", 1)[0]
    if "python" in first:
        return "python"
    if re.search(r"\b(?:ba)?sh\b", first):
        return "bash"
    return None


def is_test(path):
    return basename(path).startswith("test-")


def ref_re(path):
    """A path reference to path, as the docstring defines it."""
    alts = [rf"(?<![{WORD}./]){re.escape(path)}"]
    name = basename(path)
    if "." in name[1:] and name != path:
        alts.append(rf"(?<![{WORD}]){re.escape(name)}")
    return re.compile(rf"(?:{'|'.join(alts)})(?![{WORD}])")


def code_part(line):
    """A bash line before its comment: a # at the start or after white space, outside quotes."""
    quote = None
    for index, char in enumerate(line):
        if quote:
            quote = None if char == quote else quote
        elif char in "'\"":
            quote = char
        elif char == "#" and (index == 0 or line[index - 1].isspace()):
            return line[:index]
    return line


class Reader:
    """What 1 code file loads and whether it scans the tree."""

    def __init__(self, path, text, file_kind):
        self.path, self.text, self.kind = path, text, file_kind
        self.imports, self.consts, self.dynamic, self.sources = set(), set(), False, set()
        self.scans = []
        if file_kind == "python":
            self._python()
        else:
            self._bash()

    def _python(self):
        try:
            tree = ast.parse(self.text)
        except (SyntaxError, ValueError):
            self.scans.append("its code does not parse, so it is read as a scanner")
            return
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.imports.update(alias.name.split("."))
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    self.imports.update(node.module.split("."))
                self.imports.update(alias.name for alias in node.names)
            elif isinstance(node, ast.Call):
                func = node.func
                called = func.id if isinstance(func, ast.Name) else getattr(func, "attr", None)
                if called in DYNAMIC_LOADERS:
                    self.dynamic = True
                # ast.walk walks a syntax tree, not a folder.
                owner = func.value.id if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) else None
                if called in SCAN_CALLS and not (called == "walk" and owner == "ast"):
                    self.scans.append(f"calls {called}")
            elif isinstance(node, ast.Constant) and isinstance(node.value, str) and len(node.value) < 256:
                self.consts.add(node.value.rstrip("/").rsplit("/", 1)[-1])
                if node.value in SCAN_WORDS:
                    self.scans.append(f"runs {node.value}")

    def _bash(self):
        for match in SOURCE_RE.finditer(self.text):
            self.sources.update(NAME_RE.findall(match.group(1)))
        for line in self.text.split("\n"):
            code = code_part(line).replace("$?", "").replace("$*", "")
            found = BASH_SCAN.search(code)
            if found:
                self.scans.append(f"runs {found.group(0).strip(' ;&|(`')}")
            elif BASH_GLOB_WORD.search(code):
                self.scans.append("holds a path word with a glob character")

    def loads(self, target, target_kind):
        """Whether this file loads the code file target, or names the file target, by the docstring's rules."""
        if target == self.path:
            return False
        if target_kind == "python" and self.kind == "python":
            if stem(target) in self.imports:
                return True
            if self.dynamic and (stem(target) in self.consts or basename(target) in self.consts):
                return True
        if target_kind == "bash" and self.kind == "bash" and basename(target) in self.sources:
            return True
        return basename(target) in self.text and ref_re(target).search(self.text) is not None


def walk_files(root):
    """Repository-relative paths of the regular files of the tree, sorted."""
    found = []
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in (".git", "__pycache__")
                         and not os.path.islink(os.path.join(folder, d)))
        for name in files:
            full = os.path.join(folder, name)
            if not os.path.islink(full):
                found.append(os.path.relpath(full, root).replace(os.sep, "/"))
    return sorted(found)


def parse_runner(text):
    """(units, plugin_manifests body) of the runner text: each unit a dict of its command, script and words."""
    units, body, inside, seen = [], [], False, set()
    for line in text.split("\n"):
        if line.startswith("plugin_manifests() {"):
            inside = True
        elif inside and line == "}":
            inside = False
        elif inside:
            body.append(line)
        else:
            m = RUN_LINE.fullmatch(line)
            if m:
                cmd = m.group(1)
                if cmd in seen:
                    raise UsageError(f"the command line {cmd!r} repeats in {RUNNER}")
                seen.add(cmd)
                units.append(cmd)
    return units, "\n".join(body)


def script_of(cmd):
    """(script, the words after it) of a command line, or (None, []) for plugin_manifests."""
    words = cmd.split()
    if words[:2] == ["python3", "-I"] and len(words) > 2:
        return words[2], words[3:]
    if words[0] == "bash" and len(words) > 1:
        return words[1], words[2:]
    if words[0].startswith("tools/"):
        return words[0], words[1:]
    return None, []


def norm(word):
    while word.startswith("./"):
        word = word[2:]
    return word.rstrip("/") or "."


class Tree:
    """The units, readers and config of a tree."""

    def __init__(self, root, old_texts=None):
        self.root = Path(root)
        text = read_text(self.root / RUNNER)
        if text is None:
            raise UsageError(f"cannot read {RUNNER}")
        self.runner_text = text
        commands, body = parse_runner(text)
        self.units = []
        for cmd in commands:
            script, rest = script_of(cmd)
            if script is None:
                words = sorted({norm(w.strip("\"'")) for w in re.findall(r"[^\s|;&()]+", body)
                                if ("/" in w or w == ".") and "$" not in w})
                inputs = [w for w in words if w != "." and (self.root / w).exists()]
                self.units.append({"command": cmd, "script": None, "inputs": inputs, "root_input": "." in words})
            else:
                inputs = [norm(w) for w in rest if not w.startswith("-") and (self.root / norm(w)).exists()]
                self.units.append({"command": cmd, "script": script, "inputs": inputs, "root_input": False})
        self.commands = [u["command"] for u in self.units]
        self.kinds, self.readers = {}, {}
        for rel in walk_files(self.root):
            name = basename(rel)
            maybe_code = name.endswith((".py", ".sh")) or "." not in name[1:]
            text = read_text(self.root / rel) if maybe_code else None
            file_kind = kind(rel, text)
            self.kinds[rel] = file_kind
            # The runner names every unit's script and inputs, which r1, r2 and r4 read from its
            # run lines; as a reader it would trace every change to it.
            if file_kind and rel != RUNNER:
                self.readers[rel] = Reader(rel, text, file_kind)
        for rel, old in (old_texts or {}).items():
            self.kinds.setdefault(rel, kind(rel, old))
        self.config = self._config()
        self._loaders = {}

    def _config(self):
        try:
            raw = (self.root / CONFIG).read_text(encoding="utf-8")
            data = json.loads(raw, object_pairs_hook=_no_duplicates)
        except (OSError, ValueError) as exc:
            raise UsageError(f"cannot read {CONFIG}: {exc}") from None
        if not isinstance(data, dict) or sorted(data) != sorted(CONFIG_KEYS):
            raise UsageError(f"{CONFIG} must be an object with exactly the keys {', '.join(CONFIG_KEYS)}")
        for key in CONFIG_KEYS:
            entries = data[key]
            if not isinstance(entries, dict) or not all(isinstance(v, str) and v.strip() for v in entries.values()):
                raise UsageError(f"{CONFIG}: {key} must map each entry to a reason")
            if key != "whole_suite":
                stale = sorted(set(entries) - set(self.commands))
                if stale:
                    raise UsageError(f"{CONFIG}: {key} names {stale!r}, which no run line of {RUNNER} is")
        return data

    def kind_of(self, rel):
        return self.kinds.get(rel) or kind(rel, None)

    def loaders(self, target):
        """The readers that load or name target, sorted."""
        if target not in self._loaders:
            target_kind = self.kind_of(target)
            self._loaders[target] = sorted(r for r, reader in self.readers.items() if reader.loads(target, target_kind))
        return self._loaders[target]

    def scanners(self):
        """{command: evidence} of the units that r5's structural scan finds."""
        found = {}
        for unit in self.units:
            if unit["root_input"]:
                found[unit["command"]] = "it validates the repository root"
                continue
            reader = self.readers.get(unit["script"])
            if reader is not None and reader.scans:
                found[unit["command"]] = f"{unit['script']} {reader.scans[0]}"
        return found


def _no_duplicates(pairs):
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError(f"a key repeats: {sorted({k for k in keys if keys.count(k) > 1})!r}")
    return dict(pairs)


def _inside(path, word):
    return path == word or path.startswith(word + "/")


def rule_command(tree, changed, ctx):
    """r1: a changed path named by a word of a unit's command after its script, or inside such a folder."""
    for path in changed:
        for unit in tree.units:
            for word in unit["inputs"]:
                if _inside(path, word):
                    ctx.select(unit["command"], "r1", f"{path} is named by its command word {word}", path)


def trace(tree, changed, ctx, disabled):
    """r2 and r3: the files traced from each changed path, as {path: {file: (hop, rule)}}."""
    traced = {}
    for path in changed:
        hops = {path: (0, None)}
        frontier = [path]
        for hop in range(1, DEPTH + 1):
            nxt = []
            for seed in frontier:
                rule = "r2" if tree.kind_of(seed) else "r3"
                if rule in disabled:
                    continue
                for reader in tree.loaders(seed):
                    if reader not in hops:
                        hops[reader] = (hop, rule)
                        nxt.append(reader)
            frontier = nxt
        traced[path] = hops
    return traced


def rule_dependency(tree, changed, ctx):
    """r2 and r3: a unit whose script a changed path reaches within DEPTH hops."""
    for path, hops in ctx.traced.items():
        for unit in tree.units:
            script = unit["script"]
            if script not in hops:
                continue
            hop, rule = hops[script]
            if hop == 0:
                if not is_test(script) and tree.kind_of(script) and "r2" not in ctx.disabled:
                    ctx.select(unit["command"], "r2", f"its script {script} changed", path)
            elif rule not in ctx.disabled:
                ctx.select(unit["command"], rule, f"{script} reaches {path} in {hop} hop{'s' if hop > 1 else ''}", path)


def rule_changed_test(tree, changed, ctx):
    """r4: a changed test-* file that is a unit's script selects that unit."""
    for path in changed:
        for unit in tree.units:
            if unit["script"] == path and is_test(path):
                ctx.select(unit["command"], "r4", f"its test {path} changed", path)


def rule_scanner(tree, changed, ctx):
    """r5: the whole-tree scanners, selected for every change set that holds a path."""
    if not changed:
        return
    found = dict(tree.scanners())
    for cmd, why in tree.config["scanners"].items():
        found.setdefault(cmd, why)
    for cmd, why in found.items():
        ctx.select(cmd, "r5", f"it scans the tree ({why}), so it is selected for every change", None)


def rule_whole_suite(tree, changed, ctx):
    """r6: a change to a path of the whole_suite list selects every unit."""
    if "r6" in ctx.disabled:
        return
    for path in changed:
        if path in tree.config["whole_suite"]:
            ctx.whole.append(f"r6: {path} changed: {tree.config['whole_suite'][path]}")


def rule_fail_closed(tree, changed, ctx):
    """r7: a changed path that r1 to r4 trace to no unit selects every unit."""
    if "r7" in ctx.disabled:
        return
    for path in changed:
        if path not in ctx.covered and path not in tree.config["whole_suite"]:
            ctx.whole.append(f"r7: {path} is traced to no unit, so the selector fails closed")


RULES = {
    "r1": rule_command,
    "r2": rule_dependency,
    "r3": rule_dependency,
    "r4": rule_changed_test,
    "r5": rule_scanner,
    "r6": rule_whole_suite,
    "r7": rule_fail_closed,
}


class Context:
    def __init__(self, disabled):
        self.disabled = frozenset(disabled)
        self.reasons, self.covered, self.whole, self.traced = {}, set(), [], {}

    def select(self, cmd, rule, why, path):
        if rule in self.disabled:
            return
        self.reasons.setdefault(cmd, []).append(f"{rule}: {why}")
        if path is not None:
            self.covered.add(path)


def select(tree, changed, disabled=()):
    """{"whole_suite": bool, "whole_reasons": [...], "selected": [(command, reasons)], ...} for changed."""
    unknown = sorted(set(disabled) - set(RULES))
    if unknown:
        raise ValueError(f"unknown rules {unknown!r}")
    check_paths(changed)
    changed = sorted(set(changed))
    ctx = Context(disabled)
    ctx.traced = trace(tree, changed, ctx, ctx.disabled)
    # Each function runs once, in the order of RULES, so r7 reads what r1 to r4 covered; a disabled
    # rule selects nothing, since Context.select and the 2 whole-suite rules skip it.
    for func in dict.fromkeys(RULES.values()):
        func(tree, changed, ctx)
    whole = bool(ctx.whole)
    selected = []
    for cmd in tree.commands:
        if whole:
            selected.append((cmd, ctx.whole + ctx.reasons.get(cmd, [])))
        elif cmd in ctx.reasons:
            selected.append((cmd, ctx.reasons[cmd]))
    return {"changed": changed, "whole_suite": whole, "whole_reasons": ctx.whole, "selected": selected,
            "units": len(tree.commands)}


# --run: the sharded run in select mode.

class Interrupted(Exception):
    pass


def _interrupt(signum, frame):
    raise Interrupted(f"signal {signum}")


def deal(selected, exclusive, jobs):
    """The shards: the non-exclusive commands dealt in order into at most jobs shards, then the exclusive ones."""
    parallel = [c for c in selected if c not in exclusive]
    shards = [parallel[i::jobs] for i in range(min(jobs, len(parallel)))]
    alone = [c for c in selected if c in exclusive]
    return [s for s in shards if s], alone


def read_status(path):
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    return [line.split("\t") for line in text.split("\n") if line]


def verdict(roster, assigned, code, records):
    """(results {command: rc}, problems) of 1 shard, by the docstring's rules."""
    problems = []
    if code not in (1, 3):
        problems.append(f"the runner exited {code}, not 1 or 3")
    if records is None:
        return {}, problems + ["its status file cannot be read"]
    if not records or records[0] != ["mode", "select-v1"]:
        problems.append("its first record is not mode<TAB>select-v1")
    seen = [r[1] for r in records if r[0] == "seen" and len(r) == 2]
    if seen != roster:
        problems.append("its seen records are not every unit once, in roster order")
    results, extra = {}, []
    for record in records:
        if record[0] == "result":
            if len(record) != 4 or not record[2].isdigit():
                problems.append(f"a malformed result record {record!r}")
            elif record[1] in results:
                problems.append(f"2 results for {record[1]!r}")
            elif record[1] not in assigned:
                extra.append(record[1])
            else:
                results[record[1]] = int(record[2])
        elif record[0] not in ("mode", "seen"):
            problems.append(f"an unknown record {record[0]!r}")
    if extra:
        problems.append(f"results for commands it was not given: {extra!r}")
    missing = [c for c in assigned if c not in results]
    if missing:
        problems.append(f"no result for {len(missing)} of the {len(assigned)} commands it was given")
    if code in (1, 3) and not missing:
        if (code == 3) != all(rc == 0 for rc in results.values()):
            problems.append(f"its exit {code} disagrees with its results")
    if problems:
        return {}, problems
    return results, []


def run_shards(root, roster, shards, alone, timeout, log_dir):
    """{command: rc} and problem lines over every shard; parallel shards first, then the exclusive one."""
    results, problems, number = {}, [], 0
    for wave in ([s for s in shards], [alone] if alone else []):
        procs = []
        try:
            for assigned in wave:
                number += 1
                shard = Path(log_dir) / f"shard-{number:02d}"
                (shard / "tmp").mkdir(parents=True)
                (shard / "select").write_text("".join(c + "\n" for c in assigned), encoding="utf-8")
                env = dict(os.environ, RUN_ALL_CHECKS_SELECT=str(shard / "select"),
                           RUN_ALL_CHECKS_STATUS=str(shard / "status"), TMPDIR=str(shard / "tmp"))
                log = open(shard / "log", "wb")
                proc = subprocess.Popen(["bash", str(Path(root) / RUNNER)], cwd=str(root), env=env,
                                        stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                        start_new_session=True)
                log.close()
                procs.append((number, assigned, shard, proc, time.monotonic()))
            for number_, assigned, shard, proc, started in procs:
                left = max(0.0, timeout - (time.monotonic() - started))
                try:
                    code = proc.wait(timeout=left)
                except subprocess.TimeoutExpired:
                    _kill(proc)
                    problems.append(f"shard {number_:02d} ran past {timeout} seconds and was killed")
                    continue
                got, issues = verdict(roster, assigned, code, read_status(shard / "status"))
                problems += [f"shard {number_:02d}: {issue} (log {shard / 'log'})" for issue in issues]
                results.update(got)
        finally:
            for _, _, _, proc, _ in procs:
                if proc.poll() is None:
                    _kill(proc)
    return results, problems


def _kill(proc):
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass
    try:
        proc.wait(timeout=30)
    except subprocess.TimeoutExpired:
        pass


def run_selection(tree, result, jobs, timeout):
    """The exit status of --run, printing its report."""
    text = tree.runner_text
    if "RUN_ALL_CHECKS_SELECT" not in text or "RUN_ALL_CHECKS_STATUS" not in text:
        raise UsageError(f"{RUNNER} has no select mode (RUN_ALL_CHECKS_SELECT and RUN_ALL_CHECKS_STATUS), "
                         "so --run cannot run a selection; run the whole script instead")
    selected = [cmd for cmd, _ in result["selected"]]
    if not selected:
        print("==> no change, so nothing to run")
        return 0
    tmp = Path(tempfile.gettempdir()).resolve()
    if tmp == tree.root.resolve() or tree.root.resolve() in tmp.parents:
        raise UsageError(f"TMPDIR {tmp} lies inside the checkout {tree.root}; name a folder outside it")
    log_dir = tempfile.mkdtemp(prefix="affected-tests-")
    shards, alone = deal(selected, tree.config["exclusive"], jobs)
    print(f"==> running {len(selected)} of {result['units']} units in {len(shards)} shards"
          f"{' and 1 exclusive shard' if alone else ''}; logs in {log_dir}", flush=True)
    old = {sig: signal.signal(sig, _interrupt) for sig in (signal.SIGINT, signal.SIGTERM)}
    try:
        results, problems = run_shards(tree.root, tree.commands, shards, alone, timeout, log_dir)
    except Interrupted as exc:
        print(f"==> interrupted by {exc}; every shard was killed")
        return 1
    finally:
        for sig, handler in old.items():
            signal.signal(sig, handler)
    for problem in problems:
        print(f"==> {problem}")
    failed = [f"{cmd} (exit {results[cmd]})" for cmd in selected if cmd in results and results[cmd] != 0]
    notrun = [cmd for cmd in selected if cmd not in results]
    for cmd in notrun:
        print(f"==> GATE-NOT-RUN: {cmd}")
    if failed or notrun or problems:
        print(f"==> {len(failed) + len(notrun)} of the selected commands failed or did not run:")
        for line in failed + [f"{cmd} (not run)" for cmd in notrun]:
            print(f"  {line}")
        return 1
    whole = " (the whole suite)" if len(selected) == result["units"] else ""
    print(f"==> every selected command passed: {len(selected)} of {result['units']} units{whole}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="List or run the checks a change affects.")
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--repo", default=str(ROOT))
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--jobs", type=int, default=None)
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    args = parser.parse_args(argv)
    try:
        refused = refused_git_vars()
        if refused:
            raise UsageError(f"{', '.join(refused)} set: such a variable can point git and every check at another "
                             "repository or configuration; unset it and run again")
        if args.jobs is not None and args.jobs < 1:
            raise UsageError("--jobs must be at least 1")
        if args.timeout < 1:
            raise UsageError("--timeout must be at least 1")
        root = Path(args.repo).resolve()
        top = git(root, "rev-parse", "--show-toplevel").decode("utf-8", "surrogateescape").strip()
        if Path(top).resolve() != root:
            raise UsageError(f"--repo {root} is not the top of a git work tree (that is {top})")
        changed, old = change_set(root, args.base)
        tree = Tree(root, old)
        result = select(tree, changed)
    except UsageError as exc:
        print(f"affected-tests: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"changed": result["changed"], "whole_suite": result["whole_suite"],
                          "whole_suite_reasons": result["whole_reasons"], "units": result["units"],
                          "selected": [{"command": c, "reasons": r} for c, r in result["selected"]]}, indent=2))
    elif not args.run:
        for cmd, reasons in result["selected"]:
            print(cmd)
            if args.verbose:
                for reason in reasons:
                    print(f"    # {reason}")
    if result["whole_suite"]:
        print(f"affected-tests: the whole suite, {result['units']} units: " + "; ".join(result["whole_reasons"]),
              file=sys.stderr)
    else:
        print(f"affected-tests: {len(result['selected'])} of {result['units']} units selected", file=sys.stderr)
    if not args.run:
        return 0
    try:
        return run_selection(tree, result, args.jobs or default_jobs(), args.timeout)
    except UsageError as exc:
        print(f"affected-tests: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
