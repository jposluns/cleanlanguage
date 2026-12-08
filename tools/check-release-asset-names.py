#!/usr/bin/env python3
"""Lint for release asset names spelled outside tools/release_assets.py (TODO 398).

This is a best-effort guard. What it catches, and what it does not, is stated
here once; nothing else in the repository widens it.

The repository is the parent of the folder this file lies in, whatever the
working directory, taken from the path this file was run by, never from a
resolved one, so a symlinked tools/ is seen and refused rather than followed.
Scope: every regular non-symlink file directly in tools/ ending .py or .sh,
except test-* files and release_assets.py, plus every .yml or .yaml file
directly in .github/workflows/. This lint is in its own scope. Its exemption
for its own definitions is empty by construction: it builds the forbidden
pattern from the release_assets constants and spells no asset name in any
string it holds, and its docstring (this text) and comments are never read,
so it needs no entry in EXEMPT; a name added to any string of this file is a
hit like any other. A scope folder (tools/, .github/ or .github/workflows/)
that is a symlink, that cannot be read or listed, or that holds no regular
file of its set, is refused; so is a scoped symlink, and a scoped file that
cannot be read.

What it catches. A release asset name (the skill stem running to the zip
suffix with no whitespace, quote or backtick between, the plugin stem, or the
sums name, matched case-insensitively) written as one literal contiguous token
on one line of a file it reads. Python files are read as values by an AST walk:
str constants, bytes constants decoded as latin-1, and f-strings and t-strings
joined with one U+0000 per expression field; a field that is itself a plain
string constant, or a nested f-string or t-string, with no conversion and no
format spec, is joined as its own joined text instead (PEP 701 and PEP 750
nesting), so f"{'x'}-{v}.zip" and t"x-{f'{v}.zip'}" read as the literal they
spell. Docstrings are skipped. Shell and workflow files are read line by line;
a line whose first non-blank character is not # is a hit when the raw line or
its sanitized form matches. Inside tools/copy-baseline.py and
tools/check-baseline-pin.py the sums name is exempt (their .baseline protocol).

What it does not catch (residuals; plan section 6 and those found since):
1. A sums-name misuse inside the 2 exempt baseline files.
2. Deliberate evasion: edits to this lint or its exemption table, or removing
   both the run_all_checks.sh line and the workflow step together.
3. Semantic misuse (a wrong symbol or order) in a produced name; the kept
   cross-checks catch it only for a name a test pins.
4. The step 2 copy list of the suites may miss a tree built by other means.
5. The 2 pinned digests are a deliberate two-place update.
6. The packager removal races of tools/release-package.sh (concurrent writer).
7. Undo of the readonly on assets_output_ere and the plugin glob variable, of
   re.ASCII on VERSION, and of the release-skill.yml 7-line count refusal has
   no failing test.
8. Name-bearing runtime diagnostics have no byte-pinning test: the messages
   of tools/release-package.sh that name assets, and in
   tools/release-dry-run.sh the 7-name refusal "expected exactly 7 published
   names from tools/release_assets.py" (line 728 today; plan residual 8
   cites line 716, which has since moved) and the later messages naming
   assets; a wrong variable there passes every test and this lint.
9. Any piece of this lint with no self-test can regress unnoticed (plan
   section 6, residual 9, lists them).
10. No process-level case pins a whole output stream of the packager or dry run.
Files never read: every file outside the scope above, notably the install
page site-src/pages/install.html, INSTALL.md (which spells asset names and is
pinned by no cross-check), README.md, release notes, site/, plugin/,
cleanlanguage/, .claude/, .aiqt/, .baseline/, data files in tools/, files in
subfolders of tools/, test-* files and release_assets.py. Within read files:
comments, docstrings and #-led lines. Forms outside the claim: a bare .sha256
suffix (the sum suffix is no branch of the pattern); a name split by a quote,
expansion, escape, concatenation, variable, join, glob, class or line break; a
field with a conversion or a format spec, or any other non-constant field;
homoglyphs. Upper-case and mixed-case names are caught (the branches are
case-insensitive), including an upper-case .ZIP suffix; an upper-case .SHA256
suffix alone is no more caught than a lower-case one. Over-matches are
accepted: a trailing inline shell comment is read as code, and the sanitized
side can join pieces a span or quote held apart.

Departures from the plan, kept because they are correct: a scope folder
listing that fails, and a scoped entry whose type cannot be read, are refused
as unreadable (the plan names no such kind); a stale-exemption refusal is not
added for an exempt file already refused on another ground, so one cause gives
one refusal line (plan section 1 asks for both); and since this lint lies in
tools/ and is in scope, the empty-scope refusal of tools/ cannot fire while
it is there (an unlistable tools/ is refused as unreadable instead).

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

# os.path.abspath, never resolve(): a symlinked tools/ must stay visible to scope_folder, which refuses it.
TOOLS_DIR = Path(os.path.abspath(__file__)).parent
ROOT = TOOLS_DIR.parent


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


# A symlinked tools/ is refused before anything is loaded through it, in the output contract's refusal form.
if os.path.islink(TOOLS_DIR):
    print("refuse: symlink: tools/", file=sys.stderr)
    raise SystemExit(1)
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


# f-strings, and t-strings where the interpreter has them, joined the same way.
JOINED = tuple(getattr(ast, name) for name in ("JoinedStr", "TemplateStr") if hasattr(ast, name))


def scope_folder(folder: str) -> tuple[Path | None, str | None]:
    """The scope folder under ROOT, or a refusal KIND: symlink when a path component is a symlink, empty-scope when
    one is missing or no folder, unreadable when one cannot be examined."""
    path = ROOT
    for part in folder.split("/"):
        path = path / part
        try:
            info = os.lstat(path)
        except FileNotFoundError:
            return None, "empty-scope"
        except OSError:
            return None, "unreadable"
        if stat.S_ISLNK(info.st_mode):
            return None, "symlink"
        if not stat.S_ISDIR(info.st_mode):
            return None, "empty-scope"
    return path, None


def _flat(node: ast.AST) -> str:
    """The joined text of an f-string or t-string node: literal parts as written, one U+0000 per expression field,
    except that a field with no conversion and no format spec whose value is a str constant or itself an f-string
    or t-string (PEP 701 and PEP 750 nesting) is joined as that value's own text."""
    parts = []
    for part in node.values:
        if isinstance(part, ast.Constant) and isinstance(part.value, str):
            parts.append(part.value)
            continue
        inner = getattr(part, "value", None)
        if getattr(part, "conversion", -1) == -1 and getattr(part, "format_spec", None) is None:
            if isinstance(inner, ast.Constant) and isinstance(inner.value, str):
                parts.append(inner.value)
                continue
            if isinstance(inner, JOINED):
                parts.append(_flat(inner))
                continue
        parts.append(NUL)
    return "".join(parts)


def read_scoped(path: Path) -> bytes:
    """The bytes of a regular file, opened without following a symlink; OSError when that cannot be done."""
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise OSError(f"{path} is not a regular file")
        chunks = []
        while chunk := os.read(descriptor, 1 << 16):
            chunks.append(chunk)
        return b"".join(chunks)
    finally:
        os.close(descriptor)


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
        elif isinstance(node, JOINED):
            yield node.lineno, _flat(node)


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
        path, kind = scope_folder(folder)
        if kind is not None:
            refusals.add(f"refuse: {kind}: {label}")
            continue
        # A folder that cannot be listed, or an entry whose type cannot be read (is_symlink and is_file fall back to
        # lstat where the filesystem gives no d_type), is refused as unreadable, never taken as an empty scope.
        try:
            entries = sorted(os.scandir(path), key=lambda entry: entry.name)
        except OSError:
            refusals.add(f"refuse: unreadable: {label}")
            continue
        named = [entry for entry in entries if entry.name.endswith(suffixes)
                 and not (folder == "tools" and (entry.name.startswith("test-") or entry.name == "release_assets.py"))]
        # A symlink in scope is refused; any other entry that is not a regular file (a folder or a FIFO with a
        # scoped name) is no file of the set. The empty-scope test counts the regular files only.
        symlinks = []
        candidates = []
        untyped = False
        for entry in named:
            try:
                if entry.is_symlink():
                    symlinks.append(entry)
                elif entry.is_file(follow_symlinks=False):
                    candidates.append(entry)
            except OSError:
                untyped = True
                refusals.add(f"refuse: unreadable: {folder}/{entry.name}")
        for entry in symlinks:
            refusals.add(f"refuse: symlink: {folder}/{entry.name}")
        if not candidates and not untyped:
            refusals.add(f"refuse: empty-scope: {label}")
        for entry in candidates:
            rel = f"{folder}/{entry.name}"
            try:
                raw = read_scoped(Path(entry.path))
            except OSError:
                refusals.add(f"refuse: unreadable: {rel}")
                continue
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                refusals.add(f"refuse: not-utf8: {rel}")
                continue
            if rel.endswith(".py"):
                try:
                    # The bytes, so a coding declaration is honoured as the interpreter honours it.
                    values = list(python_values(ast.parse(raw, filename=rel)))
                except (SyntaxError, ValueError, LookupError, UnicodeError):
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
