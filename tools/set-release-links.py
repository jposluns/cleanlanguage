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
  version-named assets, the fixed redirects kept since promotion (the old
  download names, ``/privacy`` and the old icon paths), and the 22 logo files
  that the site stopped serving with the move to baseline 1.13.0, whose copy
  holds only the logos the pages load (``DROPPED_LOGOS``), each sent to the
  full-colour logo of its own project, so a release never drops them.
* ``site-src/release.json``: the version, tag and checksum that every version
  string of the generated pages comes from.
* The generated pages under ``site/``, regenerated in-process by
  ``tools/build-site.py`` with those values: the download blocks of the install
  and verify pages, their version labels, the displayed checksum and the
  version named beside it, the file names in the hash commands, the install
  page's example file name, and any other page that shows a release value.
* ``site-src/site.json``: the ``modified`` date of every indexable page whose
  output this run changes, set to ``--date``, so the regenerated page carries
  that ``article:modified_time`` and JSON-LD ``dateModified`` and the
  page-metadata gate still passes on the pull request this rewrite feeds.
  ``site/sitemap.xml`` is regenerated separately by
  ``tools/generate-sitemap.py``; this writer does not edit it.
* The hosted plugin side: the plugin latest line of ``site/_redirects``
  (``/downloads/cleanlanguage-plugin-latest.zip`` sent with 302 to
  ``/downloads/cleanlanguage-plugin-<v>.zip``), the 2 hosted names
  (``downloads/cleanlanguage-plugin-<v>.zip`` and ``downloads/SHA256SUMS``)
  in ``static_files`` of ``site-src/site.json``, the 2 exact-path
  ``site/_headers`` rules it owns (the plugin zip, with a long immutable
  cache, and ``SHA256SUMS``, with a short cache; owned_header_rules), and
  ``site/downloads/SHA256SUMS``. With ``--plugin-checksum`` they name this
  release: ``site/downloads/cleanlanguage-plugin-<version>.zip`` must exist
  and hash to that value, and ``SHA256SUMS`` is written as 2 lines in
  sha256sum form, the skill zip line (``--checksum``) first, then the
  plugin zip line. Without it they keep the version that the committed
  ``site/downloads/SHA256SUMS`` names, and ``SHA256SUMS`` is left as it is;
  while that file is absent nothing is hosted, and the writer writes none
  of them. With a published ``--checksum`` (not the zero placeholder) and
  no ``--plugin-checksum``, a committed ``SHA256SUMS`` whose skill line does
  not name ``--version`` with the digest ``--checksum`` is refused (exit 2)
  before any write, naming ``--plugin-checksum``: the release-link check
  (check 9 of ``tools/check-release-links.py``) holds that line to the
  SKILL.md version and the published checksum in the published state, so
  such a run would leave a tree that check fails. The writer neither adds nor removes a zip under
  ``site/downloads/``: a run is refused (exit 2) before any write, in
  ``--check`` mode as in a write, while ``site/downloads`` holds any entry
  whose name starts with ``cleanlanguage-plugin`` other than the zip of the
  version the run leaves hosted (with ``--plugin-checksum``, the zip of
  ``--version``; without it, the zip the committed ``SHA256SUMS`` names, or
  none while that file is absent), since check 9 fails each such entry. The
  message names each entry and says to remove it in the same pull request,
  so the post-release flip commits the published plugin zip and removes the
  previous version's zip in 1 pass. With the zero placeholder (the pre-tag
  window) and no ``--plugin-checksum``, a committed ``SHA256SUMS`` that names
  ``--version`` or a later version is refused (exit 2) before any write, in
  ``--check`` mode as in a write: check 9 and the live gate hold the hosted
  version below the SKILL.md version in that window; a committed version
  with a component of more digits than ``int()`` reads cannot be shown below,
  so it is refused there too (version_key). In that window the
  hosted plugin zip and ``SHA256SUMS`` are bound only to each other and to
  that bound: no gate binds them to a published release, since no gh call
  is made.

The stable ``cleanlanguage.zip`` is deliberately not linked from the site. It
exists as an always-latest URL to share by hand; the site serves version-named
files so repeat downloads stay distinguishable in a Downloads folder.

Usage
-----

    tools/set-release-links.py --version 1.0.12 --checksum <sha256> --date 2026-09-01

``--tag`` defaults to ``v<version>``. ``--check`` reports what would change and
exits non-zero if anything would, without writing. ``--checksum`` is the zero
placeholder until the release is published, and the published checksum after
that, with, when a plugin zip is hosted, ``--plugin-checksum``, the published
plugin zip committed and the previous version's zip removed, in 1 pass (the
post-release flip); a checksum other than the placeholder with 56 or more of its 64 digits 0,
such as a mistyped placeholder, is refused (exit 2). ``--plugin-checksum``,
the SHA-256 of ``cleanlanguage-plugin-<version>.zip``, is validated as
``--checksum`` is; it is refused (exit 2) while ``--checksum`` is the zero
placeholder, since the plugin side keeps the previously hosted version until
the release is published, and when the hosted plugin zip for the version is
missing, is not a regular file, or hashes to another value. Without
``--plugin-checksum`` the run keeps the committed ``SHA256SUMS``, and the
plugin zip it names is held to its plugin line: a zip there that is a
regular file and hashes to another value is refused (exit 2), in
``--check`` mode as in a write, before any write. A committed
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
files check 7 finds under ``site/downloads`` (the run removes none), and
``SHA256SUMS`` when the run writes it; any problem it reports, such as a
hosted zip that is missing or not a regular file, or a module that cannot be
loaded, refuses the run (exit 2). Every
file the writer reads or writes (each planned output, ``site-src/site.json``,
``SHA256SUMS`` and the hosted plugin zip) is checked with ``os.lstat``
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


def die(message: str) -> None:
    print(f"set-release-links: {message}", file=sys.stderr)
    raise SystemExit(2)


def _load_sibling(name: str, needs: tuple[str, ...]):
    """Load tools/<name>.py by its explicit path, leaving sys.path unchanged.

    The source is always read, compiled and run as a fresh module, so no cached
    bytecode stands in for it. The module is in sys.modules under name while it
    runs, and is removed from it when the load fails. A source that is not a
    regular file, or that cannot be read, compiled or run, or that lacks any
    name in needs, is refused (exit 2).
    """
    path = TOOLS / f"{name}.py"
    try:
        info = os.lstat(path)
    except OSError as error:
        die(f"tools/{path.name} could not be read: {error}")
    if not stat.S_ISREG(info.st_mode):
        die(f"tools/{path.name} is not a regular file")
    try:
        source = path.read_bytes()
    except OSError as error:
        die(f"tools/{path.name} could not be read: {error}")
    module = types.ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    try:
        exec(compile(source, str(path), "exec", dont_inherit=True), module.__dict__)
    except (Exception, SystemExit) as error:
        sys.modules.pop(name, None)
        die(f"tools/{path.name} could not be loaded: {error!r}")
    for attribute in needs:
        if not hasattr(module, attribute):
            sys.modules.pop(name, None)
            die(f"tools/{path.name} defines no {attribute}")
    return module


# The release asset names, from their one definition, loaded by explicit path so sys.path never names the tools folder.
release_assets = _load_sibling("release_assets", ("SKILL_STEM", "PLUGIN_STEM", "ZIP_SUFFIX", "SUM_SUFFIX",
                                                  "SUMS_NAME", "LATEST_NAME", "zip_regex", "skill_zip", "plugin_zip",
                                                  "sums_names", "VERSION"))
SKILL_STEM = release_assets.SKILL_STEM
PLUGIN_STEM = release_assets.PLUGIN_STEM
ZIP_SUFFIX = release_assets.ZIP_SUFFIX
SUM_SUFFIX = release_assets.SUM_SUFFIX
SUMS_NAME = release_assets.SUMS_NAME
# SUMS_LINES below reads the skill zip line first: refuse to run if the shared definition (sums_names) orders the
# sums file otherwise, so the order has one source and a change to it fails here rather than misreading a digest.
# 2 checks. First, a proof from the stems alone that holds at every version: each zip name is its stem, a hyphen,
# the version (which begins with an ASCII digit in every grammar that reads it) and the same suffix, so the byte order
# of the 2 names is decided inside the 2 stems and their hyphens, or, where one of those is a prefix of the other, by
# the next byte of the longer against a digit; the proof holds only when that byte is no digit and puts the skill zip
# first (today the hyphen of the skill stem meets p, 0x70, after every digit), so a plugin stem of the skill stem, a
# hyphen and a digit, such as one ending -9999, fails here. Second, sums_names itself at a sample of 126 versions
# (every leading digit and 1 to 3 digits per field). The second check is a sample only: a sums_names, or a name
# builder other than stem, hyphen, version and suffix, that orders the file otherwise only at a version outside it
# passes here; this writer checks the order again at the version it writes (rewrite), and the checkers that read
# the file do not.
SUMS_ORDER_VERSIONS = tuple(f"{major}.{minor}.{patch}" for major in (*map(str, range(10)), "10", "99", "100", "999")
                            for minor in ("0", "9", "10") for patch in ("0", "9", "10"))


def _skill_zip_first_at_every_version(skill_stem: object, plugin_stem: object) -> bool:
    """True when the skill zip name sorts before the plugin zip name, bytewise, at every version that begins with an
    ASCII digit, decided from the 2 stems alone."""
    if not isinstance(skill_stem, str) or not isinstance(plugin_stem, str):
        return False
    skill = (skill_stem + "-").encode("utf-8", "surrogatepass")
    plugin = (plugin_stem + "-").encode("utf-8", "surrogatepass")
    for skill_byte, plugin_byte in zip(skill, plugin):
        if skill_byte != plugin_byte:
            return skill_byte < plugin_byte
    if len(skill) < len(plugin):
        return plugin[len(skill)] > 0x39
    if len(skill) > len(plugin):
        return skill[len(plugin)] < 0x30
    return False


if not _skill_zip_first_at_every_version(release_assets.SKILL_STEM, release_assets.PLUGIN_STEM) or any(
        release_assets.sums_names(v) != (release_assets.skill_zip(v), release_assets.plugin_zip(v))
        for v in SUMS_ORDER_VERSIONS):
    die(f"tools/release_assets.py orders {SUMS_NAME} other than the skill zip line first")
LATEST_NAME = release_assets.LATEST_NAME

SHA256 = re.compile(r"^[0-9a-f]{64}$")
# The zero placeholder a version bump passes until the release is published. A checksum other than it with at least
# NEAR_PLACEHOLDER_ZEROS 0 digits of its 64, such as a mistyped placeholder, is refused, as tools/build-site.py
# and tools/check-release-links.py refuse it; a real SHA-256 has that many with a probability of about 10^-58.
PLACEHOLDER = "0" * 64
NEAR_PLACEHOLDER_ZEROS = 56
# site/downloads/SHA256SUMS, the record of the hosted plugin version and checksum: 2 lines in sha256sum form, the skill
# zip line first and then the plugin zip line (their LC_ALL=C name order), both naming the 1 hosted version.
SUMS_LINES = re.compile(r"([0-9a-f]{64})  " + release_assets.zip_regex(SKILL_STEM, r"([0-9]+\.[0-9]+\.[0-9]+)")
                        + r"\n" r"([0-9a-f]{64})  "
                        + release_assets.zip_regex(PLUGIN_STEM, r"([0-9]+\.[0-9]+\.[0-9]+)") + r"\n")
PLUGIN_LATEST = f"/downloads/{PLUGIN_STEM}-{LATEST_NAME}{ZIP_SUFFIX}"
# The Cache-Control values of the 2 site/_headers rules the writer owns (owned_header_rules): a year and immutable for
# the version-named plugin zip, whose bytes never change, and 5 minutes for SHA256SUMS, which each release rewrites.
LONG_CACHE = "public, max-age=31536000, immutable"
SHORT_CACHE = "public, max-age=300"
# The path line of a site/_headers rule the writer owns: SHA256SUMS, or any name that starts cleanlanguage-plugin, the
# names OWNED_PATTERN of tools/check-headers.py fails while their file is not hosted, so a rule for a version no longer
# hosted, or for the unversioned cleanlanguage-plugin.zip, is removed with the rest. A path line holds no line feed.
OWNED_RULE_PATH = re.compile(r"/downloads/(?:" + re.escape(SUMS_NAME) + "|" + re.escape(PLUGIN_STEM) + r".*)")
# The static_files entries of the hosted plugin side, in site-src/site.json: the same names under downloads/, and with
# re.S also such a cleanlanguage-plugin entry that holds a line feed, so the writer removes it too.
HOSTED_STATIC = re.compile(r"downloads/(?:" + re.escape(SUMS_NAME) + "|" + re.escape(PLUGIN_STEM) + r".*)", re.S)
# The logo files under /assets/baseline/logos/ that the site served at baseline 1.11.4 and stopped serving with the
# move to baseline 1.13.0, whose copy holds only the logos the pages load (LOGOS in tools/check-baseline-pin.py). Each
# is redirected (301) to the full-colour logo of its own project, <key>.svg, which the pages still load, so an outside
# link to it still answers.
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


def version_key(version: str) -> tuple[int, int, int] | None:
    """The X.Y.Z version as a tuple of 3 ints, so versions compare in 1 way, or None when it is not X.Y.Z or when a
    component has more digits than int() reads (the interpreter's digit limit, 4,300 by default), so no caller can
    raise there; every caller treats None as a version it cannot compare. tools/set-release-links.py,
    tools/check-release-links.py and tools/check-release-checksum-live.py carry this function with the same text;
    tools/test-release-links.py holds the 3 equal."""
    match = re.fullmatch(r"([0-9]+)\.([0-9]+)\.([0-9]+)", version)
    if match is None:
        return None
    try:
        return int(match.group(1)), int(match.group(2)), int(match.group(3))
    except ValueError:
        return None


def flip_steps() -> str:
    """The steps of the post-release flip, which every piece of flip, publish or pin advice names by calling this:
    the published release checksum (--checksum) and, when a plugin zip is hosted, --plugin-checksum with the
    published plugin zip committed and the previous version's zip removed, in 1 pass. tools/set-release-links.py,
    tools/check-release-links.py, tools/check-release-checksum-live.py and tools/build-site.py each carry it with
    the same name and output, for the reason the FLIP_ADVICE_TOOLS comment of tools/test-release-links.py gives;
    that file pins its output in each and holds every advice site of the 4 to a call of it."""
    return ("the published release checksum (--checksum) and, when a plugin zip is hosted, --plugin-checksum with the "
            "published plugin zip committed and the previous version's zip removed, in 1 pass")


def redirects_body(zip_url: str, sum_url: str, hosted: str | None = None) -> str:
    """The text of site/_redirects; with hosted, a plugin version, it also holds the plugin latest line for it."""
    dropped = "".join(f"/assets/baseline/logos/{name} /assets/baseline/logos/{target} 301\n"
                      for name, target in DROPPED_LOGOS.items())
    plugin = f"{PLUGIN_LATEST} /downloads/{PLUGIN_STEM}-{hosted}{ZIP_SUFFIX} 302\n" if hosted is not None else ""
    return (
        f"/claude/download {zip_url} 302\n"
        f"/download {zip_url} 302\n"
        f"/download/checksum {sum_url} 302\n"
        f"/downloads/cleanlanguage-instructions.txt /downloads/cleanlanguage-instructions-11k.md 301\n"
        f"/downloads/clean-language-instructions.txt /downloads/cleanlanguage-instructions-11k.md 301\n"
        f"/downloads/cleanlanguage-short.md /downloads/cleanlanguage-instructions-11k.md 301\n"
        f"/downloads/cleanlanguage.md /downloads/cleanlanguage-instructions.md 302\n"
        f"/downloads/cleanlanguage-29k.md /downloads/cleanlanguage-instructions-29k.md 302\n"
        f"/downloads/cleanlanguage-11k.md /downloads/cleanlanguage-instructions-11k.md 302\n"
        f"/downloads/cleanlanguage-8k.md /downloads/cleanlanguage-instructions-8k.md 302\n"
        f"{plugin}"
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
    data = regular_bytes(SITE / "downloads" / SUMS_NAME)
    if data is None:
        return None
    try:
        match = SUMS_LINES.fullmatch(data.decode("ascii"))
    except UnicodeError:
        match = None
    if match is None or match.group(2) != match.group(4):
        die(f"site/downloads/{SUMS_NAME} is not 2 lines in sha256sum form, the skill zip line and then the plugin zip "
            "line, naming 1 version")
    return match


def check_hosted_plugin(version: str, plugin_checksum: str) -> None:
    """Refuse unless site/downloads/cleanlanguage-plugin-<version>.zip is a regular file that hashes to
    plugin_checksum."""
    name = f"site/downloads/{PLUGIN_STEM}-{version}{ZIP_SUFFIX}"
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
    name = f"site/downloads/{PLUGIN_STEM}-{version}{ZIP_SUFFIX}"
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
        die(f"{name} hashes to {digest}, but site/downloads/{SUMS_NAME}, which this run keeps, gives {recorded}, so "
            f"check 9 of tools/check-release-links.py would fail; commit the plugin zip that {SUMS_NAME} records, or "
            f"pass {flip_steps()}")


def plugin_entries() -> list[str]:
    """The names, sorted, of every entry of site/downloads whose name starts with cleanlanguage-plugin, whatever its
    type: the entries check 9 of tools/check-release-links.py (its plugin_entries and check_hosted) holds to the 1
    zip that SHA256SUMS names, or to none while SHA256SUMS is absent. Empty while site/downloads is absent; a
    site/downloads, or a folder of it, that is not a folder, or a listing that fails, is refused (exit 2)."""
    downloads = SITE / "downloads"
    if not folders_present(downloads / SUMS_NAME):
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
            return sorted(entry.name for entry in entries if entry.name.startswith(PLUGIN_STEM))
    except OSError as error:
        die(f"site/downloads could not be read: {error}")


def refuse_other_plugin_entries(version: str, tag: str, hosted: str | None) -> None:
    """Refuse (exit 2) while site/downloads holds a plugin entry (plugin_entries) other than the zip of hosted, the
    version the run leaves SHA256SUMS naming, or any plugin entry while hosted is None: check 9 fails each such entry,
    so the run would leave a tree that check fails. The message names each entry and says to remove it in the same
    pull request."""
    keep = None if hosted is None else f"{PLUGIN_STEM}-{hosted}{ZIP_SUFFIX}"
    others = [f"site/downloads/{name}" for name in plugin_entries() if name != keep]
    if not others:
        return
    leaves = (f"site/downloads/{SUMS_NAME} naming {keep}" if keep is not None else
              f"no plugin zip hosted, since site/downloads/{SUMS_NAME} is absent")
    message = (f"{', '.join(others)} {'is' if len(others) == 1 else 'are'} hosted, but this run leaves {leaves}, "
               f"so check 9 of tools/check-release-links.py would fail; remove {'it' if len(others) == 1 else 'each'} "
               f"in the same pull request")
    if f"site/downloads/{PLUGIN_STEM}-{version}{ZIP_SUFFIX}" in others:
        message += (f", or, once {tag} is published, pass {flip_steps()}, with the plugin zip of {tag} as the "
                    f"published one and every other plugin zip removed as well")
    die(message)


def owned_header_rules(version: str) -> list[str]:
    """The 2 site/_headers rules the writer owns while the plugin zip of version is hosted, each without its final
    LF."""
    name = f"{PLUGIN_STEM}-{version}{ZIP_SUFFIX}"
    return [
        f"/downloads/{name}\n"
        f"  Content-Type: application/zip\n"
        f'  Content-Disposition: attachment; filename="{name}"\n'
        f"  X-Robots-Tag: noindex\n"
        f"  Cache-Control: {LONG_CACHE}",
        f"/downloads/{SUMS_NAME}\n"
        f"  Content-Type: text/plain; charset=utf-8\n"
        f"  X-Robots-Tag: noindex\n"
        f"  Cache-Control: {SHORT_CACHE}",
    ]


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


def owned_headers(hosted: str | None) -> str | None:
    """The text of site/_headers with every rule the writer owns (OWNED_RULE_PATH) removed and, when hosted names a
    plugin version, its 2 rules appended, or None when that is the committed text. A file that holds a carriage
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
        kept += owned_header_rules(hosted)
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


def header_check_problems(text: str, writes_sums: bool) -> None:
    """Refuse (exit 2) unless check 7 of tools/check-headers.py, run as its main() runs it, by its own parse(),
    hosted_files() and check() (load_header_check), passes text, the site/_headers the run leaves, with the hosted set
    the run leaves: the names check 7's hosted_files() finds under this writer's site/downloads, as the files are
    there now, since the run removes none, and SHA256SUMS too when the run writes it (writes_sums). So a hosted zip
    that is missing, or that is a folder or any other entry that is not a regular file, refuses the run as it fails
    check 7. Each problem check 7 reports, and each stop of its parse or its listing (its die prints and raises
    SystemExit), is relayed in the writer's own message; a stop that prints nothing is relayed as such."""
    module = load_header_check()
    # check 7 lists the site/downloads beside the site/_headers it reads, so it is pointed at this writer's site.
    module.HEADERS = SITE / "_headers"
    stderr = io.StringIO()
    try:
        with contextlib.redirect_stderr(stderr):
            entries = module.parse(text)
            names = set(module.hosted_files()) | ({SUMS_NAME} if writes_sums else set())
            problems = list(module.check(entries, names))
    except SystemExit:
        problems = [stderr.getvalue().strip() or "check 7 stopped with no message"]
    except Exception as error:
        die(f"check 7 of tools/check-headers.py could not be run: {error!r}")
    if problems:
        die("site/_headers, as this run would leave it, fails check 7 of tools/check-headers.py: "
            + "; ".join(problems))


def hosted_statics(text: str, hosted: str | None) -> str:
    """The text of site-src/site.json with every hosted plugin entry of static_files (HOSTED_STATIC) removed and, when
    hosted names a plugin version, downloads/cleanlanguage-plugin-<hosted>.zip and downloads/SHA256SUMS appended, in
    the list's layout of 1 entry a line. A static_files list not in that layout is refused."""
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
    if hosted is not None:
        kept += [f"downloads/{PLUGIN_STEM}-{hosted}{ZIP_SUFFIX}", f"downloads/{SUMS_NAME}"]
    start, end = found[0].span(1)
    return text[:start] + ",\n".join("    " + json.dumps(entry) for entry in kept) + text[end:]


def rewrite(version: str, tag: str, checksum: str, date: str,
            plugin_checksum: str | None = None) -> dict[Path, str | bytes]:
    base = f"https://github.com/{REPO_SLUG}/releases/download/{tag}"
    zip_url = f"{base}/{SKILL_STEM}-{version}{ZIP_SUFFIX}"
    sum_url = f"{zip_url}{SUM_SUFFIX}"

    # With plugin_checksum the hosted plugin side names this release; without it, the version the committed
    # site/downloads/SHA256SUMS names, or nothing while that file is absent. The committed file is read and
    # validated on both paths, so a SHA256SUMS that hosted_version refuses is refused with plugin_checksum too.
    sums = hosted_sums()
    committed = None if sums is None else sums.group(4)
    if plugin_checksum is not None:
        check_hosted_plugin(version, plugin_checksum)
        hosted = version
    else:
        hosted = committed
        # check 9 of tools/check-release-links.py holds the skill line of a committed SHA256SUMS, once release.json
        # holds a published checksum, to the SKILL.md version (this run's version) and that checksum. Without
        # --plugin-checksum the file is kept as it is, so a run whose kept skill line breaks that rule is refused.
        if sums is not None and checksum != PLACEHOLDER and (sums.group(2) != version or sums.group(1) != checksum):
            die(f"site/downloads/{SUMS_NAME} names the skill zip of version {sums.group(2)} with the digest "
                f"{sums.group(1)}, but this run publishes version {version} with the checksum {checksum}; pass "
                f"{flip_steps()}, with the plugin zip of {tag} under site/downloads/ as the published one, so "
                f"{SUMS_NAME} names this release")
        # The pre-tag window: while release.json holds the zero placeholder, the hosted plugin side is the previous
        # release's, so check 9 and the live gate hold the hosted version below the SKILL.md version (this run's
        # version). A committed SHA256SUMS that names this version or a later one is refused. A --version that is not
        # X.Y.Z is not compared here; a committed version that version_key cannot read (a component longer than int()
        # reads) cannot be shown below it, so it is refused.
        if (sums is not None and checksum == PLACEHOLDER and version_key(version) is not None
                and (version_key(committed) is None or version_key(committed) >= version_key(version))):
            die(f"site/downloads/{SUMS_NAME} names the plugin zip of version {sums.group(4)}, but this run writes the "
                f"zero placeholder for version {version}; while release.json holds the zero placeholder, the hosted "
                f"version must be below the release version, so {SUMS_NAME} can name no unpublished release")
        # The kept zip is held to the digest its kept line gives, in --check mode as in a write, before any write, as
        # --plugin-checksum holds the zip it names.
        if sums is not None:
            check_kept_plugin(committed, sums.group(3))
    planned: dict[Path, str | bytes] = {SITE / "_redirects": redirects_body(zip_url, sum_url, hosted)}
    release = {"version": version, "tag": tag, "checksum": checksum}
    planned[REPO_ROOT / "site-src" / "release.json"] = json.dumps(release, indent=2) + "\n"
    # site/_headers is planned only when its owned rules change, as site-src/site.json is only when it changes. The
    # writer removes owned rules by its own block reading (owned_headers), refusing a file that holds a carriage
    # return or a block that a header line opens; main then runs check 7's own code on the text the run leaves,
    # planned or committed, before any write.
    headers = owned_headers(hosted)
    if headers is not None:
        planned[SITE / "_headers"] = headers
    if plugin_checksum is not None:
        # The line order is the shared definition's, sums_names (LC_ALL=C name order). SUMS_LINES reads the skill
        # line first, so the order is checked again at the version written, beyond the load-time guard.
        if release_assets.sums_names(version) != (release_assets.skill_zip(version), release_assets.plugin_zip(version)):
            die(f"tools/release_assets.py orders {SUMS_NAME} other than the skill zip line first at {version}")
        digests = {release_assets.skill_zip(version): checksum, release_assets.plugin_zip(version): plugin_checksum}
        planned[SITE / "downloads" / SUMS_NAME] = "".join(f"{digests[name]}  {name}\n"
                                                          for name in release_assets.sums_names(version))
    planned.update(site_pages(release, date, hosted))
    return planned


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


def site_pages(release: dict, date: str, hosted: str | None = None) -> dict[Path, str | bytes]:
    """The generated pages with this release's values, and site.json with the hosted plugin entries of static_files
    set for hosted (hosted_statics) and restamped for each page that changes.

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
        pages = json.loads(original)["pages"]
        names = [(page["id"], output_name(page), bool(page.get("noindex"))) for page in pages]
    except (OSError, UnicodeError, ValueError, KeyError, TypeError) as error:
        die(f"site-src/site.json could not be read: {error}")
    planned: dict[Path, str | bytes] = {}
    statics = hosted_statics(original, hosted)
    try:
        out, outputs, _ = module.build(REPO_ROOT, release=release, config=json.loads(statics))
        text = statics
        for page_id, name, noindex in names:
            path = REPO_ROOT / out / name
            current = regular_bytes(path)
            if not noindex and outputs[name] != current:
                text = stamp_modified(text, page_id, date)
        if text != statics:
            out, outputs, _ = module.build(REPO_ROOT, release=release, config=json.loads(text))
        if text != original:
            planned[site_json] = text
    except (module.BuildError, module.Unreadable) as error:
        die(f"the site pages could not be regenerated: {error}")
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
        help="SHA-256 of the version-named plugin zip, once it is committed under site/downloads/",
    )
    parser.add_argument("--check", action="store_true", help="report changes without writing")
    args = parser.parse_args()

    # --version and --date are checked with re.fullmatch, since a $ anchor admits a final LF. The version must be
    # the strict X.Y.Z the release_assets builders take (its VERSION), so a looser one such as 1.2 is refused here
    # (exit 2) before any builder runs, never as a ValueError traceback from inside one.
    if release_assets.VERSION.fullmatch(args.version) is None:
        die(f"{args.version!r} is not a version number")
    checksum = valid_checksum(args.checksum, "")
    plugin_checksum = None
    if args.plugin_checksum is not None:
        plugin_checksum = valid_checksum(args.plugin_checksum, "--plugin-checksum ")
        if checksum == PLACEHOLDER:
            die("--plugin-checksum is refused while --checksum is the zero placeholder; the plugin side keeps the "
                f"version that site/downloads/{SUMS_NAME} names until the release is published")
    # re.ASCII limits \d to 0-9; without it \d matches a digit of any script, such as U+0664.
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.date, re.ASCII):
        die(f"{args.date!r} is not a YYYY-MM-DD date")
    try:
        dt.date.fromisoformat(args.date)
    except ValueError:
        die(f"{args.date!r} is not a real calendar date")
    tag = args.tag or f"v{args.version}"

    planned = rewrite(args.version, tag, checksum, args.date, plugin_checksum)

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
    # Every plugin entry under site/downloads other than the zip of the version the run leaves hosted fails check 9,
    # so it refuses the run here, after the planned paths are read and before any write, in --check mode as in a write.
    refuse_other_plugin_entries(args.version, tag, args.version if plugin_checksum is not None else hosted_version())
    # check 7's own code then runs on the site/_headers the run leaves, planned or committed, with the files the run
    # leaves hosted (header_check_problems): after the plugin entries, so an entry check 9 fails is named as that
    # refusal names it, and before any write, in --check mode as in a write.
    headers_path = SITE / "_headers"
    header_check_problems(planned[headers_path] if headers_path in planned else
                          regular_bytes(headers_path).decode("utf-8"), SITE / "downloads" / SUMS_NAME in planned)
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
