#!/usr/bin/env python3
"""Generate CHANGELOG.md from the release notes in release-notes/, or check it.

The release notes of each version, release-notes/<version>.md, are the only
source of the high-level change history that this repository publishes. The
release workflow publishes each file as the notes of its release, and
tools/release-notes-text.py holds each file to the release notes format.
CHANGELOG.md gathers those notes into 1 file, newest version first, so that
the history can be read in the repository. It is generated, never edited by
hand: a change to the history is a change to a release notes file, and this
tool then rewrites CHANGELOG.md to match.

The notes of a version normally land on the pull request that sets that
version, where the sync gate asks for them, and this check runs in the same
gate, so CHANGELOG.md normally gains the section of a version on that pull
request, before its release is published. The newest section can then name a
version that the releases page does not list yet. That gate is not a required
check, so its failure does not by itself block a merge. The release workflow
refuses to publish a release whose notes file is missing or breaks the
format, but it does not read CHANGELOG.md, so the section of a version can
also land after its release is published. The header says both. The tool
reads no tag or release, so the check gives the same result on every
checkout of a commit.

The output is a fixed header, then for each version, in descending order of
its numbers, a heading line "## <version>", an empty line, the bullet lines of
its notes file in their order (the empty lines of the file are left out), and
an empty line. The file ends with 1 line feed.

The tool fails closed. It refuses, naming the reason:

1. a release notes checker that cannot be read or loaded, whose VERSION is
   not a compiled pattern or whose format_problem is not callable, that
   raises an exception, SystemExit and KeyboardInterrupt included, while it
   loads or while its format_problem checks a notes file, or whose
   format_problem returns a problem that is no plain string. The reason
   names the type of that exception or problem, and holds the text of the
   exception only when str() gives it as a plain string. These refusals
   are for a checker that breaks by mistake: the checker is trusted code
   of this repository and runs inside this process, so a checker written
   to mislead the tool is not guarded against. A mistake of the checker
   that shows outside the load and the call of format_problem, such as a
   VERSION that is a pattern of bytes, ends the run with a traceback and
   exit 1, with no reason named;
2. a release-notes folder that is missing, is not a folder, is a symbolic link
   or cannot be listed;
3. an entry of that folder that is a symbolic link, is not a regular file, is
   not named <version>.md, where the version is numbers joined by dots, or
   cannot be read;
4. a notes file that breaks the release notes format, with the reason that
   tools/release-notes-text.py gives; that format includes its private
   reference rule, so a bullet line that holds a reference to the private
   records of the work, in 1 of the forms that the docstring of that tool
   lists, is refused here as it is in the publish step of the release
   workflow;
5. 2 files whose versions have the same numbers, such as 1.0.18 and 1.0.018;
6. a folder with no notes file;
7. in check mode, a CHANGELOG.md that is missing, is a symbolic link, is not a
   regular file, cannot be read or differs from the generated text by any
   byte;
8. when writing, a CHANGELOG.md that is a symbolic link or is not a regular
   file, or a write that fails.

A write never writes into CHANGELOG.md: it writes a new regular file in the
repository root and renames it over CHANGELOG.md, so a failed write leaves
CHANGELOG.md as it was and no other link to the old file changes.

It checks the shape of the history only: what the notes say is checked by
human review of the pull request that adds them, as for the release notes.
The private reference rule lives in tools/release-notes-text.py, whose
docstring records the closed list of forms it refuses, the residual that a
private form outside that list passes, and the plain English it refuses that
names no private record. CHANGELOG.md is also 1 of the files
that tools/test-no-qa-labels.py scans, so a bullet line that holds a label
in 1 of the forms that scan reads, as its docstring lists them, such as a
numbered review round or a numbered finding, fails that scan once this tool
gathers it into CHANGELOG.md.

Usage: build-changelog.py [--check]. Without an option it writes CHANGELOG.md.
With --check it writes nothing, whatever the result, and exits 1 when
CHANGELOG.md is not the generated text. Exit 0 on success, 1 with the reason
on standard error, and 2 on a usage error. tools/test-build-changelog.py tests
it.
"""

from __future__ import annotations

import importlib.util
import os
import re
import stat
import sys
import tempfile
from pathlib import Path

PROG = "build-changelog"
ROOT = Path(__file__).resolve().parent.parent
NOTES = ROOT / "release-notes"
CHANGELOG = ROOT / "CHANGELOG.md"
CHECKER = ROOT / "tools" / "release-notes-text.py"
RELEASES = "https://github.com/jposluns/cleanlanguage/releases"
# The oldest version whose notes this repository keeps; the header names it.
FIRST = "1.0.16"
HEADER = (
    "# Changelog\n"
    "\n"
    f"This file lists the high-level changes in each release of Clean Language from version {FIRST},"
    " newest first. Each section holds the release notes of 1 version.\n"
    "\n"
    "It is generated from the release notes in [`release-notes/`](release-notes/) by"
    " `tools/build-changelog.py`. To change it, change the release notes and run that tool; do not"
    " edit it by hand.\n"
    "\n"
    "The notes of a version, and so its section here, are normally added on the pull request that sets"
    " that version, before its release is published, so the newest section can name a version that the"
    " releases page does not list yet. The check that asks for them there is not a required check, and"
    " the release workflow does not read this file, so a section can also be added after its release"
    " is published.\n"
    "\n"
    f"The [releases page]({RELEASES}) lists every published release with its date and files, including"
    f" the releases before {FIRST}, whose notes this repository does not keep.\n"
    "\n"
)


class Refused(Exception):
    """A reason the release notes or CHANGELOG.md cannot be accepted."""


def type_name(value: object) -> str:
    """The name of the type of value, a plain string, read as type itself holds it."""
    return str.__str__(vars(type)["__name__"].__get__(type(value)))


def error_text(error: BaseException) -> str:
    """The type name of a caught error and, after a colon, its text. When str() of the error raises
    or gives no plain string, the type name alone."""
    kind = type_name(error)
    try:
        text = str(error)
    except BaseException:  # fail closed: an error whose text cannot be had is named by its type
        return kind
    return f"{kind}: {text}" if type(text) is str else kind


def load_checker():
    """The release notes checker, loaded from its file without changing sys.path."""
    name = "tools/release-notes-text.py"
    data = read_regular(CHECKER, name)
    spec = importlib.util.spec_from_file_location("release_notes_text", CHECKER)
    if spec is None or spec.loader is None:
        raise Refused(f"could not load {name}")
    module = importlib.util.module_from_spec(spec)
    try:
        exec(compile(data, str(CHECKER), "exec"), module.__dict__)
    except BaseException as error:  # fail closed: a checker that cannot run refuses every note
        raise Refused(f"could not load {name}: {error_text(error)}") from None
    if not isinstance(getattr(module, "VERSION", None), re.Pattern) \
            or not callable(getattr(module, "format_problem", None)):
        raise Refused(f"{name} holds no VERSION pattern or format_problem function")
    return module


def read_regular(path: Path, name: str) -> bytes:
    """The bytes of path, a regular file that is no symbolic link."""
    try:
        mode = os.lstat(path).st_mode
    except FileNotFoundError:
        raise Refused(f"{name} does not exist") from None
    except OSError as error:
        raise Refused(f"could not read {name}: {error.strerror or error}") from None
    if stat.S_ISLNK(mode):
        raise Refused(f"{name} is a symbolic link")
    if not stat.S_ISREG(mode):
        raise Refused(f"{name} is not a regular file")
    try:
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as error:
        raise Refused(f"could not open {name}: {error.strerror or error}") from None
    with os.fdopen(descriptor, "rb") as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            raise Refused(f"{name} is not a regular file")
        try:
            return handle.read()
        except OSError as error:
            raise Refused(f"could not read {name}: {error.strerror or error}") from None


def releases(checker) -> list[tuple[tuple[int, ...], str, list[str]]]:
    """(numbers, version, bullet lines) for each notes file, newest version first."""
    try:
        mode = os.lstat(NOTES).st_mode
    except FileNotFoundError:
        raise Refused("release-notes does not exist") from None
    except OSError as error:
        raise Refused(f"could not read release-notes: {error.strerror or error}") from None
    if stat.S_ISLNK(mode):
        raise Refused("release-notes is a symbolic link")
    if not stat.S_ISDIR(mode):
        raise Refused("release-notes is not a folder")
    try:
        entries = sorted(os.listdir(NOTES))
    except OSError as error:
        raise Refused(f"could not list release-notes: {error.strerror or error}") from None
    found = {}
    for entry in entries:
        name = f"release-notes/{entry}"
        if not entry.endswith(".md") or not checker.VERSION.fullmatch(entry[:-len(".md")]):
            raise Refused(f"{name!r} is not named <version>.md, so it names no version")
        version = entry[:-len(".md")]
        data = read_regular(NOTES / entry, name)
        try:
            problem = checker.format_problem(name, version, data)
        except BaseException as error:  # fail closed: a checker that cannot check a note refuses it
            raise Refused(f"tools/release-notes-text.py could not check {name}: {error_text(error)}") from None
        if problem is not None:
            if type(problem) is not str:  # fail closed: the reason is printed, so only a plain string is one
                raise Refused(f"tools/release-notes-text.py returned no plain string as the problem of {name}: "
                              f"{type_name(problem)}")
            raise Refused(problem)
        numbers = tuple(int(part) for part in version.split("."))
        if numbers in found:
            raise Refused(f"{name} and release-notes/{found[numbers][0]}.md name the same version")
        lines = data.decode("utf-8").split("\n")[1:]
        found[numbers] = (version, [line for line in lines if line])
    if not found:
        raise Refused("release-notes holds no notes file")
    return [(numbers, *found[numbers]) for numbers in sorted(found, reverse=True)]


def render(checker) -> str:
    """The text of CHANGELOG.md for the notes in release-notes/."""
    parts = [HEADER]
    for _, version, bullets in releases(checker):
        parts.append(f"## {version}\n\n")
        parts.append("".join(f"{line}\n" for line in bullets))
        parts.append("\n")
    return "".join(parts).rstrip("\n") + "\n"


def write(text: str) -> None:
    """Replace CHANGELOG.md, a regular file or none, with text, never writing through it or a link."""
    try:
        mode = os.lstat(CHANGELOG).st_mode
    except FileNotFoundError:
        mode = None
    except OSError as error:
        raise Refused(f"could not read CHANGELOG.md: {error.strerror or error}") from None
    if mode is not None and stat.S_ISLNK(mode):
        raise Refused("CHANGELOG.md is a symbolic link")
    if mode is not None and not stat.S_ISREG(mode):
        raise Refused("CHANGELOG.md is not a regular file")
    temporary = None
    try:
        descriptor, temporary = tempfile.mkstemp(prefix=".CHANGELOG.", suffix=".tmp", dir=str(ROOT))
        with os.fdopen(descriptor, "wb") as handle:
            if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
                raise Refused("the new CHANGELOG.md is not a regular file")
            handle.write(text.encode("utf-8"))
            handle.flush()
            os.fsync(handle.fileno())
            os.fchmod(handle.fileno(), 0o644)
        os.replace(temporary, CHANGELOG)
        temporary = None
    except OSError as error:
        raise Refused(f"could not write CHANGELOG.md: {error.strerror or error}") from None
    finally:
        if temporary is not None:
            try:
                os.unlink(temporary)
            except OSError:
                pass


def main(argv: list[str]) -> int:
    options = argv[1:]  # read once, before the checker loads: a checker can change sys.argv in place
    if options not in ([], ["--check"]):
        print(f"usage: {PROG} [--check]", file=sys.stderr)
        return 2
    try:
        text = render(load_checker())
        if options == ["--check"]:
            current = read_regular(CHANGELOG, "CHANGELOG.md")
            if current != text.encode("utf-8"):
                raise Refused("CHANGELOG.md is not the text generated from release-notes/;"
                              " run python3 -I tools/build-changelog.py and commit the result")
            return 0
        write(text)
        return 0
    except Refused as reason:
        print(f"{PROG}: {reason}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
