#!/usr/bin/env python3
"""Test tools/check-release-values.py on a copy of the site with 1 value changed.

Each case makes 1 folder anew from a copy of ``site/`` (less the copied
baseline), ``site-src/``, ``.baseline/pin.toml``, ``tools/build-site.py`` and
the check, and changes it. Most cases then load the check of that folder into
this process and call its ``main``; the generator still runs in a process of
its own, and 1 run of it serves every case with the same command and the same
input. The cases of PROGRAM start the check as a program with ``-I``: 1 or more
for each exit and 1 for each kind of file. The wrong values are made from the
record of the tree, so a release changes no case.

What it verifies
----------------

1. The ``Version:`` line of each instruction download: each state of LINES
   fails (exit 1) and names the file.
2. Each wrong value of WRONG fails (exit 1), and the output names the file and
   the value: in a built page, a page source, a comment, a hidden element, a
   closed ``details``, a ``noscript``, ``site/_headers``, ``site/_redirects``,
   ``site/sitemap.xml``, ``site-src/site.json`` and a new file, written
   plainly, with character references, with percent escapes or with 2 dots.
   Also: a file of ``site-src/`` of each of the 4 endings and a file of
   ``site/`` whose name ends ``.PNG`` or is ``.png`` alone; each wrong token
   after ``?v=``; a zip name inside 1 run with another address, with a scheme,
   with ``//``, with backslashes, with neither, after ``?f=``, in capitals
   (in every kind of file), with more after it, or behind a sign that ends no
   run (NO_SEPARATORS) or a ``{{name}}`` token; a version and a checksum that
   such a token splits; in a page source alone, that name behind another host
   and a token, and a version that the version token starts, each in the
   reading that its dot needs (DOTS), that name as a token behind another
   host, and the plugin zip name with the version token and a wrong letter;
   that name with the version token on a built page; a name around braces
   that hold no token; an address with 1 mark alone; endings in capitals; a
   redirect source whose target is not a hosted file under ``/downloads/``;
   and right values that the check refuses by its stricter rule, the recorded
   checksum in upper case and the recorded address in another case, with the
   slashes of JSON or in single quotes among them.
3. Each state of RIGHT passes (exit 0): the unchanged tree, a hosted flat zip,
   an older hosted zip in ``site/_headers``, a token in a page source, the
   plugin zip name written there with the version token, also with its dot
   as a character reference and as a percent escape, a pin with a later
   line of the form, a new zip name and address and an address with an older
   version that the generator of the copy writes, the recorded address and
   the recorded zip
   name with each sign of SIGNS at their ends, with a character reference or
   Markdown around them, in a page, each instruction download,
   ``site-src/site.json``, ``site/_headers`` and ``site/_redirects``, a hosted
   path before a full stop or in a Markdown link, an ending by itself in
   either case, each of the 2 right tokens after ``?v=``, also before a full
   stop and before each sign that ends the token (PIN_ENDS), the recorded zip
   name after a folder or a backslash and white space, a pin whose version
   line no line feed ends, a generator that prints a line on load, and a
   ``json.py`` in the working folder. The output of the unchanged tree says
   how many files were read, and the test counts them.
4. Each miss of MISSES passes (exit 0): cases of each class that the
   docstring of the check gives as not seen. Among them: the zip name behind
   an address of another host that each separator of rule 2 splits
   (SEPARATORS), also white space that a character reference or a percent
   escape writes; the same address with no separator before the name is a row
   of WRONG; a token that is read as nothing inside a recorded name, in a
   page source and in each reading; and a version in full-width digits. The
   docstring of the check holds the words of WORDS, and its
   examples are those of EXAMPLES and no other, each the case beside it with
   the exit that the docstring gives it.
5. The exits: 2 with an empty standard output and 1 line on standard error for
   an argument, and 3 (REFUSED) for a FIFO, a symbolic link, a linked image,
   a linked ``site/downloads``, a linked pin, a linked generator, a file that
   is not UTF-8 (also ``photo.jpg`` and ``x.woff2``), a missing record, a
   record that is no object, a pin in another form, a generator that fails,
   ends its process, ends with 1 after its tokens, gives no token or takes
   longer than the limit and, unless the user is root, a file without read
   permission. The limit case lowers LIMIT in its copy. Its time is taken on a
   run of its own, which no other case stores, and is at most QUICK seconds;
   only a run that takes longer is made again, TRIES runs at most, so a stall
   of the host in 1 run does not fail the case and a check that waits fails
   each run. Its message names the limit and holds no command. The error text of a
   failing generator is shown, its last 300 characters and no more.
6. The removal table (REMOVED): each rule and each allowance is taken out of
   the check once, by 1 exact text that must stand in it once, and the case
   beside it then ends the other way: a wrong value passes without its rule,
   and a right state fails without its allowance. A row whose exit is 3
   either way cannot stand there; test_exits holds those states. Where the
   edited check does not end with 0 on a case that is not the unchanged tree,
   it must end otherwise on the unchanged tree, so that exit is for the case.
7. The time: ``problems_in`` of the check takes, on 1 MB of each text of
   SLOW_INPUTS (1 repeated character or a short repeated text), at most the
   larger of SLOW seconds and TIMES times what 1 run of the check on the
   unchanged copy takes in the same process, so a slow host moves the limit.
8. A refusal names the reading that shows the value, if it is not the raw
   text, and for a run that holds a recorded name what ends a run.
9. A reading that is equal to an earlier reading of the same file is not
   read again: the test counts the readings of 4 texts.

A change is made only where its anchor text stands, and a test lists every
case that did not end as expected before it fails.

What it does not verify
-----------------------

It does not build a page: a value "in a page source" is put into the source
and into the built page by hand. It does not run the release writer; the
states of a release are copies made outside this test. It does not time 1
pattern alone: the limit bounds ``problems_in``, far below what a pattern that
is not linear takes on 1 MB. A generator that reads another file of the tree
would get 1 run for 2 states of that file; ``release_tokens`` reads none.

Exit codes:
  0  every case passes
  1  a case fails
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import types
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CHECK = "tools/check-release-values.py"
COPIED = ("site", "site-src", ".baseline/pin.toml", "tools/build-site.py", CHECK)
TIMEOUT = 60
WRONG_SUM = "ab" * 32
OWN = "0123456789ab"
UPPER = "HTTPS://example.org/"
UPPER_LABEL = "the zip on another host under HTTPS:// in "
DOWNLOADS = sorted(path.name for path in (REPO_ROOT / "site" / "downloads").iterdir() if path.name.endswith(".md"))
# The signs that the check takes off the 2 ends of a run: each has a right case and a row of the table.
SIGNS = ".,:;!?'()[]*_$-"
# The endings under site/ that the check does not read.
ENDINGS = (".zip", ".png", ".ico", ".webp")
# The seconds within which the case of the time limit ends, in how many runs at most, and the label of that case.
QUICK = 5
TRIES = 3
LIMIT_CASE = "a generator that takes 3 seconds, with a limit of 1"
# An address of another host, and each separator of rule 2 with its label: the zip name passes behind that address and
# the separator, and fails without the separator. The row of the table lets the run go on over the separator there.
OTHER = "https://example.org/"
SEPARATORS = (("a space", " "), ("a tab", "\t"), ("a line feed", "\n"), ("a control character", "\x85"),
              ("a double quote", '"'), ("<", "<"), (">", ">"), ("a backtick", "`"), ("the end of a Markdown link", "]("))
# Signs that end no run: the zip name fails behind that address and each of them, and passes if the sign ends a run.
NO_SEPARATORS = ("#", "{", "}", "|", "@")
# A page source, the page source that names the plugin zip with the token that stands for its name, and the last dot
# of a value as each reading shows it: written plainly, as a character reference and as a percent escape.
SOURCE, VERIFY, PLUGIN_TOKEN = "site-src/pages/about.html", "site-src/pages/verify.html", "{{release.plugin_zip_name}}"
DOTS = (("", "."), (" with a character reference for its dot", "&#46;"), (" with a percent escape for its dot", "%2E"))
BY_TOKEN = "cleanlanguage-plugin-{{release.version}}"
INSIDE = "a token that is read as nothing inside the recorded zip name, in a page source and in each reading"
# The character class of a run in the check, and how a pattern writes the separators that it cannot hold as they are.
RUN_CLASS = r'[^\s\"<>`])+'
WRITTEN = {"\t": r"\t", "\n": r"\n", "\x85": r"\x85", '"': r'\"'}
# Each sign that ends the token after ?v=, with its label and as the check writes it in PIN_CLASS.
PIN_CLASS = r"""[^\s\"'<>`&]*"""
PIN_ENDS = (("a space", " ", r"\s"), ("a double quote", '"', r'\"'), ("an apostrophe", "'", "'"), ("<", "<", "<"),
            (">", ">", ">"), ("a backtick", "`", "`"), ("&", "&", "&"))
# The time test: the seconds that 1 text may take on any host, how many times a run on the unchanged copy it may take,
# the size of the text, and each text that fills it.
SLOW = 10
TIMES = 20
SIZE = 1 << 20
SLOW_INPUTS = ("z", "a", "1", ".", "/", ":", "&", "{", "-", " ", "\\", "?", "http://", "1.", "a.", "z.zip", "&a", "?v=",
               "downloads/", "Version:", "{{", "z.zip ", "/ ", "a/ z.zip ", "](", "%", "%2E", "'", "_", "&a;", "/\\ ",
               "{{a}}1.")
# What the copy of the generator gains in the case of a new name: 1 more zip name and 2 more addresses for the record,
# 1 of them with an older version.
NEW_NAME = '''
_tokens_before = release_tokens
def release_tokens(version, tag, checksum):
    name = f"cleanlanguage-skill-{version}.zip"
    return {**_tokens_before(version, tag, checksum), "test.zip_name": name,
            "test.zip_url": f"https://example.org/releases/download/{tag}/{name}",
            "test.old_url": "https://example.org/releases/download/v0.0.1/cleanlanguage-0.0.1.zip"}
'''
# A generator that prints its pattern and tokens by itself and then ends its process with the status that stands for %d.
OWN_PRINT = '''
_tokens_before = release_tokens
def release_tokens(version, tag, checksum):
    print("\\n" + json.dumps([TOKEN.pattern, _tokens_before(version, tag, checksum)]), flush=True)
    os._exit(%d)
'''
# A generator that fails with an error text of more than 300 characters.
LONG_ERROR = "\nsys.stderr.write('first-words ' + 'x' * 400 + ' last-words')\nraise SystemExit(1)\n"


class Facts:
    """The values of the tree that the cases are made from."""

    def __init__(self, tree: Path) -> None:
        record = json.loads((tree / "site-src" / "release.json").read_bytes())
        self.version, self.tag, self.checksum = record["version"], record["tag"], record["checksum"]
        first, second, third = self.version.split(".")
        self.wrong = f"{first}.{second}.{int(third) + 71}"
        install = (tree / "site" / "install" / "index.html").read_bytes().decode("utf-8")
        self.address = re.search(r'https://[^"]+/releases/download/[^"]+\.zip', install).group(0)
        self.zip_name = self.address.rpartition("/")[2]
        self.stem = self.zip_name[:-4]
        self.stale = self.zip_name.replace(self.version, self.wrong)
        self.pin = re.search(r'^version = "([0-9.]+)"$', (tree / ".baseline" / "pin.toml").read_text("utf-8"),
                             re.M).group(1)
        self.downloads = sorted(path.name for path in (tree / "site" / "downloads").iterdir()
                                if path.name.endswith(".md"))
        self.short = self.downloads[0]
        self.short_sum = hashlib.sha256((tree / "site" / "downloads" / self.short).read_bytes()).hexdigest()
        self.short_upper, self.longer_pin = self.short_sum.upper(), self.pin + "5"
        self.checksum_upper, self.joined = self.checksum.upper(), OTHER + self.zip_name


def add(tree: Path, name: str, text: str) -> None:
    """Put text at the end of the file name of the tree, or make the file with it."""
    path = tree / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((path.read_bytes() if path.exists() else b"") + text.encode("utf-8"))


def swap(tree: Path, name: str, old: str, new: str) -> None:
    """Put new in the place of the first old in the file name, which must hold old (the anchor)."""
    text = (tree / name).read_bytes().decode("utf-8")
    if old not in text:
        raise AssertionError(f"{name} does not hold the anchor {old!r}")
    (tree / name).write_bytes(text.replace(old, new, 1).encode("utf-8"))


def old_zip(tree: Path, facts: Facts) -> None:
    """A made-up older hosted zip, named in site/_headers as the writer names a hosted zip."""
    add(tree, "site/downloads/cleanlanguage-0.0.1.zip", "made-up\n")
    add(tree, "site/_headers", '\n/downloads/cleanlanguage-0.0.1.zip\n  Content-Disposition: attachment; '
                               'filename="cleanlanguage-0.0.1.zip"\n')


def flat_zip(tree: Path, facts: Facts) -> None:
    name = f"cleanlanguage-flat-{facts.version}.zip"
    add(tree, f"site/downloads/{name}", "made-up\n")
    add(tree, f"site/downloads/{name}.sha256", f"{hashlib.sha256(b'made-up' + bytes([10])).hexdigest()}  {name}\n")
    add(tree, "site/_headers", f"\n/downloads/{name}\n  Content-Type: application/zip\n\n/downloads/{name}.sha256\n"
                               f"  Content-Type: text/plain; charset=utf-8\n")
    swap(tree, "site-src/site.json", '"downloads/', f'"downloads/{name}", "downloads/{name}.sha256", "downloads/')


def new_name(tree: Path, facts: Facts) -> None:
    add(tree, "tools/build-site.py", NEW_NAME)
    new_name_on_a_page(tree, facts)


def new_name_on_a_page(tree: Path, facts: Facts) -> None:
    name = f"cleanlanguage-skill-{facts.version}.zip"
    add(tree, "site/index.html", f'<a href="https://example.org/releases/download/{facts.tag}/{name}">{name}</a>\n')


def old_address(tree: Path, facts: Facts) -> None:
    add(tree, "tools/build-site.py", NEW_NAME)
    add(tree, "site/index.html", '<a href="https://example.org/releases/download/v0.0.1/cleanlanguage-0.0.1.zip">old</a>\n')


def wrong_places(tree: Path, facts: Facts) -> None:
    """2 made-up hosted zips, each with a value of the other: in a header rule, a redirect, a list of sums and an
    instruction download."""
    first, second = "cleanlanguage-0.0.1.zip", "cleanlanguage-plugin-0.0.1.zip"
    add(tree, f"site/downloads/{first}", "made-up 1\n")
    add(tree, f"site/downloads/{second}", "made-up 2\n")
    digest = hashlib.sha256(b"made-up 1" + bytes([10])).hexdigest()
    add(tree, "site/_headers", f'\n/downloads/{first}\n  Content-Disposition: attachment; filename="{second}"\n')
    add(tree, "site/_redirects", f"/download/first /downloads/{second} 302\n")
    add(tree, "site/downloads/SUMS.txt", f"{digest}  {second}\n")
    add(tree, f"site/downloads/{facts.short}", f"\n{digest}  {second}\n")


def text_files(tree: Path, facts: Facts) -> None:
    """Each file under site/ of the 4 endings that are not read becomes text, the digests in site/downloads/ follow,
    and 1 new file of each ending holds a wrong version. The check then passes only because it leaves them unread."""
    folder = tree / "site" / "downloads"
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in folder.glob("*.zip")}
    for path in sorted((tree / "site").rglob("*")):
        if path.is_file() and path.suffix in ENDINGS:
            path.write_bytes(b"made-up" + bytes([10]))
    for path in sorted(folder.iterdir()):
        if path.suffix != ".zip":
            text = path.read_bytes().decode("utf-8")
            for zip_path, digest in before.items():
                text = text.replace(digest, hashlib.sha256(zip_path.read_bytes()).hexdigest())
            path.write_bytes(text.encode("utf-8"))
    for name in ("site/old.zip", "site/images/note.png", "site/x.ico", "site/images/icons/new.webp"):
        add(tree, name, f"{facts.wrong}\n")


def upper_in(name: str) -> tuple:
    """A row of WRONG: the zip on another host under HTTPS:// at the end of the file name."""
    return (UPPER_LABEL + name, lambda t, f: add(t, name, f"\n{UPPER}{f.zip_name}\n"), name, UPPER)


def run_class_joined(sign: str) -> str:
    """RUN_CLASS with sign no separator where it stands behind OTHER. Elsewhere it ends a run still, so the unchanged
    tree passes with that class and the exit of the case is for the case."""
    return RUN_CLASS.replace(")+", "|(?<=" + re.escape(OTHER[6:]) + ")" + WRITTEN.get(sign, sign) + ")+")


def pin_last(tree: Path, facts: Facts) -> None:
    """The version line of the pin becomes its last line, with no line feed after it."""
    line = f'version = "{facts.pin}"'
    swap(tree, ".baseline/pin.toml", line + "\n", "")
    add(tree, ".baseline/pin.toml", line)


def on_home(text) -> object:
    """A change that puts a paragraph with text (made from the facts) at the end of the home page."""
    return lambda t, f: add(t, "site/index.html", f"<p>{text(f)}</p>\n")


def in_source(text) -> object:
    """A change that puts a paragraph with text (made from the facts) at the end of the page source SOURCE alone."""
    return lambda t, f: add(t, SOURCE, f"<p>{text(f)}</p>\n")


def generator(text: str, limit: str = "") -> object:
    """A change that puts text at the end of the generator of the copy and, if limit is given, that number in the
    place of the time limit of the check of the copy."""
    def change(tree: Path, facts: Facts) -> None:
        add(tree, "tools/build-site.py", text)
        if limit:
            swap(tree, CHECK, "LIMIT = 60\n", f"LIMIT = {limit}\n")
    return change


def linked(name: str):
    """A change that moves the file name away and puts a symbolic link to it in its place."""
    def change(tree: Path, facts: Facts) -> None:
        (tree / name).rename(tree / (name + ".kept"))
        os.symlink(tree / (name + ".kept"), tree / name)
    return change


def both(name: str, text) -> object:
    """A change that puts text into the page source name and into the page built from it."""
    def change(tree: Path, facts: Facts) -> None:
        add(tree, f"site-src/pages/{name}.html", text(facts))
        add(tree, f"site/{name}/index.html", text(facts))
    return change


def line_change(name: str, new) -> object:
    """A change that puts what new makes in the place of the Version: line of the instruction download name."""
    def change(tree: Path, facts: Facts) -> None:
        line = f"Version: {facts.version}"
        swap(tree, f"site/downloads/{name}", line, new(line, facts))
    return change


# Each wrong state of the Version: line: a label and what stands in the place of the line.
LINES = (
    ("another version", lambda line, f: f"Version: {f.wrong}"),
    ("the line twice", lambda line, f: f"{line}\n{line}"),
    ("a second line, indented", lambda line, f: f"{line}\n  {line}"),
    ("a second line in capitals", lambda line, f: f"{line}\n{line.upper()}"),
    ("the line absent", lambda line, f: "Edition: none"),
    ("a second line after a carriage return", lambda line, f: f"{line}\nEdition: 1\r{line}"),
    ("other text after the version", lambda line, f: f"{line} final"),
)

# Each wrong value: a label, the change, and the file and the value that the output must name.
WRONG = (
    ("a stale zip name in the built install page",
     lambda t, f: swap(t, "site/install/index.html", f.zip_name, f.stale), "site/install/index.html", "stale"),
    ("a checksum sentence in a page source and its page",
     both("about", lambda f: f"<p>The checksum of version {f.version} is {WRONG_SUM}.</p>\n"),
     "site-src/pages/about.html", WRONG_SUM),
    ("a checksum in a comment of a page source and its page",
     both("patterns", lambda f: f"<!-- {WRONG_SUM} -->\n"), "site/patterns/index.html", WRONG_SUM),
    ("the zip on another host in a link",
     both("license", lambda f: f'<a href="https://example.org/{f.zip_name}">zip</a>\n'),
     "site/license/index.html", "https://example.org/"),
    ("a version in a hidden paragraph",
     both("checklist", lambda f: f"<p hidden>version {f.wrong}</p>\n"), "site/checklist/index.html", "wrong"),
    ("a checksum header in a new rule of site/_headers",
     lambda t, f: add(t, "site/_headers", f"\n/verify/\n  X-Checksum-Sha256: {WRONG_SUM}\n"),
     "site/_headers", WRONG_SUM),
    ("a redirect to the zip on another host",
     lambda t, f: add(t, "site/_redirects", f"/download/other https://example.org/{f.zip_name} 302\n"),
     "site/_redirects", "https://example.org/"),
    ("a stale zip name in site/sitemap.xml",
     lambda t, f: add(t, "site/sitemap.xml", f"<!-- {f.stale} -->\n"), "site/sitemap.xml", "stale"),
    ("a new file in site/downloads with a checksum of its own",
     lambda t, f: add(t, "site/downloads/CHECKSUMS.txt", f"{WRONG_SUM}  {f.zip_name}\n"),
     "site/downloads/CHECKSUMS.txt", WRONG_SUM),
    ("that file, listed in static_files",
     lambda t, f: (add(t, "site/downloads/CHECKSUMS.txt", f"{WRONG_SUM}  {f.zip_name}\n"),
                   swap(t, "site-src/site.json", '"downloads/', '"downloads/CHECKSUMS.txt", "downloads/')),
     "site/downloads/CHECKSUMS.txt", WRONG_SUM),
    ("a version in a description of site-src/site.json",
     lambda t, f: swap(t, "site-src/site.json", '"description": "', f'"description": "Version {f.wrong}. '),
     "site-src/site.json", "wrong"),
    ("a version written with character references",
     on_home(lambda f: f.wrong.replace(".", "&#46;")), "site/index.html", "wrong"),
    ("a version written with percent escapes", on_home(lambda f: f.wrong.replace(".", "%2E")), "site/index.html", "wrong"),
    ("a version in a span that only a screen reader reads",
     lambda t, f: add(t, "site/index.html", f'<span class="vh">{f.wrong}</span>\n'), "site/index.html", "wrong"),
    ("a version in the page built from the skill references",
     lambda t, f: add(t, "site/examples/index.html", f"<p>Since {f.wrong}.</p>\n"), "site/examples/index.html", "wrong"),
    ("a version in a closed details element",
     lambda t, f: add(t, "site/index.html", f"<details><summary>More</summary><p>{f.wrong}</p></details>\n"),
     "site/index.html", "wrong"),
    ("a checksum in a noscript element",
     lambda t, f: add(t, "site/index.html", f"<noscript>{WRONG_SUM}</noscript>\n"), "site/index.html", WRONG_SUM),
    ("a version with 2 dots in 1 place", on_home(lambda f: f.version.replace(".", "..", 1)), "site/index.html", ".."),
    ("a version of 4 numbers", on_home(lambda f: f"{f.version}.1"), "site/index.html", "version"),
    ("the recorded checksum with 1 more digit", on_home(lambda f: f"{f.checksum}0"), "site/index.html", "checksum"),
    ("a wrong checksum in upper case", on_home(lambda f: WRONG_SUM.upper()), "site/index.html", WRONG_SUM.upper()),
    ("an older hosted zip named on a page",
     lambda t, f: (old_zip(t, f), add(t, "site/index.html", "<p>cleanlanguage-0.0.1.zip</p>\n")),
     "site/index.html", "cleanlanguage-0.0.1.zip"),
    ("the digest of a hosted file on a page", on_home(lambda f: f.short_sum), "site/index.html", "short_sum"),
    ("a /downloads/ path that names no hosted file",
     lambda t, f: add(t, "site/index.html", '<a href="/downloads/cleanlanguage-old.md">old</a>\n'),
     "site/index.html", "downloads/cleanlanguage-old.md"),
    ("1.0.12 outside its sentence", on_home(lambda f: "version 1.0.12"), "site/index.html", "1.0.12"),
    ("the baseline version outside a ?v= token", on_home(lambda f: f.pin), "site/index.html", "pin"),
    ("a new zip name that the generator does not write", new_name_on_a_page, "site/index.html", "cleanlanguage-skill-"),
    ("a version in a page source alone",
     lambda t, f: add(t, "site-src/pages/about.html", f"<p>{f.wrong}</p>\n"), "site-src/pages/about.html", "wrong"),
    # Every file under site-src/ is read, whatever its ending.
    *((f"a version in a file of site-src/ whose name ends {ending}",
       lambda t, f, ending=ending: add(t, f"site-src/pages/note{ending}", f"{f.wrong}\n"),
       f"site-src/pages/note{ending}", "wrong") for ending in ENDINGS),
    # The token after ?v= is read whole: the baseline version or exactly 12 hexadecimal digits in lower case.
    ("the baseline version with 1 more digit after ?v= in the home page",
     lambda t, f: add(t, "site/index.html", f'<link rel="stylesheet" href="/x.css?v={f.longer_pin}">\n'),
     "site/index.html", "longer_pin"),
    ("the baseline version with 1 more digit after ?v= in site/robots.txt",
     lambda t, f: add(t, "site/robots.txt", f"# /x.css?v={f.longer_pin}\n"), "site/robots.txt", "longer_pin"),
    ("the baseline version with 1 more digit after ?v= in a new file",
     lambda t, f: add(t, "site/new.txt", f"/x.css?v={f.longer_pin}\n"), "site/new.txt", "longer_pin"),
    ("another version after ?v=",
     lambda t, f: add(t, "site/index.html", f'<link rel="stylesheet" href="/x.css?v={f.wrong}">\n'),
     "site/index.html", "wrong"),
    ("the baseline version with a letter after it", on_home(lambda f: f"/x.css?v={f.pin}a"), "site/index.html", "a after ?v="),
    ("the baseline version with a percent escape after it",
     on_home(lambda f: f"/x.css?v={f.pin}%35"), "site/index.html", "%35 after ?v="),
    ("the baseline version with + and a digit after it",
     on_home(lambda f: f"/x.css?v={f.pin}+5"), "site/index.html", "+5 after ?v="),
    ("the baseline version with ~ and a digit after it",
     on_home(lambda f: f"/x.css?v={f.pin}~5"), "site/index.html", "~5 after ?v="),
    ("the baseline version with 2 full stops after it",
     on_home(lambda f: f"/x.css?v={f.pin}.."), "site/index.html", ".. after ?v="),
    ("11 hexadecimal digits after ?v=", on_home(lambda f: f"/x.css?v={OWN[:11]}"), "site/index.html", OWN[:11] + " after"),
    ("13 hexadecimal digits after ?v=", on_home(lambda f: f"/x.css?v={OWN}c"), "site/index.html", OWN + "c after"),
    ("12 hexadecimal digits with a capital letter after ?v=",
     on_home(lambda f: f"/x.css?v={OWN[:11]}B"), "site/index.html", OWN[:11] + "B after"),
    ("the token of another site after ?v=", on_home(lambda f: "watch?v=abc123"), "site/index.html", "abc123 after ?v="),
    # A zip under any address that is not recorded, whatever its form: the run is judged whole.
    ("the zip on another host after an apostrophe",
     lambda t, f: add(t, "site/index.html", f'<a href="https://example.org/it\'s/{f.zip_name}">zip</a>\n'),
     "site/index.html", "https://example.org/it's/"),
    ("the zip on another host after a backslash",
     lambda t, f: add(t, "site/index.html", f'<a href="https://example.org/a\\{f.zip_name}">zip</a>\n'),
     "site/index.html", "https://example.org/a\\"),
    ("the zip on another host with no scheme",
     lambda t, f: add(t, "site/index.html", f'<a href="//example.org/{f.zip_name}">zip</a>\n'),
     "site/index.html", ": //example.org/"),
    ("the zip on another host with no scheme under downloads/",
     lambda t, f: add(t, "site/index.html", f'<a href="//example.org/downloads/{f.zip_name}">zip</a>\n'),
     "site/index.html", ": //example.org/downloads/"),
    ("the zip on another host with no scheme after ?f=",
     lambda t, f: add(t, "site/index.html", f'<a href="//example.org/get?f={f.zip_name}">zip</a>\n'),
     "site/index.html", ": //example.org/get?f="),
    ("the recorded address after another host with no scheme",
     lambda t, f: add(t, "site/index.html", f'<a href="//example.org/{f.address}">zip</a>\n'),
     "site/index.html", ": //example.org/https://"),
    ("the zip on a host that is named downloads",
     lambda t, f: add(t, "site/index.html", f'<a href="//downloads/{f.zip_name}">zip</a>\n'),
     "site/index.html", ": //downloads/"),
    ("the zip on another host with backslashes",
     lambda t, f: add(t, "site/index.html", f'<a href="\\\\example.org\\{f.zip_name}">zip</a>\n'),
     "site/index.html", ": \\\\example.org\\"),
    ("the zip on another host with no scheme and no // after ?f=",
     on_home(lambda f: f"example.org/x?f={f.zip_name}"), "site/index.html", ": example.org/x?f="),
    ("the zip on another host with a percent escape for its dot",
     lambda t, f: add(t, "site/index.html", f'<a href="https://example.org/{f.stem}%2Ezip">zip</a>\n'),
     "site/index.html", ": https://example.org/cleanlanguage-"),
    ("the zip on another host with a percent escape and a character reference",
     lambda t, f: add(t, "site/index.html", f'<a href="https://example.org/x%20{f.stem}&#46;zip">zip</a>\n'),
     "site/index.html", ": https://example.org/x%20"),
    ("the recorded address with a letter with an accent after it",
     on_home(lambda f: f"{f.address}\u00e9"), "site/index.html", ".zip\u00e9 is no recorded"),
    ("the recorded address with &x; and another path after it",
     on_home(lambda f: f"{f.address}&x;/../../v0/other.tgz"), "site/index.html", ".zip&x;/../../v0/other.tgz"),
    ("the zip name after a sign that is not taken off", on_home(lambda f: f"f={f.zip_name}"), "site/index.html", ": f="),
    ("the zip in a folder of the reader",
     on_home(lambda f: f"unzip ~/Downloads/{f.zip_name}"), "site/index.html", ": ~/Downloads/"),
    ("the zip on another host with no separator before the name",
     on_home(lambda f: f"{OTHER}{f.zip_name}"), "site/index.html", f": {OTHER}"),
    # No other sign ends a run than the separators of rule 2.
    *((f"the zip on another host with {sign} before the name",
       on_home(lambda f, sign=sign: f"{OTHER}{sign}{f.zip_name}"), "site/index.html", f": {OTHER}{sign}")
      for sign in NO_SEPARATORS),
    # A token that is read as nothing leaves nothing in its place, so it splits no run, no version and no checksum.
    ("the zip on another host with a token before the name",
     on_home(lambda f: f"{OTHER}{{{{a}}}}{f.zip_name}"), "site/index.html", "joined"),
    ("a version that a token splits", on_home(lambda f: f.wrong.replace(".", ".{{a}}", 1)), "site/index.html", "wrong"),
    ("a checksum that a token splits",
     on_home(lambda f: WRONG_SUM[:32] + "{{a}}" + WRONG_SUM[32:]), "site/index.html", WRONG_SUM),
    # The same in a page source alone and in each reading, and a release token there, which is read as its value.
    *((f"the zip name behind another host and a token in a page source{how}",
       in_source(lambda f, dot=dot: f"{OTHER}{{{{a}}}}{f.stem}{dot}zip"), SOURCE, "joined") for how, dot in DOTS),
    ("the zip name as a token behind another host in a page source",
     in_source(lambda f: OTHER + "{{release.zip_name}}"), SOURCE, "joined"),
    *((f"a version of 4 numbers that the version token starts in a page source{how}",
       in_source(lambda f, dot=dot: "{{release.version}}" + dot + "7"), SOURCE, "version {version}.7 ")
      for how, dot in DOTS),
    ("the plugin zip name with the version token and a wrong letter in a page source",
     lambda t, f: swap(t, VERIFY, PLUGIN_TOKEN, BY_TOKEN.replace("n-", "m-") + ".zip"),
     VERIFY, "cleanlanguage-plugim-{version}.zip"),
    # On a built page the generator has left no token, so a release token is read there as each other token is.
    ("the plugin zip name with the version token on a built page",
     on_home(lambda f: BY_TOKEN + ".zip"), "site/index.html", ": cleanlanguage-plugin-.zip"),
    ("the recorded zip name around braces that hold no token",
     in_source(lambda f: f.zip_name.replace("-", "-{{A}}", 1)), SOURCE, "-{{A}}"),
    ("the zip on another host under ftp://",
     lambda t, f: add(t, "site/index.html", f'<a href="ftp://example.org/{f.zip_name}">zip</a>\n'),
     "site/index.html", "ftp://example.org/"),
    ("the zip on another host with the slashes of JSON",
     lambda t, f: add(t, "site/index.html", '<script type="application/json">{"u": "https:\\/\\/example.org\\/'
                                            + f.zip_name + '"}</script>\n'),
     "site/index.html", "https:\\/\\/example.org"),
    ("the zip on another host after a tab and a /",
     lambda t, f: add(t, "site/index.html", f'<a href="https://example.org/a\t/{f.zip_name}">zip</a>\n'),
     "site/index.html", ": /cleanlanguage-"),
    *(upper_in(name) for name in ("site/index.html", "site-src/pages/about.html", "site/_headers", "site/_redirects",
                                  "site/sitemap.xml", "site/robots.txt", "site/new.txt")),
    *(upper_in(f"site/downloads/{name}") for name in DOWNLOADS),
    (UPPER_LABEL + "site-src/site.json",
     lambda t, f: swap(t, "site-src/site.json", '"description": "', f'"description": "{UPPER}{f.zip_name} '),
     "site-src/site.json", UPPER),
    (UPPER_LABEL + "site-src/release.json",
     lambda t, f: swap(t, "site-src/release.json", "{", '{"note": "' + UPPER + f.zip_name + '", '),
     "site-src/release.json", UPPER),
    ("an address with /releases/download/ alone",
     lambda t, f: add(t, "site/index.html", '<a href="https://example.org/releases/download/v9/notes.txt">n</a>\n'),
     "site/index.html", "https://example.org/releases/download/v9/notes.txt"),
    ("an address with /releases/download/ alone and the slashes of JSON",
     on_home(lambda f: "https:\\/\\/example.org\\/releases\\/download\\/v9\\/notes.txt"),
     "site/index.html", "https:\\/\\/example.org\\/releases\\/download\\/v9\\/notes.txt"),
    ("an address with .sha256 alone",
     lambda t, f: add(t, "site/index.html", '<a href="https://example.org/sums.sha256">n</a>\n'),
     "site/index.html", "https://example.org/sums.sha256"),
    ("an address with SHA256SUMS alone",
     lambda t, f: add(t, "site/index.html", '<a href="https://example.org/SHA256SUMS">n</a>\n'),
     "site/index.html", "https://example.org/SHA256SUMS"),
    ("an address with sha256sums in lower case alone",
     lambda t, f: add(t, "site/index.html", '<a href="https://example.org/sha256sums">n</a>\n'),
     "site/index.html", "https://example.org/sha256sums"),
    ("a .sha256 name that is not recorded", on_home(lambda f: "other.sha256"), "site/index.html", ": other.sha256"),
    # Endings in any case, a link without the slash, and each .md file of site/downloads/.
    ("a zip name that ends .ZIP", on_home(lambda f: "cleanlanguage-old.ZIP"), "site/index.html", "cleanlanguage-old.ZIP"),
    ("a link to downloads/ without the slash",
     lambda t, f: add(t, "site/index.html", '<a href="downloads/cleanlanguage-old.md">old</a>\n'),
     "site/index.html", "downloads/cleanlanguage-old.md"),
    ("a new .MD file in site/downloads/ without its Version: line",
     lambda t, f: add(t, "site/downloads/instructions-4k.MD", "# Rules\n"), "site/downloads/instructions-4k.MD", "holds"),
    ("a new .md file in site/downloads/ without its Version: line",
     lambda t, f: add(t, "site/downloads/extra.md", "# Rules\n"), "site/downloads/extra.md", "holds"),
    # Right values that the stricter rule refuses, as the docstring of the check names them.
    ("the version of another product", on_home(lambda f: "Python 3.12.4"), "site/index.html", "3.12.4"),
    ("a date with dots", on_home(lambda f: "01.01.2027"), "site/index.html", "01.01.2027"),
    ("a network address, and what the message says to do",
     on_home(lambda f: "192.168.0.1"), "site/index.html", "192.168.0.1 is not the recorded "
     "version {version}; write the version of another product, a date or a network address in words"),
    ("the recorded checksum in upper case", on_home(lambda f: f.checksum_upper), "site/index.html", "checksum_upper"),
    ("the recorded address with its scheme in capitals",
     on_home(lambda f: f.address.replace("https://", "HTTPS://")), "site/index.html", ": HTTPS://"),
    ("the recorded address with the slashes of JSON",
     on_home(lambda f: f.address.replace("/", "\\/")), "site/index.html", ": https:\\/\\/"),
    ("the recorded address in single quotes",
     lambda t, f: add(t, "site/index.html", f"<a href='{f.address}'>zip</a>\n"), "site/index.html", ": href='https://"),
    ("SVG path data of 4 numbers with dots",
     lambda t, f: add(t, "site/index.html", '<path d="M0 0l1.5.5.5"/>\n'), "site/index.html", "1.5.5.5"),
    ("a file name with none of the 4 marks and another version",
     on_home(lambda f: f"cleanlanguage-{f.wrong}.tar.gz"), "site/index.html", "wrong"),
    ("a version in a file of site/ whose name ends .PNG",
     lambda t, f: add(t, "site/images/note.PNG", f"{f.wrong}\n"), "site/images/note.PNG", "wrong"),
    ("a version in a file of site/ whose whole name is .png",
     lambda t, f: add(t, "site/images/.png", f"{f.wrong}\n"), "site/images/.png", "wrong"),
    # The raw reading has white space where &lt; stands, so the name of this path ends there and is judged.
    ("a downloads/ path whose name &lt; ends", on_home(lambda f: "/downloads/cleanlanguage-&lt;version&gt;.zip"),
     "site/index.html", "downloads/cleanlanguage- names no hosted file"),
    ("a downloads/ path of another host under a name that is not hosted",
     lambda t, f: add(t, "site/index.html", f'<a href="{OTHER}downloads/setup.exe">other</a>\n'),
     "site/index.html", "downloads/setup.exe"),
    ("a downloads/ path in a folder of the reader under a name that is not hosted",
     on_home(lambda f: "Open ~/downloads/notes.txt now."), "site/index.html", "downloads/notes.txt"),
    ("the digest of a hosted file in upper case in site/downloads/",
     lambda t, f: add(t, "site/downloads/SUMS.txt", f"{f.short_upper}  {f.short}\n"),
     "site/downloads/SUMS.txt", "short_upper"),
    ("a name that goes on after .zip", on_home(lambda f: "notes.zipper"), "site/index.html", "notes.zipper"),
    ("the recorded zip name with more after it", on_home(lambda f: f"{f.zip_name}-old"), "site/index.html", ".zip-old"),
    ("a redirect rule of 2 fields, and its source on a page",
     lambda t, f: (add(t, "site/_redirects", f"/downloads/cleanlanguage-9.9.7.zip /downloads/{f.short}\n"),
                   add(t, "site/index.html", "<p>cleanlanguage-9.9.7.zip</p>\n")),
     "site/index.html", "cleanlanguage-9.9.7.zip"),
    ("a redirect to a file that is not hosted, and its source on a page",
     lambda t, f: (add(t, "site/_redirects", "/downloads/cleanlanguage-9.9.8.zip /downloads/none.md 302\n"),
                   add(t, "site/index.html", "<p>cleanlanguage-9.9.8.zip</p>\n")),
     "site/index.html", "cleanlanguage-9.9.8.zip"),
    ("a redirect whose target is under another folder, and its source on a page",
     lambda t, f: (add(t, "site/_redirects", f"/downloads/cleanlanguage-9.9.6.zip /download2/{f.short} 302\n"),
                   add(t, "site/index.html", "<p>cleanlanguage-9.9.6.zip</p>\n")),
     "site/index.html", "cleanlanguage-9.9.6.zip"),
    ("a redirect to the source of another redirect",
     lambda t, f: add(t, "site/_redirects", f"/downloads/cleanlanguage-9.9.4.zip /downloads/{f.short} 302\n"
                                            "/downloads/cleanlanguage-9.9.5.zip /downloads/cleanlanguage-9.9.4.zip 302\n"),
     "site/_redirects", "downloads/cleanlanguage-9.9.5.zip"),
    ("a redirect whose source is not under /downloads/, and a path of its name on a page",
     lambda t, f: (add(t, "site/_redirects", f"/elsewhere/cleanlanguage-old.md /downloads/{f.short} 302\n"),
                   add(t, "site/index.html", '<a href="/downloads/cleanlanguage-old.md">old</a>\n')),
     "site/index.html", "downloads/cleanlanguage-old.md"),
    ("a version written with character references in a page source alone",
     lambda t, f: add(t, "site-src/pages/about.html", f"<p>{f.wrong.replace('.', '&#46;')}</p>\n"),
     "site-src/pages/about.html", "wrong"),
)

# Each right state: a label and the change.
RIGHT = (
    ("the unchanged tree", lambda t, f: None),
    ("a hosted flat zip with its sidecar, header rules and static_files entries", flat_zip),
    ("an older hosted zip named in site/_headers", old_zip),
    ("a token of a page source that ends .zip",
     lambda t, f: add(t, "site-src/pages/about.html", "<p>{{release.zip}}</p>\n")),
    ("the plugin zip name written with the version token in a page source",
     lambda t, f: swap(t, VERIFY, PLUGIN_TOKEN, BY_TOKEN + ".zip")),
    ("that name in a page source with a character reference and with a percent escape for its dot",
     in_source(lambda f: " and ".join(BY_TOKEN + dot + "zip" for _, dot in DOTS[1:]))),
    ("a pin with a later line of the form and another version",
     lambda t, f: add(t, ".baseline/pin.toml", '\nversion = "9.9.9"\n')),
    ("a new zip name and address that the generator of the copy writes", new_name),
    ("an address with an older version that the generator of the copy writes", old_address),
    ("the recorded address with punctuation or a character reference after it",
     lambda t, f: add(t, "site/index.html", f"<p>&quot;{f.address}&quot; &#x27;{f.address}&#x27; {f.address}&gt; "
                                            f"{f.address}! ({f.address}), '{f.address}' {f.address}. {f.address}?</p>\n")),
    ("the recorded address in Markdown in each instruction download",
     lambda t, f: [add(t, f"site/downloads/{name}", f"\nGet `{f.address}` or [the zip]({f.address}) or "
                                                    f"<{f.address}>! Or _{f.address}_.\n") for name in f.downloads]),
    ("the recorded address in site-src/site.json, site/_headers and site/_redirects",
     lambda t, f: (swap(t, "site-src/site.json", '"description": "', f'"description": "{f.address}. '),
                   add(t, "site/_headers", f"\n/verify/\n  Link: <{f.address}>; rel=preload\n"),
                   add(t, "site/_redirects", f"/download/zip {f.address} 302\n"))),
    ("a hosted path before a full stop", on_home(lambda f: f"Get /downloads/{f.short}. Then read it.")),
    ("the recorded zip name before a full stop and after a hyphen",
     on_home(lambda f: f"Open {f.zip_name}. It is -{f.zip_name}-.")),
    *((f"the recorded address and zip name with {sign} at their ends",
       on_home(lambda f, sign=sign: f"{sign}{f.address}{sign} and {sign}{f.zip_name}{sign}")) for sign in SIGNS),
    ("an ending by itself", on_home(lambda f: "A <code>.zip</code> and its <code>.zip.sha256</code> sidecar.")),
    ("an ending by itself in capitals", on_home(lambda f: "A <code>.ZIP</code> and its <code>.ZIP.SHA256</code>.")),
    ("the recorded zip name after a folder and a space, as in a command",
     on_home(lambda f: f"unzip -d ~/.claude/skills/ {f.zip_name}")),
    ("the recorded zip name after a backslash and a line feed", on_home(lambda f: f"unzip \\\n  {f.zip_name}")),
    ("a hosted path as the target of a Markdown link", on_home(lambda f: f"[the rules](/downloads/{f.short})")),
    ("a pin whose version line is its last, with no line feed", pin_last),
    ("an older hosted zip as the target of a redirect",
     lambda t, f: (old_zip(t, f), add(t, "site/_redirects", "/download/old /downloads/cleanlanguage-0.0.1.zip 302\n"))),
    ("12 hexadecimal digits after ?v= before a full stop", on_home(lambda f: f"See /assets/site.css?v={OWN}. Then go on.")),
    *((f"the baseline version after ?v= before {label}", on_home(lambda f, sign=sign: f"/x.css?v={f.pin}{sign}5"))
      for label, sign, _ in PIN_ENDS),
    ("a generator that prints a line when it is loaded", generator("\nprint('loaded')\n")),
    ("the baseline version after ?v=", on_home(lambda f: f"/x.css?v={f.pin}")),
    ("the baseline version after ?v= before a full stop", on_home(lambda f: f"See /x.css?v={f.pin}. Then go on.")),
    ("12 hexadecimal digits in lower case after ?v=",
     lambda t, f: add(t, "site/index.html", f'<link rel="stylesheet" href="/assets/site.css?v={OWN}">\n')),
    ("a json.py in the working folder", lambda t, f: add(t, "json.py", "raise SystemExit(7)\n")),
)

# Cases of each class that the docstring of the check gives as not seen: a label and the change. Each passes.
MISSES = (
    ("a version that a tag splits",
     on_home(lambda f: f"{f.wrong.rpartition('.')[0]}.<b>{f.wrong.rpartition('.')[2]}</b>")),
    ("a version that a control character splits",
     on_home(lambda f: f"{f.wrong.rpartition('.')[0]}.\x85{f.wrong.rpartition('.')[2]}")),
    ("a checksum in groups of 8", on_home(lambda f: " ".join([WRONG_SUM[:8]] * 8))),
    ("a version of 2 numbers", on_home(lambda f: f"version {f.wrong.rpartition('.')[0]}")),
    ("a /downloads/ path whose name a < ends", on_home(lambda f: "/downloads/cleanlanguage-<b>old</b>.md")),
    ("a version in site-src/README.md", lambda t, f: add(t, "site-src/README.md", f"\nVersion {f.wrong}.\n")),
    ("a checksum in site-src/site-template.sha256",
     lambda t, f: add(t, "site-src/site-template.sha256", f"{WRONG_SUM}  other\n")),
    ("a redirect to another host with none of the 4 marks",
     lambda t, f: add(t, "site/_redirects", "/download/other https://example.org/get 302\n")),
    ("a hosted file with none of the 4 marks under downloads/ on another host",
     lambda t, f: add(t, "site/index.html", f'<a href="https://example.org/downloads/{f.short}">other</a>\n')),
    ("a new zip in site/downloads, named in site/_headers",
     lambda t, f: (add(t, "site/downloads/extra.zip", "made-up\n"),
                   add(t, "site/_headers", "\n/downloads/extra.zip\n  X-Robots-Tag: noindex\n"))),
    ("a value in a new file under site/assets/baseline/",
     lambda t, f: add(t, "site/assets/baseline/note.css", f"/* {f.wrong} {WRONG_SUM} */\n")),
    ("a value in a file whose name ends .png",
     lambda t, f: add(t, "site/images/note.png", f"{f.wrong} {WRONG_SUM}\n")),
    ("a value in a picture whose name ends .webp",
     lambda t, f: add(t, "site/images/icons/new.webp", f"{f.wrong} {WRONG_SUM}\n")),
    ("a version in a file of each of the 4 endings, in a tree whose images and zips are text", text_files),
    *((f"the zip name behind an address of another host that {label} splits",
       on_home(lambda f, sign=sign: f"{OTHER}{sign}{f.zip_name}")) for label, sign in SEPARATORS),
    # A decoded reading has a tab here. The other readings of the second address hold no mark, as %2E writes its dot.
    ("the zip name behind an address of another host that a tab splits, written as a character reference and as a "
     "percent escape", on_home(lambda f: f"{OTHER}&#9;{f.zip_name} {OTHER}%09{f.stem}%2Ezip")),
    ("a path of the zip behind an address of another host that a line feed splits",
     lambda t, f: add(t, "site/index.html", f'<a href="{OTHER}\n/downloads/{f.zip_name}">zip</a>\n')),
    ("a file name with none of the 4 marks and the recorded version", on_home(lambda f: f"cleanlanguage-{f.version}.tar.gz")),
    ("a suffix after the recorded version", on_home(lambda f: f"{f.version}-rc.1")),
    ("a path under /Downloads/ whose run holds none of the 4 marks",
     lambda t, f: add(t, "site/index.html", '<a href="/Downloads/cleanlanguage-old.md">old</a>\n')),
    ("the recorded checksum less its last digit", on_home(lambda f: f.checksum[:-1])),
    ("a token that ends .zip on a built page", on_home(lambda f: "{{stale.zip}}")),
    (INSIDE, in_source(lambda f: " ".join(f.stem.replace("-", "-{{x-1:y}}", 1) + dot + "zip" for _, dot in DOTS))),
    ("a version in full-width digits",
     on_home(lambda f: f.wrong.translate({48 + digit: 0xFF10 + digit for digit in range(10)}))),
    ("the sentence that names 1.0.12, on the home page", on_home(lambda f: 'dates: "3 findings", "version 1.0.12"')),
    ("hosted values in the wrong place", wrong_places),
    ("a redirect source of any name, and that name on a page",
     lambda t, f: (add(t, "site/_redirects", f"/downloads/cleanlanguage-9.9.9.zip /downloads/{f.short} 302\n"),
                   add(t, "site/index.html", "<p>cleanlanguage-9.9.9.zip</p>\n"))),
    ("12 digits after ?v= that are the hash of no file", on_home(lambda f: "/assets/site.css?v=ffffffffffff")),
    ("a generator that prints its tokens by itself and then ends its process with 0", generator(OWN_PRINT % 0)),
)

# Each state that ends the check with 3 and 1 line on standard error: a label and the change.
REFUSED = (
    ("a FIFO", lambda t, f: os.mkfifo(t / "site" / "pipe.txt")),
    ("a symbolic link to a page", lambda t, f: os.symlink(t / "site" / "index.html", t / "site" / "link.html")),
    ("a linked image", lambda t, f: os.symlink(t / "site" / "favicon.ico", t / "site" / "images" / "link.png")),
    ("a file that is not UTF-8", lambda t, f: (t / "site" / "note.txt").write_bytes(bytes([255, 254, 10]))),
    ("an image whose name ends .jpg", lambda t, f: (t / "site" / "images" / "photo.jpg").write_bytes(bytes([255, 216]))),
    ("a font whose name ends .woff2", lambda t, f: (t / "site" / "x.woff2").write_bytes(bytes([119, 79, 70, 50, 255]))),
    ("a missing record", lambda t, f: (t / "site-src" / "release.json").rename(t / "site-src" / "moved")),
    ("a record that is no object", lambda t, f: (t / "site-src" / "release.json").write_bytes(b"[]\n")),
    ("a linked site/downloads", linked("site/downloads")),
    ("a linked pin", linked(".baseline/pin.toml")),
    ("a linked generator", linked("tools/build-site.py")),
    ("a pin whose line ends with a carriage return",
     lambda t, f: swap(t, ".baseline/pin.toml", f'version = "{f.pin}"\n', f'version = "{f.pin}"\r\n')),
    ("a pin with single quotes",
     lambda t, f: swap(t, ".baseline/pin.toml", f'version = "{f.pin}"', f"version = '{f.pin}'")),
    ("a pin without its version line",
     lambda t, f: swap(t, ".baseline/pin.toml", f'version = "{f.pin}"', f'edition = "{f.pin}"')),
    ("a generator that ends with 0 where it is loaded", generator("\nraise SystemExit(0)\n")),
    ("a generator whose release_tokens ends with 0",
     generator("\ndef release_tokens(version, tag, checksum):\n    sys.exit(0)\n")),
    ("a generator that ends its process at once with 0", generator("\nos._exit(0)\n")),
    ("a generator that prints its tokens by itself and then ends its process with 1", generator(OWN_PRINT % 1)),
    ("a generator that gives no token", generator("\ndef release_tokens(version, tag, checksum):\n    return {}\n")),
    ("a generator that gives None", generator("\ndef release_tokens(version, tag, checksum):\n    return None\n")),
    ("a generator without release_tokens", generator("\ndel release_tokens\n")),
    ("a generator that raises", generator("\nraise ValueError('made-up')\n")),
    ("a generator that fails with a long error text", generator(LONG_ERROR)),
    ("a generator that takes 3 seconds, with a limit of 1", generator("\nimport time\ntime.sleep(3)\n", "1")),
)

# The cases that start the check as a program: 1 or more for each exit, and 1 for each kind of file. The rows of
# WRONG whose label starts with UPPER_LABEL join them.
PROGRAM = ("the unchanged tree", "a stale zip name in the built install page", "a json.py in the working folder",
           "a FIFO", "a symbolic link to a page", "a linked image", "a file that is not UTF-8",
           "an image whose name ends .jpg", "a font whose name ends .woff2", "a missing record",
           "a linked site/downloads", "a linked pin", "a linked generator", "a generator that raises",
           "a generator that takes 3 seconds, with a limit of 1", "a file without read permission")

# Each example that the docstring of the check gives, in its order, with the label of its case: the first 2 pass and
# the others are refused. The words after them say where the list of examples starts, turns and ends.
EXAMPLES = (("``<version>-rc.1``", "a suffix after the recorded version"),
            ("``cleanlanguage-<version>.tar.gz``", "a file name with none of the 4 marks and the recorded version"),
            ("Python 3.12.4", "the version of another product"), ("01.01.2027", "a date with dots"),
            ("the recorded checksum in upper case", "the recorded checksum in upper case"),
            ("``~/Downloads/<name>``", "the zip in a folder of the reader"),
            ("``href='<address>'``", "the recorded address in single quotes"))
PASSING, TURN, END = "they are examples and not the whole list. Passing: ", ". Refused by the stricter rule though it " \
    "may be right: ", ". Exit codes:"
# Words of the docstring of the check that a case or a row of this test holds: what is read, the rules and what they
# do not judge, and the classes of what is not seen.
WORDS = ("outside ``assets/baseline/``", "``.zip``, ``.png``, ``.ico`` or ``.webp`` in lower case after 1 or more other",
         "In ``site-src/`` a release token is read as its value; each other token, by the pattern of the generator, as "
         "nothing", "Not judged: ``site-src/site-template.sha256``",
         "no other sign ends a run, and a token only by its value", "endings by themselves in any case",
         "3 or more ASCII numbers", "Not judged: ``site-src/README.md``",
         "and 1.0.12 in the sentence of the instructions that names it", "stands in its first line of exactly the form",
         "which a line feed or the end of the file ends", "a path whose name a ``<`` ends",
         "a carriage return also ends a line", "no proof against a value that is split on purpose",
         "the text is cut at the separators of rule 2 (white space includes control characters such as U+0085, and a "
         "reading counts it also where a character reference or a percent escape wrote it)",
         "a version or a checksum at each character that is no part of it", "each piece is judged by itself",
         "a right name passes behind any address of another host that a separator splits",
         "a wrong version or checksum passes in pieces",
         "a checksum of fewer than 64 digits, such as one that lost its last digit",
         "a version of 2 numbers or in other digits", "a name or an address with none of the 4 marks of rule 2",
         "text around a right value that no rule judges", "a token that is read as nothing inside a recorded value",
         "a recorded value in the wrong place", "such as a new file in ``site/downloads/``",
         "what a rule names as not judged", "any value in a file that is not read", "Examples, each a case of")

# The removal table: a label, the text of the check to take out, what stands in its place, the label of the case
# that then ends the other way, and the exit that it must then give.
ENDS_LINE = f'ENDS = "{SIGNS}"'
UNREAD_LINE = 'UNREAD = (".zip", ".png", ".ico", ".webp")'
REMOVED = (
    ("rule 1", "for digest in HEX.findall(form)", "for digest in ()",
     "a checksum in a comment of a page source and its page", 0),
    ("rule 1, 64 digits or more", "[0-9A-Fa-f]{64,}", "[0-9A-Fa-f]{64}", "the recorded checksum with 1 more digit", 0),
    ("rule 1, no fewer than 64 digits", "[0-9A-Fa-f]{64,}", "[0-9A-Fa-f]{63,}",
     "the recorded checksum less its last digit", 1),
    ("rule 1, digits in upper case", "[0-9A-Fa-f]{64,}", "[0-9a-f]{64,}", "the recorded checksum in upper case", 0),
    ("rule 1, the recorded checksum in lower case only", 'digest != known["checksum"]',
     'digest.lower() != known["checksum"]', "the recorded checksum in upper case", 0),
    ("rule 1, a hosted digest in lower case only", 'digest in known["hosted"].values())',
     'digest.lower() in known["hosted"].values())', "the digest of a hosted file in upper case in site/downloads/", 0),
    ("the allowance for the digest of a hosted file in site/downloads/",
     'and not (hosted_file and digest in known["hosted"].values())', "and True", "the unchanged tree", 1),
    *(("rule 2, on " + case, 'elif last not in known["names"] and not (', "elif False and not (", case, 0)
      for case in ("the zip on another host with no separator before the name", "a name that goes on after .zip",
                   "the recorded zip name with more after it", "the zip name after a sign that is not taken off")),
    *((f"rule 2, {label} as a separator", RUN_CLASS, run_class_joined(sign),
       f"the zip name behind an address of another host that {label} splits", 1) for label, sign in SEPARATORS[:-1]),
    *((f"rule 2, {sign} ends no run", RUN_CLASS, RUN_CLASS.replace("`", "`" + sign),
       f"the zip on another host with {sign} before the name", 0) for sign in NO_SEPARATORS),
    *(("a token read as nothing, on " + case, 'known["token"].sub("", form)', 'known["token"].sub(" ", form)', case, 0)
      for case in ("the zip on another host with a token before the name", "a version that a token splits",
                   "a checksum that a token splits",
                   *(f"the zip name behind another host and a token in a page source{how}" for how, _ in DOTS))),
    ("a token read as nothing inside a recorded name", 'known["token"].sub("", form)', 'known["token"].sub(" ", form)',
     INSIDE, 1),
    # Without its value a release token is read as each other token: a right name fails and a wrong value passes.
    *(("a release token read as its value, on " + case, 'known["values"].get(found.group(1), found.group())',
       "found.group()", case, after)
      for case, after in (("the plugin zip name written with the version token in a page source", 1),
                          ("that name in a page source with a character reference and with a percent escape for its "
                           "dot", 1), ("the zip name as a token behind another host in a page source", 0),
                          *((f"a version of 4 numbers that the version token starts in a page source{how}", 0)
                            for how, _ in DOTS))),
    ("a release token read as its value in site-src/ only", 'if name.startswith("site-src/"):', "if True:",
     "the plugin zip name with the version token on a built page", 0),
    ("the pattern of the generator, no narrower", "token = re.compile(pattern)",
     'token = re.compile(pattern.replace("0-9_.:-", "_."))', INSIDE, 1),
    ("the pattern of the generator, no wider", "token = re.compile(pattern)",
     'token = re.compile(pattern.replace("a-z", "A-Za-z"))', "the recorded zip name around braces that hold no token", 0),
    ("rule 2, the end of a Markdown link as a separator", r"(?:(?!\]\()[^\s\"<>`])+", r"[^\s\"<>`]+",
     "the zip name behind an address of another host that the end of a Markdown link splits", 1),
    ("rule 2, a recorded address with other text in its run", 'if run in known["addresses"]:',
     'if any(address in run for address in known["addresses"]):', "the recorded address in single quotes", 0),
    ("rule 2, a recorded name with other text in its run", 'elif last not in known["names"] and not (',
     'elif not any(part in last for part in known["names"]) and not (', "the zip in a folder of the reader", 0),
    ("rule 2, a recorded address in another case", 'if run in known["addresses"]:',
     'if run.lower() in {address.lower() for address in known["addresses"]}:',
     "the recorded address with its scheme in capitals", 0),
    ("rule 2, a recorded address with backslashes", 'if run in known["addresses"]:',
     'if run.replace("\\\\", "") in known["addresses"]:', "the recorded address with the slashes of JSON", 0),
    # Without the mark .zip a wrong zip name fails still, by the version in it; so its row is of the other kind.
    ("the mark .zip, without which rule 3 reads the version in the name of an older hosted zip", '".zip", ".sha256"',
     '".sha256"', "the unchanged tree", 1),
    ("rule 2, the mark .sha256", '".sha256", "sha256sums")', '"sha256sums")', "an address with .sha256 alone", 0),
    ("rule 2, the mark SHA256SUMS", ', "sha256sums")', ")", "an address with SHA256SUMS alone", 0),
    ("rule 2, the mark /releases/download/", '("/releases/download/", ', "(",
     "an address with /releases/download/ alone", 0),
    ("rule 2, the marks in any case", "for mark in MARKS), re.I)", "for mark in MARKS))", "a zip name that ends .ZIP", 0),
    ("rule 2, the marks with backslashes", r'r"\\*".join(', '"".join(',
     "an address with /releases/download/ alone and the slashes of JSON", 0),
    ("rule 2, only 1 / before downloads/", 'path = run.removeprefix("/")', 'path = run.lstrip("/")',
     "the zip on a host that is named downloads", 0),
    ("rule 3", "for version in VERSION.findall(rest)", "for version in ()", "a version in a hidden paragraph", 0),
    ("rule 3, 3 or more numbers", r"(?:\.+[0-9]+){2,}", r"(?:\.+[0-9]+){1,}", "the unchanged tree", 1),
    ("rule 3, 1 or more dots between 2 numbers", r"(?:\.+[0-9]+)", r"(?:\.[0-9]+)", "a version with 2 dots in 1 place", 0),
    ("rule 3, ASCII digits only", r'r"(?<![0-9])[0-9]+(?:\.+[0-9]+){2,}"', r'r"(?<!\d)\d+(?:\.+\d+){2,}"',
     "a version in full-width digits", 1),
    ("rule 3, 1.0.12 only in its sentence", r'''r"dates: ([`\"])3 findings\1, \1version 1\.0\.12\1"''',
     r'''r"version 1\.0\.12"''', "1.0.12 outside its sentence", 0),
    # On the built pages a double quote ends each token, so the row of that sign has the unchanged tree as its case.
    *((f"rule 3, the token after ?v= ends at {label}", PIN_CLASS, PIN_CLASS.replace(how, "", 1),
       "the unchanged tree" if sign == '"' else f"the baseline version after ?v= before {label}", 1)
      for label, sign, how in PIN_ENDS),
    ("rule 3, the token after ?v=", "for token in PIN.findall(form)", "for token in ()",
     "the baseline version with 1 more digit after ?v= in the home page", 0),
    ("rule 3, the token read whole", r'''PIN = re.compile(r"\?v=([^\s\"'<>`&]*)")''', r'PIN = re.compile(r"\?v=([0-9.]*)")',
     "the baseline version with a letter after it", 0),
    ("rule 3, no more than 12 digits", "[0-9a-f]{12}", "[0-9a-f]{12,}", "13 hexadecimal digits after ?v=", 0),
    ("rule 3, no fewer than 12 digits", "[0-9a-f]{12}", "[0-9a-f]{11,12}", "11 hexadecimal digits after ?v=", 0),
    ("rule 3, the digits in lower case", "[0-9a-f]{12}", "[0-9a-fA-F]{12}",
     "12 hexadecimal digits with a capital letter after ?v=", 0),
    ("rule 3, only 1 full stop after the token", 'token.removesuffix(".") != known["pin"]',
     'token.rstrip(".") != known["pin"]', "the baseline version with 2 full stops after it", 0),
    *(("rule 4, on " + case, "for path in PATH.findall(form)", "for path in ()", case, 0)
      for case in ("a /downloads/ path that names no hosted file",
                   "a downloads/ path of another host under a name that is not hosted",
                   "a downloads/ path in a folder of the reader under a name that is not hosted")),
    ("rule 5", 'lines != [known["version"]]', "False", "the Version: line, the line twice", 0),
    ("rule 5, Version: in any case", 'line.strip().lower().startswith("version:")', 'line.strip().startswith("Version:")',
     "the Version: line, a second line in capitals", 0),
    ("rule 5, .md in any case", 'name.lower().endswith(".md")', 'name.endswith(".md")',
     "a new .MD file in site/downloads/ without its Version: line", 0),
    ("rule 5, no other text in the line", 'lines != [known["version"]]',
     '[line.split()[0] for line in lines] != [known["version"]]', "the Version: line, other text after the version", 0),
    ("rule 5, Version: after any white space", 'if line.strip().lower().startswith("version:")',
     'if line.lower().startswith("version:")', "the Version: line, a second line, indented", 0),
    ("rule 5, a line that a carriage return ends", "text.splitlines()", 'text.split("\\n")',
     "the Version: line, a second line after a carriage return", 0),
    ("the endings that are not read, in lower case only", "path.suffix in unread", "path.suffix.lower() in unread",
     "a version in a file of site/ whose name ends .PNG", 0),
    ("the endings that are not read, after 1 or more other characters", "path.suffix in unread",
     "path.name.endswith(unread)", "a version in a file of site/ whose whole name is .png", 0),
    ("a link that would not be read", "    if not stat.S_ISREG(mode):", "    if False:", "a linked image", 0),
    ("a link in the place of a file that is read", "if not stat.S_ISREG(os.lstat(path).st_mode):", "if False:",
     "a linked pin", 0),
    ("a file that is not UTF-8", 'read(path).decode("utf-8")', 'read(path).decode("utf-8", "replace")',
     "an image whose name ends .jpg", 0),
    ("a pin line before a line feed only", """"([0-9.]+)"$',""", """"([0-9.]+)"\\r?$',""",
     "a pin whose line ends with a carriage return", 0),
    ("a pin line that the end of the file ends", """"([0-9.]+)"$',""", """"([0-9.]+)"\\n',""",
     "a pin whose version line is its last, with no line feed", 3),
    ("a pin line with double quotes only", '''^version = "([0-9.]+)"$''', "^version = .([0-9.]+).$",
     "a pin with single quotes", 0),
    ("the 2 readings with character references decoded",
     'texts = (REFERENCE.sub(" ", text), html.unescape(text), unquote(html.unescape(text)))',
     'texts = (REFERENCE.sub(" ", text),)', "a version written with character references", 0),
    ("the reading with character references as white space", '(REFERENCE.sub(" ", text), html', "(html",
     "a downloads/ path whose name &lt; ends", 0),
    ("the reading with character references decoded and percent escapes kept", "html.unescape(text), unquote(", "unquote(",
     "the zip on another host with a percent escape and a character reference", 0),
    ("the reading with percent escapes decoded", ", unquote(html.unescape(text)))", ")",
     "the zip on another host with a percent escape for its dot", 0),
    ("the reading of site-src/", ' + plain_files(REPO_ROOT / "site-src")', "", "a version in a page source alone", 0),
    ("the reading of every ending under site-src/", '+ plain_files(REPO_ROOT / "site-src")',
     '+ plain_files(REPO_ROOT / "site-src", UNREAD)', "a version in a file of site-src/ whose name ends .png", 0),
    ("only the last line of the output of the generator", '.strip().rpartition("\\n")[2]', ".strip()",
     "a generator that prints a line when it is loaded", 3),
    ("the end with 3 when the generator gives no token", "if not tokens:", "if False:",
     "a generator that gives no token", 1),
    ("the exit status of the generator", "child.returncode == 0 and ", "",
     "a generator that prints its tokens by itself and then ends its process with 1", 0),
    ("the generator started with -I", '"-I", "-c", LOADER', '"-c", LOADER', "a json.py in the working folder", 3),
    ("the time limit of the generator", "timeout=LIMIT)", "timeout=None)",
     "a generator that takes 3 seconds, with a limit of 1", 0),
    ("hosted names only in their places", '(hosted_file or name in HOSTED_PLACES) and last in known["hosted"]',
     'last in known["hosted"]', "an older hosted zip named on a page", 0),
    ("hosted digests only in site/downloads/", 'hosted_file and digest in known["hosted"]',
     'digest in known["hosted"]', "the digest of a hosted file on a page", 0),
    ("a redirect source only from a rule of 3 fields", "len(rule) == 3 and ", "len(rule) > 1 and ",
     "a redirect rule of 2 fields, and its source on a page", 0),
    ("a redirect source only under /downloads/", 'len(rule) == 3 and rule[0].startswith("/downloads/")',
     "len(rule) == 3", "a redirect whose source is not under /downloads/, and a path of its name on a page", 0),
    ("a redirect source only with a target under /downloads/", 'rule[1].startswith("/downloads/") and ', "",
     "a redirect whose target is under another folder, and its source on a page", 0),
    ("a redirect source only with a hosted target", " and rule[1][11:] in hosted}", "}",
     "a redirect to the source of another redirect", 0),
    ("a redirect source as a recorded name", "for run in written} | sources,", "for run in written},",
     "the unchanged tree", 1),
    # The unchanged tree names an older hosted zip in site/_headers and in site-src/site.json, so it is the case of
    # each row whose edit refuses that name there.
    ("a hosted name in site/_headers", '("site/_headers", ', "(", "the unchanged tree", 1),
    ("a hosted name in site/_redirects", ', "site/_redirects"', "", "an older hosted zip as the target of a redirect", 1),
    ("a hosted name in site-src/site.json", ', "site-src/site.json")', ")", "the unchanged tree", 1),
    ("a hosted name in the files of site/downloads/", "(hosted_file or name in HOSTED_PLACES)", "(name in HOSTED_PLACES)",
     "the unchanged tree", 1),
    ("the names of the generator", '{run.rpartition("/")[2] for run in written} | sources', "sources",
     "the unchanged tree", 1),
    ("the last part of a recorded address as a name", 'run.rpartition("/")[2] for run in written', "run for run in written",
     "the unchanged tree", 1),
    ("the allowance for a recorded address", 'if run in known["addresses"]:', "if False:", "the unchanged tree", 1),
    ("the allowance for a name after downloads/", 'last = path[10:] if path.startswith("downloads/") else run',
     "last = run", "the unchanged tree", 1),
    ("the allowance for downloads/ with no / before it", 'path = run.removeprefix("/")', "path = run[1:]",
     "the unchanged tree", 1),
    ("the addresses of the generator", '{run for run in written if "/" in run}', "set()", "the unchanged tree", 1),
    ("the hosted names", 'and last in known["hosted"]):', "and False):", "the unchanged tree", 1),
    ("the sources of redirects", '"paths": set(hosted) | sources', '"paths": set(hosted)', "the unchanged tree", 1),
    # The first edit lets rule 3 read only a run with a scheme, which on the unchanged tree holds the recorded version.
    ("the allowance for addresses in rule 3", 'return " "', 'return found.group() if "://" in run else " "',
     "an address with an older version that the generator of the copy writes", 1),
    ("the allowance for names in rule 3", 'return " "', "return found.group()", "the unchanged tree", 1),
    ("the allowance for the baseline version", 'rest = PIN.sub(" ", EXAMPLE.sub(" ", rest))',
     'rest = EXAMPLE.sub(" ", rest)', "the unchanged tree", 1),
    ("the allowance for 1.0.12", 'PIN.sub(" ", EXAMPLE.sub(" ", rest))', 'PIN.sub(" ", rest)', "the unchanged tree", 1),
    ("the allowance for 12 hexadecimal digits after ?v=", ' and not OWN.fullmatch(token.removesuffix("."))', "",
     "12 hexadecimal digits in lower case after ?v=", 1),
    ("the allowance for a full stop after 12 hexadecimal digits", ' and not OWN.fullmatch(token.removesuffix("."))',
     " and not OWN.fullmatch(token)", "12 hexadecimal digits after ?v= before a full stop", 1),
    ("the allowance for a full stop after the token", 'token.removesuffix(".") != known["pin"]',
     'token != known["pin"]', "the baseline version after ?v= before a full stop", 1),
    ("the allowance for a run without a mark", "if MARKED.search(run) and not", "if not",
     "the unchanged tree", 1),
    ("the allowance for an ending by itself", " and not ENDING.fullmatch(run)", "", "the unchanged tree", 1),
    ("the allowance for an ending by itself in any case", r'''(?:\.?(?:zip|sha256))+", re.I)''',
     r'''(?:\.?(?:zip|sha256))+")''', "an ending by itself in capitals", 1),
    ("the allowance for the signs at the ends of a run", "found.group().strip(ENDS)", "found.group()",
     "the recorded address with punctuation or a character reference after it", 1),
    *((f"the allowance for {sign} at the ends of a run", ENDS_LINE, ENDS_LINE.replace(sign, ""),
       f"the recorded address and zip name with {sign} at their ends", 1) for sign in SIGNS),
    ("the allowance for the dots and hyphens at the end of a zip name", ENDS_LINE, ENDS_LINE.replace("-", ""),
     "the recorded zip name before a full stop and after a hyphen", 1),
    ("the allowance for a character reference after an address", 'REFERENCE.sub(" ", text)', "text",
     "the recorded address with punctuation or a character reference after it", 1),
    ("the allowance for a Markdown link", r"(?:(?!\]\()[^\s\"<>`])+", r"[^\s\"<>`]+",
     "the recorded address in Markdown in each instruction download", 1),
    ("the allowance for the dots at the end of a path", 'path.rstrip(".") not in', "path not in",
     "a hosted path before a full stop", 1),
    ("the allowance for white space in the Version: line", "line.strip()[8:].strip()", "line.strip()[8:]",
     "the unchanged tree", 1),
    # The unchanged tree holds a token that ends .zip, a path whose name a < ends, versions in site-src/README.md and
    # a checksum in site-src/site-template.sha256, so it is the case of the 4 rows below.
    ("the allowance for tokens", 'form = known["token"].sub("", form)', "pass", "the unchanged tree", 1),
    ("the allowance for a name that a < ends", "(?![A-Za-z0-9_.<-])", "(?![A-Za-z0-9_.-])", "the unchanged tree", 1),
    ("the allowance for site-src/README.md", "name not in NO_VERSION_RULE and ", "", "the unchanged tree", 1),
    ("the allowance for site-src/site-template.sha256", "name not in NO_HEX_RULE and ", "", "the unchanged tree", 1),
    ("site/assets/baseline/ left unread", 'if path == REPO_ROOT / "site" / "assets" / "baseline":', "if False:",
     "a value in a new file under site/assets/baseline/", 1),
    # In the tree of this case the images and zips are text, so each row gets its exit from the new file of its ending.
    *((f"the ending {ending} left unread", UNREAD_LINE, UNREAD_LINE.replace(f'"{ending}"', '".none"'),
       "a version in a file of each of the 4 endings, in a tree whose images and zips are text", 1)
      for ending in ENDINGS),
)


class Children:
    """What the check of this process uses as subprocess: 1 run for each command and input, started in the copy."""

    TimeoutExpired = subprocess.TimeoutExpired

    def __init__(self, tree: Path) -> None:
        self.tree, self.done = tree, {}

    def run(self, command: list, **options) -> subprocess.CompletedProcess:
        key = (tuple(command), tuple(sorted(options.items())))
        if key not in self.done:
            self.done[key] = subprocess.run(command, cwd=self.tree, **options)
        return self.done[key]


class ReleaseValuesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.folder = tempfile.TemporaryDirectory()
        cls.base, cls.tree = Path(cls.folder.name) / "base", Path(cls.folder.name) / "tree"
        for name in COPIED:
            source, target = REPO_ROOT / name, cls.base / name
            if source.is_dir():
                shutil.copytree(source, target, ignore=shutil.ignore_patterns("baseline"))
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
        cls.facts = Facts(cls.base)
        cls.source = (cls.base / CHECK).read_text(encoding="utf-8")
        cls.children, cls.outcomes = Children(cls.tree), {}

    @classmethod
    def tearDownClass(cls) -> None:
        cls.folder.cleanup()

    def fresh(self, change=None) -> Path:
        """The copy of the tree, made anew, with change made in it."""
        if self.tree.exists():
            shutil.rmtree(self.tree)
        shutil.copytree(self.base, self.tree, symlinks=True)
        if change is not None:
            change(self.tree, self.facts)
        return self.tree

    def load(self, old: str = "", new: str = "") -> types.ModuleType:
        """The check of the copy as a module of this process, with new in the place of old if given."""
        path = self.tree / CHECK
        module = types.ModuleType("check_release_values")
        module.__file__ = str(path)
        text = path.read_text(encoding="utf-8").replace(old, new) if old else path.read_text(encoding="utf-8")
        exec(compile(text, str(path), "exec", dont_inherit=True), module.__dict__)
        module.subprocess = self.children
        return module

    def call(self, change=None, old: str = "", new: str = "") -> tuple:
        """The exit, the output and the error text of the check on the copy with change, called in this process."""
        self.fresh(change)
        out, error = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(error):
            try:
                status = self.load(old, new).main()
            except SystemExit as stop:
                status = stop.code
            except Exception as problem:
                status = f"{type(problem).__name__}: {problem}"
        return status, out.getvalue(), error.getvalue()

    def on_unchanged(self, old: str, new: str) -> object:
        """The exit of the edited check on the unchanged tree. Its generator gets runs of its own: a run that a changed
        tree has stored, such as the tree with a json.py, would give the exit of that tree."""
        kept, self.children.done = self.children.done, {}
        try:
            return self.call(None, old, new)[0]
        finally:
            self.children.done = kept

    def program(self, change=None, *words: str) -> tuple:
        """The exit, the output and the error text of the check on the copy with change, started as a program."""
        tree = self.fresh(change)
        done = subprocess.run([sys.executable, "-I", str(tree / CHECK), *words], cwd=tree, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=TIMEOUT)
        return done.returncode, done.stdout, done.stderr

    def value(self, word: str) -> str:
        """The value that a row of WRONG names: a member of the facts, or the word itself with the recorded values."""
        return getattr(self.facts, word, word.replace("{version}", self.facts.version).replace("{tag}", self.facts.tag))

    def change_of(self, label: str):
        """The change of the case with this label, and the exit that the check gives on it."""
        for state, new in LINES:
            if label == f"the Version: line, {state}":
                return line_change(self.facts.short, new), 1
        if label == "a file without read permission":
            return (lambda t, f: (t / "site" / "robots.txt").chmod(0)), 3
        for table, status in ((WRONG, 1), (RIGHT, 0), (MISSES, 0), (REFUSED, 3)):
            for row in table:
                if row[0] == label:
                    return row[1], status
        raise AssertionError(f"no case has the label {label!r}")

    def outcome(self, label: str) -> tuple:
        """What the unedited check gives on the case with this label, run once: as a program for the cases of PROGRAM."""
        if label not in self.outcomes:
            change = self.change_of(label)[0]
            as_program = label in PROGRAM or label.startswith(UPPER_LABEL)
            self.outcomes[label] = self.program(change) if as_program else self.call(change)
        return self.outcomes[label]

    def test_version_line_of_each_instruction_download(self) -> None:
        facts, failures = self.facts, []
        self.assertGreaterEqual(len(facts.downloads), 4, "site/downloads holds fewer than 4 instruction files")
        for name in facts.downloads:
            for label, new in LINES:
                status, out, _ = self.call(line_change(name, new))
                if status != 1 or f"site/downloads/{name}: holds" not in out:
                    failures.append(f"{name}, {label}: exit {status}\n{out}")
        # Another version in that line is also a wrong version for rule 3, so rule 5 alone is shown by the 4 others.
        self.assertEqual([], failures, "\n".join(failures))

    def test_each_wrong_value_fails(self) -> None:
        failures = []
        self.assertNotEqual(self.facts.checksum, self.facts.checksum_upper, "the recorded checksum holds no letter")
        for label, _, name, word in WRONG:
            status, out, error = self.outcome(label)
            named = [line for line in out.split("\n") if f"- {name}: " in line and self.value(word) in line]
            if status != 1 or not named:
                failures.append(f"{label}: exit {status}, lines that name {name} and {self.value(word)}: {named}\n"
                                f"{out}{error}")
        self.assertEqual([], failures, "\n".join(failures))

    def test_each_right_state_and_each_named_miss_passes(self) -> None:
        failures = []
        for label, _ in RIGHT + MISSES:
            status, out, error = self.outcome(label)
            if status != 0:
                failures.append(f"{label}: exit {status}\n{out}{error}")
        self.assertEqual([], failures, "\n".join(failures))
        # The output says how many files were read: each plain file of the copy, less the 4 endings under site/.
        count = sum(1 for top, unread in (("site", ENDINGS), ("site-src", ())) for path in (self.base / top).rglob("*")
                    if path.is_file() and path.suffix not in unread)
        self.assertGreater(count, 0)
        self.assertIn(f" in {count} files under site/ and site-src/ ", self.outcome("the unchanged tree")[1])

    def test_the_docstring_of_the_check_and_the_cases_agree(self) -> None:
        text = " ".join(self.source.partition('"""')[2].partition('"""')[0].split())
        limit = re.search(r"^LIMIT = ([0-9]+)$", self.source, re.M).group(1)
        for words in WORDS + (f"within {limit} seconds (LIMIT)",):
            self.assertIn(words, text)
        # The examples of the docstring are those of EXAMPLES and no other, each a case with the exit given there.
        self.assertEqual(1, text.count(PASSING))
        passing, turn, refused = text.partition(PASSING)[2].partition(END)[0].partition(TURN)
        self.assertEqual(TURN, turn)
        named = [re.split(", | and ", part) for part in (passing, refused)]
        self.assertEqual([[words for words, _ in EXAMPLES[:2]], [words for words, _ in EXAMPLES[2:]]], named)
        for place, (_, label) in enumerate(EXAMPLES):
            self.assertEqual(0 if place < 2 else 1, self.change_of(label)[1], label)

    def test_equal_readings_are_read_once(self) -> None:
        self.fresh()
        module, seen = self.load(), []
        known = module.recorded()
        token = known["token"]
        known["token"] = types.SimpleNamespace(sub=lambda new, form: seen.append(form) or token.sub(new, form))
        # A text with no reference and no escape has 1 reading; a reference or an escape adds 1, and both add 2.
        for text, count in (("plain", 1), ("a &amp; b", 2), ("a%20b", 2), ("a%20b &amp; c", 3)):
            del seen[:]
            module.problems_in("site/new.txt", text, known)
            self.assertEqual(count, len(seen), f"{text!r} is read {len(seen)} times: {seen}")

    def test_exits(self) -> None:
        status, out, error = self.program(None, "--no-such-option")
        self.assertEqual((2, "", 1), (status, out, error.count("\n")), error)
        self.assertIn("unknown argument '--no-such-option'", error)
        failures = []
        labels = [row[0] for row in REFUSED] + (["a file without read permission"] if os.geteuid() != 0 else [])
        for label in labels:
            status, out, error = self.outcome(label)
            if (status, out) != (3, "") or not error.startswith("check-release-values: ") or error.count("\n") != 1:
                failures.append(f"{label}: exit {status}\n{out}{error}")
        self.assertEqual([], failures, "\n".join(failures))
        error = self.outcome("a generator that raises")[2]
        self.assertIn("ValueError: made-up", error)
        error = self.outcome("a generator that fails with a long error text")[2]
        self.assertIn("x" * 289 + " last-words", error)
        self.assertNotIn("x" * 290, error)
        self.assertNotIn("first-words", error)
        for label in PROGRAM:
            self.change_of(label)
        self.assertEqual({0, 1, 3}, {self.change_of(label)[1] for label in PROGRAM})

    def test_the_time_limit_ends_the_check_within_quick_seconds(self) -> None:
        # The time is taken on a run of its own. What another case has stored would be a lookup, which takes no time.
        # A stall of a busy host makes 1 run late and a fault of the check makes each run late, so the case is run
        # again, TRIES times at most, only if a run was late: 1 run within QUICK seconds passes it.
        change, taken = self.change_of(LIMIT_CASE)[0], []
        while len(taken) < TRIES and not (taken and taken[-1] <= QUICK):
            started = time.monotonic()
            status, out, error = self.program(change)
            taken.append(time.monotonic() - started)
            self.assertEqual((3, "", "check-release-values: tools/build-site.py took longer than its time limit of 1 "
                                     "seconds and was ended\n"), (status, out, error))
        self.assertLessEqual(taken[-1], QUICK, f"{LIMIT_CASE}: {TRIES} runs of "
                             + ", ".join(f"{seconds:.1f}" for seconds in taken) + f" s, none within {QUICK} s")

    def test_a_refusal_names_its_reading_and_what_ends_a_run(self) -> None:
        facts = self.facts
        for label, value, end in (
                ("a version in a span that only a screen reader reads", f"the version {facts.wrong} ", "in words"),
                ("a version written with character references", f"the version {facts.wrong} ",
                 "in words (with its character references decoded)"),
                ("a version written with percent escapes", f"the version {facts.wrong} ",
                 "in words (with its percent escapes decoded too)"),
                ("a zip name that ends .ZIP", "cleanlanguage-old.ZIP", "downloads/ path or name"),
                ("the recorded address in single quotes", "href='", f"downloads/ path or name; it holds {facts.zip_name} "
                 "and more in 1 run, which only white space, \", <, >, ` or ]( ends")):
            lines = [line for line in self.outcome(label)[1].split("\n") if value in line]
            self.assertEqual(1, len(lines), f"{label}: {lines}")
            self.assertTrue(lines[0].endswith(end), f"{label}: {lines[0]!r} does not end {end!r}")

    def test_each_rule_and_allowance_taken_out(self) -> None:
        failures = []
        for label, old, new, case, after in REMOVED:
            if self.source.count(old) != 1:
                failures.append(f"{label}: the text {old!r} stands {self.source.count(old)} times in the check, not once")
                continue
            change, before = self.change_of(case)
            first = self.outcome(case)[0]
            second, out, error = self.call(change, old, new)
            if (first, second) != (before, after):
                failures.append(f"{label}, on {case}: exit {first} with the check and {second} without, "
                                f"not {before} and {after}\n{out}{error}")
            # An exit that the edited check gives on the unchanged tree too is not for the case of the row.
            elif after != 0 and case != "the unchanged tree" and self.on_unchanged(old, new) == after:
                failures.append(f"{label}: the edited check ends with {after} on the unchanged tree too, not for {case}")
        self.assertEqual([], failures, "\n".join(failures))

    def test_no_repeated_text_of_1_mb_is_slow(self) -> None:
        started = time.monotonic()
        self.assertEqual(0, self.call()[0])
        limit = max(SLOW, TIMES * (time.monotonic() - started))
        module, failures = self.load(), []
        known = module.recorded()

        def late(*_) -> None:
            raise TimeoutError

        # An alarm ends a text that takes longer, so a pattern that is not linear fails the case and does not hold it.
        before = signal.signal(signal.SIGALRM, late)
        try:
            for text in SLOW_INPUTS:
                signal.setitimer(signal.ITIMER_REAL, limit)
                try:
                    module.problems_in("site/big.txt", text * (SIZE // len(text)), known)
                except TimeoutError:
                    failures.append(f"1 MB of {text!r}: not done within {limit:.1f} s")
                finally:
                    signal.setitimer(signal.ITIMER_REAL, 0)
        finally:
            signal.signal(signal.SIGALRM, before)
        self.assertEqual([], failures, "\n".join(failures))


if __name__ == "__main__":
    unittest.main()
