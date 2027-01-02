#!/usr/bin/env python3
"""Check each version and checksum on the site against the record.

A page, a page source, a header rule, a redirect or an instruction download can hold a version, a checksum, a zip name
or a download address of its own. The other gates read only some of these files; this check reads them all.

What it reads: every plain file under ``site/`` outside ``assets/baseline/`` whose name does not end ``.zip``,
``.png``, ``.ico`` or ``.webp`` in lower case, and every plain file under ``site-src/`` whatever its name, each in 3
readings: as raw text with each character reference as white space, with its character references decoded
(html.unescape), and with its percent escapes decoded after that. ``{{name}}`` tokens are not read.

What may stand there (recorded): the version and the checksum of ``site-src/release.json``; each address and name in
the tokens that release_tokens of ``tools/build-site.py`` writes for that record; the name and the SHA-256 of each
file directly in ``site/downloads/``; and each ``/downloads/`` source of a ``site/_redirects`` rule of 3 fields whose
target is ``/downloads/`` and the name of such a file. The generator runs in a process of its own with a time limit of
60 seconds (LIMIT), and only the last line of its output is read. If it fails, ends that process early or takes
longer, the check ends with 3, after a failure with the last 300 characters of the error text. It holds no list of
names, so a release needs no edit here.

What it verifies
----------------

1. A run of 64 or more hexadecimal digits is the recorded checksum or, in a file of ``site/downloads/``, the SHA-256
   of a file there.
2. A run is what stands between the separators: white space, ``"``, ``<``, ``>``, a backtick and the ``](`` of a
   Markdown link. Each run that holds ``.zip``, ``.sha256``, ``SHA256SUMS`` or ``/releases/download/``, in any case
   and with or without backslashes, is judged whole, less the signs of ENDS at its 2 ends. It is a recorded address;
   or ``/downloads/`` or ``downloads/`` and then a recorded name; or a recorded name by itself. A recorded name is the
   last part of a recorded address, a name of the tokens, the source of such a rule or, in ``site/_headers``,
   ``site/_redirects``, ``site-src/site.json`` and the files of ``site/downloads/``, a hosted name. So a zip name
   inside 1 run with another address is refused. Not judged: endings by themselves in any case, as in ``.zip.sha256``.
3. A run of 3 or more numbers with dots between them is the recorded version. 2 allowances: such a run inside a run
   that rule 2 judges, and 1.0.12 in the sentence of the instructions that names it as an example (EXAMPLE), and only
   there. The token after ``?v=``, read whole up to white space, ``"``, ``'``, ``<``, ``>``, a backtick or ``&`` and
   less 1 full stop at its end, is the baseline version of ``.baseline/pin.toml`` or exactly 12 hexadecimal digits in
   lower case, the form that ``tools/build-site.py`` writes for a file of the site's own.
4. A ``downloads/`` path, less the dots at its end, names a hosted file or the source of such a rule. Not judged: a
   path whose name a ``<`` ends, as in ``/downloads/cleanlanguage-<version>.zip``.
5. Each file of ``site/downloads/`` whose name ends ``.md`` in any case holds exactly 1 line that starts ``Version:``
   (in any case, after any white space; a carriage return also ends a line), and that line holds only the recorded
   version.

What it refuses though it may be right, since the stricter rule stands where a repair would need a list of special
cases. With exit 1: each run of 3 or more numbers with dots, so also the version of another product (Python 3.12.4), a
date (01.01.2027) and a network address, which are to be written in words; a checksum in upper case; a recorded
address in another case, with ``\\/`` or with a character reference in it, unless each ``/`` and nothing else is so
written; a recorded name or address with other text in its run, as in ``~/Downloads/<name>`` or ``href='<address>'``;
a name that goes on after ``.zip``, as in ``notes.zipper``; any other token after ``?v=``; a ``downloads/`` path under
a name that is not hosted, in any address or folder; a redirect rule of 2 fields as a source. With exit 3: a file that
is not UTF-8, such as ``photo.jpg``; a pin without a line of exactly ``version = "1.2.3"`` before a line feed.

What it does not verify
-----------------------

It catches a stale, mistaken or plainly written value. It does not show that a recorded value is the true one, and it
is no proof against a value that is split on purpose: the text is cut at the separators of rule 2 (white space
includes control characters such as U+0085), and a version or a checksum at each character that is no part of it; each
piece is judged by itself, and what stands in front of a separator is not seen; so a right name passes behind any
address of another host that a separator splits, and a wrong version or checksum passes in pieces. Also not seen, each
a passing case of the test: a version of 2 numbers; a suffix after the recorded version, as in ``<version>-rc.1``; a
file name with none of the 4 marks of rule 2, which is judged by its version alone, as in
``cleanlanguage-<version>.tar.gz``; a path under ``/Downloads/``; a hosted name with none of the 4 marks under
``downloads/`` on another host; a ``{{name}}`` token on a built page; the sentence that names 1.0.12, on any page; any
version in ``site-src/README.md``; any checksum in ``site-src/site-template.sha256``; a redirect to another host whose
address holds none of the 4 marks; a recorded value in the wrong place, such as the plugin name in the header rule of
the skill zip; a redirect source of any name, and that name on a page; a new file in ``site/downloads/``, which
records its own name and digest; 12 digits after ``?v=`` that are not the hash of the file, which is for the generator
and its ``--check``; a generator that prints tokens by itself and then ends its process with 0; and any value in a
file that is not read. A wrong value in the record itself is for checks 7 and 9 of ``tools/check-release-links.py``.

Exit codes:
  0  every value read is recorded; the output says in how many files
  1  1 or more values are not; each is listed, with its reading where only a decoded reading shows it
  2  an argument was given; the check takes none
  3  a file is no plain file, is not UTF-8 or could not be read, the record, the pin or the hosted files among them;
     or the generator failed, ended its process, took longer than LIMIT or gave no token
"""

from __future__ import annotations

import hashlib
import html
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

REPO_ROOT = Path(__file__).resolve().parent.parent
# Each pattern takes linear time on a text of 1 repeated character; tools/test-release-values.py times the check.
HEX = re.compile(r"[0-9A-Fa-f]{64,}")
# A run (rule 2): it ends at white space, ", <, >, a backtick and before ](.
RUN = re.compile(r"(?:(?!\]\()[^\s\"<>`])+")
# The look-behind changes no match; it keeps the search linear on a long run of digits.
VERSION = re.compile(r"(?<![0-9])[0-9]+(?:\.+[0-9]+){2,}")
MARKS = ("/releases/download/", ".zip", ".sha256", "sha256sums")
MARKED = re.compile("|".join(r"\\*".join(map(re.escape, mark)) for mark in MARKS), re.I)
# The signs of a sentence, of Markdown and of a command that are taken off the 2 ends of a run.
ENDS = ".,:;!?'()[]*_$-"
ENDING = re.compile(r"(?:\.?(?:zip|sha256))+", re.I)
PATH = re.compile(r"downloads/([A-Za-z0-9_.-]+)(?![A-Za-z0-9_.<-])")
PIN = re.compile(r"\?v=([^\s\"'<>`&]*)")
OWN = re.compile(r"[0-9a-f]{12}")
REFERENCE = re.compile(r"&[#A-Za-z0-9]{1,32};")
READINGS = ("", " (with its character references decoded)", " (with its percent escapes decoded too)")
TOKEN = re.compile(r"\{\{[a-z_.]+\}\}")
# The sentence of the instructions that names 1.0.12 on purpose, in its 2 spellings.
EXAMPLE = re.compile(r"dates: ([`\"])3 findings\1, \1version 1\.0\.12\1")
HOSTED_PLACES = ("site/_headers", "site/_redirects", "site-src/site.json")
NO_VERSION_RULE, NO_HEX_RULE = ("site-src/README.md",), ("site-src/site-template.sha256",)
UNREAD = (".zip", ".png", ".ico", ".webp")
LIMIT = 60
# What the child runs (%r: the path and the record): it loads the generator from its input and prints the tokens last.
LOADER = """import json, sys, types
path, *record = %r
module = types.ModuleType("build_site"); module.__file__ = path
exec(compile(sys.stdin.buffer.read(), path, "exec", dont_inherit=True), module.__dict__)
print("\\n" + json.dumps([str(value) for value in module.release_tokens(*record).values()]))
"""


def die(message: str) -> None:
    print(f"check-release-values: {message}", file=sys.stderr)
    raise SystemExit(3)


def read(path: Path) -> bytes:
    """The bytes of a plain file. A link, a folder, a FIFO or a file that cannot be read ends the run (exit 3)."""
    try:
        if not stat.S_ISREG(os.lstat(path).st_mode):
            die(f"{path.relative_to(REPO_ROOT)} is not a plain file")
        return path.read_bytes()
    except OSError as error:
        die(f"{path.relative_to(REPO_ROOT)} could not be read: {error}")


def plain_files(path: Path, unread: tuple = ()) -> list[Path]:
    """Each file to read at or below path, less the names that end as unread says. An entry that is neither a folder
    nor a plain file ends the run (exit 3), also one that would not be read, such as a linked image."""
    try:
        mode = os.lstat(path).st_mode
        if stat.S_ISDIR(mode):
            if path == REPO_ROOT / "site" / "assets" / "baseline":
                return []
            return [found for name in sorted(os.listdir(path)) for found in plain_files(path / name, unread)]
    except OSError as error:
        die(f"{path.relative_to(REPO_ROOT)} could not be read: {error}")
    if not stat.S_ISREG(mode):
        die(f"{path.relative_to(REPO_ROOT)} is not a plain file")
    return [] if path.suffix in unread else [path]


def judged(found: re.Match) -> str:
    """The run of rule 2 less the signs at its ends, or nothing where the rule does not judge it."""
    run = found.group().strip(ENDS)
    return run if MARKED.search(run) and not ENDING.fullmatch(run) else ""


def recorded() -> dict:
    """What may stand on the site: the record, what the generator writes for it, and the hosted files."""
    generator = REPO_ROOT / "tools" / "build-site.py"
    try:
        record = json.loads(read(REPO_ROOT / "site-src" / "release.json"))
        version, tag, checksum = (str(record[member]) for member in ("version", "tag", "checksum"))
        pin = re.search(r'^version = "([0-9.]+)"$', read(REPO_ROOT / ".baseline" / "pin.toml").decode("utf-8"), re.M)
        if not pin:
            raise ValueError('.baseline/pin.toml holds no line of the form version = "1.2.3"')
        child = subprocess.run([sys.executable, "-I", "-c", LOADER % [str(generator), version, tag, checksum]],
                               input=read(generator), capture_output=True, timeout=LIMIT)
        last = child.stdout.decode("utf-8").strip().rpartition("\n")[2]
        tokens = json.loads(last) if child.returncode == 0 and last.startswith("[") else []
        if not tokens:
            raise ValueError(f"tools/build-site.py ended with {child.returncode} and gave no token: "
                             + child.stderr.decode("utf-8", "replace")[-300:])
        written = {judged(found) for found in RUN.finditer(" ".join(tokens))} - {""}
        folder = REPO_ROOT / "site" / "downloads"
        hosted = {name: hashlib.sha256(read(folder / name)).hexdigest() for name in sorted(os.listdir(folder))}
        rules = [line.split() for line in read(REPO_ROOT / "site" / "_redirects").decode("utf-8").split("\n")]
    except subprocess.TimeoutExpired:
        die(f"tools/build-site.py took longer than its time limit of {LIMIT} seconds and was ended")
    except Exception as error:
        die(f"the record, the pin, tools/build-site.py or the hosted files could not be read: {error!r}")
    sources = {rule[0][11:] for rule in rules if len(rule) == 3 and rule[0].startswith("/downloads/")
               and rule[1].startswith("/downloads/") and rule[1][11:] in hosted}
    return {"version": version, "checksum": checksum, "pin": pin.group(1), "hosted": hosted,
            "names": {run.rpartition("/")[2] for run in written} | sources, "paths": set(hosted) | sources,
            "addresses": {run for run in written if "/" in run}}


def problems_in(name: str, text: str, known: dict) -> list[str]:
    """Each value in the text of the file name that is not recorded (rules 1 to 5 of the docstring)."""
    problems, shown, hosted_file = [], {}, name.startswith("site/downloads/")

    def judge(found: re.Match) -> str:
        """Rule 2 for 1 run: a problem if it is not recorded, and white space in its place for rule 3."""
        run = judged(found)
        if not run:
            return found.group()
        path = run.removeprefix("/")
        last = path[10:] if path.startswith("downloads/") else run
        if run in known["addresses"]:
            pass
        elif last not in known["names"] and not ((hosted_file or name in HOSTED_PLACES) and last in known["hosted"]):
            inside = max((part for part in sorted(known["names"]) if part in run), key=len, default="")
            problems.append(f"{name}: {run} is no recorded address, downloads/ path or name" + (inside and
                            f"; it holds {inside} and more in 1 run, which only white space, \", <, >, ` or ]( ends"))
        return " "

    lines = [line.strip()[8:].strip() for line in text.splitlines() if line.strip().lower().startswith("version:")]
    if hosted_file and name.lower().endswith(".md") and lines != [known["version"]]:
        problems.append(f"{name}: holds {lines} on its lines that start Version:, not {known['version']} once")
    texts = (REFERENCE.sub(" ", text), html.unescape(text), unquote(html.unescape(text)))
    for form, reading in reversed(dict(reversed(list(zip(texts, READINGS)))).items()):
        form = TOKEN.sub(" ", form)
        problems += [f"{name}: the checksum {digest} is not the recorded one" for digest in HEX.findall(form)
                     if name not in NO_HEX_RULE and digest != known["checksum"]
                     and not (hosted_file and digest in known["hosted"].values())]
        problems += [f"{name}: downloads/{path} names no hosted file and no redirect to one"
                     for path in PATH.findall(form) if path.rstrip(".") not in known["paths"]]
        problems += [f"{name}: {token} after ?v= is neither the baseline version {known['pin']} nor 12 hexadecimal "
                     f"digits in lower case" for token in PIN.findall(form)
                     if token.removesuffix(".") != known["pin"] and not OWN.fullmatch(token.removesuffix("."))]
        rest = RUN.sub(judge, form) if MARKED.search(form) else form
        rest = PIN.sub(" ", EXAMPLE.sub(" ", rest))
        problems += [f"{name}: the version {version} is not the recorded version {known['version']}; write "
                     f"the version of another product, a date or a network address in words"
                     for version in VERSION.findall(rest)
                     if name not in NO_VERSION_RULE and version != known["version"]]
        shown.update({problem: reading for problem in problems if problem not in shown})
    return [problem + reading for problem, reading in shown.items()]


def main() -> int:
    known, problems = recorded(), []
    files = plain_files(REPO_ROOT / "site", UNREAD) + plain_files(REPO_ROOT / "site-src")
    for path in files:
        name = path.relative_to(REPO_ROOT).as_posix()
        try:
            problems += problems_in(name, read(path).decode("utf-8"), known)
        except UnicodeError as error:
            die(f"{name} is not UTF-8: {error}")
    if problems:
        print(f"{len(problems)} values on the site are not recorded in site-src/release.json or hosted in "
              f"site/downloads/:\n" + "\n".join(f"  - {problem}" for problem in problems))
        return 1
    print(f"Each version, checksum, zip name and download address in {len(files)} files under site/ and site-src/ "
          f"is recorded for version {known['version']}.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(f"{sys.argv[0]}: unknown argument {sys.argv[1]!r}; this check takes no argument", file=sys.stderr)
        sys.exit(2)
    sys.exit(main())
