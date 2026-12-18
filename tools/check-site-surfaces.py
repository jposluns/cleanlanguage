#!/usr/bin/env python3
"""Hold every deployed text surface to the site generator's recorded release values.

What it does
============

This gate inverts the old anti-forgery scans: instead of refusing known bad
spellings of a checksum, sentence, file name, version or download link (a deny
list that repeated bypasses showed to be open), it accepts only the values the
site generator emits for the recorded release, and refuses everything else of
a protected shape on every deployed text surface, failing closed. The deny
scans it replaces lived in tools/check-install-page.py (raw and reader-text
scans of the install page) and in tools/check-release-links.py (the site-wide
zip-name scan, its retired check 6); the byte pins those gates keep (the skill
download block, the whole verify page, the structural pins) are unchanged and
this gate does not repeat them.

Scope: every regular file under site/, read as text, except
  * site/assets/baseline/**: excluded because every one of those files is
    already held byte for byte to .baseline/SHA256SUMS by
    tools/check-baseline-pin.py, a stronger pin than any scan here;
  * files whose suffix is .zip, .png or .ico: binary artefacts and images,
    which no text reading can scan (a residual stated below).
A file of any other name or suffix, a new or unexpected one included, is read
and scanned, so a planted text file is inside the scope, not outside it; a
file that is not valid UTF-8 is refused.

Readings. Each HTML page is read 4 ways, so no channel of the file sits in an
unscanned gap:
  (a) the joined renderable reading: the page's text with character references
      decoded and comments dropped, joined across inline elements and broken
      only at the block-level tags of FLOW_BREAKS (loaded from
      tools/check-install-page.py), with every details read as open and hidden
      text included, so a value split by an inline tag inside a closed fold or
      inside hidden text still reads as 1 run;
  (b) every decoded surface separately: each text run, each comment, each
      attribute value, script and style content and each declaration, entity
      decoded (comments, declarations, script and style content are decoded
      with html.unescape as well, which only widens detection) and normalized
      by reader_text of tools/check-install-page.py (NFKC, invisibles deleted,
      case folded, common homoglyphs read as the ASCII characters they
      resemble);
  (c) the raw text, scanned for contiguous literal forms and, through
      reader_text, for confusable or compatibility spellings;
  (d) the sighted reading: the text a sighted reader sees, joined exactly
      where the committed stylesheets and the HTML rendering rules join it.
      Text that is_hiding_element of tools/check-install-page.py reads as
      hidden ([hidden], inert, popover, aria-hidden, a closed dialog, the .vh
      and other hiding classes, the HIDING_ELEMENTS) contributes nothing: no
      text and no flow break, because a browser renders nothing for it, so a
      hidden decoy character cannot split a shown run. template content is
      never rendered and contributes nothing either. A FLOW_BREAKS tag breaks
      this reading only where it generates a box: section and article inside
      an element with the doc class do not (baseline.css, pinned by
      tools/check-baseline-pin.py, gives ".doc section, .doc article
      { display: contents; }"), and a table-part tag (caption, td, th, tr,
      tbody, thead, tfoot) does not outside an open table, because the HTML
      parser drops such a tag and renders its text in place. details is read
      as open: its content is one click away from the reader. Counts in this
      reading bind like reading (a)'s, so a true value replayed behind hidden
      decoys fails too.
Every other deployed text file is 1 surface, read raw and through reader_text.

Allow rules (everything else of these shapes is refused):
  1. A run of 64 or more hex digits must be a recorded value: the checksum of
     site-src/release.json or the recomputed SHA-256 of a committed file under
     site/downloads/. On each generated page, in readings (a), (c), (d) and
     over the surfaces of (b) together, the found runs must equal, as a
     multiset, the values the generator's own tokens in that page's site-src
     source emit ({{release.sum_block}}, {{release.checksum}}, {{sum.full}},
     {{sum.11k}}, {{sum.8k}}), so a replayed true value in any other place,
     channel or count fails. In site/downloads/*.sha256 and
     site/downloads/SHA256SUMS every line must name a committed download and
     carry exactly its recomputed digest. Every other file must hold no such
     run at all.
  2. The published-checksum sentence (CHECKSUM_PUBLISHED_PHRASE of
     tools/build-site.py), read whitespace-collapsed through reader_text: on
     each generated page, in each reading, its count must equal the count the
     page's source tokens emit ({{release.sum_block}} in the release state,
     {{release.sum_phrase}}); every other file must not hold it. The id
     published-checksum, which {{release.sum_block}} emits in the release
     state, is held to the same per-page token count, so the id cannot be
     planted on another page or in the placeholder state.
  3. A zip-shaped name must be a name the release records. A name is read as
     the maximal run of characters ending in .zip that contains none of the
     separator characters (whitespace, the quotes, backquote, angle brackets,
     square brackets, slash, backslash, comma, equals, semicolon, colon,
     question mark, hash, ampersand and vertical bar), so a wrapped or
     punctuation-bounded spelling such as unofficial~name.zip or name(1).zip
     is read whole and refused; a name split by one of those separators reads
     as separate tokens, a stated residual. Allowed: on the pages and in the
     instruction downloads, the recorded skill and plugin zip names; in
     site/_headers, site/_redirects, site/downloads/SHA256SUMS and the
     .sha256 sidecars, additionally any committed file name under
     site/downloads/, because the hosted-pair layout legitimately names every
     hosted artefact there (the keep-two rule hosts the previous release pair
     beside the latest) and build-site.py --check holds that set to the
     reviewed static_files list of site-src/site.json; in site/_redirects and
     site/README.md, additionally the 2 stable aliases
     cleanlanguage-skill-latest.zip and cleanlanguage-plugin-latest.zip,
     which the paired-downloads design keeps as permanent addresses.
     site/_redirects may also name old zip addresses as redirect sources (a
     renamed zip keeps a 302 from its old name), which this rule reads like
     any other zip-shaped name there: it must be a committed name or an
     alias, so a retired or renamed source line is removed or renamed in the
     same change that retires the file.
  4. A version-shaped string must be the recorded version. A version-shaped
     string is read as a maximal run of digits and dots that, with leading
     and trailing dots stripped, is X.Y.Z or longer (X.Y.Z.W and 01.0.19 are
     read whole, not as their embedded or truncated X.Y.Z), so a forged
     longer or zero-padded spelling cannot pass as a prefix of the recorded
     version. Stated allowances:
       * the baseline version of .baseline/pin.toml, only as the whole value
         of an asset-loading href or src attribute of the exact pinned form
         /assets/baseline/<name>?v=<pin> (the form the template pins); a
         ?v= version that differs from the pin is refused, and the pinned
         form written anywhere else trips the version rule;
       * 1.0.12 on site/for-ai/index.html and in the instruction downloads:
         the style-guide example sentence, which the {{instructions}} token
         emits byte for byte from the committed instructions file, so it is a
         generator emission, not hand-authored page text;
       * in site/_headers, site/_redirects, site/downloads/SHA256SUMS and the
         .sha256 sidecars: any version-shaped string inside the name of a
         committed file under site/downloads/, because the keep-two layout
         hosts the previous release pair there and those files name it;
       * in site/README.md only: 1.0.18, 1.0.19, 1.6.0, 1.11.0, 3.13.3 and
         3.14.4, the maintainer decision record's own history (the prior
         releases whose hosted-pair policy it documents, the template and
         baseline versions it documents, and the Python releases it names);
         this enumeration is reviewed by editing this file.
  5. Every address is held to an allow list, and never by a decoded or a
     prefix comparison. An address passes only when, after the one defined
     normalization (the scheme and host lowered; nothing else is decoded or
     altered), it equals an entry of site-src/external-urls.txt or a
     generated release-artefact address (built from site-src/release.json,
     never listed by hand) exactly, or its parsed authority (urlsplit, so
     userinfo and port tricks cannot pass as the host) is exactly the site's
     own host over https, in which case its path is read as a site path. An
     address carrying any percent-encoding is refused outright: no deployed
     address is percent-encoded, and percent-decoding before an allow-list
     comparison authenticates the wrong host. A scheme-relative address, a
     non-http(s) scheme, and a link value holding a control character or a
     backslash (which URL parsing folds into a plain address) are refused.
     The rule runs over the link attributes (href, src, action, formaction,
     poster, cite, data, ping), each srcset candidate, and every URL-shaped
     token in any reading of any scanned file, the reader_text readings
     included, so an uppercase, fullwidth, invisible-split or tag-split
     spelling is read in normalized form (and compared case-folded there;
     the raw and decoded readings compare exactly). A meta http-equiv
     refresh and a base element are refused on every page: one redirects the
     reader and the other rebases every relative address. The rule binds
     both ways: an entry of site-src/external-urls.txt that no deployed file
     uses is refused too, so the committed enumeration cannot silently grow
     stale. An internal link, after dot-segment resolution against the
     page's own path, that lands under /downloads/ must name a committed
     file there; own-origin absolute addresses are held to the same reading.
     A link whose shown label names a recorded artefact (a committed
     download name, a recorded zip name or a stable alias) must target that
     artefact: the last path segment of its href must be that name or its
     paired alias, so an artefact-named lure cannot point elsewhere.
  6. The committed artefacts cross-check: in the release state the committed
     skill zip must exist and hash to the recorded checksum. Every .sha256
     sidecar and SHA256SUMS line must equal the recomputed digest of the
     committed file it names; a .sha256 sidecar holds exactly 1 line and
     names the file it stands beside; site/downloads/SHA256SUMS names no
     file twice and, in the release state, names the recorded skill zip (an
     empty or silent checksum file is refused, failing closed).

Anchoring. The gate loads reader_text, CONFUSABLES, FLOW_BREAKS, class_names
and is_hiding_element from tools/check-install-page.py and the sentence, the
token syntax, the baseline pin reader and the release URL builder from
tools/build-site.py, so the allow rules and the generator cannot drift apart
silently; a change to either file is a reviewed change that
tools/test-site-surfaces.py pins. The sighted reading's display rules
(display: contents on .doc section and article; the hiding classes) mirror
site/assets/baseline/baseline.css, which tools/check-baseline-pin.py holds
byte for byte, so a stylesheet change that moves these rules is a reviewed
change of the pin and of this gate together.

Residuals, stated plainly (this list is a floor, not a completeness claim):
  * Recognizing a run as hex, a name as a zip or a string as a version is
    itself a reading; a value written with a look-alike character that
    reader_text's CONFUSABLES map does not hold is not recognized, as that
    map's own comment states. A zip name or version split by a separator
    character (the lists in rules 3 and 4) reads as separate tokens; the
    separators are ones a reader sees as punctuation, but they are shown.
  * The sighted reading's hiding model is the enumerated one of
    is_hiding_element: the hiding attributes, the HIDING_ELEMENTS and the
    bare hiding class names it reads. A class that hides an element only
    through a descendant selector of the pinned stylesheet (.figure .stack
    and .scheme .sun, among others of site/assets/baseline/baseline.css) is
    not read as hiding, so a decoy inside such an element splits a run in
    reading (d) that a browser shows whole. The build rules close this on
    the deployed pages: these class names are outside SOURCE_CLASSES, so
    tools/build-site.py refuses a page source that carries one, and its
    --check holds every built page byte for byte to its source render, so a
    page bearing such a decoy cannot ship without failing those gates;
    readings (a), (b) and (c) still scan the decoy and the parts it splits
    as text.
  * Non-text channels: a value drawn in an image, in SVG path data or by CSS
    (a style attribute or url() value included) is invisible to every text
    reading here. The scanned pages carry only pinned tags and attributes,
    and the static file set is enumerated, but a reviewed binary swap stays
    possible.
  * An attribute outside the link attributes and srcset that some consumer
    reads as an address (a data-* attribute, say) is scanned only as text:
    a scheme-relative or bare-path address there is not held.
  * Internal links are resolved for existence only under /downloads/; every
    other internal path is held by tools/build-site.py --check and
    tools/check-links.py, not here.
  * Pure prose deception that names no protected shape and no address is not
    decidable by a static scan.
  * A wholly forged release record (site-src/release.json and SKILL.md edited
    together, the site regenerated) passes every static gate by construction;
    tools/check-release-checksum-live.py, unchanged, compares the committed
    verify page with the published release and stays the trust root for it.
  * Weakening of this gate itself is held by the behavioural cases and the
    byte pin of tools/test-site-surfaces.py.

Usage: python3 -I tools/check-site-surfaces.py [--root PATH]

Exit codes:
  0  every deployed text surface holds only recorded values
  1  a surface holds a run, sentence copy, name, version or address outside
     the allow rules, or an allow-file entry is unused
  3  an input cannot be read (a missing or malformed record, allow file, pin
     or page, a file that is not UTF-8, or a tool this gate loads)
"""

from __future__ import annotations

import hashlib
import html
import importlib.util
import json
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

TOOLS = Path(__file__).resolve().parent
REPO_ROOT = TOOLS.parent


class Unreadable(Exception):
    """An input this gate cannot read; main() exits 3 with the message."""


def load_tool(name: str):
    """Load a sibling tool as a module, so the shared readings and the
    generator's own values anchor the allow rules; a missing or failing tool
    is an input that cannot be read."""
    path = TOOLS / name
    if not path.is_file():
        raise Unreadable(f"tools/{name} is missing; this gate loads its readings from it")
    spec = importlib.util.spec_from_file_location(name.replace("-", "_").removesuffix(".py"), path)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as error:  # noqa: BLE001 - a tool that cannot load is unreadable, whatever raised
        raise Unreadable(f"tools/{name} could not be loaded: {type(error).__name__}: {error}") from error
    return module


INSTALL_GATE = load_tool("check-install-page.py")
GENERATOR = load_tool("build-site.py")

reader_text = INSTALL_GATE.reader_text
FLOW_BREAKS = INSTALL_GATE.FLOW_BREAKS
PHRASE = GENERATOR.CHECKSUM_PUBLISHED_PHRASE
TOKEN = GENERATOR.TOKEN
SITE_ORIGIN = "https://cleanlanguage.ai"
SITE_HOST = "cleanlanguage.ai"
PLACEHOLDER_CHECKSUM = "0" * 64

# The contiguous literal forms (reading (c)) and the normalized forms the
# other readings are scanned with. reader_text folds the case, so the
# normalized patterns are lower case; the raw pattern reads both cases, so an
# upper-case literal in a comment or any other channel is recognized too.
RAW_HEX = re.compile(r"[0-9a-fA-F]{64,}")
NORM_HEX = re.compile(r"[0-9a-f]{64,}")
# Allow rule 3's name reading: the maximal run ending in .zip that holds none
# of the separator characters, so a wrapped spelling is read whole.
ZIP_NAME = re.compile(r"[^\s\"'`<>\[\]/\\,=;:?#&|]*\.zip")
# Allow rule 4's version reading: a maximal digits-and-dots run; a token of 3
# or more dotted numeric fields (leading and trailing dots stripped) is a
# version-shaped string, read whole.
DOTTED_RUN = re.compile(r"[0-9.]+")
VERSION_TOKEN = re.compile(r"[0-9]+(?:\.[0-9]+){2,}")
# Addresses are detected case-insensitively (a reader reads HTTPS:// as a
# link); matching stays exact per rule 5. Parentheses, brackets and braces are
# URL characters, so the match runs to whitespace, a quote or an angle
# bracket, and common trailing prose punctuation is stripped from the match.
URL_SHAPE = re.compile(r"https?://[^\s\"'<>]+", re.IGNORECASE)
SCHEME_HOST = re.compile(r"(?i)^(https?)(://)([^/?#]*)([\s\S]*)$")
# The exact pinned form in which a page loads a baseline asset; the only place
# the baseline version may appear on a page (allow rule 4), as the whole value
# of an asset-loading href or src attribute.
PINNED_VALUE = re.compile(r"/assets/baseline/[a-z0-9.\-]+\.(?:css|js)\?v=([0-9]+(?:\.[0-9]+){2})")
# The attributes whose whole value can route a reader somewhere (allow rule 5).
LINK_ATTRS = frozenset({"href", "src", "action", "formaction", "poster", "cite", "data", "ping"})
# The table-part tags whose sighted flow break exists only inside an open
# table; outside one the HTML parser drops the tag and the text joins.
TABLE_PARTS = frozenset({"caption", "td", "th", "tr", "tbody", "thead", "tfoot"})
# Suffixes of the deployed binary artefacts, which no text reading can scan.
BINARY_SUFFIXES = frozenset({".zip", ".png", ".ico"})
# The deployed files the hosted-pair layout legitimately names artefacts in
# (allow rules 3 and 4), and the 2 permanent alias names site/_redirects
# serves and site/README.md documents.
HOSTED_LAYOUT_FILES = frozenset({"_headers", "_redirects", "downloads/SHA256SUMS"})
ALIAS_NAMES = frozenset({"cleanlanguage-skill-latest.zip", "cleanlanguage-plugin-latest.zip"})
ALIAS_FILES = frozenset({"_redirects", "README.md"})
# Allow rule 4's stated version allowances, by deployed file.
EXAMPLE_VERSION = "1.0.12"
# 1.0.19 is the version from which the hosted layout is a complete pair, a
# policy boundary the record keeps naming after later releases ship.
README_VERSIONS = frozenset({"1.0.18", "1.0.19", "1.6.0", "1.11.0", "3.13.3", "3.14.4"})
# A line of a .sha256 sidecar or of SHA256SUMS: the digest, 2 spaces, the name.
SUMS_LINE = re.compile(r"([0-9a-f]{64})  (\S+)")
# The generated-page source tokens that emit a hex value or the sentence, read
# from each page's site-src source to compute the expected emission counts.
HEX_TOKENS = ("release.checksum", "sum.full", "sum.11k", "sum.8k")


def collapsed(text: str) -> str:
    return " ".join(text.split())


NORM_PHRASE = collapsed(reader_text(PHRASE))


def version_tokens(text: str) -> list[str]:
    """Allow rule 4's reading of one text: each maximal digits-and-dots run
    whose dot-stripped form is X.Y.Z or longer, read whole."""
    tokens = []
    for run in DOTTED_RUN.findall(text):
        token = run.strip(".")
        if VERSION_TOKEN.fullmatch(token):
            tokens.append(token)
    return tokens


def normalized_url(url: str) -> str:
    """The one defined normalization of allow rule 5: the scheme and the host
    lowered; nothing else is decoded or altered."""
    match = SCHEME_HOST.match(url)
    if match is None:
        return url
    scheme, sep, host, rest = match.groups()
    return scheme.lower() + sep + host.lower() + rest


def resolve_site_path(rel: str, value: str) -> str:
    """A link value read as a site path: the query and fragment dropped, a
    relative path resolved against the page's own path, and dot segments
    removed, so ../downloads/x and /a/../downloads/x read as /downloads/x."""
    path = value.partition("#")[0].partition("?")[0]
    if not path.startswith("/"):
        path = "/" + rel.rsplit("/", 1)[0] + "/" + path if "/" in rel else "/" + path
    stack: list[str] = []
    for segment in path.split("/"):
        if segment in ("", "."):
            continue
        if segment == "..":
            if stack:
                stack.pop()
            continue
        stack.append(segment)
    return "/" + "/".join(stack)


def read_text_file(path: Path, shown: str) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise Unreadable(f"{shown} is missing") from None
    except UnicodeDecodeError as error:
        raise Unreadable(f"{shown} is not UTF-8: {error}") from None
    except OSError as error:
        raise Unreadable(f"{shown} could not be read ({type(error).__name__})") from None


def release_record(root: Path) -> tuple[str, str]:
    """The version and checksum of site-src/release.json, held to the exact
    shape tools/build-site.py's load_release() reads (the SKILL.md version tie
    is that tool's own rule and is not repeated here)."""
    shown = "site-src/release.json"
    try:
        record = json.loads(read_text_file(root / "site-src" / "release.json", shown))
    except ValueError as error:
        raise Unreadable(f"{shown} is not valid JSON: {error}") from None
    version, tag, checksum = record.get("version"), record.get("tag"), record.get("checksum")
    if not isinstance(version, str) or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise Unreadable(f"{shown} version {version!r} is not X.Y.Z")
    if tag != f"v{version}":
        raise Unreadable(f"{shown} tag {tag!r} is not v{version}")
    if not isinstance(checksum, str) or not re.fullmatch(r"[0-9a-f]{64}", checksum):
        raise Unreadable(f"{shown} checksum is not a 64 character lower-case SHA-256")
    if GENERATOR.near_placeholder(checksum):
        raise Unreadable(f"{shown} checksum is near the zero placeholder; run tools/set-release-links.py")
    return version, checksum


def site_pages(root: Path) -> list[dict]:
    """The generated pages of site-src/site.json: each page's source name and
    its output file under site/."""
    shown = "site-src/site.json"
    try:
        config = json.loads(read_text_file(root / "site-src" / "site.json", shown))
    except ValueError as error:
        raise Unreadable(f"{shown} is not valid JSON: {error}") from None
    pages = config.get("pages")
    if not isinstance(pages, list) or not pages:
        raise Unreadable(f"{shown} lists no pages")
    out = []
    for page in pages:
        source, path = page.get("source"), page.get("path")
        if not isinstance(source, str) or not isinstance(path, str):
            raise Unreadable(f"{shown} page {page.get('id')!r} has no source or path")
        name = path + "index.html" if not path.endswith(".html") else path
        out.append({"source": source, "output": name})
    return out


def download_digests(root: Path) -> dict[str, str]:
    """The recomputed SHA-256 of each committed regular file under
    site/downloads/, by file name."""
    downloads = root / "site" / "downloads"
    digests: dict[str, str] = {}
    if not downloads.is_dir():
        return digests
    for entry in sorted(downloads.iterdir()):
        if entry.is_file() and not entry.is_symlink():
            digests[entry.name] = hashlib.sha256(entry.read_bytes()).hexdigest()
    return digests


def expected_emissions(root: Path, pages: list[dict], version: str, checksum: str,
                       digests: dict[str, str]) -> dict[str, tuple[Counter, int, int]]:
    """Per generated page, the hex values, the sentence count and the
    published-checksum id count the page's own source tokens make the
    generator emit: the multiset every reading of the built page must equal
    (allow rules 1 and 2). Dropping a token from this accounting makes the
    committed site fail, so the count binds both ways."""
    release_state = checksum != PLACEHOLDER_CHECKSUM
    token_hex = {
        "release.checksum": checksum if release_state else None,
        "sum.full": digests.get("cleanlanguage-instructions.md"),
        "sum.11k": digests.get("cleanlanguage-instructions-11k.md"),
        "sum.8k": digests.get("cleanlanguage-instructions-8k.md"),
    }
    expected: dict[str, tuple[Counter, int, int]] = {}
    for page in pages:
        source = read_text_file(root / "site-src" / "pages" / page["source"],
                                f"site-src/pages/{page['source']}")
        hexes: Counter = Counter()
        sentences = 0
        blocks = 0
        for match in TOKEN.finditer(source):
            name = match.group(1)
            if name == "release.sum_block" and release_state:
                hexes[checksum] += 1
                sentences += 1
                blocks += 1
            elif name == "release.sum_phrase":
                sentences += 1
            elif name in HEX_TOKENS:
                value = token_hex[name]
                if value is None:
                    raise Unreadable(f"site-src/pages/{page['source']} uses {{{{{name}}}}} but its committed "
                                     "download file is missing, so the emission cannot be recomputed")
                hexes[value] += 1
        expected[page["output"]] = (hexes, sentences, blocks)
    return expected


def generated_urls(version: str) -> frozenset[str]:
    """The release-artefact addresses the generator builds from the record
    (release_tokens of tools/build-site.py); never listed by hand."""
    tokens = GENERATOR.release_tokens(version, f"v{version}", PLACEHOLDER_CHECKSUM)
    return frozenset(value for name, value in tokens.items()
                     if isinstance(value, str) and value.startswith("https://"))


class SurfaceParser(HTMLParser):
    """Collects the joined renderable reading (flow), the sighted reading
    (visible), every decoded surface of a page and each link's shown label.
    In flow, every details is read as open and hidden text is included, so a
    fold or a hiding attribute cannot move content out of the readings; in
    visible, hidden and template content contributes nothing (a browser
    renders nothing for it) and a flow break happens only where the rendered
    boxes break, so a hidden decoy cannot split a shown run and a boxless tag
    cannot either. A block element that is_hiding_element of
    tools/check-install-page.py reads as hidden (by itself or through an
    ancestor) does not break either reading, because a browser renders
    nothing for it and joins the text around it."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.flow: list[str] = []
        self.visible: list[str] = []
        # (kind, where, text): kind is text, comment, attribute, script,
        # style, or declaration.
        self.surfaces: list[tuple[str, str, str]] = []
        # Each closed link's (href, shown label text).
        self.anchors: list[tuple[str, str]] = []
        self.open_anchors: list[dict] = []
        self.base_tags = 0
        self.raw_element: str | None = None
        # The open elements: (tag, hiding, sighted-hiding, inside-doc).
        self.stack: list[tuple[str, bool, bool, bool]] = []

    def hiding(self) -> bool:
        return bool(self.stack) and self.stack[-1][1]

    def sighted_hiding(self) -> bool:
        return bool(self.stack) and self.stack[-1][2]

    def in_doc(self) -> bool:
        return bool(self.stack) and self.stack[-1][3]

    def in_table(self) -> bool:
        return any(tag == "table" for tag, _, _, _ in self.stack)

    def sighted_break(self, tag: str) -> bool:
        """Whether this tag generates a box boundary in the sighted reading:
        a FLOW_BREAKS tag, except section and article inside .doc (display:
        contents in the pinned stylesheet) and a table part outside an open
        table (the parser drops it). template needs no clause here: its
        sighted flag already suppresses its break and its content."""
        if tag not in FLOW_BREAKS:
            return False
        if tag in ("section", "article") and self.in_doc():
            return False
        if tag in TABLE_PARTS and not self.in_table():
            return False
        return True

    def handle_starttag(self, tag: str, attrs) -> None:
        values = {name: (value or "") for name, value in attrs}
        hiding = self.hiding() or INSTALL_GATE.is_hiding_element(tag, values)
        sighted = self.sighted_hiding() or hiding or tag == "template"
        doc = self.in_doc() or "doc" in INSTALL_GATE.class_names(values)
        if tag in FLOW_BREAKS and not hiding:
            self.flow.append("\n")
        if not sighted and self.sighted_break(tag):
            self.visible.append("\n")
        if tag == "base":
            self.base_tags += 1
        if tag == "a":
            self.open_anchors.append({"href": values.get("href", ""), "text": []})
        if tag not in INSTALL_GATE.VOID:
            self.stack.append((tag, hiding, sighted, doc))
        if tag in ("script", "style"):
            self.raw_element = tag
        for name, value in attrs:
            if value:
                self.surfaces.append(("attribute", f"{tag}@{name}", value))

    def handle_endtag(self, tag: str) -> None:
        if tag in FLOW_BREAKS and not self.hiding():
            self.flow.append("\n")
        if not self.sighted_hiding() and self.sighted_break(tag):
            self.visible.append("\n")
        if tag == "a" and self.open_anchors:
            anchor = self.open_anchors.pop()
            self.anchors.append((anchor["href"], "".join(anchor["text"])))
        if any(open_tag == tag for open_tag, _, _, _ in self.stack):
            while self.stack and self.stack.pop()[0] != tag:
                pass
        if tag == self.raw_element:
            self.raw_element = None

    def handle_data(self, data: str) -> None:
        if self.raw_element is not None:
            self.surfaces.append((self.raw_element, f"{self.raw_element} content", data))
            return
        self.flow.append(data)
        if not self.sighted_hiding():
            self.visible.append(data)
            if self.open_anchors:
                self.open_anchors[-1]["text"].append(data)
        self.surfaces.append(("text", "a text run", data))

    def finish(self) -> None:
        """Record a link left open at the end of the page, so omitting </a>
        cannot move a label out of the label rule."""
        while self.open_anchors:
            anchor = self.open_anchors.pop()
            self.anchors.append((anchor["href"], "".join(anchor["text"])))

    def handle_comment(self, data: str) -> None:
        self.surfaces.append(("comment", "a comment", data))

    def handle_decl(self, decl: str) -> None:
        self.surfaces.append(("declaration", "a declaration", decl))

    def unknown_decl(self, data: str) -> None:
        self.surfaces.append(("declaration", "a declaration", data))

    def handle_pi(self, data: str) -> None:
        self.surfaces.append(("declaration", "a processing instruction", data))


def decoded_surface(kind: str, text: str) -> str:
    """The surface's decoded text: the parser already decodes text runs and
    attribute values; a comment, declaration or raw script or style run is
    decoded here too, which can only widen what the readings see."""
    if kind in ("comment", "declaration", "script", "style"):
        return html.unescape(text)
    return text


class FileFacts:
    """Shared allowance context for one run."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.version, self.checksum = release_record(root)
        self.pages = site_pages(root)
        self.digests = download_digests(root)
        self.expected = expected_emissions(root, self.pages, self.version, self.checksum, self.digests)
        self.skill_zip = f"cleanlanguage-{self.version}.zip"
        self.plugin_zip = f"cleanlanguage-plugin-{self.version}.zip"
        try:
            self.static_urls = GENERATOR.load_external_urls(root)
        except GENERATOR.Unreadable as error:
            raise Unreadable(str(error)) from None
        self.release_urls = generated_urls(self.version)
        # Case-folded lookup for the reader_text readings, whose text is
        # already folded; a folded hit marks the exact entry as used.
        self.static_urls_folded = {entry.casefold(): entry for entry in sorted(self.static_urls)}
        self.release_urls_folded = frozenset(entry.casefold() for entry in self.release_urls)
        baseline_version, _ = GENERATOR.load_pin(root)
        self.baseline_version = baseline_version
        self.allowed_hex = frozenset(self.digests.values()) | (
            frozenset() if self.checksum == PLACEHOLDER_CHECKSUM else frozenset({self.checksum}))
        self.used_urls: set[str] = set()

    def allowed_zips(self, rel: str) -> frozenset[str]:
        names = {self.skill_zip, self.plugin_zip}
        if rel in HOSTED_LAYOUT_FILES or (rel.startswith("downloads/") and rel.endswith(".sha256")):
            names |= {name for name in self.digests if name.endswith(".zip")}
        if rel in ALIAS_FILES:
            names |= ALIAS_NAMES
        return frozenset(name.casefold() for name in names)

    def allowed_versions(self, rel: str) -> frozenset[str]:
        allowed = {self.version}
        if rel in HOSTED_LAYOUT_FILES or (rel.startswith("downloads/") and rel.endswith(".sha256")):
            # The keep-two allowance: these files name every committed
            # artefact, so each version inside a committed name is theirs.
            for name in self.digests:
                allowed.update(version_tokens(name))
        if rel == "for-ai/index.html" or (rel.startswith("downloads/") and rel.endswith(".md")):
            allowed.add(EXAMPLE_VERSION)
        if rel == "README.md":
            allowed |= README_VERSIONS
        return frozenset(allowed)

    def site_path_problem(self, rel: str, path: str, where: str) -> str | None:
        """A site path under /downloads/ must name a committed file there."""
        if path.startswith("/downloads/"):
            name_part = path[len("/downloads/"):]
            if name_part and name_part not in self.digests:
                return (f"{rel}: {where} links /downloads/{name_part}, which is not a committed "
                        "file under site/downloads/; a download link names an enumerated artefact")
        return None

    def url_problem(self, rel: str, url: str, where: str, folded: bool = False) -> str | None:
        """Allow rule 5 for one address: exact equality with an allow-file
        entry or a generated release address after the one defined
        normalization, or the site's own parsed authority; never a decoded or
        a prefix comparison. ``folded`` compares case-folded, for the
        reader_text readings, whose text is already folded."""
        if "%" in url:
            return (f"{rel}: {where} holds the address {url!r}, which carries percent-encoding; an address "
                    "is written plainly or not at all, because percent-encoding can spell a different host "
                    "or path than the reader sees")
        candidate = normalized_url(url)
        if folded:
            entry = self.static_urls_folded.get(candidate)
            if entry is not None:
                self.used_urls.add(entry)
                return None
            if candidate in self.release_urls_folded:
                return None
        else:
            if candidate in self.static_urls:
                self.used_urls.add(candidate)
                return None
            if candidate in self.release_urls:
                return None
        try:
            parts = urlsplit(candidate)
        except ValueError:
            parts = None
        if parts is not None and parts.scheme == "https" and parts.netloc == SITE_HOST:
            return self.site_path_problem(rel, parts.path, where)
        return (f"{rel}: {where} holds the external address {url!r}, which is neither the site's own origin, "
                "a generated release-artefact address, nor an entry of site-src/external-urls.txt; every "
                "outbound address is enumerated there, so adding one is a reviewed edit of that file")


def scan_urls(facts: FileFacts, rel: str, text: str, where: str, problems: list[str],
              folded: bool = False) -> None:
    for match in URL_SHAPE.finditer(text):
        url = match.group(0).rstrip(".,;:!)]}")
        problem = facts.url_problem(rel, url, where, folded=folded)
        if problem:
            problems.append(problem)


def link_value_problems(facts: FileFacts, rel: str, where: str, value: str) -> list[str]:
    """Allow rule 5 for one link attribute value or srcset candidate."""
    problems: list[str] = []
    value = value.strip()
    if not value:
        return problems
    if any(ord(ch) < 0x20 or ch == "\x7f" for ch in value) or "\\" in value:
        problems.append(f"{rel}: {where} holds the address or path {value!r} with a control character or a "
                        "backslash, which URL parsing can fold into a plain address; it is refused")
        return problems
    if value.startswith("//"):
        problems.append(f"{rel}: {where} holds the scheme-relative address {value!r}, which is "
                        "refused; an address is written with its scheme or as a site path")
        return problems
    low = value.lower()
    if low.startswith(("https://", "http://")):
        problem = facts.url_problem(rel, value, where)
        if problem:
            problems.append(problem)
        return problems
    if re.match(r"[a-zA-Z][a-zA-Z0-9+.\-]*:", value):
        problems.append(f"{rel}: {where} holds the address {value!r} with the scheme "
                        f"{value.partition(':')[0]!r}; only http and https addresses and site "
                        "paths are written on a page")
        return problems
    if value.startswith("#"):
        return problems
    if "%" in value:
        problems.append(f"{rel}: {where} holds the path {value!r}, which carries percent-encoding; a site "
                        "path is written plainly or not at all")
        return problems
    resolved = resolve_site_path(rel, value)
    problem = facts.site_path_problem(rel, resolved, where)
    if problem:
        problems.append(problem)
    return problems


def label_problems(facts: FileFacts, rel: str, anchors: list[tuple[str, str]]) -> list[str]:
    """Allow rule 5's label tie: a link whose shown label names a recorded
    artefact must target that artefact (its name or its paired alias as the
    href's last path segment)."""
    problems: list[str] = []
    paired = {facts.skill_zip.casefold(): "cleanlanguage-skill-latest.zip",
              facts.plugin_zip.casefold(): "cleanlanguage-plugin-latest.zip",
              "cleanlanguage-skill-latest.zip": facts.skill_zip.casefold(),
              "cleanlanguage-plugin-latest.zip": facts.plugin_zip.casefold()}
    names = set(facts.digests) | {facts.skill_zip, facts.plugin_zip} | set(ALIAS_NAMES)
    ordered = sorted(names, key=len, reverse=True)
    for href, label in anchors:
        text = reader_text(label)
        segment = href.partition("#")[0].partition("?")[0].rpartition("/")[2].casefold()
        for name in ordered:
            folded = name.casefold()
            if folded not in text:
                continue
            text = text.replace(folded, " ")
            if segment != folded and paired.get(folded) != segment:
                problems.append(f"{rel}: a link labelled with the artefact name {name} targets {href!r}, "
                                "which does not serve that artefact; a label that names a recorded "
                                "artefact is the link's own target's name")
    return problems


def scan_normalized(facts: FileFacts, rel: str, norm: str, where: str, problems: list[str],
                    version_text: str | None = None) -> tuple[list[str], int]:
    """The zip-name and version rules on one normalized reading, and the found
    hex runs and sentence count for the caller's count match. ``version_text``
    scans a different text for the version rule (a reading with the pinned
    asset form erased)."""
    found_hex = NORM_HEX.findall(norm)
    sentences = collapsed(norm).count(NORM_PHRASE)
    allowed_zips = facts.allowed_zips(rel)
    for name in dict.fromkeys(ZIP_NAME.findall(norm)):
        if not any(char.isalnum() for char in name[:-len(".zip")]):
            # A stem with no letter or digit (the bare ".zip" of prose like "a
            # .zip.sha256 sidecar", or the rest of a template pattern such as
            # cleanlanguage-<version>.zip) names no file; the name rules read
            # names, and a link to any real file stays held by rule 5.
            continue
        if name not in allowed_zips:
            problems.append(f"{rel}: {where} names the zip-shaped file {name!r}, which the release does not "
                            "record; only the recorded artefact names and the stated aliases are written anywhere")
    allowed_versions = facts.allowed_versions(rel)
    for named in dict.fromkeys(version_tokens(version_text if version_text is not None else norm)):
        if named not in allowed_versions:
            problems.append(f"{rel}: {where} holds the version-shaped string {named}, but site-src/release.json "
                            f"records {facts.version}; no other version is written outside the stated allowances")
    return found_hex, sentences


def erase_pinned_assets(facts: FileFacts, text: str) -> str:
    """The text with each exact pinned baseline asset attribute removed, so
    the pin version in a committed asset-loading href or src does not trip the
    version rule; the pinned path in any other place, and a form whose version
    differs from the pin, are kept and are refused by the rule."""
    pinned = re.compile(r'(?:href|src)="/assets/baseline/[a-z0-9.\-]+\.(?:css|js)\?v='
                        + re.escape(facts.baseline_version) + '"')
    return pinned.sub(" ", text)


def count_problems(rel: str, where: str, found_hex: list[str], sentences: int,
                   expected_hex: Counter, expected_sentences: int, facts: FileFacts) -> list[str]:
    problems = []
    found = Counter(found_hex)
    if found != expected_hex:
        extra = found - expected_hex
        missing = expected_hex - found
        for value, count in sorted(extra.items()):
            why = ("a recorded value replayed outside its generated place" if value in facts.allowed_hex
                   else "not a recorded value at all")
            problems.append(f"{rel}: {where} holds the 64 hex digit run {value} {count} time(s) beyond the "
                            f"generator's own emissions for this page ({why}); a checksum-shaped run appears "
                            "exactly where and as often as the page's source tokens emit it")
        for value, count in sorted(missing.items()):
            problems.append(f"{rel}: {where} is missing {count} emission(s) of the recorded value {value}; "
                            "the page's source tokens emit it, so the built page must carry it there")
    if sentences != expected_sentences:
        problems.append(f"{rel}: {where} holds the published-checksum sentence {sentences} time(s), but this "
                        f"page's source tokens emit it {expected_sentences} time(s); the sentence appears "
                        "exactly as often as the generator writes it")
    return problems


def page_problems(facts: FileFacts, rel: str, raw: str) -> list[str]:
    """The 4 readings of one generated page against the allow rules."""
    problems: list[str] = []
    expected_hex, expected_sentences, expected_blocks = facts.expected.get(rel, (Counter(), 0, 0))

    parser = SurfaceParser()
    parser.feed(raw)
    parser.close()
    parser.finish()

    if parser.base_tags:
        problems.append(f"{rel}: the page carries a base element, which rebases every relative address on "
                        "the page; no deployed page carries one")

    # Reading (c): the raw text, literal and through reader_text.
    raw_found = [match.casefold() for match in RAW_HEX.findall(raw)]
    raw_sentences = collapsed(raw.casefold()).count(collapsed(PHRASE.casefold()))
    problems += count_problems(rel, "the raw markup", raw_found, raw_sentences,
                               expected_hex, expected_sentences, facts)
    norm_raw = reader_text(raw)
    found, sentences = scan_normalized(facts, rel, norm_raw, "the raw markup (reader_text)", problems,
                                       version_text=reader_text(erase_pinned_assets(facts, raw)))
    problems += count_problems(rel, "the raw markup (reader_text)", found, sentences,
                               expected_hex, expected_sentences, facts)
    scan_urls(facts, rel, raw, "the raw markup", problems)
    scan_urls(facts, rel, norm_raw, "the raw markup (reader_text)", problems, folded=True)

    # Reading (a): the joined renderable reading, folds open, hidden included.
    flow = reader_text("".join(parser.flow))
    found, sentences = scan_normalized(facts, rel, flow, "the joined renderable reading", problems)
    problems += count_problems(rel, "the joined renderable reading", found, sentences,
                               expected_hex, expected_sentences, facts)
    scan_urls(facts, rel, flow, "the joined renderable reading", problems, folded=True)

    # Reading (d): the sighted reading, hidden and template text omitted,
    # joined only where the rendered boxes join.
    visible = reader_text("".join(parser.visible))
    found, sentences = scan_normalized(facts, rel, visible, "the sighted reading", problems)
    problems += count_problems(rel, "the sighted reading", found, sentences,
                               expected_hex, expected_sentences, facts)
    scan_urls(facts, rel, visible, "the sighted reading", problems, folded=True)

    # The label tie of allow rule 5.
    problems += label_problems(facts, rel, parser.anchors)

    # The published-checksum id of allow rule 2.
    id_count = sum(1 for kind, where, text in parser.surfaces
                   if kind == "attribute" and where.endswith("@id") and text.strip() == "published-checksum")
    if id_count != expected_blocks:
        problems.append(f"{rel}: the id published-checksum appears {id_count} time(s), but this page's source "
                        f"tokens emit it {expected_blocks} time(s) ({{{{release.sum_block}}}} in the release "
                        "state); the id appears only where the generator writes it")

    # Reading (b): every decoded surface separately; hex and sentence counts
    # are matched over all surfaces together, so a copy in a comment, an
    # attribute or script content fails the count even when each is allowed
    # by value.
    all_hex: list[str] = []
    all_sentences = 0
    for kind, where, text in parser.surfaces:
        decoded = decoded_surface(kind, text)
        version_text = None
        if kind == "attribute":
            tag, _, name = where.partition("@")
            if tag == "meta" and name == "http-equiv" and decoded.strip().casefold() == "refresh":
                problems.append(f"{rel}: {where} declares a meta refresh, which redirects the reader; no "
                                "deployed page carries one")
            if name in ("href", "src"):
                match = PINNED_VALUE.fullmatch(decoded.strip())
                if match:
                    if match.group(1) != facts.baseline_version:
                        problems.append(f"{rel}: {where} loads a baseline asset at version {match.group(1)}, but "
                                        f".baseline/pin.toml pins {facts.baseline_version}; the pinned form is the "
                                        "only place a baseline version appears")
                    else:
                        version_text = ""
            if name in LINK_ATTRS:
                problems += link_value_problems(facts, rel, where, decoded)
            elif name == "srcset":
                for candidate in decoded.split(","):
                    target = candidate.split()[0] if candidate.split() else ""
                    if target:
                        problems += link_value_problems(facts, rel, where, target)
        norm = reader_text(decoded)
        found, sentences = scan_normalized(facts, rel, norm, where, problems, version_text=version_text)
        all_hex += found
        all_sentences += sentences
        scan_urls(facts, rel, decoded, where, problems)
        scan_urls(facts, rel, norm, f"{where} (reader_text)", problems, folded=True)
    problems += count_problems(rel, "the decoded surfaces", all_hex, all_sentences,
                               expected_hex, expected_sentences, facts)
    return problems


def text_file_problems(facts: FileFacts, rel: str, raw: str) -> list[str]:
    """A non-page deployed text file is 1 surface: no hex run and no sentence
    copy at all (the .sha256 files and SHA256SUMS have their own line rule),
    and the zip, version and address rules with the file's stated allowances."""
    problems: list[str] = []
    is_sums = rel == "downloads/SHA256SUMS" or (rel.startswith("downloads/") and rel.endswith(".sha256"))
    if is_sums:
        problems += sums_file_problems(facts, rel, raw)
    else:
        for value in dict.fromkeys(match.casefold() for match in RAW_HEX.findall(raw)):
            problems.append(f"{rel}: holds the 64 hex digit run {value}; no checksum-shaped value is written "
                            "outside the generated pages and the checksum files")
        for value in dict.fromkeys(NORM_HEX.findall(reader_text(raw))):
            if value not in {match.casefold() for match in RAW_HEX.findall(raw)}:
                problems.append(f"{rel}: holds the 64 hex digit run {value} in a confusable or compatibility "
                                "spelling; no checksum-shaped value is written here")
        if NORM_PHRASE in collapsed(reader_text(raw)):
            problems.append(f"{rel}: holds the published-checksum sentence; it appears only where the "
                            "generator emits it on a page")
    for reading, where in ((reader_text(raw), "the file (reader_text)"),):
        found, sentences = scan_normalized(facts, rel, reading, where, problems)
        del found, sentences  # membership rules only; counts are ruled above
    scan_urls(facts, rel, raw, "the file", problems)
    scan_urls(facts, rel, reader_text(raw), "the file (reader_text)", problems, folded=True)
    return problems


def sums_file_problems(facts: FileFacts, rel: str, raw: str) -> list[str]:
    """Allow rule 6 for one checksum file: every line names a committed
    download and carries exactly its recomputed digest, a sidecar holds
    exactly 1 line naming the file beside it, SHA256SUMS names no file twice
    and, in the release state, names the recorded skill zip; an empty file is
    refused by those rules, failing closed."""
    problems: list[str] = []
    parsed_names: list[str] = []
    for number, line in enumerate(raw.splitlines(), start=1):
        if not line.strip():
            continue
        match = SUMS_LINE.fullmatch(line.strip())
        if match is None:
            problems.append(f"{rel}: line {number} is not '<sha256>  <file name>'; the checksum files hold "
                            "nothing else")
            continue
        digest, name = match.groups()
        parsed_names.append(name)
        recomputed = facts.digests.get(name)
        if recomputed is None:
            problems.append(f"{rel}: line {number} names {name}, which is not a committed file under "
                            "site/downloads/; a published digest names an enumerated artefact")
        elif digest != recomputed:
            problems.append(f"{rel}: line {number} says {name} hashes to {digest}, but the committed file "
                            f"hashes to {recomputed}; a published digest equals the recomputed one")
    if rel.endswith(".sha256"):
        named = rel.rpartition("/")[2].removesuffix(".sha256")
        if parsed_names != [named]:
            problems.append(f"{rel}: does not hold exactly 1 well-formed line naming {named}, the file it "
                            "stands beside")
    else:
        for name in sorted({name for name in parsed_names if parsed_names.count(name) > 1}):
            problems.append(f"{rel}: names {name} more than once; the checksum file holds 1 line per artefact")
        if facts.checksum != PLACEHOLDER_CHECKSUM and facts.skill_zip not in parsed_names:
            problems.append(f"{rel}: does not name {facts.skill_zip}, the recorded skill zip; in the release "
                            "state the checksum file names it, so an emptied or silenced file fails closed")
    return problems


def artefact_problems(facts: FileFacts) -> list[str]:
    """The committed-artefact cross-check: in the release state the committed
    skill zip exists and hashes to the recorded checksum."""
    problems = []
    if facts.checksum != PLACEHOLDER_CHECKSUM:
        recomputed = facts.digests.get(facts.skill_zip)
        if recomputed is None:
            problems.append(f"site/downloads/{facts.skill_zip} is missing, but site-src/release.json is in the "
                            "release state; the recorded skill zip is committed beside the record")
        elif recomputed != facts.checksum:
            problems.append(f"site/downloads/{facts.skill_zip} hashes to {recomputed}, but "
                            f"site-src/release.json records {facts.checksum}; the committed artefact and the "
                            "record cannot disagree")
    return problems


def deployed_text_files(root: Path) -> tuple[list[str], list[str]]:
    """Every deployed file to scan: (pages, other text files), as paths
    relative to site/. assets/baseline/** is excluded (byte-pinned by
    tools/check-baseline-pin.py) and the binary suffixes are excluded
    (stated residual); everything else is in scope, failing closed."""
    site = root / "site"
    if not site.is_dir():
        raise Unreadable("site/ is missing")
    pages: list[str] = []
    others: list[str] = []
    for path in sorted(site.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        rel = path.relative_to(site).as_posix()
        if rel.startswith("assets/baseline/"):
            continue
        if path.suffix in BINARY_SUFFIXES:
            continue
        if rel.endswith(".html"):
            pages.append(rel)
        else:
            others.append(rel)
    return pages, others


def main(argv: list[str]) -> int:
    root = REPO_ROOT
    args = list(argv)
    if args and args[0] == "--root":
        if len(args) != 2:
            print("usage: check-site-surfaces.py [--root PATH]", file=sys.stderr)
            return 2
        root = Path(args[1])
    elif args:
        print("usage: check-site-surfaces.py [--root PATH]", file=sys.stderr)
        return 2
    try:
        facts = FileFacts(root)
        pages, others = deployed_text_files(root)
        problems: list[str] = []
        problems += artefact_problems(facts)
        for rel in pages:
            raw = read_text_file(root / "site" / rel, f"site/{rel}")
            if rel in facts.expected:
                problems += page_problems(facts, rel, raw)
            else:
                problems.append(f"site/{rel} is not a page site-src/site.json generates; every deployed page "
                                "is a generated page, so an extra page file is refused")
        for rel in others:
            raw = read_text_file(root / "site" / rel, f"site/{rel}")
            problems += text_file_problems(facts, rel, raw)
        for entry in sorted(facts.static_urls - facts.used_urls):
            problems.append(f"site-src/external-urls.txt lists {entry}, which no deployed file uses; the "
                            "enumeration holds only the addresses the site carries, so a stale entry is "
                            "removed in the same change")
    except Unreadable as error:
        print(f"could not read an input: {error}", file=sys.stderr)
        return 3
    if problems:
        print("Site surface problems found:")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print(f"Every deployed text surface holds only generator-recorded release values ({len(pages)} pages, "
          f"{len(others)} other text files, {len(facts.static_urls)} allow-listed external addresses, each used).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
