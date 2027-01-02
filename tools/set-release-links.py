#!/usr/bin/env python3
"""Point the site at a release: direct asset links, redirects, and the checksum.

The site links straight at published release assets so a reader or a crawler sees
the real URL and can copy it elsewhere. That puts the version in the pages, so
every release has to rewrite them. This does that rewriting in 1 place, and
`check-release-links.py` verifies the result.

It is the writer; that check is the reader. Keeping them apart means the release
workflow cannot quietly disagree with the gate, because the gate runs against
whatever this produced.

What it updates
---------------

* ``site/_redirects``: the short shareable paths, still pointing at the
  version-named assets, the fixed redirects (the old download names and
  page addresses, ``/privacy`` and the old icon paths), and the 22 logo files
  that the site stopped serving with the move to baseline 1.13.0, whose copy
  holds only the logos the pages loaded then (``DROPPED_LOGOS``), each sent to the
  full-colour logo of its own project, so a release never drops them.
* ``site-src/release.json``: the version, tag and checksum that every version
  string of the generated pages comes from.
* ``INSTALL.md``: the release number in its sentence on what the plugin
  install command installs (install_doc), which check 10 of
  ``tools/check-release-links.py`` holds to the SKILL.md version; no other
  byte of the file. An ``INSTALL.md`` that is missing or does not carry the
  sentence exactly once is refused (exit 2) before any write.
* The generated pages under ``site/``, regenerated in-process by
  ``tools/build-site.py`` with those values: the download block of the verify
  page, its version label, the displayed checksum and the version named
  beside it, the plugin section of the verify page (the release it names,
  the plugin zip link and the ``SHA256SUMS`` link), the download links of the
  install page and the size that its download button states, if any, the file
  names in the hash commands, and any other page that shows a release value.
* ``site-src/site.json``: the ``modified`` date of every indexable page whose
  output this run changes, set to ``--date``, so the regenerated page carries
  that ``article:modified_time`` and JSON-LD ``dateModified`` and the
  page-metadata gate still passes on the pull request this rewrite feeds.
  ``site/sitemap.xml`` is regenerated separately by
  ``tools/generate-sitemap.py``; this writer does not edit it.
* The hosted zip side: the latest lines of ``site/_redirects`` (the plugin
  latest line, ``/downloads/cleanlanguage-plugin-latest.zip`` sent with 302
  to ``/downloads/cleanlanguage-plugin-<v>.zip``, and, in the paired
  layout, the skill latest line and ``/claude/download`` and ``/download``
  pointing at the hosted skill zip, and, with the zero placeholder too,
  ``/download/checksum`` pointing at the ``.zip.sha256`` sidecar of that
  zip), the hosted names in ``static_files``
  of ``site-src/site.json`` (every file of every hosted pair and
  ``downloads/SHA256SUMS``; in the plugin-only layout kept from before
  pairs were hosted, the plugin zip and ``downloads/SHA256SUMS``), the
  exact-path ``site/_headers`` rules it owns (a zip rule with a long
  immutable cache for each hosted zip, a sidecar rule for each hosted
  ``.zip.sha256`` sidecar, and the ``SHA256SUMS`` rule with a short cache;
  owned_header_rules), ``site/downloads/SHA256SUMS`` and, on a flip, the 2
  ``.zip.sha256`` sidecars of this release's pair, or 3 with the flat
  sidecar for a version that is due (flat_due). With
  ``--plugin-checksum`` the hosted side names this release:
  ``site/downloads/cleanlanguage-plugin-<version>.zip`` must exist and hash
  to that value, ``site/downloads/cleanlanguage-<version>.zip`` must exist
  and hash to ``--checksum`` (every published flip hosts the pair), every
  other hosted version must be a complete pair below this release, at most
  MAX_HOSTED_VERSIONS versions in all (validate_pairs), and ``SHA256SUMS``
  is written as 2 lines in sha256sum form, the skill zip line
  (``--checksum``) first, then the plugin zip line. Without it they keep
  the version that the committed ``site/downloads/SHA256SUMS`` names, and
  ``SHA256SUMS`` is left as it is; while that file is absent nothing is
  hosted, and the writer writes none of them. With a published
  ``--checksum`` (not the zero placeholder) and no ``--plugin-checksum``, a
  committed ``SHA256SUMS`` whose skill line does not name ``--version``
  with the digest ``--checksum`` is refused (exit 2) before any write,
  naming ``--plugin-checksum``: the release-link check (check 9 of
  ``tools/check-release-links.py``) holds that line to the SKILL.md version
  and the published checksum in the published state, so such a run would
  leave a tree that check fails. From FIRST_PAIRED_VERSION (the first
  release whose post-publish site update hosts the pair) a hosted version
  is a complete pair, in the pre-tag window as in the published state, so a
  run without ``--plugin-checksum`` is also refused (exit 2) before any
  write, in ``--check`` mode as in a write, whatever checksum it writes,
  while ``SHA256SUMS`` is absent and ``--version`` is not below that
  version (the unhosted layout), and while the committed layout is
  plugin-only and the hosted version is not below it, or ``--version`` is
  above it (above_first_paired; either way a rollback of the hosted
  skill side); the plugin-only layout stays valid only while the hosted
  version is below the latch and ``--version`` is not above it, so a tree
  hosted before pairs passes until its next flip. The
  writer neither adds nor removes a zip under ``site/downloads/``: a run is
  refused (exit 2) before any write, in ``--check`` mode as in a write,
  while ``site/downloads`` holds an entry check 9 fails: a name that starts
  with ``cleanlanguage`` and is neither a hosted instructions file nor a
  version-named zip or ``.zip.sha256`` sidecar of either family
  (stray_entries, and family_entries for such a name that starts with
  ``cleanlanguage-plugin``), any family entry while ``SHA256SUMS`` is
  absent, a plugin entry other than the zip of the version the run leaves
  hosted while the layout is not paired, and, in the paired layout, any
  entry that validate_pairs refuses. A refusal by
  refuse_other_entries names each entry and says to remove it in the
  same pull request. With the zero placeholder (the pre-tag
  window) and no ``--plugin-checksum``, a committed ``SHA256SUMS`` that names
  ``--version`` or a later version is refused (exit 2) before any write, in
  ``--check`` mode as in a write: check 9 and the live gate hold the hosted
  version below the SKILL.md version in that window; a committed version
  with a component of more digits than ``int()`` reads cannot be shown below,
  so it is refused there too (version_key). In that window the
  hosted zips and ``SHA256SUMS`` are bound only to each other and to
  that bound: no gate binds them to a published release, since no gh call
  is made. From FIRST_FLAT_VERSION (flat_due; while it is the empty string,
  for no version) the files of a hosted version are the 6 of hosted_names:
  the pair, ``cleanlanguage-flat-<v>.zip`` and its ``.zip.sha256`` sidecar.
  A run with ``--plugin-checksum`` for such a version is refused (exit 2)
  without ``--flat-checksum``:
  ``site/downloads/cleanlanguage-flat-<version>.zip`` must exist and hash
  to that value (check_hosted_flat), and the run writes the flat sidecar
  from it beside the 2 others, while ``SHA256SUMS`` stays 2 lines. Check 9
  holds a hosted flat zip only to its own sidecar, and check 7 demands the
  sidecar and its header rule and reads no digest, so this option is what
  holds the committed flat zip to the published digest.
  ``--flat-checksum`` is refused (exit 2) without ``--plugin-checksum`` and
  for a version that is not due. Every other hosted version that is due
  holds its 6 files, the flat sidecar giving the flat zip's digest
  (validate_pairs), and each of the 6 has its ``site/_headers`` rule and
  its ``static_files`` entry. A hosted flat name counts for its version
  only when that version is due and 1 or more of the 4 names of its pair
  are hosted (flat_hosted); a run is refused (exit 2) while
  ``site/downloads`` holds any other flat name, which the refusal names
  with its reason.

The stable ``cleanlanguage.zip`` is deliberately not linked from the site. It
exists as an always-latest URL to share by hand; the site serves version-named
files so repeat downloads stay distinguishable in a Downloads folder.

Usage
-----

    tools/set-release-links.py --version 1.0.12 --checksum <sha256> --date 2026-09-01

``--version`` is refused (exit 2) before any write, in ``--check`` mode as in
a write, unless it is X.Y.Z in canonical form (version_key), so ``1.0.019``
is refused.
``--tag`` defaults to ``v<version>``. ``--check`` reports what would change and
exits non-zero if anything would, without writing. ``--checksum`` is the zero
placeholder until the release is published, and the published checksum after
that, with ``--plugin-checksum``, the published skill and plugin zips of the
release committed under ``site/downloads/``, ``--flat-checksum`` (the SHA-256
of the published flat zip) with that zip committed beside them only for a
version that is not below FIRST_FLAT_VERSION of tools/set-release-links.py, for
none while that is empty, every file of an incomplete
hosted pair removed, and every file of the oldest version removed when more
than MAX_HOSTED_VERSIONS versions would stay, in 1 pass (the post-release flip,
flip_steps); a checksum other than the placeholder with 56 or more of its 64 digits 0,
such as a mistyped placeholder, is refused (exit 2). ``--plugin-checksum``,
the SHA-256 of ``cleanlanguage-plugin-<version>.zip``, is validated as
``--checksum`` is; it is refused (exit 2) while ``--checksum`` is the zero
placeholder, since the hosted side keeps the previously hosted version until
the release is published, and when the hosted plugin zip for the version is
missing, is not a regular file, or hashes to another value; the hosted
skill zip of the version is held to ``--checksum`` in the same way
(check_hosted_skill), since every published flip hosts the pair. Without
``--plugin-checksum`` the run keeps the committed ``SHA256SUMS``: a kept
paired layout is held whole (validate_pairs: complete pairs, each sidecar
its zip's digest, the current zips hashing to the kept lines), and in the
kept plugin-only layout the plugin zip it names is held to its plugin
line: a zip there that is a regular file and hashes to another value is
refused (exit 2), in ``--check`` mode as in a write, before any write. A committed
``site/downloads/SHA256SUMS`` that cannot be read or is not 2 well-formed
lines naming 1 version is refused (exit 2), with ``--plugin-checksum`` as
without it, and so is a ``site/_headers`` that holds a carriage return,
that is not in the layout the writer keeps (blocks separated by 1 blank
line, ending with 1 LF), or that holds a block a header line opens (an
indented line that is not a comment, before any URL pattern of its block,
such as a header line of a rule after a blank line inside it); each of
these is refused with the writer's own message, naming the line where it has
one, before check 7 runs. Before any write, in ``--check`` mode as in a write, the
writer runs check 7's own code (``parse``, ``hosted_files`` and ``check``
of ``tools/check-headers.py`` beside it, loaded fresh from its source) on the
``site/_headers`` the run leaves, with the hosted files the run leaves: the
files check 7 finds under ``site/downloads`` (the run removes none),
``SHA256SUMS`` when the run writes it, and each ``.zip.sha256`` sidecar a
flip writes; any problem it reports, such as a
hosted zip that is missing or not a regular file, or a module that cannot be
loaded, refuses the run (exit 2). Every
file the writer reads or writes (each planned output, ``site-src/site.json``,
``SHA256SUMS``, the hosted zips and their sidecars) is checked with ``os.lstat``
first: one that is a symbolic link, a folder or any other entry that is not
a regular file, or that is reached through a folder below the tree root that
is a symbolic link or not a folder, is refused (exit 2) with a message that
names it, in ``--check`` mode as in a write. Every planned output is read
before any is written, and in a write each output is then opened for
writing without following a link and without truncating it (or, for a new
file, its nearest existing folder is checked to take a new file) before the
first write, so a run refused by any of these checks writes nothing, and
each is written without following a symbolic link. An I/O failure during a
write itself, such as a full disk, is refused (exit 2) but can still leave
the outputs written before it in place. A
``tools/build-site.py``
that is not a regular file, that cannot be read, compiled or run, or that
defines no ``build()``, ``BuildError`` or ``Unreadable`` is refused with the
same exit 2, the exit of every refusal this writer makes.
"""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import hashlib
import io
import json
import os
import re
import stat
import sys
import types
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
# The folder of this writer, whose check-headers.py it runs on the site/_headers it leaves (header_check_problems).
TOOLS = Path(__file__).resolve().parent
SITE = REPO_ROOT / "site"
REPO_SLUG = "jposluns/cleanlanguage"

SHA256 = re.compile(r"^[0-9a-f]{64}$")
# The zero placeholder a version bump passes until the release is published. A checksum other than it with at least
# NEAR_PLACEHOLDER_ZEROS 0 digits of its 64, such as a mistyped placeholder, is refused, as tools/build-site.py
# and tools/check-release-links.py refuse it; a real SHA-256 has that many with a probability of about 10^-58.
PLACEHOLDER = "0" * 64
NEAR_PLACEHOLDER_ZEROS = 56
# The sentence of INSTALL.md on what the plugin install command installs, with the release number as its 1 group,
# which install_doc sets to --version and check 10 of tools/check-release-links.py holds to the SKILL.md version, in
# INSTALL.md and on the built verify page; the comment at this pattern in that gate says what the rule does not
# see. tools/set-release-links.py and tools/check-release-links.py carry this pattern with the same text;
# tools/test-release-links.py holds the 2 equal.
PLUGIN_SENTENCE = re.compile(r"The install command installs the plugin from the exact commit of release (\S+) that "
                             r"the shared marketplace names, so the installed copy matches that release\.")
# site/downloads/SHA256SUMS, the record of the hosted version and its checksums: 2 lines in sha256sum form, the skill
# zip line first and then the plugin zip line (their LC_ALL=C name order), both naming the 1 hosted version. Each
# version component is canonical (no leading zero), so no 2 spellings name 1 version.
SUMS_LINES = re.compile(r"([0-9a-f]{64})  cleanlanguage-((?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*))\.zip\n"
                        r"([0-9a-f]{64})  cleanlanguage-plugin-((?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*))\.zip\n")
PLUGIN_LATEST = "/downloads/cleanlanguage-plugin-latest.zip"
SKILL_LATEST = "/downloads/cleanlanguage-skill-latest.zip"
# The hosted zip families: the skill zip cleanlanguage-<v>.zip and the plugin zip cleanlanguage-plugin-<v>.zip, each
# with its .zip.sha256 sidecar. Version-anchored with canonical components (never a bare cleanlanguage- prefix, never
# a leading zero), so the hosted cleanlanguage-instructions*.md static files are never claimed and no 2 spellings
# name 1 version. PLUGIN_SIDE is tried first where both could read a name; the 2 never match the same name.
SKILL_SIDE = re.compile(r"cleanlanguage-((?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*))\.zip(\.sha256)?")
PLUGIN_SIDE = re.compile(r"cleanlanguage-plugin-((?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*))\.zip(\.sha256)?")
# The hosted instructions static files, the 1 cleanlanguage-named family under site/downloads that is not a hosted
# zip family: cleanlanguage-instructions.md and its 3 committed size-labelled renderings (8k, 11k and 29k), anchored to those exact file names, so
# a near-miss name such as a bare cleanlanguage-instructions, cleanlanguage-instructions.zip or
# cleanlanguage-instructions.md.bak is a stray. stray_entries spares the real names and refuses any entry at one of
# them that is not a regular file. tools/set-release-links.py, tools/check-release-links.py, tools/check-headers.py
# and tools/check-release-checksum-live.py carry this pattern with the same text; tools/test-release-links.py holds
# the 4 equal.
INSTRUCTIONS = re.compile(r"cleanlanguage-instructions(?:-(?:8|11|29)k)?\.md")
# At most this many hosted version pairs, each complete (both zips and both sidecars, 3 of each for a version that
# is due, flat_due); SHA256SUMS names only the current pair, byte-equal to the published file.
MAX_HOSTED_VERSIONS = 5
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
FIRST_FLAT_VERSION = "1.0.21"
# The 2 names that hosted_names adds for a version that is due: cleanlanguage-flat-<v>.zip and its .zip.sha256
# sidecar, version-anchored with canonical components (no leading zero), so no 2 spellings name 1 version.
# tools/set-release-links.py, tools/check-release-links.py, tools/check-headers.py and
# tools/check-release-checksum-live.py carry this pattern with the same text; tools/test-release-links.py holds the
# 4 equal.
FLAT_SIDE = re.compile(r"cleanlanguage-flat-((?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*))\.zip(\.sha256)?")
# The Cache-Control values of the site/_headers rules the writer owns (owned_header_rules): a year and immutable for
# each version-named zip and .zip.sha256 sidecar, whose bytes never change, and 5 minutes for SHA256SUMS, which each
# release rewrites.
LONG_CACHE = "public, max-age=31536000, immutable"
SHORT_CACHE = "public, max-age=300"
# The path line of a site/_headers rule the writer owns: SHA256SUMS, or any name that starts cleanlanguage and is
# not a real hosted instructions file name (INSTRUCTIONS), the names OWNED_PATTERN of tools/check-headers.py fails
# while their file is not hosted, so a rule for a version no longer hosted, for the unversioned
# cleanlanguage-plugin.zip, or for a near-miss name such as cleanlanguage.zip, cleanlanguage-skill-latest.zip or
# cleanlanguage-instructions.zip, is removed with the rest. A path line holds no line feed.
OWNED_RULE_PATH = re.compile(r"/downloads/(?:SHA256SUMS|cleanlanguage-plugin.*|"
                             r"cleanlanguage(?!-instructions(?:-(?:8|11|29)k)?\.md\Z).*)")
# The static_files entries of the hosted zip side, in site-src/site.json: the same names under downloads/, and with
# re.S also such an entry that holds a line feed, so the writer removes it too.
HOSTED_STATIC = re.compile(r"downloads/(?:SHA256SUMS|cleanlanguage-plugin.*|"
                           r"cleanlanguage(?!-instructions(?:-(?:8|11|29)k)?\.md\Z).*)", re.S)
# The logo files under /assets/baseline/logos/ that the site served at baseline 1.11.4 and stopped serving with the
# move to baseline 1.13.0, whose copy holds only the logos the pages loaded then (LOGOS in
# tools/check-baseline-pin.py). Each is redirected (301) to the full-colour logo of its own project, <key>.svg, which
# the copy still holds, so an outside link to it still answers.
DROPPED_LOGOS = {
    "aiqt-card.svg": "aiqt.svg",
    "aiqt-favicon.svg": "aiqt.svg",
    "aiqt-mono.svg": "aiqt.svg",
    "aiqt-touch.png": "aiqt.svg",
    "auditthis-card.svg": "auditthis.svg",
    "auditthis-favicon.svg": "auditthis.svg",
    "auditthis-mono.svg": "auditthis.svg",
    "auditthis-touch.png": "auditthis.svg",
    "cleanlanguage-card.svg": "cleanlanguage.svg",
    "cleanlanguage-mono.svg": "cleanlanguage.svg",
    "grclibrary-card.svg": "grclibrary.svg",
    "grclibrary-favicon.svg": "grclibrary.svg",
    "grclibrary-mono.svg": "grclibrary.svg",
    "grclibrary-touch.png": "grclibrary.svg",
    "opfiles-card.svg": "opfiles.svg",
    "opfiles-favicon.svg": "opfiles.svg",
    "opfiles-mono.svg": "opfiles.svg",
    "opfiles-touch.png": "opfiles.svg",
    "secureconfig-card.svg": "secureconfig.svg",
    "secureconfig-favicon.svg": "secureconfig.svg",
    "secureconfig-mono.svg": "secureconfig.svg",
    "secureconfig-touch.png": "secureconfig.svg",
}


def die(message: str) -> None:
    print(f"set-release-links: {message}", file=sys.stderr)
    raise SystemExit(2)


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


def above_first_paired(version: str) -> bool:
    """Whether version is a comparable X.Y.Z (version_key) above FIRST_PAIRED_VERSION, or is not comparable at all,
    so an incomparable version reads as above the latch and fails closed. Every release above the first paired one
    follows a site update that hosted its predecessor's pair, so no state of such a release, its pre-tag window
    included, may keep a pre-pair layout. tools/set-release-links.py, tools/check-release-links.py and
    tools/check-release-checksum-live.py carry this function with the same text; tools/test-release-links.py holds
    the 3 equal."""
    key, first = version_key(version), version_key(FIRST_PAIRED_VERSION)
    return key is None or first is None or key > first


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


def flip_steps() -> str:
    """The steps of the post-release flip, which every piece of flip, publish or pin advice names by calling this:
    the published release checksum (--checksum) and --plugin-checksum, with the published skill and plugin zips of
    the release committed under site/downloads/, and --flat-checksum (the SHA-256 of the published flat zip) with that
    zip committed beside them only for a version that is not below FIRST_FLAT_VERSION of tools/set-release-links.py,
    for none while that is empty, every file of an incomplete hosted pair removed,
    and every file of the oldest version removed when more than 5 versions would stay, in 1 pass.
    tools/set-release-links.py,
    tools/check-release-links.py, tools/check-release-checksum-live.py and tools/build-site.py each carry it with
    the same name and output, for the reason the FLIP_ADVICE_TOOLS comment of tools/test-release-links.py gives;
    that file pins its output in each and holds every advice site of the 4 to a call of it."""
    return ("the published release checksum (--checksum) and --plugin-checksum, with the published skill and plugin "
            "zips of the release committed under site/downloads/, and --flat-checksum (the SHA-256 of the published "
            "flat zip) "
            "with that zip committed beside them only for a version that is not below FIRST_FLAT_VERSION of "
            "tools/set-release-links.py, for none while that is empty, every file of an "
            "incomplete hosted pair removed, and every file of the oldest version removed when more than 5 versions "
            "would stay, in 1 pass")


def redirects_body(zip_url: str, sum_url: str, hosted: str | None = None, paired: bool = False,
                   window: bool = False) -> str:
    """The text of site/_redirects; with hosted, a plugin version, it also holds the plugin latest line for it. With
    paired (the complete pair of hosted is hosted), /claude/download and /download point at the hosted skill zip
    instead of the GitHub asset, the skill latest line sits beside the plugin latest line, and /download/checksum
    stays on the GitHub .sha256, except with window too (the pre-tag window, a run that writes the zero
    placeholder), where it points at the hosted .zip.sha256 sidecar of that skill zip."""
    dropped = "".join(f"/assets/baseline/logos/{name} /assets/baseline/logos/{target} 301\n"
                      for name, target in DROPPED_LOGOS.items())
    plugin = f"{PLUGIN_LATEST} /downloads/cleanlanguage-plugin-{hosted}.zip 302\n" if hosted is not None else ""
    download = f"/downloads/cleanlanguage-{hosted}.zip" if paired else zip_url
    checksum = f"/downloads/cleanlanguage-{hosted}.zip.sha256" if paired and window else sum_url
    skill = f"{SKILL_LATEST} /downloads/cleanlanguage-{hosted}.zip 302\n" if paired else ""
    plugin = skill + plugin
    return (
        f"/claude/download {download} 302\n"
        f"/download {download} 302\n"
        f"/download/checksum {checksum} 302\n"
        f"/downloads/cleanlanguage-instructions.txt /downloads/cleanlanguage-instructions-11k.md 301\n"
        f"/downloads/clean-language-instructions.txt /downloads/cleanlanguage-instructions-11k.md 301\n"
        f"/downloads/cleanlanguage-short.md /downloads/cleanlanguage-instructions-11k.md 301\n"
        f"/downloads/cleanlanguage.md /downloads/cleanlanguage-instructions.md 302\n"
        f"/downloads/cleanlanguage-29k.md /downloads/cleanlanguage-instructions-29k.md 302\n"
        f"/downloads/cleanlanguage-11k.md /downloads/cleanlanguage-instructions-11k.md 302\n"
        f"/downloads/cleanlanguage-8k.md /downloads/cleanlanguage-instructions-8k.md 302\n"
        f"{plugin}"
        # Each moved or folded page address in both spellings, as /privacy below: no folder is left at the old
        # address for Pages to add the trailing slash for, and a rule matches only its exact source.
        f"/standard /details/ 301\n"
        f"/standard/ /details/ 301\n"
        f"/demo /use/ 301\n"
        f"/demo/ /use/ 301\n"
        f"/instructions /for-ai/ 301\n"
        f"/instructions/ /for-ai/ 301\n"
        f"/install/claude /install/ 301\n"
        f"/install/claude/ /install/ 301\n"
        f"/install/chatgpt /install/ 301\n"
        f"/install/chatgpt/ /install/ 301\n"
        f"/install/gemini /install/ 301\n"
        f"/install/gemini/ /install/ 301\n"
        f"/install/copilot /install/ 301\n"
        f"/install/copilot/ /install/ 301\n"
        f"/install/other-ai /install/ 301\n"
        f"/install/other-ai/ /install/ 301\n"
        f"/privacy https://posluns.ca/privacy/ 301\n"
        f"/privacy/ https://posluns.ca/privacy/ 301\n"
        f"/favicon.svg /assets/baseline/logos/cleanlanguage-favicon.svg 301\n"
        f"/apple-touch-icon.png /assets/baseline/logos/cleanlanguage-touch.png 301\n"
    ) + dropped


def stamp_modified(text: str, page_id: str, date: str) -> str:
    """Set the ``modified`` date of 1 page entry in the text of site-src/site.json, keeping its layout.

    The page-metadata gate requires article:modified_time and JSON-LD
    dateModified to be no older than the file's last change, so a release that
    rewrites a page must also restamp it.
    """
    pattern = r'(\{"id": "' + re.escape(page_id) + r'", [^\n]*?"modified": ")[0-9]{4}-[0-9]{2}-[0-9]{2}(")'
    text, n = re.subn(pattern, lambda m: m.group(1) + date + m.group(2), text)
    if n != 1:
        die(f"expected 1 modified date for page {page_id!r} in site-src/site.json, found {n}")
    return text


def folders_present(path: Path) -> bool:
    """Whether every folder of path below REPO_ROOT is there, each checked with os.lstat; a folder that is a symbolic
    link or any other entry that is not a folder, or one that cannot be read, is refused (exit 2). False when a
    folder is absent, so nothing is at path."""
    folder = REPO_ROOT
    for part in path.parent.relative_to(REPO_ROOT).parts:
        folder = folder / part
        name = folder.relative_to(REPO_ROOT).as_posix()
        try:
            info = os.lstat(folder)
        except FileNotFoundError:
            return False
        except OSError as error:
            die(f"{name} could not be read: {error}")
        if not stat.S_ISDIR(info.st_mode):
            die(f"{name} is not a folder")
    return True


def regular_bytes(path: Path) -> bytes | None:
    """The bytes of the regular file at path, or None when nothing is there; any other entry at path, a folder of
    path that is not a folder (folders_present), or a read that fails, is refused (exit 2)."""
    name = path.relative_to(REPO_ROOT).as_posix()
    if not folders_present(path):
        return None
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return None
    except OSError as error:
        die(f"{name} could not be read: {error}")
    if not stat.S_ISREG(info.st_mode):
        die(f"{name} is not a regular file")
    try:
        return path.read_bytes()
    except OSError as error:
        die(f"{name} could not be read: {error}")


def write_regular(path: Path, data: bytes) -> None:
    """Write data to the regular file at path, or create it, without following a symbolic link at path or at any of
    its folders below REPO_ROOT (folders_present, then os.O_NOFOLLOW); a write that fails is refused (exit 2)."""
    name = path.relative_to(REPO_ROOT).as_posix()
    if not folders_present(path):
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            die(f"{name} could not be written: {error}")
        folders_present(path)
    try:
        handle = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o644)
        with os.fdopen(handle, "wb") as stream:
            stream.write(data)
    except OSError as error:
        die(f"{name} could not be written: {error}")


def writable_or_die(path: Path) -> None:
    """Refuse (exit 2) unless the planned output at path can take a write: an existing file is opened for writing
    without following a link and without truncating it, then closed unchanged; for a new file, its nearest existing
    folder must allow a new entry. Nothing is written."""
    name = path.relative_to(REPO_ROOT).as_posix()
    try:
        os.close(os.open(path, os.O_WRONLY | os.O_NOFOLLOW))
        return
    except FileNotFoundError:
        pass
    except OSError as error:
        die(f"{name} could not be written: {error}")
    folder = path.parent
    while not os.path.lexists(folder) and folder != REPO_ROOT:
        folder = folder.parent
    if not os.access(folder, os.W_OK | os.X_OK):
        die(f"{name} could not be written: its folder {folder.relative_to(REPO_ROOT).as_posix() or '.'} cannot take "
            f"a new file")


def hosted_version() -> str | None:
    """The plugin version that the committed site/downloads/SHA256SUMS names, or None while that file is absent and
    nothing is hosted. A SHA256SUMS that is not 2 well-formed lines naming 1 version (SUMS_LINES) is refused."""
    match = hosted_sums()
    return None if match is None else match.group(4)


def hosted_sums() -> re.Match | None:
    """The SUMS_LINES match of the committed site/downloads/SHA256SUMS (group 1 the skill digest, 2 the skill
    version, 3 the plugin digest, 4 the plugin version), or None while that file is absent. A SHA256SUMS that is not
    2 well-formed lines naming 1 version is refused."""
    data = regular_bytes(SITE / "downloads" / "SHA256SUMS")
    if data is None:
        return None
    try:
        match = SUMS_LINES.fullmatch(data.decode("ascii"))
    except UnicodeError:
        match = None
    if match is None or match.group(2) != match.group(4):
        die("site/downloads/SHA256SUMS is not 2 lines in sha256sum form, the skill zip line and then the plugin zip "
            "line, naming 1 version")
    return match


def check_hosted_plugin(version: str, plugin_checksum: str) -> None:
    """Refuse unless site/downloads/cleanlanguage-plugin-<version>.zip is a regular file that hashes to
    plugin_checksum."""
    name = f"site/downloads/cleanlanguage-plugin-{version}.zip"
    data = regular_bytes(REPO_ROOT / name)
    if data is None:
        die(f"{name} does not exist; commit the published plugin zip before passing --plugin-checksum, and pass "
            f"{flip_steps()}")
    digest = hashlib.sha256(data).hexdigest()
    if digest != plugin_checksum:
        die(f"{name} hashes to {digest}, not to the --plugin-checksum {plugin_checksum}")


def check_kept_plugin(version: str, recorded: str) -> None:
    """Refuse (exit 2) when site/downloads/cleanlanguage-plugin-<version>.zip, the plugin zip that the committed
    site/downloads/SHA256SUMS names and that a run keeping that file keeps, is a regular file that does not hash to
    recorded, the digest its line gives: check 9 of tools/check-release-links.py fails such a zip. A zip that is
    absent, or that is not a regular file, is left to check 7 (header_check_problems), which refuses the run for it."""
    name = f"site/downloads/cleanlanguage-plugin-{version}.zip"
    path = REPO_ROOT / name
    if not folders_present(path):
        return
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return
    except OSError as error:
        die(f"{name} could not be read: {error}")
    if not stat.S_ISREG(info.st_mode):
        return
    try:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as error:
        die(f"{name} could not be read: {error}")
    if digest != recorded:
        die(f"{name} hashes to {digest}, but site/downloads/SHA256SUMS, which this run keeps, gives {recorded}, so "
            f"check 9 of tools/check-release-links.py would fail; commit the plugin zip that SHA256SUMS records, or "
            f"pass {flip_steps()}")


def check_hosted_skill(version: str, checksum: str) -> None:
    """Refuse unless site/downloads/cleanlanguage-<version>.zip is a regular file that hashes to checksum: the hosted
    skill zip is byte-identical to the published GitHub asset, so --checksum serves both."""
    name = f"site/downloads/cleanlanguage-{version}.zip"
    data = regular_bytes(REPO_ROOT / name)
    if data is None:
        die(f"{name} does not exist; commit the published skill zip beside the plugin zip to host the pair, and pass "
            f"{flip_steps()}")
    digest = hashlib.sha256(data).hexdigest()
    if digest != checksum:
        die(f"{name} hashes to {digest}, not to the --checksum {checksum}")


def check_hosted_flat(version: str, flat_checksum: str | None) -> None:
    """Refuse unless the flat zip of a run with --plugin-checksum is as due. For a version that is not due
    (flat_due) flat_checksum must be None. For a version that is due it must be given, and
    site/downloads/cleanlanguage-flat-<version>.zip must be a regular file that hashes to it: check 9 holds a hosted
    flat zip only to its own .zip.sha256 sidecar, which this run writes from flat_checksum, and check 7 demands that
    sidecar and its header rule and reads no digest."""
    name = f"site/downloads/cleanlanguage-flat-{version}.zip"
    if not flat_due(version):
        if flat_checksum is not None:
            die(f"--flat-checksum is refused for version {version}: "
                + (f"the first version hosted with a flat zip is {FIRST_FLAT_VERSION}"
                   if version_key(FIRST_FLAT_VERSION) is not None else "no version is hosted with a flat zip"))
        return
    if flat_checksum is None:
        die(f"from version {FIRST_FLAT_VERSION} a version is hosted with its flat zip, so this run for version "
            f"{version} needs --flat-checksum, the SHA-256 of the published cleanlanguage-flat-{version}.zip; pass "
            f"{flip_steps()}")
    data = regular_bytes(REPO_ROOT / name)
    if data is None:
        die(f"{name} does not exist; commit the published flat zip beside the skill and plugin zips, and pass "
            f"{flip_steps()}")
    digest = hashlib.sha256(data).hexdigest()
    if digest != flat_checksum:
        die(f"{name} hashes to {digest}, not to the --flat-checksum {flat_checksum}")


def flat_hosted(name: str, pair: list[str]) -> bool:
    """Whether name is the flat zip or its .zip.sha256 sidecar (FLAT_SIDE) of a version that is due (flat_due) and
    pair, the hosted names of the 2 families, holds 1 or more of the 4 pair names of that version (the first 4 of
    hosted_names), as flat_hosted of tools/check-release-links.py and flat_owned of tools/check-headers.py read the
    same names. family_entries lists each such name; every other flat name is a stray (stray_entries)."""
    found = FLAT_SIDE.fullmatch(name)
    return (found is not None and flat_due(found.group(1))
            and not set(pair).isdisjoint(hosted_names(found.group(1))[:4]))


def pair_names(version: str) -> list[str]:
    """The 4 file names of the hosted pair of version: both zips and both .zip.sha256 sidecars."""
    return [f"cleanlanguage-{version}.zip", f"cleanlanguage-{version}.zip.sha256",
            f"cleanlanguage-plugin-{version}.zip", f"cleanlanguage-plugin-{version}.zip.sha256"]


def is_paired(entries: list[str]) -> bool:
    """Whether entries (family_entries) holds any skill-family name or any plugin sidecar, so the hosted side is in
    the paired layout and validate_pairs holds it to complete pairs; otherwise it is the plugin-only layout kept from
    before pairs were hosted."""
    return any(SKILL_SIDE.fullmatch(name) or (PLUGIN_SIDE.fullmatch(name) and name.endswith(".sha256"))
               for name in entries)


def validate_pairs(current: str, entries: list[str], flip: bool,
                   skill_sum: str | None = None, plugin_sum: str | None = None) -> list[str]:
    """The hosted versions, sorted, refused (exit 2) unless the paired layout is exactly what check 9 of
    tools/check-release-links.py passes: every entry of either family is a version-named zip or its .zip.sha256
    sidecar; every version is a complete pair (on a flip the current pair's sidecars are this run's outputs, so they
    may be absent); the current pair is hosted; at most MAX_HOSTED_VERSIONS versions, every one comparable
    (version_key) and none above current; each kept sidecar is exactly '<digest>  <zip name>' with 1 LF, the digest
    its zip hashes to; and, when skill_sum and plugin_sum (the committed SHA256SUMS lines a keeping run leaves) are
    given, the current zips hash to them. The writer refuses and deletes nothing; its message names what to remove
    for an entry that is no pair file, an incomplete pair, a pair above current and a pair over the cap, and for
    no other refusal. For a version that is due (flat_due) the files are the 6 of hosted_names: a flat name of
    entries that flat_hosted accepts joins its version, which is incomplete without the flat zip or, unless it is
    the current version of a flip, its sidecar; each kept flat sidecar gives its flat zip's digest as the 2 other
    sidecars give theirs; and the refusal over the cap names every file of the oldest version."""
    groups: dict[str, set[str]] = {}
    others: list[str] = []
    for name in entries:
        match = (PLUGIN_SIDE.fullmatch(name) or SKILL_SIDE.fullmatch(name)
                 or (FLAT_SIDE.fullmatch(name) if flat_hosted(name, entries) else None))
        if match is None:
            others.append(f"site/downloads/{name}")
        else:
            groups.setdefault(match.group(1), set()).add(name)
    if others:
        die(f"{', '.join(others)} {'is' if len(others) == 1 else 'are'} hosted, but {'it is' if len(others) == 1 else 'each is'} "
            f"not a version-named zip or .zip.sha256 sidecar of a hosted pair, so check 9 of "
            f"tools/check-release-links.py would fail; remove {'it' if len(others) == 1 else 'each'} in the same pull "
            f"request")
    for version, names in sorted(groups.items()):
        # hosted_names gives each zip before its sidecar, so its even places are the zips.
        wanted = set(hosted_names(version))
        if flip and version == current:
            wanted = set(hosted_names(version)[::2])
        missing = sorted(wanted - names)
        if missing:
            whole = "a hosted version is a complete pair, both zips and both .zip.sha256 sidecars"
            if flat_due(version):
                whole = (f"from version {FIRST_FLAT_VERSION} a hosted version is a complete pair with its flat zip, "
                         f"the 3 zips and the 3 .zip.sha256 sidecars")
            die(f"the hosted pair of version {version} is incomplete: site/downloads/"
                + ", site/downloads/".join(missing)
                + f" missing; {whole}, so check 9 "
                  "of tools/check-release-links.py would fail; host the complete pair or remove the version's files "
                  "in the same pull request")
        if version_key(version) is None or version_key(current) is None or version_key(version) > version_key(current):
            die(f"site/downloads hosts the pair of version {version}, but this run leaves version {current} current; "
                f"no hosted version may be above the current version, so check 9 of tools/check-release-links.py "
                f"would fail; remove that pair's files in the same pull request")
    if current not in groups:
        die(f"site/downloads/SHA256SUMS names version {current}, but no file of its pair is hosted; host the complete "
            f"pair, or pass {flip_steps()}")
    if len(groups) > MAX_HOSTED_VERSIONS:
        oldest = min(groups, key=version_key)
        die(f"{len(groups)} version pairs are hosted, but at most {MAX_HOSTED_VERSIONS} may be; remove the oldest "
            f"version's files, site/downloads/" + ", site/downloads/".join(hosted_names(oldest))
            + ", in the same pull request")
    for version, names in sorted(groups.items()):
        # SHA256SUMS never names the flat zip, so only its sidecar holds the digest of a kept one.
        for zip_name, recorded in zip(hosted_names(version)[::2], (skill_sum, plugin_sum, None)):
            if flip and version == current:
                continue  # the current zips are held to the checksums of the run (rewrite); the sidecars are outputs
            data = regular_bytes(SITE / "downloads" / zip_name)
            if data is None:
                die(f"site/downloads/{zip_name} does not exist")
            digest = hashlib.sha256(data).hexdigest()
            sidecar = regular_bytes(SITE / "downloads" / f"{zip_name}.sha256")
            if sidecar != f"{digest}  {zip_name}\n".encode("ascii"):
                die(f"site/downloads/{zip_name}.sha256 does not name site/downloads/{zip_name} with its digest "
                    f"{digest}; each hosted .zip.sha256 sidecar is exactly '<digest>  <zip name>' with 1 LF, the "
                    f"published manifest's bytes, so check 9 of tools/check-release-links.py would fail")
            if version == current and recorded is not None and digest != recorded:
                die(f"site/downloads/{zip_name} hashes to {digest}, but site/downloads/SHA256SUMS, which this run "
                    f"keeps, gives {recorded}, so check 9 of tools/check-release-links.py would fail; commit the zip "
                    f"that SHA256SUMS records, or pass {flip_steps()}")
    return sorted(groups, key=version_key)


def family_entries() -> list[str]:
    """The names, sorted, of every entry of site/downloads in either hosted zip family: a name that starts with
    cleanlanguage-plugin, whatever its type, and a name SKILL_SIDE fullmatches, the version-named skill zips and
    their sidecars, never the hosted instructions static files; and each flat name that flat_hosted accepts beside
    those names. Empty while site/downloads is absent; a
    site/downloads, or a folder of it, that is not a folder, or a listing that fails, is refused (exit 2)."""
    downloads = SITE / "downloads"
    if not folders_present(downloads / "SHA256SUMS"):
        return []
    try:
        info = os.lstat(downloads)
    except FileNotFoundError:
        return []
    except OSError as error:
        die(f"site/downloads could not be read: {error}")
    if not stat.S_ISDIR(info.st_mode):
        die("site/downloads is not a folder")
    try:
        with os.scandir(downloads) as entries:
            names = [entry.name for entry in entries]
    except OSError as error:
        die(f"site/downloads could not be read: {error}")
    pair = [name for name in names if name.startswith("cleanlanguage-plugin") or SKILL_SIDE.fullmatch(name)]
    return sorted(pair + [name for name in names if flat_hosted(name, pair)])


def stray_entries() -> list[str]:
    """The names, sorted, of every entry of site/downloads whose name starts with cleanlanguage but is in neither
    hosted zip family as family_entries lists them (every name that starts with cleanlanguage-plugin, and each name
    SKILL_SIDE fullmatches) and is not a real hosted instructions file name (INSTRUCTIONS): a near-miss name, such as
    cleanlanguage.zip, cleanlanguage-skill-latest.zip, cleanlanguage-1.0.zip, cleanlanguage-instructions.zip or a
    .bak copy, which no family pattern reads; check 7 of tools/check-headers.py refuses it too. An entry at a real
    instructions file name that is not a regular file is refused (exit 2), since the spared name must answer for a
    real static file. A flat name (FLAT_SIDE) is such a stray unless flat_hosted accepts it, as family_entries lists
    it then. Empty while site/downloads is absent; a site/downloads, or a folder of it, that is not a
    folder, or a listing that fails, is refused (exit 2)."""
    downloads = SITE / "downloads"
    if not folders_present(downloads / "SHA256SUMS"):
        return []
    try:
        info = os.lstat(downloads)
    except FileNotFoundError:
        return []
    except OSError as error:
        die(f"site/downloads could not be read: {error}")
    if not stat.S_ISDIR(info.st_mode):
        die("site/downloads is not a folder")
    strays: list[str] = []
    pair: list[str] = []
    try:
        with os.scandir(downloads) as entries:
            for entry in entries:
                if not entry.name.startswith("cleanlanguage"):
                    continue
                if INSTRUCTIONS.fullmatch(entry.name):
                    if not entry.is_file(follow_symlinks=False):
                        die(f"site/downloads/{entry.name} is not a regular file")
                    continue
                if entry.name.startswith("cleanlanguage-plugin") or SKILL_SIDE.fullmatch(entry.name):
                    pair.append(entry.name)
                    continue
                strays.append(entry.name)
    except OSError as error:
        die(f"site/downloads could not be read: {error}")
    return sorted(name for name in strays if not flat_hosted(name, pair))


def refuse_other_entries(version: str, tag: str, hosted: str | None) -> None:
    """Refuse (exit 2) while site/downloads holds a stray cleanlanguage-named entry (stray_entries), in every layout,
    or a family entry (family_entries) other than the zip of hosted, the version the run leaves SHA256SUMS naming, or
    any family entry while hosted is None: check 9 fails each such entry, so the run would leave a tree that check
    fails. The message names each entry and says to remove it in the same pull request. While FIRST_FLAT_VERSION
    reads as a version (version_key), a stray flat name (FLAT_SIDE) is named with its own reason, as check 9 gives
    it: no file of its pair is hosted, when its version is due (flat_due), or its version is below
    FIRST_FLAT_VERSION."""
    found = stray_entries()
    flats = [name for name in found if FLAT_SIDE.fullmatch(name) and version_key(FIRST_FLAT_VERSION) is not None]
    strays = [f"site/downloads/{name}" for name in found if name not in flats]
    reasons = []
    if strays:
        reasons.append(f"{', '.join(strays)} {'is' if len(strays) == 1 else 'are'} hosted, but "
                       f"{'it is' if len(strays) == 1 else 'each is'} not SHA256SUMS, a hosted instructions file or a "
                       f"version-named zip or .zip.sha256 sidecar of a hosted family")
    for name in flats:
        flat_version = FLAT_SIDE.fullmatch(name).group(1)
        reasons.append(f"site/downloads/{name} is hosted, but "
                       + (f"no zip or .zip.sha256 sidecar of the pair of version {flat_version} is"
                          if flat_due(flat_version) else
                          f"version {flat_version} is below {FIRST_FLAT_VERSION}, the first version hosted with a "
                          f"flat zip"))
    if reasons:
        die("; ".join(reasons) + f", so check 9 of tools/check-release-links.py would fail; remove "
            f"{'it' if len(found) == 1 else 'each'} in the same pull request")
    entries = family_entries()
    if hosted is not None and is_paired(entries):
        # The paired layout: validate_pairs (run by rewrite before this) has already held every entry of either
        # family to the complete pairs the run leaves, so nothing is left to refuse here.
        return
    keep = None if hosted is None else f"cleanlanguage-plugin-{hosted}.zip"
    others = [f"site/downloads/{name}" for name in entries if name != keep]
    if not others:
        return
    leaves = (f"site/downloads/SHA256SUMS naming {keep}" if keep is not None else
              "no hosted zip, since site/downloads/SHA256SUMS is absent")
    message = (f"{', '.join(others)} {'is' if len(others) == 1 else 'are'} hosted, but this run leaves {leaves}, "
               f"so check 9 of tools/check-release-links.py would fail; remove {'it' if len(others) == 1 else 'each'} "
               f"in the same pull request")
    if f"site/downloads/cleanlanguage-plugin-{version}.zip" in others:
        message += (f", or, once {tag} is published, pass {flip_steps()}, with the zips of {tag} as the "
                    f"published ones")
    die(message)


def zip_header_rule(name: str) -> str:
    """The site/_headers rule the writer owns for a hosted zip, without its final LF."""
    return (f"/downloads/{name}\n"
            f"  Content-Type: application/zip\n"
            f'  Content-Disposition: attachment; filename="{name}"\n'
            f"  X-Robots-Tag: noindex\n"
            f"  Cache-Control: {LONG_CACHE}")


def sidecar_header_rule(name: str) -> str:
    """The site/_headers rule the writer owns for a hosted .zip.sha256 sidecar, without its final LF: text, noindex,
    and LONG_CACHE, since the version-named sidecar's bytes never change."""
    return (f"/downloads/{name}\n"
            f"  Content-Type: text/plain; charset=utf-8\n"
            f"  X-Robots-Tag: noindex\n"
            f"  Cache-Control: {LONG_CACHE}")


def sums_header_rule() -> str:
    """The site/_headers rule the writer owns for SHA256SUMS, without its final LF."""
    return (f"/downloads/SHA256SUMS\n"
            f"  Content-Type: text/plain; charset=utf-8\n"
            f"  X-Robots-Tag: noindex\n"
            f"  Cache-Control: {SHORT_CACHE}")


def owned_header_rules(version: str, versions: list[str] | None = None) -> list[str]:
    """The site/_headers rules the writer owns, each without its final LF: with versions (the hosted pairs, paired
    layout) a zip and a sidecar rule for each file of each pair and the SHA256SUMS rule; without it (plugin-only
    layout) the plugin zip rule of version and the SHA256SUMS rule, as before pairs were hosted. The files of a
    pair are those of hosted_names, so a version that is due (flat_due) has 6 rules."""
    if versions is None:
        return [zip_header_rule(f"cleanlanguage-plugin-{version}.zip"), sums_header_rule()]
    rules: list[str] = []
    for hosted in versions:
        for name in hosted_names(hosted):
            rules.append(sidecar_header_rule(name) if name.endswith(".sha256") else zip_header_rule(name))
    return rules + [sums_header_rule()]


def without_owned_rules(block: str, first: int) -> str:
    """The block, whose first line is line first of site/_headers, with each rule the writer owns removed, with the
    comment lines that belong to it (see owned_headers); an empty string when nothing is left. A header line (an
    indented line that is not a comment) that opens the block, before any first-column line, is refused (exit 2),
    naming its line: a blank line ends a rule, so that line sits under no URL pattern, as check 7 reads it. This is
    the writer's own reading of a block, not check 7's parser; header_check_problems runs check 7's own code on the
    text the run leaves."""
    rules: list[tuple[list[str], str | None]] = []
    comments: list[str] = []
    for number, line in enumerate(block.split("\n"), start=first):
        if line.strip().startswith("#") or not line.strip():
            comments.append(line)
        elif not line.startswith((" ", "\t")):
            rules.append((comments + [line], line))
            comments = []
        elif rules:
            rules[-1][0].extend(comments + [line])
            comments = []
        else:
            die(f"site/_headers line {number}: a header line opens a block, so it sits under no URL pattern; a blank "
                "line ends a rule, and no blank line may sit inside a rule")
    if comments:
        if rules:
            rules[-1][0].extend(comments)
        else:
            rules.append((comments, None))
    return "\n".join(line for lines, path in rules
                     if path is None or not OWNED_RULE_PATH.fullmatch(path) for line in lines)


def owned_headers(hosted: str | None, versions: list[str] | None = None) -> str | None:
    """The text of site/_headers with every rule the writer owns (OWNED_RULE_PATH) removed and, when hosted names a
    plugin version, the rules of the hosted files appended (owned_header_rules: with versions, a zip or sidecar rule
    for each file of each hosted pair and the SHA256SUMS rule; without them, the plugin zip rule and the SHA256SUMS
    rule), or None when the file already holds that text. A file that holds a carriage
    return, or that is not in blocks separated by 1 blank line, ending with 1 LF, is refused. The writer removes rules
    by its own reading of each block (without_owned_rules): a rule starts at any first-column line that is not a
    comment, wherever it sits in its block, and ends at the next such line or at the end of its block, since a blank
    line ends a rule, as check 7 reads it. A block whose first line that is not a comment is a header line, such as
    the header lines of a rule after a blank line inside it, is refused, naming that line, in --check mode as in a
    write, before check 7 runs, as check 7 refuses it. A run of comment lines belongs to the rule whose first line
    follows it (a run at the end of a block, to the rule before it) and is removed with an owned rule; a block left
    empty is removed. That reading is not check 7's parser: main also runs check 7's own code (header_check_problems)
    on the text the run leaves, with the files the run leaves hosted, and refuses the run when it reports a
    problem."""
    data = regular_bytes(SITE / "_headers")
    if data is None:
        die("site/_headers does not exist")
    try:
        text = data.decode("utf-8")
    except UnicodeError as error:
        die(f"site/_headers could not be read: {error}")
    # check 7 removes 1 carriage return before a line feed and the writer's block reading does not, so a file holding
    # any carriage return is refused before any line of it is read.
    if "\r" in text:
        die("site/_headers holds a carriage return; save it with LF line ends only, so the writer reads its lines as "
            "check 7 of tools/check-headers.py reads them")
    blocks = text[:-1].split("\n\n") if text.endswith("\n") else []
    if not blocks or any(not block or block.startswith("\n") or block.endswith("\n") for block in blocks):
        die("site/_headers is not in blocks separated by 1 blank line and ending with 1 LF")
    firsts = [1]
    for block in blocks[:-1]:
        firsts.append(firsts[-1] + block.count("\n") + 2)
    kept = [rest for rest in (without_owned_rules(block, first) for block, first in zip(blocks, firsts)) if rest]
    if hosted is not None:
        kept += owned_header_rules(hosted, versions)
    rewritten = "\n\n".join(kept) + "\n"
    return None if rewritten == text else rewritten


def load_header_check():
    """tools/check-headers.py of this writer's folder, read, compiled and run as a fresh module, as load_generator
    loads tools/build-site.py: the source is always read, so no cached bytecode stands in for it. A source that is not
    a regular file, or that cannot be read, compiled or run, or that defines no parse(), check() or hosted_files(), is
    refused (exit 2)."""
    path = TOOLS / "check-headers.py"
    try:
        info = os.lstat(path)
    except OSError as error:
        die(f"tools/check-headers.py could not be read: {error}")
    if not stat.S_ISREG(info.st_mode):
        die("tools/check-headers.py is not a regular file")
    try:
        source = path.read_bytes()
    except OSError as error:
        die(f"tools/check-headers.py could not be read: {error}")
    module = types.ModuleType("check_headers")
    module.__file__ = str(path)
    try:
        exec(compile(source, str(path), "exec", dont_inherit=True), module.__dict__)
    except (Exception, SystemExit) as error:
        die(f"tools/check-headers.py could not be loaded: {error!r}")
    for attribute in ("parse", "check", "hosted_files"):
        if not hasattr(module, attribute):
            die(f"tools/check-headers.py defines no {attribute}")
    return module


def header_check_problems(text: str, writes_sums: bool, written: set[str] | None = None) -> None:
    """Refuse (exit 2) unless check 7 of tools/check-headers.py, run as its main() runs it, by its own parse(),
    hosted_files() and check() (load_header_check), passes text, the site/_headers the run leaves, with the hosted set
    the run leaves: the names check 7's hosted_files() finds under this writer's site/downloads, as the files are
    there now, since the run removes none, SHA256SUMS when the run writes it (writes_sums), and each other
    site/downloads name the run writes (written, the .zip.sha256 sidecars of a run that hosts the pair). So a hosted zip
    that is missing, or that is a folder or any other entry that is not a regular file, refuses the run as it fails
    check 7. Each problem check 7 reports, and each stop of its parse or its listing (its die prints and raises
    SystemExit), is relayed in the writer's own message; a stop that prints nothing is relayed as such."""
    module = load_header_check()
    # check 7 lists the site/downloads beside the site/_headers it reads, so it is pointed at this writer's site.
    module.HEADERS = SITE / "_headers"
    # check 7's pair latch reads the writer's value, so the writer under test and the gate read 1 value.
    module.FIRST_PAIRED_VERSION = FIRST_PAIRED_VERSION
    # check 7 is given the writer's FIRST_FLAT_VERSION in the same way.
    module.FIRST_FLAT_VERSION = FIRST_FLAT_VERSION
    stderr = io.StringIO()
    try:
        with contextlib.redirect_stderr(stderr):
            entries = module.parse(text)
            names = (set(module.hosted_files()) | ({"SHA256SUMS"} if writes_sums else set())
                     | (written if written is not None else set()))
            problems = list(module.check(entries, names))
    except SystemExit:
        problems = [stderr.getvalue().strip() or "check 7 stopped with no message"]
    except Exception as error:
        die(f"check 7 of tools/check-headers.py could not be run: {error!r}")
    if problems:
        die("site/_headers, as this run would leave it, fails check 7 of tools/check-headers.py: "
            + "; ".join(problems))


def hosted_statics(text: str, hosted: str | None, versions: list[str] | None = None) -> str:
    """The text of site-src/site.json with every hosted entry of static_files (HOSTED_STATIC) removed and, when
    hosted names a plugin version, the hosted names appended, in the list's layout of 1 entry a line: with versions
    (the paired layout) every file of every pair (hosted_names, 6 for a version that is due) and
    downloads/SHA256SUMS, without it
    downloads/cleanlanguage-plugin-<hosted>.zip and downloads/SHA256SUMS as before pairs were hosted. A static_files
    list not in that layout is refused."""
    found = list(re.finditer(r'\n  "static_files": \[\n(.*?)\n  \]', text, re.S))
    if len(found) != 1:
        die(f"expected 1 static_files list in site-src/site.json, found {len(found)}")
    body = found[0].group(1)
    try:
        entries = json.loads("[" + body + "]")
    except ValueError as error:
        die(f"site-src/site.json static_files could not be read: {error}")
    layout = ",\n".join("    " + json.dumps(entry) for entry in entries)
    if not all(isinstance(entry, str) for entry in entries) or layout != body:
        die("site-src/site.json static_files is not a list of file paths, 1 a line")
    kept = [entry for entry in entries if not HOSTED_STATIC.fullmatch(entry)]
    if hosted is not None and versions is not None:
        kept += [f"downloads/{name}" for version in versions for name in hosted_names(version)]
        kept += ["downloads/SHA256SUMS"]
    elif hosted is not None:
        kept += [f"downloads/cleanlanguage-plugin-{hosted}.zip", "downloads/SHA256SUMS"]
    start, end = found[0].span(1)
    return text[:start] + ",\n".join("    " + json.dumps(entry) for entry in kept) + text[end:]


def rewrite(version: str, tag: str, checksum: str, date: str,
            plugin_checksum: str | None = None, flat_checksum: str | None = None) -> dict[Path, str | bytes]:
    base = f"https://github.com/{REPO_SLUG}/releases/download/{tag}"
    zip_url = f"{base}/cleanlanguage-{version}.zip"
    sum_url = f"{zip_url}.sha256"

    # With plugin_checksum the hosted plugin side names this release; without it, the version the committed
    # site/downloads/SHA256SUMS names, or nothing while that file is absent. The committed file is read and
    # validated on both paths, so a SHA256SUMS that hosted_version refuses is refused with plugin_checksum too.
    sums = hosted_sums()
    committed = None if sums is None else sums.group(4)
    entries = family_entries()
    # versions: the hosted pairs of the paired layout, or None in the plugin-only layout kept from before pairs were
    # hosted. Every published flip (--plugin-checksum) hosts the complete pair of this release: the published skill
    # zip must be committed beside the plugin zip (check_hosted_skill), so a flip always leaves the paired layout,
    # and the plugin-only layout survives only through keeping runs of a tree hosted before pairs were (is_paired
    # False on such a run).
    versions: list[str] | None = None
    if plugin_checksum is not None:
        check_hosted_plugin(version, plugin_checksum)
        hosted = version
        check_hosted_skill(version, checksum)
        # A version that is due (flat_due) is hosted with its flat zip, held to flat_checksum; for any other version
        # flat_checksum is refused.
        check_hosted_flat(version, flat_checksum)
        versions = validate_pairs(version, entries, flip=True)
    else:
        hosted = committed
        # check 9 of tools/check-release-links.py holds the skill line of a committed SHA256SUMS, once release.json
        # holds a published checksum, to the SKILL.md version (this run's version) and that checksum. Without
        # --plugin-checksum the file is kept as it is, so a run whose kept skill line breaks that rule is refused.
        if sums is not None and checksum != PLACEHOLDER and (sums.group(2) != version or sums.group(1) != checksum):
            die(f"site/downloads/SHA256SUMS names the skill zip of version {sums.group(2)} with the digest "
                f"{sums.group(1)}, but this run publishes version {version} with the checksum {checksum}; pass "
                f"{flip_steps()}, with the zips of {tag} under site/downloads/ as the published ones, so "
                f"SHA256SUMS names this release")
        # The pre-tag window: while release.json holds the zero placeholder, the hosted plugin side is the previous
        # release's, so check 9 and the live gate hold the hosted version below the SKILL.md version (this run's
        # version). A committed SHA256SUMS that names this version or a later one is refused. main refuses a
        # --version that version_key cannot read, so only a direct call brings one here, where it is not compared; a
        # committed version that version_key cannot read (a component longer than int() reads) cannot be shown below
        # it, so it is refused.
        if (sums is not None and checksum == PLACEHOLDER and version_key(version) is not None
                and (version_key(committed) is None or version_key(committed) >= version_key(version))):
            die(f"site/downloads/SHA256SUMS names the plugin zip of version {sums.group(4)}, but this run writes the "
                f"zero placeholder for version {version}; while release.json holds the zero placeholder, the hosted "
                f"version must be below the release version, so SHA256SUMS can name no unpublished release")
        # From FIRST_PAIRED_VERSION the site hosts a release pair, in the pre-tag window as in the published state,
        # so a run that would keep the unhosted layout at or above the latch is refused, whatever checksum it
        # writes: check 9 fails that layout there in every state. Below FIRST_PAIRED_VERSION the layout stays valid.
        if sums is None and not below_first_paired(version):
            die(f"site/downloads/SHA256SUMS is absent, but this run leaves version {version} current; from version "
                f"{FIRST_PAIRED_VERSION} the site hosts a release pair under site/downloads/, in the pre-tag window "
                f"as in the published state, so check 9 of tools/check-release-links.py would fail; restore the "
                f"previously hosted files, or pass {flip_steps()}")
        # The kept zips are held to the digests their kept lines and sidecars give, in --check mode as in a write,
        # before any write, as --plugin-checksum holds the zip it names. A kept paired layout is held whole
        # (validate_pairs); the kept plugin-only layout is held as before, and only while the hosted version is
        # below FIRST_PAIRED_VERSION and --version is not above it, in the pre-tag window as in the published state,
        # so no run can keep a hosted side rolled back to the plugin-only layout at or above the latch, and no run
        # whose --version is above the latch can keep that layout at all.
        if sums is not None:
            if is_paired(entries):
                versions = validate_pairs(committed, entries, flip=False,
                                          skill_sum=sums.group(1), plugin_sum=sums.group(3))
            else:
                if not below_first_paired(committed):
                    die(f"site/downloads hosts only the plugin zip of version {committed} (the plugin-only layout); "
                        f"from version {FIRST_PAIRED_VERSION} a hosted version is a complete pair, in the pre-tag "
                        f"window as in the published state, so check 9 of tools/check-release-links.py would fail; "
                        f"host the complete pair of version {committed}, or pass {flip_steps()}")
                if above_first_paired(version):
                    die(f"site/downloads hosts only the plugin zip of version {committed} (the plugin-only layout), "
                        f"but this run leaves version {version} current; above version {FIRST_PAIRED_VERSION} the "
                        f"site hosts a release pair in every state, so check 9 of tools/check-release-links.py "
                        f"would fail; restore the previously hosted files, or pass {flip_steps()}")
                check_kept_plugin(committed, sums.group(3))
    planned: dict[Path, str | bytes] = {SITE / "_redirects": redirects_body(zip_url, sum_url, hosted,
                                                                            versions is not None,
                                                                            checksum == PLACEHOLDER)}
    release = {"version": version, "tag": tag, "checksum": checksum}
    planned[REPO_ROOT / "site-src" / "release.json"] = json.dumps(release, indent=2) + "\n"
    planned[REPO_ROOT / "INSTALL.md"] = install_doc(version)
    # site/_headers is planned only when its owned rules change, as site-src/site.json is only when it changes. The
    # writer removes owned rules by its own block reading (owned_headers), refusing a file that holds a carriage
    # return or a block that a header line opens; main then runs check 7's own code on the text the run leaves,
    # planned or committed, before any write.
    headers = owned_headers(hosted, versions)
    if headers is not None:
        planned[SITE / "_headers"] = headers
    if plugin_checksum is not None:
        planned[SITE / "downloads" / "SHA256SUMS"] = (f"{checksum}  cleanlanguage-{version}.zip\n"
                                                      f"{plugin_checksum}  cleanlanguage-plugin-{version}.zip\n")
        if versions is not None:
            # The 2 sidecars of the hosted pair, each byte-equal to the published manifest of its zip.
            planned[SITE / "downloads" / f"cleanlanguage-{version}.zip.sha256"] = (
                f"{checksum}  cleanlanguage-{version}.zip\n")
            planned[SITE / "downloads" / f"cleanlanguage-plugin-{version}.zip.sha256"] = (
                f"{plugin_checksum}  cleanlanguage-plugin-{version}.zip\n")
            if flat_checksum is not None:
                # The sidecar of the flat zip, in the same form; SHA256SUMS stays the 2 lines above.
                planned[SITE / "downloads" / f"cleanlanguage-flat-{version}.zip.sha256"] = (
                    f"{flat_checksum}  cleanlanguage-flat-{version}.zip\n")
    planned.update(site_pages(release, date, hosted, versions))
    return planned


def install_doc(version: str) -> bytes:
    """INSTALL.md with the release number of its sentence on what the plugin install command installs
    (PLUGIN_SENTENCE) set to version, and every other byte kept. An INSTALL.md that is missing, is not UTF-8 or does
    not carry the sentence exactly once is refused (exit 2), in --check mode as in a write: check 10 of
    tools/check-release-links.py fails such a file, and the writer does not guess where the sentence belongs."""
    data = regular_bytes(REPO_ROOT / "INSTALL.md")
    if data is None:
        die("INSTALL.md could not be read: it does not exist")
    try:
        text = data.decode("utf-8")
    except UnicodeError as error:
        die(f"INSTALL.md could not be read: {error}")
    found = list(PLUGIN_SENTENCE.finditer(text))
    if len(found) != 1:
        die(f"INSTALL.md carries {len(found)} sentences on the release that the plugin install command installs, not "
            f"1, so check 10 of tools/check-release-links.py would fail; it must carry this sentence once: The install "
            f"command installs the plugin from the exact commit of release {version} that the shared marketplace "
            f"names, so the installed copy matches that release.")
    return (text[:found[0].start(1)] + version + text[found[0].end(1):]).encode("utf-8")


def load_generator():
    """tools/build-site.py, read, compiled and run as a fresh module. The source is always read, so no cached bytecode
    stands in for it; a source that is not a regular file, or that cannot be read, compiled or run, or that defines no
    build(), BuildError or Unreadable, is refused (exit 2)."""
    path = REPO_ROOT / "tools" / "build-site.py"
    try:
        info = os.lstat(path)
    except OSError as error:
        die(f"tools/build-site.py could not be read: {error}")
    if not stat.S_ISREG(info.st_mode):
        die("tools/build-site.py is not a regular file")
    try:
        source = path.read_bytes()
    except OSError as error:
        die(f"tools/build-site.py could not be read: {error}")
    module = types.ModuleType("build_site")
    module.__file__ = str(path)
    try:
        exec(compile(source, str(path), "exec", dont_inherit=True), module.__dict__)
    except (Exception, SystemExit) as error:
        die(f"tools/build-site.py could not be loaded: {error!r}")
    for attribute in ("build", "BuildError", "Unreadable"):
        if not hasattr(module, attribute):
            die(f"tools/build-site.py defines no {attribute}")
    return module


def output_name(page: dict) -> str:
    return page["path"] if page["path"].endswith(".html") else page["path"] + "index.html"


def page_names(config: object) -> list[tuple[object, str, bool]]:
    """The id, the output file (output_name) and whether it is noindex, of each page entry of config, the parsed
    site-src/site.json, in their order. A file that is not an object, a pages member that is absent or not a list,
    an entry that is not an object and a path that is absent or not a string are each refused with a ValueError;
    the last 2 refusals name the entry by its position counted from 1, in the words of page_entry_problems() of
    tools/build-site.py: site_pages() reads these members before it calls build(), so without this a path that is
    not a string would end the writer with a traceback. site_pages() reports the ValueError (exit 2). The id is
    passed on as found, None when it is absent, and an empty path as the home page's: build() refuses an entry with
    no id that is a nonempty string, and 2 entries with 1 path, before site_pages() uses a name."""
    if not isinstance(config, dict):
        raise ValueError("it is not a JSON object")
    pages = config.get("pages")
    if not isinstance(pages, list):
        raise ValueError("it has no pages member that is a list")
    names = []
    for number, page in enumerate(pages, start=1):
        if not isinstance(page, dict):
            raise ValueError(f"pages: the entry at position {number} is not an object")
        if not isinstance(page.get("path"), str):
            raise ValueError(f"pages: the entry at position {number} has no path that is a string (found "
                             f"{page.get('path')!r})")
        names.append((page.get("id"), output_name(page), bool(page.get("noindex"))))
    return names


def unique_members(pairs: list[tuple[str, object]]) -> dict:
    """The object that site-src/site.json writes as pairs, refusing a member name written twice in it, as
    unique_members() of tools/build-site.py does for the file it reads itself: json.loads() keeps the last of 2
    members with 1 name, and site_pages() gives build() the parsed file, so build() does not read the file and its
    own refusal does not run. The ValueError is json.loads()'s to pass on; site_pages() reports it (exit 2)."""
    found: dict = {}
    for name, value in pairs:
        if name in found:
            raise ValueError(f"the member name {name!r} appears twice in 1 object")
        found[name] = value
    return found


def site_pages(release: dict, date: str, hosted: str | None = None,
               versions: list[str] | None = None) -> dict[Path, str | bytes]:
    """The generated pages with this release's values, and site.json with the hosted entries of static_files (every
    file of every hosted pair, or the plugin zip of the plugin-only layout, and SHA256SUMS) set for hosted
    (hosted_statics) and restamped for each page that changes.

    A page changes when its regenerated output differs from the committed file. Only an
    indexable page carries a modified date, so a noindex page is regenerated but never stamped.
    """
    module = load_generator()
    site_json = REPO_ROOT / "site-src" / "site.json"
    data = regular_bytes(site_json)
    if data is None:
        die("site-src/site.json could not be read: it does not exist")
    try:
        original = data.decode("utf-8")
        names = page_names(json.loads(original, object_pairs_hook=unique_members))
    except (OSError, UnicodeError, ValueError, KeyError, TypeError) as error:
        die(f"site-src/site.json could not be read: {error}")
    except RecursionError:
        # json.loads() calls itself for each list or object inside another, so a file nested deeply enough ends
        # in a RecursionError, which is no ValueError. The 2 later calls read the same nesting.
        die("site-src/site.json could not be read: it is nested too deeply")
    planned: dict[Path, str | bytes] = {}
    statics = hosted_statics(original, hosted, versions)
    try:
        out, outputs, _ = module.build(REPO_ROOT, release=release,
                                       config=json.loads(statics, object_pairs_hook=unique_members))
        text = statics
        for page_id, name, noindex in names:
            path = REPO_ROOT / out / name
            current = regular_bytes(path)
            if not noindex and outputs[name] != current:
                text = stamp_modified(text, page_id, date)
        if text != statics:
            out, outputs, _ = module.build(REPO_ROOT, release=release,
                                           config=json.loads(text, object_pairs_hook=unique_members))
        if text != original:
            planned[site_json] = text
    except (module.BuildError, module.Unreadable) as error:
        # The text of a refusal of tools/build-site.py can hold a file name or a value of an input, so it is
        # written as 1 line of ASCII: a backslash, a line break and each character outside ASCII as an escape.
        die("the site pages could not be regenerated: " + str(error).encode("unicode_escape").decode("ascii"))
    planned.update({REPO_ROOT / out / name: data for name, data in outputs.items()})
    return planned


def valid_checksum(raw: str, option: str) -> str:
    """The checksum given as raw, its first word, refused unless it is a 64 character lower-case SHA-256 that is the
    zero placeholder or not close to it; option, empty or the option name and a space, leads each refusal."""
    checksum = raw.strip().split()[0] if raw.strip() else ""
    if not SHA256.match(checksum):
        die(f"{option}{raw!r} is not a 64 character lower-case SHA-256")
    if checksum != PLACEHOLDER and checksum.count("0") >= NEAR_PLACEHOLDER_ZEROS:
        die(
            f"{option}{checksum} is not the zero placeholder but has {checksum.count('0')} of its 64 digits 0, such "
            "as a mistyped placeholder; pass the zero placeholder until the release is published, and after that, "
            f"{flip_steps()}"
        )
    return checksum


def main() -> int:
    parser = argparse.ArgumentParser(description="Point the site at a release.")
    parser.add_argument("--version", required=True, help="release version, for example 1.0.12")
    parser.add_argument("--tag", default=None, help="release tag; defaults to v<version>")
    parser.add_argument("--checksum", required=True, help="SHA-256 of the version-named zip")
    parser.add_argument(
        "--date",
        required=True,
        help="date to stamp as modified on the pages this run changes, YYYY-MM-DD",
    )
    parser.add_argument(
        "--plugin-checksum",
        default=None,
        help="SHA-256 of the version-named plugin zip, once the release's skill and plugin zips are committed under "
             "site/downloads/",
    )
    parser.add_argument(
        "--flat-checksum",
        default=None,
        help="SHA-256 of the version-named flat zip, taken only with --plugin-checksum and only for a version that "
             "is not below FIRST_FLAT_VERSION, for none while that is empty",
    )
    parser.add_argument("--check", action="store_true", help="report changes without writing")
    args = parser.parse_args()

    # --version and --date are checked with re.fullmatch, since a $ anchor admits a final LF.
    if not re.fullmatch(r"[0-9][0-9.]*", args.version):
        die(f"{args.version!r} is not a version number")
    # A --version that version_key cannot read is refused before rewrite reads or plans anything: the bound of the
    # pre-tag window compares it with the hosted version, and SHA256SUMS and the hosted names spell a version in
    # canonical form only.
    if version_key(args.version) is None:
        die(f"{args.version!r} is not X.Y.Z in canonical form: 3 numbers that int() reads, none with a leading zero")
    checksum = valid_checksum(args.checksum, "")
    plugin_checksum = None
    if args.plugin_checksum is not None:
        plugin_checksum = valid_checksum(args.plugin_checksum, "--plugin-checksum ")
        if checksum == PLACEHOLDER:
            die("--plugin-checksum is refused while --checksum is the zero placeholder; the plugin side keeps the "
                "version that site/downloads/SHA256SUMS names until the release is published")
    flat_checksum = None
    if args.flat_checksum is not None:
        flat_checksum = valid_checksum(args.flat_checksum, "--flat-checksum ")
        if plugin_checksum is None:
            die("--flat-checksum is refused without --plugin-checksum; a run that keeps the hosted version writes no "
                ".zip.sha256 sidecar")
    # re.ASCII limits \d to 0-9; without it \d matches a digit of any script, such as U+0664.
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.date, re.ASCII):
        die(f"{args.date!r} is not a YYYY-MM-DD date")
    try:
        dt.date.fromisoformat(args.date)
    except ValueError:
        die(f"{args.date!r} is not a real calendar date")
    tag = args.tag or f"v{args.version}"

    planned = rewrite(args.version, tag, checksum, args.date, plugin_checksum, flat_checksum)

    # Every planned path is read (regular_bytes) before any is written, so a path that is a link, a folder or any
    # other entry that is not a regular file, or that is reached through such a folder, refuses the whole run (exit
    # 2), in --check mode as in a write. In a write, each changed output is then checked to take the write
    # (writable_or_die) before the first write, so a run refused by any of these checks writes nothing. An I/O
    # failure during a write itself, such as a full disk, is refused (exit 2) but can leave earlier outputs written.
    changed = []
    writes = []
    for path, new_text in planned.items():
        new_bytes = new_text if isinstance(new_text, bytes) else new_text.encode("utf-8")
        current = regular_bytes(path)
        if current != new_bytes:
            changed.append(path.relative_to(REPO_ROOT).as_posix())
            writes.append((path, new_bytes))
    # Every site/downloads entry that check 9 fails (a stray cleanlanguage name in any layout, any family entry
    # while nothing is hosted, and, in the plugin-only layout, a family entry other than the hosted zip) refuses the
    # run here, after the planned paths are read and before any write, in --check mode as in a write.
    refuse_other_entries(args.version, tag, args.version if plugin_checksum is not None else hosted_version())
    # check 7's own code then runs on the site/_headers the run leaves, planned or committed, with the files the run
    # leaves hosted (header_check_problems): after the plugin entries, so an entry check 9 fails is named as that
    # refusal names it, and before any write, in --check mode as in a write.
    headers_path = SITE / "_headers"
    header_check_problems(planned[headers_path] if headers_path in planned else
                          regular_bytes(headers_path).decode("utf-8"), SITE / "downloads" / "SHA256SUMS" in planned,
                          {path.name for path in planned
                           if path.parent == SITE / "downloads" and path.name != "SHA256SUMS"})
    if not args.check:
        for path, _ in writes:
            writable_or_die(path)
        for path, new_bytes in writes:
            write_regular(path, new_bytes)

    if not changed:
        print(f"The site already points at {tag}; nothing to change.")
        return 0

    verb = "would change" if args.check else "updated"
    print(f"{verb} for {tag}:")
    for name in changed:
        print(f"  {name}")
    return 1 if args.check else 0


if __name__ == "__main__":
    sys.exit(main())
