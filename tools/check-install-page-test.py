#!/usr/bin/env python3
"""Check the bytes of tools/test-install-page.py without running them: their sha256 must be TEST_SHA256, and in their
syntax tree no node of the forms of rule 2 may bind BASELINE or PAGE_BASELINE, apart from 1 pinned assignment of each.

The workflow .github/workflows/install-page.yml runs this check as a step of its own before the step that runs the
test, and tools/run_all_checks.sh runs it before the test too; both first run its suite,
tools/test-check-install-page-test.py, which tests this check on the cases it names and reads the workflow by the
rules of its case 7. This check reads the bytes of the test and never runs or imports them or compiles them to a
code object; it runs in a process of its own, with its own ast module, so code of the test that runs after it cannot
change what it read or how it read it.

1. The digest. The sha256 of the bytes of tools/test-install-page.py must be TEST_SHA256. So every edit of the test,
   a comment, a docstring or layout included, fails here until TEST_SHA256 holds the new digest, which shows in the
   diff. Record a new digest only after reading the whole change; nothing here checks that anyone did.
2. The binding scan. The syntax tree of the test, parsed from those bytes, must hold exactly 1 pinned assignment
   BASELINE = pinned_baseline() and exactly 1 pinned assignment PAGE_BASELINE = page_baseline(BASELINE), each a
   statement that no def or class holds; it may stand inside a block of any other compound statement, such as an
   if, for, while, try, with or match block or the else block of a loop. Each other node of these forms that binds
   either name is a problem: a target of a plain, augmented, annotated, starred or := assignment, a for,
   comprehension, with, except or match target, a type alias or a del; a global or nonlocal statement; an import
   alias; a parameter; a def or a class of that name; and a type parameter. A star import is a problem too, since it
   can bind any name. The test's own version_binding_problems() applies the same rule in the test's process; nothing
   checks that the 2 stay the same.

It fails closed: a test file that cannot be read gives a problem and no scan, and one that cannot be parsed gives a
problem in place of the scan. Exit 0 when there is no problem, 1 when there is any, each printed on a line of its
own, and 2 when it is given an argument.

Residuals: each route below passes this check.

- The test's bytes. A renewed TEST_SHA256 makes an edit of the test visible in the diff; it does not refuse it, and
  every edit renews it. With it renewed, a binding that no form of rule 2 makes passes, such as
  globals()["BASELINE"] = value, setattr() or an attribute store on the module, or exec() of text; so does a pinned
  assignment in a block that runs it more than once or never, and a change of what a pinned call returns, such as a
  2nd def or a rebinding of pinned_baseline placed before it, or a body that returns a literal.
- What the test loads. This check reads the test file alone, so it says nothing of the values that BASELINE and
  PAGE_BASELINE hold while the test runs. Code that the test loads, such as tools/check-inline-code.py in
  version_problems() and tools/check-baseline-pin.py in pinned_baseline(), whose load_pin() gives the pinned value,
  a cached bytecode file that stands in for either, the interpreter, its own modules and the site-packages that it
  reads at start-up, which -I does not ignore, can set those names on the test's module.
- The files around it. Nothing pins this check, TEST_SHA256 included, its suite, the workflow or
  tools/run_all_checks.sh. The suite holds only the cases it names and the rules of its case 7: of rule 2 its cases
  reach the plain rebinding of its case 3 and the pinned assignments of the committed test. So an edit of this file
  alone that none of its cases reaches passes the suite unchanged, such as a dropped form of rule 2 other than that
  plain rebinding, a dropped star-import rule, a dropped count of the pinned assignments or a changed exit status 2;
  and an edit of the suite together with this file passes both. The test must not pin the sha256 of this file while
  this file pins the sha256 of the test: each digest would depend on the other, and no pair of values could satisfy
  both.
- Other steps. This check holds only while it runs before any code of the test, on the bytes that the test step
  then runs. Nothing holds the code of any other step that runs before the test step: in the workflow, the checkout
  action, the steps of tools/check-python-version.py and of the suite, and any step added before this check or
  between it and the test step, by its run text or by an action that it uses; in tools/run_all_checks.sh, every
  command before this check. Such code can run code of the test by a name that no run line shows, rewrite this file
  or the test before this check reads them, or rewrite the test after this check has read it, from a step between
  the two, such as a checkout of another ref or a script, or by a process that it leaves running. In the workflow it
  can also write a variable, such as BASH_ENV, PATH or LD_PRELOAD, to the file that $GITHUB_ENV names, or a folder
  to the file that $GITHUB_PATH names, which sets it for every later step, so that another python3, or other code,
  runs in place of this check or of the test. No rule of the suite reads what another step does, and its case 7
  requires only that the run line of this check come before each run line that names the test, not that no step
  stand between them.
- Keys that the suite does not read. Its rules read only run lines, path list items, the count of jobs and the keys
  that they refuse, so every other key of the workflow, of its job or of a step passes them. Among them are these,
  which can change which tree, machine or code the job checks and runs: a with: input of an action, such as ref of
  the checkout step, which makes the job check and run another tree than the change's; runs-on and container, which
  choose the machine and its python3; services, whose containers start before the steps and run beside them, so that
  one with a volume on the workspace can rewrite the test after this check has read it; and on:, whose events and
  filters decide whether the job runs at all and on which commit, such as pull_request_target, under which the
  checkout step checks out the base branch rather than the change. The test checks the path lists, but only when it
  runs.
- Keys spelled in another letter case. The suite refuses the keys if, continue-on-error, working-directory, defaults
  and env and a shell other than bash only as spelled in lower case, and counts only the jobs under the key jobs so
  spelled, so a key such as If, Continue-On-Error, ENV or Shell passes it, and so does a 2nd key JOBS placed before
  the line jobs:. Whether the runner reads such a key as the lower-case one is not established here.
- Lines that the suite reads otherwise than YAML and the shell do: a run text that runs the test only once YAML
  decodes it, such as a quoted one with an escaped letter in the file name, or once the shell joins it, such as a
  block scalar that splits the file name with a backslash at the end of a line; a run line that names the test
  without running it, which the suite takes for the step that runs it, so a job that never runs the test passes;
  and a line inside a YAML block scalar, such as the value of an earlier step's name: | or of a run: |, that reads
  as the run line of this check or of the suite, which the suite takes for that step, so a job whose real step of
  either is removed, or written as a block scalar after the test step, passes. A 2nd run: key added to the step of
  this check or of the suite passes the suite too; which of the 2 the runner reads, if it accepts the file at all,
  is not established here.
- Partial cover elsewhere. tools/test-workflow-launch-isolation.py, tools/test-action-pins.py and
  tools/test-run-all-checks.py, which .github/workflows/workflow-isolation.yml runs in a job of its own, refuse
  some of these routes: the first 2, in every workflow, a run line that holds BASH_ENV or GITHUB_PATH as a whole
  word, or an ENV= or PATH= assignment as the rule 2 of the 1st of them reads one, a shell other than bash, a local
  action and a uses: value that is not pinned to a commit; the 3rd, a set of workflows in which no step of a
  workflow that it selects has, read as YAML, the run text of this check or of the suite. They do not stop the
  install-page job, and they pass the other routes above, such as another variable written to the file that
  $GITHUB_ENV names, a pinned action that writes either file, or a step of this check or of the suite that stands
  after the test step.
- tools/run_all_checks.sh records a failure and goes on, so there the test still runs after this check has failed,
  on the python3 and in the environment of the machine that runs the script.
- Settings of the hosting platform that no file here shows, such as whether this job is a required check and who may
  merge a change, decide whether a failure of this check stops a change.
"""

from __future__ import annotations

import ast
import hashlib
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
TEST_NAME = "tools/test-install-page.py"
TEST = TOOLS / "test-install-page.py"
# The sha256 of the bytes of TEST that this check accepts. Record a new digest only after reading the whole change.
TEST_SHA256 = "1f7acd85744fa2831cdd1a9e0b7ab7277e151af7cb73fef29ebdcbcbf5a60fc1"
# Each name that holds a baseline version, with the call that its 1 pinned assignment makes, as ast.unparse() writes it.
VERSION_NAMES = {"BASELINE": "pinned_baseline()", "PAGE_BASELINE": "page_baseline(BASELINE)"}
# The nodes that bind or declare a name in their name field.
NAMED = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.ExceptHandler, ast.MatchAs, ast.MatchStar,
         ast.TypeVar, ast.ParamSpec, ast.TypeVarTuple)


def unscoped_statements(node: ast.AST):
    """Each statement under node that no def or class under node holds, in the order of a depth-first walk."""
    pending = [ast.iter_child_nodes(node)]
    while pending:
        child = next(pending[-1], None)
        if child is None:
            pending.pop()
            continue
        if isinstance(child, ast.stmt):
            yield child
        if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            pending.append(ast.iter_child_nodes(child))


def binding_problems(tree: ast.Module) -> list[str]:
    """The problems with the names of VERSION_NAMES in tree: a name with no pinned assignment, a pinned assignment
    that is not the only 1 of its name, each other node that binds, annotates, deletes or declares either name, and
    each star import, in the order of their lines."""
    pinned: dict[str, list[ast.Name]] = {name: [] for name in VERSION_NAMES}
    for statement in unscoped_statements(tree):
        if (isinstance(statement, ast.Assign) and len(statement.targets) == 1
                and isinstance(statement.targets[0], ast.Name) and statement.targets[0].id in pinned
                and isinstance(statement.value, ast.Call)
                and ast.unparse(statement.value) == VERSION_NAMES[statement.targets[0].id]):
            pinned[statement.targets[0].id].append(statement.targets[0])
    exempt = {id(target) for targets in pinned.values() for target in targets}
    problems = [f"{name} has no pinned assignment {name} = {VERSION_NAMES[name]} outside every def and class"
                for name, targets in pinned.items() if not targets]
    problems += [f"line {target.lineno} is 1 of {len(targets)} pinned assignments {name} = {VERSION_NAMES[name]}; "
                 "keep exactly 1" for name, targets in pinned.items() if len(targets) > 1 for target in targets]
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            names = [node.id]
        elif isinstance(node, NAMED):
            names = [node.name]
        elif isinstance(node, ast.MatchMapping):
            names = [node.rest]
        elif isinstance(node, ast.alias) and node.name == "*":
            found.append((node.lineno, f"line {node.lineno} imports *; import each name it needs by name"))
            continue
        elif isinstance(node, ast.alias):
            names = [node.asname or node.name.partition(".")[0]]
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            names = node.names
        elif isinstance(node, ast.arg):
            names = [node.arg]
        else:
            continue
        if id(node) not in exempt:
            found += [(node.lineno, f"line {node.lineno} binds, annotates, deletes or declares {name}, which only its "
                       f"pinned assignment {name} = {VERSION_NAMES[name]} may bind; remove it or use another name")
                      for name in names if name in pinned]
    return problems + [problem for _, problem in sorted(found)]


def problems_of(path: Path) -> list[str]:
    """The problems of the test at path: its digest against TEST_SHA256, then the binding scan of its syntax tree,
    or 1 problem in place of the scan when it cannot be parsed, or 1 problem alone when it cannot be read."""
    try:
        data = path.read_bytes()
    except Exception as error:
        return [f"{TEST_NAME} could not be read, so neither its digest nor its bindings were checked: {error!r}"]
    problems: list[str] = []
    digest = hashlib.sha256(data).hexdigest()
    if digest != TEST_SHA256:
        problems.append(f"the sha256 of {TEST_NAME} is {digest}, not TEST_SHA256 {TEST_SHA256} of "
                        "tools/check-install-page-test.py; record the new digest only after reading the whole change")
    try:
        tree = ast.parse(data, filename=str(path))
    except Exception as error:
        return problems + [f"{TEST_NAME} could not be parsed, so its bindings were not checked: {error!r}"]
    return problems + binding_problems(tree)


def main(argv: list[str]) -> int:
    if len(argv) > 1:
        print("usage: python3 -I tools/check-install-page-test.py (it takes no argument)", file=sys.stderr)
        return 2
    problems = problems_of(TEST)
    for problem in problems:
        print(f"FAIL: {problem}")
    if problems:
        print(f"check-install-page-test: {len(problems)} problem(s) with {TEST_NAME}; run nothing of it until they "
              "are resolved")
        return 1
    print(f"check-install-page-test: ok, {TEST_NAME} has the sha256 TEST_SHA256, and in its syntax tree no node of the "
          f"forms it reads binds {' or '.join(VERSION_NAMES)} but 1 pinned assignment of each; code that runs before "
          "the test or that the test loads is not checked here")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
