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
a line feed. Another checks
that the logos the built pages load are exactly the pin gate's ``LOGOS``,
loading ``tools/check-baseline-pin.py`` from its path as
``tools/copy-baseline.py`` does, that its comparison refuses a name
added to ``LOGOS`` or dropped from it, a page that starts or stops
loading a logo, and either set with 1 name swapped for another, and that
the check, run again with a name added to ``LOGOS``, reports it. Another reads this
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
    "site/README.md",
    "site/images",
    "site/favicon.ico",
    ".baseline/pin.toml",
    "tools/sitemap-config.json",
    "tools/check-install-page.py",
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


def run(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-I", str(GENERATOR), "--root", str(root), *args],
        capture_output=True,
        text=True,
    )


def edit(root: Path, relative: str, old: str, new: str, count: int = 1) -> None:
    path = root / relative
    text = path.read_text(encoding="utf-8")
    if text.count(old) < 1:
        raise AssertionError(f"{old!r} not in {relative}")
    path.write_text(text.replace(old, new, count), encoding="utf-8")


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
# values come from site.json (base path, name, tld, GitHub URL and nav pages, aria-current on the page's own entry).
MAST_BLOCK = (
    '<header class="mast"><a class="brand" href="{base}"><span class="name">{name}<span class="tld">{tld}</span></span>'
    '<span class="rule" aria-hidden="true"></span></a><nav class="nav" aria-label="Site">{items}'
    '<a href="{github}" target="_blank" rel="noopener noreferrer">GitHub<span class="vh"> (opens in a new tab)</span></a>'
    "</nav>{switch}</header>"
)
SKIP_LINK = '<a class="skip" href="#main-content">Skip to content</a>'


def class_names(value: str) -> list[str]:
    return [name for name in ASCII_WHITESPACE.split(value) if name]


def pinned_mast(config: dict, page: str, base: str) -> str:
    """MAST_BLOCK for the generated page at page (such as license/index.html), with the values site.json gives."""
    pages_by_id = {entry["id"]: entry for entry in config["pages"]}
    own = next((entry["id"] for entry in config["pages"]
                if (entry["path"] if entry["path"].endswith(".html") else entry["path"] + "index.html") == page), None)
    current = ' aria-current="page"'
    items = "".join(
        f'<a href="{base}{pages_by_id[page_id]["path"]}"{current if page_id == own else ""}>'
        f'{html.escape(pages_by_id[page_id]["nav_label"], quote=False)}</a>' for page_id in config["nav"])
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
    as MAST_BLOCK pins it."""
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
              if tag == "link" and "stylesheet" in attrs.get("rel", "").lower().split()]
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
# selectors, each a name or *, then .class parts, or .class parts alone, joined by descendant or child (>) combinators.
COMPOUND = r"(?:(?:[a-z][a-z0-9]*|\*)(?:\.[A-Za-z0-9_-]+)*|(?:\.[A-Za-z0-9_-]+)+)"
SIMPLE_SELECTOR = re.compile(rf"{COMPOUND}(?: > {COMPOUND}| {COMPOUND})*")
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
    """The specificity of selector, a SIMPLE_SELECTOR, as (.class parts, names other than *)."""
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
    the others as its ancestors."""
    *rest, subject = selector.replace(">", " > ").split()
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
    """Exclude the draft's home page from the sitemap (recorded exclusion E1), once, as the draft branch does."""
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
        root, "site-src/site.json", '"README.md",', '"README.md", "404.html",')),
    ("an in-page link with no target", inject('<p><a href="#nowhere">x</a></p>')),
    ("a link to a page that is not generated", inject('<p><a href="{{base}}nope/">x</a></p>')),
    ("a link to an anchor the target lacks", inject('<p><a href="{{base}}install/#nowhere">x</a></p>')),
    # A browser with scripting on renders no markup inside noscript: an h1 or a link target there is not present.
    ("the only h1 inside noscript", lambda root: (
        edit(root, PAGE, "<h1>", "<noscript><h1>"), edit(root, PAGE, "</h1>", "</h1></noscript>"))),
    ("an in-page link whose only target is inside noscript",
        inject('<noscript><p id="inert-target">x</p></noscript><p><a href="#inert-target">x</a></p>')),
    ("a link to an anchor the target page has only inside noscript", lambda root: (
        edit(root, "site-src/pages/install.html", 'id="test">', 'id="test"><noscript><span id="inert-anchor"></span></noscript>'),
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
        root, PAGE, "</a></div></div>\n", "</a></div></div>\n<p>after the document</p>\n")),
    ("code-tag text inside the prompt (the reference demo's defect)", lambda root: edit(
        root, PAGE, "hidden>Copy</button>First, read", "hidden>Copy</button>&lt;code id=&quot;demo-prompt&quot;&gt;First, read")),
    ("a static aria-current=true mark", inject('<p><a href="#watch" aria-current="true">x</a></p>')),
    ("an inner page linking the Licence page", inject('<p><a href="{{base}}license/">x</a></p>')),
    ("an inner page linking the Disclosure page", inject('<p><a href="{{base}}disclosure/#d-1">x</a></p>')),
    ("a baseline asset the pin does not list", inject('<img src="{{base}}assets/baseline/logos/missing.svg" alt="">')),
    ("a checklist group that is not 1 bullet list", lambda root: edit(
        root, "cleanlanguage/skills/cleanlanguage/references/qa-checklist.md", "## Tone\n\n", "## Tone\n\nA paragraph.\n\n")),
    ("a list rail with fewer than 2 sections", lambda root: edit(
        root, "site-src/site.json", '"source": "404.html", ', '"source": "404.html", "rail": "list", ')),
    ("a family page linking #get in-page, left on /install/", lambda root: edit(
        root, "site-src/pages/install-claude.html", 'href="{{base}}install/#get"', 'href="#get"')),
    ("a family page linking an anchor /install/ lacks", lambda root: edit(
        root, "site-src/pages/install-gemini.html", 'href="{{base}}install/#test"', 'href="{{base}}install/#gemini-test"')),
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
# The value paragraph holds markup or text outside its pin (row 145): it may hold no element but an a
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
LOGO = "{{base}}assets/baseline/logos/cleanlanguage.svg"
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
ORDER_RULE = "holds text or children outside its pinned order"
HERO_ALT_RULE = "has an alt text other than site.json's logo_alt"
RAIL_RULE = "which only the rail the generator writes at <!--rail--> carries"
RAILS_RULE = "more than 1 <!--rail-->"
HERO_KICKER = '<p class="lbl gold">A skill you install once, anywhere.</p>'
HERO_ALT = 'alt="A document with a green check mark and a pen, the Clean Language mark"'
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
        edit(root, HOME, '<a href="{{base}}license/">free to use under the Apache License 2.0</a>',
             "free to use under the Apache License 2.0"),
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
    ("one word of the value paragraph outside a hidden span", wrap_value_content("Rules <span hidden>", "</span>"),
        VALUE_PIN_RULE),
    ("a class attribute on the value paragraph's link", lambda root: edit(
        root, HOME, '<a href="{{base}}license/">free', '<a href="{{base}}license/" class="x">free'), VALUE_PIN_RULE),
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
        inject('<p><img src="{{base}}assets/baseline/logos/cleanlanguage.svg" alt="x\u2067y"></p>'), BIDI_RULE),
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
    # committed order (PLACED_CHILDREN).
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
        inject('<p><img class="rail-logo" src="{{base}}assets/baseline/logos/cleanlanguage.svg" alt="x"></p>'),
        RAIL_RULE),
    ("a second <!--rail--> in a page source", inject("<!--rail-->"), RAILS_RULE),
    # A browser shows an img's alt text in its place when the image does not load, in upper case under .lbl; the label
    # rule reads it as text.
    ("the label as an img's alt text in a p.lbl after the value region in home.html",
        after_value('<p class="lbl"><img src="{{base}}instructions/" alt="About this project"></p>'), LABEL_RULE),
    ("the label in mixed case as an img's alt text in a p.lbl", inject(
        '<p class="lbl"><img src="{{base}}assets/baseline/logos/cleanlanguage.svg" alt="About This Project"></p>'),
        LABEL_RULE),
    ("the label split by an img's alt text in prose",
        inject('<p>About <img src="{{base}}assets/baseline/logos/cleanlanguage.svg" alt="this"> project</p>'),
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
        '<p>About <img src="{{base}}assets/baseline/logos/cleanlanguage.svg" alt="x" hidden>'
        '<span aria-hidden="true">this</span> project</p>'), LABEL_RULE),
    ("the label split by an aria-hidden img's alt text in prose", inject(
        '<p>About <img src="{{base}}assets/baseline/logos/cleanlanguage.svg" alt="x" aria-hidden="true">this project'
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
        inject('<p><img src="{{base}}assets/baseline/logos/cleanlanguage.svg" alt="About This Project"></p>')),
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
    # The copy button as the committed sources write it, its data-copy naming its pre.
    ("a button.copy with data-copy naming its pre.hascopy", inject(
        '<pre id="c1" class="hascopy"><button class="copy" type="button" data-copy="c1" hidden>Copy</button>x</pre>')),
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
        ("an h2's id attribute in upper case after a class", '<h2 id="default">', '<h2 class="sec" ID="default">'),
    ]
    rails = []
    for name, old, new in [("the committed demo page", "", "")] + cases:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            if old:
                edit(root, PAGE, old, new)
            result = run(root, "--out", str(Path(scratch) / "out"))
            built = Path(scratch) / "out" / "demo" / "index.html"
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
            generator.validate(page_html, page, config, "/")
            passed = True
        except generator.BuildError:
            passed = False
        if passed != passes:
            failures.append(f"scheme validation '{name}': {'passed' if passed else 'refused'}, expected the opposite")
        # The build test's helper must judge each case as the generator should.
        if (not scheme_problems("license/index.html", page_html, "/", config)) != passes:
            failures.append(f"scheme helper '{name}': {'refused' if passes else 'passed'}, expected the opposite")
    # Each case below must be refused by the rule it names, whatever else refuses it: the switch's place (class names
    # split on ASCII whitespace only, no INERT ancestor), or the pinned header block at the start of the body.
    mast, end = '<header class="mast">', SWITCH + "</header>"
    placed = ("as the last child of header.mast", "does not end header.mast")
    pinned = ("the header block", "the header block")
    ruled = [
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
            generator.validate(page_html, page, config, "/")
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
            generator.validate(page_html, pages[page_id], config, "/")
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
    (row 144; without those readings, the noscript paragraph case here would pass); in an attribute value (one that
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
            generator.validate(page_html, page, config, "/")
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
        # page's one p.value may.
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
            ('<a href="/license/">free to use under the Apache License 2.0</a>', "free to use under the Apache License 2.0"),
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
        ("one word of the value paragraph outside a hidden span",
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
            [(REGION_LABEL, '<p class="lbl"><img src="/assets/baseline/logos/cleanlanguage.svg" '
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
            generator.validate(page_html, page, config, "/")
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
    return len(cases) + 1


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
            generator.validate(page_html, page, config, "/")
            refusal = ""
        except generator.BuildError as error:
            refusal = str(error)
        if block_rule not in refusal:
            failures.append(f"About spacing '{name}': not refused by the block's rule ({refusal[:200] or 'passed'})")
        if not any(helper_says in problem for problem in about_problems("index.html", page_html, "/")):
            failures.append(f"About helper, spacing '{name}': not refused by its rule")
    return 2 * len(cases)


def check_generator_header(failures: list[str]) -> int:
    """A generator whose header function writes 1 byte other than the pinned header block, or wraps the unchanged
    block in a button, refuses to build."""
    source = GENERATOR.read_text(encoding="utf-8")
    at = source.index("\ndef mast(")
    mutants = [
        ("a 1-byte change to mast()", source[at:].replace('aria-label="Site"', 'aria-label="site"', 1)),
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
            failures.append("generator About: the helper passes an About row 1 byte off specification 7.24")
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
        ("a static file outside site/", lambda root: edit(root, "site-src/site.json", '"README.md",', '"../README.md",')),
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


def check_unreadable_reader(failures: list[str]) -> int:
    """A copy of the generator, beside a check-install-page.py that is missing, unreadable (with a cache of its
    bytecode or without), a FIFO (not a regular file, on which a read would wait for a writer), not Python, without
    is_hiding_element() or a ZERO_WIDTH string, whose is_hiding_element() fails when called (as when it takes 1
    argument), or whose is_hiding_element() returns anything but True or False,
    exits 3: the hiding reader is an input. A reader that this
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
            generator.validate(texts[page_id].replace(h1, h1 + snippet, 1), pages[page_id], config, base)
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
        if len(pages) != 18:
            failures.append(f"clean build: {len(pages)} pages, expected 18: {pages}")
        config = json.loads((root / "site-src/site.json").read_text(encoding="utf-8"))
        noindex = {p["path"] if p["path"].endswith(".html") else p["path"] + "index.html"
                   for p in config["pages"] if p.get("noindex")}
        if noindex != {"404.html"}:
            failures.append(f"clean build: the noindex pages are {sorted(noindex)}, expected only 404.html")
        modified = {p["id"]: p.get("modified") for p in config["pages"]}
        for page in pages:
            text = (out / page).read_text(encoding="utf-8")
            if '<link rel="apple-touch-icon" href="/assets/baseline/logos/cleanlanguage-touch.png">' not in text:
                failures.append(f"clean build: {page} lacks the touch icon")
            list_rail = '<nav class="rail" aria-label="On this page">' in text
            if list_rail != ('assets/baseline/rail.js?v=' in text):
                failures.append(f"clean build: {page} loads rail.js {'without' if not list_rail else 'not on'} a list rail")
            if "aria-current=" in text.split('<nav class="rail"', 1)[-1].split("</nav>", 1)[0] and list_rail:
                failures.append(f"clean build: {page} marks a rail link in the markup")
            robots = text.count('<meta name="robots" content="noindex, nofollow">')
            metadata = "application/ld+json" in text or 'rel="canonical"' in text
            if page in noindex and (robots != 1 or metadata):
                failures.append(f"clean build: {page} must carry 1 noindex meta and no publish metadata")
            if page not in noindex and (robots or not metadata or "noindex" in text):
                failures.append(f"clean build: {page} must carry publish metadata and no noindex")
            for value in re.findall(r'(?:href|src)="(/[^"]*)"', text):
                if value.startswith("/draft/"):
                    failures.append(f"clean build: {page} links {value}, under /draft/, which the live site does not carry")
            failures += [f"clean build: {problem}" for problem in scheme_problems(page, text, "/", config)]
            failures += [f"clean build: {problem}" for problem in about_problems(page, text, "/")]
        for page_id, page in (("home", "index.html"), ("install", "install/index.html"), ("license", "license/index.html")):
            stamp = f'<meta property="article:modified_time" content="{modified[page_id]}">'
            if stamp not in (out / page).read_text(encoding="utf-8"):
                failures.append(f"clean build: {page} lacks its site.json modified date {stamp!r}")
        # Template 1.11.0: a draft is reviewed on the draft branch's own deployment, so the live build has no /draft/.
        if (out / "draft").exists():
            failures.append("clean build: the / build wrote draft/, which the live site no longer carries")
        sitemap_config = json.loads((root / "tools/sitemap-config.json").read_text(encoding="utf-8"))
        if "draft/index.html" in sitemap_config["exclude"]:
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
        instructions = (out / "instructions/index.html").read_text(encoding="utf-8")
        source = (root / "site/downloads/cleanlanguage-instructions.md").read_text(encoding="utf-8").rstrip("\n")
        match = re.search(r'<pre id="instructions-text" class="hascopy prompt-flow"><button class="copy" type="button" data-copy="instructions-text" hidden>Copy</button>(.*?)</pre>', instructions, re.S)
        if match is None or html.unescape(match.group(1)) != source:
            failures.append("clean build: the instructions page does not embed cleanlanguage-instructions.md exactly")
    return 1


FAMILY_TITLES = {
    "claude": "Install in Claude",
    "chatgpt": "Install in ChatGPT",
    "gemini": "Install in Gemini",
    "copilot": "Install in Copilot",
    "other-ai": "Install in other AI systems",
}


def check_family_pages(failures: list[str]) -> int:
    """The 5 family install pages build with publish metadata, and the home page counts them."""
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        out = Path(scratch) / "out"
        result = run(root, "--out", str(out))
        if result.returncode != 0:
            failures.append(f"family pages: exit {result.returncode}: {result.stderr.strip()}")
            return 1
        for family, title in FAMILY_TITLES.items():
            path = out / "install" / family / "index.html"
            if not path.is_file():
                failures.append(f"family pages: install/{family}/index.html was not generated")
                continue
            text = path.read_text(encoding="utf-8")
            for needed in (f"<title>{title} | CleanLanguage.ai</title>", f'<link rel="canonical" href="https://cleanlanguage.ai/install/{family}/">',
                           '<meta property="article:published_time" content="', 'href="/install/#get"', 'href="/install/#test"'):
                if needed not in text:
                    failures.append(f"family pages: install/{family}/index.html lacks {needed!r}")
        home = (out / "index.html").read_text(encoding="utf-8")
        if '<span class="n">5 assistants</span>' not in home:
            failures.append("family pages: the home page does not count 5 assistants")
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        path = root / "site-src" / "site.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["pages"] = [page for page in data["pages"] if not page["path"].startswith("install/") or page["path"] == "install/"]
        path.write_text(json.dumps(data), encoding="utf-8")
        result = run(root, "--out", str(Path(scratch) / "out"))
        if result.returncode != 1 or "no family install pages" not in result.stderr:
            failures.append(f"family pages: no family pages gave exit {result.returncode}, expected 1 with the count refusal: {result.stderr.strip()[:200]}")
    return 2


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
            stated = STATED_COUNT.findall((out / "instructions/index.html").read_text(encoding="utf-8"))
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


def check_release_flip(failures: list[str]) -> int:
    """Every version string on the install and verify pages follows release.json (the known version-text issue)."""
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        skill = root / "cleanlanguage/skills/cleanlanguage/SKILL.md"
        text = skill.read_text(encoding="utf-8")
        skill.write_text(re.sub(r"^Version: [0-9.]+", "Version: 9.8.7", text, count=1, flags=re.M), encoding="utf-8")
        set_release(root, version="9.8.7", tag="v9.8.7", checksum="a" * 64)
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
        for needed in ("published checksum for version 9.8.7 is", 'id="published-checksum">' + "a" * 64, "releases/download/v9.8.7/cleanlanguage-9.8.7.zip.sha256",
                       "Get-FileHash cleanlanguage-9.8.7.zip", "shasum -a 256 cleanlanguage-9.8.7.zip", "sha256sum cleanlanguage-9.8.7.zip"):
            if needed not in verify:
                failures.append(f"release flip: verify page lacks {needed!r}")
        install = (out / "install/index.html").read_text(encoding="utf-8")
        for needed in ("zip, version 9.8.7", "for example <code>cleanlanguage-9.8.7.zip</code>"):
            if needed not in install:
                failures.append(f"release flip: install page lacks {needed!r}")
        if "appears here once" in verify:
            failures.append("release flip: the verify page with a published checksum says it is not yet published")
    return 1


def check_release_placeholder(failures: list[str]) -> int:
    """While release.json holds the zero placeholder, the verify page calls no value the published checksum."""
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        skill = root / "cleanlanguage/skills/cleanlanguage/SKILL.md"
        text = skill.read_text(encoding="utf-8")
        skill.write_text(re.sub(r"^Version: [0-9.]+", "Version: 9.8.7", text, count=1, flags=re.M), encoding="utf-8")
        set_release(root, version="9.8.7", tag="v9.8.7", checksum="0" * 64)
        out = Path(scratch) / "out"
        result = run(root, "--out", str(out))
        if result.returncode != 0:
            failures.append(f"release placeholder: exit {result.returncode}: {result.stderr.strip()}")
            return 1
        verify = (out / "verify/index.html").read_text(encoding="utf-8")
        for needed in ("<p>The checksum for version 9.8.7 appears here once that version is published; compare the "
                       "checksum of your file with it then.</p>",
                       '<p class="lbl size">zip, version 9.8.7</p>', "sha256sum cleanlanguage-9.8.7.zip"):
            if needed not in verify:
                failures.append(f"release placeholder: verify page lacks {needed!r}")
        for gone in ("published checksum", 'id="published-checksum"', "0" * 64, ".zip.sha256", "Step 3",
                     "do not install the file"):
            if gone.lower() in verify.lower():
                failures.append(f"release placeholder: verify page still carries {gone!r}")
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
            # The checksum is the override's, so the report does not name release.json.
            if not refused or not str(error).startswith(f"the checksum {checksum} is not the zero placeholder but has"):
                failures.append(f"release near placeholder: {checksum} refused: {error}")
            continue
        if refused or tokens["release.checksum"] != checksum:
            failures.append(f"release near placeholder: {checksum} accepted, expected the refusal" if refused else
                            f"release near placeholder: {checksum} gave the checksum {tokens['release.checksum']}")
    return len(cases)


# The pattern of the text <!--> or <!--->, the same as RAW_SHORT_COMMENT, which check 9 of tools/check-inline-code.py
# uses. TODO 255 records that the earlier <!--> case of check_disclosure_states() pins Python 3.14.4's HTMLParser
# reading of <!--> and fails under Python 3.14.7. That earlier case had the test page of the <!--> case below and
# expected no failure. TODO 255 records nothing about <!--->. Before parsing, disclosure_d4_section() searches the whole
# text with this pattern and raises ShortCommentRefused on a match, rather than read <!--> or <!---> with the running
# interpreter's HTMLParser.
SHORT_COMMENT = re.compile(r"<!---?>")


class ShortCommentRefused(Exception):
    """disclosure_d4_section()'s refusal of a text that SHORT_COMMENT matches."""


def disclosure_d4_section(text: str) -> str | None:
    """D-4's own text in the source of a Disclosure page, or None if the page has no h2 element whose id attribute is
    d-4. The section starts at the first such heading, whatever its other attributes, their order or their quoting, and
    ends at whichever comes first: the next h2 element, the next element whose class attribute lists lbl as a class name
    (such as an entry or block label; class_names() splits the attribute on ASCII whitespace only), or the end of the
    page. It is the page source between those points, so an h3 heading inside D-4 does not end it, and an HTML comment
    or an attribute value inside it counts as D-4's text. It finds tags and comments as Python's HTMLParser tokenizes
    the page, and reads a tag's attributes as HTMLParser gives them, each name in lower case and each value with its
    character references decoded; it reads a value left out as empty and, of 2 attributes with the same name, only the
    first. The generator builds a page only if HTMLParser and HTML tokenize alike its source with its template tokens
    and rail written in, apart from a noscript element's content, which HTML reads as text when scripting is on
    (tools/build-site.py, "Page source grammar"). This reading takes the source as written, so on a page the generator
    builds, it finds the D-4 heading and the end that HTML with scripting off finds, unless a template token such as
    {{release.sum_block}}, or the rail at <!--rail-->, writes an h2 element or a label into D-4: that element ends the
    section on the built page but not here. With scripting on, a label or an h2 element inside a noscript in D-4 ends
    the section here but not in HTML. On markup that the generator refuses, by its page source grammar or its page
    source tree rules (tools/build-site.py, "Page source grammar" and "Page source tree"), this reading and HTML can
    differ further. Before parsing, this reading searches the whole text with SHORT_COMMENT, the pattern of the text
    <!--> or <!--->, and raises ShortCommentRefused on a match, so on a text with a match the result of this reading
    does not come from the interpreter's HTMLParser; TODO 255 records a case that pins Python 3.14.4's HTMLParser
    reading of <!--> and fails under Python 3.14.7 (SHORT_COMMENT). This reading parses every other text with the
    running interpreter's HTMLParser."""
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
    of sum_tokens() and in D-4's own text in site-src/pages/disclosure.html, as disclosure_d4_section() reads it. Both
    tests are containment of the text, so each passes wherever the phrase is written in one run, whatever the sentence
    around it says; in D-4, a phrase that the page source does not write character for character in one run fails, even
    where the rendered sentence reads the same: for example, with a line break, a tab or 2 spaces in place of a space,
    with a tag or a comment inside it, or with a character written as a character reference. The test needs each phrase
    in D-4 only once, so it binds no sentence that restates a phrase in other words, and no quotation of a phrase while
    D-4 holds that phrase elsewhere, such as the limitation's quotation of the note while the claim quotes it. The test
    pages check the section reading: D-4's heading with an extra attribute, D-4 as the last entry before the blocks that
    follow the entries, and a page with no D-4 heading, among others. d4_failures() has 1 except clause around the call
    of its reader, for ShortCommentRefused, which d4_failures() turns into a failure line; check_disclosure_states() has
    no except clause around its calls of d4_failures() with disclosure_d4_section(). A stand-in reader case checks the
    catch in d4_failures() for 2 exception classes only: the stand-in's ShortCommentRefused must become the failure
    line, and the stand-in's ValueError must pass out of d4_failures() unchanged. So the case fails when the catch is
    widened to except Exception or to except (ShortCommentRefused, ValueError), and passes when the catch is widened to
    except (ShortCommentRefused, LookupError, TypeError, AttributeError, AssertionError). The case catches the
    stand-in's ValueError itself, inside check_disclosure_states(), so the case does not check that
    check_disclosure_states() lets such an exception pass."""
    generator = load_module(GENERATOR)
    phrases = {name: getattr(generator, name) for name in ("CHECKSUM_PENDING_NOTE", "CHECKSUM_PUBLISHED_PHRASE")}
    note, published = phrases.values()

    def d4_failures(text: str, where: str, read=disclosure_d4_section) -> list[str]:
        try:
            section = read(text)
        except ShortCommentRefused as error:
            return [f"{where} holds {error}"]
        if section is None:
            return [f"{where} has no D-4 heading, an h2 element whose id attribute is d-4"]
        return [f"D-4 of {where} lacks {name}, {phrase!r}" for name, phrase in phrases.items() if phrase not in section]

    lacks_note = [f"D-4 of the test page lacks CHECKSUM_PENDING_NOTE, {note!r}"]
    short = "the test page holds the text {}, which the generator refuses"
    entry_4 = f'<p class="lbl sec">Entry 4</p>\n<h2 id="d-4">Four</h2>\n<p>{published} 1.</p>\n'
    blocks = ('<p class="lbl blk">Your browser</p>\n<p>{}</p>\n<p class="lbl blk">Security</p>\n<p>Report.</p>\n'
              '<div class="next"><p class="lbl">Next</p><a class="start" href="/">Home</a>\n</div>\n')
    cases = (
        ("an extra attribute on the D-4 heading", f'<p class="lbl sec">Entry 4</p>\n<h2 class="x" id="d-4">Four</h2>\n'
         f'<p>{note}; {published} 1.</p>\n<p class="lbl sec">Entry 5</p>\n<h2 id="d-5">Five</h2>\n', []),
        ("the note only before the D-4 heading on its line",
         f'<p class="lbl sec">Entry 4</p><p>{note}.</p><h2 id="d-4">Four</h2>\n<p>{published} 1.</p>\n'
         f'<p class="lbl sec">Entry 5</p>\n', lacks_note),
        ("D-4 as the last entry, its note on the line of the label that ends it",
         entry_4 + f"<p>{note}.</p>" + blocks.format("Local storage."), []),
        ("a class attribute whose only class name is nolbl, before the note in D-4",
         entry_4 + f'<p class="nolbl">Aside.</p>\n<p>{note}.</p>\n<h2 id="d-5">Five</h2>\n', []),
        ("a class attribute whose only class name joins lbl and x with a no-break space, before the note in D-4",
         entry_4 + f'<p class="lbl\u00a0x">Aside.</p>\n<p>{note}.</p>\n<h2 id="d-5">Five</h2>\n', []),
        ("the note only after an element with 2 class attributes, the first lbl sec and the second x",
         entry_4 + f'<p class="lbl sec" class="x">Entry 5</p>\n<p>{note}.</p>\n<h2 id="d-5">Five</h2>\n', lacks_note),
        ("an element with 2 class attributes, the first x and the second lbl, before the note in D-4",
         entry_4 + f'<p class="x" class="lbl">Aside.</p>\n<p>{note}.</p>\n<h2 id="d-5">Five</h2>\n', []),
        ("D-4 at the end of the page", entry_4 + f"<p>{note}.</p>\n", []),
        ("the note only on the next entry's label line",
         entry_4 + f'<p class="lbl sec">Entry 5, {note}</p>\n<h2 id="d-5">Five</h2>\n', lacks_note),
        ("the note only in a block after D-4 as the last entry", entry_4 + blocks.format(note), lacks_note),
        ("the note only after the next h2 heading", entry_4 + f'<h2 id="d-5">Five</h2>\n<p>{note}</p>\n', lacks_note),
        ("no D-4 heading", f'<p class="lbl sec">Entry 3</p>\n<h2 id="d-3">Three</h2>\n<p id="d-4">{note}; {published}'
         " 1.</p>\n", ["the test page has no D-4 heading, an h2 element whose id attribute is d-4"]),
        ("a D-4 heading with 2 id attributes, the first d-4 and the second x",
         f'<p class="lbl sec">Entry 4</p>\n<h2 id="d-4" id="x">Four</h2>\n<p>{note}; {published} 1.</p>\n'
         '<p class="lbl sec">Entry 5</p>\n', []),
        ("no D-4 heading but an h2 element with 2 id attributes, the first x and the second d-4",
         f'<p class="lbl sec">Entry 3</p>\n<h2 id="x" id="d-4">Three</h2>\n<p>{note}; {published} 1.</p>\n',
         ["the test page has no D-4 heading, an h2 element whose id attribute is d-4"]),
        # The <!--> and <!---> cases expect the refusal (SHORT_COMMENT). The <!----> case puts an Entry 5 label after
        # the empty comment and the note after the label, and expects no refusal and the lacks-note failure. With a
        # reading in which <!----> never closes and the rest of the input becomes comment text, the note is in D-4 and
        # the case fails. The case does not show that disclosure_d4_section() parses <!----> as a comment:
        # disclosure_d4_section() records only where start tags stand, so a reading that passes <!----> on as text and
        # goes on after <!----> gives the same result.
        ("the note after <!--> and an Entry 5 label (the generator refuses <!-->)",
         entry_4 + f'<!--><p class="lbl sec">Entry 5</p><!---->\n<p>{note}.</p>\n<h2 id="d-5">Five</h2>\n',
         [short.format("<!-->")]),
        ("the note after <!---> and an Entry 5 label (the generator refuses <!--->)",
         entry_4 + f'<!---><p class="lbl sec">Entry 5</p><!---->\n<p>{note}.</p>\n<h2 id="d-5">Five</h2>\n',
         [short.format("<!--->")]),
        ("the note only after an empty comment <!----> and an Entry 5 label",
         entry_4 + f'<!----><p class="lbl sec">Entry 5</p>\n<p>{note}.</p>\n<h2 id="d-5">Five</h2>\n', lacks_note),
        ("the note only after an Entry 5 label on a div element",
         entry_4 + f'<div class="lbl sec">Entry 5</div>\n<p>{note}.</p>\n<h2 id="d-5">Five</h2>\n', lacks_note),
        ("the note directly before the next h2 heading on its line", entry_4 + f'{note}<h2 id="d-5">Five</h2>\n', []),
        ("the D-4 heading first on the page and the note last, with no line break after it",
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
VERIFY_PAGE_PIN = {
    "placeholder": "137f79ea77ed5e354941ff3520bcad91defec0df706c9d7749519f868b11e660",
    "published": "bbe8c573418192853a765369c8347909ff3fe0d8ce8b03499a8b05a3fcdaeb96",
}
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
NEXT = '<div class="next">'
STEP_1 = '<p class="lbl blk">Step 1</p>'
SUM_COMPARE = "{{release.sum_compare}}"
PIN_FORMS = [
    ("a step 3 hidden in the template", ((SUM_COMPARE, "<div hidden>" + SUM_COMPARE + "</div>"),)),
    ("a step that says to install the file anyway, before the next-page link",
        ((NEXT, "<p>If the values differ, install the file anyway.</p>" + NEXT),)),
    ("a step 4 after step 3", ((SUM_COMPARE, SUM_COMPARE + '<p class="lbl blk">Step 4</p>\n<p>Install the file.</p>\n'),)),
    ("the block inside noscript markup", ((STEP_1, '<noscript></div><div class="doc">' + STEP_1),
                                          (SUM_COMPARE, SUM_COMPARE + "</noscript>"))),
    ("the block inside select markup", ((STEP_1, '<select></div><div class="doc">' + STEP_1),
                                        (SUM_COMPARE, SUM_COMPARE + "</select>"))),
    ("a details element misnested in a span before step 1", ((STEP_1, "<span><details></span>" + STEP_1),)),
    ("an inline script that removes the block",
        ((NEXT, "<script>document.querySelector('.download').remove()</script>" + NEXT),)),
    ("a second checksum joined by U+200B", ((NEXT, "<p>" + "\u200b".join(PIN_CHECKSUM[::-1][i:i + 8]
                                                                      for i in range(0, 64, 8)) + "</p>" + NEXT),)),
    ("a second checksum joined by dots", ((NEXT, "<p>" + ".".join(PIN_CHECKSUM[::-1][i:i + 8]
                                                                for i in range(0, 64, 8)) + "</p>" + NEXT),)),
    ("a double space in step 1", (("<p>Download the skill.", "<p>Download the  skill."),)),
    # The download link with {tag} and {version} written literally, as an earlier pin's
    # failure rendering showed them; the generator writes them as they are, and the live link then holds them.
    ("the download link with {tag} and {version} written literally",
        (("{{release.zip_url}}", "https://github.com/jposluns/cleanlanguage/releases/download/{tag}/cleanlanguage-"
                                 "{version}.zip"),)),
    # The stand-in file name and download link written in place of their tokens render
    # the bytes the pin hashes; stand_in_problems() refuses them.
    ("the stand-in file name written in place of {{release.zip_name}}",
        (("{{release.zip_name}}", f"cleanlanguage-{PIN_VERSION}.zip"),)),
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
            edit(root, "site-src/pages/verify.html", NEXT, f"<p>{value}</p>" + NEXT)
            if not any(repr(value) in problem for problem in stand_in_problems(root)):
                failures.append(f"verify page pin: the stand-in value {value!r} written in site-src/pages/verify.html "
                                "is not refused")
            edit(root, "site-src/pages/verify.html", f"<p>{value}</p>" + NEXT, NEXT)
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
# page's modified date 2099-12-31. A generator change that renders differently for one of these sets fails here; one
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


# The footer signature of baseline 1.16.0 and the licence page in the owner's form, which departs from baseline 1.16.0
# section 7.16, as check_licence_page_and_signature reads them.
# The generator holds the signature as 3 whole literals. LICENCE_SIGNATURE holds the second of them whole, then the
# third, less its closing </a></div> tags, split into 3 adjacent literals around the at sign; it leaves out the
# first, which opens the tile and the link.
LICENCE_SIGNATURE = (
    'aria-label="A Jeff at Posluns dot ca project: posluns.ca (opens in a new tab)"><span class="pre">A </span>'
    'jeff<span class="gold">' '@' '</span>posluns<span class="gold">.ca</span><span class="post"> Project</span>'
)
LICENCE_CALLOUT = (
    '<div class="callout"><p>Jeff Posluns prefers to publish openly and releases each project under the licence '
    'that best fits it: open source licences for software,'
    ' and Creative Commons licences for documentation and content.</p></div>'
)
# The fragments of a clause that excepts the shared site template, which the template owner ruled out. The whole
# built licence page is read with tools/licence_text.py (read_page), and a fragment is found when it is part of 1 of
# these readings, each made by licence_text.normalize and case-folded (clause_readings): the page's text, which is
# every text node and CDATA section joined with nothing between them; each comment on its own; or 1 attribute value
# on its own, but for the asset paths, which are the src and srcset of any element and the href of a link element. So
# "own <a href="...">licence</a>" is found, since the link's attributes are not in the text, and so is a fragment in
# an SVG CDATA section, in a comment or in any attribute value but an asset path, anywhere in the page, and a fragment
# with a soft hyphen or another format character inside it, which the normalization removes. Not found: a wording
# that holds none of the 6 fragments, such as "licensed separately"; a fragment with another character inside it that
# the normalization keeps, such as a hyphen; and a fragment split by 2 elements with no whitespace between them, such
# as "own</p><p>licence". The pin of the page's main text, LICENCE_PAGE_TEXT, refuses each of those inside the main
# element, and LICENCE_LOCATIONS and LICENCE_WORDS refuse each of them that changes a licence-bearing location or
# names a licence word anywhere in the page. This check also reads what neither of those reads: the head and the
# footer, for a clause that names no licence word, and every attribute value but the asset paths, such as a class,
# an id or an href; and it refuses these 6 fragments in a pin updated to hold them.
LICENCE_CLAUSE = ("template", "baseline", "not covered", "apart from", "own licence", "own license")
LICENCE_CLAUSE_RULE = "the licence page holds the clause that excepts the shared site template"
LICENCE_ABSENT = ("CC" "0", "public " "domain", "The shared site template files")
LICENCE_BUILD = "the build of the copied generator"
LICENCE_PIN_RULE = "the licence page's main text is not LICENCE_PAGE_TEXT"
LICENCE_PIN_PROCEDURE = ("if the change is intended, follow the update procedure at LICENCE_PAGE_TEXT in "
                         "tools/test-build-site.py: read the page's main text, confirm that it holds no clause that "
                         "excepts the shared site template, set the lines in the same commit and name the update in "
                         "the pull request description")
# A page that tools/licence_text.py cannot read fails with this message and the reason (licence_text.REASONS), and
# then neither LICENCE_CLAUSE nor LICENCE_LOCATIONS reads it, so no reading of it passes as clean.
LICENCE_UNREADABLE = "the licence page cannot be read"
LICENCE_LOCATION_RULE = "a licence-bearing location of the licence page is not its approved statement"
LICENCE_OPEN_RULE = "a part of the licence page outside LICENCE_LOCATIONS names a licence word"


class LicenceContent(HTMLParser):
    """The main element of a built licence page as LICENCE_PAGE_TEXT reads it: ``main`` holds, in order, its start tag
    and each start tag inside it, each written with every attribute, each end tag, its own included, and each comment,
    declaration and processing instruction, with the text between any 2 of them as 1 entry, in which &, < and > are
    escaped, so a text never reads as a tag. A self-closing tag is read as its start tag and its end tag. The whole
    page is read for LICENCE_CLAUSE and LICENCE_LOCATIONS by tools/licence_text.py; the template's stylesheets,
    scripts, icons and logos are served under assets/baseline/, so the page names that folder in its asset paths,
    which name no part of the page's licence and which clause_readings leaves out."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.main: list[str] = []
        self.inside = False
        self.run: list[str] = []

    def flush(self) -> None:
        self.main.append("".join(self.run))
        self.run = []

    def mark(self, entry: str) -> None:
        if self.inside:
            self.flush()
            self.main.append(entry)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        written = "".join(f" {name}" if value is None else f' {name}="{html.escape(value)}"' for name, value in attrs)
        if tag == "main":
            self.inside = True
        self.mark(f"<{tag}{written}>")

    def handle_endtag(self, tag: str) -> None:
        self.mark(f"</{tag}>")
        if tag == "main":
            self.inside = False

    def handle_comment(self, data: str) -> None:
        self.mark(f"<!--{data}-->")

    def handle_decl(self, decl: str) -> None:
        self.mark(f"<!{decl}>")

    def unknown_decl(self, data: str) -> None:
        self.mark(f"<![{data}]>")

    def handle_pi(self, data: str) -> None:
        self.mark(f"<?{data}>")

    def handle_data(self, data: str) -> None:
        if self.inside:
            self.run.append(html.escape(data, quote=False))


def licence_reader(page: str) -> LicenceContent:
    reader = LicenceContent()
    reader.feed(page)
    reader.close()
    if reader.inside:
        reader.flush()
    return reader


def licence_main_text(page: str) -> list[str]:
    """The main text of the built page ``page``, 1 line per entry of LicenceContent.main: entities are decoded, and in
    a text &, < and > are then escaped, each run of ASCII whitespace (space, tab, line feed, form feed, carriage
    return) is made 1 space and none is kept at either end, and an entry left empty is dropped. Only whitespace is
    normalized, so any other character, a no-break space or a soft hyphen included, stays in its line."""
    lines = (re.sub("[ \t\n\f\r]+", " ", entry).strip(" ") for entry in licence_reader(page).main)
    return [line for line in lines if line]


# The pin of the licence page's main text: licence_main_text() of the built license/index.html, compared whole, from
# the main start tag to the main end tag. A page whose main element differs from it in a start tag or an attribute,
# the main start tag's own included, an end tag, a comment, a declaration, a processing instruction or a character of
# a text fails, naming the first line that differs: an added sentence in any wording, an attribute such as alt text or
# hidden, a character such as a soft hyphen, or a tag written as text. The pin does not refuse what it does not read:
# whitespace beside a tag or at either end of a text, and the length of a run of whitespace, which licence_main_text()
# drops or makes 1 space; a self-closing tag in place of an empty element, since each is read as a start tag and an
# end tag; markup that a browser reads otherwise than Python's parser, where the parser's reading matches the pin; and
# everything outside the main element, such as an attribute of html or body, the head with its stylesheets and
# scripts, the header, the footer, and the files that the page loads, any of which can hide or change the main text
# that a browser shows. To update
# it, in the same commit as the change to the page: rebuild, read every line of licence_main_text() of the built
# site/license/index.html, confirm that the page says only what the licence and the template owner's ruling allow,
# with no clause that excepts the shared site template, write those lines here, and name the update and the reason
# for it in the pull request description. The callout's 5 lines are read from LICENCE_CALLOUT, which holds the
# owner's note whole, so the pin holds the note exactly as that constant does.
LICENCE_PAGE_TEXT = (
    '<main id="main-content">',
    '<div class="wrap">',
    '<div class="doc">',
    '<p class="lbl first">',
    'Licence',
    '</p>',
    '<h1>',
    'Apache License, Version 2.0',
    '</h1>',
    '<div class="rail">',
    '<img class="rail-logo" src="/assets/baseline/logos/cleanlanguage.svg" alt="A document with a green check mark '
    'and a pen, the Clean Language mark">',
    '</div>',
    '<p class="meta">',
    'CleanLanguage.ai is published under the Apache License, Version 2.0 (SPDX: Apache-2.0). The licence text is '
    'the authority; this page summarizes it.',
    '</p>',
    '<p class="lbl blk">',
    'The licence',
    '</p>',
    '<p>',
    'Except where otherwise noted, all material in the repository, including the Clean Language skill, the '
    'cleanlanguage.ai website content, markup, and styles, and the code, is licensed under the Apache License, '
    'Version 2.0. Read',
    '<a href="https://github.com/jposluns/cleanlanguage/blob/main/LICENSE" target="_blank" rel="noopener '
    'noreferrer">',
    'the licence file',
    '<span class="vh">',
    '(opens in a new tab)',
    '</span>',
    '</a>',
    'in the repository, or',
    '<a href="https://www.apache.org/licenses/LICENSE-2.0" target="_blank" rel="noopener noreferrer">',
    'the canonical licence text',
    '<span class="vh">',
    '(opens in a new tab)',
    '</span>',
    '</a>',
    '. The AIQT Guardrails rules and hooks used to maintain the repository, under',
    '<code>',
    '.aiqt/',
    '</code>',
    ',',
    '<code>',
    '.claude/rules/aiqt/',
    '</code>',
    ',',
    '<code>',
    '.claude/rules/security/',
    '</code>',
    ', and',
    '<code>',
    'plugin/aiqt-guardrails-hooks/',
    '</code>',
    ', are their author\u2019s material under the same licence.',
    '</p>',
    '<p class="lbl sec">',
    'In plain language',
    '</p>',
    '<h2 id="summary">',
    'What you may do',
    '</h2>',
    '<p>',
    'Subject to the terms and conditions of the licence, each contributor grants you a perpetual, worldwide, '
    'non-exclusive, no-charge, royalty-free, irrevocable copyright licence to reproduce, prepare derivative works '
    'of, publicly display, publicly perform, sublicense, and distribute the work and its derivative works, in '
    'source or object form (section 2). Sections 2 and 4 put no limit on the purpose of your use, so commercial '
    'use is included. You may reproduce and distribute copies of the work or its derivative works in any medium, '
    'with or without changes, and in source or object form, under these conditions (section 4):',
    '</p>',
    '<ul>',
    '<li>',
    'give every other recipient of the work or of a derivative work a copy of the licence (4(a));',
    '</li>',
    '<li>',
    'make modified files carry prominent notices stating that you changed them (4(b));',
    '</li>',
    '<li>',
    'in the source form of any derivative work you distribute, keep all copyright, patent, trademark, and '
    'attribution notices from the source form of the work, other than notices that do not pertain to any part of '
    'the derivative work (4(c));',
    '</li>',
    '<li>',
    'where the work includes a NOTICE file as part of its distribution, include in any derivative work you '
    'distribute a readable copy of the attribution notices in that file, other than notices that do not pertain to '
    'any part of the derivative work, in at least 1 of these places: a NOTICE file distributed as part of the '
    'derivative work; its source form or documentation, if provided along with the derivative work; or a display '
    'that the derivative work generates, if and wherever such third-party notices normally appear (4(d)).',
    '</li>',
    '</ul>',
    '<p>',
    'The NOTICE file is for information only and does not change the licence; you may add your own attribution '
    'notices within derivative works that you distribute, beside or as an addendum to the NOTICE text from the '
    'work, provided they cannot be read as changing the licence (4(d)). You may add your own copyright statement '
    'to your changes and offer your changes, or a derivative work as a whole, under additional or different '
    'licence terms and conditions, provided your use, reproduction, and distribution of the work otherwise comply '
    'with the licence (section 4). A contribution you intentionally submit to the licensor for inclusion in the '
    'work is under the licence, with no additional terms or conditions, unless you explicitly state otherwise; a '
    'separate licence agreement you have signed with the licensor for it still applies (section 5).',
    '</p>',
    '<p>',
    'Patents, trademarks, warranty, and liability:',
    '</p>',
    '<ul>',
    '<li>',
    'subject to the same terms and conditions, each contributor also grants you a perpetual, worldwide, '
    'non-exclusive, no-charge, royalty-free patent licence to make, have made, use, offer to sell, sell, import, '
    'and otherwise transfer the work; it covers only the patent claims that the contributor can license and that '
    'its contributions necessarily infringe, alone or combined with the work they were submitted to, and it is '
    'irrevocable except that, if you start patent litigation against anyone, including a cross-claim or '
    'counterclaim, alleging that the work, or a contribution in it, directly or contributorily infringes a patent, '
    'every patent licence the licence gave you for that work ends on the date you file (section 3);',
    '</li>',
    '<li>',
    'the licence grants no permission to use the licensor\u2019s trade names, trademarks, service marks, or '
    'product names, except as required for reasonable and customary use in describing the origin of the work and '
    'reproducing the content of the NOTICE file (section 6);',
    '</li>',
    '<li>',
    'unless applicable law requires otherwise or it is agreed in writing, the licensor provides the work, and each '
    'contributor provides its contributions, as is, without warranties or conditions of any kind, express or '
    'implied, including of title, non-infringement, merchantability, or fitness for a particular purpose; you alone '
    'are responsible for deciding whether it is appropriate to use or redistribute the work, and you take on every '
    'risk of using your permissions under the licence (section 7);',
    '</li>',
    '<li>',
    'unless applicable law requires it, such as for deliberate and grossly negligent acts, or it is agreed in '
    'writing, no contributor is liable to you, under any legal theory, negligence included, for damages of any '
    'kind, direct, indirect, special, incidental, or consequential, arising from the licence or from the use of '
    'the work or the inability to use it, even if the contributor was advised that such damages were possible '
    '(section 8);',
    '</li>',
    '<li>',
    'when you redistribute the work or a derivative work, you may offer, for a fee or not, to accept support, '
    'warranty, indemnity, or other liability obligations or rights consistent with the licence, but in accepting '
    'those obligations you may act only on your own behalf and on your sole responsibility, not on behalf of any '
    'other contributor, and only if you agree to indemnify, defend, and hold each contributor harmless for any '
    'liability incurred by, or claim asserted against, that contributor because you accepted those obligations '
    '(section 9).',
    '</li>',
    '</ul>',
    '<p>',
    'The suggested attribution in the notice file is: Clean Language by Jeff Posluns, https://cleanlanguage.ai, '
    'licensed under the Apache License, Version 2.0 (add \u201cChanges were made.\u201d if you modified it).',
    '</p>',
    '<p>',
    'The licence text governs; this is a summary, not legal advice.',
    '</p>',
    '<p class="lbl accent blk">',
    'Note',
    '</p>',
    *licence_main_text("<main>" + LICENCE_CALLOUT + "</main>")[1:-1],
    '<div class="next">',
    '<p class="lbl">',
    'Next',
    '</p>',
    '<p>',
    'Or read the repository,',
    '<a href="https://github.com/jposluns/cleanlanguage" target="_blank" rel="noopener noreferrer">',
    'jposluns/cleanlanguage on GitHub',
    '<span class="vh">',
    '(opens in a new tab)',
    '</span>',
    '</a>',
    '.',
    '</p>',
    '<a class="start" href="/">',
    'Home',
    '<span class="arrow" aria-hidden="true">',
    '\u2192',
    '</span>',
    '</a>',
    '</div>',
    '</div>',
    '</div>',
    '</main>',
)


def licence_pin_problems(built: list[str]) -> list[str]:
    """The first line at which the main text ``built`` differs from LICENCE_PAGE_TEXT, or none."""
    missing = object()
    for number, (pinned, line) in enumerate(itertools.zip_longest(LICENCE_PAGE_TEXT, built, fillvalue=missing), 1):
        if pinned == line:
            continue
        if line is missing:
            where = f"the page's main text ends before line {number}, which the pin has as {pinned!r}"
        elif pinned is missing:
            where = f"line {number} is {line!r}, after the pin's last line"
        else:
            where = f"line {number} is {line!r}, where the pin has {pinned!r}"
        return [f"{LICENCE_PIN_RULE}: {where}; {LICENCE_PIN_PROCEDURE}"]
    return []


# The shared reader and normalizer of the licence checks, loaded by its explicit path beside this file, never through
# sys.path, as tools/check-licence-names.py loads it.
licence_text = load_module(Path(__file__).resolve().parent / "licence_text.py")
# The words that name a licence: a reading whose text, made by licence_text.normalize and case-folded, holds 1 of them
# as a part names a licence. They are taken from what the licence page and LICENSE use to name a licence, its terms
# or its holder: "licen", which licence, license, licensed, licensor and sublicense hold; apache; spdx; copyright;
# then the 3 terms that tools/check-licence-names.py searches for, each written split below, as this file splits
# such terms, so that no line here names one; then cc0, cc by, cc-by, by-nc, by-nd, share alike and public domain;
# and the names of other common licences: copyleft, gpl, mit license, bsd license, mozilla public, unlicense and all
# rights reserved. A licence named without any of these words, such as "the ISC terms" or a licence named only by a
# link's address, is not found: a residual.
LICENCE_WORDS = ("licen", "apache", "spdx", "copyright", "creative " "commons", "by" "-sa", "share" "alike", "cc0",
                 "cc by", "cc-by", "by-nc", "by-nd", "share alike", "public domain", "copyleft", "gpl", "mit license",
                 "bsd license", "mozilla public", "unlicense", "all rights reserved")
LICENCE_HEAD = "html.site-cleanlanguage[1]/head[1]/"
LICENCE_DOC = "html.site-cleanlanguage[1]/body[1]/main#main-content[1]/div.wrap[1]/div.doc[1]/"
# The text of the owner's callout, read from LICENCE_CALLOUT, so the location holds the note exactly as that does.
LICENCE_CALLOUT_TEXT = licence_text.text_of(
    next(reading for reading in licence_text.read_page(LICENCE_CALLOUT).readings if reading.kind == "text"))
# The licence-bearing locations of the built license/index.html, each with its approved statement: its name, its
# where as tools/licence_text.py names it (for a string of the JSON-LD, the script's where, then $ and the string's
# path; for a key of the JSON-LD, the path of its value, then @key), whether it must be unique, and its text as
# licence_text.normalize makes it, compared without case folding.
# They were read from the built page: in the head, the title (line 6), the meta description, og:title, og:description,
# twitter:title and twitter:description (lines 7, 11, 12, 21 and 22), the name, url, description and license of
# the JSON-LD (lines 29 to 32, in the script at line 25) and the key of that license, which names a licence word as
# every key and string of the JSON-LD is read; in main, the page label and the h1 heading (lines 69 and
# 70), the lead p.meta (72), the scope label and the scope paragraph under "The licence" (73 and 74), the summary of
# sections 2 to 9, from its heading to its last item (76 to 81), the suggested attribution (82), the line that the
# licence text governs (83) and the owner's callout (85). The header (line 67) and the footer (line 88) hold no
# licence line, so neither has a location. A location must be present, hold text and equal its statement; 1 marked
# unique must not have a sibling of the same tag, id and classes. Any other reading of the page that holds 1 of
# LICENCE_WORDS fails, naming its kind, its where and its line. So a wrong statement at a location fails whatever its
# encoding, an approved statement written with character references passes, and a statement that names a licence
# anywhere else in the page fails. To update a statement, in the same commit as the change to the page: rebuild,
# read the location's text in the built site/license/index.html, confirm that it states only the current licence,
# write it here, and name the update in the pull request description. Not covered: a licence named without any of
# LICENCE_WORDS outside the locations; an attribute that tools/licence_text.py does not read as text, such as a class,
# an id, an href or a data attribute, which LICENCE_CLAUSE and, inside main, LICENCE_PAGE_TEXT read instead; the text
# that a script writes or that CSS adds; text in an image or a font; and the files that the page loads.
LICENCE_LOCATIONS = (
    ('the title', LICENCE_HEAD + 'title[1]', True, 'Licence | CleanLanguage.ai'),
    ('the meta description', 'head/meta[name=description]@content', True,
     'The licence of Clean Language and the cleanlanguage.ai site, the Apache License 2.0, summarized in plain '
     'language.'),
    ('the og:title', 'head/meta[property=og:title]@content', True, 'Licence | CleanLanguage.ai'),
    ('the og:description', 'head/meta[property=og:description]@content', True,
     'The licence of Clean Language and the cleanlanguage.ai site, the Apache License 2.0, summarized in plain '
     'language.'),
    ('the twitter:title', 'head/meta[name=twitter:title]@content', True, 'Licence | CleanLanguage.ai'),
    ('the twitter:description', 'head/meta[name=twitter:description]@content', True,
     'The licence of Clean Language and the cleanlanguage.ai site, the Apache License 2.0, summarized in plain '
     'language.'),
    ('the JSON-LD name', LICENCE_HEAD + 'script[1]$.name', True, 'Licence | CleanLanguage.ai'),
    ('the JSON-LD url', LICENCE_HEAD + 'script[1]$.url', True, 'https://cleanlanguage.ai/license/'),
    ('the JSON-LD description', LICENCE_HEAD + 'script[1]$.description', True,
     'The licence of Clean Language and the cleanlanguage.ai site, the Apache License 2.0, summarized in plain '
     'language.'),
    ('the JSON-LD license', LICENCE_HEAD + 'script[1]$.license', True,
     'https://www.apache.org/licenses/LICENSE-2.0'),
    ('the key of the JSON-LD license', LICENCE_HEAD + 'script[1]$.license@key', True, 'license'),
    ('the page label', LICENCE_DOC + 'p.lbl.first[1]', True, 'Licence'),
    ('the h1 heading', LICENCE_DOC + 'h1[1]', True, 'Apache License, Version 2.0'),
    ('the lead p.meta', LICENCE_DOC + 'p.meta[1]', True,
     'CleanLanguage.ai is published under the Apache License, Version 2.0 (SPDX: Apache-2.0). The licence text is the '
     'authority; this page summarizes it.'),
    ('the scope label', LICENCE_DOC + 'p.lbl.blk[1]', True, 'The licence'),
    ('the scope paragraph', LICENCE_DOC + 'p[1]', False,
     'Except where otherwise noted, all material in the repository, including the Clean Language skill, the '
     'cleanlanguage.ai website content, markup, and styles, and the code, is licensed under the Apache License, '
     'Version 2.0. Read the licence file (opens in a new tab) in the repository, or the canonical licence text (opens '
     'in a new tab). The AIQT Guardrails rules and hooks used to maintain the repository, under .aiqt/, '
     '.claude/rules/aiqt/, .claude/rules/security/, and plugin/aiqt-guardrails-hooks/, are their author\u2019s '
     'material under the same licence.'),
    ('the summary heading', LICENCE_DOC + 'h2#summary[1]', True, 'What you may do'),
    ('the summary of sections 2 and 4', LICENCE_DOC + 'p[2]', False,
     'Subject to the terms and conditions of the licence, each contributor grants you a perpetual, worldwide, '
     'non-exclusive, no-charge, royalty-free, irrevocable copyright licence to reproduce, prepare derivative works '
     'of, publicly display, publicly perform, sublicense, and distribute the work and its derivative works, in source '
     'or object form (section 2). Sections 2 and 4 put no limit on the purpose of your use, so commercial use is '
     'included. You may reproduce and distribute copies of the work or its derivative works in any medium, with or '
     'without changes, and in source or object form, under these conditions (section 4):'),
    ('condition 4(a)', LICENCE_DOC + 'ul[1]/li[1]', False,
     'give every other recipient of the work or of a derivative work a copy of the licence (4(a));'),
    ('condition 4(b)', LICENCE_DOC + 'ul[1]/li[2]', False,
     'make modified files carry prominent notices stating that you changed them (4(b));'),
    ('condition 4(c)', LICENCE_DOC + 'ul[1]/li[3]', False,
     'in the source form of any derivative work you distribute, keep all copyright, patent, trademark, and '
     'attribution notices from the source form of the work, other than notices that do not pertain to any part of the '
     'derivative work (4(c));'),
    ('condition 4(d)', LICENCE_DOC + 'ul[1]/li[4]', False,
     'where the work includes a NOTICE file as part of its distribution, include in any derivative work you '
     'distribute a readable copy of the attribution notices in that file, other than notices that do not pertain to '
     'any part of the derivative work, in at least 1 of these places: a NOTICE file distributed as part of the '
     'derivative work; its source form or documentation, if provided along with the derivative work; or a display '
     'that the derivative work generates, if and wherever such third-party notices normally appear (4(d)).'),
    ('the summary of 4(d), section 4 and section 5', LICENCE_DOC + 'p[3]', False,
     'The NOTICE file is for information only and does not change the licence; you may add your own attribution '
     'notices within derivative works that you distribute, beside or as an addendum to the NOTICE text from the work, '
     'provided they cannot be read as changing the licence (4(d)). You may add your own copyright statement to your '
     'changes and offer your changes, or a derivative work as a whole, under additional or different licence terms '
     'and conditions, provided your use, reproduction, and distribution of the work otherwise comply with the licence '
     '(section 4). A contribution you intentionally submit to the licensor for inclusion in the work is under the '
     'licence, with no additional terms or conditions, unless you explicitly state otherwise; a separate licence '
     'agreement you have signed with the licensor for it still applies (section 5).'),
    ('the lead of the limits', LICENCE_DOC + 'p[4]', False, 'Patents, trademarks, warranty, and liability:'),
    ('the limit of section 3', LICENCE_DOC + 'ul[2]/li[1]', False,
     'subject to the same terms and conditions, each contributor also grants you a perpetual, worldwide, '
     'non-exclusive, no-charge, royalty-free patent licence to make, have made, use, offer to sell, sell, import, and '
     'otherwise transfer the work; it covers only the patent claims that the contributor can license and that its '
     'contributions necessarily infringe, alone or combined with the work they were submitted to, and it is '
     'irrevocable except that, if you start patent litigation against anyone, including a cross-claim or '
     'counterclaim, alleging that the work, or a contribution in it, directly or contributorily infringes a patent, '
     'every patent licence the licence gave you for that work ends on the date you file (section 3);'),
    ('the limit of section 6', LICENCE_DOC + 'ul[2]/li[2]', False,
     'the licence grants no permission to use the licensor\u2019s trade names, trademarks, service marks, or product '
     'names, except as required for reasonable and customary use in describing the origin of the work and reproducing '
     'the content of the NOTICE file (section 6);'),
    ('the limit of section 7', LICENCE_DOC + 'ul[2]/li[3]', False,
     'unless applicable law requires otherwise or it is agreed in writing, the licensor provides the work, and each '
     'contributor provides its contributions, as is, without warranties or conditions of any kind, express or '
     'implied, including of title, non-infringement, merchantability, or fitness for a particular purpose; you alone '
     'are responsible for deciding whether it is appropriate to use or redistribute the work, and you take on every '
     'risk of using your permissions under the licence (section 7);'),
    ('the limit of section 8', LICENCE_DOC + 'ul[2]/li[4]', False,
     'unless applicable law requires it, such as for deliberate and grossly negligent acts, or it is agreed in '
     'writing, no contributor is liable to you, under any legal theory, negligence included, for damages of any kind, '
     'direct, indirect, special, incidental, or consequential, arising from the licence or from the use of the work '
     'or the inability to use it, even if the contributor was advised that such damages were possible (section 8);'),
    ('the limit of section 9', LICENCE_DOC + 'ul[2]/li[5]', False,
     'when you redistribute the work or a derivative work, you may offer, for a fee or not, to accept support, '
     'warranty, indemnity, or other liability obligations or rights consistent with the licence, but in accepting '
     'those obligations you may act only on your own behalf and on your sole responsibility, not on behalf of any '
     'other contributor, and only if you agree to indemnify, defend, and hold each contributor harmless for any '
     'liability incurred by, or claim asserted against, that contributor because you accepted those obligations '
     '(section 9).'),
    ('the suggested attribution', LICENCE_DOC + 'p[5]', False,
     'The suggested attribution in the notice file is: Clean Language by Jeff Posluns, https://cleanlanguage.ai, '
     'licensed under the Apache License, Version 2.0 (add \u201cChanges were made.\u201d if you modified it).'),
    ('the line that the licence text governs', LICENCE_DOC + 'p[6]', False,
     'The licence text governs; this is a summary, not legal advice.'),
    ("the owner's callout", LICENCE_DOC + 'div.callout[1]/p[1]', True, LICENCE_CALLOUT_TEXT),
)


class JsonObject(list):
    """A JSON object as its (key, value) pairs, in order, a repeated key included."""


def json_strings(value, path: str):
    """(path, string) for each key and each string in the JSON value ``value``, its path from ``path``: a key is read
    as a string too, since a key of the JSON-LD is in the page source as text, at the path of its value, then @key."""
    if isinstance(value, JsonObject):
        for key, item in value:
            yield f"{path}.{key}@key", key
            yield from json_strings(item, f"{path}.{key}")
    elif isinstance(value, list):
        for number, item in enumerate(value):
            yield from json_strings(item, f"{path}[{number}]")
    elif isinstance(value, str):
        yield path, value


def licence_readings(reader) -> list[tuple[str, str, int, str]]:
    """(kind, where, line, text) for each reading of the page that ``reader`` read, its text as licence_text makes it.
    A script whose text is JSON, such as the JSON-LD, is read as 1 reading for each key and each string in it; any other
    script is read whole."""
    found = []
    for reading in reader.readings:
        if reading.kind == "script":
            try:
                data = json.loads(reading.text, object_pairs_hook=JsonObject)
            except ValueError:
                data = reading
            if data is not reading:
                found += [("JSON string", reading.where + path, reading.line, licence_text.normalize(value))
                          for path, value in json_strings(data, "$")]
                continue
        found.append((reading.kind, reading.where, reading.line, licence_text.text_of(reading)))
    return found


def licence_location_problems(readings: list[tuple[str, str, int, str]]) -> list[str]:
    """What the readings of the licence page get wrong against LICENCE_LOCATIONS and LICENCE_WORDS."""
    problems, claimed = [], set()
    for name, where, unique, statement in LICENCE_LOCATIONS:
        claimed.add(where)
        found = [reading for reading in readings if reading[1] == where]
        kind = re.sub(r"\[\d+\]$", "", where)
        others = [reading for reading in readings
                  if unique and reading[1] != where and re.sub(r"\[\d+\]$", "", reading[1]) == kind]
        claimed.update(reading[1] for reading in others)
        if not found:
            problems.append(f"{LICENCE_LOCATION_RULE}: {name} is missing, with no reading at {where}")
        elif len(found) + len(others) > 1:
            lines = ", ".join(str(reading[2]) for reading in found + others)
            problems.append(f"{LICENCE_LOCATION_RULE}: {name} is duplicated, at lines {lines}")
        elif not found[0][3]:
            problems.append(f"{LICENCE_LOCATION_RULE}: {name} (line {found[0][2]}) holds no text")
        elif found[0][3] != statement:
            problems.append(f"{LICENCE_LOCATION_RULE}: {name} (line {found[0][2]}) reads {found[0][3]!r}, where "
                            f"LICENCE_LOCATIONS approves {statement!r}")
    for kind, where, line, text in readings:
        words = [word for word in LICENCE_WORDS if word in text.casefold()]
        if where not in claimed and words:
            problems.append(f"{LICENCE_OPEN_RULE}: the {kind} at {where} (line {line}) holds {', '.join(words)}")
    return problems


def clause_readings(reader) -> tuple[list[str], list[str]]:
    """The readings of the page that ``reader`` read in which LICENCE_CLAUSE is looked for, each made by
    licence_text.normalize and case-folded: the texts, which are the page's text nodes and CDATA sections joined with
    nothing between them, then each comment; and each attribute value on its own, but the asset paths."""
    texts = [licence_text.normalize("".join(reader.stream), decode=False).casefold()]
    texts += [licence_text.normalize(reading.text).casefold() for reading in reader.readings
              if reading.kind == "comment"]
    values = [licence_text.normalize(value, decode=False).casefold() for tag, name, value in reader.all_values
              if name not in ("src", "srcset") and not (tag == "link" and name == "href")]
    return texts, values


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
    page = (out / "license" / "index.html").read_text(encoding="utf-8")
    if LICENCE_CALLOUT not in page:
        problems.append("the licence page does not hold the owner's callout sentence")
    try:
        reader = licence_text.read_page(page)
        texts, values = clause_readings(reader)
        if any(fragment in reading for fragment in LICENCE_CLAUSE for reading in [*texts, *values]):
            problems.append(LICENCE_CLAUSE_RULE)
        problems += licence_location_problems(licence_readings(reader))
    except licence_text.TextError as error:
        problems.append(f"{LICENCE_UNREADABLE}: {error.reason}")
    held = [term for term in LICENCE_ABSENT if term in page]
    if held:
        problems.append(f"the licence page holds {', '.join(held)}")
    try:
        # LicenceContent decodes the page's references with html.unescape, as tools/licence_text.py does, so a
        # decimal reference too long for int() fails the pin with the reason, never as an uncaught ValueError.
        problems += licence_pin_problems(licence_text.decoded(licence_main_text, page))
    except licence_text.TextError as error:
        problems.append(f"{LICENCE_PIN_RULE}: the main text cannot be read: {error.reason}")
    return problems


def check_licence_page_and_signature(failures: list[str]) -> int:
    """The footer signature of baseline 1.16.0 and the licence page in the owner's form, which departs from baseline
    1.16.0 section 7.16, both built from the fixture root by a copy of the generator, into a scratch output. The
    home page's signature tile carries the lower-case visible text of the reference markup, with its spans and
    aria-label; license/index.html holds the owner's callout sentence; tools/licence_text.py can read it, or the
    case fails with LICENCE_UNREADABLE and the reason; each location of LICENCE_LOCATIONS holds its approved
    statement, and no other reading of the page holds a word of LICENCE_WORDS; it holds none of the fragments of
    LICENCE_CLAUSE as its comment states where they are looked for, holds none of LICENCE_ABSENT, and has the main
    text that LICENCE_PAGE_TEXT pins, line for line. Each of 52 flips, made in a fresh scratch root and rebuilt
    before the assertions, must fail with each of its own messages and never with a build error: 1 capital restored
    in the copied generator's signature; the template item that #307 removed, restored whole in the page source,
    which must also name both of the LICENCE_ABSENT terms it holds, the first and the third; the first term of
    LICENCE_ABSENT added to the page source; the second term added there, outside the callout; the 17 callout bytes
    restored; main's template clause restored at the end of the scope sentence; 2 template exceptions worded
    otherwise added there, 1 naming the template and 1 that only links its licence file; 2 paragraphs added before
    the summary that except the template's files, 1 naming them by the template's folder and 1 naming them as the
    baseline; 5 template exceptions that hold no fragment of LICENCE_CLAUSE, which the pin refuses: the site design
    files that keep the terms that come with them, files licensed separately, the same said in an image's alt text,
    the site design under another licence, and a soft hyphen inside the word template; 2 that split "own licence"
    and "not covered" with a link that has attributes; 3 more that the pin refuses: "own licence" split across 2
    paragraphs, a template exception added as the aria-label of an existing link, and a soft hyphen added inside an
    existing word; 5 more that the pin refuses, each made in the licence page as the copied generator writes it,
    after it validates the page: the hidden attribute added to the main element, the main element's id changed, a
    declaration added, a CDATA section that hides text added, and the wrap element's tags written as text; 1 that
    the reading of attribute values refuses: a template exception put in the card image's alt text in
    site-src/site.json, which the head's attributes alone hold; the heading of another licence written with
    character references, which the h1 location and the pin refuse; and 13 more, each but the second made in the
    licence page as the copied generator writes it: a fragment in an SVG CDATA section in the footer, which
    LICENCE_CLAUSE and LICENCE_WORDS refuse; another licence in the page description in site-src/site.json, which
    its 4 locations refuse; a licence statement added to the footer, added as a comment in the head, and added to
    the aria-label of a footer list, which LICENCE_WORDS refuses; the lead p.meta written as a div, a location
    missing; a second meta description and a second h1 heading, a location duplicated; the h1 heading emptied but
    for a zero width space, a location that holds no text; and an unclosed CDATA section and an unclosed comment at
    the end of the page, a reference out of range and an unknown named reference, which LICENCE_UNREADABLE refuses
    with its reason; and 12 more, each made in the licence page as the copied generator writes it: a decimal
    reference of 5000 nines, an A written with 5002 decimal digits and a hexadecimal reference of 5000 digits in the
    footer, and an unclosed processing instruction, declaration, tag and script element at the end of the page, which
    LICENCE_UNREADABLE refuses with its reason; a fragment of LICENCE_CLAUSE only in a comment in the head, which
    LICENCE_CLAUSE refuses; and a licence word in a key of the JSON-LD, a licence statement in the value of an input
    button, 1 written with references in the srcdoc of an iframe, and a licence named in aria-valuetext,
    aria-roledescription, aria-braillelabel, aria-brailleroledescription and the abbr of a table heading, which
    LICENCE_WORDS refuses, each naming its key or attribute. 2 controls, made the same way, must pass with no problem at all: "own" and "licence" in the
    class values of 2 elements of the footer, which only a reading that joined attribute values would refuse, and
    the approved heading written with a decimal, a hexadecimal and a named reference. Each flip that changes the
    page's main text must fail the pin. It counts as 1 case."""
    # The template clause as main's site-src/pages/license.html line 6 holds it, whole, less the full stop that ends
    # the sentence.
    clause = ("; the shared site template is not: its licence and its attribution notices travel with its files, "
              'served at <a href="{{base}}assets/baseline/LICENSE">assets/baseline/LICENSE</a> and '
              '<a href="{{base}}assets/baseline/NOTICE.md">assets/baseline/NOTICE.md</a>')
    # The template item of the Parts list of site-src/pages/license.html as it stood before #307 removed it, whole,
    # with the first term of LICENCE_ABSENT split as that constant splits it.
    item = ('<li>The shared site template files under <code>assets/baseline/</code>: ' 'CC' '0 1.0 Universal (<a '
            'href="https://creativecommons.org/publicdomain/zero/1.0/" target="_blank" rel="noopener noreferrer">'
            'licence text<span class="vh"> (opens in a new tab)</span></a>), except the 4 fonts, which are under the '
            'SIL Open Font License 1.1 (licence files: <a href="{{base}}assets/baseline/fonts/newsreader-LICENSE.txt">'
            'Newsreader</a>, <a href="{{base}}assets/baseline/fonts/public-sans-LICENSE.txt">Public Sans</a>, <a '
            'href="{{base}}assets/baseline/fonts/jetbrains-mono-LICENSE.txt">JetBrains Mono</a>, and <a '
            'href="{{base}}assets/baseline/fonts/dancing-script-LICENSE.txt">Dancing Script</a>); the GitHub, '
            'LinkedIn, and ORCID marks, which are their owners&rsquo; trademarks, used under their owners&rsquo; '
            'terms; and the project names that the logos carry and the projects&rsquo; domain names, the '
            'projects&rsquo; own names and marks, which ' 'CC' '0 1.0 does not license.</li>')
    page_source = "site-src/pages/license.html"
    scope = ", Version 2.0. Read "
    summary = '<p class="lbl sec">In plain language</p>'
    link = ' <a href="https://www.apache.org/licenses/LICENSE-2.0" target="_blank" rel="noopener noreferrer">'
    opens = '<span class="vh"> (opens in a new tab)</span></a>'
    pin, held = LICENCE_PIN_RULE, LICENCE_CLAUSE_RULE
    card = '"card_image_alt": "CleanLanguage.ai: Precise, direct, natural AI writing.'
    output = '        outputs[name] = document.encode("utf-8")'

    def paragraph(name: str, added: str, expected: tuple[str, ...]) -> tuple:
        return (name, page_source, summary, added + "\n" + summary, expected)

    def written(name: str, *edits: tuple[str, str], expected: tuple[str, ...] = (pin,)) -> tuple:
        # The licence page changed as the copied generator writes it, after validate() has read it.
        changed = "document" + "".join(f".replace({old!r}, {new!r}, 1)" for old, new in edits)
        return (name, "tools/build-site.py", output,
                f'        outputs[name] = ({changed} if page["id"] == "license" else document).encode("utf-8")', expected)

    location, words, unreadable = LICENCE_LOCATION_RULE, LICENCE_OPEN_RULE, LICENCE_UNREADABLE
    heading = "<h1>Apache License, Version 2.0</h1>"
    # The heading of another licence, its letters written as references: decimal for the M, hexadecimal for the I and
    # named for the space (&nbsp;, which NFKC makes a space).
    encoded = "<h1>&#77;&#x49;T&nbsp;License</h1>"
    sigtile = '<div class="tile sigtile">'
    description = "the Apache License 2.0, summarized"

    flips = [
        ("1 capital restored in the signature", "tools/build-site.py", "'jeff<span", "'Jeff<span",
         ("the footer signature",)),
        ("the template item that #307 removed, restored whole", page_source, "</li></ul>", "</li>" + item + "</ul>",
         ("the licence page holds " "CC" "0, The shared site template files", pin)),
        ("the first term of LICENCE_ABSENT added", page_source, " under the same licence.</p>",
         " under the same licence or " "CC" "0 1.0.</p>", ("the licence page holds " "CC" "0", pin)),
        ("the second term of LICENCE_ABSENT added", page_source, " under the same licence.</p>",
         " under the same licence or " "public " "domain.</p>", ("the licence page holds " "public " "domain", pin)),
        ("the 17 callout bytes restored", page_source, "for software, and ",
         "for software, and " + "public " "domain or ", ("the owner's callout sentence", pin)),
        ("main's template clause restored", page_source, scope, ", Version 2.0" + clause + ". Read ", (held, pin)),
        ("a template exception worded otherwise", page_source, scope,
         ", Version 2.0, apart from the Template files, which keep their own licence. Read ", (held, pin)),
        ("a template exception that only links its licence file", page_source, scope,
         ', Version 2.0, apart from the files that <a href="{{base}}assets/baseline/LICENSE">their own licence</a> '
         "covers. Read ", (held, pin)),
        paragraph("a template exception that names the template's folder",
                  "<p>The files under <code>assets/baseline/</code> keep the terms that come with them.</p>",
                  (held, pin)),
        paragraph("a template exception that names the template as the baseline",
                  "<p>The shared baseline files keep the terms that come with them.</p>", (held, pin)),
        paragraph("a template exception for the site design files that keep their terms",
                  "<p>The site design files keep the terms that come with them.</p>", (pin,)),
        paragraph("a template exception for files licensed separately",
                  "<p>The site design files are licensed separately.</p>", (pin,)),
        paragraph("a template exception in an image's alt text",
                  '<p><img src="{{base}}assets/baseline/logos/cleanlanguage.svg" alt="The site design files are '
                  'licensed separately"></p>', (pin,)),
        ("a template exception that puts the site design under another licence", page_source, scope,
         ", Version 2.0, except the site design, which is under the MIT License. Read ", (pin,)),
        paragraph("a template exception with a soft hyphen inside the word template",
                  "<p>The shared site tem&shy;plate files keep the terms that come with them.</p>", (pin,)),
        paragraph("own licence split by a link with attributes",
                  "<p>The shared files keep their own" + link + "licence" + opens + ".</p>", (held, pin)),
        paragraph("not covered split by a link with attributes",
                  "<p>The shared files are not" + link + "covered" + opens + " here.</p>", (held, pin)),
        paragraph("own licence split across 2 paragraphs", "<p>The shared files keep their own</p><p>licence.</p>",
                  (pin,)),
        ("a template exception in the aria-label of an existing link", page_source, link[1:],
         link[1:-1] + ' aria-label="The site design files are licensed separately">', (pin,)),
        ("a soft hyphen inside a word of the page", page_source, "this page summarizes it.",
         "this page summa&shy;rizes it.", (pin,)),
        written("the hidden attribute added to the main element",
                ('<main id="main-content">', '<main id="main-content" hidden>')),
        written("the main element's id changed", ('<main id="main-content">', '<main id="content">')),
        written("a declaration added", (", Version 2.0. Read ", ", Version 2.0.<!DOCTYPE html> Read ")),
        written("a CDATA section that hides text added",
                (", Version 2.0. Read ", ", Version 2.0.<![CDATA[ x > <span hidden> ]]> Read ")),
        written("the wrap element's tags written as text", ('<div class="wrap">', '&lt;div class="wrap"&gt;'),
                ("</div>\n</main>", "&lt;/div&gt;\n</main>")),
        ("a template exception only in the card image's alt text", "site-src/site.json", card,
         card + ' Its site design files are not covered by its licence.', (held,)),
        ("another licence's heading, written with character references", page_source, heading, encoded,
         (f"{location}: the h1 heading (line", pin)),
        written("a fragment in an SVG CDATA section in the footer",
                (sigtile, '<svg aria-hidden="true"><![CDATA[The site design files keep their own licence.]]></svg>'
                 + sigtile), expected=(held, f"{words}: the text at")),
        ("another licence in the page description", "site-src/site.json", description,
         "the MIT License, summarized", tuple(f"{location}: the {name} (line" for name in
                                               ("meta description", "og:description", "twitter:description",
                                                "JSON-LD description"))),
        written("a licence statement added to the footer",
                (sigtile, '<p class="vh">Licensed under the MIT License.</p>' + sigtile),
                expected=(f"{words}: the text at",)),
        written("a licence statement added as a comment in the head",
                ("</head>", "<!-- Licensed under the MIT License. --></head>"), expected=(f"{words}: the comment at",)),
        written("a licence statement added to the aria-label of a footer list",
                ('aria-label="Jeff Posluns elsewhere"', 'aria-label="Jeff Posluns elsewhere, under the MIT License"'),
                expected=(f"{words}: the attribute at",)),
        written("the lead p.meta written as a div", ('<p class="meta">', '<div class="meta">'),
                ("this page summarizes it.</p>", "this page summarizes it.</div>"),
                expected=(f"{location}: the lead p.meta is missing", words, pin)),
        written("a second meta description", ('<meta name="author"', '<meta name="description" content="The licence '
                'of Clean Language and the cleanlanguage.ai site, the Apache License 2.0, summarized in plain '
                'language."><meta name="author"'), expected=(f"{location}: the meta description is duplicated",)),
        written("a second h1 heading", (heading, heading + "\n" + heading),
                expected=(f"{location}: the h1 heading is duplicated", pin)),
        written("the h1 heading emptied but for a zero width space", (heading, "<h1>\u200b</h1>"),
                expected=(f"{location}: the h1 heading (line 70) holds no text", pin)),
        written("an unclosed CDATA section at the end of the page", ("</body>", "</body><![CDATA[ x"),
                expected=(f"{unreadable}: unclosed CDATA section",)),
        written("an unclosed comment at the end of the page", ("</body>", "</body><!-- x"),
                expected=(f"{unreadable}: unclosed comment",)),
        written("a reference out of range in the footer", ("</footer>", "&#x110000;</footer>"),
                expected=(f"{unreadable}: reference out of range",)),
        written("an unknown named reference in the footer", ("</footer>", "&notaname;</footer>"),
                expected=(f"{unreadable}: unknown named reference",)),
        written("a decimal reference of 5000 nines in the footer", ("</footer>", "&#" + "9" * 5000 + ";</footer>"),
                expected=(f"{unreadable}: reference out of range",)),
        written("an A written with 5002 decimal digits in the footer",
                ("</footer>", "&#" + "0" * 5000 + "65;</footer>"), expected=(f"{unreadable}: reference too long to decode",)),
        written("a hexadecimal reference of 5000 digits in the footer", ("</footer>", "&#x" + "f" * 5000 + ";</footer>"),
                expected=(f"{unreadable}: reference out of range",)),
        written("an unclosed processing instruction at the end of the page", ("</html>", "</html><?x"),
                expected=(f"{unreadable}: unclosed processing instruction",)),
        written("an unclosed declaration at the end of the page", ("</html>", "</html><!DOCTYPE x"),
                expected=(f"{unreadable}: unclosed declaration",)),
        written("an unclosed tag at the end of the page", ("</html>", "</html><div class=x"),
                expected=(f"{unreadable}: unclosed tag",)),
        written("an unclosed script element at the end of the page", ("</body>", "</body><script>x"),
                expected=(f"{unreadable}: unclosed script or style element",)),
        written("a fragment only in a comment in the head",
                ("</head>", "<!-- The template files keep their terms. --></head>"), expected=(held,)),
        written("a licence word in a key of the JSON-LD", ('"@type": "WebPage",', '"@type": "WebPage", "mitLicense": "x",'),
                expected=(f"{words}: the JSON string at {LICENCE_HEAD}script[1]$.mitLicense@key (line",)),
        written("a licence statement in the value of an input button in the footer",
                (sigtile, '<input type="button" value="Licensed under the MIT License">' + sigtile),
                expected=(f"{words}: the attribute at", "@value (line")),
        written("a licence statement written with references in the srcdoc of an iframe in the footer",
                (sigtile, '<iframe srcdoc="&lt;p&gt;&amp;#77;IT &amp;#76;icense&lt;/p&gt;"></iframe>' + sigtile),
                expected=(f"{words}: the attribute at", "@srcdoc (line")),
        written("a licence named in 5 attributes that assistive technology reads, in the footer",
                (sigtile, '<span aria-valuetext="MIT License" aria-roledescription="MIT License" aria-braillelabel="MIT '
                 'License" aria-brailleroledescription="MIT License"></span><table><tr><th abbr="MIT License">x</th>'
                 '</tr></table>' + sigtile),
                expected=tuple(f"@{name} (line" for name in ("aria-valuetext", "aria-roledescription", "aria-braillelabel",
                                                             "aria-brailleroledescription", "abbr"))),
    ]
    # Changes that the case must accept, each with no problem at all: "own" and "licence" in 2 attribute values of 2
    # elements, which only a reading that joined the values would take as the fragment "own licence"; and the
    # approved heading written with a decimal, a hexadecimal and a named reference, which every check compares on
    # decoded text.
    controls = [
        written("own and licence in 2 attribute values of different elements",
                (sigtile, '<span class="own"></span><span class="licence"></span>' + sigtile), expected=()),
        ("the approved heading written with character references", page_source, heading,
         "<h1>&#65;pache License&comma;&#x20;Version 2.0</h1>", ()),
    ]
    for name, relative, old, new, expected in [(None, None, None, None, None)] + flips + controls:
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
            elif not expected:
                failures += [f"licence page, control '{name}': {problem}" for problem in problems]
            elif any(problem.startswith(LICENCE_BUILD) for problem in problems):
                failures.append(f"licence page, flip '{name}': {problems[0]}")
            else:
                failures += [f"licence page, flip '{name}': no failure naming {part!r}" for part in expected
                             if not any(part in problem for problem in problems)]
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
        ("a missing output file", lambda d: (d / "demo/index.html").unlink()),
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
    return ran


def check_promotion_build(failures: list[str]) -> int:
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        staged(root)
        edit(root, "tools/sitemap-config.json", ', "draft/index.html"', "")
        result = run(root, "--base", "/")
        if result.returncode != 1 or "--promote" not in result.stderr:
            failures.append("promotion build: a --base / override of a staged base wrote into site/ without --promote")
        result = run(root, "--base", "/", "--promote")
        if result.returncode != 0 or not (root / "site/index.html").is_file():
            failures.append(f"promotion build: --base / --promote did not write site/: {result.stderr.strip()[:200]}")
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        result = run(root)
        if result.returncode != 0:
            failures.append(f"promotion build: the configured base / did not write site/ without --promote: {result.stderr.strip()[:200]}")
        result = run(root, "--out", str(Path(scratch) / "bad"), "--date", "2026/11/03")
        if result.returncode != 1:
            failures.append(f"promotion build: a malformed --date gave exit {result.returncode}, expected 1")
        out = Path(scratch) / "root"
        result = run(root, "--out", str(out), "--date", "2026-11-02")
        if result.returncode != 0:
            failures.append(f"promotion build: exit {result.returncode}: {result.stderr.strip()}")
            return 3
        home = (out / "index.html").read_text(encoding="utf-8")
        for needed in ('<link rel="canonical" href="https://cleanlanguage.ai/">', '<link rel="apple-touch-icon" href="/assets/baseline/logos/cleanlanguage-touch.png">', '<meta name="author" content="Jeff Posluns">',
                       '<meta property="article:modified_time" content="2026-11-02">', '"@type": "Person"', 'href="/install/"'):
            if needed not in home:
                failures.append(f"promotion build: the home page lacks {needed!r}")
        if "noindex" in home or "/draft/" in home:
            failures.append("promotion build: the home page still carries draft paths or noindex")
        text = (out / "404.html").read_text(encoding="utf-8")
        if '<meta name="robots" content="noindex, nofollow">' not in text or "application/ld+json" in text:
            failures.append("promotion build: 404.html must stay noindex without publish metadata")
        if (out / "draft").exists():
            failures.append("promotion build: the / build wrote draft/, which the live site no longer carries")
        config = json.loads((root / "site-src/site.json").read_text(encoding="utf-8"))
        for page in sorted(p.relative_to(out).as_posix() for p in out.rglob("*.html")):
            text = (out / page).read_text(encoding="utf-8")
            failures += [f"promotion build: {problem}" for problem in scheme_problems(page, text, "/", config)]
            failures += [f"promotion build: {problem}" for problem in about_problems(page, text, "/")]
    return 5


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
        if len(pages) != 18:
            failures.append(f"staged build: {len(pages)} pages, expected 18: {pages}")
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
     replaced("site-src/site.json", '"images/cleanlanguage-card.png",\n    "favicon.ico"',
              '"images/cleanlanguage-card.png"'), "does not list favicon.ico"),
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


# The pin gate, whose LOGOS names the logos that tools/copy-baseline.py copies and the gate requires in the pin.
PIN_GATE = REPO_ROOT / "tools" / "check-baseline-pin.py"
LOGO_PATH = re.compile(r"assets/baseline/logos/([A-Za-z0-9._-]+)")


def load_pin_gate():
    """tools/check-baseline-pin.py as a module, loaded from its path and compiled from its source, as
    tools/copy-baseline.py loads it, so no cached byte code for it is read."""
    spec = importlib.util.spec_from_file_location("check_baseline_pin", PIN_GATE)
    module = importlib.util.module_from_spec(spec)
    exec(compile(PIN_GATE.read_bytes(), str(PIN_GATE), "exec", dont_inherit=True), module.__dict__)
    return module


def logo_set_problem(loaded: set[str], logos: set[str]) -> str | None:
    """Why loaded, the names of the logos that the built pages load, is not exactly logos, the pin gate's LOGOS (None
    if it is)."""
    if loaded != logos:
        return (f"the built pages load {sorted(loaded)}, but the pin gate's LOGOS is {sorted(logos)}; only in the "
                f"pages: {sorted(loaded - logos)}, only in LOGOS: {sorted(logos - loaded)}")
    return None


def check_logo_set(failures: list[str], added: tuple[str, ...] = ()) -> int:
    """The logos that the built pages load, the names of their assets/baseline/logos/ paths, are exactly the pin
    gate's LOGOS, so a name added to the list or dropped from it, or a page that starts or stops loading a logo,
    fails here; logo_set_problem() refuses each of those 4 changes made to what this build gives, and a page that loads
    another logo in place of 1 of LOGOS, and LOGOS with another name in place of 1 of its own, which leave each set its
    size. This check, run again on a new build with the names of added joined to LOGOS, must report the added name
    (and then runs nothing more), so that its report of the built pages cannot be switched off with every case
    passing."""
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
    logos = set(load_pin_gate().LOGOS) | set(added)
    problem = logo_set_problem(loaded, logos)
    if problem:
        failures.append(f"logo set: {problem}")
    if added:
        return 1
    reported: list[str] = []
    check_logo_set(reported, ("zz-added.svg",))
    if not any("only in LOGOS: ['zz-added.svg']" in failure for failure in reported):
        failures.append(f"logo set: check_logo_set() does not report a name added to LOGOS: {reported}")
    if not loaded or not logos:
        failures.append(f"logo set: the built pages load {sorted(loaded)} and the pin gate's LOGOS is {sorted(logos)}, "
                        "so a logo cannot be dropped from each")
        return 1
    faults = (("a name added to LOGOS", loaded, logos | {"zz-added.svg"}),
              ("a name dropped from LOGOS", loaded, logos - {min(logos)}),
              ("a page that starts loading a logo outside LOGOS", loaded | {"zz-loaded.svg"}, logos),
              ("a page that stops loading a logo", loaded - {min(loaded)}, logos),
              ("a page that loads another logo in place of 1 of LOGOS", (loaded - {min(loaded)}) | {"zz-loaded.svg"},
               logos),
              ("LOGOS with another name in place of 1 of its own", loaded, (logos - {min(logos)}) | {"zz-added.svg"}))
    for name, pages, listed in faults:
        if logo_set_problem(pages, listed) is None:
            failures.append(f"logo set: logo_set_problem() does not refuse {name}")
    return 2 + len(faults)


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
    ran += check_about_spacing(failures)
    ran += check_generator_header(failures)
    ran += check_generator_about(failures)
    ran += check_about_source(failures)
    ran += check_about_reader(failures)
    ran += check_specification_digest(failures)
    ran += check_clean_build(failures)
    ran += check_staged_build(failures)
    ran += check_family_pages(failures)
    ran += check_stated_count(failures)
    ran += check_footer(failures)
    ran += check_favicon(failures)
    ran += check_logo_set(failures)
    ran += check_release_flip(failures)
    ran += check_release_placeholder(failures)
    ran += check_release_near_placeholder(failures)
    ran += check_disclosure_states(failures)
    ran += check_verify_page_pin(failures)
    ran += check_committed_render(failures)
    ran += check_licence_page_and_signature(failures)
    ran += check_check_mode(failures)
    ran += check_promotion_build(failures)
    if failures:
        print("test-build-site: failures:")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print(f"test-build-site: all {ran} cases passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
