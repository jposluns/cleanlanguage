#!/usr/bin/env python3
"""Best-effort lint: hold the Python child launch spellings it reads under tools/ to -I -S.

Scope: a best-effort lint over the spellings it reads; only the spellings that rules 1 to 3 and 6
below name are read. A launch written any other way is not checked, whether or not the residual
list at the end of this docstring names it. The runtime gate in the battery is
tools/battery-site-ledger.py, which records each child of bash tools/run_all_checks.sh in which
site runs and fails the battery on any child that its reviewed allowlist does not carry.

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
   backslash-continued lines, each line of the constant is held to rule 3's named-tool line test.
   A finding names the physical line of the source literal that holds the match start. In a
   literal that spans lines, that line is the literal's first line plus the newlines of the
   value before the match, so an escaped newline or a backslash-newline inside such a literal
   can shift the named line; an exception entry matches the text of the line named. A constant
   that sits on one physical line, such as a single-line f-string that holds an escaped newline,
   names that line, whatever newlines its value holds.
   (c) interpreter in text: in every f-string and every chain of +, an interpreter head of rule 1
   (sys.executable or an alias of it) placed into the text must be followed there by text that
   opens, after an optional quote, with -I -S or -IS. After #! it must be followed by -IS, since
   a shebang line passes its options as one argument. A field with a conversion or a format spec,
   such as {executable!r}, quotes a value in a message and is not read. Only an f-string or a
   chain that holds at least one literal string segment is read: a chain of names alone, such
   as sys.executable + flags, is not.
3. shell: in every tools/*.sh, after joining backslash-continued lines and skipping comment lines,
   (a) each ``python3 -I -`` stdin-program launch must be ``python3 -I -S -``, where the dash
   ends its word as bash ends an unquoted word: at white space, the end of the line, or one of
   ; & | ( ) < > (so ``-;``, ``->/dev/null`` and ``-<<TAG`` are read); (b) each line that
   names the extractor or the client by its tools/ path and holds a python or pypy word must
   launch each named path as ``python3 -I -S <path>``. A path that stands among the operands of a
   stdin-program launch, with no ; & | ` or $( and no other python word between them, is data and
   is not read; a later command on the same joined line is read. (c) on raw physical lines, not
   joined ones, the body of the first here-document whose operator (<<TAG, <<'TAG', <<"TAG" or
   <<-TAG, with a tag of one or more letters, digits and underscores that ends the word) follows
   a stdin-program launch on the same line, even one that belongs to a later command there, is
   parsed as Python and held to rules 1, 2 and 4; a body that does not parse is a finding. The
   scan fails closed: when the first << operator after the launch (not <<<) is not one of those
   forms, such as a tag that holds a hyphen or a quoted or escaped tag of another shape, or when
   no later line closes it, that line is a finding and the scan resumes on the next line.
4. core limit: a soft core limit of 0. In code, a call whose func ends in setrlimit, whose first
   argument is an attribute RLIMIT_CORE and whose second is a tuple or list display headed by the
   constant 0; in the string constants of rule 2, the pattern CORE_ZERO, whose every separator
   is a run of white space.
5. exceptions: each entry names a file, a pattern for the whole stripped physical line, a count
   and a reason; an entry that matches more or fewer findings than its count is itself a finding.
6. resolved interpreter: an AST walk of every tools/*.py. A call of realpath whose first
   argument is an interpreter head of rule 1, or a call of resolve on such a head or on a call
   that takes one as its first argument (such as Path(sys.executable).resolve()), is a finding:
   the resolved path leaves any interpreter directory at the head of PATH, so a child launched
   through it is out of the battery's site ledger. This rule is a tripwire: with its four
   exception entries, the deliberate alias tests of test-orchestration-registry.py and
   test-orch-stage2-hooks.py, it finds nothing in this tree today, and a new realpath or resolve
   alias of an interpreter head, or a drifted exception count (rule 5), fails.

This file builds its own synthetic vectors from parts at run time, so that rules 2 and 4 do not
read them in its own string constants.

No single control point exists outside the battery (tools/battery-site-ledger.py is one inside
it): under -I the interpreter ignores every PYTHON* variable, the
hook in /usr/lib/python3/dist-packages/apport_python_hook.py reads no variable that turns it off
(only /etc/default/apport, a host file outside the battery), and RLIMIT_CORE does not reach a
Python-level hook. Only -S, given at each launch, keeps sitecustomize and the hook out, so this
check reads launch spellings, one rule per spelling class.

Residuals: the check reads text and syntax trees, not execution. An argv built from variables,
text joined by str.join, format() or %, an interpreter reached through ${PYTHON} or another
shell variable, exec or eval, a multi-hop or conditional alias, an alias bound by unpacking, as a
function parameter default or imported from another module, a path-qualified interpreter string
such as /usr/bin/python3, a list headed by a wrapper rather than the interpreter, and a
shell-mode command string are not proven isolated. Rule 2 scans each constant on its own, so
text assembled at run time from several constants is read piecewise. A child that runs
``import site; site.main()`` itself passes. Rule 3 reads shell launches of the extractor and the
client by path, and stdin-program launches spelt exactly ``python3 -I -`` or ``python3 -I -S -``
with one space between words. It does not read a shell launch of any other tools/ script, such
as ``python3 -I tools/skill-version.py``; a ``python3 -I -c`` launch; a launch of a script by a
variable or a path outside tools/; a stdin-program launch with other spacing, another option,
-IS, a versioned interpreter word, or with no -I, or whose dash quotes or a backquote continue
(-'' or -"" is the word - to bash); a here-document whose operator is not on the
physical line of its stdin-program launch, or a second here-document on that line; one that
cat or another command writes to a file that a later command runs; or shell text inside Python
constants other than rule 2(b)'s named-tool line test. Rule 4 does not see a zero passed through a
helper such as cap(), an RLIMIT_CORE name imported unqualified (in code or in program text), or a
zero bound to a name first. -S disables only the Python-level hook: a fatal core signal still
enters the kernel core path wherever the soft core limit is not 1. The orchestration record
launches and the product self re-execs keep -I alone (exception table).

Known launches outside the scope (a list of what is known, not a bound: unlisted spellings are
not checked). These carry -S, but the check does not read them, so a removal is not caught:
tools/test-portable-text-release-date.sh:153, 160 and 329; the stand-in client re-exec at
tools/test-portable-text-release-date.sh:400, in the file that cat writes at :393;
tools/test-ci-status.sh:329, 518, 578, 630, 3635, 4092, 4119, 4121, 4138, 4164, 4237, 4346,
4433 and 4496; tools/release-package.sh:347, 549, 556, 558 and 564;
tools/ci-status.sh:196 and 259; tools/pages-build.sh:55; tools/check-portable-text-sync.sh:233,
234, 236, 242 and 260; tools/release-dry-run.sh:624, 783, 789, 802 to 806, 810 to 812, 815
and 910; the ledger tool launches at tools/run_all_checks.sh:89, 98, 121 and 130;
the fixture wrapper text that tools/test-release-dry-run-refs.py:1551, 3295, 3352 and 3405
writes; and the hosted and pre-tag fixture launches of tools/test-release-dry-run-refs.py,
-I -S as call arguments, which rule 1 does not read. These pass the caller's arguments to an
interpreter reached by a resolved path, so their flags are the caller's: the stand-in python3
wrappers of tools/test-ci-status.sh and the recording wrappers of
tools/test-release-dry-run-refs.py. These only print the version, which exits before site
runs: tools/pages-build.sh:56 and 59. These keep -I alone: tools/release-package.sh:609, whose
program imports PyYAML from the site directories that -S removes; tools/pages-build.sh:67, the
gate launch ``python3 -I "$@"`` that tools/test-shell-launch-isolation.py pins; the
``python3 -I tools/skill-version.py`` launches at tools/check-portable-text-sync.sh:85 and
tools/release-dry-run.sh:536, a spelling that tools/test-version-selectors.sh pins; the
workflow run texts replayed at tools/test-version-selectors.sh:334 and 364 and
tools/test-release-skill-workflow.py:1140 and 1157, since top-level workflow launches keep -I
alone; the run_all_checks.sh suite launches; and the planted command text at
tools/test-release-package-dist.py:814 (ANCHOR rows in battery-site-ledger.tsv). The check reads only
tools/; launches elsewhere are neither read nor listed, such as the child launches of the vendored
hook in plugin/aiqt-guardrails-hooks/hooks/scripts/aiqt_hooks.py (for example :14253, which
carries -I -B without -S).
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
ARGV_TEXT_OK = re.compile(r"\s*(['\"])-I\1\s*,\s*(['\"])-S\2\s*[,\]]")
CORE_ZERO = re.compile(r"setrlimit\s*\(\s*resource\.RLIMIT_CORE\s*,\s*[(\[]\s*0\s*,")
TOOL_PATH = re.compile(r"(?<![A-Za-z0-9_-])tools/skill-release-date(?:-client)?\.py(?![\w.-])")
PYTHON_WORD = re.compile(r"(?<!\.)(?:python|pypy)[0-9.]*(?![\w-])")
NO_SITE_BEFORE = re.compile(r"(?:^|(?<=[ \t(|&;!`\"']))python3 -I -S $")
# The dash of a stdin-program launch ends its word where bash ends an unquoted word: at white
# space, the end of the line, or one of ; & | ( ) < >, so ->/dev/null, -; and -<<TAG read too.
WORD_END = r"(?=[\s;&|()<>]|$)"
STDIN_LAUNCH = re.compile(r"(?:^|(?<=[ \t(|&;!`\"']))python3 -I (?:-S )?-" + WORD_END)
STDIN_WITH_SITE = re.compile(r"(?:^|(?<=[ \t(|&;!`\"']))python3 -I -" + WORD_END)
COMMAND_BREAK = re.compile(r"[;&|`\n]|\$\(")
HERE_OP = re.compile(r"(?<!<)<<(?!<)")
HERE_DOC = re.compile(r"<<(-?)[ \t]*(?:'([A-Za-z0-9_]+)'|\"([A-Za-z0-9_]+)\"|([A-Za-z0-9_]+))(?=[\s;&|<>()]|$)")
TAIL_OK = re.compile(r"[\"']?[ \t]+-(?:I[ \t]+-S|IS)(?=\s|$)")
SHEBANG_TAIL_OK = re.compile(r" -IS(?=\s|$)")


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


def stdin_operand(prefix: str) -> bool:
    """True when the text before a path ends inside the operands of a stdin-program launch."""
    launches = list(STDIN_LAUNCH.finditer(prefix))
    if not launches:
        return False
    rest = prefix[launches[-1].end():]
    return not COMMAND_BREAK.search(rest) and not PYTHON_WORD.search(rest)


def shell_line_bad(line: str) -> bool:
    """Rule 3's line test: True when the line launches a named tool other than as python3 -I -S."""
    if not TOOL_PATH.search(line) or not PYTHON_WORD.search(line):
        return False
    return any(not NO_SITE_BEFORE.search(line[:m.start()]) and not stdin_operand(line[:m.start()])
               for m in TOOL_PATH.finditer(line))


def add_chain(node: ast.AST, links: set[int]) -> list[ast.AST]:
    """The operands of a chain of + in source order; links collects the + nodes of the chain."""
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        links.add(id(node))
        return add_chain(node.left, links) + add_chain(node.right, links)
    return [node]


def text_of(node: ast.AST | None) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def interpolation_findings(tree: ast.AST) -> list[tuple[int, str]]:
    """Rule 2c: an interpreter name placed into text by an f-string or by + must be followed there
    by -I -S (or -IS); after #! it must be followed by -IS, the one argument a shebang carries."""
    names = sys_names(tree)
    aliases = executable_aliases(tree, names)
    found, inner = [], set()
    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr):
            # A field with a conversion or a format spec ({x!r}) quotes a value in a message.
            parts = [v.value if isinstance(v, ast.FormattedValue) and v.conversion == -1
                     and v.format_spec is None else v for v in node.values]
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add) and id(node) not in inner:
            parts = add_chain(node, inner)
        else:
            continue
        if not any(text_of(part) is not None or isinstance(part, ast.JoinedStr) for part in parts):
            continue
        for i, part in enumerate(parts):
            if isinstance(part, ast.Constant) or not is_head(part, names, aliases):
                continue
            before = text_of(parts[i - 1]) if i else None
            after = text_of(parts[i + 1]) if i + 1 < len(parts) else None
            tail = SHEBANG_TAIL_OK if (before or "").endswith("#!") else TAIL_OK
            if after is None or not tail.match(after):
                found.append((part.lineno, "2c: interpreter placed in text without -I -S"))
    return found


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
        return node.lineno + (node.value.count("\n", 0, offset) if node.end_lineno > node.lineno else 0)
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


def resolved_head_findings(tree: ast.AST) -> list[tuple[int, str]]:
    """Rule 6: realpath or resolve applied to an interpreter head of rule 1."""
    names = sys_names(tree)
    aliases = executable_aliases(tree, names)
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = func.attr if isinstance(func, ast.Attribute) else func.id if isinstance(func, ast.Name) else ""
        if name == "realpath" and node.args and is_head(node.args[0], names, aliases):
            found.append((node.lineno, "6: realpath applied to an interpreter head"))
        elif name == "resolve" and isinstance(func, ast.Attribute):
            target = func.value
            if isinstance(target, ast.Call) and target.args:
                target = target.args[0]
            if is_head(target, names, aliases):
                found.append((node.lineno, "6: resolve applied to an interpreter head"))
    return found


def python_findings(source: str) -> list[tuple[int, str]]:
    tree = ast.parse(source)
    return sorted(argv_findings(tree) + program_text_findings(source, tree) + core_limit_findings(tree)
                  + interpolation_findings(tree) + resolved_head_findings(tree))


def here_doc_bodies(lines: list[str]) -> list[tuple[int, str | None]]:
    """(index of the first body line, body) of each here-document that a stdin-program launch reads.

    Fails closed: when the first here-document operator after the launch has a tag that the
    named forms do not read, or no line closes it, the entry is (line number, None) and the scan
    resumes on the next line, so no line after it is skipped."""
    out, index = [], 0
    while index < len(lines):
        line = lines[index]
        launch = STDIN_LAUNCH.search(line) if not line.lstrip().startswith("#") else None
        op = HERE_OP.search(line, launch.end()) if launch else None
        index += 1
        if op is None:
            continue
        doc = HERE_DOC.match(line, op.start())
        if doc is None:
            out.append((index, None))
            continue
        strip, tag = doc.group(1) == "-", doc.group(2) or doc.group(3) or doc.group(4)
        end = index
        while end < len(lines) and (lines[end].lstrip("\t") if strip else lines[end]) != tag:
            end += 1
        if end == len(lines):
            out.append((index, None))
            continue
        body = [part.lstrip("\t") if strip else part for part in lines[index:end]]
        out.append((index, "\n".join(body)))
        index = end + 1
    return out


def shell_findings(text: str) -> list[tuple[int, str]]:
    found = []
    for index, line in join_continuations(text):
        if line.lstrip().startswith("#"):
            continue
        if STDIN_WITH_SITE.search(line):
            found.append((index + 1, "3: stdin-program launch without python3 -I -S"))
        if shell_line_bad(line):
            found.append((index + 1, "3: named-tool launch without python3 -I -S"))
    for start, body in here_doc_bodies(text.split("\n")):
        if body is None:
            found.append((start, "3: here-document after a stdin-program launch that the check cannot read"))
            continue
        try:
            inner = python_findings(body)
        except SyntaxError:
            found.append((start, "3: here-document Python program that does not parse"))
            continue
        found.extend((start + line, "here-document " + reason) for line, reason in inner)
    return sorted(found)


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
OWN = "this check's own probe, which runs the -I form alone on purpose"
COMPARE = "a comparison with a parsed run line, not a launch"
ALIAS = "a deliberate alias test of the interpreter path, which resolves the head on purpose"
EXCEPTIONS: tuple[tuple[str, str, int, str], ...] = (
    ('migrate-todo-aei.py', 'os\\.execv\\(sys\\.executable, \\[sys\\.executable, "\\-I", os\\.path\\.abspath\\(__file__\\)\\] \\+ sys\\.argv\\[1:\\]\\)', 1, SELF),
    ('orch-enumerate-backlog.py', 'os\\.execv\\(sys\\.executable, \\[sys\\.executable, "\\-I", os\\.path\\.abspath\\(__file__\\)\\] \\+ sys\\.argv\\[1:\\]\\)', 1, SELF),
    ('orch_doctor.py', 'os\\.execv\\(sys\\.executable, \\[sys\\.executable, "\\-I", os\\.path\\.abspath\\(__file__\\)\\] \\+ sys\\.argv\\[1:\\]\\)', 1, SELF),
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
    ('test-orch-stage2-hooks.py', '\\("a path that begins with this interpreter\'s path", \\[sys\\.executable \\+ "\\-other"\\] \\+ fixture\\[1:\\]\\),', 1, REC),
    ('test-orch-stage2-hooks.py', '\\("a relative path that ends with this interpreter\'s path", \\["\\." \\+ sys\\.executable\\] \\+ fixture\\[1:\\]\\),', 1, REC),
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
    ('test-orchestration-registry.py', '"enumerator": \\{"argv": \\[PY, "\\-I"\\] \\+ list\\(argv_tail\\), "timeout": 5\\}\\}', 1, REG),
    ('test-orchestration-registry.py', 'interpreters = \\[PY\\] \\+ \\(\\["/usr/bin/python3"\\] if os\\.path\\.exists\\("/usr/bin/python3"\\) else \\[\\]\\)', 1, REG),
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
    ('test-orchestration-registry.py', 'py312 = _make_exe\\(d, "python3\\.12", os\\.path\\.realpath\\(PY\\)\\)', 1, ALIAS),
    ('test-orchestration-registry.py', 'pybare = _make_exe\\(d, "python", os\\.path\\.realpath\\(PY\\)\\)', 1, ALIAS),
    ('test-orchestration-registry.py', 'alias = _make_exe\\(d, "enumerate\\-runner", os\\.path\\.realpath\\(PY\\)\\)', 1, ALIAS),
    ('test-orch-stage2-hooks.py', 'os\\.path\\.realpath\\(sys\\.executable\\), os\\.path\\.relpath\\(sys\\.executable\\)\\]', 1, ALIAS),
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
        self.assertFalse(shell_findings("python3 -I -S - \"" + CLIENT + "\" <<\"EOF\"\nEOF\n"))
        self.assertTrue(shell_findings("python3 -I - \"" + CLIENT + "\" <<\"EOF\"\nEOF\n"))
        self.assertFalse(shell_findings("# python3 -I " + CLIENT + "\n"))
        self.assertFalse(shell_findings("python3 -I tools/test-" + "skill-release-date.py\n"))

    def test_rule_3_stdin_exemption_covers_only_its_own_command(self):
        for joiner in ("; ", " && ", " | ", " &\n", " \\\n  && ", " $("):
            text = "python3 -I -S - \"$x\" </dev/null" + joiner + "python3 -I " + CLIENT + " baseline\n"
            self.assertTrue(shell_findings(text), text)
        self.assertFalse(shell_findings("python3 -I -S - \"$x\" " + CLIENT + " </dev/null\n"))

    def test_rule_3_here_document_program(self):
        body = "import subprocess, sys\nsubprocess.run([" + EXE + ", '-I', 'x.py'])\n"
        self.assertEqual([line for line, _ in shell_findings("python3 -I -S - <<'PY'\n" + body + "PY\n")],
                         [3])
        self.assertEqual(shell_findings("x=1\npython3 -I -S - \"$1\" <<-PY\n\tprint(1)\n\tPY\n"), [])
        fixed = body.replace("'-I',", "'-I', '-S',")
        self.assertEqual(shell_findings("python3 -I -S - <<'PY'\n" + fixed + "PY\necho done\n"), [])
        self.assertTrue(shell_findings("python3 -I -S - <<'PY'\nif (:\nPY\n"))

    def test_rule_3_here_document_fails_closed(self):
        body = "import subprocess, sys\nsubprocess.run([" + EXE + ", '-I', 'x.py'])\n"
        unread = "3: here-document after a stdin-program launch that the check cannot read"
        for tag in ("PY-TAG", "'PY-TAG'", "\\PY", "'PY"):
            text = "python3 -I -S - <<" + tag + "\nx\nPY\npython3 -I -S - <<'REAL'\n" + body + "REAL\n"
            self.assertEqual(shell_findings(text), [(1, unread), (6, "here-document argv display without"
                                                                    " -I -S after the interpreter")], tag)
        text = "python3 -I -S - <<PY-TAG\nx\nPY-TAG\npython3 -I -S - <<'REAL'\n" + body + "REAL\n"
        self.assertEqual([line for line, _ in shell_findings(text)], [1, 6])
        self.assertEqual(shell_findings("python3 -I -S - <<'PY'\nprint(1)\n"), [(1, unread)])
        self.assertEqual(shell_findings("python3 -I -S - <<<'print(1)'\n"), [])
        for tag in ("'7PY'", "7PY", "\"_9\""):
            text = "python3 -I -S - <<" + tag + "\n" + body + tag.strip("'\"") + "\n"
            self.assertEqual([line for line, _ in shell_findings(text)], [3], tag)

    def test_rule_2c(self):
        head = "import sys\np = "
        self.assertTrue(python_findings(head + "f'#!{" + EXE + "} -I\\n'\n"))
        self.assertTrue(python_findings(head + "f'#!{" + EXE + "} -I -S\\n'\n"))
        self.assertFalse(python_findings(head + "f'#!{" + EXE + "} -IS\\n'\n"))
        self.assertTrue(python_findings(head + "'\"' + " + EXE + " + '\" -I -c x'\n"))
        self.assertTrue(python_findings(head + "('( \"' + " + EXE + " + '\" -I -c ' + w)\n"))
        self.assertFalse(python_findings(head + "'\"' + " + EXE + " + '\" -I -S -c x'\n"))
        self.assertTrue(python_findings("import sys\nx = " + EXE + "\np = f'{x} -I -c y'\n"))
        self.assertFalse(python_findings(head + "f'path {" + EXE + "!r} is not absolute'\n"))
        self.assertFalse(python_findings(head + "[" + EXE + ", '-I', '-S'] + rest\n"))

    def test_rule_4(self):
        call = "setrlimit(resource.RLIMIT_CORE, ("
        self.assertTrue(python_findings("p = '" + call + "0, 0))'\n"))
        self.assertTrue(python_findings("p = ('resource." + call[:-2] + "\\n'\n     '  (0, 1))')\n"))
        self.assertTrue(python_findings("import resource\nresource." + call + "0, 0))\n"))
        self.assertFalse(python_findings("import resource\nresource." + call + "1, 1))\n"))

    def test_rule_3_stdin_launch_touching_here_document(self):
        self.assertEqual(shell_findings("python3 -I -<<'PY'\nprint(1)\nPY\n"),
                         [(1, "3: stdin-program launch without python3 -I -S")])
        body = "import subprocess, sys\nsubprocess.run([" + EXE + ", '-I', 'x.py'])\n"
        self.assertEqual([line for line, _ in shell_findings("python3 -I -S -<<'PY'\n" + body + "PY\n")], [3])

    def test_rule_3_stdin_launch_with_an_attached_delimiter(self):
        """Bash ends the dash's word at ; & | ( ) < > as at white space, so each of these
        launches reads its program from stdin with site loaded unless it carries -S."""
        unsited = "3: stdin-program launch without python3 -I -S"
        for text in ("python3 -I ->/dev/null <<'PY'\nprint(1)\nPY\n", "python3 -I -;\n",
                     "python3 -I -|cat\n", "python3 -I -&\n", "(python3 -I -)\n",
                     "python3 -I -</dev/null\n", "x=$(python3 -I -)\n"):
            self.assertIn((1, unsited), shell_findings(text), text)
            self.assertNotIn((1, unsited), shell_findings(text.replace("-I -", "-I -S -", 1)), text)
        for text in ("python3 -I -x\n", "python3 -I -S -x\n", "python3 -I --\n"):
            self.assertEqual(shell_findings(text), [], text)
        body = "import subprocess, sys\nsubprocess.run([" + EXE + ", '-I', 'x.py'])\n"
        for head in ("python3 -I -S ->/dev/null <<'PY'\n", "(python3 -I -S -)<<'PY'\n"):
            self.assertEqual([line for line, _ in shell_findings(head + body + "PY\n")], [3], head)

    def test_rule_2a_needs_a_separator_after_the_no_site_flag(self):
        q = "'"
        self.assertTrue(python_findings("p = " + q + "[" + EXE + ', "-I", "-S" if False else "-c"]' + q + "\n"))
        self.assertTrue(python_findings("p = " + q * 3 + "[" + EXE + ', "-I\', "-S", "-c"]' + q * 3 + "\n"))
        self.assertFalse(python_findings("p = " + q + "[" + EXE + ', "-I", "-S"]' + q + "\n"))

    def test_rule_2_single_line_f_string_names_its_own_line(self):
        source = "import sys\ny = 1\np = f'x\\n[" + EXE + ", *a]{y}'\n"
        self.assertEqual(python_findings(source), [(3, "2a: argv text without -I -S")])

    def test_rule_6(self):
        self.assertEqual(python_findings("import os, sys\nos.path.realpath(" + EXE + ")\n"),
                         [(2, "6: realpath applied to an interpreter head")])
        self.assertTrue(python_findings("import os, sys\nPY = " + EXE + "\nos.path.realpath(PY)\n"))
        self.assertEqual(python_findings("import sys\nfrom pathlib import Path\nPath(" + EXE + ").resolve()\n"),
                         [(3, "6: resolve applied to an interpreter head")])
        self.assertFalse(python_findings("import os\nos.path.realpath(__file__)\n"))
        self.assertFalse(python_findings("import os, sys\nos.path.relpath(" + EXE + ")\n"))

    def test_exceptions(self):
        found = [("a.py", 3, "r", "x = 1")]
        self.assertEqual(apply_exceptions(found, (("a.py", r"x = 1", 1, "why"),)), [])
        self.assertTrue(apply_exceptions(found, (("a.py", r"x = 1", 2, "why"),)))
        self.assertTrue(apply_exceptions([], (("a.py", r"x = 1", 1, "why"),)))


if __name__ == "__main__":
    unittest.main()
