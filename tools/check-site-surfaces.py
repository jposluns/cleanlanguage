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

Readings. Each HTML page is read 3 ways, so no channel of the file sits in an
unscanned gap:
  (a) the joined renderable reading: the page's text with character references
      decoded and comments dropped, joined across inline elements and broken
      only at the block-level tags of FLOW_BREAKS (loaded from
      tools/check-install-page.py), with every details read as open and hidden
      text included, so a value split by an inline tag inside a closed fold
      still reads as 1 run;
  (b) every decoded surface separately: each text run, each comment, each
      attribute value, script and style content and each declaration, entity
      decoded (comments, declarations, script and style content are decoded
      with html.unescape as well, which only widens detection) and normalized
      by reader_text of tools/check-install-page.py (NFKC, invisibles deleted,
      case folded, common homoglyphs read as the ASCII characters they
      resemble);
  (c) the raw text, scanned for contiguous literal forms and, through
      reader_text, for confusable or compatibility spellings.
Every other deployed text file is 1 surface, read raw and through reader_text.

Allow rules (everything else of these shapes is refused):
  1. A run of 64 or more hex digits must be a recorded value: the checksum of
     site-src/release.json or the recomputed SHA-256 of a committed file under
     site/downloads/. On each generated page, in each reading, the found runs
     must equal, as a multiset, the values the generator's own tokens in that
     page's site-src source emit ({{release.sum_block}}, {{release.checksum}},
     {{sum.full}}, {{sum.11k}}, {{sum.8k}}), so a replayed true value in any
     other place, channel or count fails. In site/downloads/*.sha256 and
     site/downloads/SHA256SUMS every line must name a committed download and
     carry exactly its recomputed digest. Every other file must hold no such
     run at all.
  2. The published-checksum sentence (CHECKSUM_PUBLISHED_PHRASE of
     tools/build-site.py), read whitespace-collapsed through reader_text: on
     each generated page, in each reading, its count must equal the count the
     page's source tokens emit ({{release.sum_block}} in the release state,
     {{release.sum_phrase}}); every other file must not hold it.
  3. A zip-shaped name must be a name the release records: on the pages and in
     the instruction downloads, the recorded skill and plugin zip names; in
     site/_headers, site/_redirects, site/downloads/SHA256SUMS and the
     .sha256 sidecars, additionally any committed file name under
     site/downloads/, because the hosted-pair layout legitimately names every
     hosted artefact there and build-site.py --check holds that set to the
     reviewed static_files list of site-src/site.json; in site/_redirects and
     site/README.md, additionally the 2 stable aliases
     cleanlanguage-skill-latest.zip and cleanlanguage-plugin-latest.zip,
     which the paired-downloads design keeps as permanent addresses.
  4. A version-shaped string (X.Y.Z) must be the recorded version, except
     these stated allowances:
       * the baseline version of .baseline/pin.toml, only inside an
         asset-loading href or src attribute of the exact pinned form
         /assets/baseline/<name>?v=<pin> (the form the template pins); a
         ?v= version that differs from the pin is refused;
       * 1.0.12 on site/for-ai/index.html and in the instruction downloads:
         the style-guide example sentence, which the {{instructions}} token
         emits byte for byte from the committed instructions file, so it is a
         generator emission, not hand-authored page text;
       * in site/README.md only: 1.0.18, 1.6.0, 1.11.0, 3.13.3 and 3.14.4,
         the maintainer decision record's own history (a prior release, the
         template and baseline versions it documents, and the Python
         releases it names); this enumeration is reviewed by editing this
         file.
  5. Every external address, in an attribute (href, src, action, formaction,
     poster, cite, data, ping) or written out in any surface of any scanned
     file, must be the site's own origin, a generated release-artefact
     address (built from site-src/release.json, never listed by hand), or an
     exact entry of site-src/external-urls.txt, percent-decoded before the
     comparison so an encoded spelling cannot slip past; a scheme-relative
     address and an undecodable one are refused. The rule binds both ways:
     an entry of site-src/external-urls.txt that no deployed file uses is
     refused too, so the committed enumeration cannot silently grow stale.
     An internal link under /downloads/ must name a committed file there.
  6. The committed artefacts cross-check: the committed skill zip must hash
     to the recorded checksum, and every .sha256 sidecar and SHA256SUMS line
     must equal the recomputed digest of the committed file it names.

Anchoring. The gate loads reader_text, CONFUSABLES and FLOW_BREAKS from
tools/check-install-page.py and the sentence, the token syntax, the baseline
pin reader and the release URL builder from tools/build-site.py, so the allow
rules and the generator cannot drift apart silently; a change to either file
is a reviewed change that tools/test-site-surfaces.py pins.

Residuals, stated plainly (this list is a floor, not a completeness claim):
  * Recognizing a run as hex, a name as a zip or a string as a version is
    itself a reading; a value written with a look-alike character that
    reader_text's CONFUSABLES map does not hold is not recognized, as that
    map's own comment states. Its impact is bounded: with every link held to
    the allow list, an unrecognizable forged value cannot route a reader to
    any file but the genuine artefacts.
  * Non-text channels: a value drawn in an image, in SVG path data or by CSS
    is invisible to every text reading here. The scanned pages carry only
    pinned tags and attributes, and the static file set is enumerated, but a
    reviewed binary swap stays possible.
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
from urllib.parse import unquote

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
PLACEHOLDER_CHECKSUM = "0" * 64

# The contiguous literal forms (reading (c)) and the normalized forms the
# other readings are scanned with. reader_text folds the case, so the
# normalized patterns are lower case; the raw pattern reads both cases, so an
# upper-case literal in a comment or any other channel is recognized too.
RAW_HEX = re.compile(r"[0-9a-fA-F]{64,}")
NORM_HEX = re.compile(r"[0-9a-f]{64,}")
ZIP_SHAPE = re.compile(r"[0-9a-z._\-]*\.zip")
VERSION_SHAPE = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)")
URL_SHAPE = re.compile(r"https?://[^\s\"'<>()\[\]{}]+")
# The exact pinned form in which a page loads a baseline asset; the only place
# the baseline version may appear on a page (allow rule 4).
PINNED_ASSET = re.compile(r"/assets/baseline/[a-z0-9.\-]+\.(?:css|js)\?v=(" + VERSION_SHAPE.pattern + r")")
# The attributes whose whole value can route a reader somewhere (allow rule 5).
LINK_ATTRS = frozenset({"href", "src", "action", "formaction", "poster", "cite", "data", "ping"})
# Suffixes of the deployed binary artefacts, which no text reading can scan.
BINARY_SUFFIXES = frozenset({".zip", ".png", ".ico"})
# The deployed files the hosted-pair layout legitimately names artefacts in
# (allow rule 3), and the 2 permanent alias names site/_redirects serves and
# site/README.md documents.
HOSTED_LAYOUT_FILES = frozenset({"_headers", "_redirects", "downloads/SHA256SUMS"})
ALIAS_NAMES = frozenset({"cleanlanguage-skill-latest.zip", "cleanlanguage-plugin-latest.zip"})
ALIAS_FILES = frozenset({"_redirects", "README.md"})
# Allow rule 4's stated version allowances, by deployed file.
EXAMPLE_VERSION = "1.0.12"
README_VERSIONS = frozenset({"1.0.18", "1.6.0", "1.11.0", "3.13.3", "3.14.4"})
# A line of a .sha256 sidecar or of SHA256SUMS: the digest, 2 spaces, the name.
SUMS_LINE = re.compile(r"([0-9a-f]{64})  (\S+)")
# The generated-page source tokens that emit a hex value or the sentence, read
# from each page's site-src source to compute the expected emission counts.
HEX_TOKENS = ("release.checksum", "sum.full", "sum.11k", "sum.8k")


def collapsed(text: str) -> str:
    return " ".join(text.split())


NORM_PHRASE = collapsed(reader_text(PHRASE))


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
                       digests: dict[str, str]) -> dict[str, tuple[Counter, int]]:
    """Per generated page, the hex values and the sentence count the page's
    own source tokens make the generator emit: the multiset every reading of
    the built page must equal (allow rules 1 and 2). Dropping a token from
    this accounting makes the committed site fail, so the count binds both
    ways."""
    release_state = checksum != PLACEHOLDER_CHECKSUM
    token_hex = {
        "release.checksum": checksum if release_state else None,
        "sum.full": digests.get("cleanlanguage-instructions.md"),
        "sum.11k": digests.get("cleanlanguage-instructions-11k.md"),
        "sum.8k": digests.get("cleanlanguage-instructions-8k.md"),
    }
    expected: dict[str, tuple[Counter, int]] = {}
    for page in pages:
        source = read_text_file(root / "site-src" / "pages" / page["source"],
                                f"site-src/pages/{page['source']}")
        hexes: Counter = Counter()
        sentences = 0
        for match in TOKEN.finditer(source):
            name = match.group(1)
            if name == "release.sum_block" and release_state:
                hexes[checksum] += 1
                sentences += 1
            elif name == "release.sum_phrase":
                sentences += 1
            elif name in HEX_TOKENS:
                value = token_hex[name]
                if value is None:
                    raise Unreadable(f"site-src/pages/{page['source']} uses {{{{{name}}}}} but its committed "
                                     "download file is missing, so the emission cannot be recomputed")
                hexes[value] += 1
        expected[page["output"]] = (hexes, sentences)
    return expected


def generated_urls(version: str) -> frozenset[str]:
    """The release-artefact addresses the generator builds from the record
    (release_tokens of tools/build-site.py); never listed by hand."""
    tokens = GENERATOR.release_tokens(version, f"v{version}", PLACEHOLDER_CHECKSUM)
    return frozenset(value for name, value in tokens.items()
                     if isinstance(value, str) and value.startswith("https://"))


class SurfaceParser(HTMLParser):
    """Collects the joined renderable reading (flow) and every decoded surface
    of a page: text runs, comments, attribute values, script and style
    content, declarations and processing instructions. Every details is read
    as open and hidden text is included, so a fold or a hiding attribute
    cannot move content out of the readings; a block element that
    is_hiding_element of tools/check-install-page.py reads as hidden (by
    itself or through an ancestor) does not break the flow, because a browser
    renders nothing for it and joins the text around it."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.flow: list[str] = []
        # (kind, where, text): kind is text, comment, attribute, script,
        # style, or declaration.
        self.surfaces: list[tuple[str, str, str]] = []
        self.raw_element: str | None = None
        # The open elements, each with its cumulative hiding state.
        self.stack: list[tuple[str, bool]] = []

    def hiding(self) -> bool:
        return bool(self.stack) and self.stack[-1][1]

    def handle_starttag(self, tag: str, attrs) -> None:
        values = {name: (value or "") for name, value in attrs}
        hiding = self.hiding() or INSTALL_GATE.is_hiding_element(tag, values)
        if tag in FLOW_BREAKS and not hiding:
            self.flow.append("\n")
        if tag not in INSTALL_GATE.VOID:
            self.stack.append((tag, hiding))
        if tag in ("script", "style"):
            self.raw_element = tag
        for name, value in attrs:
            if value:
                self.surfaces.append(("attribute", f"{tag}@{name}", value))

    def handle_endtag(self, tag: str) -> None:
        if tag in FLOW_BREAKS and not self.hiding():
            self.flow.append("\n")
        if any(open_tag == tag for open_tag, _ in self.stack):
            while self.stack and self.stack.pop()[0] != tag:
                pass
        if tag == self.raw_element:
            self.raw_element = None

    def handle_data(self, data: str) -> None:
        if self.raw_element is not None:
            self.surfaces.append((self.raw_element, f"{self.raw_element} content", data))
            return
        self.flow.append(data)
        self.surfaces.append(("text", "a text run", data))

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
        if rel == "for-ai/index.html" or (rel.startswith("downloads/") and rel.endswith(".md")):
            allowed.add(EXAMPLE_VERSION)
        if rel == "README.md":
            allowed |= README_VERSIONS
        return frozenset(allowed)

    def url_problem(self, rel: str, url: str, where: str) -> str | None:
        """Allow rule 5 for one address: the site's own origin, a generated
        release address, or an exact allow-file entry, percent-decoded before
        the comparison; anything else is refused."""
        candidates = [url]
        if "%" in url:
            try:
                decoded = unquote(url, errors="strict")
            except UnicodeDecodeError:
                decoded = url
            if "%" in decoded:
                return (f"{rel}: {where} holds the address {url!r}, whose percent-encoding does not decode "
                        "to a plain address; an address is written plainly or not at all")
            candidates.append(decoded)
        for candidate in candidates:
            if candidate in self.static_urls:
                self.used_urls.add(candidate)
                return None
            if candidate == SITE_ORIGIN or candidate.startswith(SITE_ORIGIN + "/"):
                return None
            if candidate in self.release_urls:
                return None
        return (f"{rel}: {where} holds the external address {url!r}, which is neither the site's own origin, "
                "a generated release-artefact address, nor an entry of site-src/external-urls.txt; every "
                "outbound address is enumerated there, so adding one is a reviewed edit of that file")


def scan_urls(facts: FileFacts, rel: str, text: str, where: str, problems: list[str]) -> None:
    for match in URL_SHAPE.finditer(text):
        url = match.group(0).rstrip(".,;:")
        problem = facts.url_problem(rel, url, where)
        if problem:
            problems.append(problem)


def scan_normalized(facts: FileFacts, rel: str, norm: str, where: str, problems: list[str],
                    version_text: str | None = None) -> tuple[list[str], int]:
    """The zip-name and version rules on one normalized reading, and the found
    hex runs and sentence count for the caller's count match. ``version_text``
    scans a different text for the version rule (a reading with the pinned
    asset form erased)."""
    found_hex = NORM_HEX.findall(norm)
    sentences = collapsed(norm).count(NORM_PHRASE)
    allowed_zips = facts.allowed_zips(rel)
    for name in dict.fromkeys(ZIP_SHAPE.findall(norm)):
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
    for named in dict.fromkeys(VERSION_SHAPE.findall(version_text if version_text is not None else norm)):
        if named not in allowed_versions:
            problems.append(f"{rel}: {where} holds the version-shaped string {named}, but site-src/release.json "
                            f"records {facts.version}; no other version is written outside the stated allowances")
    return found_hex, sentences


def erase_pinned_assets(facts: FileFacts, text: str) -> str:
    """The text with each exact pinned baseline asset form removed, so the pin
    version in a committed asset URL does not trip the version rule; a form
    whose version differs from the pin is kept and is refused by the rule."""
    pinned = re.compile(r"/assets/baseline/[a-z0-9.\-]+\.(?:css|js)\?v=" + re.escape(facts.baseline_version))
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
    """The 3 readings of one generated page against the allow rules."""
    problems: list[str] = []
    expected_hex, expected_sentences = facts.expected.get(rel, (Counter(), 0))

    parser = SurfaceParser()
    parser.feed(raw)
    parser.close()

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

    # Reading (a): the joined renderable reading, folds open, hidden included.
    flow = reader_text("".join(parser.flow))
    found, sentences = scan_normalized(facts, rel, flow, "the joined renderable reading", problems)
    problems += count_problems(rel, "the joined renderable reading", found, sentences,
                               expected_hex, expected_sentences, facts)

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
            name = where.rpartition("@")[2]
            if name in LINK_ATTRS:
                value = decoded.strip()
                if value.startswith("//"):
                    problems.append(f"{rel}: {where} holds the scheme-relative address {value!r}, which is "
                                    "refused; an address is written with its scheme or as a site path")
                elif re.match(r"[a-zA-Z][a-zA-Z0-9+.\-]*:", value) and not value.startswith(("https://", "http://")):
                    problems.append(f"{rel}: {where} holds the address {value!r} with the scheme "
                                    f"{value.partition(':')[0]!r}; only http and https addresses and site "
                                    "paths are written on a page")
                elif value.startswith(("https://", "http://")):
                    problem = facts.url_problem(rel, value, where)
                    if problem:
                        problems.append(problem)
                elif value.startswith("/downloads/"):
                    name_part = value[len("/downloads/"):].partition("#")[0].partition("?")[0]
                    if name_part not in facts.digests:
                        problems.append(f"{rel}: {where} links /downloads/{name_part}, which is not a committed "
                                        "file under site/downloads/; a download link names an enumerated artefact")
                match = PINNED_ASSET.search(decoded)
                if match:
                    if match.group(1) != facts.baseline_version:
                        problems.append(f"{rel}: {where} loads a baseline asset at version {match.group(1)}, but "
                                        f".baseline/pin.toml pins {facts.baseline_version}; the pinned form is the "
                                        "only place a baseline version appears")
                    version_text = reader_text(erase_pinned_assets(facts, decoded))
        norm = reader_text(decoded)
        found, sentences = scan_normalized(facts, rel, norm, where, problems, version_text=version_text)
        all_hex += found
        all_sentences += sentences
        scan_urls(facts, rel, decoded, where, problems)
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
    return problems


def sums_file_problems(facts: FileFacts, rel: str, raw: str) -> list[str]:
    """Allow rule 6 for one checksum file: every line names a committed
    download and carries exactly its recomputed digest."""
    problems: list[str] = []
    for number, line in enumerate(raw.splitlines(), start=1):
        if not line.strip():
            continue
        match = SUMS_LINE.fullmatch(line.strip())
        if match is None:
            problems.append(f"{rel}: line {number} is not '<sha256>  <file name>'; the checksum files hold "
                            "nothing else")
            continue
        digest, name = match.groups()
        recomputed = facts.digests.get(name)
        if recomputed is None:
            problems.append(f"{rel}: line {number} names {name}, which is not a committed file under "
                            "site/downloads/; a published digest names an enumerated artefact")
        elif digest != recomputed:
            problems.append(f"{rel}: line {number} says {name} hashes to {digest}, but the committed file "
                            f"hashes to {recomputed}; a published digest equals the recomputed one")
    if rel.endswith(".sha256"):
        named = rel.rpartition("/")[2].removesuffix(".sha256")
        if named not in raw:
            problems.append(f"{rel}: does not name {named}, the file it stands beside")
    return problems


def artefact_problems(facts: FileFacts) -> list[str]:
    """The committed-artefact cross-check: the skill zip hashes to the
    recorded checksum while the record is in the release state."""
    problems = []
    if facts.checksum != PLACEHOLDER_CHECKSUM:
        recomputed = facts.digests.get(facts.skill_zip)
        if recomputed is not None and recomputed != facts.checksum:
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
