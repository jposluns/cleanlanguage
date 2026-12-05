"""Read text as a reader is given it, for the licence checks: 1 normalizer and 1 HTML reader.

tools/check-licence-names.py (its layer 2) and the licence page case of tools/test-build-site.py
load this file by its explicit path, from their own folder, never through sys.path. It uses the
standard library only.

normalize(text, decode, strict) makes 1 reading of a string, in this order: when decode is set,
each character reference is decoded as HTML5 decodes it (numeric, hexadecimal and named, through
html.unescape), after check_references() when strict is set, and a decimal reference too long to
decode is refused whether or not strict is set (see Fail closed); then Unicode NFKC; then every
format character (is_format) is removed; then each run of whitespace, as str.split finds it, is made 1
space, and none is kept at either end. Case folding is not part of it: the gate applies
str.casefold to the result, and the page check compares the result as it is.

The format characters are every character of general category Cf, such as the soft hyphen (U+00AD), the zero
width space (U+200B), the joiners (U+200C, U+200D), the word joiner (U+2060), the byte order mark
(U+FEFF), the bidirectional controls and the tag characters; and, outside Cf (EXTRA_FORMAT), the combining
grapheme joiner (U+034F), the 4 Hangul fillers (U+115F, U+1160, U+3164, U+FFA0) and the variation
selectors (U+FE00 to U+FE0F, U+E0100 to U+E01EF). Each shows no glyph of its own, so a word with
one inside it reads to a reader as the word without it.

Fail closed. Input that this module cannot read raises TextError, whose reason is 1 of the fixed
phrases of REASONS and never holds the text that was read, so no caller turns it into empty or
clean text. check_references() refuses a reference-shaped run that does not decode to 1 allowed
character: a numeric reference, with or without its closing semicolon, to zero ("reference to
zero"), to a surrogate ("reference to a surrogate"), above U+10FFFF ("reference out of range"),
or to a control character or a noncharacter that HTML5 replaces or drops, all of U+0001 to
U+001F and U+007F to U+009F but tab, line feed, form feed and carriage return, U+FDD0 to U+FDEF
and the last 2 code points of each plane ("reference to a character that HTML does not allow");
and an ampersand, a letter, letters and digits and a semicolon that is not a name of HTML5
("unknown named reference"). These checks run on the raw text, before any decoding, because
html.unescape and HTMLParser(convert_charrefs=True) turn such references into U+FFFD, drop
them or leave them as text, without an error. A numeric reference is judged by its digits after
any leading zeros, so int() is never given more than 7 decimal or 6 hexadecimal digits, and one
with more digits than that is out of range.

A decimal reference whose digits, leading zeros included, are more than int() converts from a
string (sys.get_int_max_str_digits(), 4300 by default) is "reference too long to decode", since
html.unescape raises ValueError for it, and so does the parser, which decodes text and attribute
values with html.unescape. check_references() refuses it after the checks above, so a reference
that also fails 1 of them, such as one above U+10FFFF or one to zero, is refused with that
check's reason. Each call that decodes, html.unescape in
normalize() and the parser's feed() and close(), in which the parser decodes text and attribute
values and PageReader decodes each CDATA section, turns a ValueError into TextError with that
reason, so it is refused whether or not strict is set. No other call here
raises on its input: html.unescape calls chr() only for a value that it has found to be at most
U+10FFFF and not a surrogate, and unicodedata takes any string.

PageReader reads a page with html.parser.HTMLParser and convert_charrefs=True. read_page()
first runs check_references() on the whole raw page, then feeds it, and refuses a page whose end
the parser leaves unread in its buffer, which HTMLParser.close() would otherwise turn into a
comment or a declaration, or drop, without an error: an unclosed CDATA section ("unclosed CDATA
section"), comment ("unclosed comment"), processing instruction ("unclosed processing
instruction"), other declaration ("unclosed declaration") or tag ("unclosed tag"); and a script
or style element that is still open at the end ("unclosed script or style element").

The readings of a page, each a Reading of kind, where, line and text, in the order of the page:

- text: the text of 1 element, written once when the element ends: its own text nodes and CDATA
  sections, and those of the inline elements inside it (INLINE), joined with nothing between
  them. A CDATA section is text, as in SVG or MathML foreign content, where a browser shows it.
  An element with no text node or CDATA section of its own gives no text reading.
- script: the text of 1 script or style element, as written, such as the JSON-LD of the page.
- comment: the text of 1 comment, which a browser does not show but the page source carries.
- attribute: the value of 1 attribute of TEXT_ATTRIBUTES, each on its own and never joined to
  another: title (a tooltip, read by assistive technology), alt (the text of an image), aria-label
  (the name that assistive technology reads), aria-description, aria-placeholder, aria-valuetext,
  aria-roledescription, aria-braillelabel and aria-brailleroledescription, which assistive
  technology reads or a braille display shows; aria-colindextext and aria-rowindextext (text for
  the place of a table cell), aria-keyshortcuts and accesskey (the keys of a shortcut),
  xlink:title (the title of an SVG link), alttext (a text alternative of a MathML formula), lquote
  and rquote (the quote marks of a MathML string literal), and open, close and separators (the
  fences and separators of a MathML mfenced element), each read since a browser or assistive
  technology may give its value to a reader as text; placeholder (the hint text of a field), label
  (of an option or a track), summary (of a table), abbr (the short name of a table heading, which
  assistive technology can read), value (the text of a field or of an input button, which a
  browser shows) and srcdoc (the page that an iframe shows), each read on any element. The value
  of srcdoc is a page whose references the iframe decodes again, so text_of() decodes it once more.
- meta: the content of a meta element whose name or property is 1 of TEXT_META: the
  description, title and image alt texts of the page, its Open Graph and Twitter cards, and
  the application name, which search engines and link previews show.

Not read as text, each with its reason: an attribute that names other elements by their ids, such
as aria-labelledby, aria-describedby, aria-details or for, since assistive technology reads the
text of those elements, which is read where they stand, and not the ids; an attribute whose value
is a number or a token of a fixed set, such as aria-valuenow, aria-level, role, aria-checked or
aria-current, since assistive technology reads it as a number or in its own words for the token,
and not as the text written; any other attribute, such as class, id, href, src, style, datetime,
download, a data attribute, or an obsolete attribute that holds text, such as the standby of
object or the prompt of isindex, since such a value names a licence only by that value, such as
an address or a file name (see below); the content of any other meta element, such as author,
viewport, a date or an image URL, which is not read, since the meta names whose content this module
reads, as a name or a property, are the ones listed in TEXT_META;
the text that a script writes or that CSS adds (content values), and text in an image or a font,
none of which is in the page source as text.

This module does not hold that a browser never shows the value of an attribute that it does not
read, or that assistive technology never reads it: a browser may show some of them outside the
page, such as the address of a link in its status bar, a suggested file name in its download
interface or an obsolete message, and CSS can show any attribute with attr() in a content value,
which is text that CSS adds. Every attribute value is kept on its own in all_values, which the page
check reads for its clause fragments, apart from the asset paths (the src and srcset of any element
and the href of a link element).

where names the element: the path from the root, each step its tag, its id after #, its classes
after dots, and [n], its place among the earlier siblings with the same tag, id and classes,
from 1; for an attribute, the path then @ and the attribute's name; for a meta element,
head/meta[name=N] or head/meta[property=N], then @content, with no place, so 2 meta elements
of 1 name have 1 where.
"""

from __future__ import annotations

import html
import html.entities
import re
import sys
import unicodedata
from html.parser import HTMLParser
from typing import NamedTuple

REASONS = ("reference to zero", "reference to a surrogate", "reference out of range",
           "reference to a character that HTML does not allow", "unknown named reference",
           "unclosed CDATA section", "unclosed comment", "unclosed processing instruction", "unclosed declaration",
           "unclosed tag", "unclosed script or style element", "reference too long to decode")
EXTRA_FORMAT = frozenset([0x034F, 0x115F, 0x1160, 0x3164, 0xFFA0, *range(0xFE00, 0xFE10), *range(0xE0100, 0xE01F0)])
INLINE = frozenset(["a", "abbr", "b", "bdi", "bdo", "br", "cite", "code", "data", "dfn", "em", "i", "kbd", "mark",
                    "q", "s", "samp", "small", "span", "strong", "sub", "sup", "time", "u", "var", "wbr"])
VOID = frozenset(["area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track",
                  "wbr"])
TEXT_ATTRIBUTES = ("title", "alt", "aria-label", "aria-description", "aria-placeholder", "aria-valuetext",
                   "aria-roledescription", "aria-braillelabel", "aria-brailleroledescription", "aria-colindextext",
                   "aria-rowindextext", "aria-keyshortcuts", "accesskey", "xlink:title", "alttext", "lquote", "rquote",
                   "open", "close", "separators", "placeholder", "label", "summary", "abbr", "value", "srcdoc")
TEXT_META = ("description", "og:description", "twitter:description", "og:title", "twitter:title", "og:image:alt",
             "twitter:image:alt", "og:site_name", "application-name", "apple-mobile-web-app-title")
# A numeric reference, with or without its semicolon, as html.unescape decodes it; and a named one with its
# semicolon, the only form whose name must be known.
NUMERIC = re.compile(r"&#(?:([0-9]+)|[xX]([0-9a-fA-F]+));?")
NAMED = re.compile(r"&([A-Za-z][A-Za-z0-9]*);")
ALLOWED_CONTROLS = (0x09, 0x0A, 0x0C, 0x0D)
# The most digits, after leading zeros, of a numeric reference that is not above U+10FFFF (1114111, or 10FFFF).
MOST_DIGITS = {"decimal": 7, "hexadecimal": 6}
TOO_LONG = "reference too long to decode"


class TextError(ValueError):
    """Input that cannot be read; reason is 1 of REASONS and holds none of the input."""

    def __init__(self, reason: str):
        if reason not in REASONS:
            raise ValueError("an unknown reason")
        super().__init__(reason)
        self.reason = reason


class Reading(NamedTuple):
    kind: str
    where: str
    line: int
    text: str


def is_format(char: str) -> bool:
    return unicodedata.category(char) == "Cf" or ord(char) in EXTRA_FORMAT


def decoded(step, *args):
    """step(*args), with a ValueError of html.unescape or of an HTMLParser that decodes with it, which they raise
    for a decimal reference too long for int(), raised as TextError (see the docstring)."""
    try:
        return step(*args)
    except TextError:
        raise
    except ValueError:
        raise TextError(TOO_LONG) from None


def check_references(text: str) -> None:
    """Raise TextError for the first reference-shaped run of text that does not decode (see the docstring)."""
    limit = sys.get_int_max_str_digits()
    for match in NUMERIC.finditer(text):
        decimal, hexadecimal = match.groups()
        base, written = ("decimal", decimal) if decimal is not None else ("hexadecimal", hexadecimal)
        digits = written.lstrip("0") or "0"
        if len(digits) > MOST_DIGITS[base]:
            raise TextError("reference out of range")
        value = int(digits, 10 if base == "decimal" else 16)
        if value == 0:
            raise TextError("reference to zero")
        if 0xD800 <= value <= 0xDFFF:
            raise TextError("reference to a surrogate")
        if value > 0x10FFFF:
            raise TextError("reference out of range")
        if ((value < 0x20 and value not in ALLOWED_CONTROLS) or 0x7F <= value <= 0x9F
                or 0xFDD0 <= value <= 0xFDEF or (value & 0xFFFE) == 0xFFFE):
            raise TextError("reference to a character that HTML does not allow")
        if base == "decimal" and 0 < limit < len(written):
            raise TextError(TOO_LONG)
    for match in NAMED.finditer(text):
        if match.group(1) + ";" not in html.entities.html5:
            raise TextError("unknown named reference")


def normalize(text: str, decode: bool = True, strict: bool = True) -> str:
    """text decoded (when decode is set; checked first when strict is set), then NFKC, then without FORMAT,
    then with each run of whitespace made 1 space and none at either end."""
    if decode:
        if strict:
            check_references(text)
        text = decoded(html.unescape, text)
    text = unicodedata.normalize("NFKC", text)
    text = "".join(char for char in text if not is_format(char))
    return " ".join(text.split())


def step(tag: str, attrs: dict) -> str:
    name = tag
    if attrs.get("id"):
        name += "#" + attrs["id"]
    for value in (attrs.get("class") or "").split():
        name += "." + value
    return name


class PageReader(HTMLParser):
    """The readings of 1 page (see the module docstring); use read_page()."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.readings: list[Reading] = []
        # Every attribute value, each on its own, as (tag, attribute name, value).
        self.all_values: list[tuple[str, str, str]] = []
        # Every text node and CDATA section of the page, in order.
        self.stream: list[str] = []
        # The open elements: (tag, where, line, own text, places of the children's steps).
        self.stack: list[tuple[str, str, int, list, dict]] = [("", "", 1, [], {})]

    def where(self, tag: str, attrs: dict) -> str:
        parent = self.stack[-1]
        name = step(tag, attrs)
        parent[4][name] = parent[4].get(name, 0) + 1
        return f"{parent[1]}/{name}[{parent[4][name]}]".lstrip("/")

    def owner(self) -> list:
        """The text list of the innermost open element that is not inline."""
        for entry in reversed(self.stack):
            if entry[0] not in INLINE:
                return entry[3]
        return self.stack[0][3]

    def handle_starttag(self, tag: str, attrs: list) -> None:
        values = {name: value for name, value in attrs if value is not None}
        where = self.where(tag, values)
        line = self.getpos()[0]
        for name, value in attrs:
            if value is None:
                continue
            self.all_values.append((tag, name, value))
            if name in TEXT_ATTRIBUTES:
                self.readings.append(Reading("attribute", f"{where}@{name}", line, value))
        if tag == "meta" and "content" in values:
            for key in ("name", "property"):
                if values.get(key, "").lower() in TEXT_META:
                    self.readings.append(Reading("meta", f"head/meta[{key}={values[key].lower()}]@content", line,
                                                 values["content"]))
        if tag not in VOID:
            self.stack.append((tag, where, line, [], {}))

    def handle_startendtag(self, tag: str, attrs: list) -> None:
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def close_element(self) -> None:
        tag, where, line, own, _ = self.stack.pop()
        if tag not in INLINE and own:
            kind = "script" if tag in ("script", "style") else "text"
            self.readings.append(Reading(kind, where, line, "".join(own)))

    def handle_endtag(self, tag: str) -> None:
        # An end tag closes the innermost open element of its tag and every element inside it; an end tag
        # with no open element of its tag closes nothing.
        if not any(entry[0] == tag for entry in self.stack[1:]):
            return
        while True:
            closing = self.stack[-1][0]
            self.close_element()
            if closing == tag:
                return

    def text(self, data: str) -> None:
        self.stream.append(data)
        self.owner().append(data)

    def handle_data(self, data: str) -> None:
        self.text(data)

    def unknown_decl(self, data: str) -> None:
        # The parser does not decode a CDATA section, so it is decoded here; read_page() has checked every
        # reference of the page before the parse.
        if data.startswith("CDATA["):
            self.text(html.unescape(data[len("CDATA["):]))

    def handle_comment(self, data: str) -> None:
        self.readings.append(Reading("comment", f"{self.stack[-1][1]}/<!--".lstrip("/"), self.getpos()[0], data))


def read_page(page: str) -> PageReader:
    """The readings of page, or TextError when the page cannot be read (see the module docstring)."""
    check_references(page)
    reader = PageReader()
    decoded(reader.feed, page)
    left = reader.rawdata
    if left.startswith("<![CDATA["):
        raise TextError("unclosed CDATA section")
    if left.startswith("<!--"):
        raise TextError("unclosed comment")
    if left.startswith("<?"):
        raise TextError("unclosed processing instruction")
    if left.startswith("<!"):
        raise TextError("unclosed declaration")
    if left.startswith("<"):
        raise TextError("unclosed tag")
    if getattr(reader, "cdata_elem", None) is not None:
        raise TextError("unclosed script or style element")
    decoded(reader.close)
    while len(reader.stack) > 1:
        reader.close_element()
    return reader


def text_of(reading: Reading) -> str:
    """The normalized text of a reading. A text node and an attribute value arrive decoded, since HTMLParser
    decodes their references, and a CDATA section is decoded as it is read, so none is decoded again; a comment
    and the text of a script or style element arrive as written, so their references are checked and decoded;
    and the value of srcdoc is a page whose references the iframe decodes again, so they are checked and decoded
    once more."""
    again = (reading.kind in ("comment", "script")
             or (reading.kind == "attribute" and reading.where.endswith("@srcdoc")))
    return normalize(reading.text, decode=again, strict=True)
