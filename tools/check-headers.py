#!/usr/bin/env python3
"""Check that site/_headers sets the decided security headers exactly once.

Cloudflare Pages reads ``site/_headers`` as a list of rules. A line that starts
in the first column is a URL pattern; each indented line under it is either a
header, ``Name: value``, or a detach, ``! Name``, which removes a header that an
earlier rule set. Pages applies every rule whose pattern matches a request, and
when 2 matching rules set the same header it joins their values with a comma.
So a header set in the ``/*`` rule and again in any other rule reaches the
responses that both rules match twice over, as a single joined value.

What it verifies
----------------

1. The file reads as UTF-8 with no byte order mark, and its lines break only
   at a line feed; 1 carriage return before a line feed is ignored, and a
   carriage return at the end of the file, with no line feed after it, counts
   as a lone carriage return. A line that holds any other control character (a
   tab or a lone carriage return included), a Unicode line or paragraph
   separator, a byte order mark, or any whitespace other than the ASCII space
   (U+0020) fails closed (exit 3), naming the line. A line that starts in the
   first column is a ``#`` comment or a URL pattern, and a URL pattern is a
   path that starts with ``/`` or an absolute URL that starts with
   ``https://``, with no space in it. A header line is indented by 1 or more
   ASCII spaces, sits under a URL pattern and has the form ``Name: value`` or
   ``! Name``, where the name is an HTTP token (RFC 9110 ``tchar`` characters
   only) and only ASCII spaces may follow the colon. A header name never starts
   with ``!``, which marks a detach (``!X-Name: value`` fails closed). A rule
   is its URL pattern line and the lines after it up to the next blank line
   or the next first-column URL pattern; a blank line ends a rule, so a
   header line after a blank line, with or without comment lines between,
   sits under no URL pattern and fails closed (exit 3): no blank line may
   sit inside a rule, as ``tools/set-release-links.py``, which splits rules
   at blank lines, reads it. Comment lines and blank lines carry no header,
   and a run of blank lines between 2 rules passes. An indented line that
   looks like a URL or a path, a first-column line that is neither a comment
   nor a URL pattern (a header written without its indent, for example), a
   line that ends in a space, a line that holds only spaces, and any other
   line fail closed (exit 3).
2. The ``/*`` rule sets each of these headers exactly once, with exactly this
   value:

   - ``X-Frame-Options: DENY``
   - ``Permissions-Policy: accelerometer=(), autoplay=(), bluetooth=(),
     browsing-topics=(), camera=(), display-capture=(), fullscreen=(),
     geolocation=(), gyroscope=(), hid=(), magnetometer=(), microphone=(),
     midi=(), payment=(), serial=(), usb=()``
   - ``Cross-Origin-Opener-Policy: same-origin``

   - ``Content-Security-Policy:`` the shared policy of the template
     specification (baseline 1.6.0, section 9, unchanged), ``DRAFT_CSP`` below, the same
     value a ``/draft/*`` rule sets while a draft is staged.

   A second first-column ``/*`` line fails, 1 with no header line under it
   included.
3. No other rule sets or detaches any of those 4 headers, so each appears once
   on every response class: pages, files and the 404 response. The 1 exception
   is the staged draft's rule (check 5): its own detach and policy replace the
   site-wide policy on ``/draft/*`` responses, so those still carry it once.
5. A ``/draft/*`` rule, while the site is staged there, is exactly these 3
   lines in this order, and nothing else: ``! Content-Security-Policy``,
   ``Content-Security-Policy: `` followed by ``DRAFT_CSP`` below, and
   ``X-Robots-Tag: noindex``. The detach comes first, so Pages removes the
   site-wide policy before it adds the draft's, and the browser never enforces
   both. Any other line in that rule, another value, another order, or the same
   lines under another pattern fails. The owner decided this policy for /draft/
   on 2026-11-03; at promotion the rule is removed and the site-wide rule
   carries the policy. A file with no ``/draft/*`` rule passes check 5.
   Each first-column line that reads ``/draft/*`` in any letter case opens
   that rule, so 1 with no header line under it, a second one and 1 in
   another case fail.
6. No rule detaches ``X-Robots-Tag``, and no rule other than ``/draft/*`` sets it
   where its pattern can match a path under ``/draft/``: a pattern whose path
   is ``/`` or starts with ``/draft``, or whose first path segment holds a ``*`` or a ``:``
   anywhere (``/*``, ``/:name``, ``/d:x/*``), or a full URL whose path does
   either. So no later rule
   can remove or dilute the draft's ``X-Robots-Tag: noindex``. Rules for other
   paths, such as the download files' ``noindex``, are unaffected. The pattern
   comparison ignores case (``/Draft/*`` counts as reaching the draft), because
   whether Cloudflare Pages matches ``_headers`` patterns case-sensitively is
   not established, so the check fails closed.
4. No rule sets or detaches ``X-Content-Type-Options``, ``Referrer-Policy`` or
   ``Strict-Transport-Security``. Cloudflare sends the first 2 by default and the
   zone sends HSTS, so a line here would duplicate or remove them.
7. The rules that ``tools/set-release-links.py`` owns (owned_rule) are
   present exactly when the file each names is hosted under
   ``site/downloads/``. For each hosted zip (``cleanlanguage-<v>.zip`` or
   ``cleanlanguage-plugin-<v>.zip``) the rule of its exact path is exactly
   ``Content-Type: application/zip``, ``Content-Disposition: attachment;
   filename="<zip name>"``, ``X-Robots-Tag: noindex`` and
   ``Cache-Control: `` followed by ``LONG_CACHE``, in that order; for each
   hosted ``.zip.sha256`` sidecar the rule is exactly ``Content-Type:
   text/plain; charset=utf-8``, ``X-Robots-Tag: noindex`` and
   ``Cache-Control: `` followed by ``LONG_CACHE``; while
   ``SHA256SUMS`` is hosted the rule ``/downloads/SHA256SUMS`` is exactly
   ``Content-Type: text/plain; charset=utf-8``, ``X-Robots-Tag: noindex``
   and ``Cache-Control: `` followed by ``SHORT_CACHE``, in that order. A rule
   whose pattern is ``/downloads/SHA256SUMS`` or any other
   ``/downloads/cleanlanguage`` path that is not a hosted instructions file
   (OWNED_PATTERN, near-miss names such as ``/downloads/cleanlanguage.zip``
   or ``/downloads/cleanlanguage-skill-latest.zip`` included) for a file
   that is not hosted fails,
   so while nothing is hosted no owned rule may be present. Each first-column
   pattern line opens a rule, 1 with no header line under it included, so an
   owned pattern line with no header line counts as a rule, and an owned
   pattern that opens 2 or more rules fails, even when their header lines
   taken together match. The paths are
   exact and the values compare exactly, so no ``*``, ``:splat`` or other
   placeholder can stand in either, and no owned rule may name any of the 4
   headers of check 2. From ``FIRST_PAIRED_VERSION`` a hosted version is a
   complete pair, so a hosted pair member of either family (a zip or a
   ``.zip.sha256`` sidecar) at or above it without the 3 other files of its
   pair fails (pair_problems), whatever state the site is in. Once any
   skill-family file or ``.zip.sha256`` sidecar is hosted anywhere, the
   layout is paired, as ``is_paired`` of ``tools/set-release-links.py`` and
   check 9 of ``tools/check-release-links.py`` read it, and every hosted
   version's whole pair is due; while the layout is not paired, at most 1
   lone plugin zip, kept from before pairs were hosted and below the latch
   only, passes, and ``SHA256SUMS`` is hosted exactly while any family name
   is. ``hosted_files`` lists every name ``OWNED_PATTERN`` covers,
   ``SHA256SUMS`` and every other name that starts with ``cleanlanguage``
   and is not a real hosted instructions file name (INSTRUCTIONS).
   ``family_entries`` and ``stray_entries`` of
   ``tools/set-release-links.py`` and ``plugin_entries``, ``skill_entries``
   and ``stray_entries`` of check 9 of ``tools/check-release-links.py`` list
   each of those names but ``SHA256SUMS``, whatever the type of its entry,
   so a hosted name of neither family, such as
   ``cleanlanguage.zip``, ``cleanlanguage-skill-latest.zip``
   or ``cleanlanguage-plugin-latest.zip``, is a stray and fails
   (stray_problems), as the writer and check 9 refuse it. Residual: check 7
   holds only the owned rules, so a
   broader rule such as ``/downloads/*`` that sets ``Cache-Control`` on a
   hosted file passes check 7. A rule whose pattern ``OWNED_PATTERN`` does
   not match, such as ``/downloads//<name>`` or ``/downloads/./<name>``,
   passes check 7 too, whether or
   not ``<name>`` is hosted. Before it reads a hosted file, check 7 reads
   ``site/`` and ``site/downloads/`` with lstat, so a symbolic link there,
   also a broken one, or an entry that is not a folder exits 3, and it reads
   each listed name (``SHA256SUMS`` and every ``cleanlanguage*`` entry, the
   real hosted instructions file names included) with lstat, so such an
   entry that is not a regular file, a broken symbolic link included,
   exits 3. For a version that is due (flat_due), ``hosted_names`` adds
   ``cleanlanguage-flat-<v>.zip`` and its ``.zip.sha256`` sidecar to the 4
   names of the pair: a hosted zip or sidecar of either family at such a
   version fails unless the 5 other names are hosted (pair_problems), a
   lone plugin zip below ``FIRST_PAIRED_VERSION`` included. Each of the 2
   flat names owns the rule of a zip or of a sidecar, as above, only at
   such a version and while 1 or more of the 4 names of its pair are
   hosted (flat_owned). Every other hosted flat name owns no rule and fails
   (stray_problems): while ``FIRST_FLAT_VERSION`` reads as a version, the
   message says that no file of its pair is hosted or that its version is
   below ``FIRST_FLAT_VERSION``; otherwise it is the message of any other
   stray.
8. Under the exact path ``/downloads/<name>`` of an instructions file name
   (INSTRUCTIONS), ``Content-Disposition`` appears in no line or in 1,
   exactly ``Content-Disposition: attachment; filename="<name>"``, so a
   visitor saves the file under its own name. A pattern of ``https://``, a
   host of any characters but ``/`` and that path is held to the same, each
   pattern on its own. A detach of the header under either pattern fails,
   even beside the right line in a sound file: an accepted false failure,
   since the site needs no such rule. Residual: every other pattern passes
   check 8, so a broader rule, such as ``/downloads/*``, a path in other
   letters, 1 with a doubled slash and 1 with a placeholder do; the path
   and a full URL of 1 file, each with its 1 right line, pass too, though
   Pages joins the 2 values where both match.

Header names compare without regard to case, as HTTP defines them. A value
compares exactly, after the ASCII spaces between the colon and the value are
removed; no other character is removed.

What it does not verify
-----------------------

It reads the file only. It does not observe the headers that Cloudflare actually
sends: zone settings, Transform Rules and the Pages defaults sit between this
file and the response. The live check of each response class stays a separate,
manual acceptance step after deploy. Checks 1 to 5 do not evaluate URL pattern
matching, so a second rule whose pattern happens to be equivalent to ``/*`` (for
example ``https://:host/*``) counts as another rule, where it fails check 3 if it
sets a decided header. Check 6 uses a conservative prefix heuristic,
``reaches_draft``, not Pages' matcher: a pattern reaches the draft when its path
(after any ``https://host``) starts with ``/draft`` in any case, is ``/``, or has
a ``*`` or a ``:`` anywhere in its first segment. Its residual: it reads pattern
text only, so it misses a rule that reaches ``/draft/`` through a redirect or a
rewrite elsewhere, or through any matching behaviour of Pages beyond those
cases; and it flags some patterns Pages would not match to the draft, which can
only fail closed.

Exit codes:
  0  every check passes
  1  1 or more checks fail; each problem is listed
  2  an argument was given; the check takes none and refuses it before it
     reads any file that it checks
  3  site/ could not be read or is not a folder (a symbolic link included),
     site/_headers could not be read, is not a regular file (a symbolic link
     included) or holds a malformed line, or site/downloads/ is there but is
     not a folder (a symbolic link included), could not be listed or holds
     an entry named SHA256SUMS or any entry whose name starts with
     cleanlanguage (a real hosted instructions file name included) that
     could not be read with lstat or is not a regular file
"""

from __future__ import annotations

import os
import re
import stat
import sys
import unicodedata
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HEADERS = REPO_ROOT / "site" / "_headers"

ALL_PATHS = "/*"

DECIDED = {
    "X-Frame-Options": "DENY",
    "Permissions-Policy": (
        "accelerometer=(), autoplay=(), bluetooth=(), browsing-topics=(), camera=(), "
        "display-capture=(), fullscreen=(), geolocation=(), gyroscope=(), hid=(), "
        "magnetometer=(), microphone=(), midi=(), payment=(), serial=(), usb=()"
    ),
    "Cross-Origin-Opener-Policy": "same-origin",
}
FORBIDDEN = ("X-Content-Type-Options", "Referrer-Policy", "Strict-Transport-Security")

DRAFT_PATTERN = "/draft/*"
DRAFT_CSP = (
    "default-src 'none'; script-src 'self' 'unsafe-inline' https://ajax.cloudflare.com "
    "https://static.cloudflareinsights.com; connect-src 'self' https://cloudflareinsights.com; "
    "style-src 'self'; font-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; "
    "frame-ancestors 'none'"
)
# The site-wide policy is the same shared policy (owner's decision: the live pages adopted it after
# https://posluns.ca/privacy/ was published), pinned exactly like the other decided headers.
DECIDED["Content-Security-Policy"] = DRAFT_CSP
# (kind, header name in lower case, value) of each line of the /draft/* rule, in order.
DRAFT_RULE = [
    ("detach", "content-security-policy", None),
    ("set", "content-security-policy", DRAFT_CSP),
    ("set", "x-robots-tag", "noindex"),
]

# Check 7: the Cache-Control values of the rules tools/set-release-links.py owns, in the form of the other
# Cache-Control lines of site/_headers: a year and immutable for each version-named zip and .zip.sha256 sidecar,
# whose bytes never change, 5 minutes for SHA256SUMS, which each release rewrites.
LONG_CACHE = "public, max-age=31536000, immutable"
SHORT_CACHE = "public, max-age=300"
PLUGIN_ZIP = re.compile(r"cleanlanguage-plugin-((?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*))\.zip(?:\.sha256)?")
# The hosted skill zip and its sidecar, version-anchored with canonical components, so the hosted
# cleanlanguage-instructions*.md static files are never claimed and no 2 spellings name 1 version.
SKILL_ZIP = re.compile(r"cleanlanguage-((?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*))\.zip(?:\.sha256)?")
# The path line of a site/_headers rule tools/set-release-links.py owns: SHA256SUMS, or any name that starts
# cleanlanguage and is not a real hosted instructions file name (INSTRUCTIONS), so a rule for a near-miss name such
# as /downloads/cleanlanguage.zip, /downloads/cleanlanguage-skill-latest.zip or
# /downloads/cleanlanguage-instructions.zip is owned and fails while no such file is hosted; the writer carries
# OWNED_RULE_PATH with the same pattern.
OWNED_PATTERN = re.compile(r"/downloads/(?:SHA256SUMS|cleanlanguage-plugin.*|"
                           r"cleanlanguage(?!-instructions(?:-(?:8|11|29)k)?\.md\Z).*)")
# The hosted instructions static files, the 1 cleanlanguage-named family under site/downloads that is not a hosted
# zip family: cleanlanguage-instructions.md and its 3 committed size-labelled renderings (8k, 11k and 29k), anchored to those exact file names.
# hosted_files refuses (exit 3) any entry at one of them that is not a regular file; OWNED_PATTERN owns every other
# cleanlanguage name. tools/set-release-links.py, tools/check-release-links.py, tools/check-headers.py and
# tools/check-release-checksum-live.py carry this pattern with the same text; tools/test-release-links.py holds the
# 4 equal.
INSTRUCTIONS = re.compile(r"cleanlanguage-instructions(?:-(?:8|11|29)k)?\.md")
# The first release whose post-publish site update hosts the version pair (the skill zip beside the plugin zip, each
# with its .zip.sha256 sidecar). The writer and check 9 refuse the unhosted layout whenever the release due (the
# SKILL.md or --version release) is not below this version (below_first_paired), and the plugin-only layout whenever
# the hosted version is not below it or the release due is above it (above_first_paired), in the pre-tag window as
# in the published state, so only this version's own pre-tag window may keep its predecessor hosted plugin-only. The
# live gate (check_plugin_side of tools/check-release-checksum-live.py) keys on the verify page: it refuses the
# unhosted layout whenever the page's version is not below the latch, and the plugin-only layout whenever the hosted
# version is not below the latch or the release due (the SKILL.md version while the page carries the pre-tag note,
# the page's release otherwise) is above it. Check 7, which reads no release version and no SHA256SUMS content,
# holds the layout paired once any skill-family file or .zip.sha256 sidecar is hosted anywhere (is_paired of
# tools/set-release-links.py and check 9 read it so): then every hosted version is a complete pair; a hosted pair
# member at or above the latch demands its pair in either layout; otherwise at most 1 lone plugin zip, kept from
# before pairs were hosted, may stay, and SHA256SUMS is hosted exactly while any family name is.
# tools/set-release-links.py, tools/check-release-links.py, tools/check-headers.py and
# tools/check-release-checksum-live.py carry this constant with the same value; tools/test-release-links.py holds
# the 4 equal and pins the value.
FIRST_PAIRED_VERSION = "1.0.19"
# The first version for which flat_due is true; while it is the empty string or any other value that version_key
# cannot read, such as 1.1, flat_due is false for every version.
# tools/set-release-links.py, tools/check-release-links.py, tools/check-headers.py and
# tools/check-release-checksum-live.py carry this constant with the same value, and tools/release-dry-run.sh and
# tools/release-package.sh mirror it as first_flat_version; tools/test-release-links.py holds the 6 equal, pins the
# value and holds it empty or X.Y.Z, each part with no leading zero and of at most 18 digits.
FIRST_FLAT_VERSION = "1.0.20"
# The 2 names that hosted_names adds for a version that is due: cleanlanguage-flat-<v>.zip and its .zip.sha256
# sidecar, version-anchored with canonical components (no leading zero), so no 2 spellings name 1 version.
# tools/set-release-links.py, tools/check-release-links.py, tools/check-headers.py and
# tools/check-release-checksum-live.py carry this pattern with the same text; tools/test-release-links.py holds the
# 4 equal.
FLAT_SIDE = re.compile(r"cleanlanguage-flat-((?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*))\.zip(\.sha256)?")


def version_key(version: str) -> tuple[int, int, int] | None:
    """The X.Y.Z version as a tuple of 3 ints, so versions compare in 1 way, or None when it is not X.Y.Z in
    canonical form (a component with a leading zero fails, so no 2 spellings name 1 version) or when a component has
    more digits than int() reads (the interpreter's digit limit, 4,300 by default), so no caller can raise there;
    every caller treats None as a version it cannot compare. tools/set-release-links.py,
    tools/check-release-links.py, tools/check-headers.py and tools/check-release-checksum-live.py carry this function
    with the same text; tools/test-release-links.py holds the 4 equal."""
    match = re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", version)
    if match is None:
        return None
    try:
        return int(match.group(1)), int(match.group(2)), int(match.group(3))
    except ValueError:
        return None


def below_first_paired(version: str) -> bool:
    """Whether version is a comparable X.Y.Z (version_key) below FIRST_PAIRED_VERSION, the first release whose
    post-release site update hosts the version pair. Only while the hosted version is below it, and the release due
    is not above it (above_first_paired), may the hosted side keep the plugin-only layout, and only while the
    version its caller keys on (the release due in the writer and check 9, the verify page's version in the live
    gate) is below it may the site keep the unhosted layout, in the pre-tag window as in the published state; check
    7 keys on the versions in the hosted file names alone. A version that version_key cannot read is never below,
    so an incomparable version fails closed. tools/set-release-links.py, tools/check-release-links.py,
    tools/check-headers.py and tools/check-release-checksum-live.py carry this function with the same text;
    tools/test-release-links.py holds the 4 equal."""
    key, first = version_key(version), version_key(FIRST_PAIRED_VERSION)
    return key is not None and first is not None and key < first


def flat_due(version: str) -> bool:
    """Whether version and FIRST_FLAT_VERSION are each a comparable X.Y.Z (version_key) and version is not below
    FIRST_FLAT_VERSION. A version that version_key cannot read is never due, and while FIRST_FLAT_VERSION is the
    empty string no version is. tools/set-release-links.py, tools/check-release-links.py, tools/check-headers.py
    and tools/check-release-checksum-live.py carry this function with the same text; tools/test-release-links.py
    holds the 4 equal."""
    key, first = version_key(version), version_key(FIRST_FLAT_VERSION)
    return key is not None and first is not None and key >= first


def hosted_names(version: str) -> list[str]:
    """The file names of version under site/downloads: the 4 of its pair, both zips and both .zip.sha256 sidecars,
    and after them, when flat_due(version), cleanlanguage-flat-<version>.zip and its .zip.sha256 sidecar, 6 names.
    tools/set-release-links.py, tools/check-release-links.py, tools/check-headers.py and
    tools/check-release-checksum-live.py carry this function with the same text; tools/test-release-links.py holds
    the 4 equal."""
    names = [f"cleanlanguage-{version}.zip", f"cleanlanguage-{version}.zip.sha256",
             f"cleanlanguage-plugin-{version}.zip", f"cleanlanguage-plugin-{version}.zip.sha256"]
    if flat_due(version):
        names += [f"cleanlanguage-flat-{version}.zip", f"cleanlanguage-flat-{version}.zip.sha256"]
    return names


def owned_rule(name: str) -> list[tuple[str, str, str]]:
    """Check 7: (kind, header name in lower case, value) of each line of the rule for the hosted file name, in
    order: SHA256SUMS (text, SHORT_CACHE), a .zip.sha256 sidecar (text, LONG_CACHE, version-named and immutable), or
    a zip (attachment, LONG_CACHE)."""
    if name == "SHA256SUMS":
        return [("set", "content-type", "text/plain; charset=utf-8"), ("set", "x-robots-tag", "noindex"),
                ("set", "cache-control", SHORT_CACHE)]
    if name.endswith(".zip.sha256"):
        return [("set", "content-type", "text/plain; charset=utf-8"), ("set", "x-robots-tag", "noindex"),
                ("set", "cache-control", LONG_CACHE)]
    return [("set", "content-type", "application/zip"),
            ("set", "content-disposition", f'attachment; filename="{name}"'),
            ("set", "x-robots-tag", "noindex"), ("set", "cache-control", LONG_CACHE)]


TOKEN = r"[!#$%&'*+.^_`|~0-9A-Za-z-]+"
HEADER_LINE = re.compile(rf"^({TOKEN}): *(.*)$")
DETACH_LINE = re.compile(rf"^! *({TOKEN})$")
URL_OR_PATH = re.compile(r"^(?:/|[A-Za-z][A-Za-z0-9+.-]*://)")
URL_PATTERN = re.compile(r"^(?:/[^ ]*|https://[^ ]+)$")


def die(message: str) -> None:
    print(f"check-headers: {message}", file=sys.stderr)
    raise SystemExit(3)


def split_lines(text: str) -> list[tuple[int, str]]:
    """Split at line feeds only and return (line number, line) pairs.

    1 carriage return before a line feed is removed. A carriage return at the
    end of the text, with no line feed after it, stays and fails closed. Any
    other control character, a Unicode line or paragraph separator, a byte order
    mark, or any whitespace other than the ASCII space fails closed, naming the
    line.
    """
    lines: list[tuple[int, str]] = []
    pieces = text.split("\n")
    for number, raw in enumerate(pieces, start=1):
        if number < len(pieces) and raw.endswith("\r"):
            raw = raw[:-1]
        for char in raw:
            code = f"U+{ord(char):04X}"
            if unicodedata.category(char) == "Cc":
                die(f"site/_headers line {number}: holds the control character {code}; "
                    "no control character may appear but 1 carriage return right before a line feed")
            if char in ("\u2028", "\u2029"):
                die(f"site/_headers line {number}: holds the Unicode line or paragraph separator "
                    f"{code}; lines break only at a line feed")
            if char == "\ufeff":
                die(f"site/_headers line {number}: holds a byte order mark ({code}); "
                    "save the file as UTF-8 without one")
            if char.isspace() and char != " ":
                die(f"site/_headers line {number}: holds the whitespace character {code}; "
                    "only the ASCII space (U+0020) may appear")
        lines.append((number, raw))
    return lines


class Entries(list):
    """The list parse returns, with rules: (line number, pattern) of each first-column URL pattern line, a pattern
    line with no header line under it included, which checks 2, 5 and 7 read. A list without rules gives those 3
    checks no pattern line, so what each refuses by its pattern lines alone passes: a second /* line, a /draft/* or
    owned pattern line with no header line, a rule split over 2 such lines, and /draft/* in another case. main() and
    tools/set-release-links.py pass the list of parse."""

    rules: list[tuple[int, str]]


def parse(text: str) -> list[tuple[int, str, str, str, str | None]]:
    """Return (line number, pattern, kind, name, value) for each header line.

    kind is "set" or "detach"; value is None for a detach. The list also carries rules (Entries). A blank line ends
    the rule of the pattern before it, so a header line after a blank line and before the next URL pattern line, with
    or without comment lines between, stops the parse (exit 3), as a header line before any URL pattern does.
    """
    entries: list[tuple[int, str, str, str, str | None]] = Entries()
    entries.rules = []
    pattern: str | None = None
    # ended: a blank line has ended the rule of pattern, so no rule is open until the next URL pattern line.
    ended = False
    for number, raw in split_lines(text):
        if not raw:
            # A blank line ends a rule, as tools/set-release-links.py, which splits rules at blank lines, reads it.
            ended = ended or pattern is not None
            pattern = None
            continue
        if raw.endswith(" "):
            die(f"site/_headers line {number}: ends in a space; no line may carry trailing "
                "whitespace or hold only spaces")
        content = raw.lstrip(" ")
        if content.startswith("#"):
            continue
        if raw[0] != " ":
            if not URL_PATTERN.match(raw):
                die(f"site/_headers line {number}: a first-column line is not a URL pattern: "
                    f"{raw!r}; a URL pattern is a path that starts with '/' or a URL that "
                    "starts with 'https://', with no space, and a header line is indented")
            pattern = raw
            entries.rules.append((number, raw))
            continue
        line = content
        if pattern is None and ended:
            die(f"site/_headers line {number}: a header line follows a blank line, which ends a rule; no blank line "
                "may sit inside a rule")
        if pattern is None:
            die(f"site/_headers line {number}: a header line comes before any URL pattern")
        if URL_OR_PATH.match(line):
            die(f"site/_headers line {number}: an indented line looks like a URL or a path: "
                f"{line!r}; a URL pattern starts in the first column")
        detach = DETACH_LINE.match(line)
        if detach:
            if detach.group(1).startswith("!"):
                die(f"site/_headers line {number}: a detached header name starts with '!': "
                    f"{line!r}; write a detach as '! Name'")
            entries.append((number, pattern, "detach", detach.group(1), None))
            continue
        if line.startswith("!") and HEADER_LINE.match(line):
            die(f"site/_headers line {number}: a line that starts with '!' must be a detach, "
                f"'! Name' alone, not a header to set: {line!r}")
        header = HEADER_LINE.match(line)
        if header:
            entries.append((number, pattern, "set", header.group(1), header.group(2)))
            continue
        die(f"site/_headers line {number}: not a 'Name: value' or '! Name' line: {line!r}")
    return entries


def draft_rule(entries: list[tuple[int, str, str, str, str | None]]) -> tuple[set[int], list[str]]:
    """Check 5: the line numbers of an exact /draft/* rule, which check 3 then allows, or a problem. Each pattern
    line that reads /draft/* in any letter case opens that rule (Entries.rules)."""
    opened = [rule for rule in getattr(entries, "rules", []) if rule[1].lower() == DRAFT_PATTERN]
    mine = [entry for entry in entries if entry[1] == DRAFT_PATTERN]
    if not opened and not mine:
        return set(), []
    shape = [(kind, name.lower(), value) for _, _, kind, name, value in mine]
    if shape != DRAFT_RULE or len(opened) > 1:
        lines = sorted({rule[0] for rule in opened} | {entry[0] for entry in mine})
        return set(), [
            f"the {DRAFT_PATTERN} rule (lines {', '.join(map(str, lines))}) must be 1 rule, spelled as here, exactly "
            f"'! Content-Security-Policy', 'Content-Security-Policy: {DRAFT_CSP}' and "
            "'X-Robots-Tag: noindex', in that order, and nothing else."
        ]
    return {entry[0] for entry in mine}, []


def reaches_draft(pattern: str) -> bool:
    """Whether a URL pattern can match a path under /draft/ (check 6)."""
    path = (re.sub(r"^https://[^/]*", "", pattern) or "/").lower()
    if path.startswith("/draft"):
        return True
    first = path.split("/")[1] if path.count("/") >= 1 else ""
    return path == "/" or "*" in first or ":" in first


def robots_rule(entries: list[tuple[int, str, str, str, str | None]]) -> list[str]:
    """Check 6: the draft's X-Robots-Tag is set only by /draft/* and detached nowhere."""
    problems = []
    for number, pattern, kind, name, _ in entries:
        if name.lower() != "x-robots-tag":
            continue
        if kind == "detach":
            problems.append(f"line {number}: {pattern} detaches X-Robots-Tag; no rule may remove the draft's noindex.")
        elif pattern != DRAFT_PATTERN and reaches_draft(pattern):
            problems.append(
                f"line {number}: {pattern} sets X-Robots-Tag where the draft is served; only {DRAFT_PATTERN} may set it there."
            )
    return problems


def hosted_files() -> set[str]:
    """Check 7: the names under site/downloads/ that check 7 answers for, SHA256SUMS and every name that starts with
    cleanlanguage and is not a real hosted instructions file name (INSTRUCTIONS), the set OWNED_PATTERN covers;
    family_entries and stray_entries of tools/set-release-links.py and plugin_entries, skill_entries and
    stray_entries of check 9 of tools/check-release-links.py list each of those names but SHA256SUMS, whatever the
    type of its entry, so the 3 gates agree on every stray cleanlanguage* entry. A site/downloads that is not a folder
    (a symbolic link included), a folder that cannot be listed, or an entry named SHA256SUMS or with a name that
    starts with cleanlanguage, a real hosted instructions file name included, that is not a regular file, fails
    closed (exit 3)."""
    downloads = HEADERS.parent / "downloads"
    # os.lstat first, so a site/downloads that is a symbolic link, or any other entry that is not a folder, is refused
    # (exit 3), never listed through the link.
    try:
        downloads_mode = os.lstat(downloads).st_mode
    except FileNotFoundError:
        return set()
    except OSError as error:
        die(f"site/downloads could not be listed: {error}")
    if not stat.S_ISDIR(downloads_mode):
        die("site/downloads could not be listed: it is not a folder")
    try:
        entries = list(os.scandir(downloads))
    except FileNotFoundError:
        return set()
    except OSError as error:
        die(f"site/downloads could not be listed: {error}")
    hosted = set()
    for entry in entries:
        if entry.name != "SHA256SUMS" and not entry.name.startswith("cleanlanguage"):
            continue
        try:
            mode = os.lstat(entry.path).st_mode
        except OSError as error:
            die(f"site/downloads/{entry.name} could not be read: {error}")
        if not stat.S_ISREG(mode):
            die(f"site/downloads/{entry.name} is not a regular file")
        if not INSTRUCTIONS.fullmatch(entry.name):
            hosted.add(entry.name)
    return hosted


def flat_owned(name: str, hosted: set[str]) -> bool:
    """Check 7: whether name is the flat zip or its .zip.sha256 sidecar (FLAT_SIDE) of a version that is due
    (flat_due) and hosted holds 1 or more of the 4 pair names of that version (the first 4 of hosted_names)."""
    found = FLAT_SIDE.fullmatch(name)
    return (found is not None and flat_due(found.group(1))
            and not hosted.isdisjoint(hosted_names(found.group(1))[:4]))


def owned_rule_names(hosted: set[str]) -> list[str]:
    """Check 7: the hosted names whose exact owned rule is due, sorted: SHA256SUMS, each version-named zip and
    .zip.sha256 sidecar of either hosted family, and each flat name that flat_owned accepts. Every other hosted name
    is a stray that owns no rule shape; it is refused as a hosted file (stray_problems), not held to a rule."""
    return sorted(name for name in hosted
                  if name == "SHA256SUMS" or PLUGIN_ZIP.fullmatch(name) or SKILL_ZIP.fullmatch(name)
                  or flat_owned(name, hosted))


def stray_problems(hosted: set[str]) -> list[str]:
    """Check 7: each hosted name that is not SHA256SUMS or a version-named zip or .zip.sha256 sidecar of either
    hosted family (hosted_files lists every other cleanlanguage name outside the real hosted instructions files) is
    a stray and fails, as tools/set-release-links.py and check 9 of tools/check-release-links.py refuse the same
    entry, so a hosted near-miss name, such as cleanlanguage.zip, cleanlanguage-skill-latest.zip or
    cleanlanguage-plugin-latest.zip, which could shadow a redirect or be served without its owned headers, never
    passes this gate alone. The writer lists a near-miss name outside the cleanlanguage-plugin prefix with
    stray_entries, which refuse_other_entries refuses; it lists a cleanlanguage-plugin* near-miss name with
    family_entries instead, and refuses it with validate_pairs on a run that holds the hosted pairs to that function
    and with refuse_other_entries on every other run. A hosted flat name (FLAT_SIDE) is such a stray unless
    flat_owned accepts it. While FIRST_FLAT_VERSION reads as a version (version_key), its message says that no file
    of its pair is hosted, when its version is due (flat_due), or that its version is below FIRST_FLAT_VERSION;
    otherwise it is the message of any other stray."""
    problems = []
    for name in sorted(hosted - set(owned_rule_names(hosted))):
        found = FLAT_SIDE.fullmatch(name)
        if found is not None and flat_due(found.group(1)):
            problems.append(f"site/downloads/{name} is hosted, but no zip or .zip.sha256 sidecar of the pair of "
                            f"version {found.group(1)} is; remove the file.")
        elif found is not None and version_key(FIRST_FLAT_VERSION) is not None:
            problems.append(f"site/downloads/{name} is hosted, but version {found.group(1)} is below "
                            f"{FIRST_FLAT_VERSION}, the first version hosted with a flat zip; remove the file.")
        else:
            problems.append(f"site/downloads/{name} is hosted, but it is not SHA256SUMS, a hosted instructions file "
                            "or a version-named zip or .zip.sha256 sidecar of a hosted family.")
    return problems


def owned_rules(entries: list[tuple[int, str, str, str, str | None]], hosted: set[str]) -> list[str]:
    """Check 7: each owned rule is present, exactly, when its file is hosted, and absent when it is not. When entries
    comes from parse (Entries), each first-column pattern line counts as a rule, a pattern line with no header line
    under it included, so an owned pattern may open at most 1 rule. A rule is due only for a hosted name of an owned
    rule shape (owned_rule_names); a hosted stray is refused by stray_problems instead, and a rule whose pattern
    names it is not reported as a rule for a file that is not hosted."""
    problems = []
    rules = getattr(entries, "rules", [])
    for pattern in dict.fromkeys(rule[1] for rule in rules):
        lines = [str(rule[0]) for rule in rules if rule[1] == pattern]
        if OWNED_PATTERN.fullmatch(pattern) and len(lines) > 1:
            problems.append(f"site/_headers has {len(lines)} {pattern} rules (lines {', '.join(lines)}); "
                            "it must have 1.")
    for name in owned_rule_names(hosted):
        pattern = f"/downloads/{name}"
        mine = [entry for entry in entries if entry[1] == pattern]
        shape = [(kind, found.lower(), value) for _, _, kind, found, value in mine]
        if not mine:
            problems.append(f"site/downloads/{name} is hosted, but site/_headers has no {pattern} rule.")
        elif shape != owned_rule(name):
            lines = ", ".join(str(entry[0]) for entry in mine)
            wanted = ", ".join(f"'{found}: {value}'" for _, found, value in owned_rule(name))
            problems.append(f"the {pattern} rule (lines {lines}) must be exactly {wanted}, in that order "
                            "(header names in any case), and nothing else.")
    for pattern in dict.fromkeys([entry[1] for entry in entries] + [rule[1] for rule in rules]):
        if OWNED_PATTERN.fullmatch(pattern) and pattern[len("/downloads/"):] not in hosted:
            problems.append(f"site/_headers has a {pattern} rule, but no such file is hosted under site/downloads/.")
    return problems


def pair_problems(hosted: set[str]) -> list[str]:
    """Check 7, the pair latch: the hosted layout is paired once any hosted name of either family is a skill-family
    file or a .zip.sha256 sidecar, anywhere in the layout, exactly as is_paired of tools/set-release-links.py and
    the paired test of check 9 of tools/check-release-links.py read the same names; then every hosted version is a
    complete pair, so any hosted family name whose version misses any of the 4 pair files, a lone plugin zip kept
    beside another version's pair member included, fails. A hosted pair member at or above FIRST_PAIRED_VERSION
    (below_first_paired) demands its complete pair in either layout, the plugin-only layout rolled back after pairs
    shipped included. While the layout is not paired, at most 1 lone plugin zip, the one kept from before pairs
    were hosted, may stay, and only below the latch. SHA256SUMS, the record of the hosted zips, is hosted exactly
    while any family name is. Check 7 reads no release version and no SHA256SUMS content, so the unhosted layout,
    the hashes, the cap and the not-above-current bound are held by tools/set-release-links.py,
    tools/check-release-links.py and tools/check-release-checksum-live.py; this latch keeps this gate from passing
    a rolled-back or half-hosted layout on its own. The names due for a version are hosted_names(version): for a
    version that is due (flat_due) they are 6, so a hosted family name of such a version fails without the flat zip
    or without its .zip.sha256 sidecar too, and a lone plugin zip of such a version fails in the layout that is not
    paired as well."""
    problems = []
    members: dict[str, set[str]] = {}
    for name in hosted:
        found = PLUGIN_ZIP.fullmatch(name) or SKILL_ZIP.fullmatch(name)
        if found is not None:
            members.setdefault(found.group(1), set()).add(name)
    family = sorted(name for names in members.values() for name in names)
    paired = any(SKILL_ZIP.fullmatch(member) or member.endswith(".sha256") for member in family)
    if members and "SHA256SUMS" not in hosted:
        for name in family:
            problems.append(f"site/downloads/{name} is hosted, but site/downloads/SHA256SUMS, the record of the "
                            "hosted zips, is absent.")
    if "SHA256SUMS" in hosted and not members:
        problems.append("site/downloads/SHA256SUMS is hosted, but no zip or .zip.sha256 sidecar of either family "
                        "is; SHA256SUMS is the record of the hosted zips.")
    if not paired and len(members) > 1:
        problems.append("site/downloads/" + ", site/downloads/".join(family)
                        + f" are {len(members)} lone plugin zips, but the plugin-only layout kept from before "
                          "pairs were hosted keeps exactly 1, the zip site/downloads/SHA256SUMS names.")
    for name in sorted(hosted):
        found = PLUGIN_ZIP.fullmatch(name) or SKILL_ZIP.fullmatch(name)
        if found is None:
            continue
        version = found.group(1)
        if below_first_paired(version) and not paired and not flat_due(version):
            continue
        missing = sorted(set(hosted_names(version)) - {name} - hosted)
        if missing:
            why = (f"from version {FIRST_PAIRED_VERSION} a hosted version is a complete pair"
                   if not below_first_paired(version) else
                   f"a hosted skill-family file or .zip.sha256 sidecar makes the whole pair of version {version} due")
            files = "both zips and both .zip.sha256 sidecars"
            if flat_due(version):
                why = f"from version {FIRST_FLAT_VERSION} a hosted version is a complete pair with its flat zip"
                files = "the 3 zips and the 3 .zip.sha256 sidecars"
            problems.append(f"site/downloads/{name} is hosted without site/downloads/"
                            + ", site/downloads/".join(missing)
                            + f"; {why}, {files}.")
    return problems


def instructions_rules(entries: list[tuple[int, str, str, str, str | None]]) -> list[str]:
    """Check 8: under the exact path of an instructions file name (INSTRUCTIONS), alone or after https:// and a
    host, as reaches_draft reads a full URL, Content-Disposition appears in no line or in 1, as an attachment under
    that file name. Each pattern is judged on its own."""
    problems = []
    for pattern in dict.fromkeys(entry[1] for entry in entries):
        found = re.fullmatch(f"(?:https://[^/]*)?/downloads/({INSTRUCTIONS.pattern})", pattern)
        mine = [entry for entry in entries if entry[1] == pattern and entry[3].lower() == "content-disposition"]
        wanted = f'attachment; filename="{found.group(1)}"' if found else None
        if found and mine and [entry[4] for entry in mine] != [wanted]:
            problems.append(f"the {pattern} rule (lines {', '.join(str(entry[0]) for entry in mine)}) may name "
                            f"Content-Disposition only once, as 'Content-Disposition: {wanted}'.")
    return problems


def check(entries: list[tuple[int, str, str, str, str | None]], hosted: set[str] | None = None) -> list[str]:
    allowed, problems = draft_rule(entries)
    problems += instructions_rules(entries)
    opened = [str(number) for number, pattern in getattr(entries, "rules", []) if pattern == ALL_PATHS]
    if len(opened) > 1:
        problems.append(f"site/_headers has {len(opened)} {ALL_PATHS} rules (lines {', '.join(opened)}); it must have 1.")
    problems += owned_rules(entries, hosted if hosted is not None else set())
    problems += stray_problems(hosted if hosted is not None else set())
    problems += pair_problems(hosted if hosted is not None else set())
    problems += robots_rule(entries)
    for name in FORBIDDEN:
        for number, pattern, kind, found, _ in entries:
            if found.lower() == name.lower():
                problems.append(
                    f"line {number}: {pattern} {'sets' if kind == 'set' else 'detaches'} "
                    f"{found}, which must not appear in site/_headers."
                )
    for name in DECIDED:
        matching = [e for e in entries if e[3].lower() == name.lower()]
        in_all = [e for e in matching if e[1] == ALL_PATHS and e[2] == "set"]
        if len(in_all) != 1:
            problems.append(
                f"the {ALL_PATHS} rule sets {name} {len(in_all)} times; it must set it exactly once."
            )
        elif in_all[0][4] != DECIDED[name]:
            problems.append(
                f"line {in_all[0][0]}: {name} is {in_all[0][4]!r}; the decided value is "
                f"{DECIDED[name]!r}."
            )
        for number, pattern, kind, found, _ in matching:
            if pattern == ALL_PATHS and kind == "set":
                continue
            if number in allowed:
                continue  # the exact /draft/* rule of check 5
            problems.append(
                f"line {number}: {pattern} {'sets' if kind == 'set' else 'detaches'} {found}; "
                f"only 1 set line in the {ALL_PATHS} rule may name it."
            )
    return problems


def main() -> int:
    # site/ itself is read with os.lstat first, so a site that is a symbolic link, or any other entry that is not a
    # folder, is refused (exit 3) and nothing under it is read through the link; hosted_files does the same for
    # site/downloads.
    try:
        site_mode = os.lstat(HEADERS.parent).st_mode
    except OSError as error:
        die(f"site could not be read: {error}")
    if not stat.S_ISDIR(site_mode):
        die("site could not be read: it is not a folder")
    # os.lstat first, so a site/_headers that is a symbolic link, or any other entry that is not a regular file, is
    # refused (exit 3), never read through the link.
    try:
        headers_mode = os.lstat(HEADERS).st_mode
    except OSError as error:
        die(f"site/_headers could not be read: {error}")
    if not stat.S_ISREG(headers_mode):
        die("site/_headers could not be read: it is not a regular file")
    try:
        text = HEADERS.read_bytes().decode("utf-8", errors="strict")
    except (OSError, UnicodeError) as error:
        die(f"site/_headers could not be read: {error}")
    problems = check(parse(text), hosted_files())
    if problems:
        print("site/_headers problems found:")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print(
        "site/_headers sets X-Frame-Options, Permissions-Policy, Cross-Origin-Opener-Policy "
        "and Content-Security-Policy exactly once, in the /* rule, with the decided values, "
        "and carries no X-Content-Type-Options, Referrer-Policy or Strict-Transport-Security line."
    )
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(f"{sys.argv[0]}: unknown argument {sys.argv[1]!r}; this check takes no argument", file=sys.stderr)
        sys.exit(2)
    sys.exit(main())
