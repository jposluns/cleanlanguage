#!/usr/bin/env python3
"""Test tools/release_assets.py, the one definition of the release asset names (TODO 398).

Part (a), the oracle: every constant, builder, published name, the SHA256SUMS order and the
packager's output ERE are pinned to independent literals written out here, byte for byte, so any
undo of a constant, a name, an order or the ERE fails. zip_regex and zip_regex_bytes are pinned by
behaviour, not pattern text, since re.escape's output is version-defined. The CLI is run as a
separate python3 -I process: each happy path pins exit 0, empty stderr and stdout exactly; each
refusal pins exit 2, empty stdout and stderr exactly the USAGE line.

The module is loaded by its explicit path, never through sys.path.

Part (b) runs tools/check-release-asset-names.py on fixtures, exactly the plan section 5 table
plus row b17. Part (c) runs the lint on the repository and on 2 reverts. Part (d) pins the wiring
of the 5 Python tools, the 2 scripts and release-skill.yml to the module.

Exit 0 when every case passes; 1 otherwise.
"""

from __future__ import annotations

import ast
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import types
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
MODULE_PATH = TOOLS / "release_assets.py"

PUBLISHED = (
    "cleanlanguage.zip",
    "cleanlanguage.zip.sha256",
    "cleanlanguage-1.2.3.zip",
    "cleanlanguage-1.2.3.zip.sha256",
    "cleanlanguage-plugin-1.2.3.zip",
    "cleanlanguage-plugin-1.2.3.zip.sha256",
    "SHA256SUMS",
)
SUMS = ("cleanlanguage-1.2.3.zip", "cleanlanguage-plugin-1.2.3.zip")
USAGE = "usage: release_assets.py published X.Y.Z | name KIND [X.Y.Z] | output-ere\n"
OUTPUT_ERE = (
    r"^(cleanlanguage(-[0123456789]+\.[0123456789]+\.[0123456789]+)?\.zip(\.sha256)?"
    r"|cleanlanguage-plugin-[0123456789]+\.[0123456789]+\.[0123456789]+\.zip(\.sha256)?|SHA256SUMS)$"
)
KINDS = {
    "stable-zip": "cleanlanguage.zip",
    "stable-sum": "cleanlanguage.zip.sha256",
    "skill-zip": "cleanlanguage-1.2.3.zip",
    "skill-sum": "cleanlanguage-1.2.3.zip.sha256",
    "plugin-zip": "cleanlanguage-plugin-1.2.3.zip",
    "plugin-sum": "cleanlanguage-plugin-1.2.3.zip.sha256",
    "sums": "SHA256SUMS",
}
# The 4th is U+FF11 FULLWIDTH DIGIT ONE, then .2.3.
REFUSED_VERSIONS = ("1.2", "1.2.3\n", "../1.2.3", "\uff11.2.3")
BAD_USAGE = (
    [],
    ["no-such-command"],
    ["name"],
    ["name", "stable-zip"],
    ["name", "stable-zip", "1.2.3", "x"],
    ["name", "plugin-latest", "1.2.3"],
    ["name", "plugin-glob", "1.2.3"],
    ["name", "no-such-kind"],
    ["name", "no-such-kind", "1.2.3"],
    ["published"],
    ["published", "1.2.3", "x"],
    ["output-ere", "x"],
)


def load():
    module = types.ModuleType("release_assets")
    module.__file__ = str(MODULE_PATH)
    exec(compile(MODULE_PATH.read_bytes(), str(MODULE_PATH), "exec", dont_inherit=True), module.__dict__)
    return module


def cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-I", str(MODULE_PATH), *args],
        capture_output=True, check=False,
    )


class OracleTest(unittest.TestCase):
    """Part (a): the module against today's literals."""

    def setUp(self):
        self.ra = load()

    def test_constants(self):
        self.assertEqual(self.ra.SKILL_STEM, "cleanlanguage")
        self.assertEqual(self.ra.PLUGIN_STEM, "cleanlanguage-plugin")
        self.assertEqual(self.ra.ZIP_SUFFIX, ".zip")
        self.assertEqual(self.ra.SUM_SUFFIX, ".sha256")
        self.assertEqual(self.ra.SUMS_NAME, "SHA256SUMS")
        self.assertEqual(self.ra.LATEST_NAME, "latest")
        self.assertEqual(self.ra.USAGE, USAGE)

    def test_builders(self):
        self.assertEqual(self.ra.stable_zip(), "cleanlanguage.zip")
        self.assertEqual(self.ra.skill_zip("1.2.3"), "cleanlanguage-1.2.3.zip")
        self.assertEqual(self.ra.plugin_zip("1.2.3"), "cleanlanguage-plugin-1.2.3.zip")
        self.assertEqual(self.ra.plugin_latest(), "cleanlanguage-plugin-latest.zip")
        self.assertEqual(self.ra.plugin_glob(), "cleanlanguage-plugin-*.zip")
        self.assertEqual(self.ra.checksum("cleanlanguage.zip"), "cleanlanguage.zip.sha256")

    def test_published_and_sums(self):
        self.assertEqual(self.ra.published("1.2.3"), PUBLISHED)
        self.assertEqual(self.ra.sums_names("1.2.3"), SUMS)

    def test_output_ere(self):
        self.assertEqual(self.ra.output_ere(), OUTPUT_ERE)

    def test_zip_regex_behaviour(self):
        import re
        for stem, name in (("cleanlanguage", "cleanlanguage-1.2.3.zip"),
                           ("cleanlanguage-plugin", "cleanlanguage-plugin-1.2.3.zip")):
            stem_value = getattr(self.ra, "SKILL_STEM" if stem == "cleanlanguage" else "PLUGIN_STEM")
            pattern = self.ra.zip_regex(stem_value, r"1\.2\.3")
            self.assertIsNotNone(re.fullmatch(pattern, name), name)
            self.assertIsNone(re.fullmatch(pattern, name[:-4] + "xzip"), name)
            pattern_bytes = self.ra.zip_regex_bytes(stem_value, r"1\.2\.3")
            self.assertIsInstance(pattern_bytes, bytes)
            self.assertIsNotNone(re.fullmatch(pattern_bytes, name.encode("ascii")), name)
            self.assertIsNone(re.fullmatch(pattern_bytes, (name[:-4] + "xzip").encode("ascii")), name)

    def test_builders_refuse_versions(self):
        for builder in (self.ra.skill_zip, self.ra.plugin_zip, self.ra.published, self.ra.sums_names):
            for version in REFUSED_VERSIONS:
                with self.subTest(builder=builder.__name__, version=version):
                    with self.assertRaises(ValueError):
                        builder(version)


class CliTest(unittest.TestCase):
    """Part (a): the CLI contract."""

    def assert_out(self, args, expected: str):
        result = cli(*args)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, expected.encode("utf-8"), b""), args)

    def assert_usage(self, args):
        result = cli(*args)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b"", USAGE.encode("utf-8")), args)

    def test_published(self):
        self.assert_out(["published", "1.2.3"], "".join(name + "\n" for name in PUBLISHED))

    def test_name_kinds(self):
        for kind, expected in KINDS.items():
            with self.subTest(kind=kind):
                self.assert_out(["name", kind, "1.2.3"], expected + "\n")
        self.assert_out(["name", "plugin-latest"], "cleanlanguage-plugin-latest.zip\n")
        self.assert_out(["name", "plugin-glob"], "cleanlanguage-plugin-*.zip\n")

    def test_output_ere(self):
        self.assert_out(["output-ere"], OUTPUT_ERE + "\n")

    def test_refused_versions(self):
        for version in REFUSED_VERSIONS:
            with self.subTest(command="published", version=version):
                self.assert_usage(["published", version])
            for kind in KINDS:
                with self.subTest(kind=kind, version=version):
                    self.assert_usage(["name", kind, version])

    def test_bad_usage(self):
        for args in BAD_USAGE:
            with self.subTest(args=args):
                self.assert_usage(args)


# Part (b): the lint self-tests, exactly the plan section 5 table plus row b17 (section 11, T6).
LINT_PATH = TOOLS / "check-release-asset-names.py"
REPO = TOOLS.parent
T0 = {
    "tools/copy-baseline.py": 'P = ".baseline/SHA256SUMS"\n',
    "tools/check-baseline-pin.py": 'P = ".baseline/SHA256SUMS"\n',
    "tools/notes.txt": "echo ok\n",
    ".github/workflows/ok.yml": "on: push\n",
}
SYMLINK = object()
# g1: a folder; g2: .github a real folder holding a symlink workflows to a folder that holds ok.yml; g3: mode 000.
FOLDER = object()
LINKED_WORKFLOWS = object()
UNREADABLE = object()


def hit(line):
    return ("HIT", line)


def ok(count):
    return ("OK", count)


def refuse(*lines):
    return ("REFUSE", lines)


ROWS = {
    "b1": ({"tools/case.py": 'X = "cleanlanguage.zip"\n'}, hit("tools/case.py:1")),
    "b2": ({"tools/case.py": 'X = ("clean" "language.zip")\n'}, hit("tools/case.py:1")),
    "b3": ({"tools/case.py": 'X = "clean\\x6canguage.zip"\n'}, hit("tools/case.py:1")),
    "b4": ({"tools/case.py": 'X = b"cleanlanguage.zip"\n'}, hit("tools/case.py:1")),
    "b5": ({"tools/case.py": "X = f\"cleanlanguage-{d['v']}.zip\"\n"}, hit("tools/case.py:1")),
    "b6": ({"tools/case.py": 'X = f"cleanlanguage-" f"{v}.zip"\n'}, hit("tools/case.py:1")),
    "b7": ({"tools/case.py": 'X = "cleanlanguage-plugin"\n'}, hit("tools/case.py:1")),
    "b8": ({"tools/case.py": 'X = "SHA256SUMS"\n'}, hit("tools/case.py:1")),
    "b9": ({"tools/case.py": 'X = "CLEANLANGUAGE.ZIP"\n'}, hit("tools/case.py:1")),
    "b10": ({"tools/case.py": 'def f():\n    """cleanlanguage.zip"""\n'}, ok(4)),
    "b11": ({"tools/case.sh": "rm -f dist/cleanlanguage.zip\n"}, hit("tools/case.sh:1")),
    "b12": ({".github/workflows/case.yml": "        run: rm -f dist/SHA256SUMS\n"}, hit(".github/workflows/case.yml:1")),
    "b13": ({".github/workflows/case.yaml": "        run: rm -f dist/SHA256SUMS\n"}, hit(".github/workflows/case.yaml:1")),
    "b14": ({"tools/case.sh": "  # rm -f dist/cleanlanguage.zip\n"}, ok(4)),
    "b15": ({".github/workflows/case.yml": "  # rm -f dist/SHA256SUMS\n"}, ok(4)),
    "b16": ({"tools/case.sh": 'echo "cleanlanguage ships a zip"\n'}, ok(4)),
    "b17": ({"tools/case.py": 'def f():\n    pass\n    "cleanlanguage.zip"\n'}, hit("tools/case.py:3")),
    "x1": ({"tools/test-case.py": 'X = "cleanlanguage.zip"\n'}, ok(3)),
    # The fixture holds the real module, which the lint loads, so the literal is appended to it.
    "x2": ({"tools/release_assets.py": MODULE_PATH.read_text(encoding="utf-8") + 'X = "cleanlanguage.zip"\n'}, ok(3)),
    "x3": ({"tools/sub/case.sh": "rm -f dist/cleanlanguage.zip\n"}, ok(3)),
    # Rows beyond the plan section 5 table (DISCOVERY round 1). x4 and x5 pin the exact test- prefix and the exact
    # module name of the exclusions; b9p and b9s the case-insensitive flag of the plugin and sums branches; b10a the
    # docstring skip of an async function.
    "x4": ({"tools/testcase.py": 'X = "cleanlanguage.zip"\n'}, hit("tools/testcase.py:1")),
    "x5": ({"tools/release_assets2.py": 'X = "cleanlanguage.zip"\n'}, hit("tools/release_assets2.py:1")),
    "b9p": ({"tools/case.py": 'X = "CLEANLANGUAGE-PLUGIN"\n'}, hit("tools/case.py:1")),
    "b9s": ({"tools/case.py": 'X = "sha256sums"\n'}, hit("tools/case.py:1")),
    "b10a": ({"tools/case.py": 'async def f():\n    """cleanlanguage.zip"""\n'}, ok(4)),
    # g1 to g5 pin the scope handling: a folder with a scoped name is no file of the set, so the empty-scope test
    # sees no regular file (g1); a symlinked scope folder is refused (g2); an unreadable file is refused, not a
    # traceback (g3, skipped as root); a coding declaration is honoured as the interpreter honours it, so a name the
    # declaration reveals is a hit (g4: under unicode_escape, \x0a ends the comment and starts line 3).
    "g1": ({".github/workflows/ok.yml": None, ".github/workflows/only.yml": FOLDER},
           refuse("refuse: empty-scope: .github/workflows/")),
    "g2": ({".github/workflows/ok.yml": None, ".github": LINKED_WORKFLOWS},
           refuse("refuse: symlink: .github/workflows/")),
    "g3": ({"tools/case.sh": UNREADABLE}, refuse("refuse: unreadable: tools/case.sh")),
    "g4": ({"tools/case.py": '# -*- coding: unicode_escape -*-\nX = 1  # \\x0aY = "cleanlanguage.zip"\n'},
           hit("tools/case.py:3")),
    # g5: a t-string is joined as an f-string is (skipped where the interpreter has no t-strings).
    "g5": ({"tools/case.py": 'X = t"cleanlanguage-{v}.zip"\n'}, hit("tools/case.py:1")),
    "r1": ({"tools/case.sh": "zip_name=\"$(printf 'cleanlanguage-%s.zip' \"$v\")\"\n"}, hit("tools/case.sh:1")),
    "r2": ({".github/workflows/case.yml": "        run: echo \"${{ format('cleanlanguage-{0}.zip', inputs.version) }}\"\n"},
           hit(".github/workflows/case.yml:1")),
    "r3": ({"tools/case.sh": 'sums="${sums_name:-SHA256SUMS}"\n'}, hit("tools/case.sh:1")),
    "s1": ({".github/workflows/case.yml": '        run: echo cleanlanguage-${{ format("{0}", v) }}.zip\n'},
           hit(".github/workflows/case.yml:1")),
    "s2": ({".github/workflows/case.yml": "        run: echo cleanlanguage-${{ a }}.zip ${{ b }}\n"},
           hit(".github/workflows/case.yml:1")),
    "s3": ({"tools/case.sh": "echo cleanlanguage-${v:- }.zip\n"}, hit("tools/case.sh:1")),
    "s4": ({"tools/case.sh": "echo cleanlanguage-$(cat v).zip\n"}, hit("tools/case.sh:1")),
    "s5": ({"tools/case.sh": "echo cleanlanguage-$(a b).zip $(c)\n"}, hit("tools/case.sh:1")),
    "s6": ({"tools/case.sh": "echo cleanlanguage-$(echo $(cat v)).zip\n"}, hit("tools/case.sh:1")),
    "s7": ({"tools/case.sh": "echo cleanlanguage-`cat v`.zip\n"}, hit("tools/case.sh:1")),
    "s8": ({"tools/case.sh": "echo cleanlanguage-`a`.zip `b`\n"}, hit("tools/case.sh:1")),
    "s9": ({"tools/case.sh": 'echo cleanlanguage-"x".zip\n'}, hit("tools/case.sh:1")),
    "s10": ({"tools/case.sh": "echo cleanlanguage-'x'.zip\n"}, hit("tools/case.sh:1")),
    "s11": ({"tools/case.sh": "echo cleanlanguage-`x.zip\n"}, hit("tools/case.sh:1")),
    "e1": ({}, ok(3)),
    "e2": ({"tools/copy-baseline.py": 'P = ".baseline/SHA256SUMS"\nZ = "cleanlanguage.zip"\n'}, hit("tools/copy-baseline.py:2")),
    "e3": ({"tools/copy-baseline.py": 'P = ".baseline/SHA256SUMS"\nQ = "cleanlanguage-plugin"\n'}, hit("tools/copy-baseline.py:2")),
    "e4": ({"tools/copy-baseline.py": "P = 1\n"}, refuse("refuse: stale-exemption: tools/copy-baseline.py")),
    "e5": ({"tools/check-baseline-pin.py": None}, refuse("refuse: stale-exemption: tools/check-baseline-pin.py")),
    "f1": ({"tools/case.sh": SYMLINK}, refuse("refuse: symlink: tools/case.sh")),
    "f2": ({"tools/case.sh": b"echo \xff\n"}, refuse("refuse: not-utf8: tools/case.sh")),
    "f3": ({"tools/case.py": "def (:\n"}, refuse("refuse: unparsable: tools/case.py")),
    "f4": ({"tools/copy-baseline.py": None, "tools/check-baseline-pin.py": None},
           refuse("refuse: empty-scope: tools/", "refuse: stale-exemption: tools/check-baseline-pin.py",
                  "refuse: stale-exemption: tools/copy-baseline.py")),
    "f5": ({".github/workflows/ok.yml": None}, refuse("refuse: empty-scope: .github/workflows/")),
}


def run_lint(root: Path) -> subprocess.CompletedProcess:
    """Run root's own copy of the lint from a working directory outside root: the lint reads the repository it
    lies in, never the working directory."""
    with tempfile.TemporaryDirectory() as elsewhere:
        return subprocess.run([sys.executable, "-I", str(root / "tools" / LINT_PATH.name)], cwd=elsewhere,
                              capture_output=True, check=False)


def build_fixture(root: Path, changes: dict) -> None:
    (root / "tools").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(LINT_PATH, root / "tools" / LINT_PATH.name)
    shutil.copyfile(MODULE_PATH, root / "tools" / MODULE_PATH.name)
    for rel, content in {**T0, **changes}.items():
        path = root / rel
        if content is None:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        if content is SYMLINK:
            os.symlink("notes.txt", path)
        elif content is FOLDER:
            path.mkdir()
        elif content is LINKED_WORKFLOWS:
            (root / "elsewhere").mkdir()
            (root / "elsewhere" / "ok.yml").write_bytes(b"on: push\n")
            path.mkdir(exist_ok=True)
            if (path / "workflows").exists():
                shutil.rmtree(path / "workflows")
            os.symlink("../elsewhere", path / "workflows")
        elif content is UNREADABLE:
            path.write_bytes(b"echo ok\n")
            path.chmod(0)
        elif isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_bytes(content.encode("utf-8"))


class LintTableTest(unittest.TestCase):
    def check_row(self, name):
        changes, (kind, value) = ROWS[name]
        if any(content is UNREADABLE for content in changes.values()) and os.geteuid() == 0:
            self.skipTest("root reads a mode 000 file, so this row needs a uid other than 0")
        if name == "g5" and not hasattr(ast, "TemplateStr"):
            self.skipTest("this interpreter has no t-strings")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            build_fixture(root, changes)
            result = run_lint(root)
        if kind == "HIT":
            self.assertEqual((result.returncode, result.stdout, result.stderr), (1, f"{value}\n".encode(), b""))
        elif kind == "OK":
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, f"ok: {value} files\n".encode(), b""))
        else:
            expected = "".join(f"{line}\n" for line in value).encode()
            self.assertEqual((result.returncode, result.stdout, result.stderr), (1, b"", expected))


for _name in ROWS:
    setattr(LintTableTest, f"test_row_{_name}_", lambda self, _n=_name: self.check_row(_n))


# Part (c): the lint on the repository, and reverts of it.
FIRST_SUM_REVERT = "first_sum=\"$(cut -d' ' -f1 < dist/cleanlanguage.zip.sha256)\"\n"
SKILL_LOOP_REVERT = (
    '              for asset in cleanlanguage.zip cleanlanguage.zip.sha256 "cleanlanguage-${VERSION}.zip" '
    '"cleanlanguage-${VERSION}.zip.sha256" "cleanlanguage-plugin-${VERSION}.zip" '
    '"cleanlanguage-plugin-${VERSION}.zip.sha256" SHA256SUMS; do\n'
)


def copy_scope(root: Path) -> None:
    for folder in ("tools", ".github/workflows"):
        (root / folder).mkdir(parents=True)
        for entry in sorted((REPO / folder).iterdir()):
            if entry.is_file() and not entry.is_symlink():
                shutil.copyfile(entry, root / folder / entry.name)


def replace_unique_line(path: Path, test, replacement: str) -> int:
    lines = path.read_text(encoding="utf-8").split("\n")
    found = [index for index, line in enumerate(lines) if test(line)]
    if len(found) != 1:
        raise AssertionError(f"{path.name}: expected 1 matching line, found {len(found)}")
    lines[found[0]] = replacement.rstrip("\n")
    path.write_text("\n".join(lines), encoding="utf-8")
    return found[0] + 1


def scoped_count(root: Path) -> int:
    """The plan section 1 scope, counted here on its own: the regular non-symlink files directly in tools/ ending .py
    or .sh, less test-* files, release_assets.py and the lint itself, plus the .yml and .yaml files directly in
    .github/workflows/."""
    count = 0
    for folder, suffixes in (("tools", (".py", ".sh")), (".github/workflows", (".yml", ".yaml"))):
        for entry in (root / folder).iterdir():
            name = entry.name
            if not name.endswith(suffixes) or entry.is_symlink() or not entry.is_file():
                continue
            if folder == "tools" and (name.startswith("test-") or name in ("release_assets.py", LINT_PATH.name)):
                continue
            count += 1
    return count


class RepositoryLintTest(unittest.TestCase):
    def test_repository_is_clean(self):
        result = run_lint(REPO)
        self.assertEqual(result.returncode, 0, result.stdout.decode(errors="replace"))
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout.decode(), f"ok: {scoped_count(REPO)} files\n")

    def test_revert_release_skill_loop(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            copy_scope(root)
            workflow = root / ".github/workflows/release-skill.yml"
            lines = workflow.read_text(encoding="utf-8").split("\n")
            loops = [index for index, line in enumerate(lines) if line.strip() == 'for asset in "${published_names[@]}"; do']
            self.assertGreaterEqual(len(loops), 1)
            lines[loops[0]] = SKILL_LOOP_REVERT.rstrip("\n")
            workflow.write_text("\n".join(lines), encoding="utf-8")
            result = run_lint(root)
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (1, f".github/workflows/release-skill.yml:{loops[0] + 1}\n".encode(), b""))

    def test_revert_first_sum(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            copy_scope(root)
            script = root / "tools/release-dry-run.sh"
            # The revert must change the line: the migrated read is not already the literal, and the copy is clean.
            before = [line for line in script.read_text(encoding="utf-8").split("\n") if line.startswith("first_sum=")]
            self.assertEqual(len(before), 1)
            self.assertNotEqual(before[0], FIRST_SUM_REVERT.rstrip("\n"))
            clean = run_lint(root)
            self.assertEqual((clean.returncode, clean.stderr), (0, b""), clean.stdout.decode(errors="replace"))
            number = replace_unique_line(script, lambda line: line.startswith("first_sum="), FIRST_SUM_REVERT)
            result = run_lint(root)
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (1, f"tools/release-dry-run.sh:{number}\n".encode(), b""))


# Part (d): the consumers stay wired to the module.
PYTHON_CONSUMERS = ("build-site.py", "check-headers.py", "set-release-links.py", "check-release-links.py",
                    "check-release-checksum-live.py")
SHELL_CONSUMERS = ("tools/release-package.sh", "tools/release-dry-run.sh", ".github/workflows/release-skill.yml")
LAUNCH = "python3 -I tools/release_assets.py"
MESSAGE = "from tools/release_assets.py"
# An independent literal, as part (a) keeps its oracles.
SUM_SUFFIX_LITERAL = ".sha256"


def code_lines(path: Path):
    for number, line in enumerate(path.read_text(encoding="utf-8").split("\n"), start=1):
        if not line.lstrip(" \t").startswith("#"):
            yield number, line


class WiringTest(unittest.TestCase):
    def test_python_consumers_load_once(self):
        for name in PYTHON_CONSUMERS:
            with self.subTest(tool=name):
                tree = ast.parse((TOOLS / name).read_text(encoding="utf-8"))
                calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
                         and isinstance(node.func, ast.Name) and node.func.id == "_load_sibling"
                         and node.args and isinstance(node.args[0], ast.Constant)
                         and node.args[0].value == "release_assets"]
                self.assertEqual(len(calls), 1)

    def test_python_consumers_spell_no_checksum_suffix(self):
        # The section 6 lint does not read a bare checksum suffix; this static pin does, in the 5 Python tools: no
        # str constant outside a docstring holds it (DISCOVERY round 1, class (a)).
        suffix = SUM_SUFFIX_LITERAL
        for name in PYTHON_CONSUMERS:
            with self.subTest(tool=name):
                tree = ast.parse((TOOLS / name).read_text(encoding="utf-8"))
                docstrings = {id(node.body[0].value) for node in ast.walk(tree)
                              if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                              and node.body and isinstance(node.body[0], ast.Expr)
                              and isinstance(node.body[0].value, ast.Constant)}
                found = [node.lineno for node in ast.walk(tree) if isinstance(node, ast.Constant)
                         and isinstance(node.value, str) and suffix in node.value.lower()
                         and id(node) not in docstrings]
                self.assertEqual(found, [], f"{name} spells {suffix} at these lines")

    def test_sums_order_readers_take_the_shared_order(self):
        # The 3 Python readers of the sums file compare their fixed line order with sums_names at load
        # (DISCOVERY round 1, class (d)); set-release-links.py also writes the file in that order.
        for name in ("set-release-links.py", "check-release-links.py", "check-release-checksum-live.py"):
            with self.subTest(tool=name):
                tree = ast.parse((TOOLS / name).read_text(encoding="utf-8"))
                calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
                         and isinstance(node.func, ast.Attribute) and node.func.attr == "sums_names"
                         and isinstance(node.func.value, ast.Name) and node.func.value.id == "release_assets"]
                self.assertGreaterEqual(len(calls), 2 if name == "set-release-links.py" else 1)

    def test_scripts_launch_only_by_the_isolated_form(self):
        for rel in SHELL_CONSUMERS:
            with self.subTest(script=rel):
                launches = 0
                for number, line in code_lines(REPO / rel):
                    mentions = line.count("release_assets")
                    if not mentions:
                        continue
                    count = line.count(LAUNCH)
                    launches += count
                    self.assertEqual(mentions, count + line.count(MESSAGE), f"{rel}:{number}")
                self.assertGreaterEqual(launches, 1)

    def test_release_skill_has_one_mapfile_launch_in_its_naming_block(self):
        # The one published read is a command substitution whose status the if tests, and the one mapfile of the
        # names reads its value; both lie in the one name-spelling run block.
        lines = list(code_lines(REPO / ".github/workflows/release-skill.yml"))
        reads = [index for index, (number, line) in enumerate(lines) if f"{LAUNCH} published " in line]
        self.assertEqual(len(reads), 1)
        read = lines[reads[0]][1].strip()
        self.assertTrue(read.startswith('if ! published_text="$(') and read.endswith(")\"; then"), read)
        mapfiles = [number for number, line in lines if line.strip() == 'mapfile -t published_names <<< "${published_text}"']
        self.assertEqual(len(mapfiles), 1)
        starts = [number for number, line in lines if line.strip() == "- name: Create or verify GitHub Release"]
        self.assertEqual(len(starts), 1)
        ends = [number for number, line in lines if number > starts[0] and line.strip().startswith("- name:")]
        end = ends[0] if ends else lines[-1][0] + 1
        self.assertTrue(starts[0] < lines[reads[0]][0] < mapfiles[0] < end)


def published_read_block(rel: str) -> str:
    """The lines of rel from its one published read through its 7-name count refusal, dedented."""
    lines = (REPO / rel).read_text(encoding="utf-8").split("\n")
    starts = [index for index, line in enumerate(lines)
              if f"{LAUNCH} published " in line and not line.lstrip().startswith("#")]
    if len(starts) != 1:
        raise AssertionError(f"{rel}: expected 1 published read, found {len(starts)}")
    counts = [index for index in range(starts[0], len(lines)) if '[ "${#' in lines[index]]
    if not counts:
        raise AssertionError(f"{rel}: no count check after the published read")
    end = counts[0]
    if "|| fail" not in lines[end]:
        end = next(index for index in range(end, len(lines)) if lines[index].strip() == "fi")
    return textwrap.dedent("\n".join(lines[starts[0]:end + 1])) + "\n"


STUB_SEVEN_THEN_FAIL = 'import sys\nsys.stdout.write("n\\n" * 7)\nsys.exit(1)\n'
STUB_SEVEN = 'import sys\nsys.stdout.write("n\\n" * 7)\n'
STUB_SIX = 'import sys\nsys.stdout.write("n\\n" * 6)\n'


class PublishedReadStatusTest(unittest.TestCase):
    """Each shell reader of `published` fails when the module fails, even after 7 lines (DISCOVERY round 1): the
    block from the read through the count refusal runs in bash under set -euo pipefail with a stub module."""

    def run_block(self, rel: str, stub: str) -> subprocess.CompletedProcess:
        script = ("set -euo pipefail\n"
                  "fail() { printf '%s\\n' \"$1\" >&2; exit 1; }\n"
                  "VERSION=1.2.3\nversion=1.2.3\ndry_version=1.2.3\n"
                  + published_read_block(rel) + "echo reached\n")
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / "tools").mkdir()
            (Path(temp) / "tools" / "release_assets.py").write_text(stub, encoding="utf-8")
            return subprocess.run(["bash", "-c", script], cwd=temp, capture_output=True, check=False)

    def test_each_reader(self):
        for rel in SHELL_CONSUMERS:
            with self.subTest(reader=rel, stub="7 lines, exit 1"):
                result = self.run_block(rel, STUB_SEVEN_THEN_FAIL)
                self.assertEqual((result.returncode, result.stdout), (1, b""), result.stderr)
            with self.subTest(reader=rel, stub="6 lines, exit 0"):
                result = self.run_block(rel, STUB_SIX)
                self.assertEqual((result.returncode, result.stdout), (1, b""), result.stderr)
            with self.subTest(reader=rel, stub="7 lines, exit 0"):
                result = self.run_block(rel, STUB_SEVEN)
                self.assertEqual((result.returncode, result.stdout), (0, b"reached\n"), result.stderr)


if __name__ == "__main__":
    result = unittest.main(exit=False, verbosity=1).result
    sys.exit(0 if result.wasSuccessful() else 1)
