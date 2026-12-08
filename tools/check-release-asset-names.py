#!/usr/bin/env python3
"""Lint for release asset names spelled outside tools/release_assets.py (TODO 398).

Run from the repository root. Scope: every regular non-symlink file directly in
tools/ ending .py or .sh, except test-* files and release_assets.py, plus every
.yml or .yaml file directly in .github/workflows/. The forbidden pattern is
built from the release_assets constants, so this file spells no asset name.

Python files are read as values by an AST walk (str constants, bytes constants
decoded as latin-1, and f-strings joined with one U+0000 per expression field;
docstrings skipped). Shell and workflow files are read line by line; a line
whose first non-blank character is not # is a hit when the raw line or its
sanitized form matches.

Output: each hit as PATH:LINE on stdout, each refusal as refuse: KIND: PATH on
stderr, exit 1 when any exists; otherwise exit 0 with ok: N files.
"""

from __future__ import annotations

import ast
import os
import re
import stat
import sys
import types
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent


def die(message: str) -> None:
    print(f"check-release-asset-names: {message}", file=sys.stderr)
    raise SystemExit(3)


def _load_sibling(name: str, needs: tuple[str, ...]):
    """Load tools/<name>.py by its explicit path, leaving sys.path unchanged."""
    path = TOOLS_DIR / f"{name}.py"
    try:
        info = os.lstat(path)
    except OSError as error:
        die(f"tools/{path.name} could not be read: {error}")
    if not stat.S_ISREG(info.st_mode):
        die(f"tools/{path.name} is not a regular file")
    try:
        source = path.read_bytes()
    except OSError as error:
        die(f"tools/{path.name} could not be read: {error}")
    module = types.ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    try:
        exec(compile(source, str(path), "exec", dont_inherit=True), module.__dict__)
    except (Exception, SystemExit) as error:
        sys.modules.pop(name, None)
        die(f"tools/{path.name} could not be loaded: {error!r}")
    for attribute in needs:
        if not hasattr(module, attribute):
            sys.modules.pop(name, None)
            die(f"tools/{path.name} defines no {attribute}")
    return module


release_assets = _load_sibling("release_assets", ("SKILL_STEM", "PLUGIN_STEM", "ZIP_SUFFIX", "SUMS_NAME"))

# The 3 named branches: the skill stem running to zip with no whitespace,
# quote or backtick between, the plugin stem, and the sums name.
BRANCHES = {
    "zip": re.compile(re.escape(release_assets.SKILL_STEM) + "[^\\s\"'`]*"
                      + re.escape(release_assets.ZIP_SUFFIX.lstrip(".")), re.IGNORECASE),
    "plugin": re.compile(re.escape(release_assets.PLUGIN_STEM), re.IGNORECASE),
    "sums": re.compile(re.escape(release_assets.SUMS_NAME), re.IGNORECASE),
}

# Files that may match the sums branch only (their .baseline protocol).
EXEMPT = ("tools/copy-baseline.py", "tools/check-baseline-pin.py")

SCOPES = (
    ("tools/", "tools", (".py", ".sh")),
    (".github/workflows/", ".github/workflows", (".yml", ".yaml")),
)

NUL = "\0"
BACKTICK_PAIR = re.compile(r"`[^`]*`")
GITHUB_SPAN = re.compile(r"\$\{\{.*?\}\}")
SHELL_SPAN = re.compile(r"\$\{[^{}]*\}|\$\([^()]*\)")
QUOTE = re.compile("[\"'`]")


def branches_in(text: str) -> set[str]:
    return {name for name, pattern in BRANCHES.items() if pattern.search(text)}


def sanitize(line: str) -> str:
    line = BACKTICK_PAIR.sub(NUL, line)
    line = GITHUB_SPAN.sub(NUL, line)
    while True:
        changed = SHELL_SPAN.sub(NUL, line)
        if changed == line:
            break
        line = changed
    return QUOTE.sub(NUL, line)


def python_values(tree: ast.AST):
    """Yield (lineno, value) for each string value the walk reads."""
    docstrings = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
                    and isinstance(first.value.value, str)):
                docstrings.add(id(first.value))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant):
            if id(node) in docstrings:
                continue
            if isinstance(node.value, str):
                yield node.lineno, node.value
            elif isinstance(node.value, bytes):
                yield node.lineno, node.value.decode("latin-1")
        elif isinstance(node, ast.JoinedStr):
            parts = []
            for part in node.values:
                if isinstance(part, ast.Constant) and isinstance(part.value, str):
                    parts.append(part.value)
                else:
                    parts.append(NUL)
            yield node.lineno, "".join(parts)


def text_values(text: str):
    for number, line in enumerate(text.split("\n"), start=1):
        if line.lstrip(" \t").startswith("#"):
            continue
        yield number, line
        yield number, sanitize(line)


def main() -> int:
    hits: set[tuple[str, int]] = set()
    refusals: set[str] = set()
    read = 0
    sums_seen: set[str] = set()
    for label, folder, suffixes in SCOPES:
        try:
            entries = sorted(os.scandir(folder), key=lambda entry: entry.name)
        except OSError:
            entries = []
        candidates = [entry for entry in entries if entry.name.endswith(suffixes)
                      and not (folder == "tools" and (entry.name.startswith("test-")
                                                       or entry.name == "release_assets.py"))]
        if not candidates:
            refusals.add(f"refuse: empty-scope: {label}")
        for entry in candidates:
            rel = f"{folder}/{entry.name}"
            if entry.is_symlink():
                refusals.add(f"refuse: symlink: {rel}")
                continue
            if not entry.is_file(follow_symlinks=False):
                continue
            try:
                text = Path(entry.path).read_bytes().decode("utf-8")
            except UnicodeDecodeError:
                refusals.add(f"refuse: not-utf8: {rel}")
                continue
            if rel.endswith(".py"):
                try:
                    values = list(python_values(ast.parse(text, filename=rel)))
                except (SyntaxError, ValueError):
                    refusals.add(f"refuse: unparsable: {rel}")
                    continue
            else:
                values = text_values(text)
            read += 1
            for number, value in values:
                found = branches_in(value)
                if rel in EXEMPT:
                    if "sums" in found:
                        sums_seen.add(rel)
                    found = found - {"sums"}
                if found:
                    hits.add((rel, number))
    for rel in EXEMPT:
        if rel not in sums_seen and not any(line.endswith(f": {rel}") for line in refusals):
            refusals.add(f"refuse: stale-exemption: {rel}")
    if hits or refusals:
        for rel, number in sorted(hits):
            print(f"{rel}:{number}")
        for line in sorted(refusals, key=lambda item: item.encode("utf-8")):
            print(line, file=sys.stderr)
        return 1
    print(f"ok: {read} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
