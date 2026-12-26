#!/usr/bin/env python3
"""Test tools/build-changelog.py, which generates CHANGELOG.md from release-notes/,
and the private reference rule of tools/release-notes-text.py.

The repository case runs the tool with --check on this tree, so the committed
CHANGELOG.md must be the text generated from the committed notes. It checks
that the header names release-notes/, whose relative link resolves, and the
releases page; that the oldest notes file is the version the header names as
the first; and that neither the header nor the committed CHANGELOG.md holds a
private reference, as the PRIVATE_REFERENCE pattern of
tools/release-notes-text.py reads it.

Besides the repository case, 3 cases load the text of
tools/release-notes-text.py, the checker that holds the release notes format
and its private reference rule, in this process. 2 of them call its
format_problem on each bullet line below, as a 1-line notes file of version
1.0.11: every line of PRIVATE_LINES must be refused with a reason that quotes
the text the case names, and every line of PLAIN must pass. The third, the
case of a note that breaks the format, calls it for the reason that the tool
must then give. 4 more cases load the tool in this process: 2 load its text
and call its read_regular or its write with a stand-in for the os module,
and 2, the case of the 3 fixture notes and the case of the hard link, load
its file through header(), for the header of the text that they expect. 1
case calls report, the function of this file that prints the result of the
suite. Every case but the repository case, the 2 that call format_problem on
each bullet line, the 2 with the stand-in and the 1 that calls report copies
the tool and the checker into a temporary tree, writes the notes and
CHANGELOG.md that the case sets, runs the tool, or for 1 case the checker,
there with python3 -I as a separate process, and compares its exit status,
its standard error and, where the case says so, the bytes of CHANGELOG.md
or of the whole tree with what the case expects. The cases:

- the generated text of 3 fixture notes is exactly the expected bytes: the
  versions ordered by their numbers, so 1.0.10 comes before 1.0.9, the empty
  lines of a notes file left out, and 1 line feed at the end;
- a write followed by --check passes, the written CHANGELOG.md has mode
  0644, and that --check leaves every file of the tree as it was;
- a write replaces CHANGELOG.md with a new file: a hard link to the old file
  keeps the old bytes, and no temporary file is left behind;
- under --check, a CHANGELOG.md that differs from the generated text only by
  its last byte, by an extra line feed at its end, by a missing line feed at
  its end, by CRLF line ends or by a UTF-8 byte order mark exits 1 as stale,
  and so does one that is stale after new notes, and each of those runs
  leaves every file of the tree as it was;
- the private reference rule refuses every line of PRIVATE_LINES, in this
  process and through the tool, which exits 1 and names the text: each
  variant that the refused set of the checker's docstring names for each of
  its 4 forms, every case and plural it names included, so todo and done in
  capitals alone, with an s in either case and joined to a number; todo with
  a number in lower case, in 2 mixed cases, in the plural, after a space, 2
  spaces, a hyphen or nothing; a decision id with and without its hyphen and
  with an s after it; and row, item, entry and decision in the singular and
  the plural, in lower case, with a capital first letter, in capitals and in
  a mixed case, after a space, 2 spaces, a hyphen or nothing, at the start of
  the bullet text, at the start of a sentence after a full stop and after a
  closing quotation mark, after e.g., in brackets, inside a sentence, with a
  number that has a decimal part and with a date; and the plain English that
  the docstring says the set refuses too, such as a numbered row of a table.
  The lines are stored with a mask character, an underscore, inside each
  form, so that this file holds no form of the refused set, and the mask is
  removed when the file is loaded;
- the checker, run on its own as the publish step of the release workflow
  runs it before it publishes the notes on the releases page, exits 1 on each
  of those bullet lines with the same reason, and exits 0 on each line of
  PLAIN;
- the ordinary prose of PLAIN passes, in this process and through the tool,
  which writes it into CHANGELOG.md: the record words, todo, done and
  backlog with no number after them, todo and done in other cases than
  capitals, a lower-case d and a number, a capital D, a space and a number,
  each form with a letter or digit directly before it, such as XTODO,
  ABANDONED, autotodo 3, 3D-4, HD-4, arrow 5, narrow 2 and subitem-2, and a
  line that holds the version of its own file;
- each other refusal exits 1 and names its reason: a missing, symlinked,
  non-folder or empty release-notes; a release-notes that cannot be listed,
  where the process can be denied the listing; a stray entry; a notes file
  named by 1 number, 2.md, which the reader of the notes names of the
  repository case refuses too; a symlinked notes file; a notes file that is a
  folder; a notes file that cannot be read, where the process can be denied a
  read; a notes file that breaks the format, whose reason is the checker's
  own; 2 well-formed files with the same numbers; a checker that is missing,
  does not load, or whose VERSION is not a pattern or whose format_problem is
  not callable; under --check, a CHANGELOG.md that is missing, symlinked or a
  folder, or that cannot be read, where the process can be denied a read;
  and, when writing, a symlinked CHANGELOG.md, whose target stays unchanged,
  and a CHANGELOG.md that is a folder;
- a checker that, while it loads or while its format_problem runs, exits
  with status 0, raises KeyboardInterrupt or raises ValueError: a write and a
  --check over a stale CHANGELOG.md each exit 1 with a reason that names the
  checker and the exception, print no traceback and leave CHANGELOG.md as it
  was;
- a checker that raises, while it loads or inside format_problem, an error
  whose own code exits with status 0 when the tool takes its text or its
  type name: in its __str__, in the __format__ of the str that its __str__
  gives, or in the __name__ of its metaclass. A write and a --check over a
  stale CHANGELOG.md each exit 1 with a reason that ends with the type
  name, or with the type name, a colon and a space for the third error,
  whose text is empty, and leave CHANGELOG.md as it was;
- a checker whose format_problem returns a problem that is no plain string:
  an object whose __str__ exits with status 0, a str of a subclass whose
  __str__ does, an object whose type name does, and an object of a type
  whose __name__ was set to a str of a subclass whose __str__ does. Those
  runs each exit 1 with a reason that ends with the type name and leave
  CHANGELOG.md as it was;
- a checker that passes every note and, while it loads, changes sys.argv in
  place: it empties it, drops its options, drops its first element or
  appends --check. A --check over a stale CHANGELOG.md exits 1 as stale and
  leaves every file of the tree as it was;
- read_regular, called in this process with an lstat that reports a regular
  file, refuses a symbolic link when it opens it and the null device after
  it opens it;
- write, called in this process with a rename that fails, refuses, leaves
  the old CHANGELOG.md as it was and leaves no temporary file;
- report, called in this process for a failing and for a passing run: told
  that the process cannot be denied a read, it prints the line on what did
  not run as its last line, and told that it can, no such line, and it
  returns 1 for the failing run and 0 for the passing one;
- an unknown option and 2 options each exit 2 with the usage line.

Negative controls. Each control copies the tool or the checker with 1
safeguard removed by an exact text replacement, which must match exactly once
in that file, and runs the case that the safeguard serves against that copy.
The case must then fail, so a case that passes whatever the tool or the
checker does is caught. The controls of the tool remove the format check,
which the case of a note that breaks the format and the case of a private
reference must each catch, the duplicate version check, the byte comparison
of --check, the refusal of a missing CHANGELOG.md and the ordering by
numbers; make the comparison of --check ignore CRLF line ends, a line feed at
the end or a byte order mark; make --check write CHANGELOG.md before it
refuses; weaken either half of the type check of the loaded checker, on
VERSION or on format_problem, to a presence check; write into CHANGELOG.md
instead of replacing it; narrow the catch at the load of the checker to
Exception, and the catch at the call of format_problem to Exception and to
SystemExit; build the reason at the load or at the call from the caught
error itself; take the text of a caught error outside a catch, or keep a
text that is no plain string; read the type name as an attribute of the
type, which the case of the errors and the case of the returned problems
must each catch; return the type name without its copy as a plain string;
drop the type check of a returned problem or admit a subclass of str; read
the option again after the checker is loaded; and remove the mode change of
the written file, the no-follow flag of the open, the type check after the
open and the removal of the temporary file after a failed write. Where the
process can be denied a read, 2 more controls of the tool remove the
refusal of a release-notes that cannot be listed and of a CHANGELOG.md that
cannot be opened. A user who reads a file of mode 0, such as root, runs
neither the 3 refusals of a denied read nor those 2 controls: the suite
then holds none of the 3, and the last line that it prints, on a passing
and on a failing run, says so. The controls of the checker remove its
private reference check, which the case of a private reference through the
tool and the case of the checker run on its own must each catch. The other
controls of the checker change PRIVATE_REFERENCE, and the case of the rule
in this process must then fail: the refusing case for a control that
narrows the rule, the passing case for one that widens it. Every
alternative of the pattern has a control that removes it, by putting a
pattern that matches nothing in its place: each of the 4 forms, todo and
done inside the first form, and row, item, entry, entries and decision
inside the fourth. Further controls narrow a part of a form: the plural of
todo, row, item and decision; the any-case flag of the second and the
fourth form; the space, the hyphen, the repeat and the empty separator of
the second and the fourth form; and the optional hyphen of a decision id,
dropped or made required. Controls that widen the rule drop the start edge
of each form in turn; read the capital todo and done of the first form in
any case; drop the number that todo and that the record words need; and
read a decision id with a lower-case d or with a space.

The repository case also checks that release-notes/ holds only notes files
named <version>.md, where the version is 2 or more numbers joined by dots:
any other entry is a failure that names it, and the remaining checks still
run.

Exit 0 when every case passes; 1 otherwise, naming each failing case.
"""

from __future__ import annotations

import contextlib
import io
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / "tools" / "build-changelog.py"
CHECKER = ROOT / "tools" / "release-notes-text.py"
RELEASES = "https://github.com/jposluns/cleanlanguage/releases"

NOTES = {
    "1.0.9.md": b"<!-- Release notes of version 1.0.9 -->\n- Nine.\n",
    "1.0.10.md": b"<!-- Release notes of version 1.0.10 -->\n\n- Ten, first line.\n\n- Ten, second line.\n\n",
    "1.0.2.md": b"<!-- Release notes of version 1.0.2 -->\n- Two.\n",
}
BODY = (b"## 1.0.10\n\n- Ten, first line.\n- Ten, second line.\n\n"
        b"## 1.0.9\n\n- Nine.\n\n"
        b"## 1.0.2\n\n- Two.\n")
USAGE = "usage: build-changelog [--check]"
STALE = "CHANGELOG.md is not the text generated from release-notes/"
PRIVATE = "a reference to the private records of the work"


def tool_names() -> dict:
    """The module names of the tool, read from the tool's text as the tool builds them."""
    namespace = {"__name__": "build_changelog_header", "__file__": str(TOOL)}
    exec(compile(TOOL.read_bytes(), str(TOOL), "exec"), namespace)
    return namespace


def header() -> bytes:
    """The fixed header of the tool."""
    return tool_names()["HEADER"].encode("utf-8")


def make_tree(base: Path, texts: dict, notes=None) -> Path:
    """A temporary tree holding the tool and the checker, with the bytes that texts gives for each
    of their file names, and the notes, which default to NOTES."""
    (base / "tools").mkdir()
    for name in (TOOL.name, CHECKER.name):
        (base / "tools" / name).write_bytes(texts[name])
    (base / "release-notes").mkdir()
    for name, data in (NOTES if notes is None else notes).items():
        (base / "release-notes" / name).write_bytes(data)
    return base


def run(base: Path, *args: str):
    """(exit status, standard error) of the tool in the tree base."""
    done = subprocess.run([sys.executable, "-I", str(base / "tools" / "build-changelog.py"), *args],
                          cwd=str(base), stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
    return done.returncode, done.stderr.decode("utf-8", "replace")


def expect(label: str, got, code: int, reason: str) -> list:
    status, error = got
    if status != code or reason not in error:
        return [f"{label}: the tool exits {status} with {error.strip()!r}, not {code} naming {reason!r}"]
    return []


def generated(base: Path) -> bytes:
    """Run a write in base and return CHANGELOG.md, or None when the write fails."""
    status, _ = run(base)
    path = base / "CHANGELOG.md"
    return path.read_bytes() if status == 0 and path.is_file() else None


def snapshot(base: Path) -> dict:
    """Each entry under base, outside the bytecode caches, with its kind and its bytes or link target."""
    found = {}
    for folder, names, files in os.walk(base):
        names[:] = [name for name in names if name != "__pycache__"]
        for name in names + files:
            path = Path(folder) / name
            rel = path.relative_to(base).as_posix()
            if path.is_symlink():
                found[rel] = ("link", os.readlink(path))
            elif path.is_dir():
                found[rel] = ("folder", None)
            else:
                found[rel] = ("file", path.read_bytes())
    return found


def unchanged(label: str, before: dict, after: dict) -> list:
    if before != after:
        changed = sorted(rel for rel in set(before) | set(after) if before.get(rel) != after.get(rel))
        return [f"{label}: --check changed the tree: {', '.join(changed)}"]
    return []


# Each case takes the texts of the tool and the checker, by file name, and a fresh temporary folder,
# and returns its failures.

def case_order(tool: dict, tmp: Path) -> list:
    base = make_tree(tmp, tool)
    text = generated(base)
    want = header() + BODY
    if text != want:
        return [f"ordering and empty lines: the generated text is {text!r}, not {want!r}"]
    if not text.endswith(b"\n") or text.endswith(b"\n\n"):
        return ["ordering and empty lines: the text does not end with exactly 1 line feed"]
    return []


def case_write_then_check(tool: dict, tmp: Path) -> list:
    base = make_tree(tmp, tool)
    failures = expect("a write", run(base), 0, "")
    if not (base / "CHANGELOG.md").is_file():
        return failures + ["a write: CHANGELOG.md is missing"]
    mode = stat.S_IMODE((base / "CHANGELOG.md").stat().st_mode)
    if mode != 0o644:
        failures.append(f"a write: CHANGELOG.md has mode {mode:04o}, not 0644")
    before = snapshot(base)
    failures += expect("--check after a write", run(base, "--check"), 0, "")
    return failures + unchanged("--check after a write", before, snapshot(base))


def case_write_replaces(tool: dict, tmp: Path) -> list:
    base = make_tree(tmp, tool)
    (base / "CHANGELOG.md").write_bytes(b"old\n")
    os.link(base / "CHANGELOG.md", base / "other.md")
    failures = expect("a write over a hard-linked CHANGELOG.md", run(base), 0, "")
    if (base / "CHANGELOG.md").read_bytes() != header() + BODY:
        failures.append("a write over a hard-linked CHANGELOG.md: CHANGELOG.md is not the generated text")
    if (base / "other.md").read_bytes() != b"old\n":
        failures.append("a write over a hard-linked CHANGELOG.md: the write wrote into the old file, "
                        "so the other link to it changed")
    left = sorted(path.name for path in base.iterdir() if path.name.startswith(".CHANGELOG."))
    if left:
        failures.append(f"a write over a hard-linked CHANGELOG.md: temporary files are left: {left}")
    return failures


def case_format(tool: dict, tmp: Path) -> list:
    data = b"<!-- Release notes of version 1.0.11 -->\n- See [the page].\n"
    base = make_tree(tmp, tool, {**NOTES, "1.0.11.md": data})
    checker = {"__name__": "release_notes_text", "__file__": str(CHECKER)}
    exec(compile(tool[CHECKER.name], str(CHECKER), "exec"), checker)
    reason = checker["format_problem"]("release-notes/1.0.11.md", "1.0.11", data)
    if reason is None:
        return ["a note that breaks the format: the checker accepts the fixture, so the case proves nothing"]
    return expect("a note that breaks the format", run(base), 1, reason)


def case_bad_bytes(tool: dict, tmp: Path) -> list:
    failures = []
    for label, data, reason in (
            ("a note that is not UTF-8", b"<!-- Release notes of version 1.0.11 -->\n- Caf\xe9.\n",
             "line 2 is not valid UTF-8"),
            ("a note with no line feed at its end", b"<!-- Release notes of version 1.0.11 -->\n- End.",
             "has no line feed at its end"),
            ("a note naming another version", b"<!-- Release notes of version 1.0.11 -->\n- Since 1.0.9.0.\n",
             "names version 1.0.9.0"),
            ("a note with no bullet line", b"<!-- Release notes of version 1.0.11 -->\n\n",
             "has no bullet line")):
        sub = tmp / str(len(failures)) / label.replace(" ", "-")
        sub.mkdir(parents=True)
        base = make_tree(sub, tool, {**NOTES, "1.0.11.md": data})
        failures += expect(label, run(base), 1, reason)
    return failures


# The mask character inside each stored form below. A bullet line cannot hold it, and unmask removes
# it when this file is loaded, so this file holds no form of the refused set and the tests still read
# every form.
MASK = "_"


def unmask(text: str) -> str:
    """text with every mask character removed."""
    return text.replace(MASK, "")


# Bullet lines that the private reference rule refuses, each with the text that the reason must
# quote, grouped by the 4 forms of the refused set in the checker's docstring, stored masked. The
# fixtures use the number 0, which names no record; the last group is plain English that the set
# refuses too.
MASKED_LINES = (
    # 1. todo or done in capitals, whatever follows it.
    ("- Closes T_ODO 0.", "'T_ODO'"),
    ("- Closes T_ODO0.", "'T_ODO'"),
    ("- Closes T_ODO-0.", "'T_ODO'"),
    ("- Closes the T_ODOs.", "'T_ODO'"),
    ("- Closes the T_ODOS.", "'T_ODO'"),
    ("- Marked D_ONE.", "'D_ONE'"),
    ("- Marked D_ONEs.", "'D_ONE'"),
    # 2. todo or todos in any mix of cases, a separator and a number.
    ("- Closes t_odo 0.", "'t_odo 0'"),
    ("- Closes T_oDo-0.", "'T_oDo-0'"),
    ("- Closes T_odos 0 and 00.", "'T_odos 0'"),
    ("- Closes t_ODO  0.", "'t_ODO  0'"),
    ("- Closes t_odo0.", "'t_odo0'"),
    # 3. A decision id.
    ("- Follows D_-0.", "'D_-0'"),
    ("- Follows decision D_0.", "'D_0'"),
    ("- Follows D_-0s.", "'D_-0'"),
    # 4. A row, item, entry or decision, a separator and a number, wherever it stands.
    ("- R_ow 0 is done.", "'R_ow 0'"),
    ("- Fixed r_ow 0.", "'r_ow 0'"),
    ("- Fixed r_ows-0 and 00.", "'r_ows-0'"),
    ("- Fixed R_OWS 0.", "'R_OWS 0'"),
    ("- Fixed r_Ow  0.", "'r_Ow  0'"),
    ("- See r_ow 0 of the backlog.", "'r_ow 0'"),
    ("- I_tem 0 dated releases.", "'I_tem 0'"),
    ("- Closed I_tems 0 and 00.", "'I_tems 0'"),
    ("- Closed I_TEM-0.", "'I_TEM-0'"),
    ("- Closed i_tem0.", "'i_tem0'"),
    ("- Closed i_tem 0.0 of the plan.", "'i_tem 0'"),
    ("- E_ntry 0 set this pin.", "'E_ntry 0'"),
    ("- Fixed it, e.g. E_ntry 0 records this.", "'E_ntry 0'"),
    ("- Fixed the list. E_ntry 0 now reads well.", "'E_ntry 0'"),
    ('- Fixed the "list." E_ntry 0 now reads well.', "'E_ntry 0'"),
    ("- Per maintainer decision E_ntry 0.", "'E_ntry 0'"),
    ("- Fixed it (E_ntries 0 and 00).", "'E_ntries 0'"),
    ("- Fixed e_ntry-0 of the log.", "'e_ntry-0'"),
    ("- Fixed E_NTRY 0.", "'E_NTRY 0'"),
    ("- D_ecision 0 applied.", "'D_ecision 0'"),
    ("- Follows d_ecision-0 and i_tem-00.", "'d_ecision-0'"),
    ("- Follows D_ecisions 0 and 00.", "'D_ecisions 0'"),
    ("- Follows D_ECISIONS 0 and 00.", "'D_ECISIONS 0'"),
    ("- Adopted per maintainer d_ecision 0000-00-00.", "'d_ecision 0000'"),
    # Plain English that the refused set also refuses, as the checker's docstring states.
    ("- Corrected r_ow 2 of the comparison table.", "'r_ow 2'"),
    ("- Added i_tems 4 and 5 to the checklist.", "'i_tems 4'"),
    ("- E_ntry 3 of the glossary now reads well.", "'E_ntry 3'"),
    ("- Tested the D_3 board.", "'D_3'"),
)
PRIVATE_LINES = tuple((unmask(line), unmask(match)) for line, match in MASKED_LINES)
NOTE_HEAD = b"<!-- Release notes of version 1.0.11 -->\n"
NOTE_NAME = "release-notes/1.0.11.md"


def loaded_check(tool: dict):
    """The format_problem function of the checker text in tool, loaded in this process."""
    checker = {"__name__": "release_notes_text", "__file__": str(CHECKER)}
    exec(compile(tool[CHECKER.name], str(CHECKER), "exec"), checker)
    return checker["format_problem"]


def case_rule_refuses(tool: dict, tmp: Path) -> list:
    """The checker's format_problem, in this process, refuses each line of PRIVATE_LINES."""
    try:
        check = loaded_check(tool)
    except Exception as error:
        return [f"the private reference rule: the checker does not load: {error!r}"]
    failures = []
    for line, match in PRIVATE_LINES:
        reason = check(NOTE_NAME, "1.0.11", NOTE_HEAD + line.encode("utf-8") + b"\n")
        want = f"{NOTE_NAME} line 2 holds {match}, {PRIVATE}"
        if reason is None or want not in reason:
            failures.append(f"the private reference rule on {line!r}: the reason is {reason!r}, not one naming {match}")
    return failures


def case_rule_passes(tool: dict, tmp: Path) -> list:
    """The checker's format_problem, in this process, passes each line of PLAIN."""
    try:
        check = loaded_check(tool)
    except Exception as error:
        return [f"the private reference rule: the checker does not load: {error!r}"]
    failures = []
    for plain in PLAIN:
        reason = check(NOTE_NAME, "1.0.11", NOTE_HEAD + plain)
        if reason is not None:
            failures.append(f"the private reference rule on {plain.decode('utf-8').strip()!r}: it refuses it: {reason}")
    return failures


def case_private(tool: dict, tmp: Path) -> list:
    failures = []
    for number, (line, match) in enumerate(PRIVATE_LINES):
        sub = tmp / f"private-{number}"
        sub.mkdir()
        data = b"<!-- Release notes of version 1.0.11 -->\n" + line.encode("utf-8") + b"\n"
        base = make_tree(sub, tool, {**NOTES, "1.0.11.md": data})
        failures += expect(f"a private reference in {line!r}", run(base), 1,
                           f"release-notes/1.0.11.md line 2 holds {match}, {PRIVATE}")
    return failures


# Ordinary prose that names no private record, which the private reference rule must pass.
PLAIN = (
    b"- The rows, items, entries and decisions of the table are done, and 3 records are kept.\n",
    b"- Shortened the todo list, and the items that are done are gone.\n",
    b"- Tested the ToDo app and the Done button.\n",
    b"- Cleared the backlog of spelling fixes.\n",
    b"- Documented the d-1 flag and rated the D 4 sample.\n",
    b"- Fixed the arrow 5 key, the narrow 2 layout and the subitem-2 cell.\n",
    b"- Fixed the 3D-4 view and the HD-4 screen.\n",
    b"- Tested the autotodo 3 sample.\n",
    b"- Fixed the ABANDONED state and the XTODO sample.\n",
    b"- Fixed the second row of the comparison table on the install page.\n",
    b"- Added 2 pages and 3 new checks to version 1.0.11.\n",
)


def case_plain(tool: dict, tmp: Path) -> list:
    failures = []
    for number, plain in enumerate(PLAIN):
        sub = tmp / f"plain-{number}"
        sub.mkdir()
        base = make_tree(sub, tool, {**NOTES, "1.0.11.md": b"<!-- Release notes of version 1.0.11 -->\n" + plain})
        text = generated(base)
        if text is None or plain not in text:
            failures.append(f"a legitimate note {plain.decode('utf-8').strip()!r}: the write refused it or left it out")
    return failures


def case_publish_check(tool: dict, tmp: Path) -> list:
    """The checker on its own, run as the publish step of the release workflow runs it on the notes
    that it passes to the create call, from the root of the tree with a relative path."""
    failures = []
    base = make_tree(tmp, tool, {})
    note = base / "release-notes" / "1.0.11.md"
    command = [sys.executable, "-I", "tools/release-notes-text.py", "release-notes/1.0.11.md"]
    for line, match in PRIVATE_LINES:
        note.write_bytes(b"<!-- Release notes of version 1.0.11 -->\n" + line.encode("utf-8") + b"\n")
        done = subprocess.run(command, cwd=str(base), stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
        failures += expect(f"the publish step's check of {line!r}",
                           (done.returncode, done.stderr.decode("utf-8", "replace")), 1,
                           f"release-notes/1.0.11.md line 2 holds {match}, {PRIVATE}")
    for plain in PLAIN:
        note.write_bytes(b"<!-- Release notes of version 1.0.11 -->\n" + plain)
        done = subprocess.run(command, cwd=str(base), stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
        if done.returncode != 0:
            failures.append(f"the publish step's check of the legitimate note {plain.decode('utf-8').strip()!r}: "
                            f"it exits {done.returncode} with {done.stderr.decode('utf-8', 'replace').strip()!r}")
    return failures


def case_duplicate(tool: dict, tmp: Path) -> list:
    data = b"<!-- Release notes of version 1.0.010 -->\n- The same numbers.\n"
    base = make_tree(tmp, tool, {**NOTES, "1.0.010.md": data})
    return expect("2 files with the same numbers", run(base), 1, "name the same version")


def case_check_not_exact(tool: dict, tmp: Path) -> list:
    failures = []
    for label, change in (
            ("1 byte off", lambda text: text[:-1] + b"x"),
            ("an extra line feed at the end", lambda text: text + b"\n"),
            ("no line feed at the end", lambda text: text[:-1]),
            ("CRLF line ends", lambda text: text.replace(b"\n", b"\r\n")),
            ("a UTF-8 byte order mark", lambda text: b"\xef\xbb\xbf" + text)):
        sub = tmp / label.replace(" ", "-")
        sub.mkdir()
        base = make_tree(sub, tool)
        text = generated(base)
        if text is None:
            failures.append(f"CHANGELOG.md with {label}: the write failed")
            continue
        (base / "CHANGELOG.md").write_bytes(change(text))
        before = snapshot(base)
        failures += expect(f"CHANGELOG.md with {label}", run(base, "--check"), 1, STALE)
        failures += unchanged(f"CHANGELOG.md with {label}", before, snapshot(base))
    return failures


def case_check_missing(tool: dict, tmp: Path) -> list:
    base = make_tree(tmp, tool)
    return expect("a missing CHANGELOG.md under --check", run(base, "--check"), 1, "CHANGELOG.md does not exist")


def case_check_stale(tool: dict, tmp: Path) -> list:
    base = make_tree(tmp, tool)
    if generated(base) is None:
        return ["stale notes: the write failed"]
    (base / "release-notes" / "1.0.11.md").write_bytes(b"<!-- Release notes of version 1.0.11 -->\n- New.\n")
    before = snapshot(base)
    failures = expect("new notes without a regenerated CHANGELOG.md", run(base, "--check"), 1, STALE)
    return failures + unchanged("new notes without a regenerated CHANGELOG.md", before, snapshot(base))


def case_checker_types(tool: dict, tmp: Path) -> list:
    failures = []
    for label, text in (
            ("a checker whose VERSION is None",
             b"VERSION = None\ndef format_problem(name, version, data):\n    return None\n"),
            ("a checker whose VERSION is a string",
             b"VERSION = '[0-9]+'\ndef format_problem(name, version, data):\n    return None\n"),
            ("a checker whose format_problem is not callable",
             b"import re\nVERSION = re.compile('[0-9]+(?:[.][0-9]+)+')\nformat_problem = None\n")):
        sub = tmp / label.replace(" ", "-")
        sub.mkdir()
        base = make_tree(sub, tool)
        (base / "tools" / "release-notes-text.py").write_bytes(text)
        failures += expect(label, run(base), 1, "holds no VERSION pattern or format_problem function")
    return failures


# What a checker can run instead of returning, each with the name that the reason must hold. Uncaught,
# the first ends the tool with exit status 0.
STOPS = (("sys.exit(0)", "SystemExit"), ("raise KeyboardInterrupt", "KeyboardInterrupt"),
         ("raise ValueError('broken')", "ValueError"))


def stopped(label: str, base: Path, reason: str) -> list:
    """The failures of a write and of a --check in base, over a stale CHANGELOG.md, that do not exit 1
    naming reason, that print a traceback or that change CHANGELOG.md."""
    (base / "CHANGELOG.md").write_bytes(b"stale\n")
    failures = []
    for args in ((), ("--check",)):
        got = run(base, *args)
        failures += expect(f"{label}, run with {list(args)}", got, 1, reason)
        if "Traceback" in got[1]:
            failures.append(f"{label}, run with {list(args)}: the tool prints a traceback")
    if (base / "CHANGELOG.md").read_bytes() != b"stale\n":
        failures.append(f"{label}: the tool changed CHANGELOG.md")
    return failures


def case_checker_load_stops(tool: dict, tmp: Path) -> list:
    failures = []
    for number, (stop, error) in enumerate(STOPS):
        sub = tmp / str(number)
        sub.mkdir()
        base = make_tree(sub, tool)
        (base / "tools" / "release-notes-text.py").write_bytes(f"import sys\n{stop}\n".encode("utf-8"))
        failures += stopped(f"a checker that runs {stop} while it loads", base,
                            f"could not load tools/release-notes-text.py: {error}")
    return failures


def case_checker_call_stops(tool: dict, tmp: Path) -> list:
    failures = []
    for number, (stop, error) in enumerate(STOPS):
        sub = tmp / str(number)
        sub.mkdir()
        base = make_tree(sub, tool, {"1.0.9.md": NOTES["1.0.9.md"]})
        (base / "tools" / "release-notes-text.py").write_bytes(
            b"import re\nimport sys\nVERSION = re.compile('[0-9]+(?:[.][0-9]+)+')\n"
            b"def format_problem(name, version, data):\n    " + stop.encode("utf-8") + b"\n")
        failures += stopped(f"a checker whose format_problem runs {stop}", base,
                            f"tools/release-notes-text.py could not check release-notes/1.0.9.md: {error}")
    return failures


# Classes of a checker, each named Silent, whose own code exits with status 0 when the tool takes the
# text or the type name of an instance. Uncaught, each ends the tool with exit status 0. An error
# comes with the end of the line that the reason must hold after its last colon.
CHECKER_HEAD = "import re\nimport sys\nVERSION = re.compile('[0-9]+(?:[.][0-9]+)+')\n"
STR_EXITS = "    def __str__(self):\n        sys.exit(0)\n"
NAME_EXITS = "class Meta(type):\n    @property\n    def __name__(cls):\n        sys.exit(0)\n"
SILENT_ERRORS = (
    ("whose __str__ exits", "class Silent(Exception):\n" + STR_EXITS, "Silent\n"),
    ("whose __str__ gives a str whose __format__ exits",
     "class Text(str):\n    def __format__(self, spec):\n        sys.exit(0)\n"
     "class Silent(Exception):\n    def __str__(self):\n        return Text('text')\n", "Silent\n"),
    ("whose type name exits", NAME_EXITS + "class Silent(Exception, metaclass=Meta):\n    pass\n", "Silent: \n"),
)
SILENT_PROBLEMS = (
    ("an object whose __str__ exits", "class Silent:\n" + STR_EXITS),
    ("a str whose __str__ exits", "class Silent(str):\n" + STR_EXITS),
    ("an object whose type name exits", NAME_EXITS + "class Silent(metaclass=Meta):\n    pass\n"),
    ("an object whose type name is a str whose __str__ exits",
     "class Name(str):\n" + STR_EXITS + "class Silent:\n    pass\nSilent.__name__ = Name('Silent')\n"),
)


def case_checker_error_text(tool: dict, tmp: Path) -> list:
    """A checker that raises each error of SILENT_ERRORS while it loads and inside format_problem."""
    failures = []
    for number, (label, classes, tail) in enumerate(SILENT_ERRORS):
        for where, text, reason in (
                ("while it loads", f"import sys\n{classes}raise Silent()\n",
                 "build-changelog: could not load tools/release-notes-text.py: "),
                ("inside format_problem",
                 f"{CHECKER_HEAD}{classes}def format_problem(name, version, data):\n    raise Silent()\n",
                 "build-changelog: tools/release-notes-text.py could not check release-notes/1.0.9.md: ")):
            sub = tmp / f"{number}-{where.split()[0]}"
            sub.mkdir()
            base = make_tree(sub, tool, {"1.0.9.md": NOTES["1.0.9.md"]})
            (base / "tools" / "release-notes-text.py").write_bytes(text.encode("utf-8"))
            failures += stopped(f"a checker that raises, {where}, an error {label}", base, reason + tail)
    return failures


def case_checker_problem_type(tool: dict, tmp: Path) -> list:
    """A checker whose format_problem returns each problem of SILENT_PROBLEMS, none a plain string."""
    failures = []
    for number, (label, classes) in enumerate(SILENT_PROBLEMS):
        sub = tmp / str(number)
        sub.mkdir()
        base = make_tree(sub, tool, {"1.0.9.md": NOTES["1.0.9.md"]})
        (base / "tools" / "release-notes-text.py").write_bytes(
            f"{CHECKER_HEAD}{classes}def format_problem(name, version, data):\n    return Silent()\n".encode("utf-8"))
        failures += stopped(f"a checker whose format_problem returns {label}", base,
                            "build-changelog: tools/release-notes-text.py returned no plain string as the problem "
                            "of release-notes/1.0.9.md: Silent\n")
    return failures


# What a checker can do to sys.argv in place while it loads. The tool passes that list to its main(),
# so a main() that read the option again after the load would take each of these runs for a write.
ARGV_CHANGES = (("empties sys.argv", "del sys.argv[:]"), ("drops the options of sys.argv", "del sys.argv[1:]"),
                ("drops the first element of sys.argv", "sys.argv.pop(0)"),
                ("appends --check to sys.argv", "sys.argv.append('--check')"))


def case_checker_changes_argv(tool: dict, tmp: Path) -> list:
    """A checker that makes each change of ARGV_CHANGES while it loads and passes every note, run
    with --check over a stale CHANGELOG.md."""
    failures = []
    for number, (label, change) in enumerate(ARGV_CHANGES):
        sub = tmp / str(number)
        sub.mkdir()
        base = make_tree(sub, tool)
        (base / "tools" / "release-notes-text.py").write_bytes(
            f"{CHECKER_HEAD}{change}\ndef format_problem(name, version, data):\n    return None\n".encode("utf-8"))
        (base / "CHANGELOG.md").write_bytes(b"stale\n")
        before = snapshot(base)
        failures += expect(f"a checker that {label} while it loads, run with --check", run(base, "--check"), 1, STALE)
        failures += unchanged(f"a checker that {label} while it loads", before, snapshot(base))
    return failures


class StandInOs:
    """The os module, with the functions in changed in place of its own."""

    def __init__(self, **changed):
        self.__dict__.update(changed)

    def __getattr__(self, name):
        return getattr(os, name)


def loaded_tool(tool: dict, **changed) -> dict:
    """The names of the tool text in tool, loaded in this process, whose os is a StandInOs of changed."""
    names = {"__name__": "build_changelog", "__file__": str(TOOL)}
    exec(compile(tool[TOOL.name], str(TOOL), "exec"), names)
    names["os"] = StandInOs(**changed)
    return names


def case_read_after_lstat(tool: dict, tmp: Path) -> list:
    """read_regular, in this process, on an entry that lstat reports as a regular file and that is a
    symbolic link or the null device when it is opened."""
    (tmp / "real.md").write_bytes(b"real\n")
    (tmp / "link.md").symlink_to("real.md")
    names = loaded_tool(tool, lstat=lambda path: os.lstat(tmp / "real.md"))
    failures = []
    for path, reason in ((tmp / "link.md", "could not open the entry"),
                         (Path(os.devnull), "the entry is not a regular file")):
        try:
            data = names["read_regular"](path, "the entry")
        except names["Refused"] as error:
            if reason not in str(error):
                failures.append(f"{path.name} behind an lstat of a regular file: the reason is {str(error)!r}, "
                                f"not one naming {reason!r}")
        else:
            failures.append(f"{path.name} behind an lstat of a regular file: read_regular returns {data!r}")
    return failures


def case_failed_write(tool: dict, tmp: Path) -> list:
    """write, in this process, when the rename over CHANGELOG.md fails."""
    def refused(source, target):
        raise OSError("the stand-in refuses the rename")

    names = loaded_tool(tool, replace=refused)
    names["ROOT"], names["CHANGELOG"] = tmp, tmp / "CHANGELOG.md"
    (tmp / "CHANGELOG.md").write_bytes(b"old\n")
    failures = []
    try:
        names["write"]("new\n")
    except names["Refused"] as error:
        if "could not write CHANGELOG.md" not in str(error):
            failures.append(f"a write whose rename fails: the reason is {str(error)!r}")
    else:
        failures.append("a write whose rename fails: write does not refuse")
    left = sorted(path.name for path in tmp.iterdir())
    if left != ["CHANGELOG.md"] or (tmp / "CHANGELOG.md").read_bytes() != b"old\n":
        failures.append(f"a write whose rename fails: the folder holds {left}, not only the old CHANGELOG.md")
    return failures


def report(failures: list, cases: int, controls: int, denied: bool) -> int:
    """Print each failure, or the line of a passing run, then, when denied is false, the line on what
    did not run, and return the exit status of the suite."""
    for failure in failures:
        print(f"FAIL: {failure}")
    if not failures:
        print(f"OK: {cases} cases and {controls} negative controls of tools/build-changelog.py and the private"
              " reference rule of tools/release-notes-text.py")
    if not denied:
        print(f"NOT RUN: the refusals of a denied read and their {len(DENIAL_CONTROLS)} negative controls, since"
              " this process reads a file of mode 0")
    return 1 if failures else 0


def case_report(tool: dict, tmp: Path) -> list:
    """report, in this process, for a failing and a passing run, each with denied false and true."""
    failures = []
    for failed in (["a failure"], []):
        for denied in (False, True):
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed):
                status = report(failed, 1, 1, denied)
            lines = printed.getvalue().splitlines()
            want = ["FAIL: a failure" if failed else "OK: 1 cases and 1 negative controls of "]
            if not denied:
                want.append("NOT RUN: the refusals of a denied read and their ")
            if status != (1 if failed else 0) or len(lines) != len(want) \
                    or not all(line.startswith(start) for line, start in zip(lines, want)):
                failures.append(f"report with failures {failed} and denied {denied}: it returns {status} and prints "
                                f"{lines}, not lines that start with {want}")
    return failures


def notes_versions(folder: Path) -> tuple:
    """(versions, failures) for the entries of folder: the version of each entry named <version>.md,
    2 or more numbers joined by dots, and a failure that names each other entry."""
    versions, failures = [], []
    for path in sorted(folder.iterdir()):
        stem = path.name[:-len(".md")]
        if not path.name.endswith(".md") or "." not in stem \
                or not all(part.isascii() and part.isdigit() for part in stem.split(".")):
            failures.append(f"release-notes/{path.name} is not a notes file named <version>.md")
            continue
        versions.append(stem)
    return versions, failures


def case_notes_names(tool: dict, tmp: Path) -> list:
    """The tool and the reader of the repository case each refuse a notes file named by 1 number."""
    base = make_tree(tmp, tool, {**NOTES, "2.md": b"<!-- Release notes of version 2 -->\n- Two.\n"})
    failures = expect("a notes file named by 1 number", run(base), 1,
                      "'release-notes/2.md' is not named <version>.md")
    found = notes_versions(base / "release-notes")
    want = (sorted(name[:-len(".md")] for name in NOTES), ["release-notes/2.md is not a notes file named <version>.md"])
    if found != want:
        failures.append(f"a notes file named by 1 number: the repository case reads {found}, not {want}")
    return failures


def case_refusals(tool: dict, tmp: Path) -> list:
    """The refusals that need a tree set up in its own way."""
    failures = []

    def fresh(label: str, notes=None) -> Path:
        sub = tmp / label.replace(" ", "-")
        sub.mkdir()
        return make_tree(sub, tool, notes)

    base = fresh("missing notes")
    shutil.rmtree(base / "release-notes")
    failures += expect("a missing release-notes", run(base), 1, "release-notes does not exist")

    base = fresh("notes file")
    shutil.rmtree(base / "release-notes")
    (base / "release-notes").write_bytes(b"x\n")
    failures += expect("a release-notes that is a file", run(base), 1, "release-notes is not a folder")

    base = fresh("notes link")
    (base / "release-notes").rename(base / "real-notes")
    (base / "release-notes").symlink_to("real-notes")
    failures += expect("a symlinked release-notes", run(base), 1, "release-notes is a symbolic link")

    base = fresh("empty notes", {})
    failures += expect("an empty release-notes", run(base), 1, "release-notes holds no notes file")

    base = fresh("stray entry", {**NOTES, "README.md": b"Notes.\n"})
    failures += expect("a stray entry", run(base), 1, "is not named <version>.md")

    base = fresh("linked note")
    (base / "outside.md").write_bytes(NOTES["1.0.9.md"])
    (base / "release-notes" / "1.0.9.md").unlink()
    (base / "release-notes" / "1.0.9.md").symlink_to(base / "outside.md")
    failures += expect("a symlinked notes file", run(base), 1, "release-notes/1.0.9.md is a symbolic link")

    base = fresh("folder note")
    (base / "release-notes" / "1.0.11.md").mkdir()
    failures += expect("a notes file that is a folder", run(base), 1, "release-notes/1.0.11.md is not a regular file")

    base = fresh("unreadable note")
    note = base / "release-notes" / "1.0.9.md"
    note.chmod(0)
    try:
        readable = os.access(note, os.R_OK)
        if not readable:
            failures += expect("a notes file that cannot be read", run(base), 1, "could not open release-notes/1.0.9.md")
    finally:
        note.chmod(stat.S_IRUSR | stat.S_IWUSR)

    base = fresh("unlistable notes")
    (base / "release-notes").chmod(stat.S_IWUSR | stat.S_IXUSR)
    try:
        if not os.access(base / "release-notes", os.R_OK):
            failures += expect("a release-notes that cannot be listed", run(base), 1, "could not list release-notes")
    finally:
        (base / "release-notes").chmod(stat.S_IRWXU)

    base = fresh("missing checker")
    (base / "tools" / "release-notes-text.py").unlink()
    failures += expect("a missing checker", run(base), 1, "tools/release-notes-text.py does not exist")

    base = fresh("broken checker")
    (base / "tools" / "release-notes-text.py").write_bytes(b"def format_problem(\n")
    failures += expect("a checker that does not load", run(base), 1, "could not load tools/release-notes-text.py")

    base = fresh("linked changelog check")
    if generated(base) is None:
        failures.append("a symlinked CHANGELOG.md under --check: the write failed")
    else:
        (base / "CHANGELOG.md").rename(base / "real.md")
        (base / "CHANGELOG.md").symlink_to("real.md")
        failures += expect("a symlinked CHANGELOG.md under --check", run(base, "--check"), 1,
                           "CHANGELOG.md is a symbolic link")

    base = fresh("folder changelog check")
    (base / "CHANGELOG.md").mkdir()
    failures += expect("a CHANGELOG.md folder under --check", run(base, "--check"), 1,
                       "CHANGELOG.md is not a regular file")

    base = fresh("unreadable changelog check")
    if generated(base) is None:
        failures.append("a CHANGELOG.md that cannot be read under --check: the write failed")
    else:
        (base / "CHANGELOG.md").chmod(0)
        if not os.access(base / "CHANGELOG.md", os.R_OK):
            failures += expect("a CHANGELOG.md that cannot be read under --check", run(base, "--check"), 1,
                               "could not open CHANGELOG.md")

    base = fresh("linked changelog write")
    (base / "target.md").write_bytes(b"kept\n")
    (base / "CHANGELOG.md").symlink_to("target.md")
    failures += expect("a symlinked CHANGELOG.md when writing", run(base), 1, "CHANGELOG.md is a symbolic link")
    if (base / "target.md").read_bytes() != b"kept\n":
        failures.append("a symlinked CHANGELOG.md when writing: the write changed the link's target")

    base = fresh("folder changelog write")
    (base / "CHANGELOG.md").mkdir()
    failures += expect("a CHANGELOG.md folder when writing", run(base), 1, "CHANGELOG.md is not a regular file")

    base = fresh("usage")
    failures += expect("an unknown option", run(base, "--fix"), 2, USAGE)
    failures += expect("2 options", run(base, "--check", "--check"), 2, USAGE)
    if (base / "CHANGELOG.md").exists():
        failures.append("a usage error: the tool wrote CHANGELOG.md")
    return failures


CASES = (case_order, case_write_then_check, case_write_replaces, case_format, case_bad_bytes, case_rule_refuses,
         case_rule_passes, case_private, case_plain, case_publish_check, case_duplicate, case_check_not_exact,
         case_check_missing, case_check_stale, case_checker_types, case_checker_load_stops, case_checker_call_stops,
         case_checker_error_text, case_checker_problem_type, case_checker_changes_argv, case_read_after_lstat,
         case_failed_write, case_report, case_notes_names, case_refusals)

COMPARISON = '            if current != text.encode("utf-8"):\n'
STALE_REFUSAL = '                raise Refused("CHANGELOG.md is not the text generated from release-notes/;"\n'
FORMAT_CHECK = "            problem = checker.format_problem(name, version, data)\n"
CALLABLE_CHECK = '            or not callable(getattr(module, "format_problem", None)):\n'
LOAD_CATCH = "    except BaseException as error:  # fail closed: a checker that cannot run refuses every note\n"
CALL_CATCH = "        except BaseException as error:  # fail closed: a checker that cannot check a note refuses it\n"
LOAD_REASON = '        raise Refused(f"could not load {name}: {error_text(error)}") from None\n'
CALL_REASON = ('            raise Refused(f"tools/release-notes-text.py could not check {name}: {error_text(error)}")'
               " from None\n")
TEXT_CATCH = ("    try:\n        text = str(error)\n"
              "    except BaseException:  # fail closed: an error whose text cannot be had is named by its type\n"
              "        return kind\n")
TEXT_CHECK = '    return f"{kind}: {text}" if type(text) is str else kind\n'
TYPE_NAME = '    return str.__str__(vars(type)["__name__"].__get__(type(value)))\n'
PROBLEM_CHECK = ("            if type(problem) is not str:"
                 "  # fail closed: the reason is printed, so only a plain string is one\n")
OPTION_CHECK = '        if options == ["--check"]:\n'
PRIVATE_CHECK = "        private = PRIVATE_REFERENCE.search(line)\n"
# The 4 alternatives of PRIVATE_REFERENCE, 1 per form of the refused set, as the checker spells them.
CAPITALS = '    rf"{START}(?:TOD[O]|DON[E])"\n'
LIST_NUMBER = '    rf"|{START}(?i:todos?)[ -]*[0-9]+"\n'
DECISION_ID = '    rf"|{START}D-?[0-9]+"\n'
RECORD_NUMBER = '    rf"|{START}(?i:rows?|items?|entry|entries|decisions?)[ -]*[0-9]+")\n'


def record_number(words: str = "rows?|items?|entry|entries|decisions?", flag: str = "(?i:",
                  separator: str = "[ -]*", start: str = "{START}", number: str = "[0-9]+") -> str:
    """The fourth alternative with 1 part changed."""
    return f'    rf"|{start}{flag}{words}){separator}{number}")\n'


def todo_number(word: str = "todos?", flag: str = "(?i:", separator: str = "[ -]*", start: str = "{START}",
                number: str = "[0-9]+") -> str:
    """The second alternative with 1 part changed."""
    return f'    rf"|{start}{flag}{word}){separator}{number}"\n'


# (what the control removes, the file it changes, the exact text it replaces there, its replacement,
# the case that must then fail).
CONTROLS = (
    ("the format check", TOOL.name, FORMAT_CHECK, "            problem = None\n", case_format),
    ("the format check, which holds the private reference rule", TOOL.name, FORMAT_CHECK,
     "            problem = None\n", case_private),
    ("the duplicate version check", TOOL.name, "        if numbers in found:\n", "        if False:\n",
     case_duplicate),
    ("the byte comparison of --check", TOOL.name, COMPARISON, "            if False:\n", case_check_not_exact),
    ("the CRLF line ends in the comparison of --check", TOOL.name, COMPARISON,
     '            if current.replace(b"\\r\\n", b"\\n") != text.encode("utf-8"):\n', case_check_not_exact),
    ("the line feeds at the end in the comparison of --check", TOOL.name, COMPARISON,
     '            if current.rstrip(b"\\n") != text.encode("utf-8").rstrip(b"\\n"):\n', case_check_not_exact),
    ("the byte order mark in the comparison of --check", TOOL.name, COMPARISON,
     '            if current.removeprefix(b"\\xef\\xbb\\xbf") != text.encode("utf-8"):\n', case_check_not_exact),
    ("a --check that writes nothing when it refuses", TOOL.name, STALE_REFUSAL,
     "                write(text)\n" + STALE_REFUSAL, case_check_not_exact),
    ("a --check that writes nothing on stale notes", TOOL.name, STALE_REFUSAL,
     "                write(text)\n" + STALE_REFUSAL, case_check_stale),
    ("the refusal of a missing CHANGELOG.md", TOOL.name,
     '            current = read_regular(CHANGELOG, "CHANGELOG.md")\n',
     '            current = text.encode("utf-8") if not CHANGELOG.exists() else read_regular(CHANGELOG, '
     '"CHANGELOG.md")\n', case_check_missing),
    ("the ordering by numbers", TOOL.name, "for numbers in sorted(found, reverse=True)]",
     "for numbers in sorted(found, key=lambda n: found[n][0], reverse=True)]", case_order),
    ("the type check of the loaded checker", TOOL.name,
     '    if not isinstance(getattr(module, "VERSION", None), re.Pattern) \\\n',
     '    if not hasattr(module, "VERSION") \\\n', case_checker_types),
    ("the callable check of the loaded checker's format_problem", TOOL.name, CALLABLE_CHECK,
     '            or not hasattr(module, "format_problem"):\n', case_checker_types),
    ("the replacement of CHANGELOG.md by a new file", TOOL.name, "        os.replace(temporary, CHANGELOG)\n",
     '        with open(CHANGELOG, "wb") as old:\n            old.write(Path(temporary).read_bytes())\n'
     "        os.unlink(temporary)\n", case_write_replaces),
    ("the catch of a checker that exits while it loads", TOOL.name, LOAD_CATCH,
     LOAD_CATCH.replace("BaseException", "Exception"), case_checker_load_stops),
    ("the catch of a format_problem that exits", TOOL.name, CALL_CATCH,
     CALL_CATCH.replace("BaseException", "Exception"), case_checker_call_stops),
    ("the catch of a format_problem that raises", TOOL.name, CALL_CATCH,
     CALL_CATCH.replace("BaseException", "SystemExit"), case_checker_call_stops),
    ("the helper in the reason of a checker that does not load", TOOL.name, LOAD_REASON,
     LOAD_REASON.replace("{error_text(error)}", "{type(error).__name__}: {error}"), case_checker_error_text),
    ("the helper in the reason of a format_problem that raises", TOOL.name, CALL_REASON,
     CALL_REASON.replace("{error_text(error)}", "{type(error).__name__}: {error}"), case_checker_error_text),
    ("the catch around the text of a caught error", TOOL.name, TEXT_CATCH, "    text = str(error)\n",
     case_checker_error_text),
    ("the plain string check on the text of a caught error", TOOL.name, TEXT_CHECK,
     '    return f"{kind}: {text}"\n', case_checker_error_text),
    ("the type name of a caught error as type itself holds it", TOOL.name, TYPE_NAME,
     "    return type(value).__name__\n", case_checker_error_text),
    ("the type name of a returned problem as type itself holds it", TOOL.name, TYPE_NAME,
     "    return type(value).__name__\n", case_checker_problem_type),
    ("the copy of the type name as a plain string", TOOL.name, TYPE_NAME,
     '    return vars(type)["__name__"].__get__(type(value))\n', case_checker_problem_type),
    ("the refusal of a returned problem that is no plain string", TOOL.name, PROBLEM_CHECK,
     "            if False:\n", case_checker_problem_type),
    ("the refusal of a returned problem of a subclass of str", TOOL.name, PROBLEM_CHECK,
     "            if not isinstance(problem, str):\n", case_checker_problem_type),
    ("the option as main() read it before the checker loaded", TOOL.name, OPTION_CHECK,
     '        if argv[1:] == ["--check"]:\n', case_checker_changes_argv),
    ("the mode 0644 of the written file", TOOL.name, "            os.fchmod(handle.fileno(), 0o644)\n", "",
     case_write_then_check),
    ("the no-follow flag of the open", TOOL.name, ' | getattr(os, "O_NOFOLLOW", 0))\n', ")\n",
     case_read_after_lstat),
    ("the type check after the open", TOOL.name,
     '    with os.fdopen(descriptor, "rb") as handle:\n'
     "        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):\n",
     '    with os.fdopen(descriptor, "rb") as handle:\n        if False:\n', case_read_after_lstat),
    ("the removal of the temporary file after a failed write", TOOL.name,
     "                os.unlink(temporary)\n", "                pass\n", case_failed_write),
    ("the private reference check of the checker", CHECKER.name, PRIVATE_CHECK, "        private = None\n",
     case_private),
    ("the private reference check of the checker, run as the publish step runs it", CHECKER.name,
     PRIVATE_CHECK, "        private = None\n", case_publish_check),
    # Each alternative of PRIVATE_REFERENCE removed: a pattern that matches nothing takes its place.
    ("form 1, todo or done in capitals", CHECKER.name, CAPITALS, '    rf"(?!)"\n', case_rule_refuses),
    ("form 2, todo and a number", CHECKER.name, LIST_NUMBER, '    rf"|(?!)"\n', case_rule_refuses),
    ("form 3, a decision id", CHECKER.name, DECISION_ID, '    rf"|(?!)"\n', case_rule_refuses),
    ("form 4, a row, item, entry or decision and a number", CHECKER.name, RECORD_NUMBER, '    rf"|(?!)")\n',
     case_rule_refuses),
    ("todo in form 1", CHECKER.name, CAPITALS, '    rf"{START}(?:DON[E])"\n', case_rule_refuses),
    ("done in form 1", CHECKER.name, CAPITALS, '    rf"{START}(?:TOD[O])"\n', case_rule_refuses),
    ("row in form 4", CHECKER.name, RECORD_NUMBER, record_number(words="items?|entry|entries|decisions?"),
     case_rule_refuses),
    ("item in form 4", CHECKER.name, RECORD_NUMBER, record_number(words="rows?|entry|entries|decisions?"),
     case_rule_refuses),
    ("entry in form 4", CHECKER.name, RECORD_NUMBER, record_number(words="rows?|items?|entries|decisions?"),
     case_rule_refuses),
    ("entries in form 4", CHECKER.name, RECORD_NUMBER, record_number(words="rows?|items?|entry|decisions?"),
     case_rule_refuses),
    ("decision in form 4", CHECKER.name, RECORD_NUMBER, record_number(words="rows?|items?|entry|entries"),
     case_rule_refuses),
    # A part of a form narrowed.
    ("the plural of todo", CHECKER.name, LIST_NUMBER, todo_number(word="todo"), case_rule_refuses),
    ("the any-case flag of form 2", CHECKER.name, LIST_NUMBER, todo_number(flag="(?:"), case_rule_refuses),
    ("the space in the separator of form 2", CHECKER.name, LIST_NUMBER, todo_number(separator="[-]*"),
     case_rule_refuses),
    ("the hyphen in the separator of form 2", CHECKER.name, LIST_NUMBER, todo_number(separator="[ ]*"),
     case_rule_refuses),
    ("the repeat of the separator of form 2", CHECKER.name, LIST_NUMBER, todo_number(separator="[ -]?"),
     case_rule_refuses),
    ("the empty separator of form 2", CHECKER.name, LIST_NUMBER, todo_number(separator="[ -]+"),
     case_rule_refuses),
    ("the optional hyphen of a decision id", CHECKER.name, DECISION_ID, '    rf"|{START}D[0-9]+"\n',
     case_rule_refuses),
    ("a decision id with no hyphen", CHECKER.name, DECISION_ID, '    rf"|{START}D-[0-9]+"\n', case_rule_refuses),
    ("the plural of row", CHECKER.name, RECORD_NUMBER, record_number(words="row|items?|entry|entries|decisions?"),
     case_rule_refuses),
    ("the plural of item", CHECKER.name, RECORD_NUMBER, record_number(words="rows?|item|entry|entries|decisions?"),
     case_rule_refuses),
    ("the plural of decision", CHECKER.name, RECORD_NUMBER,
     record_number(words="rows?|items?|entry|entries|decision"), case_rule_refuses),
    ("the any-case flag of form 4", CHECKER.name, RECORD_NUMBER, record_number(flag="(?:"), case_rule_refuses),
    ("the space in the separator of form 4", CHECKER.name, RECORD_NUMBER, record_number(separator="[-]*"),
     case_rule_refuses),
    ("the hyphen in the separator of form 4", CHECKER.name, RECORD_NUMBER, record_number(separator="[ ]*"),
     case_rule_refuses),
    ("the repeat of the separator of form 4", CHECKER.name, RECORD_NUMBER, record_number(separator="[ -]?"),
     case_rule_refuses),
    ("the empty separator of form 4", CHECKER.name, RECORD_NUMBER, record_number(separator="[ -]+"),
     case_rule_refuses),
    # A form widened, which ordinary prose must catch.
    ("the start edge of form 1", CHECKER.name, CAPITALS, '    rf"(?:TOD[O]|DON[E])"\n', case_rule_passes),
    ("the start edge of form 2", CHECKER.name, LIST_NUMBER, todo_number(start=""), case_rule_passes),
    ("the start edge of form 3", CHECKER.name, DECISION_ID, '    rf"|D-?[0-9]+"\n', case_rule_passes),
    ("the start edge of form 4", CHECKER.name, RECORD_NUMBER, record_number(start=""), case_rule_passes),
    ("the capitals that form 1 needs", CHECKER.name, CAPITALS, '    rf"{START}(?i:TOD[O]|DON[E])"\n',
     case_rule_passes),
    ("the number that form 2 needs", CHECKER.name, LIST_NUMBER, todo_number(separator="", number=""),
     case_rule_passes),
    ("the capital D that form 3 needs", CHECKER.name, DECISION_ID, '    rf"|{START}[Dd]-?[0-9]+"\n',
     case_rule_passes),
    ("the space that form 3 refuses", CHECKER.name, DECISION_ID, '    rf"|{START}D[ -]?[0-9]+"\n',
     case_rule_passes),
    ("the number that form 4 needs", CHECKER.name, RECORD_NUMBER, record_number(separator="", number=""),
     case_rule_passes),
)

LIST_REFUSAL = '        raise Refused(f"could not list release-notes: {error.strerror or error}") from None\n'
OPEN_REFUSAL = '        raise Refused(f"could not open {name}: {error.strerror or error}") from None\n'
# The controls of the 2 refusals that case_refusals reaches only where the process can be denied a
# read, in the shape of CONTROLS. main() runs them only there.
DENIAL_CONTROLS = (
    ("the refusal of a release-notes that cannot be listed", TOOL.name, LIST_REFUSAL, "        entries = []\n",
     case_refusals),
    ("the refusal of a CHANGELOG.md that cannot be opened", TOOL.name, OPEN_REFUSAL,
     '        if name != "CHANGELOG.md":\n    ' + OPEN_REFUSAL + '        return b""\n', case_refusals),
)


def denied_reads() -> bool:
    """Whether this process can be denied a read: a user such as root reads a file of mode 0."""
    with tempfile.TemporaryDirectory() as name:
        probe = Path(name) / "probe"
        probe.write_bytes(b"")
        probe.chmod(0)
        return not os.access(probe, os.R_OK)


def repository() -> list:
    failures = []
    done = subprocess.run([sys.executable, "-I", str(TOOL), "--check"], cwd=str(ROOT), stdin=subprocess.DEVNULL,
                          capture_output=True, timeout=60)
    if done.returncode != 0:
        failures.append(f"this tree: build-changelog --check exits {done.returncode}: "
                        f"{done.stderr.decode('utf-8', 'replace').strip()}")
    names = tool_names()
    text = names["HEADER"]
    if "[`release-notes/`](release-notes/)" not in text or f"]({RELEASES})" not in text:
        failures.append("the header does not link release-notes/ and the releases page")
    if not (ROOT / "release-notes").is_dir() or (ROOT / "release-notes").is_symlink():
        failures.append("the header's link to release-notes/ does not resolve to a folder")
        return failures
    versions, named = notes_versions(ROOT / "release-notes")
    failures += named
    oldest = min(versions, key=lambda version: tuple(int(part) for part in version.split(".")), default=None)
    first = names.get("FIRST")
    if oldest != first or f"from version {oldest}," not in text or f"releases before {oldest}," not in text:
        failures.append(f"the header names {first} as the first version with notes, but the oldest "
                        f"notes file is {oldest}")
    checker = {"__name__": "release_notes_text", "__file__": str(CHECKER)}
    exec(compile(CHECKER.read_bytes(), str(CHECKER), "exec"), checker)
    pattern = checker.get("PRIVATE_REFERENCE")
    if pattern is None:
        failures.append("tools/release-notes-text.py holds no PRIVATE_REFERENCE pattern")
        return failures
    match = pattern.search(text)
    if match is not None:
        failures.append(f"the header holds the private reference {match.group()!r}")
    changelog = ROOT / "CHANGELOG.md"
    if changelog.is_file() and not changelog.is_symlink():
        match = pattern.search(changelog.read_bytes().decode("utf-8", "replace"))
        if match is not None:
            failures.append(f"CHANGELOG.md holds the private reference {match.group()!r}")
    return failures


def main() -> int:
    failures = repository()
    texts = {TOOL.name: TOOL.read_bytes(), CHECKER.name: CHECKER.read_bytes()}
    cases = 1
    for case in CASES:
        cases += 1
        with tempfile.TemporaryDirectory() as name:
            failures += case(texts, Path(name))
    controls = 0
    denied = denied_reads()
    for what, file, old, new, case in CONTROLS + (DENIAL_CONTROLS if denied else ()):
        controls += 1
        text = texts[file].decode("utf-8")
        if text.count(old) != 1:
            failures.append(f"negative control without {what}: its text occurs {text.count(old)} times in "
                            f"tools/{file}, not once")
            continue
        with tempfile.TemporaryDirectory() as name:
            found = case({**texts, file: text.replace(old, new).encode("utf-8")}, Path(name))
        if not found:
            failures.append(f"negative control without {what}: {case.__name__} still passes, so it would not catch "
                            "that change")
    return report(failures, cases, controls, denied)


if __name__ == "__main__":
    sys.exit(main())
