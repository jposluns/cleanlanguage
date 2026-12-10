#!/usr/bin/env python3
"""Tests for tools/check-install-page-test.py, the check of the digest of tools/test-install-page.py and of the
bindings of its version names in its syntax tree, which the workflow runs before the step that runs that test. The
routes that pass the check, and those of them that pass the rules of case 7 too, are listed in its docstring.

Cases 1 to 6 each run the checker as a separate process, with -I, as the workflow does; cases 7 to 9 read files of
this checkout and run nothing. Case 1 runs the committed checker in place on the committed test; cases 2 to 6 each
write a scratch tree whose tools/ folder holds a copy of the committed checker, with TEST_SHA256 renewed or set where
the case says so, beside the committed test, an edit of it or no test file, and assert the exit status and the words
of the output. The edits are made on the committed bytes of the test, each
at an anchor that must occur there exactly once; an anchor that does not fails the case, so a later change of the
test that moves an anchor fails here rather than passing an edit that was never made. Each edit adds its lines just
before the line if __name__ == "__main__": of the test, so the line of each binding it adds is known.

The edits:
- WEAKENED adds a literal rebinding BASELINE = "1.17.3" and, in the same edit, makes version_binding_problems() of the
  test skip a node on the line of that rebinding and makes version_pin_problems() skip the digest of every name that
  starts with version_b, so the checks inside the test pass it.
- REFLECTIVE adds globals()["BASELINE"] = "1.17.3", a binding that no syntax scan of names reads.
- LITERAL adds a plain literal rebinding BASELINE = "1.17.3".
- DEQUE adds a literal rebinding BASELINE = "1.17.3" together with a subclass of collections.deque, set on the
  collections module, whose extend() drops the node of that rebinding, which blinds ast.walk() in the test's own
  process.

The cases:
1. The committed checker passes the committed test.
2. WEAKENED, REFLECTIVE and DEQUE each fail on the digest, with no new digest recorded; WEAKENED and DEQUE are also
   reported by the binding scan at the line of their rebinding, since the scan runs in another process.
3. LITERAL and DEQUE, each with TEST_SHA256 renewed to its own sha256, fail on the binding scan at the line of their
   rebinding, and not on the digest.
4. A named residual: REFLECTIVE with TEST_SHA256 renewed passes, since the scan reads names in the syntax tree and
   globals() binds none. The docstring of the checker states this residual; if the scan comes to refuse such a
   binding, this case fails, so that the docstring is updated with it.
5. The checker fails closed: with no test file it exits 1 and says that the file could not be read; with a test file
   that it may not read (mode 000, a PermissionError), it exits 1 and says that the file could not be read, naming
   PermissionError; with a test that does not parse and its digest renewed, it exits 1 and says that the file could
   not be parsed. The PermissionError case fails, rather than passing, when the file can still be opened after its
   mode is set to 000, as it can for root, since it then tests nothing.
6. A malformed TEST_SHA256 fails closed: with the committed test and TEST_SHA256 set to each value of malformed(),
   made from the sha256 of that test (in upper case, with a leading space, with a trailing line feed, cut to 63
   characters, an empty string, and None), the checker exits 1 and reports the digest.
7. The rules of .github/workflows/install-page.yml, read as text: exactly 1 run line is
   python3 -I tools/check-install-page-test.py, the checker's, and exactly 1 is
   python3 -I tools/test-check-install-page-test.py, this suite's; at least 1 run line names
   tools/test-install-page.py, and each such line comes after the checker's and after this suite's; every other line
   that names tools/test-install-page.py, comments aside, is an item of a path list; the workflow has exactly 1 job;
   it holds no if: key and no continue-on-error key, either of which could let the test run when the checker or
   this suite did not pass; it holds no working-directory: key and no defaults: key, either of which could make a
   run line run a file other than the one it names; and each shell: key is shell: bash. The text rules do not read
   YAML anchors, aliases, escapes or block scalars as YAML does: a line inside a block scalar that reads as a run
   line counts as one, and a block scalar that names the test whole on a line of its own fails the 3rd rule. A key
   that the text rules do not read as one, such as a quoted key or a key with a space before its colon, is read by
   the YAML rules: the workflow, composed by PyYAML's SafeLoader, must have exactly 1 key jobs: whose value holds
   exactly 1 job, and no mapping in it may hold a key if, continue-on-error, working-directory, defaults or env, a
   key that is not a scalar, or a key shell whose value is not bash. Both kinds of rule read those keys only as
   spelled in lower case. The key env is refused since a BASH_ENV or PATH in it could make bash run another file
   before the one a run line names, or in its place. Without PyYAML, this case fails. These rules read run lines,
   path list items, the count of jobs and those keys only, never what a run text or an action does, so each route
   that the checker's residuals list under other steps, keys that the suite does not read, keys spelled in another
   letter case and lines read otherwise passes them, among them a run text that runs the test only once decoded or
   joined, a line in a block scalar that reads as the checker's run line where the checker's step was removed, a
   step between the checker's and the test's, and an earlier step that, by its run text or by an action that it
   uses, writes the files that $GITHUB_ENV and $GITHUB_PATH name; scans of another workflow refuse some of those
   routes, as the checker's residuals say.
8. The checker, the test, this suite and the workflow are each a regular file, not a symbolic link, in this
   checkout: the checker finds the test beside its own resolved path, so a checker committed as a link would read
   another test.
9. The rules of case 7 refuse each form in KEY_FORMS: the committed workflow with that form added fails them, each
   with a problem that names its key. Cases 7 and 9 both read the workflow through workflow_problems(), so a YAML
   rule that a form reaches, on the keys if, continue-on-error, working-directory, defaults, env and shell, or on
   the count of jobs under the key jobs, fails case 9 when it is dropped, even when the committed workflow still
   passes case 7. No form reaches the text rules, the step order rules among them, or the other YAML rules, such as
   the one on a key that is not a scalar: a dropped one of those passes both cases.

Exit 0 when every case passes; 1 otherwise, naming each failing case.
"""

from __future__ import annotations

import hashlib
import os
import re
import stat
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CHECKER = REPO_ROOT / "tools" / "check-install-page-test.py"
TEST = REPO_ROOT / "tools" / "test-install-page.py"
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "install-page.yml"
SUITE = REPO_ROOT / "tools" / "test-check-install-page-test.py"
CHECKER_RUN = "python3 -I tools/check-install-page-test.py"
SUITE_RUN = "python3 -I tools/test-check-install-page-test.py"
TEST_NAME = "tools/test-install-page.py"
TIMEOUT = 120
MAIN_LINE = 'if __name__ == "__main__":'
LITERAL = 'BASELINE = "1.17.3"'
DIGEST_WORDS = "the sha256 of tools/test-install-page.py is"
OK_WORDS = "check-install-page-test: ok"
DIGEST_LINE = re.compile(r'^TEST_SHA256 = "([0-9a-f]{64})"$', re.M)
# The keys that could let the test run when the checker or this suite did not pass, and those that could make a run
# line run a file other than the one it names (env, through a BASH_ENV or PATH that it sets).
GATE_KEYS = ("if", "continue-on-error")
PLACE_KEYS = ("working-directory", "defaults", "env")
# The line after which case 9 adds each form, and each form with the key that its problem must name. Each form is a
# key that the text rules of case 7 do not read as one of theirs.
KEY_ANCHOR = f"        run: {CHECKER_RUN}\n"
KEY_FORMS = (
    ('        "continue-on-error": true\n', "continue-on-error"),
    ("        continue-on-error : true\n", "continue-on-error"),
    ("        'if': always()\n", "if"),
    ('        "working-directory": site\n', "working-directory"),
    ("        defaults : {}\n", "defaults"),
    ('        "shell": sh\n', "shell"),
    ("        ? if\n        : always()\n", "if"),
    ("\n  \"other\":\n    runs-on: ubuntu-latest\n    steps:\n      - name: Other\n        shell: bash\n", "jobs"),
    ("        env:\n          BASH_ENV: tools/x.sh\n", "env"),
    ('        "env":\n          PATH: ./bin\n', "env"),
)


class EditError(Exception):
    """An edit of the test whose anchor does not occur exactly once."""


def once(text: str, old: str, new: str) -> str:
    """text with old, which must occur exactly once, replaced by new."""
    if text.count(old) != 1:
        raise EditError(f"the anchor {old!r} occurs {text.count(old)} times in {TEST_NAME}, not once")
    return text.replace(old, new)


def before_main(text: str, lines: list[str]) -> tuple[str, int]:
    """text with lines added just before its line if __name__ == "__main__":, and the line number of the 1st."""
    found = [number for number, line in enumerate(text.split("\n"), 1) if line == MAIN_LINE]
    if len(found) != 1:
        raise EditError(f"{TEST_NAME} has {len(found)} lines {MAIN_LINE!r}, not 1")
    return once(text, f"\n{MAIN_LINE}\n", "\n" + "".join(f"{line}\n" for line in lines) + f"\n\n{MAIN_LINE}\n"), found[0]


def weakened(text: str) -> tuple[str, int]:
    text, line = before_main(text, [LITERAL])
    text = once(text, "        if id(node) not in exempt:\n",
                f"        if id(node) not in exempt and node.lineno != {line}:\n")
    text = once(text, "        if digest != VERSION_PIN_SHA256.get(name):\n",
                '        if digest != VERSION_PIN_SHA256.get(name) and not name.startswith("version_b"):\n')
    return text, line


def reflective(text: str) -> tuple[str, int]:
    return before_main(text, ['globals()["BASELINE"] = "1.17.3"'])


def literal(text: str) -> tuple[str, int]:
    return before_main(text, [LITERAL])


def deque_swap(text: str) -> tuple[str, int]:
    once(text, "\nimport collections\n", "\nimport collections\n")  # the edit needs the test's own import of it
    first = before_main(text, [])[1]
    hidden = first + 10
    return before_main(text, [
        "_REAL_DEQUE = collections.deque",
        "",
        "",
        "class _Deque(_REAL_DEQUE):",
        "    def extend(self, nodes):",
        "        _REAL_DEQUE.extend(self, [node for node in nodes if not (",
        f'            getattr(node, "lineno", 0) == {hidden} and getattr(node, "id", None) == "BASELINE")])',
        "",
        "",
        'setattr(collections, "deque", _Deque)',
        LITERAL,
    ])[0], hidden


EDITS: dict[str, Callable[[str], tuple[str, int]]] = {
    "WEAKENED": weakened, "REFLECTIVE": reflective, "LITERAL": literal, "DEQUE": deque_swap}


def binding_words(line: int) -> str:
    return f"line {line} binds, annotates, deletes or declares BASELINE"


def renewed(checker: str, data: bytes) -> str:
    """The text of the checker with TEST_SHA256 renewed to the sha256 of data."""
    found = DIGEST_LINE.findall(checker)
    if len(found) != 1:
        raise EditError(f"the checker holds {len(found)} lines TEST_SHA256 = \"<digest>\", not 1")
    return once(checker, f'TEST_SHA256 = "{found[0]}"', f'TEST_SHA256 = "{hashlib.sha256(data).hexdigest()}"')


def with_digest(checker: str, literal: str) -> str:
    """The text of the checker with the value of its 1 line TEST_SHA256 = "<digest>" replaced by the Python literal
    literal."""
    found = DIGEST_LINE.findall(checker)
    if len(found) != 1:
        raise EditError(f"the checker holds {len(found)} lines TEST_SHA256 = \"<digest>\", not 1")
    return once(checker, f'TEST_SHA256 = "{found[0]}"', f"TEST_SHA256 = {literal}")


def malformed(digest: str) -> list[str]:
    """Python literals of malformed values of TEST_SHA256 made from the accepted digest."""
    return [repr(digest.upper()), repr(" " + digest), repr(digest + "\n"), repr(digest[:63]), repr(""), "None"]


def run_copy(checker: str, data: bytes | None, mode: int | None = None) -> subprocess.CompletedProcess:
    """The checker text checker, run on a scratch tree whose tools/ folder holds it and, unless data is None, a test
    file of the bytes data, with the permission bits mode unless mode is None. A test file whose mode is set and that
    can still be opened for reading raises EditError, since the run would not test what the mode is for."""
    with tempfile.TemporaryDirectory() as folder:
        tools = Path(folder) / "tools"
        tools.mkdir()
        (tools / CHECKER.name).write_text(checker, encoding="utf-8")
        test = tools / TEST.name
        if data is not None:
            test.write_bytes(data)
        try:
            if data is not None and mode is not None:
                test.chmod(mode)
                try:
                    test.open("rb").close()
                except PermissionError:
                    pass
                else:
                    raise EditError(f"{TEST_NAME} could still be opened with mode {mode:o}, as it can for root, "
                                    "so the case tests nothing")
            return subprocess.run([sys.executable, "-I", str(tools / CHECKER.name)], cwd=folder, capture_output=True,
                                  text=True, timeout=TIMEOUT)
        finally:
            if data is not None and mode is not None:
                test.chmod(0o600)


def expect(result: subprocess.CompletedProcess, status: int, present: list[str], absent: list[str]) -> list[str]:
    """A problem unless result exited with status, its output holds each of present and none of absent."""
    output = result.stdout + result.stderr
    problems = [f"exit status {result.returncode}, not {status}"] if result.returncode != status else []
    problems += [f"the output lacks {words!r}" for words in present if words not in output]
    problems += [f"the output holds {words!r}" for words in absent if words in output]
    if problems:
        problems.append(f"output: {output.strip()[-600:]!r}")
    return problems


def committed_case() -> list[str]:
    result = subprocess.run([sys.executable, "-I", str(CHECKER)], cwd=REPO_ROOT, capture_output=True, text=True,
                            timeout=TIMEOUT)
    return expect(result, 0, [OK_WORDS], ["FAIL:"])


def digest_case(name: str) -> Callable[[], list[str]]:
    def case() -> list[str]:
        text, line = EDITS[name](TEST.read_text(encoding="utf-8"))
        scan = [binding_words(line)] if name in ("WEAKENED", "DEQUE") else []
        return expect(run_copy(CHECKER.read_text(encoding="utf-8"), text.encode("utf-8")), 1,
                      [DIGEST_WORDS, *scan], [OK_WORDS])
    return case


def scan_case(name: str) -> Callable[[], list[str]]:
    def case() -> list[str]:
        text, line = EDITS[name](TEST.read_text(encoding="utf-8"))
        data = text.encode("utf-8")
        return expect(run_copy(renewed(CHECKER.read_text(encoding="utf-8"), data), data), 1,
                      [binding_words(line)], [DIGEST_WORDS, OK_WORDS])
    return case


def residual_case() -> list[str]:
    text, _ = reflective(TEST.read_text(encoding="utf-8"))
    data = text.encode("utf-8")
    return expect(run_copy(renewed(CHECKER.read_text(encoding="utf-8"), data), data), 0, [OK_WORDS], ["FAIL:"])


def unread_case() -> list[str]:
    return expect(run_copy(CHECKER.read_text(encoding="utf-8"), None), 1, [f"{TEST_NAME} could not be read"],
                  [OK_WORDS])


def unreadable_case() -> list[str]:
    data = TEST.read_bytes()
    return expect(run_copy(renewed(CHECKER.read_text(encoding="utf-8"), data), data, 0o000), 1,
                  [f"{TEST_NAME} could not be read", "PermissionError"], [OK_WORDS])


def unparsed_case() -> list[str]:
    data = TEST.read_bytes() + b"\ndef (:\n"
    return expect(run_copy(renewed(CHECKER.read_text(encoding="utf-8"), data), data), 1,
                  [f"{TEST_NAME} could not be parsed"], [DIGEST_WORDS, OK_WORDS])


def malformed_case() -> list[str]:
    data = TEST.read_bytes()
    checker = CHECKER.read_text(encoding="utf-8")
    problems: list[str] = []
    for literal in malformed(hashlib.sha256(data).hexdigest()):
        problems += [f"TEST_SHA256 = {literal}: {problem}"
                     for problem in expect(run_copy(with_digest(checker, literal), data), 1, [DIGEST_WORDS],
                                           [OK_WORDS])]
    return problems


def step_order_problems(text: str) -> list[str]:
    """The problems with the order of the steps of the workflow text, by the rules of case 7 of the docstring."""
    lines = text.split("\n")
    runs = [(number, match.group(1).strip()) for number, line in enumerate(lines, 1)
            if (match := re.fullmatch(r"\s*(?:- )?run:(.*)", line))]
    problems: list[str] = []
    firsts: list[tuple[str, int]] = []
    for what, command in (("the checker's", CHECKER_RUN), ("this suite's", SUITE_RUN)):
        found = [number for number, run in runs if run == command]
        if len(found) == 1:
            firsts.append((what, found[0]))
        else:
            problems.append(f"{len(found)} run lines run {command!r}, not 1")
    tests = [number for number, run in runs if TEST_NAME in run]
    if not tests:
        problems.append(f"no run line runs {TEST_NAME}")
    problems += [f"line {number} runs {TEST_NAME} before {what} run line {first}"
                 for what, first in firsts for number in tests if number < first]
    path_item = re.compile(rf"""\s*- (["']){re.escape(TEST_NAME)}\1""")
    problems += [f"line {number} names {TEST_NAME} outside a run line and a path list: {line.strip()!r}"
                 for number, line in enumerate(lines, 1)
                 if TEST_NAME in line and not line.lstrip().startswith("#") and number not in tests
                 and not path_item.fullmatch(line)]
    if "jobs:" not in lines:
        problems.append("the workflow has no line jobs:")
    else:
        jobs = [line for line in lines[lines.index("jobs:") + 1:] if re.fullmatch(r"  [A-Za-z0-9_-]+:\s*", line)]
        if len(jobs) != 1:
            problems.append(f"the workflow has {len(jobs)} jobs, not 1, so the order of its steps does not order them")
    problems += [f"line {number} holds the key {key}, which could let the test run when the checker or this suite did "
                 "not pass" for number, line in enumerate(lines, 1) for key in ("if:", "continue-on-error:")
                 if re.match(rf"\s*(?:- )?{key}", line)]
    problems += [f"line {number} holds the key {key}, which could make a run line run a file other than the one it "
                 "names" for number, line in enumerate(lines, 1) for key in ("working-directory:", "defaults:")
                 if re.match(rf"\s*(?:- )?{key}", line)]
    problems += [f"line {number} sets a shell other than bash: {line.strip()!r}" for number, line in enumerate(lines, 1)
                 if re.match(r"\s*(?:- )?shell:", line) and not re.fullmatch(r"\s*(?:- )?shell: bash\s*", line)]
    return problems


def yaml_key_problems(text: str) -> list[str]:
    """The problems with the keys of the workflow text as PyYAML composes it, by the YAML rules of case 7."""
    import yaml  # here, so that without PyYAML this case fails and the other cases still run
    try:
        root = yaml.compose(text, Loader=yaml.SafeLoader)
    except yaml.YAMLError as error:
        return [f"the workflow could not be read as YAML: {error}"]
    if not isinstance(root, yaml.MappingNode):
        return ["the workflow, read as YAML, is not a mapping"]
    jobs = [value for key, value in root.value if isinstance(key, yaml.ScalarNode) and key.value == "jobs"]
    found: list[tuple[int, str]] = []
    if len(jobs) != 1:
        found.append((0, f"the workflow, read as YAML, has {len(jobs)} keys jobs, not 1"))
    elif not isinstance(jobs[0], yaml.MappingNode) or len(jobs[0].value) != 1:
        count = len(jobs[0].value) if isinstance(jobs[0], yaml.MappingNode) else "no mapping of"
        found.append((0, f"the key jobs, read as YAML, holds {count} jobs, not 1, so the order of its steps does not "
                         "order them"))
    pending, seen = [root], set()
    while pending:
        node = pending.pop()
        if id(node) in seen:
            continue
        seen.add(id(node))
        if isinstance(node, yaml.SequenceNode):
            pending += node.value
        if not isinstance(node, yaml.MappingNode):
            continue
        for key, value in node.value:
            pending += [key, value]
            line = key.start_mark.line + 1
            if not isinstance(key, yaml.ScalarNode):
                found.append((line, f"line {line} holds a key that is not a scalar, which these rules cannot read"))
            elif key.value in GATE_KEYS:
                found.append((line, f"line {line} holds, read as YAML, the key {key.value}, which could let the test "
                                    "run when the checker or this suite did not pass"))
            elif key.value in PLACE_KEYS:
                found.append((line, f"line {line} holds, read as YAML, the key {key.value}, which could make a run "
                                    "line run a file other than the one it names"))
            elif key.value == "shell" and not (isinstance(value, yaml.ScalarNode) and value.value == "bash"):
                found.append((line, f"line {line} holds, read as YAML, the key shell with a value other than bash"))
    return [problem for _, problem in sorted(found)]


def workflow_problems(text: str) -> list[str]:
    """The problems of the workflow text by every rule of case 7, as text and as YAML; cases 7 and 9 both read it so."""
    return step_order_problems(text) + yaml_key_problems(text)


def step_order_case() -> list[str]:
    return workflow_problems(WORKFLOW.read_text(encoding="utf-8"))


def key_forms_case() -> list[str]:
    text = WORKFLOW.read_text(encoding="utf-8")
    if text.count(KEY_ANCHOR) != 1:
        return [f"the line {KEY_ANCHOR.strip()!r} occurs {text.count(KEY_ANCHOR)} times in the workflow, not once"]
    problems: list[str] = []
    for form, key in KEY_FORMS:
        found = [problem for problem in workflow_problems(text.replace(KEY_ANCHOR, KEY_ANCHOR + form))
                 if f"key {key}" in problem or f"keys {key}" in problem]
        if not found:
            problems.append(f"the workflow with {form.strip()!r} added gives no problem that names the key {key}")
    return problems


def regular_file_case() -> list[str]:
    problems: list[str] = []
    for path in (CHECKER, TEST, SUITE, WORKFLOW):
        try:
            mode = os.lstat(path).st_mode
        except OSError as error:
            problems.append(f"{path.relative_to(REPO_ROOT)} could not be read: {error!r}")
            continue
        if not stat.S_ISREG(mode):
            problems.append(f"{path.relative_to(REPO_ROOT)} is not a regular file (a symbolic link or another kind), "
                            "so a run line that names it could run another file")
    return problems


CASES: list[tuple[str, Callable[[], list[str]]]] = [
    ("the committed checker passes the committed test", committed_case),
    *[(f"{name} fails on the digest", digest_case(name)) for name in ("WEAKENED", "REFLECTIVE", "DEQUE")],
    *[(f"{name} with its digest renewed fails on the binding scan", scan_case(name)) for name in ("LITERAL", "DEQUE")],
    ("RESIDUAL: REFLECTIVE with its digest renewed passes, since globals() binds no name that the scan reads",
     residual_case),
    ("a missing test file fails closed", unread_case),
    ("a test file that may not be read (PermissionError) fails closed", unreadable_case),
    ("a test file that does not parse fails closed", unparsed_case),
    ("a malformed TEST_SHA256 fails closed", malformed_case),
    ("the workflow passes the rules of case 7: the checker's and this suite's run lines come before each run line "
     "that names the test, and it holds none of the keys those rules refuse", step_order_case),
    ("the checker, the test, this suite and the workflow are regular files", regular_file_case),
    ("the rules of case 7 refuse a quoted key, a space before a colon, a complex key, a quoted 2nd job and an env key",
     key_forms_case),
]


def main() -> int:
    failed = 0
    for name, case in CASES:
        try:
            problems = case()
        except Exception as error:
            problems = [f"the case raised {error!r}"]
        for problem in problems:
            print(f"FAIL: {name}: {problem}")
        failed += bool(problems)
    if failed:
        print(f"test-check-install-page-test: {failed} of {len(CASES)} cases failed")
        return 1
    print(f"test-check-install-page-test: all {len(CASES)} cases passed, among them the named residual that REFLECTIVE "
          "with its digest renewed passes the checker; the workflow passed the rules of case 7, which read its run "
          "lines as text and some of its keys as text and as YAML")
    return 0


if __name__ == "__main__":
    sys.exit(main())
