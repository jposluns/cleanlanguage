#!/usr/bin/env python3
"""Refuse inline code in every HTML page and SVG file under site/.

The site's own pages carry no inline code (template specification, section 5):
every script loads from a file, and every style comes from a stylesheet. The
site-wide security policy allows ``'unsafe-inline'`` scripts, because Cloudflare's
own scripts need it, so a browser no longer blocks an inline script or an inline
event handler on these pages. This gate enforces the rule instead.

It reads every ``.html`` and ``.htm`` file under ``site/``, at any depth, with
Python's HTML parser (``html.parser``), and every ``.svg`` file with Python's XML
parser (``xml.parsers.expat``), because a browser reads an SVG file as XML.

HTML pages
----------

The parser reads the content of ``script``, ``style``, ``noscript``, ``title``,
``textarea``, ``xmp``, ``iframe``, ``noembed`` and ``noframes`` as raw text on
every Python version, as a browser with scripting on does (``RAW_TEXT_ELEMENTS``
below). It then reads the raw text of each ``<noscript>`` element again as
markup, with checks 1 to 5 and 10, because a browser with scripting off reads it
that way; checks 6 to 9 read the whole file's text, which holds that content. In
every HTML page it refuses:

1. A ``<script>`` element without a ``src`` attribute, whatever its ``type``,
   unless its first ``type`` attribute is ``application/ld+json`` (ignoring case
   and surrounding whitespace). That is a structured-data block, which the
   browser never runs. A browser uses the first of 2 attributes with the same
   name, and so does this check. A ``<script>`` element with ``src`` that also
   holds text other than whitespace fails too: the browser ignores that text,
   so it can only be dead code or a decoy.
2. Any attribute whose name starts with ``on``, on any element. The parser reads
   ``/`` as an attribute separator, as a browser does, so
   ``<span/onclick="...">`` counts.
3. A ``javascript:`` URL in an ``href``, ``src``, ``action`` or ``formaction``
   attribute, or in any attribute whose name ends in ``:href`` (such as
   ``xlink:href``), after character references are decoded, leading and trailing
   control characters and spaces are removed, and every tab, line feed and
   carriage return is removed, as a browser does before it reads the scheme.
   The scheme compares without regard to case.
4. Any ``<style>`` element and any ``style`` attribute.
5. Any ``srcdoc`` attribute, on any element. (An ``<animate>`` or ``<set>``
   element can change a link only inside ``<svg>``, which check 7 refuses.)
6. A page where a plain text count differs from what the parser reports: the
   number of ``<script`` and ``<style`` start tags, ignoring case, or the number
   of ``on`` attributes, counted anywhere in the file's text as ``on`` followed by
   ASCII letters and ``=`` (with optional whitespace before the ``=``), ignoring
   case, after whitespace, a ``/`` or a quote. The parser's counts include those
   of each ``<noscript>`` content read as markup. This catches markup that the
   parser reads differently from a browser, such as an element the parser takes
   to be text, whatever the shape of the tag around it. Prose that contains such
   a sequence also fails this check; write it with a character reference (for
   example ``on&#x63;lick=``).
7. The elements ``svg``, ``math``, ``iframe``, ``textarea``, ``xmp``,
   ``noembed``, ``noframes``, ``plaintext`` and ``template``, found in the
   text as ``<`` and the name, ignoring case, followed by whitespace, ``/``,
   ``>`` or the end of the text. The parser reads them differently from a
   browser, and no page uses them, with 1 exception: the light and dark switch
   of template specification 7.33 (baseline 1.6.0), which carries 2 inline
   ``<svg>`` glyphs that the specification requires. Before checks 1 to 10 run,
   the gate replaces that switch, byte for byte as ``SCHEME_SWITCH`` below holds
   it, with the same button without its 2 ``<svg>`` children, so its own
   button and text are still checked. Any other ``<svg``, including a switch
   that differs by 1 byte, still fails check 7. Each page must carry the switch
   exactly once, in the place 7.33 sets: the page's elements that carry a
   ``data-scheme-toggle`` attribute, which ``scheme.js`` wires and shows, read
   as parsed elements (an attribute name in any letter case, and the content of
   ``<noscript>`` read as markup), must be exactly 1, and that 1 must be
   ``SCHEME_SWITCH``, byte for byte, the last child of ``header.mast``, after
   ``nav.nav``, with no ancestor whose content a browser with scripting on,
   the only case in which ``scheme.js`` runs, does not render as page elements
   (``INERT_ELEMENTS``: ``noscript``, ``template``, ``plaintext``, the raw-text
   and RCDATA elements, and the elements ``tools/check-install-page.py`` hides
   for that reason, ``audio``, ``canvas``, ``datalist``, ``meter``, ``object``,
   ``progress``, ``rp``, ``select`` and ``video``, whose content a browser
   renders only as fallback, only in its control or not at all, so this
   refuses more than a browser hides). Class names are read as HTML reads
   them, split on ASCII whitespace only, so ``class="mast&nbsp;x"`` is not
   ``mast``. A page with an end tag that closes no open element before that
   switch's parent ends fails, since its place is then not known. A
   self-closing tag leaves an element that is neither void nor in ``<svg>``
   open, as in a browser, so ``<nav class="nav"/>`` before the switch makes
   the switch its child; a self-closing tag in ``<math>``, which a browser
   would close, also stays open here, so such a page fails.
8. Any ``<![CDATA[`` in the text, ignoring case.
9. The text ``<!-->`` or ``<!--->``, wherever it stands, such as inside an
   attribute value, and not only where it opens a comment.
10. On every page, a ``<script>`` element whose first ``src`` is not a
    same-origin path: after the URL clean-up of check 3, it must start with
    ``/`` and not with ``//`` or ``/\\``. This check reads the committed source
    files only. Cloudflare injects its own scripts into the pages it serves (the
    Web Analytics beacon from ``https://static.cloudflareinsights.com`` and the
    JavaScript Detections loader), which the site-wide security policy allows,
    so a served page does load a script from another origin; no committed page
    may. The install page keeps its own list of allowed scripts
    (``tools/check-install-page.py`` check 6).

SVG files
---------

A file that holds ``<!DOCTYPE`` or ``<!ENTITY``, ignoring case, fails before it
is parsed, because an XML internal entity can carry markup, so no entity is ever
expanded. The XML parser then reads the file with namespaces resolved; a file it
refuses fails, and so does any processing instruction. Each check below applies
to an element's or attribute's local name, whatever its namespace prefix:

11. Any element outside the SVG namespace (``http://www.w3.org/2000/svg``),
    including one with no namespace. That covers an XHTML ``<script>`` or any
    other element from a second vocabulary.
12. Any ``script``, ``style`` or ``foreignObject`` element.
13. Any attribute whose local name starts with ``on``, ignoring case, any
    attribute whose local name is ``style`` or ``srcdoc``, and a ``javascript:``
    URL (cleaned up as in check 3) in any attribute whose local name is
    ``href``, ``src``, ``action`` or ``formaction``, in any namespace (so
    ``xlink:href`` and any other prefix count).
14. An ``animate`` or ``set`` element whose ``attributeName`` is ``href`` or
    ends in ``:href``, ignoring case and surrounding whitespace, because it can
    change a link to a ``javascript:`` URL after the file loads.

Python versions
---------------

The gate runs only on Python 3.14 (``SUPPORTED_PYTHONS`` below), the version its
guarantees are stated for; on any other version, 3.7 or later, it exits 3
before it reads a file. Python 3.6 and older cannot compile the file, which
imports ``annotations`` from ``__future__``, so they exit 1 instead. The gate
prints the Python version it ran under. The raw-text element list is
set on the HTML parser, so the reading of those elements does not depend on the
version. Other ``html.parser`` behaviour does change between versions: how a
comment ends (``--!>``), how a ``<!`` declaration or a ``<![CDATA[`` section is
read, which end tags close a raw-text element, and how an unfinished tag at the
end of a file is reported (3.14 changed these). Checks 6 to 9 are plain text
checks, which read the same on every version, and they refuse or count the cases
where those changes matter for script, style and ``on`` attributes. A
``javascript:`` URL or a ``srcdoc`` attribute inside such markup stays
version-dependent. The XML parser follows the XML specification on every
version.

``inline_code_problems`` makes the same version check and raises
``UnsupportedPython``, so the tools that load it as a module refuse another
version too, each with exit 3 and its own message from Python 3.7 on (3.9 for
``tools/check-install-page.py``, whose docstring says why).
``tools/check-instructions-page.py`` refuses through that exception.
``tools/check-install-page.py`` has its own version guard, which fires first,
before it reads a file; it catches the exception too, should the two lists of
supported versions part (its docstring, Python versions).

The check reads the minor version only, so it admits every 3.14 release, and
``html.parser`` has changed within a minor version before. A pass of
``tools/test-inline-code.py`` is evidence only for the interpreter it ran on.
The Site hardening workflow runs the suite on the same interpreter just before
the gate; tools/pages-build.sh and the tools that load the module do not.

What it does not verify
-----------------------

It reads files only; it runs no browser. ``html.parser`` is not the HTML
parsing algorithm of the specification, so markup built to make them disagree
can still slip past checks 1 to 5 in an HTML page. Checks 6 to 9 narrow that:
check 6 compares counts only for script and style start tags and for ``on``
attributes, so a ``javascript:`` URL or a ``srcdoc`` attribute that the parser
reads as text is outside it. The switch reading of check 7 is not a full HTML5
tree builder either: it models only the open elements as their start and end
tags nest, void elements, the slash of a self-closing tag (honoured only in
``<svg>``), the attribute name ``data-scheme-toggle`` in any letter case,
class names split on ASCII whitespace, and the ancestors in
``INERT_ELEMENTS``. What guarantees the committed pages is the generator:
``tools/build-site.py --check``, a site gate, compares them byte for byte
with a fresh build, and the generator's validator holds each page's markup
from ``<body>`` to the end of ``header.mast`` to its pinned bytes, at the
start of the page's body; it pins nothing after ``header.mast``, and a change
to its pinned markup made together with the same change to the generator
passes it. The gate does not judge the files
that external scripts load (under ``site/assets/baseline/``), other URL
schemes such as ``data:``, ``<meta
http-equiv="refresh">``, or animation of attributes other than ``href``. The
security policy covers some of those cases: ``default-src 'none'`` blocks
frames and objects, and ``img-src 'self'`` blocks ``data:`` images. It does not
read files other than HTML pages and SVG files, so a document served from
another extension is outside it.

Exit codes:
  0  no file carries inline code
  1  a file carries inline code or refused markup, the parser and a text count disagree, or the XML parser refuses an SVG file
  2  an argument was given; the check takes none and refuses it before it
     reads any file that it checks
  3  site/ or a file could not be read, a file is not UTF-8, no HTML page was found, or the Python
     version is 3.7 or later and not a supported one
"""

from __future__ import annotations

import os
import platform
import re
import sys
import xml.parsers.expat
from html.parser import HTMLParser
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SITE = REPO_ROOT / "site"
PAGE_SUFFIXES = (".html", ".htm")
SVG_SUFFIX = ".svg"
SVG_NAMESPACE = "http://www.w3.org/2000/svg"
# The (major, minor) versions the gate runs on: the versions the docstring's guarantees
# are stated for. From Python 3.7 on, main() and inline_code_problems() refuse every
# other version, and check-instructions-page.py refuses it through the latter; from 3.9
# on, check-install-page.py refuses it with its own guard, which fires first.
# Every patch release of these versions passes the check; tools/test-inline-code.py is
# evidence only for the interpreter it ran on (docstring, Python versions).
SUPPORTED_PYTHONS = ((3, 14),)

DATA_BLOCK_TYPE = "application/ld+json"
URL_ATTRIBUTES = ("href", "src", "action", "formaction")
ANIMATION_ELEMENTS = ("animate", "set")
SVG_REFUSED_ELEMENTS = ("script", "style", "foreignObject")
# Elements whose content the parser reads as raw text, on every Python version. A browser with
# scripting on reads noscript this way; title and textarea are RCDATA in a browser, which holds no
# tags either. Python 3.14 reads title and textarea as RCDATA and xmp, iframe, noembed and noframes
# as raw text by default; earlier versions read only script and style as raw text.
RAW_TEXT_ELEMENTS = ("script", "style", "noscript", "title", "textarea", "xmp", "iframe", "noembed", "noframes")
# Elements whose content a browser with scripting on (the only case in which scheme.js runs) does not render as
# page elements (noscript, template, plaintext, the raw-text and RCDATA elements) or renders only as fallback,
# only in its control or not at all (the other elements of tools/check-install-page.py's HIDING_ELEMENTS: audio,
# canvas, datalist, meter, object, progress, rp, select and video). Check 7 places no switch inside one.
INERT_ELEMENTS = RAW_TEXT_ELEMENTS + (
    "template", "plaintext", "audio", "canvas", "datalist", "meter", "object", "progress", "rp", "select", "video"
)
# HTML separates class names by ASCII whitespace only; str.split() also splits on U+00A0 and other spaces.
ASCII_WHITESPACE = re.compile(r"[ \t\n\f\r]+")
# A browser removes leading and trailing C0 controls and spaces from a URL, and
# every ASCII tab or newline inside it, before it reads the scheme.
URL_EDGES = "".join(chr(code) for code in range(0x21))
URL_REMOVED = re.compile(r"[\t\n\r]")
RAW_START = re.compile(r"<(script|style)(?=[\s/>])", re.I)
RAW_HANDLER = re.compile(r"(?<=[\s/\"'])on[a-z]+\s*=", re.I)
REFUSED_ELEMENTS = ("svg", "math", "iframe", "textarea", "xmp", "noembed", "noframes", "plaintext", "template")
RAW_REFUSED_ELEMENT = re.compile(r"<(" + "|".join(REFUSED_ELEMENTS) + r")(?=[\s/>]|$)", re.I)
RAW_CDATA = re.compile(r"<!\[CDATA\[", re.I)
RAW_SHORT_COMMENT = re.compile(r"<!---?>")
RAW_SVG_DECLARATION = re.compile(r"<!(DOCTYPE|ENTITY)", re.I)
# The light and dark switch of template specification 7.33 (baseline 1.6.0), byte for byte as in the
# reference pages (reference/install.html line 18), as tools/build-site.py writes it. Check 7 requires
# this exact string once per page, as the only element with data-scheme-toggle, and admits its 2 <svg>
# elements only inside it.
SCHEME_SWITCH = (
    '<button class="scheme" type="button" data-scheme-toggle aria-pressed="false" hidden>'
    '<svg class="moon" viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" '
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
    '<path d="M20.5 14.2A8.5 8.5 0 0 1 9.8 3.5a8.5 8.5 0 1 0 10.7 10.7z"/></svg>'
    '<svg class="sun" viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" '
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
    '<circle cx="12" cy="12" r="4.2"/>'
    '<path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M5.3 18.7l1.6-1.6M17.1 6.9l1.6-1.6"/>'
    '</svg><span class="vh">Dark mode</span></button>'
)
# The switch as checks 1 to 10 read it: the same button without its 2 <svg> children.
SCHEME_SWITCH_READ = re.sub(r"<svg\b.*?</svg>", "", SCHEME_SWITCH)
# scheme.js wires and shows every element that carries this attribute ("[data-scheme-toggle]").
SCHEME_TOGGLE = "data-scheme-toggle"
VOID_ELEMENTS = ("area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr")

RULE = (
    "the site's own pages must not use inline code (template specification, section 5), "
    "and this gate enforces that rule"
)


class UnsupportedPython(Exception):
    """Raised by inline_code_problems on a Python version outside SUPPORTED_PYTHONS."""


def die(message: str) -> None:
    print(f"check-inline-code: {message}", file=sys.stderr)
    raise SystemExit(3)


def python_problem() -> str | None:
    """Why this Python version is not a supported one, or None when it is."""
    if sys.version_info[:2] in SUPPORTED_PYTHONS:
        return None
    supported = ", ".join(f"{major}.{minor}" for major, minor in SUPPORTED_PYTHONS)
    return (f"runs only on Python {supported}, the versions its guarantees are stated for; "
            f"this is Python {sys.version_info[0]}.{sys.version_info[1]}")


def clean_url(value: str) -> str:
    return URL_REMOVED.sub("", value.strip(URL_EDGES))


def is_javascript_url(value: str) -> bool:
    return clean_url(value).lower().startswith("javascript:")


def is_same_origin_path(value: str) -> bool:
    url = clean_url(value)
    return url.startswith("/") and not url.startswith(("//", "/\\"))


def is_href_name(name: str) -> bool:
    return name == "href" or name.endswith(":href")


def class_names(value: str) -> list[str]:
    """The class names in a class attribute's value, split on ASCII whitespace only, as a browser splits them."""
    return [name for name in ASCII_WHITESPACE.split(value) if name]


def line_of(text: str, index: int) -> int:
    return text.count("\n", 0, index) + 1


class InlineCodeParser(HTMLParser):
    CDATA_CONTENT_ELEMENTS = RAW_TEXT_ELEMENTS
    RCDATA_CONTENT_ELEMENTS = ()

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.problems: list[str] = []
        self.starts = {"script": 0, "style": 0}
        self.handlers = 0
        self.external_script: int | None = None
        self.noscript: int | None = None
        self.noscript_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.element(tag, attrs)
        if tag == "noscript":
            self.noscript = self.getpos()[0]
            self.noscript_text = []

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.element(tag, attrs)
        self.external_script = None

    def handle_endtag(self, tag: str) -> None:
        if tag == "script":
            self.external_script = None
        if tag == "noscript":
            self.read_noscript()

    def handle_data(self, data: str) -> None:
        if self.noscript is not None:
            self.noscript_text.append(data)
        if self.external_script is not None and data.strip():
            self.problems.append(f"line {self.external_script}: a <script> element with src that also holds text")
            self.external_script = None

    def close(self) -> None:
        super().close()
        self.read_noscript()

    def read_noscript(self) -> None:
        """Read the raw text of the open <noscript> again as markup, as a browser with scripting off does."""
        if self.noscript is None:
            return
        line, text = self.noscript, "".join(self.noscript_text)
        self.noscript, self.noscript_text = None, []
        inner = scan(text)
        self.starts = {tag: count + inner.starts[tag] for tag, count in self.starts.items()}
        self.handlers += inner.handlers
        # Checks 6 to 9 read the whole file's text, which holds this content, so only the parser checks run here.
        for problem in inner.problems:
            self.problems.append(f"line {line}: inside <noscript>, read as markup, {problem}")

    def element(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        line = self.getpos()[0]
        if tag in self.starts:
            self.starts[tag] += 1
        self.handlers += sum(1 for name, _ in attrs if name.startswith("on"))
        names = [name for name, _ in attrs]
        if tag == "script" and "src" in names:
            self.external_script = line
            src = next(value or "" for name, value in attrs if name == "src")
            if not is_same_origin_path(src):
                self.problems.append(f"line {line}: a <script> loads {src!r}, which is not a same-origin path")
        elif tag == "script":
            kind = next((value or "" for name, value in attrs if name == "type"), "")
            if kind.strip(" \t\n\f\r").lower() != DATA_BLOCK_TYPE:
                self.problems.append(f"line {line}: a <script> element without src (type {kind!r})")
        if tag == "style":
            self.problems.append(f"line {line}: a <style> element")
        for name, value in attrs:
            if name.startswith("on"):
                self.problems.append(f"line {line}: an event-handler attribute {name!r} on <{tag}>")
            elif name == "style":
                self.problems.append(f"line {line}: a style attribute on <{tag}>")
            elif name == "srcdoc":
                self.problems.append(f"line {line}: a srcdoc attribute on <{tag}>")
            elif (name in URL_ATTRIBUTES or is_href_name(name)) and value and is_javascript_url(value):
                self.problems.append(f"line {line}: a javascript: URL in the {name} attribute of <{tag}>")


def scan(text: str) -> InlineCodeParser:
    parser = InlineCodeParser()
    parser.feed(text)
    parser.close()
    return parser


class SwitchScan(HTMLParser):
    """Check 7: where each element with data-scheme-toggle starts, and for the first, its parent and the element
    before it (each a name and classes) and where the end tag of its parent starts; and whether any of them sits
    inside an element of INERT_ELEMENTS. The content of <noscript> is read as markup. Not a full HTML5 tree
    builder: it models the open elements as tags nest, void elements, the slash only in <svg>, and class names
    split on ASCII whitespace; the committed pages rest on build-site.py --check and the generator's validator."""
    CDATA_CONTENT_ELEMENTS = tuple(name for name in RAW_TEXT_ELEMENTS if name != "noscript")
    RCDATA_CONTENT_ELEMENTS = ()

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.toggles: list[tuple[int, int]] = []
        # The open elements, and the element that ended last (or a void one) since the last start tag.
        self.open: list[tuple[str, list[str]]] = []
        self.previous: tuple[str, list[str]] | None = None
        self.parent: tuple[str, list[str]] | None = None
        self.before: tuple[str, list[str]] | None = None
        self.depth = 0
        self.parent_end: tuple[int, int] | None = None
        self.unbalanced = False
        # Whether an element with data-scheme-toggle starts inside an element of INERT_ELEMENTS.
        self.inert = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        classes = class_names(next((value or "" for name, value in attrs if name == "class"), ""))
        if any(name == SCHEME_TOGGLE for name, _ in attrs):
            if not self.toggles:
                self.parent = self.open[-1] if self.open else None
                self.before, self.depth = self.previous, len(self.open)
            self.inert = self.inert or any(name in INERT_ELEMENTS for name, _ in self.open)
            self.toggles.append(self.getpos())
        self.previous = (tag, classes) if tag in VOID_ELEMENTS else None
        if tag not in VOID_ELEMENTS:
            self.open.append((tag, classes))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        # A browser honours the slash only in <svg> (foreign content); any other element that is not void stays open.
        foreign = tag == "svg" or any(name == "svg" for name, _ in self.open)
        self.handle_starttag(tag, attrs)
        if tag not in VOID_ELEMENTS and foreign:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag in VOID_ELEMENTS:
            return
        if not self.open or self.open[-1][0] != tag:
            # A browser may close other elements here, so the switch's place is not known.
            self.unbalanced = self.unbalanced or self.parent_end is None
            return
        self.previous = self.open.pop()
        if self.toggles and self.parent_end is None and len(self.open) < self.depth:
            self.parent_end = self.getpos()


def position(text: str, index: int) -> tuple[int, int]:
    """The (line, column) of index in text, as HTMLParser.getpos() reports where a tag starts."""
    return text.count("\n", 0, index) + 1, index - text.rfind("\n", 0, index) - 1


def switch_problems(text: str) -> list[str]:
    """Check 7: the light and dark switch exactly once, the only element with data-scheme-toggle, in its place."""
    found = SwitchScan()
    found.feed(text)
    found.close()
    at = text.find(SCHEME_SWITCH)
    parent, before = found.parent or ("", []), found.before or ("", [])
    if (text.count(SCHEME_SWITCH) != 1 or found.toggles != [position(text, at)] or found.unbalanced or found.inert
            or parent[0] != "header" or "mast" not in parent[1] or before[0] != "nav" or "nav" not in before[1]
            or found.parent_end != position(text, at + len(SCHEME_SWITCH))):
        line = found.toggles[0][0] if found.toggles else line_of(text, max(at, 0))
        return [
            f"line {line}: the page carries the light and dark switch {text.count(SCHEME_SWITCH)} times and "
            f"{len(found.toggles)} elements with data-scheme-toggle; exactly 1 of each is required, the same "
            "element, as the last child of header.mast, after nav.nav, outside every element of INERT_ELEMENTS"
        ]
    return []


def count_problems(text: str, parser: InlineCodeParser) -> list[str]:
    """Check 6: the plain text counts against the parser's counts."""
    problems = []
    for tag in ("script", "style"):
        raw = sum(1 for match in RAW_START.finditer(text) if match.group(1).lower() == tag)
        if raw != parser.starts[tag]:
            problems.append(
                f"a text count finds {raw} <{tag}> start tags but the parser reads {parser.starts[tag]}; "
                "the parser and a browser may read this markup differently, so it cannot be checked"
            )
    raw_handlers = len(RAW_HANDLER.findall(text))
    if raw_handlers != parser.handlers:
        problems.append(
            f"a text count finds {raw_handlers} on* attributes in the file's text but the parser reads "
            f"{parser.handlers}; the parser and a browser may read this markup differently, so it cannot be checked"
        )
    return problems


def markup_problems(text: str) -> list[str]:
    """Check 7's refusal of elements by name, and checks 8 and 9, in an HTML page, by text matches and not by the
    parser: each element that check 7 refuses, found as < and its name, ignoring case, followed by whitespace, /, >
    or the end of the text (RAW_REFUSED_ELEMENT), each <![CDATA[, ignoring case (RAW_CDATA), and each text <!--> or
    <!---> (RAW_SHORT_COMMENT), wherever it stands, such as inside an attribute value, whether or not the parser or a
    browser reads it as markup. Check 7's rule on the light and dark switch runs in switch_problems()."""
    problems = []
    for match in RAW_REFUSED_ELEMENT.finditer(text):
        problems.append(
            f"line {line_of(text, match.start())}: a <{match.group(1).lower()}> element, which the parser "
            "may read differently from a browser and which no page uses"
        )
    for match in RAW_CDATA.finditer(text):
        problems.append(f"line {line_of(text, match.start())}: a <![CDATA[ section in an HTML page")
    for match in RAW_SHORT_COMMENT.finditer(text):
        problems.append(f"line {line_of(text, match.start())}: the text {match.group(0)!r} in an HTML page")
    return problems


def split_name(name: str) -> tuple[str, str]:
    """(namespace, local name) of an expat name; the namespace is '' when there is none."""
    namespace, _, local = name.rpartition(" ")
    return namespace, local


def svg_problems(text: str) -> list[str]:
    """Checks 11 to 14: an SVG file read with the XML parser, namespaces resolved, entities never expanded."""
    declarations = [
        f"line {line_of(text, match.start())}: a <!{match.group(1).upper()} declaration in an SVG file"
        for match in RAW_SVG_DECLARATION.finditer(text)
    ]
    if declarations:
        return declarations
    problems: list[str] = []
    parser = xml.parsers.expat.ParserCreate(namespace_separator=" ")

    def where() -> str:
        return f"line {parser.CurrentLineNumber}"

    def declaration(*_) -> None:
        problems.append(f"{where()}: a document type or entity declaration in an SVG file")

    def instruction(target: str, _data: str) -> None:
        problems.append(f"{where()}: a processing instruction <?{target} ...?> in an SVG file")

    def start(name: str, attrs: dict[str, str]) -> None:
        namespace, local = split_name(name)
        if namespace != SVG_NAMESPACE:
            problems.append(f"{where()}: an element <{local}> in the namespace {namespace or '(none)'!r}; "
                            "an SVG file may hold only SVG elements")
        if local in SVG_REFUSED_ELEMENTS:
            problems.append(f"{where()}: a <{local}> element in an SVG file")
        if local in ANIMATION_ELEMENTS:
            target = next((value for key, value in attrs.items() if split_name(key) == ("", "attributeName")), "")
            if is_href_name(target.strip().lower()):
                problems.append(f"{where()}: an <{local}> element that animates {target!r}")
        for key, value in attrs.items():
            lower = split_name(key)[1].lower()
            if lower.startswith("on"):
                problems.append(f"{where()}: an event-handler attribute {key!r} on <{local}>")
            elif lower in ("style", "srcdoc"):
                problems.append(f"{where()}: a {lower} attribute on <{local}>")
            elif lower in URL_ATTRIBUTES and is_javascript_url(value):
                problems.append(f"{where()}: a javascript: URL in the {key!r} attribute of <{local}>")

    parser.StartDoctypeDeclHandler = declaration
    parser.EntityDeclHandler = declaration
    parser.ProcessingInstructionHandler = instruction
    parser.StartElementHandler = start
    try:
        parser.Parse(text.encode("utf-8"), True)
    except xml.parsers.expat.ExpatError as error:
        problems.append(f"line {error.lineno}: the XML parser refuses the file ({xml.parsers.expat.ErrorString(error.code)})")
    return problems


def inline_code_problems(text: str, svg: bool = False) -> list[str]:
    """Each piece of inline code or refused markup in a file, as 'line N: ...'; raises UnsupportedPython."""
    unsupported = python_problem()
    if unsupported:
        raise UnsupportedPython(unsupported)
    if svg:
        return svg_problems(text)
    problems = switch_problems(text)
    text = text.replace(SCHEME_SWITCH, SCHEME_SWITCH_READ)
    parser = scan(text)
    return problems + parser.problems + count_problems(text, parser) + markup_problems(text)


def files() -> tuple[list[Path], list[Path]]:
    if not SITE.is_dir():
        die(f"{SITE.relative_to(REPO_ROOT)} is not a directory")

    def fail(error: OSError) -> None:
        die(f"could not list {error.filename}: {error.strerror}")

    pages: list[Path] = []
    svgs: list[Path] = []
    for folder, _, names in os.walk(SITE, onerror=fail):
        pages += [Path(folder) / name for name in names if name.lower().endswith(PAGE_SUFFIXES)]
        svgs += [Path(folder) / name for name in names if name.lower().endswith(SVG_SUFFIX)]
    if not pages:
        die("found no HTML page under site/")
    return sorted(pages), sorted(svgs)


def main() -> int:
    unsupported = python_problem()
    if unsupported:
        die(unsupported)
    problems: list[str] = []
    pages, svgs = files()
    for path in pages + svgs:
        where = path.relative_to(REPO_ROOT)
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            die(f"could not read {where} as UTF-8: {error}")
        svg = path.name.lower().endswith(SVG_SUFFIX)
        problems += [f"{where} {problem}" for problem in inline_code_problems(text, svg)]
    version = f"Python {platform.python_version()}"
    if problems:
        print(f"Inline code found ({version}); {RULE}. The security policy allows 'unsafe-inline', so a "
              "browser would run it. Load scripts from files under site/assets/baseline/ and styles from a stylesheet.")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print(f"No inline code in the {len(pages)} HTML pages and {len(svgs)} SVG files under site/ ({version}).")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(f"{sys.argv[0]}: unknown argument {sys.argv[1]!r}; this check takes no argument", file=sys.stderr)
        sys.exit(2)
    sys.exit(main())
