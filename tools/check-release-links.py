#!/usr/bin/env python3
"""Check that every release link on the site names the current version.

The site links straight at the published release assets rather than through a
redirect, so a reader or a crawler sees the real URL and can copy it. The cost of
that choice is that the version now appears in the pages themselves, in more than
1 place, and every one of them goes stale the moment a release ships.

This makes that failure loud. Without it, a stale link still returns a file, just
the wrong one: an old version, silently, with a checksum on the page that does not
match what the reader downloaded. Nothing else in the build would notice, because
the markup is valid and the URL resolves.

What it verifies
----------------

1. Every release-asset URL under ``site/`` names one and the same version.
2. That version matches ``Version:`` in ``cleanlanguage/skills/cleanlanguage/SKILL.md``, which is the
   source of truth the release workflow validates the tag against. The file
   is read as text with universal newlines, as ``tools/skill-version.py``
   reads it, so a CR LF or a lone CR ends that line as an LF does; no link in
   the file is checked here.
3. The tag in each URL is that version prefixed with ``v``.
4. The published checksum displayed on the verify page is a well-formed SHA-256,
   and the version named in the sentence above it agrees with the links; or,
   while ``release.json`` holds the zero placeholder, the page names that
   version in its note that the checksum appears after that version is
   published, once a separate site update adds it.
5. ``site/_redirects`` names the same version, so the shareable short paths and
   the direct links cannot point at different releases. A ``site/_redirects``
   with no release-asset URL fails, except in the paired pre-tag window of
   check 9 while it validated the current pair whole.
6. Every version-named zip file name written out in a file under ``site/``
   outside a release URL, such as the words of a link or the file in a hash
   command, names that same version, so no file can send the reader looking
   for an old file. Checks 1, 2, 3 and 6 read every regular file under
   ``site/`` but 1 kind: an entry of ``site/downloads/`` whose whole name is
   a zip or ``.zip.sha256`` sidecar name of a hosted family
   (HOSTED_FAMILIES), which check 9 holds. Each file is read as UTF-8. A
   file that is not UTF-8 exits 3 when its name ends ``.html`` or has no
   ending and does not start with a dot; any other such file is searched as
   bytes, each read as 1 character (latin-1), so a name in UTF-16 or in
   compressed data is not found. An HTML page, here and in check 9, is a
   file whose ending (Path.suffix) is ``.html`` in lower case, so
   ``PAGE.HTML`` is read as any other file. The exceptions are exact states
   of check 9: the skill zip line of ``site/downloads/SHA256SUMS`` is not
   scanned while ``release.json`` holds the zero placeholder and that file is
   2 well-formed lines naming 1 version below the SKILL.md version (the
   pre-tag window), since check 9 holds that line to the version the file
   names; a name in ``site/_headers`` of a hosted pair version that check 9
   validated whole is not scanned while it validated the current pair
   whole too, since the paired layout legitimately
   names every kept pair there; and a name in ``site/_redirects`` of the
   current hosted pair version, validated whole, is not scanned, since the
   skill-side lines legitimately name it, while a kept older pair version
   never appears there, so its name is scanned. In every other state, and
   for every other file, the scan is as above. The plugin zip's name
   (``cleanlanguage-plugin-<version>.zip``) and the flat zip's
   (``cleanlanguage-flat-<version>.zip``) are held to that version in every
   file read but these: ``site/_redirects`` and
   ``site/downloads/SHA256SUMS``, whose lines check 9 holds;
   ``site/_headers``, where such a name of another version fails only while
   ``site/downloads/`` holds no entry of that name; and, for the flat zip's
   name, an HTML page, where check 9 judges it. A finding of checks 1, 2, 3
   and 6 says that neither ``tools/set-release-links.py`` nor
   ``tools/build-site.py`` writes its file (HAND_NOTE), unless the file is
   an HTML page, ``site/_redirects``, ``site/_headers``,
   ``site/downloads/SHA256SUMS`` or the stylesheet as ``tools/build-site.py``
   writes it at base /, ``site/assets/site.css``, and, while a draft is
   staged (staged_draft) at a base that out_dir_for of
   ``tools/build-site.py`` accepts, at that base, such as
   ``site/draft/assets/site.css``.
7. ``site-src/release.json``, the 1 source of every version string the
   generated pages show, names the same version, the tag ``v<version>``, and a
   well-formed checksum that is the zero placeholder or not close to it: a
   checksum other than the placeholder with 56 or more of its 64 digits 0
   (NEAR_PLACEHOLDER_ZEROS), such as a mistyped placeholder, fails, and
   ``tools/set-release-links.py`` and ``tools/build-site.py`` refuse it. A real
   SHA-256 has that many 0 digits with a probability of about 10^-58.
8. On the install and verify pages, every ``version X.Y.Z`` label names that
   version, and each page names the release at least once, by such a label
   or by the name of its skill zip.
   The verify page
   carries exactly 1 GitHub plugin zip link and 1 SHA256SUMS link naming the
   release (plugin_link_counts). The verify page is
   in 1 of 2 states, chosen by ``release.json``, and is checked against what
   the generator writes for that state. The gate is whole-page equality: the
   committed ``site/verify/index.html`` must equal, byte for byte, the page
   that ``tools/build-site.py`` renders for it at base / from the committed
   sources and ``release.json`` (rendered_verify_page, verify_page), checked
   once ``release.json`` names the SKILL.md version, its tag and a
   well-formed checksum. Any other page fails, whatever it adds, removes or
   hides: a reworded or contradicting step, a second checksum in any form,
   a template element or misnested markup around the download block, an
   inline script, or a carriage return. So does a page that a browser shows
   the same way, such as one with the html element's attributes in another
   order or a double space in step 1: the committed page is always the
   generator's render, so the remedy is to run ``tools/build-site.py``.
   While ``site-src/site.json`` names a base other than /, a draft is
   staged: ``tools/build-site.py`` writes only the draft, not the live
   pages, and the gate still renders this page at base / from the sources,
   the draft's changes included. So a correct live page that the draft
   renders differently fails, and running ``tools/build-site.py`` cannot
   clear it; the gate then says that a draft is staged and that promotion,
   after the owner approves it, is the remedy (staged_draft, draft_advice):
   the pull request of step 5 under "Staging at /draft/ and promotion" in
   ``.baseline/README.md``, of which ``tools/build-site.py --base /
   --promote`` is 1 step. It fails every page that is not the render,
   whether or not a draft is staged.
   ``tools/check-release-checksum-live.py`` holds the same page to the render
   for the version and checksum it shows. The equality holds the page to the
   generator, not the generator to what it should write: a change to
   ``site-src/pages/verify.html``, to the generator code that renders the
   page, or to what its head loads, that is regenerated passes it, and
   ``tools/test-build-site.py`` pins the whole rendered page in each state
   (VERIFY_PAGE_PIN), so a change to the page as rendered for the stand-in
   release fails there. The pin holds the page as rendered for a stand-in
   release (PIN_VERSION, PIN_CHECKSUM) and the stand-in date PIN_DATE, and
   the same test requires the page this gate renders, for ``release.json``
   at the ``modified`` dates in ``site-src/site.json``, and the render for
   that version with the checksum "a" * 64 and the verify page's
   ``modified`` date 2099-12-31, to be the pinned rendering of the same
   state with the stand-in values replaced (check_committed_render). A
   generator change that renders differently only for sets of release
   values and date that none of these renders uses passes the pin, that
   comparison and, once regenerated, this gate, until the committed
   ``release.json`` and verify page ``modified`` date become a set it
   renders differently for; the test runs on every pull request and push to
   ``main`` (``site-draft.yml``), so it fails then. For a clear report of what
   is wrong, the gate also applies the rule that both gates carry
   (download_block_problems): ``tools/build-site.py`` renders the page's
   download block, steps 1 to 3, for the SKILL.md version and the checksum in
   ``release.json`` (download_block, verify_download_block), and the page must
   carry that block exactly once, byte for byte, as a start tag that the parsed
   page opens inside exactly the elements build() writes around it
   (BLOCK_ANCESTORS), with 1 html and 1 body start tag. With a published
   checksum, the block holds the checksum element with that checksum, the
   sentence that names its version, the step 1 lead, the link to the checksum
   file and step 3; with the zero placeholder a version bump writes, it holds
   the note that the checksum appears after that version is published, once a
   separate site update adds it, and none of those. No other part of the page,
   comments, scripts and hidden elements included, may carry the checksum
   element's id, the class ``sum``, the not-yet-published note or the earlier
   note it replaced (that the checksum "appears here once that version is
   published"), "published checksum" wording, a 64 digit hexadecimal value (in
   its text, also in groups split by whitespace, hyphens or colons), a link to
   a ``.sha256`` file or to a path that ``site/_redirects`` sends there (a run
   of slashes read as 1), or a step that tells the reader not to install the
   file. Either note is refused in the page as written, in its decoded text and
   comments, and in each decoded attribute value, such as an ``aria-label`` or
   a ``title``, when the letters of that text spell it in order, in any letter
   case. A character that is not a letter between them is ignored, such as
   white space, punctuation or a default ignorable code point such as a soft
   hyphen or a zero width joiner, and in the decoded text so is the markup
   between them, the end of 1 paragraph and the start of the next included.
   A letter replaced by a letter of another script that looks the same, or a
   letter added or left out, still hides the note from the rule. A page whose
   comments nest too deeply for the rule's reader breaks the rule too, never an
   uncaught RecursionError. Outside the block the page is read both as written
   and as parsed markup (PageReader), in which an end tag does not close an
   element across a ``template``, ``table`` or other scope boundary. That
   reading models only that part of how a browser builds the page, so the rule
   alone passes some markup that hides the block in a browser; the equality
   refuses it. tools/check-release-checksum-live.py carries the rule verbatim.
   Where it gives a clearer report, the gate also names a published page that
   carries the not-yet-published note or shows a checksum other than
   ``release.json``. Neither the equality nor the rule reads the stylesheet and
   script files the page loads. The verify page loads 3 baseline stylesheets,
   ``fonts.css``, ``palettes.css`` and ``baseline.css`` under
   ``assets/baseline/``, and 2 baseline scripts, ``scheme.js`` and ``copy.js``,
   each with the baseline version as its ``?v=`` token;
   ``tools/check-baseline-pin.py`` holds each to the digest that the pinned
   baseline version publishes, so an edit to one fails that gate, and a new
   baseline version changes the tokens, so it fails the pin in
   ``tools/test-build-site.py`` until the pin is updated on purpose. The site
   has no stylesheet of its own: SITE_CSS_PIN there is None. Where a file
   ``site-src/assets/site.css`` exists, ``tools/build-site.py`` links it on
   every page as a 4th stylesheet and writes ``site/assets/site.css``. Such a
   file fails that test on SITE_CSS_PIN and on the verify page pin in both
   states (VERIFY_PAGE_PINS), and the regenerated licence page is not the
   one that LICENCE_PAGE_SHA256S pins there. ``tools/check-install-page.py``
   refuses the regenerated site: the install page names ``assets/site.css``
   and holds 4 stylesheet links, and ``site/assets/site.css`` exists. Before
   a stylesheet of the site's own can pass, SITE_CSS_PIN, both page pins and
   that gate must change.
9. The hosted zip side, recorded by ``site/downloads/SHA256SUMS``, is in 1
   of 3 states (check_hosted). In every state, a ``site/downloads/`` entry
   whose name starts with ``cleanlanguage`` but is neither a real hosted
   instructions file name nor a version-named zip or ``.zip.sha256`` sidecar
   of either hosted family (stray_entries, such as ``cleanlanguage.zip``,
   ``cleanlanguage-skill-latest.zip`` or ``cleanlanguage-instructions.zip``)
   is a failure that names it (an entry at a real instructions file name
   that is not a regular file exits 3), and so is a 2nd ``site/_redirects``
   rule whose source an earlier rule holds, whatever the source, since
   Cloudflare Pages serves the first matching rule, so the 2nd shadows or
   is shadowed. In every state but the paired pre-tag window (below)
   ``site/_redirects`` holds the
   ``/download/checksum`` line pointing at the published ``.sha256`` of the
   SKILL.md release exactly once, and in the unhosted and plugin-only
   layouts also the ``/download`` and ``/claude/download`` lines pointing
   at its published zip exactly once each (short_path_problems); in the
   paired layout the latter 2 are the skill-side lines below. In every
   state, each other line of ``site/_redirects`` that names the repository
   (REPOSITORY_NAME: ``jposluns/cleanlanguage``, with or without ``.git``,
   in any letter case as re.I reads it, wherever it begins, so in
   ``xjposluns/cleanlanguage`` of another owner too, an accepted false
   alarm; in either form unless an ASCII letter, digit, hyphen or
   underscore comes next, or a full stop followed by 1 of these, so in
   ``cleanlanguage%2Dsite``, ``cleanlanguage%5Ftools`` and
   ``cleanlanguage..x`` of other repositories too, accepted false alarms;
   in a comment line too, but in no other spelling of the name, for
   example with 1 of its characters percent-encoded, with a dot segment
   in it or with a backslash for its slash) is a failure
   that gives its line number, so in the paired pre-tag window no line may
   name it. While SHA256SUMS is absent
   nothing is hosted (the unhosted state): no entry of either family, a file
   or a folder (a symbolic link under ``site/`` exits 3), may be in
   ``site/downloads/``, no line of ``site/_redirects`` may name
   ``cleanlanguage-plugin``, a hosted skill-family path or the
   ``/downloads/SHA256SUMS`` path (HOSTED_SKILL_LINE), and, while the SKILL.md version is not below
   FIRST_PAIRED_VERSION, the absence itself is a failure, whatever
   ``release.json`` holds: from that version the site hosts a release pair,
   in the pre-tag window as in the published state. Each one present is a
   failure that names it.
   Once SHA256SUMS is present it must be exactly 2 lines in sha256sum form,
   ``<sha256>  cleanlanguage-<v>.zip`` and then
   ``<sha256>  cleanlanguage-plugin-<v>.zip`` (SUMS_LINES, canonical
   components, so no 2 spellings name 1 version), each ended by LF;
   a file that is not, or cannot be read, is a failure, never the unhosted
   state. Beside a file that is not, the short paths are judged too:
   ``/claude/download`` and ``/download`` while the layout is not paired (in
   the paired layout those 2 need the version that the file names), and
   ``/download/checksum`` in either layout, but not in the paired layout
   while ``release.json`` holds the zero placeholder: the only state that
   passes there once the file is whole is the pre-tag window, whose
   ``/download/checksum`` line names the sidecar of the version that the
   file names. There too each line that names the repository fails.
   The layout is paired once any skill-family file or plugin sidecar
   is hosted; then every hosted version holds every name of
   ``hosted_names``, at most MAX_HOSTED_VERSIONS versions,
   none above the current one, each sidecar exactly
   ``<digest>  <zip name>`` with 1 LF giving its zip's digest, the current
   pair hashing to the SHA256SUMS lines, and ``site/_redirects`` holding,
   beside the plugin latest line, exactly the 3 skill-side lines
   (``/claude/download`` and ``/download`` to the current hosted skill zip,
   and the skill latest line) and, while the pre-tag window holds, a 4th,
   ``/download/checksum`` to the ``.zip.sha256`` sidecar of that zip, in
   place of the line to the published ``.sha256``. Otherwise (the plugin-only layout kept from
   before pairs were hosted) the plugin zip SHA256SUMS names is the only
   ``cleanlanguage-plugin*`` entry of ``site/downloads/``, a file or a
   folder, and hashes to its line, ``site/_redirects`` holds
   exactly 1 line naming ``cleanlanguage-plugin``, the plugin latest line
   ``/downloads/cleanlanguage-plugin-latest.zip
   /downloads/cleanlanguage-plugin-<v>.zip 302``, and no skill-side line;
   and the hosted version must be below FIRST_PAIRED_VERSION with the
   SKILL.md version not above it, whatever ``release.json`` holds: from
   that version a hosted version is a complete pair, in the pre-tag window
   as in the published state, and every release above it follows a flip
   that hosted its predecessor's pair, so the plugin-only layout at or
   above the latch, or kept by a release above the latch, is a rollback of
   the hosted skill side and fails. The skill zip line names
   the version the plugin zip line names; while ``release.json`` holds the
   zero placeholder that is the whole rule for it, and the hosted version
   must be below the SKILL.md version (the pre-tag state, the window in which
   the hosted side keeps the previous release). In that window the
   hosted zips and ``SHA256SUMS`` are bound only to each other and to
   that bound: no gate binds them to a published release, since no gh call is
   made. Otherwise (the published state) it also names the SKILL.md version and
   gives the checksum ``release.json`` holds. ``site/_redirects`` is read as
   bytes, as ``SHA256SUMS`` is, and a carriage return anywhere in it is a
   failure that names its line, so no CR can hide in the plugin latest line;
   a version whose component has more digits than ``int()`` reads is never
   below the SKILL.md version (version_key). The ``static_files`` entries of
   the hosted files are held to the files by ``tools/build-site.py --check``,
   and their ``site/_headers`` rules by ``tools/check-headers.py``. For a
   version that is due (flat_due), ``hosted_names`` adds
   ``cleanlanguage-flat-<v>.zip`` and its ``.zip.sha256`` sidecar to the 4
   names of the pair: in the paired layout such a version is incomplete
   without either, the flat sidecar is held to the flat zip's digest as the
   2 other sidecars are held to theirs, ``SHA256SUMS`` stays 2 lines, and in
   the plugin-only layout the lone plugin zip of such a version fails. A
   hosted flat name counts as a name of its version only at such a version
   and while 1 or more of the 4 names of its pair are hosted (flat_hosted);
   every other hosted flat name is a stray: while ``FIRST_FLAT_VERSION``
   reads as a version, its line says that no file of its pair is hosted or
   that its version is below ``FIRST_FLAT_VERSION``; otherwise it is the
   line of any other stray. While ``FIRST_FLAT_VERSION`` reads as a version,
   an HTML page may write ``cleanlanguage-flat-<version>.zip`` only for the
   SKILL.md version, and only while that version is due and check 9
   validated it whole (flat_name_problems); otherwise that name on a page
   is not judged. In every state, each line of ``site/_redirects`` that
   FLAT_ZIP_NAME matches anywhere, in a comment line or inside a longer
   word too, is a failure that names the line. The pattern does not see a
   name that is not written out, such as one with a placeholder for the
   version (``:version``) or a percent-encoded character; RedirectHopTest
   of ``tools/test-release-links.py`` refuses a rule of the committed file
   that holds either. Beside ``SHA256SUMS``, check 9 lists an entry of
   ``site/downloads/`` only when its name starts with ``cleanlanguage`` in
   lower case, and no file in a folder below it; ``tools/build-site.py
   --check`` fails every regular file under ``site/downloads/`` that it
   does not generate and ``static_files`` does not list.
10. The sentence on what the plugin install command installs names that
   version, in ``INSTALL.md`` and on the built verify page
   (plugin_sentence_problems). Each of the 2 files carries the sentence
   exactly once, with the SKILL.md version as its release number. A file
   that carries it with another number, not at all or twice fails, and so
   does a built install page that carries it, and the
   message names the file, the number found and the number wanted: the
   release number of a sentence that names another release, or the count of
   sentences when it is not 1, or not 0 on the install page. The rule reads
   the number only: the comment at PLUGIN_SENTENCE says what it does not see.

What it does not verify
-----------------------

It does not fetch anything. It cannot tell whether the displayed checksum is the
true value of the published asset, only that it is well formed and consistent within
the site. Confirming the value against the release requires the network and is
done by the orchestrator's post-release site flip, which reads the published checksum.
So it passes a well-formed checksum in ``release.json`` for a version that has no
release yet, such as the previous version's digest or a locally built one passed
to ``tools/set-release-links.py`` at a bump; ``tools/check-release-checksum-live.py``
fails that page while the release and its tag do not exist. A checksum close to the
zero placeholder, such as a mistyped placeholder, fails check 7, and the writer and
the generator refuse it.

When a check fails, the closing advice fits the state of ``release.json``: while it
holds the zero placeholder or a checksum close to it (check 7), rerun
``tools/set-release-links.py`` with the placeholder until the release is
published, and flip the site after that; otherwise flip the
site with ``tools/set-release-links.py`` using the published release checksum
(``--checksum``) and ``--plugin-checksum``, with the published skill and
plugin zips of the release committed under ``site/downloads/``, and
``--flat-checksum`` (the SHA-256 of the published flat zip) with that zip
committed beside them only for a version that is not below FIRST_FLAT_VERSION
of tools/set-release-links.py, for none while that is empty, every file
of an incomplete hosted pair removed, and every file of the oldest version
removed when more than 5 versions would stay, in 1 pass (flip_steps), then run
``tools/build-site.py``.
The writer refuses a published ``--checksum`` without ``--plugin-checksum``
when the committed ``SHA256SUMS`` would then fail check 9, refuses any run
that would keep the unhosted or plugin-only layout that check 9 fails from
FIRST_PAIRED_VERSION, in the pre-tag window as in the published state, and
refuses any run while ``site/downloads`` holds an
entry other than the files the run leaves hosted. Neither advice offers an edit by hand: the
whole-page equality refuses any page that is not the generator's render.
While a draft is staged, ``tools/build-site.py`` writes only the draft, and
``tools/set-release-links.py`` writes ``site/_redirects``,
``site-src/release.json``, ``INSTALL.md``, the ``modified`` dates and the hosted
``static_files`` entries in ``site-src/site.json``, the draft's pages and,
on the hosted zip side, ``site/_headers``,
``site/downloads/SHA256SUMS`` and, on a flip, the ``.zip.sha256``
sidecars of the release, so neither writes the live verify page. Only when that
page is not the render does the advice then also say so and name promotion
as the remedy; every other failure gets only the advice above.

Exit codes:
  0  every check above passes, so every release link names the SKILL.md
     version and the verify page is in the state ``release.json`` selects: it
     is the page the generator writes for the checksum ``release.json``
     holds, or, while that is the zero placeholder, for the note that the
     checksum appears after that version is published, once a separate site
     update adds it
  1  something disagrees
  2  an argument was given; the check takes none and refuses it before it
     reads any file that it checks
  3  a required file is missing or not a regular file (a symbolic link, at
     the file or at a folder of its path, included), ``tools/build-site.py``
     is there but is not a regular file, an entry under ``site/`` is a symbolic
     link (whatever it points at, a missing target included) or is neither a
     regular file nor a folder (such as a fifo), naming the path, so check 6
     never skips a page or reads one through a link, a required file or a
     file under ``site/`` could not be read (one that is not UTF-8 as check
     6 says), the first ``Version:`` line of
     SKILL.md is missing, not a bare X.Y.Z version or not in canonical form
     (version_key), ``release.json`` is not
     a JSON object, ``site/downloads`` is there but is not a folder or cannot
     be listed, ``site/downloads/SHA256SUMS``, the plugin zip it names, a
     hosted zip or ``.zip.sha256`` sidecar of either family, or the flat zip
     or its sidecar of a version that is due, that check 9
     hashes or reads, or an entry at a real hosted instructions file name
     is there but is not a regular file, no release-asset URL was found
     under ``site/``, or
     ``tools/build-site.py`` could not render the verify page's download block
     or, for any reason it refuses a build, the whole verify page
"""

from __future__ import annotations

import hashlib
import os
import re
import stat
import sys
import types
import urllib.parse
from html.parser import HTMLParser
from pathlib import Path
from typing import NoReturn

REPO_ROOT = Path(__file__).resolve().parent.parent
SITE_ROOT = REPO_ROOT / "site"
SKILL = REPO_ROOT / "cleanlanguage" / "skills" / "cleanlanguage" / "SKILL.md"
REDIRECTS = SITE_ROOT / "_redirects"
INSTALL_PAGE = SITE_ROOT / "install" / "index.html"
VERIFY_PAGE = SITE_ROOT / "verify" / "index.html"
RELEASE_JSON = REPO_ROOT / "site-src" / "release.json"

RELEASE_URL = re.compile(
    r"https://github\.com/jposluns/cleanlanguage/releases/download/"
    r"(?P<tag>[^/\"\s]+)/cleanlanguage-(?P<version>[0-9][0-9.]*)\.zip(?:\.sha256)?"
)
ZIP_NAME = re.compile(r"cleanlanguage-(?P<version>[0-9][0-9.]*)\.zip")
PLUGIN_ZIP_NAME = re.compile(r"cleanlanguage-plugin-(?P<version>[0-9][0-9.]*)\.zip")
# The flat zip's name as a page writes it, with the version in any form, as PLUGIN_ZIP_NAME reads the plugin zip's;
# flat_name_problems judges each one found on an HTML page, main holds each one in another file as it holds the
# plugin zip's (HOSTED_FAMILIES), and check_hosted refuses each line of site/_redirects that holds one.
FLAT_ZIP_NAME = re.compile(r"cleanlanguage-flat-(?P<version>[0-9][0-9.]*)\.zip")
# The GitHub plugin zip (and its .sha256) and SHA256SUMS links, which the verify page carries: RELEASE_URL never
# matches them, so they are checked on their own. SHA256SUMS names no version, so its tag is held to the release.
PLUGIN_RELEASE_URL = re.compile(
    r"https://github\.com/jposluns/cleanlanguage/releases/download/"
    r"(?P<tag>[^/\"\s]+)/(?:cleanlanguage-plugin-(?P<version>[0-9][0-9.]*)\.zip(?:\.sha256)?|(?P<sums>SHA256SUMS))"
)
# site/downloads/SHA256SUMS as tools/set-release-links.py writes it (check 9). Each version component is canonical
# (no leading zero), so no 2 spellings name 1 version.
SUMS_LINES = re.compile(r"([0-9a-f]{64})  cleanlanguage-((?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*))\.zip\n"
                        r"([0-9a-f]{64})  cleanlanguage-plugin-((?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*))\.zip\n")
PLUGIN_LATEST = "/downloads/cleanlanguage-plugin-latest.zip"
SKILL_LATEST = "/downloads/cleanlanguage-skill-latest.zip"
# The hosted zip families of the paired layout (check 9): the skill zip cleanlanguage-<v>.zip and the plugin zip
# cleanlanguage-plugin-<v>.zip, each with its .zip.sha256 sidecar. Version-anchored with canonical components, so the
# hosted cleanlanguage-instructions*.md static files are never read as a family entry and no 2 spellings name 1
# version.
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
# A site/_redirects line that names a hosted skill-family path or the SHA256SUMS path: any /downloads/cleanlanguage
# path that is not a plugin-family path, a real hosted instructions file (INSTRUCTIONS) or a retired instructions
# redirect name, so the skill latest line, a hosted skill zip or sidecar, and any near-miss name, such as
# /downloads/cleanlanguage.zip, /downloads/cleanlanguage-latest.zip or another /downloads/cleanlanguage-skill* path,
# is read whether a rule points one of them or hijacks one as a source, and so is any /downloads/SHA256SUMS path,
# which redirects_body of tools/set-release-links.py never emits (check 9 refuses such a line in every state). A
# GitHub release URL never matches (its path is /releases/download/, not /downloads/).
# tools/check-release-links.py and tools/check-release-checksum-live.py carry this pattern with the same text;
# tools/test-release-links.py holds the 2 equal.
HOSTED_SKILL_LINE = re.compile(r"/downloads/(?:SHA256SUMS[^ \n]*|cleanlanguage(?!-plugin)"
                               r"(?!-instructions(?:-(?:8|11|29)k)?\.md(?=$| ))"
                               r"(?!(?:-instructions\.txt|-short\.md|(?:-(?:8|11|29)k)?\.md)(?=$| ))[^ \n]*)")
# At most this many hosted version pairs, each complete; SHA256SUMS names only the current pair.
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
FIRST_FLAT_VERSION = "1.0.20"
# The 2 names that hosted_names adds for a version that is due: cleanlanguage-flat-<v>.zip and its .zip.sha256
# sidecar, version-anchored with canonical components (no leading zero), so no 2 spellings name 1 version.
# tools/set-release-links.py, tools/check-release-links.py, tools/check-headers.py and
# tools/check-release-checksum-live.py carry this pattern with the same text; tools/test-release-links.py holds the
# 4 equal.
FLAT_SIDE = re.compile(r"cleanlanguage-flat-((?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*))\.zip(\.sha256)?")
# The hosted zip families, 1 entry each: the pattern of the family's file names, which main does not read as
# entries of site/downloads/, and the pattern of the family's zip name written out bare, which main holds to the
# SKILL.md version as check 6 says; None for the skill zip, whose bare name ZIP_NAME reads.
HOSTED_FAMILIES = ((SKILL_SIDE, None), (PLUGIN_SIDE, PLUGIN_ZIP_NAME), (FLAT_SIDE, FLAT_ZIP_NAME))
# The repository's slug as short_path_problems reads it in a line of site/_redirects: with or without .git, in any
# letter case as re.I reads it and wherever it begins, so in xjposluns/cleanlanguage of another owner too, an
# accepted false alarm; in either form unless an ASCII letter, digit, hyphen or underscore comes next, or a full
# stop followed by 1 of these, so in cleanlanguage%2Dsite, cleanlanguage%5Ftools and cleanlanguage..x of other
# repositories too, accepted false alarms. No other spelling of the name is read, for example with 1 of its
# characters percent-encoded, with a dot segment in it or with a backslash for its slash.
REPOSITORY_NAME = re.compile(r"jposluns/cleanlanguage(?:\.git)?(?!\.?(?-i:[A-Za-z0-9_-]))", re.I)
# What main adds to a finding in a file that neither tool of the closing advice writes.
HAND_NOTE = ("; neither tools/set-release-links.py nor tools/build-site.py writes {file}, so the advice below does not "
             "correct it: correct {file} by hand, or correct the source that the tool that writes {file} copies it "
             "from")
SKILL_VERSION = re.compile(r"^Version:[ \t]*([0-9]+\.[0-9]+\.[0-9]+)[ \t]*$", re.M)
VERSION_LINE = re.compile(r"^Version:[^\n]*", re.M)
# The verify page's checksum element exactly as tools/build-site.py writes it (the template's
# download block), which check 4 and the published state's reports read; the gate is download_block_problems.
DISPLAYED_SUM = re.compile(r'<code class="sum" id="published-checksum">([^<]*)</code>')
SUM_ELEMENT = '<code class="sum" id="published-checksum">'
DISPLAYED_VERSION = re.compile(r"published checksum for version ([0-9][0-9.]*) is")
# The verify page's note while release.json holds the zero placeholder, as tools/build-site.py writes it (sum_tokens).
PENDING_VERSION = re.compile(r"The checksum for version ([0-9][0-9.]*) appears here after that version is published, "
                             r"once a separate site update adds it; compare the checksum of your file with it then\.")
PLACEHOLDER = "0" * 64
# A checksum other than the placeholder with at least this many 0 digits of its 64 is close to it, such as a mistyped
# placeholder: check 7 fails it, as tools/build-site.py and tools/set-release-links.py refuse it.
NEAR_PLACEHOLDER_ZEROS = 56
# What download_block_problems refuses outside the download block: the note in any version and any letter case, the
# "published checksum" wording, a step that tells the reader not to install the file, a 64 digit hexadecimal value,
# and the id of the checksum element; and the address of the verify page, against which it resolves a relative link.
# PENDING_NOTE matches the note and the earlier note it replaced, which said that the checksum "appears here once that
# version is published", in the letters (letters) of the page as written, of its decoded text and comments, and of
# each decoded attribute value, so white space, punctuation and a code point of IGNORABLE, such as a soft hyphen,
# between them do not hide it, nor, in the decoded text, the markup between 2 paragraphs.
PENDING_NOTE = re.compile(r"appearshere(?:afterthatversionispublishedonceaseparatesiteupdateaddsit|"
                          r"oncethatversionispublished)", re.I)
# Unicode's default ignorable code points (Default_Ignorable_Code_Point), which a browser does not show: among them the
# soft hyphen, the zero width space, joiner and non-joiner, the word joiner, the byte order mark, the Hangul fillers,
# which Unicode classes as letters, and the variation selectors.
IGNORABLE = re.compile(r"[\u00ad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180b-\u180f\u200b-\u200f\u202a-\u202e"
                       r"\u2060-\u206f\u3164\ufe00-\ufe0f\ufeff\uffa0\ufff0-\ufff8\U0001bca0-\U0001bca3"
                       r"\U0001d173-\U0001d17a\U000e0000-\U000e0fff]")
PUBLISHED_WORDING = re.compile(r"published\s+checksum", re.I)
REJECTING_STEP = re.compile(r"\bdo\s+not\s+install\b|\bdon['’]t\s+install\b", re.I)
HEX64 = re.compile(r"[0-9a-fA-F]{64}")
# A 64 digit hexadecimal value in the page's text, whole or in groups split by whitespace, hyphens or colons.
HEX_GROUPS = re.compile(r"[0-9a-fA-F](?:[\s:-]*[0-9a-fA-F]){63}")
SUM_ID = "published-checksum"
VERIFY_URL = "https://cleanlanguage.ai/verify/"
# The generator, which renders the download block (download_block), and the elements build() writes around that
# block on the verify page, each with its attributes: html, body, main, the wrap div and the source's doc div.
GENERATOR = Path(__file__).resolve().parent / "build-site.py"
BLOCK_ANCESTORS = (
    ("html", (("lang", "en"), ("class", "site-cleanlanguage"))),
    ("body", ()),
    ("main", (("id", "main-content"),)),
    ("div", (("class", "wrap"),)),
    ("div", (("class", "doc"),)),
)
NAMED_ZIP = re.compile(r"cleanlanguage-([0-9][0-9.]*[0-9])\.zip")
VERSION_LABEL = re.compile(r"\bversion ([0-9]+\.[0-9]+\.[0-9]+)\b")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
# The sentence on what the plugin install command installs, as INSTALL.md and the built verify page carry it (check
# 10). Its 1 group is the release number: any run of characters that is not white space, so a number in another form
# is read and reported, not passed over as a missing sentence. tools/build-site.py writes the number of the page from
# site-src/release.json (the release.version token of site-src/pages/verify.html), and tools/set-release-links.py
# writes the number of INSTALL.md. What the rule does not see: it reads the number only, not which commit the shared
# marketplace names. So between a release and the update of the marketplace the sentence runs ahead, and it does so
# from the version bump on: it names the new release while the install command still installs the commit of the
# release before. The rule also reads each file as written, not as shown, so the sentence inside an HTML comment
# counts as a sentence. tools/set-release-links.py and tools/check-release-links.py carry this pattern with the same
# text; tools/test-release-links.py holds the 2 equal.
PLUGIN_SENTENCE = re.compile(r"The install command installs the plugin from the exact commit of release (\S+) that "
                             r"the shared marketplace names, so the installed copy matches that release\.")


def die(message: str) -> NoReturn:
    print(f"check-release-links: {message}", file=sys.stderr)
    raise SystemExit(3)


def read_regular_nofollow(path: Path) -> bytes:
    """The bytes of ``path``, opened without following a symbolic link in its last component (O_NOFOLLOW) and
    read only when the opened descriptor is a regular file, so the file checked is the file read. A symbolic link
    raises OSError (ELOOP); any other file that is not regular raises OSError naming that. The same helper is in
    tools/check-release-checksum-live.py."""
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise OSError(f"{path} is not a regular file")
        chunks = []
        while chunk := os.read(descriptor, 1 << 20):
            chunks.append(chunk)
        return b"".join(chunks)
    finally:
        os.close(descriptor)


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


def require_regular(path: Path) -> None:
    """Refuse (exit 3) unless path is a regular file reached through folders, each checked with os.lstat, so a
    symbolic link at path or at any of its folders below REPO_ROOT is refused, never followed."""
    name = path.relative_to(REPO_ROOT)
    folder = REPO_ROOT
    for part in name.parts[:-1]:
        folder = folder / part
        try:
            folder_info = os.lstat(folder)
        except FileNotFoundError:
            die(f"{name} does not exist")
        except OSError as error:
            die(f"{name} could not be read: {error}")
        if not stat.S_ISDIR(folder_info.st_mode):
            die(f"{name} could not be read: {folder.relative_to(REPO_ROOT)} is not a folder")
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        die(f"{name} does not exist")
    except OSError as error:
        die(f"{name} could not be read: {error}")
    # os.lstat, not stat, so a symbolic link is refused as well as a fifo, socket or directory at a required path,
    # which fails closed here instead of reaching a read that could hang (a writer-less fifo) or read other bytes.
    if not stat.S_ISREG(info.st_mode):
        die(f"{name} is not a regular file")


def main() -> int:
    for path in (SKILL, REDIRECTS, INSTALL_PAGE, VERIFY_PAGE, RELEASE_JSON):
        require_regular(path)
    # The generator is read by the verify page's gate; a symbolic link or other entry that is not a regular file there
    # is refused, and a missing generator is left to that gate, which reports it as one that cannot render.
    try:
        generator_info = os.lstat(GENERATOR)
    except FileNotFoundError:
        generator_info = None
    except OSError as error:
        die(f"tools/build-site.py could not be read: {error}")
    if generator_info is not None and not stat.S_ISREG(generator_info.st_mode):
        die("tools/build-site.py is not a regular file")

    try:
        skill_text = SKILL.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        die(f"cleanlanguage/skills/cleanlanguage/SKILL.md could not be read: {error}")
    line = VERSION_LINE.search(skill_text)
    if line is None:
        die("no 'Version:' line found in cleanlanguage/skills/cleanlanguage/SKILL.md")
    match = SKILL_VERSION.match(line.group(0))
    if match is None:
        die("the first 'Version:' line in cleanlanguage/skills/cleanlanguage/SKILL.md is not a bare X.Y.Z version")
    expected = match.group(1)
    # The digits are not echoed: a component can be longer than int() reads.
    if version_key(expected) is None:
        die("the first 'Version:' line in cleanlanguage/skills/cleanlanguage/SKILL.md is not X.Y.Z in canonical form; "
            "write it there as 3 numbers that int() reads, none with a leading zero, such as 1.0.2 and not 01.0.2")

    problems: list[str] = []
    found: dict[str, list[str]] = {}
    # The files of the GitHub plugin zip (and .sha256) and SHA256SUMS links, 1 entry per link, for the success line.
    plugin_found: list[str] = []

    def collect_site_files(root: Path) -> list[Path]:
        # Walk site/ with os.scandir so every listing or classification error
        # fails closed. os.walk and Path.rglob both swallow such errors: a
        # directory that cannot be listed, or an entry whose stat raises,
        # is silently dropped along with its subtree. Here each OSError, from
        # scandir or from the entry's stat, routes through die (exit 3), naming the path.
        # Each entry is classified without following a symbolic link: a symbolic link, whatever it points at, and any
        # entry that is neither a regular file nor a folder (a fifo, a socket or a device) is refused (exit 3), naming
        # the path, so no check that reads site_paths skips it or reads through it.
        found_paths: list[Path] = []
        stack = [root]
        while stack:
            directory = stack.pop()
            try:
                entries = list(os.scandir(directory))
            except OSError as error:
                die(f"{directory.relative_to(REPO_ROOT).as_posix()} could not be read: {error}")
            for entry in entries:
                entry_path = Path(entry.path)
                relative = entry_path.relative_to(REPO_ROOT).as_posix()
                try:
                    mode = entry.stat(follow_symlinks=False).st_mode
                except OSError as error:
                    die(f"{relative} could not be read: {error}")
                if stat.S_ISLNK(mode):
                    die(f"{relative} is a symbolic link; no entry under site/ may be one")
                if stat.S_ISDIR(mode):
                    stack.append(entry_path)
                elif stat.S_ISREG(mode):
                    found_paths.append(entry_path)
                else:
                    die(f"{relative} is neither a regular file nor a folder")
        return found_paths

    site_paths = collect_site_files(SITE_ROOT)
    sums_path = SITE_ROOT / "downloads" / "SHA256SUMS"
    # Check 6's findings in site/downloads/SHA256SUMS, kept apart: check 9 says whether its exact pre-tag
    # window state exempts them.
    sums_names: list[str] = []
    # Check 6's findings in site/_redirects and site/_headers, kept apart with the file and the version each names:
    # check 9 exempts a site/_headers finding whose version is a hosted pair it validated (the paired layout
    # legitimately names every kept pair there), and a site/_redirects finding only for the validated current pair
    # (the skill-side lines name it; a kept older pair version never appears there); every other finding stands,
    # and so does every finding of both files while the current pair is not validated.
    hosted_named: list[tuple[Path, str, str]] = []
    headers_path = SITE_ROOT / "_headers"
    exemptable = {REDIRECTS, headers_path}
    # The flat zip's name on each HTML page, kept apart with the page and the version each names: check 9 judges
    # them below, after it read the hosted side (flat_name_problems).
    flat_named: list[tuple[str, str]] = []
    # The stylesheet as tools/build-site.py writes it at base /, site/assets/site.css, and at the base of a staged
    # draft (staged_draft), assets/site.css below the folder of that base, read as out_dir_for there reads it.
    stylesheets = [SITE_ROOT / "assets" / "site.css"]
    draft = staged_draft()
    if draft is not None and re.match(r"^/[a-z0-9-]+/$", draft):
        stylesheets.append(SITE_ROOT / draft.strip("/") / "assets" / "site.css")

    for path in sorted(site_paths):
        # The 1 kind of file that is not read: an entry of site/downloads/ whose whole name is a file name of a
        # hosted family. A sidecar names its zip, of a kept version too, and check 9 holds each of these files.
        if path.parent == sums_path.parent and any(side.fullmatch(path.name) for side, _ in HOSTED_FAMILIES):
            continue
        # collect_site_files refused every entry that is not a regular file or a folder; os.lstat here refuses (exit 3)
        # a path that has become one since the walk, so it is never skipped and never read through a symbolic link.
        try:
            mode = os.lstat(path).st_mode
        except OSError as error:
            die(f"{path.relative_to(REPO_ROOT).as_posix()} could not be read: {error}")
        if not stat.S_ISREG(mode):
            die(f"{path.relative_to(REPO_ROOT).as_posix()} is not a regular file")
        # A file that is not UTF-8 is refused when its name ends .html or has no ending and does not start with a
        # dot; any other one is searched as bytes, which latin-1 reads 1 character each.
        try:
            try:
                text = path.read_text(encoding="utf-8", errors="strict")
            except UnicodeError:
                if path.suffix in {".html", ""} and not path.name.startswith("."):
                    raise
                text = path.read_bytes().decode("latin-1")
        except (OSError, UnicodeError) as error:
            die(f"{path.relative_to(REPO_ROOT).as_posix()} could not be read: {error}")
        relative = path.relative_to(REPO_ROOT).as_posix()
        first = len(problems)
        url_spans: list[tuple[int, int]] = []
        for hit in RELEASE_URL.finditer(text):
            url_spans.append(hit.span())
            version, tag = hit.group("version"), hit.group("tag")
            found.setdefault(version, []).append(relative)
            if version != expected:
                problems.append(
                    f"{relative} links at version {version}, but SKILL.md says {expected}"
                )
            if tag != f"v{version}":
                problems.append(f"{relative} uses tag {tag} for version {version}")
        for hit in PLUGIN_RELEASE_URL.finditer(text):
            url_spans.append(hit.span())
            plugin_found.append(relative)
            tag = hit.group("tag")
            if hit.group("sums") is not None:
                if tag != f"v{expected}":
                    problems.append(f"{relative} links SHA256SUMS at tag {tag}, but SKILL.md says {expected}")
                continue
            version = hit.group("version")
            if version != expected:
                problems.append(f"{relative} links the plugin zip at version {version}, but SKILL.md says {expected}")
            if tag != f"v{version}":
                problems.append(f"{relative} uses tag {tag} for plugin zip version {version}")
        # A file name written out bare, outside a release URL, goes stale on a
        # release exactly as a link does. A name inside a URL is judged above.
        for name in ZIP_NAME.finditer(text):
            if any(start <= name.start() and name.end() <= end for start, end in url_spans):
                continue
            if name.group("version") != expected:
                message = (f"{relative} names the file cleanlanguage-{name.group('version')}.zip, "
                           f"but SKILL.md says {expected}")
                if path == sums_path:
                    sums_names.append(message)
                elif path in exemptable:
                    hosted_named.append((path, name.group("version"), message))
                else:
                    problems.append(message)
        # The bare zip name of each other family, in every file but site/_redirects and site/downloads/SHA256SUMS,
        # whose lines check 9 holds. site/_headers names the hosted zips, which in the pre-tag window are the
        # previous release's and in the paired layout those of each kept version too, so there a name of another
        # version is a finding only while site/downloads/ holds no entry of that name. The flat zip's name on an
        # HTML page is kept for flat_name_problems.
        for bare in [bare for _, bare in HOSTED_FAMILIES if bare is not None and path not in (REDIRECTS, sums_path)]:
            for name in bare.finditer(text):
                if bare is FLAT_ZIP_NAME and path.suffix == ".html":
                    flat_named.append((relative, name.group("version")))
                elif (name.group("version") == expected
                        or any(start <= name.start() and name.end() <= end for start, end in url_spans)):
                    continue
                elif path != headers_path:
                    problems.append(f"{relative} names the file {name.group(0)}, but SKILL.md says {expected}")
                elif not os.path.lexists(sums_path.parent / name.group(0)):
                    problems.append(f"{relative} names the file {name.group(0)}, but SKILL.md says {expected} and "
                                    f"site/downloads/ holds no such file; a run of tools/set-release-links.py "
                                    f"removes a rule whose path line is /downloads/{name.group(0)} or "
                                    f"/downloads/{name.group(0)}.sha256, and any other place in site/_headers is "
                                    f"corrected by hand")
        # A finding in a file other than an HTML page, the 3 files here that the writer writes and the generator's
        # stylesheet (stylesheets) says that neither tool of the closing advice writes the file.
        if path.suffix != ".html" and path not in (REDIRECTS, headers_path, sums_path, *stylesheets):
            problems[first:] = [problem + HAND_NOTE.format(file=relative) for problem in problems[first:]]

    if not found:
        die(f"no release-asset URLs found under {SITE_ROOT.relative_to(REPO_ROOT)}")

    # Read as bytes, not as text, as SHA256SUMS is read in check 9: a text read translates a CR, alone or before an
    # LF, into an LF, so a CR in the plugin latest line would pass here, though Cloudflare Pages and
    # tools/check-install-page.py read it as part of the line. A CR anywhere is refused.
    try:
        redirects = REDIRECTS.read_bytes().decode("utf-8", errors="strict")
    except (OSError, UnicodeError) as error:
        die(f"site/_redirects could not be read: {error}")
    if "\r" in redirects:
        line = redirects[:redirects.index("\r")].count("\n") + 1
        problems.append(f"site/_redirects line {line} holds a carriage return; save it with LF line ends only, so "
                        f"every line, the plugin latest line included, is read as Cloudflare Pages reads it")
    # Check 5's finding that site/_redirects holds no release-asset URL, kept apart with its place among the
    # problems: check 9 says below whether the paired pre-tag window, whose 4 skill-side lines all name hosted
    # files, exempts it.
    no_asset_url, asset_url_place = not RELEASE_URL.search(redirects), len(problems)

    try:
        verify = VERIFY_PAGE.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        die(f"site/verify/index.html could not be read: {error}")
    # The not-yet-published note names the version in place of the checksum and its sentence; check 8
    # holds each state to release.json and refuses a page that mixes them.
    pending = PENDING_VERSION.search(verify)
    if pending is not None:
        if pending.group(1) != expected:
            problems.append(
                f"the verify page says the checksum for version {pending.group(1)} appears after "
                f"that version is published, once a separate site update adds it, but SKILL.md says {expected}"
            )
    else:
        shown = DISPLAYED_SUM.search(verify)
        if shown is None:
            problems.append(f"the verify page has no {SUM_ELEMENT} block")
        elif not SHA256.match(shown.group(1).strip()):
            problems.append(
                f"the displayed checksum {shown.group(1).strip()!r} is not a 64 character "
                f"lower-case SHA-256"
            )

        stated = DISPLAYED_VERSION.search(verify)
        if stated is None:
            problems.append("the verify page does not state which version its checksum belongs to")
        elif stated.group(1) != expected:
            problems.append(
                f"the verify page says its checksum is for version {stated.group(1)}, "
                f"but SKILL.md says {expected}"
            )

    source_problems, placeholder, near, staged = check_release_source(expected, redirects)
    problems += source_problems
    problems += plugin_sentence_problems(expected)
    hosted_problems, window, exempt_headers, exempt_redirects = check_hosted(expected, redirects, placeholder)
    problems += hosted_problems
    if not window:
        problems += sums_names
    problems += [message for path, version, message in hosted_named
                 if version not in (exempt_redirects if path == REDIRECTS else exempt_headers)]
    problems += flat_name_problems(flat_named, expected, exempt_headers)
    # The exemption holds only in the paired pre-tag window with the current pair validated whole: window is False
    # once release.json holds a published checksum, and exempt_redirects is empty unless check 9 validated the
    # current pair of the paired layout, so the published state demands the URL again.
    if no_asset_url and not (window and exempt_redirects):
        problems.insert(asset_url_place, "site/_redirects contains no release-asset URL")

    if problems:
        print("Release link problems found:")
        for problem in dict.fromkeys(problems):
            print(f"  - {problem}")
        if placeholder or near:
            # Before the release, there is no published checksum to flip the site to.
            # A checksum close to the placeholder is a mistyped placeholder (check 7).
            held, which = (("the zero placeholder of a version bump", "that placeholder") if placeholder else
                           ("a checksum close to the zero placeholder", "the zero placeholder"))
            print(
                f"\nsite-src/release.json holds {held}. Until release v{expected} "
                f"is published, run tools/set-release-links.py for version {expected} with {which} (see "
                f"the release runbook), so the site matches SKILL.md; once it is published, flip the site with "
                f"tools/set-release-links.py using {flip_steps()}."
            )
        else:
            print(
                f"\nFlip the site with tools/set-release-links.py using {flip_steps()} "
                f"(see the release runbook), "
                f"then run tools/build-site.py, so the site matches SKILL.md ({expected})."
            )
        if staged is not None:
            # While a draft is staged, neither tool above writes the live verify page.
            # Only that page's equality with the render gets this advice.
            print(f"\n{draft_advice(staged)}.")
        return 1

    places = sum(len(v) for v in found.values())
    plugin_files = len(set(plugin_found))
    state = (
        "the verify page says the checksum appears after that version is published, once a separate site update "
        "adds it"
        if pending is not None else "the displayed checksum is well formed"
    )
    print(
        f"Every release link on the site names version {expected} "
        f"({places} across {len(set(sum(found.values(), [])))} files, "
        f"and {len(plugin_found)} plugin zip and SHA256SUMS links across {plugin_files} "
        f"file{'' if plugin_files == 1 else 's'}), "
        f"and {state}."
    )
    return 0


def check_release_source(expected: str, redirects: str) -> tuple[list[str], bool, bool, str | None]:
    """Checks 7 and 8: release.json, and the install and verify pages generated from it. Returns the problems
    found, whether release.json holds the zero placeholder, and whether it holds a well-formed checksum close to it,
    which select the closing advice in main, and the base of a staged draft (staged_draft) when the verify page is
    not the render while one is staged, or None, which selects the draft advice there.

    A stale bare file name on either page is check 6's (ZIP_NAME, site-wide), so it is
    not reported twice here; these pages must still name the release at least once.
    ``redirects`` is site/_redirects, whose paths to the checksum file the verify page
    may not link outside its download block, in either state."""
    import json

    problems: list[str] = []
    staged: str | None = None
    try:
        release = json.loads(RELEASE_JSON.read_text(encoding="utf-8", errors="strict"))
    except (OSError, UnicodeError, ValueError) as error:
        die(f"site-src/release.json could not be read: {error}")
    if not isinstance(release, dict):
        die("site-src/release.json is not a JSON object")
    if release.get("version") != expected:
        problems.append(f"site-src/release.json names version {release.get('version')!r}, but SKILL.md says {expected}")
    if release.get("tag") != f"v{expected}":
        problems.append(f"site-src/release.json names tag {release.get('tag')!r}, not v{expected}")
    checksum = release.get("checksum")
    if not isinstance(checksum, str) or not SHA256.match(checksum):
        problems.append("site-src/release.json carries no 64 character lower-case SHA-256 checksum")
    elif near_placeholder(checksum):
        problems.append(
            f"site-src/release.json holds {checksum}, which is not the zero placeholder but has {checksum.count('0')} "
            f"of its 64 digits 0, such as a mistyped placeholder; until release v{expected} is published, run "
            f"tools/set-release-links.py with the zero placeholder, and once it is published, with {flip_steps()}"
        )
    for page in (INSTALL_PAGE, VERIFY_PAGE):
        relative = page.relative_to(REPO_ROOT).as_posix()
        try:
            text = page.read_text(encoding="utf-8", errors="strict")
        except (OSError, UnicodeError) as error:
            die(f"{relative} could not be read: {error}")
        labels = set(VERSION_LABEL.findall(text))
        if not labels and not NAMED_ZIP.search(text):
            problems.append(f"{relative} names no release version")
        for version in sorted(labels - {expected}):
            problems.append(f"{relative} names version {version}, but SKILL.md says {expected}")
        # The verify page carries exactly 1 GitHub plugin zip link and 1 SHA256SUMS link naming the release, so a
        # page that drops either, or points it elsewhere, such as at the general releases page, fails.
        if page == VERIFY_PAGE:
            for kind, count in plugin_link_counts(text, expected).items():
                if count != 1:
                    problems.append(f"{relative} carries {count} {kind} links naming release v{expected}, not 1")
        # The generator refuses a checksum close to the placeholder, which is reported above, so it renders no page.
        if (page != VERIFY_PAGE or not isinstance(checksum, str) or not SHA256.match(checksum)
                or near_placeholder(checksum)):
            continue
        # The gate: the download block that tools/build-site.py writes for the state release.json selects.
        state = "holds the zero placeholder" if checksum == PLACEHOLDER else "holds a published checksum"
        try:
            block = download_block(expected, checksum)
        except LookupError as error:
            die(str(error))
        for problem in download_block_problems(text, block, redirects):
            problems.append(f"{relative} {problem}, but site-src/release.json {state}")
        # The gate: the whole page, byte for byte, as tools/build-site.py renders it from the committed sources. The
        # generator refuses a release.json that disagrees with SKILL.md, which is reported above.
        if release.get("version") == expected and release.get("tag") == f"v{expected}":
            try:
                rendered = rendered_verify_page()
                written = page.read_bytes()
            except LookupError as error:
                die(str(error))
            except OSError as error:
                die(f"{relative} could not be read: {error}")
            if written != rendered:
                staged = staged_draft()
                remedy = "run tools/build-site.py" if staged is None else "a draft is staged (see below)"
                problems.append(
                    f"{relative} is not the page tools/build-site.py renders for it from the committed sources, "
                    f"while site-src/release.json {state} ({first_difference(written, rendered)}); "
                    f"{remedy}"
                )
        # Clearer reports of the commonest ways a page leaves the published state.
        if checksum != PLACEHOLDER:
            if PENDING_VERSION.search(text):
                problems.append(f"{relative} says the checksum appears after that version is published, once a separate "
                                f"site update adds it, but site-src/release.json {state}")
            shown = DISPLAYED_SUM.findall(text)
            if shown and shown[0].strip() != checksum:
                problems.append(f"{relative} shows a checksum other than site-src/release.json")
    near = isinstance(checksum, str) and bool(SHA256.match(checksum)) and near_placeholder(checksum)
    return problems, checksum == PLACEHOLDER, near, staged


def plugin_sentence_problems(expected: str) -> list[str]:
    """Check 10: INSTALL.md, read below REPO_ROOT when the rule runs, and the built verify page each carry the
    sentence on what the plugin install command installs (PLUGIN_SENTENCE) exactly once, naming release
    ``expected``, and the built install page does not carry it. Each problem names the file, the number found and
    the number wanted: the release number of a sentence that names another release, or the count of sentences when
    it is not 1, or not 0 on the install page. An INSTALL.md that is missing or is not a regular file exits 3
    (require_regular). The comment at PLUGIN_SENTENCE says what the rule does not see."""
    problems: list[str] = []
    wanted = (f"The install command installs the plugin from the exact commit of release {expected} that the shared "
              f"marketplace names, so the installed copy matches that release.")
    for path, count in ((REPO_ROOT / "INSTALL.md", 1), (VERIFY_PAGE, 1), (INSTALL_PAGE, 0)):
        require_regular(path)
        relative = path.relative_to(REPO_ROOT).as_posix()
        try:
            text = path.read_text(encoding="utf-8", errors="strict")
        except (OSError, UnicodeError) as error:
            die(f"{relative} could not be read: {error}")
        found = PLUGIN_SENTENCE.findall(text)
        if len(found) != count:
            remedy = f"it must carry this sentence once: {wanted}" if count else "it must carry none"
            problems.append(f"{relative} carries {len(found)} sentences on the release that the plugin install "
                            f"command installs, not {count}; {remedy}")
        for number in found:
            if number != expected:
                problems.append(f"{relative} says that the plugin install command installs the commit of release "
                                f"{number}, but SKILL.md says {expected}")
    return problems


def plugin_link_counts(text: str, expected: str) -> dict[str, int]:
    """The number of GitHub plugin zip links (the zip, not its .sha256) and of SHA256SUMS links in ``text`` that name
    release v``expected``, by kind; check 8 requires 1 of each on the verify page."""
    counts = {"plugin zip": 0, "SHA256SUMS": 0}
    for hit in PLUGIN_RELEASE_URL.finditer(text):
        if hit.group("tag") != f"v{expected}":
            continue
        if hit.group("sums") is not None:
            counts["SHA256SUMS"] += 1
        elif hit.group("version") == expected and not hit.group(0).endswith(".sha256"):
            counts["plugin zip"] += 1
    return counts


def check_hosted(expected: str, redirects: str, placeholder: bool) -> tuple[list[str], bool, set[str], set[str]]:
    """Check 9: the hosted side, recorded by site/downloads/SHA256SUMS, in its unhosted, pre-tag or published state,
    and in its plugin-only or paired layout (the layout is paired once any skill-family file or plugin sidecar is
    hosted; then every hosted version holds every name of hosted_names, at most MAX_HOSTED_VERSIONS
    versions, none above the current one, each sidecar exactly '<digest>  <zip name>' with 1 LF giving its zip's
    digest, the current pair hashing to the SHA256SUMS lines, and site/_redirects holding, beside the plugin latest
    line, exactly the 3 skill-side lines: /claude/download and /download to the current hosted skill zip and the
    skill latest line; /download/checksum stays on the GitHub .sha256, except in the pre-tag window, where it is
    the 4th skill-side line, to the hosted .zip.sha256 sidecar of that zip). In every state a stray
    cleanlanguage-named entry (stray_entries), any repeated redirect source and any line of site/_redirects that
    names a flat zip (FLAT_ZIP_NAME) are failures, and so, in every state
    but the paired pre-tag window, is a missing, repeated or redirected shareable short path
    (short_path_problems; beside a SHA256SUMS that is not 2 well-formed lines it demands none in the paired layout
    while release.json holds the zero placeholder), and so, in every state, is each other line of site/_redirects
    that names the repository, and in every state, pre-tag window and published alike, the
    unhosted layout
    fails unless the SKILL.md version is below FIRST_PAIRED_VERSION (below_first_paired), and the plugin-only layout
    fails unless the hosted version is below it and the SKILL.md version is not above it (above_first_paired).
    For a version that is due (flat_due) the names of a hosted version are the 6 of hosted_names: in the paired
    layout it is incomplete without its flat zip or that zip's .zip.sha256 sidecar, which gives the flat zip's
    digest as the 2 other sidecars give theirs, and in the plugin-only layout its lone plugin zip fails. A hosted
    flat name is taken as a name of its version only when flat_hosted accepts it; every other one is a stray.
    Returns the problems found; whether the
    pre-tag window holds exactly (release.json holds the zero placeholder, SHA256SUMS is 2 well-formed lines naming 1
    version, and that version is below the SKILL.md version), which exempts SHA256SUMS from check 6; the hosted
    pair versions it validated whole, which exempt the names of site/_headers from check 6; and the validated
    current pair version, which alone exempts the names of site/_redirects from check 6 (an invalid pair exempts
    nothing, and while the current pair is invalid no pair exempts anything, so those findings fail closed with
    this check's own)."""
    import json

    downloads = SITE_ROOT / "downloads"
    sums_path = downloads / "SHA256SUMS"
    plugins = plugin_entries(downloads)
    skills = skill_entries(downloads)
    plugin_lines = [line for line in redirects.split("\n") if "cleanlanguage-plugin" in line]
    skill_lines = [line for line in redirects.split("\n") if HOSTED_SKILL_LINE.search(line)]
    problems: list[str] = []
    # Every state: a stray cleanlanguage-named entry is in neither hosted family, so nothing else would flag it. A
    # stray whose name starts with cleanlanguage-plugin is in plugins too: the rules of the plugin-only and the
    # paired layout below pass over it, so each names it in this 1 line.
    strays = stray_entries(downloads)
    # stray_entries lists every flat name; each one that flat_hosted accepts is no stray and joins its version
    # below. Any other flat name stays a stray: while FIRST_FLAT_VERSION reads as a version its line says why,
    # otherwise it is the line of any other stray.
    flats = [name for name in strays if flat_hosted(name, plugins + skills)]
    strays = [name for name in strays if name not in flats]
    for name in strays:
        found = FLAT_SIDE.fullmatch(name)
        if found is not None and flat_due(found.group(1)):
            problems.append(f"site/downloads/{name} is hosted, but no zip or .zip.sha256 sidecar of the pair of "
                            f"version {found.group(1)} is; remove the file")
        elif found is not None and version_key(FIRST_FLAT_VERSION) is not None:
            problems.append(f"site/downloads/{name} is hosted, but version {found.group(1)} is below "
                            f"{FIRST_FLAT_VERSION}, the first version hosted with a flat zip; remove the file")
        else:
            problems.append(f"site/downloads/{name} is hosted, but it is not SHA256SUMS, a hosted instructions file or "
                            f"a version-named zip or .zip.sha256 sidecar of a hosted family")
    # Every state: Cloudflare Pages serves the first matching rule, so a repeated source, whatever it is, shadows or
    # is shadowed, and an unchecked 2nd rule for any source, /download/checksum included, could point a reader
    # elsewhere.
    sources = [line.split()[0] for line in redirects.split("\n")
               if len(line.split()) >= 2 and not line.split()[0].startswith("#")]
    for source in sorted({source for source in sources if sources.count(source) > 1}):
        problems.append(f"site/_redirects holds {sources.count(source)} rules whose source is {source}; Cloudflare "
                        f"Pages serves the first matching rule, so 1 of them shadows the other; it must hold 1")
    # Every state: each line of site/_redirects that FLAT_ZIP_NAME matches anywhere, in a comment line or inside a
    # longer word too, is a failure that names the line. The pattern does not see a name that is not written out,
    # such as one with a placeholder for the version (:version) or a percent-encoded character; RedirectHopTest of
    # tools/test-release-links.py refuses a rule of the committed file that holds either.
    for line in redirects.split("\n"):
        if FLAT_ZIP_NAME.search(line):
            problems.append(f"site/_redirects holds the line {line!r}, which names a flat zip; no line of "
                            f"site/_redirects may name one")
    try:
        info = os.lstat(sums_path)
    except FileNotFoundError:
        # The unhosted state: nothing is hosted, so no part of either hosted family may be present, and from
        # FIRST_PAIRED_VERSION the absence itself fails, in the pre-tag window as in the published state.
        for name in plugins + skills + flats:
            problems.append(f"site/downloads/{name} is hosted, but site/downloads/SHA256SUMS, the record of the "
                            "hosted zips, is absent")
        for line in plugin_lines:
            problems.append(f"site/_redirects holds the plugin line {line!r}, but site/downloads/SHA256SUMS, the "
                            "record of the hosted zips, is absent")
        for line in skill_lines:
            problems.append(f"site/_redirects holds the skill-side line {line!r}, but site/downloads/SHA256SUMS, the "
                            "record of the hosted zips, is absent")
        if not below_first_paired(expected):
            state = "the zero placeholder" if placeholder else "a published checksum"
            problems.append(f"site/downloads/SHA256SUMS, the record of the hosted zips, is absent, but SKILL.md says "
                            f"{expected} and site-src/release.json holds {state}; from version "
                            f"{FIRST_PAIRED_VERSION} the site hosts a release pair under site/downloads/, in the "
                            f"pre-tag window as in the published state")
        problems += short_path_problems(redirects, expected, paired=False)
        return problems, False, set(), set()
    except OSError as error:
        die(f"site/downloads/SHA256SUMS could not be read: {error}")
    if not stat.S_ISREG(info.st_mode):
        die("site/downloads/SHA256SUMS is not a regular file")
    # Read as bytes, not as text, so a CR before an LF is kept and refused, never translated away.
    try:
        text = read_regular_nofollow(sums_path).decode("utf-8", errors="strict")
    except (OSError, UnicodeError) as error:
        die(f"site/downloads/SHA256SUMS could not be read: {error}")
    # The layout is read from the hosted names alone, so it is known before SHA256SUMS is read as 2 lines.
    paired = bool(skills) or any(name.endswith(".sha256") and PLUGIN_SIDE.fullmatch(name) for name in plugins)
    match = SUMS_LINES.fullmatch(text)
    if match is None:
        problems.append("site/downloads/SHA256SUMS is not 2 lines in sha256sum form, '<sha256>  "
                        "cleanlanguage-<version>.zip' and then '<sha256>  cleanlanguage-plugin-<version>.zip'")
        # The short paths are judged here too: /claude/download and /download while the layout is not paired (in the
        # paired layout those 2 need the version this file names), and /download/checksum in either layout, but not
        # in the paired layout while release.json holds the zero placeholder. The only state that passes there once
        # this file is whole is the pre-tag window, whose /download/checksum line names the hosted sidecar of the
        # version this file names, so short_path_problems demands no line there (window) and still refuses each
        # line that names the repository.
        problems += short_path_problems(redirects, expected, paired, window=paired and placeholder)
        return problems, False, set(), set()
    skill_sum, skill_version, plugin_sum, hosted = match.groups()
    zip_name = f"cleanlanguage-plugin-{hosted}.zip"
    # The pre-tag and published states: the skill line names the version the file names.
    if skill_version != hosted:
        problems.append(f"site/downloads/SHA256SUMS names the skill zip of version {skill_version} and the plugin "
                        f"zip of version {hosted}; both lines must name the hosted version")
    # The pre-tag state: the hosted plugin side is the previous release's, so the hosted version is below the SKILL.md
    # version. Only that bound and the zip's hash to its line tie the hosted side to anything here: no gh call is made.
    # A version that version_key cannot read (a component longer than int() reads) is never below.
    below = (version_key(expected) is not None and version_key(hosted) is not None
             and version_key(hosted) < version_key(expected))
    if placeholder and not below:
        problems.append(f"site/downloads/SHA256SUMS names the plugin zip of version {hosted}, but SKILL.md says "
                        f"{expected} and site-src/release.json holds the zero placeholder; in the pre-tag window the "
                        f"hosted version must be below the SKILL.md version")
    if not placeholder:
        # The published state: release.json holds a published checksum, so the skill line names the SKILL.md
        # version and gives it.
        if skill_version != expected:
            problems.append(f"site/downloads/SHA256SUMS names the skill zip of version {skill_version}, but SKILL.md "
                            f"says {expected} and site-src/release.json holds a published checksum")
        try:
            published = json.loads(RELEASE_JSON.read_text(encoding="utf-8", errors="strict")).get("checksum")
        except (OSError, UnicodeError, ValueError, AttributeError):
            published = None  # check 7 reports a release.json it cannot read
        if isinstance(published, str) and SHA256.match(published) and skill_sum != published:
            problems.append(f"site/downloads/SHA256SUMS gives the skill zip the digest {skill_sum}, but "
                            f"site-src/release.json holds the published checksum {published}")
    window = placeholder and skill_version == hosted and below
    if not paired:
        # The plugin-only layout, kept from before pairs were hosted: exactly the rules it always had, plus no
        # skill-side line in site/_redirects, since nothing answers for one; and from FIRST_PAIRED_VERSION a hosted
        # version is a complete pair in every state, so this layout at or above it is a rollback and fails, in the
        # pre-tag window as in the published state, as it does below the latch once the SKILL.md version is above
        # it, since every release above the latch follows a flip that hosted its predecessor's pair.
        if not below_first_paired(hosted):
            problems.append(f"site/downloads hosts only the plugin zip of version {hosted} (the plugin-only layout); "
                            f"from version {FIRST_PAIRED_VERSION} a hosted version is a complete pair, in the "
                            f"pre-tag window as in the published state")
        elif above_first_paired(expected):
            problems.append(f"site/downloads hosts only the plugin zip of version {hosted} (the plugin-only layout), "
                            f"but SKILL.md says {expected}; above version {FIRST_PAIRED_VERSION} the site hosts a "
                            f"release pair in every state, so no pre-pair layout may be kept")
        # A version that is due (flat_due) is hosted with the 6 names of hosted_names, so its lone plugin zip
        # fails here too, as pair_problems of tools/check-headers.py fails it.
        if flat_due(hosted):
            problems.append(f"site/downloads hosts the plugin zip of version {hosted} with no skill zip and no "
                            f"plugin sidecar (the plugin-only layout); from version {FIRST_FLAT_VERSION} a hosted "
                            f"version is a complete pair with its flat zip, the 3 zips and the 3 .zip.sha256 "
                            f"sidecars")
        if zip_name not in plugins:
            problems.append(f"site/downloads/{zip_name}, the plugin zip that site/downloads/SHA256SUMS names, is not "
                            "hosted")
        else:
            digest = hashed_entry(downloads, zip_name)
            if digest != plugin_sum:
                problems.append(f"site/downloads/{zip_name} hashes to {digest}, but site/downloads/SHA256SUMS gives "
                                f"{plugin_sum}")
        for name in plugins:
            if name != zip_name and name not in strays:
                problems.append(f"site/downloads/{name} is hosted, but site/downloads/SHA256SUMS names {zip_name}")
        for line in skill_lines:
            problems.append(f"site/_redirects holds the skill-side line {line!r}, but no skill zip is hosted")
        problems += latest_line_problems(plugin_lines, zip_name)
        problems += short_path_problems(redirects, expected, paired=False)
        return problems, window, set(), set()
    # The paired layout: every entry of either family groups into complete pairs. An entry of plugins that is no
    # version-named zip or .zip.sha256 sidecar is a stray, which the stray rule above names. Each name of flats
    # joins the group of its version, which holds 1 or more of the pair names (flat_hosted).
    groups: dict[str, set[str]] = {}
    exempt: set[str] = set()
    for name in plugins + skills + flats:
        entry = PLUGIN_SIDE.fullmatch(name) or SKILL_SIDE.fullmatch(name) or FLAT_SIDE.fullmatch(name)
        if entry is not None:
            groups.setdefault(entry.group(1), set()).add(name)
    if hosted not in groups:
        problems.append(f"site/downloads/SHA256SUMS names version {hosted}, but no file of its pair is hosted")
    if len(groups) > MAX_HOSTED_VERSIONS:
        problems.append(f"{len(groups)} version pairs are hosted, but at most {MAX_HOSTED_VERSIONS} may be; the "
                        f"oldest version's files must be removed")
    for version, names in sorted(groups.items()):
        ok = True
        # The names due are hosted_names(version): the 4 of the pair, and 6 for a version that is due (flat_due).
        missing = sorted(set(hosted_names(version)) - names)
        if missing:
            whole = "a hosted version is a complete pair, both zips and both .zip.sha256 sidecars"
            if flat_due(version):
                whole = (f"from version {FIRST_FLAT_VERSION} a hosted version is a complete pair with its flat zip, "
                         f"the 3 zips and the 3 .zip.sha256 sidecars")
            problems.append(f"the hosted pair of version {version} is incomplete: site/downloads/"
                            + ", site/downloads/".join(missing)
                            + f" missing; {whole}")
            ok = False
        # The comparison runs for the current version too, so a version version_key cannot read fails closed even
        # when it equals the one SHA256SUMS names.
        if version_key(version) is None or version_key(hosted) is None or version_key(version) > version_key(hosted):
            problems.append(f"site/downloads hosts the pair of version {version}, but site/downloads/SHA256SUMS "
                            f"names {hosted}; no hosted version may be above the current one")
            ok = False
        # Each zip of hosted_names(version), which gives every zip before its sidecar: the skill zip and the plugin
        # zip, whose digests SHA256SUMS records for the current version, and for a version that is due the flat
        # zip, which SHA256SUMS never names, so only its sidecar holds its digest.
        for pair_zip, recorded in zip(hosted_names(version)[::2], (skill_sum, plugin_sum, None)):
            if pair_zip not in names:
                continue
            digest = hashed_entry(downloads, pair_zip)
            sidecar = f"{pair_zip}.sha256"
            if sidecar in names:
                side_path = downloads / sidecar
                try:
                    if not stat.S_ISREG(os.lstat(side_path).st_mode):
                        die(f"site/downloads/{sidecar} is not a regular file")
                    side = read_regular_nofollow(side_path)
                except OSError as error:
                    die(f"site/downloads/{sidecar} could not be read: {error}")
                if side != f"{digest}  {pair_zip}\n".encode("ascii"):
                    problems.append(f"site/downloads/{sidecar} does not name site/downloads/{pair_zip} with its "
                                    f"digest {digest}; each hosted .zip.sha256 sidecar is exactly "
                                    f"'<digest>  <zip name>' with 1 LF")
                    ok = False
            if version == hosted and recorded is not None and digest != recorded:
                problems.append(f"site/downloads/{pair_zip} hashes to {digest}, but site/downloads/SHA256SUMS gives "
                                f"{recorded}")
                ok = False
        if ok and len(groups) <= MAX_HOSTED_VERSIONS:
            exempt.add(version)
    problems += latest_line_problems(plugin_lines, zip_name)
    target = f"/downloads/cleanlanguage-{hosted}.zip"
    required = [f"/claude/download {target} 302", f"/download {target} 302", f"{SKILL_LATEST} {target} 302"]
    if window:
        # The paired pre-tag window: /download answers with the hosted zip of the version before the SKILL.md
        # release, so /download/checksum is held to that zip's hosted sidecar, a 4th skill-side line, and the
        # published .sha256 of the SKILL.md release, which short_path_problems demands without window, is not
        # demanded: there it only refuses each line that names the repository.
        required.append(f"/download/checksum {target}.sha256 302")
    problems += short_path_problems(redirects, expected, paired=True, window=window)
    for line in required:
        if skill_lines.count(line) != 1:
            problems.append(f"site/_redirects holds the skill-side line {line!r} {skill_lines.count(line)} times; "
                            f"it must hold it exactly once while the pair of version {hosted} is hosted")
    for line in skill_lines:
        if line not in required:
            problems.append(f"site/_redirects holds the skill-side line {line!r}, but the hosted pair is version "
                            f"{hosted}")
    if hosted not in exempt:
        return problems, window, set(), set()
    return problems, window, exempt, {hosted}


def short_path_problems(redirects: str, expected: str, paired: bool, window: bool = False) -> list[str]:
    """Check 9, the shareable short paths: site/_redirects holds the /download/checksum line pointing at the
    published .sha256 of release v<expected> exactly once in every layout, and in the pre-pair layouts (unhosted and
    plugin-only) the /claude/download and /download lines pointing at its published zip exactly once each, so no pull
    request can drop, repeat or redirect one of them; in the paired layout check_hosted holds /claude/download and
    /download to the hosted skill zip instead (the 3 skill-side lines). With paired and window none of these lines
    is demanded: check_hosted passes window in the paired pre-tag window, where it holds /download/checksum to the
    hosted sidecar of that zip (the 4th skill-side line), and in the paired layout beside a SHA256SUMS that is not 2
    well-formed lines while release.json holds the zero placeholder, where the version of that sidecar cannot be
    read. In every call, each line that names the repository (REPOSITORY_NAME), a comment line too, and is not 1 of
    the lines demanded is a failure that gives its number, from 1."""
    zip_url = f"https://github.com/jposluns/cleanlanguage/releases/download/v{expected}/cleanlanguage-{expected}.zip"
    lines = redirects.split("\n")
    required = []
    if not (paired and window):
        required.append(f"/download/checksum {zip_url}.sha256 302")
    if not paired:
        required += [f"/claude/download {zip_url} 302", f"/download {zip_url} 302"]
    problems = []
    for line in required:
        count = lines.count(line)
        if count != 1:
            problems.append(f"site/_redirects holds the line {line!r} {count} times; it must hold it exactly once, "
                            f"so the shareable short path reaches the release asset of v{expected}")
    held = (f"only the lines that tools/set-release-links.py writes to the release assets of v{expected} may name it "
            f"({len(required)} of them)" if required else
            "no line may name it: check 9 demands none that does")
    for number, line in enumerate(lines, start=1):
        if REPOSITORY_NAME.search(line) and line not in required:
            problems.append(f"site/_redirects line {number} names the repository jposluns/cleanlanguage, but in this "
                            f"state {held}; remove the line")
    return problems


def flat_hosted(name: str, pair: list[str]) -> bool:
    """Check 9: whether name is the flat zip or its .zip.sha256 sidecar (FLAT_SIDE) of a version that is due
    (flat_due) and pair, the hosted names of the 2 families, holds 1 or more of the 4 pair names of that version
    (the first 4 of hosted_names), as flat_owned of tools/check-headers.py reads the same names."""
    found = FLAT_SIDE.fullmatch(name)
    return (found is not None and flat_due(found.group(1))
            and not set(pair).isdisjoint(hosted_names(found.group(1))[:4]))


def flat_name_problems(named: list[tuple[str, str]], expected: str, validated: set[str]) -> list[str]:
    """Check 9, the flat zip's name on a page, judged only while FIRST_FLAT_VERSION reads as a version
    (version_key): named is (page, version) of each cleanlanguage-flat-<version>.zip that an HTML page writes
    (FLAT_ZIP_NAME). Each one is a problem unless its version is expected, the SKILL.md version, that version is
    due (flat_due) and it is in validated, the hosted versions that check_hosted validated whole while it validated
    the current one, which for a version that is due takes its flat zip and sidecar."""
    problems: list[str] = []
    if version_key(FIRST_FLAT_VERSION) is None:
        return problems
    for relative, version in named:
        name = f"cleanlanguage-flat-{version}.zip"
        if version != expected:
            problems.append(f"{relative} names the file {name}, but SKILL.md says {expected}")
        elif not flat_due(expected):
            problems.append(f"{relative} names the file {name}, but the first version hosted with a flat zip is "
                            f"{FIRST_FLAT_VERSION}; the page must not name it")
        elif expected not in validated:
            problems.append(f"{relative} names the file {name}, but check 9 did not find version {expected} hosted "
                            f"whole under site/downloads, the 3 zips and the 3 .zip.sha256 sidecars; host them, or "
                            f"the page must not name it")
    return problems


def hashed_entry(downloads: Path, name: str) -> str:
    """The SHA-256 of the hosted site/downloads/ file name, read with os.lstat first and O_NOFOLLOW
    (read_regular_nofollow); a name that is not a regular file, or a read that fails, is refused (exit 3)."""
    path = downloads / name
    try:
        if not stat.S_ISREG(os.lstat(path).st_mode):
            die(f"site/downloads/{name} is not a regular file")
        return hashlib.sha256(read_regular_nofollow(path)).hexdigest()
    except OSError as error:
        die(f"site/downloads/{name} could not be read: {error}")


def latest_line_problems(plugin_lines: list[str], zip_name: str) -> list[str]:
    """The plugin latest line rules of check 9, in either layout: the line for the hosted zip_name is held exactly
    once, and no other plugin line may appear."""
    problems: list[str] = []
    latest = f"{PLUGIN_LATEST} /downloads/{zip_name} 302"
    if latest not in plugin_lines:
        problems.append(f"site/_redirects does not hold the plugin latest line {latest!r}")
    for line in plugin_lines:
        if line != latest:
            problems.append(f"site/_redirects holds the plugin line {line!r}, but site/downloads/SHA256SUMS names "
                            f"{zip_name}")
    if plugin_lines.count(latest) > 1:
        problems.append(f"site/_redirects holds the plugin latest line {plugin_lines.count(latest)} times")
    return problems


def plugin_entries(downloads: Path) -> list[str]:
    """The names, sorted, of every entry of site/downloads whose name starts with cleanlanguage-plugin, whatever its
    type. A symbolic link with such a name never reaches check 9: the site walk (collect_site_files) refuses it
    (exit 3) first. A folder with such a name is classified by check 9 as a file is: it is a hosted entry, a failure
    (exit 1) while SHA256SUMS is absent or names another zip, and, at the name SHA256SUMS gives, refused as not a
    regular file (exit 3). Empty while site/downloads is absent; a site/downloads that is not a folder (a symbolic
    link included, which the site walk refuses first), or a listing that fails, is refused (exit 3)."""
    try:
        info = os.lstat(downloads)
    except FileNotFoundError:
        return []
    except OSError as error:
        die(f"site/downloads could not be read: {error}")
    if not stat.S_ISDIR(info.st_mode):
        die("site/downloads could not be read: it is not a folder")
    try:
        with os.scandir(downloads) as entries:
            return sorted(entry.name for entry in entries if entry.name.startswith("cleanlanguage-plugin"))
    except OSError as error:
        die(f"site/downloads could not be read: {error}")


def skill_entries(downloads: Path) -> list[str]:
    """The names, sorted, of every entry of site/downloads that SKILL_SIDE fullmatches, the version-named skill zips
    and their .zip.sha256 sidecars, whatever its type, never the cleanlanguage-instructions*.md static files. Empty
    while site/downloads is absent; a site/downloads that is not a folder, or a listing that fails, is refused
    (exit 3), as plugin_entries refuses it."""
    try:
        info = os.lstat(downloads)
    except FileNotFoundError:
        return []
    except OSError as error:
        die(f"site/downloads could not be read: {error}")
    if not stat.S_ISDIR(info.st_mode):
        die("site/downloads could not be read: it is not a folder")
    try:
        with os.scandir(downloads) as entries:
            return sorted(entry.name for entry in entries if SKILL_SIDE.fullmatch(entry.name))
    except OSError as error:
        die(f"site/downloads could not be read: {error}")


def stray_entries(downloads: Path) -> list[str]:
    """The names, sorted, of every entry of site/downloads whose name starts with cleanlanguage but is no
    version-named zip or .zip.sha256 sidecar of either hosted family (PLUGIN_SIDE, SKILL_SIDE) and is not a real
    hosted instructions file name (INSTRUCTIONS): a near-miss name, such as cleanlanguage.zip,
    cleanlanguage-skill-latest.zip, cleanlanguage-plugin-latest.zip, cleanlanguage-1.0.zip,
    cleanlanguage-instructions.zip or a .bak copy, whatever its type, so check 9 names it in every state. A flat
    name (FLAT_SIDE) is listed too: check_hosted takes from the list each one that flat_hosted accepts and names
    every other one. An
    entry at a real instructions file name that is not a regular file is refused (exit 3), since the spared name must
    answer for a real static file; the site walk refuses a symbolic link there first. Empty while site/downloads is
    absent; a site/downloads that is not a folder, or a listing that fails, is refused (exit 3), as plugin_entries
    refuses it."""
    try:
        info = os.lstat(downloads)
    except FileNotFoundError:
        return []
    except OSError as error:
        die(f"site/downloads could not be read: {error}")
    if not stat.S_ISDIR(info.st_mode):
        die("site/downloads could not be read: it is not a folder")
    strays: list[str] = []
    try:
        with os.scandir(downloads) as entries:
            for entry in entries:
                if not entry.name.startswith("cleanlanguage"):
                    continue
                if INSTRUCTIONS.fullmatch(entry.name):
                    if not entry.is_file(follow_symlinks=False):
                        die(f"site/downloads/{entry.name} is not a regular file")
                    continue
                if PLUGIN_SIDE.fullmatch(entry.name) or SKILL_SIDE.fullmatch(entry.name):
                    continue
                strays.append(entry.name)
    except OSError as error:
        die(f"site/downloads could not be read: {error}")
    return sorted(strays)


def near_placeholder(checksum: str) -> bool:
    """Whether ``checksum`` is not the zero placeholder but has NEAR_PLACEHOLDER_ZEROS or more of its digits 0, such as
    a mistyped placeholder, which check 7 fails."""
    return checksum != PLACEHOLDER and checksum.count("0") >= NEAR_PLACEHOLDER_ZEROS


def rendered_verify_page() -> bytes:
    """site/verify/index.html as tools/build-site.py renders it at base / from the sources under REPO_ROOT and their
    site-src/release.json (verify_page), the page the gate requires byte for byte. Raises LookupError when the
    generator cannot render it, which a refusal on any page causes."""
    try:
        module = types.ModuleType("build_site_page")
        module.__file__ = str(GENERATOR)
        exec(compile(GENERATOR.read_bytes(), str(GENERATOR), "exec", dont_inherit=True), module.__dict__)
        return module.verify_page(REPO_ROOT)
    # SystemExit too, so that a generator that exits while it loads or renders is reported as one that cannot render
    # (exit 3), never as the generator's own exit code.
    except (Exception, SystemExit) as error:
        # The message gives the type and the text: the text of an OSError names its file, and a bare SystemExit, whose
        # text is empty, shows as its type alone. The text can hold a file name or a value of an input, so it is
        # written as 1 line of ASCII: a backslash, a line break and each character outside ASCII as an escape.
        detail = ": ".join(part for part in (type(error).__name__, str(error)) if part)
        detail = detail.encode("unicode_escape").decode("ascii")
        raise LookupError(f"tools/build-site.py could not render the verify page: {detail}") from error


def staged_draft() -> str | None:
    """The base path site-src/site.json names when it is not /, which means a draft is staged, or None. It has 2
    uses, and neither changes the verdict. main reads it to tell which stylesheet beside site/assets/site.css
    gets no hand note (HAND_NOTE): assets/site.css below the folder of a base that out_dir_for of
    tools/build-site.py accepts. The gate renders the live verify page at base / from the sources, the draft's
    changes included, while tools/build-site.py and tools/set-release-links.py write the draft's pages and not
    that page, so check_release_source reads it to select the advice for that page's equality with the render.
    None also when the file is not a regular file, cannot be read, is not JSON, is nested too deeply for
    json.loads to read (RecursionError) or names no base as a string, so the note and the advice are as without
    a draft; a render of the verify page that fails on that file exits 3 (rendered_verify_page)."""
    import json

    site_json = REPO_ROOT / "site-src" / "site.json"
    try:
        if not stat.S_ISREG(os.lstat(site_json).st_mode):
            return None
        config = json.loads(site_json.read_text(encoding="utf-8", errors="strict"))
    except (OSError, UnicodeError, ValueError, RecursionError):  # JSONDecodeError is a ValueError
        return None
    base = config.get("base") if isinstance(config, dict) else None
    return base if isinstance(base, str) and base != "/" else None


def draft_advice(base: str) -> str:
    """The advice when the verify page is not the render while site-src/site.json names ``base``, a base other than /,
    so a draft is staged (staged_draft)."""
    return (f"site-src/site.json names base {base}, so a draft is staged: tools/build-site.py writes only the draft, "
            f"and tools/set-release-links.py writes site/_redirects, site-src/release.json, INSTALL.md, the modified "
            f"dates and the hosted static_files entries in site-src/site.json, the draft's pages and, on the hosted "
            f"zip side, "
            f"site/_headers, site/downloads/SHA256SUMS and, on a flip, the .zip.sha256 sidecars of the release, "
            f"so neither writes the live verify page, and this gate "
            f"renders that page at base / from the sources, the draft's changes included. Promotion after the owner "
            f"approves "
            f"it is the remedy: the pull request of step 5 under \"Staging at /draft/ and promotion\" in "
            f".baseline/README.md, of which tools/build-site.py --base / --promote is 1 step")


def first_difference(written: bytes, rendered: bytes) -> str:
    """Where ``written`` first departs from ``rendered``, by line, for the report."""
    lines, expected = written.split(b"\n"), rendered.split(b"\n")
    for number, (line, wanted) in enumerate(zip(lines, expected), start=1):
        if line != wanted:
            return f"first at line {number}"
    return f"the page has {len(lines)} lines, the render {len(expected)}"


class PageReader(HTMLParser):
    """The verify page, or a part of it, as parsed markup, as download_block_problems reads it: the id, the class
    names and the value of each attribute of each element, and the text outside scripts and styles, with character
    references decoded and runs of whitespace read as 1 space, so that the order of attributes, their quoting and
    the markup between words do not change what a rule sees; the same of the markup inside each comment, read
    apart (comment_text); and, at the offset of each start tag, the elements open there (open_at). Hidden elements
    are read like any other. An end tag closes the nearest open element of its name only when no element of SCOPE,
    the boundaries of HTML's default scope, is open above it, and is otherwise ignored, so that ``</div>`` inside a
    ``template`` or ``</details>`` inside a ``table`` closes nothing outside it. That is the only part of HTML's tree
    building it models, and a browser builds some other markup otherwise, so the reader can find the block where
    build() writes it when a browser does not: examples are the block after ``<noscript></div><div class="doc">``,
    the same with ``select``, and ``<span><details></span>`` before step 1. Whole-page equality refuses such a page.
    tools/check-release-links.py and tools/check-release-checksum-live.py carry this class verbatim."""

    VOID = frozenset({"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track",
                      "wbr"})
    SCOPE = frozenset({"applet", "caption", "html", "marquee", "object", "table", "td", "template", "th"})

    def __init__(self, text: str) -> None:
        super().__init__(convert_charrefs=True)
        self.line_starts = [0] + [index + 1 for index, character in enumerate(text) if character == "\n"]
        self.open: list[tuple[str, tuple[tuple[str, str | None], ...]]] = []
        self.open_at: dict[int, tuple[tuple[str, tuple[tuple[str, str | None], ...]], ...]] = {}
        self.starts: list[str] = []
        self.ids: list[str] = []
        self.classes: list[str] = []
        self.values: list[str] = []
        self.chunks: list[str] = []
        self.comments: list[str] = []
        self.skipping = 0
        self.feed(text)
        self.close()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        line, column = self.getpos()
        self.open_at[self.line_starts[line - 1] + column] = tuple(self.open)
        self.starts.append(tag)
        for name, value in attrs:
            if value is None:
                continue
            self.values.append(value)
            if name == "id":
                self.ids.append(value.strip())
            elif name == "class":
                self.classes += [part for part in re.split(r"[ \t\n\f\r]+", value) if part]
        if tag in ("script", "style"):
            self.skipping += 1
        if tag not in self.VOID:
            self.open.append((tag, tuple(attrs)))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        # As in a browser, a self-closing tag leaves an element open unless it is void or inside svg or math.
        self.handle_starttag(tag, attrs)
        if tag not in self.VOID and any(name in ("svg", "math") for name, _ in self.open[:-1]):
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style") and self.skipping:
            self.skipping -= 1
        for index in range(len(self.open) - 1, -1, -1):
            if self.open[index][0] == tag:
                del self.open[index:]
                break
            if self.open[index][0] in self.SCOPE:
                break

    def handle_data(self, data: str) -> None:
        if not self.skipping:
            self.chunks.append(data)

    def handle_comment(self, data: str) -> None:
        inner = PageReader(data)
        self.ids += inner.ids
        self.classes += inner.classes
        self.values += inner.values
        self.comments.append(inner.text())
        self.comments += inner.comments

    def text(self) -> str:
        return re.sub(r"\s+", " ", "".join(self.chunks))

    def comment_text(self) -> str:
        return re.sub(r"\s+", " ", " ".join(self.comments))


def checksum_paths(redirects: str) -> set[str]:
    """The site paths that serve the checksum file: each source in ``redirects`` (site/_redirects) whose target is
    a .sha256 file or another such path, in lower case, with each run of slashes read as 1 and without a final
    slash."""
    rules = [line.split()[:2] for line in redirects.splitlines()
             if len(line.split()) >= 2 and not line.split()[0].startswith("#")]
    paths: set[str] = set()
    while True:
        found = {re.sub(r"/+", "/", source).rstrip("/").lower() for source, target in rules
                 if targets_checksum(target, paths)}
        if found <= paths:
            return paths
        paths |= found


def targets_checksum(value: str, paths: set[str]) -> bool:
    """Whether ``value``, read as a link on the verify page, reaches the checksum file: a .sha256 file at any
    address, or a path in ``paths`` (checksum_paths) at any host, with each run of slashes read as 1. A value
    that is not a URL reaches nothing."""
    try:
        path = urllib.parse.unquote(urllib.parse.urlsplit(urllib.parse.urljoin(VERIFY_URL, value.strip())).path)
    except ValueError:
        return False
    path = re.sub(r"/+", "/", path).lower()
    return path.endswith(".sha256") or path.rstrip("/") in paths


def download_block(version: str, checksum: str) -> str:
    """The verify page's download block as tools/build-site.py writes it for ``version``, the tag v``version`` and
    ``checksum`` (verify_download_block): steps 1 to 3, with the published checksum, the link to its file and step
    3, or, for the zero placeholder, the not-yet-published note. Raises LookupError when the generator cannot
    render it. Both gates carry this function verbatim, as download_block_problems says."""
    try:
        module = types.ModuleType("build_site")
        module.__file__ = str(GENERATOR)
        exec(compile(GENERATOR.read_bytes(), str(GENERATOR), "exec", dont_inherit=True), module.__dict__)
        return module.verify_download_block(module.REPO_ROOT, version, f"v{version}", checksum)
    # SystemExit too, so that a generator that exits while it loads or renders is reported as one that cannot render
    # (exit 3), never as the generator's own exit code.
    except (Exception, SystemExit) as error:
        # The message gives the type and the text: the text of an OSError names its file, and a bare SystemExit, whose
        # text is empty, shows as its type alone. The text can hold a file name or a value of an input, so it is
        # written as 1 line of ASCII: a backslash, a line break and each character outside ASCII as an escape.
        detail = ": ".join(part for part in (type(error).__name__, str(error)) if part)
        detail = detail.encode("unicode_escape").decode("ascii")
        raise LookupError(f"tools/build-site.py could not render the verify page's download block: {detail}") from error


def letters(source: str) -> str:
    """The letters of ``source`` in order, as PENDING_NOTE reads them: each character that Python counts as a letter
    (str.isalpha) and that is not in IGNORABLE, with every other character left out."""
    return "".join(character for character in IGNORABLE.sub("", source) if character.isalpha())


def download_block_problems(text: str, block: str, redirects: str) -> list[str]:
    """The rule of the verify page in either state, 1 problem for each part ``text`` breaks: it carries ``block``,
    the download block tools/build-site.py renders for that state (download_block), exactly once and byte for byte,
    as a start tag that the parsed page opens inside exactly the elements that build() writes around it
    (BLOCK_ANCESTORS), in a page with 1 html and 1 body start tag; and no other part of the page, comments, scripts
    and hidden elements included, carries the checksum element's id, the class sum, the not-yet-published note or the
    earlier note it replaced (PENDING_NOTE, read in the letters of each part, also of a decoded attribute value such
    as an aria-label or a title), "published checksum" wording, a 64 digit hexadecimal value (in the text, also in
    groups split by whitespace, hyphens or colons, HEX_GROUPS), a link to a .sha256 file or to a path that
    ``redirects`` (site/_redirects) sends there, or a step that tells the reader not to install the file. It does not
    read the meaning of other prose, so a reworded or contradicting step outside the block passes it, nor the
    stylesheet and script files the page loads.
    tools/check-release-links.py and tools/check-release-checksum-live.py carry this function, download_block,
    PageReader, checksum_paths, targets_checksum and the patterns and constants they read verbatim, and
    tools/test-release-checksum-live.py requires that the 2 copies match. A page whose comments nest too deeply for
    PageReader, which reads each comment's markup apart, is 1 problem, never an uncaught RecursionError."""
    found = text.count(block)
    if found != 1:
        return [f"does not carry the download block that tools/build-site.py writes for this state exactly once, "
                f"byte for byte (found {found})"]
    start = text.index(block)
    rests = (text[:start], text[start + len(block):])
    try:
        page = PageReader(text)
        parts = [PageReader(rest) for rest in rests]
    except RecursionError:
        return ["nests comments too deeply to be read"]
    problems: list[str] = []
    if page.open_at.get(start) != BLOCK_ANCESTORS or page.starts.count("html") != 1 or page.starts.count("body") != 1:
        problems.append("does not carry the download block where tools/build-site.py writes it")
    paths = checksum_paths(redirects)
    for rest, part in zip(rests, parts):
        sources = (rest, part.text(), part.comment_text())
        if SUM_ID in rest.lower() or SUM_ID in (value.lower() for value in part.ids):
            problems.append("carries the checksum element's id outside the download block")
        if "sum" in part.classes:
            problems.append("carries the class sum outside the download block")
        if any(PENDING_NOTE.search(letters(source)) for source in (*sources, *part.values)):
            problems.append("carries the not-yet-published note outside the download block")
        if any(PUBLISHED_WORDING.search(source) for source in sources):
            problems.append('says "published checksum" outside the download block')
        if (any(HEX64.search(source) for source in (*sources, *part.values))
                or any(HEX_GROUPS.search(source) for source in sources[1:])):
            problems.append("carries a 64 digit hexadecimal value outside the download block")
        if ".sha256" in rest.lower() or any(targets_checksum(value, paths) for value in part.values):
            problems.append("links a .sha256 checksum file outside the download block")
        if any(REJECTING_STEP.search(source) for source in sources):
            problems.append("has a step that tells the reader not to install the file outside the download block")
    return list(dict.fromkeys(problems))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(f"{sys.argv[0]}: unknown argument {sys.argv[1]!r}; this check takes no argument", file=sys.stderr)
        sys.exit(2)
    sys.exit(main())
