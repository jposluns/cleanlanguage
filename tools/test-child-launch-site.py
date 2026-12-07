#!/usr/bin/env python3
"""Keep the site import, and with it Ubuntu apport, out of the Python children that the suites start.

Threat model: honest drift, as in tools/test-shell-launch-isolation.py. On a host whose interpreter
carries a sitecustomize that installs apport_python_hook, ``python3 -I`` still runs site, so an
uncaught exception in a child that a suite deliberately breaks writes a crash report. ``-S`` skips
site. This check fails when a covered launch lacks ``-I -S``, when a soft core limit of 0 is set
(a pipe core pattern ignores it; a soft limit of 1 makes the kernel abort the pipe dump), or when an
entry of the exception table is stale.

Rules, each returning findings as (file, line, rule, text):

1. argv: an AST walk of every tools/*.py. Every list or tuple display whose first element is an
   interpreter head is a finding unless its next two elements are the string constants "-I" then
   "-S". A head is sys.executable under any name that ``import sys`` binds, a plain name bound
   anywhere in the module by ``from sys import executable`` or by an assignment from
   sys.executable (module-wide and syntactic, so a name also bound elsewhere still marks its
   lists), or a string constant equal to python, pythonN or pythonN.M.
2. program text: every string constant of every tools/*.py (each ast.Constant string, which
   Python joins from adjacent literals at parse time, and each literal part of an f-string).
   (a) every list display text that opens with sys.executable must continue with "-I", "-S"
   (either quote); (b) after joining
   backslash-continued lines, each line of the constant is held to rule 3's line test. A finding
   names the physical line of the source literal that holds the match start.
3. shell: in every tools/*.sh, after joining backslash-continued lines and skipping comment lines,
   each line that names the extractor or the client by its tools/ path and holds a python or
   pypy word must launch each named path as ``python3 -I -S <path>``. A
   ``python3 -I -`` (or ``python3 -I -S -``) stdin-program launch passes the path as data and is
   not read.
4. core limit: a soft core limit of 0. In code, a call whose func ends in setrlimit, whose first
   argument is an attribute RLIMIT_CORE and whose second is a tuple or list display headed by the
   constant 0; in the string constants of rule 2, the pattern CORE_ZERO, whose every separator
   is a run of white space.
5. exceptions: each entry names a file, a pattern for the whole stripped physical line, a count
   and a reason; an entry that matches more or fewer findings than its count is itself a finding.

This file builds its own synthetic vectors from parts at run time, so that rules 2 and 4 do not
read them in its own string constants.

Residuals: the check reads text and syntax trees, not execution. An argv built from variables or
concatenation, an interpreter reached through ${PYTHON}, a shebang line (such as an f-string
``#!{sys.executable} -I`` written to a script), exec or eval, a multi-hop or conditional alias, an
alias bound by unpacking or imported from another module, a path-qualified interpreter string
such as /usr/bin/python3, a list headed by a wrapper rather than the interpreter, and a
shell-mode command string are not proven isolated. Rule 2 scans each
constant on its own, so text assembled at run time from several constants is read piecewise. A
child that runs ``import site; site.main()`` itself passes. Python program text inside shell
files (here-document helpers) is outside rules 1 and 2, and rule 3 sees only the extractor and
the client. Rule 4 does not see a zero passed through a helper such as cap() or an unqualified
RLIMIT_CORE in program text. -S disables only the Python-level hook: a fatal core signal still
enters the kernel core path wherever the soft core limit is not 1. The orchestration record
launches and the product self re-execs keep -I alone (exception table).
"""

from __future__ import annotations

import ast
import io
import re
import subprocess
import sys
import tokenize
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TOOLS = REPO / "tools"

INTERPRETER_NAME = re.compile(r"python(?:[0-9]+(?:\.[0-9]+)?)?")
ARGV_TEXT = re.compile(r"\[\s*sys\.executable\s*,")
ARGV_TEXT_OK = re.compile(r"\s*['\"]-I['\"]\s*,\s*['\"]-S['\"]")
CORE_ZERO = re.compile(r"setrlimit\s*\(\s*resource\.RLIMIT_CORE\s*,\s*[(\[]\s*0\s*,")
TOOL_PATH = re.compile(r"(?<![A-Za-z0-9_-])tools/skill-release-date(?:-client)?\.py(?![\w.-])")
PYTHON_WORD = re.compile(r"(?<!\.)(?:python|pypy)[0-9.]*(?![\w-])")
NO_SITE_BEFORE = re.compile(r"(?:^|(?<=[ \t(|&;!`\"']))python3 -I -S $")
STDIN_LAUNCH = re.compile(r"(?:^|(?<=[ \t(|&;!`\"']))python3 -I (?:-S )?-(?=\s|$)")


def sys_names(tree: ast.AST) -> set[str]:
    """The names that ``import sys`` or ``import sys as`` binds anywhere in the module."""
    return {alias.asname or alias.name for node in ast.walk(tree) if isinstance(node, ast.Import)
            for alias in node.names if alias.name == "sys"}


def is_sys_executable(node: ast.AST, names: set[str]) -> bool:
    return (isinstance(node, ast.Attribute) and node.attr == "executable"
            and isinstance(node.value, ast.Name) and node.value.id in names)


def executable_aliases(tree: ast.AST, names: set[str]) -> set[str]:
    """Plain names bound to sys.executable anywhere in the module, whatever the scope."""
    aliases = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "sys":
            aliases |= {a.asname or a.name for a in node.names if a.name == "executable"}
        elif isinstance(node, ast.Assign) and is_sys_executable(node.value, names):
            aliases |= {t.id for t in node.targets if isinstance(t, ast.Name)}
        elif (isinstance(node, (ast.AnnAssign, ast.NamedExpr)) and node.value is not None
              and is_sys_executable(node.value, names) and isinstance(node.target, ast.Name)):
            aliases.add(node.target.id)
    return aliases


def is_head(node: ast.AST, names: set[str], aliases: set[str]) -> bool:
    if is_sys_executable(node, names):
        return True
    if isinstance(node, ast.Name):
        return node.id in aliases
    return (isinstance(node, ast.Constant) and isinstance(node.value, str)
            and INTERPRETER_NAME.fullmatch(node.value) is not None)


def constant(node: ast.AST, value: str) -> bool:
    return isinstance(node, ast.Constant) and node.value == value


def argv_findings(tree: ast.AST) -> list[tuple[int, str]]:
    """Rule 1: interpreter-first displays whose next two elements are not "-I", "-S"."""
    names = sys_names(tree)
    aliases = executable_aliases(tree, names)
    found = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.List, ast.Tuple)) and node.elts and is_head(node.elts[0], names, aliases):
            rest = node.elts[1:3]
            if not (len(rest) == 2 and constant(rest[0], "-I") and constant(rest[1], "-S")):
                found.append((node.lineno, "argv display without -I -S after the interpreter"))
    return found


def join_continuations(text: str) -> list[tuple[int, str]]:
    """Join backslash-continued lines first; each joined line keeps the index of its first line."""
    out, buf, first = [], None, 0
    for index, line in enumerate(text.split("\n")):
        if buf is None:
            buf, first = "", index
        if line.endswith("\\"):
            buf += line[:-1]
            continue
        out.append((first, buf + line))
        buf = None
    if buf is not None:
        out.append((first, buf))
    return out


def shell_line_bad(line: str) -> bool:
    """Rule 3's line test: True when the line launches a named tool other than as python3 -I -S."""
    if not TOOL_PATH.search(line) or not PYTHON_WORD.search(line) or STDIN_LAUNCH.search(line):
        return False
    return any(not NO_SITE_BEFORE.search(line[:m.start()]) for m in TOOL_PATH.finditer(line))


def literal_parts(source: str, node: ast.Constant) -> list[tuple[int, int, bool]]:
    """(value offset, first physical line, spans lines) per source literal of a constant, if readable."""
    lines = source.split("\n")
    try:
        segment = "\n".join(lines[node.lineno - 1:node.end_lineno])
        tokens = list(tokenize.generate_tokens(io.StringIO(segment).readline))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return []
    parts, offset = [], 0
    start = (1, node.col_offset)
    end = (node.end_lineno - node.lineno + 1, node.end_col_offset)
    for token in tokens:
        if token.type != tokenize.STRING or token.start < start or token.end > end:
            continue
        try:
            value = ast.literal_eval(token.string)
        except (ValueError, SyntaxError):
            return []
        if not isinstance(value, str):
            return []
        parts.append((offset, node.lineno + token.start[0] - 1, token.start[0] != token.end[0]))
        offset += len(value)
    return parts if offset == len(node.value) else []


def line_of(node: ast.Constant, parts: list[tuple[int, int, bool]], offset: int) -> int:
    """The physical line of the source literal that holds offset; else the first line plus newlines."""
    chosen = [part for part in parts if part[0] <= offset]
    if not chosen:
        return node.lineno + node.value.count("\n", 0, offset)
    start, line, spans = chosen[-1]
    return line + node.value.count("\n", start, offset) if spans else line


def program_text_findings(source: str, tree: ast.AST) -> list[tuple[int, str]]:
    """Rules 2 and 4 over string constants: argv text, named-tool lines and zero core limits."""
    found = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
            continue
        value = node.value
        parts = literal_parts(source, node)
        for m in ARGV_TEXT.finditer(value):
            if not ARGV_TEXT_OK.match(value, m.end()):
                found.append((line_of(node, parts, m.start()), "2a: argv text without -I -S"))
        starts = [0]
        for piece in value.split("\n")[:-1]:
            starts.append(starts[-1] + len(piece) + 1)
        for index, line in join_continuations(value):
            if shell_line_bad(line):
                found.append((line_of(node, parts, starts[index]), "2b: named-tool line without python3 -I -S"))
        for m in CORE_ZERO.finditer(value):
            found.append((line_of(node, parts, m.start()), "4: soft core limit of 0 in program text"))
    return found


def core_limit_findings(tree: ast.AST) -> list[tuple[int, str]]:
    """Rule 4 in code: setrlimit(..., RLIMIT_CORE, (0, ...))."""
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or len(node.args) < 2:
            continue
        func = node.func
        name = func.attr if isinstance(func, ast.Attribute) else func.id if isinstance(func, ast.Name) else ""
        first, second = node.args[0], node.args[1]
        if (name.endswith("setrlimit") and isinstance(first, ast.Attribute) and first.attr == "RLIMIT_CORE"
                and isinstance(second, (ast.Tuple, ast.List)) and second.elts and constant(second.elts[0], 0)):
            found.append((node.lineno, "4: soft core limit of 0"))
    return found


def python_findings(source: str) -> list[tuple[int, str]]:
    tree = ast.parse(source)
    return sorted(argv_findings(tree) + program_text_findings(source, tree) + core_limit_findings(tree))


def shell_findings(text: str) -> list[tuple[int, str]]:
    found = []
    for index, line in join_continuations(text):
        if line.lstrip().startswith("#"):
            continue
        if shell_line_bad(line):
            found.append((index + 1, "3: named-tool launch without python3 -I -S"))
    return found


def tree_findings(root: Path) -> list[tuple[str, int, str, str]]:
    """Every raw finding under root/tools, with the stripped physical line it names."""
    out = []
    for path in sorted((root / "tools").glob("*.py")) + sorted((root / "tools").glob("*.sh")):
        text = path.read_text(encoding="utf-8")
        lines = text.split("\n")
        found = python_findings(text) if path.suffix == ".py" else shell_findings(text)
        for line, reason in found:
            out.append((path.name, line, reason, lines[line - 1].strip() if 0 < line <= len(lines) else ""))
    return out


# (file, pattern for the whole stripped line, count, reason).
REC = "orchestration record launch or refused row: the hook accepts only the -I -c record form"
REG = "PY fixture row of the registry suite: hook-validated data or a deliberately refused form"
SELF = "product self re-exec or its test: the record and hook forms stay -I only"
PROBE = ("refused launch form held as a probe, or a workflow launch line or count pin that stays -I"
         " because top-level workflow launches keep -I alone")
CHOKE = ("LIMIT_LAUNCH re-exec: every caller of run_child passes -I in the rest of the arguments, so"
         " the final argv carries -S then -I")
OWN = "this check's own probe, which runs the -I form alone on purpose"
COMPARE = "a comparison with a parsed run line, not a launch"
EXCEPTIONS: tuple[tuple[str, str, int, str], ...] = (
    ('migrate-todo-aei.py', 'os\\.execv\\(sys\\.executable, \\[sys\\.executable, "\\-I", os\\.path\\.abspath\\(__file__\\)\\] \\+ sys\\.argv\\[1:\\]\\)', 1, SELF),
    ('orch-enumerate-backlog.py', 'os\\.execv\\(sys\\.executable, \\[sys\\.executable, "\\-I", os\\.path\\.abspath\\(__file__\\)\\] \\+ sys\\.argv\\[1:\\]\\)', 1, SELF),
    ('orch_doctor.py', 'os\\.execv\\(sys\\.executable, \\[sys\\.executable, "\\-I", os\\.path\\.abspath\\(__file__\\)\\] \\+ sys\\.argv\\[1:\\]\\)', 1, SELF),
    ('test-check-pr-text.py', '"os\\.execv\\(sys\\.executable, \\[sys\\.executable, \'\\-S\', \\*sys\\.argv\\[4:\\]\\]\\)\\\\n"\\)', 1, CHOKE),
    ('test-child-launch-site.py', 'child = subprocess\\.run\\(\\[sys\\.executable, \\*options, "\\-c", PROBE_PROGRAM\\], capture_output=True,', 1, OWN),
    ('test-orch-enumerate-backlog.py', 'return subprocess\\.run\\(\\[sys\\.executable, "\\-I", str\\(SCRIPT\\), \\*\\[str\\(a\\) for a in args\\]\\],', 3, REC),
    ('test-orch-enumerate-backlog.py', 'r = subprocess\\.run\\(\\[sys\\.executable, "\\-I", "\\-c", VALIDATE_PROG, str\\(HOOK\\)\\],', 1, REC),
    ('test-orch-enumerate-backlog.py', 'argv = \\[sys\\.executable, "\\-I", "tools/orch\\-enumerate\\-backlog\\.py", str\\(path\\)\\]', 2, REC),
    ('test-orch-enumerate-backlog.py', 'r = subprocess\\.run\\(\\[sys\\.executable, "\\-I", "\\-c", ENUMERATE_PROG, str\\(HOOK\\), str\\(REPO_ROOT\\),', 3, REC),
    ('test-orch-enumerate-backlog.py', 'argv = \\[sys\\.executable, "\\-I", "\\-c", "import time; time\\.sleep\\(90\\)"\\]', 1, REC),
    ('test-orch-enumerate-backlog.py', 'r = subprocess\\.run\\(\\[sys\\.executable, "\\-I", "\\-c", CLASS_PROBE_PROG, str\\(SCRIPT\\),', 1, REC),
    ('test-orch-enumerate-backlog.py', 'm = subprocess\\.run\\(\\[sys\\.executable, "\\-I", str\\(MIGRATE\\), "\\-\\-dump\\-old\\-cells",', 1, REC),
    ('test-orch-enumerate-backlog.py', 'r = subprocess\\.run\\(\\[sys\\.executable, "\\-I", "\\-B", "\\-c", PROPERTY_PROG, str\\(SCRIPT\\), str\\(HOOK\\),', 1, REC),
    ('test-orch-enumerate-backlog.py', 'probe = subprocess\\.run\\(\\[sys\\.executable, str\\(tooldir / "probe\\.py"\\)\\], capture_output=True,', 1, REC),
    ('test-orch-enumerate-backlog.py', 'r = subprocess\\.run\\(\\[sys\\.executable, str\\(copy\\), str\\(path\\)\\], capture_output=True, text=True,', 1, REC),
    ('test-orch-enumerate-backlog.py', 'r = subprocess\\.run\\(\\[sys\\.executable, "\\-I", "\\-c", HOOK_EVIDENCE_PROG, str\\(HOOK\\),', 1, REC),
    ('test-orch-enumerate-backlog.py', 'r = subprocess\\.run\\(\\[sys\\.executable, "\\-c", FAILED_REEXEC_PROG, str\\(SCRIPT\\), str\\(missing\\),', 1, REC),
    ('test-orch-enumerate-backlog.py', 'os\\.execv\\(sys\\.executable, \\[sys\\.executable, "\\-I"\\] \\+ sys\\.argv\\[2:\\]\\)', 1, REC),
    ('test-orch-enumerate-backlog.py', 'return subprocess\\.run\\(\\[sys\\.executable, "\\-I", str\\(script\\), \\*\\[str\\(a\\) for a in args\\]\\],', 1, REC),
    ('test-orch-enumerate-backlog.py', 'r = subprocess\\.run\\(\\[sys\\.executable, "\\-I", "\\-c", GONE_CWD_PROG, str\\(gone\\), str\\(script\\),', 1, REC),
    ('test-orch-enumerate-backlog.py', 'r = subprocess\\.run\\(\\[sys\\.executable, "\\-I", "\\-B", "\\-c", GUARD_PROG, str\\(script\\), stage,', 1, REC),
    ('test-orch-enumerate-backlog.py', 'return subprocess\\.run\\(\\[sys\\.executable, "\\-I", "\\-B", "\\-c", GUARD_PROG, str\\(script\\), stage,', 1, REC),
    ('test-orch-migrate-todo.py', 'return subprocess\\.run\\(\\[sys\\.executable, "\\-I", str\\(script\\), \\*\\[str\\(a\\) for a in args\\]\\],', 2, REC),
    ('test-orch-migrate-todo.py', 'v = subprocess\\.run\\(\\[sys\\.executable, "\\-I", "\\-c", VALIDATE_PROG, str\\(HOOK\\)\\],', 1, REC),
    ('test-orch-migrate-todo.py', 'r = subprocess\\.run\\(\\[sys\\.executable, "\\-I", "\\-c", RACE_PROG, str\\(MIGRATE\\), str\\(self\\.src\\),', 1, REC),
    ('test-orch-migrate-todo.py', 'r = subprocess\\.run\\(\\[sys\\.executable, "\\-I", str\\(MIGRATE\\), str\\(self\\.src\\), str\\(self\\.dst\\)\\],', 1, REC),
    ('test-orch-migrate-todo.py', 'r = subprocess\\.run\\(\\[sys\\.executable, "\\-I", "\\-c", CLASS_PROBE_PROG, str\\(MIGRATE\\),', 1, REC),
    ('test-orch-migrate-todo.py', 'r = subprocess\\.run\\(\\[sys\\.executable, "\\-I", "\\-B", "\\-c", AGREEMENT_PROG, str\\(MIGRATE\\),', 1, REC),
    ('test-orch-migrate-todo.py', 'probe = subprocess\\.run\\(\\[sys\\.executable, str\\(tooldir / "probe\\.py"\\)\\], capture_output=True,', 1, REC),
    ('test-orch-migrate-todo.py', 'r = subprocess\\.run\\(\\[sys\\.executable, str\\(copy\\), str\\(self\\.src\\), str\\(self\\.dst\\)\\],', 1, REC),
    ('test-orch-migrate-todo.py', 'return subprocess\\.run\\(\\[sys\\.executable, "\\-I", str\\(MIGRATE\\), \\*\\[str\\(a\\) for a in args\\]\\],', 2, REC),
    ('test-orch-migrate-todo.py', 'r = subprocess\\.run\\(\\[sys\\.executable, "\\-I", "\\-c", RESOLVES_PROG, str\\(MIGRATE\\), str\\(self\\.src\\),', 1, REC),
    ('test-orch-migrate-todo.py', 'r = subprocess\\.run\\(\\[sys\\.executable, "\\-c", FAILED_REEXEC_PROG, str\\(MIGRATE\\), str\\(missing\\),', 1, REC),
    ('test-orch-migrate-todo.py', 'os\\.execv\\(sys\\.executable, \\[sys\\.executable, "\\-I"\\] \\+ sys\\.argv\\[2:\\]\\)', 1, REC),
    ('test-orch-migrate-todo.py', 'r = subprocess\\.run\\(\\[sys\\.executable, "\\-I", "\\-c", GONE_CWD_PROG, str\\(gone\\), str\\(script\\),', 1, REC),
    ('test-orch-migrate-todo.py', 'r = subprocess\\.run\\(\\[sys\\.executable, "\\-I", "\\-B", "\\-c", GUARD_PROG, str\\(script\\), stage,', 1, REC),
    ('test-orch-migrate-todo.py', 'return subprocess\\.run\\(\\[sys\\.executable, "\\-I", "\\-B", "\\-c", GUARD_PROG, str\\(script\\), stage,', 1, REC),
    ('test-orch-stage2-hooks.py', '"enumerator": \\{"argv": \\[sys\\.executable, "\\-I", "\\-c", ENUM_FIXTURE, str\\(self\\.backlog\\)\\],', 1, REC),
    ('test-orch-stage2-hooks.py', 'return run_doctor_recorded\\(self, \\[sys\\.executable, "\\-I", str\\(HOOK\\), action\\],', 1, REC),
    ('test-orch-stage2-hooks.py', 'return run_doctor_recorded\\(self, \\[sys\\.executable, "\\-I", str\\(DOCTOR\\), \\*args, "\\-\\-root", str\\(self\\.repo\\)\\],', 1, REC),
    ('test-orch-stage2-hooks.py', '"argv": \\[sys\\.executable, "\\-I", "\\-c", ENUM_FIXTURE, str\\(self\\.backlog\\)\\], "timeout": "fast"\\}\\)\\)', 1, REC),
    ('test-orch-stage2-hooks.py', 'r = run_doctor_recorded\\(self, \\[sys\\.executable, "\\-I", "\\-c", REAPER_PROG, str\\(report\\),', 1, REC),
    ('test-orch-stage2-hooks.py', 'r, rep = self\\.run_reaped\\(\\[sys\\.executable, "\\-I", "\\-c", STANDIN_HOOK, str\\(lock\\), str\\(ready\\),', 1, REC),
    ('test-orch-stage2-hooks.py', 'argv = \\[sys\\.executable, "\\-I", "\\-c", SLEEPING_ENUM_FIXTURE\\]', 1, REC),
    ('test-orch-stage2-hooks.py', 'r, rep = self\\.run_reaped\\(\\[sys\\.executable, "\\-I", "\\-c", RECORDING_HOOK_PROG, str\\(HOOK\\),', 1, REC),
    ('test-orch-stage2-hooks.py', 'argv = \\[sys\\.executable, "\\-I", "\\-c", WRITING_ENUM_FIXTURE, str\\(self\\.backlog\\), str\\(mark\\)\\]', 1, REC),
    ('test-orch-stage2-hooks.py', 'r, rep = self\\.run_reaped\\(\\[sys\\.executable, "\\-I", "\\-c", RECORDING_HOOK_PROG,', 1, REC),
    ('test-orch-stage2-hooks.py', 'r = run_doctor_recorded\\(self, \\[sys\\.executable, "\\-I", "\\-c", SIGCHLD_IGNORED_PROG,', 1, REC),
    ('test-orch-stage2-hooks.py', 'r, rep = self\\.run_reaped\\(\\[sys\\.executable, "\\-I", "\\-c", prog, str\\(HOOK\\), str\\(record\\),', 1, REC),
    ('test-orch-stage2-hooks.py', 'once = \\[sys\\.executable, "\\-I", "\\-c", ENUM_FIXTURE, str\\(self\\.backlog\\)\\]', 1, REC),
    ('test-orch-stage2-hooks.py', 'twice = \\[sys\\.executable, "\\-I", "\\-c", self\\.TWICE\\] \\+ once', 1, REC),
    ('test-orch-stage2-hooks.py', 'fails = \\[sys\\.executable, "\\-I", "\\-c", self\\.FAILS\\] \\+ once', 1, REC),
    ('test-orch-stage2-hooks.py', 'run_doctor_recorded\\(None, \\[sys\\.executable, "\\-I", "\\-c", prints, REFUSAL_PREFIX\\] \\+ once,', 1, REC),
    ('test-orch-stage2-hooks.py', 'for argv in \\(\\[sys\\.executable, "\\-I", "\\-c", ENUM_FIXTURE, str\\(self\\.backlog\\)\\],', 1, REC),
    ('test-orch-stage2-hooks.py', '\\[sys\\.executable, "\\-I", "\\-c", WRITING_ENUM_FIXTURE, str\\(self\\.backlog\\), str\\(marker\\)\\]\\):', 1, REC),
    ('test-orch-stage2-hooks.py', 'fixture = \\[sys\\.executable, "\\-I", "\\-c", ENUM_FIXTURE, str\\(self\\.backlog\\)\\]', 1, REC),
    ('test-orch-stage2-hooks.py', 'rows = \\(\\("a \\-c program without the record", \\[sys\\.executable, "\\-I", "\\-c", "pass"\\], ENUM_TIMEOUT,', 1, REC),
    ('test-orch-stage2-hooks.py', '\\(sys\\.executable, "\\-I", "\\-c", "pass"\\), ENUM_TIMEOUT, self\\.REFUSED\\),', 1, REC),
    ('test-orch-stage2-hooks.py', '\\[sys\\.executable, "\\-I", EqualToAll\\("\\-cpass"\\)\\] \\+ fixture\\[3:\\], ENUM_TIMEOUT, self\\.REFUSED\\),', 1, REC),
    ('test-orch-stage2-hooks.py', '\\("a joined \\-c and command before the program", \\[sys\\.executable, "\\-I", "\\-cpass"\\] \\+ fixture\\[3:\\],', 1, REC),
    ('test-orch-stage2-hooks.py', '\\("\\-I and \\-c joined", \\[sys\\.executable, "\\-Ic"\\] \\+ fixture\\[3:\\], ENUM_TIMEOUT, self\\.REFUSED\\),', 1, REC),
    ('test-orch-stage2-hooks.py', '\\("\\-c before \\-I", \\[sys\\.executable, "\\-c", "\\-I"\\] \\+ fixture\\[3:\\], ENUM_TIMEOUT, self\\.REFUSED\\),', 1, REC),
    ('test-orch-stage2-hooks.py', '\\("another option in place of \\-I", \\[sys\\.executable, "\\-u"\\] \\+ fixture\\[2:\\], ENUM_TIMEOUT,', 1, REC),
    ('test-orch-stage2-hooks.py', '\\[sys\\.executable, "\\-I", "\\-c", self\\.ERASES, str\\(self\\.backlog\\)\\], ENUM_TIMEOUT, self\\.REFUSED\\),', 1, REC),
    ('test-orch-stage2-hooks.py', '\\[sys\\.executable, "\\-I", "\\-c", self\\.FORGES, str\\(self\\.backlog\\)\\], ENUM_TIMEOUT, self\\.REFUSED\\),', 1, REC),
    ('test-orch-stage2-hooks.py', '\\[sys\\.executable, "\\-I", "\\-c", self\\.READS_ENVIRONMENT, str\\(self\\.backlog\\)\\], ENUM_TIMEOUT,', 1, REC),
    ('test-orch-stage2-hooks.py', '\\[sys\\.executable, "\\-I", "\\-c", self\\.SEARCHES, str\\(self\\.backlog\\)\\], ENUM_TIMEOUT, self\\.REFUSED\\),', 1, REC),
    ('test-orch-stage2-hooks.py', '\\("a \\-c program that holds the record only as text", \\[sys\\.executable, "\\-I", "\\-c", as_text\\],', 1, REC),
    ('test-orch-stage2-hooks.py', '\\[sys\\.executable, "\\-I", "\\-c", after_exit\\], ENUM_TIMEOUT, self\\.REFUSED\\),', 1, REC),
    ('test-orch-stage2-hooks.py', '\\("a \\-c program run without \\-I", \\[sys\\.executable\\] \\+ fixture\\[2:\\], ENUM_TIMEOUT, self\\.REFUSED\\),', 1, REC),
    ('test-orch-stage2-hooks.py', '\\("a \\-c program run by another interpreter", \\["python3"\\] \\+ fixture\\[1:\\], ENUM_TIMEOUT,', 1, REC),
    ('test-orch-stage2-hooks.py', 'rows \\+= tuple\\(\\("the record followed by " \\+ name, \\[sys\\.executable, "\\-I", "\\-c", program\\], ENUM_TIMEOUT,', 1, REC),
    ('test-orch-stage2-hooks.py', '\\[sys\\.executable, "\\-Icpass"\\] \\+ rest\\),', 1, REC),
    ('test-orch-stage2-hooks.py', '\\("an \\-X option whose value is \\-I, which leaves isolation off", \\[sys\\.executable, "\\-X\\-I"\\] \\+ rest\\),', 1, REC),
    ('test-orch-stage2-hooks.py', '\\("\\- in place of \\-I", \\[sys\\.executable, "\\-"\\] \\+ rest\\),', 1, REC),
    ('test-orch-stage2-hooks.py', '\\("I in place of \\-I", \\[sys\\.executable, "I"\\] \\+ rest\\),', 1, REC),
    ('test-orch-stage2-hooks.py', 'unmarked_enumerator = \\{"argv": \\[sys\\.executable, "\\-I", "\\-c", "pass"\\]\\}', 1, REC),
    ('test-orch-stage2-hooks.py', '"argv": \\[sys\\.executable, "\\-I", "\\-c", SLEEPING_ENUM_FIXTURE\\], "timeout": 1\\}\\)\\)', 1, REC),
    ('test-orch-stage2-hooks.py', 'argv = \\[sys\\.executable, "\\-I", "\\-c", program\\]', 1, REC),
    ('test-orch-stage2-hooks.py', 'if run\\["declared_enumerator_defect"\\]\\(\\{"argv": \\[sys\\.executable, "\\-I", "\\-c", programs\\[0\\] \\+ "pass\\\\n"\\]\\}\\) is None:', 1, REC),
    ('test-orch-stage2-hooks.py', 'result = run_doctor_recorded\\(self, \\[sys\\.executable, "\\-I", "\\-c", self\\.PIN_PROGRAM,', 1, REC),
    ('test-orch-stage2-hooks.py', 'fixture = \\[sys\\.executable, "\\-I", "\\-c", program, str\\(self\\.backlog\\)\\]', 1, REC),
    ('test-orch-stage2-hooks.py', '"argv": \\[sys\\.executable, "\\-I"\\] \\+ operands, "timeout": ENUM_TIMEOUT\\}\\)\\)', 1, REC),
    ('test-orch-stage2-hooks.py', 'r = run_doctor_recorded\\(self, \\[sys\\.executable, "\\-I", str\\(copy\\), "preflight", kind,', 1, REC),
    ('test-orch-stage2-hooks.py', 'return run_doctor_recorded\\(self, \\[sys\\.executable, "\\-I", str\\(DOCTOR\\), \\*args, "\\-\\-root",', 2, REC),
    ('test-orch-stage2-hooks.py', '"argv": \\[sys\\.executable, "\\-I", "\\-c", WRITING_ENUM_FIXTURE, str\\(self\\.backlog\\), str\\(marker\\)\\],', 2, REC),
    ('test-orch-stage2-hooks.py', 'probe = run_doctor_recorded\\(self, \\[sys\\.executable, str\\(tooldir / "probe\\.py"\\)\\], capture_output=True,', 1, REC),
    ('test-orch-stage2-hooks.py', 'r = run_doctor_recorded\\(self, \\[sys\\.executable, str\\(copy\\), "preflight", "stop", "\\-\\-root",', 1, REC),
    ('test-orch-stage2-hooks.py', 'r = run_doctor_recorded\\(self, \\[sys\\.executable, "\\-c", FAILED_REEXEC_PROG, str\\(DOCTOR\\), str\\(missing\\)\\],', 1, REC),
    ('test-orch-stage2-hooks.py', 'r = run_doctor_recorded\\(self, \\[sys\\.executable, "\\-I", str\\(DOCTOR\\)\\], capture_output=True, text=True,', 1, REC),
    ('test-orch-stage2-hooks.py', 'r = run_doctor_recorded\\(self, \\[sys\\.executable, "\\-I", str\\(DOCTOR\\), "\\-\\-help"\\], capture_output=True,', 2, REC),
    ('test-orch-stage2-hooks.py', 'r = run_doctor_recorded\\(self, \\[sys\\.executable, "\\-I", "\\-c", STALE_TS_PROG, str\\(DOCTOR\\),', 1, REC),
    ('test-orch-stage2-hooks.py', 'r = run_doctor_recorded\\(self, \\[sys\\.executable, "\\-I", "\\-c", AUDIT_LEAVES_PROG, str\\(DOCTOR\\),', 1, REC),
    ('test-orch-stage2-hooks.py', 'return run_doctor_recorded\\(self, \\[sys\\.executable, "\\-I", str\\(DOCTOR\\), "\\-\\-resume\\-audit",', 1, REC),
    ('test-orch-stage2-hooks.py', 'return \\{"argv": \\[sys\\.executable, "\\-I", "\\-c", ENUM_FIXTURE, str\\(self\\.backlog\\), 5\\],', 1, REC),
    ('test-orch-stage2-hooks.py', 'argv = \\[sys\\.executable, "\\-I", str\\(HOOK\\), "orch_resume_audit"\\]', 1, REC),
    ('test-orch-stage2-hooks.py', 'argv = \\[sys\\.executable, "\\-I", "\\-c", PREVIEW_PATH_PROG, str\\(HOOK\\), str\\(self\\.repo\\),', 1, REC),
    ('test-orch-stage2-hooks.py', 'argv = \\[sys\\.executable, "\\-I", "\\-c", OPEN_TRACE_PROG, str\\(HOOK\\), str\\(self\\.repo\\),', 1, REC),
    ('test-orch-stage2-hooks.py', 'r = run_doctor_recorded\\(self, \\[sys\\.executable, "\\-I", "\\-c", prog or FAULT_PROG, str\\(DOCTOR\\),', 1, REC),
    ('test-orch-stage2-hooks.py', 'r = run_doctor_recorded\\(self, \\[sys\\.executable, "\\-I", "\\-c", RESTORE_PROG, str\\(DOCTOR\\),', 1, REC),
    ('test-orch-stage2-hooks.py', 'return \\[sys\\.executable, "\\-I", "\\-c", self\\.PROG, text, sleep, code\\]', 1, REC),
    ('test-orch-stage2-hooks.py', 'touch = \\[sys\\.executable, "\\-I", "\\-c", "import sys; open\\(sys\\.argv\\[1\\], \'w\'\\)\\.close\\(\\)", str\\(marker\\)\\]', 1, REC),
    ('test-orch-stage2-hooks.py', 'argv = \\[sys\\.executable, "\\-I", "\\-c", "import sys; print\\(sys\\.argv\\[1\\]\\)", line\\]', 1, REC),
    ('test-orch-stage2-hooks.py', 'return \\(\\[sys\\.executable, "\\-I", "\\-c", MARK_PROG, str\\(test\\.marker\\)\\],', 1, REC),
    ('test-orchestration-registry.py', '"argv": \\[PY, "\\-I", "tools/orch\\-enumerate\\-backlog\\.py", "/opt/x/private/TODO\\.md"\\],', 1, REG),
    ('test-orchestration-registry.py', '\\[sys\\.executable, "\\-I", str\\(VALIDATOR\\), str\\(path\\)\\],', 1, REG),
    ('test-orchestration-registry.py', '\\[sys\\.executable, "\\-I", str\\(VALIDATOR\\), str\\(p\\)\\], capture_output=True, text=True,', 2, REG),
    ('test-orchestration-registry.py', 'r = subprocess\\.run\\(\\[sys\\.executable, "\\-I", str\\(VALIDATOR\\), str\\(_write\\(d, payload\\)\\)\\],', 1, REG),
    ('test-orchestration-registry.py', 'self\\._reject_stage2\\(\\{"enumerator": self\\._enum\\(argv=\\["python3", "\\-I", "tools/x\\.py"\\]\\)\\}\\)', 1, REG),
    ('test-orchestration-registry.py', 'for argv in \\(\\[PY, "tools/x\\.py", "/opt/x/private/TODO\\.md"\\],', 1, REG),
    ('test-orchestration-registry.py', '\\[PY\\]\\):', 1, REG),
    ('test-orchestration-registry.py', 'cases = \\(\\[PY, "\\-I"\\],', 1, REG),
    ('test-orchestration-registry.py', '\\[PY, "\\-I", "\\-c", "print\\(1\\)"\\],', 1, REG),
    ('test-orchestration-registry.py', '\\[PY, "\\-I", "\\-m", "json\\.tool"\\],', 1, REG),
    ('test-orchestration-registry.py', '\\[PY, "\\-I", "\\-mtools\\.py"\\],', 1, REG),
    ('test-orchestration-registry.py', '\\[PY, "\\-I", "\\-E", "tools/x\\.py"\\],', 1, REG),
    ('test-orchestration-registry.py', '\\[PY, "\\-I", "tools/enumerate"\\],', 1, REG),
    ('test-orchestration-registry.py', '\\[PY, "\\-I", "tools/enumerate\\.pyc"\\]\\)', 1, REG),
    ('test-orchestration-registry.py', 'r = self\\._run_stage2_enum\\(\\[PY, "\\-I", "tools/x\\.py", "/opt/x/private/TODO\\.md"\\]\\)', 1, REG),
    ('test-orchestration-registry.py', 'for name in \\("python", "python3", "python3\\.12", "python3\\.13t"\\):', 1, REG),
    ('test-orchestration-registry.py', 'return subprocess\\.run\\(\\[sys\\.executable, "\\-I", str\\(gate\\), str\\(reg\\)\\], capture_output=True, text=True\\)', 1, REG),
    ('test-orchestration-registry.py', '"enumerator": \\{"argv": \\[PY, "\\-I"\\] \\+ list\\(argv_tail\\), "timeout": 5\\}\\}', 1, REG),
    ('test-orchestration-registry.py', 'r = subprocess\\.run\\(\\[sys\\.executable, "\\-I", str\\(gate\\), str\\(reg\\)\\], capture_output=True, text=True\\)', 1, REG),
    ('test-orchestration-registry.py', 'r = subprocess\\.run\\(\\[sys\\.executable, "\\-I", str\\(gate\\), str\\(reg\\)\\],', 1, REG),
    ('test-orchestration-registry.py', 'interpreters = \\[PY\\] \\+ \\(\\["/usr/bin/python3"\\] if os\\.path\\.exists\\("/usr/bin/python3"\\) else \\[\\]\\)', 1, REG),
    ('test-orchestration-registry.py', 'return subprocess\\.run\\(\\[sys\\.executable, "\\-I", str\\(gate\\), str\\(reg\\)\\], capture_output=True, text=True,', 1, REG),
    ('test-release-skill-workflow.py', "'python3 \\-X utf8 tools/skill\\-release\\-date\\.py \\-\\-baseline',", 1, PROBE),
    ('test-release-skill-workflow.py', "'python3 \\-I \\\\\\\\\\\\n  tools/skill\\-release\\-date\\.py \\-\\-baseline',", 1, PROBE),
    ('test-release-skill-workflow.py', '\'"\\$\\{PYTHON:\\-python3\\}" tools/skill\\-release\\-date\\.py \\-\\-baseline\',', 1, PROBE),
    ('test-release-skill-workflow.py', '\'"python3" tools/skill\\-release\\-date\\.py \\-\\-baseline\',', 1, PROBE),
    ('test-release-skill-workflow.py', "'python3 tools/skill\\-release\\-date\\-client\\.py baseline',", 1, PROBE),
    ('test-release-skill-workflow.py', '\'"python3" \\-I tools/skill\\-release\\-date\\-client\\.py baseline\',', 1, PROBE),
    ('test-release-skill-workflow.py', "'python3 \\-X utf8 tools/skill\\-release\\-date\\-client\\.py baseline',", 1, PROBE),
    ('test-release-skill-workflow.py', "'python3 \\-I \\\\\\\\\\\\n  tools/skill\\-release\\-date\\-client\\.py baseline',", 1, PROBE),
    ('test-release-skill-workflow.py', '\'"\\$\\{PYTHON:\\-python3\\}" \\-I tools/skill\\-release\\-date\\-client\\.py baseline\',', 1, PROBE),
    ('test-release-skill-workflow.py', "'python3 \\-I tools/skill\\-release\\-date\\-client\\.py baseline',", 1, PROBE),
    ('test-release-skill-workflow.py', '\'          baseline="\\$\\(python3 \\-I tools/skill\\-release\\-date\\-client\\.py baseline\\)" \\|\\| prc=\\$\\?\',', 1, PROBE),
    ('test-release-skill-workflow.py', '\'          released="\\$\\(python3 \\-I tools/skill\\-release\\-date\\-client\\.py extract\\-file cleanlanguage/skills/cleanlanguage/SKILL\\.md\\)" \\|\\| rc=\\$\\?\',', 1, PROBE),
    ('test-release-skill-workflow.py', '\'              requirement="\\$\\(python3 \\-I tools/skill\\-release\\-date\\-client\\.py requires\\-date "\\$\\{VERSION\\}"\\)" \\|\\| rc=\\$\\?\',', 1, PROBE),
    ('test-release-skill-workflow.py', '\'              release_date="\\$\\(python3 \\-I tools/skill\\-release\\-date\\-client\\.py published\\-day "\\$\\{published_at\\}"\\)" \\|\\| rc=\\$\\?\',', 1, PROBE),
    ('test-release-skill-workflow.py', '\'            python3 \\-I tools/skill\\-release\\-date\\-client\\.py publish\\-window "\\$\\{RELEASE_DATE\\}" "\\$\\(date \\-u \\+%Y\\-%m\\-%dT%H:%M:%SZ\\)" >/dev/null \\|\\| rc=\\$\\?\',', 1, PROBE),
    ('test-release-skill-workflow.py', '\'            python3 \\-I tools/skill\\-release\\-date\\-client\\.py confirm\\-published "\\$\\{RELEASE_DATE\\}" "\\$\\{published_at\\}" >/dev/null \\|\\| rc=\\$\\?\',', 1, PROBE),
    ('test-release-skill-workflow.py', '\'            baseline="\\$\\(python3 \\-I tools/skill\\-release\\-date\\-client\\.py baseline\\)" \\|\\| prc=\\$\\?\',', 1, PROBE),
    ('test-release-skill-workflow.py', 'self\\.assertEqual\\(WORKFLOW_TEXT\\.count\\("python3 \\-I tools/skill\\-release\\-date\\-client\\.py"\\), 7\\)', 1, PROBE),
    ('test-run-all-checks.py', 'if words\\[:2\\] == \\["python3", "\\-I"\\] and len\\(words\\) > 2:', 1, COMPARE),
    ('test-shell-launch-isolation.py', "'python3 \\-X utf8 tools/skill\\-release\\-date\\.py \\-\\-baseline',", 1, PROBE),
    ('test-shell-launch-isolation.py', '\'"\\$\\{PYTHON:\\-python3\\}" tools/skill\\-release\\-date\\.py \\-\\-baseline\',', 1, PROBE),
    ('test-shell-launch-isolation.py', '\'"python3" tools/skill\\-release\\-date\\.py \\-\\-baseline\',', 1, PROBE),
    ('test-shell-launch-isolation.py', "'python3 tools/skill\\-release\\-date\\-client\\.py baseline',", 1, PROBE),
    ('test-shell-launch-isolation.py', '\'"python3" \\-I tools/skill\\-release\\-date\\-client\\.py baseline\',', 1, PROBE),
    ('test-shell-launch-isolation.py', "'python3 \\-X utf8 tools/skill\\-release\\-date\\-client\\.py baseline',", 1, PROBE),
    ('test-shell-launch-isolation.py', '\'"\\$\\{PYTHON:\\-python3\\}" \\-I tools/skill\\-release\\-date\\-client\\.py baseline\',', 1, PROBE),
    ('test-skill-version-consumers.py', "'python3 \\-X utf8 tools/skill\\-release\\-date\\.py \\-\\-baseline',", 1, PROBE),
    ('test-skill-version-consumers.py', "'python3 \\-I \\\\\\\\\\\\n  tools/skill\\-release\\-date\\.py \\-\\-baseline',", 1, PROBE),
    ('test-skill-version-consumers.py', '\'"\\$\\{PYTHON:\\-python3\\}" tools/skill\\-release\\-date\\.py \\-\\-baseline\',', 1, PROBE),
    ('test-skill-version-consumers.py', '\'"python3" tools/skill\\-release\\-date\\.py \\-\\-baseline\',', 1, PROBE),
    ('test-skill-version-consumers.py', "'python3 tools/skill\\-release\\-date\\-client\\.py baseline',", 1, PROBE),
    ('test-skill-version-consumers.py', '\'"python3" \\-I tools/skill\\-release\\-date\\-client\\.py baseline\',', 1, PROBE),
    ('test-skill-version-consumers.py', "'python3 \\-X utf8 tools/skill\\-release\\-date\\-client\\.py baseline',", 1, PROBE),
    ('test-skill-version-consumers.py', "'python3 \\-I \\\\\\\\\\\\n  tools/skill\\-release\\-date\\-client\\.py baseline',", 1, PROBE),
    ('test-skill-version-consumers.py', '\'"\\$\\{PYTHON:\\-python3\\}" \\-I tools/skill\\-release\\-date\\-client\\.py baseline\',', 1, PROBE),
    ('test-skill-version-consumers.py', "'python3 \\-I tools/skill\\-release\\-date\\-client\\.py baseline',", 1, PROBE),
    ('test-portable-text-release-date.sh', 'python3 \\-X utf8 tools/skill\\-release\\-date\\.py \\-\\-baseline', 1, PROBE),
    ('test-portable-text-release-date.sh', 'python3 \\-I \\\\', 2, PROBE),
    ('test-portable-text-release-date.sh', '"\\$\\{PYTHON:\\-python3\\}" tools/skill\\-release\\-date\\.py \\-\\-baseline', 1, PROBE),
    ('test-portable-text-release-date.sh', '"python3" tools/skill\\-release\\-date\\.py \\-\\-baseline', 1, PROBE),
    ('test-portable-text-release-date.sh', 'python3 tools/skill\\-release\\-date\\-client\\.py baseline', 1, PROBE),
    ('test-portable-text-release-date.sh', '"python3" \\-I tools/skill\\-release\\-date\\-client\\.py baseline', 1, PROBE),
    ('test-portable-text-release-date.sh', 'python3 \\-X utf8 tools/skill\\-release\\-date\\-client\\.py baseline', 1, PROBE),
    ('test-portable-text-release-date.sh', '"\\$\\{PYTHON:\\-python3\\}" \\-I tools/skill\\-release\\-date\\-client\\.py baseline', 1, PROBE),
    ('test-portable-text-release-date.sh', 'python3 \\-I tools/skill\\-release\\-date\\-client\\.py baseline', 1, PROBE),
)


def apply_exceptions(found, table=EXCEPTIONS) -> list[str]:
    """Findings no entry carries, then every entry whose match count differs from its count."""
    counts = [0] * len(table)
    left = []
    for name, line, reason, text in found:
        hit = None
        for i, (file, pattern, _count, _why) in enumerate(table):
            if file == name and re.fullmatch(pattern, text):
                hit = i
                break
        if hit is None:
            left.append(f"tools/{name}:{line}: {reason}: {text}")
        else:
            counts[hit] += 1
    for i, (file, pattern, count, _why) in enumerate(table):
        if counts[i] != count:
            left.append(f"exception entry {i} ({file}, {pattern!r}) matches {counts[i]} lines, not {count}")
    return left


PROBE_PROGRAM = (
    "import sys\n"
    "print(sys.flags.no_site, 'sitecustomize' in sys.modules, 'apport_python_hook' in sys.modules,"
    " sys.excepthook is sys.__excepthook__, getattr(sys.excepthook, '__module__', None))\n"
)
EXE = "sys." + "executable"
CLIENT = "tools/" + "skill-release-date-client.py"


def probe(*options: str) -> list[str]:
    child = subprocess.run([sys.executable, *options, "-c", PROBE_PROGRAM], capture_output=True,
                           text=True, check=True, timeout=60)
    return child.stdout.split()


class ChildLaunchSiteTest(unittest.TestCase):
    def test_tree_has_no_unexcepted_finding(self):
        self.assertEqual(apply_exceptions(tree_findings(REPO)), [])

    def test_isolated_no_site_form_keeps_site_out(self):
        self.assertEqual(probe("-I", "-S")[:4], ["1", "False", "False", "True"])

    def test_isolated_form_alone_runs_site(self):
        report = probe("-I")
        self.assertEqual(report[0], "0")
        if report[1] != "True" or report[4] != "apport_python_hook":
            self.skipTest("the apport hook is not live on this host: " + " ".join(report))
        self.assertEqual(report[2], "True")

    def test_rule_1(self):
        self.assertTrue(python_findings("import sys\n[" + EXE + ", '-I', '-c', 'x']\n"))
        self.assertFalse(python_findings("import sys\n[" + EXE + ", '-I', '-S', '-c', 'x']\n"))
        self.assertTrue(python_findings("import sys\nx = " + EXE + "\n[x, '-I', '-c', 'p']\n"))
        self.assertFalse(python_findings("import sys\nx = " + EXE + "\n[x, '-I', '-S', '-c', 'p']\n"))
        self.assertTrue(python_findings("from sys import executable as e\n(e, '-I', '-c', 'p')\n"))
        self.assertTrue(python_findings("['python3', '-I', 'x.py']\n"))
        self.assertFalse(python_findings("['python3 -I tools/x.py']\n"))

    def test_rule_2(self):
        q = '"'
        self.assertTrue(python_findings("p = " + q + "[" + EXE + ", '-I']" + q + "\n"))
        self.assertFalse(python_findings("p = " + q + "os.execv(" + EXE + ", [" + EXE
                                         + ", '-I', '-S', *a])" + q + "\n"))
        self.assertFalse(python_findings('"""Run python3 -I tools/x.py."""\n'))
        self.assertTrue(python_findings("p = 'python3 -I " + CLIENT + " baseline'\n"))
        self.assertTrue(python_findings("p = 'python3 -I \\\\\\n  " + CLIENT + " baseline'\n"))
        self.assertFalse(python_findings("p = 'python3 -I -S " + CLIENT + " baseline'\n"))
        self.assertEqual(python_findings("p = ('x\\n'\n     '[" + EXE + ", *a]\\n')\n"),
                         [(2, "2a: argv text without -I -S")])

    def test_rule_3(self):
        self.assertTrue(shell_findings("x=\"$(python3 -I " + CLIENT + " baseline)\"\n"))
        self.assertFalse(shell_findings("x=\"$(python3 -I -S " + CLIENT + " baseline)\"\n"))
        self.assertTrue(shell_findings("python3 -I \\\n  " + CLIENT + " baseline\n"))
        self.assertFalse(shell_findings("python3 -I - \"" + CLIENT + "\" <<\"EOF\"\n"))
        self.assertFalse(shell_findings("# python3 -I " + CLIENT + "\n"))
        self.assertFalse(shell_findings("python3 -I tools/test-" + "skill-release-date.py\n"))

    def test_rule_4(self):
        call = "setrlimit(resource.RLIMIT_CORE, ("
        self.assertTrue(python_findings("p = '" + call + "0, 0))'\n"))
        self.assertTrue(python_findings("p = ('resource." + call[:-2] + "\\n'\n     '  (0, 1))')\n"))
        self.assertTrue(python_findings("import resource\nresource." + call + "0, 0))\n"))
        self.assertFalse(python_findings("import resource\nresource." + call + "1, 1))\n"))

    def test_exceptions(self):
        found = [("a.py", 3, "r", "x = 1")]
        self.assertEqual(apply_exceptions(found, (("a.py", r"x = 1", 1, "why"),)), [])
        self.assertTrue(apply_exceptions(found, (("a.py", r"x = 1", 2, "why"),)))
        self.assertTrue(apply_exceptions([], (("a.py", r"x = 1", 1, "why"),)))


if __name__ == "__main__":
    unittest.main()
