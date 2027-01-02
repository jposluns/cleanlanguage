#!/usr/bin/env python3
"""Tests for tools/build-site.py: each refusal fires on a deliberate fault.

Each build case copies the generator's inputs into a temporary folder (under
$TMPDIR), leaves the copy as it is or changes it (a refused case with a
fault the generator must refuse, a passing case with a valid change it must
accept), runs the generator there, or a changed copy of it, as a separate
process and asserts its exit code; some passing cases, such as the clean,
staged and promotion builds, also check what the output contains. A further
case runs a copy of this file, without the install gate, as a separate
process. The others run in this process: they call the generator's
functions, loaded as a module (such as ``validate()``, ``with_about()``,
``install_gate()`` and ``load_release()``), on committed pages, snippets or
release values, or check this file's own readers (such as the stylesheet
coverage check and the About helper) against stylesheet texts, the pinned
specification and committed pages. Among them, the pin of the whole verify
page (VERIFY_PAGE_PIN, SITE_CSS_PIN, check_verify_page_pin) and its tie to
the committed release (check_committed_render) load the generator, or a
changed copy of it, and take that page from verify_page(), which runs the
whole build() and writes nothing, so a fault that makes the generator refuse
any page fails these cases too; the pin's comment names how to update it.
The first case runs ``--check`` on this repository. One checks that
``site/favicon.ico``, listed in ``static_files``, is byte for byte the
card builder's favicon that the baseline version publishes for this site:
its SHA-256 is the digest that ``.baseline/SHA256SUMS`` lists for
``logos/<site>-favicon.ico``, ``<site>`` read from
``.baseline/site-card.toml``, and requires that check to refuse a changed,
missing or unlisted favicon, a card data file that names another site or no
site, and a SHA256SUMS without that line, with that name starting
elsewhere in its line or with a character other than a space in its 65th
place, or with that line ended other than by a line feed, the file read
from its bytes so that a carriage return or a CRLF is not translated to
a line feed. Another holds the 11 icons that the pages load, each by its
name and the SHA-256 of its bytes (``ICONS``): ``site/images/icons/`` holds
exactly those files, ``static_files`` lists each, they are the icons that
the generator names and that the built pages load, and the check refuses a
changed, a missing and an added file, a link in place of a file, a missing
folder and an unlisted icon, which the generator refuses too. Another checks
that the logos the built pages load from the pinned copy are exactly the pin
gate's ``PAGE_LOGOS``, and that the logos to which the rules of
``site/_redirects`` send are exactly its ``KEPT_LOGOS``, the 2 parts of its
``LOGOS``, loading ``tools/check-baseline-pin.py`` from its path as
``tools/copy-baseline.py`` does, that each comparison refuses a name
added to its list or dropped from it, a page that starts or stops
loading a logo or a rule that starts or stops sending to one, and either
set with 1 name swapped for another, and that the check, run again with a
name added to either list, reports it. Another reads this
file's own source and fails on any ``?v=`` token that starts with a digit
apart from those KEPT_TOKENS names, since a case writes the current baseline
version as BASELINE, read by the generator's load_pin(). Another reads the
same source and fails when main() may not run a top-level check_* case
group in a form that the source shows: main bound other than once by a
def, a top-level check_* name bound other than once by a def, either with
a decorator, so an async def group fails, main or a group holding a yield,
a check_* name bound by main() or in any scope inside it, a parameter
included, a global statement that names main or a check_* name in any
scope, no call of a top-level check_* name in main(), or a last top-level
statement other than if __name__ == "__main__": sys.exit(main()). That
case runs inside this file, so a changed block that does not run main(),
or drops its result, is not carried by the exit status. The configured
base is ``/``; the staged cases first set the base to ``/draft/`` and exclude the
draft's home page from the sitemap, as a staging round on the ``draft``
branch would (template 1.11.0: the live site carries no ``/draft/``). Exit 0
when every case passes; 1 otherwise, naming each failing case.
"""

from __future__ import annotations

import ast
import hashlib
import html
import importlib.util
import io
import itertools
import json
import os
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unicodedata
from html.parser import HTMLParser
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
GENERATOR = REPO_ROOT / "tools" / "build-site.py"
# The vendored HTML5 parser of this tree, which a case that calls validate() directly passes as the root's.
VENDOR = REPO_ROOT / "tools" / "vendor"
INPUTS = [
    "site-src",
    "cleanlanguage/skills/cleanlanguage/SKILL.md",
    "cleanlanguage/skills/cleanlanguage/references",
    "site/downloads",
    "site/assets/baseline",
    "site/_headers",
    "site/_redirects",
    "site/robots.txt",
    "site/sitemap.xml",
    "site/.well-known",
    "site/images",
    "site/favicon.ico",
    ".baseline/pin.toml",
    "tools/sitemap-config.json",
    "tools/check-install-page.py",
    # The vendored HTML5 parser the build reads draft, preview and noindex pages with, from the root it builds.
    "tools/vendor",
]


def make_root(scratch: Path) -> Path:
    root = scratch / "repo"
    for relative in INPUTS:
        source = REPO_ROOT / relative
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, target)
        else:
            shutil.copyfile(source, target)
    return root


def unhosted_redirect_lines(lines: list[str], release_zip: str | None = None) -> list[str]:
    """The lines of site/_redirects in the unhosted state, derived from ``lines``, the committed file's: no line
    naming cleanlanguage-plugin or the skill latest zip, and /claude/download and /download sent to the GitHub asset
    that the /download/checksum line names without its .sha256, as redirects_body() of tools/set-release-links.py
    writes them while nothing is hosted. While the /download/checksum line names a hosted sidecar (the paired
    pre-tag window), the 2 are sent to ``release_zip`` (release_zip_url) and that line to its .sha256. On lines
    already in the unhosted state this changes nothing.
    tools/test-install-page.py, tools/test-release-links.py and tools/test-release-checksum-live.py carry the same
    helper for their fixtures."""
    checksum = next((line.split(" ") for line in lines if line.startswith("/download/checksum ")), [])
    zip_url = checksum[1][:-len(".sha256")] if len(checksum) == 3 and checksum[1].endswith(".zip.sha256") else None
    if zip_url is not None and zip_url.startswith("/downloads/"):
        zip_url = release_zip
    kept = []
    for line in lines:
        if "cleanlanguage-plugin" in line or "cleanlanguage-skill-latest" in line:
            continue
        fields = line.split(" ")
        if zip_url is not None and len(fields) == 3 and fields[0] in ("/claude/download", "/download") \
                and fields[1].startswith("/downloads/"):
            line = " ".join((fields[0], zip_url, fields[2]))
        elif zip_url is not None and len(fields) == 3 and fields[0] == "/download/checksum" \
                and fields[1].startswith("/downloads/"):
            line = " ".join((fields[0], zip_url + ".sha256", fields[2]))
        kept.append(line)
    return kept


def release_zip_url(root: Path) -> str | None:
    """The GitHub zip of the release that site-src/release.json under ``root`` names, as rewrite() of
    tools/set-release-links.py forms it, or None while that file is absent."""
    path = root / "site-src/release.json"
    if not path.exists():
        return None
    release = json.loads(path.read_bytes().decode("utf-8"))
    return (f"https://github.com/jposluns/cleanlanguage/releases/download/{release['tag']}"
            f"/cleanlanguage-{release['version']}.zip")


def unhost(root: Path) -> None:
    """Put the copy under ``root`` into the unhosted state, so a case that needs that state builds it: no
    site/downloads/SHA256SUMS, no hosted zip and no .zip.sha256 sidecar directly in site/downloads/, site/_redirects
    as unhosted_redirect_lines() derives it, and no static_files entry of a hosted file that site-src/site.json
    lists after another entry, on a line of its own that 4 spaces indent. site/_headers, only where it ends with a
    line feed, loses each block, as 2 line feeds in a row part the file, whose first line that is neither blank nor
    a comment is exactly /downloads/SHA256SUMS, or /downloads/cleanlanguage-<x>.zip with or without .sha256 after
    it, <x> holding no slash and no white space. site-src/release.json names no hosted file, so it is kept."""
    downloads = root / "site/downloads"
    if downloads.is_dir():
        for entry in downloads.iterdir():
            if re.fullmatch(r"cleanlanguage-.*\.zip(\.sha256)?|SHA256SUMS", entry.name):
                if entry.is_dir() and not entry.is_symlink():
                    shutil.rmtree(entry)
                else:
                    entry.unlink()
    redirects = root / "site/_redirects"
    lines = redirects.read_bytes().decode("utf-8").split("\n")
    redirects.write_bytes("\n".join(unhosted_redirect_lines(lines, release_zip_url(root))).encode("utf-8"))
    headers = root / "site/_headers"
    text = headers.read_bytes().decode("utf-8")
    if text.endswith("\n"):
        kept = [block for block in text[:-1].split("\n\n")
                if not re.fullmatch(r"/downloads/(cleanlanguage-[^/\s]*\.zip(\.sha256)?|SHA256SUMS)",
                                    next((line for line in block.split("\n")
                                          if line.strip() and not line.strip().startswith("#")), ""))]
        headers.write_bytes(("\n\n".join(kept) + "\n").encode("utf-8"))
    site = root / "site-src/site.json"
    site.write_bytes(re.sub(r',\n    "downloads/(cleanlanguage-[^"]*\.zip(\.sha256)?|SHA256SUMS)"', "",
                            site.read_bytes().decode("utf-8")).encode("utf-8"))


def run(root: Path, *args: str, options: tuple[str, ...] = ()) -> subprocess.CompletedProcess:
    """The generator run on root with args, as a separate process; options go to its interpreter, after -I."""
    return subprocess.run(
        [sys.executable, "-I", *options, str(GENERATOR), "--root", str(root), *args],
        capture_output=True,
        text=True,
    )


def edit(root: Path, relative: str, old: str, new: str) -> None:
    path = root / relative
    text = path.read_text(encoding="utf-8")
    if text.count(old) != 1:
        raise AssertionError(f"{old!r} stands {text.count(old)} times in {relative}, expected 1")
    path.write_text(text.replace(old, new), encoding="utf-8")


# The sha256 of the light and dark switch of template specification 7.33 (baseline 1.6.0), computed from
# the reference page reference/install.html line 18 (761 bytes, from <button class="scheme" to </button>).
SWITCH_SHA256 = "9cbd502757bf584b5b83c5319729a9f33310682f305597b64347bc263f586f00"


def load_module(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def module_switch(path: Path) -> str:
    """SCHEME_SWITCH as a tool defines it; tools/build-site.py and tools/check-inline-code.py each hold a copy."""
    return load_module(path).SCHEME_SWITCH


SWITCH = module_switch(GENERATOR)


VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
# The start tags HTML5 allows in a head; any other start tag ends it, as text other than whitespace does.
HEAD_TAGS = {"base", "basefont", "bgsound", "link", "meta", "noframes", "noscript", "script", "style", "template", "title"}
# The elements whose content a browser with scripting on (the only case in which scheme.js runs) does not render as
# page elements (noscript, template, plaintext, the raw-text and RCDATA elements) or renders only as fallback,
# only in its control or not at all (the other elements of tools/check-install-page.py's HIDING_ELEMENTS: audio,
# canvas, datalist, meter, object, progress, rp, select and video). No switch counts as placed inside one.
ADDED_INERT = ("audio", "canvas", "datalist", "meter", "object", "progress", "rp", "select", "video")
INERT = {"noscript", "template", "script", "style", "title", "textarea", "xmp", "iframe", "noembed", "noframes", "plaintext",
         *ADDED_INERT}
# HTML separates class names by ASCII whitespace only; str.split() also splits on U+00A0 and other spaces.
ASCII_WHITESPACE = re.compile(r"[ \t\n\f\r]+")
# The header block as the generator's mast() is meant to write it, pinned here apart from the generator: only the
# values come from site.json (base path, name, tld, GitHub URL and nav pages, aria-current on the page's own entry,
# and a nav page's nav_hidden text, where its entry has one, in a span.vh after its label: NAV_HIDDEN).
MAST_BLOCK = (
    '<header class="mast"><a class="brand" href="{base}"><span class="name">{name}<span class="tld">{tld}</span></span>'
    '<span class="rule" aria-hidden="true"></span></a><nav class="nav" aria-label="Site">{items}'
    '<a href="{github}" target="_blank" rel="noopener noreferrer">GitHub<span class="vh"> (opens in a new tab)</span></a>'
    "</nav>{switch}</header>"
)
NAV_HIDDEN = '<span class="vh"> {text}</span>'
SKIP_LINK = '<a class="skip" href="#main-content">Skip to content</a>'


def class_names(value: str) -> list[str]:
    return [name for name in ASCII_WHITESPACE.split(value) if name]


def pinned_mast(config: dict, page: str, base: str) -> str:
    """MAST_BLOCK for the generated page at page (such as license/index.html), with the values site.json gives."""
    pages_by_id = {entry["id"]: entry for entry in config["pages"]}
    own = next((entry["id"] for entry in config["pages"]
                if (entry["path"] if entry["path"].endswith(".html") else entry["path"] + "index.html") == page), None)
    current = ' aria-current="page"'

    def hidden(entry: dict) -> str:
        return NAV_HIDDEN.format(text=html.escape(entry["nav_hidden"], quote=False)) if entry.get("nav_hidden") else ""

    items = "".join(
        f'<a href="{base}{pages_by_id[page_id]["path"]}"{current if page_id == own else ""}>'
        f'{html.escape(pages_by_id[page_id]["nav_label"], quote=False)}{hidden(pages_by_id[page_id])}</a>'
        for page_id in config["nav"])
    return MAST_BLOCK.format(base=base, name=config["name"], tld=config["tld"], items=items, github=config["github"],
                             switch=SWITCH)


class Placement(HTMLParser):
    """Each start tag's name, attributes (the first of 2 with the same name, as a browser reads them), open
    elements (name, classes), the element before it (name, classes) and whether it starts in html > head, the
    first head or body the page opens, before the head ends where HTML5 ends it (text other than whitespace, a
    start tag not in HEAD_TAGS, or </body>, </html> or </br>), and in lineage where its open elements start; and
    each end tag's closed element (name, classes, depth, where it starts); keyed by where the tag starts: (line,
    column), as getpos() reports. A self-closing tag leaves an element that is neither void nor in <svg> open, as
    in a browser, and class names split on ASCII whitespace only. It fails closed where it does not model HTML5: a
    start tag not in HEAD_TAGS inside <template> or <noscript> in the head ends the head, and a self-closing tag in
    <math> leaves its element open. It is not a
    full HTML5 tree builder: it models the open elements as tags nest, void elements, the slash only in <svg> and
    the head's end, so scheme_problems also holds each page's markup from <body> to the end of header.mast, byte for
    byte, to the body start tag, the skip link and MAST_BLOCK, at the start of the page's body (body: a body start
    tag in html right after the only head closes, with no element or text between them, before the head ends).
    scheme_problems pins nothing after header.mast, and about_problems only the landing page's About block; the
    committed pages rest on build-site.py --check and the generator's validator."""

    def __init__(self) -> None:
        super().__init__()
        self.open: list[tuple[str, list[str]]] = []
        self.previous: tuple[str, list[str]] | None = None
        self.heads = 0
        self.head_ended = False
        self.body: tuple[int, int] | None = None
        self.starts: dict[tuple[int, int], tuple[str, dict, list[tuple[str, list[str]]], tuple | None, bool]] = {}
        self.ends: dict[tuple[int, int], tuple[str, list[str], int, tuple[int, int]]] = {}
        self.open_at: list[tuple[int, int]] = []
        self.lineage: dict[tuple[int, int], list[tuple[int, int]]] = {}
        # The text the parser reads, in order, in upper case where the stylesheets show it so (shown_upper()), as a
        # browser shows it, and each piece as read with where its open elements start; attribute values and comments
        # are not text, but an img's alt text is, held by the img. Whether each open element's text shows in upper
        # case.
        self.text: list[str] = []
        self.text_at: list[tuple[str, list[tuple[int, int]]]] = []
        self.upper: list[bool] = []
        # The hero's narrow-width order (at 600 px and below, the hero image sits in the kicker's row, before the
        # statement), as the generator's PageScan reads it: the length of text where the first child of the first
        # div.hero-text in a section.hero ends when that child is the kicker (a p.lbl), and otherwise where that
        # div.hero-text starts (hero_start); and the index in text of the alt text of the first img in a div.hero-art
        # in a section.hero.
        self.hero_start: int | None = None
        self.kicker_end: int | None = None
        self.hero_alt: int | None = None

    def handle_starttag(self, tag: str, attrs) -> None:
        first = {name: value or "" for name, value in reversed(attrs)}
        if (tag == "body" and [name for name, _ in self.open] == ["html"] and self.heads == 1 and not self.head_ended
                and self.previous is not None and self.previous[0] == "head"):
            self.body = self.getpos()
        if tag in ("head", "body"):
            self.heads += 1
        if tag not in HEAD_TAGS and tag not in ("html", "head"):
            self.head_ended = True
        in_head = [name for name, _ in self.open] == ["html", "head"] and self.heads == 1 and not self.head_ended
        self.starts[self.getpos()] = (tag, first, list(self.open), self.previous, in_head)
        self.lineage[self.getpos()] = list(self.open_at)
        if tag == "img" and first.get("alt"):
            # A browser shows an img's alt text in its place when the image does not load: text, held by the img.
            upper = shown_upper([*self.open, (tag, class_names(first.get("class", "")))],
                                bool(self.upper) and self.upper[-1])
            self.text.append(first["alt"].upper() if upper else first["alt"])
            self.text_at.append((first["alt"], [*self.open_at, self.getpos()]))
            if (self.hero_alt is None and len(self.open) >= 2 and self.open[-1][0] == "div"
                    and "hero-art" in self.open[-1][1] and self.open[-2][0] == "section"
                    and "hero" in self.open[-2][1]):
                self.hero_alt = len(self.text) - 1
        if (self.kicker_end is None and tag == "div" and "hero-text" in class_names(first.get("class", ""))
                and self.open and self.open[-1][0] == "section" and "hero" in self.open[-1][1]):
            self.hero_start = len(self.text)
        self.previous = (tag, class_names(first.get("class", ""))) if tag in VOID else None
        if tag not in VOID:
            self.open.append((tag, class_names(first.get("class", ""))))
            self.open_at.append(self.getpos())
            self.upper.append(shown_upper(self.open, bool(self.upper) and self.upper[-1]))

    def handle_startendtag(self, tag: str, attrs) -> None:
        foreign = tag == "svg" or any(name == "svg" for name, _ in self.open)
        self.handle_starttag(tag, attrs)
        if tag not in VOID and foreign:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("body", "html", "br"):
            self.head_ended = True
        if self.open and self.open[-1][0] == tag:
            self.previous = self.open.pop()
            self.upper.pop()
            self.ends[self.getpos()] = (*self.previous, len(self.open), self.open_at.pop())
            if (self.kicker_end is None and len(self.open) >= 2 and self.open[-1][0] == "div"
                    and "hero-text" in self.open[-1][1] and self.open[-2][0] == "section"
                    and "hero" in self.open[-2][1]):
                kicker = self.previous[0] == "p" and "lbl" in self.previous[1]
                self.kicker_end = len(self.text) if kicker else self.hero_start

    def handle_data(self, data: str) -> None:
        self.text.append(data.upper() if self.upper and self.upper[-1] else data)
        self.text_at.append((data, list(self.open_at)))
        if data.strip(" \t\n\f\r") and [name for name, _ in self.open] in ([], ["html"], ["html", "head"]):
            self.head_ended = True


def position(text: str, index: int) -> tuple[int, int]:
    return text.count("\n", 0, index) + 1, index - text.rfind("\n", 0, index) - 1


def scheme_problems(page: str, text: str, base: str, config: dict) -> list[str]:
    """Specification 7.33 on 1 generated page, read as parsed elements: the scheme.js line, the only scheme.js
    load, before the stylesheets, it and every stylesheet in html > head; and the switch, the only element with
    data-scheme-toggle (scheme.js wires and shows each), once, the last child of header.mast after nav.nav, with no
    INERT ancestor; and the page's body opening with the skip link and the header.mast block, once and byte for byte
    as MAST_BLOCK pins it. The words of a link's rel are parted at ASCII whitespace only, as HTML parts them, and a
    link whose rel str.split() parts otherwise is a problem, as the generator refuses it."""
    problems = []
    parsed = Placement()
    parsed.feed(text)
    parsed.close()
    line = re.compile(r'^<script data-cfasync="false" src="' + re.escape(base)
                      + r'assets/baseline/scheme\.js\?v=[0-9]+\.[0-9]+\.[0-9]+"></script>$', re.M)
    found = list(line.finditer(text))
    loads = [at for at, (tag, attrs, *_) in parsed.starts.items() if tag == "script"
             and attrs.get("src", "").split("#", 1)[0].split("?", 1)[0] == base + "assets/baseline/scheme.js"]
    sheets = [at for at, (tag, attrs, *_) in parsed.starts.items()
              if tag == "link" and "stylesheet" in class_names(attrs.get("rel", "").lower())]
    if any(tag == "link" and class_names(attrs.get("rel", "").lower()) != attrs.get("rel", "").lower().split()
           for tag, attrs, *_ in parsed.starts.values()):
        problems.append(f"{page} holds a link whose rel holds white space other than ASCII whitespace")
    if len(found) != 1 or loads != [position(text, found[0].start())] or text.count("scheme.js") != 1:
        problems.append(f"{page} does not load scheme.js exactly once, with data-cfasync and no defer")
    elif not sheets or loads[0] > sheets[0]:
        problems.append(f"{page} loads scheme.js after the first stylesheet")
    elif not all(parsed.starts[at][4] for at in loads + sheets):
        problems.append(f"{page} loads scheme.js or a stylesheet outside html > head")
    toggles = [at for at, (_, attrs, *_) in parsed.starts.items() if "data-scheme-toggle" in attrs]
    at = text.find(SWITCH)
    _, _, around, before, _ = parsed.starts.get(position(text, at), ("", {}, [], None, False))
    around, before = around or [("", [])], before or ("", [])
    after = parsed.ends.get(position(text, at + len(SWITCH)), ("", [], -1))
    inert = any(name in INERT for start in toggles for name, _ in parsed.starts[start][2])
    if (text.count(SWITCH) != 1 or toggles != [position(text, at)] or inert
            or around[-1][0] != "header" or "mast" not in around[-1][1] or before[0] != "nav" or "nav" not in before[1]
            or after[0] != "header" or after[2] != len(around) - 1):
        problems.append(f"{page} does not end header.mast with the light and dark switch, the only element with "
                        "data-scheme-toggle, exactly once, after nav.nav, outside every element of INERT")
    block = pinned_mast(config, page, base)
    top = "<body>\n" + SKIP_LINK + "\n" + block
    if text.count(block) != 1 or text.count(top) != 1 or position(text, text.find(top)) != parsed.body:
        problems.append(f"{page} does not carry the header block once, byte for byte as MAST_BLOCK pins it, after the "
                        "skip link at the start of the page's body")
    return problems


PAGE = "site-src/pages/demo.html"
ANCHOR = "<p>This pair preserves every fact; only the style changes.</p>"
# A second working switch: scheme.js wires and shows every element with data-scheme-toggle.
TOGGLE = '<p><button class="scheme" type="button" data-scheme-toggle hidden><span class="vh">Dark mode</span></button></p>'


def inject(snippet: str):
    return lambda root: edit(root, PAGE, ANCHOR, ANCHOR + snippet)


HOME = "site-src/pages/home.html"
ABOUT_DOT = '<span class="dot" aria-hidden="true">&middot;</span>'


# The pinned template's specification, which tools/copy-baseline.py copies to .baseline/ (never served) and
# tools/check-baseline-pin.py checks against .baseline/SHA256SUMS; its section 7.24 gives the About block at base /.
SPECIFICATION = REPO_ROOT / ".baseline" / "SPECIFICATION.md"
SUMS = REPO_ROOT / ".baseline" / "SHA256SUMS"
ABOUT_HEADING = "### 7.24 About this project (landing page)"
ABOUT_MARKUP = "Markup, directly after the value paragraph's region: `"
ABOUT_START = '<p class="about">'


def specification_about(specification: Path = SPECIFICATION, sums: Path = SUMS) -> tuple[str, list[str]]:
    """The About block of section 7.24 at base /, the backtick span that opens the first line under its heading
    starting with ABOUT_MARKUP, read from .baseline/SPECIFICATION.md only when it hashes to its line in
    .baseline/SHA256SUMS; and site.json's about_paths, each of whose hrefs the block carries once. A ValueError
    names what is missing otherwise."""
    data = specification.read_bytes()
    listed = [line.split("  ", 1)[0] for line in sums.read_text(encoding="utf-8").split("\n")
              if line.endswith("  SPECIFICATION.md")]
    if listed != [hashlib.sha256(data).hexdigest()]:
        raise ValueError(".baseline/SPECIFICATION.md does not hash to its 1 line in .baseline/SHA256SUMS")
    lines = data.decode("utf-8").split("\n")
    if lines.count(ABOUT_HEADING) != 1:
        raise ValueError(f".baseline/SPECIFICATION.md does not carry the heading {ABOUT_HEADING!r} once")
    section = lines[lines.index(ABOUT_HEADING) + 1:]
    section = section[:next((at for at, line in enumerate(section) if line.startswith("#")), len(section))]
    markup = next((line[len(ABOUT_MARKUP):] for line in section if line.startswith(ABOUT_MARKUP)), "")
    if "`" not in markup:
        raise ValueError(f"section 7.24 has no line starting {ABOUT_MARKUP!r} with a closing backtick")
    block = markup.split("`", 1)[0]
    paths = json.loads((REPO_ROOT / "site-src/site.json").read_text(encoding="utf-8"))["about_paths"]
    if block.count(ABOUT_START) != 1 or any(block.count(f'href="/{path}"') != 1 for path in paths):
        raise ValueError(f"section 7.24's block does not carry {ABOUT_START} and each about_paths href once")
    return block, paths


try:
    specification_about()
except (OSError, UnicodeError, ValueError, KeyError) as error:
    print(f"test-build-site: failures:\n  - the About block of specification 7.24: {error}")
    raise SystemExit(1)


def about_block(base: str, specification: Path = SPECIFICATION, sums: Path = SUMS) -> str:
    """The landing page's whole About block of specification 7.24 at base: the region, its label and the div around
    the About row, read by specification_about() from the specification, the pinned template's SPECIFICATION.md
    unless given, apart from the generator's ABOUT_BLOCK and about_line(), with base in place of the leading / of
    each about_paths href."""
    block, paths = specification_about(specification, sums)
    for path in paths:
        block = block.replace(f'href="/{path}"', f'href="{base}{path}"')
    return block


def about_line(base: str) -> str:
    """The landing page's About row of specification 7.24 at base: the p.about element of about_block()."""
    block = about_block(base)
    start = block.index(ABOUT_START)
    return block[start:block.index("</p>", start) + len("</p>")]


ABOUT_ROW = about_line("{{base}}")
ABOUT_BLOCK = about_block("{{base}}")
LABEL = "About this project"
# The label as written and in upper case: no page source's text carries either, and the landing page's 1, in its block.
LABELS = (LABEL, LABEL.upper())
# The ancestors, outermost first, of the landing page's value region and of its About block, as (name, classes): html
# (with site.json's site_class), body, main#main-content and div.wrap, as the generator writes them around the source.
SITE_CLASS = json.loads((REPO_ROOT / "site-src/site.json").read_text(encoding="utf-8"))["site_class"]
ANCESTORS = [("html", class_names(SITE_CLASS)), ("body", []), ("main", []), ("div", ["wrap"])]
# The children of the landing page's value region, as (name, sorted classes), as the committed page orders them:
# .region shows its first child in its label column, so a value paragraph there would sit in that column.
REGION_CHILDREN = [("p", ["lbl"]), ("div", [])]


# The stylesheets every page loads, in the order the generator links them: the pinned baseline's 3, and the optional
# per-site one when it exists.
STYLESHEETS = [REPO_ROOT / "site/assets/baseline" / name for name in ("fonts.css", "palettes.css", "baseline.css")] + [
    path for path in [REPO_ROOT / "site-src/assets/site.css"] if path.exists()]
# A selector, whitespace collapsed, that matches() here and the generator's selector_matches() read: compound
# selectors, each a name or *, then .class parts, or .class parts alone, joined by descendant or child (>) combinators;
# the last may also end with the ::before or ::after pseudo-element, directly preceded by attribute parts, each a
# bracketed lower-case name with no value, or by none (the 1.18.0 stacked-table rule, table.stack td[data-th]::before).
# Both read a selector whose subject carries the :: of a pseudo-element as matching no element, by their early return,
# since a pseudo-element's generated content is not the source text the scan reads. An attribute part without that
# pseudo-element falls outside this grammar, so a text-transform rule or a listed selector that carries one fails the
# coverage check (reported as not a selector that selector_matches() reads) until the grammar is extended on purpose.
COMPOUND = r"(?:(?:[a-z][a-z0-9]*|\*)(?:\.[A-Za-z0-9_-]+)*|(?:\.[A-Za-z0-9_-]+)+)"
PSEUDO_TAIL = r"(?:(?:\[[a-z][a-z0-9-]*\])*::(?:before|after))?"
SIMPLE_SELECTOR = re.compile(rf"{COMPOUND}(?: > {COMPOUND}| {COMPOUND})*{PSEUDO_TAIL}")
# The properties that can show text in small capitals, which the label rule does not read, and what in their value
# (lower case, whitespace collapsed) fails closed: a caps keyword (small-caps, all-small-caps, petite-caps,
# all-petite-caps, titling-caps) or unicase, a small-capital OpenType feature (smcp, c2sc, pcap, c2pc, unic, titl), a
# value this cannot read (var(), env(), attr() or an escape), or a system font, which sets every font property.
CAPS_PROPERTIES = ("font", "font-variant", "font-variant-caps", "font-feature-settings")
CAPS_VALUE = re.compile(r"caps|unicase|smcp|c2sc|pcap|c2pc|unic|titl|\b(?:var|env|attr)\(|\\"
                        r"|^(?:caption|icon|menu|message-box|small-caption|status-bar)$")


def transform_rules(sheets: list[str]) -> tuple[list[tuple[str, str]], list[str]]:
    """Each selector, whitespace collapsed, of each rule in sheets (stylesheet texts) that sets text-transform, with
    the value it sets, uppercase or none, in order (comments removed, a selector list split at commas); and what this
    does not read, each a failure: a text-transform of any other value (such as full-width uppercase, var(--tt) or
    uppercase !important), a rule nested in a style rule, a text-transform in an at-rule other than @media and
    @supports, a text-transform: none inside any at-rule, and a property name in a style rule that holds a backslash
    (a CSS escape, which can spell text-transform). A rule inside @media or @supports that sets uppercase
    is read as if it always applied, which shows at least what a browser shows in upper case. Small capitals, which
    show the label in capital letters and which the label rule does not read, fail too: in any rule or at-rule (such
    as @font-face), a declaration of CAPS_PROPERTIES whose value CAPS_VALUE matches, a font-variant-caps other than
    normal, and a property name in an at-rule that holds a backslash."""
    found, unread = [], []
    for sheet in sheets:
        # The preludes of the open blocks, outermost first, and the text since the last brace.
        blocks, text = [], ""
        for piece in re.split(r"([{}])", re.sub(r"/\*.*?\*/", "", sheet, flags=re.S)):
            if piece == "{":
                if blocks and not blocks[-1].startswith("@"):
                    unread.append(f"a rule nested in the style rule {blocks[-1]!r}")
                blocks.append(" ".join(text.split()))
            elif piece == "}":
                prelude, at_rules = (blocks.pop(), blocks) if blocks else ("", [])
                for declaration in text.split(";") if prelude else []:
                    name, _, value = declaration.partition(":")
                    name, value = name.strip().lower(), " ".join(value.lower().split())
                    if prelude.startswith("@") and "\\" in name:
                        unread.append(f"a property name with an escape, {name!r}, in {prelude!r}")
                    elif name in CAPS_PROPERTIES and (CAPS_VALUE.search(value)
                                                      or (name == "font-variant-caps" and value != "normal")):
                        unread.append(f"{name}: {value} in {prelude!r}" + (f" inside {at_rules[-1]!r}"
                                                                            if at_rules else ""))
                for declaration in text.split(";") if prelude and not prelude.startswith("@") else []:
                    name, _, value = declaration.partition(":")
                    if "\\" in name:
                        # An escape can spell text-transform (text\2d transform), which the name test below misses.
                        unread.append(f"a property name with an escape, {name.strip()!r}, in {prelude!r}")
                        continue
                    if name.strip().lower() != "text-transform":
                        continue
                    value = " ".join(value.lower().split())
                    outside = [rule for rule in at_rules if not rule.lower().startswith(("@media", "@supports"))]
                    if value not in ("uppercase", "none") or outside or (at_rules and value == "none"):
                        unread.append(f"text-transform: {value} in {prelude!r}" + (f" inside {at_rules[-1]!r}"
                                                                                     if at_rules else ""))
                    else:
                        found += [(" ".join(selector.split()), value) for selector in prelude.split(",")]
            if piece in "{}":
                text = ""
            else:
                text += piece
    return found, unread


def specificity(selector: str) -> tuple[int, int]:
    """The specificity of selector, a SIMPLE_SELECTOR, as (.class parts, names other than *), counting only those
    parts: an attribute part or a pseudo-element adds nothing. shown_upper() consults this only for a selector that
    matches() matches, which carries neither."""
    return len(re.findall(r"\.[A-Za-z0-9_-]+", selector)), len(re.findall(r"(?:^|[ >])[a-z]", selector))


def shown_upper(open_elements: list[tuple[str, list[str]]], inherited: bool) -> bool:
    """Whether a browser shows the text of the last of open_elements in upper case, by the stylesheets' rules, as
    UPPERCASE and RESET give them: the matching selector of highest specificity decides, an uppercase one on a tie
    (which shows at least what a browser shows in upper case); with none matching, inherited, as its parent's."""
    upper, reset = ([specificity(selector) for selector in selectors if matches(selector, open_elements)]
                    for selectors in (UPPERCASE, RESET))
    if reset and (not upper or max(reset) > max(upper)):
        return False
    return bool(upper) or inherited


def matches(selector: str, open_elements: list[tuple[str, list[str]]]) -> bool:
    """Whether selector, a SIMPLE_SELECTOR, matches the last of open_elements, (name, classes) outermost first, given
    the others as its ancestors. A selector whose subject carries the :: of a pseudo-element matches no element, by
    the early return here, as the generator's selector_matches() also reads it: its rule styles generated content, not
    the source text the scan reads."""
    *rest, subject = selector.replace(">", " > ").split()
    if "::" in subject:
        return False
    name, *classes = subject.split(".")
    if not open_elements or name not in ("", "*", open_elements[-1][0]):
        return False
    if not set(classes) <= set(open_elements[-1][1]):
        return False
    if not rest:
        return True
    if rest[-1] == ">":
        return matches(" ".join(rest[:-1]), open_elements[:-1])
    return any(matches(" ".join(rest), open_elements[:depth]) for depth in range(len(open_elements) - 1, 0, -1))


def uppercase_coverage(listed: list[str], resets: list[str], sheets: list[str]) -> list[str]:
    """What keeps listed and resets, lists such as the generator's UPPERCASE_SELECTORS and RESET_SELECTORS, from
    naming exactly the selectors of the text-transform: uppercase and text-transform: none rules of sheets
    (stylesheet texts), each a SIMPLE_SELECTOR, and each text-transform that transform_rules() does not read."""
    rules, problems = transform_rules(sheets)
    problems = [f"the stylesheets set {problem}, which the generator does not read" for problem in problems]
    for value, given, name in (("uppercase", listed, "UPPERCASE_SELECTORS"), ("none", resets, "RESET_SELECTORS")):
        found = [selector for selector, set_to in rules if set_to == value]
        problems += [f"a text-transform: {value} rule names {selector!r}, which {name} lacks"
                     for selector in found if selector not in given]
        problems += [f"{name} names {selector!r}, which no text-transform: {value} rule names"
                     for selector in given if selector not in found]
    return problems + [f"{selector!r} is not a selector that selector_matches() reads"
                       for selector in [selector for selector, _ in rules] + listed + resets
                       if not SIMPLE_SELECTOR.fullmatch(selector)]


def label_text(joined: str) -> str:
    """joined with each character of general category Cf, each Default_Ignorable_Code_Point (the generator's
    DEFAULT_IGNORABLE ranges), each character of the install gate's ZERO_WIDTH other than U+00A0, and U+0000 deleted,
    then decomposed by NFKD (a fullwidth letter reads as its Latin letter), with each Latin small capital (named
    LATIN LETTER SMALL CAPITAL and 1 letter) read as that capital, and each character other than a letter or a
    digit (general category L or N) deleted."""
    deleted = {ord(character): None for character in set(joined)
               if unicodedata.category(character) == "Cf" or character in GATE.ZERO_WIDTH.replace("\u00a0", "") + "\0"
               or any(first <= ord(character) <= last for first, last in LOADED.DEFAULT_IGNORABLE)}
    joined = unicodedata.normalize("NFKD", joined.translate(deleted))
    read = {}
    for character in set(joined):
        name = unicodedata.name(character, "")
        if re.fullmatch(r"LATIN LETTER SMALL CAPITAL [A-Z]", name):
            read[ord(character)] = name[-1]
        elif unicodedata.category(character)[0] not in "LN":
            read[ord(character)] = None
    return joined.translate(read)


def labels(text: str) -> tuple[int, int, int, int, int]:
    """How many times the parsed text of text (attribute values and comments apart, character references decoded),
    joined across elements and read by label_text(), carries LABELS, case-sensitive, but with the text that a
    browser shows in upper case (shown_upper()) in upper case, so there in any letter case: in all of it, and twice
    in the text that shows, outside every INERT element and every element the install gate reads as hiding, first
    with an element that only aria-hidden="true" hides read as shown (a browser shows it), then with it read as
    hidden; and those 2 again as a browser with scripting off shows the page, with the content of each noscript kept
    (its hiding rules applying), as the generator's scripting_off() reads it. In every choice for the reading, each
    details without open is read closed (its content other than its first summary left out) or opened, and each
    img's alt text kept or left out (a browser shows one only when its image does not load), and each reading counts
    the most that a choice gives, its labels counted together. Each reading is also read in the hero's narrow-width
    order, as the generator reads it, with the hero image's alt text moved to the end of the kicker, or to the start
    of the hero's text when its first child is not a p.lbl (Placement.kicker_end, hero_alt), and counts the more of
    its 2 orders."""
    parsed = Placement()
    parsed.feed(text)
    parsed.close()
    whole = list(zip(parsed.text, (around for _, around in parsed.text_at)))
    orders = [list(range(len(whole)))]
    kicker, alt = parsed.kicker_end, parsed.hero_alt
    if kicker is not None and alt is not None and kicker <= alt:
        orders.append([*range(kicker), alt, *range(kicker, alt), *range(alt + 1, len(whole))])
    counts = []
    for visual, scripting in ((None, True), (True, True), (False, True), (True, False), (False, False)):
        most = 0
        for order in orders:
            reading = [whole[index] for index in order
                       if visual is None or shows(parsed, whole[index][1], visual, True, scripting)]
            # For each piece, the details that fold it and, for an alt text, its img: it shows when all of them do.
            needs = [folding(parsed, around) | ({around[-1]} if around and parsed.starts[around[-1]][0] == "img"
                                                else set()) for _, around in reading]
            options = sorted(set().union(*needs))
            for kept in itertools.product((True, False), repeat=len(options)):
                left = {option for option, keep in zip(options, kept) if not keep}
                joined = label_text("".join(read for (read, _), need in zip(reading, needs) if not need & left))
                most = max(most, sum(joined.count(label_text(label)) for label in LABELS))
        counts.append(most)
    return tuple(counts)


def folding(parsed: Placement, around: list[tuple[int, int]]) -> set[tuple[int, int]]:
    """Where each details without open starts that folds text whose open elements (and, for an img's alt text, the
    img) start at around, outermost first: it holds the text directly, or by a child other than its first summary."""
    folds = {at for at, child in zip(around, around[1:]) if closed_details(parsed, [at, child])}
    if around and parsed.starts[around[-1]][0] == "details" and "open" not in parsed.starts[around[-1]][1]:
        folds.add(around[-1])
    return folds


def shows(parsed: Placement, around: list[tuple[int, int]], visual: bool = False, opened: bool = False,
          scripting: bool = True) -> bool:
    """Whether text whose open elements start at around, outermost first, shows: no INERT element (with scripting
    off, no INERT element but noscript, whose content a browser then renders, and which then hides only by its
    attributes, read as on a span), no element the install gate reads as hiding (given visual, with its aria-hidden
    attribute left out, since aria-hidden="true" hides an element from assistive technology only) and, unless opened
    (a reader opens every details), no details without open (directly, or by a child other than its first summary)
    holds it."""
    return not (any(parsed.starts[at][0] in (INERT if scripting else INERT - {"noscript"})
                    or IS_HIDING("span" if not scripting and parsed.starts[at][0] == "noscript"
                                 else parsed.starts[at][0],
                                 {name: value for name, value in parsed.starts[at][1].items()
                                  if not (visual and name == "aria-hidden")})
                    for at in around)
                or (not opened and closed_details(parsed, around))
                or (not opened and around and parsed.starts[around[-1]][0] == "details"
                    and "open" not in parsed.starts[around[-1]][1]))


# The install gate as the generator reads it, by its own install_gate(), from the same source bytes and never from
# cached bytecode: the hiding reader its value paragraph rule applies and the ZERO_WIDTH its label rule deletes. A gate
# the generator cannot read fails this test with exit 1, rather than stopping it with a traceback.
LOADED = load_module(GENERATOR)
try:
    GATE = LOADED.install_gate()
except LOADED.Unreadable as error:
    print(f"test-build-site: failures:\n  - the install gate, read by the generator's install_gate(): {error}")
    raise SystemExit(1)
IS_HIDING = GATE.is_hiding_element
# The selectors of the rules that set text-transform to uppercase and to none, read from the stylesheets themselves,
# apart from the generator's UPPERCASE_SELECTORS and RESET_SELECTORS (check_uppercase_selectors() compares them). A
# stylesheet that cannot be read fails this test with exit 1, rather than stopping it with a traceback.
try:
    RULES = transform_rules([path.read_text(encoding="utf-8") for path in STYLESHEETS])[0]
except (OSError, UnicodeError) as error:
    print(f"test-build-site: failures:\n  - the stylesheets every page loads: {error}")
    raise SystemExit(1)
UPPERCASE = [selector for selector, value in RULES if value == "uppercase"]
RESET = [selector for selector, value in RULES if value == "none"]
# The baseline version that the pages' ?v= tokens carry, read from .baseline/pin.toml by the generator's own
# load_pin(). A case that writes the current version writes this one, so a move of the baseline needs no edit here; a
# pin the generator cannot read fails this test with exit 1, rather than with a traceback.
try:
    BASELINE = LOADED.load_pin(REPO_ROOT)[0]
except LOADED.Unreadable as error:
    print(f"test-build-site: failures:\n  - the baseline version, read by the generator's load_pin(): {error}")
    raise SystemExit(1)
# The ?v= tokens that start with a digit and that this file keeps as literals on purpose, with the reason for each;
# none at present. check_version_literals() refuses any other, so that no case carries a baseline version that goes
# stale at a move.
KEPT_TOKENS: dict[str, str] = {}
VERSION_LITERAL = re.compile(r"\?v=[0-9][^\"'\s<>]*")


def closed_details(parsed: Placement, path: list[tuple[int, int]]) -> bool:
    """Whether the element whose ancestors and own start are path, outermost first, is hidden by a details without
    open: it or an ancestor is a child of one other than its first summary child, as the install gate's PageParser
    reads it."""
    for at, child in zip(path, path[1:]):
        tag, attrs, *_ = parsed.starts[at]
        if tag == "details" and "open" not in attrs:
            summaries = sorted(start for start, (name, *_) in parsed.starts.items()
                               if name == "summary" and parsed.lineage[start] == [*parsed.lineage[at], at])
            if summaries[:1] != [child]:
                return True
    return False


def about_problems(page: str, text: str, base: str) -> list[str]:
    """The About block of specification 7.24, which the generator writes: on the landing page, exactly 1 p.value,
    with no INERT ancestor, not hidden by itself or by an ancestor as tools/check-install-page.py reads hiding (its
    is_hiding_element(), and a details without open outside its first summary child), holding no element but an a
    with no attribute but href or an em with no attribute and no character but those of VALUE_SPACES, VALUE_SIGNS
    and VALUE_CATEGORIES after NFC, with at least 1 letter, no dot span followed directly
    by a link (the 1.6.1 markup, refused apart from about_line()), and the whole About block once, byte for byte,
    starting where the end tag of that paragraph's region (the div.region nearest it among its open elements) ends,
    the region and the block each with exactly the ancestors ANCESTORS, the region holding exactly REGION_CHILDREN
    (a p.lbl whose text that shows, aria-hidden and alt text apart, holds a letter or a digit, then the div that
    holds the
    p.value) and no text directly, its row the only parsed element whose classes include about, and the page's
    text, and its text that shows in both readings with scripting on and off, each carrying LABELS once, inside the
    block, in either hero order (labels(): with the block's label taken out, none; in any letter case where
    shown_upper() reads upper case); on
    any other page, no such element, with an INERT ancestor or not, and no LABELS in its text.
    Of the stylesheets' rules it models only the install gate's HIDING_CLASSES, the rules that set text-transform
    (shown_upper(), through labels()) and the hero's narrow-width order (labels()); it does not model any other
    stylesheet rule, such as one that hides or moves an element by a descendant selector, or a hidden attribute
    that HTML5 copies from a stray body or html start tag onto the page's body or html element. The generator
    refuses such a start tag in a page source, and any page source outside the page source grammar, on which its
    parser and a browser read the same tokens (no raw-text or escapable raw-text element, whose content a browser can
    read as markup inside math or svg, among them); and it refuses a math start tag in a page source or page and any
    <svg other than the switch in a page."""
    parsed = Placement()
    parsed.feed(text)
    parsed.close()
    abouts = [at for at, (_, attrs, *_) in parsed.starts.items() if "about" in class_names(attrs.get("class", ""))]
    if page != "index.html":
        if abouts:
            return [f"{page} carries About markup, which only the landing page's About block may"]
        if any(labels(text)):
            return [f"{page} carries the About block's label in its text; only the landing page's About block may"]
        return []
    values = [at for at, (tag, attrs, *_) in parsed.starts.items()
              if tag == "p" and "value" in class_names(attrs.get("class", ""))]
    if len(values) != 1:
        return [f"{page} carries {len(values)} p.value elements; exactly 1 is required (specification 7.24)"]
    if any(name in INERT for name, _ in parsed.starts[values[0]][2]):
        return [f"{page} carries its value paragraph inside an element of INERT (specification 7.24)"]
    path = [*parsed.lineage[values[0]], values[0]]
    if any(IS_HIDING(*parsed.starts[at][:2]) for at in path) or closed_details(parsed, path):
        return [f"{page} carries its value paragraph hidden, by itself or by an ancestor (specification 7.24)"]
    # Its content is pinned: no element but an a with no attribute but href or an em with no attribute, and text of
    # VALUE_CATEGORIES and VALUE_SPACES only after NFC, with at least 1 letter.
    inside = [start for at, start in parsed.starts.items() if values[0] in parsed.lineage[at]]
    text_in = unicodedata.normalize("NFC", "".join(data for data, around in parsed.text_at if values[0] in around))
    if (any(tag not in ("a", "em") or set(attrs) - ({"href"} if tag == "a" else set()) for tag, attrs, *_ in inside)
            or any(character not in VALUE_SPACES + VALUE_SIGNS
                   and unicodedata.category(character) not in VALUE_CATEGORIES for character in text_in)
            or not any(unicodedata.category(character) in ("Lu", "Ll", "Lt") for character in text_in)):
        return [f"{page} carries its value paragraph with markup or text outside its pin (specification 7.24)"]
    if "&middot;</span><a" in text:
        return [f"{page} carries an About row dot with no space after it, the 1.6.1 markup (specification 7.24)"]
    block = about_block(base)
    at = text.find(block)
    # The end tag that ends where the block starts, as the generator's END_TAG reads it: </div>, its name in any ASCII
    # letter case, with ASCII whitespace before its > if any.
    closing = re.search(r"</[dD][iI][vV][ \t\n\f\r]*>\Z", text[:at]) if text.count(block) == 1 else None
    if closing is None:
        return [f"{page} lacks the whole About block once, byte for byte, right after a div end tag (specification 7.24)"]
    region = parsed.ends.get(position(text, closing.start()))
    nearest = [ancestor for ancestor in parsed.lineage[values[0]] if parsed.starts[ancestor][0] == "div"
               and "region" in class_names(parsed.starts[ancestor][1].get("class", ""))][-1:]
    if region is None or [region[3]] != nearest:
        return [f"{page} carries its About block other than directly after the value paragraph's region (specification 7.24)"]
    if parsed.starts[nearest[0]][2] != ANCESTORS or parsed.starts[position(text, at)][2] != ANCESTORS:
        return [f"{page} carries its value region or its About block with ancestors other than html, body, main and "
                "div.wrap (specification 7.24)"]
    # The value region holds exactly REGION_CHILDREN, as the committed landing page does: a p.lbl whose text that
    # shows (aria-hidden apart) holds a letter or a digit, then the div that holds the p.value, and no text directly.
    inner = [*parsed.lineage[nearest[0]], nearest[0]]
    children = [at for at in parsed.starts if parsed.lineage[at] == inner]
    # Text, not an img's alt text (held by the img), which a browser shows only when the image does not load.
    label_shown = "".join(data for data, around in parsed.text_at if children and children[0] in around
                          and parsed.starts[around[-1]][0] != "img" and shows(parsed, around, True))
    if (any(data.strip(" \t\n\f\r") for data, around in parsed.text_at if around == inner)
            or [(parsed.starts[at][0], sorted(set(class_names(parsed.starts[at][1].get("class", "")))))
                for at in children] != REGION_CHILDREN
            or children[1] not in parsed.lineage[values[0]] or not label_text(label_shown)):
        return [f"{page} carries its value region with text or children other than a p.lbl with text that shows, "
                "then the div that holds its value paragraph"]
    if len(abouts) != 1:
        return [f"{page} carries About markup outside its About block (specification 7.24)"]
    if labels(text) != (1,) * 5 or any(labels(text.replace(block, block.replace(f">{LABEL}<", "><", 1), 1))):
        return [f"{page} carries the About block's label in its text other than once, inside its About block "
                "(specification 7.24)"]
    return []


def set_page(root: Path, page_id: str, **changes) -> None:
    """Change (or with None, remove) fields of 1 page entry in site.json."""
    path = root / "site-src" / "site.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for page in data["pages"]:
        if page["id"] == page_id:
            for key, value in changes.items():
                if value is None:
                    page.pop(key, None)
                else:
                    page[key] = value
    path.write_text(json.dumps(data), encoding="utf-8")


def staged(root: Path) -> None:
    """Set the base to /draft/ and exclude the draft's home page from the sitemap, as the draft branch would."""
    path = root / "site-src" / "site.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["base"] = "/draft/"
    path.write_text(json.dumps(data), encoding="utf-8")
    exclude_draft_home(root)


def exclude_draft_home(root: Path) -> None:
    """Write draft/index.html, the draft's home page, once into the exclude list of the copy's
    tools/sitemap-config.json, as the draft branch does: the exclusion that the generator's check_sitemap_exclusion()
    requires at base /draft/."""
    path = root / "tools" / "sitemap-config.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["exclude"] = [entry for entry in data["exclude"] if entry != "draft/index.html"] + ["draft/index.html"]
    path.write_text(json.dumps(data), encoding="utf-8")


def set_release(root: Path, **changes: str) -> None:
    path = root / "site-src" / "release.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data.update(changes)
    path.write_text(json.dumps(data), encoding="utf-8")


REFUSALS = [
    ("an en dash", inject("<p>pages 1\u20132</p>")),
    ("an em dash", inject("<p>a pause\u2014here</p>")),
    ("an inline style attribute", inject('<p style="color: red">x</p>')),
    ("a style element", inject("<style>p { color: red; }</style>")),
    ("an inline script", inject("<script>alert(1)</script>")),
    ("a second light and dark switch", inject(SWITCH)),
    ("a second element with data-scheme-toggle, a button in the content", inject(TOGGLE)),
    ("a second element with data-scheme-toggle in upper case", inject('<div DATA-SCHEME-TOGGLE hidden></div>')),
    ("a later stylesheet in the body", inject('<link rel="stylesheet" href="{{base}}assets/baseline/baseline.css?v=' + BASELINE + '">')),
    ("a stylesheet in upper case in the body", inject('<LINK REL="stylesheet" HREF="{{base}}assets/baseline/baseline.css?v=' + BASELINE + '">')),
    ("a bare svg outside the switch", inject("<svg></svg>")),
    ("an upper-case SVG outside the switch", inject("<SVG></SVG>")),
    ("a second scheme.js load in another spelling",
        inject('<SCRIPT SRC="{{base}}assets/baseline/sch&#101;me.js?v=' + BASELINE + '" defer></SCRIPT>')),
    ("a second scheme.js load as the first of 2 src attributes", inject(
        '<SCRIPT SRC="{{base}}assets/baseline/sch&#101;me.js?v=' + BASELINE + '" src="{{base}}assets/baseline/copy.js?v=' + BASELINE + '" defer></SCRIPT>')),
    ("an attribute repeated on any other tag", inject('<p class="lead" class="x">x</p>')),
    ("a link to the pinned build tool, which is never served",
        inject('<p><a href="/.baseline/check_palette.py">palette gate</a></p>')),
    ("a module script", inject('<script type="module">alert(1)</script>')),
    ("an on* handler", inject('<p onclick="x()">x</p>')),
    ("what this is framing", inject("<p>What this is not: a filter.</p>")),
    ("what this is framing with a character reference", inject("<p>What&#32;this is not: a filter.</p>")),
    ("an em dash as a character reference", inject("<p>x &mdash; y</p>")),
    ("a second h1", inject("<h1>Another</h1>")),
    ("a duplicate id", inject('<p id="watch">again</p>')),
    ("an unknown token", inject("<p>{{nonsense}}</p>")),
    ("a malformed token", inject("<p>{{ base }}</p>")),
    ("a root asset that is neither generated nor pinned", inject('<img src="/favicon.svg" alt="">')),
    ("a relative link", inject('<p><a href="install/">relative</a></p>')),
    ("an external link without target", inject('<p><a href="https://example.org/">x<span class="vh"> (opens in a new tab)</span></a></p>')),
    ("an external link without the new-tab text", inject('<p><a href="https://example.org/" target="_blank" rel="noopener noreferrer">x</a></p>')),
    ("an external image", inject('<img src="https://example.org/x.png" alt="">')),
    ("a JSON-LD block on a noindex page", lambda root: edit(
        root, "site-src/pages/404.html", "</h1>", '</h1><script type="application/ld+json">{}</script>')),
    ("a page with no modified date", lambda root: set_page(root, "demo", modified=None)),
    ("a static file that is also generated", lambda root: edit(
        root, "site-src/site.json", '"robots.txt",', '"robots.txt", "404.html",')),
    ("an in-page link with no target", inject('<p><a href="#nowhere">x</a></p>')),
    ("a link to a page that is not generated", inject('<p><a href="{{base}}nope/">x</a></p>')),
    ("a link to an anchor the target lacks", inject('<p><a href="{{base}}install/#nowhere">x</a></p>')),
    # A browser with scripting on renders no markup inside noscript: an h1 or a link target there is not present.
    ("the only h1 inside noscript", lambda root: (
        edit(root, PAGE, "<h1>", "<noscript><h1>"), edit(root, PAGE, "</h1>", "</h1></noscript>"))),
    ("an in-page link whose only target is inside noscript",
        inject('<noscript><p id="inert-target">x</p></noscript><p><a href="#inert-target">x</a></p>')),
    ("a link to an anchor the target page has only inside noscript", lambda root: (
        edit(root, "site-src/pages/install.html", 'id="where">', 'id="where"><noscript><span id="inert-anchor"></span></noscript>'),
        inject('<p><a href="{{base}}install/#inert-anchor">x</a></p>')(root),
    )),
    ("an allowlisted root link to a missing file", lambda root: (
        edit(root, "site-src/site.json", '"/downloads/cleanlanguage-instructions-8k.md"', '"/downloads/cleanlanguage-instructions-8k.md", "/downloads/gone.md"'),
        inject('<p><a href="/downloads/gone.md">x</a></p>')(root),
    )),
    ("release.json disagrees with SKILL.md", lambda root: set_release(root, version="1.0.99", tag="v1.0.99")),
    ("release.json tag is not v<version>", lambda root: set_release(root, tag="1.0.14")),
    ("release.json checksum is malformed", lambda root: set_release(root, checksum="abc")),
    ("unsupported Markdown in examples.md", lambda root: edit(
        root, "cleanlanguage/skills/cleanlanguage/references/examples.md",
        "The vendor contract expires on 31 March.", "The **vendor** contract expires on 31 March.")),
    ("commentary for a section examples.md lacks", lambda root: edit(
        root, "site-src/examples-commentary.json", '"Incident status":', '"Incident report":')),
    ("a Preferred block with no example before it", lambda root: edit(
        root, "cleanlanguage/skills/cleanlanguage/references/examples.md", "### Weak\n\nThe team has been", "### Preferred\n\nThe team has been")),
    ("the sitemap config still excludes the removed draft holding page", exclude_draft_home),
    ("an extra closing div (the reference demo's defect)", lambda root: edit(
        root, PAGE, "untested recovery path.</p></div></div>", "untested recovery path.</p></div></div></div>")),
    ("an unclosed div", inject('<div class="callout"><p>x</p>')),
    ("content after .doc closes", lambda root: edit(
        root, PAGE, "without a pasted prompt.</p>\n</div>\n", "without a pasted prompt.</p>\n</div>\n<p>after the document</p>\n")),
    ("code-tag text inside the prompt (the reference demo's defect)", lambda root: edit(
        root, PAGE, "hidden>Copy</button>First, read", "hidden>Copy</button>&lt;code id=&quot;demo-prompt&quot;&gt;First, read")),
    ("a static aria-current=true mark", inject('<p><a href="#watch" aria-current="true">x</a></p>')),
    ("an inner page linking the Licence page", inject('<p><a href="{{base}}license/">x</a></p>')),
    ("an inner page linking the Disclosure page", inject('<p><a href="{{base}}disclosure/#d-1">x</a></p>')),
    ("a baseline asset the pin does not list", inject('<img src="{{base}}assets/baseline/logos/missing.svg" alt="">')),
    ("a picture under images/icons/ that is no icon of the site",
        inject('<img src="{{base}}images/icons/cleanlanguage-medal-art.png" alt="">')),
    ("a checklist group that is not 1 bullet list", lambda root: edit(
        root, "cleanlanguage/skills/cleanlanguage/references/qa-checklist.md", "## Tone\n\n", "## Tone\n\nA paragraph.\n\n")),
    ("a list rail with fewer than 2 sections", lambda root: edit(
        root, "site-src/site.json", '"source": "404.html", ', '"source": "404.html", "rail": "list", ')),
    ("the install page linking an anchor /use/ lacks", lambda root: edit(
        root, "site-src/pages/install.html", "one file to add.</p>",
        'one file to add. <a href="{{base}}use/#gemini-test">x</a></p>')),
]


# Refusals that only a staged base can raise: the base path is a folder, so a root link leaves it.
STAGED_REFUSALS = [
    ("a root link outside the staged base", inject('<p><a href="/install/">live page</a></p>')),
    ("a JSON-LD block on a draft page", inject('<script type="application/ld+json">{}</script>')),
    ("the staged sitemap config no longer excludes the draft home page", lambda root: edit(
        root, "tools/sitemap-config.json", ', "draft/index.html"', "")),
]


# The generator writes the About block of 7.24 itself, so a page source with About markup of its own, or a landing
# page source whose value paragraph gives it no single, live place, is refused before the output is read.
CLASS_RULE = "an element whose classes include about; the generator writes the About block"
VALUE_RULE = "the landing page source must carry exactly 1 p.value"
REGION_RULE = "the value paragraph has no enclosing div.region"
# The generator writes each page's html, head and body, so a page source may carry none: HTML5 copies the attributes
# of a stray html or body start tag, such as hidden, onto the page's own. Nor may it carry a frameset start tag, which
# tools/check-install-page.py reads as hiding the whole page.
DOCUMENT_RULE = "the generator writes the page's html, head and body"
# Inside math, a browser can read a title or textarea's content as markup, which the generator's parser reads as text.
MATH_RULE = "; inside math, a browser can read"
# The generator reads each page again for a math start tag, as its parser reads it.
PAGE_MATH_RULE = "a <math> start tag in the page"
# Markup outside the page source grammar, on which the generator's parser and a browser read the same tokens: a < in
# text, a comment whose text holds <, > or --, an attribute value holding < or >, a raw-text or escapable raw-text
# element, template, a CDATA section, a processing instruction or a DOCTYPE.
GRAMMAR_RULE = "a page source holds only markup on which Python's parser and a browser read the same tokens"
# A start tag outside the generator's SOURCE_ELEMENTS, such as select or input, at which a browser ends an open select
# and places what follows outside it; and a noscript inside a noscript, which a browser with scripting on ends at the
# inner one's end tag. Each can move the value paragraph out of the first summary of a closed details as a browser
# reads it, while the parser reads it inside.
ELEMENT_RULE = "a page source carries only the elements of SOURCE_ELEMENTS"
NOSCRIPT_RULE = "a <noscript> start tag inside a noscript"
# An attribute name outside the generator's SOURCE_ATTRIBUTES, such as name, at which a browser closes all but 1 open
# details of a name group, or open, inert or popover; and an end tag of an element outside SOURCE_ELEMENTS, such as
# </br>, which a browser reads as a br start tag and moves to before a table it is directly inside.
ATTRIBUTE_RULE = "a page source carries only the attributes of SOURCE_ATTRIBUTES"
END_TAG_RULE = "an end tag in a page source names an element of SOURCE_ELEMENTS"
# The generator's page source tree rules: a summary only as the first element child of a details, since a browser
# moves an earlier summary inside a p or a table in a closed details out to be the details' first summary, hiding the
# value paragraph in the next one; and no start tag or text at which a browser ends an open p, heading, li, a or button,
# or that it moves out of a table part or ignores outside one, where the parser reads it as written.
SUMMARY_RULE = "a summary is allowed only as the first element child of a details"
P_RULE = "start tag inside an open p at"
HEADING_RULE = "a browser ends the heading there"
LI_RULE = "a <li> start tag inside an open li"
TABLE_RULE = "a table holds only caption, thead and tbody"
TABLE_TEXT_RULE = "text other than whitespace directly inside a"
# The About block's label in a page source's text: the generator writes it, in the block, on the landing page only.
LABEL_RULE = "the About block's label in the page source's text"
# Characters the label rule deletes beyond the install gate's ZERO_WIDTH and U+0000: the format characters (Cf)
# U+2061, U+2063, U+180E and U+E0020, and the default-ignorable U+034F and U+FE0F (Mn).
LABEL_IGNORED = ("\u2061", "\u2063", "\u180e", "\U000e0020", "\u034f", "\ufe0f")
VALUE = '<p class="value">'
VALUE_REGION = '<div class="region" id="what-it-fixes">'
VALUE_END = "outside its aim.</p></div></div>"
# The value paragraph holds markup or text outside its pin: it may hold no element but an a
# with no attribute but href or an em with no attribute, and no character but those of VALUE_SPACES (the ordinary
# space, U+0009, U+000A, U+000D and U+00A0) and VALUE_CATEGORIES (letters, decimal digits, punctuation, and currency
# and math symbols, apart from the generator's own lists), with at least 1 letter.
VALUE_PIN_RULE = "the value paragraph holds markup or text outside its pin"
VALUE_CATEGORIES = {"Lu", "Ll", "Lt", "Nd", "Pc", "Pd", "Ps", "Pe", "Pi", "Pf", "Po", "Sc", "Sm"}
VALUE_SPACES = " \t\n\r\u00a0"
# The pin also admits these visible signs by name: the copyright, registered, trade mark and service mark signs, the
# degree sign, the superscript digits, and every character named VULGAR FRACTION.
VALUE_SIGNS = ("\u00a9\u00ae\u2122\u2120\u00b0\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079"
               "\u00bc\u00bd\u00be\u2150\u2151\u2152\u2153\u2154\u2155\u2156\u2157\u2158\u2159\u215a\u215b\u215c"
               "\u215d\u215e\u2189")
# A page source carries no hidden=until-found, and no text in a details before its summary.
UNTIL_FOUND_RULE = "a browser shows the content of an element with hidden=until-found"
SUMMARY_ORDER_RULE = "a browser shows a details' summary before the rest of its content"
# A table's children in the order a browser shows them, and at most 1 hero on a page.
TABLE_ORDER_RULE = "a browser shows a table's caption first and its thead before its tbody"
HEROES_RULE = "a page source carries at most 1 hero"
LOGO = "{{base}}images/icons/cleanlanguage-medal.webp"
# A page source carries no class name outside the generator's SOURCE_CLASSES, and the value paragraph's region none
# outside VALUE_REGION_CLASSES; nor may a page source (with_about()) or a page (validate()) carry a bidi formatting
# character, each refused by its own message.
CLASS_PIN_RULE = "a page source carries only the class names of SOURCE_CLASSES"
REGION_CLASS_RULE = "there a page source carries only the class names of VALUE_REGION_CLASSES"
# The value paragraph's region holds other than its committed children: a p.lbl with text
# that shows, then the div that holds the p.value, and no text; .region shows its first child in its label column.
# The source cases match the part of the message that only with_about() writes (it names where the region starts),
# since validate() refuses the same built page; validate()'s cases match the reason both give.
REGION_CHILDREN_RULE = "the value paragraph's region at line"
REGION_PIN_RULE = "so it holds only a p.lbl with text that shows, then the div that holds the p.value"
REGION_LABEL = '<p class="lbl">What it gives you</p>'
# A class name of VALUE_REGION_CLASSES away from its 1 place in the value region: region only
# on the region, lbl only on its label and value only on the p.value, since .region sets display: grid.
REGION_PLACE_RULE = "is away from its place in the value paragraph's region"
# A class of the generator's PLACED_CLASSES, which a stylesheet rule uses to place an element out of its source order,
# outside the place the committed sources use it; an element of PLACED_CHILDREN whose children are outside their
# order; a hero image whose alt text is not site.json's logo_alt; and a class that only the generator's rail carries.
PLACED_RULE = "is outside its pinned place"
DATA_COPY_RULE = "outside the copy button's pinned form"
# The refusal of the class name copy names both pinned forms of the copy button: the place that the generator's
# PLACED_CLASSES gives, then the second form with each condition of its copy_beside_code() (COPY_BESIDE_PLACE).
COPY_PLACE_RULE = ("carries it only on button.copy with hidden, first inside pre.hascopy, or, as copy_beside_code() "
                   "reads its second form, on button.copy with hidden that holds only the text Copy and no element, "
                   "last inside pre.oneline or pre.asktext, which holds no text other than whitespace directly and "
                   "exactly 2 children, a code and then the button, whose data-copy value is that code's id, the pre "
                   "inside an element with the class name choices (PLACED_CLASSES)")
ORDER_RULE = "holds text or children outside its pinned order"
HERO_ALT_RULE = "has an alt text other than site.json's logo_alt"
RAIL_RULE = "which only the rail the generator writes at <!--rail--> carries"
RAILS_RULE = "more than 1 <!--rail-->"
HERO_KICKER = '<p class="lbl gold">A skill you install in your AI assistant.</p>'
HERO_ALT = 'alt="A document with a check mark and a pen, the CleanLanguage mark"'
HERO_STATEMENT = '<h1 class="statement">Precise, direct, natural <em>AI writing.</em></h1>'
BIDI_RULE = "the page source holds a bidi formatting character, U+"
PAGE_BIDI_RULE = "the page holds a bidi formatting character, U+"
BIDI = "\u061c\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"
# Text that a browser shows as nothing: U+200B, a soft hyphen, U+2060, U+034F, a space, U+00A0 and U+200D.
INVISIBLE = "&#8203;&shy;\u2060\u034f &nbsp;\u200d"
# The label in mixed case, which a stylesheet that sets text-transform: uppercase shows as the label in upper case.
MIXED_LABEL = "About This Project"
LABEL_TH = f"<table><caption>c</caption><thead><tr><th>{MIXED_LABEL}</th></tr></thead></table>"
# Wrappers around the value paragraph that tools/check-install-page.py reads as hiding it, and wrappers it reads as
# showing it, by is_hiding_element() and, for details, as its PageParser reads one: (name, start, end).
HIDING_WRAPPERS = [
    ("an inert div", "<div inert>", "</div>"),
    ('a div with aria-hidden="true"', '<div aria-hidden="true">', "</div>"),
    ('a div with aria-hidden="TRUE"', '<div aria-hidden="TRUE">', "</div>"),
    ("a div with popover", "<div popover>", "</div>"),
    ('a div with popover="manual"', '<div popover="manual">', "</div>"),
    ("a dialog without open", "<dialog>", "</dialog>"),
    ("a dialog with open and popover", "<dialog open popover>", "</dialog>"),
    ("a details without open", "<details>", "</details>"),
    ("a details without open, after its first summary", "<details><summary>x</summary>", "</details>"),
    # A browser, and the install gate, read the first of 2 attributes with the same name.
    ('a div with aria-hidden="true" before aria-hidden="false"', '<div aria-hidden="true" aria-hidden="false">',
     "</div>"),
] + [(f"a div with the {name} class", f'<div class="{name}">', "</div>")
     for name in ("vh", "visually-hidden", "only-dark", "skip")]
SHOWING_WRAPPERS = [
    ('a div with aria-hidden="false"', '<div aria-hidden="false">', "</div>"),
    ("a dialog with open", "<dialog open>", "</dialog>"),
    ("a details with open", "<details open>", "</details>"),
    ("a div with the vh-x class", '<div class="vh-x">', "</div>"),
    ("the first summary of a details without open", "<details><summary>", "</summary></details>"),
    # A details without open stops hiding at its end tag: a div after one, and the value paragraph in it, show.
    ("a div after a closed details without open", "<details><summary></summary></details><div>", "</div>"),
]


def wrapper_rule(start: str) -> str:
    """The rule by which the generator refuses a landing page source with start around the value paragraph: no dialog
    (SOURCE_ELEMENTS), no inert, popover or open attribute (SOURCE_ATTRIBUTES), and otherwise the value paragraph's."""
    if start.startswith("<dialog"):
        return ELEMENT_RULE
    if re.search(r"[ \t](?:inert|popover|open)\b", start):
        return ATTRIBUTE_RULE
    return VALUE_RULE


def after_value(snippet: str):
    """Put snippet in the landing page's source directly after the end tag of the value paragraph's region."""
    return lambda root: edit(root, HOME, VALUE_END, VALUE_END + snippet)


def wrap_value(start: str, end: str):
    """Wrap the landing page's value paragraph in start and end."""
    return lambda root: (edit(root, HOME, VALUE, start + VALUE),
                         edit(root, HOME, VALUE_END, VALUE_END.replace("</p>", "</p>" + end, 1)))


def wrap_value_content(start: str, end: str):
    """Wrap the whole content of the landing page's value paragraph, its link included, in start and end."""
    return lambda root: (edit(root, HOME, VALUE, VALUE + start),
                         edit(root, HOME, VALUE_END, VALUE_END.replace("</p>", end + "</p>", 1)))


def value_content(content: str):
    """Put content in place of the whole content of the landing page's value paragraph."""
    def apply(root: Path) -> None:
        path = root / HOME
        text = path.read_text(encoding="utf-8")
        start = text.index(VALUE) + len(VALUE)
        path.write_text(text[:start] + content + text[text.index("</p>", start):], encoding="utf-8")
    return apply


def at_end(snippet: str):
    """Put snippet at the end of the demo page's source, where the generator's own markup follows it."""
    def apply(root: Path) -> None:
        path = root / PAGE
        path.write_text(path.read_text(encoding="utf-8") + snippet, encoding="utf-8")
    return apply


SOURCE_REFUSALS = [
    ("the whole About block put back in home.html", after_value(ABOUT_BLOCK), CLASS_RULE),
    ("the About row alone put back in home.html", after_value(ABOUT_ROW), CLASS_RULE),
    ("an about class added to the intro paragraph in home.html", lambda root: edit(
        root, HOME, '<p class="intro">', '<p class="intro about">'), CLASS_RULE),
    ("an about class in single quotes inside noscript in home.html",
        after_value("<noscript><p class='x about'>x</p></noscript>"), CLASS_RULE),
    ("an About row on an inner page", inject('<p class="about"><a href="{{base}}install/">Install</a></p>'), CLASS_RULE),
    ("an About row with an unquoted class on an inner page",
        inject('<p class=about><a href="{{base}}install/">Install</a></p>'), CLASS_RULE),
    ("an About row with a single-quoted class on an inner page",
        inject("<p class='about'><a href=\"{{base}}install/\">Install</a></p>"), CLASS_RULE),
    ("an About row with 2 classes on an inner page",
        inject('<p class="about x"><a href="{{base}}install/">Install</a></p>'), CLASS_RULE),
    ("an About row with 2 classes inside noscript on an inner page",
        inject('<noscript><p class="about x"><a href="{{base}}install/">Install</a></p></noscript>'), CLASS_RULE),
    ("a second p.value in the hero", lambda root: edit(
        root, HOME, '<div class="hero-text">', '<div class="hero-text"><p class="value">x</p>'), VALUE_RULE),
    ("a second p.value in its own region after the value region",
        after_value('<div class="region"><p class="value">x</p></div>'), VALUE_RULE),
    ("a second p.value that carries a hidden attribute", after_value('<p class="value" hidden>x</p>'), VALUE_RULE),
    ("a second p.value region inside a hidden div",
        after_value('<div hidden><div class="region"><p class="value">x</p></div></div>'), VALUE_RULE),
    ("a second p.value region inside noscript",
        after_value('<noscript><div class="region"><p class="value">x</p></div></noscript>'), VALUE_RULE),
    ("no p.value", lambda root: edit(root, HOME, VALUE, '<p class="lead">'), VALUE_RULE),
    ("the value paragraph inside noscript", wrap_value("<noscript>", "</noscript>"), VALUE_RULE),
    ("the value paragraph inside canvas", wrap_value("<canvas>", "</canvas>"), ELEMENT_RULE),
    # The until-found rule refuses these before the value paragraph rule reads them as hidden.
    ("the value paragraph inside a div with hidden=until-found", wrap_value('<div hidden="until-found">', "</div>"),
        UNTIL_FOUND_RULE),
    ("the value paragraph with a hidden attribute", lambda root: edit(root, HOME, VALUE, '<p class="value" hidden>'),
        VALUE_RULE),
    ("the value paragraph with hidden=until-found", lambda root: edit(
        root, HOME, VALUE, '<p class="value" hidden="until-found">'), UNTIL_FOUND_RULE),
    ("the value paragraph's region with a hidden attribute", lambda root: edit(
        root, HOME, VALUE_REGION, VALUE_REGION.replace(">", " hidden>")), VALUE_RULE),
    ("a p.value with no region", lambda root: edit(root, HOME, VALUE_REGION, '<div id="what-it-fixes">'), REGION_RULE),
    ("a p.value whose nearest region is a section", lambda root: (
        edit(root, HOME, VALUE_REGION, '<section class="region" id="what-it-fixes">'),
        edit(root, HOME, VALUE_END, VALUE_END[:-len("</div>")] + "</section>")), REGION_RULE),
    # A checksum close to the placeholder read from release.json is reported as its own.
    ("release.json checksum close to the zero placeholder", lambda root: set_release(root, checksum="0" * 63 + "1"),
        "site-src/release.json checksum " + "0" * 63 + "1 is not the zero placeholder but has 63 of its 64 digits 0"),
    ("the value paragraph with the vh class", lambda root: edit(root, HOME, VALUE, '<p class="value vh">'), VALUE_RULE),
    ("a body start tag with a hidden attribute in a page source", inject("<body hidden>"), DOCUMENT_RULE),
    ("a closed body element with a hidden attribute in a page source", inject("<body hidden></body>"), DOCUMENT_RULE),
    ("an html start tag with a hidden attribute in a page source", inject("<html hidden>"), DOCUMENT_RULE),
    ("a closed html element with a hidden attribute in a page source", inject("<html hidden></html>"), DOCUMENT_RULE),
    ("a head start tag in a page source", inject("<head>"), DOCUMENT_RULE),
    ("a closed head element in a page source", inject("<head></head>"), DOCUMENT_RULE),
    ("a body start tag in upper case in a page source", inject("<BODY HIDDEN>"), DOCUMENT_RULE),
    ("a self-closing body start tag in a page source", inject("<body/>"), DOCUMENT_RULE),
    ("a body start tag inside noscript in a page source", inject("<noscript><body hidden></noscript>"), DOCUMENT_RULE),
    ("an html start tag after the value paragraph's region in home.html", after_value("<html hidden>"), DOCUMENT_RULE),
    ("a frameset element in a page source", inject("<frameset></frameset>"), DOCUMENT_RULE),
    ("a frameset start tag in upper case in a page source", inject("<FRAMESET>"), DOCUMENT_RULE),
    ("a body start tag inside a math title in a page source", inject("<math><title><body hidden></title></math>"),
        MATH_RULE),
    ("a body start tag inside a math textarea in a page source",
        inject("<math><textarea><body hidden></textarea></math>"), MATH_RULE),
    ("a math element in upper case in a page source", inject("<MATH></MATH>"), MATH_RULE),
    ("a math element with an attribute in a page source", inject('<math display="block"></math>'), MATH_RULE),
    ("a self-closing math start tag in a page source", inject("<math/>"), MATH_RULE),
    # Python's parser and a browser can read a math or body start tag in each of these differently (a comment, a
    # CDATA section, an attribute value or text to one, a tag to the other); the grammar refuses each, read or not.
    ("a math title after a comment that --!> ends", inject("<!-- x --!><math><title><body hidden></title></math>"),
        GRAMMAR_RULE),
    ("a math title after a comment that <!--> ends",
        inject("<!--><math><title><body hidden></title></math>-->"), GRAMMAR_RULE),
    ("a body start tag after a comment that <!---> ends", inject("<!---><body hidden>-->"), GRAMMAR_RULE),
    ("a math title after a CDATA start in a page source",
        inject("<![CDATA[><math><title><body hidden></title></math>]]>"), GRAMMAR_RULE),
    ("a math title after a noscript end tag in a comment",
        inject("<noscript><!-- </noscript><math><title><body hidden></title></math> --></noscript>"), GRAMMAR_RULE),
    ("a body start tag after a noscript end tag in an attribute value",
        inject('<noscript><p title="</noscript><body hidden>">x</p></noscript>'), GRAMMAR_RULE),
    ("a body start tag after a noscript end tag in a title",
        inject("<noscript><title></noscript><body hidden></title></noscript>"), GRAMMAR_RULE),
    ("a page source that ends inside a math start tag", at_end("<math/"), GRAMMAR_RULE),
    # A noscript end tag in a comment or an attribute value outside any noscript: the grammar refuses both, since a
    # comment's text and an attribute value hold no <.
    ("a comment that holds a noscript end tag, outside noscript", inject("<!-- </noscript> -->"), GRAMMAR_RULE),
    ("an attribute value that holds a noscript end tag, outside noscript", inject('<p title="</noscript>">x</p>'),
        GRAMMAR_RULE),
    ("a JSON script with a comment opener and a script before the value paragraph", lambda root: edit(
        root, HOME, VALUE, '<script type="application/json"><!--<script></script>' + VALUE), GRAMMAR_RULE),
    # A browser, with scripting on, ends the outer noscript at the inner end tag, so </summary> closes the summary and
    # the value paragraph becomes a hidden child of the closed details; under legacy select parsing, a nested select
    # or an input ends the select, with the same effect. The parser reads the paragraph inside the first summary.
    ("the value paragraph after a noscript inside a noscript in a summary", wrap_value(
        "<details><summary><noscript><summary><noscript></noscript></summary></noscript>", "</summary></details>"),
        NOSCRIPT_RULE),
    ("a noscript inside a noscript", inject("<noscript><noscript><p>x</p></noscript></noscript>"), NOSCRIPT_RULE),
    ("a noscript in upper case inside a noscript", inject("<noscript><p>x</p><NOSCRIPT></NOSCRIPT></noscript>"),
        NOSCRIPT_RULE),
    ("a self-closing noscript inside a noscript", inject("<noscript><noscript/></noscript>"), NOSCRIPT_RULE),
    ("the value paragraph after a select inside a select in a summary", wrap_value(
        "<details><summary><select><summary><select></select></summary></select>", "</summary></details>"),
        ELEMENT_RULE),
    ("the value paragraph after an input inside a select in a summary", wrap_value(
        "<details><summary><select><summary><input></summary></select>", "</summary></details>"), ELEMENT_RULE),
    ("an input in a page source", inject('<p><input type="text"></p>'), ELEMENT_RULE),
    ("a select in upper case in a page source", inject("<SELECT></SELECT>"), ELEMENT_RULE),
    # In each, a browser reads the earlier summary, moved out of the p or the table, as the closed details' first
    # summary; and, in the third, ends the outer li and the div at the inner li, so that </div> ends the div around
    # the open details and </summary> ends the outer summary, before the paragraph.
    ("the value paragraph after a summary inside a p in a closed details", wrap_value(
        "<details><p><summary>x</summary></p><summary>", "</summary></details>"), SUMMARY_RULE),
    ("the value paragraph after a summary inside a table in a closed details", wrap_value(
        "<details><table><summary>x</summary></table><summary>", "</summary></details>"), SUMMARY_RULE),
    # This form carries an open attribute, which SOURCE_ATTRIBUTES refuses first; the next case, without it, reaches
    # the li rule.
    ("the value paragraph after an li inside an li in a summary", wrap_value(
        "<details><summary><div><details open><summary><li><div><li></li></div></li></summary>",
        "</details></div></summary></details>"), ATTRIBUTE_RULE),
    ("the value paragraph after an li inside an li in a summary, with no open attribute", wrap_value(
        "<details><summary><div><details><summary><li><div><li></li></div></li></summary>",
        "</details></div></summary></details>"), LI_RULE),
    ("a summary after a div in a details", inject("<details><div>x</div><summary>y</summary></details>"),
        SUMMARY_RULE),
    ("a summary outside a details", inject("<div><summary>x</summary></div>"), SUMMARY_RULE),
    ("a summary inside a summary", inject("<details><summary>x<summary>y</summary></summary></details>"),
        SUMMARY_RULE),
    ("a div inside a p", inject("<p>x<div>y</div></p>"), P_RULE),
    ("a table inside a span in a p", inject("<p><span><table><tbody></tbody></table></span></p>"), P_RULE),
    ("an h3 directly inside an h2", inject("<h2>x<h3>y</h3></h2>"), HEADING_RULE),
    ("an a inside an a", inject("<p><a>x<a>y</a></a></p>"), "a <a> start tag inside an open a"),
    ("a button inside a button", inject('<p><button type="button">x<button type="button">y</button></button></p>'),
        "a <button> start tag inside an open button"),
    ("a div directly inside a table", inject("<table><div>x</div></table>"), TABLE_RULE),
    ("a tr directly inside a table", inject("<table><tr><td>x</td></tr></table>"), TABLE_RULE),
    ("a td outside a table", inject("<div><td>x</td></div>"), TABLE_RULE),
    ("text directly inside a tr", inject("<table><tbody><tr>x<td>y</td></tr></tbody></table>"), TABLE_TEXT_RULE),
    ("the value paragraph inside a dialog with open", wrap_value("<dialog open>", "</dialog>"), ELEMENT_RULE),
    ("the value paragraph inside a details with open", wrap_value("<details open>", "</details>"), ATTRIBUTE_RULE),
    # A browser closes all but 1 open details of a name group, here the later one, so the value paragraph inside it
    # is hidden, where the parser reads both as open.
    ("the value paragraph in the second of 2 open details of 1 name group", wrap_value(
        '<details name="g" open><summary>x</summary></details><details name="g" open><summary>y</summary>',
        "</details>"), ATTRIBUTE_RULE),
    ("a name attribute in upper case on a details", inject('<details NAME="g"><summary>x</summary></details>'),
        "a NAME attribute on a <details> start tag"),
    ("a title attribute", inject('<p title="x">y</p>'), ATTRIBUTE_RULE),
    # A browser's adoption agency moves the About block out of the a around the value region, and its label into a
    # new a, where the parser reads the block inside the a. The value paragraph's own link is written as text, so no
    # a starts inside the a.
    ("an a around the value region", lambda root: (
        edit(root, HOME, '<a href="{{base}}license/">Apache License 2.0</a>', "Apache License 2.0"),
        edit(root, HOME, VALUE_REGION, '<a href="{{base}}install/">' + VALUE_REGION),
        edit(root, HOME, VALUE_END, VALUE_END + "</a>")), "the region and the block each with exactly the ancestors"),
    ("a div around the value region", lambda root: (
        edit(root, HOME, VALUE_REGION, "<div>" + VALUE_REGION), edit(root, HOME, VALUE_END, VALUE_END + "</div>")),
        "the region and the block each with exactly the ancestors"),
    ("</br> directly inside a tr", inject("<table><tbody><tr></br><td>x</td></tr></tbody></table>"), END_TAG_RULE),
    ("</BR> in a paragraph", inject("<p>x</BR></p>"), END_TAG_RULE),
    ("a comment that holds <math>", inject("<!-- a <math> element -->"), GRAMMAR_RULE),
    ("a comment that holds --", inject("<!-- a -- b -->"), GRAMMAR_RULE),
    ("a comment that holds >", inject("<!-- a > b -->"), GRAMMAR_RULE),
    ("a comment that does not end", at_end("<!-- x"), GRAMMAR_RULE),
    ("an attribute value that holds <math>", inject('<p title="a <math> element">x</p>'), GRAMMAR_RULE),
    ("an attribute value that holds >", inject('<p title="a>b">x</p>'), GRAMMAR_RULE),
    ("a single-quoted attribute value that holds <", inject("<p title='a<b'>x</p>"), GRAMMAR_RULE),
    ("an unquoted attribute value that holds a slash", inject("<p title=a/b>x</p>"), GRAMMAR_RULE),
    ("a < in text", inject("<p>1 < 2</p>"), GRAMMAR_RULE),
    ("an end tag with an attribute", inject('<p>x</p class="y">'), GRAMMAR_RULE),
    ("a DOCTYPE in a page source", inject("<!DOCTYPE html>"), GRAMMAR_RULE),
    ("a processing instruction in a page source", inject("<?xml version='1.0'?>"), GRAMMAR_RULE),
] + [(f"a {name} element in a page source", inject(f"<{name}></{name}>"), GRAMMAR_RULE) for name in (
    "script", "style", "template", "textarea", "title", "xmp", "iframe", "noembed", "noframes", "plaintext", "SCRIPT")
] + [
    # The About block's label in a page source's text, split across elements or lines, written with a character
    # reference or in upper case, or interrupted by a character of the install gate's ZERO_WIDTH other than U+00A0
    # (whitespace here, as str.split() reads it), by U+0000, by another character of general category Cf or by a
    # Default_Ignorable_Code_Point of another category (U+034F and U+FE0F are Mn); never in other letter cases.
    ("the label in a paragraph on another page", inject(f"<p>{LABEL}</p>"), LABEL_RULE),
    ("the label split across inline elements", inject("<p>About <em>this</em> project</p>"), LABEL_RULE),
    ("the label split by an element with an attribute", inject('<p>About <span class="a b">this</span> project</p>'),
        LABEL_RULE),
    ("the label split across lines", inject("<p>About\n  this project</p>"), LABEL_RULE),
    ("the label with a character reference", inject("<p>About th&#105;s project</p>"), LABEL_RULE),
    ("the label with a soft hyphen reference", inject("<p>About this pro&shy;ject</p>"), LABEL_RULE),
    ("the label with a soft hyphen", inject("<p>About this pro\u00adject</p>"), LABEL_RULE),
    ("the label with a zero-width joiner", inject("<p>About\u200d this project</p>"), LABEL_RULE),
    ("the label with U+0000", inject("<p>About this\u0000 project</p>"), LABEL_RULE),
    ("the label in upper case", inject("<p>ABOUT THIS PROJECT</p>"), LABEL_RULE),
    ("the label in a paragraph in home.html", after_value(f"<p>{LABEL}</p>"), LABEL_RULE),
    ("a label region without the about class in home.html",
        after_value(f'<div class="region"><p class="lbl">{LABEL}</p></div>'), LABEL_RULE),
    # The stylesheets show the text of a p.lbl and a th in upper case, so where an uppercase rule applies
    # (uppercase_here()), the label counts in any letter case; that includes an uppercase rule inside an element a
    # reset rule (such as .lbl.file) sets back to none.
    ("the label in mixed case in a p.lbl after the value region in home.html",
        after_value(f'<p class="lbl">{MIXED_LABEL}</p>'), LABEL_RULE),
    ("the label in mixed case in a p.lbl", inject(f'<p class="lbl">{MIXED_LABEL}</p>'), LABEL_RULE),
    ("the label in mixed case in a th", inject(LABEL_TH), LABEL_RULE),
    ("the label in mixed case split by a span inside a p.lbl",
        inject('<p class="lbl">About <span>This</span> Project</p>'), LABEL_RULE),
    ("the label in lower case in a link inside .chips",
        inject('<p class="chips"><a href="{{base}}install/">about this project</a></p>'), LABEL_RULE),
    ("the label in mixed case in a span.tag inside a p.lbl.file",
        inject(f'<p class="lbl file"><span class="tag">{MIXED_LABEL}</span></p>'), LABEL_RULE),
    # .note > .label and .lbl.file tie in specificity (2 classes each); a tie reads as upper case.
    ("the label in mixed case in a p.lbl.file.label inside a div.note",
        inject(f'<div class="note"><p class="lbl file label">{MIXED_LABEL}</p></div>'), LABEL_RULE),
    ("the label in mixed case in a span.lbl inside a table.matrix tbody th", inject(
        f'<table class="matrix"><caption>c</caption><tbody><tr><th><span class="lbl">{MIXED_LABEL}</span></th></tr>'
        "</tbody></table>"), LABEL_RULE),
    # The label counts when split by a hidden element, which a browser does not show, or by U+2800 between its words,
    # which a browser shows as a blank.
    ("the label in mixed case split by a hidden span inside a p.lbl after the value region in home.html",
        after_value('<p class="lbl">About <span hidden>x</span>This Project</p>'), LABEL_RULE),
    ("the label split by a hidden span in prose", inject("<p>About <span hidden>x</span>this project</p>"), LABEL_RULE),
    ("the label split by an aria-hidden span in prose",
        inject('<p>About <span aria-hidden="true">x</span>this project</p>'), LABEL_RULE),
    ("the label split by a noscript in prose", inject("<p>About <noscript>x</noscript>this project</p>"), LABEL_RULE),
    ("the label with U+2800 between its words", inject("<p>About&#x2800;this project</p>"), LABEL_RULE),
    # Hidden content, invisible characters or U+2800 can leave the value paragraph showing nothing, so the pin refuses
    # any element in it but an a with only href or an em with no attribute, and any character outside its list.
    ("the value paragraph's whole content in a hidden span", wrap_value_content("<span hidden>", "</span>"),
        VALUE_PIN_RULE),
    ("the value paragraph's whole content in an aria-hidden span",
        wrap_value_content('<span aria-hidden="true">', "</span>"), VALUE_PIN_RULE),
    ("the value paragraph's whole content in a span with the vh class",
        wrap_value_content('<span class="vh">', "</span>"), VALUE_PIN_RULE),
    ("the value paragraph holding only invisible characters", value_content(INVISIBLE), VALUE_PIN_RULE),
    ("an empty value paragraph", value_content(""), VALUE_PIN_RULE),
    ("the value paragraph holding only U+2800", value_content("&#x2800;"), VALUE_PIN_RULE),
    ("the value paragraph with U+2800 before a hidden span around its whole content",
        wrap_value_content("&#x2800;<span hidden>", "</span>"), VALUE_PIN_RULE),
    ("1 word of the value paragraph outside a hidden span", wrap_value_content("Rules <span hidden>", "</span>"),
        VALUE_PIN_RULE),
    ("a class attribute on the value paragraph's link", lambda root: edit(
        root, HOME, '<a href="{{base}}license/">Apache', '<a href="{{base}}license/" class="x">Apache'), VALUE_PIN_RULE),
    ("a value paragraph of digits only", value_content("2026"), VALUE_PIN_RULE),
    # The pin admits an em with no attribute, whitespace a browser shows as a space, and currency and math symbols,
    # but no other element, no So outside VALUE_SIGNS (So holds U+2800), no Lo (which holds the Hangul fillers) and
    # no other whitespace.
    ("an em with a class in the value paragraph", value_content('Rules <em class="lbl">apply</em>'), VALUE_PIN_RULE),
    ("a strong in the value paragraph", value_content("Rules <strong>apply</strong>"), VALUE_PIN_RULE),
    ("a black star (So, outside VALUE_SIGNS) in the value paragraph", value_content("Rules &#x2605; 2026"),
        VALUE_PIN_RULE),
    ("2 CJK ideographs (Lo) in the value paragraph", value_content("Rules \u89c4\u5219"), VALUE_PIN_RULE),
    ("a value paragraph of only whitespace", value_content(" \n\t&nbsp; "), VALUE_PIN_RULE),
    ("U+000C in the value paragraph", value_content("Rules\x0capply"), VALUE_PIN_RULE),
    # The pin reads the text after NFC, which composes a letter and a combining mark that has a
    # precomposed form; a mark with none, and an invisible mark such as U+034F or a variation selector, stay refused.
    ("q and U+0301 in the value paragraph", value_content("Rules q\u0301"), VALUE_PIN_RULE),
    ("e and U+034F in the value paragraph", value_content("Cafe\u034f rules"), VALUE_PIN_RULE),
    ("e and U+FE0F in the value paragraph", value_content("Cafe\ufe0f rules"), VALUE_PIN_RULE),
    ("U+0301 alone in the value paragraph", value_content("Rules \u0301"), VALUE_PIN_RULE),
    # U+202E shows the text after it reversed, so a browser shows this p.lbl as the label in upper case, where the
    # label rule reads the text in its stored order. A page source carries no bidi formatting character, as written or
    # as a character reference, wherever it sits.
    ("the label reversed by U+202E in a p.lbl after the value region in home.html",
        after_value('<p class="lbl">&#x202E;tcejorp siht tuobA</p>'), BIDI_RULE),
    ("U+200F as &rlm; in prose", inject("<p>x&rlm;y</p>"), BIDI_RULE),
    ("U+2067 in an alt attribute value",
        inject('<p><img src="{{base}}images/icons/cleanlanguage-medal.webp" alt="x\u2067y"></p>'), BIDI_RULE),
] + [(f"U+{ord(character):04X} in prose", inject(f"<p>x{character}y</p>"), BIDI_RULE) for character in BIDI] + [
    # A stylesheet rule hides or moves an element by a class that a descendant or compound selector names
    # (.figure .stack and .scheme .sun set display: none, .copy and .btn position: absolute), which the rules do not
    # read. The value region carries only region, lbl and value; a page source only the class
    # names of SOURCE_CLASSES.
    ("the value paragraph inside a div.figure and a div.stack",
        wrap_value('<div class="figure"><div class="stack">', "</div></div>"), REGION_CLASS_RULE),
    ("the value paragraph with the copy class", lambda root: edit(root, HOME, VALUE, '<p class="value copy">'),
        REGION_CLASS_RULE),
    ("the value paragraph with the sun class inside a div.scheme", lambda root: (
        edit(root, HOME, VALUE, '<div class="scheme"><p class="value sun">'),
        edit(root, HOME, VALUE_END, VALUE_END.replace("</p>", "</p></div>", 1))), REGION_CLASS_RULE),
    ("the value paragraph inside a div with the vh-x class", wrap_value('<div class="vh-x">', "</div>"),
        REGION_CLASS_RULE),
    ("the btn class on the value region's label", lambda root: edit(
        root, HOME, '<p class="lbl">What it gives you', '<p class="lbl btn">What it gives you'), REGION_CLASS_RULE),
    ("the label in mixed case split by a span.sun in a p.lbl.scheme after the value region in home.html",
        after_value('<p class="lbl scheme">About <span class="sun">x</span>This Project</p>'), CLASS_PIN_RULE),
    ("the label split by a span.sun inside a div.scheme in prose",
        inject('<div class="scheme"><p>About <span class="sun">x</span>this project</p></div>'), CLASS_PIN_RULE),
    ("a class name of SOURCE_CLASSES in upper case", inject('<p class="LBL">x</p>'), CLASS_PIN_RULE),
    # .copy and .btn set position: absolute, so a browser shows the label that an element with either splits; and at
    # 1000 px and below the grid areas of .entries a show a span.t before a span.d written ahead of it. Each class
    # that places an element out of its source order is pinned to the element, companion classes, attributes and
    # parent the committed sources use it with (PLACED_CLASSES), and the children of each grid placed by area to their
    # committed order (PLACED_CHILDREN). The class name copy has a second pinned place (copy_beside_code()).
    ("the label in mixed case split by a span.btn in a p.lbl after the value region in home.html",
        after_value('<p class="lbl">About <span class="btn">x</span>This Project</p>'), PLACED_RULE),
    ("the label split by a span.copy in prose", inject('<p>About <span class="copy">x</span>this project</p>'),
        PLACED_RULE),
    ("an a.btn without inline", inject('<p><a class="btn" href="{{base}}install/">x</a></p>'), PLACED_RULE),
    ("a span.copy with hidden, first in a pre.hascopy",
        inject('<pre class="hascopy"><span class="copy" hidden>x</span>y</pre>'), PLACED_RULE),
    ("a button.copy without hidden, first in a pre.hascopy",
        inject('<pre class="hascopy"><button class="copy" type="button">x</button>y</pre>'), PLACED_RULE),
    ("a button.copy with hidden, after text in a pre.hascopy",
        inject('<pre class="hascopy">x<button class="copy" type="button" hidden>y</button></pre>'), PLACED_RULE),
    # The hiding reader reads a button.copy with hidden as hidden, so the label rule joins the text around it.
    ("the label split by a button.copy with hidden, first in a pre.hascopy", inject(
        '<p>About</p><pre class="hascopy"><button class="copy" type="button" hidden>x</button>this project</pre>'),
        LABEL_RULE),
    ("a button.copy with hidden, first in a pre without hascopy",
        inject('<pre><button class="copy" type="button" hidden>x</button>y</pre>'), PLACED_RULE),
    # A copy button of the install page, which is in the second form (copy_beside_code()), broken: its data-copy
    # names the id of another code, or it has no hidden. The refusal names both forms.
    ("a copy button of install.html whose data-copy names another code", lambda root: edit(
        root, "site-src/pages/install.html", 'data-copy="plugin-add"', 'data-copy="plugin-get"'), COPY_PLACE_RULE),
    ("a copy button of install.html without hidden", lambda root: edit(
        root, "site-src/pages/install.html", 'aria-label="Copy the first line" hidden>',
        'aria-label="Copy the first line">'), COPY_PLACE_RULE),
    # The second form outside an element with the class name choices: baseline.css of baseline 1.20.0 sets the
    # button back to position: static only inside .choices, so elsewhere it keeps the position: absolute of .copy.
    ("a copy button in the second form in a pre.oneline outside an element with the class name choices", inject(
        '<pre class="oneline"><code id="c1">x</code><button class="copy" type="button" data-copy="c1" hidden>Copy'
        "</button></pre>"), COPY_PLACE_RULE),
    ("the entries class on a ul", inject(
        '<ul class="entries"><li><a href="{{base}}install/"><span class="t">x</span></a></li></ul>'), PLACED_RULE),
    ("a span.t in an li", inject('<ol class="entries"><li><span class="t">x</span></li></ol>'), PLACED_RULE),
    ("a span.n in a p", inject('<p><span class="n">x</span></p>'), PLACED_RULE),
    ("a span.d in a p", inject('<p><span class="d">x</span></p>'), PLACED_RULE),
    ("a section.hero inside the page's div.doc", inject('<section class="hero"></section>'), PLACED_RULE),
    ("a div.hero-text outside a section.hero", inject('<div class="hero-text"></div>'), PLACED_RULE),
    ("a div.hero-art outside a section.hero", inject('<div class="hero-art"></div>'), PLACED_RULE),
    ("a p.statement", inject('<p class="statement">x</p>'), PLACED_RULE),
    ("a p.intro outside the hero", inject('<p class="intro">x</p>'), PLACED_RULE),
    ("an a.start in a p", inject('<p><a class="start" href="{{base}}install/">x</a></p>'), PLACED_RULE),
    ("the label in an ol.entries link with its span.d before its span.t", inject(
        '<ol class="entries"><li><a href="{{base}}install/"><span class="d">project</span>'
        '<span class="t">About this</span></a></li></ol>'), ORDER_RULE),
    ("text directly in an ol.entries link", inject(
        '<ol class="entries"><li><a href="{{base}}install/">x<span class="t">y</span></a></li></ol>'), ORDER_RULE),
    ("an ol.entries link with 2 span.t", inject(
        '<ol class="entries"><li><a href="{{base}}install/"><span class="t">x</span><span class="t">y</span></a></li>'
        "</ol>"), ORDER_RULE),
    ("the hero's start link before its kicker in home.html", lambda root: edit(
        root, HOME, HERO_KICKER, '<a class="start" href="{{base}}install/">x</a>' + HERO_KICKER), ORDER_RULE),
    ("a p without a class in the hero text in home.html", lambda root: edit(
        root, HOME, HERO_KICKER, "<p>x</p>" + HERO_KICKER), ORDER_RULE),
    ("the hero's art before its text in home.html", lambda root: (
        edit(root, HOME, '<section class="hero" aria-label="Introduction">',
             '<section class="hero" aria-label="Introduction"><div class="hero-art"></div>'),
        edit(root, HOME, '<div class="hero-art"><img', '<div><img')), ORDER_RULE),
    ("the hero image's alt text changed in home.html", lambda root: edit(root, HOME, HERO_ALT, 'alt="this project"'),
        HERO_ALT_RULE),
    ("a rail written in a page source", inject('<div class="rail"><p>x</p></div>'), RAIL_RULE),
    ("a rail-logo written in a page source",
        inject('<p><img class="rail-logo" src="{{base}}images/icons/cleanlanguage-medal.webp" alt="x"></p>'),
        RAIL_RULE),
    ("a second <!--rail--> in a page source", inject("<!--rail-->"), RAILS_RULE),
    # A browser shows an img's alt text in its place when the image does not load, in upper case under .lbl; the label
    # rule reads it as text.
    ("the label as an img's alt text in a p.lbl after the value region in home.html",
        after_value('<p class="lbl"><img src="{{base}}instructions/" alt="About this project"></p>'), LABEL_RULE),
    ("the label in mixed case as an img's alt text in a p.lbl", inject(
        '<p class="lbl"><img src="{{base}}images/icons/cleanlanguage-medal.webp" alt="About This Project"></p>'),
        LABEL_RULE),
    ("the label split by an img's alt text in prose",
        inject('<p>About <img src="{{base}}images/icons/cleanlanguage-medal.webp" alt="this"> project</p>'),
        LABEL_RULE),
    # Latin small capitals and fullwidth Latin letters show as the label's letters; the label rule reads text after
    # NFKD, with each Latin small capital as its capital letter.
    ("the label in Latin small capitals", inject(
        "<p>\u1d00\u0299\u1d0f\u1d1c\u1d1b \u1d1b\u029c\u026a\ua731 \u1d18\u0280\u1d0f\u1d0a\u1d07\u1d04\u1d1b</p>"),
        LABEL_RULE),
    ("the label in fullwidth Latin letters", inject(
        "<p>\uff21\uff42\uff4f\uff55\uff54 \uff54\uff48\uff49\uff53 \uff50\uff52\uff4f\uff4a\uff45\uff43\uff54</p>"),
        LABEL_RULE),
    ("the label in mixed case in fullwidth Latin letters in a p.lbl after the value region in home.html",
        after_value('<p class="lbl">\uff21bout \uff34his \uff30roject</p>'), LABEL_RULE),
    # Above 1000 px .region shows its first child in its label column, so with the value region's label removed,
    # moved, repeated or hidden, or its div closed before the p.value, a browser shows the value paragraph there. The
    # region holds exactly its committed children.
    ("the value region without its label", lambda root: edit(root, HOME, REGION_LABEL, ""), REGION_CHILDREN_RULE),
    ("the value region's label after its div", lambda root: (
        edit(root, HOME, REGION_LABEL, ""),
        edit(root, HOME, VALUE_END, VALUE_END.replace("</div></div>", "</div>" + REGION_LABEL + "</div>"))),
        REGION_CHILDREN_RULE),
    ("the value region's label twice", lambda root: edit(root, HOME, REGION_LABEL, REGION_LABEL * 2),
        REGION_CHILDREN_RULE),
    ("the value region's label hidden", lambda root: edit(
        root, HOME, REGION_LABEL, '<p class="lbl" hidden>What it gives you</p>'), REGION_CHILDREN_RULE),
    ("the value region's div closed before the value paragraph", lambda root: (
        edit(root, HOME, "<div>" + VALUE, "<div></div>" + VALUE),
        edit(root, HOME, VALUE_END, VALUE_END.replace("</div></div>", "</div>"))), REGION_CHILDREN_RULE),
    ("an empty label in the value region", lambda root: edit(root, HOME, REGION_LABEL, '<p class="lbl"></p>'),
        REGION_CHILDREN_RULE),
    ("the value region's label text in a hidden span", lambda root: edit(
        root, HOME, REGION_LABEL, '<p class="lbl"><span hidden>What it gives you</span></p>'), REGION_CHILDREN_RULE),
    ("text directly in the value region", lambda root: edit(root, HOME, VALUE_REGION, VALUE_REGION + "x"),
        REGION_CHILDREN_RULE),
    ("the value region's label as a p without the lbl class", lambda root: edit(
        root, HOME, REGION_LABEL, "<p>What it gives you</p>"), REGION_CHILDREN_RULE),
    ("a paragraph after the value region's div", lambda root: edit(
        root, HOME, VALUE_END, VALUE_END.replace("</div></div>", "</div><p>x</p></div>")), REGION_CHILDREN_RULE),
    # The vh class on the value region's label: the region's class pin refuses it first, since VALUE_REGION_CLASSES
    # leaves out vh, and the region's children pin, whose label slot admits only p.lbl, refuses it too.
    ("the vh class on the value region's label", lambda root: edit(
        root, HOME, REGION_LABEL, '<p class="lbl vh">What it gives you</p>'), REGION_CLASS_RULE),
    # aria-hidden="true" hides an element from assistive technology only, so a browser shows this p.lbl as the label
    # in upper case; the text that shows keeps such an element.
    ("the label split by an aria-hidden span and a vh span in a p.lbl after the value region in home.html",
        after_value('<p class="lbl"><span aria-hidden="true">About this</span><span class="vh">Read more</span> '
                    "project</p>"), LABEL_RULE),
    # The label split by an img's alt text that only the text that shows leaves out: hidden, so a browser shows no alt
    # text; and with only aria-hidden="true", which assistive technology skips, as the second reading of it does.
    ("the label split by a hidden img's alt text and an aria-hidden span in prose", inject(
        '<p>About <img src="{{base}}images/icons/cleanlanguage-medal.webp" alt="x" hidden>'
        '<span aria-hidden="true">this</span> project</p>'), LABEL_RULE),
    ("the label split by an aria-hidden img's alt text in prose", inject(
        '<p>About <img src="{{base}}images/icons/cleanlanguage-medal.webp" alt="x" aria-hidden="true">this project'
        "</p>"), LABEL_RULE),
    # The grammar admits ASCII whitespace around an attribute's = and before an end tag's >;
    # the attribute list still reads each name.
    ("a title attribute with spaces around its =", inject('<p title = "x">y</p >'), ATTRIBUTE_RULE),
    # A browser drops only the line feed that is the next token after a pre start tag: a second one, or one after a
    # comment, is text before the button.copy.
    ("a button.copy with hidden after 2 line feeds in a pre.hascopy",
        inject('<pre class="hascopy">\n\n<button class="copy" type="button" hidden>Copy</button>text</pre>'),
        PLACED_RULE),
    ("a button.copy with hidden after a comment and a line feed in a pre.hascopy",
        inject('<pre class="hascopy"><!--x-->\n<button class="copy" type="button" hidden>Copy</button>text</pre>'),
        PLACED_RULE),
    # A browser keeps the ol open after a self-closing ol start tag, so the link stays in its ol.entries; the placement
    # pins read PageScan, which keeps it open too.
    ("the label in an ol.entries link after a self-closing ol start tag, its span.d before its span.t", inject(
        '<ol class="entries"/><li><a href="{{base}}install/"><span class="d">project</span>'
        '<span class="t">About this</span></a></li></ol>'), ORDER_RULE),
    # The region, lbl or value class away from its place in the value region, where .region lays out the value
    # paragraph as a grid.
    ("the value paragraph with the region class", lambda root: edit(root, HOME, VALUE, '<p class="value region">'),
        REGION_PLACE_RULE),
    ("the value paragraph with the region class and its content in an em", lambda root: (
        edit(root, HOME, VALUE, '<p class="value region"><em>'),
        edit(root, HOME, VALUE_END, VALUE_END.replace("</p>", "</em></p>", 1))), REGION_PLACE_RULE),
    ("the value paragraph with the lbl class", lambda root: edit(root, HOME, VALUE, '<p class="value lbl">'),
        REGION_PLACE_RULE),
    ("a span.lbl in the value region's label", lambda root: edit(
        root, HOME, REGION_LABEL, '<p class="lbl"><span class="lbl">What it gives you</span></p>'), REGION_PLACE_RULE),
    ("a span.value in the value region's label", lambda root: edit(
        root, HOME, REGION_LABEL, '<p class="lbl"><span class="value">What</span> it gives you</p>'),
        REGION_PLACE_RULE),
    # At 600 px and below the hero image sits beside the kicker, before the statement, so a label split between the
    # kicker and site.json's logo_alt shows as the label; the label rule also reads the hero in that order.
    ("the label split between the hero's kicker and logo_alt in home.html", lambda root: (
        edit(root, HOME, HERO_KICKER, '<p class="lbl gold">About this</p>'),
        edit(root, HOME, HERO_ALT, 'alt="PROJECT"'),
        edit(root, "site-src/site.json", f'"logo_alt": "{HERO_ALT[5:-1]}"', '"logo_alt": "PROJECT"')), LABEL_RULE),
    # With no kicker, at 600 px and below the hero image still sits before the statement, so the label rule reads the
    # image's alt text before the statement.
    ("the label split between logo_alt and the statement of a hero with no kicker in home.html", lambda root: (
        edit(root, HOME, HERO_KICKER + HERO_STATEMENT, '<h1 class="statement">project</h1>'),
        edit(root, HOME, HERO_ALT, 'alt="About this"'),
        edit(root, "site-src/site.json", f'"logo_alt": "{HERO_ALT[5:-1]}"', '"logo_alt": "About this"')), LABEL_RULE),
    # The value region's label as an img alone, whose alt text a browser shows only when it does not load; and an
    # img's alt text splitting the label, which a browser shows without it when the image loads. The region's label
    # holds text, and each alt text is read kept and left out.
    ("the value region's label as an img with its text as alt text", lambda root: edit(
        root, HOME, REGION_LABEL, f'<p class="lbl"><img src="{LOGO}" alt="What it gives you"></p>'),
        REGION_CHILDREN_RULE),
    ("the label split by an img's alt text in a p.lbl after the value region in home.html",
        after_value(f'<p class="lbl">About <img src="{LOGO}" alt="x">this project</p>'), LABEL_RULE),
    ("the label from 1 img's alt text, split by another's, in prose", inject(
        f'<p>About <img src="{LOGO}" alt="this"> <img src="{LOGO}" alt="x"> project</p>'), LABEL_RULE),
    # A browser shows a table's caption first and its thead before its tbody, so text in a caption or thead after a
    # tbody joins the body's text in another order than the source's.
    ("the label split between a caption after a tbody and that tbody", inject(
        "<table><tbody><tr><td>project</td></tr></tbody><caption>About this</caption></table>"), TABLE_ORDER_RULE),
    ("a thead after a tbody", inject(
        "<table><caption>c</caption><tbody><tr><td>project</td></tr></tbody><thead><tr><td>About this</td></tr></thead>"
        "</table>"), TABLE_ORDER_RULE),
    ("a caption after a thead", inject(
        "<table><thead><tr><th>h</th></tr></thead><caption>c</caption><tbody><tr><td>d</td></tr></tbody></table>"),
        TABLE_ORDER_RULE),
    ("2 captions in a table", inject("<table><caption>c</caption><caption>d</caption></table>"), TABLE_ORDER_RULE),
    ("2 theads in a table", inject(
        "<table><thead><tr><th>h</th></tr></thead><thead><tr><th>i</th></tr></thead></table>"), TABLE_ORDER_RULE),
    # A label inside a closed details, which shows once a reader opens it; the label rule reads a details both closed
    # and opened.
    ("the label split by a hidden span in a p.lbl in a closed details", inject(
        '<details><summary>x</summary><p class="lbl">About<span hidden>y</span>this project</p></details>'),
        LABEL_RULE),
    ("the label split by a hidden span directly in a closed details",
        inject("<details>About <span hidden>y</span>this project</details>"), LABEL_RULE),
    # A second hero, whose narrow-width order the label rule does not read: it reads that order for 1 hero only.
    ("a second hero in home.html", lambda root: edit(
        root, HOME, "</section>", '</section><section class="hero" aria-label="x"><div class="hero-text">'
        '<p class="lbl">About this</p><p class="intro">x</p></div><div class="hero-art">'
        f"<img src=\"{LOGO}\" {HERO_ALT}></div></section>"), HEROES_RULE),
    # A closed details shows its summary and not the rest, so the label reads across it. The label rule reads each
    # details both closed and opened.
    ("the label across a closed details whose body is a paragraph", inject(
        "<details><summary>About this</summary><p>More information</p></details><p>project</p>"), LABEL_RULE),
    ("the label across a closed details whose body is text", inject(
        "<details><summary>About this</summary>More information</details><p>project</p>"), LABEL_RULE),
    # The label shows with an opened details around a closed one.
    ("the label across a closed details inside an opened one", inject(
        "<details><summary>x</summary><p>About this</p><details><summary></summary><p>z</p></details></details>"
        "<p>project</p>"), LABEL_RULE),
    # The value region's label as folded text alone, which shows only once a reader opens the details.
    ("the value region's label folded in a closed details in a button", lambda root: edit(
        root, HOME, REGION_LABEL, '<p class="lbl"><button type="button"><details><summary></summary>'
        "<p>What it gives you</p></details></button></p>"), REGION_CHILDREN_RULE),
    # Find-in-page shows the content of hidden=until-found.
    ("the label split by a hidden span in a p with hidden=until-found",
        inject('<p hidden="until-found">About <span hidden>y</span>this project</p>'), UNTIL_FOUND_RULE),
    ("hidden=Until-Found in mixed case", inject('<p hidden="Until-Found">x</p>'), UNTIL_FOUND_RULE),
    ("hidden=until-found with a character reference", inject('<p hidden="until&#45;found">x</p>'), UNTIL_FOUND_RULE),
    # A browser shows a details' summary first, so this shows the label.
    ("the label from a summary after text in its details",
        inject("<details>this project<summary>About</summary></details>"), SUMMARY_ORDER_RULE),
    ("a summary after text in a details",
        inject("<details>x <summary>y</summary><p>z</p></details>"), SUMMARY_ORDER_RULE),
    # Each choice of the alt text carries 1 label, and the count is 1.
    ("the label with and without an alt text that carries it in upper case",
        inject(f'<p>About this<img src="{LOGO}" alt="ABOUT THIS PROJECT">project</p>'), LABEL_RULE),
    # Characters of No outside VALUE_SIGNS are refused.
    ("a fraction numerator one (U+215F, No) in the value paragraph", value_content("Rules &#x215F;3"),
        VALUE_PIN_RULE),
    ("a subscript two (U+2082, No) in the value paragraph", value_content("Rules H&#x2082;O"), VALUE_PIN_RULE),
    # copy.js shows every button with data-copy, whatever its classes, and replaces its content with plain text on a
    # copy, so data-copy sits only on the copy button.
    ("a hidden unclassed button with data-copy holding the label split by a hidden span", after_value(
        '<button type="button" data-copy="what-it-fixes" hidden>About <span hidden>x</span>this project</button>'),
        DATA_COPY_RULE),
    ("the value paragraph in an unclassed button with data-copy",
        wrap_value('<button type="button" data-copy="what-it-fixes">', "</button>"), DATA_COPY_RULE),
    ("data-copy on a span", inject('<p><span data-copy="x">y</span></p>'), DATA_COPY_RULE),
    ("a button.copy whose data-copy names another pre", inject(
        '<pre id="c1" class="hascopy"><button class="copy" type="button" data-copy="c2" hidden>Copy</button>x</pre>'
        '<pre id="c2">y</pre>'), DATA_COPY_RULE),
    ("a button.copy with data-copy holding other text", inject(
        '<pre id="c1" class="hascopy"><button class="copy" type="button" data-copy="c1" hidden>Copy it</button>'
        "x</pre>"), DATA_COPY_RULE),
    ("a button.copy with data-copy holding an element", inject(
        '<pre id="c1" class="hascopy"><button class="copy" type="button" data-copy="c1" hidden><span>Copy</span>'
        "</button>x</pre>"), DATA_COPY_RULE),
    # Each meets every condition of the data-copy pin but 1 (a button.copy; no child element), so a pin without that
    # condition admits it.
    ("an unclassed hidden button with data-copy holding Copy first in its pre.hascopy", inject(
        '<pre id="c1" class="hascopy"><button type="button" data-copy="c1" hidden>Copy</button>x</pre>'),
        DATA_COPY_RULE),
    ("a button.copy with data-copy holding Copy and a hidden span", inject(
        '<pre id="c1" class="hascopy"><button class="copy" type="button" data-copy="c1" hidden>Copy<span hidden>x'
        "</span></button>x</pre>"), DATA_COPY_RULE),
    # A browser with scripting off shows a noscript's content, so the label rule also reads the text that shows with
    # scripting off, hiding inside the noscript applying.
    ("the label split by a hidden span in a noscript paragraph",
        inject("<noscript><p>About <span hidden>x</span>this project</p></noscript>"), LABEL_RULE),
    ("the label split by a hidden span in a noscript p.lbl",
        inject('<noscript><p class="lbl">About <span hidden>x</span>this project</p></noscript>'), LABEL_RULE),
    ("the label across a hidden span and a noscript paragraph",
        inject("<p>About <span hidden>x</span></p><noscript><p>this project</p></noscript>"), LABEL_RULE),
    # An accepted residual: open stays outside SOURCE_ATTRIBUTES, since the rules read a details with open as opened
    # only, where a reader can close it.
    ("an ordinary open details outside the value region",
        inject("<details open><summary>Help</summary><p>More information</p></details>"), ATTRIBUTE_RULE),
] + [(f"the label with U+{ord(character):04X}", inject(f"<p>About th{character}is project</p>"), LABEL_RULE)
     for character in LABEL_IGNORED] + [
    # A page source carries no dialog (SOURCE_ELEMENTS) and no inert or popover (SOURCE_ATTRIBUTES);
    # check_about_block() holds validate() to each such wrapper.
    (f"the value paragraph inside {name}", wrap_value(start, end), wrapper_rule(start))
    for name, start, end in HIDING_WRAPPERS
]


# Page sources that build: inside the grammar, a comment or an attribute value names math or carries the About
# block's label, a noscript holds a plain paragraph, prose in lower or mixed case names the project, the label in
# mixed case sits where a reset rule sets text-transform back to none, or the value paragraph holds 1 word or its link.
SOURCE_PASSES = [
    ("a comment that names math", inject("<!-- a math element, with a single - between words -->")),
    ("an attribute value that names <math> by character references",
        inject('<p aria-label="a &lt;math&gt; element">x</p>')),
    ("a single quote in a double-quoted attribute value", inject("<p aria-label=\"the project's aim\">x</p>")),
    ("a noscript around a plain paragraph", inject("<noscript><p>x</p></noscript>")),
    ("a noscript after a noscript", inject("<noscript><p>x</p></noscript><noscript><p>y</p></noscript>")),
    # Inside the page source tree rules: a div in a button in a p, a list in an li, and a table whose parts hold only
    # their own children, with whitespace between them. SOURCE_REFUSALS refuses text before a details' first summary.
    ("a div inside a button inside a p", inject('<p><button type="button"><div>x</div></button></p>')),
    ("a list inside an li", inject("<ul><li>x<ul><li>y</li></ul></li></ul>")),
    ("a table with a caption, a thead and a tbody", inject(
        "<table>\n<caption>c</caption>\n<thead><tr><th>h</th></tr></thead>\n<tbody><tr><td>d</td></tr></tbody>\n"
        "</table>")),
    ("lower-case prose about this project", inject("<p>Send questions about this project to the maintainer.</p>")),
    ("mixed-case prose about this project", inject(f"<p>Send questions {MIXED_LABEL} to the maintainer.</p>")),
    ("the label in mixed case in a link outside .chips and .picker",
        inject(f'<p><a href="{{{{base}}}}install/">{MIXED_LABEL}</a></p>')),
    # A reset rule of higher specificity sets text-transform back to none, so the label in mixed case does not count.
    # A page source carries no matrix, org, reg-cap or count class (SOURCE_CLASSES), so the other 3
    # reset rules are checked through validate() and the helper (check_about_block(), RESET_PASSES).
    ("the label in mixed case in a p.lbl.file", inject(f'<p class="lbl file">{MIXED_LABEL}</p>')),
    ("a value paragraph of 1 word", value_content("Rules")),
    ("a value paragraph of only its link", value_content('<a href="{{base}}license/">Licence</a>')),
    # A line break and a tab, which a browser collapses to a space, a no-break space, currency and math
    # symbols, and an em with no attribute.
    ("a value paragraph with a line break and a tab", value_content("Rules\n\tapply")),
    ("a value paragraph with a no-break space", value_content("Rules&nbsp;apply")),
    ("a value paragraph with $ and +", value_content("Rules cost $0 + 0")),
    ("a value paragraph with an em", value_content("Rules <em>apply</em>")),
    ("the label in mixed case as an img's alt text in prose",
        inject('<p><img src="{{base}}images/icons/cleanlanguage-medal.webp" alt="About This Project"></p>')),
    ("the label in a comment", inject(f"<!-- {LABEL} -->")),
    ("the label in an attribute value", inject(f'<p aria-label="{LABEL}">x</p>')),
    ("an attribute of SOURCE_ATTRIBUTES in upper case", inject('<p CLASS="lead" ARIA-LABEL="x">y</p>')),
    ("the label in a comment in home.html", after_value(f"<!-- {LABEL} -->")),
    # Each class of PLACED_CLASSES where the committed sources use it, and a value paragraph with a
    # combining accent after a letter that NFC composes (e and U+0301 read as U+00E9), as a precomposed letter does.
    ("an a.btn.inline in a p", inject('<p><a class="btn inline" href="{{base}}install/">Install</a></p>')),
    ("a button.copy with hidden, first in a pre.hascopy",
        inject('<pre class="hascopy"><button class="copy" type="button" hidden>Copy</button>text</pre>')),
    ("an ol.entries link with its spans in order", inject(
        '<ol class="entries"><li><a href="{{base}}install/"><span class="t">Install</span><span class="n">5</span>'
        '<span class="d">Steps.</span></a></li></ol>')),
    ("an ol.entries link with a span.t and a span.d only", inject(
        '<ol class="entries"><li><a href="{{base}}install/"> <span class="t">Install</span> <span class="d">Steps.'
        "</span></a></li></ol>")),
    ("a span.n in an li", inject('<ol class="clauses"><li><span class="n">1</span><p>x</p></li></ol>')),
    ("a value paragraph with e and U+0301", value_content("Cafe\u0301 rules")),
    ("a value paragraph with U+00E9", value_content("Caf\u00e9 rules")),
    # ASCII whitespace around an attribute's = and before an end tag's >, which a browser and the parser read alike,
    # with the attribute list reading each name and not the value's words; a line feed directly after a pre start tag,
    # which a browser drops; and an aria-hidden label in the value region, which a browser shows.
    ("the value paragraph's start tag with spaces around its = and its end tag with a space", lambda root: (
        edit(root, HOME, VALUE, '<p class = "value">'),
        edit(root, HOME, VALUE_END, VALUE_END.replace("</p>", "</p >", 1)))),
    ("spaces and line breaks around attributes' = and before an end tag's >",
        inject('<p aria-label = "a title" class=\n"lead">x</p\n>')),
    ("a button.copy with hidden after a line feed, first in a pre.hascopy",
        inject('<pre class="hascopy">\n<button class="copy" type="button" hidden>Copy</button>text</pre>')),
    ("an aria-hidden label in the value region", lambda root: edit(
        root, HOME, REGION_LABEL, '<p class="lbl" aria-hidden="true">What it gives you</p>')),
    # The About block goes where the value region's end tag ends as the parser reads it, with ASCII whitespace before
    # its >, which the grammar admits; validate() reads it there too.
    ("the value region's end tag with a space before its >",
        lambda root: edit(root, HOME, VALUE_END, VALUE_END[:-1] + " >")),
    ("the value region's end tag with a line feed before its >",
        lambda root: edit(root, HOME, VALUE_END, VALUE_END[:-1] + "\n>")),
    # That end tag in upper case, which the grammar admits (check_about_block() holds the
    # test's About helper to it).
    ("the value region's end tag in upper case",
        lambda root: edit(root, HOME, VALUE_END, VALUE_END[:-6] + "</DIV>")),
    # With no kicker, the label rule places the hero image's alt text where the hero's text starts, before the
    # statement, as the grid does at 600 px and below.
    ("a hero with no kicker", lambda root: edit(root, HOME, HERO_KICKER, "")),
    ("a hero with no kicker, its statement About this and logo_alt project", lambda root: (
        edit(root, HOME, HERO_KICKER + HERO_STATEMENT, '<h1 class="statement">About this</h1>'),
        edit(root, HOME, HERO_ALT, 'alt="project"'),
        edit(root, "site-src/site.json", f'"logo_alt": "{HERO_ALT[5:-1]}"', '"logo_alt": "project"'))),
    # Each sign of VALUE_SIGNS in the value paragraph, as written and as a character reference; and, inside the table
    # order and region children pins, a table with 2 tbody elements after its caption and thead, and an img beside
    # the text of the value region's label.
    ("a value paragraph with the signs of VALUE_SIGNS", value_content(f"Rules{VALUE_SIGNS} 2026")),
    ("a value paragraph with the signs of VALUE_SIGNS as character references",
        value_content("Rules&trade; &copy; &reg; 20&deg;, &frac14; &frac12; &frac34;")),
    ("a table with a caption, a thead and 2 tbody elements", inject(
        "<table><caption>c</caption><thead><tr><th>h</th></tr></thead><tbody><tr><td>d</td></tr></tbody>"
        "<tbody><tr><td>e</td></tr></tbody></table>")),
    ("an img beside the text of the value region's label", lambda root: edit(
        root, HOME, REGION_LABEL, f'<p class="lbl"><img src="{LOGO}" alt="x">What it gives you</p>')),
    # The service mark, the superscript digits and further vulgar fractions of VALUE_SIGNS, as character references;
    # and, inside the summary order and region children rules, whitespace in a details before its summary and the
    # value region's label beside a closed details.
    ("a value paragraph with the added signs of VALUE_SIGNS as character references",
        value_content("Rules&#x2120; x&sup2; y&sup1; &#x2070; &frac13; &frac23; &frac18; &#x2189;")),
    ("whitespace in a details before its summary", inject("<details>\n <summary>x</summary>y</details>")),
    ("the value region's label beside a closed details", lambda root: edit(
        root, HOME, REGION_LABEL, '<p class="lbl">What it gives you<button type="button"><details><summary>'
        "</summary><p>x</p></details></button></p>")),
    # The copy button in its first form, its data-copy naming its pre.
    ("a button.copy with data-copy naming its pre.hascopy", inject(
        '<pre id="c1" class="hascopy"><button class="copy" type="button" data-copy="c1" hidden>Copy</button>x</pre>')),
    # Its second form (copy_beside_code()): last in a pre.oneline inside a div.choices, after a code whose id it names.
    ("a button.copy with data-copy naming the code before it in a pre.oneline inside a div.choices", inject(
        '<div class="choices"><pre class="oneline"><code id="c1">x</code><button class="copy" type="button" '
        'data-copy="c1" hidden>Copy</button></pre></div>')),
]


# The label in mixed case where a reset rule of higher specificity than every uppercase rule that matches sets
# text-transform back to none, with classes that SOURCE_CLASSES leaves out of page sources: validate() and the helper
# pass each after the landing page's About block (check_about_block()).
RESET_PASSES = [
    ("the label in mixed case in a table.matrix tbody th after the block",
        f'<table class="matrix"><caption>c</caption><tbody><tr><th>{MIXED_LABEL}</th></tr></tbody></table>'),
    ("the label in mixed case in a span.org inside a table.matrix th after the block",
        f'<table class="matrix"><caption>c</caption><thead><tr><th>x <span class="org">{MIXED_LABEL}</span></th></tr>'
        "</thead></table>"),
    ("the label in mixed case in a span.count inside a p.reg-cap after the block",
        f'<p class="reg-cap">x <span class="count">{MIXED_LABEL}</span></p>'),
]


def check_rail_reader(failures: list[str]) -> int:
    """The rail reads each h2 with an id as the generator's parser does, not as a regex that needs exactly id=" and
    </h2>, which would drop an entry or run one into the prose: with spaces around an h2's =, a space before its end
    tag's >, or its id attribute in upper case after a class, the demo page builds with the rail that its committed
    source gives."""
    cases = [
        ("spaces around an h2's =", '<h2 id="try">', '<h2 id = "try">'),
        ("a space before an h2's end tag's >", "Watch it work</h2>", "Watch it work</h2 >"),
        ("an h2's id attribute in upper case after a class", '<h2 id="test">', '<h2 class="sec" ID="test">'),
    ]
    rails = []
    for name, old, new in [("the committed demo page", "", "")] + cases:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            if old:
                edit(root, PAGE, old, new)
            result = run(root, "--out", str(Path(scratch) / "out"))
            built = Path(scratch) / "out" / "use" / "index.html"
            rail = re.search(r'<nav class="rail".*?</nav>', built.read_text(encoding="utf-8")) if built.is_file() else None
            rails.append(rail.group(0) if rail else None)
            if result.returncode != 0 or rail is None or (old and rails[-1] != rails[0]):
                failures.append(f"rail reader '{name}': exit {result.returncode}, expected 0 with the committed rail "
                                f"({result.stderr.strip()[:200] or (rails[-1] or 'no rail')[-200:]})")
    return len(cases)


def check_source_refusals(failures: list[str]) -> int:
    """Each source refusal fires by its own rule, whatever the output check would say."""
    for name, fault, rule in SOURCE_REFUSALS:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            fault(root)
            result = run(root, "--out", str(Path(scratch) / "out"))
            if result.returncode != 1 or rule not in result.stderr:
                failures.append(f"source refusal '{name}': exit {result.returncode}, expected 1 with {rule!r} "
                                f"({result.stderr.strip()[:200]})")
    return len(SOURCE_REFUSALS)


def check_source_passes(failures: list[str]) -> int:
    """Each wrapper of SHOWING_WRAPPERS but the open dialog and the open details, which no page source may carry
    (SOURCE_ELEMENTS, SOURCE_ATTRIBUTES), and the div with the vh-x class, which the value region may not carry
    (VALUE_REGION_CLASSES), around the landing page source's value paragraph builds, and so does each case of
    SOURCE_PASSES."""
    cases = [(f"the value paragraph inside {name}", wrap_value(start, end)) for name, start, end in SHOWING_WRAPPERS
             if wrapper_rule(start) == VALUE_RULE and "class=" not in start]
    for name, fault in cases + SOURCE_PASSES:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            fault(root)
            result = run(root, "--out", str(Path(scratch) / "out"))
            if result.returncode != 0:
                failures.append(f"source pass '{name}': exit {result.returncode}, expected 0 "
                                f"({result.stderr.strip()[:200]})")
    return len(cases) + len(SOURCE_PASSES)


def check_refusals(failures: list[str]) -> int:
    ran = 0
    for group, cases in (("", REFUSALS), ("staged ", STAGED_REFUSALS)):
        for name, fault in cases:
            with tempfile.TemporaryDirectory() as scratch:
                root = make_root(Path(scratch))
                if group:
                    staged(root)
                fault(root)
                result = run(root, "--out", str(Path(scratch) / "out"))
                ran += 1
                if result.returncode != 1:
                    failures.append(f"{group}refusal '{name}': exit {result.returncode}, expected 1 ({result.stderr.strip()[:200]})")
    return ran


def check_scheme_validation(failures: list[str]) -> int:
    """The generator's 7.33 refusals, called directly on the committed licence page with 1 fault each."""
    generator = load_module(GENERATOR)
    config = json.loads((REPO_ROOT / "site-src/site.json").read_text(encoding="utf-8"))
    page = next(entry for entry in config["pages"] if entry["id"] == "license")
    text = (REPO_ROOT / "site/license/index.html").read_text(encoding="utf-8")
    tag = re.search(r'<script data-cfasync="false" src="/assets/baseline/scheme\.js\?v=[0-9.]+"></script>\n', text).group(0)
    sheet = text.index('<link rel="stylesheet"')
    # The head's lines from the scheme.js line, and from the first stylesheet, to </head>; and its last stylesheet.
    loads, sheets = text[text.index(tag):text.index("</head>")], text[sheet:text.index("</head>")]
    later = re.findall(r'<link rel="stylesheet"[^>]*>\n', text)[-1]
    cases = [
        ("the committed licence page", text, True),
        ("no switch", text.replace(SWITCH, "", 1), False),
        ("the switch after header.mast", text.replace(SWITCH + "</header>", "</header>" + SWITCH, 1), False),
        ("the switch in a header without the mast class", text.replace('<header class="mast">', '<header class="other">', 1), False),
        ("the switch after a nav without the nav class", text.replace('<nav class="nav"', '<nav class="links"', 1), False),
        ("the switch in a div at the end of header.mast", text.replace(
            SWITCH + "</header>", "<div>" + SWITCH + "</div></header>", 1), False),
        ("a comment after the switch in header.mast", text.replace(SWITCH + "</header>", SWITCH + "<!-- x --></header>", 1), False),
        ("the scheme.js line and the stylesheets moved into the body, in order", text.replace(loads, "", 1).replace(
            "<body>\n", "<body>\n" + loads, 1), False),
        ("the stylesheets moved into the body, after the scheme.js line", text.replace(sheets, "", 1).replace(
            "<body>\n", "<body>\n" + sheets, 1), False),
        ("the scheme.js line and the stylesheets in a second head inside the body", text.replace(loads, "", 1).replace(
            "<body>\n", "<body>\n<head>\n" + loads + "</head>\n", 1), False),
        ("no scheme.js line", text.replace(tag, "", 1), False),
        ("the scheme.js line with defer", text.replace(tag, tag.replace('"></script>', '" defer></script>'), 1), False),
        ("the scheme.js line after the first stylesheet", text.replace(tag, "", 1).replace("</head>", tag + "</head>", 1), False),
        ("a second scheme.js line", text[:sheet] + tag + text[sheet:], False),
        ("a second scheme.js in upper case with a character reference", text.replace(
            "</head>", f'<SCRIPT SRC="/assets/baseline/sch&#101;me.js?v={BASELINE}" defer></SCRIPT></head>', 1), False),
        ("the scheme.js line inside a comment, loaded in another spelling", text.replace(tag, "<!--" + tag.rstrip("\n")
            + f'--><script data-cfasync="false" src="/assets/baseline/sch&#101;me.js?v={BASELINE}"></script>\n', 1), False),
        ("an upper-case stylesheet before the scheme.js line", text.replace(
            tag, f'<LINK REL="stylesheet" HREF="/assets/baseline/fonts.css?v={BASELINE}">\n' + tag, 1), False),
        ("a second scheme.js load as the first of 2 src attributes", text.replace("</head>", '<SCRIPT SRC='
            f'"/assets/baseline/sch&#101;me.js?v={BASELINE}" src="/assets/baseline/copy.js?v={BASELINE}" defer></SCRIPT></head>', 1), False),
        ("a stylesheet before the scheme.js line as the first of 2 rel attributes", text.replace(
            tag, f'<LINK REL="stylesheet" REL="icon" HREF="/assets/baseline/fonts.css?v={BASELINE}">\n' + tag, 1), False),
        # The parsed reading allows it, but the header block must be byte for byte what mast() is meant to write.
        ("a newline between nav.nav and the switch", text.replace("</nav>" + SWITCH, "</nav>\n" + SWITCH, 1), False),
        ("a second element with data-scheme-toggle after header.mast", text.replace(
            SWITCH + "</header>", SWITCH + "</header>" + TOGGLE, 1), False),
        ("a second element with data-scheme-toggle in upper case", text.replace(
            SWITCH + "</header>", SWITCH + '</header><div DATA-SCHEME-TOGGLE hidden></div>', 1), False),
        ("a later stylesheet moved into the body", text.replace(later, "", 1).replace("<body>\n", "<body>\n" + later, 1), False),
        ("a later stylesheet in upper case at the end of the body", text.replace(
            "</body>", f'<LINK REL="stylesheet" HREF="/assets/baseline/baseline.css?v={BASELINE}">\n</body>', 1), False),
        ("a later stylesheet in a second head after the body", text.replace(later, "", 1).replace(
            "</body>\n", "</body>\n<head>\n" + later + "</head>\n", 1), False),
        # HTML5 ends the head at text other than whitespace, a start tag a head may not hold, or </br>; the loads
        # after it are in the body. A comment and whitespace leave it open.
        ("text before the scheme.js line", text.replace(tag, "x\n" + tag, 1), False),
        ("a no-break space before the scheme.js line", text.replace(tag, "&nbsp;\n" + tag, 1), False),
        ("a div before the scheme.js line", text.replace(tag, "<div></div>\n" + tag, 1), False),
        ("</br> before the scheme.js line", text.replace(tag, "</br>\n" + tag, 1), False),
        ("a comment and whitespace before the scheme.js line", text.replace(tag, "<!-- x -->\n \t\n" + tag, 1), True),
        # A browser ignores the slash on an element that is neither void nor in <svg>: it stays open, so the switch
        # becomes its child.
        ("a self-closing nav.nav before the switch", text.replace(SWITCH, '<nav class="nav"/>' + SWITCH, 1), False),
        ("a self-closing div first in header.mast", text.replace(
            '<header class="mast">', '<header class="mast"><div/>', 1), False),
    ]
    for name, page_html, passes in cases:
        try:
            generator.validate(page_html, page, config, "/", VENDOR)
            passed = True
        except generator.BuildError:
            passed = False
        if passed != passes:
            failures.append(f"scheme validation '{name}': {'passed' if passed else 'refused'}, expected the opposite")
        # The build test's helper must judge each case as the generator should.
        if (not scheme_problems("license/index.html", page_html, "/", config)) != passes:
            failures.append(f"scheme helper '{name}': {'refused' if passes else 'passed'}, expected the opposite")
    # Each case below must be refused by the rule it names, whatever else refuses it: the switch's place (class names
    # split on ASCII whitespace only, no INERT ancestor), or the pinned header block at the start of the body, or the
    # words of a link's rel.
    mast, end = '<header class="mast">', SWITCH + "</header>"
    placed = ("as the last child of header.mast", "does not end header.mast")
    pinned = ("the header block", "the header block")
    parted = ("a link whose rel holds white space other than ASCII whitespace",) * 2
    ruled = [
        # HTML reads this rel as 1 word, so the link is no stylesheet; str.split() parts it at the no-break space.
        ("a link before the scheme.js line whose rel holds a no-break space before stylesheet", text.replace(
            tag, f'<link rel="x\u00a0stylesheet" href="/assets/baseline/fonts.css?v={BASELINE}">\n' + tag, 1), parted),
        ("a no-break space in the mast class", text.replace(mast, '<header class="mast\u00a0x">', 1), placed),
        ("a no-break space in the nav class", text.replace('<nav class="nav"', '<nav class="nav\u00a0x"', 1), placed),
        ("header.mast inside noscript", text.replace(mast, "<noscript>" + mast, 1).replace(end, end + "</noscript>", 1), placed),
        ("header.mast inside template", text.replace(mast, "<template>" + mast, 1).replace(end, end + "</template>", 1), placed),
        ("a header 1 byte from the pinned markup", text.replace('aria-label="Site"', 'aria-label="site"', 1), pinned),
        # HTML5 closes the button and the header in it where the switch's button starts, so the switch leaves header.mast.
        ("header.mast wrapped in a button", text.replace(mast, "<button>" + mast, 1).replace(end, end + "</button>", 1),
         pinned),
        ("a div between the head and the body, around the header", text.replace("</head>\n", "</head>\n<div>", 1).replace(
            "</body>\n", "</body>\n</div>", 1), pinned),
    ] + [(f"header.mast inside {name}", text.replace(mast, f"<{name}>" + mast, 1).replace(end, end + f"</{name}>", 1),
          placed) for name in ADDED_INERT]
    for name, page_html, (generator_says, helper_says) in ruled:
        try:
            generator.validate(page_html, page, config, "/", VENDOR)
            refusal = ""
        except generator.BuildError as error:
            refusal = str(error)
        if generator_says not in refusal:
            failures.append(f"scheme validation '{name}': not refused by its rule ({refusal[:200] or 'passed'})")
        if not any(helper_says in problem for problem in scheme_problems("license/index.html", page_html, "/", config)):
            failures.append(f"scheme helper '{name}': not refused by its rule")
    return 2 * len(cases) + 2 * len(ruled)


def check_inert_validation(failures: list[str]) -> int:
    """The blocks, the h1, the robots meta and the landing page's About row validate() requires, called directly on
    committed pages, each moved inside noscript, raw text or canvas, whose content a browser with scripting on does
    not render as page elements."""
    generator = load_module(GENERATOR)
    config = json.loads((REPO_ROOT / "site-src/site.json").read_text(encoding="utf-8"))
    pages = {entry["id"]: entry for entry in config["pages"]}
    files = {"home": "site/index.html", "license": "site/license/index.html", "404": "site/404.html"}
    texts = {page_id: (REPO_ROOT / path).read_text(encoding="utf-8") for page_id, path in files.items()}
    skip, status, robots = generator.SKIP_LINK, generator.COPY_STATUS, '<meta name="robots" content="noindex, nofollow">'
    h1 = re.search(r"<h1>[^<]*</h1>", texts["license"]).group(0)
    about = about_line("/")
    cases = [
        ("the committed home page", "home", None, None, True),
        ("the About row only inside noscript", "home", about, f"<noscript>{about}</noscript>", False),
        ("the About row only inside canvas", "home", about, f"<canvas>{about}</canvas>", False),
        ("the h1 only inside canvas", "license", h1, f"<canvas>{h1}</canvas>", False),
        ("the committed licence page", "license", None, None, True),
        ("the committed 404 page", "404", None, None, True),
        ("the skip link only inside noscript", "license", skip, f"<noscript>{skip}</noscript>", False),
        ("the skip link only inside a title", "license", skip, f"<title>{skip}</title>", False),
        ("#copy-status only inside noscript", "license", status, f"<noscript>{status}</noscript>", False),
        ("the robots meta only inside noscript in the head", "404", robots, f"<noscript>{robots}</noscript>", False),
    ]
    for name, page_id, old, new, passes in cases:
        page_html = texts[page_id] if old is None else texts[page_id].replace(old, new, 1)
        if old is not None and old not in texts[page_id]:
            failures.append(f"inert validation '{name}': {old!r} is not in {files[page_id]}")
        try:
            generator.validate(page_html, pages[page_id], config, "/", VENDOR)
            passed = True
        except generator.BuildError:
            passed = False
        if passed != passes:
            failures.append(f"inert validation '{name}': {'passed' if passed else 'refused'}, expected the opposite")
        # The build test's helper must judge each About row case as the generator should.
        if page_id == "home" and (not about_problems("index.html", page_html, "/")) != passes:
            failures.append(f"About helper '{name}': {'refused' if passes else 'passed'}, expected the opposite")
    return len(cases) + sum(1 for _, page_id, *_ in cases if page_id == "home")


def check_inner_about_rows(failures: list[str]) -> int:
    """About markup on an inner page, read as the parsed class names of every element (split on ASCII whitespace
    only), with an INERT ancestor or not: validate(), called directly on the committed licence page, refuses it by
    its rule, and so does the build test's helper; a class name that only starts with about passes both. Both also
    refuse the About block's label in the page's text, split across elements (one with an attribute value that holds
    >, which a reader that strips tags misreads, included), written with a character reference or in upper case,
    interrupted by a soft hyphen, a zero-width joiner or a character of LABEL_IGNORED (format characters and
    default-ignorable code points), or split by a hidden element inside a noscript, where only the readings with
    scripting off show it (the generator's scripting_off() and the helper's labels()), the generator by its own rule
    (without those readings, the noscript paragraph case here would pass); in an attribute value (one that
    holds > included), a comment or lower-case prose, the label passes both. A page is not held to the page source
    grammar, so > in a value can reach this reading."""
    generator = load_module(GENERATOR)
    config = json.loads((REPO_ROOT / "site-src/site.json").read_text(encoding="utf-8"))
    page = next(entry for entry in config["pages"] if entry["id"] == "license")
    text = (REPO_ROOT / "site/license/index.html").read_text(encoding="utf-8")
    h1 = re.search(r"<h1>[^<]*</h1>", text).group(0)
    link = '<a href="/install/">Install</a>'
    class_rule, label_rule = "About markup (an element whose classes include about", "the About block's label in"
    cases = [
        (f'<p class="about">{link}</p>', class_rule),
        (f"<p class=about>{link}</p>", class_rule),
        (f"<p class='about'>{link}</p>", class_rule),
        (f'<p class="about x">{link}</p>', class_rule),
        (f"<noscript><p class=about>{link}</p></noscript>", class_rule),
        (f'<p class="about-us">{link}</p>', None),
        (f'<p class="about&nbsp;x">{link}</p>', None),
        (f"<p>{LABEL}</p>", label_rule),
        ("<p>About <em>this</em> project</p>", label_rule),
        ('<p>About <span title="a>b">this</span> project</p>', label_rule),
        ("<p>About th&#105;s project</p>", label_rule),
        ("<p>About this pro&shy;ject</p>", label_rule),
        ("<p>About this pro\u00adject</p>", label_rule),
        ("<p>About\u200d this project</p>", label_rule),
        *[(f"<p>About th{character}is project</p>", label_rule) for character in LABEL_IGNORED],
        ("<p>ABOUT THIS PROJECT</p>", label_rule),
        (f'<div class="region"><p class="lbl">{LABEL}</p></div>', label_rule),
        ("<noscript><p>About <span hidden>x</span>this project</p></noscript>", label_rule),
        (f'<p title="{LABEL}">x</p>', None),
        (f'<p title="x>{LABEL}">y</p>', None),
        (f"<!-- {LABEL} -->", None),
        ("<p>Send questions about this project to the maintainer.</p>", None),
    ]
    for row, rule in cases:
        passes = rule is None
        page_html = text.replace(h1, h1 + row, 1)
        try:
            generator.validate(page_html, page, config, "/", VENDOR)
            refusal = ""
        except generator.BuildError as error:
            refusal = str(error)
        if passes and refusal:
            failures.append(f"inner About row {row!r}: refused, expected to pass ({refusal[:200]})")
        elif not passes and rule not in refusal:
            failures.append(f"inner About row {row!r}: not refused by its rule ({refusal[:200] or 'passed'})")
        if (not about_problems("license/index.html", page_html, "/")) != passes:
            failures.append(f"About helper, inner About row {row!r}: {'refused' if passes else 'passed'}, expected the opposite")
    return 2 * len(cases)


def check_label_count(failures: list[str]) -> int:
    """The generator's label_count(), called directly: it counts the labels of 1 choice of
    its optional groups together, each group read left out and shown, a group inside another shown only with it. The
    keys stand for where a details or an img starts."""
    details, inner, img = (1, 0), (2, 0), (3, 0)
    cases = [
        # Each choice of the alt text carries 1 label (in upper case kept, as written left out): 1, not 2.
        ("an alt text that carries the label between its halves", ["About this", "ABOUT THIS PROJECT", "project"],
            [(), (img,), ()], 1),
        ("the label with the alt text left out, and once more after it", ["About this", "x", "project",
            "ABOUT THIS PROJECT"], [(), (img,), (), ()], 2),
        ("the label across a closed details", ["About this", "More information", "project"], [(), (details,), ()], 1),
        ("the label in an opened details", ["x", "About this project"], [(), (details,)], 1),
        ("the label across a closed details in an opened one", ["About this", "z", "project"],
            [(details,), (details, inner), ()], 1),
        ("no label in either state", ["About this", "x", "y", "project"], [(), (), (details,), ()], 0),
    ]
    for name, parts, chains, count in cases:
        if LOADED.label_count(parts, chains) != count:
            failures.append(f"label_count '{name}': {LOADED.label_count(parts, chains)}, expected {count}")
    return len(cases)


def check_value_signs(failures: list[str]) -> int:
    """VALUE_SIGNS, the generator's and the test's copy alike, holds only visible signs of So and No that NFC leaves
    as they are, none whitespace or a Default_Ignorable_Code_Point."""
    if LOADED.VALUE_SIGNS != VALUE_SIGNS:
        failures.append("the generator's VALUE_SIGNS differs from the test's copy")
    for sign in VALUE_SIGNS:
        if (unicodedata.category(sign) not in ("So", "No") or unicodedata.normalize("NFC", sign) != sign
                or sign.isspace() or any(first <= ord(sign) <= last for first, last in LOADED.DEFAULT_IGNORABLE)):
            failures.append(f"VALUE_SIGNS holds U+{ord(sign):04X}, which is not a visible sign of So or No")
    return 1 + len(VALUE_SIGNS)


def check_about_block(failures: list[str]) -> int:
    """The whole About block of specification 7.24 on the landing page: validate(), called directly on the committed
    landing page with 1 fault each, refuses by the block's rule (exactly 1 p.value, with no INERT ancestor, not
    hidden by itself or by an ancestor as tools/check-install-page.py reads hiding; the block once, byte for byte,
    directly after the end tag of that paragraph's region; the region and the block each with exactly the ancestors
    html, body, main and div.wrap; no other element whose classes include about), by the
    label's rule (the page's text, an img's alt text among it, and its text that shows, carry the block's label once,
    inside the block, in any letter case where the stylesheets show text in upper case, read after NFKD and with
    Latin small capitals as capitals, with an element that only aria-hidden="true" hides read as shown in 1 of the
    readings of the text that shows, each also with scripting off, and in either hero order), by the value
    paragraph's pin (no element but an a with only href or an em
    with no attribute, no character outside its lists after NFC, at least 1 letter) or by its region's (a p.lbl
    with text that shows, then the div that holds the p.value, and no text), and the build test's helper
    judges each case as the generator should. The label in an attribute value, a comment, prose in lower or mixed
    case, or a p.lbl.file in mixed case passes both, and so do the cases of RESET_PASSES, each wrapper of
    SHOWING_WRAPPERS around the value paragraph, a value paragraph of 1 word, one with whitespace, symbols and an em
    that its pin admits, one with e and U+0301, and an aria-hidden label in the value region."""
    generator = load_module(GENERATOR)
    config = json.loads((REPO_ROOT / "site-src/site.json").read_text(encoding="utf-8"))
    page = next(entry for entry in config["pages"] if entry["path"] == "")
    text = (REPO_ROOT / "site/index.html").read_text(encoding="utf-8")
    row, block, label = about_line("/"), about_block("/"), f'<p class="lbl">{LABEL}</p>'
    hero, value = '<div class="hero-text">', VALUE_REGION
    decoy = '<div class="region"><p class="value">x</p></div>'
    block_rule, label_rule = "the About block must appear exactly once", "the About block's label must appear"
    value_rule, region_rule = VALUE_PIN_RULE, REGION_PIN_RULE
    # The end of the value paragraph's text and its end tag, and its whole content up to that end tag.
    end, content = "outside its aim.</p>", text[text.index(VALUE) + len(VALUE):text.index("</p>", text.index(VALUE))]

    def end_in(close: str) -> str:
        return end.replace("</p>", close + "</p>", 1)
    cases = [
        ("the committed landing page", [], None),
        ("the row without its region and label", [(block, row)], block_rule),
        ("the block without its label", [(label, "")], block_rule),
        ("the row moved into the hero", [(block, block.replace(row, "", 1)), (hero, hero + row)], block_rule),
        ("the whole block moved into the hero", [(block, ""), (hero, hero + block)], block_rule),
        ("the block before the value paragraph's region", [(block, ""), (value, block + value)], block_rule),
        ("a line break before the block", [(block, "\n" + block)], block_rule),
        ("the exact row wrapped in a hidden div", [(row, f"<div hidden>{row}</div>")], block_rule),
        ("the value region and the block inside 1 hidden div", [(value, "<div hidden>" + value), (block, block + "</div>")],
            block_rule),
        ("the value region and the block inside 1 div with hidden=until-found",
            [(value, '<div hidden="until-found">' + value), (block, block + "</div>")], block_rule),
        ("the value region and the block inside noscript", [(value, "<noscript>" + value), (block, block + "</noscript>")],
            block_rule),
        ("the value paragraph with a hidden attribute", [('<p class="value">', '<p class="value" hidden>')], block_rule),
        ("the value paragraph with hidden=until-found", [('<p class="value">', '<p class="value" hidden="until-found">')],
            block_rule),
        ("a second exact row after the block", [(block, block + '<p class="about">x</p>')], block_rule),
        # A decoy p.value region authorized the boundary while any value paragraph's region could; now only the
        # page's 1 p.value may.
        ("the block moved after a decoy p.value region in the hero", [(block, ""), (hero, hero + decoy + block)],
            block_rule),
        ("a decoy p.value region directly before the block", [(block, decoy + block)], block_rule),
        ("a hidden decoy p.value region directly before the block",
            [(block, decoy.replace('"region"', '"region" hidden', 1) + block)], block_rule),
        ("a second p.value after the block", [(block, block + '<p class="value">x</p>')], block_rule),
        ("no p.value", [('<p class="value">', "<p>")], block_rule),
        ("the value paragraph's region without its class", [(value, '<div id="what-it-fixes">')], block_rule),
        # A browser's adoption agency moves the block out of an a around the value region and the block, and its
        # label into a new a; no element may wrap either, the a, a details or any other.
        ("an a around the value region and the block", [
            ('<a href="/license/">Apache License 2.0</a>', "Apache License 2.0"),
            (value, '<a href="/install/">' + value), (block, block + "</a>")], block_rule),
        ("an open details around the value region and the block",
            [(value, "<details open><summary>x</summary>" + value), (block, block + "</details>")], block_rule),
        ("a div around the value region and the block", [(value, "<div>" + value), (block, block + "</div>")],
            block_rule),
        # The page's text carries the block's label once, inside the block: a copy elsewhere is refused, and so is the
        # label moved out of the block, which only the condition that it come from inside the block refuses by the
        # label's rule.
        ("a second label region after the block", [(block, block + f'<div class="region">{label}</div>')], label_rule),
        ("a second label in a paragraph in the hero", [(hero, hero + f"<p>{LABEL}</p>")], label_rule),
        ("a second label in upper case after the block", [(block, block + f"<p>{LABEL.upper()}</p>")], label_rule),
        ("a second label split across inline elements after the block",
            [(block, block + "<p>About <em>this</em> project</p>")], label_rule),
        ("a second label split by an element whose attribute value holds >, after the block",
            [(block, block + '<p>About <span title="a>b">this</span> project</p>')], label_rule),
        ("a second label with a soft hyphen after the block", [(block, block + "<p>About this pro&shy;ject</p>")],
            label_rule),
        ("the block's label moved into the hero",
            [(label, '<p class="lbl"></p>'), (hero, hero + f"<p>{LABEL}</p>")], label_rule),
        ("a second label in an attribute", [(hero, hero + f'<p title="{LABEL}">x</p>')], None),
        ("a second label in an attribute value that holds >", [(hero, hero + f'<p title="x>{LABEL}">y</p>')], None),
        ("a second label in a comment", [(hero, hero + f"<!-- {LABEL} -->")], None),
        ("lower-case prose about this project",
            [(hero, hero + "<p>Send questions about this project to the maintainer.</p>")], None),
        # In an element that the stylesheets show in upper case, the label counts in any letter case; in prose, not.
        ("a second label in mixed case in a p.lbl after the block",
            [(block, block + f'<p class="lbl">{MIXED_LABEL}</p>')], label_rule),
        ("a second label in mixed case in a th after the block", [(block, block + LABEL_TH)], label_rule),
        ("mixed-case prose about this project",
            [(hero, hero + f"<p>Send questions {MIXED_LABEL} to the maintainer.</p>")], None),
        # A hidden element inside the label does not split it (the text that shows carries it), and where a reset
        # rule of higher specificity sets text-transform back to none, the label in mixed case does not count.
        ("a second label in mixed case split by a hidden span in a p.lbl after the block",
            [(block, block + '<p class="lbl">About <span hidden>x</span>This Project</p>')], label_rule),
        ("a second label in mixed case in a span.tag inside a p.lbl.file after the block",
            [(block, block + f'<p class="lbl file"><span class="tag">{MIXED_LABEL}</span></p>')], label_rule),
        ("the label in mixed case in a p.lbl.file after the block",
            [(block, block + f'<p class="lbl file">{MIXED_LABEL}</p>')], None),
        # The value paragraph holds no element but an a with only href or an em with no attribute, and no character
        # outside its list. A details in it is refused by the pin (and in a page source by the tree rules first), so
        # whether a browser shows the first summary of a closed one there does not arise.
        ("the value paragraph's content in a hidden span", [(VALUE, VALUE + "<span hidden>"), (end, end_in("</span>"))],
            value_rule),
        ("the value paragraph's content in an aria-hidden span",
            [(VALUE, VALUE + '<span aria-hidden="true">'), (end, end_in("</span>"))], value_rule),
        ("the value paragraph's content in noscript", [(VALUE, VALUE + "<noscript>"), (end, end_in("</noscript>"))],
            value_rule),
        ("the value paragraph's content in a details without open, after its summary",
            [(VALUE, VALUE + "<details><summary></summary>"), (end, end_in("</details>"))], value_rule),
        ("the value paragraph's content directly in a details without open",
            [(VALUE, VALUE + "<details>"), (end, end_in("</details>"))], value_rule),
        ("the value paragraph's content in the first summary of a details without open",
            [(VALUE, VALUE + "<details><summary>"), (end, end_in("</summary></details>"))], value_rule),
        ("the value paragraph holding only invisible characters", [(VALUE + content, VALUE + INVISIBLE)], value_rule),
        ("the value paragraph holding only U+2800", [(VALUE + content, VALUE + "&#x2800;")], value_rule),
        ("1 word of the value paragraph outside a hidden span",
            [(VALUE, VALUE + "Rules <span hidden>"), (end, end_in("</span>"))], value_rule),
        ("a value paragraph of 1 word", [(VALUE + content, VALUE + "Rules")], None),
        # Whitespace a browser shows as a space, currency and math symbols and an em with no attribute
        # pass; an em with an attribute and So outside VALUE_SIGNS do not. An img's alt text, Latin small capitals
        # and fullwidth Latin letters carry the label.
        ("a value paragraph with whitespace, symbols and an em",
            [(VALUE + content, VALUE + "Rules\r\n\tcost&nbsp;$1 + <em>tax</em>")], None),
        ("an em with a class in the value paragraph", [(VALUE + content, VALUE + 'Rules <em class="x">tax</em>')],
            value_rule),
        ("a black star in the value paragraph", [(VALUE + content, VALUE + "Rules &#x2605; 2026")], value_rule),
        # The signs of VALUE_SIGNS pass; an img alone is no label text in the value region; an img's alt text is read
        # kept and left out; and a closed details is read both closed and opened for the label.
        ("the signs of VALUE_SIGNS in the value paragraph",
            [(VALUE + content, VALUE + "Rules &copy; &reg; &trade; 20&deg; &frac14; &frac12; &frac34;")], None),
        ("the value region's label as an img with its text as alt text",
            [(REGION_LABEL, '<p class="lbl"><img src="/images/icons/cleanlanguage-medal.webp" '
                            'alt="What it gives you"></p>')], region_rule),
        ("a second label split by an img's alt text in a p.lbl after the block",
            [(block, block + '<p class="lbl">About <img src="/instructions/" alt="x">this project</p>')], label_rule),
        ("a second label split by a hidden span in a p.lbl in a closed details after the block",
            [(block, block + '<details><summary>x</summary><p class="lbl">About<span hidden>y</span>this project</p>'
                             "</details>")], label_rule),
        # A closed details is read closed and opened for the label, its folded content is no
        # text that shows of the value region's label, and the added signs of VALUE_SIGNS pass.
        ("a second label across a closed details after the block",
            [(block, block + "<details><summary>About this</summary><p>More information</p></details><p>project</p>")],
            label_rule),
        ("the value region's label folded in a closed details in a button",
            [(REGION_LABEL, '<p class="lbl"><button type="button"><details><summary></summary><p>What it gives you</p>'
                            "</details></button></p>")], region_rule),
        ("the added signs of VALUE_SIGNS in the value paragraph",
            [(VALUE + content, VALUE + "Rules&#x2120; x&sup2; &frac13; &frac23; &#x2189;")], None),
        # The pin reads the text after NFC: e and U+0301 pass; e and U+034F do not.
        ("a value paragraph with e and U+0301", [(VALUE + content, VALUE + "Cafe\u0301 rules")], None),
        ("a value paragraph with e and U+034F", [(VALUE + content, VALUE + "Cafe\u034f rules")], value_rule),
        ("a second label as an img's alt text in a p.lbl after the block",
            [(block, block + '<p class="lbl"><img src="/instructions/" alt="About This Project"></p>')], label_rule),
        ("a second label in Latin small capitals after the block",
            [(block, block + "<p>\u1d00\u0299\u1d0f\u1d1c\u1d1b \u1d1b\u029c\u026a\ua731 \u1d18\u0280\u1d0f\u1d0a\u1d07"
                              "\u1d04\u1d1b</p>")], label_rule),
        ("a second label in fullwidth Latin letters after the block",
            [(block, block + "<p>\uff21bout this \uff50roject</p>")], label_rule),
        # The value region holds exactly a p.lbl with text that shows, then the div that
        # holds the p.value, and no text; aria-hidden="true" alone hides nothing that a browser shows.
        ("the value region without its label", [(REGION_LABEL, "")], region_rule),
        ("the value region's label after its div", [(REGION_LABEL, ""), (VALUE_END, VALUE_END.replace(
            "</div></div>", "</div>" + REGION_LABEL + "</div>"))], region_rule),
        ("the value region's label twice", [(REGION_LABEL, REGION_LABEL * 2)], region_rule),
        ("the value region's label hidden", [(REGION_LABEL, '<p class="lbl" hidden>What it gives you</p>')],
            region_rule),
        ("the value region's label text in a span with the vh class",
            [(REGION_LABEL, '<p class="lbl"><span class="vh">What it gives you</span></p>')], region_rule),
        ("an empty label in the value region", [(REGION_LABEL, '<p class="lbl"></p>')], region_rule),
        ("the value region's div closed before the value paragraph",
            [("<div>" + VALUE, "<div></div>" + VALUE), (VALUE_END, VALUE_END.replace("</div></div>", "</div>"))],
            region_rule),
        ("text directly in the value region", [(value, value + "x")], region_rule),
        ("the value region's label as a p without the lbl class", [(REGION_LABEL, "<p>What it gives you</p>")],
            region_rule),
        ("a paragraph after the value region's div",
            [(VALUE_END, VALUE_END.replace("</div></div>", "</div><p>x</p></div>"))], region_rule),
        # A page source cannot carry this (a browser ends the p.lbl at the p.value's start tag), but validate() reads
        # a built page as the parser nests it.
        ("the value paragraph inside the value region's label", [
            ("What it gives you</p><div>" + VALUE, "What it gives you" + VALUE),
            (VALUE_END, VALUE_END.replace("</p></div></div>", "</p></p><div></div></div>"))], region_rule),
        ("an aria-hidden label in the value region",
            [(REGION_LABEL, '<p class="lbl" aria-hidden="true">What it gives you</p>')], None),
        # The block starts where the region's end tag ends as the parser reads that tag,
        # which may hold ASCII whitespace before its >.
        ("the value region's end tag with a space before its >", [("</div>" + block, "</div >" + block)], None),
        ("the value region's end tag with a line feed before its >", [("</div>" + block, "</div\n>" + block)], None),
        # The helper reads that end tag's name in any ASCII letter case, as the grammar does.
        ("the value region's end tag in upper case", [("</div>" + block, "</DIV>" + block)], None),
        ("a second label split by an aria-hidden span and a vh span in a p.lbl after the block",
            [(block, block + '<p class="lbl"><span aria-hidden="true">About this</span><span class="vh">Read more'
                              "</span> project</p>")], label_rule),
        ("a second label split by an aria-hidden img's alt text after the block",
            [(block, block + '<p>About <img src="/instructions/" alt="x" aria-hidden="true">this project</p>')],
            label_rule),
        # The helper reads the hero's narrow-width order, as the generator does, and both read the text that shows
        # with scripting off.
        ("a second label from the hero kicker About this and its image's alt text PROJECT",
            [(HERO_KICKER, '<p class="lbl gold">About this</p>'), (HERO_ALT, 'alt="PROJECT"')], label_rule),
        ("a second label split by a hidden span in a noscript paragraph after the block",
            [(block, block + "<noscript><p>About <span hidden>x</span>this project</p></noscript>")], label_rule),
    ] + [(name, [(block, block + snippet)], None) for name, snippet in RESET_PASSES] + [
        (f"the value paragraph inside {name}",
         [(VALUE, start + VALUE), (VALUE_END, VALUE_END.replace("</p>", "</p>" + end, 1))], rule)
        for wrappers, rule in ((HIDING_WRAPPERS, block_rule), (SHOWING_WRAPPERS, None)) for name, start, end in wrappers
    ]
    for name, edits, rule in cases:
        page_html = text
        for old, new in edits:
            if page_html.count(old) != 1:
                failures.append(f"About block '{name}': {old[:60]!r} is not once in site/index.html")
            page_html = page_html.replace(old, new, 1)
        try:
            generator.validate(page_html, page, config, "/", VENDOR)
            refusal = ""
        except generator.BuildError as error:
            refusal = str(error)
        if rule is None and refusal:
            failures.append(f"About block '{name}': refused, expected to pass ({refusal[:200]})")
        elif rule is not None and rule not in refusal:
            failures.append(f"About block '{name}': not refused by its rule ({refusal[:200] or 'passed'})")
        if (not about_problems("index.html", page_html, "/")) != (rule is None):
            failures.append(f"About helper, block '{name}': {'refused' if rule is None else 'passed'}, expected the opposite")
    return 2 * len(cases)


def check_uppercase_selectors(failures: list[str]) -> int:
    """The generator's UPPERCASE_SELECTORS and RESET_SELECTORS name exactly the selectors of the text-transform:
    uppercase and text-transform: none rules of the stylesheets every page loads, read here from those stylesheets,
    each a selector that selector_matches() reads; uppercase_coverage() refuses either list without any 1 of its
    selectors or with 1 that no such rule names, the stylesheets with 1 more such rule, at the top level or inside
    @media, and each text-transform that transform_rules() does not read, a property name with an escape (such as
    text\\2d transform) among them, and each small-capitals value of CAPS_PROPERTIES, or one it cannot read, so a
    coverage check that passes an incomplete or stale list, or a stylesheet it cannot read, fails here. Every
    Default_Ignorable_Code_Point falls outside the generator's VALUE_CATEGORIES."""
    listed, resets = list(LOADED.UPPERCASE_SELECTORS), list(LOADED.RESET_SELECTORS)
    sheets = [path.read_text(encoding="utf-8") for path in STYLESHEETS]
    unread = "which the generator does not read"
    # (name, the 2 lists, the stylesheet texts, the text of the problem expected, or None for none).
    cases = [("the generator's lists and the stylesheets", listed, resets, sheets, None)] + [
        (f"the list without {selector!r}", [other for other in listed if other != selector], resets, sheets,
            f"names {selector!r}, which UPPERCASE_SELECTORS lacks") for selector in listed] + [
        (f"the reset list without {selector!r}", listed, [other for other in resets if other != selector], sheets,
            f"names {selector!r}, which RESET_SELECTORS lacks") for selector in resets] + [
        ("1 more rule", listed, resets, sheets + [".added  >  b, .lbl { color: red; TEXT-TRANSFORM: UPPERCASE; }"],
            "names '.added > b', which UPPERCASE_SELECTORS lacks"),
        ("1 more rule inside @media", listed, resets,
            sheets + ["@media print { /* x */ .added { text-transform: uppercase } }"],
            "names '.added', which UPPERCASE_SELECTORS lacks"),
        ("1 more reset rule", listed, resets, sheets + [".added .x { text-transform: none }"],
            "names '.added .x', which RESET_SELECTORS lacks"),
        ("a stale selector in the list", listed + [".stale"], resets, sheets, "UPPERCASE_SELECTORS names '.stale'"),
        ("a stale selector in the reset list", listed, resets + [".stale"], sheets, "RESET_SELECTORS names '.stale'"),
        ("a full-width uppercase rule", listed, resets, sheets + [".added { text-transform: full-width uppercase }"],
            f"full-width uppercase in '.added', {unread}"),
        ("a text-transform from a custom property", listed, resets, sheets + [".added { text-transform: var(--tt) }"],
            f"var(--tt) in '.added', {unread}"),
        ("an important uppercase rule", listed, resets, sheets + [".added { text-transform: uppercase !important }"],
            f"uppercase !important in '.added', {unread}"),
        # A declaration before a nested rule is read as part of the nested rule's selector, so only the nesting
        # problem names it.
        ("a nested rule", listed, resets, sheets + [".added { text-transform: uppercase; .x { color: red } }"],
            f"a rule nested in the style rule '.added', {unread}"),
        ("a reset rule inside @media", listed, resets, sheets + ["@media print { .added { text-transform: none } }"],
            f"none in '.added' inside '@media print', {unread}"),
        ("an uppercase rule inside @layer", listed, resets,
            sheets + ["@layer x { .added { text-transform: uppercase } }"],
            f"uppercase in '.added' inside '@layer x', {unread}"),
        # A CSS escape spells text-transform here; a browser reads it as that property.
        ("an escaped property name", listed, resets, sheets + [".added { text\\2d transform: uppercase }"],
            "a property name with an escape, 'text\\\\2d transform', in '.added', " + unread),
        # Small capitals show the label in capital letters, which the label rule does not read, so a
        # caps value, or a value that cannot be read, of a property that can set them fails, in any rule or at-rule.
        ("a small-caps rule", listed, resets, sheets + [".added { font-variant: Small-Caps }"],
            f"font-variant: small-caps in '.added', {unread}"),
        ("an all-small-caps rule inside @media", listed, resets,
            sheets + ["@media print { .added { font-variant-caps: all-small-caps } }"],
            f"font-variant-caps: all-small-caps in '.added' inside '@media print', {unread}"),
        ("a font-variant-caps other than normal", listed, resets, sheets + [".added { font-variant-caps: unset }"],
            f"font-variant-caps: unset in '.added', {unread}"),
        ("a font shorthand with small-caps", listed, resets,
            sheets + ['.added { font: small-caps 500 1rem/1 "Public Sans", serif }'],
            f"font: small-caps 500 1rem/1 \"public sans\", serif in '.added', {unread}"),
        ("a system font", listed, resets, sheets + [".added { font: small-caption }"],
            f"font: small-caption in '.added', {unread}"),
        ("a small-capital font feature", listed, resets, sheets + ['.added { font-feature-settings: "smcp" 1 }'],
            f"font-feature-settings: \"smcp\" 1 in '.added', {unread}"),
        ("a font-variant from a custom property", listed, resets, sheets + [".added { font-variant: var(--fv) }"],
            f"font-variant: var(--fv) in '.added', {unread}"),
        ("a small-caps descriptor in @font-face", listed, resets,
            sheets + ["@font-face { font-family: x; font-variant: small-caps }"],
            f"font-variant: small-caps in '@font-face', {unread}"),
        ("an escaped property name in @font-face", listed, resets,
            sheets + ["@font-face { font-family: x; font\\2d variant: small-caps }"],
            "a property name with an escape, 'font\\\\2d variant', in '@font-face', " + unread),
        ("a font shorthand and a font-variant-caps that show no small capitals", listed, resets,
            sheets + ['.added { font: 500 clamp(1rem, 2vw, 2rem)/1 "Public Sans", serif; font-variant-caps: normal }'],
            None),
        # The grammar admits an attribute part only directly before ::before or ::after on the last compound, so a
        # text-transform rule whose selector carries one elsewhere, or a pseudo-element it does not name, fails.
        ("an attribute part without the pseudo-element", listed, resets,
            sheets + ["td[data-th] { text-transform: uppercase }"],
            "'td[data-th]' is not a selector that selector_matches() reads"),
        ("an attribute part on an ancestor compound", listed, resets,
            sheets + ["table[data-th] td::before { text-transform: uppercase }"],
            "'table[data-th] td::before' is not a selector that selector_matches() reads"),
        ("a pseudo-element other than ::before and ::after", listed, resets,
            sheets + ["p::first-line { text-transform: uppercase }"],
            "'p::first-line' is not a selector that selector_matches() reads"),
    ]
    for name, given, given_resets, texts, expected in cases:
        problems = uppercase_coverage(given, given_resets, texts)
        if expected is None and problems:
            failures.append(f"uppercase selectors, {name}: {problems}")
        elif expected is not None and not any(expected in problem for problem in problems):
            failures.append(f"uppercase selectors, {name}: {expected!r} not reported ({problems})")
    ignorable = [code for first, last in LOADED.DEFAULT_IGNORABLE for code in range(first, last + 1)
                 if unicodedata.category(chr(code)) in LOADED.VALUE_CATEGORIES]
    if ignorable:
        failures.append(f"VALUE_CATEGORIES admits Default_Ignorable_Code_Points: {[f'U+{c:04X}' for c in ignorable]}")
    # The 1.18.0 stacked-table rule's subject carries ::before, which both matchers read as matching no element.
    pseudo = ("table.stack td[data-th]::before", [("table", ["stack"]), ("td", [])])
    if LOADED.selector_matches(*pseudo) or matches(*pseudo):
        failures.append("uppercase selectors: a pseudo-element subject reads as matching an element")
    return len(cases) + 2


def check_uppercase_memory(failures: list[str]) -> int:
    """For every argument that 1 build of the committed sources gives uppercase_here(), it answers through
    UPPERCASE_SEEN what uppercase_matched() computes: after that build, where shown_upper() here must show upper case
    for the same arguments, with each selector list emptied and with the 2 exchanged on the loaded module, and with
    the limit set to 3, which the memory must reach and not pass. For 1 element, a classes list changed in place
    between 2 calls must change the answer. A wrong entry planted in the memory must be reported, so the comparison
    can fail."""
    generator = load_module(GENERATOR)
    here, asked = generator.uppercase_here, []
    generator.uppercase_here = lambda elements: (asked.append([(n, list(c)) for n, c in elements]), here(elements))[1]
    generator.build(REPO_ROOT)
    generator.uppercase_here = here
    distinct = list({repr(elements): elements for elements in asked}.values())

    def differing(label: str, given: list) -> list[str]:
        return [f"uppercase memory, {label}: {elements!r} reads {here(elements)!r} from the memory, not "
                f"{generator.uppercase_matched(elements)!r}" for elements in given
                if here(elements) is not generator.uppercase_matched(elements)]

    if len(distinct) < 100 or len(asked) < 10 * len(distinct) or len(generator.UPPERCASE_SEEN) != len(distinct):
        failures.append(f"uppercase memory: 1 build asked {len(asked)} times about {len(distinct)} distinct elements "
                        f"and left {len(generator.UPPERCASE_SEEN)} entries, so the memory is not what answers")
    failures.extend(differing("after 1 build", distinct))
    failures.extend(f"uppercase memory: shown_upper() reads {elements!r} otherwise" for elements in distinct
                    if (here(elements) is True) != shown_upper(elements, False))
    listed, resets = generator.UPPERCASE_SELECTORS, generator.RESET_SELECTORS
    for label, lists in (("no uppercase selector", ((), resets)), ("no reset selector", (listed, ())),
                         ("the lists exchanged", (resets, listed))):
        generator.UPPERCASE_SELECTORS, generator.RESET_SELECTORS = lists
        failures.extend(differing(label, distinct))
        if not lists[0] and any(here(elements) for elements in distinct):
            failures.append("uppercase memory: an answer of the full lists is given with no uppercase selector")
    generator.UPPERCASE_SELECTORS, generator.RESET_SELECTORS = listed, resets
    classes = ["plain"]
    first = here([("p", classes)])
    classes[:] = ["lbl"]
    if first is not None or here([("p", classes)]) is not True:
        failures.append("uppercase memory: a classes list changed in place between 2 calls keeps its first answer")
    generator.UPPERCASE_SEEN.clear()
    generator.UPPERCASE_SEEN_LIMIT = 3
    most = 0
    for elements in distinct[:50]:
        here(elements)
        most = max(most, len(generator.UPPERCASE_SEEN))
    if most != 3:
        failures.append(f"uppercase memory: it held {most} entries at a limit of 3")
    failures.extend(differing("at a limit of 3", distinct))
    generator.UPPERCASE_SEEN.clear()
    generator.UPPERCASE_SEEN[(tuple(listed), tuple(resets), (("p", ("lbl",)),))] = False
    if not differing("a planted wrong entry", [[("p", ["lbl"])]]):
        failures.append("uppercase memory: a wrong entry planted in the memory is not reported")
    return 11


def check_about_spacing(failures: list[str]) -> int:
    """The About row's spacing of specification 7.24 (1 ordinary space after each dot span and none before it) on the
    committed landing page, 1 fault each: validate(), called directly, refuses by the block's rule, and the build
    test's helper by its own rule. The 1.6.1 markup, no space after a dot, must also be refused by the helper's dot
    check, which reads no copy of the row; the row itself the helper reads from the pinned specification."""
    generator = load_module(GENERATOR)
    config = json.loads((REPO_ROOT / "site-src/site.json").read_text(encoding="utf-8"))
    page = next(entry for entry in config["pages"] if entry["path"] == "")
    text = (REPO_ROOT / "site/index.html").read_text(encoding="utf-8")
    row, block_rule = about_line("/"), "the About block must appear exactly once"
    spaced, pinned = "with no space after it, the 1.6.1 markup", "lacks the whole About block"
    cases = [
        ("no space after a dot (the 1.6.1 markup)", row.replace(ABOUT_DOT + " ", ABOUT_DOT), spaced),
        ("a space before a dot", row.replace("</a>" + ABOUT_DOT, "</a> " + ABOUT_DOT, 1), pinned),
        ("&nbsp; in place of a space", row.replace(ABOUT_DOT + " ", ABOUT_DOT + "&nbsp;", 1), pinned),
        ("2 spaces after a dot", row.replace(ABOUT_DOT + " ", ABOUT_DOT + "  ", 1), pinned),
    ]
    for name, new, helper_says in cases:
        if text.count(row) != 1 or new == row:
            failures.append(f"About spacing '{name}': the row is not once in site/index.html, or the fault is a no-op")
        page_html = text.replace(row, new, 1)
        try:
            generator.validate(page_html, page, config, "/", VENDOR)
            refusal = ""
        except generator.BuildError as error:
            refusal = str(error)
        if block_rule not in refusal:
            failures.append(f"About spacing '{name}': not refused by the block's rule ({refusal[:200] or 'passed'})")
        if not any(helper_says in problem for problem in about_problems("index.html", page_html, "/")):
            failures.append(f"About helper, spacing '{name}': not refused by its rule")
    return 2 * len(cases)


def check_generator_header(failures: list[str]) -> int:
    """A generator whose header function writes 1 byte other than the pinned header block, leaves out the hidden
    text of a nav page (site.json's nav_hidden), or wraps the unchanged block in a button, refuses to build."""
    source = GENERATOR.read_text(encoding="utf-8")
    at = source.index("\ndef mast(")
    mutants = [
        ("a 1-byte change to mast()", source[at:].replace('aria-label="Site"', 'aria-label="site"', 1)),
        ("mast() leaving out the hidden text of a nav page", source[at:].replace("{hidden}</a>')", "</a>')", 1)),
        ("mast() wrapping the header block in a button", source[at:].replace(
            "f'<header class=\"mast\">", "f'<button><header class=\"mast\">", 1).replace(
            "{SCHEME_SWITCH}</header>'", "{SCHEME_SWITCH}</header></button>'", 1)),
    ]
    for name, tail in mutants:
        if tail == source[at:]:
            failures.append(f"generator header: {name} changed nothing in tools/build-site.py")
            continue
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            mutant = root / "tools" / GENERATOR.name
            mutant.write_text(source[:at] + tail, encoding="utf-8")
            result = subprocess.run([sys.executable, "-I", str(mutant), "--root", str(root), "--out", str(Path(scratch) / "out")],
                                    capture_output=True, text=True)
            if result.returncode != 1 or "the header block" not in result.stderr:
                failures.append(f"generator header: {name} gave exit {result.returncode}, expected 1 with the "
                                f"header block refusal ({result.stderr.strip()[:200]})")
    return len(mutants)


# The site bar's links to the pages at /install/ and /use/, by the owner's ruling: the bar shows the labels Install it
# and Use it, and the word CleanLanguage follows each as visually hidden text (the class vh), for a screen reader to
# read; no check here runs one. BAR_LINKS gives, for each of the 2 links, the id of its page in
# site-src/site.json, the path of that page and the label. BAR_LINK is a link with its hidden text and BAR_PLAIN the
# same link without it; {current} is the aria-current attribute on that page's own bar and nothing on the others.
BAR_HIDDEN = "CleanLanguage"
BAR_LINKS = (("install", "install/", "Install it"), ("demo", "use/", "Use it"))
BAR_LINK = '<a href="/{path}"{current}>{label}<span class="vh"> {text}</span></a>'
BAR_PLAIN = '<a href="/{path}"{current}>{label}</a>'


def check_nav_hidden(failures: list[str]) -> int:
    """The hidden text of a site bar link, which site-src/site.json gives as a page's nav_hidden and the generator
    writes in a span.vh after the page's nav_label. The committed site-src/site.json gives each page of BAR_LINKS,
    the pages with the ids install and demo, its label (Install it and Use it) and the hidden text CleanLanguage,
    and the case fails when either entry lacks its member. Every page of a build of the fixture root carries each
    of the 2 links once in its bar in the form BAR_LINK, with aria-current on that link's own page only, and in the
    form BAR_PLAIN nowhere. With the member removed from 1 entry of the copy, every page carries that link once in
    the form BAR_PLAIN and nowhere with a span, and the other link as before, so each span comes from its own
    member alone. With the member of 1 entry set to a text that holds an ampersand, the bar carries it escaped. In
    each build, every page carries the hidden text CleanLanguage, in its span, once for each link whose member gives
    it and nowhere else.
    It reads the built markup, not a browser or a screen reader: that .vh hides its text from sight and leaves it
    to assistive technology is the stylesheet's rule, read from baseline.css and not checked here. On a generator
    that does not read nav_hidden, each of the 5 builds fails this case. It counts as 1 case for the committed
    members and 1 for each of the 5 builds."""
    config = json.loads((REPO_ROOT / "site-src/site.json").read_text(encoding="utf-8"))
    for page_id, path, label in BAR_LINKS:
        entry = next((page for page in config["pages"] if page["id"] == page_id), {})
        if (page_id not in config["nav"] or entry.get("path") != path or entry.get("nav_label") != label
                or entry.get("nav_hidden") != BAR_HIDDEN):
            failures.append(f"nav hidden text: site-src/site.json does not give the nav page with id {page_id}, at "
                            f"{path}, the nav_label {label!r} and the nav_hidden {BAR_HIDDEN!r} (found "
                            f"{entry.get('nav_label')!r} and {entry.get('nav_hidden')!r})")
    # Each build: its name, the change to the copy, and the text each link's member then holds (None: no member).
    committed = {page_id: BAR_HIDDEN for page_id, _, _ in BAR_LINKS}
    builds = [("the committed members", lambda root: None, committed)]
    for page_id, _, _ in BAR_LINKS:
        builds.append((f"the member of {page_id} removed",
                       lambda root, page_id=page_id: set_page(root, page_id, nav_hidden=None),
                       {**committed, page_id: None}))
        builds.append((f"a member of {page_id} that holds an ampersand",
                       lambda root, page_id=page_id: set_page(root, page_id, nav_hidden="Clean & Language"),
                       {**committed, page_id: "Clean & Language"}))
    for name, change, members in builds:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            change(root)
            out = Path(scratch) / "out"
            result = run(root, "--out", str(out))
            if result.returncode != 0:
                failures.append(f"nav hidden text, {name}: the build gave exit {result.returncode}, expected 0 "
                                f"({result.stderr.strip()[:200]})")
                continue
            pages = sorted(page.relative_to(out).as_posix() for page in out.rglob("*.html"))
            for _, path, _ in BAR_LINKS:
                if path + "index.html" not in pages:
                    failures.append(f"nav hidden text, {name}: the build wrote no {path}index.html ({pages})")
            for page in pages:
                text = (out / page).read_text(encoding="utf-8")
                for page_id, path, label in BAR_LINKS:
                    current = ' aria-current="page"' if page == path + "index.html" else ""
                    other = "" if current else ' aria-current="page"'
                    member = members[page_id]
                    held = (BAR_PLAIN.format(path=path, current="{current}", label=label) if member is None else
                            BAR_LINK.format(path=path, current="{current}", label=label,
                                            text=html.escape(member, quote=False)))
                    if text.count(held.format(current=current)) != 1 or held.format(current=other) in text:
                        failures.append(f"nav hidden text, {name}: {page} does not carry "
                                        f"{held.format(current=current)!r} exactly once, or carries "
                                        f"{held.format(current=other)!r}")
                    # The link in any other form: without its span where the member is set, and with a span of
                    # any text where it is not; the start of the link's span is the same for every text.
                    absent = (BAR_LINK.format(path=path, current="{current}", label=label, text="").removesuffix(
                        "</span></a>") if member is None else BAR_PLAIN.format(path=path, current="{current}",
                                                                              label=label))
                    for attribute in ("", ' aria-current="page"'):
                        if absent.format(current=attribute) in text:
                            failures.append(f"nav hidden text, {name}: {page} carries "
                                            f"{absent.format(current=attribute)!r}")
                # The hidden text anywhere on the page: once for each link whose member gives it, and no more, so
                # a span of a removed member that stands outside its link fails as well.
                span = f'<span class="vh"> {BAR_HIDDEN}</span>'
                given = list(members.values()).count(BAR_HIDDEN)
                if text.count(span) != given:
                    failures.append(f"nav hidden text, {name}: {page} carries {span!r} {text.count(span)} times, "
                                    f"not {given}")
    return 1 + len(builds)


# The project's name on the pages, by the owner's ruling: 1 word, CleanLanguage. NAME_TWO_WORDS is the earlier form.
# The texts the ruling fixes, each as the generator writes it into the built page, line ends included: on /use/ the
# title (USE_TITLE), the label with the h1 (USE_HEAD) and the earlier h1's sentence as the lead line (USE_LEAD), with
# the generator's page rail on 1 line between the h1 and the lead line (USE_RAIL: its start tag and its end tag); on
# /install/ the title (INSTALL_TITLE), the start of the content with the h1 (INSTALL_HEAD), which holds no label, and
# the end of the content from the end tag of its last fold to the end tag of main (INSTALL_END), which holds no
# closing block (div.next) and no link to /use/.
NAME_TWO_WORDS = "Clean Language"
USE_TITLE = "<title>Use CleanLanguage | CleanLanguage.ai</title>"
USE_HEAD = '<p class="lbl first">Use</p>\n<h1>Use CleanLanguage</h1>\n'
USE_RAIL = ('<nav class="rail" aria-label="On this page">', "</nav>")
USE_LEAD = '\n<p class="lead">The same facts, in fewer words.</p>'
INSTALL_TITLE = "<title>Install CleanLanguage | CleanLanguage.ai</title>"
INSTALL_HEAD = '<div class="wrap"><div class="doc"><h1>Install CleanLanguage</h1>\n'
INSTALL_END = "</details>\n</div></div>\n</main>\n"
# (built page, name, pattern): project_name_problems() finds each pattern exactly once in its page. Each is 1 exact
# text, but that of /use/ with the h1, which holds any text without a line end between the 2 tags of USE_RAIL: the
# rail starts its line with its start tag and ends it with its end tag.
NAME_PIECES = (
    ("use/index.html", "the title", re.escape(USE_TITLE)),
    ("use/index.html", "the label, the h1, 1 line and the lead line",
     re.escape(USE_HEAD + USE_RAIL[0]) + "[^\n]*" + re.escape(USE_RAIL[1] + USE_LEAD)),
    ("install/index.html", "the title", re.escape(INSTALL_TITLE)),
    ("install/index.html", "the start of the content with the h1", re.escape(INSTALL_HEAD)),
    ("install/index.html", "the end of the content", re.escape(INSTALL_END)),
)
# (built page, word, count): the page holds exactly that many class attributes with that word, as class_count()
# counts them: 1 lead line on /use/, and on /install/ no closing block (next) and no closing link (start).
NAME_CLASSES = (("use/index.html", "lead", 1), ("install/index.html", "next", 0), ("install/index.html", "start", 0))
# The files under site-src that project_name_problems() does not read for the name, each with the reason. It reads
# every .html file there as markup, every .md file there in the same way, and every .json file there by its parsed
# strings. site-src/README.md, the maintenance notes, is such a .md file: no page is built from it and no other
# check holds its content, so it is read here and has no entry below.
NAME_UNREAD = {
    "site-src/assets/site.css": "site_css_problems() holds it to the sha256 SITE_CSS_PIN",
    "site-src/site-template.sha256": "check_template_digest() holds it to the 1 line TEMPLATE_DIGEST_LINE",
}
# The built pages that project_name_problems() does not read for the name, each with the reason: the generator makes
# its content from 1 of the skill's own files, which this test does not hold to the 1-word form.
NAME_SKILL_PAGES = {
    "examples/index.html": "its pairs are those of the skill's references/examples.md; its commentary is read in "
                           "site-src/examples-commentary.json",
    "channels/index.html": "its lists are those of the skill's references/context-modes.md",
    "checklist/index.html": "its checklist is the skill's references/qa-checklist.md",
    "for-ai/index.html": "its Instructions block is site/downloads/cleanlanguage-instructions.md, exactly",
}
ABOUT_H1 = "<h1>About CleanLanguage</h1>"
ABOUT_UP = '<a href="{{base}}">Home</a>'
# The closing block of the earlier install page, as a page source writes it, which the page no longer holds.
SOURCE_NEXT = ('<div class="next"><p>Try the standard on your own writing.</p><a class="start" href="{{base}}use/">Next: '
               'Use CleanLanguage <span class="arrow" aria-hidden="true">&rarr;</span></a></div>\n')
# (name, source, text in the committed source, text in its place, the start of the problem it must give, or None
# where it must give no problem): each puts 1 of those texts back to its earlier form in a copy, or the 2 words into
# a source in another place or form, and the copy then builds. A fault with None as the text in the committed source
# writes its source as a new file.
NAME_FAULTS = (
    ("the earlier h1 of /use/", PAGE, "<h1>Use CleanLanguage</h1>", "<h1>The same facts, in fewer words</h1>",
     "use/index.html holds the label, the h1, 1 line and the lead line 0 times"),
    ("no lead line on /use/", PAGE, '<p class="lead">The same facts, in fewer words.</p>\n', "",
     "use/index.html holds the label, the h1, 1 line and the lead line 0 times"),
    ("another label before the h1 of /use/", PAGE, '<p class="lbl first">Use</p>', '<p class="lbl first">Demo</p>',
     "use/index.html holds the label, the h1, 1 line and the lead line 0 times"),
    ("the closing block of the earlier page, with its link, at the end of /install/", "site-src/pages/install.html",
     "</details>\n</div>\n", "</details>\n" + SOURCE_NEXT + "</div>\n",
     "install/index.html holds 1 class attributes with the word next"),
    ("a label before the h1 of /install/", "site-src/pages/install.html", '<div class="doc"><h1>',
     '<div class="doc"><p class="lbl first">Install</p>\n<h1>',
     "install/index.html holds the start of the content with the h1 0 times"),
    ("the title of /install/ in 2 words", "site-src/site.json", '"title": "Install CleanLanguage"',
     '"title": "Install Clean Language"', "install/index.html holds the title 0 times"),
    ("a page source that names the project in 2 words", "site-src/pages/about.html", ABOUT_H1,
     "<h1>About Clean Language</h1>", "site-src/pages/about.html names"),
    ("a page source with a line end between the 2 words", "site-src/pages/about.html", ABOUT_H1,
     "<h1>About Clean\nLanguage</h1>", "site-src/pages/about.html names"),
    ("a page source with 2 spaces between the 2 words", "site-src/pages/about.html", ABOUT_H1,
     "<h1>About Clean  Language</h1>", "site-src/pages/about.html names"),
    ("a page source with a tab between the 2 words", "site-src/pages/about.html", ABOUT_H1,
     "<h1>About Clean\tLanguage</h1>", "site-src/pages/about.html names"),
    ("a page source with a no-break space between the 2 words", "site-src/pages/about.html", ABOUT_H1,
     "<h1>About Clean\u00a0Language</h1>", "site-src/pages/about.html names"),
    ("a page source with the entity of a no-break space between the 2 words", "site-src/pages/about.html", ABOUT_H1,
     "<h1>About Clean&nbsp;Language</h1>", "site-src/pages/about.html names"),
    ("a page source with the entity of an en space between the 2 words", "site-src/pages/about.html", ABOUT_H1,
     "<h1>About Clean&ensp;Language</h1>", "site-src/pages/about.html names"),
    ("a page source with a tag between the 2 words", "site-src/pages/about.html", ABOUT_H1,
     "<h1>About Clean <span>Language</span></h1>", "site-src/pages/about.html names"),
    ("a page source with a tag inside the first word", "site-src/pages/about.html", ABOUT_H1,
     "<h1>About Cle<span>an</span> Language</h1>", "site-src/pages/about.html names"),
    ("a page source with a tag around the first word and the second word directly after it",
     "site-src/pages/about.html", ABOUT_H1, "<h1>About <strong>Clean</strong>Language</h1>",
     "site-src/pages/about.html names"),
    ("a page source with a tag between the 2 words and, before the h1, a comment that holds an = and a quote",
     "site-src/pages/about.html", ABOUT_H1, '<!-- note="x --><h1>About Clean <span>Language</span></h1>',
     "site-src/pages/about.html names"),
    ("a page source with the 2 words far apart, a comment that holds an = and a quote and other text between them",
     "site-src/pages/about.html", ABOUT_H1,
     ABOUT_H1 + '<p>Keep it Clean <!-- x=" --> and tidy. <a href="{{base}}">Language</a></p>', None),
    ("a page source with a tag inside the second word", "site-src/pages/about.html", ABOUT_H1,
     "<h1>About Clean Lang<span>uage</span></h1>", "site-src/pages/about.html names"),
    ("a page source with the 2 words in an alt text", "site-src/pages/about.html", ABOUT_H1,
     ABOUT_H1 + '<img src="{{base}}images/icons/cleanlanguage-medal.webp" alt="Clean Language">',
     "site-src/pages/about.html names"),
    ("a page source with the 2 words in the aria-label of a link", "site-src/pages/about.html", ABOUT_UP,
     ABOUT_UP.replace(">", ' aria-label="Clean Language">', 1), "site-src/pages/about.html names"),
    ("a page source with the 2 words in a comment", "site-src/pages/about.html", ABOUT_H1,
     ABOUT_H1 + "<!-- Clean Language -->", "site-src/pages/about.html names"),
    ("a string of site.json with a no-break space between the 2 words", "site-src/site.json",
     '"description": "CleanLanguage is published', '"description": "Clean\\u00a0Language is published',
     "site-src/site.json names"),
    ("a member name of site.json in the 2 words", "site-src/site.json", '"description": "CleanLanguage is published',
     '"Clean Language": "", "description": "CleanLanguage is published', "site-src/site.json names"),
    ("the commentary of /examples/ with the 2 words", "site-src/examples-commentary.json", '"Either fact can lead,',
     '"In Clean Language either fact can lead,', "site-src/examples-commentary.json names"),
    ("the maintenance notes with the 2 words", "site-src/README.md", "# CleanLanguage website",
     "# Clean Language website", "site-src/README.md names"),
    ("a new file under site-src that nothing reads", "site-src/pages/note.txt", None, "Clean Language\n",
     "site-src/pages/note.txt is not read"),
)
BUILT_FOLD_END = INSTALL_END.removesuffix("\n</div></div>\n</main>\n")
BUILT_INSTALL_LEAD = '<p class="meta">'
BUILT_USE_LABEL = '<p class="lbl first">Use</p>'
BUILT_USE_LEAD = USE_LEAD.removeprefix("\n")
# (name, built page, text in the built page, text in its place, the start of the problem it must give, or None where
# it must give no problem): each is put into the build of the committed sources.
BUILT_FAULTS = (
    ("a built page that names the project in 2 words", "about/index.html", ABOUT_H1,
     "<h1>About Clean&nbsp;Language</h1>", "the built page about/index.html names"),
    # The generator refuses a br and a title attribute in a page source, so these 2 stand in a built page only.
    ("a built page with a br between the 2 words", "about/index.html", ABOUT_H1, "<h1>About Clean<br>Language</h1>",
     "the built page about/index.html names"),
    ("a built page with the 2 words in a link title", "about/index.html", '<a href="/">Home</a>',
     '<a href="/" title="Clean Language">Home</a>', "the built page about/index.html names"),
    ("a built page with a tag inside the first word and after it a br in capitals with an attribute without quotes",
     "about/index.html", ABOUT_H1, "<h1>About Cle<b>an</b><BR clear=all>Language</h1>",
     "the built page about/index.html names"),
    ("a built page with a div between the 2 words", "about/index.html", ABOUT_H1,
     "<h1>About Clean<div>Language</div></h1>", "the built page about/index.html names"),
    # The generator refuses a zero-width space in a page source, so this stands in a built page only.
    ("a built page with a zero-width space after the first word", "about/index.html", ABOUT_H1,
     "<h1>About Clean\u200b Language</h1>", "the built page about/index.html names"),
    # A tag of NAME_MARKUP holds no opening bracket: the <a that is not closed is no tag, so the 2 words stand with
    # other text between them and are not counted.
    ("a built page with an opening bracket and a tag between the 2 words", "about/index.html", ABOUT_H1,
     "<h1>About Clean<a <b>Language</h1>", None),
    ("the h1 of /use/ in a comment", "use/index.html", "<h1>Use CleanLanguage</h1>",
     "<!-- <h1>Use CleanLanguage</h1> -->", "use/index.html holds the label, the h1, 1 line and the lead line 0 times"),
    ("a second h1 of /use/ in upper case", "use/index.html", "<h1>Use CleanLanguage</h1>",
     "<h1>Use CleanLanguage</h1><H1>Use it</H1>", "use/index.html holds 2 h1 start tags"),
    ("the lead line of /use/ in a comment", "use/index.html", BUILT_USE_LEAD, f"<!-- {BUILT_USE_LEAD} -->",
     "use/index.html holds the label, the h1, 1 line and the lead line 0 times"),
    ("a second lead line on /use/, its class with 2 words", "use/index.html", BUILT_USE_LEAD,
     BUILT_USE_LEAD + '\n<p class="note lead">In fewer words.</p>',
     "use/index.html holds 2 class attributes with the word lead"),
    ("an h2 before the page rail of /use/, on its line", "use/index.html", USE_RAIL[0],
     "<h2>Use it</h2>" + USE_RAIL[0], "use/index.html holds the label, the h1, 1 line and the lead line 0 times"),
    ("an open hidden div after the page rail of /use/, on its line", "use/index.html", USE_RAIL[1] + USE_LEAD,
     USE_RAIL[1] + "<div hidden>" + USE_LEAD,
     "use/index.html holds the label, the h1, 1 line and the lead line 0 times"),
    ("a line between the page rail and the lead line of /use/ that holds an open hidden div and ends as the rail "
     "does", "use/index.html", USE_RAIL[1] + USE_LEAD, USE_RAIL[1] + "\n<div hidden>" + USE_RAIL[1] + USE_LEAD,
     "use/index.html holds the label, the h1, 1 line and the lead line 0 times"),
    ("a comment on /use/ that starts before the label and does not end", "use/index.html", BUILT_USE_LABEL,
     "<!-- " + BUILT_USE_LABEL, "use/index.html holds a comment"),
    ("a <? on /use/ before the label", "use/index.html", BUILT_USE_LABEL, "<?note " + BUILT_USE_LABEL,
     "use/index.html holds a comment"),
    ("a second title on /use/", "use/index.html", "<title>", "<title>Use it</title><title>",
     "use/index.html holds 2 title start tags"),
    ("no title on /use/", "use/index.html", "<title>Use CleanLanguage | CleanLanguage.ai</title>\n", "",
     "use/index.html holds 0 title start tags"),
    ("an empty title on /use/", "use/index.html", USE_TITLE, "<title></title>",
     "use/index.html holds the title 0 times"),
    ("the h1 of /install/ without the name", "install/index.html", "<h1>Install CleanLanguage</h1>",
     "<h1>Install</h1>", "install/index.html holds the start of the content with the h1 0 times"),
    ("a label before the h1 of /install/", "install/index.html", "<h1>Install CleanLanguage</h1>",
     '<p class="lbl first">Set up</p>\n<h1>Install CleanLanguage</h1>',
     "install/index.html holds the start of the content with the h1 0 times"),
    ("a second h1 on /install/", "install/index.html", "<h1>Install CleanLanguage</h1>",
     "<h1>Install CleanLanguage</h1><h1>Install it</h1>", "install/index.html holds 2 h1 start tags"),
    ("a comment on /install/", "install/index.html", "<h1>Install CleanLanguage</h1>",
     "<h1>Install CleanLanguage</h1><!-- Install it -->", "install/index.html holds a comment"),
    ("the title of /install/ in a comment", "install/index.html", INSTALL_TITLE,
     f"<!-- {INSTALL_TITLE} --><title>Install</title>", "install/index.html holds 2 title start tags"),
    ("a label with its class in single quotes after the last fold of /install/", "install/index.html", INSTALL_END,
     INSTALL_END.replace(BUILT_FOLD_END, BUILT_FOLD_END + "<p class='lbl'>Next</p>"),
     "install/index.html holds the end of the content 0 times"),
    ("a div and a label after the last fold of /install/", "install/index.html", INSTALL_END,
     INSTALL_END.replace(BUILT_FOLD_END, BUILT_FOLD_END + '<div></div><p class="lbl">Next</p>'),
     "install/index.html holds the end of the content 0 times"),
    ("a div after the last fold of /install/", "install/index.html", INSTALL_END,
     INSTALL_END.replace(BUILT_FOLD_END, BUILT_FOLD_END + "<div></div>"),
     "install/index.html holds the end of the content 0 times"),
    ("a closing link on /install/, its class without quotes", "install/index.html", BUILT_INSTALL_LEAD,
     '<a class=start href="/use/">Next: Use it</a>' + BUILT_INSTALL_LEAD,
     "install/index.html holds 1 class attributes with the word start"),
    ("a closing block on /install/, its class in capitals and single quotes, with a space on each side of the = and "
     "with a character reference", "install/index.html", BUILT_INSTALL_LEAD,
     "<div CLASS = 'end NE&#88;T'></div>" + BUILT_INSTALL_LEAD,
     "install/index.html holds 1 class attributes with the word next"),
    ("a div on /install/ with a longer class word", "install/index.html", BUILT_INSTALL_LEAD,
     '<div class="nextstep"></div>' + BUILT_INSTALL_LEAD, None),
    ("the end of the content of /install/ twice", "install/index.html", INSTALL_END, INSTALL_END + INSTALL_END,
     "install/index.html holds the end of the content 2 times"),
    ("a label after the content of /install/, on the line of its end tags", "install/index.html", INSTALL_END,
     INSTALL_END.replace("</div></div>", '</div></div><p class="lbl">Next</p>'),
     "install/index.html holds the end of the content 0 times"),
)
# The 2 words of NAME_TWO_WORDS as earlier_name() finds them: the letters of the first word, then 1 or more of white
# space (\s) or a tag, then the letters of the second word, in that letter case. A tag (NAME_MARKUP) is a <, then any
# characters other than < and >, then a >; any number of tags may also stand between 2 letters of a word.
NAME_MARKUP = "<[^<>]*>"
NAME_APART = re.compile(f"(?:\\s|{NAME_MARKUP})+".join(f"(?:{NAME_MARKUP})*".join(word)
                                                       for word in NAME_TWO_WORDS.split()))
# A class attribute as class_count() reads it: the word class in any letter case, an = with white space around it
# or none, and the value up to its closing quote or, where it starts with no quote, up to white space or a >.
CLASS_VALUE = re.compile(r"""class\s*=\s*("[^"]*"|'[^']*'|[^\s>]*)""", re.IGNORECASE)


def earlier_name(text: str) -> int:
    """How often NAME_APART matches in 1 text: ``text`` with its character references resolved (html.unescape) and
    then its format characters taken away (Unicode category Cf, which holds the zero-width space and the soft
    hyphen). The pattern reads only what stands between the letters of the 2 words, wherever they stand in that
    text, so in an attribute, a comment and a script too; white space is what \\s matches, which holds the no-break
    space. Not seen: the 2 words in other letter case; a name that a script or a style sheet puts together; and the
    2 words with anything between them in that text but white space and tags (NAME_MARKUP)."""
    return len(NAME_APART.findall("".join(character for character in html.unescape(text)
                                          if unicodedata.category(character) != "Cf")))


def class_count(page: str, word: str) -> int:
    """How many class attributes of ``page``, as CLASS_VALUE finds them anywhere in its text, hold ``word``: the
    value has its character references resolved and is split at its quotes and at white space as str.split() reads
    it, letter case ignored. Not seen: a class that a script sets."""
    return sum(word in html.unescape(value).replace('"', " ").replace("'", " ").lower().split()
               for value in CLASS_VALUE.findall(page))


def json_strings(value) -> list[str]:
    """Each string of a parsed JSON value: each member name and each string value, at any depth."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [text for name, member in value.items() for text in [name, *json_strings(member)]]
    return [text for member in value for text in json_strings(member)] if isinstance(value, list) else []


def project_name_problems(root: Path, out: Path) -> list[str]:
    """What keeps the sources under ``root`` and the build of them in ``out`` from the texts above. It reads text,
    not a tree of elements. A file under site-src that holds NAME_TWO_WORDS, as earlier_name() counts it: a .html
    or .md file in its text, a .json file in the sum over its parsed strings; any other file there is a problem
    unless NAME_UNREAD names it. A built .html page not in NAME_SKILL_PAGES that holds NAME_TWO_WORDS. A pattern of
    NAME_PIECES that its page does not hold exactly once. For /use/ and /install/ each: a <! after the doctype that
    starts the page, or a <?, either of which starts a comment; and, letter case ignored, a count of <h1 or of
    <title other than 1. A word of NAME_CLASSES that class_count() does not find in its page as often as its entry
    says. Not seen: 2 words in the 4 pages of NAME_SKILL_PAGES, what earlier_name() and class_count() do not see, an
    element around or before a piece, or in the page rail, that hides it, and a text added beside a piece that none
    of these counts reads, such as a second label. A .md file is read as a .html file is, not as Markdown, so the
    2 words with a mark of Markdown between them, such as an asterisk, are not seen either."""
    problems = []
    for source in sorted(path for path in (root / "site-src").rglob("*") if path.is_file()):
        relative = source.relative_to(root).as_posix()
        if source.suffix in (".html", ".md"):
            count = earlier_name(source.read_text(encoding="utf-8"))
        elif source.suffix == ".json":
            count = sum(earlier_name(text) for text in json_strings(json.loads(source.read_text(encoding="utf-8"))))
        else:
            count = 0
            if relative not in NAME_UNREAD:
                problems.append(f"{relative} is not read for the name, and NAME_UNREAD gives no reason")
        if count:
            problems.append(f"{relative} names the project in 2 words {count} times")
    for page in sorted(path.relative_to(out).as_posix() for path in out.rglob("*.html")):
        count = 0 if page in NAME_SKILL_PAGES else earlier_name((out / page).read_text(encoding="utf-8"))
        if count:
            problems.append(f"the built page {page} names the project in 2 words {count} times")
    pages = {page: (out / page).read_text(encoding="utf-8") for page in ("use/index.html", "install/index.html")}
    for page, name, pattern in NAME_PIECES:
        count = len(re.findall(pattern, pages[page]))
        if count != 1:
            problems.append(f"{page} holds {name} {count} times, not once, in the text that this test holds")
    for page, text in pages.items():
        if "<!" in text.removeprefix("<!doctype html>") or "<?" in text:
            problems.append(f"{page} holds a comment")
        for tag in ("h1", "title"):
            count = text.lower().count("<" + tag)
            if count != 1:
                problems.append(f"{page} holds {count} {tag} start tags, not 1")
    for page, word, wanted in NAME_CLASSES:
        count = class_count(pages[page], word)
        if count != wanted:
            problems.append(f"{page} holds {count} class attributes with the word {word}, not {wanted}, as "
                            "class_count() finds them in its text")
    return problems


def check_project_name(failures: list[str]) -> int:
    """A build of the fixture root gives project_name_problems() no problem; with each fault of NAME_FAULTS in the
    copy, the build still exits 0 and project_name_problems() gives a problem that starts as that fault says, or
    none where it says None; and with each fault of BUILT_FAULTS in the build of the committed sources, it gives
    such a problem, or none where the fault says None. It reads the built markup and the sources, not a browser. It
    counts as 1 case for the committed sources and 1 for each fault."""
    for name, relative, old, new, start in (("the committed sources", None, "", "", None),) + NAME_FAULTS:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            if relative is not None and old is None:
                (root / relative).write_text(new, encoding="utf-8")
            elif relative is not None:
                edit(root, relative, old, new)
            out = Path(scratch) / "out"
            result = run(root, "--out", str(out))
            if result.returncode != 0:
                failures.append(f"project name, {name}: the build gave exit {result.returncode}, expected 0 "
                                f"({result.stderr.strip()[:200]})")
                continue
            problems = project_name_problems(root, out)
            if start is None and problems:
                failures.append(f"project name, {name}: {'; '.join(problems)}")
            if start is not None and not any(problem.startswith(start) for problem in problems):
                failures.append(f"project name, {name}: no problem that starts with {start!r} ({problems})")
            for name, page, old, new, start in BUILT_FAULTS if relative is None else ():
                committed = (out / page).read_bytes()
                edit(out, page, old, new)
                problems = project_name_problems(root, out)
                (out / page).write_bytes(committed)
                if start is None and problems:
                    failures.append(f"project name, {name}: {'; '.join(problems)}")
                if start is not None and not any(problem.startswith(start) for problem in problems):
                    failures.append(f"project name, {name}: no problem that starts with {start!r} ({problems})")
    return 1 + len(NAME_FAULTS) + len(BUILT_FAULTS)


def check_generator_about(failures: list[str]) -> int:
    """A generator whose about_line() writes 1 byte other than specification 7.24 (a space after the row's start tag,
    which passed while this test kept its own copy of the row and both copies carried it) builds, since it checks
    the block against itself, and the build test's helper, which reads the row from the pinned specification,
    refuses the landing page it writes."""
    source = GENERATOR.read_text(encoding="utf-8")
    old = f"return '{ABOUT_START}' + "
    if source.count(old) != 1:
        failures.append(f"generator About: {old!r} is not once in tools/build-site.py")
        return 1
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        mutant = root / "tools" / GENERATOR.name
        mutant.write_text(source.replace(old, f"return '{ABOUT_START} ' + ", 1), encoding="utf-8")
        out = Path(scratch) / "out"
        result = subprocess.run([sys.executable, "-I", str(mutant), "--root", str(root), "--out", str(out)],
                                capture_output=True, text=True)
        if result.returncode != 0:
            failures.append(f"generator About: the mutant gave exit {result.returncode}, expected 0 "
                            f"({result.stderr.strip()[:200]})")
        elif not about_problems("index.html", (out / "index.html").read_text(encoding="utf-8"), "/"):
            failures.append("generator About: the helper passes an About row that is 1 byte off specification 7.24")
    return 1


def check_about_source(failures: list[str]) -> int:
    """The build test's helper gives the About block that the pinned .baseline/SPECIFICATION.md carries, read here
    as text: at base /, it is the backtick span of the 1 line starting with ABOUT_MARKUP. A helper that keeps a copy
    of the block, changed along with the generator's, fails this case and check_about_reader()."""
    block = about_block("/")
    lines = SPECIFICATION.read_bytes().decode("utf-8").split("\n")
    if sum(line.startswith(f"{ABOUT_MARKUP}{block}`") for line in lines) != 1:
        failures.append("About source: the helper's About block is not the one .baseline/SPECIFICATION.md gives")
    return 1


def check_about_reader(failures: list[str]) -> int:
    """The helper's About block comes only from specification_about(): on a copy of the pinned specification whose
    7.24 block is altered, with a SHA256SUMS that lists the copy's digest, the helper gives the altered block at
    base / and at /draft/. A helper that keeps a literal copy of today's block fails this case."""
    block = about_block("/")
    old = f"{ABOUT_MARKUP}{block}`"
    altered = block.replace(f">{LABEL}</p>", ">About this altered project</p>", 1)
    text = SPECIFICATION.read_bytes().decode("utf-8")
    if text.count(old) != 1 or altered == block:
        failures.append("About reader: the 7.24 block or its label is not once in .baseline/SPECIFICATION.md")
        return 1
    data = text.replace(old, f"{ABOUT_MARKUP}{altered}`", 1).encode("utf-8")
    sums = SUMS.read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as scratch:
        changed, changed_sums = Path(scratch) / SPECIFICATION.name, Path(scratch) / SUMS.name
        changed.write_bytes(data)
        changed_sums.write_text(sums.replace(hashlib.sha256(SPECIFICATION.read_bytes()).hexdigest(),
                                             hashlib.sha256(data).hexdigest(), 1), encoding="utf-8")
        draft = altered
        for path in json.loads((REPO_ROOT / "site-src/site.json").read_text(encoding="utf-8"))["about_paths"]:
            draft = draft.replace(f'href="/{path}"', f'href="/draft/{path}"')
        try:
            given = about_block("/", changed, changed_sums), about_block("/draft/", changed, changed_sums)
        except ValueError as error:
            failures.append(f"About reader: the altered specification is refused ({error})")
        else:
            if given != (altered, draft):
                failures.append("About reader: the helper's About block does not follow the specification's 7.24")
    return 1


def check_specification_digest(failures: list[str]) -> int:
    """The helper reads section 7.24 only from a specification that hashes to its line in .baseline/SHA256SUMS: a
    copy of the pinned one with 1 byte added after its end, its block unchanged, is refused."""
    with tempfile.TemporaryDirectory() as scratch:
        changed = Path(scratch) / SPECIFICATION.name
        changed.write_bytes(SPECIFICATION.read_bytes() + b"\n")
        try:
            specification_about(changed, SUMS)
        except ValueError as error:
            if "does not hash to its 1 line" not in str(error):
                failures.append(f"specification digest: refused by another rule ({error})")
        else:
            failures.append("specification digest: the helper reads a specification that does not match its digest")
    return 1


def check_unreadable(failures: list[str]) -> int:
    ran = 0
    for name, fault in (
        ("static_files is not a list", lambda root: edit(root, "site-src/site.json", '"static_files": [', '"static_files": "none", "unused": [')),
        ("a static file outside site/", lambda root: edit(root, "site-src/site.json", '"robots.txt",', '"../robots.txt",')),
        ("a malformed modified date", lambda root: set_page(root, "demo", modified="3 November 2026")),
    ):
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            fault(root)
            result = run(root, "--check")
            ran += 1
            if result.returncode != 3:
                failures.append(f"unreadable '{name}': exit {result.returncode}, expected 3 ({result.stderr.strip()[:200]})")
    return ran


def add_page(**changes):
    """Add to the copy's site-src/site.json a second entry made from the demo page's, with ``changes`` set."""
    def apply(root: Path) -> None:
        path = root / "site-src" / "site.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        template = next(page for page in data["pages"] if page["id"] == "demo")
        data["pages"].append(dict(template, **changes))
        path.write_text(json.dumps(data), encoding="utf-8")
    return apply


def set_commentary(text: str):
    """Write text as the commentary of the Incident status section in the copy's site-src/examples-commentary.json."""
    def apply(root: Path) -> None:
        path = root / "site-src" / "examples-commentary.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["Incident status"] = text
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return apply


def version_line(before: str, end: str):
    """Rewrite the first line of the copy's SKILL.md that starts with Version:, the file read and written as bytes so
    that no line end is translated: ``before`` goes before the line and ``end`` in place of the spaces and tabs at
    its end. AssertionError if that changes nothing."""
    def apply(root: Path) -> None:
        path = root / "cleanlanguage/skills/cleanlanguage/SKILL.md"
        data = path.read_bytes()
        changed = re.sub(rb"^(Version:[^\n]*?)[ \t]*$",
                         lambda match: before.encode("utf-8") + match.group(1) + end.encode("utf-8"),
                         data, count=1, flags=re.M)
        if changed == data:
            raise AssertionError("the Version: line of SKILL.md did not change")
        path.write_bytes(changed)
    return apply


def linked_download(root: Path) -> None:
    """Put a symbolic link to the 8k download in place of the copy's 11k download."""
    path = root / "site/downloads/cleanlanguage-instructions-11k.md"
    path.unlink()
    path.symlink_to("cleanlanguage-instructions-8k.md")


def unlinked_download(root: Path) -> None:
    """Send the 2 links to the 11k download in the copy's page sources to the 8k download, which leaves a copy that
    builds and in which no link names the 11k download, and then call linked_download()."""
    for name in ("install.html", "instructions.html"):
        edit(root, f"site-src/pages/{name}", "/downloads/cleanlanguage-instructions-11k.md",
             "/downloads/cleanlanguage-instructions-8k.md")
    linked_download(root)


def nested(relative: str, member: str, depth: int):
    """Give the object of the copy's JSON file ``relative`` the member ``member``, put first, or its first member of
    that name another value: ``depth`` empty lists, each inside the last. AssertionError if the file does not start
    with an opening brace."""
    def apply(root: Path) -> None:
        path = root / relative
        text = path.read_text(encoding="utf-8")
        value = "[" * depth + "]" * depth
        if not text.startswith("{"):
            raise AssertionError(f"{relative} does not start with an opening brace")
        changed = re.sub(rf'("{member}": )("[^"]*"|[a-z0-9.]+)', lambda match: match.group(1) + value, text, count=1)
        path.write_text(changed if changed != text else f'{{"{member}": {value}, ' + text[1:], encoding="utf-8")
    return apply


def output_entry(kind: str):
    """Put at site/about/index.html in the copy, where a build writes a page, a symbolic link to a file outside
    site/ (link), a symbolic link to nothing (dangling), a folder (folder) or a named pipe (pipe)."""
    def apply(root: Path) -> None:
        page = root / "site/about/index.html"
        page.parent.mkdir()
        if kind == "link":
            page.symlink_to(root / "tools/sitemap-config.json")
        elif kind == "dangling":
            page.symlink_to(root / "nothing-here")
        elif kind == "folder":
            page.mkdir()
        else:
            os.mkfifo(page)
    return apply


def stale_link(root: Path) -> None:
    """Stage the copy at /draft/ and put a symbolic link at site/draft/stale.html, which a build there reads when
    it lists the folder for stale files."""
    staged(root)
    (root / "site/draft").mkdir()
    (root / "site/draft/stale.html").symlink_to(root / "site/robots.txt")


def held(make):
    """Add /held/x.md to root_allowlist in the copy's site-src/site.json and a link to it after the h1 of the licence
    page's source, then call ``make`` with the copy's site/held, a folder that the copy does not hold."""
    def apply(root: Path) -> None:
        config = json.loads((root / "site-src/site.json").read_text(encoding="utf-8"))
        set_config(root, root_allowlist=config["root_allowlist"] + ["/held/x.md"])
        edit(root, "site-src/pages/license.html", "</h1>", '</h1>\n<p><a href="{{base}}held/x.md">Held</a></p>')
        make(root / "site/held")
    return apply


def unreadable_zip(root: Path) -> None:
    """Host STAND_IN_ZIP in the copy under the name of a release 9.8.7 whose release.json holds that file's SHA-256,
    as check_release_flip() does, and then take every permission from the hosted file, so that the build reads its
    entry and cannot read its bytes."""
    skill = root / "cleanlanguage/skills/cleanlanguage/SKILL.md"
    text = skill.read_text(encoding="utf-8")
    skill.write_text(re.sub(r"^Version: [0-9.]+", "Version: 9.8.7", text, count=1, flags=re.M), encoding="utf-8")
    hosted = root / "site/downloads/cleanlanguage-9.8.7.zip"
    hosted.write_bytes(STAND_IN_ZIP)
    set_release(root, version="9.8.7", tag="v9.8.7", checksum=hashlib.sha256(STAND_IN_ZIP).hexdigest())
    hosted.chmod(0)


def read_only_output(root: Path) -> None:
    """Put an empty file that no one may write at site/about/index.html in the copy, where a build writes a page."""
    page = root / "site/about/index.html"
    page.parent.mkdir()
    page.write_bytes(b"")
    page.chmod(0o444)


def unwritable_stale(root: Path, name: str = "stale.html") -> None:
    """Stage the copy at /draft/ and put a file that no page list names at site/draft/old/stale.html, or under
    ``name`` there, in a folder that may be listed and searched and not written to, so that a build there finds the
    stale file and cannot remove it. check_input_refusals() gives the folder its mode back before the copy is
    removed."""
    staged(root)
    folder = root / "site/draft/old"
    folder.mkdir(parents=True)
    (folder / name).write_bytes(b"")
    folder.chmod(0o555)


def outside_root_file(root: Path) -> None:
    """Add /../site-src/README.md, a file of the copy outside site/, to root_allowlist in the copy's
    site-src/site.json and a link to it after the h1 of the licence page's source."""
    config = json.loads((root / "site-src/site.json").read_text(encoding="utf-8"))
    set_config(root, root_allowlist=config["root_allowlist"] + ["/../site-src/README.md"])
    edit(root, "site-src/pages/license.html", "</h1>", '</h1>\n<p><a href="/../site-src/README.md">Outside</a></p>')


# The version of the committed site-src/release.json, for the row that ends it in a line feed.
RELEASE_VERSION = json.loads((REPO_ROOT / "site-src/release.json").read_text(encoding="utf-8"))["version"]
# The words of the refusal of a root_allowlist entry outside its form (root_file_problem), after the entry.
ROOT_FILE_WORDS = ("is not a slash and then names joined by single slashes, each name made of ASCII letters, digits, "
                   "dot, hyphen and underscore, none empty and none . or ..")
# Entries of root_allowlist outside that form, as (name, entry): .. as a name, a doubled slash, a backslash, a
# percent-encoded dot, an empty last name, a space at the end, which a browser drops from an href, and a space
# inside a name.
REFUSED_ROOT_FILES = (("the name ..", "/downloads/../x.md"), ("a doubled slash", "/downloads//x.md"),
                      ("a backslash", "/downloads\\x.md"), ("a percent-encoded dot", "/downloads/%2e%2e/x.md"),
                      ("an empty last name", "/downloads/"), ("a space at the end", "/downloads/x.md "),
                      ("a space inside a name", "/downloads/x y.md"))


# The words of the refusal of a path outside the form of a page path (page_path_problem), before the path it found.
PATH_FORM_WORDS = ("has a path that is neither empty, nor 1 segment of lower-case ASCII letters, digits and hyphens "
                   "that ends in a slash, nor 1 such segment that ends in .html")
# Paths that path_form_problem passes and page_path_problem refuses: no slash and no .html at the end, a file below a
# folder, a percent sign, a question mark, a space, an upper-case letter, a folder whose name holds a dot, and a
# folder below a folder, a page 2 levels down that neither tools/sitemap-config.json nor the generator's
# check_sitemap_exclusion() reads.
REFUSED_PATH_FORMS = ("guide", "hidden/index.html", "%2e%2e/x/", "extra?q=1/", "my page/", "Use/", "404.html/",
                      "a/b-2/")
# The words of the refusal of a nav_hidden member that gives a bar link no hidden text (nav_hidden_problem), before
# the value it found: a value that is not a string, a string with no character other than white space, and a string
# that starts or ends with white space. NAV_HIDDEN_UNLINKED_WORDS are those of build()'s refusal of the member on a
# page that nav does not name.
NAV_HIDDEN_TYPE_WORDS = "has a nav_hidden that is not a string"
NAV_HIDDEN_BLANK_WORDS = "has a nav_hidden that holds no character other than white space"
NAV_HIDDEN_EDGE_WORDS = "has a nav_hidden that starts or ends with white space"
NAV_HIDDEN_UNLINKED_WORDS = "has a nav_hidden on a page that nav does not name"
# The words of the refusal of a path in the folder of the pinned baseline files (baseline_path_problem).
BASELINE_PATH_WORDS = ("has a path that is assets/baseline/ or lies below it, the folder of the pinned baseline "
                       "files, where no page is built")
# Each input that the generator refuses before it renders a page, as (name, change to the copy, arguments, exit,
# words of its refusal). Where the words hold a value as repr() gives it, each backslash of that form stands twice,
# as say() writes it, so the 2 of a backslash in a path are 4 and \xa0 has 2. The rows hold: the page list of
# site-src/site.json (page_entry_problems, with the form of each path and
# source by path_form_problem, the form of a page path by page_path_problem, the folder of the pinned baseline
# files by baseline_path_problem and a nav_hidden member by nav_hidden_problem), a nav_hidden member on a page that
# nav does not name (build), a member name written twice in a
# JSON input (unique_members), a character of the
# set of unseen_character() in site-src/site.json or site-src/examples-commentary.json, a --date that
# names no day, a member of site-src/site.json that is not of the type the build reads it as (config_type_problem),
# such a character written as a character reference in a string of site-src/site.json, a decimal character reference
# there of more than 640 digits (read_references), a JSON or TOML input nested
# too deeply (read_json, load_pin), a number of .baseline/pin.toml or of a JSON input that the parser cannot convert
# (load_pin, read_json), a
# version, checksum or base that ends in a line feed (load_pin, load_release, out_dir_for), an entry of
# root_allowlist outside its form (root_file_problem), a Version: line of SKILL.md that a line feed does not end
# or start
# (skill_version), a download whose size the build reads that is a symbolic link or absent (file_kb), and a hosted
# zip whose bytes cannot be read (file_sha256). Each case changes 1 thing in a copy that builds unchanged
# (check_input_refusals builds it first) and names the words of its own refusal, so with its rule removed the case
# fails: the changed copy builds, or another rule refuses it in other words. The case of the hosted zip first makes
# the copy that check_release_flip() builds, and then takes the permissions from the zip. 2 cases are not so: the
# first case of the linked download, for which a second rule has the same words once the first is removed, and the
# second, which first sends the links to that download elsewhere (the comment above them).
# The whole line of the refusal of a name with a decimal character reference of 4,400 zeros before 65, which is the
# same under every limit of the interpreter that runs the generator.
LONG_NAME_WORDS = ("build-site: site-src/site.json holds a decimal character reference of 4402 digits, more than the "
                   "640 that the build gives a parser of a page, in the value of the member 'name'; a title, label, "
                   "path or date there is written in characters that show\n")
INPUT_REFUSALS = (
    ("a modified date that names no day of the calendar", lambda root: set_page(root, "demo", modified="2026-02-31"),
        ("--check",), 3, "modified '2026-02-31' is not YYYY-MM-DD or names no day of the calendar"),
    ("a published date that names no day of the calendar", lambda root: set_page(root, "demo", published="2026-13-01"),
        ("--check",), 3, "published '2026-13-01' is not YYYY-MM-DD or names no day of the calendar"),
    ("a published date that is a number", lambda root: set_page(root, "demo", published=20260728),
        ("--check",), 3, "published 20260728 is not YYYY-MM-DD or names no day of the calendar"),
    ("a page entry written twice", add_page(), ("--check",), 3, "have the same id, 'demo'"),
    ("a second entry with the path of another", add_page(id="copy"), ("--check",), 3, "have the same path, "),
    # The home page's path is empty, so index.html names its output file; both paths pass page_path_problem.
    ("a second entry whose path names the output file of another", add_page(id="copy", path="index.html"),
        ("--check",), 3, "have the same output file, 'index.html'"),
    ("a page entry that is not an object",
        lambda root: edit(root, "site-src/site.json", '"pages": [', '"pages": ["demo", '),
        ("--check",), 3, "pages: the entry at position 1 is not an object"),
    ("a page entry with no source", lambda root: set_page(root, "demo", source=None),
        ("--check",), 3, "has no source that is a nonempty string"),
    # Each of the 3 members is read, and an empty id or source is refused as a missing one is; the empty path of
    # the home page passes in the unchanged copy.
    ("a page entry with an empty source", lambda root: set_page(root, "demo", source=""),
        ("--check",), 3, "has no source that is a nonempty string (found '')"),
    ("a page entry with an empty id", lambda root: set_page(root, "demo", id=""),
        ("--check",), 3, "has no id that is a nonempty string (found '')"),
    ("a page entry whose id is a number", lambda root: set_page(root, "demo", id=7),
        ("--check",), 3, "has no id that is a nonempty string (found 7)"),
    ("a page entry whose path is a number", lambda root: set_page(root, "demo", path=7),
        ("--check",), 3, "has no path that is a string (found 7)"),
    ("a member name written twice in site-src/site.json",
        lambda root: edit(root, "site-src/site.json", '"base": "/",', '"base": "/draft/", "base": "/",'),
        ("--check",), 3, "the member name 'base' appears twice in 1 object"),
    ("a member name written twice in site-src/release.json",
        lambda root: edit(root, "site-src/release.json", "{", '{"version": "9.9.9", '),
        ("--check",), 3, "the member name 'version' appears twice in 1 object"),
    ("a zero width space in a page title", lambda root: set_page(root, "demo", title="Use\u200b it"),
        ("--check",), 3, "site-src/site.json holds the character U+200B (general category Cf)"),
    # U+0600 is of general category Cf and is in neither DEFAULT_IGNORABLE nor UNSEEN_EXTRA, so this case alone holds
    # Cf in UNSEEN_CATEGORIES: DEFAULT_IGNORABLE refuses the other Cf characters of these cases, U+200B and U+202E.
    ("an Arabic number sign in a page title", lambda root: set_page(root, "demo", title="Use\u0600 it"),
        ("--check",), 3, "site-src/site.json holds the character U+0600 (general category Cf)"),
    ("a line feed in a page description", lambda root: set_page(root, "demo", description="One\ntwo"),
        ("--check",), 3, "site-src/site.json holds the character U+000A (general category Cc)"),
    ("a variation selector in a navigation label", lambda root: set_page(root, "demo", nav_label="Use\ufe0f"),
        ("--check",), 3, "site-src/site.json holds the character U+FE0F (general category Mn)"),
    # The other 3 categories of UNSEEN_CATEGORIES, beside Cf and Cc above: Zl, Zp and Cs (set_page writes each as a
    # \u escape, which the generator reads as the character).
    ("a line separator in a page title", lambda root: set_page(root, "demo", title="Use\u2028it"),
        ("--check",), 3, "site-src/site.json holds the character U+2028 (general category Zl)"),
    ("a paragraph separator in a page title", lambda root: set_page(root, "demo", title="Use\u2029it"),
        ("--check",), 3, "site-src/site.json holds the character U+2029 (general category Zp)"),
    ("a lone surrogate in a page title", lambda root: set_page(root, "demo", title="Use\udfffit"),
        ("--check",), 3, "site-src/site.json holds the character U+DFFF (general category Cs)"),
    # The 2 characters of UNSEEN_EXTRA, which are in no category of UNSEEN_CATEGORIES and in no range of
    # DEFAULT_IGNORABLE, and which tools/check-install-page.py reads as invisible.
    ("a Braille pattern blank in a navigation label", lambda root: set_page(root, "demo", nav_label="Use it\u2800"),
        ("--check",), 3, "site-src/site.json holds the character U+2800 (general category So)"),
    ("a Khitan small script filler in a navigation label",
        lambda root: set_page(root, "demo", nav_label="Use it\U00016fe4"),
        ("--check",), 3, "site-src/site.json holds the character U+16FE4 (general category Mn)"),
    # The refusal names where the string stands (unseen_place); the first is read before the page list is.
    ("a zero width space in a title of the first entry of pages",
        lambda root: edit(root, "site-src/site.json", '"pages": [', '"pages": [{"title": "Use\\u200b it"}, '),
        ("--check",), 3, "which a reader cannot see, in the value of the member 'title' of the entry at position 1 of "
                         "the member 'pages'; "),
    ("a zero width space in a member name", lambda root: set_config(root, **{"tl\u200bd": ".ai"}),
        ("--check",), 3, "which a reader cannot see, in the member name 'tl\\\\u200bd' of the outermost object; "),
    # The form of a page path and of a page source (path_form_problem). Each second entry has an id of its own and
    # a path that no other entry writes, so the duplicate rules do not refuse it first.
    ("a page path with a dot segment", add_page(id="copy", path="./use/"),
        ("--check",), 3, "has a path that holds the . segment (found './use/')"),
    ("a page path with a dot-dot segment", add_page(id="copy", path="../escaped.html"),
        ("--check",), 3, "has a path that holds the .. segment (found '../escaped.html')"),
    ("a page path with a dot-dot segment after a name", add_page(id="copy", path="about/../copy/"),
        ("--check",), 3, "has a path that holds the .. segment (found 'about/../copy/')"),
    ("a page path with an empty segment", add_page(id="copy", path="about//"),
        ("--check",), 3, "has a path that holds an empty segment (found 'about//')"),
    ("a page path that is absolute", add_page(id="copy", path="/copy/"),
        ("--check",), 3, "has a path that is absolute (found '/copy/')"),
    ("a page path with a backslash", add_page(id="copy", path="copy\\index.html"),
        ("--check",), 3, "has a path that holds a backslash (found 'copy\\\\\\\\index.html')"),
    ("a page source with a dot segment", lambda root: set_page(root, "demo", source="./demo.html"),
        ("--check",), 3, "has a source that holds the . segment (found './demo.html')"),
    ("a page source with a dot-dot segment", lambda root: set_page(root, "demo", source="../pages/demo.html"),
        ("--check",), 3, "has a source that holds the .. segment (found '../pages/demo.html')"),
    ("a page source with an empty segment", lambda root: set_page(root, "demo", source="demo.html/"),
        ("--check",), 3, "has a source that holds an empty segment (found 'demo.html/')"),
    ("a page source that is absolute", lambda root: set_page(root, "demo", source="/demo.html"),
        ("--check",), 3, "has a source that is absolute (found '/demo.html')"),
    ("a page source with a backslash", lambda root: set_page(root, "demo", source="pages\\demo.html"),
        ("--check",), 3, "has a source that holds a backslash (found 'pages\\\\\\\\demo.html')"),
    # The form of a page path alone (page_path_problem): path_form_problem passes each of these paths.
    *((f"a page path outside the form of a page path, {path!r}", add_page(id="copy", path=path),
       ("--check",), 3, f"{PATH_FORM_WORDS} (found {path!r})") for path in REFUSED_PATH_FORMS),
    # The folder of the pinned baseline files (baseline_path_problem), which page_entry_problems reads before the
    # form of a page path: page_path_problem refuses both paths too, as paths 2 and 3 levels down, in other words.
    ("a page path that is the folder of the pinned baseline files", add_page(id="copy", path="assets/baseline/"),
        ("--check",), 3, f"{BASELINE_PATH_WORDS} (found 'assets/baseline/')"),
    ("a page path below the folder of the pinned baseline files", add_page(id="copy", path="assets/baseline/copy/"),
        ("--check",), 3, f"{BASELINE_PATH_WORDS} (found 'assets/baseline/copy/')"),
    # The hidden text of a bar link (nav_hidden_problem). Without the rule none of these exits 3: true and 1 on a
    # page of the bar end the generator with a traceback and exit 1, and each of the others builds, null and the
    # empty string with no span and spaces with a span that holds no text, so that --check goes on to compare the
    # build with the copy, which holds no built page, and exits 1.
    ("a nav_hidden that is true", lambda root: set_page(root, "demo", nav_hidden=True),
        ("--check",), 3, f"{NAV_HIDDEN_TYPE_WORDS} (found True)"),
    ("a nav_hidden that is a number", lambda root: set_page(root, "demo", nav_hidden=1),
        ("--check",), 3, f"{NAV_HIDDEN_TYPE_WORDS} (found 1)"),
    ("a nav_hidden that is null",
        lambda root: edit(root, "site-src/site.json", '"nav_label": "Use it", "nav_hidden": "CleanLanguage"',
                          '"nav_label": "Use it", "nav_hidden": null'),
        ("--check",), 3, f"{NAV_HIDDEN_TYPE_WORDS} (found None)"),
    ("a nav_hidden that is the empty string", lambda root: set_page(root, "demo", nav_hidden=""),
        ("--check",), 3, f"{NAV_HIDDEN_BLANK_WORDS} (found '')"),
    ("a nav_hidden of spaces alone", lambda root: set_page(root, "demo", nav_hidden="   "),
        ("--check",), 3, f"{NAV_HIDDEN_BLANK_WORDS} (found '   ')"),
    ("a nav_hidden of a no-break space alone", lambda root: set_page(root, "demo", nav_hidden="\u00a0"),
        ("--check",), 3, f"{NAV_HIDDEN_BLANK_WORDS} (found '\\\\xa0')"),
    # The member is read on every entry that has it, also on a page that the bar does not link, so the refusal names
    # no bar link of the page itself.
    ("a nav_hidden that is true on a page outside the bar", lambda root: set_page(root, "verify", nav_hidden=True),
        ("--check",), 3, f"{NAV_HIDDEN_TYPE_WORDS} (found True); the member is written as the text that follows the "
                         "label of a bar link, which only a page that nav names has, or it is left out\n"),
    # White space round the text. Without the rule each of the 3 builds, with that white space in the span, and
    # --check exits 1.
    ("a nav_hidden that starts with a space", lambda root: set_page(root, "demo", nav_hidden=" CleanLanguage"),
        ("--check",), 3, f"{NAV_HIDDEN_EDGE_WORDS} (found ' CleanLanguage')"),
    ("a nav_hidden that ends with a space", lambda root: set_page(root, "demo", nav_hidden="CleanLanguage "),
        ("--check",), 3, f"{NAV_HIDDEN_EDGE_WORDS} (found 'CleanLanguage ')"),
    ("a nav_hidden that ends with a no-break space",
        lambda root: set_page(root, "demo", nav_hidden="CleanLanguage\u00a0"),
        ("--check",), 3, f"{NAV_HIDDEN_EDGE_WORDS} (found 'CleanLanguage\\\\xa0')"),
    # A member that nav_hidden_problem passes, on a page that nav does not name. Without the rule the copy builds
    # as the unchanged copy does, and --check exits 1.
    ("a nav_hidden on a page outside the bar", lambda root: set_page(root, "verify", nav_hidden="CleanLanguage"),
        ("--check",), 3, f"{NAV_HIDDEN_UNLINKED_WORDS} (found 'CleanLanguage' on 'verify')"),
    # The same on the home page, which the brand link names and no bar link does, and on a page taken out of nav
    # with its member kept. Without the rule both build, the second with 1 bar link fewer, and --check exits 1.
    ("a nav_hidden on the home page", lambda root: set_page(root, "home", nav_hidden="CleanLanguage"),
        ("--check",), 3, f"{NAV_HIDDEN_UNLINKED_WORDS} (found 'CleanLanguage' on 'home')"),
    ("a nav_hidden on a page taken out of nav",
        lambda root: set_config(root, nav=["about", "install", "standard", "instructions"]),
        ("--check",), 3, f"{NAV_HIDDEN_UNLINKED_WORDS} (found 'CleanLanguage' on 'demo')"),
    # site-src/examples-commentary.json is scanned as site-src/site.json is.
    ("a zero width space in the commentary of an example", set_commentary("The reassurance\u200b goes."),
        ("--check",), 3, "site-src/examples-commentary.json holds the character U+200B (general category Cf)"),
    ("a right-to-left override in the commentary of an example", set_commentary("The reassurance \u202egoes."),
        ("--check",), 3, "site-src/examples-commentary.json holds the character U+202E (general category Cf)"),
    ("a Braille pattern blank in the commentary of an example", set_commentary("The reassurance\u2800 goes."),
        ("--check",), 3, "site-src/examples-commentary.json holds the character U+2800 (general category So)"),
    ("a --date that names no day of the calendar", lambda root: None,
        ("--out", "out", "--date", "2026-02-31"), 1, "--date '2026-02-31' is not YYYY-MM-DD or names no day"),
    # A member of site-src/site.json that is not of the type the build reads it as (config_type_problem). Without
    # the rule each of the first 10 ends the generator with a traceback and exit 1.
    ("a name that is a number", lambda root: set_config(root, name=7),
        ("--check",), 3, "site-src/site.json name is not a string (found 7)"),
    ("no github", lambda root: set_config(root, drop=("github",)),
        ("--check",), 3, "site-src/site.json github is not a string (found None)"),
    ("an author that is a number", lambda root: set_config(root, author=7),
        ("--check",), 3, "site-src/site.json author is not a string (found 7)"),
    ("a nav whose entry is a list", lambda root: set_config(root, nav=[["about"]]),
        ("--check",), 3, "site-src/site.json nav is not a list of strings (found [['about']])"),
    ("about_paths that is a number", lambda root: set_config(root, about_paths=5),
        ("--check",), 3, "site-src/site.json about_paths is not a list of strings (found 5)"),
    ("no author_same_as", lambda root: set_config(root, drop=("author_same_as",)),
        ("--check",), 3, "site-src/site.json author_same_as is not a list of strings (found None)"),
    ("a family that is a number", lambda root: set_config(root, family=5),
        ("--check",), 3, "site-src/site.json family is not a list of objects, each with a string key, name and url"),
    ("a page entry with no title", lambda root: set_page(root, "about", title=None),
        ("--check",), 3, "site-src/site.json pages: the entry at position 2 has a title that is not a string (found "
                         "None)"),
    ("a nav_label that is a number on a page of the bar", lambda root: set_page(root, "about", nav_label=7),
        ("--check",), 3, "has a nav_label that is not a string (found 7)"),
    ("a description that is a number", lambda root: set_page(root, "about", description=7),
        ("--check",), 3, "has a description that is not a string (found 7)"),
    # Without the rule each of these 3 is read in another way with no traceback: the string as 7 scripts of 1 letter,
    # which a link rule refuses, the nav as 5 pages of 1 letter, refused as an unknown page 'a', and the title as
    # text, which builds, so that --check exits 1.
    ("scripts that is a string", lambda root: set_page(root, "about", scripts="copy.js"),
        ("--check",), 3, "has a scripts that is not a list of strings (found 'copy.js')"),
    ("a nav that is a string", lambda root: set_config(root, nav="about"),
        ("--check",), 3, "site-src/site.json nav is not a list of strings (found 'about')"),
    ("a title that is a number", lambda root: set_page(root, "about", title=7),
        ("--check",), 3, "has a title that is not a string (found 7)"),
    # A string value is read with its character references decoded, since mast() writes the name as markup. Without
    # that the copy builds, and --check exits 1.
    ("a zero width space written as a character reference in the name",
        lambda root: set_config(root, name="Clean&#8203;Language"),
        ("--check",), 3, "holds the character U+200B (general category Cf), which a reader cannot see, in the value "
                         "of the member 'name'; "),
    # A numeric reference is judged by its number (read_references): html.unescape() gives nothing for U+0001 and
    # for U+007F. Without that the name is written into each page, and the 404 page is refused in other words, for
    # an HTML5 parse error, with exit 1.
    ("a control character written as a decimal character reference in the name",
        lambda root: set_config(root, name="Clean&#1;Language"),
        ("--check",), 3, "holds the character U+0001 (general category Cc), which a reader cannot see, in the value "
                         "of the member 'name'; "),
    ("a delete character written as a hexadecimal character reference with no semicolon in the name",
        lambda root: set_config(root, name="Clean&#x7FLanguage"),
        ("--check",), 3, "holds the character U+007F (general category Cc), which a reader cannot see, in the value "
                         "of the member 'name'; "),
    # A decimal reference of more than 640 digits, the zeros at the start counted (the generator's
    # MAX_REFERENCE_DIGITS, read_references): 4,400 zeros before 65, the number of the letter A, 4,301 digits 1, a
    # number above U+10FFFF, and 639 zeros before 65, 1 digit over. Without the rule the first name is written into
    # each page and the build ends in a traceback with exit 1 while a page is parsed, since Python's parser calls
    # int() on those digits. Without it the title builds: its page holds it escaped in 3 places, the title element
    # and the og:title and twitter:title metas, and as written only in the JSON-LD script, where neither parser of
    # the build reads a reference. Without it the name of 641 digits, which int() converts at its default limit,
    # builds too.
    ("a decimal character reference of 4,400 zeros and 65 in the name",
        lambda root: set_config(root, name="Clean&#" + "0" * 4400 + "65;Language"),
        ("--check",), 3, LONG_NAME_WORDS),
    ("a decimal character reference of 4,301 digits 1 with no semicolon in a page title",
        lambda root: set_page(root, "demo", title="Use" + "&#" + "1" * 4301 + " it"),
        ("--out", "out"), 3, "build-site: site-src/site.json holds a decimal character reference of 4301 digits, more "
                             "than the 640 that the build gives a parser of a page, in the value of the member "
                             "'title' of the entry at position 11 of the member 'pages'; a title, label, path or "
                             "date there is written in characters that show\n"),
    ("a decimal character reference of 641 digits in the name",
        lambda root: set_config(root, name="Clean&#" + "0" * 639 + "65;Language"),
        ("--out", "out"), 3, "build-site: site-src/site.json holds a decimal character reference of 641 digits, more "
                             "than the 640 that the build gives a parser of a page, in the value of the member "
                             "'name'; a title, label, path or date there is written in characters that show\n"),
    # The first name again, under 3 limits of the interpreter that runs the generator: none, the least that an
    # interpreter takes, and one above the default. Each row has a sixth value, the options of that interpreter, and
    # holds the whole line and the exit status of the first row. With a rule that reads the limit of that
    # interpreter, the name passes under none and under 5,000 and the 404 page is refused with exit 1, in a line on
    # the parser child, whose interpreter keeps its default limit.
    *((f"a decimal character reference of 4,400 zeros and 65 in the name under -X int_max_str_digits={limit}",
       lambda root: set_config(root, name="Clean&#" + "0" * 4400 + "65;Language"),
       ("--check",), 3, LONG_NAME_WORDS, ("-X", f"int_max_str_digits={limit}")) for limit in (0, 640, 5000)),
    # An input nested too deeply for its parser (read_json, load_pin). Without the rule each ends in a traceback.
    ("a site-src/site.json of 200,000 opening brackets",
        lambda root: (root / "site-src/site.json").write_text("[" * 200000, encoding="utf-8"),
        ("--check",), 3, "build-site: site-src/site.json is nested too deeply to be read\n"),
    ("a .baseline/pin.toml with a value of 200,000 opening brackets",
        lambda root: (root / ".baseline/pin.toml").write_text("a = " + "[" * 200000, encoding="utf-8"),
        ("--check",), 3, "build-site: .baseline/pin.toml is nested too deeply to be read\n"),
    # A JSON input that its parser reads and that holds more than MAX_JSON_DEPTH lists and objects, each inside
    # the last (read_json, too_deep). Without the rule each of the first 2 ends in a traceback, a RecursionError
    # in a walk of the parsed value by a function that calls itself, and the third in one too, in the repr() of
    # the version for its refusal. The fourth is 1 level over the limit, the object and 64 lists, and builds
    # without the rule; INPUT_PASSES holds the copy with 63 lists.
    ("a member of 1,500 nested lists in site-src/site.json", nested("site-src/site.json", "deep", 1500),
        ("--check",), 3, "build-site: site-src/site.json is nested too deeply to be read\n"),
    ("a member of 1,500 nested lists in site-src/examples-commentary.json",
        nested("site-src/examples-commentary.json", "deep", 1500),
        ("--check",), 3, "build-site: site-src/examples-commentary.json is nested too deeply to be read\n"),
    ("a version of 50,000 nested lists in site-src/release.json", nested("site-src/release.json", "version", 50000),
        ("--check",), 3, "build-site: site-src/release.json is nested too deeply to be read\n"),
    ("a member of 64 nested lists in site-src/site.json", nested("site-src/site.json", "deep", 64),
        ("--out", "out"), 3, "build-site: site-src/site.json is nested too deeply to be read\n"),
    # The Version: line of SKILL.md is read as a line that a line feed ends (skill_version). Without the rule both
    # copies build: str.splitlines() also parts the text at a form feed and at U+2028.
    ("a Version: line of SKILL.md that ends in a form feed", version_line("", "\x0c"),
        ("--out", "out"), 3, "the first Version: line of SKILL.md is not a bare X.Y.Z version"),
    ("a Version: line of SKILL.md after a line separator on its line", version_line("notes\u2028", ""),
        ("--out", "out"), 3, "SKILL.md has no Version: line"),
    # A download whose size the build reads (file_kb). file_kb() refuses the linked file of the first case, and
    # build() ends there: it never reaches resolve_links(), which reads each allowlisted root file that a link
    # names, as the 11k download is on the install page and on the instructions page, and whose refusal of that
    # file is the same line. So without the rule of file_kb() alone that case still passes, by the rule of
    # resolve_links(), without the rule of resolve_links() alone it passes as now, and it fails only
    # without both rules, when the file builds, read through the link. The second holds the rule of file_kb()
    # alone: its copy first sends those 2 links to the 8k download, so that no link names the linked file, and
    # without the rule of file_kb() it builds. Without the rule the refusal of the absent file ends with the
    # absolute path of the copy. The first 2 build with --out: under --check the walk of site/ refuses the link in
    # other words, which hold these.
    ("an 11k download that is a symbolic link", linked_download,
        ("--out", "out"), 3, "build-site: site/downloads/cleanlanguage-instructions-11k.md is not a regular file\n"),
    ("an 11k download that is a symbolic link and that no link names", unlinked_download,
        ("--out", "out"), 3, "build-site: site/downloads/cleanlanguage-instructions-11k.md is not a regular file\n"),
    ("no 11k download", lambda root: (root / "site/downloads/cleanlanguage-instructions-11k.md").unlink(),
        ("--check",), 3, "build-site: site/downloads/cleanlanguage-instructions-11k.md could not be read: "
                         "FileNotFoundError (No such file or directory)\n"),
    # The hosted zip of a published release, whose bytes the build reads for its SHA-256 (file_sha256). Without the
    # rule the refusal ends with the absolute path of the copy. As root the zip stays readable and the case fails.
    ("a hosted zip that cannot be read", unreadable_zip,
        ("--out", "out"), 3, "build-site: site/downloads/cleanlanguage-9.8.7.zip could not be read: PermissionError "
                             "(Permission denied)\n"),
    # A key of .baseline/pin.toml set to an integer of 5,000 digits, more than int() converts at its default limit:
    # the TOML parser raises the ValueError of int(), which is neither a TOMLDecodeError nor a RecursionError.
    # Without the rule the build ends in a traceback with exit 1.
    ("an integer of 5,000 digits in .baseline/pin.toml",
        lambda root: (root / ".baseline/pin.toml").write_text(
            "big = " + "1" * 5000 + "\n" + (root / ".baseline/pin.toml").read_text(encoding="utf-8"),
            encoding="utf-8"),
        ("--check",), 3, "build-site: .baseline/pin.toml holds a number that the TOML parser cannot convert\n"),
    # A member set to such an integer in each of 3 JSON inputs (read_json): the JSON parser raises the same
    # ValueError of int(). Without the rule each is refused with exit 3 in a line that ends with the text of that
    # error, which names the limit of the interpreter that runs the build.
    *((f"an integer of 5,000 digits in {relative}",
       (lambda relative: lambda root: (root / relative).write_text(
           '{"big": ' + "1" * 5000 + ", " + (root / relative).read_text(encoding="utf-8")[1:],
           encoding="utf-8"))(relative),
       ("--check",), 3, f"build-site: {relative} holds a number that the JSON parser cannot convert\n")
      for relative in ("site-src/site.json", "site-src/release.json", "site-src/examples-commentary.json")),
    # A value that ends in a line feed, which a pattern that ends in $ passes under re.match(): each is matched
    # whole. Without the rule the pin version goes into each ?v= token and the page is refused in other words; the
    # release version and tag reach the line on SKILL.md, which then has 2 lines; the checksum goes into the pages,
    # which then differ from the committed ones, with nothing on the standard error; and the base is refused by the
    # rule on characters of site-src/site.json, in other words.
    ("a version of .baseline/pin.toml that ends in a line feed",
        lambda root: edit(root, ".baseline/pin.toml", f'version = "{BASELINE}"', f'version = "{BASELINE}\\n"'),
        ("--check",), 3, "build-site: .baseline/pin.toml version is not X.Y.Z\n"),
    ("a version and tag of site-src/release.json that end in a line feed",
        lambda root: set_release(root, version=RELEASE_VERSION + "\n", tag=f"v{RELEASE_VERSION}\n"),
        ("--check",), 3, f"build-site: site-src/release.json version '{RELEASE_VERSION}\\\\n' is not X.Y.Z\n"),
    ("a checksum of site-src/release.json that ends in a line feed",
        lambda root: set_release(root, checksum="5" * 64 + "\n"),
        ("--check",), 1, "build-site: site-src/release.json checksum is not a 64 character lower-case SHA-256\n"),
    ("a base that ends in a line feed", lambda root: set_config(root, base="/draft/\n"),
        ("--out", "out"), 3, "build-site: base '/draft/\\\\n' must be / or a single folder such as /draft/\n"),
    # An entry of root_allowlist outside the form of root_file_problem(), refused when the list is read, with a
    # link to it or without one. The line holds the entry as repr() gives it and as the generator's say() writes
    # it, each backslash twice. Without the rule each of the 7 copies builds, since no link names its entry, and
    # the eighth builds too, a false build: its link resolves to site-src/README.md, a file outside site/. With
    # the rule as a list of what an entry may not hold, the 2 copies with a space build.
    *((f"a root_allowlist entry with {name}",
       (lambda entry: lambda root: set_config(
           root, root_allowlist=json.loads((root / "site-src/site.json").read_text(encoding="utf-8"))[
               "root_allowlist"] + [entry]))(entry),
       ("--out", "out"), 3,
       "build-site: site-src/site.json root_allowlist entry " + repr(entry).replace("\\", "\\\\")
       + f" {ROOT_FILE_WORDS}\n")
      for name, entry in REFUSED_ROOT_FILES),
    ("a root_allowlist entry that leaves site/, with a link to it from a page", outside_root_file,
        ("--out", "out"), 3, f"build-site: site-src/site.json root_allowlist entry '/../site-src/README.md' "
                             f"{ROOT_FILE_WORDS}\n"),
)
# Each refusal while the generator renders the pages or after it, in the form of INPUT_REFUSALS: a character of the
# set of unseen_character() in a page source, as written or as a character reference, a numeric reference by its
# number, each of the 4 whole lines with the line of the source, which is the fourth in 2 and the fifth in the 2
# that hold the first line whose reading has the character at any place, and a decimal reference of
# more than 640 digits, in the source as committed (build, read_references) or
# once a token completes it (PageScan.feed); an allowlisted root
# file that a link names and that is absent, a symbolic link, a folder or in a folder that cannot be searched
# (resolve_links, through held()); an output file that cannot be opened for writing and a stale file in a folder
# that cannot be written to (main); a line feed in the href of a link and in the name of such a stale file, each
# held in 1 line (say); and an entry where a
# build writes an output, or in a folder that it lists for stale files, that is a symbolic link, a folder or a
# named pipe, named below the root (require_output_path, existing_files). As root the first
# folder can be searched, that file can be written and each stale file can be removed, so those 4 cases fail.
BUILD_REFUSALS = (
    ("a zero width space in a page source", lambda root: edit(root, "site-src/pages/license.html", "</h1>", "\u200b</h1>"),
        ("--out", "out"), 1, "build-site: license.html: the page source holds the character U+200B (general category "
                             "Cf), which a reader cannot see, as written or as a character reference, first at "
                             "line 4\n"),
    ("a soft hyphen written as a character reference in a page source",
        lambda root: edit(root, "site-src/pages/license.html", "</h1>", "&shy;</h1>"),
        ("--out", "out"), 1, "license.html: the page source holds the character U+00AD (general category Cf)"),
    ("a NUL in a page source", lambda root: edit(root, "site-src/pages/license.html", "</h1>", "\x00</h1>"),
        ("--out", "out"), 1, "license.html: the page source holds the character U+0000 (general category Cc)"),
    # The line that the refusal names is the first whose own reading holds the character, at any place in that
    # reading: here the fifth, after a reference to the line feed in the first row and after a reference to
    # U+200C in the second. With a rule that reads only the first character of the set in each line, the first
    # row gets no line and the second names line 7, where the character is written.
    ("a reference to the line feed and then one to a zero width space on 1 line of a page source",
        lambda root: edit(root, "site-src/pages/license.html", "</h1>", "</h1>\n<p>&#10;&#8203;</p>"),
        ("--out", "out"), 1, "build-site: license.html: the page source holds the character U+200B (general category "
                             "Cf), which a reader cannot see, as written or as a character reference, first at "
                             "line 5\n"),
    ("references to U+200C and U+200B on 1 line of a page source and U+200B written 2 lines below",
        lambda root: edit(root, "site-src/pages/license.html", "</h1>",
                          "</h1>\n<p>&#8204;&#8203;</p>\n<p>x</p>\n<p>\u200b</p>"),
        ("--out", "out"), 1, "build-site: license.html: the page source holds the character U+200B (general category "
                             "Cf), which a reader cannot see, as written or as a character reference, first at "
                             "line 5\n"),
    # A numeric reference is judged by its number, decimal or hexadecimal, with its semicolon or without one
    # (read_references). Without that each of the 4 builds: html.unescape() gives nothing for these numbers.
    ("a control character written as a decimal character reference in a page source",
        lambda root: edit(root, "site-src/pages/license.html", "</h1>", "&#1;</h1>"),
        ("--out", "out"), 1, "build-site: license.html: the page source holds the character U+0001 (general category "
                             "Cc), which a reader cannot see, as written or as a character reference, first at "
                             "line 4\n"),
    ("a line tabulation written as a decimal character reference with no semicolon in a page source",
        lambda root: edit(root, "site-src/pages/license.html", "</h1>", "&#11</h1>"),
        ("--out", "out"), 1, "license.html: the page source holds the character U+000B (general category Cc)"),
    ("a delete character written as a hexadecimal character reference in a page source",
        lambda root: edit(root, "site-src/pages/license.html", "</h1>", "&#x7F;</h1>"),
        ("--out", "out"), 1, "license.html: the page source holds the character U+007F (general category Cc)"),
    ("a control character written as a hexadecimal character reference with no semicolon in a page source",
        lambda root: edit(root, "site-src/pages/license.html", "</h1>", "&#X1f</h1>"),
        ("--out", "out"), 1, "license.html: the page source holds the character U+001F (general category Cc)"),
    # A decimal reference of more than 640 digits, the zeros at the start counted (read_references): the first and
    # the third name the letter A, the second a number above U+10FFFF. Without the rule each of the first 2 ends in
    # a traceback with exit 1, in Python's parser, which calls int() on those digits, and the third, of 641 digits,
    # builds; the second is read under --check, which builds the same pages.
    ("a decimal character reference of 4,400 zeros and 65 in a page source",
        lambda root: edit(root, "site-src/pages/license.html", "</h1>", "&#" + "0" * 4400 + "65;</h1>"),
        ("--out", "out"), 1, "build-site: license.html: the page source holds a decimal character reference of 4402 "
                             "digits, more than the 640 that the build gives a parser of a page\n"),
    ("a decimal character reference of 4,301 digits 1 in a page source",
        lambda root: edit(root, "site-src/pages/license.html", "</h1>", "&#" + "1" * 4301 + ";</h1>"),
        ("--check",), 1, "build-site: license.html: the page source holds a decimal character reference of 4301 "
                         "digits, more than the 640 that the build gives a parser of a page\n"),
    ("a decimal character reference of 641 digits in a page source",
        lambda root: edit(root, "site-src/pages/license.html", "</h1>", "&#" + "0" * 639 + "65;</h1>"),
        ("--out", "out"), 1, "build-site: license.html: the page source holds a decimal character reference of 641 "
                             "digits, more than the 640 that the build gives a parser of a page\n"),
    # A reference that a token completes: the source holds &#, the token count.examples, which writes 1 digit, and
    # 4,300 digits 1, so that no reference of the source as committed has more than 640 digits and the source with
    # its tokens written in has one of 4,301. It is refused where the parser gets that text (PageScan.feed).
    # Without that rule it ends in a traceback with exit 1, in Python's parser.
    ("a decimal character reference of 4,301 digits that a token completes in a page source",
        lambda root: edit(root, "site-src/pages/license.html", "</h1>",
                          "&#{{count.examples}}" + "1" * 4300 + ";</h1>"),
        ("--out", "out"), 1, "build-site: license.html: the page source with its tokens written in holds a decimal "
                             "character reference of 4301 digits, more than the 640 that the build gives a parser "
                             "of a page\n"),
    # This row holds the branch that the lstat reading keeps: nothing at the name is still a link that does not
    # resolve, with exit 1.
    ("an allowlisted root file that is absent", held(lambda folder: None),
        ("--out", "out"), 1, "license/: allowlisted root file /held/x.md does not exist"),
    # Without the lstat reading the linked file builds, and the 2 others are reported as a file that does not exist.
    ("an allowlisted root file that is a symbolic link to a file outside site/",
        held(lambda folder: (folder.mkdir(), (folder / "x.md").symlink_to(folder.parent.parent / "tools/sitemap-config.json"))),
        ("--out", "out"), 3, "build-site: site/held/x.md is not a regular file\n"),
    ("a folder at the name of an allowlisted root file", held(lambda folder: (folder / "x.md").mkdir(parents=True)),
        ("--out", "out"), 3, "build-site: site/held/x.md is not a regular file\n"),
    ("an allowlisted root file in a folder that cannot be searched",
        held(lambda folder: (folder.mkdir(), (folder / "x.md").write_text("x\n", encoding="utf-8"), folder.chmod(0))),
        ("--out", "out"), 3, "build-site: site/held/x.md could not be read: PermissionError (Permission denied)\n"),
    # A build into the copy's site/, with no --out. Without the rule it ends in a traceback that names the absolute
    # path of the copy, with exit 1.
    ("an output file that cannot be opened for writing", read_only_output,
        (), 3, "build-site: site/about/index.html could not be written: PermissionError (Permission denied)\n"),
    # A build of the copy staged at /draft/, which removes stale files under site/draft/ once it has written its
    # outputs. Without the rule it ends in a traceback that names the absolute path of the copy, with exit 1.
    ("a stale file in a folder that cannot be written to", unwritable_stale,
        (), 3, "build-site: site/draft/old/stale.html could not be removed: PermissionError (Permission denied)\n"),
    # An entry where a build writes an output that is not a regular file, and a symbolic link in a staged output
    # folder, which a build there lists for stale files. Without the change each is refused with exit 3 in a line
    # that names the absolute path of the copy.
    *((f"an output that is {name}", output_entry(kind),
       (), 3, "build-site: site/about/index.html is not a regular file; a symbolic link or other entry is refused "
              "under the output folder\n")
      for kind, name in (("link", "a symbolic link"), ("dangling", "a symbolic link to nothing"),
                         ("folder", "a folder"), ("pipe", "a named pipe"))),
    ("a symbolic link in a staged output folder", stale_link,
        (), 3, "build-site: site/draft/stale.html is not a regular file; a symbolic link or other entry is refused "
               "under the output folder\n"),
    # A line feed in what a line names: the href of a link that does not resolve, and the name of a stale file
    # that cannot be removed. Each line holds it as a backslash and n. Without the rule of say() the standard
    # error has 2 lines. As root the stale file can be removed, so that case fails.
    ("a link whose href holds a line feed in a page source",
        lambda root: edit(root, "site-src/pages/license.html", "</h1>",
                          '</h1>\n<p><a href="{{base}}no\npe/">x</a></p>'),
        ("--out", "out"), 1, "build-site: license/: /no\\npe/ does not resolve inside /\n"),
    ("a stale file whose name holds a line feed, in a folder that cannot be written to",
        lambda root: unwritable_stale(root, "sta\nle.html"),
        (), 3, "build-site: site/draft/old/sta\\nle.html could not be removed: PermissionError (Permission "
               "denied)\n"),
)
# Each state that the generator builds, as (name, change to the copy, arguments), with out for a folder of the case's
# own. The first 5 hold that config_type_problem() judges a member only where the build reads it; without that each
# is refused with exit 3: a description is read only for the promotion metadata of a page, which a noindex page, a
# page at another base and a preview page do not get; about_paths is read only for a page that about_linkers leaves
# out; and the url of this site's own family entry is not read. The next 2 hold what read_references() passes: a
# number above U+10FFFF, and the references to the tab and to the line feed in a page source. The next 3 hold that
# a hexadecimal reference of 4,402 or 4,301 digits, far more than the 640 of a decimal one, is read by its number,
# in a page source and in a string of
# site-src/site.json: int() has no limit for hexadecimal digits, so the parser reads each, and the unchanged
# generator builds these 3 too. The next 2 hold the most digits that a decimal reference may have, 640, as 638
# zeros before 65, in a page source and in the name; the unchanged generator builds both too, and a rule of 639
# digits refuses both. Then the member of 63
# nested lists, which with the object is MAX_JSON_DEPTH levels. The next 3 hold that read_text() gives a CRLF and a
# lone carriage return as a line feed: both build in a page source, and a carriage return before the Version: line
# of SKILL.md starts that line. The next holds an entry of root_allowlist that root_file_problem() passes, in a
# folder of its own with its file there and a link to it. The last builds into the copy's site/, and its output
# names no absolute path.
INPUT_PASSES = (
    ("a description of null on a noindex page",
        lambda root: edit(root, "site-src/site.json", '"noindex": true,\n     "description": ""',
                          '"noindex": true,\n     "description": null'), ("--out", "out")),
    ("a description that is a number at another base",
        lambda root: (staged(root), set_page(root, "about", description=7)), ("--out", "out")),
    ("a description that is a number on a preview page",
        lambda root: (set_config(root, preview=True), set_page(root, "about", description=7)), ("--out", "out")),
    ("about_paths that is a number while about_linkers names every page",
        lambda root: set_config(root, about_paths=5, about_linkers=[page["id"] for page in set_config(root)["pages"]]),
        ("--out", "out")),
    ("a url of null in the family entry of this site",
        lambda root: (lambda config: set_config(root, family=[
            dict(site, url=None) if site["key"] == config["site_key"] else site for site in config["family"]]))(
                set_config(root)), ("--out", "out")),
    ("a numeric character reference above U+10FFFF in a page source",
        lambda root: edit(root, "site-src/pages/license.html", "</h1>", "&#x110000;</h1>"), ("--out", "out")),
    ("the tab and the line feed written as character references in a page source",
        lambda root: edit(root, "site-src/pages/license.html", "</h1>", "&#9;&#10;&#x9;&#xA</h1>"), ("--out", "out")),
    ("a hexadecimal character reference of 4,400 zeros and 41 in a page source",
        lambda root: edit(root, "site-src/pages/license.html", "</h1>", "&#x" + "0" * 4400 + "41;</h1>"),
        ("--out", "out")),
    ("a hexadecimal character reference of 4,301 digits 1 in a page source",
        lambda root: edit(root, "site-src/pages/license.html", "</h1>", "&#x" + "1" * 4301 + ";</h1>"),
        ("--out", "out")),
    ("a hexadecimal character reference of 4,400 zeros and 41 in the name",
        lambda root: set_config(root, name="Clean&#x" + "0" * 4400 + "41;Language"), ("--out", "out")),
    ("a decimal character reference of 640 digits in a page source",
        lambda root: edit(root, "site-src/pages/license.html", "</h1>", "&#" + "0" * 638 + "65;</h1>"),
        ("--out", "out")),
    ("a decimal character reference of 640 digits in the name",
        lambda root: set_config(root, name="Clean&#" + "0" * 638 + "65;Language"), ("--out", "out")),
    ("a member of 63 nested lists in site-src/site.json", nested("site-src/site.json", "deep", 63), ("--out", "out")),
    ("a page source with CRLF line ends",
        lambda root: (root / "site-src/pages/license.html").write_bytes(
            (root / "site-src/pages/license.html").read_bytes().replace(b"\n", b"\r\n")), ("--out", "out")),
    ("a page source with lone carriage returns as line ends",
        lambda root: (root / "site-src/pages/license.html").write_bytes(
            (root / "site-src/pages/license.html").read_bytes().replace(b"\n", b"\r")), ("--out", "out")),
    ("a lone carriage return before the Version: line of SKILL.md", version_line("notes\r", ""), ("--out", "out")),
    ("an allowlisted root file in a folder of its own, with a link to it",
        held(lambda folder: (folder.mkdir(), (folder / "x.md").write_text("x\n", encoding="utf-8"))),
        ("--out", "out")),
    ("a build into the copy's site/", lambda root: None, ()),
)


def check_input_refusals(failures: list[str]) -> int:
    """Each input of INPUT_REFUSALS and each fault of BUILD_REFUSALS is refused with its exit status and its own
    words, and the unchanged copy builds, so each refusal is that of its 1 change. Words that are a whole line, from
    build-site: to its line feed, must be all that the standard error holds. No refusal holds a traceback or the
    absolute path of the copy. A row with a sixth value runs the generator with those options of its interpreter."""
    with tempfile.TemporaryDirectory() as scratch:
        result = run(make_root(Path(scratch)), "--out", str(Path(scratch) / "out"))
        if result.returncode != 0:
            failures.append(f"input refusals: the unchanged copy gave exit {result.returncode}, expected 0 "
                            f"({result.stderr.strip()[:200]})")
    for name, fault, arguments, status, words, *options in INPUT_REFUSALS + BUILD_REFUSALS:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            fault(root)
            try:
                result = run(root, *(str(Path(scratch) / "out") if argument == "out" else argument
                                     for argument in arguments), options=options[0] if options else ())
            finally:
                # A folder of mode 0, or one that cannot be written to, cannot be emptied when the copy is removed.
                for folder in (root / "site/held", root / "site/draft/old"):
                    if folder.is_dir() and not folder.is_symlink():
                        folder.chmod(0o755)
            whole = words.startswith("build-site: ") and words.endswith("\n")
            if result.returncode != status or words not in result.stderr or (whole and result.stderr != words):
                failures.append(f"input refusal '{name}': exit {result.returncode}, expected {status} with {words!r} "
                                f"({result.stderr.strip()[:200]})")
            output = result.stdout + result.stderr
            if "Traceback" in output or scratch in output:
                failures.append(f"input refusal '{name}': the output holds a traceback or the absolute path of the "
                                f"copy ({output.strip()[:300]})")
    return 1 + len(INPUT_REFUSALS) + len(BUILD_REFUSALS)


def check_input_passes(failures: list[str]) -> int:
    """Each state of INPUT_PASSES builds: exit 0 and nothing on the standard error. No output holds a traceback, and
    the output of a case with no folder of its own, which builds into the copy's site/, does not hold the absolute
    path of the copy."""
    for name, change, arguments in INPUT_PASSES:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            change(root)
            result = run(root, *(str(Path(scratch) / "out") if argument == "out" else argument
                                 for argument in arguments))
            output = result.stdout + result.stderr
            if result.returncode != 0 or result.stderr:
                failures.append(f"input pass '{name}': exit {result.returncode}, expected 0 with nothing on the "
                                f"standard error ({result.stderr.strip()[:200]})")
            if "Traceback" in output or ("out" not in arguments and scratch in output):
                failures.append(f"input pass '{name}': the output holds a traceback or the absolute path of the "
                                f"copy ({output.strip()[:300]})")
    return len(INPUT_PASSES)


# What the generator's read_references() gives for a text, as (name, text, its first value, the digits that its
# refusal names or None where it gives no refusal). The first value is the text with a space where each numeric
# reference stood and its named references decoded, and then the characters of the numeric references. The first 8
# hold that a number of any length is read without a call of int() on its digits, with the zeros at its start and
# above U+10FFFF, in both forms, and that only a decimal reference of more than 640 digits is refused: the 4,300
# of the fifth, the most that int() converts at its default limit, are refused as the 4,301 of the sixth are, the
# 640 of the seventh pass and the 641 of the eighth are refused. The next 3 hold that nothing joins to a new
# reference where a
# numeric reference is taken out: with nothing in its place the first 2 would read as U+200B and the third as a
# soft hyphen.
# The next 2 hold the en dash and the em dash that a browser shows for 150 and 151, each after the control character
# of that number. The last 7 hold 3 numbers for which html.unescape() gives nothing or U+FFFD, a number above
# U+10FFFF in 6 digits, 2 named references in 1 text, a bidi control by its number, and a text with no reference,
# which is given as it is.
REFERENCE_READINGS = (
    ("a decimal reference of 4,400 zeros and 65", "&#" + "0" * 4400 + "65;", " A", 4402),
    ("a hexadecimal reference of 4,400 zeros and 41", "&#x" + "0" * 4400 + "41;", " A", None),
    ("a decimal reference of 4,301 digits 1", "&#" + "1" * 4301 + ";", " ", 4301),
    ("a hexadecimal reference of 4,301 digits 1 with no semicolon", "&#X" + "1" * 4301, " ", None),
    ("a decimal reference of 4,300 digits", "&#" + "0" * 4298 + "65;", " A", 4300),
    ("a decimal reference of 4,301 digits with no semicolon", "&#" + "0" * 4299 + "65", " A", 4301),
    ("a decimal reference of 640 digits", "&#" + "0" * 638 + "65;", " A", None),
    ("a decimal reference of 641 digits with no semicolon", "&#" + "0" * 639 + "65", " A", 641),
    ("a reference inside the reference to a zero width space", "&#&#49;8203;", "&# 8203;1", None),
    ("a reference inside the hexadecimal reference to a zero width space", "&#x&#49;200B;", "&#x 200B;1", None),
    ("a reference inside the reference to a soft hyphen", "&sh&#49;y;", "&sh y;1", None),
    ("the number that a browser shows as an en dash", "&#150;", " \u0096\u2013", None),
    ("the number that a browser shows as an em dash, in hexadecimal with no semicolon", "&#x97", " \u0097\u2014",
        None),
    ("a control character for which html.unescape() gives nothing", "a&#1;b", "a b\x01", None),
    ("a surrogate", "&#xD800;", " \ud800", None),
    ("the number 0", "&#0;", " \x00", None),
    ("a number above U+10FFFF", "&#x110000;", " ", None),
    ("2 named references", "&shy;&mdash;", "\u00ad\u2014", None),
    ("a bidi control by its number", "a&#x202E;", "a \u202e", None),
    ("a text with no reference", "Tom & Jerry; 5 < 6", "Tom & Jerry; 5 < 6", None),
)


def check_reference_reader(failures: list[str]) -> int:
    """The generator's read_references(), the 1 reader of character references there, gives for each text of
    REFERENCE_READINGS its first value exactly and a refusal that names the digits of the row, or none, and raises
    nothing. 1 case more: its WINDOWS_1252 holds exactly the numbers of U+0080 to U+009F for which html.unescape()
    gives another character than that of the number, each with that character."""
    for name, text, characters, digits in REFERENCE_READINGS:
        try:
            found, refusal = LOADED.read_references(text)
        except Exception as error:  # noqa: BLE001 - any failure of the reader is the failure of the case
            failures.append(f"reference reader '{name}': {type(error).__name__} ({str(error)[:120]})")
            continue
        if found != characters:
            failures.append(f"reference reader '{name}': the characters are {ascii(found[:60])}, expected "
                            f"{ascii(characters)}")
        wanted = None if digits is None else (f"a decimal character reference of {digits} digits, more than the "
                                              "640 that the build gives a parser of a page")
        if refusal != wanted:
            failures.append(f"reference reader '{name}': the refusal is {refusal!r}, expected {wanted!r}")
    shown = {number: html.unescape(f"&#{number};") for number in range(0x80, 0xA0)}
    table = getattr(LOADED, "WINDOWS_1252", None)
    if table != {number: character for number, character in shown.items() if character != chr(number)} \
            or len(table) != 27:
        failures.append("reference reader: WINDOWS_1252 is not the 27 numbers of U+0080 to U+009F for which "
                        "html.unescape() gives a character of Windows-1252, each with that character")
    return len(REFERENCE_READINGS) + 1


def check_parser_entrances(failures: list[str]) -> int:
    """A text reaches a parser of the generator through 1 of 2 entrances, PageScan.feed() and html5_readings(), and
    each refuses a text with a decimal character reference of 641 digits, 639 zeros before 65, which int() converts
    at its default limit, in the words of read_references(): through rail_pin(), with_about(), validate() and
    scripting_off(), each of which names the text, and through html5_readings(), which raises VendorError before a
    child starts. Without the rule at an entrance the text goes on to the parser, which reads it, and the cases of
    that entrance fail. A PageScan takes its text in 1 call of feed(): a second call on the same object is refused
    in its own words, here with a text in each call that holds no reference and that the parser reads without a
    fault, so that the refusal is that of the second call alone. Without that rule the case passes both calls on
    to the parser and fails. 1 case more holds that the call is refused, and before the parser reads its text: the
    position of the parser, as getpos() gives it, is after the refused call where the first call left it. A copy
    that gives the text of the second call to the parser and then refuses it passes the other 6 cases and fails
    this one. 2 cases more hold that the rule counts calls and not text: after a refused second call a third is
    refused too, and after a first call with an empty text a call with a text is refused. A copy that forgets the
    first call once it has refused one, or that counts a call only when it brings a text, fails 1 of them.
    9 cases."""
    reference = "&#" + "0" * 639 + "65;"
    words = "a decimal character reference of 641 digits, more than the 640 that the build gives a parser of a page"
    config = json.loads((REPO_ROOT / "site-src/site.json").read_text(encoding="utf-8"))
    page = next(entry for entry in config["pages"] if entry["id"] == "license")
    built = (REPO_ROOT / "site/license/index.html").read_text(encoding="utf-8")

    def in_2_calls() -> None:
        scan = LOADED.PageScan("case.html: the page")
        scan.feed("<p>a</p>")
        scan.feed("<p>b</p>")

    def second_call_unread() -> None:
        scan = LOADED.PageScan("case.html: the page")
        scan.feed("<p>a</p>")
        left = scan.getpos()
        try:
            scan.feed("<p>b</p>")
        except LOADED.BuildError:
            pass
        else:
            raise AssertionError("the second call of feed() was not refused")
        if scan.getpos() != left:
            raise AssertionError(f"the parser read the text of the second call, from {left} to {scan.getpos()}")

    def third_call() -> None:
        scan = LOADED.PageScan("case.html: the page")
        scan.feed("<p>a</p>")
        try:
            scan.feed("<p>b</p>")
        except LOADED.BuildError:
            pass
        scan.feed("<p>c</p>")

    def call_after_empty_text() -> None:
        scan = LOADED.PageScan("case.html: the page")
        scan.feed("")
        scan.feed("<p>a</p>")

    refused = ("BuildError: case.html: the page is given to its PageScan in a second call of feed(); a PageScan "
               "takes its text in 1 call")
    cases = (
        ("rail_pin()", lambda: LOADED.rail_pin(f"<p>{reference}</p>", "case.html"),
            f"BuildError: case.html: the page source with its tokens written in holds {words}"),
        ("with_about()",
            lambda: LOADED.with_about(f"<p>{reference}</p>", {"source": "case.html", "path": "case/"}, "/"),
            f"BuildError: case.html: the page source with its tokens and rail written in holds {words}"),
        ("validate()",
            lambda: LOADED.validate(built.replace("</h1>", reference + "</h1>", 1), page, config, "/", VENDOR),
            f"BuildError: license.html: the page holds {words}"),
        ("scripting_off()", lambda: LOADED.scripting_off(f"<p>{reference}</p>", "case.html: the page"),
            f"BuildError: case.html: the page holds {words}"),
        ("a PageScan that gets a text in each of 2 calls of feed()", in_2_calls, refused),
        ("a second call of feed() that is refused before the parser reads its text", second_call_unread, "passed"),
        ("a third call of feed() after a refused second call", third_call, refused),
        ("a call of feed() with a text after a call with an empty text", call_after_empty_text, refused),
        ("html5_readings()", lambda: LOADED.html5_readings(f"<p>{reference}</p>", VENDOR),
            f"VendorError: the page holds {words}"),
    )
    for name, call, wanted in cases:
        try:
            call()
            result = "passed"
        except Exception as error:  # noqa: BLE001 - any failure is named as the result of the case
            result = f"{type(error).__name__}: {str(error)[:300]}"
        if result != wanted:
            failures.append(f"parser entrance '{name}': {result}, expected {wanted}")
    return len(cases)


def check_config_override(failures: list[str]) -> int:
    """build() given a site.json override, as the release writer gives one (config), refuses in its own words, with
    Unreadable (exit 3), an override that is not a JSON object and one nested deeper than MAX_JSON_DEPTH, the rule
    that read_json() holds a file to: the committed site-src/site.json with a member of 64 lists, each inside the
    last, which with the object is 1 level over. The same override as committed, and with a member of 63 lists,
    builds, so each refusal is that of its 1 change. Without the rule on depth the third case builds, and without
    the rule on the type the first ends in an AttributeError. 4 cases."""
    def given(root: Path, config) -> str:
        try:
            LOADED.build(root, config=config)
        except LOADED.Unreadable as error:
            return f"Unreadable: {error}"
        except Exception as error:  # noqa: BLE001 - any other failure is named as the result of the case
            return f"{type(error).__name__}: {str(error)[:120]}"
        return "built"

    def nested_lists(depth: int) -> list:
        value: list = []
        for _ in range(depth - 1):
            value = [value]
        return value

    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        committed = (root / "site-src/site.json").read_text(encoding="utf-8")
        for name, config, wanted in (
            ("an override that is a list", [json.loads(committed)],
                "Unreadable: the site.json override is not a JSON object"),
            ("the committed site.json as an override", json.loads(committed), "built"),
            ("an override with a member of 64 nested lists", dict(json.loads(committed), deep=nested_lists(64)),
                "Unreadable: the site.json override is nested too deeply to be read"),
            ("an override with a member of 63 nested lists", dict(json.loads(committed), deep=nested_lists(63)),
                "built"),
        ):
            result = given(root, config)
            if result != wanted:
                failures.append(f"site.json override '{name}': {result}, expected {wanted}")
    return 4


# What line_text() of the generator gives for a text, as (name, text, the line): each character at which a line can
# break, a byte that is no UTF-8 as Python holds it in a file name, the backslash, which is written first so that
# a name with a backslash and n differs from one with a line feed, a control character, a format character, a
# character above U+FFFF that is not printable, a lone surrogate that stands for no byte, a no-break space,
# printable text outside ASCII, which stays, and 5 characters that str.isprintable() passes and that
# unseen_character() names, each written as an escape.
LINE_TEXTS = (
    ("a line feed", "a\nb", "a\\nb"),
    ("a carriage return", "a\rb", "a\\rb"),
    ("a line tabulation", "a\x0bb", "a\\x0bb"),
    ("a form feed", "a\x0cb", "a\\x0cb"),
    ("U+0085", "a\u0085b", "a\\u0085b"),
    ("U+2028", "a\u2028b", "a\\u2028b"),
    ("U+2029", "a\u2029b", "a\\u2029b"),
    ("a byte that is no UTF-8", "a\udcffb", "a\\xffb"),
    ("the byte 0x85, which is not U+0085", "a\udc85b", "a\\x85b"),
    ("a backslash followed by n", "a\\nb", "a\\\\nb"),
    ("a backslash before a line feed", "a\\\nb", "a\\\\\\nb"),
    ("a tab", "a\tb", "a\\tb"),
    ("a NUL", "a\x00b", "a\\x00b"),
    ("a zero width space", "a\u200bb", "a\\u200bb"),
    ("a tag character above U+FFFF", "a\U000e0001b", "a\\U000e0001b"),
    ("a lone surrogate that stands for no byte", "a\ud800b", "a\\ud800b"),
    ("a no-break space", "a\u00a0b", "a\\u00a0b"),
    ("printable text outside ASCII", "caf\u00e9 \u4e2d\u6587 \u00df", "caf\u00e9 \u4e2d\u6587 \u00df"),
    ("plain ASCII", "site/about/index.html is missing; run tools/build-site.py",
        "site/about/index.html is missing; run tools/build-site.py"),
    ("the variation selector U+FE0F", "a\ufe0fb", "a\\ufe0fb"),
    ("the combining grapheme joiner U+034F", "a\u034fb", "a\\u034fb"),
    ("the Hangul filler U+3164", "a\u3164b", "a\\u3164b"),
    ("the Braille pattern blank U+2800", "a\u2800b", "a\\u2800b"),
    ("the Khitan small script filler U+16FE4", "a\U00016fe4b", "a\\U00016fe4b"),
)
# What say() of the generator writes for 1 text to a stream of each encoding, as (encoding, the bytes): a
# character that the encoding cannot take goes out as an escape of a backslash, u and 4 digits, the form of
# line_text() for a character, and not as a backslash, x and 2 digits, its form for a byte of a name: on ASCII
# U+00E9 is \u00e9, where the byte 0xE9 of a name is \xe9.
SAID_TEXT = "caf\u00e9 \u4e2d"
SAID_BYTES = (("ascii", b"caf\\u00e9 \\u4e2d\n"), ("latin-1", b"caf\xe9 \\u4e2d\n"),
              ("utf-8", "caf\u00e9 \u4e2d\n".encode("utf-8")))
# The words of the generator's refusal of a symbolic link under site/, after its name.
LINK_WORDS = b" is not a regular file; a symbolic link or other entry is refused under the output folder\n"
# 1 row for each class of name that a line of the generator must hold as 1 line: (name, the bytes of the name of a
# symbolic link put under the copy's site/, the bytes that the line holds for it). --check refuses each with exit
# 3, nothing on the standard output and, on the standard error, exactly build-site: site/, those bytes and
# LINK_WORDS. Without the rule of say() the first gives 2 lines, the second the surrogate as Python escapes it on
# the standard error, the third the 3 bytes of U+2028 and the fourth 1 backslash, the same line as the first
# would then need.
LINE_ROWS = (
    ("a line feed", b"li\nnk.html", b"li\\nnk.html"),
    ("a byte that is no UTF-8", b"li\xffnk.html", b"li\\xffnk.html"),
    ("U+2028", "li\u2028nk.html".encode("utf-8"), b"li\\u2028nk.html"),
    ("a backslash followed by n", b"li\\nnk.html", b"li\\\\nnk.html"),
)
# Changes to the generator's source for each of which stream_writes() must give a problem, as (form, anchor or
# None, replacement or the code appended).
SAY_CALL = '        say(f"wrote {len(outputs)} files'
STREAM_FORMS = (
    ("a print outside say()", SAY_CALL, SAY_CALL.replace("say(", "print(")),
    ("a write to the standard error in another function", None,
     "\ndef other():\n    sys.stderr" + ".write('x')\n"),
    ("the standard output imported by name", None, "\nfrom sys import std" + "out\n"),
    ("a write to a file descriptor", None, "\ndef other():\n    os.wr" + "ite(2, b'x')\n"),
    ("print bound to another name", None, "\necho = pr" + "int\n"),
    ("a stream reached by getattr()", None, "\ndef other():\n    getattr(sys, 'std" + "err')\n"),
    ("sys bound to another name", None, "\nstreams = sys\n"),
    ("a second def of say()", None, "\ndef say(text, error=False):\n    pass\n"),
    ("the module builtins imported", None, "\nimport built" + "ins\n"),
    ("the module warnings imported", None, "\nimport warn" + "ings\n"),
    ("the module logging imported", None, "\nimport logg" + "ing\n"),
    ("the module traceback imported", None, "\nimport trace" + "back\n"),
    ("the error() of the argument parser", None, "\ndef other(parser):\n    parser.err" + "or('x')\n"),
    ("a write to /dev/stderr", None, "\ndef other():\n    Path('/dev/std" + "err').write_text('x')\n"),
)
STREAM_NAMES = ("stdout", "stderr", "__stdout__", "__stderr__", "/dev/stdout", "/dev/stderr")
# The names that stream_writes() refuses beside STREAM_NAMES, print and 4 modules that write a line of their own,
# and the attributes that it refuses on anything.
WRITER_NAMES = ("print", "builtins", "warnings", "logging", "traceback")
WRITER_ATTRIBUTES = ("write", "writelines", "error")


def stream_writes(source: str) -> list[str]:
    """The places where ``source``, the text of the generator, prints or reaches a stream outside its say(): a
    name or an imported name of WRITER_NAMES (print, and the modules builtins, warnings, logging and traceback);
    a name, an imported name or a whole string that is 1 of STREAM_NAMES; such an attribute of the name sys; the
    name sys used other than as what an attribute is read from, as in an assignment to another name or as an
    argument; and an attribute of WRITER_ATTRIBUTES of anything (write, writelines, and error, as of the
    argument parser). Each is read from the syntax tree, so that the text of a comment or of a docstring and the
    program of the parser child, which is a string, are not read, and the stdout and stderr of the finished
    child, attributes of its result, are passed. Also a problem when say is not bound exactly once at the top
    level, by a def. It reads names as the source shows them: a stream reached through a name built at run time
    is not found.

    It is a list of names and not a reading of what the generator does, and these ways to write a line pass it:
    a text given to sys.exit() or to SystemExit, and a text that main() returns to the sys.exit() of the last
    line, each of which the interpreter writes to the standard error (the generator names SystemExit where it
    catches one, and ends with sys.exit(main())); a function imported from 1 of those 4 modules under a name of
    its own, as warn from warnings; a child process whose output is not captured; a file opened at another path
    to a stream, such as /dev/fd/2 or /dev/tty; a path put together from parts; and say bound again where
    neither an assignment nor an import shows it, as by a def inside a function that names it global, as the
    name of a caught exception, or through globals() or setattr(). A traceback of an exception that nothing
    catches is not a line of say() either; the rows of the refusals fail on one."""
    tree = ast.parse(source)
    writers = [node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
               and node.name == "say"]
    bound = [node for node in ast.walk(tree)
             if (isinstance(node, ast.Name) and node.id == "say" and isinstance(node.ctx, ast.Store))
             or (isinstance(node, ast.alias) and (node.asname or node.name) == "say")]
    if len(writers) != 1 or not isinstance(writers[0], ast.FunctionDef) or bound:
        return ["say is not bound exactly once at the top level, by a def"]
    inside = {id(node) for node in ast.walk(writers[0])}
    read_from = {id(node.value) for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    found = []
    for node in ast.walk(tree):
        if id(node) in inside:
            continue
        if isinstance(node, ast.Name) and node.id in (*WRITER_NAMES, *STREAM_NAMES):
            found.append(f"line {node.lineno}: the name {node.id}")
        elif isinstance(node, ast.Name) and node.id == "sys" and id(node) not in read_from:
            found.append(f"line {node.lineno}: the name sys, used other than for an attribute of it")
        elif isinstance(node, ast.Attribute) and (node.attr in WRITER_ATTRIBUTES or (
                node.attr in STREAM_NAMES and isinstance(node.value, ast.Name) and node.value.id == "sys")):
            found.append(f"line {node.lineno}: the attribute {node.attr}")
        elif isinstance(node, ast.alias) and node.name.split(".")[-1] in (*WRITER_NAMES, *STREAM_NAMES):
            found.append(f"line {node.lineno}: the import of {node.name}")
        elif isinstance(node, ast.Constant) and node.value in STREAM_NAMES:
            found.append(f"line {node.lineno}: the string {node.value}")
    return found


def check_line_writer(failures: list[str]) -> int:
    """Every line of the generator goes out through its say(), as 1 line. The source of the generator gives
    stream_writes() no problem, and each change of STREAM_FORMS gives one, so a print or a write to a stream that
    is added outside say() fails here. line_text() gives each text of LINE_TEXTS its line exactly. say() writes
    SAID_TEXT to the standard output in each encoding of SAID_BYTES as those bytes, with no UnicodeEncodeError,
    writes with error to the standard error alone, and writes to a stream that names no encoding. Each row of
    LINE_ROWS, run as a process on a copy with the output read as bytes, gives exit 3 and exactly its 1 line. 1
    row more holds a regular file whose name holds the byte 0xFF, under the site/ of a copy that also holds the
    committed pages: --check lists it in 1 line after the heading on the standard output, with nothing on the
    standard error, where without the rule it ends in a traceback in a UTF-8 locale other than the C locale."""
    source = GENERATOR.read_text(encoding="utf-8")
    problems = stream_writes(source)
    if problems:
        failures.append(f"line writer: the generator prints or reaches a stream outside say() ({'; '.join(problems)})")
    ran = 1
    for form, anchor, replacement in STREAM_FORMS:
        ran += 1
        if anchor is not None and source.count(anchor) != 1:
            failures.append(f"line writer, {form}: the anchor occurs {source.count(anchor)} times, expected 1")
        elif not stream_writes(source.replace(anchor, replacement) if anchor is not None else source + replacement):
            failures.append(f"line writer, {form}: stream_writes() found no problem")
    for name, text, wanted in LINE_TEXTS:
        ran += 1
        found = LOADED.line_text(text)
        if found != wanted:
            failures.append(f"line writer, the line of {name}: {ascii(found)}, expected {ascii(wanted)}")

    def said(encoding: str | None, error: bool) -> tuple[bytes, bytes]:
        """What say() writes for SAID_TEXT to a standard output and a standard error of this encoding, or, with
        None, to 2 streams that name no encoding, as UTF-8."""
        saved = sys.stdout, sys.stderr
        raw = io.BytesIO(), io.BytesIO()
        if encoding is None:
            sys.stdout, sys.stderr = streams = io.StringIO(), io.StringIO()
        else:
            sys.stdout, sys.stderr = streams = tuple(
                io.TextIOWrapper(buffer, encoding=encoding, errors="strict", newline="\n") for buffer in raw)
        try:
            LOADED.say(SAID_TEXT, error=error)
            for stream in streams:
                stream.flush()
        finally:
            sys.stdout, sys.stderr = saved
        if encoding is None:
            return tuple(stream.getvalue().encode("utf-8") for stream in streams)
        return raw[0].getvalue(), raw[1].getvalue()

    for encoding, wanted in SAID_BYTES:
        for error in (False, True):
            ran += 1
            try:
                found = said(encoding, error)
            except Exception as failure:  # noqa: BLE001 - any failure of say() is the failure of the case
                failures.append(f"line writer, say() on {encoding}{' with error' if error else ''}: "
                                f"{type(failure).__name__} ({str(failure)[:120]})")
                continue
            if found != ((b"", wanted) if error else (wanted, b"")):
                failures.append(f"line writer, say() on {encoding}{' with error' if error else ''}: wrote {found!r}, "
                                f"expected {wanted!r} on the standard {'error' if error else 'output'} alone")
    ran += 1
    if said(None, False) != (SAID_BYTES[-1][1], b""):
        failures.append("line writer, say() on a stream that names no encoding: the text is not written as it is")
    rows = [(f"a symbolic link under site/ whose name holds {name}", written, True, 3, b"",
             b"build-site: site/" + shown + LINK_WORDS) for name, written, shown in LINE_ROWS]
    rows.append(("a file under site/ whose name holds the byte 0xFF", b"x\xff.html", False, 1,
                 b"Generated site problems found:\n  - site/x\\xff.html is not generated or listed in static_files; "
                 b"remove it or add it to the sources\n", b""))
    for name, written, link, status, stdout, stderr in rows:
        ran += 1
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            path = os.fsencode(root / "site") + b"/" + written
            if link:
                os.symlink(b"robots.txt", path)
            else:
                shutil.copytree(REPO_ROOT / "site", root / "site", dirs_exist_ok=True)
                with open(path, "wb"):
                    pass
            result = subprocess.run([sys.executable, "-I", str(GENERATOR), "--root", str(root), "--check"],
                                    capture_output=True)
            if (result.returncode, result.stdout, result.stderr) != (status, stdout, stderr):
                failures.append(f"line writer, {name}: exit {result.returncode} with {result.stdout[:300]!r} and "
                                f"{result.stderr[-300:]!r}, expected {status} with {stdout!r} and {stderr!r}")
    return ran


# What root_file_problem() of the generator gives for an entry of root_allowlist, as (entry, whether it is passed).
# The first 3 are passed: a file in a folder, as each committed entry is, one 2 folders down and one directly
# below site/. The others are refused: the 7 of REFUSED_ROOT_FILES, then . as a name, no slash at the start, the
# slash alone, a query, a fragment, a line feed, U+2028, a no-break space and a letter outside ASCII.
ROOT_FILE_FORMS = (
    ("/downloads/cleanlanguage-instructions.md", True), ("/held/deep/x.md", True), ("/x.md", True),
    *((entry, False) for _, entry in REFUSED_ROOT_FILES),
    ("/downloads/./x.md", False), ("downloads/x.md", False), ("/", False), ("/downloads/x.md?q=1", False),
    ("/downloads/x.md#top", False), ("/downloads/x\ny.md", False), ("/downloads/x\u2028y.md", False),
    ("/downloads/x\u00a0y.md", False), ("/downloads/caf\u00e9.md", False),
)


def check_root_files(failures: list[str]) -> int:
    """root_file_problem() of the generator passes or refuses each entry of ROOT_FILE_FORMS, and each entry of the
    committed root_allowlist is passed. 2 cases more hold the rule where a link is resolved, with a list that
    build() did not read: resolve_links() given a root_allowlist with /../site-src/README.md, a file of this
    repository outside site/, and a link to it raises BuildError in the words of the rule, where without the rule
    there it reads that file and passes; and given the first committed entry and a link to it, it passes."""
    for entry, passed in ROOT_FILE_FORMS:
        found = LOADED.root_file_problem(entry)
        if (found is None) != passed or found not in (None, ROOT_FILE_WORDS):
            failures.append(f"root files, {entry!r}: {found!r}, expected {'None' if passed else ROOT_FILE_WORDS!r}")
    committed = json.loads((REPO_ROOT / "site-src/site.json").read_text(encoding="utf-8"))["root_allowlist"]
    refused = [entry for entry in committed if LOADED.root_file_problem(entry) is not None]
    if refused or not committed:
        failures.append(f"root files: the committed root_allowlist is empty or holds entries outside the form "
                        f"({refused})")

    def resolved(entry: str) -> str:
        scan = LOADED.PageScan("case.html: the page")
        scan.links.append(("a", entry))
        try:
            LOADED.resolve_links(REPO_ROOT, Path("site"), "/", {"root_allowlist": [entry], "pinned": set()}, {},
                                 {"case/": scan})
        except Exception as error:  # noqa: BLE001 - any failure is named as the result of the case
            return f"{type(error).__name__}: {str(error)[:300]}"
        return "passed"

    outside = "/../site-src/README.md"
    for name, entry, wanted in (
        ("a link to an entry that leaves site/", outside,
            f"BuildError: case/: allowlisted root file {outside} {ROOT_FILE_WORDS}"),
        ("a link to a committed entry", committed[0] if committed else "", "passed"),
    ):
        found = resolved(entry)
        if found != wanted:
            failures.append(f"root files, {name}: {found}, expected {wanted}")
    return len(ROOT_FILE_FORMS) + 3


def page_entries(*paths: str) -> list[dict]:
    """A page list for the generator's page_entry_problems(): 1 entry for each of paths, in their order, each with
    an id and a source of its own and no other member."""
    return [{"id": f"page-{number}", "path": path, "source": f"page-{number}.html"}
            for number, path in enumerate(paths, start=1)]


def entry_refusal(generator, pages: list) -> str:
    """The words with which generator.page_entry_problems() refuses pages, or "passed" when it refuses nothing."""
    try:
        generator.page_entry_problems(pages)
    except generator.Unreadable as error:
        return str(error)
    return "passed"


# Paths that the generator's page_path_problem() passes, and further paths that it refuses, beside REFUSED_PATH_FORMS:
# another ending than .html, a file below a folder, a letter outside ASCII, a line feed after the last slash, no
# segment before .html, a slash alone, and a folder 3 levels down.
PASSED_PATH_FORMS = ("", "use/", "for-ai/", "b-2/", "404.html", "index.html")
MORE_REFUSED_PATH_FORMS = ("use.htm", "a/b.html", "caf\u00e9/", "use/\n", ".html", "/", "a/b/c/")
# Paths that the generator's baseline_path_problem() refuses, and paths that it passes.
BASELINE_PATHS = ("assets/baseline/", "assets/baseline/copy/", "assets/baseline/logos/x.html")
OTHER_PATHS = ("", "assets/", "assets/baseline-notes/", "baseline/", "assets/baseline.html", "use/assets/baseline/")
# (output files in the order of their entries, what the generator's file_folder_clash() returns for them).
FILE_FOLDER_CASES = (
    (["404.html", "404.html/index.html"], (1, 2)),
    (["404.html/x/index.html", "use/index.html", "404.html"], (3, 1)),
    (["index.html", "index.html/index.html"], (1, 2)),
    (["404.html", "404/index.html", "404.htmlx/index.html", "use/index.html", "use/more/index.html"], None),
)
# (paths in the order of their entries, what the generator's letter_case_clash() returns for them).
LETTER_CASE_CASES = (
    (["use/", "Use/"], (1, 2)),
    (["about/", "use/", "404.HTML", "USE/"], (2, 4)),
    (["use/", "use/"], None),
    (["use/", "user/", "404.html"], None),
)
# (paths of a page list, words of its refusal by page_entry_problems() in a generator whose page_path_problem()
# refuses nothing): the rules that page_path_problem() keeps every path from reaching today.
UNREACHED_REFUSALS = (
    (("404.html", "404.html/"), "pages: the output file of the entry at position 1, '404.html', is also a folder of "
                                "the output file of the entry at position 2, '404.html/index.html'"),
    (("404.html/x/", "404.html"), "pages: the output file of the entry at position 2, '404.html', is also a folder "
                                  "of the output file of the entry at position 1, '404.html/x/index.html'"),
    (("use/", "Use/"), "pages: the entries at positions 1 and 2 have paths that differ only in letter case, 'use/' "
                       "and 'Use/'"),
)
# (pages, whether check_sitemap_exclusion() refuses them at base / beside a tools/sitemap-config.json that excludes
# hidden/index.html alone).
EXCLUSION_CASES = (
    ([{"path": "hidden/", "noindex": True}], False),
    ([{"path": "hidden/index.html", "noindex": True}], False),
    ([{"path": "404.html", "noindex": True}], True),
    ([{"path": "hidden/index.html"}], True),
)


def check_page_path_rules(failures: list[str]) -> int:
    """The generator's rules for a page path, each called directly on the loaded generator. page_path_problem()
    passes each of PASSED_PATH_FORMS and refuses each of REFUSED_PATH_FORMS and MORE_REFUSED_PATH_FORMS in the
    words of PATH_FORM_WORDS; baseline_path_problem() refuses each of BASELINE_PATHS in the words of
    BASELINE_PATH_WORDS and passes each of OTHER_PATHS;
    file_folder_clash() and letter_case_clash() return what FILE_FOLDER_CASES and LETTER_CASE_CASES name.
    page_entry_problems() passes a list of paths of the form, refuses each list of UNREACHED_REFUSALS in the words
    of PATH_FORM_WORDS as it stands, and refuses the same list in the words of its own rule in a generator loaded
    for this case whose page_path_problem is replaced by a function that refuses nothing, so the file and folder
    rule and the letter case rule are each checked as page_entry_problems() calls them, without the form rule that
    refuses such paths first today. check_sitemap_exclusion(), called at base / in a folder whose
    tools/sitemap-config.json excludes hidden/index.html alone, gives what EXCLUSION_CASES names, so a noindex page
    written as hidden/index.html counts as hidden/ does. The form rule and that comparison read the same folder
    pages: each path of PASSED_PATH_FORMS that ends in a slash, as a noindex page, passes check_sitemap_exclusion()
    beside a tools/sitemap-config.json that excludes its output file alone and is refused, with that file named as
    the 1 wanted exclusion, beside one that excludes nothing, so a path that the form rule passes and the
    comparison does not read, as a/b-2/ was, fails here. A page_path_problem(), baseline_path_problem(),
    file_folder_clash() or letter_case_clash() that the generator does not define is a failure of each case that
    calls it by that name."""
    generator = load_module(GENERATOR)
    lenient = load_module(GENERATOR)
    lenient.page_path_problem = lambda path: None
    folders = [path for path in PASSED_PATH_FORMS if path.endswith("/")]

    def result(name: str, *arguments):
        rule = getattr(generator, name, None)
        return rule(*arguments) if callable(rule) else f"the generator defines no {name}()"

    for path in PASSED_PATH_FORMS:
        if result("page_path_problem", path) is not None:
            failures.append(f"page path rules: page_path_problem() gave {result('page_path_problem', path)!r} for "
                            f"{path!r}, expected None")
    for path in REFUSED_PATH_FORMS + MORE_REFUSED_PATH_FORMS:
        if f"has a path that {result('page_path_problem', path)}" != PATH_FORM_WORDS:
            failures.append(f"page path rules: page_path_problem() gave {result('page_path_problem', path)!r} for "
                            f"{path!r}, expected the words of PATH_FORM_WORDS")
    for path in BASELINE_PATHS:
        if f"has a path that {result('baseline_path_problem', path)}" != BASELINE_PATH_WORDS:
            failures.append(f"page path rules: baseline_path_problem() gave {result('baseline_path_problem', path)!r} "
                            f"for {path!r}, expected the words of BASELINE_PATH_WORDS")
    for path in OTHER_PATHS:
        if result("baseline_path_problem", path) is not None:
            failures.append(f"page path rules: baseline_path_problem() gave {result('baseline_path_problem', path)!r} "
                            f"for {path!r}, expected None")
    for rule, cases in (("file_folder_clash", FILE_FOLDER_CASES), ("letter_case_clash", LETTER_CASE_CASES)):
        for values, expected in cases:
            if result(rule, list(values)) != expected:
                failures.append(f"page path rules: {rule}() gave {result(rule, list(values))!r} for {values}, "
                                f"expected {expected}")
    passed = entry_refusal(generator, page_entries(*(path for path in PASSED_PATH_FORMS if path != "index.html")))
    if passed != "passed":
        failures.append(f"page path rules: page_entry_problems() refused a list of paths of the form ({passed[:200]})")
    for paths, words in UNREACHED_REFUSALS:
        first = entry_refusal(generator, page_entries(*paths))
        if PATH_FORM_WORDS not in first:
            failures.append(f"page path rules: page_entry_problems() on {paths}: expected the words of "
                            f"PATH_FORM_WORDS ({first[:200]})")
        alone = entry_refusal(lenient, page_entries(*paths))
        if words not in alone:
            failures.append(f"page path rules: page_entry_problems() on {paths} without the form rule: expected "
                            f"{words!r} ({alone[:200]})")
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        (root / "tools").mkdir()
        (root / "tools" / "sitemap-config.json").write_text(json.dumps({"exclude": ["hidden/index.html"]}),
                                                            encoding="utf-8")
        for pages, refused in EXCLUSION_CASES:
            try:
                generator.check_sitemap_exclusion(root, "/", pages)
                refusal = None
            except generator.BuildError as error:
                refusal = str(error)
            if (refusal is not None) != refused or (refused and "needs exactly []" not in refusal):
                failures.append(f"page path rules: check_sitemap_exclusion() on {pages}: "
                                f"{'expected a refusal naming no wanted exclusion' if refused else 'expected no refusal'}"
                                f" ({(refusal or 'passed')[:200]})")
        for path in folders:
            name = path + "index.html"
            for exclude, wanted in (([name], None), ([], f"needs exactly {[name]}")):
                (root / "tools" / "sitemap-config.json").write_text(json.dumps({"exclude": exclude}), encoding="utf-8")
                try:
                    generator.check_sitemap_exclusion(root, "/", [{"path": path, "noindex": True}])
                    refusal = None
                except generator.BuildError as error:
                    refusal = str(error)
                if (refusal is None) != (wanted is None) or (wanted is not None and wanted not in refusal):
                    failures.append(f"page path rules: check_sitemap_exclusion() on the noindex page {path!r} beside "
                                    f"the exclusions {exclude}: expected {wanted or 'no refusal'} "
                                    f"({(refusal or 'passed')[:200]})")
    return (len(PASSED_PATH_FORMS) + len(REFUSED_PATH_FORMS) + len(MORE_REFUSED_PATH_FORMS) + len(BASELINE_PATHS)
            + len(OTHER_PATHS) + len(FILE_FOLDER_CASES) + len(LETTER_CASE_CASES) + 1 + 2 * len(UNREACHED_REFUSALS)
            + len(EXCLUSION_CASES) + len(folders))


# (name, change to the copy, words of its refusal): page lists that the generator refuses, each built with --out.
REFUSED_BEFORE_WRITE = (
    ("a path outside the form of a page path", add_page(id="copy", path="guide"),
     f"{PATH_FORM_WORDS} (found 'guide')"),
    ("a path that is the folder of the pinned baseline files", add_page(id="copy", path="assets/baseline/"),
     f"{BASELINE_PATH_WORDS} (found 'assets/baseline/')"),
    # build() refuses this list itself, after page_entry_problems() has passed it and before it renders a page.
    ("a nav_hidden on a page outside the bar", lambda root: set_page(root, "verify", nav_hidden="CleanLanguage"),
     f"{NAV_HIDDEN_UNLINKED_WORDS} (found 'CleanLanguage' on 'verify')"),
)


def check_refusal_before_write(failures: list[str]) -> int:
    """A refused page list leaves the output folder with nothing written: with each change of REFUSED_BEFORE_WRITE
    made to a copy, the generator, given --out, exits 3 with the words of the refusal, and the folder that --out
    names is absent or holds no entry. The unchanged copy, built the same way, writes at least 1 file there. So the
    case fails when the generator writes an output file before it refuses 1 of these 3 lists."""
    with tempfile.TemporaryDirectory() as scratch:
        out = Path(scratch) / "out"
        result = run(make_root(Path(scratch)), "--out", str(out))
        if result.returncode != 0 or not out.is_dir() or not any(path.is_file() for path in out.rglob("*")):
            failures.append(f"refusal before write: the unchanged copy gave exit {result.returncode} and wrote no "
                            f"file, expected 0 and at least 1 file ({result.stderr.strip()[:200]})")
    for name, fault, words in REFUSED_BEFORE_WRITE:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            fault(root)
            out = Path(scratch) / "out"
            result = run(root, "--out", str(out))
            written = sorted(path.relative_to(out).as_posix() for path in out.rglob("*")) if out.exists() else []
            if result.returncode != 3 or words not in result.stderr:
                failures.append(f"refusal before write, {name}: exit {result.returncode}, expected 3 with {words!r} "
                                f"({result.stderr.strip()[:200]})")
            if written:
                failures.append(f"refusal before write, {name}: the output folder holds {len(written)} entries, "
                                f"expected none ({written[:3]})")
    return 1 + len(REFUSED_BEFORE_WRITE)


def check_unreadable_reader(failures: list[str]) -> int:
    """A copy of the generator, beside a check-install-page.py that is missing, unreadable (with a cache of its
    bytecode or without), a FIFO (not a regular file, on which a read would wait for a writer), not Python, without
    is_hiding_element() or a ZERO_WIDTH string, whose is_hiding_element() fails when called (as when it takes 1
    argument), or whose is_hiding_element() returns anything but True or False,
    exits 3: the hiding reader is an input. No refusal holds a traceback or the absolute path of the copy, which
    the text of an OSError and the repr() of a SyntaxError hold. A reader that this
    test cannot make unreadable, as when it runs as root, or a FIFO it cannot make, as where os.mkfifo() is missing,
    fails the case rather than skipping it, and so does a generator that has not exited within 60 seconds."""
    def unreadable(cache: bool):
        def apply(reader: Path) -> None:
            if cache:
                # A timestamp cache, which an import trusts on the source's size and mtime alone, without reading it.
                py_compile.compile(str(reader), doraise=True,
                                   invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
                if not Path(importlib.util.cache_from_source(str(reader))).is_file():
                    raise AssertionError("no bytecode cache was written")
            reader.chmod(0)
            try:
                reader.read_bytes()
            except PermissionError:
                return
            raise AssertionError("the reader is still readable after chmod 0 (running as root?)")
        return apply

    cases = [
        ("a missing reader", lambda reader: reader.unlink()),
        ("an unreadable reader with a cache of its bytecode", unreadable(True)),
        ("an unreadable reader without a cache", unreadable(False)),
        ("a FIFO in place of the reader", lambda reader: (reader.unlink(), os.mkfifo(reader))),
        ("a reader with a syntax error", lambda reader: reader.write_bytes(b"def is_hiding_element(:\n")),
        ("a reader without is_hiding_element()", lambda reader: reader.write_bytes(b"HIDING_CLASSES = ()\n")),
        ("a reader without ZERO_WIDTH", lambda reader: reader.write_bytes(
            b"def is_hiding_element(tag, attrs):\n    return False\n")),
        ("a reader whose is_hiding_element() takes 1 argument", lambda reader: reader.write_bytes(
            b'ZERO_WIDTH = "\\u200b"\ndef is_hiding_element(tag):\n    return False\n')),
        ("a reader whose is_hiding_element() returns None", lambda reader: reader.write_bytes(
            b'ZERO_WIDTH = "\\u200b"\ndef is_hiding_element(tag, attrs):\n    return None\n')),
    ]
    for name, fault in cases:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            generator = root / "tools" / GENERATOR.name
            shutil.copyfile(GENERATOR, generator)
            try:
                fault(root / "tools" / "check-install-page.py")
            except (AssertionError, AttributeError, OSError, py_compile.PyCompileError) as error:
                failures.append(f"unreadable reader '{name}': the fault could not be made ({error})")
                continue
            try:
                result = subprocess.run([sys.executable, "-I", str(generator), "--root", str(root), "--out",
                                         str(Path(scratch) / "out")], capture_output=True, text=True, timeout=60)
            except subprocess.TimeoutExpired:
                failures.append(f"unreadable reader '{name}': no exit within 60 seconds, expected 3")
                continue
            if result.returncode != 3 or "whose hiding reader" not in result.stderr:
                failures.append(f"unreadable reader '{name}': exit {result.returncode}, expected 3 "
                                f"({result.stderr.strip()[:200]})")
            output = result.stdout + result.stderr
            if "Traceback" in output or scratch in output:
                failures.append(f"unreadable reader '{name}': the output holds a traceback or the absolute path of "
                                f"the copy ({output.strip()[:300]})")
    return len(cases)


def check_helper_reader(failures: list[str]) -> int:
    """This test, copied beside the generator, the pinned specification and site.json but no check-install-page.py,
    fails with exit 1 and a failure naming the reader, rather than stopping with a traceback: its About helper reads
    the install gate only through the generator's install_gate()."""
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        for relative in ("tools/build-site.py", "tools/test-build-site.py", ".baseline/SPECIFICATION.md",
                         ".baseline/SHA256SUMS", "site-src/site.json"):
            (root / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(REPO_ROOT / relative, root / relative)
        try:
            result = subprocess.run([sys.executable, "-I", str(root / "tools" / "test-build-site.py")],
                                    capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired:
            failures.append("helper reader: no exit within 60 seconds, expected 1")
            return 1
        if (result.returncode != 1 or "check-install-page.py, whose hiding reader" not in result.stdout
                or "could not be read" not in result.stdout or "Traceback" in result.stderr):
            failures.append(f"helper reader: exit {result.returncode}, expected 1 with a failure naming the missing "
                            f"reader and no traceback ({(result.stdout + result.stderr).strip()[:200]})")
    return 1


def check_page_rules(failures: list[str]) -> int:
    """The rules validate() holds for markup that the page source grammar keeps out of every page source, so that
    only the generator's own markup could carry it, for a bidi formatting character, which with_about() refuses
    in a page source and validate() in any text the generator writes, and for an en or em dash and "what this is"
    written with character references: called directly on committed pages with 1 snippet after the h1, validate()
    refuses each by its rule."""
    generator = load_module(GENERATOR)
    config = json.loads((REPO_ROOT / "site-src/site.json").read_text(encoding="utf-8"))
    pages = {entry["id"]: entry for entry in config["pages"]}
    files = {"license": "site/license/index.html", "404": "site/404.html"}
    texts = {page_id: (REPO_ROOT / path).read_text(encoding="utf-8") for page_id, path in files.items()}
    cases = [
        ("a style element", "license", "/", "<style>p { color: red; }</style>", "a <style> element"),
        ("an inline script", "license", "/", "<script>alert(1)</script>", "an inline executable <script>"),
        ("a module script", "license", "/", '<script type="module">alert(1)</script>', "an inline executable <script>"),
        ("a JSON-LD block on a noindex page", "404", "/", '<script type="application/ld+json">{}</script>',
            "a JSON-LD block on a noindex page"),
        ("a JSON-LD block on a draft page", "license", "/draft/", '<script type="application/ld+json">{}</script>',
            "a JSON-LD block on a draft page"),
        ("a math element", "license", "/", "<math></math>", PAGE_MATH_RULE),
        ("a bare svg outside the switch", "license", "/", "<svg></svg>", "an inline <svg> other than the light and dark"),
        ("U+202E as a character reference", "license", "/", "<p>&#x202E;x</p>", PAGE_BIDI_RULE),
        ("U+2067 as written", "license", "/", "<p>x\u2067y</p>", PAGE_BIDI_RULE),
        # The dash refusal reads character references too, and "what this is" is read in the
        # text the parser reads, character references decoded.
        ("an em dash as a character reference", "license", "/", "<p>x &mdash; y</p>", "an en or em dash"),
        ("an en dash as a numeric character reference", "license", "/", "<p>1&#8211;2</p>", "an en or em dash"),
        ("what this is framing with a character reference", "license", "/", "<p>What&#32;this is not.</p>",
            '"what this is" framing'),
    ]
    for name, page_id, base, snippet, rule in cases:
        h1 = re.search(r"<h1>[^<]*</h1>", texts[page_id]).group(0)
        try:
            generator.validate(texts[page_id].replace(h1, h1 + snippet, 1), pages[page_id], config, base, VENDOR)
            refusal = ""
        except generator.BuildError as error:
            refusal = str(error)
        if rule not in refusal:
            failures.append(f"page rule '{name}': not refused by its rule ({refusal[:200] or 'passed'})")
    return len(cases)


def check_source_positions(failures: list[str]) -> int:
    """Each source refusal names where the refused markup starts in the source as the generator reads it, with its
    tokens and rail written in (the line counted from 1, the column from 0, as getpos() counts them): called directly
    on 2 lines for each kind (through with_about() for the tree rules), and once through a build, where a < in text on
    line 11 of instructions.html is reported on a later line, after the lines that {{instructions}} writes in."""
    cases = [
        ("a < in text", "<p>x</p>\n<p>1 < 2</p>"),
        ("a body start tag", "<p>x</p>\n<p>1 <body hidden></p>"),
        ("a math start tag", "<p>x</p>\n<p>1 <math></math></p>"),
        ("a script start tag", "<p>x</p>\n<p>1 <script></script></p>"),
        ("a select start tag", "<p>x</p>\n<p>1 <select></select></p>"),
        ("a noscript inside a noscript", "<noscript>\n<p>1 <noscript></noscript></p></noscript>"),
        ("an attribute outside SOURCE_ATTRIBUTES", '<p>x</p>\n<p>1 <span title="x"></span></p>'),
        ("a </br> end tag", "<p>x</p>\n<p>1 </br></p>"),
    ]
    where = "at line 2, column 5 of the source with its tokens and rail written in"
    for name, content in cases:
        problem = LOADED.source_problem(content) or ""
        if where not in problem:
            failures.append(f"source position '{name}': {where!r} is not in the refusal ({problem[:200] or 'none'})")
    tree_cases = [
        ("a summary inside a p in a details", "<details><p>x</p>\n<p>1 <summary></summary></p></details>"),
        ("a div inside a p", "<p>x</p>\n<p>1 <div></div></p>"),
    ]
    for name, content in tree_cases:
        try:
            LOADED.with_about(content, {"source": "case.html", "path": "case/"}, "/")
            problem = ""
        except LOADED.BuildError as error:
            problem = str(error)
        if where not in problem:
            failures.append(f"source position '{name}': {where!r} is not in the refusal ({problem[:200] or 'none'})")
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        path = root / "site-src" / "pages" / "instructions.html"
        lines = path.read_text(encoding="utf-8").split("\n")
        lines[10] += "<p>1 < 2</p>"
        path.write_text("\n".join(lines), encoding="utf-8")
        result = run(root, "--out", str(Path(scratch) / "out"))
        reported = re.search(r"a < that begins no start tag, end tag or comment of the grammar at line ([0-9]+), "
                             r"column [0-9]+ of the source with its tokens and rail written in", result.stderr)
        if result.returncode != 1 or reported is None or int(reported.group(1)) <= 11:
            failures.append(f"source position 'a < in text on line 11 of instructions.html': exit {result.returncode}, "
                            f"expected 1 with a later line ({result.stderr.strip()[:200]})")
    return len(cases) + len(tree_cases) + 1


def check_clean_build(failures: list[str]) -> int:
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        out = Path(scratch) / "out"
        result = run(root, "--out", str(out))
        if result.returncode != 0:
            failures.append(f"clean build: exit {result.returncode}: {result.stderr.strip()}")
            return 1
        pages = sorted(p.relative_to(out).as_posix() for p in out.rglob("*.html"))
        config = json.loads((root / "site-src/site.json").read_text(encoding="utf-8"))
        # The head rows follow the committed "preview" value, read here and never set: absent (main, and after
        # promotion), today's rows; true (the draft branch), the preview rows on every page. The page set, the
        # noindex list, the draft output and the sitemap exclusion are today's only while preview is not set: the
        # plan's V2 adds the draft index page (noindex, at draft/) and its sitemap exclusion beside "preview": true,
        # and promotion removes them, so those 4 rows are pinned on the flag-off tree only.
        preview = config.get("preview") is True
        if not preview and len(pages) != 14:
            failures.append(f"clean build: {len(pages)} pages, expected 14: {pages}")
        noindex = {p["path"] if p["path"].endswith(".html") else p["path"] + "index.html"
                   for p in config["pages"] if p.get("noindex")}
        if not preview and noindex != {"404.html"}:
            failures.append(f"clean build: the noindex pages are {sorted(noindex)}, expected only 404.html")
        # Every generated output equals its committed file, the comparison --check makes.
        for name in sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()):
            committed = REPO_ROOT / "site" / name
            if not committed.is_file() or committed.read_bytes() != (out / name).read_bytes():
                failures.append(f"clean build: {name} is not byte for byte the committed site/{name}")
        modified = {p["id"]: p.get("modified") for p in config["pages"]}
        for page in pages:
            text = (out / page).read_text(encoding="utf-8")
            if '<link rel="apple-touch-icon" href="/images/icons/cleanlanguage-medal-touch.png">' not in text:
                failures.append(f"clean build: {page} lacks the touch icon")
            list_rail = '<nav class="rail" aria-label="On this page">' in text
            if list_rail != ('assets/baseline/rail.js?v=' in text):
                failures.append(f"clean build: {page} loads rail.js {'without' if not list_rail else 'not on'} a list rail")
            if "aria-current=" in text.split('<nav class="rail"', 1)[-1].split("</nav>", 1)[0] and list_rail:
                failures.append(f"clean build: {page} marks a rail link in the markup")
            robots = text.count('<meta name="robots" content="noindex, nofollow">')
            metadata = "application/ld+json" in text or 'rel="canonical"' in text
            if preview and (robots != 1 or metadata):
                failures.append(f"clean build: {page} must carry 1 noindex meta and no publish metadata while preview is true")
            if not preview and page in noindex and (robots != 1 or metadata):
                failures.append(f"clean build: {page} must carry 1 noindex meta and no publish metadata")
            if not preview and page not in noindex and (robots or not metadata or "noindex" in text):
                failures.append(f"clean build: {page} must carry publish metadata and no noindex")
            for value in re.findall(r'(?:href|src)="(/[^"]*)"', text):
                if value.startswith("/draft/"):
                    failures.append(f"clean build: {page} links {value}, under /draft/, which the live site does not carry")
            failures += [f"clean build: {problem}" for problem in scheme_problems(page, text, "/", config)]
            failures += [f"clean build: {problem}" for problem in about_problems(page, text, "/")]
        for page_id, page in (("home", "index.html"), ("install", "install/index.html"), ("license", "license/index.html")):
            if preview:
                break  # the preview rows carry no article:modified_time
            stamp = f'<meta property="article:modified_time" content="{modified[page_id]}">'
            if stamp not in (out / page).read_text(encoding="utf-8"):
                failures.append(f"clean build: {page} lacks its site.json modified date {stamp!r}")
        # Template 1.11.0: a draft is reviewed on the draft branch's own deployment, so the live build has no /draft/.
        if not preview and (out / "draft").exists():
            failures.append("clean build: the / build wrote draft/, which the live site no longer carries")
        sitemap_config = json.loads((root / "tools/sitemap-config.json").read_text(encoding="utf-8"))
        if not preview and "draft/index.html" in sitemap_config["exclude"]:
            failures.append("clean build: the sitemap config still excludes the removed draft holding page")
        checklist = (out / "checklist/index.html").read_text(encoding="utf-8")
        rail_labels = re.findall(r'<li><a href="#[^"]+">([^<]*)</a></li>', checklist.split('<nav class="rail"', 1)[1].split("</nav>", 1)[0])
        if rail_labels[:2] != ["Accuracy", "Directness"] or any(label[:1].isdigit() for label in rail_labels):
            failures.append(f"clean build: the checklist rail labels carry the clause numbers: {rail_labels}")
        examples_md = (root / "cleanlanguage/skills/cleanlanguage/references/examples.md").read_text(encoding="utf-8")
        examples = (out / "examples/index.html").read_text(encoding="utf-8")
        sections = re.findall(r"^## (.+)$", examples_md, re.M)
        if examples.count('<p class="lbl sec">Example ') != len(sections):
            failures.append("clean build: the examples page does not show every section of examples.md")
        for paragraph in re.findall(r"^### .+\n\n(.+)$", examples_md, re.M):
            rendered = html.escape(paragraph, quote=False)
            rendered = re.sub(r"`([^`]*)`", r"<code>\1</code>", rendered)
            if rendered not in examples:
                failures.append(f"clean build: example text missing: {paragraph[:60]!r}")
        instructions = (out / "for-ai/index.html").read_text(encoding="utf-8")
        source = (root / "site/downloads/cleanlanguage-instructions.md").read_text(encoding="utf-8").rstrip("\n")
        match = re.search(r'<pre id="instructions-text" class="hascopy prompt-flow"><button class="copy" type="button" data-copy="instructions-text" hidden>Copy</button>(.*?)</pre>', instructions, re.S)
        if match is None or html.unescape(match.group(1)) != source:
            failures.append("clean build: the instructions page does not embed cleanlanguage-instructions.md exactly")
    return 1


# The rows of the install page's table of assistants (table.where), by tbody: 7 chat assistants and 15 development
# tools, 22 in all, with 3 td cells for each in all. INSTALL_IDS gives 8 of the ids of the earlier install page that
# this page keeps, each with the markup that carries it here; the first cell of the ChatGPT row and of the
# Microsoft 365 Copilot row holds the name alone, with no line on plans. INSTALL_H3 gives the page's only h3
# elements, the headings of the 2 cards under Keep it on (baseline 1.20.0), each with the li start tag before it.
INSTALL_ROWS = [7, 15]
INSTALL_H3 = ("<li><h3>In a chat assistant</h3>", "<li><h3>In a code project</h3>")
INSTALL_IDS = {
    "pick": '<div id="pick" class="tablewrap"><table class="where">',
    "claude": '<tr id="claude"><td>Claude</td>',
    "chatgpt": '<tr id="chatgpt"><td>ChatGPT</td>',
    "gemini": '<tr id="gemini"><td>Gemini</td>',
    "copilot": '<tr id="copilot"><td>Microsoft 365 Copilot</td>',
    "other-ways": '<tbody id="other-ways">\n<tr><th id="technical" ',
    "technical": '<th id="technical" colspan="3" scope="rowgroup">Development tools</th>',
    "other-ai": '<ul id="other-ai"><li><a href="/downloads/cleanlanguage-instructions.md">Full</a>',
}


def install_route_problems(text: str) -> list[str]:
    """What keeps the built install page ``text`` from its table of assistants and the ids of INSTALL_IDS: not exactly 1
    table.where whose tbody elements hold INSTALL_ROWS rows that start with a td and which holds 3 td cells for each
    of those rows in all; a count of h3 start tags other than 2, or a heading of INSTALL_H3 that the page does not
    hold exactly once; an id of INSTALL_IDS that the page does not carry exactly once, in the markup given for it. It
    reads the built markup as text, not as a browser does."""
    problems = []
    tables = re.findall(r'<table class="where">(.*?)</table>', text, re.S)
    table = "".join(tables)
    rows = [len(re.findall(r"<tr[^>]*><td>", body)) for body in re.findall(r"<tbody[^>]*>(.*?)</tbody>", table, re.S)]
    if len(tables) != 1 or rows != INSTALL_ROWS or table.count("<td>") != 3 * sum(INSTALL_ROWS):
        problems.append(f"install/index.html holds {len(tables)} table.where with the rows {rows} and "
                        f"{table.count('<td>')} td cells, expected 1 with the rows {INSTALL_ROWS} and "
                        f"{3 * sum(INSTALL_ROWS)} td cells")
    if text.count("<h3") != len(INSTALL_H3) or any(text.count(heading) != 1 for heading in INSTALL_H3):
        problems.append(f"install/index.html holds {text.count('<h3')} h3 start tags, expected exactly the "
                        f"{len(INSTALL_H3)} h3 headings of the cards under Keep it on, each once: {INSTALL_H3}")
    for name, markup in INSTALL_IDS.items():
        if text.count(f'id="{name}"') != 1 or text.count(markup) != 1:
            problems.append(f"install/index.html does not carry the id {name} exactly once, in {markup!r}")
    return problems


def check_install_routes(failures: list[str]) -> int:
    """The install page builds with its table of assistants, 22 rows in 2 groups (INSTALL_ROWS), 66 td cells, with
    exactly the 2 h3 headings of INSTALL_H3 and with each of the 8 ids of INSTALL_IDS at its place, as
    install_route_problems() reads the built page; and that reader gives a problem for a copy with a row more, for
    a copy with a 3rd h3, for a copy whose first card heading under Keep it on is an h2 again, for a copy whose
    ChatGPT row holds its line on plans again and for a copy whose copilot id sits on the row of Microsoft Copilot
    Studio. It counts as 1 case for the committed sources and 1 for each of the 5 copies."""
    # (name, the edits of site-src/pages/install.html, a word of the problem it must give)
    faults = (
        ("a copy with a row more", (("<tr><td>Manus</td>", "<tr><td>Spare</td><td>x</td><td>y</td></tr>\n<tr><td>Manus</td>"),),
         "rows"),
        ("a copy with a 3rd h3", (("<h2>Skill</h2>", "<h3>Skill</h3>"),), "h3"),
        ("a copy whose first card heading under Keep it on is an h2 again",
         (("<li><h3>In a chat assistant</h3>", "<li><h2>In a chat assistant</h2>"),), "h3"),
        ("a copy whose ChatGPT row holds its line on plans again",
         (("<td>ChatGPT</td>", '<td>ChatGPT<span class="accent">Business, Enterprise, Healthcare and Edu plans</span></td>'),),
         "the id chatgpt"),
        ("a copy whose copilot id sits on the row of Microsoft Copilot Studio", (
            ('<tr id="copilot">', "<tr>"),
            ("<tr><td>Microsoft Copilot Studio</td>", '<tr id="copilot"><td>Microsoft Copilot Studio</td>')), "copilot"),
    )
    for name, edits, word in (("the committed sources", (), None),) + faults:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            try:
                for old, new in edits:
                    edit(root, "site-src/pages/install.html", old, new)
            except AssertionError as error:
                # The source no longer holds what the copy changes, so the copy cannot be made: a failure, not a crash.
                failures.append(f"install routes, {name} cannot be made in the sources: {error}")
                continue
            out = Path(scratch) / "out"
            result = run(root, "--out", str(out))
            if result.returncode != 0:
                failures.append(f"install routes, {name}: exit {result.returncode}: {result.stderr.strip()[:200]}")
                continue
            problems = install_route_problems((out / "install" / "index.html").read_text(encoding="utf-8"))
            if word is None and problems:
                failures.append(f"install routes, {name}: {'; '.join(problems)}")
            if word is not None and not any(word in problem for problem in problems):
                failures.append(f"install routes, {name}: no problem that holds {word!r} ({problems})")
    return 1 + len(faults)


# The 3 pages that moved, as (earlier path, page path of site-src/site.json): site/_redirects sends each earlier
# path, without and with a final slash, to its page with status 301.
MOVED_PAGES = (("/standard", "details/"), ("/demo", "use/"), ("/instructions", "for-ai/"))


def moved_page_problems(lines: list[str], paths: list[str]) -> list[str]:
    """What keeps ``lines``, the lines of site/_redirects, from sending each earlier path of MOVED_PAGES, without and
    with a final slash, to its page: a problem for each such path unless exactly 1 line has it as its first field,
    as str.split() parts the line, and that line is the path, a space, a slash and the page path, a space and 301.
    Also a problem for each page path of MOVED_PAGES that ``paths``, the page paths of site-src/site.json, does not
    hold. It reads the lines, not a host that serves them, and of each line only its first field: a line whose
    first field is none of those paths is not read. So a rule with a splat that stands before the 6 lines gives
    no problem, though a host that takes the first rule that matches would send by it each of the 6 paths that
    the rule matches: all 6 for /*, and 1 of them, /demo/, for /demo/*."""
    problems = []
    for earlier, page in MOVED_PAGES:
        if page not in paths:
            problems.append(f"site-src/site.json holds no page with the path {page!r}, to which {earlier} moved")
        for path in (earlier, earlier + "/"):
            found = [line for line in lines if line.split()[:1] == [path]]
            if found != [f"{path} /{page} 301"]:
                problems.append(f"site/_redirects does not send {path} to /{page} with 301 in exactly 1 line (found "
                                f"{found})")
    return problems


def check_moved_pages(failures: list[str]) -> int:
    """The committed site/_redirects and the page paths of the committed site-src/site.json give
    moved_page_problems() no problem. For each of the 6 earlier paths, the 3 of MOVED_PAGES without and with a
    final slash, the lines without the line of that path give exactly 1 problem, which names that path as written,
    so a helper that reads only the paths without the slash, or only 1 of the 3 pages, fails. It gives a problem
    that names /demo for the lines with the line of /demo as 302, with that line sent to /demo itself and with a
    line put first that sends /demo to /install/ with 302; and, for each of the 3 page paths, exactly 1 problem,
    which names it, for the page paths without it. It counts as 1 case for the committed files and 1 for each of
    the 12 copies."""
    lines = (REPO_ROOT / "site/_redirects").read_bytes().decode("utf-8").split("\n")
    config = json.loads((REPO_ROOT / "site-src/site.json").read_text(encoding="utf-8"))
    paths = [page["path"] for page in config["pages"]]
    problems = moved_page_problems(lines, paths)
    if problems:
        failures.append(f"moved pages, the committed files: {'; '.join(problems)}")
    ran = 1
    for earlier, page in MOVED_PAGES:
        for path in (earlier, earlier + "/"):
            line, start = f"{path} /{page} 301", f"site/_redirects does not send {path} to /{page} with 301"
            ran += 1
            if lines.count(line) != 1:
                failures.append(f"moved pages: site/_redirects holds {line!r} {lines.count(line)} times, so the copy "
                                "without it cannot be made")
                continue
            found = moved_page_problems([kept for kept in lines if kept != line], paths)
            if len(found) != 1 or not found[0].startswith(start):
                failures.append(f"moved pages, without the line of {path}: not exactly 1 problem, which starts with "
                                f"{start!r} ({found})")
        start = f"site-src/site.json holds no page with the path {page!r}"
        found = moved_page_problems(lines, [path for path in paths if path != page])
        ran += 1
        if len(found) != 1 or not found[0].startswith(start):
            failures.append(f"moved pages, the page paths without {page}: not exactly 1 problem, which starts with "
                            f"{start!r} ({found})")
    line, words = "/demo /use/ 301", "site/_redirects does not send /demo to /use/ with 301"
    copies = (
        ("the line of /demo as 302", [kept.replace(" 301", " 302") if kept == line else kept for kept in lines]),
        ("the line of /demo sent to /demo", ["/demo /demo 301" if kept == line else kept for kept in lines]),
        ("a line put first that sends /demo to /install/ with 302", ["/demo /install/ 302", *lines]),
    )
    for name, copy in copies:
        if not any(problem.startswith(words) for problem in moved_page_problems(copy, paths)):
            failures.append(f"moved pages, {name}: no problem that starts with {words!r}")
    return ran + len(copies)


# The end of the built 404 page (specification 7.17 of baseline 1.20.0): a plain Home link, then the end tags of the
# document and of its wrapper. NOT_FOUND_NEXT is the last line of the page source before that version, a Next block
# that led home, which specification 7.15 takes off the 404 page.
NOT_FOUND_END = '<p><a href="/">Home</a></p></div></div>'
NOT_FOUND_NEXT = ('<div class="next"><a class="start" href="{{base}}">Home <span class="arrow" aria-hidden="true">'
                  '&rarr;</span></a></div></div>')


def not_found_problems(text: str) -> list[str]:
    """What keeps the built 404 page ``text`` from its form: NOT_FOUND_END not held exactly once, or a class attribute
    with the word next or start, as class_count() counts them. It reads the built markup as text, not as a browser
    does."""
    problems = []
    if text.count(NOT_FOUND_END) != 1:
        problems.append(f"404.html does not hold its plain Home link exactly once, as {NOT_FOUND_END!r}")
    for word in ("next", "start"):
        if class_count(text, word):
            problems.append(f"404.html holds {class_count(text, word)} class attributes with the word {word}; the "
                            "page has no Next block")
    return problems


def check_not_found_page(failures: list[str]) -> int:
    """The 404 page builds with its plain Home link and no Next block, as not_found_problems() reads the built page,
    and that reader gives a problem that names the Next block for a copy whose source ends with NOT_FOUND_NEXT
    again. It counts as 1 case for the committed sources and 1 for the copy."""
    source_end = '<p><a href="{{base}}">Home</a></p></div>'
    for name, edits, word in (("the committed sources", (), None),
                              ("a copy whose source ends with the Next block again", ((source_end, NOT_FOUND_NEXT),),
                               "Next block")):
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            try:
                for old, new in edits:
                    edit(root, "site-src/pages/404.html", old, new)
            except AssertionError as error:
                # The source no longer holds what the copy changes, so the copy cannot be made: a failure, not a crash.
                failures.append(f"404 page, {name} cannot be made in the sources: {error}")
                continue
            out = Path(scratch) / "out"
            result = run(root, "--out", str(out))
            if result.returncode != 0:
                failures.append(f"404 page, {name}: exit {result.returncode}: {result.stderr.strip()[:200]}")
                continue
            problems = not_found_problems((out / "404.html").read_text(encoding="utf-8"))
            if word is None and problems:
                failures.append(f"404 page, {name}: {'; '.join(problems)}")
            if word is not None and not any(word in problem for problem in problems):
                failures.append(f"404 page, {name}: no problem that holds {word!r} ({problems})")
    return 2


class EntryTiles(HTMLParser):
    """The parsed counts of a page's ol elements whose class attribute names entries and of the li start tags inside
    any of them, at any depth, so an ol or li start tag counts whatever other attributes or classes it carries, in
    any letter case, with attributes read as Placement reads them (the first of 2 with the same name, class names
    split on ASCII whitespace). A trailing slash on a non-void element ends it only in svg (foreign content), as
    Placement and the generator's PageScan read it and as a browser does, so an ol or li with one stays open outside
    svg. An entries ol left unclosed keeps counting every later li, which fails closed."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lists = 0
        self.tiles = 0
        self.svgs = 0
        self.open_lists: list[bool] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        first = {name: value or "" for name, value in reversed(attrs)}
        if tag == "svg":
            self.svgs += 1
        if tag == "ol":
            entries = "entries" in class_names(first.get("class", ""))
            self.lists += entries
            self.open_lists.append(entries)
        if tag == "li" and any(self.open_lists):
            self.tiles += 1

    def handle_startendtag(self, tag: str, attrs) -> None:
        foreign = tag == "svg" or self.svgs > 0
        self.handle_starttag(tag, attrs)
        if tag not in VOID and foreign:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag == "svg" and self.svgs:
            self.svgs -= 1
        if tag == "ol" and self.open_lists:
            self.open_lists.pop()


def entry_tiles(text: str) -> tuple[int, int]:
    """The number of ol.entries lists of text, a page, and of the li tiles they hold, as EntryTiles counts them."""
    parsed = EntryTiles()
    parsed.feed(text)
    parsed.close()
    return parsed.lists, parsed.tiles


FOUR_TILES = "<li>a</li><li>b</li><li>c</li><li>d</li>"
# (page text, (ol.entries lists, li tiles)): the tile counter's own cases. The 2nd, 3rd and 4th hold a fifth li that
# carries an attribute, or an upper-case tag, which a count of the literal string <li> reads as 4; the 5th opens a
# second entries list with another attribute before its class, which a split on the literal '<ol class="entries">'
# reads as 1 list; the 7th leaves the entries list unclosed and the 8th nests a list, each counting every li inside;
# the 9th opens the entries list with a trailing slash and the 10th closes an inner nested ol with one, each staying
# open as in HTML, which a parser that reads the slash as an end tag counts as (1, 0) and (1, 4).
TILE_PAGES = [
    (f'<ol class="entries">{FOUR_TILES}</ol>', (1, 4)),
    (f'<ol class="entries">{FOUR_TILES}<li id="x">e</li></ol>', (1, 5)),
    (f'<ol class="entries">{FOUR_TILES}<li class="tile">e</li></ol>', (1, 5)),
    (f'<ol class="entries">{FOUR_TILES}<LI>e</LI></ol>', (1, 5)),
    (f'<ol class="entries">{FOUR_TILES}</ol><ol id="more" class="entries"><li>e</li></ol>', (2, 5)),
    ('<p>no list</p><ul><li>a</li></ul><ol class="other"><li>b</li></ol>', (0, 0)),
    (f'<ol class="entries">{FOUR_TILES}<p>x</p><li>e</li>', (1, 5)),
    (f'<ol class="entries"><li>a<ol><li>b</li></ol></li>{FOUR_TILES}</ol>', (1, 6)),
    (f'<ol class="entries"/>{FOUR_TILES}</ol>', (1, 4)),
    (f'<ol class="entries">{FOUR_TILES}<ol/></ol><li>e</li></ol>', (1, 5)),
]


def check_home_tiles(failures: list[str]) -> int:
    """The landing page's Start here list holds exactly 4 tiles, in the source and in the committed page: baseline
    1.20.0 holds a home page to four Start here destinations, five or six only with the owner's approval
    (SPECIFICATION.md section 7.3, CHANGELOG.md, owner rulings 2026-12-12 (18:31 and 18:57)), and the maintainer chose
    4 for this site by dropping the Copy the instructions tile (2026-12-13). The entries placement pins fix where the
    entries classes sit, not how many tiles the list holds, so a fifth tile would pass them; it fails here instead,
    whether its li carries attributes or an upper-case tag, sits in a second attributed entries list, or follows an
    ol with a trailing slash, which EntryTiles leaves open outside svg as a browser does, so the slash neither opens
    and closes the entries list at once nor ends it early through a closed nested list. Each case of TILE_PAGES holds
    the counter to its counts, among them those evasions, which a count of the literal strings <li> and
    '<ol class="entries">' or a parser without handle_startendtag misses. The residuals: EntryTiles reads tags as
    html.parser tokenizes them, not as a browser repairs a tree, so markup a browser does not render (a li inside
    template or noscript, say) still counts, which overcounts and fails closed; and the check counts the li elements
    of these 2 pages, not boxes a stylesheet or script could draw, which the stylesheet and script pins bound."""
    for text, expected in TILE_PAGES:
        counted = entry_tiles(text)
        if counted != expected:
            failures.append(f"home tiles: the counter reads {counted} from {text!r}, expected {expected}")
    for name, path in (("the source site-src/pages/home.html", REPO_ROOT / "site-src/pages/home.html"),
                       ("the committed page site/index.html", REPO_ROOT / "site/index.html")):
        text = path.read_text(encoding="utf-8")
        lists, tiles = entry_tiles(text)
        if lists != 1:
            failures.append(f"home tiles: {name} holds {lists} ol.entries, expected exactly 1")
            continue
        if tiles != 4:
            failures.append(f"home tiles: the ol.entries of {name} holds {tiles} li, expected exactly 4")
    return len(TILE_PAGES) + 2


STATED_COUNT = re.compile(r"the same content the full download saves \((\d+) characters\)")


def begins_plainly(data: bytes) -> bool:
    """Whether the data decodes as UTF-8 and its first character, not its first byte, is neither U+FEFF nor
    whitespace as str.isspace() reads it, so that U+00A0, U+3000 and U+001C count as whitespace."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return bool(text) and text[0] != "\ufeff" and not text[0].isspace()


# (data, whether begins_plainly accepts it): the first-character guard's own cases.
PLAIN_STARTS = [(b"x", True), ("\u00e9".encode("utf-8"), True), (b"", False), (b"\xff", False),
                (b"\xef\xbb\xbfx", False), (b" x", False), (b"\tx", False), (b"\nx", False),
                ("\u00a0x".encode("utf-8"), False), ("\u3000x".encode("utf-8"), False), (b"\x1cx", False)]


def check_stated_count(failures: list[str]) -> int:
    """The instructions page states the download's character count as saved:
    its bytes decoded as UTF-8 with no newline translation and nothing
    stripped. The first case builds from the committed download. The second
    gives the download an extra line with a CR LF line end and 2 non-ASCII
    characters, so a count that translates line ends or counts bytes states the
    wrong number. The third gives it an extra line with U+1F600, which lies
    outside the Basic Multilingual Plane, and an e followed by U+0301, so a
    count of UTF-16 code units or of NFC-normalized text states the wrong
    number. The fourth removes the download's final newline, which must be
    exactly 1 LF, so a count that strips a final line end and adds 1 for it
    states the wrong number. The fifth to ninth put U+FEFF, LF, a space, a
    tab or U+00A0 before the download's first character, which must be neither
    U+FEFF nor whitespace, so a count that decodes as utf-8-sig, or strips a
    leading set of characters that holds U+FEFF, LF, the space, the tab or
    U+00A0, states the wrong number. The tenth to twelfth replace the
    download's final newline, which must be exactly 1 LF, by a space, a tab or
    U+00A0, so a count that strips a trailing set of characters that holds the
    space, the tab or U+00A0, and adds nothing for it, states the wrong
    number. A thirteenth case holds
    the first-character guard to PLAIN_STARTS, so a guard that reads the first
    byte instead fails."""
    extra = "Caf\u00e9 \u00e0 la carte.\r\n".encode("utf-8")
    astral = "Smile \U0001f600, cafe\u0301.\n".encode("utf-8")
    final = "end in exactly 1 LF"
    first = "begin with a character other than U+FEFF and whitespace"
    wrong = [(data, accepted) for data, accepted in PLAIN_STARTS if begins_plainly(data) != accepted]
    if wrong:
        failures.append(f"stated count, the first-character guard: wrong for {[data for data, _ in wrong]!r}")

    def without_final_newline(data: bytes) -> bytes | None:
        if not data.endswith(b"\n") or data.endswith((b"\n\n", b"\r\n")):
            return None
        return data[:-1]

    def leading(prefix: bytes):
        def change(data: bytes) -> bytes | None:
            return prefix + data if begins_plainly(data) else None
        return change

    def trailing(suffix: bytes):
        def change(data: bytes) -> bytes | None:
            stripped = without_final_newline(data)
            return None if stripped is None else stripped + suffix
        return change

    cases = [("clean build", lambda data: data, ""),
             ("download with a CR LF line and 2 non-ASCII characters", lambda data: data + extra, ""),
             ("download with U+1F600 and a combining accent", lambda data: data + astral, ""),
             ("download without its final newline", without_final_newline, final),
             ("download beginning with U+FEFF", leading(b"\xef\xbb\xbf"), first),
             ("download beginning with a blank line", leading(b"\n"), first),
             ("download beginning with a space", leading(b" "), first),
             ("download beginning with a tab", leading(b"\t"), first),
             ("download beginning with U+00A0", leading("\xa0".encode("utf-8")), first),
             ("download ending in a space in place of its final newline", trailing(b" "), final),
             ("download ending in a tab in place of its final newline", trailing(b"\t"), final),
             ("download ending in U+00A0 in place of its final newline", trailing("\xa0".encode("utf-8")), final)]
    for name, change, expected in cases:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            download = root / "site/downloads/cleanlanguage-instructions.md"
            data = change(download.read_bytes())
            if data is None:
                failures.append(f"stated count, {name}: the download does not {expected}")
                continue
            download.write_bytes(data)
            out = Path(scratch) / "out"
            result = run(root, "--out", str(out))
            if result.returncode != 0:
                failures.append(f"stated count, {name}: build exit {result.returncode}: {result.stderr.strip()[:200]}")
                continue
            held = len(download.read_bytes().decode("utf-8"))
            stated = STATED_COUNT.findall((out / "for-ai/index.html").read_text(encoding="utf-8"))
            if stated != [str(held)]:
                failures.append(f"stated count, {name}: the page states {stated} characters, the download holds {held}")
    return len(cases) + 1


VENDORREPLIES_LOGO = "assets/baseline/logos/vendorreplies.png"
# The seventh footer card of template specification 7.19 (baseline 1.11.0), byte for byte as the footer of the 1.11.1
# package's reference/landing.html gives it, apart from the logo path: ../logos/ there, /assets/baseline/logos/ here.
# It is written out here, not read from the generator's SEVENTH_CARD, so that a change to any byte of that card fails.
REFERENCE_CARD = (
    '<li class="slice slice-vr"><a class="card" href="https://vendorreplies.ai/" target="_blank" rel="noopener noreferrer">'
    '<img src="/assets/baseline/logos/vendorreplies.png" alt=""><span class="cname">VendorReplies<span class="tld">.ai</span></span>'
    '<span class="vh"> (opens in a new tab)</span></a></li>'
)


def check_footer(failures: list[str]) -> int:
    """The footer holds the 6 rotated cards and the seventh card of specification 7.19 (baseline 1.11.0).

    This guards a partial adoption: a copy of baseline 1.11.0 or later without the generator's seventh card passes
    every other gate while the footer silently keeps 6 cards. On every generated page, the card list holds 7 cards and
    ends with REFERENCE_CARD, byte for byte, and no other slice-vr card.
    """
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        out = Path(scratch) / "out"
        result = run(root, "--out", str(out))
        if result.returncode != 0:
            failures.append(f"footer: exit {result.returncode}: {result.stderr.strip()}")
            return 1
        home = (out / "index.html").read_text(encoding="utf-8")
        match = re.search(r'<ul class="cards rainbow" aria-label="([^"]*)">(.*?)</ul>', home, re.S)
        if match is None:
            failures.append("footer: the home page has no card list")
            return 1
        label, cards = match.groups()
        if label != "The 7 project sites":
            failures.append(f"footer: the card list is labelled {label!r}, expected 'The 7 project sites'")
        slices = re.findall(r'<li class="slice ([^"]*)">(.*?)</li>', cards, re.S)
        if len(slices) != 7 or cards.count('<li class="slice ') != 7:
            failures.append(f"footer: the home page holds {len(slices)} cards, expected 7")
        if not slices or slices[0][0] != "slice-4" or 'aria-current="page"' not in slices[0][1]:
            failures.append("footer: the first card is not slice-4 with aria-current=\"page\"")
        pages = sorted(path.relative_to(out).as_posix() for path in out.rglob("*.html"))
        wrong = []
        for page in pages:
            text = (out / page).read_text(encoding="utf-8")
            lists = re.findall(r'<ul class="cards rainbow" aria-label="[^"]*">(.*?)</ul>', text, re.S)
            if (len(lists) != 1 or lists[0].count('<li class="slice ') != 7 or not lists[0].endswith(REFERENCE_CARD)
                    or text.count('<li class="slice slice-vr">') != 1):
                wrong.append(page)
        if "index.html" not in pages or wrong:
            failures.append(f"footer: {len(wrong)} of {len(pages)} generated pages do not end a card list of 7 with the "
                            f"seventh card of specification 7.19, byte for byte: {', '.join(wrong) or 'no home page'}")
        pinned = tomllib.loads((root / ".baseline/pin.toml").read_text(encoding="utf-8")).get("files", {})
        if VENDORREPLIES_LOGO not in pinned:
            failures.append(f"footer: {VENDORREPLIES_LOGO} is not pinned in .baseline/pin.toml")
    return 1


# The install page's 2 parts that follow the state of release.json, as the generator writes them for version 9.8.7:
# what the fold on the hash of the download holds between its summary (INSTALL_FOLD_START) and its end tag, whole
# (hash_fold()), and the words of the download button (INSTALL_BUTTON with the text of zip_size()). In the published
# state the fold links the checksum file and holds the 2 commands, each with its Copy button; in the placeholder
# state it is 1 paragraph with no link, command or button.
INSTALL_FOLD_START = "<details><summary>If you want to validate the hash of your download</summary>\n"
INSTALL_BUTTON = 'rel="noopener noreferrer">Download the skill ({})<span class="vh"> (opens in a new tab)</span></a></li>'
INSTALL_FOLD = {
    "published": (
        '<p>Save the checksum file <a href="https://github.com/jposluns/cleanlanguage/releases/download/v9.8.7/'
        'cleanlanguage-9.8.7.zip.sha256" target="_blank" rel="noopener noreferrer"><code>cleanlanguage-9.8.7.zip.sha256'
        '</code><span class="vh"> (opens in a new tab)</span></a> beside the zip. In that folder, on macOS or Linux, '
        "run:</p>\n"
        '<pre id="check" class="hascopy"><button class="copy" type="button" data-copy="check" aria-label="Copy the '
        'command for macOS and Linux" hidden>Copy</button>shasum -a 256 -c cleanlanguage-9.8.7.zip.sha256</pre>\n'
        "<p>On Windows, in PowerShell:</p>\n"
        '<pre id="check-windows" class="hascopy"><button class="copy" type="button" data-copy="check-windows" '
        'aria-label="Copy the command for Windows" hidden>Copy</button>if ((Get-FileHash cleanlanguage-9.8.7.zip '
        "-Algorithm SHA256).Hash -eq ((Select-String -Path cleanlanguage-9.8.7.zip.sha256 -Pattern "
        "' cleanlanguage-9.8.7.zip$').Line -split ' ')[0]) { 'cleanlanguage-9.8.7.zip: OK' } else "
        "{ 'cleanlanguage-9.8.7.zip: FAILED' }</pre>\n"
        "<p><strong>OK</strong> after the file name: the download is good.</p>\n"
        "<p><strong>FAILED</strong>, or an error: do not use the file. Delete the zip and the "
        "checksum file, download both again, and repeat the check. If it fails again, "
        '<a href="https://posluns.ca/security/" target="_blank" rel="noopener noreferrer">report it<span class="vh"> '
        "(opens in a new tab)</span></a>.</p>"
    ),
    "placeholder": (
        '<p id="check">The checksum file for version 9.8.7 appears here after that version is published, once a '
        "separate site update adds it.</p>"
    ),
}
# Words that the install page holds in 1 state alone, so a page that carries a part of the other state's fold beside
# its own fails: the published state's checksum file, commands and Copy buttons, and the placeholder state's note.
INSTALL_STATE_WORDS = {
    "published": (".sha256", "shasum", "Get-FileHash", 'data-copy="check', 'id="check-windows"', "Select-String", "FAILED"),
    "placeholder": ("appears here after",),
}
# The paragraph that followed the command for Windows while that command only printed a hash: check_release_flip() plants it in a copy of the built page, and the comparison of the whole fold must refuse it.
NOTEPAD_PARAGRAPH = ("<p>Open the checksum file in Notepad. Compare the hash that PowerShell prints with the one in "
                     "the file; letter case does not matter. <strong>The same</strong>: the download is good.</p>\n")
# The stand-in zip that a case hosts under the release's name in its copy: 12,345 bytes, which file_kb() gives as 12 KB.
STAND_IN_ZIP = b"z" * 12345


def install_fold(text: str) -> str | None:
    """What the built install page ``text`` holds between INSTALL_FOLD_START and the next </details>, or None unless
    the page holds INSTALL_FOLD_START exactly once."""
    if text.count(INSTALL_FOLD_START) != 1:
        return None
    return text.split(INSTALL_FOLD_START, 1)[1].split("</details>", 1)[0]


def check_release_flip(failures: list[str]) -> int:
    """Every version string on the install and verify pages follows release.json (the known version-text issue), and
    in the published state the install page's hash fold is INSTALL_FOLD["published"], whole, with no word of the
    placeholder state on the page. The copy hosts STAND_IN_ZIP under the release's name and its release.json holds
    that file's SHA-256, so the download button says "zip, 12 KB"; with a hosted zip of another size in its place,
    which no longer has that SHA-256, and with no hosted zip, the button says "zip" alone; with a folder of the zip's
    name, the build stops with exit 3 and names it. A copy of the first build's page whose fold holds the earlier
    paragraph on Notepad (NOTEPAD_PARAGRAPH) before its last paragraph must differ from INSTALL_FOLD["published"]. It
    counts as 1 case for the first build, 1 for that copy and 1 for each of the 3 others."""
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        skill = root / "cleanlanguage/skills/cleanlanguage/SKILL.md"
        text = skill.read_text(encoding="utf-8")
        skill.write_text(re.sub(r"^Version: [0-9.]+", "Version: 9.8.7", text, count=1, flags=re.M), encoding="utf-8")
        hosted = root / "site/downloads/cleanlanguage-9.8.7.zip"
        hosted.write_bytes(STAND_IN_ZIP)
        checksum = hashlib.sha256(STAND_IN_ZIP).hexdigest()
        set_release(root, version="9.8.7", tag="v9.8.7", checksum=checksum)
        out = Path(scratch) / "out"
        result = run(root, "--out", str(out))
        if result.returncode != 0:
            failures.append(f"release flip: exit {result.returncode}: {result.stderr.strip()}")
            return 1
        for page in ("install/index.html", "verify/index.html"):
            body = (out / page).read_text(encoding="utf-8")
            stale = sorted(set(re.findall(r"cleanlanguage-([0-9][0-9.]*[0-9])\.zip|version ([0-9]+\.[0-9]+\.[0-9]+)", body)))
            names = {v for pair in stale for v in pair if v}
            if names != {"9.8.7"}:
                failures.append(f"release flip: {page} names versions {sorted(names)}, expected only 9.8.7")
        verify = (out / "verify/index.html").read_text(encoding="utf-8")
        for needed in ("published checksum for version 9.8.7 is", 'id="published-checksum">' + checksum, "releases/download/v9.8.7/cleanlanguage-9.8.7.zip.sha256",
                       "Get-FileHash cleanlanguage-9.8.7.zip", "shasum -a 256 cleanlanguage-9.8.7.zip", "sha256sum cleanlanguage-9.8.7.zip"):
            if needed not in verify:
                failures.append(f"release flip: verify page lacks {needed!r}")
        if "appears here after" in verify:
            failures.append("release flip: the verify page with a published checksum says it is not yet published")
        # The fold of hash_fold() in the published state, whole, and none of the words of the placeholder state.
        install = (out / "install/index.html").read_text(encoding="utf-8")
        if install_fold(install) != INSTALL_FOLD["published"]:
            failures.append(f"release flip: the hash fold of the install page holds {install_fold(install)!r}, "
                            f"expected {INSTALL_FOLD['published']!r}")
        for gone in INSTALL_STATE_WORDS["placeholder"]:
            if gone in install:
                failures.append(f"release flip: the install page with a published checksum still carries {gone!r}")
        # The planted fault: the built page with the earlier paragraph on Notepad put back before the last paragraph
        # of its fold, which the comparison of the whole fold must refuse.
        planted = install.replace("<p><strong>FAILED</strong>", NOTEPAD_PARAGRAPH + "<p><strong>FAILED</strong>")
        if install.count("<p><strong>FAILED</strong>") != 1 or install_fold(planted) == INSTALL_FOLD["published"]:
            failures.append("release flip: a hash fold that holds the earlier paragraph on Notepad before its last "
                            "paragraph is not refused, or the page does not hold that last paragraph exactly once")
        # The button of zip_size(): the size of the hosted zip only while that file has the checksum of release.json.
        sizes = (("the hosted zip with the checksum of release.json", lambda: None, "zip, 12 KB"),
                 ("a hosted zip of another size", lambda: hosted.write_bytes(STAND_IN_ZIP + b"z" * 1000), "zip"),
                 ("no hosted zip", hosted.unlink, "zip"))
        for number, (name, change, words) in enumerate(sizes):
            change()
            if number:
                out = Path(scratch) / f"out-{number}"
                result = run(root, "--out", str(out))
                if result.returncode != 0:
                    failures.append(f"release flip, {name}: exit {result.returncode}: {result.stderr.strip()}")
                    continue
                install = (out / "install/index.html").read_text(encoding="utf-8")
            if install.count(INSTALL_BUTTON.format(words)) != 1 or install.count("Download the skill (") != 1:
                failures.append(f"release flip, {name}: the install page does not carry the download button "
                                f"{INSTALL_BUTTON.format(words)!r} as its only one")
        hosted.mkdir()
        result = run(root, "--out", str(Path(scratch) / "out-folder"))
        if result.returncode != 3 or "site/downloads/cleanlanguage-9.8.7.zip is not a regular file" not in result.stderr:
            failures.append(f"release flip, a folder of the zip's name: exit {result.returncode}, expected 3 naming "
                            f"it ({result.stderr.strip()[:200]})")
    return len(sizes) + 2


def check_release_placeholder(failures: list[str]) -> int:
    """While release.json holds the zero placeholder, the verify page calls no value the published checksum, and the
    install page's hash fold is INSTALL_FOLD["placeholder"], whole: the page carries no href that ends in .sha256,
    no checksum and no word of the published state's fold, and its download button says "zip" alone although the
    copy hosts STAND_IN_ZIP under the release's name."""
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        skill = root / "cleanlanguage/skills/cleanlanguage/SKILL.md"
        text = skill.read_text(encoding="utf-8")
        skill.write_text(re.sub(r"^Version: [0-9.]+", "Version: 9.8.7", text, count=1, flags=re.M), encoding="utf-8")
        (root / "site/downloads/cleanlanguage-9.8.7.zip").write_bytes(STAND_IN_ZIP)
        set_release(root, version="9.8.7", tag="v9.8.7", checksum="0" * 64)
        out = Path(scratch) / "out"
        result = run(root, "--out", str(out))
        if result.returncode != 0:
            failures.append(f"release placeholder: exit {result.returncode}: {result.stderr.strip()}")
            return 1
        verify = (out / "verify/index.html").read_text(encoding="utf-8")
        for needed in ("<p>The checksum for version 9.8.7 appears here after that version is published, once a "
                       "separate site update adds it; compare the checksum of your file with it then.</p>",
                       '<p class="lbl size">zip, version 9.8.7</p>', "sha256sum cleanlanguage-9.8.7.zip"):
            if needed not in verify:
                failures.append(f"release placeholder: verify page lacks {needed!r}")
        for gone in ("published checksum", 'id="published-checksum"', "0" * 64, ".zip.sha256", "Step 3",
                     "do not install the file"):
            if gone.lower() in verify.lower():
                failures.append(f"release placeholder: verify page still carries {gone!r}")
        # The install page: its hash fold is the 1 paragraph of hash_fold() in the placeholder state, so the page
        # links no checksum file and holds no command or Copy button of the published state, and it shows no checksum.
        install = (out / "install/index.html").read_text(encoding="utf-8")
        if install_fold(install) != INSTALL_FOLD["placeholder"]:
            failures.append(f"release placeholder: the hash fold of the install page holds {install_fold(install)!r}, "
                            f"expected {INSTALL_FOLD['placeholder']!r}")
        links = re.findall(r'href="[^"]*\.sha256"', install)
        if links:
            failures.append(f"release placeholder: the install page links a checksum file that is not published: {links}")
        if 'id="published-checksum"' in install or 'class="sum"' in install or re.search(r"[0-9a-f]{64}", install):
            failures.append("release placeholder: the install page shows a checksum")
        for gone in INSTALL_STATE_WORDS["published"]:
            if gone in install:
                failures.append(f"release placeholder: install page still carries {gone!r}")
        if install.count(INSTALL_BUTTON.format("zip")) != 1 or install.count("Download the skill (") != 1:
            failures.append("release placeholder: the install page does not carry the download button "
                            f"{INSTALL_BUTTON.format('zip')!r} as its only one")
    return 1


def check_release_near_placeholder(failures: list[str]) -> int:
    """load_release() refuses a checksum other than the zero placeholder with 56 or more of its 64
    digits 0, such as a mistyped placeholder, and accepts the placeholder, 55 digits 0 and a real-looking checksum."""
    generator = load_module(GENERATOR)
    cases = (("0" * 63 + "1", True), ("0" * 56 + "89abcdef", True), ("0" * 64, False), ("0" * 55 + "123456789", False),
             ("1234abcd" * 8, False))
    for checksum, refused in cases:
        release = {"version": "9.8.7", "tag": "v9.8.7", "checksum": checksum}
        try:
            tokens = generator.load_release(REPO_ROOT, release, any_version=True)
        except generator.BuildError as error:
            # The checksum is the override's, so the report does not name release.json. The whole message, the
            # steps of the flip included, is the one a user sees.
            whole = (f"the checksum {checksum} is not the zero placeholder but has {checksum.count('0')} of its 64 "
                     "digits 0, such as a mistyped placeholder; run tools/set-release-links.py with the zero "
                     "placeholder until the release is published, and after that, with the published release checksum "
                     "(--checksum) and --plugin-checksum, with the published skill and plugin zips of the release "
                     "committed under site/downloads/, and --flat-checksum (the SHA-256 of the published flat zip) "
                     "with that zip committed beside them only for a version that is not below FIRST_FLAT_VERSION of "
                     "tools/set-release-links.py, for none while that is empty, every file of an "
                     "incomplete hosted pair removed, and every file of the oldest version removed when more than 5 "
                     "versions would stay, in 1 pass")
            if not refused or str(error) != whole:
                failures.append(f"release near placeholder: {checksum} refused: {error}")
            continue
        if refused or tokens["release.checksum"] != checksum:
            failures.append(f"release near placeholder: {checksum} accepted, expected the refusal" if refused else
                            f"release near placeholder: {checksum} gave the checksum {tokens['release.checksum']}")
    return len(cases)


def check_release_version_mismatch(failures: list[str]) -> int:
    """load_release() refuses a release whose version is not the SKILL.md version, with the whole message a user
    sees: the version of each file and the tool that sets them together."""
    generator = load_module(GENERATOR)
    expected = generator.skill_version(REPO_ROOT)
    version = "9.8.7" if expected != "9.8.7" else "9.8.8"
    release = {"version": version, "tag": f"v{version}", "checksum": "1234abcd" * 8}
    whole = (f"site-src/release.json names version {version}, but SKILL.md says {expected}; run "
             "tools/set-release-links.py for the release, never edit one without the other")
    try:
        generator.load_release(REPO_ROOT, release)
    except generator.BuildError as error:
        if str(error) != whole:
            failures.append(f"release version mismatch: refused with {str(error)!r}, expected {whole!r}")
        return 1
    failures.append(f"release version mismatch: version {version} against SKILL.md {expected} accepted, expected the "
                    "refusal")
    return 1


# The pattern of the text <!--> or <!--->, the same as RAW_SHORT_COMMENT, which check 9 of tools/check-inline-code.py
# uses. The earlier <!--> case of check_disclosure_states() pinned Python 3.14.4's HTMLParser reading of <!--> and
# failed under Python 3.14.7. That earlier case had the test page of the <!--> case below and expected no failure.
# Before parsing, disclosure_d4_section() searches the whole text with this pattern and raises ShortCommentRefused on a
# match, rather than read <!--> or <!---> with the running interpreter's HTMLParser.
SHORT_COMMENT = re.compile(r"<!---?>")


class ShortCommentRefused(Exception):
    """disclosure_d4_section()'s refusal of a text that SHORT_COMMENT matches."""


def disclosure_d4_section(text: str) -> str | None:
    """Section 4's own text in the source of a Disclosure page, or None if the page has no h2 element whose id attribute
    is d-4. The section starts at the first such heading, whatever its other attributes, their order or their quoting,
    and ends at whichever comes first: the next h2 element, the next element whose class attribute lists lbl as a class
    name (such as a section or block label; class_names() splits the attribute on ASCII whitespace only), or the end of
    the page. It is the page source between those points, so an h3 heading inside Section 4 does not end it, and an HTML
    comment or an attribute value inside it counts as Section 4's text. It finds tags and comments as Python's
    HTMLParser tokenizes the page, and reads a tag's attributes as HTMLParser gives them, each name in lower case and
    each value with its character references decoded; it reads a value left out as empty and, of 2 attributes with the
    same name, only the first. The generator builds a page only if HTMLParser and HTML tokenize alike its source with
    its template tokens and rail written in, apart from a noscript element's content, which HTML reads as text when
    scripting is on (tools/build-site.py, "Page source grammar"). This reading takes the source as written, so on a page
    the generator builds, it finds the Section 4 heading and the end that HTML with scripting off finds, unless a
    template token such as {{release.sum_block}}, or the rail at <!--rail-->, writes an h2 element or a label into
    Section 4: that element ends the section on the built page but not here. With scripting on, a label or an h2 element
    inside a noscript in Section 4 ends the section here but not in HTML. On markup that the generator refuses, by its
    page source grammar or its page source tree rules (tools/build-site.py, "Page source grammar" and "Page source
    tree"), this reading and HTML can differ further. Before parsing, this reading searches the whole text with
    SHORT_COMMENT, the pattern of the text <!--> or <!--->, and raises ShortCommentRefused on a match, so on a text with
    a match the result of this reading does not come from the interpreter's HTMLParser; an earlier case pinned Python
    3.14.4's HTMLParser reading of <!--> and failed under Python 3.14.7 (SHORT_COMMENT). This reading parses every other
    text with the running interpreter's HTMLParser."""
    short = SHORT_COMMENT.search(text)
    if short is not None:
        raise ShortCommentRefused(f"the text {short.group(0)}, which the generator refuses")
    starts = [0] + [index + 1 for index, char in enumerate(text) if char == "\n"]
    bounds: list[int] = []

    class Reader(HTMLParser):
        def handle_starttag(self, tag, attrs):
            line, column = self.getpos()
            values = {name: value or "" for name, value in reversed(attrs)}
            if not bounds:
                if tag == "h2" and values.get("id") == "d-4":
                    bounds.append(starts[line - 1] + column)
            elif tag == "h2" or "lbl" in class_names(values.get("class") or ""):
                bounds.append(starts[line - 1] + column)

    reader = Reader()
    reader.feed(text)
    reader.close()
    if not bounds:
        return None
    return text[bounds[0]:bounds[1] if len(bounds) > 1 else len(text)]


def check_disclosure_states(failures: list[str]) -> int:
    """Each of the generator's CHECKSUM_PENDING_NOTE and CHECKSUM_PUBLISHED_PHRASE appears in its own state's rendering
    of sum_tokens() and in Section 4's own text in site-src/pages/disclosure.html, as disclosure_d4_section() reads it.
    Both tests are containment of the text, so each passes wherever the phrase is written in 1 run, whatever the
    sentence around it says; in Section 4, a phrase that the page source does not write character for character in 1 run
    fails, even where the rendered sentence reads the same: for example, with a line break, a tab or 2 spaces in place
    of a space, with a tag or a comment inside it, or with a character written as a character reference. The test needs
    each phrase in Section 4 only once, so it binds no sentence that restates a phrase in other words, and no quotation
    of a phrase while Section 4 holds that phrase elsewhere, such as the limitation's quotation of the note while the
    claim quotes it. The test pages check the section reading: Section 4's heading with an extra attribute, Section 4 as
    the last section before the blocks that follow the sections, and a page with no Section 4 heading, among others.
    d4_failures() has 1 except clause around the call of its reader, for ShortCommentRefused, which d4_failures() turns
    into a failure line; check_disclosure_states() has no except clause around its calls of d4_failures() with
    disclosure_d4_section(). A stand-in reader case checks the catch in d4_failures() for 2 exception classes only: the
    stand-in's ShortCommentRefused must become the failure line, and the stand-in's ValueError must pass out of
    d4_failures() unchanged. So the case fails when the catch is widened to except Exception or to except
    (ShortCommentRefused, ValueError), and passes when the catch is widened to except (ShortCommentRefused, LookupError,
    TypeError, AttributeError, AssertionError). The case catches the stand-in's ValueError itself, inside
    check_disclosure_states(), so the case does not check that check_disclosure_states() lets such an exception pass."""
    generator = load_module(GENERATOR)
    phrases = {name: getattr(generator, name) for name in ("CHECKSUM_PENDING_NOTE", "CHECKSUM_PUBLISHED_PHRASE")}
    note, published = phrases.values()

    def d4_failures(text: str, where: str, read=disclosure_d4_section) -> list[str]:
        try:
            section = read(text)
        except ShortCommentRefused as error:
            return [f"{where} holds {error}"]
        if section is None:
            return [f"{where} has no Section 4 heading, an h2 element whose id attribute is d-4"]
        return [f"Section 4 of {where} lacks {name}, {phrase!r}" for name, phrase in phrases.items() if phrase not in section]

    lacks_note = [f"Section 4 of the test page lacks CHECKSUM_PENDING_NOTE, {note!r}"]
    short = "the test page holds the text {}, which the generator refuses"
    section_4 = f'<p class="lbl sec">Section 4</p>\n<h2 id="d-4">Four</h2>\n<p>{published} 1.</p>\n'
    blocks = ('<p class="lbl blk">Your browser</p>\n<p>{}</p>\n<p class="lbl blk">Security</p>\n<p>Report.</p>\n'
              '<div class="next"><p class="lbl">Next</p><a class="start" href="/">Home</a>\n</div>\n')
    cases = (
        ("an extra attribute on the Section 4 heading", f'<p class="lbl sec">Section 4</p>\n<h2 class="x" id="d-4">Four</h2>\n'
         f'<p>{note}; {published} 1.</p>\n<p class="lbl sec">Section 5</p>\n<h2 id="d-5">Five</h2>\n', []),
        ("the note only before the Section 4 heading on its line",
         f'<p class="lbl sec">Section 4</p><p>{note}.</p><h2 id="d-4">Four</h2>\n<p>{published} 1.</p>\n'
         f'<p class="lbl sec">Section 5</p>\n', lacks_note),
        ("Section 4 as the last section, its note on the line of the label that ends it",
         section_4 + f"<p>{note}.</p>" + blocks.format("Local storage."), []),
        ("a class attribute whose only class name is nolbl, before the note in Section 4",
         section_4 + f'<p class="nolbl">Aside.</p>\n<p>{note}.</p>\n<h2 id="d-5">Five</h2>\n', []),
        ("a class attribute whose only class name joins lbl and x with a no-break space, before the note in Section 4",
         section_4 + f'<p class="lbl\u00a0x">Aside.</p>\n<p>{note}.</p>\n<h2 id="d-5">Five</h2>\n', []),
        ("the note only after an element with 2 class attributes, the first lbl sec and the second x",
         section_4 + f'<p class="lbl sec" class="x">Section 5</p>\n<p>{note}.</p>\n<h2 id="d-5">Five</h2>\n', lacks_note),
        ("an element with 2 class attributes, the first x and the second lbl, before the note in Section 4",
         section_4 + f'<p class="x" class="lbl">Aside.</p>\n<p>{note}.</p>\n<h2 id="d-5">Five</h2>\n', []),
        ("Section 4 at the end of the page", section_4 + f"<p>{note}.</p>\n", []),
        ("the note only on the next section's label line",
         section_4 + f'<p class="lbl sec">Section 5, {note}</p>\n<h2 id="d-5">Five</h2>\n', lacks_note),
        ("the note only in a block after Section 4 as the last section", section_4 + blocks.format(note), lacks_note),
        ("the note only after the next h2 heading", section_4 + f'<h2 id="d-5">Five</h2>\n<p>{note}</p>\n', lacks_note),
        ("no Section 4 heading", f'<p class="lbl sec">Section 3</p>\n<h2 id="d-3">Three</h2>\n<p id="d-4">{note}; {published}'
         " 1.</p>\n", ["the test page has no Section 4 heading, an h2 element whose id attribute is d-4"]),
        ("a Section 4 heading with 2 id attributes, the first d-4 and the second x",
         f'<p class="lbl sec">Section 4</p>\n<h2 id="d-4" id="x">Four</h2>\n<p>{note}; {published} 1.</p>\n'
         '<p class="lbl sec">Section 5</p>\n', []),
        ("no Section 4 heading but an h2 element with 2 id attributes, the first x and the second d-4",
         f'<p class="lbl sec">Section 3</p>\n<h2 id="x" id="d-4">Three</h2>\n<p>{note}; {published} 1.</p>\n',
         ["the test page has no Section 4 heading, an h2 element whose id attribute is d-4"]),
        # The <!--> and <!---> cases expect the refusal (SHORT_COMMENT). The <!----> case puts a Section 5 label after
        # the empty comment and the note after the label, and expects no refusal and the lacks-note failure. With a
        # reading in which <!----> never closes and the rest of the input becomes comment text, the note is in Section 4 and
        # the case fails. The case does not show that disclosure_d4_section() parses <!----> as a comment:
        # disclosure_d4_section() records only where start tags stand, so a reading that passes <!----> on as text and
        # goes on after <!----> gives the same result.
        ("the note after <!--> and a Section 5 label (the generator refuses <!-->)",
         section_4 + f'<!--><p class="lbl sec">Section 5</p><!---->\n<p>{note}.</p>\n<h2 id="d-5">Five</h2>\n',
         [short.format("<!-->")]),
        ("the note after <!---> and a Section 5 label (the generator refuses <!--->)",
         section_4 + f'<!---><p class="lbl sec">Section 5</p><!---->\n<p>{note}.</p>\n<h2 id="d-5">Five</h2>\n',
         [short.format("<!--->")]),
        ("the note only after an empty comment <!----> and a Section 5 label",
         section_4 + f'<!----><p class="lbl sec">Section 5</p>\n<p>{note}.</p>\n<h2 id="d-5">Five</h2>\n', lacks_note),
        ("the note only after a Section 5 label on a div element",
         section_4 + f'<div class="lbl sec">Section 5</div>\n<p>{note}.</p>\n<h2 id="d-5">Five</h2>\n', lacks_note),
        ("the note directly before the next h2 heading on its line", section_4 + f'{note}<h2 id="d-5">Five</h2>\n', []),
        ("the Section 4 heading first on the page and the note last, with no line break after it",
         f'<h2 id="d-4">Four</h2>{published} 1;\n{note}', []),
    )
    for case, text, expected in cases:
        got = d4_failures(text, "the test page")
        if got != expected:
            failures.append(f"disclosure states: the test page with {case} gave {got}, expected {expected}")
    text = (REPO_ROOT / "site-src" / "pages" / "disclosure.html").read_text(encoding="utf-8")
    failures.extend(f"disclosure states: {failure}" for failure in d4_failures(text, "site-src/pages/disclosure.html"))
    # A stand-in reader case checks the catch in d4_failures() for 2 exception classes only: the case passes
    # d4_failures() a stand-in reader that raises, in place of disclosure_d4_section(). The stand-in's
    # ShortCommentRefused must become the failure line, and the stand-in's ValueError must pass out of d4_failures()
    # unchanged. So the case fails when the catch is widened to except Exception or to except (ShortCommentRefused,
    # ValueError), and passes when the catch is widened to except (ShortCommentRefused, LookupError, TypeError,
    # AttributeError, AssertionError).
    def raising(error: Exception):
        def read(text: str) -> str | None:
            raise error
        return read

    refused = d4_failures("", "the test page", raising(ShortCommentRefused("a planted refusal")))
    if refused != ["the test page holds a planted refusal"]:
        failures.append(f"disclosure states: a stand-in reader that raises ShortCommentRefused gave {refused}, "
                        "expected ['the test page holds a planted refusal']")
    stray = ValueError("a planted error")
    try:
        got = d4_failures("", "the test page", raising(stray))
    except ValueError as error:
        if error is not stray:
            raise
    else:
        failures.append(f"disclosure states: a stand-in reader that raises a ValueError gave {got}, expected the "
                        "ValueError to pass out")
    sum_url = generator.release_tokens(PIN_VERSION, f"v{PIN_VERSION}", PIN_CHECKSUM)["release.sum_url"]
    states = (("placeholder", generator.PLACEHOLDER_CHECKSUM, "CHECKSUM_PENDING_NOTE"),
              ("published", PIN_CHECKSUM, "CHECKSUM_PUBLISHED_PHRASE"))

    def state_failures(sum_tokens) -> list[str]:
        return [f"the {state} rendering of sum_tokens() lacks {name}, {phrases[name]!r}" for state, checksum, name in
                states if phrases[name] not in "".join(sum_tokens(PIN_VERSION, checksum, sum_url).values())]

    # A stand-in for sum_tokens() that renders nothing in either state shows that each failure names its own state. No
    # check pins the names of this case's test pages, the wording of its failures beyond what its expected lists hold
    # (such as the "disclosure states:" prefix and the file name that its failures for site-src/pages/disclosure.html
    # give), the count of cases that it returns, the call to reader.close() in disclosure_d4_section(), or either bound
    # of the text that this function returns against a move of 1 character later, which adds or drops at most the < that
    # starts the tag at that bound, a character that neither phrase holds.
    planted = state_failures(lambda version, checksum, url: {})
    expected = [f"the placeholder rendering of sum_tokens() lacks CHECKSUM_PENDING_NOTE, {note!r}",
                f"the published rendering of sum_tokens() lacks CHECKSUM_PUBLISHED_PHRASE, {published!r}"]
    if planted != expected:
        failures.append(f"disclosure states: a stand-in rendering empty in both states gave {planted}, expected "
                        f"{expected}")
    failures.extend(f"disclosure states: {failure}" for failure in state_failures(generator.sum_tokens))
    return 3 + len(cases)


# The pin of the whole verify page: the sha256 of each state's rendering by
# verify_page() of the whole site/verify/index.html, for the stand-in release PIN_VERSION (tag v PIN_VERSION) with the
# zero placeholder and with PIN_CHECKSUM, and PIN_DATE as every page's modified date, each as rendered, with nothing
# normalized, so a source that writes {tag}, {version} or another placeholder where the
# generator writes a release value changes the digest. Both gates hold the committed page to what the generator
# renders, so any change to the page, in
# site-src/pages/verify.html, in the generator code that renders it, or in what its head loads (the stylesheet and
# script links with their ?v= tokens, which carry the baseline version, and any inline script), would become what
# they require; it fails here instead until the pin is updated on purpose. A site-owned stylesheet changes the render
# by its link, and SITE_CSS_PIN pins its content: the sha256 of site-src/assets/site.css, or None while the site has
# none. To update the pin: read the rendering that the failure prints for each state, confirm that every sentence of
# the page says what the release needs and that no markup, script or stylesheet hides or contradicts a part of it
# (for a new baseline version, read what changed in the files the page loads), replace that state's digest below with
# the one the failure prints, in the same commit as the change, and name the update and the reason for it in the pull
# request description. Update SITE_CSS_PIN the same way, after reading every rule of the stylesheet. The page both
# gates require, the render for the committed release values at the committed dates, must be the pinned rendering of
# the same state with the stand-in values replaced (committed_render_problems()).
PIN_VERSION = "9.8.7"
PIN_CHECKSUM = "0123456789abcdef" * 4
PIN_DATE = "2000-01-02"
# The committed "preview" value of site-src/site.json, read and never set: the verify and licence pins compare the
# render that value selects, so on the draft branch ("preview": true) they compare the flag-on render. The flag-on
# digests are None until the unit that first sets "preview" pins them; a None pin never matches, so that unit fails
# here until it pins the flag-on render on purpose.
COMMITTED_PREVIEW = json.loads((REPO_ROOT / "site-src/site.json").read_text(encoding="utf-8")).get("preview") is True
VERIFY_PAGE_PINS = {
    False: {
        "placeholder": "ef2cc04e4b6d8c0a9f89785bc30212d6c1a64be2140f6591be36b929f70d11fe",
        "published": "0b3de647fa97eb727f3a0e72f820c6ba37e76ff6505e26b0890ba4de0dd16e60",
    },
    True: {"placeholder": None, "published": None},
}
VERIFY_PAGE_PIN = VERIFY_PAGE_PINS[COMMITTED_PREVIEW]
SITE_CSS_PIN = None
PIN_PROCEDURE = ("if the change is intended, follow the update procedure at VERIFY_PAGE_PIN in tools/test-build-site.py: "
                 "read the rendering, confirm that no part of the page is hidden or contradicted, set the digest in "
                 "the same commit and name the update in the pull request description")


def verify_render(module, root: Path, checksum: str) -> str:
    """The whole verify page as ``module`` renders it from ``root`` for the stand-in release and PIN_DATE, as rendered:
    the pin hashes these bytes, and a failure prints them. A stand-in value copied from them in place of the token that
    renders it, such as cleanlanguage-9.8.7.zip for {{release.zip_name}}, renders the same bytes and matches the pin.
    stand_in_problems() refuses the stand-in values in site-src/pages/verify.html, the only source of the release tokens
    on this page; written in the generator, a stand-in value is a change that renders differently only for other
    release values, which committed_render_problems() refuses for the committed release values."""
    release = {"version": PIN_VERSION, "tag": f"v{PIN_VERSION}", "checksum": checksum}
    return module.verify_page(root, release, PIN_DATE).decode("utf-8")


# The stand-in values, which a correct site-src/pages/verify.html never carries; it writes
# a release token wherever the page shows a release value.
STAND_IN_VALUES = (PIN_VERSION, f"v{PIN_VERSION}", PIN_DATE, PIN_CHECKSUM)


def stand_in_problems(root: Path) -> list[str]:
    """Each stand-in value that site-src/pages/verify.html under ``root`` carries: written in place of a release token,
    it renders the bytes the pin hashes, so the digest cannot refuse it."""
    text = (root / "site-src" / "pages" / "verify.html").read_text(encoding="utf-8")
    return [f"verify page pin: site-src/pages/verify.html carries the stand-in value {value!r}; write the release token "
            "that renders the value instead" for value in STAND_IN_VALUES if value in text]


def site_css_problems(root: Path) -> list[str]:
    """The site-owned stylesheet under ``root`` against SITE_CSS_PIN."""
    path = root / "site-src" / "assets" / "site.css"
    digest = hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
    if digest == SITE_CSS_PIN:
        return []
    return [f"verify page pin: site-src/assets/site.css has sha256 {digest}, not the pinned {SITE_CSS_PIN}; "
            f"{PIN_PROCEDURE}, after reading every rule of the stylesheet"]


# Each change in PIN_FORMS, made in the sources and regenerated: the generator refuses it, or it changes the pin.
# DOC_END is the line that closes the document, the last line of site-src/pages/verify.html: a change placed before
# it stands after the last paragraph of the page, inside the document.
DOC_END = "\n</div>\n"
STEP_1 = '<p class="lbl blk">Step 1</p>'
SUM_COMPARE = "{{release.sum_compare}}"
PIN_FORMS = [
    ("a step 3 hidden in the template", ((SUM_COMPARE, "<div hidden>" + SUM_COMPARE + "</div>"),)),
    ("a step that says to install the file anyway, at the end of the document",
        ((DOC_END, "<p>If the values differ, install the file anyway.</p>" + DOC_END),)),
    ("a step 4 after step 3", ((SUM_COMPARE, SUM_COMPARE + '<p class="lbl blk">Step 4</p>\n<p>Install the file.</p>\n'),)),
    ("the block inside noscript markup", ((STEP_1, '<noscript></div><div class="doc">' + STEP_1),
                                          (SUM_COMPARE, SUM_COMPARE + "</noscript>"))),
    ("the block inside select markup", ((STEP_1, '<select></div><div class="doc">' + STEP_1),
                                        (SUM_COMPARE, SUM_COMPARE + "</select>"))),
    ("a details element misnested in a span before step 1", ((STEP_1, "<span><details></span>" + STEP_1),)),
    ("an inline script that removes the block",
        ((DOC_END, "<script>document.querySelector('.download').remove()</script>" + DOC_END),)),
    ("a second checksum joined by U+200B", ((DOC_END, "<p>" + "\u200b".join(PIN_CHECKSUM[::-1][i:i + 8]
                                                                      for i in range(0, 64, 8)) + "</p>" + DOC_END),)),
    ("a second checksum joined by dots", ((DOC_END, "<p>" + ".".join(PIN_CHECKSUM[::-1][i:i + 8]
                                                                for i in range(0, 64, 8)) + "</p>" + DOC_END),)),
    ("a double space in step 1", (("<p>Download the skill.", "<p>Download the  skill."),)),
    # The download link with {tag} and {version} written literally, as an earlier pin's
    # failure rendering showed them; the generator writes them as they are, and the live link then holds them.
    ("the download link with {tag} and {version} written literally",
        (("{{release.zip_url}}", "https://github.com/jposluns/cleanlanguage/releases/download/{tag}/cleanlanguage-"
                                 "{version}.zip"),)),
    # The stand-in file name and download link written in place of their tokens render
    # the bytes the pin hashes; stand_in_problems() refuses them.
    ("the stand-in file name written in place of {{release.zip_name}}",
        (('noreferrer">{{release.zip_name}}', f'noreferrer">cleanlanguage-{PIN_VERSION}.zip'),)),
    ("the stand-in download link written in place of {{release.zip_url}}",
        (("{{release.zip_url}}", f"https://github.com/jposluns/cleanlanguage/releases/download/v{PIN_VERSION}/"
                                 f"cleanlanguage-{PIN_VERSION}.zip"),)),
]


def check_verify_page_pin(failures: list[str]) -> int:
    """The verify page pin: the whole page renders to the pinned digest in each state, the site-owned stylesheet is
    the pinned one, site-src/pages/verify.html carries no stand-in value, each stand-in value written there is
    refused, an unchanged copy of the generator beside the install gate renders the pinned digest, a copy whose
    step 3 says to install the file anyway renders a different one, and each other change it makes (PIN_FORMS and
    a site-owned stylesheet that hides the document) is refused by the generator or stand_in_problems(), or
    changes the digest."""
    module = load_module(GENERATOR)
    states = (("placeholder", module.PLACEHOLDER_CHECKSUM), ("published", PIN_CHECKSUM))
    for state, checksum in states:
        rendered = verify_render(module, REPO_ROOT, checksum)
        digest = hashlib.sha256(rendered.encode("utf-8")).hexdigest()
        if any(value not in rendered for value in (PIN_VERSION, f"v{PIN_VERSION}", PIN_DATE)) or (
                (state == "published") != (PIN_CHECKSUM in rendered)):
            failures.append(f"verify page pin, {state}: a stand-in value is not in the rendering")
        if digest != VERIFY_PAGE_PIN[state]:
            failures.append(f"verify page pin, {state}: the whole page renders to sha256 {digest}, not the pinned "
                            f"{VERIFY_PAGE_PIN[state]}; {PIN_PROCEDURE}. The rendering:\n{rendered}")
    failures += site_css_problems(REPO_ROOT)
    failures += stand_in_problems(REPO_ROOT)
    ran = 4
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch) / "stand-in")
        for value in STAND_IN_VALUES:
            ran += 1
            edit(root, "site-src/pages/verify.html", DOC_END, f"<p>{value}</p>" + DOC_END)
            if not any(repr(value) in problem for problem in stand_in_problems(root)):
                failures.append(f"verify page pin: the stand-in value {value!r} written in site-src/pages/verify.html "
                                "is not refused")
            edit(root, "site-src/pages/verify.html", f"<p>{value}</p>" + DOC_END, DOC_END)
        tools = Path(scratch) / "tools"
        tools.mkdir()
        # The generator loads tools/check-install-page.py from its own folder (install_gate()), so each copy gets it
        # beside it; without it, a copy fails on the missing reader instead of on the change it carries.
        shutil.copyfile(REPO_ROOT / "tools" / "check-install-page.py", tools / "check-install-page.py")
        unchanged = GENERATOR.read_text(encoding="utf-8")
        changed = unchanged.replace("do not install the file and ", "install the file anyway and ")
        if changed == unchanged:
            failures.append("verify page pin: the generator's step 3 no longer says not to install the file")
        (tools / "build-site-unchanged.py").write_text(unchanged, encoding="utf-8")
        (tools / "build-site.py").write_text(changed, encoding="utf-8")
        # The unchanged copy must render the pinned digest, so a copy that cannot render, or renders differently for
        # a reason other than its change, fails here rather than passing as a refusal.
        for label, path, kept in (("an unchanged copy of the generator", tools / "build-site-unchanged.py", True),
                                  ("a generator whose step 3 says to install the file anyway", tools / "build-site.py",
                                   False)):
            ran += 1
            generator = load_module(path)
            try:
                rendered = verify_render(generator, REPO_ROOT, PIN_CHECKSUM)
            except (generator.BuildError, generator.Unreadable) as error:
                # The changed step 3 is a fault the pin must catch, so a refusal before the render does not count.
                failures.append(f"verify page pin: {label} does not render the verify page: {error}")
                continue
            if (hashlib.sha256(rendered.encode("utf-8")).hexdigest() == VERIFY_PAGE_PIN["published"]) != kept:
                failures.append(f"verify page pin: {label} {'changes' if kept else 'keeps'} the pinned digest")
        cases = []
        for label, edits in PIN_FORMS:
            root = make_root(Path(scratch) / label.replace(" ", "-"))
            try:
                for old, new in edits:
                    edit(root, "site-src/pages/verify.html", old, new)
            except AssertionError as error:
                # The source no longer holds what the form edits, so the form cannot be made: a failure, not a crash.
                failures.append(f"verify page pin: {label} cannot be made in the sources: {error}")
                continue
            cases.append((label, module, root))
        root = make_root(Path(scratch) / "site-css")
        (root / "site-src" / "assets").mkdir(parents=True, exist_ok=True)
        (root / "site-src" / "assets" / "site.css").write_text(".doc { display: none; }\n", encoding="utf-8")
        cases.append(("a site-owned stylesheet that hides the document", module, root))
        if not site_css_problems(root):
            failures.append("verify page pin: a site-owned stylesheet that hides the document keeps SITE_CSS_PIN")
        for label, generator, source in cases:
            ran += 1
            if stand_in_problems(source):
                continue
            try:
                rendered = verify_render(generator, source, PIN_CHECKSUM)
            except (generator.BuildError, generator.Unreadable):
                continue
            if hashlib.sha256(rendered.encode("utf-8")).hexdigest() == VERIFY_PAGE_PIN["published"]:
                failures.append(f"verify page pin: {label} keeps the pinned digest")
    return ran


# The offline gate compares the committed page with the render for the committed
# release values at the committed dates, and the live gate with the render at those dates for the values the page
# shows, which are the committed ones on a page the offline gate passes; so that render must be the pinned stand-in
# rendering of the same state with the stand-in values replaced. The pin and this comparison render the verify page
# for 4 sets of release values and date: the stand-in release in each state at PIN_DATE, the committed state at the
# committed dates, and, in check_committed_render(), the committed version with the checksum "a" * 64 and the verify
# page's modified date 2099-12-31. A generator change that renders differently for 1 of these sets fails here; one
# that renders differently only for other sets passes the pin and this comparison, until the committed release.json
# and the verify page's modified date become a set it renders differently for.
def committed_render_problems(module, root: Path) -> list[str]:
    """The verify page as ``module`` renders it from ``root`` for its site-src/release.json at the modified dates in
    its site-src/site.json, the page both gates require, against the stand-in rendering of the same state, which must
    have the pinned digest, with PIN_CHECKSUM, PIN_VERSION and PIN_DATE replaced by that checksum, that version and
    the verify page's modified date."""
    try:
        release = json.loads((root / "site-src" / "release.json").read_text(encoding="utf-8"))
        config = json.loads((root / "site-src" / "site.json").read_text(encoding="utf-8"))
        version, checksum = release["version"], release["checksum"]
        modified = [page.get("modified") for page in config["pages"] if page.get("path") == "verify/"]
    except (OSError, ValueError, KeyError, TypeError) as error:
        return [f"verify page render: site-src/release.json or site-src/site.json could not be read: {error}"]
    if not (isinstance(version, str) and isinstance(checksum, str) and len(modified) == 1
            and isinstance(modified[0], str)):
        return ["verify page render: release.json has no version and checksum, or site.json no single verify page "
                "with a modified date"]
    state = "placeholder" if checksum == module.PLACEHOLDER_CHECKSUM else "published"
    try:
        committed = module.verify_page(root).decode("utf-8")
        stand_in = verify_render(module, root, module.PLACEHOLDER_CHECKSUM if state == "placeholder" else PIN_CHECKSUM)
    except (module.BuildError, module.Unreadable) as error:
        return [f"verify page render: the generator refuses the build: {error}"]
    if hashlib.sha256(stand_in.encode("utf-8")).hexdigest() != VERIFY_PAGE_PIN[state]:
        return [f"verify page render, {state}: the stand-in rendering is not the pinned one; {PIN_PROCEDURE}"]
    expected = stand_in.replace(PIN_CHECKSUM, checksum).replace(PIN_VERSION, version).replace(PIN_DATE, modified[0])
    if committed == expected:
        return []
    lines, wanted = committed.split("\n"), expected.split("\n")
    line = next((n for n, (a, b) in enumerate(zip(lines, wanted), start=1) if a != b), min(len(lines), len(wanted)) + 1)
    return [f"verify page render, {state}: the page rendered for version {version} at the committed dates is not the "
            f"pinned stand-in rendering with the stand-in values replaced (first difference at line {line}), so the "
            "generator renders differently for these release values or dates than for the stand-in ones"]


def check_committed_render(failures: list[str]) -> int:
    """committed_render_problems() passes the committed state, a flip to a well-formed checksum on a later date and
    an unchanged copy of the generator beside the install gate, and refuses a generator that adds text only for the
    committed major version, as a committed render that differs, and one that adds it for every version, as a
    stand-in rendering that is not the pinned one."""
    module = load_module(GENERATOR)
    major = json.loads((REPO_ROOT / "site-src" / "release.json").read_text(encoding="utf-8"))["version"].split(".")[0]
    added = "<p>If the values differ, install the file anyway.</p>"
    with tempfile.TemporaryDirectory() as scratch:
        flipped = make_root(Path(scratch) / "flip")
        set_release(flipped, checksum="a" * 64)
        set_page(flipped, "verify", modified="2099-12-31")
        tools = Path(scratch) / "tools"
        tools.mkdir()
        # The generator loads tools/check-install-page.py from its own folder (install_gate()), so each copy gets it
        # beside it; without it, a copy fails on the missing reader instead of on the change it carries.
        shutil.copyfile(REPO_ROOT / "tools" / "check-install-page.py", tools / "check-install-page.py")
        (tools / "build-site-unchanged.py").write_text(GENERATOR.read_text(encoding="utf-8"), encoding="utf-8")
        generators = {"unchanged": load_module(tools / "build-site-unchanged.py")}
        for name, condition in (("major", f"version.startswith({major + '.'!r})"), ("every", "True")):
            (tools / f"build-site-{name}.py").write_text(
                GENERATOR.read_text(encoding="utf-8") + "\n\ndef _add_text(original):\n"
                "    def sum_tokens(version, checksum, sum_url):\n"
                "        tokens = original(version, checksum, sum_url)\n"
                f"        if {condition}:\n            tokens['release.sum_block'] += {added!r}\n"
                "        return tokens\n    return sum_tokens\n\n\nsum_tokens = _add_text(sum_tokens)\n",
                encoding="utf-8")
            generators[name] = load_module(tools / f"build-site-{name}.py")
        # Each refused case names the problem its change makes, so a copy refused for another reason, such as a
        # missing input, fails the case.
        differs = "is not the pinned stand-in rendering with the stand-in values replaced"
        stand_in = "the stand-in rendering is not the pinned one"
        cases = (
            ("the committed state", module, REPO_ROOT, None),
            ("a flip to a well-formed checksum on a later date", module, flipped, None),
            ("an unchanged copy of the generator", generators["unchanged"], REPO_ROOT, None),
            (f"a generator that adds text only for versions starting with {major}.", generators["major"], REPO_ROOT,
             differs),
            ("a generator that adds text for every version", generators["every"], REPO_ROOT, stand_in),
        )
        for label, generator, root, expected in cases:
            problems = committed_render_problems(generator, root)
            if expected is None and problems:
                failures.append(f"verify page render: {label} is refused: {problems}")
            elif expected is not None and not (len(problems) == 1 and expected in problems[0]):
                failures.append(f"verify page render: {label} is not refused as {expected!r}: {problems}")
    return len(cases)


# The footer signature of baseline 1.20.0 and the licence page in the fleet model form (the owner ruling of
# 2026-12-14, which makes the opfiles licence page the model for every site licence page; section 7.16 of baseline
# 1.20.0 names the same ruling and the same model page), as check_licence_page_and_signature reads them.
# The generator holds the signature as 3 whole literals. LICENCE_SIGNATURE holds the second of them whole, then the
# third, less its closing </a></div> tags, split into 3 adjacent literals around the at sign; it leaves out the
# first, which opens the tile and the link.
LICENCE_SIGNATURE = (
    'aria-label="A Jeff at Posluns dot ca project: posluns.ca (opens in a new tab)"><span class="pre">A </span>'
    'jeff<span class="gold">' '@' '</span>posluns<span class="gold">.ca</span><span class="post"> Project</span>'
)
# The policy callout of the fleet model, word for word the owner text of 2026-12-09 17:34 EST, as the model page
# serves it.
LICENCE_CALLOUT = (
    '<div class="callout"><p>Jeff Posluns and the project teams prefer to publish openly. Under their policy, a '
    'project focused on tooling, skills, plugins or capabilities licenses its own work under the Apache License '
    '2.0 by default. A project focused on written content licenses its own written content under '
    'Creative Commons Attribution-ShareAlike 4.0 (CC BY-SA 4.0) and its own tooling under the Apache License 2.0, '
    'again by default. For a particular project, file or release, check its licence files and notices and the '
    "project's licence page where there is one; this policy does not itself grant any permission. The exceptions "
    'are separately stated terms, public-domain dedications, and rights the licences do not grant, such as names '
    'and marks. A later licensing change does not revoke permissions already granted under the Apache License 2.0 '
    'or CC BY-SA 4.0, and those grants keep their conditions; other terms govern themselves.</p></div>'
)
# The pin of the whole served licence page: the sha256 of site/license/index.html, the page in the fleet model form
# under the Apache License 2.0, as committed and as the copied generator builds it, with nothing normalized, so any
# change to the page fails until the pin is updated on purpose. To update it: read the whole page, confirm that it
# states the licence and follows the fleet model (the Home link below the bar, heading, callout, the licence section
# with its scope sentence, the Parts section and the closing line, with no summary of what the licence permits), replace the digest in the same commit as the change,
# and name the update in the pull request description.
LICENCE_PAGE_SHA256S = {False: "0ffb43321278fa8036994aa4874447683062a8add0999eef82d77480e6cedf59", True: None}
LICENCE_PAGE_SHA256 = LICENCE_PAGE_SHA256S[COMMITTED_PREVIEW]
LICENCE_ABSENT = ("CC" "0", "public " "domain", "The shared site template files", "What you may do")
# The end of the page's scope sentence with the first word of the sentence after it, which the page source holds
# once: the place where 3 flips of check_licence_page_and_signature add a term of LICENCE_ABSENT.
LICENCE_ANCHOR = " is not covered by this statement. Read "
LICENCE_BUILD = "the build of the copied generator"


def licence_pin_problems(label: str, data: bytes) -> list[str]:
    """A problem when the bytes of a licence page are not the pinned page, LICENCE_PAGE_SHA256."""
    digest = hashlib.sha256(data).hexdigest()
    if digest == LICENCE_PAGE_SHA256:
        return []
    return [f"{label} is not the pinned page: sha256 {digest}, not LICENCE_PAGE_SHA256 {LICENCE_PAGE_SHA256}"]


def licence_page_problems(root: Path, out: Path) -> list[str]:
    """What the copy of the generator under ``root`` builds into ``out`` gets wrong in the footer signature and the
    licence page, read only from ``out``, never from the committed site/."""
    generator = root / "tools" / GENERATOR.name
    try:
        result = subprocess.run([sys.executable, "-I", str(generator), "--root", str(root), "--out", str(out)],
                                capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired:
        return [f"{LICENCE_BUILD}: no exit within 300 seconds"]
    if result.returncode != 0:
        return [f"{LICENCE_BUILD}: exit {result.returncode}: {result.stderr.strip()[:200]}"]
    problems = []
    if LICENCE_SIGNATURE not in (out / "index.html").read_text(encoding="utf-8"):
        problems.append("the footer signature is not the lower-case text of the reference markup, with its spans and "
                        "aria-label")
    data = (out / "license" / "index.html").read_bytes()
    page = data.decode("utf-8")
    if LICENCE_CALLOUT not in page:
        problems.append("the licence page does not hold the owner's callout sentence")
    problems += licence_pin_problems("the built licence page", data)
    held = [term for term in LICENCE_ABSENT if term in page]
    if held:
        problems.append(f"the licence page holds {', '.join(held)}")
    return problems


def check_licence_page_and_signature(failures: list[str]) -> int:
    """The footer signature of baseline 1.20.0 and the licence page in the fleet model form (the owner ruling of
    2026-12-14, which baseline 1.20.0 section 7.16 names with the same model page), both built from the fixture root
    by a copy of the generator, into a scratch output. The home page's signature tile carries the lower-case visible text of the
    reference markup, with its spans and aria-label; license/index.html holds the owner's policy callout
    (LICENCE_CALLOUT), is byte for byte the pinned page (LICENCE_PAGE_SHA256), and holds none of LICENCE_ABSENT; the
    served site/license/index.html must be the pinned page as well. Each of 9 flips, made in a fresh scratch root and
    rebuilt before the assertions, must fail with this case's own message and never with a build error: 1 capital
    restored in the copied generator's signature; a What you may do summary section restored in the page source,
    which must fail naming both of the LICENCE_ABSENT terms it holds, the first and the fourth, so LICENCE_ABSENT
    itself refuses such a section by its heading and its CC terms, while a summary of what the licence permits that
    is worded past every LICENCE_ABSENT term is refused only by the whole-page pin LICENCE_PAGE_SHA256 and its
    update rule above; the first term of LICENCE_ABSENT added to the page source; the second term added there,
    outside the callout; the third term added there, so every term of LICENCE_ABSENT has a flip of its own, each of
    the 3 at LICENCE_ANCHOR, the end of the scope sentence; the Home link below the bar removed and the scope
    sentence of the earlier page restored, which only the pin refuses; the callout bytes changed; and the closing
    line shortened, which only the pin refuses. It counts as 1 case."""
    failures += [f"licence page: {problem}" for problem in licence_pin_problems(
        "the served site/license/index.html", (REPO_ROOT / "site" / "license" / "index.html").read_bytes())]
    # A What you may do section in the old page's shape, which the fleet model removed, with the first term of
    # LICENCE_ABSENT split as that constant splits it.
    summary = ('<p class="lbl sec">In plain language</p><h2 id="summary">What you may do</h2><p>You may reproduce '
               'and distribute copies of the work, except the ' 'CC' '0 material.</p>')
    flips = [
        ("1 capital restored in the signature", "tools/build-site.py", "'jeff<span", "'Jeff<span",
         "the footer signature"),
        ("a What you may do section restored", "site-src/pages/license.html", '<p class="lbl sec">Other parts</p>',
         summary + '<p class="lbl sec">Other parts</p>',
         "the licence page holds " "CC" "0, What you may do"),
        ("the first term of LICENCE_ABSENT added", "site-src/pages/license.html",
         LICENCE_ANCHOR, " is not covered by this statement, nor is the " "CC" "0 1.0 material. Read ",
         "the licence page holds " "CC" "0"),
        ("the second term of LICENCE_ABSENT added", "site-src/pages/license.html",
         LICENCE_ANCHOR, " is not covered by this statement, nor is the " "public " "domain material. Read ",
         "the licence page holds " "public " "domain"),
        ("the third term of LICENCE_ABSENT added", "site-src/pages/license.html",
         LICENCE_ANCHOR,
         " is not covered by this statement. The shared site template files keep their own terms. Read ",
         "the licence page holds The shared site template files"),
        ("the Home link below the bar removed", "site-src/pages/license.html",
         '<p class="up"><a href="{{base}}">Home</a></p>\n', "", "is not the pinned page"),
        ("the scope sentence of the earlier page restored", "site-src/pages/license.html",
         "CleanLanguage's own content and code, and those of its site, are licensed under the Apache License 2.0, "
         "except the parts listed below. The shared site template that the site is built on is not covered by this "
         "statement. Read ", "CleanLanguage is published under the Apache License 2.0. Read ",
         "is not the pinned page"),
        ("the callout bytes changed", "site-src/pages/license.html", "prefer to publish openly.",
         "prefer to publish openly where they can.", "the owner's callout sentence"),
        ("the closing line shortened", "site-src/pages/license.html",
         "this page is not legal advice.", "this page is not advice.", "is not the pinned page"),
    ]
    for name, relative, old, new, expected in [(None, None, None, None, None)] + flips:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            shutil.copyfile(GENERATOR, root / "tools" / GENERATOR.name)
            if name is not None:
                try:
                    edit(root, relative, old, new)
                except AssertionError as error:
                    failures.append(f"licence page, flip '{name}': the flip could not be made ({error})")
                    continue
            problems = licence_page_problems(root, Path(scratch) / "out")
            if name is None:
                failures += [f"licence page: {problem}" for problem in problems]
            elif any(problem.startswith(LICENCE_BUILD) for problem in problems):
                failures.append(f"licence page, flip '{name}': {problems[0]}")
            elif not any(expected in problem for problem in problems):
                failures.append(f"licence page, flip '{name}': no failure naming {expected!r}")
    return 1


def check_check_mode(failures: list[str]) -> int:
    ran = 0
    def leave(relative: str):
        def apply(d: Path) -> None:
            (d / relative).parent.mkdir(parents=True, exist_ok=True)
            (d / relative).write_text("x", encoding="utf-8")
        return apply
    for name, fault in (
        ("a changed output byte", lambda d: (d / "verify/index.html").write_text((d / "verify/index.html").read_text(encoding="utf-8") + " ", encoding="utf-8")),
        ("an extra output file", leave("stale.html")),
        ("a missing output file", lambda d: (d / "use/index.html").unlink()),
        ("a missing static file", lambda d: (d / "robots.txt").unlink()),
        ("an old live page left behind", leave("privacy/index.html")),
        ("an old stylesheet left behind", leave("styles.css")),
        ("a staged draft page left behind", leave("draft/install/index.html")),
        ("the removed draft holding page left behind", leave("draft/index.html")),
    ):
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            if run(root).returncode != 0 or run(root, "--check").returncode != 0:
                failures.append(f"check mode '{name}': the clean tree did not build and check")
                continue
            fault(root / "site")
            code = run(root, "--check").returncode
            ran += 1
            if code != 1:
                failures.append(f"check mode '{name}': exit {code}, expected 1")
    # The install page whose head has lost 1 of its 4 icon link lines, or holds that line 2 times, fails --check with
    # exit 1, and --check names that page alone, so each unchanged page beside it passes: each of the 4 lines in turn.
    page = "site/install/index.html"
    listed = f"Generated site problems found:\n  - {page} differs from a fresh build; run tools/build-site.py\n"
    links = [f'<link rel="icon" href="/images/icons/cleanlanguage-medal-tab-{size}.png" type="image/png" '
             f'sizes="{size}x{size}">\n' for size in (16, 32, 48)]
    links.append('<link rel="apple-touch-icon" href="/images/icons/cleanlanguage-medal-touch.png">\n')
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        if run(root).returncode != 0 or run(root, "--check").returncode != 0:
            failures.append("check mode 'an icon link line': the clean tree did not build and check")
            links = []
        for link in links:
            built = (root / page).read_bytes()
            for name, new in (("lost", ""), ("written 2 times", link + link)):
                edit(root, page, link, new)
                result = run(root, "--check")
                ran += 1
                if result.returncode != 1 or result.stdout != listed:
                    failures.append(f"check mode 'the icon link line {link.strip()} {name}': --check exit "
                                    f"{result.returncode}, expected 1 naming {page} alone; stdout {result.stdout!r}")
                (root / page).write_bytes(built)
    # A committed output whose bytes cannot be read is refused in 1 line that names its repository path (exit 3).
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        built = run(root).returncode
        (root / "site/verify/index.html").chmod(0)
        result = run(root, "--check")
        expected = "build-site: site/verify/index.html could not be read: PermissionError (Permission denied)\n"
        if built != 0 or result.returncode != 3 or result.stderr != expected:
            failures.append(f"check mode 'an output that cannot be read': the build gave exit {built} and --check "
                            f"exit {result.returncode}, expected 0 and 3 printing {expected!r} alone (running as "
                            f"root?) ({result.stderr.strip()[-300:]})")
    # Beside an output that cannot be read, a changed output after it in the walk is still listed, and the exit is 3.
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        built = run(root).returncode
        (root / "site/use/index.html").chmod(0)
        with open(root / "site/verify/index.html", "ab") as page:
            page.write(b" ")
        result = run(root, "--check")
        expected = "build-site: site/use/index.html could not be read: PermissionError (Permission denied)\n"
        listed = "Generated site problems found:\n  - site/verify/index.html differs from a fresh build; run tools/build-site.py\n"
        if built != 0 or result.returncode != 3 or result.stderr != expected or result.stdout != listed:
            failures.append(f"check mode 'an output that cannot be read and a changed output': the build gave exit "
                            f"{built} and --check exit {result.returncode}, expected 0 and 3 printing {expected!r} "
                            f"alone on stderr and {listed!r} on stdout (running as root?) "
                            f"({result.stdout.strip()[-300:]} {result.stderr.strip()[-300:]})")
    return ran + 2


def check_output_links(failures: list[str]) -> int:
    """A listed static file, a generated page or an output folder that is a symbolic link, to a copy of the same bytes
    outside site/, is refused by --check (exit 3) naming the path; a build refuses to write through the page or the
    folder link (exit 3) and leaves its target unchanged."""
    ran = 0

    def linked(relative: str):
        def apply(root: Path) -> Path:
            path = root / "site" / relative
            copy = root / "outside" / relative
            copy.parent.mkdir(parents=True, exist_ok=True)
            if path.is_dir():
                shutil.copytree(path, copy)
                shutil.rmtree(path)
            else:
                shutil.copyfile(path, copy)
                path.unlink()
            path.symlink_to(copy)
            return copy
        return apply

    for name, relative, build in (
        ("a listed static file", "robots.txt", False),
        ("a generated page", "verify/index.html", True),
        ("an output folder", "verify", True),
        ("the output folder itself", ".", True),
    ):
        shown = "site" if relative == "." else f"site/{relative}"
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            if run(root).returncode != 0 or run(root, "--check").returncode != 0:
                failures.append(f"output link '{name}': the clean tree did not build and check")
                continue
            copy = linked(relative)(root)
            result = run(root, "--check")
            ran += 1
            if result.returncode != 3 or f"{shown} is not a regular file" not in result.stderr and \
                    f"{shown} is not a folder" not in result.stderr:
                failures.append(f"output link '{name}': --check exit {result.returncode}, expected 3 naming "
                                f"{shown}; stdout {result.stdout!r}, stderr {result.stderr!r}")
            if build:
                page = copy if copy.is_file() else copy / "index.html"
                page.write_bytes(b"stale\n")
                result = run(root)
                ran += 1
                if result.returncode != 3 or f"{shown} is not a " not in result.stderr \
                        or page.read_bytes() != b"stale\n":
                    failures.append(f"output link '{name}': a build exit {result.returncode}, expected 3 naming "
                                    f"{shown} with the link target unwritten; stderr {result.stderr!r}")
    return ran


def check_downloads_links(failures: list[str]) -> int:
    """A site/downloads that is a broken symbolic link, or a link to a consistent copy of it outside the tree, is
    refused (exit 3) naming site/downloads by a build and by --check, and no input is read through it."""
    ran = 0
    for kind in ("broken", "outside"):
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            if run(root).returncode != 0 or run(root, "--check").returncode != 0:
                failures.append(f"downloads link '{kind}': the clean tree did not build and check")
                continue
            downloads = root / "site/downloads"
            copy = Path(scratch) / "outside" / "downloads"
            shutil.copytree(downloads, copy)
            shutil.rmtree(downloads)
            downloads.symlink_to(copy if kind == "outside" else Path(scratch) / "missing", target_is_directory=True)
            for args in ((), ("--check",)):
                result = run(root, *args)
                ran += 1
                if result.returncode != 3 or "site/downloads is not a folder" not in result.stderr:
                    failures.append(f"downloads link '{kind}' {' '.join(args) or 'build'}: exit {result.returncode}, "
                                    f"expected 3 naming site/downloads; stderr {result.stderr!r}")
    return ran


def check_absent_input_folders(failures: list[str]) -> int:
    """An input whose folder is absent (.baseline removed), or whose folder lies under a --root that is a regular
    file, is left by the folder check to the read of the file: --check exits 3 with the file read's own report,
    naming the file and its error, not a report that names the folder."""
    ran = 0
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        shutil.rmtree(root / ".baseline")
        result = run(root, "--check")
        ran += 1
        expected = "build-site: .baseline/pin.toml could not be read: FileNotFoundError (No such file or directory)\n"
        if result.returncode != 3 or result.stderr != expected:
            failures.append(f"absent input folder: --check exit {result.returncode}, expected 3 with {expected!r}; "
                            f"stderr {result.stderr!r}")
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch) / "root"
        root.write_text("not a folder\n", encoding="utf-8")
        result = run(root, "--check")
        ran += 1
        expected = "build-site: site-src/site.json could not be read: NotADirectoryError (Not a directory)\n"
        if result.returncode != 3 or result.stderr != expected:
            failures.append(f"root that is a file: --check exit {result.returncode}, expected 3 with {expected!r}; "
                            f"stderr {result.stderr!r}")
    return ran


def check_unsearchable_input_folder(failures: list[str]) -> int:
    """A folder of an input whose lstat fails other than as absent (cleanlanguage/skills, in a cleanlanguage folder
    that cannot be searched) stops --check with exit 3 and a report naming that folder and its error, not a
    traceback. A folder that this test cannot make unsearchable, as when it runs as root, fails the case rather than
    skipping it."""
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        parent = root / "cleanlanguage"
        parent.chmod(0)
        try:
            try:
                os.lstat(parent / "skills")
            except PermissionError:
                pass
            else:
                failures.append("unsearchable input folder: cleanlanguage/skills is still readable after chmod 0 "
                                "(running as root?)")
                return 1
            result = run(root, "--check")
        finally:
            parent.chmod(0o755)
        expected = "build-site: cleanlanguage/skills could not be read: PermissionError (Permission denied)\n"
        if result.returncode != 3 or result.stderr != expected:
            failures.append(f"unsearchable input folder: --check exit {result.returncode}, expected 3 with "
                            f"{expected!r}; stderr {result.stderr!r}")
    return 1


def check_hosted_static_missing(failures: list[str]) -> int:
    """In the unhosted state, which the case builds in its copy (unhost), with no site/downloads/SHA256SUMS hosted, a
    static_files entry for the plugin zip of the
    release, or for SHA256SUMS, added alone fails --check (an exit other than 0) with the message for a listed file
    that is missing. 1 more case reads the copy as unhost() leaves it: site/_redirects sends /claude/download and
    /download to the GitHub zip of site-src/release.json (release_zip_url) and /download/checksum to its .sha256, and
    no line of site/_redirects or of site/_headers, a comment line included, names a zip whose name starts with
    cleanlanguage-, its .zip.sha256 sidecar or SHA256SUMS directly after /downloads/, anywhere in the line, so a line
    with /downloads//<name> or /downloads/./<name> is not named. 3 more cases hold that reading of site/_headers: it
    must name a line for the skill zip of the release that unhost() keeps, in a file with CRLF line ends, under a
    pattern that is the absolute URL of the zip and in a comment line."""
    ran = 0
    hosted = re.compile(r"/downloads/(cleanlanguage-[^/\s]*\.zip(\.sha256)?|SHA256SUMS)")

    def header_lines(root: Path) -> list[str]:
        # The lines of site/_headers, split at a line feed only, that name a hosted file anywhere in the line, so a
        # rule that ends with a carriage return or starts with a scheme and a host, and a comment line, are named too.
        lines = (root / "site/_headers").read_bytes().decode("utf-8").split("\n")
        return [line for line in lines if hosted.search(line)]

    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        unhost(root)
        ran += 1
        zip_url = release_zip_url(root)
        redirects = (root / "site/_redirects").read_bytes().decode("utf-8").split("\n")
        targets = {fields[0]: fields[1] for fields in (line.split(" ") for line in redirects) if len(fields) == 3}
        found = [targets.get(source) for source in ("/claude/download", "/download", "/download/checksum")]
        if found != [zip_url, zip_url, f"{zip_url}.sha256"]:
            failures.append(f"unhosted copy: site/_redirects sends /claude/download, /download and /download/checksum "
                            f"to {found}, expected {zip_url}, 2 times, and then its .sha256")
        named = [line for line in redirects if hosted.search(line)] + header_lines(root)
        if named:
            failures.append(f"unhosted copy: site/_redirects or site/_headers still names a hosted file: {named}")
    version = json.loads((REPO_ROOT / "site-src/release.json").read_text(encoding="utf-8"))["version"]
    rule = f"/downloads/cleanlanguage-{version}.zip"
    for kind, pattern, end in (("CRLF line ends", rule, "\r\n"),
                               ("an absolute URL as its pattern", "https://cleanlanguage.ai" + rule, "\n"),
                               ("its pattern in a comment line", "# " + rule, "\n")):
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            headers = root / "site/_headers"
            text = headers.read_bytes().decode("utf-8") + f"\n{pattern}\n  X-Robots-Tag: noindex\n"
            headers.write_bytes(text.replace("\n", end).encode("utf-8"))
            unhost(root)
            ran += 1
            kept = pattern + end[:-1]
            if kept not in header_lines(root):
                failures.append(f"unhosted copy, a hosted rule with {kind}: the case names no line {kept!r} of "
                                f"site/_headers")
    for entry in (f"downloads/cleanlanguage-plugin-{version}.zip", "downloads/SHA256SUMS"):
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            # The case calls unhost(), so it holds whether or not the committed tree hosts a plugin zip.
            unhost(root)
            if (root / "site/downloads/SHA256SUMS").exists() or (root / "site" / entry).exists():
                failures.append(f"hosted static '{entry}': the copy is not in the unhosted state")
                continue
            if run(root).returncode != 0 or run(root, "--check").returncode != 0:
                failures.append(f"hosted static '{entry}': the clean tree did not build and check")
                continue
            edit(root, "site-src/site.json", '"static_files": [\n', f'"static_files": [\n    {json.dumps(entry)},\n')
            result = run(root, "--check")
            ran += 1
            if result.returncode == 0:
                failures.append(f"hosted static '{entry}': --check exit 0, expected non-zero")
            if f"  - site/{entry} is listed in static_files but missing\n" not in result.stdout:
                failures.append(f"hosted static '{entry}': --check does not report site/{entry} is listed in "
                                f"static_files but missing; stdout {result.stdout!r}, stderr {result.stderr!r}")
    return ran


def check_promotion_build(failures: list[str]) -> int:
    """The promotion build, from the committed tree and from the V2 draft model (model_draft_tree)."""
    for source in SOURCE_TREES:
        promotion_build_problems(failures, source)
    return 10


def promotion_build_problems(failures: list[str], source: str) -> None:
    def copy(scratch: str) -> Path:
        root = make_root(Path(scratch))
        if source == SOURCE_TREES[1]:
            model_draft_tree(root)
        return root

    with tempfile.TemporaryDirectory() as scratch:
        root = copy(scratch)
        staged(root)
        # A staged base with no draft index page: the page and its sitemap exclusion go, whatever the source carries.
        drop_draft_page(root)
        result = run(root, "--base", "/")
        if result.returncode != 1 or "--promote" not in result.stderr:
            failures.append(f"promotion build from {source}: a --base / override of a staged base wrote into site/ "
                            f"without --promote ({result.stderr.strip()[:200]})")
        result = run(root, "--base", "/", "--promote")
        if result.returncode != 0 or not (root / "site/index.html").is_file():
            failures.append(f"promotion build from {source}: --base / --promote did not write site/: "
                            f"{result.stderr.strip()[:200]}")
    with tempfile.TemporaryDirectory() as scratch:
        root = copy(scratch)
        # The promotion state: neither "preview" nor "provisional", and no draft index page or its sitemap
        # exclusion, whatever the source sets.
        set_config(root, drop=("preview", "provisional"))
        drop_draft_page(root)
        result = run(root)
        if result.returncode != 0:
            failures.append(f"promotion build from {source}: the configured base / did not write site/ without --promote: {result.stderr.strip()[:200]}")
        result = run(root, "--out", str(Path(scratch) / "bad"), "--date", "2026/11/03")
        if result.returncode != 1:
            failures.append(f"promotion build from {source}: a malformed --date gave exit {result.returncode}, expected 1")
        out = Path(scratch) / "root"
        result = run(root, "--out", str(out), "--date", "2026-11-02")
        if result.returncode != 0:
            failures.append(f"promotion build from {source}: exit {result.returncode}: {result.stderr.strip()}")
            return
        home = (out / "index.html").read_text(encoding="utf-8")
        for needed in ('<link rel="canonical" href="https://cleanlanguage.ai/">', '<link rel="apple-touch-icon" href="/images/icons/cleanlanguage-medal-touch.png">', '<meta name="author" content="Jeff Posluns">',
                       '<meta property="article:modified_time" content="2026-11-02">', '"@type": "Person"', 'href="/install/"'):
            if needed not in home:
                failures.append(f"promotion build from {source}: the home page lacks {needed!r}")
        if "noindex" in home or "/draft/" in home:
            failures.append(f"promotion build from {source}: the home page still carries draft paths or noindex")
        text = (out / "404.html").read_text(encoding="utf-8")
        if '<meta name="robots" content="noindex, nofollow">' not in text or "application/ld+json" in text:
            failures.append(f"promotion build from {source}: 404.html must stay noindex without publish metadata")
        if (out / "draft").exists():
            failures.append(f"promotion build from {source}: the / build wrote draft/, which the live site no longer carries")
        config = json.loads((root / "site-src/site.json").read_text(encoding="utf-8"))
        for page in sorted(p.relative_to(out).as_posix() for p in out.rglob("*.html")):
            text = (out / page).read_text(encoding="utf-8")
            failures += [f"promotion build from {source}: {problem}" for problem in scheme_problems(page, text, "/", config)]
            failures += [f"promotion build from {source}: {problem}" for problem in about_problems(page, text, "/")]


def check_staged_build(failures: list[str]) -> int:
    """A staging round on the draft branch still builds: every page noindex, and every root-relative href and src
    under /draft/ or /downloads/."""
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        staged(root)
        out = Path(scratch) / "out"
        result = run(root, "--out", str(out))
        if result.returncode != 0:
            failures.append(f"staged build: exit {result.returncode}: {result.stderr.strip()}")
            return 1
        pages = sorted(p.relative_to(out).as_posix() for p in out.rglob("*.html"))
        config = json.loads((root / "site-src/site.json").read_text(encoding="utf-8"))
        if len(pages) != 14:
            failures.append(f"staged build: {len(pages)} pages, expected 14: {pages}")
        for page in pages:
            text = (out / page).read_text(encoding="utf-8")
            if text.count('<meta name="robots" content="noindex, nofollow">') != 1:
                failures.append(f"staged build: {page} lacks the noindex meta")
            if "application/ld+json" in text or 'rel="canonical"' in text:
                failures.append(f"staged build: {page} carries publish metadata in the draft")
            failures += [f"staged build: {problem}" for problem in scheme_problems(page, text, "/draft/", config)]
            failures += [f"staged build: {problem}" for problem in about_problems(page, text, "/draft/")]
            for value in re.findall(r'(?:href|src)="(/[^"]*)"', text):
                if not value.startswith("/draft/") and not value.startswith("/downloads/"):
                    failures.append(f"staged build: {page} links {value} outside /draft/ and /downloads/")
    return 1


# The favicon that the site serves at its root as /favicon.ico, listed in site.json's static_files: the card builder's
# <site>-favicon.ico for the site that .baseline/site-card.toml names, which the baseline version publishes and lists
# in its SHA256SUMS, kept as .baseline/SHA256SUMS. The site commits those bytes, so favicon_problems() compares the
# file's digest with that 1 line and reads nothing inside the file.
FAVICON = "favicon.ico"
# The files, from the root of a tree, that favicon_problems() reads.
FAVICON_INPUTS = ("site-src/site.json", ".baseline/site-card.toml", ".baseline/SHA256SUMS", "site/" + FAVICON)
SUMS_DIGEST = re.compile(r"[0-9a-f]{64}")
# Each end of a line, other than the line feed, at which str.splitlines() ends a line: published_favicon_digest()
# ends a line of SHA256SUMS only at a line feed, so it finds no digest in a line ended by any of these.
SUMS_LINE_ENDS = ("\r", "\r\n", "\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", chr(0x2028), chr(0x2029))


def published_favicon_digest(sums: str, site: str) -> str | None:
    """The digest that sums, the text of a SHA256SUMS file, lists for logos/<site>-favicon.ico: the first 64
    characters of the 1 line whose rest is 2 spaces and that name; None if no line is, if more than 1 is, or if those
    64 characters are not lower-case hexadecimal digits (SUMS_DIGEST)."""
    found = [line[:64] for line in sums.split("\n") if line[64:] == f"  logos/{site}-favicon.ico"]
    return found[0] if len(found) == 1 and SUMS_DIGEST.fullmatch(found[0]) else None


def favicon_problems(root: Path) -> list[str]:
    """Why the tree at root does not serve the published favicon (none if it does): each of FAVICON_INPUTS can be
    read and parsed; site-src/site.json's static_files lists favicon.ico; .baseline/site-card.toml names its site as
    a string; .baseline/SHA256SUMS, decoded from its bytes so that no line end in it is translated, lists 1 digest
    for that site's favicon (published_favicon_digest()); and site/favicon.ico hashes to that digest."""
    try:
        config = json.loads((root / "site-src/site.json").read_text(encoding="utf-8"))
        site = tomllib.loads((root / ".baseline/site-card.toml").read_text(encoding="utf-8")).get("site")
        sums = (root / ".baseline/SHA256SUMS").read_bytes().decode("utf-8")
        actual = hashlib.sha256((root / "site" / FAVICON).read_bytes()).hexdigest()
    except (OSError, ValueError) as error:
        return [f"the favicon, site.json, the card data or the baseline's SHA256SUMS could not be read: {error}"]
    problems: list[str] = []
    if FAVICON not in config.get("static_files", []):
        problems.append(f"site-src/site.json static_files does not list {FAVICON}, which the site serves at its root")
    if not isinstance(site, str):
        return problems + [f".baseline/site-card.toml names no site as a string: {site!r}"]
    expected = published_favicon_digest(sums, site)
    if expected is None:
        problems.append(f".baseline/SHA256SUMS lists no single digest for logos/{site}-favicon.ico")
    elif actual != expected:
        problems.append(f"site/{FAVICON} hashes to {actual}, not to {expected}, the digest that .baseline/SHA256SUMS "
                        f"lists for logos/{site}-favicon.ico")
    return problems


def replaced(relative: str, old: str, new: str):
    """A fault that replaces the first old in the file at relative under a root with new; old must be there. It reads
    and writes the file's bytes, so that no line end is translated either way."""
    def apply(root: Path) -> None:
        text = (root / relative).read_bytes().decode("utf-8")
        if old not in text:
            raise AssertionError(f"{old!r} is not in {relative}")
        (root / relative).write_bytes(text.replace(old, new, 1).encode("utf-8"))
    return apply


def last_byte_changed(root: Path) -> None:
    """A fault that changes the last byte of site/favicon.ico under a root."""
    path = root / "site" / FAVICON
    data = path.read_bytes()
    path.write_bytes(data[:-1] + bytes([data[-1] ^ 0xFF]))


# Faults to a copy of FAVICON_INPUTS that favicon_problems() must refuse, each with words that its refusal must hold.
FAVICON_FAULTS = (
    ("the favicon with its last byte changed", last_byte_changed, "hashes to"),
    ("the favicon missing", lambda root: (root / "site" / FAVICON).unlink(), "could not be read"),
    ("static_files without favicon.ico",
     replaced("site-src/site.json", '"images/cleanlanguage-card-2027-01-02.png",\n    "favicon.ico"',
              '"images/cleanlanguage-card-2027-01-02.png"'), "does not list favicon.ico"),
    ("the card data naming another site whose favicon SHA256SUMS lists",
     replaced(".baseline/site-card.toml", 'site = "cleanlanguage"', 'site = "aiqt"'), "hashes to"),
    ("the card data naming its site by a number", replaced(".baseline/site-card.toml", 'site = "cleanlanguage"', "site = 1"),
     "names no site as a string"),
    ("SHA256SUMS without the line of the site's favicon",
     replaced(".baseline/SHA256SUMS", "  logos/cleanlanguage-favicon.ico\n", "  logos/cleanlanguage-favicon.icx\n"),
     "lists no single digest"),
    # The file's own line of the site's favicon ended by each of SUMS_LINE_ENDS in place of its line feed, so that a
    # reading of the file that translates a line end, as read_text() does a carriage return, fails.
    *((f"SHA256SUMS with the line of the site's favicon ended by {' '.join(f'U+{ord(char):04X}' for char in end)}",
       replaced(".baseline/SHA256SUMS", "  logos/cleanlanguage-favicon.ico\n", "  logos/cleanlanguage-favicon.ico" + end),
       "lists no single digest") for end in SUMS_LINE_ENDS),
)


def check_favicon(failures: list[str]) -> int:
    """favicon_problems() passes this repository and an unchanged copy of FAVICON_INPUTS, and refuses each of
    FAVICON_FAULTS on such a copy with its words; published_favicon_digest() finds the digest of a sound line, and
    none for another site's name, a digest in capitals, a name listed twice, a name with a further suffix, a name
    marked as read in binary mode, a name that does not start at the 67th character of its line: after a 65th
    digit, after a further character or a 3rd space between the digest and the name, or under a further folder, a
    character other than a space in the 65th place, or a line ended by 1 of SUMS_LINE_ENDS in place of a line feed.
    FAVICON_FAULTS hold the file's own line ended by each of SUMS_LINE_ENDS too, so that favicon_problems() refuses
    it as read from the file's bytes. --check alone passes when the file and its listing are removed together, so
    this case is what keeps them."""
    failures += [f"favicon: {problem}" for problem in favicon_problems(REPO_ROOT)]
    for name, fault, words in (("an unchanged copy", None, None),) + FAVICON_FAULTS:
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            for relative in FAVICON_INPUTS:
                (root / relative).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(REPO_ROOT / relative, root / relative)
            if fault:
                fault(root)
            problems = favicon_problems(root)
        if fault is None and problems:
            failures.append(f"favicon: favicon_problems() refuses {name}: {problems}")
        elif fault is not None and not any(words in problem for problem in problems):
            failures.append(f"favicon: favicon_problems() does not refuse {name} with {words!r}: {problems}")
    sound = f"{'a' * 64}  logos/x-favicon.ico\n"
    if published_favicon_digest(sound, "x") != "a" * 64:
        failures.append("favicon: published_favicon_digest() does not find the digest of a sound line")
    faults = (("another site's name", sound, "y"),
              ("a digest in capitals", sound.replace("a", "A", 64), "x"),
              ("a name listed twice", sound * 2, "x"),
              ("a name with a further suffix", sound.replace(".ico", ".ico.bak"), "x"),
              ("a name marked as read in binary mode", sound.replace("  logos", " *logos"), "x"),
              ("a 65th digit before the name", sound.replace("  logos", "a  logos"), "x"),
              ("a further character between the digest and the name", sound.replace("  logos", "z  logos"), "x"),
              ("a 3rd space between the digest and the name", sound.replace("  logos", "   logos"), "x"),
              ("a name under a further folder", sound.replace("  logos", "  x/logos"), "x"),
              ("a character other than a space in the 65th place", sound.replace("  logos", "z logos"), "x"),
              *((f"the line ended by {' '.join(f'U+{ord(char):04X}' for char in end)} in place of a line feed",
                 sound.replace("\n", end), "x") for end in SUMS_LINE_ENDS))
    for name, sums, key in faults:
        if published_favicon_digest(sums, key) is not None:
            failures.append(f"favicon: published_favicon_digest() finds a digest in a SHA256SUMS with {name}")
    return 3 + len(FAVICON_FAULTS) + len(faults)


# The 11 icons that the pages load, which the site serves from site/images/icons/ and lists in site.json's static_files:
# the site's own medal, its 3 tab icons and its touch icon, and the row picture of each of the 6 family sites, each
# with the SHA-256 of its bytes. The site commits those bytes, so icon_problems() compares each file's digest with its
# entry and reads nothing inside a file; a file that the folder holds beside them fails too.
ICON_FOLDER = "images/icons"
ICONS = {
    "aiqt-medal-row.png": "80a4aba0f0bab0f5a431d06bbdca3290244955f32951b257d298acaec7917d2b",
    "auditthis-medal-row.png": "ac213cfcc0ef812f35dd9c552cdb2456c620c80c4e862ef97fa1a1d95ffe1f38",
    "cleanlanguage-medal-row.png": "f723ef1ac55c69484195436a201a3244c042f889ad5bc7a1cb0a111501680745",
    "cleanlanguage-medal-tab-16.png": "be0e3ec401b256010c18513418a15e0a5ce7d22dc5b20101d4972878971e34e3",
    "cleanlanguage-medal-tab-32.png": "6a752d1c0d9116857335415784d7b06229ba4d98b9bb318333b012d0a98bedba",
    "cleanlanguage-medal-tab-48.png": "94df46c2ddc905859e9b9b6ca7e5293a0e788bdbda62f62c370e4f88082def66",
    "cleanlanguage-medal-touch.png": "8f0eef2ab480250b14592a0ecec2a684829d168eefe86b0260739c043aa75aec",
    "cleanlanguage-medal.webp": "e73c75da470a11bba35bb9c77b7268c057ca26313703d24542c62e1d4f9badac",
    "grclibrary-medal-row.png": "b0b070a7e53e1e4ff25e8be02df7ed3267b78374009421afe4a49d5e71ae202b",
    "opfiles-medal-row.png": "2ea9c50b1625f617bfe3cabf3c18386fcb37fcce75be0d60658244f66b408de8",
    "secureconfig-medal-row.png": "8f9885e8b2cb805c49ad2701577997196bf9960538edefec24af8547d9807bb3",
}
# The name of an icon in a path under images/icons/, as a built page writes it.
ICON_PATH = re.compile(r"images/icons/([A-Za-z0-9._-]+)")
# The generator's refusal of a build at site/ whose static_files does not list an icon that the pages load.
ICON_UNLISTED = "the icons that the pages load"


def icon_problems(root: Path) -> list[str]:
    """Why the tree at root does not serve exactly the icons of ICONS (none if it does): site-src/site.json can be
    read and parsed and site/images/icons/ can be listed; the folder holds no entry whose name is not in ICONS; and
    each name of ICONS is listed in static_files, under the folder, and is there a regular file, neither a link nor
    a folder, whose bytes hash to its digest."""
    try:
        listed = json.loads((root / "site-src/site.json").read_text(encoding="utf-8")).get("static_files", [])
        with os.scandir(root / "site" / ICON_FOLDER) as found:
            entries = {entry.name: entry for entry in found}
    except (OSError, ValueError, AttributeError) as error:
        return [f"site.json or the folder of the icons could not be read: {error}"]
    problems = [f"site/{ICON_FOLDER}/{name} is not 1 of the icons of ICONS; the folder holds only those"
                for name in sorted(set(entries) - set(ICONS))]
    for name, expected in ICONS.items():
        shown = f"{ICON_FOLDER}/{name}"
        if not isinstance(listed, list) or shown not in listed:
            problems.append(f"site-src/site.json static_files does not list {shown}, which the pages load")
        if name not in entries:
            problems.append(f"site/{shown} is missing")
            continue
        try:
            if not entries[name].is_file(follow_symlinks=False):
                problems.append(f"site/{shown} is not a regular file (a link or a folder)")
                continue
            actual = hashlib.sha256((root / "site" / shown).read_bytes()).hexdigest()
        except OSError as error:
            problems.append(f"site/{shown} could not be read: {error}")
            continue
        if actual != expected:
            problems.append(f"site/{shown} hashes to {actual}, not to {expected}, the digest that ICONS holds for it")
    return problems


def icon_changed(root: Path) -> None:
    """A fault that changes the last byte of the medal under a root."""
    path = root / "site" / ICON_FOLDER / "cleanlanguage-medal.webp"
    data = path.read_bytes()
    path.write_bytes(data[:-1] + bytes([data[-1] ^ 0xFF]))


def icon_linked(root: Path) -> None:
    """A fault that puts a link to the tab icon of 32 px in the place of that of 16 px under a root."""
    path = root / "site" / ICON_FOLDER / "cleanlanguage-medal-tab-16.png"
    path.unlink()
    path.symlink_to("cleanlanguage-medal-tab-32.png")


# Faults to a copy of site-src/site.json and site/images/icons/ that icon_problems() must refuse, each with words that
# its refusal must hold: a changed, a missing and an added file, and the ways round each.
ICON_FAULTS = (
    ("an icon with its last byte changed", icon_changed, "cleanlanguage-medal.webp hashes to"),
    ("an icon missing", lambda root: (root / "site" / ICON_FOLDER / "aiqt-medal-row.png").unlink(),
     "aiqt-medal-row.png is missing"),
    ("a file added to the folder",
     lambda root: (root / "site" / ICON_FOLDER / "cleanlanguage-medal-art.png").write_bytes(b"x"),
     "cleanlanguage-medal-art.png is not 1 of the icons of ICONS"),
    ("an icon under another name", lambda root: (root / "site" / ICON_FOLDER / "opfiles-medal-row.png").rename(
        root / "site" / ICON_FOLDER / "opfiles-medal-row.PNG"), "opfiles-medal-row.PNG is not 1 of the icons of ICONS"),
    ("a folder added to the folder", lambda root: (root / "site" / ICON_FOLDER / "old").mkdir(),
     "old is not 1 of the icons of ICONS"),
    ("a link in the place of an icon", icon_linked, "cleanlanguage-medal-tab-16.png is not a regular file"),
    ("the folder missing", lambda root: shutil.rmtree(root / "site" / ICON_FOLDER), "could not be read"),
    ("static_files without an icon",
     replaced("site-src/site.json", '    "images/icons/cleanlanguage-medal-touch.png",\n', ""),
     "does not list images/icons/cleanlanguage-medal-touch.png"),
)


def check_icons(failures: list[str]) -> int:
    """icon_problems() passes this repository and an unchanged copy of site-src/site.json and site/images/icons/, and
    refuses each of ICON_FAULTS on such a copy with its words. The names of ICONS are exactly the icons that the
    generator names (icon_files()) and exactly the icons that the pages of a build load, so an icon that a page starts
    or stops loading fails here; and the generator refuses, with exit 1 and its words, a build whose static_files
    does not list an icon, for each icon of ICONS in turn. --check alone passes a changed icon, so this case is what
    holds the bytes."""
    failures += [f"icons: {problem}" for problem in icon_problems(REPO_ROOT)]
    for name, fault, words in (("an unchanged copy", None, None),) + ICON_FAULTS:
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            (root / "site-src").mkdir()
            shutil.copyfile(REPO_ROOT / "site-src/site.json", root / "site-src/site.json")
            shutil.copytree(REPO_ROOT / "site" / ICON_FOLDER, root / "site" / ICON_FOLDER, symlinks=True)
            if fault:
                fault(root)
            problems = icon_problems(root)
        if fault is None and problems:
            failures.append(f"icons: icon_problems() refuses {name}: {problems}")
        elif fault is not None and not any(words in problem for problem in problems):
            failures.append(f"icons: icon_problems() does not refuse {name} with {words!r}: {problems}")
    config = json.loads((REPO_ROOT / "site-src/site.json").read_text(encoding="utf-8"))
    named = sorted(load_module(GENERATOR).icon_files(config))
    if named != sorted(f"{ICON_FOLDER}/{name}" for name in ICONS):
        failures.append(f"icons: the generator names {named}, but ICONS holds {sorted(ICONS)} under {ICON_FOLDER}/")
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        out = Path(scratch) / "out"
        result = run(root, "--out", str(out))
        if result.returncode != 0:
            failures.append(f"icons: exit {result.returncode}: {result.stderr.strip()}")
            return 4 + len(ICON_FAULTS)
        loaded = set()
        for page in out.rglob("*.html"):
            loaded.update(ICON_PATH.findall(page.read_text(encoding="utf-8")))
        if loaded != set(ICONS):
            failures.append(f"icons: the built pages load {sorted(loaded)}, but ICONS holds {sorted(ICONS)}; only in "
                            f"the pages: {sorted(loaded - set(ICONS))}, only in ICONS: {sorted(set(ICONS) - loaded)}")
        listed = (root / "site-src/site.json").read_bytes()
        for name in ICONS:
            replaced("site-src/site.json", f'    "{ICON_FOLDER}/{name}",\n', "")(root)
            result = run(root, "--out", str(out))
            if result.returncode != 1 or f"['{ICON_FOLDER}/{name}'], {ICON_UNLISTED}" not in result.stderr:
                failures.append(f"icons: a build whose static_files does not list {name} gave exit {result.returncode}, "
                                f"expected 1 with that name and {ICON_UNLISTED!r}: {result.stderr.strip()[:300]}")
            (root / "site-src/site.json").write_bytes(listed)
    return 5 + len(ICONS) + len(ICON_FAULTS)


# The pin gate, whose LOGOS names the logos that tools/copy-baseline.py copies and the gate requires in the pin, in 2
# parts: its PAGE_LOGOS, which the built pages load, and its KEPT_LOGOS, to which the rules of site/_redirects send.
PIN_GATE = REPO_ROOT / "tools" / "check-baseline-pin.py"
LOGO_PATH = re.compile(r"assets/baseline/logos/([A-Za-z0-9._-]+)")
# The folder of the pinned logos, as the destination of a rule of site/_redirects names it.
LOGO_TARGETS = "/assets/baseline/logos/"


def load_pin_gate():
    """tools/check-baseline-pin.py as a module, loaded from its path and compiled from its source, as
    tools/copy-baseline.py loads it, so no cached byte code for it is read."""
    spec = importlib.util.spec_from_file_location("check_baseline_pin", PIN_GATE)
    module = importlib.util.module_from_spec(spec)
    exec(compile(PIN_GATE.read_bytes(), str(PIN_GATE), "exec", dont_inherit=True), module.__dict__)
    return module


def logo_set_problem(loaded: set[str], logos: set[str]) -> str | None:
    """Why loaded, the names of the logos that the built pages load, is not exactly logos, the pin gate's PAGE_LOGOS
    (None if it is)."""
    if loaded != logos:
        return (f"the built pages load {sorted(loaded)}, but the pin gate's PAGE_LOGOS is {sorted(logos)}; only in the "
                f"pages: {sorted(loaded - logos)}, only in PAGE_LOGOS: {sorted(logos - loaded)}")
    return None


def redirect_logos(redirects: str) -> set[str]:
    """The names of the logos to which the rules of redirects, the text of a site/_redirects, send: of each line with
    2 fields or more whose first does not start a comment, the second field, where it starts with LOGO_TARGETS,
    without that folder."""
    rules = (line.split() for line in redirects.split("\n"))
    return {fields[1][len(LOGO_TARGETS):] for fields in rules
            if len(fields) >= 2 and not fields[0].startswith("#") and fields[1].startswith(LOGO_TARGETS)}


def kept_set_problem(targeted: set[str], kept: set[str]) -> str | None:
    """Why targeted, the names of the logos to which the rules of site/_redirects send, is not exactly kept, the pin
    gate's KEPT_LOGOS (None if it is)."""
    if targeted != kept:
        return (f"the rules of site/_redirects send to {sorted(targeted)}, but the pin gate's KEPT_LOGOS is "
                f"{sorted(kept)}; only in the rules: {sorted(targeted - kept)}, only in KEPT_LOGOS: "
                f"{sorted(kept - targeted)}")
    return None


def check_logo_set(failures: list[str], added: tuple[str, ...] = (), kept_added: tuple[str, ...] = ()) -> int:
    """The logos that the built pages load, the names of their assets/baseline/logos/ paths, are exactly the pin
    gate's PAGE_LOGOS, and the logos to which the rules of the committed site/_redirects send (redirect_logos()) are
    exactly its KEPT_LOGOS, so a name added to either list or dropped from it, a page that starts or stops loading a
    logo, or a rule that starts or stops sending to one, fails here; the gate's LOGOS is those 2 lists, each name
    once. logo_set_problem() and kept_set_problem() each refuse those 4 changes made to what this build and the
    committed file give, and either set with another name in place of 1 of its own, which leaves each set its size.
    This check, run again on a new build with the names of added joined to PAGE_LOGOS, and again with those of
    kept_added joined to KEPT_LOGOS, must report the added name (and then runs nothing more), so that neither report
    can be switched off with every case passing."""
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        out = Path(scratch) / "out"
        result = run(root, "--out", str(out))
        if result.returncode != 0:
            failures.append(f"logo set: exit {result.returncode}: {result.stderr.strip()}")
            return 1
        loaded = set()
        for page in out.rglob("*.html"):
            loaded.update(LOGO_PATH.findall(page.read_text(encoding="utf-8")))
        targeted = redirect_logos((root / "site/_redirects").read_text(encoding="utf-8"))
    gate = load_pin_gate()
    logos = set(gate.PAGE_LOGOS) | set(added)
    kept = set(gate.KEPT_LOGOS) | set(kept_added)
    for problem in (logo_set_problem(loaded, logos), kept_set_problem(targeted, kept)):
        if problem:
            failures.append(f"logo set: {problem}")
    if sorted(gate.LOGOS) != sorted((*gate.PAGE_LOGOS, *gate.KEPT_LOGOS)) or len(set(gate.LOGOS)) != len(gate.LOGOS):
        failures.append(f"logo set: the pin gate's LOGOS {sorted(gate.LOGOS)} is not its PAGE_LOGOS and its "
                        "KEPT_LOGOS, each name once")
    if added or kept_added:
        return 1
    reported: list[str] = []
    check_logo_set(reported, ("zz-added.svg",))
    if not any("only in PAGE_LOGOS: ['zz-added.svg']" in failure for failure in reported):
        failures.append(f"logo set: check_logo_set() does not report a name added to PAGE_LOGOS: {reported}")
    reported = []
    check_logo_set(reported, (), ("zz-added.svg",))
    if not any("only in KEPT_LOGOS: ['zz-added.svg']" in failure for failure in reported):
        failures.append(f"logo set: check_logo_set() does not report a name added to KEPT_LOGOS: {reported}")
    if not loaded or not logos or not targeted or not kept:
        failures.append(f"logo set: the built pages load {sorted(loaded)}, the pin gate's PAGE_LOGOS is "
                        f"{sorted(logos)}, the rules of site/_redirects send to {sorted(targeted)} and its KEPT_LOGOS "
                        f"is {sorted(kept)}, so a logo cannot be dropped from each")
        return 3
    faults = (("a name added to PAGE_LOGOS", loaded, logos | {"zz-added.svg"}),
              ("a name dropped from PAGE_LOGOS", loaded, logos - {min(logos)}),
              ("a page that starts loading a logo outside PAGE_LOGOS", loaded | {"zz-loaded.svg"}, logos),
              ("a page that loads a logo of KEPT_LOGOS again", loaded | {min(kept)}, logos),
              ("a page that stops loading a logo", loaded - {min(loaded)}, logos),
              ("a page that loads another logo in place of 1 of PAGE_LOGOS",
               (loaded - {min(loaded)}) | {"zz-loaded.svg"}, logos),
              ("PAGE_LOGOS with another name in place of 1 of its own", loaded,
               (logos - {min(logos)}) | {"zz-added.svg"}))
    for name, pages, listed in faults:
        if logo_set_problem(pages, listed) is None:
            failures.append(f"logo set: logo_set_problem() does not refuse {name}")
    kept_faults = (("a name added to KEPT_LOGOS", targeted, kept | {"zz-added.svg"}),
                   ("a name dropped from KEPT_LOGOS", targeted, kept - {min(kept)}),
                   ("a rule that starts sending to a logo outside KEPT_LOGOS", targeted | {"zz-sent.svg"}, kept),
                   ("the rules that stop sending to a logo", targeted - {min(targeted)}, kept),
                   ("the rules that send to another logo in place of 1 of KEPT_LOGOS",
                    (targeted - {min(targeted)}) | {"zz-sent.svg"}, kept),
                   ("KEPT_LOGOS with another name in place of 1 of its own", targeted,
                    (kept - {min(kept)}) | {"zz-added.svg"}))
    for name, rules, listed in kept_faults:
        if kept_set_problem(rules, listed) is None:
            failures.append(f"logo set: kept_set_problem() does not refuse {name}")
    sample = "# /a /assets/baseline/logos/no.svg 301\n/a /assets/baseline/logos/x.svg 301\n\n/b /c 301\n/d\n"
    if redirect_logos(sample) != {"x.svg"}:
        failures.append(f"logo set: redirect_logos() reads {sorted(redirect_logos(sample))} from a sample whose only "
                        "rule to a logo sends to x.svg")
    return 5 + len(faults) + len(kept_faults)


def check_version_literals(failures: list[str]) -> int:
    """This file's own source carries no ?v= token that starts with a digit and that KEPT_TOKENS does not name: a case
    writes the current baseline version as BASELINE, read from the pin."""
    text = Path(__file__).read_text(encoding="utf-8")
    failures += [f"version literals: line {text.count(chr(10), 0, match.start()) + 1} carries {match.group(0)!r}; write "
                 "BASELINE, or name the token in KEPT_TOKENS with the reason it is kept"
                 for match in VERSION_LITERAL.finditer(text) if match.group(0) not in KEPT_TOKENS]
    return 1


# The comprehensions, each a scope of its own in which a := still binds in the scope around it.
COMPREHENSIONS = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)


def header(node: ast.AST) -> list[ast.AST]:
    """The expressions of a def, async def, class or lambda that run in the scope around it: the decorators of a def
    or class, the defaults and keyword-only defaults of a def or lambda, the annotations and return annotation of a
    def, and the bases and keyword values of a class. A := in an annotation is read too, although the compiler
    refuses it on Python 3.14 and under `from __future__ import annotations` an annotation is never run."""
    if isinstance(node, ast.ClassDef):
        return [*node.decorator_list, *node.bases, *(keyword.value for keyword in node.keywords)]
    arguments = node.args
    found = [*arguments.defaults, *(default for default in arguments.kw_defaults if default is not None)]
    if isinstance(node, ast.Lambda):
        return found
    every = [*arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs,
             *(extra for extra in (arguments.vararg, arguments.kwarg) if extra is not None)]
    return [*node.decorator_list, *found, *(argument.annotation for argument in every if argument.annotation),
            *([node.returns] if node.returns else [])]


def bindings(nodes: list[ast.AST]) -> list[tuple[str, ast.AST]]:
    """The names that the statements bind in their own scope in the forms read here, with the node that binds each: a
    def, async def or class by its name, an import by the name it binds, an except, match or store target such as
    an assignment, for or with target, and a := target. A nested scope is not entered, apart from what runs in this
    scope or binds in it: the header() of a def, async def, class or lambda, the first iterable of a comprehension,
    and a := anywhere in a comprehension, which binds in the scope around it. So a := in the body of a lambda, a
    def or a class, which binds in that scope, is not read, nor is a global statement in another scope."""
    found: list[tuple[str, ast.AST]] = []
    # (node, whether only := targets bind here): the parts of a comprehension other than its first iterable run in
    # its own scope, where only a := binds a name in the scope being read.
    stack = [(node, False) for node in nodes]
    while stack:
        node, named_only = stack.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not named_only:
            found.append((node.name, node))
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            stack += [(part, named_only) for part in header(node)]
            continue
        if isinstance(node, COMPREHENSIONS):
            first, *rest = node.generators
            stack.append((first.iter, named_only))
            inner = [first.target, *first.ifs, *rest]
            inner += [node.key, node.value] if isinstance(node, ast.DictComp) else [node.elt]
            stack += [(part, True) for part in inner]
            continue
        if isinstance(node, ast.NamedExpr):
            # Its target is read here and not again as a store name.
            found.append((node.target.id, node))
            stack.append((node.value, named_only))
            continue
        if named_only:
            pass
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            found += [((alias.asname or alias.name).split(".")[0], node) for alias in node.names]
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            found.append((node.id, node))
        elif isinstance(node, (ast.ExceptHandler, ast.MatchAs, ast.MatchStar)) and node.name:
            found.append((node.name, node))
        elif isinstance(node, ast.MatchMapping) and node.rest:
            found.append((node.rest, node))
        stack += [(child, named_only) for child in ast.iter_child_nodes(node)]
    return found


def names_bound_within(function: ast.AST) -> set[str]:
    """The names that the def and everything inside it bind, in any scope: its own name and parameters, the
    parameters of each def and lambda inside it, comprehension targets, store and del targets, := targets, imports,
    except and match names, type parameters, and the names of global and nonlocal statements. Unlike bindings(),
    it enters every nested scope, since a parameter or a target there shadows a top-level name for the code in that
    scope, which may be where a group is called."""
    found: set[str] = set()
    for node in ast.walk(function):
        if isinstance(node, ast.arg):
            found.add(node.arg)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.TypeVar, ast.ParamSpec,
                               ast.TypeVarTuple)):
            found.add(node.name)
        elif isinstance(node, (ast.ExceptHandler, ast.MatchAs, ast.MatchStar)) and node.name:
            found.add(node.name)
        elif isinstance(node, ast.MatchMapping) and node.rest:
            found.add(node.rest)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            found.add(node.id)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            found.update((alias.asname or alias.name).split(".")[0] for alias in node.names)
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            found.update(node.names)
    return found


def is_generator(function: ast.AST) -> bool:
    """Whether the def holds a yield or yield from in its own scope, which makes a call of it return a generator
    without running its body. A nested def, class or lambda is not entered apart from its header(), which runs in
    the def's own scope."""
    stack = list(function.body)
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.Yield, ast.YieldFrom)):
            return True
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            stack += header(node)
            continue
        stack += ast.iter_child_nodes(node)
    return False


def runs_main(node: ast.AST) -> bool:
    """Whether the statement is exactly `if __name__ == "__main__":` holding only `sys.exit(main())`, with no else."""
    if not isinstance(node, ast.If) or node.orelse or len(node.body) != 1:
        return False
    test, (statement,) = node.test, node.body
    if not (isinstance(test, ast.Compare) and isinstance(test.left, ast.Name) and test.left.id == "__name__"
            and len(test.ops) == 1 and isinstance(test.ops[0], ast.Eq)
            and isinstance(test.comparators[0], ast.Constant) and test.comparators[0].value == "__main__"):
        return False
    if not (isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call)):
        return False
    call = statement.value
    if not (isinstance(call.func, ast.Attribute) and call.func.attr == "exit" and isinstance(call.func.value, ast.Name)
            and call.func.value.id == "sys" and len(call.args) == 1 and not call.keywords):
        return False
    inner = call.args[0]
    return (isinstance(inner, ast.Call) and isinstance(inner.func, ast.Name) and inner.func.id == "main"
            and not inner.args and not inner.keywords)


def case_group_problems(source: str) -> list[str]:
    """The ways in which main() of the source may fail to run a top-level check_* case group, or its result may not
    reach the exit status. main must be bound exactly once at the top level, by a def without a decorator; each
    top-level check_* name must be bound exactly once, by a def without a decorator, so that calling it runs its
    body, which an async def does not; neither main nor a group may hold a yield in its own scope, which makes it a
    generator whose body a call does not run; no check_* name may be bound by main() or inside it, in any scope, as
    names_bound_within() reads it, its parameters and those of a def or lambda inside it included; main() must hold
    a call by the name of each top-level check_* name; and the last top-level statement must be exactly
    `if __name__ == "__main__": sys.exit(main())`, as runs_main() reads it, with sys bound at the top level only by
    `import sys` and __name__ not bound there. So a second def of main or of a group, an assignment of either name,
    a := binding of either in a place that WALRUS_PLACES names, an import of a group, a decorator on either, an
    async def group, a generator group, a binding of a group by main() or inside it, a deleted call, main() called
    without sys.exit(), and a __main__ test in any other form each fail; GUARD_FORMS holds 1 or more of each. A
    global statement that names main or a check_* name, in any scope of the source, fails too: bindings() does not
    enter a class body or a function body, where such a statement lets an assignment rebind the top-level name, and
    a class body runs when the file is loaded."""
    tree = ast.parse(source)
    declared = sorted({name for node in ast.walk(tree) if isinstance(node, ast.Global) for name in node.names
                       if name == "main" or name.startswith("check_")})
    if declared:
        return [f"a global statement names {', '.join(declared)}"]
    top = bindings(tree.body)
    mains = [node for name, node in top if name == "main"]
    if len(mains) != 1 or type(mains[0]) is not ast.FunctionDef or mains[0].decorator_list:
        return [f"main is bound {len(mains)} time(s) at the top level, expected once, by a def without a decorator"]
    problems = []
    if is_generator(mains[0]):
        problems.append("main holds a yield, so calling it does not run its body")
    if not tree.body or not runs_main(tree.body[-1]):
        problems.append('the last top-level statement is not exactly if __name__ == "__main__": sys.exit(main())')
    plain_import = [("sys", None)]
    if any(not (isinstance(node, ast.Import) and [(alias.name, alias.asname) for alias in node.names] == plain_import)
           for name, node in top if name == "sys"):
        problems.append("sys is bound at the top level other than by import sys")
    if any(name == "__name__" for name, _ in top):
        problems.append("__name__ is bound at the top level")
    groups: dict[str, list[ast.AST]] = {}
    for name, node in top:
        if name.startswith("check_"):
            groups.setdefault(name, []).append(node)
    for name, nodes in sorted(groups.items()):
        if len(nodes) != 1 or type(nodes[0]) is not ast.FunctionDef or nodes[0].decorator_list:
            problems.append(f"{name} is bound {len(nodes)} time(s) at the top level, expected once, by a def "
                            "without a decorator")
        elif is_generator(nodes[0]):
            problems.append(f"{name} holds a yield, so calling it does not run its body")
    local = sorted(name for name in names_bound_within(mains[0]) if name.startswith("check_"))
    if local:
        problems.append(f"main() or a scope inside it binds {', '.join(local)}")
    called = {node.func.id for node in ast.walk(mains[0]) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)}
    uncalled = [name for name in groups if name not in called]
    if uncalled:
        problems.append(f"main() does not call {', '.join(uncalled)}")
    return problems


# The name of a case group, written in 2 parts so that no fixture text below occurs in this source as it stands.
GROUP = "check_" + "stated_count"
CALL = f"ran += {GROUP}(failures)"
# (form, anchor or None to insert before the block that runs main(), replacement): each changed source must give
# case_group_problems a problem.
GUARD_FORMS = [
    ("the call of a group deleted", f"    {CALL}\n", ""),
    ("an uncalled def check_extra", None, "\ndef check_" + "extra(failures):\n    return 1\n"),
    ("an uncalled async def check_extra", None, "\nasync def check_" + "extra(failures):\n    return 1\n"),
    ("a second top-level def main", None, "\ndef " + "main() -> int:\n    return 0\n"),
    ("main rebound by assignment", None, "\nmain " + "= lambda: 0\n"),
    ("main decorated", "\ndef " + "main() -> int:", "\n@staticmethod\ndef " + "main() -> int:"),
    ("a group bound by import", None, f"\nfrom os import getpid as {GROUP}\n"),
    ("a second top-level def of a group", None, f"\ndef {GROUP}(failures):\n    return 3\n"),
    ("a group rebound by assignment", None, f"\n{GROUP} = lambda failures: 3\n"),
    ("a check_* name bound by assignment", None, "\ncheck_" + "assigned = lambda failures: 1\n"),
    ("a group decorated", f"\ndef {GROUP}(", f"\n@staticmethod\ndef {GROUP}("),
    ("a group rebound inside main()", f"    {CALL}\n", f"    {GROUP} = len\n    {CALL}\n"),
    ("a group defined again inside main()", f"    {CALL}\n", f"    def {GROUP}(failures):\n        return 3\n    {CALL}\n"),
]
# (place, code that binds NAME by := there): each place where a := outside a plain statement binds in the top-level
# scope, as bindings() reads it.
WALRUS_PLACES = [
    ("a decorator", "\n@(NAME := staticmethod)\ndef bound_here():\n    return 0\n"),
    ("a default", "\ndef bound_here(value=(NAME := len)):\n    return 0\n"),
    ("a keyword-only default", "\ndef bound_here(*, value=(NAME := len)):\n    return 0\n"),
    ("a parameter annotation", "\ndef bound_here(value: (NAME := len)):\n    return 0\n"),
    ("a return annotation", "\ndef bound_here() -> (NAME := len):\n    return 0\n"),
    ("a class base", "\nclass BoundHere((NAME := object)):\n    pass\n"),
    ("a class keyword", "\nclass BoundHere(metaclass=(NAME := type)):\n    pass\n"),
    ("a lambda default", "\nbound_here = lambda value=(NAME := len): 0\n"),
    ("a comprehension", "\nbound_here = [(NAME := value) for value in (len,)]\n"),
]
GUARD_FORMS += [(f"{name} bound by := in {place}", None, code.replace("NAME", name))
                for place, code in WALRUS_PLACES for name in ("main", GROUP)]
MAIN_DEF = "\ndef " + "main() -> int:"
# A default that shadows the group: the call by its name still occurs, and the group does not run.
SHADOW = "lambda failures: 9"
# (form, replacement of MAIN_DEF or of the call): each binds the group as a parameter, so each must fail on the
# binding alone, with the call by the group's name still in main().
GUARD_FORMS += [(f"a group bound by {form} of main()", MAIN_DEF, "\ndef " + f"main({parameters}) -> int:")
                for form, parameters in [("a positional parameter", f"{GROUP}={SHADOW}"),
                                         ("a positional-only parameter", f"{GROUP}={SHADOW}, /"),
                                         ("a keyword-only parameter", f"*, {GROUP}={SHADOW}"),
                                         ("the * parameter", f"*{GROUP}"), ("the ** parameter", f"**{GROUP}")]]
GUARD_FORMS += [
    ("a group bound by a lambda parameter inside main()", f"    {CALL}\n",
     f"    ran += (lambda {GROUP}={SHADOW}: {GROUP}(failures))()\n"),
    ("a group bound by the * parameter of a lambda inside main()", f"    {CALL}\n",
     f"    ran += (lambda *{GROUP}: {GROUP}(failures) if {GROUP} else 9)()\n"),
    ("a group bound by a parameter of a def inside main()", f"    {CALL}\n",
     f"    def run({GROUP}={SHADOW}):\n        return {GROUP}(failures)\n    ran += run()\n"),
    ("a group bound by a comprehension target inside main()", f"    {CALL}\n",
     f"    ran += sum([{GROUP}(failures) for {GROUP} in ({SHADOW},)])\n"),
]
# (form, code appended): each rebinds a top-level name through a global statement in a scope that bindings() does
# not enter.
GUARD_FORMS += [
    ("a group rebound by a global statement in a top-level class body", None,
     f"\nclass Shadow:\n    global {GROUP}\n    {GROUP} = {SHADOW}\n"),
    ("a group rebound by a global statement in a class body inside a top-level if", None,
     f"\nif True:\n    class Shadow:\n        global {GROUP}\n        {GROUP} = {SHADOW}\n"),
    ("main rebound by a global statement in a top-level class body", None,
     "\nclass Shadow:\n    global " + "main\n    main = lambda: 0\n"),
    ("a group rebound by a global statement in a top-level def", None,
     f"\ndef rebind():\n    global {GROUP}\n    {GROUP} = {SHADOW}\n"),
]
# A group's def line, and the block that runs main(): with MAIN_DEF, the anchors of the forms below. Each form keeps
# every call by a group's name in main(), and each changes a group, main() or that block from the form that
# case_group_problems requires.
GROUP_DEF = f"\ndef {GROUP}(failures: list[str]) -> int:\n"
MAIN_BLOCK = '\nif __name__ == "__main__":\n    sys.exit(main())\n'
GUARD_FORMS += [
    ("a group made an async def", f"\ndef {GROUP}(", f"\nasync def {GROUP}("),
    ("a group made a generator by yield", GROUP_DEF, GROUP_DEF + "    if False:\n        yield\n"),
    ("a group made a generator by yield from", GROUP_DEF, GROUP_DEF + "    if False:\n        yield from ()\n"),
    ("a group made a generator by a yield in the default of a def inside it", GROUP_DEF,
     GROUP_DEF + "    def inner(value=(yield)):\n        return value\n"),
    ("main made a generator", MAIN_DEF + "\n", MAIN_DEF + "\n    if False:\n        yield\n"),
    ("main() called without sys.exit()", MAIN_BLOCK, '\nif __name__ == "__main__":\n    main()\n'),
    ("main() passed to sys.exit() inside another call", MAIN_BLOCK,
     '\nif __name__ == "__main__":\n    sys.exit(bool(main()) and 0)\n'),
    ("the __main__ test comparing another string", MAIN_BLOCK, MAIN_BLOCK.replace('"__main__"', '"__mian__"')),
    ("the __main__ test negated", MAIN_BLOCK, MAIN_BLOCK.replace("==", "!=")),
    ("the __main__ test made false by and False", MAIN_BLOCK,
     MAIN_BLOCK.replace("if __name__", "if False and __name__")),
    ("the __main__ block given an else", MAIN_BLOCK, MAIN_BLOCK + "else:\n    pass\n"),
    ("the __main__ block removed", MAIN_BLOCK, "\n"),
    ("the __main__ block followed by a statement", MAIN_BLOCK, MAIN_BLOCK + "pass\n"),
    ("sys rebound before the __main__ block", MAIN_BLOCK,
     "\nclass sys:\n    exit = staticmethod(lambda code: None)\n" + MAIN_BLOCK),
    ("__name__ rebound before the __main__ block", MAIN_BLOCK, '\n__name__ = "other"\n' + MAIN_BLOCK),
]


def check_case_groups_called(failures: list[str]) -> int:
    """This file's own source gives case_group_problems no problem, so a case group whose call is deleted, or whose
    name main() calls is bound to something else in a form the guard reads, fails here instead of only lowering the
    printed total; and each of GUARD_FORMS, applied to that source, gives a problem. It does not check that a call
    runs (under a false condition or after an early return it does not), that its count and failures are kept, that
    a group's own body does more than return at once, or that it is not removed from main() itself, since a guard
    that does not run cannot fail. For the same reason, a block that does not run main(), or drops its result, is a
    problem when the guard reads it but not in the exit status of the changed file: with main() in place of
    sys.exit(main()) the problem is printed and the file exits 0, and with a __main__ test that is never true
    nothing runs. It does not check what runs before the block that runs main(): a top-level statement that ends
    the process, such as sys.exit(0), or that changes an attribute, such as an assignment to sys.exit, is not read.
    It reads only the bindings that the source shows as names: a check_* function defined inside a class or another
    function is not a case group, and a binding through globals(), setattr() or exec() is not read. A global
    statement that names main or a check_* name fails in any scope, a class body or a def included. At the top
    level, a := in the header of a def, class or lambda or in a comprehension is read, as bindings() says; inside
    main(), every binding in every scope is read, as names_bound_within() says, parameters included."""
    source = Path(__file__).read_text(encoding="utf-8")
    failures += [f"case groups: {problem}" for problem in case_group_problems(source)]
    for form, anchor, replacement in GUARD_FORMS:
        if anchor is None and not source.endswith(MAIN_BLOCK):
            failures.append(f"case groups, {form}: the source does not end with the block that runs main()")
            continue
        if anchor is None:
            # Put before that block, so that the form is judged by the check it is written for, and not by the
            # check of the last top-level statement.
            changed = source[:-len(MAIN_BLOCK)] + replacement + MAIN_BLOCK
        elif source.count(anchor) == 1:
            changed = source.replace(anchor, replacement)
        else:
            failures.append(f"case groups, {form}: the anchor occurs {source.count(anchor)} times, expected 1")
            continue
        if not case_group_problems(changed):
            failures.append(f"case groups, {form}: the guard found no problem")
    return 1 + len(GUARD_FORMS)


def set_config(root: Path, drop: tuple[str, ...] = (), **changes) -> dict:
    """Rewrite the copy's site-src/site.json with the top-level members in ``drop`` removed and ``changes`` set."""
    path = root / "site-src/site.json"
    config = json.loads(path.read_text(encoding="utf-8"))
    for member in drop:
        config.pop(member, None)
    config.update(changes)
    path.write_text(json.dumps(config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return config


def head_rows(text: str) -> tuple[int, bool, bool]:
    """The robots metas, whether a canonical link is present and whether a JSON-LD block is present."""
    return (text.count('<meta name="robots" content="noindex, nofollow">'), 'rel="canonical"' in text,
            "application/ld+json" in text)


def check_preview_rows(failures: list[str]) -> int:
    """A copy with "preview": true builds at base / with the preview rows on every page: exactly 1 robots meta, no
    canonical and no JSON-LD (new behaviour: the unmodified generator keys these only on the base and on per-page
    noindex, so it fails this case); and validate(), called on the built home page, passes it as built and refuses it
    with a canonical link or a JSON-LD block inserted (new behaviour)."""
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        set_config(root, drop=("provisional",), preview=True)
        out = Path(scratch) / "out"
        result = run(root, "--out", str(out))
        if result.returncode != 0:
            failures.append(f"preview rows: exit {result.returncode}, expected 0: {result.stderr.strip()[:200]}")
            return 1
        pages = sorted(p.relative_to(out).as_posix() for p in out.rglob("*.html"))
        wrong = [page for page in pages if head_rows((out / page).read_text(encoding="utf-8")) != (1, False, False)]
        if not pages or wrong:
            failures.append(f"preview rows: {wrong or 'no pages'} lack exactly 1 robots meta with no canonical and no "
                            "JSON-LD while preview is true")
            return 1
        # validate() itself refuses a canonical link and a JSON-LD block on a preview page: the built home page passes
        # as written and fails with either inserted into its head, whatever head() writes.
        module = load_module(GENERATOR)
        config = json.loads((root / "site-src/site.json").read_text(encoding="utf-8"))
        page = next(p for p in config["pages"] if p["path"] == "")
        home = (out / "index.html").read_text(encoding="utf-8")
        for name, tag, phrase in (
                ("as built", "", None),
                ("a canonical link", '<link rel="canonical" href="https://cleanlanguage.ai/">',
                 "a canonical link on a preview page"),
                ("a canonical link with rel in upper case", '<link rel="Canonical" href="https://cleanlanguage.ai/">',
                 "a canonical link on a preview page"),
                ("a JSON-LD block", '<script type="application/ld+json">{}</script>', "a JSON-LD block on a preview page")):
            try:
                module.validate(home.replace("<head>", "<head>" + tag, 1), page, config, "/", VENDOR)
                message = None
            except module.BuildError as error:
                message = str(error)
            if phrase is None and message is not None:
                failures.append(f"preview rows, validate() {name}: refused ({message[:300]})")
            elif phrase is not None and (message is None or phrase not in message):
                failures.append(f"preview rows, validate() with {name}: expected a refusal naming {phrase!r}, got "
                                f"{(message or 'none')[:300]}")
    return 5


def check_promotion_rows(failures: list[str]) -> int:
    """A copy with both "preview" and "provisional" removed builds (exit 0) with today's flag-off rows: a robots meta
    only on per-page noindex pages, promotion metadata on every other page (current behaviour)."""
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        # Model the draft state first, so dropping both members is a change whatever the committed site.json holds.
        set_config(root, preview=True, provisional=["home-cards"])
        config = set_config(root, drop=("preview", "provisional"))
        out = Path(scratch) / "out"
        result = run(root, "--out", str(out))
        if result.returncode != 0:
            failures.append(f"promotion rows: exit {result.returncode}, expected 0: {result.stderr.strip()[:200]}")
            return 1
        noindex = {p["path"] if p["path"].endswith(".html") else p["path"] + "index.html"
                   for p in config["pages"] if p.get("noindex")}
        for page in sorted(p.relative_to(out).as_posix() for p in out.rglob("*.html")):
            expected = (1, False, False) if page in noindex else (0, True, True)
            if head_rows((out / page).read_text(encoding="utf-8")) != expected:
                failures.append(f"promotion rows: {page} does not carry the flag-off rows {expected}")
    return 1


def check_provisional_refusal(failures: list[str]) -> int:
    """The promotion block: a copy with "preview" removed and "provisional" set to ["home-cards"] exits 1 naming
    home-cards (new behaviour: the unmodified generator reads no provisional, so it fails this case); its companion,
    the same copy with "preview" true, exits 0, which scopes the refusal to flag-off builds (it holds on the
    unmodified generator too)."""
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        set_config(root, drop=("preview",), provisional=["home-cards"])
        result = run(root, "--out", str(Path(scratch) / "off"))
        if result.returncode != 1 or "home-cards" not in result.stderr:
            failures.append(f"provisional refusal: a flag-off build with provisional home-cards gave exit "
                            f"{result.returncode}, expected 1 naming home-cards ({result.stderr.strip()[:200]})")
        set_config(root, preview=True)
        result = run(root, "--out", str(Path(scratch) / "on"))
        if result.returncode != 0:
            failures.append(f"provisional refusal, companion: a preview build with provisional home-cards gave exit "
                            f"{result.returncode}, expected 0 ({result.stderr.strip()[:200]})")
    return 2


# The owner's ruling: the sha256 of the shared template, site_template.md version 1, committed in 1 line.
TEMPLATE_DIGEST_LINE = ("a40f499579707cd6467ef86ff6d3d58c38093d7fd7230f281637d79b155f7164  "
                        "site_template.md version 1\n")


def check_template_digest(failures: list[str]) -> int:
    """site-src/site-template.sha256 holds exactly the 1 line TEMPLATE_DIGEST_LINE, ended by a line feed."""
    path = REPO_ROOT / "site-src/site-template.sha256"
    try:
        data = path.read_bytes()
    except OSError as error:
        failures.append(f"template digest: site-src/site-template.sha256 could not be read: {error}")
        return 1
    if data != TEMPLATE_DIGEST_LINE.encode("utf-8"):
        failures.append(f"template digest: site-src/site-template.sha256 holds {data[:200]!r}, expected exactly "
                        f"{TEMPLATE_DIGEST_LINE!r}")
    return 1


PREVIEW_ROBOTS = '<meta name="robots" content="noindex, nofollow">'


def model_draft_tree(root: Path) -> None:
    """Turn the copy under ``root`` into a model of the plan's V2 draft tree, whatever state the committed tree is in:
    "preview": true, a noindex draft index page at draft/ in site.json, its sitemap exclusion (when the copy holds
    tools/sitemap-config.json), and, when the copy holds site/, a site/draft/index.html, an X-Robots-Tag line in the
    /* rule of site/_headers and the preview robots meta on every committed page. Cases that must hold on the draft
    branch run on this model as well as on the committed tree."""
    config = set_config(root, preview=True)
    template = next(page for page in config["pages"] if page.get("noindex"))
    if not any(page["path"] == "draft/" for page in config["pages"]):
        config["pages"].append(dict(template, id="draft", path="draft/", title="Draft", nav_label="Draft"))
    set_config(root, pages=config["pages"])
    if (root / "tools/sitemap-config.json").is_file():
        exclude_draft_home(root)
    site = root / "site"
    if site.is_dir():
        (site / "draft").mkdir(exist_ok=True)
        # The draft index page as the generator writes the noindex page it is modelled on (a make_root copy holds
        # no generated page, so a stand-in head carries the preview robots meta there).
        if (site / template["path"]).is_file():
            shutil.copyfile(site / template["path"], site / "draft/index.html")
        else:
            (site / "draft/index.html").write_text("<!doctype html>\n<html><head></head></html>\n", encoding="utf-8")
        if "/*\n  X-Robots-Tag: noindex\n" not in (site / "_headers").read_text(encoding="utf-8"):
            edit(root, "site/_headers", "/*\n", "/*\n  X-Robots-Tag: noindex\n")
        for page in site.rglob("*.html"):
            text = page.read_text(encoding="utf-8")
            if PREVIEW_ROBOTS not in text:
                page.write_text(text.replace("<head>", "<head>" + PREVIEW_ROBOTS, 1), encoding="utf-8")


def drop_draft_page(root: Path) -> None:
    """Remove the draft index page (any page under draft/) from the copy's site.json and its exclusion from
    tools/sitemap-config.json, as promotion does; a no-op on a tree that carries neither."""
    config = json.loads((root / "site-src/site.json").read_text(encoding="utf-8"))
    set_config(root, pages=[page for page in config["pages"] if not page["path"].startswith("draft/")])
    path = root / "tools/sitemap-config.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["exclude"] = [entry for entry in data["exclude"] if entry != "draft/index.html"]
    path.write_text(json.dumps(data), encoding="utf-8")


def main_state(root: Path) -> None:
    """Put the guard copy under ``root`` into the controlled flag-off state main carries, whatever state its source
    is in, so each guard case changes exactly 1 thing: no "preview" member, no page under draft/, no site/ entry
    named draft in any letter case, no X-Robots-Tag line in the /* rule of site/_headers, and no preview robots meta
    on a page site.json does not mark noindex. Independent of tools/build-site.py, so a fault there cannot hide
    here."""
    config = set_config(root, drop=("preview",))
    config["pages"] = [page for page in config["pages"] if not page["path"].startswith("draft/")]
    set_config(root, pages=config["pages"])
    site = root / "site"
    for entry in os.listdir(site):
        if entry.lower() == "draft":
            shutil.rmtree(site / entry)
    # A first-column line that is neither blank nor a comment starts a rule, its first token the pattern; a comment
    # line, before the pattern or inside the rule, neither starts nor ends one.
    headers = site / "_headers"
    kept, pattern = [], None
    for line in headers.read_text(encoding="utf-8").split("\n"):
        content = line.strip()
        if content and not content.startswith("#") and not line[0].isspace():
            pattern = content.split()[0]
        if not (pattern == "/*" and re.match(r"\s+x-robots-tag\s*:", line, re.I)):
            kept.append(line)
    headers.write_text("\n".join(kept), encoding="utf-8")
    noindex = {page["path"] if page["path"].endswith(".html") else page["path"] + "index.html"
               for page in config["pages"] if page.get("noindex")}
    for page in site.rglob("*.html"):
        if page.relative_to(site).as_posix() not in noindex:
            page.write_text(page.read_text(encoding="utf-8").replace(PREVIEW_ROBOTS, ""), encoding="utf-8")


# The trees the main guard and promotion cases start from: the committed tree, and a model of the V2 draft tree.
SOURCE_TREES = ("the committed tree", "the V2 draft model")


def guard_root(scratch: Path, source: str = SOURCE_TREES[0]) -> Path:
    """A copy of what the main guard reads, site-src/site.json and the whole committed site/, made into the V2 draft
    model when ``source`` names it, then put into main's controlled flag-off state (main_state)."""
    root = scratch / "repo"
    (root / "site-src").mkdir(parents=True)
    shutil.copyfile(REPO_ROOT / "site-src/site.json", root / "site-src/site.json")
    shutil.copytree(REPO_ROOT / "site", root / "site", symlinks=True)
    # The guard takes the vendored HTML5 parser from the root it checks.
    shutil.copytree(REPO_ROOT / "tools/vendor", root / "tools/vendor", symlinks=True)
    if source == SOURCE_TREES[1]:
        model_draft_tree(root)
    main_state(root)
    return root


def guard_headers(root: Path, rule: str) -> None:
    """Append ``rule`` (a blank line, then its lines) to the copy's site/_headers."""
    path = root / "site/_headers"
    path.write_text(path.read_text(encoding="utf-8").rstrip("\n") + "\n\n" + rule + "\n", encoding="utf-8")


def guard_body(root: Path, tag: str) -> None:
    """Put ``tag`` into the copy's site/index.html, just before </body>."""
    edit(root, "site/index.html", "</body>", tag + "</body>")


def guard_home(root: Path, tag: str) -> None:
    """Put ``tag`` into the copy's site/index.html, just after <head>."""
    edit(root, "site/index.html", "<head>", "<head>" + tag)


# The robots meta of the injected page as both readings of the vendored HTML5 parser report it.
BOTH_READINGS = "carries a robots meta (scripting off: robots; scripting on: robots)"

# Each rejection branch of the main guard (tools/build-site.py main_guard_problems): a name, the change to the copy,
# and a phrase of the problem line it must print.
GUARD_REFUSALS = (
    ("preview true", lambda root: set_config(root, preview=True), 'sets "preview": true'),
    ('preview "true"', lambda root: set_config(root, preview="true"), "which is not true or false"),
    ("preview 1", lambda root: set_config(root, preview=1), "which is not true or false"),
    ("preview null", lambda root: set_config(root, preview=None), "which is not true or false"),
    ("site/draft/", lambda root: (root / "site/draft").mkdir(), "site/draft/ exists"),
    ("site/Draft/", lambda root: (root / "site/Draft").mkdir(), "site/Draft/ exists"),
    ("X-Robots-Tag in /*", lambda root: guard_headers(root, "/*\n  X-Robots-Tag: noindex"), "sets X-Robots-Tag"),
    ("X-Robots-Tag after a comment line in /*",
     lambda root: guard_headers(root, "/*\n# held out of indexes\n  X-Robots-Tag: noindex"), "sets X-Robots-Tag"),
    ("X-Robots-Tag with a blank before the colon",
     lambda root: guard_headers(root, "/*\n  X-Robots-Tag : noindex"), "sets X-Robots-Tag"),
    ("x-robots-tag in lower case", lambda root: guard_headers(root, "/*\n  x-robots-tag: noindex"), "sets X-Robots-Tag"),
    ("X-Robots-Tag in /:splat", lambda root: guard_headers(root, "/:splat\n  X-Robots-Tag: noindex"), "sets X-Robots-Tag"),
    ("X-Robots-Tag in a host /* rule",
     lambda root: guard_headers(root, "https://cleanlanguage.ai/*\n  X-Robots-Tag: noindex"), "sets X-Robots-Tag"),
    ("X-Robots-Tag in an http host /* rule",
     lambda root: guard_headers(root, "http://cleanlanguage.ai/*\n  X-Robots-Tag: noindex"), "sets X-Robots-Tag"),
    ("X-Robots-Tag after a blank line in /*",
     lambda root: guard_headers(root, "/*\n\n  X-Robots-Tag: noindex"), "sets X-Robots-Tag"),
    ("X-Robots-Tag in a /* rule with a trailing comment",
     lambda root: guard_headers(root, "/*  # every path\n  X-Robots-Tag: noindex"), "sets X-Robots-Tag"),
    ("the generated robots meta", lambda root: guard_home(root, '<meta name="robots" content="noindex, nofollow">'),
     "carries a robots meta"),
    ("a robots meta with content first", lambda root: guard_home(root, '<meta content="noindex" name="robots">'),
     "carries a robots meta"),
    ("a single-quoted robots meta", lambda root: guard_home(root, "<meta name='robots' content='noindex'>"),
     "carries a robots meta"),
    ("an unquoted robots meta", lambda root: guard_home(root, "<meta name=robots content=noindex>"),
     "carries a robots meta"),
    ("a robots meta in upper case with blanks around =",
     lambda root: guard_home(root, '<META NAME = "ROBOTS" CONTENT="noindex" />'), "carries a robots meta"),
    ("a googlebot meta", lambda root: guard_home(root, '<meta name="googlebot" content="noindex">'),
     "carries a robots meta"),
    ("a googlebot-news meta", lambda root: guard_home(root, '<meta name="googlebot-news" content="noindex">'),
     "carries a robots meta"),
    ("a robots meta after a closed template",
     lambda root: guard_home(root, '<template></template><meta name="robots" content="noindex">'),
     "carries a robots meta"),
    ("a yandex meta", lambda root: guard_home(root, '<meta name="yandex" content="noindex">'), "carries a robots meta"),
    ("a baiduspider meta", lambda root: guard_home(root, '<meta name="baiduspider" content="noindex">'),
     "carries a robots meta"),
    ("a slurp meta", lambda root: guard_home(root, '<meta name="slurp" content="noindex">'), "carries a robots meta"),
    # The crawler names of the second review of the parser check, and unknown names ending in bot or crawler.
    *((f"a {name} meta", lambda root, name=name: guard_home(root, f'<meta name="{name}" content="noindex">'),
       f"scripting off: {name}; scripting on: {name}")
      for name in ("oai-searchbot", "claude-searchbot", "google-cloudvertexbot", "googleother", "mediapartners-google",
                   "yeti", "archive.org_bot", "examplecrawler", "example_bot", "Example-Crawler")),
    # A name that is robots only once Unicode whitespace or a zero-width character is dropped. The line shows the
    # name as repr() writes it, with each backslash of that written twice, as say() writes every backslash.
    *((f"a robots meta name {label}", lambda root, name=name: guard_home(root, f'<meta name="{name}" content="noindex">'),
       "scripting off: " + repr(name).replace("\\", "\\\\"))
      for label, name in (("with no-break spaces", "\xa0robots\xa0"), ("with an em space", "robots\u2003"),
                          ("with a zero-width space", "\u200brobots"))),
    # A page site.json marks noindex is read by the same parser check as a draft page.
    ("a crawler meta on the noindex page",
     lambda root: edit(root, "site/404.html", "<head>", '<head><meta name="googlebot" content="index">'),
     "site/404.html, marked noindex: a draft, preview or noindex page may carry only metas named"),
    ("an HTML5 parse error on the noindex page",
     lambda root: edit(root, "site/404.html", "</h1>", "</h1><!-- a -- b -->"),
     "site/404.html, marked noindex: a draft, preview or noindex page has HTML5 parse errors"),
    # The allowlist trims nothing and reads every meta, active or not: an allowed name with a blank around it, beside
    # the robots meta, and a crawler meta in the body (inactive) are each refused by name.
    *((f"a meta named {name!r} on the noindex page",
       lambda root, name=name: edit(root, "site/404.html", "<head>", f'<head><meta name="{name}" content="index">'),
       "site/404.html, marked noindex: a draft, preview or noindex page may carry only metas named")
      for name in ("robots ", " robots", "viewport ", "robots\u2003")),
    ("a googlebot meta in the body of the noindex page",
     lambda root: edit(root, "site/404.html", "</body>", '<meta name="googlebot" content="index"></body>'),
     "site/404.html, marked noindex: a draft, preview or noindex page may carry only metas named"),
    # A committed page with a decimal character reference of 641 digits, 639 zeros before 65, on a page that
    # site.json does not mark noindex and on the one that it does: the guard gives no such text to the parser child
    # (html5_readings) and names the reference. Without the rule the child reads the letter A, and the guard passes
    # both copies.
    ("a decimal character reference of 641 digits on a committed page",
     lambda root: edit(root, "site/license/index.html", "</h1>", "&#" + "0" * 639 + "65;</h1>"),
     "site/license/index.html cannot be read by the vendored HTML5 parser (the page holds a decimal character "
     "reference of 641 digits, more than the 640 that the build gives a parser of a page), so the guard refuses it"),
    ("a decimal character reference of 641 digits on the noindex page",
     lambda root: edit(root, "site/404.html", "</h1>", "&#" + "0" * 639 + "65;</h1>"),
     "site/404.html, marked noindex: the vendored HTML5 parser cannot read the page (the page holds a decimal "
     "character reference of 641 digits, more than the 640 that the build gives a parser of a page)"),
    # A page that is not UTF-8, or cannot be read, is refused in 1 line (check_main_guard also refuses a stack trace
    # and an absolute path in the output).
    ("a page that is not UTF-8", lambda root: (root / "site/bad.html").write_bytes(b"<p>\xff</p>\n"),
     "site/bad.html is not valid UTF-8, so the guard refuses it"),
    *((("an unreadable page", lambda root: os.chmod(root / "site/index.html", 0),
        "site/index.html cannot be read (PermissionError), so the guard refuses it"),) if os.geteuid() != 0 else ()),
    # The guard reads each page with the vendored HTML5 parser (tools/build-site.py robots_meta_readings), with
    # scripting off and with scripting on, and refuses a robots meta in either reading and any HTML5 parse error.
    ("a robots meta inside a template",
     lambda root: guard_home(root, '<template><meta name="robots" content="noindex"></template>'), "carries a robots meta"),
    ("a robots meta in math text", lambda root: guard_home(root, '<math><mi><meta name="robots" content="noindex"></mi></math>'),
     "carries a robots meta"),
    ("a robots meta in an svg foreignObject",
     lambda root: guard_home(root, '<svg><foreignObject><meta name="robots" content="noindex"></foreignObject></svg>'),
     "carries a robots meta"),
    ("a robots meta name with blanks around it", lambda root: guard_home(root, '<meta name=" robots " content="noindex">'),
     "carries a robots meta"),
    ("a self-closing template in the head", lambda root: guard_home(root, '<template/>'), "HTML5 parse errors"),
    ("a math element in the head", lambda root: guard_home(root, '<math></math>'), "HTML5 parse errors"),
    ("a noscript inside svg", lambda root: guard_home(root, '<svg><noscript><p>x</p></noscript></svg>'),
     "HTML5 parse errors"),
    ("a robots meta after a noscript inside svg inside a template",
     lambda root: guard_home(root, '<template><svg><noscript></svg></template><noscript><!--</noscript>'
                                   '<meta name="robots" content="noindex">--></noscript></svg></template>'),
     "scripting on: robots"),
    ("a noscript inside a noscript", lambda root: guard_home(root, '<noscript><noscript><p>x</p></noscript></noscript>'),
     "HTML5 parse errors"),
    ("a self-closing noscript", lambda root: guard_home(root, '<noscript/>'), "HTML5 parse errors"),
    ("a robots meta after a noscript end tag in a comment in a noscript",
     lambda root: guard_home(root, '<noscript><!--</noscript><meta name="robots" content="noindex">--></noscript>'),
     "scripting on: robots"),
    ("a robots meta inside a noscript",
     lambda root: guard_home(root, '<noscript><meta name="robots" content="noindex"></noscript>'),
     "scripting off: robots"),
    ("a robots meta after a noscript end tag in a script in a noscript",
     lambda root: guard_home(root, '<noscript><script></noscript><meta name="robots" content="noindex"></script>'
                                   '</noscript>'), "scripting on: robots"),
    ("a robots meta after a noscript end tag in a title in a noscript",
     lambda root: guard_home(root, '<noscript><title></noscript><meta name="robots" content="noindex"></title>'
                                   '</noscript>'), "scripting on: robots"),
    ("a robots meta after a noscript end tag in a quote in a noscript",
     lambda root: guard_home(root, '<noscript><p title="</noscript><meta name="robots" content="noindex">">x</p>'
                                   '</noscript>'), "scripting on: robots"),
    ("a processing instruction inside a noscript", lambda root: guard_home(root, '<noscript><?x></noscript>'),
     "HTML5 parse errors"),
    ("a noscript without an end tag", lambda root: guard_home(root, '<noscript><p>x</p>'), "HTML5 parse errors"),
    ("a self-closing title after a breakout p in svg",
     lambda root: guard_home(root, '<svg><p><title/><!--</title><meta name="robots" content="noindex">--></svg>'),
     "carries a robots meta"),
    ("a self-closing title after an ancestor end tag in svg",
     lambda root: guard_home(root, '<b><svg></b><title/><!--</title><meta name="robots" content="noindex">--></svg>'),
     "carries a robots meta"),
    ("a robots meta inside svg", lambda root: guard_home(root, '<svg><meta name="robots" content="noindex"></svg>'),
     "carries a robots meta"),
    ("a robots meta after an svg end tag inside an svg script",
     lambda root: guard_home(root, '<svg><script></svg><meta name="robots" content="noindex"></script>'),
     "carries a robots meta"),
    ("a robots meta after an svg end tag inside an svg title",
     lambda root: guard_home(root, '<svg><title></svg><meta name="robots" content="noindex"></title>'),
     "carries a robots meta"),
    ("a robots meta in a comment after a script holding <!--<script>",
     lambda root: guard_home(root, '<script><!--<script></script><!--</script><meta name="robots" content="noindex">'
                                   '-->'), "carries a robots meta"),
    ("a robots meta in a quote after a script holding <!--<script>",
     lambda root: guard_home(root, '<script><!--<script></script><p title="</script>'
                                   '<meta name="robots" content="noindex">">'), "carries a robots meta"),
    ("a robots meta after a self-closing title",
     lambda root: guard_home(root, '<title/><script></title><meta name="robots" content="noindex"></script>'),
     "carries a robots meta"),
    ("a robots meta after a CDATA section start",
     lambda root: guard_home(root, '<![CDATA[><meta name="robots" content="noindex">]]>'), "carries a robots meta"),
    ("a robots meta after an abrupt comment <!-->",
     lambda root: guard_home(root, '<!--><meta name="robots" content="noindex">-->'), "carries a robots meta"),
    ("a robots meta after an abrupt comment <!--->",
     lambda root: guard_home(root, '<!---><meta name="robots" content="noindex">-->'), "carries a robots meta"),
    ("a comment holding --", lambda root: guard_home(root, '<!-- a -- b -->'), "HTML5 parse errors"),
    ("a CDATA section", lambda root: guard_home(root, '<![CDATA[x]]>'), "HTML5 parse errors"),
    # The bypasses of the fourth review of the html.parser scan: a select, a quoted end tag attribute, a
    # doubled = in an attribute, and comment ends that html.parser and an HTML parser read at different places.
    # Each prints the robots meta of both readings, which the html.parser scan did not.
    ("a robots meta after a style inside a select",
     lambda root: guard_home(root, '<select><style></select><meta name="robots" content="noindex"></style>'),
     BOTH_READINGS),
    ("a robots meta after a quoted end tag attribute",
     lambda root: guard_home(root, '</p title="><script>"><meta name="robots" content="noindex"></script>'),
     BOTH_READINGS),
    ("a robots meta after a quoted attribute on a noscript end tag",
     lambda root: guard_home(root, '<noscript></noscript title="><script>"><meta name="robots" content="noindex">'
                                   '</script>'), BOTH_READINGS),
    ("a robots meta after a doubled = in an attribute",
     lambda root: guard_home(root, "<div a==\"><meta name='robots' content='noindex'><!--\" b=\"-->\"></div>"),
     BOTH_READINGS),
    ("a robots meta after a comment ending -- >",
     lambda root: guard_home(root, '<!--x--><!--x-- ><script>--><meta name="robots" content="noindex"></script>'),
     BOTH_READINGS),
    ("a robots meta after an empty comment and an abrupt comment",
     lambda root: guard_home(root, '<!----><!--><meta name="robots" content="noindex">-->'), BOTH_READINGS),
    # Pages on which only some HTML parsers read a robots meta as active: the HTML5 parse error refuses each.
    ("a robots meta in a style after an empty end tag in svg",
     lambda root: guard_body(root, '<svg></></svg><style><meta name=robots>'), "HTML5 parse errors"),
    ("a robots meta in a textarea after an empty end tag in svg",
     lambda root: guard_body(root, '<svg></></svg><textarea>x<meta name=robots>'), "HTML5 parse errors"),
    ("a robots meta after a keygen and an empty end tag in svg",
     lambda root: guard_body(root, '<keygen><p><svg></></svg><title></style><meta name=robots content=noindex>'),
     "HTML5 parse errors"),
    # A meta of a name outside ROBOTS_META_NAME whose content keeps the page out of search indexes.
    *((f"a {name} meta of {content}", lambda root, name=name, content=content: guard_home(
        root, f'<meta name="{name}" content="{content}">'), "carries a robots meta")
      for name, content in (("google-extended", "noindex"), ("bingpreview", "noindex"), ("anything", "none"),
                            ("apis-google", "nofollow"))),
    # An obsolete command element, which html5lib 1.1 keeps in the head and a browser does not.
    ("a command element before a robots meta",
     lambda root: guard_home(root, '<command><meta name="robots" content="noindex">'), "obsolete-command-element"),
    # A page under site/assets/baseline is read too.
    ("a robots meta on a page under site/assets/baseline",
     lambda root: (root / "site/assets/baseline/preview.html").write_text(
         '<!doctype html><html><head><meta name="robots" content="noindex, nofollow"><title>x</title></head>'
         '<body></body></html>', encoding="utf-8"),
     "site/assets/baseline/preview.html carries a robots meta"),
    # A site.json whose pages cannot be read, refused in 1 line with no stack trace.
    *((f"site.json pages {label}", lambda root, pages=pages: set_config(root, pages=pages),
       'site-src/site.json "pages" is not a list of objects each with a string "path"')
      for label, pages in (("as a string", "x"), ("holding a page with no path", [{"id": "x"}]),
                           ("holding a path that is not a string", [{"path": 5}]), ("holding a string", ["x"]))),
    # A name that is robots or a crawler only once a zero-width character is dropped or its letters are folded beyond
    # ASCII (robots_name's loose reading), each of index, follow.
    *((f"a meta named {name!r}", lambda root, name=name: guard_home(
        root, f'<meta name="{name}" content="index, follow">'), "carries a robots meta")
      for name in ("\u2060robots", "\ufeffrobots", "\u180erobots", "\u200crobots", "\u200drobots", "robot\u017f",
                   "\u212abot")),
    # The vendored parser's pin is checked even when no page is read.
    ("a changed vendor manifest and no page",
     lambda root: ([path.unlink() for path in (root / "site").rglob("*.html")],
                   (root / "tools/vendor/SHA256SUMS").write_text("x\n", encoding="ascii")),
     "the vendored HTML5 parser cannot be trusted"),
)

# Changes the main guard must let through: each leaves the copy as main may carry it.
GUARD_PASSES = (
    ("the committed tree", lambda root: None),
    ("preview false", lambda root: set_config(root, preview=False)),
    ("a robots meta inside a comment", lambda root: guard_home(root, '<!-- <meta name="robots" content="noindex"> -->')),
    ("X-Robots-Tag on one file's rule", lambda root: guard_headers(root, "/robots.txt\n  X-Robots-Tag: noindex")),
    ("a detach of X-Robots-Tag in /*", lambda root: guard_headers(root, "/*\n  ! X-Robots-Tag")),
    ("an accessible svg title", lambda root: guard_body(root, '<svg><title>A mark</title></svg>')),
    ("a script holding a < after an svg that held a desc",
     lambda root: guard_body(root, '<svg><desc>A mark</desc></svg><script>if (1 < 2) {}</script>')),
    ("a self-closing svg title", lambda root: guard_body(root, '<svg><title/></svg>')),
    ("an svg path and circle", lambda root: guard_body(root, '<svg><circle r="1"/><path d="M0 0"></path></svg>')),
    # The shape of the noscript in site-src/pages/instructions.html:7.
    ("the instructions page's noscript",
     lambda root: guard_body(root, '<noscript><p>Your browser has JavaScript switched off, so the Copy button is '
                                   'unavailable. Select the text below to copy it, or use the download links above.'
                                   '</p></noscript>')),
    ("a noscript paragraph with a plain attribute, then a noscript",
     lambda root: guard_body(root, '<noscript><p class="note">Turn scripts on.</p></noscript><noscript></noscript>')),
    ("a link inside a noscript in the head",
     lambda root: guard_home(root, '<noscript><link rel="stylesheet" href="x.css"></noscript>')),
    ("a math element in the body", lambda root: guard_body(root, '<math><mi>x</mi></math>')),
)


def vendor_copy(scratch: Path) -> Path:
    """A copy of tools/build-site.py and tools/vendor under ``scratch``/tools, for changes to the vendored parser.
    The generator takes the vendored parser from the root it builds or checks, so a case that changes the copy's
    vendor folder runs the copy with ``scratch`` as that root (vendor_copy(guard_root(...)) or --root ``scratch``);
    a vendor folder already there, as guard_root makes it, is kept."""
    tools = scratch / "tools"
    tools.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(GENERATOR, tools / "build-site.py")
    if not (tools / "vendor").exists():
        shutil.copytree(REPO_ROOT / "tools/vendor", tools / "vendor", symlinks=True)
    return tools


def vendor_repin(vendor: Path, count: bool) -> None:
    """Set the pin of the copied tools/build-site.py beside ``vendor`` to the manifest under ``vendor``:
    VENDOR_MANIFEST_SHA256, and VENDOR_FILE_COUNT too when ``count`` is true, so a case reaches the layer behind."""
    manifest = (vendor / "SHA256SUMS").read_bytes()
    generator = vendor.parent / "build-site.py"
    text = generator.read_text(encoding="utf-8")
    text = re.sub(r'^VENDOR_MANIFEST_SHA256 = "[0-9a-f]{64}"$',
                  f'VENDOR_MANIFEST_SHA256 = "{hashlib.sha256(manifest).hexdigest()}"', text, count=1, flags=re.M)
    if count:
        text = re.sub(r"^VENDOR_FILE_COUNT = \d+$", f"VENDOR_FILE_COUNT = {manifest.count(b'\n')}", text, count=1,
                      flags=re.M)
    generator.write_text(text, encoding="utf-8")


def vendor_relist(vendor: Path, relative: str, content: bytes | None, repin: str | None = "all") -> None:
    """Write ``content`` to ``relative`` under ``vendor`` (remove it when None, with every file under it when it is a
    folder) and record the change in the manifest, so the manifest still matches, and then in the pin of the copied
    generator (vendor_repin): its SHA256 and file count when ``repin`` is "all", its SHA256 alone when "digest", and
    neither when None."""
    path = vendor / relative
    manifest = vendor / "SHA256SUMS"
    lines = [line for line in manifest.read_text(encoding="ascii").splitlines()
             if line.split("  ", 1)[1] != relative and not line.split("  ", 1)[1].startswith(relative + "/")]
    if content is None:
        shutil.rmtree(path) if path.is_dir() else path.unlink()
    else:
        path.write_bytes(content)
        lines.append(f"{hashlib.sha256(content).hexdigest()}  {relative}")
    manifest.write_text("".join(line + "\n" for line in sorted(lines, key=lambda line: line.split("  ", 1)[1])),
                        encoding="ascii")
    if repin:
        vendor_repin(vendor, repin == "all")


def vendor_link(vendor: Path) -> None:
    """Move ``vendor`` beside itself and leave a symbolic link to it in its place."""
    real = vendor.parent / "vendor-real"
    vendor.rename(real)
    vendor.symlink_to(real, target_is_directory=True)


# The SHA256 of tools/vendor/SHA256SUMS, held here too, so a change to the manifest and to the pin in
# tools/build-site.py together still fails this suite.
VENDOR_MANIFEST_PIN = "75f4d7a043dda7314b929cedcbd938120ca63214995cd303348361374dd07ceb"
UNREADABLE_CASES = os.geteuid() != 0  # a mode-0 path stays readable to root

# Changes to a copy of the vendored parser (vendor_copy) on which the main guard must refuse every page it reads: a
# name, the change to the copy's vendor folder, and a phrase the output must hold.
VENDOR_REFUSALS = (
    ("a vendored file that does not match the manifest",
     lambda vendor: (vendor / "html5lib/html5parser.py").write_bytes((vendor / "html5lib/html5parser.py").read_bytes()
                                                                     + b"\n"),
     "tools/vendor/html5lib/html5parser.py does not match its SHA256"),
    ("a vendored file the manifest does not list", lambda vendor: (vendor / "html5lib/extra.py").write_text(""),
     "tools/vendor/html5lib/extra.py is not in the manifest"),
    ("a vendored file changed and relisted, the pin unchanged",
     lambda vendor: vendor_relist(vendor, "html5lib/html5parser.py", b"# changed\n", repin=None),
     "does not have the SHA256 that tools/build-site.py pins"),
    ("the html5lib LICENSE removed and delisted, the SHA256 pin updated",
     lambda vendor: vendor_relist(vendor, "html5lib-1.1.dist-info/LICENSE", None, repin="digest"),
     "lists 55 files, not the 56"),
    ("an extra file listed, the SHA256 pin updated",
     lambda vendor: vendor_relist(vendor, "html5lib/extra.py", b"", repin="digest"), "lists 57 files, not the 56"),
    ("a vendored html5lib of another version, relisted and repinned",
     lambda vendor: vendor_relist(vendor, "html5lib/__init__.py", (vendor / "html5lib/__init__.py").read_bytes()
                                  .replace(b'__version__ = "1.1"', b'__version__ = "1.2"')),
     "the vendored html5lib is not 1.1"),
    ("tools/vendor a symbolic link", vendor_link, "tools/vendor is a symbolic link"),
    ("a symbolic link inside tools/vendor", lambda vendor: (vendor / "html5lib/link.py").symlink_to("__init__.py"),
     "tools/vendor/html5lib/link.py is a symbolic link"),
    ("a folder the manifest does not list", lambda vendor: (vendor / "html5lib/extra").mkdir(),
     "tools/vendor/html5lib/extra/ is a folder the manifest does not list"),
    *((("an unreadable folder", lambda vendor: os.chmod(vendor / "html5lib/filters", 0),
        "tools/vendor/html5lib/filters cannot be read"),
       ("an unreadable vendored file", lambda vendor: os.chmod(vendor / "six.py", 0),
        "tools/vendor/six.py cannot be read")) if UNREADABLE_CASES else ()),
    ("a bytecode cache the manifest does not list",
     lambda vendor: ((vendor / "html5lib/__pycache__").mkdir(),
                     (vendor / "html5lib/__pycache__/__init__.cpython-314.pyc").write_bytes(b"")),
     "is not in the manifest"),
    ("a missing manifest", lambda vendor: (vendor / "SHA256SUMS").unlink(), "cannot be read"),
    ("a manifest entry for a missing file",
     lambda vendor: (vendor / "SHA256SUMS").write_text((vendor / "SHA256SUMS").read_text(encoding="ascii")
                                                       + "0" * 64 + "  html5lib/gone.py\n", encoding="ascii"),
     "html5lib/gone.py in the manifest is missing"),
    ("a manifest line naming the manifest itself, the SHA256 pin updated",
     lambda vendor: ((vendor / "SHA256SUMS").write_text((vendor / "SHA256SUMS").read_text(encoding="ascii")
                                                        + "0" * 64 + "  SHA256SUMS\n", encoding="ascii"),
                     vendor_repin(vendor, False)),
     "line 57 of tools/vendor/SHA256SUMS is not a single <sha256>  <path> entry"),
    ("a vendored html5lib that does not import, listed in the manifest",
     lambda vendor: vendor_relist(vendor, "html5lib/__init__.py", b"raise ImportError('broken')\n"), "does not import"),
    # The machine running the tests may hold an html5lib in site-packages; the guard must not fall back to it.
    ("no vendored html5lib, listed in the manifest", lambda vendor: vendor_relist(vendor, "html5lib", None),
     "does not import"),
    ("no vendored webencodings, listed in the manifest", lambda vendor: vendor_relist(vendor, "webencodings", None),
     "does not import"),
)


def check_vendor(failures: list[str]) -> int:
    """The vendored HTML5 parser: tools/vendor matches its manifest, and on a copy changed by each VENDOR_REFUSALS
    case the main guard exits 1 refusing every page it reads, as it fails closed."""
    problems = load_module(GENERATOR).vendor_problems(REPO_ROOT / "tools/vendor")
    if problems:
        failures.append(f"tools/vendor does not match tools/vendor/SHA256SUMS: {problems[:3]}")
    config = json.loads((REPO_ROOT / "site-src/site.json").read_text(encoding="utf-8"))
    noindex = {page["path"] if page["path"].endswith(".html") else page["path"] + "index.html"
               for page in config["pages"] if page.get("noindex")}
    read = sorted(path.relative_to(REPO_ROOT / "site").as_posix() for path in (REPO_ROOT / "site").rglob("*.html")
                  if path.relative_to(REPO_ROOT / "site").as_posix() not in noindex)
    for name, change, phrase in VENDOR_REFUSALS:
        with tempfile.TemporaryDirectory() as scratch:
            root = guard_root(Path(scratch))
            tools = vendor_copy(root)
            change(tools / "vendor")
            result = subprocess.run([sys.executable, "-I", str(tools / "build-site.py"), "--root", str(root),
                                     "--main-guard"], capture_output=True, text=True)
            refused = [page for page in read
                       if f"site/{page} cannot be read by the vendored HTML5 parser" in result.stdout]
            output = result.stdout + result.stderr
            if result.returncode != 1 or refused != read or phrase not in result.stdout:
                failures.append(f"vendored parser, {name}: exit {result.returncode}, refused {len(refused)} of "
                                f"{len(read)} pages, expected 1 refusing every page printing {phrase!r} "
                                f"({result.stdout.strip()[:300]} {result.stderr.strip()[:200]})")
            if "Traceback" in output or scratch in output or str(REPO_ROOT) in output:
                failures.append(f"vendored parser, {name}: the refusal prints a stack trace or an absolute path "
                                f"({output.strip()[:300]})")
            for folder, folders, _ in os.walk(tools / "vendor"):
                os.chmod(folder, 0o755)
                for child in folders:
                    os.chmod(Path(folder) / child, 0o755)
    return 1 + len(VENDOR_REFUSALS)


def vendor_script(tools: Path, body: str) -> str:
    """A Python program that loads the generator copy under ``tools`` as ``m`` and then runs ``body``."""
    return ("import importlib.util, os, sys\n"
            f"spec = importlib.util.spec_from_file_location('generator_copy', {str(tools / 'build-site.py')!r})\n"
            "m = importlib.util.module_from_spec(spec)\nspec.loader.exec_module(m)\n" + body)


def check_vendor_pin(failures: list[str]) -> int:
    """The pin: tools/build-site.py holds VENDOR_MANIFEST_PIN as the SHA256 of tools/vendor/SHA256SUMS, the manifest
    lists exactly 56 files, and the committed manifest has that SHA256."""
    generator = load_module(GENERATOR)
    manifest = (REPO_ROOT / "tools/vendor/SHA256SUMS").read_bytes()
    if generator.VENDOR_MANIFEST_SHA256 != VENDOR_MANIFEST_PIN or generator.VENDOR_FILE_COUNT != 56:
        failures.append("vendor pin: tools/build-site.py does not pin the manifest at VENDOR_MANIFEST_PIN and 56 files")
    if hashlib.sha256(manifest).hexdigest() != VENDOR_MANIFEST_PIN or manifest.count(b"\n") != 56:
        failures.append("vendor pin: tools/vendor/SHA256SUMS is not the pinned manifest of 56 files")
    return 2


def check_parser_child(failures: list[str]) -> int:
    """Each page is parsed in a parser child (tools/build-site.py PARSER_CHILD) that imports tools/vendor and the
    standard library alone: a stand-in for each vendored package in tools/, the working folder and PYTHONPATH, with
    the vendored copy removed (pin updated), is never run and the guard refuses. On a copy of the generator, each
    CHILD_FAILURES case refuses the page with its phrase: a child that cannot start, fails, runs too long, writes
    output that is not its readings, or imports a vendored package from elsewhere; a page as bytes or not UTF-8; and a
    vendored copy off its pin, which starts no child. The child runs under -I and -S with an empty environment
    (locale coercion may add LC_CTYPE), no bytecode is written under tools/vendor, and a VendorError that reaches main()
    gives exit 1 and a 1-line refusal."""
    cases = 0
    for package in VENDOR_PACKAGES_TESTED:
        cases += 1
        with tempfile.TemporaryDirectory() as scratch:
            root = guard_root(Path(scratch))
            tools = vendor_copy(root)
            vendor_relist(tools / "vendor", package if package != "six" else "six.py", None)
            marker = Path(scratch) / "stand-in-ran"
            elsewhere = Path(scratch) / "elsewhere"
            elsewhere.mkdir()
            for folder in (tools, elsewhere):
                (folder / f"{package}.py").write_text(f"open({str(marker)!r}, 'w').close()\n", encoding="utf-8")
            env = {key: value for key, value in os.environ.items() if not key.startswith("PYTHON")}
            env["PYTHONPATH"] = str(elsewhere)
            result = subprocess.run([sys.executable, str(tools / "build-site.py"), "--root", str(root),
                                     "--main-guard"], capture_output=True, text=True, cwd=elsewhere, env=env)
            if result.returncode != 1 or marker.exists() or "does not import" not in result.stdout:
                failures.append(f"parser child, a stand-in {package}: exit {result.returncode}, stand-in ran "
                                f"{marker.exists()}, expected 1 with 'does not import' and the stand-in never run "
                                f"({result.stdout.strip()[:300]})")
    home = (REPO_ROOT / "site/index.html").read_text(encoding="utf-8")
    page = home.replace("<head>", "<head>" + ROBOTS_META, 1)
    with tempfile.TemporaryDirectory() as scratch:
        tools = vendor_copy(Path(scratch) / "copy")
        marker = Path(scratch) / "child-ran"
        elsewhere = Path(scratch) / "elsewhere"
        elsewhere.mkdir()
        shutil.copyfile(REPO_ROOT / "tools/vendor/six.py", elsewhere / "six.py")
        for name, change, phrase in CHILD_FAILURES:
            cases += 1
            module = load_module(tools / "build-site.py")
            text = change(module, Path(scratch), marker, elsewhere, page)
            try:
                module.html5_readings(text if text is not None else page, tools / "vendor")
                message = None
            except module.VendorError as error:
                message = str(error)
            problems = module.draft_robots_problems(text if text is not None else page, tools / "vendor")
            if message is None or phrase not in message or not problems or phrase not in problems[0] \
                    or scratch in message or marker.exists():
                failures.append(f"parser child, {name}: expected a refusal naming {phrase!r} and no child run, got "
                                f"{message!r} ({problems[:1]})")
            shutil.rmtree(tools / "vendor")
            shutil.copytree(REPO_ROOT / "tools/vendor", tools / "vendor", symlinks=True)
        # The child's flags and environment, reported through the errors member of its readings.
        cases += 1
        module = load_module(tools / "build-site.py")
        module.PARSER_CHILD = ("import json, os, sys\nsys.stdout.write(json.dumps({'errors': [str(sys.flags.isolated), "
                               "str(sys.flags.no_site), ','.join(sorted(os.environ))], 'metas': [[], []]}))\n")
        readings, errors = module.html5_readings(page, tools / "vendor")
        if errors[:2] != ["1", "1"] or errors[2] not in ("", "LC_CTYPE"):
            failures.append(f"parser child: not run under -I and -S with an empty environment ({errors})")
        # A parse writes no bytecode under the vendored copy.
        cases += 1
        load_module(tools / "build-site.py").html5_readings(page, tools / "vendor")
        written = sorted(path.relative_to(tools).as_posix() for path in (tools / "vendor").rglob("*")
                         if path.suffix == ".pyc" or path.name == "__pycache__")
        if written:
            failures.append(f"parser child: bytecode written under the vendor copy {written}")
        # main() turns a VendorError that reaches it into a 1-line refusal and exit 1, with no stack trace, so this
        # case fails when that catch is removed.
        cases += 1
        body = ("import contextlib, io\n"
                "def refuse(root):\n    raise m.VendorError('a planted vendor refusal')\n"
                "m.main_guard_problems = refuse\nbuffer = io.StringIO()\n"
                "with contextlib.redirect_stderr(buffer):\n    code = m.main(['--main-guard'])\n"
                "print('exit', code, buffer.getvalue().strip())\n")
        env = {key: value for key, value in os.environ.items() if not key.startswith("PYTHON")}
        result = subprocess.run([sys.executable, "-c", vendor_script(tools, body)], capture_output=True, text=True,
                                env=env, cwd=scratch)
        if "exit 1 build-site: a planted vendor refusal" not in result.stdout or result.returncode != 0:
            failures.append(f"parser child, a VendorError that reaches main(): got exit {result.returncode} "
                            f"({result.stdout.strip()[:300]} {result.stderr.strip()[-300:]})")
    return cases


def child_program(module, program: str) -> None:
    """Make ``program`` the parser child of the generator copy ``module``."""
    module.PARSER_CHILD = program


def child_imports_from(module, scratch: Path, package: str) -> None:
    """Make the parser child of the generator copy ``module`` find an unchanged copy of the vendored ``package`` (a
    folder of tools/vendor), made in a folder of ``scratch`` outside the vendored copy, ahead of the vendored copy."""
    outside = scratch / f"outside-{package}"
    shutil.copytree(REPO_ROOT / "tools/vendor" / package, outside / package, dirs_exist_ok=True)
    child_program(module, module.PARSER_CHILD.replace("sys.path[:] = [vendor] + ",
                                                      f"sys.path[:] = [{str(outside)!r}, vendor] + ", 1))


def child_output(module, output: bytes) -> None:
    """Make the parser child of the generator copy ``module`` a program that writes ``output`` and exits 0."""
    child_program(module, f"import sys\nsys.stdout.buffer.write({output!r})\n")


VENDOR_PACKAGES_TESTED = ("html5lib", "webencodings", "six")
# Each refusal of the parser child (tools/build-site.py html5_readings): a name, a change to a loaded generator copy
# (called with the module, the scratch folder, a marker file a child must not create, a folder holding a stand-in
# six and the page) that returns the text to parse or None for the page, and a phrase the refusal must hold.
CHILD_FAILURES = (
    ("a child that cannot start",
     lambda m, scratch, marker, elsewhere, page: setattr(m, "PARSER_PYTHON", str(scratch / "no-python")),
     "the HTML5 parser child cannot start (FileNotFoundError)"),
    ("no interpreter to start the child",
     lambda m, scratch, marker, elsewhere, page: setattr(m, "PARSER_PYTHON", ""), "no Python interpreter is known"),
    ("a child that fails", lambda m, scratch, marker, elsewhere, page: child_program(m, "raise SystemExit(9)\n"),
     "the HTML5 parser child failed (exit status 9)"),
    ("a child that raises",
     lambda m, scratch, marker, elsewhere, page: child_program(m, "raise RuntimeError('planted')\n"),
     "the HTML5 parser child failed (exit status 1)"),
    ("a child that runs too long",
     lambda m, scratch, marker, elsewhere, page: (child_program(m, "import time\ntime.sleep(30)\n"),
                                                  setattr(m, "PARSER_TIMEOUT", 0.5))[0],
     "the HTML5 parser child did not finish within 0.5 seconds"),
    *((f"a child writing {label}", lambda m, scratch, marker, elsewhere, page, output=output: child_output(m, output),
       "the HTML5 parser child wrote output that is not its readings")
      for label, output in (
          ("nothing", b""), ("text that is not JSON", b"not json"), ("bytes that are not UTF-8", b'"\xff"'),
          ("a JSON list", b"[]"), ("a JSON list of the member names", b'["errors", "metas"]'),
          ("metas that are not a list", b'{"errors": [], "metas": 5}'), ("an extra member", b'{"errors": [], "metas": [[], []], "x": 1}'),
          ("errors that are not a list", b'{"errors": "x", "metas": [[], []]}'),
          ("an error code that is not a string", b'{"errors": [1], "metas": [[], []]}'),
          ("1 reading", b'{"errors": [], "metas": [[]]}'),
          ("a reading that is not a list", b'{"errors": [], "metas": [{}, []]}'),
          ("a meta of 2 members", b'{"errors": [], "metas": [[["robots", "noindex"]], []]}'),
          ("a meta that is not a list", b'{"errors": [], "metas": [[{"a": 1, "b": 2, "c": 3}], []]}'),
          ("a meta of 4 members", b'{"errors": [], "metas": [[["robots", "noindex", true, 1]], []]}'),
          ("an active flag that is not a boolean", b'{"errors": [], "metas": [[["robots", "noindex", 1]], []]}'),
          ("a content that is not a string", b'{"errors": [], "metas": [[["robots", 1, true]], []]}'),
          )),
    ("a child writing deeply nested JSON",
     lambda m, scratch, marker, elsewhere, page: child_program(m, "import sys\nsys.stdout.write('[' * 100000 + ']' * 100000)\n"),
     "the HTML5 parser child wrote output that is not its readings"),
    ("a vendored package imported from elsewhere",
     lambda m, scratch, marker, elsewhere, page: child_program(m, m.PARSER_CHILD.replace(
         "sys.path[:] = [vendor] + ", f"sys.path[:] = [{str(elsewhere)!r}, vendor] + ", 1)),
     "a vendored package was not imported from tools/vendor"),
    # The origin check covers each vendored package, not six alone: html5lib or webencodings imported from an
    # unchanged copy outside the vendored copy, with the others from it, is refused too.
    *((f"{package} imported from elsewhere",
       lambda m, scratch, marker, elsewhere, page, package=package: child_imports_from(m, scratch, package),
       "a vendored package was not imported from tools/vendor")
      for package in ("html5lib", "webencodings")),
    ("a page as bytes", lambda m, scratch, marker, elsewhere, page: page.encode("utf-8"), "as bytes, not as text"),
    ("a page that is not UTF-8", lambda m, scratch, marker, elsewhere, page: page + "\ud800",
     "the page is not valid UTF-8"),
    ("a vendored copy off its pin",
     lambda m, scratch, marker, elsewhere, page: (
         child_program(m, f"open({str(marker)!r}, 'w').close()\n"),
         (scratch / "copy/tools/vendor/html5lib/html5parser.py").write_bytes(b"# changed\n"))[0],
     "tools/vendor/html5lib/html5parser.py does not match its SHA256"),
    # A child that writes its readings but also writes to stderr, and readings that json.loads would accept although
    # they name a member twice or hold a lone surrogate.
    ("a child writing to stderr",
     lambda m, scratch, marker, elsewhere, page: child_program(
         m, "import sys\nsys.stderr.write('x')\nsys.stdout.write('{\"errors\": [], \"metas\": [[], []]}')\n"),
     "the HTML5 parser child wrote to stderr"),
    *((f"a child writing {label}", lambda m, scratch, marker, elsewhere, page, output=output: child_output(m, output),
       "the HTML5 parser child wrote output that is not its readings")
      for label, output in (
          ("a member named twice", b'{"errors": ["unexpected-end-tag"], "errors": [], "metas": [[], []]}'),
          ("a lone surrogate", b'{"errors": ["\\ud800"], "metas": [[], []]}'),
          ("a meta name that is not a string", b'{"errors": [], "metas": [[[1, "noindex", true]], []]}'),
          ("3 readings", b'{"errors": [], "metas": [[], [], []]}'))),
)

# Draft and preview pages that the html.parser scan (PageScan) passes and only the vendored HTML5 parser refuses, each
# as a change to the built preview home page and a phrase the refusal must hold.
DRAFT_PARSER_REFUSALS = (
    ("a second robots meta in upper case",
     lambda home: home.replace("<head>", '<head><meta name="ROBOTS" content="all">', 1), "exactly 1 active robots meta"),
    ("a script differential hiding a robots meta of index, follow",
     lambda home: home.replace(
         ROBOTS_META, '<script type="application/json"><!--<script></script>' + ROBOTS_META + '<!--</script>-->'
                      '<meta name="ROBOTS" content="index, follow">', 1), "exactly 1 active robots meta"),
    ("the robots meta moved into the body",
     lambda home: home.replace(ROBOTS_META, "", 1).replace("</h1>", "</h1>" + ROBOTS_META, 1),
     "exactly 1 active robots meta"),
    ("a robots meta in a template", lambda home: home.replace(
        "<head>", '<head><template><meta name="ROBOTS" content="all"></template>', 1), "exactly 1 active robots meta"),
    ("the only robots meta in a template",
     lambda home: home.replace(ROBOTS_META, "<template>" + ROBOTS_META + "</template>", 1),
     "exactly 1 active robots meta"),
    ("the only robots meta in upper case with content all",
     lambda home: home.replace(ROBOTS_META, '<meta name="ROBOTS" content="all">', 1), "exactly 1 active robots meta"),
    ("an HTML5 parse error", lambda home: home.replace("</h1>", "</h1><!-- a -- b -->", 1), "HTML5 parse errors"),
    # The robots meta hidden from the HTML5 parser in a JSON script that the html.parser scan reads as closed, with
    # no HTML5 parse error, beside a meta that is robots only once trimmed, or whose content is noindex, nofollow
    # only once trimmed of blanks that are not ASCII whitespace.
    *((f"a hidden robots meta beside {label}", lambda home, meta=meta: hide_robots(home, meta),
       "exactly 1 active robots meta")
      for label, meta in (
          ("a robots name with ASCII blanks", '<meta name=" robots " content="noindex, nofollow">'),
          ("a robots name with no-break spaces", '<meta name="\xa0robots\xa0" content="noindex, nofollow">'),
          ("a robots name with an em space", '<meta name="robots\u2003" content="noindex, nofollow">'),
          ("a robots content with Unicode blanks", '<meta name="ROBOTS" content="\xa0noindex,\u2000nofollow">'),
          ("a robots content with a no-break space", '<meta name="robots" content="noindex,\xa0nofollow">'))),
    # A crawler meta beside the robots meta, which the html.parser scan does not read as a robots meta, refused as a
    # name outside the closed allowlist DRAFT_META_NAMES, known crawler or not; and a name that is robots only once a
    # zero-width character is dropped, which the same allowlist refuses.
    *((f"a {name!r} meta of index, follow",
       lambda home, name=name: home.replace(ROBOTS_META, ROBOTS_META + f'<meta name="{name}" content="index, follow">',
                                            1), "may carry only metas named")
      for name in ("oai-searchbot", "claude-searchbot", "google-cloudvertexbot", "googleother", "mediapartners-google",
                   "yeti", "archive.org_bot", "examplecrawler", "examplebot", "google-extended", "apis-google",
                   "bingpreview", "chatgpt-user", "qwantify", "anything", "\u200brobots", "robots\u2060",
                   "\u180erobots", "ROBOTS\ufeff")),
    # An obsolete command element before the robots meta: html5lib 1.1 keeps it in the head, a browser ends the head
    # there and reads the robots meta in the body.
    ("a command element before the robots meta", lambda home: home.replace(ROBOTS_META, "<command>" + ROBOTS_META, 1),
     "obsolete-command-element"),
    # The html.parser scan's own preview refusal, which a page with no robots meta reaches.
    ("no robots meta", lambda home: home.replace(ROBOTS_META, "", 1),
     "a preview page must carry exactly 1 robots meta"),
)
ROBOTS_META = '<meta name="robots" content="noindex, nofollow">'


def hide_robots(home: str, meta: str) -> str:
    """``home`` with its robots meta inside a JSON script, where the html.parser scan still reads it and the HTML5
    parser reads script text, and ``meta`` after it."""
    return home.replace(ROBOTS_META, '<script type="application/json"><!--<script></script>' + ROBOTS_META
                        + '<script type="application/json">--></script>' + meta, 1)


# Pages draft_robots_problems() itself must refuse, though the html.parser scan in validate() refuses some of them
# too: a name, a change to the built preview home page and a phrase of the refusal.
DRAFT_ONLY_REFUSALS = (
    ("the only robots meta named googlebot",
     lambda home: home.replace(ROBOTS_META, '<meta name="googlebot" content="noindex, nofollow">', 1),
     "exactly 1 active robots meta"),
    *((f"the only robots meta {label}", lambda home, meta=meta: home.replace(ROBOTS_META, meta, 1),
       "exactly 1 active robots meta")
      for label, meta in (
          ("named with an ASCII blank", '<meta name=" robots" content="noindex, nofollow">'),
          ("named with a no-break space", '<meta name="\xa0robots" content="noindex, nofollow">'),
          ("with a no-break space in its content", '<meta name="robots" content="noindex,\xa0nofollow">'),
          ("with no content", '<meta name="robots">'))),
    ("a second robots meta that only scripting off reads",
     lambda home: home.replace("<head>", '<head><noscript><meta name="robots" content="all"></noscript>', 1),
     "in the head with scripting off"),
    ("a robots meta that only a noscript holds",
     lambda home: home.replace(ROBOTS_META, "<noscript>" + ROBOTS_META + "</noscript>", 1),
     "in the head with scripting on"),
)


def check_draft_parser_rows(failures: list[str]) -> int:
    """validate() on the built preview home page refuses each DRAFT_PARSER_REFUSALS change, which only the vendored
    HTML5 parser sees; draft_robots_problems() refuses, with scripting on, a robots meta that only a noscript holds;
    and with a vendored copy that cannot be trusted, validate() refuses the page as built."""
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        set_config(root, drop=("provisional",), preview=True)
        out = Path(scratch) / "out"
        result = run(root, "--out", str(out))
        if result.returncode != 0:
            failures.append(f"draft parser rows: exit {result.returncode}, expected 0: {result.stderr.strip()[:200]}")
            return 1
        module = load_module(GENERATOR)
        config = json.loads((root / "site-src/site.json").read_text(encoding="utf-8"))
        page = next(p for p in config["pages"] if p["path"] == "")
        home = (out / "index.html").read_text(encoding="utf-8")
        if home.count(ROBOTS_META) != 1:
            failures.append("draft parser rows: the built preview home page does not hold the robots meta once")
            return 1
        vendor = root / "tools/vendor"
        for name, change, phrase in (("as built", lambda text: text, None), *DRAFT_PARSER_REFUSALS):
            try:
                module.validate(change(home), page, config, "/", vendor)
                message = None
            except module.BuildError as error:
                message = str(error)
            if phrase is None and message is not None:
                failures.append(f"draft parser rows, {name}: refused ({message[:300]})")
            elif phrase is not None and (message is None or phrase not in message):
                failures.append(f"draft parser rows, {name}: expected a refusal naming {phrase!r}, got "
                                f"{(message or 'none')[:300]}")
        # html5lib 1.1 never leaves a template, svg or math element inside the head, so the metas reader of the parser
        # child (CHILD_METAS) is held to reading a robots meta inside each as inactive on a tree built by hand.
        from xml.etree import ElementTree
        reader: dict = {}
        exec(compile(module.CHILD_METAS, "CHILD_METAS", "exec"), reader)
        for wrapper in ("{http://www.w3.org/1999/xhtml}template", "{http://www.w3.org/2000/svg}svg",
                        "{http://www.w3.org/1998/Math/MathML}math", None):
            tree = ElementTree.Element("{http://www.w3.org/1999/xhtml}html")
            head = ElementTree.SubElement(tree, "{http://www.w3.org/1999/xhtml}head")
            ElementTree.SubElement(ElementTree.SubElement(head, wrapper) if wrapper else head,
                                   "{http://www.w3.org/1999/xhtml}meta", name="robots", content="noindex, nofollow")
            if reader["metas"](tree) != [["robots", "noindex, nofollow", wrapper is None]]:
                failures.append(f"draft parser rows: a robots meta inside {wrapper} in the head is not read as "
                                f"{'active' if wrapper is None else 'inactive'} ({reader['metas'](tree)})")
        for name, change, phrase in DRAFT_ONLY_REFUSALS:
            problems = module.draft_robots_problems(change(home), vendor)
            if not any(phrase in problem for problem in problems):
                failures.append(f"draft parser rows, {name}: draft_robots_problems does not refuse naming {phrase!r} "
                                f"({problems})")
        # The same parser check on a draft page (a base other than /) and on a noindex page at base / with preview
        # off: the robots meta hidden from the HTML5 parser beside a robots meta of index, follow.
        off = dict(config, preview=False)
        notfound = next(p for p in config["pages"] if p.get("noindex"))
        for label, text, entry, base in (
                ("a draft page", hide_robots(home, '<meta name="ROBOTS" content="index, follow">'), page, "/draft/"),
                ("a noindex page", hide_robots((out / notfound["path"]).read_text(encoding="utf-8"),
                                               '<meta name="ROBOTS" content="index, follow">'), notfound, "/")):
            try:
                module.validate(text, entry, off, base, vendor)
                message = None
            except module.BuildError as error:
                message = str(error)
            if message is None or "exactly 1 active robots meta" not in message:
                failures.append(f"draft parser rows, {label}: the parser check does not refuse a hidden robots meta "
                                f"({(message or 'none')[:300]})")
        # The html.parser scan's own refusals (PageScan) on a draft page, a noindex page and a robots meta inside an
        # element of INERT_TAGS, each named by its own phrase, which draft_robots_problems() does not print.
        for label, text, entry, config_used, base, phrase in (
                ("a draft page with no robots meta", home.replace(ROBOTS_META, "", 1), page, off, "/draft/",
                 "a draft page must carry exactly 1 robots meta"),
                ("a noindex page with no robots meta",
                 (out / notfound["path"]).read_text(encoding="utf-8").replace(ROBOTS_META, "", 1), notfound, off, "/",
                 "a noindex page must carry exactly 1 robots meta"),
                ("a robots meta inside a noscript in the body",
                 home.replace("</h1>", "</h1><noscript>" + ROBOTS_META + "</noscript>", 1), page, config, "/",
                 "a robots meta inside an element of INERT_TAGS")):
            try:
                module.validate(text, entry, config_used, base, vendor)
                message = None
            except module.BuildError as error:
                message = str(error)
            if message is None or phrase not in message:
                failures.append(f"draft parser rows, {label}: expected a refusal naming {phrase!r}, got "
                                f"{(message or 'none')[:300]}")
        tools = vendor_copy(Path(scratch) / "copy")
        shutil.copyfile(REPO_ROOT / "tools/check-install-page.py", tools / "check-install-page.py")
        vendor_relist(tools / "vendor", "html5lib/html5parser.py", b"# changed\n", repin=None)
        copy = load_module(tools / "build-site.py")
        for label, folder in (("a vendored copy that cannot be trusted", tools / "vendor"),
                              ("no vendor folder", None)):
            try:
                copy.validate(home, page, config, "/", folder)
                message = None
            except copy.BuildError as error:
                message = str(error)
            if message is None or "the vendored HTML5 parser cannot read the page" not in message:
                failures.append(f"draft parser rows: {label} does not refuse a preview page "
                                f"({(message or 'none')[:300]})")
    return len(DRAFT_PARSER_REFUSALS) + len(DRAFT_ONLY_REFUSALS) + 12


def check_draft_model(failures: list[str]) -> int:
    """The V2 draft model (model_draft_tree) is what the main guard must refuse: --main-guard on it exits 1 naming
    each of its 4 preview states, and main_state turns it back into a tree the guard passes."""
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch) / "repo"
        (root / "site-src").mkdir(parents=True)
        shutil.copyfile(REPO_ROOT / "site-src/site.json", root / "site-src/site.json")
        shutil.copytree(REPO_ROOT / "site", root / "site", symlinks=True)
        # The guard takes the vendored HTML5 parser from the root it checks.
        shutil.copytree(REPO_ROOT / "tools/vendor", root / "tools/vendor", symlinks=True)
        model_draft_tree(root)
        result = run(root, "--main-guard")
        for phrase in ('sets "preview": true', "site/draft/ exists", "sets X-Robots-Tag", "carries a robots meta"):
            if result.returncode != 1 or phrase not in result.stdout:
                failures.append(f"draft model: --main-guard exit {result.returncode}, expected 1 printing {phrase!r} "
                                f"({result.stdout.strip()[:300]})")
        main_state(root)
        result = run(root, "--main-guard")
        if result.returncode != 0:
            failures.append(f"draft model: after main_state, --main-guard exit {result.returncode}, expected 0 "
                            f"({result.stdout.strip()[:300]})")
        # The model is idempotent: on a tree that already is the model, it adds no second X-Robots-Tag line (the
        # committed file's per-file rules carry their own, counted before the model runs).
        headers = root / "site/_headers"
        before = len(re.findall(r"x-robots-tag\s*:", headers.read_text(encoding="utf-8"), re.I))
        model_draft_tree(root)
        model_draft_tree(root)
        count = len(re.findall(r"x-robots-tag\s*:", headers.read_text(encoding="utf-8"), re.I))
        if count != before + 1:
            failures.append(f"draft model: modelled twice, site/_headers has {count} X-Robots-Tag lines, expected "
                            f"{before + 1}")
        # main_state strips the /* rule's X-Robots-Tag even when a comment line comes just before the pattern.
        main_state(root)
        headers.write_text(headers.read_text(encoding="utf-8").rstrip("\n")
                           + "\n\n# held out of indexes\n/*\n  X-Robots-Tag: noindex\n", encoding="utf-8")
        main_state(root)
        result = run(root, "--main-guard")
        if result.returncode != 0:
            failures.append(f"draft model: main_state left an X-Robots-Tag after a comment before /*, --main-guard "
                            f"exit {result.returncode} ({result.stdout.strip()[:300]})")
    return 4


def check_main_guard(failures: list[str]) -> int:
    """The main merge guard, --main-guard, on copies of site.json and site/ in main's controlled flag-off state, made
    from the committed tree and from the V2 draft model (guard_root): each GUARD_REFUSALS change exits 1 printing its
    problem (new behaviour), each GUARD_PASSES change exits 0, --main-guard with another option exits 1, and a copy
    without site/_headers exits 3, as the guard fails closed."""
    ran = 0
    for source in SOURCE_TREES:
        for name, change, phrase in GUARD_REFUSALS + tuple((n, c, None) for n, c in GUARD_PASSES):
            ran += 1
            with tempfile.TemporaryDirectory() as scratch:
                root = guard_root(Path(scratch), source)
                change(root)
                result = run(root, "--main-guard")
                expected = 0 if phrase is None else 1
                if result.returncode != expected or (phrase is not None and phrase not in result.stdout):
                    failures.append(f"main guard from {source}, {name}: exit {result.returncode}, expected {expected}"
                                    f"{'' if phrase is None else f' printing {phrase!r}'} "
                                    f"({result.stdout.strip()[:300]} {result.stderr.strip()[:200]})")
                output = result.stdout + result.stderr
                if "Traceback" in output or scratch in output or str(REPO_ROOT) in output:
                    failures.append(f"main guard from {source}, {name}: the output holds a stack trace or an absolute "
                                    f"path ({output.strip()[:300]})")
                for folder, _, files in os.walk(root / "site"):
                    for child in files:
                        os.chmod(Path(folder) / child, 0o644)
    with tempfile.TemporaryDirectory() as scratch:
        root = guard_root(Path(scratch))
        result = run(root, "--main-guard", "--check")
        if result.returncode != 1 or "takes no other option" not in result.stderr:
            failures.append(f"main guard, with --check: exit {result.returncode}, expected 1 ({result.stderr.strip()[:200]})")
        (root / "site/_headers").unlink()
        result = run(root, "--main-guard")
        if result.returncode != 3:
            failures.append(f"main guard, no site/_headers: exit {result.returncode}, expected 3 ({result.stderr.strip()[:200]})")
    # An entry under site/ the guard cannot read safely, or site/ itself when it cannot be listed, stops it with exit 3
    # and 1 line naming the repository path alone, never the absolute path of the root.
    for label, change, phrase in (
            ("a symbolic link page", lambda root: (root / "site/linked.html").symlink_to("index.html"),
             "build-site: site/linked.html is not a regular file"),
            *((("an unreadable folder", lambda root: ((root / "site/locked").mkdir(), (root / "site/locked").chmod(0)),
                "build-site: site/locked could not be listed (PermissionError)"),
               ("site/ that cannot be listed", lambda root: (root / "site").chmod(0),
                "build-site: site could not be listed (PermissionError)")) if UNREADABLE_CASES else ())):
        ran += 1
        with tempfile.TemporaryDirectory() as scratch:
            root = guard_root(Path(scratch))
            change(root)
            try:
                result = run(root, "--main-guard")
            finally:
                os.chmod(root / "site", 0o755)
                for folder, folders, _ in os.walk(root / "site"):
                    for child in folders:
                        os.chmod(Path(folder) / child, 0o755)
            output = result.stdout + result.stderr
            if (result.returncode != 3 or phrase not in result.stderr or result.stderr.count("\n") != 1
                    or scratch in output or "Traceback" in output):
                failures.append(f"main guard, {label}: exit {result.returncode}, expected 3 printing {phrase!r} in 1 "
                                f"line with no absolute path ({output.strip()[:300]})")
    return ran + 2


def check_guard_workflow(failures: list[str]) -> int:
    """.github/workflows/draft-guard.yml lists as its triggers every pull_request activity that can bring a change to
    main: opened, edited (a retarget onto main), reopened and synchronize, into main, and each push to main (so
    tools/ci-status.sh, which insists on Draft guard, can read a push to main green). The triggers ask GitHub for a
    run and do not guarantee one: for example, GitHub starts no run for a head commit whose message carries a skip
    marker, and no new run for a pull request whose merge with main has conflicts. Its job is named Draft guard
    (the name tools/ci-status.sh insists on and branch protection must require) and runs exactly
    python3 -I tools/build-site.py --main-guard."""
    text = (REPO_ROOT / ".github/workflows/draft-guard.yml").read_text(encoding="utf-8")
    trigger = re.search(r"^on:\n  pull_request:\n    types: \[([^\]\n]*)\]\n    branches:\n      - main\n"
                        r"  push:\n    branches:\n      - main\n\n", text, re.M)
    if trigger is None or set(trigger.group(1).replace(" ", "").split(",")) != {"opened", "edited", "reopened",
                                                                                   "synchronize"}:
        failures.append("guard workflow: the trigger is not pull_request into main with types opened, edited, "
                        "reopened and synchronize, and push to main")
    if not re.search(r"^  guard:\n    name: Draft guard\n", text, re.M):
        failures.append("guard workflow: the guard job is not named Draft guard")
    if text.count("run: python3 -I tools/build-site.py --main-guard\n") != 1 or re.search(r"^\s*(if|continue-on-error):",
                                                                                           text, re.M):
        failures.append("guard workflow: the step does not run the main guard exactly once, unconditionally")
    return 3


def main() -> int:
    failures: list[str] = []
    ran = 0
    code = subprocess.run([sys.executable, "-I", str(GENERATOR), "--check"], capture_output=True, text=True).returncode
    ran += 1
    if code != 0:
        failures.append(f"this repository: --check exit {code}, expected 0")
    for tool in (GENERATOR, REPO_ROOT / "tools" / "check-inline-code.py"):
        ran += 1
        if hashlib.sha256(module_switch(tool).encode("utf-8")).hexdigest() != SWITCH_SHA256:
            failures.append(f"{tool.name}: SCHEME_SWITCH is not the 7.33 switch of the 1.6.0 reference pages")
    # Every reader holds the same inert set, and it holds every element the install gate hides for its content.
    ran += 1
    inline = set(load_module(REPO_ROOT / "tools" / "check-inline-code.py").INERT_ELEMENTS)
    hiding = set(GATE.HIDING_ELEMENTS)
    if not load_module(GENERATOR).INERT_TAGS == INERT == inline >= hiding:
        failures.append("INERT_TAGS, check-inline-code.py's INERT_ELEMENTS and INERT here differ, or leave out an element "
                        "of check-install-page.py's HIDING_ELEMENTS")
    ran += check_version_literals(failures)
    ran += check_case_groups_called(failures)
    ran += check_refusals(failures)
    ran += check_source_refusals(failures)
    ran += check_source_passes(failures)
    ran += check_rail_reader(failures)
    ran += check_unreadable(failures)
    ran += check_input_refusals(failures)
    ran += check_input_passes(failures)
    ran += check_reference_reader(failures)
    ran += check_parser_entrances(failures)
    ran += check_config_override(failures)
    ran += check_line_writer(failures)
    ran += check_root_files(failures)
    ran += check_page_path_rules(failures)
    ran += check_refusal_before_write(failures)
    ran += check_unreadable_reader(failures)
    ran += check_helper_reader(failures)
    ran += check_page_rules(failures)
    ran += check_source_positions(failures)
    ran += check_scheme_validation(failures)
    ran += check_inert_validation(failures)
    ran += check_inner_about_rows(failures)
    ran += check_label_count(failures)
    ran += check_value_signs(failures)
    ran += check_about_block(failures)
    ran += check_uppercase_selectors(failures)
    ran += check_uppercase_memory(failures)
    ran += check_about_spacing(failures)
    ran += check_generator_header(failures)
    ran += check_nav_hidden(failures)
    ran += check_project_name(failures)
    ran += check_generator_about(failures)
    ran += check_about_source(failures)
    ran += check_about_reader(failures)
    ran += check_specification_digest(failures)
    ran += check_clean_build(failures)
    ran += check_staged_build(failures)
    ran += check_install_routes(failures)
    ran += check_moved_pages(failures)
    ran += check_not_found_page(failures)
    ran += check_home_tiles(failures)
    ran += check_stated_count(failures)
    ran += check_footer(failures)
    ran += check_favicon(failures)
    ran += check_icons(failures)
    ran += check_logo_set(failures)
    ran += check_release_flip(failures)
    ran += check_release_placeholder(failures)
    ran += check_release_near_placeholder(failures)
    ran += check_release_version_mismatch(failures)
    ran += check_disclosure_states(failures)
    ran += check_verify_page_pin(failures)
    ran += check_committed_render(failures)
    ran += check_licence_page_and_signature(failures)
    ran += check_check_mode(failures)
    ran += check_output_links(failures)
    ran += check_downloads_links(failures)
    ran += check_absent_input_folders(failures)
    ran += check_unsearchable_input_folder(failures)
    ran += check_hosted_static_missing(failures)
    ran += check_promotion_build(failures)
    ran += check_preview_rows(failures)
    ran += check_promotion_rows(failures)
    ran += check_provisional_refusal(failures)
    ran += check_template_digest(failures)
    ran += check_main_guard(failures)
    ran += check_vendor(failures)
    ran += check_vendor_pin(failures)
    ran += check_parser_child(failures)
    ran += check_draft_parser_rows(failures)
    ran += check_draft_model(failures)
    ran += check_guard_workflow(failures)
    if failures:
        print("test-build-site: failures:")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print(f"test-build-site: all {ran} cases passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
