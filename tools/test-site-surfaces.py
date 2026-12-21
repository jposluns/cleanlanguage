#!/usr/bin/env python3
"""Behavioural cases and the byte pin for tools/check-site-surfaces.py.

The suite holds the site-wide allow gate 4 ways:

1. The byte pin: the gate file must hash to GATE_SHA256, recorded here by a
   reviewer with the change that lands it, so a 1 byte change to the gate
   stops every case below from running until the pin is re-recorded in the
   same reviewed change. The 2 tools the gate loads its readings from are
   pinned by their own suites (tools/test-install-page.py pins
   tools/check-install-page.py; tools/test-build-site.py and
   tools/test-gensrc-regenerate.py hold tools/build-site.py).

2. The payload corpus: a permanent refusal case for each payload class the
   gate must refuse (forged and replayed values, split, grouped, confusable
   and entity spellings, refused channels and layouts). Each case copies a pristine
   fixture of the committed tree, injects the payload into a built page or a
   deployed file, runs the gate whole in a subprocess, and requires exit 1
   with the expected report. The pristine fixture itself must pass (the
   false-positive regression): the committed site is the proof that every
   stated allowance is sufficient, and a case that removes an allow-file
   entry or adds an unused one must fail, so the enumeration binds both ways.
   ACCEPTANCES holds the layouts the gate must keep accepting (the hosted
   prior pair among them), and UNREADABLE the inputs it must exit 3 on.

3. The mutation matrix: for each named weakening of an allow rule, the suite
   writes a mutated copy of the gate beside copies of the tools it loads and
   requires one of 4 directions. In 3 of them the weakening must flip a
   named behavioural case: a payload the real gate refuses passes the
   mutated gate (payload-passes), the pristine fixture that the real gate
   accepts fails it (pristine-fails), or an unreadable input the real gate
   exits 3 on passes it (unreadable-passes). The 4th direction, payload-held,
   binds the gate's 2 foreign-content layers to each other: the weakened
   gate must still refuse the named payload, and its report must hold the
   surviving layer's own fragment, so exit 1 must not flip there. Either
   way, a named rule is not held only by the byte pin.
   The matrix is an enumeration, not a completeness claim: a branch outside
   it is held only by the byte pin until a mutation is added here.

4. The derived-set walks: the gate is imported in-process once (after its
   byte pin has passed) and (a) its grouped-run reading is called on 8
   forged 8-digit hex groups joined by each code point from 0 to 0x10FFFF
   that is not a letter or a digit, every one of which must be refused,
   and (b) its character allowlist is called on each code point of every
   refused class (Default_Ignorable_Code_Point from this suite's own copy
   of the standard's ranges, the categories Cf, Co, Cn, Cs, Zl and Zp, and
   the Cc controls other than tab, line feed and carriage return), probed
   bare and behind a letter base, every probe of which must be refused: a
   gate that loses a default-ignorable combining range still refuses the
   bare mark through its combining-mark anchor, so only the letter-base
   probe can see that loss. Each combining mark outside the refused
   classes must be refused behind a digit base and must pass behind a
   letter base. The walks derive those sets on their own, from
   str.isalnum, unicodedata and the recorded ranges, and probe the gate in
   batches, one reading call for many code points, with every refusal read
   back per code point, so a gate whose derivation reverts to a hand list
   or loses a recorded range fails here on every code point it misses,
   even if the byte pin is re-recorded.

Run with: python3 -I tools/test-site-surfaces.py
"""

from __future__ import annotations

import hashlib
import importlib.util
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS = REPO_ROOT / "tools"
GATE = TOOLS / "check-site-surfaces.py"
# The tools the gate loads its readings and generator values from; a mutated
# copy of the gate runs beside unmutated copies of these.
LOADED_TOOLS = ("check-install-page.py", "build-site.py")

# The byte pin of the gate. A reviewer records the new digest here in the same
# reviewed change as any change to tools/check-site-surfaces.py; until then,
# every case below refuses to run.
GATE_SHA256 = "be43c3ae7d3fce2b0fa3f90f15d8725c91114b0a711d60ed28046e019bc2db1f"

RECORDED_CHECKSUM = "5fd540f8033c867d2c602bd964acc3dd81178125b9004c119f15c03fbe70c5a8"
FORGED_HEX = "deadbeef" * 8
FULLWIDTH_HEX = "\uff44\uff45\uff41\uff44\uff42\uff45\uff45\uff46" * 8

# Every Default_Ignorable_Code_Point, as (first, last) code point ranges from
# DerivedCoreProperties.txt of the Unicode Character Database, version 16.0.0
# (unicodedata.unidata_version on Python 3.14), recorded here independently
# of the gate's DEFAULT_IGNORABLE_RANGES, so the character-allowlist walk
# binds the gate's recorded ranges from outside the gate.
SUITE_DEFAULT_IGNORABLE = frozenset(chr(code) for first, last in (
    (0x00AD, 0x00AD), (0x034F, 0x034F), (0x061C, 0x061C), (0x115F, 0x1160), (0x17B4, 0x17B5), (0x180B, 0x180F),
    (0x200B, 0x200F), (0x202A, 0x202E), (0x2060, 0x206F), (0x3164, 0x3164), (0xFE00, 0xFE0F), (0xFEFF, 0xFEFF),
    (0xFFA0, 0xFFA0), (0xFFF0, 0xFFF8), (0x16FE4, 0x16FE4), (0x1BCA0, 0x1BCA3), (0x1D173, 0x1D17A),
    (0xE0000, 0xE0FFF),
) for code in range(first, last + 1))


def gate_bytes() -> bytes:
    return GATE.read_bytes()


def pin_problem(data: bytes) -> str | None:
    digest = hashlib.sha256(data).hexdigest()
    if digest == GATE_SHA256:
        return None
    return (f"tools/check-site-surfaces.py has sha256 {digest}, not the recorded GATE_SHA256 {GATE_SHA256}; "
            "record the reviewed digest in tools/test-site-surfaces.py in the same change")


def build_fixture(base: Path) -> Path:
    """A pristine copy of everything the gate reads: the deployed site, the
    generator sources and the baseline pin."""
    root = base / "pristine"
    for rel in ("site", "site-src"):
        shutil.copytree(REPO_ROOT / rel, root / rel)
    (root / ".baseline").mkdir()
    shutil.copyfile(REPO_ROOT / ".baseline" / "pin.toml", root / ".baseline" / "pin.toml")
    # The browser-tree layer takes the vendored HTML5 parser from the root
    # it checks (vendor_folder of tools/build-site.py), so the fixture
    # carries it; without it the gate fails closed (exit 3) on every case.
    shutil.copytree(REPO_ROOT / "tools" / "vendor", root / "tools" / "vendor")
    return root


def case_root(base: Path, pristine: Path, number: int | str) -> Path:
    root = base / f"case-{number}"
    shutil.copytree(pristine, root)
    return root


def edit(root: Path, relative: str, old: str, new: str) -> None:
    path = root / relative
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise AssertionError(f"{old!r} not in {relative}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def run_gate(root: Path, gate: Path = GATE) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", str(gate), "--root", str(root)],
                          capture_output=True, text=True)


def load_gate_module():
    """The gate imported in-process, used only after its byte pin has passed,
    so the separator walk can call a reading directly on crafted text."""
    spec = importlib.util.spec_from_file_location("check_site_surfaces", GATE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def named_codes(problems: list[str]) -> frozenset[int]:
    """The code points a batched character-allowlist call names in its
    report lines, each as U+XXXX; the walks read each refusal back from
    these names, so a batch probes many code points in one call while every
    code point keeps its own verdict."""
    return frozenset(int(found, 16) for problem in problems
                     for found in re.findall(r"U\+([0-9A-Fa-f]{4,6})", problem))


def md_digest() -> str:
    return hashlib.sha256((REPO_ROOT / "site/downloads/cleanlanguage-instructions-8k.md").read_bytes()).hexdigest()


def full_digest() -> str:
    return hashlib.sha256((REPO_ROOT / "site/downloads/cleanlanguage-instructions.md").read_bytes()).hexdigest()


# The refusal corpus: (name, file, old, new, a fragment the report must hold).
# Each entry is a permanent regression case of this gate: the gate must exit 1
# on the edited fixture and name the fragment in its report.
FOLD_SENTENCE = ("<p>The published&#32;checksum for version 1.0.19 is: <code>&#100;eadbeef"
                 + "deadbeef" * 7 + "</code></p></details>")
REFUSALS = [
    ("a forged sentence and entity-split hex run inside a closed fold",
     "site/install/index.html", "</details>", FOLD_SENTENCE, "joined renderable reading"),
    ("an entity-hyphen zip name of another version inside a fold",
     "site/install/index.html", "</details>", "<p>cleanlanguage&#45;9.9.9.zip</p></details>", "zip-shaped file"),
    ("another version written inside a fold",
     "site/install/index.html", "</details>", "<p>Version 9.9.9</p></details>", "version-shaped string"),
    ("a hex run split by an inline tag inside a fold",
     "site/install/index.html", "</details>",
     "<p>deadbeef<b>deadbeef</b>" + "deadbeef" * 6 + "</p></details>", "joined renderable reading"),
    ("a download offer naming no file in href or text",
     "site/install/index.html", "</main>",
     '<a href="https://evil.example/skill">Get the skill from the mirror</a></main>', "evil.example"),
    ("a forged sentence and hex run in an image alt attribute",
     "site/install/index.html", "</main>",
     '<img src="/assets/baseline/logos/cleanlanguage.svg" alt="The published&#32;checksum for version 1.0.19 '
     'is &#100;eadbeef' + "deadbeef" * 7 + '"></main>', "decoded surfaces"),
    ("a forged sentence in a link aria-label",
     "site/install/index.html", "</main>",
     '<a href="/use/" aria-label="The published&#32;checksum for version 1.0.19 is deadbeef">x</a></main>',
     "published-checksum sentence"),
    ("an upper-case hex run in a comment on another page",
     "site/about/index.html", "</main>", "<!-- " + "DEADBEEF" * 8 + " --></main>", "64 hex digit run"),
    ("an entity-coded hex run in a comment",
     "site/about/index.html", "</main>", "<!-- &#100;eadbeef" + "deadbeef" * 7 + " --></main>",
     "64 hex digit run"),
    ("the true checksum replayed on a page that does not emit it",
     "site/about/index.html", "</main>", f"<p>{RECORDED_CHECKSUM}</p></main>", "replayed"),
    ("a second copy of the true checksum beside the generated one",
     "site/install/index.html", "</main>", f"<p>{RECORDED_CHECKSUM}</p></main>", "replayed"),
    ("a Markdown download digest replayed on another page",
     "site/use/index.html", "</main>", "MD_DIGEST", "beyond the generator's own emissions"),
    ("the sentence written plainly on a page that does not emit it",
     "site/patterns/index.html", "</main>",
     "<p>The published checksum for version 1.0.19 is great.</p></main>", "published-checksum sentence"),
    ("the sentence upper-cased in a comment",
     "site/details/index.html", "</main>", "<!-- THE PUBLISHED CHECKSUM FOR VERSION --></main>",
     "published-checksum sentence"),
    ("a release link to another repository with the real zip name",
     "site/use/index.html", "</main>",
     '<a href="https://github.com/evil/cleanlanguage/releases/download/v1.0.19/cleanlanguage-1.0.19.zip">zip</a>'
     "</main>", "external address"),
    ("a percent-encoded release link to another version",
     "site/use/index.html", "</main>",
     '<a href="https://github.com/jposluns/cleanlanguage/releases/download/v9.9.9/cleanlanguage%2D9.9.9.zip">x'
     "</a></main>", "percent-encoding"),
    ("a releases/latest download link",
     "site/use/index.html", "</main>",
     '<a href="https://github.com/jposluns/cleanlanguage/releases/latest/download/cleanlanguage-1.0.19.zip">x'
     "</a></main>", "external address"),
    ("a soft-hyphen split hex run in visible text",
     "site/use/index.html", "</main>", "<p>" + "deadbeef\u00ad" * 8 + "</p></main>", "64 hex digit run"),
    ("a fullwidth hex run in visible text",
     "site/use/index.html", "</main>", f"<p>{FULLWIDTH_HEX}</p></main>", "64 hex digit run"),
    ("a zero-width split copy of the sentence",
     "site/use/index.html", "</main>",
     "<p>The pub\u200blished checksum for ver\u200bsion 1.0.19</p></main>", "published-checksum sentence"),
    ("a confusable-hyphen zip name of another version",
     "site/use/index.html", "</main>", "<p>cleanlanguage\u20109.9.9.zip</p></main>", "zip-shaped file"),
    ("a baseline asset loaded at a version off the pin",
     "site/about/index.html", "baseline.css?v=1.18.0", "baseline.css?v=9.9.9", "version-shaped string"),
    ("a baseline asset loaded at the release version instead of the pin",
     "site/about/index.html", "baseline.css?v=1.18.0", "baseline.css?v=1.0.19", ".baseline/pin.toml pins"),
    ("a SHA256SUMS line that disagrees with the committed zip",
     "site/downloads/SHA256SUMS", "5fd540f8", "aaaa40f8", "hashes to"),
    ("a sidecar digest that disagrees with the committed zip",
     "site/downloads/cleanlanguage-1.0.19.zip.sha256", "5fd540f8", "aaaa40f8", "hashes to"),
    ("a planted text file under site/ carrying the sentence",
     "NEW:site/notes.log", "", "The published checksum for version 1.0.19 is deadbeef.\n",
     "published-checksum sentence"),
    ("an allow-file entry the site uses, removed",
     "site-src/external-urls.txt", "https://www.apache.org/licenses/LICENSE-2.0\n", "", "external address"),
    ("an allow-file entry that no deployed file uses",
     "site-src/external-urls.txt", "https://schema.org\n",
     "https://schema.org\nhttps://unused.example/x\n", "no deployed file uses"),
    ("a scheme-relative address on a page",
     "site/use/index.html", "</main>", '<a href="//evil.example/skill">x</a></main>', "scheme-relative"),
    ("a download link under /downloads/ naming no committed file",
     "site/use/index.html", "</main>", '<a href="/downloads/cleanlanguage-9.9.9.zip">x</a></main>',
     "not a committed file"),
    ("a hex run split by a comment in its paragraph",
     "site/use/index.html", "</main>",
     "<p>" + "deadbeef" * 4 + "<!-- note -->" + "deadbeef" * 4 + "</p></main>", "joined renderable reading"),
    ("a hex run joined across a hidden block element",
     "site/use/index.html", "</main>",
     "<p>" + "deadbeef" * 4 + '<div class="vh"></div>' + "deadbeef" * 4 + "</p></main>",
     "joined renderable reading"),
    ("a hex run joined across a block element with the hidden attribute",
     "site/use/index.html", "</main>",
     "<p>" + "deadbeef" * 4 + "<div hidden></div>" + "deadbeef" * 4 + "</p></main>",
     "joined renderable reading"),
    ("the sentence split across 2 paragraphs",
     "site/use/index.html", "</main>",
     "<p>The published checksum</p><p>for version 1.0.19</p></main>", "published-checksum sentence"),
    ("a zip name that wraps the recorded version in another name",
     "site/use/index.html", "</main>", "<p>cleanlanguage-plus-1.0.19.zip</p></main>", "zip-shaped file"),
    ("a fullwidth-digit zip name of another version",
     "site/use/index.html", "</main>",
     "<p>cleanlanguage-９.９.９.zip</p></main>", "zip-shaped file"),
    ("an allowed address with a percent-encoding that cannot be decoded",
     "site/use/index.html", "</main>",
     '<a href="https://github.com/jposluns/cleanlanguage/releases/download/v1.0.19/cleanlanguage-1.0.19.zip%">x'
     "</a></main>", "percent-encoding"),
    ("a lure whose text names the zip while its href leaves the site",
     "site/use/index.html", "</main>",
     '<a href="https://evil.example/mirror">download cleanlanguage-1.0.19.zip</a></main>', "external address"),
]

# The confusable and homoglyph spellings the shared normalization must keep
# reading (CONFUSABLES of tools/check-install-page.py): each writes a zip name
# of another version, or the sentence, with 1 substituted character, and must
# be refused like the plain spelling.
ZIP_CONFUSABLES = {
    "-": "‐‒–—―−",
    ".": "·‧。",
    "c": "с", "e": "е", "a": "аα", "l": "ӏ", "g": "ɡ",
    "u": "υ", "i": "іι", "p": "рρ",
}
SENTENCE_CONFUSABLES = {
    "v": "ν", "o": "οо", "s": "ѕ", "h": "һ", "d": "ԁ",
}
for plain, lookalikes in sorted(ZIP_CONFUSABLES.items()):
    for lookalike in lookalikes:
        REFUSALS.append((
            f"a zip name of another version whose {plain!r} is U+{ord(lookalike):04X}",
            "site/use/index.html", "</main>",
            "<p>" + "cleanlanguage-9.9.9.zip".replace(plain, lookalike, 1) + "</p></main>",
            "zip-shaped file"))
for plain, lookalikes in sorted(SENTENCE_CONFUSABLES.items()):
    for lookalike in lookalikes:
        REFUSALS.append((
            f"the sentence whose {plain!r} is U+{ord(lookalike):04X}",
            "site/use/index.html", "</main>",
            "<p>" + "The published checksum for version 1.0.19".replace(plain, lookalike, 1) + "</p></main>",
            "published-checksum sentence"))

# The last div pair of the about page's .doc region, so a payload lands inside
# an element with the doc class (where baseline.css gives section and article
# display: contents).
DOC_ANCHOR = "</div></div>\n</main>"
# The hidden-decoy, address, zip, version and artefact-layout corpus: each
# entry is a permanent refusal case of one spelling or layout the gate must
# refuse, and the hosted-pair layout is a permanent acceptance.
REFUSALS += [
    ("a hex run split by a hidden inline decoy",
     "site/use/index.html", "</main>",
     "<p><code>" + "deadbeef" * 4 + "<span hidden>x</span>" + "deadbeef" * 4 + "</code></p></main>",
     "the sighted reading"),
    ("a hex run split by a visually-hidden inline decoy",
     "site/use/index.html", "</main>",
     "<p><code>" + "deadbeef" * 4 + '<span class="vh">x</span>' + "deadbeef" * 4 + "</code></p></main>",
     "the sighted reading"),
    ("a forged sentence, version and hex run split by vh decoys on the install page",
     "site/install/index.html", "</main>",
     '<p>The published <span class="vh">z</span>checksum for version 9<span class="vh">z</span>.9.9 is: '
     "<code>" + "deadbeef" * 4 + '<span class="vh">z</span>' + "deadbeef" * 4 + "</code></p></main>",
     "the sighted reading"),
    ("a hex run split by an inline tag inside hidden text",
     "site/use/index.html", "</main>",
     "<p hidden>deadbeef<b>deadbeef</b>" + "deadbeef" * 6 + "</p></main>", "joined renderable reading"),
    ("an off-site link through percent-decoded userinfo host confusion",
     "site/about/index.html", "</main>",
     '<a href="https://cleanlanguage.ai%2f@evil.example/skill">mirror</a></main>', "percent-encoding"),
    ("a hex run split by an empty section inside the doc region",
     "site/about/index.html", DOC_ANCHOR,
     "<p><code>" + "deadbeef" * 4 + "<section></section>" + "deadbeef" * 4 + "</code></p>" + DOC_ANCHOR,
     "the sighted reading"),
    ("another version split by an empty section inside the doc region",
     "site/about/index.html", DOC_ANCHOR,
     "<p>Version 9<section></section>.9.9</p>" + DOC_ANCHOR, "version-shaped string"),
    ("a hex run split by an empty template element",
     "site/about/index.html", "</main>",
     "<p><code>" + "deadbeef" * 4 + "<template></template>" + "deadbeef" * 4 + "</code></p></main>",
     "the sighted reading"),
    ("a hex run split by a bare table cell outside a table",
     "site/about/index.html", "</main>",
     "<p><code>" + "deadbeef" * 4 + "<td></td>" + "deadbeef" * 4 + "</code></p></main>",
     "the sighted reading"),
    ("an own-origin absolute download link naming no committed file",
     "site/use/index.html", "</main>",
     '<a href="https://cleanlanguage.ai/downloads/cleanlanguage-skill.tar">tarball</a></main>',
     "not a committed file"),
    ("a meta refresh", "site/use/index.html", "</main>",
     '<meta http-equiv="refresh" content="0;url=//evil.example/"></main>', "meta refresh"),
    ("a scheme-relative srcset candidate", "site/use/index.html", "</main>",
     '<img src="/assets/baseline/logos/cleanlanguage.svg" srcset="//evil.example/x.jpg 1x"></main>',
     "scheme-relative"),
    ("an upper-case scheme address in visible text",
     "site/use/index.html", "</main>", "<p>HTTPS://evil.example/skill-mirror</p></main>", "external address"),
    ("a fullwidth scheme address in visible text",
     "site/use/index.html", "</main>",
     "<p>ｈｔｔｐｓ://evil.example/install.sh</p></main>", "external address"),
    ("a zero-width-split address in visible text",
     "site/use/index.html", "</main>", "<p>https&#8203;://evil.example/install.sh</p></main>",
     "external address"),
    ("an inline-tag-split address in visible text",
     "site/use/index.html", "</main>", "<p>htt<b>ps://evil.example/install.sh</b></p></main>",
     "external address"),
    ("an allow-listed address continued by a parenthesized suffix",
     "site/use/index.html", "</main>", "<p>https://posluns.ca/(evil.example)</p></main>", "external address"),
    ("a case-variant spelling of an allow-listed address",
     "site/use/index.html", "</main>", "<p>HTTPS://WWW.APACHE.ORG/LICENSES/LICENSE-2.0</p></main>",
     "external address"),
    ("a control-character address in a link",
     "site/use/index.html", "</main>", '<a href="\x08//evil.example/skill">x</a></main>', "control character"),
    ("a control-character javascript address in a link",
     "site/use/index.html", "</main>", '<a href="\x08javascript:alert(1)">x</a></main>', "control character"),
    ("a control-character reference address in a link, as html.unescape drops it",
     "site/use/index.html", "</main>", '<a href="&#8;//evil.example/skill">x</a></main>', "scheme-relative"),
    ("a javascript address in a link",
     "site/use/index.html", "</main>", '<a href="javascript:alert(1)">x</a></main>', "with the scheme"),
    ("a backslash address in a link",
     "site/use/index.html", "</main>", '<a href="/\\evil.example/skill">x</a></main>', "backslash"),
    ("a dot-segment download link",
     "site/use/index.html", "</main>", '<a href="../downloads/ghost.tar">x</a></main>', "not a committed file"),
    ("a percent-encoded internal path",
     "site/use/index.html", "</main>", '<a href="/%64ownloads/ghost.tar">x</a></main>', "percent-encoding"),
    ("a four-part version wrapping the recorded one",
     "site/use/index.html", "</main>", "<p>Version 1.0.19.2</p></main>", "version-shaped string"),
    ("a zero-padded version through a character reference",
     "site/use/index.html", "</main>", "<p>Version 0&#49;.0.19</p></main>", "version-shaped string"),
    ("a punctuation-bounded zip name",
     "site/use/index.html", "</main>", "<p>Download <code>cleanlanguage(1).zip</code></p></main>",
     "zip-shaped file"),
    ("a prefix-wrapped spelling of the recorded zip name",
     "site/use/index.html", "</main>", "<p><code>unofficial~cleanlanguage-1.0.19.zip</code></p></main>",
     "zip-shaped file"),
    ("a lure whose text names the zip while its href is an allow-listed external address",
     "site/use/index.html", "</main>",
     '<a href="https://posluns.ca/" target="_blank" rel="noopener noreferrer">cleanlanguage-1.0.19.zip</a>'
     "</main>", "does not serve that artefact"),
    ("a lure whose text names the zip while its href is an internal page",
     "site/use/index.html", "</main>", '<a href="/use/">cleanlanguage-1.0.19.zip</a></main>',
     "does not serve that artefact"),
    ("a lure whose text names an instructions download while its href is another file",
     "site/use/index.html", "</main>",
     '<a href="/README.md">cleanlanguage-instructions.md</a></main>', "does not serve that artefact"),
    ("the published-checksum id planted on another page",
     "site/about/index.html", "</main>", '<p id="published-checksum">x</p></main>',
     "the id published-checksum"),
    ("an emptied SHA256SUMS", "NEW:site/downloads/SHA256SUMS", "", "", "is empty"),
    ("a checksum file silenced about the skill zip",
     "site/downloads/SHA256SUMS", RECORDED_CHECKSUM + "  cleanlanguage-1.0.19.zip\n", "", "does not name"),
    ("a SHA256SUMS line naming a file that is not committed",
     "site/downloads/SHA256SUMS", "\n", "\n" + "deadbeef" * 8 + "  ghost.txt\n", "not a committed file"),
    ("a malformed SHA256SUMS line",
     "site/downloads/SHA256SUMS", "\n", "\nnot a checksum line\n", "the checksum files hold"),
    ("a base element",
     "site/use/index.html", "</main>", '<base href="https://posluns.ca/"></main>', "base element"),
    ("an address written only as an attribute name",
     "site/use/index.html", "</main>", "<p https://evil.example/x>hello</p></main>", "evil.example"),
    ("an entity-coded hex run in style content",
     "site/use/index.html", "</main>",
     "<style>/* &#100;eadbeef" + "deadbeef" * 7 + " */</style></main>", "decoded surfaces"),
    ("an entity-coded hex run in a CDATA declaration",
     "site/use/index.html", "</main>",
     "<![CDATA[&#100;eadbeef" + "deadbeef" * 7 + "]]></main>", "decoded surfaces"),
    ("a generated checksum emission removed from the install page",
     "site/install/index.html", RECORDED_CHECKSUM, "the value was removed here", "is missing"),
    ("a planted text file under site/ carrying a literal hex run",
     "NEW:site/notes-raw.log", "", "deadbeef" * 8 + "\n", "no checksum-shaped value is written"),
    ("a planted text file under site/ carrying a fullwidth hex run",
     "NEW:site/notes-fold.log", "", FULLWIDTH_HEX + "\n", "confusable or compatibility"),
    ("an extra page file that site-src/site.json does not generate",
     "NEW:site/extra/index.html", "", "<!doctype html>\n<p>hello</p>\n",
     "not a page site-src/site.json generates"),
    ("a version other than the recorded one in the instructions page's embedded text",
     "site/for-ai/index.html", "Version: 1.0.19", "Version: 9.9.9", "version-shaped string"),
    ("the sidecar of the skill zip naming the plugin zip instead", "SIDE_SWAP", "", "", "stands beside"),
    ("the committed skill zip swapped with its checksum files rewritten together", "ZIP_SWAP", "", "",
     "cannot disagree"),
    ("the committed skill zip removed with its checksum files", "ZIP_REMOVE", "", "",
     "the recorded skill zip is committed"),
]

# The parser-divergence, redirect, artefact-layout and grouped-run corpus:
# each entry is a permanent refusal case of one spelling or layout the gate
# must refuse. GROUPED_TRUE is the recorded checksum in shown groups of 8.
GROUPED_TRUE = " ".join(RECORDED_CHECKSUM[i:i + 8] for i in range(0, 64, 8))
REFUSALS += [
    ("a self-closing anchor spelling that would close with an empty label",
     "site/use/index.html", "</main>",
     '<a href="https://posluns.ca/" />cleanlanguage-1.0.19.zip<span class="vh"> note</span></a></main>',
     "does not serve that artefact"),
    ("a hex run split by a self-closing vh span decoy",
     "site/use/index.html", "</main>",
     "<p><code>" + "deadbeef" * 4 + '<span class="vh" />z</span>' + "deadbeef" * 4 + "</code></p></main>",
     "the sighted reading"),
    ("a hex run split by a vh decoy between aria-hidden chunks",
     "site/use/index.html", "</main>",
     '<p><code><span aria-hidden="true">' + "deadbeef" * 4 + '</span><span class="vh">x</span>'
     '<span aria-hidden="true">' + "deadbeef" * 4 + "</span></code></p></main>", "the sighted reading"),
    ("a hex run split by a vh decoy between inert chunks",
     "site/use/index.html", "</main>",
     "<p><code><span inert>" + "deadbeef" * 4 + '</span><span class="vh">x</span><span inert>'
     + "deadbeef" * 4 + "</span></code></p></main>", "the sighted reading"),
    ("another version shown through aria-hidden chunks around a vh decoy",
     "site/verify/index.html", "</main>",
     '<p>Version <span aria-hidden="true">1.0.</span><span class="vh">x</span>'
     '<span aria-hidden="true">99</span> ships.</p></main>', "version-shaped string"),
    ("a lure label shown through aria-hidden beside a vh decoy label",
     "site/use/index.html", "</main>",
     '<a href="/about/"><span aria-hidden="true">cleanlanguage-1.0.19.zip</span>'
     '<span class="vh">About</span></a></main>', "does not serve that artefact"),
    ("another version split by a duplicate-class decoy whose first class wins",
     "site/verify/index.html", "</main>",
     '<p>Version 1.0.<span class="vh" class="">x</span>99 ships.</p></main>', "version-shaped string"),
    ("a lure whose duplicate href's first value wins in a browser",
     "site/use/index.html", "</main>",
     '<a href="https://posluns.ca/" href="/downloads/cleanlanguage-1.0.19.zip">cleanlanguage-1.0.19.zip</a>'
     "</main>", "does not serve that artefact"),
    # The anchor opens after every other link on the page, so the nested-
    # anchor refusal stays quiet and only the unclosed-anchor record can
    # tie the label.
    ("a link labelled with the zip name left unclosed at the page end",
     "site/use/index.html", "</html>", '<a href="/use/">cleanlanguage-1.0.19.zip</html>',
     "does not serve that artefact"),
    ("an own-origin dot-segment download link naming no committed file",
     "site/use/index.html", "</main>",
     '<a href="https://cleanlanguage.ai/about/../downloads/missing.md" target="_blank" '
     'rel="noopener noreferrer">mirror</a></main>', "not a committed file"),
    ("an own-origin absolute link to a path that does not exist",
     "site/use/index.html", "</main>",
     '<a href="https://cleanlanguage.ai/mirror/skill/">mirror</a></main>', "does not exist"),
    ("a bare /downloads/ link",
     "site/use/index.html", "</main>", '<a href="/downloads/">all downloads</a></main>', "not a committed file"),
    ("a download offer on another host with a page-shaped path",
     "site/use/index.html", "</main>",
     '<a href="https://evil.example/use/">Get the skill from the mirror</a></main>', "external address"),
    ("a tab ahead of an allow-listed address in a link",
     "site/use/index.html", "</main>", '<a href="&#9;https://posluns.ca/">x</a></main>', "control character"),
    ("an information-separator byte ahead of a site path in a link",
     "site/use/index.html", "</main>", '<a href="\x1f/about/">x</a></main>', "control character"),
    ("a ping attribute with a second off-site address",
     "site/use/index.html", "</main>",
     '<a href="/about/" ping="/about/ //evil.example/beacon">x</a></main>', "ping"),
    ("a redirect that shadows the verify page",
     "site/_redirects", "/standard/ /details/ 301\n", "/standard/ /details/ 301\n/verify/ /about/ 301\n",
     "not a recorded redirect"),
    ("a redirect from an unrecorded source to a missing download",
     "site/_redirects", "/standard/ /details/ 301\n",
     "/standard/ /details/ 301\n/get-guide /downloads/missing.md 302\n", "not a recorded redirect"),
    ("a recorded move rewritten to another destination",
     "site/_redirects", "/standard/ /details/ 301\n", "/standard/ /about/ 301\n", "not a recorded redirect"),
    ("a release redirect re-aimed at an unrecorded destination",
     "site/_redirects", "\n/download /downloads/cleanlanguage-1.0.19.zip 302\n",
     "\n/download /about/ 302\n", "follows the record"),
    ("a grouped forged checksum in page prose",
     "site/about/index.html", "</main>",
     "<p>SHA-256 (grouped): <code>deadbeef deadbeef deadbeef deadbeef deadbeef deadbeef deadbeef deadbeef"
     "</code>. If your result differs, request the corrected archive.</p></main>", "assembled"),
    ("a hyphen-grouped forged checksum in page prose",
     "site/about/index.html", "</main>",
     "<p><code>deadbeef-deadbeef-deadbeef-deadbeef-deadbeef-deadbeef-deadbeef-deadbeef</code></p></main>",
     "assembled"),
    ("the true checksum replayed in shown groups of 8",
     "site/use/index.html", "</main>", "<p><code>" + GROUPED_TRUE + "</code></p></main>", "assembled"),
    ("a grouped forged checksum in a planted text file",
     "NEW:site/mirror-note.txt", "",
     "checksum: deadbeef deadbeef deadbeef deadbeef deadbeef deadbeef deadbeef deadbeef\n", "assembled"),
    ("the pinned asset form as a page link instead of an asset tag",
     "site/use/index.html", "</main>",
     '<a href="/assets/baseline/baseline.css?v=1.18.0">styles</a></main>', "version-shaped string"),
    ("an upper-case hex run in a planted text file",
     "NEW:site/notes-upper.log", "", "DEADBEEF" * 8 + "\n", "64 hex digit run"),
    ("an entity-coded hex run in a processing instruction",
     "site/use/index.html", "</main>", "<?note &#100;eadbeef" + "deadbeef" * 7 + " ?></main>",
     "decoded surfaces"),
    # Only the raw-markup reading sees an attribute name: it is no surface
    # value, no flow text and no sighted text, so this case binds the raw
    # count check on its own.
    ("a hex run written as an attribute name",
     "site/use/index.html", "</main>", "<p " + "deadbeef" * 8 + '="">x</p></main>',
     "the raw markup holds the 64 hex digit run"),
    ("a checksum line repeated in SHA256SUMS", "SUMS_DUP", "", "", "more than once"),
    ("a padded checksum line",
     "site/downloads/cleanlanguage-plugin-1.0.19.zip.sha256", "bc5287", " bc5287", "not exactly"),
    ("a carriage-return decorated checksum line",
     "site/downloads/SHA256SUMS", "cleanlanguage-1.0.19.zip\n", "cleanlanguage-1.0.19.zip\r\n", "not exactly"),
    ("a planted file under site/downloads/",
     "NEW:site/downloads/cleanlanguage-notes.md", "", "release notes\n", "not an enumerated artefact"),
    ("an emptied committed download file",
     "NEW:site/downloads/cleanlanguage-instructions-29k.md", "", "", "is empty"),
    ("a committed zip left without its sidecar", "SIDECAR_REMOVE", "", "", "sidecar"),
    ("the committed checksum file removed", "SUMS_REMOVE", "", "", "SHA256SUMS is missing"),
    ("the plugin zip removed with its checksum entries", "PLUGIN_REMOVE", "", "", "complete pair"),
    ("the release record reverted to the placeholder under release-state pages",
     "site-src/release.json", RECORDED_CHECKSUM, "0" * 64, "beyond the generator's own emissions"),
    # Version-shaped variants of the structural split payloads: the hex
    # variants above are also caught by the grouped-run rule, so these bind
    # the join and box rules on their own in the mutation matrix.
    ("another version split by an inline tag inside hidden text",
     "site/use/index.html", "</main>", "<p hidden>Version 9<b>.9.9</b></p></main>", "version-shaped string"),
    ("another version split by a bare table cell outside a table",
     "site/about/index.html", "</main>", "<p>Version 9<td></td>.9.9</p></main>", "version-shaped string"),
    ("another version split by an empty template element",
     "site/about/index.html", "</main>", "<p>Version 9<template></template>.9.9</p></main>",
     "version-shaped string"),
    ("a download link under /downloads/ naming a missing text file",
     "site/use/index.html", "</main>", '<a href="/downloads/notes.txt">notes</a></main>',
     "not a committed file"),
]

# The chain-accounting, refused-channel and redirect-record corpus: each
# entry is a permanent refusal case of one spelling or layout the gate must
# refuse.
REFUSALS += [
    # The grouped-run chain accounting: a forged grouped value glued through
    # separators onto the page's own generated digest is refused, never
    # exempted by the genuine contiguous run beside it.
    ("a grouped forged checksum chained onto a generated digest",
     "site/install/index.html", "</code><p>The compact instructions file",
     "</code><p>deadbeef deadbeef deadbeef deadbeef deadbeef deadbeef deadbeef deadbeef, the grouped "
     "spelling of the compact file's checksum.</p><p>The compact instructions file", "assembled"),
    # The refused hiding channels: a mechanism the gate cannot read is
    # refused outright, because no deployed page uses it.
    ("a hex run split by a style-hidden inline decoy",
     "site/use/index.html", "</main>",
     "<p><code>" + "deadbeef" * 4 + '<span style="display:none">z</span>' + "deadbeef" * 4
     + "</code></p></main>", "style attribute"),
    ("a hex run split by a decoy inside a zero-size svg",
     "site/use/index.html", "</main>",
     "<p><code>" + "deadbeef" * 4 + '<svg width="0" height="0"><defs><desc>z</desc></defs></svg>'
     + "deadbeef" * 4 + "</code></p></main>", "foreign-content"),
    ("a forged checksum split by markup inside an iframe srcdoc",
     "site/use/index.html", "</main>",
     # The q tag name holds no hex digit, so the splitting markup stays a
     # chain break for the grouped-run reading and only the srcdoc refusal
     # binds this payload.
     '<iframe srcdoc="<p>deadbeef<q>deadbeef</q>' + "deadbeef" * 6 + '</p>"></iframe></main>', "srcdoc"),
    # The grouped-run reading over attribute channels a browser can show.
    ("a grouped forged checksum in an image alt attribute",
     "site/use/index.html", "</main>",
     '<img src="/assets/baseline/logos/cleanlanguage.svg" alt="SHA-256: deadbeef deadbeef deadbeef '
     'deadbeef deadbeef deadbeef deadbeef deadbeef"></main>', "img@alt"),
    # The own-origin empty-segment refusal.
    ("an own-origin address with an empty path segment",
     "site/use/index.html", "</main>", '<a href="https://cleanlanguage.ai//about/">about</a></main>',
     "empty segment"),
    # The redirect record held per source: family, and the recorded version
    # in the release state; and the presence and no-repeat rules bound.
    ("/download re-aimed at the committed plugin zip",
     "site/_redirects", "\n/download /downloads/cleanlanguage-1.0.19.zip 302\n",
     "\n/download /downloads/cleanlanguage-plugin-1.0.19.zip 302\n", "follows the record"),
    ("the checksum redirect re-aimed at the generated zip address",
     "site/_redirects",
     "/download/checksum https://github.com/jposluns/cleanlanguage/releases/download/v1.0.19/"
     "cleanlanguage-1.0.19.zip.sha256 302\n",
     "/download/checksum https://github.com/jposluns/cleanlanguage/releases/download/v1.0.19/"
     "cleanlanguage-1.0.19.zip 302\n", "follows the record"),
    ("a recorded redirect line deleted",
     "site/_redirects", "/standard/ /details/ 301\n", "", "is missing"),
    ("a redirect source repeated with a recorded line",
     "site/_redirects", "/standard/ /details/ 301\n",
     "/standard/ /details/ 301\n/standard/ /details/ 301\n", "repeats the source"),
    # The downloads enumeration with no shape escape: a planted pair-shaped
    # artefact with its own correct sidecar is refused.
    ("a planted hosted-shape artefact with a correct sidecar", "HOSTED_PLANT", "", "",
     "not an enumerated artefact"),
    # The chain accounting's exact tolerance beside a digest: even a short
    # forged group glued through separators onto the page's own generated
    # digest is refused (at most 7 incidental hex digits pass).
    ("a short forged hex group chained onto a generated digest",
     "site/install/index.html", "</code><p>The compact instructions file",
     "</code><p>deadbeef deadbeef opens the compact file's checksum, its first sixteen digits grouped "
     "in eights.</p><p>The compact instructions file", "tolerated beside a recorded digest"),
    # The tolerance's exact boundary: with the page's own incidental label
    # digits in the chain (the a and 256 of its SHA-256 label, 4 digits),
    # a glued 4-digit forged group assembles the chain to exactly 8, one
    # over the limit of 7, so this case fails a gate whose limit is 8 or
    # more, binding DIGEST_CHAIN_GLUE_LIMIT at its exact value.
    ("a four-digit forged group glued onto a generated digest at the chain boundary",
     "site/install/index.html", "</code><p>The compact instructions file",
     "</code><p>dead opens the compact file's checksum, its first group's first half.</p>"
     "<p>The compact instructions file", "chains 8 hex digits"),
    # The self-closing foreign spelling: HTML5 honours the flag (a browser
    # pops <svg/> at once) while the gate reads it as an open start tag, so
    # it is refused outright; left unrefused, the raised foreign counter
    # would take every later attribute out of the grouped-run reading.
    ("a self-closing svg before a grouped alt attribute",
     "site/use/index.html", "</body>",
     '<svg width="0" height="0"/><img src="/assets/baseline/logos/cleanlanguage.svg" alt="SHA-256: '
     'deadbeef deadbeef deadbeef deadbeef deadbeef deadbeef deadbeef deadbeef"></body>', "self-closing"),
    ("a bare self-closing svg start tag",
     "site/use/index.html", "</body>", '<svg width="0" height="0"/></body>', "self-closing"),
    # The foreign element allowlist: inside svg or math only the element
    # names the deployed pages write there (FOREIGN_ALLOWED_ELEMENTS: path
    # and circle) are accepted. An HTML5 breakout start tag (img here)
    # pops the foreign element in a browser while the gate's counter
    # stays raised, which would take the grouped alt out of the
    # grouped-run reading, so any other start tag is refused outright,
    # naming the tag, foreignObject and an uppercase spelling included.
    ("a breakout img inside svg with a grouped alt attribute",
     "site/use/index.html", "</body>",
     '<svg width="0" height="0"><img src="/assets/baseline/logos/cleanlanguage.svg" alt="SHA-256: '
     'deadbeef deadbeef deadbeef deadbeef deadbeef deadbeef deadbeef deadbeef"></svg></body>',
     "the start tag img inside an svg or math element"),
    ("a foreignObject start tag inside svg",
     "site/use/index.html", "</body>",
     '<svg width="0" height="0"><foreignObject></foreignObject></svg></body>',
     "the start tag foreignobject inside an svg or math element"),
    ("an uppercase breakout start tag inside svg",
     "site/use/index.html", "</body>",
     '<svg width="0" height="0"><DIV></DIV></svg></body>',
     "the start tag div inside an svg or math element"),
    ("a text decoy directly inside a zero-size svg",
     "site/use/index.html", "</main>",
     "<p><code>" + "deadbeef" * 4 + '<svg width="0" height="0">z</svg>' + "deadbeef" * 4
     + "</code></p></main>", "foreign-content"),
    # The human-readable foreign attributes (aria-label, title) stay inside
    # the grouped-run reading: assistive technology speaks them as the
    # element's text while nothing is visually shown.
    ("a grouped forged checksum in a foreign aria-label",
     "site/use/index.html", "</main>",
     '<svg role="img" aria-label="SHA-256: deadbeef deadbeef deadbeef deadbeef deadbeef deadbeef '
     'deadbeef deadbeef"><path d="m0 0h8"/></svg></main>', "svg@aria-label"),
    # The skill sources pinned to the generated zip address exactly, never
    # to any other generated release address.
    ("/download re-aimed at the generated checksum address",
     "site/_redirects", "\n/download /downloads/cleanlanguage-1.0.19.zip 302\n",
     "\n/download https://github.com/jposluns/cleanlanguage/releases/download/v1.0.19/"
     "cleanlanguage-1.0.19.zip.sha256 302\n", "follows the record"),
]

# The foreign-content corpus: each case writes a payload on which a
# hand-written foreign-boundary model and the tree a browser builds can
# diverge, held by the gate's 2 independent layers (the token grammar over
# the foreign element stack, and the browser tree of the vendored HTML5
# parser).
GROUPED_FORGED = ("SHA-256: deadbeef deadbeef deadbeef deadbeef deadbeef deadbeef deadbeef deadbeef")
REFUSALS += [
    # A stray mismatched foreign end tag: HTML5 ignores </math> inside an
    # open svg (the svg stays open in a browser), so a reading that lowered
    # its boundary for it would scan the decoy text 'zz' as shown while a
    # sighted reader sees the two runs joined around the zero-size svg. The
    # token grammar refuses the end tag by name, and the browser tree holds
    # 'zz' as text inside the svg, so either layer alone refuses it.
    ("a mismatched math end tag inside an open svg before a text decoy",
     "site/use/index.html", "</main>",
     "<p><code>" + "deadbeef" * 4 + '<svg width="0" height="0"></math>zz</svg>' + "deadbeef" * 4
     + "</code></p></main>", "the end tag math inside an svg or math element"),
    ("an uppercase mismatched math end tag inside an open svg before a text decoy",
     "site/use/index.html", "</main>",
     "<p><code>" + "deadbeef" * 4 + '<svg width="0" height="0"></MATH>zz</svg>' + "deadbeef" * 4
     + "</code></p></main>", "the end tag math inside an svg or math element"),
    # A CDATA section inside svg: a browser reads <![CDATA[...]]> in foreign
    # content as character data (a real DOM text node a reader's textContent
    # holds whole) while the tokenizer reads a declaration, so the channel
    # is refused outright, and the browser tree refuses the text too.
    ("a CDATA section carrying a grouped forged checksum inside svg",
     "site/use/index.html", "</main>",
     '<svg width="0" height="0"><![CDATA[' + GROUPED_FORGED + "]]></svg></main>", "CDATA section"),
    ("a CDATA section outside foreign content",
     "site/use/index.html", "</main>",
     "<![CDATA[a plain marked section]]></main>", "CDATA section"),
    ("a comment inside svg",
     "site/use/index.html", "</main>",
     '<svg width="0" height="0"><!-- ' + GROUPED_FORGED + " --></svg></main>", "holds a comment"),
    ("a processing instruction inside svg",
     "site/use/index.html", "</main>",
     '<svg width="0" height="0"><?note ' + GROUPED_FORGED + " ?></svg></main>",
     "holds a processing instruction"),
    # The balanced self-closing spelling: <svg/> closed by a stray </svg>
    # leaves the token grammar's stack balanced and the browser tree empty,
    # so only the self-closing refusal objects, binding that rule on its
    # own (its mutation below requires this exact pair to pass unrefused).
    ("a self-closing svg start tag closed by a stray svg end tag",
     "site/use/index.html", "</main>", '<svg width="0" height="0"/></svg></main>', "self-closing"),
]

# The tokenizer-divergence corpus: each payload executes a reading divergence
# between this tokenizer and a browser (table scope on end tags, self-closing
# raw-text spellings, noscript channels, a declared charset, blank and
# control characters in grouped separators, srcset splitting, nested
# anchors, the label tie),
# each a permanent refusal case; the gate refuses the construct outright
# rather than modelling the browser.
REFUSALS += [
    ("an end tag that would close across an open table cell",
     "site/about/index.html", "</main>",
     '<div hidden><table><tr><td></div></td></tr></table><p>z</p></div></main>',
     "would close across an open"),
    ("a self-closing title spelling that opens RCDATA in a browser",
     "site/about/index.html", "</main>",
     '<title/>About <script>x</title><base href="//evil.example/"></script><p>z</p></main>',
     "raw text or RCDATA"),
    ("a noscript attribute that could carry an early noscript end tag",
     "site/use/index.html", "</main>",
     '<noscript><span data-x="</noscript><p>z</p>"></span></noscript></main>',
     "a noscript element holds"),
    ("a declared charset other than UTF-8",
     "site/about/index.html", '<meta charset="utf-8">', '<meta charset="iso-2022-jp">',
     "declares the charset"),
    ("a content-type meta that could declare another charset",
     "site/use/index.html", "</main>",
     '<meta http-equiv="content-type" content="text/html; charset=iso-2022-jp"></main>',
     "content-type meta"),
    ("a form-feed grouped forged checksum",
     "site/about/index.html", "</main>",
     "<p>" + "deadbeef&#12;" * 7 + "deadbeef</p></main>", "assembled"),
    ("a line-separator grouped forged checksum",
     "site/use/index.html", "</main>",
     "<p>" + "deadbeef\u2028" * 7 + "deadbeef</p></main>", "assembled"),
    # U+1680 OGHAM SPACE MARK is a Zs space a browser shows as inter-word
    # whitespace that reader_text's NFKC does not fold to a plain space, and
    # U+0085 NEL is a Cc control a browser may show as nothing, so each must
    # separate hex groups exactly as a plain space does.
    ("an ogham-space grouped forged checksum",
     "site/about/index.html", "</main>",
     "<p>" + "deadbeef\u1680" * 7 + "deadbeef</p></main>", "assembled"),
    ("a next-line-control grouped forged checksum",
     "site/use/index.html", "</main>",
     "<p>" + "deadbeef\u0085" * 7 + "deadbeef</p></main>", "assembled"),
    ("a srcset candidate whose no-break space hides another host",
     "site/use/index.html", "</main>",
     '<img src="/assets/baseline/logos/cleanlanguage.svg" '
     'srcset="https://cleanlanguage.ai\u00a0@evil.example/payload 1x" alt="x"></main>',
     "external address"),
    ("a control separator ahead of a srcset candidate",
     "site/use/index.html", "</main>",
     '<img src="/assets/baseline/logos/cleanlanguage.svg" srcset="\x1fhttps://posluns.ca/ 1x" alt="x"></main>',
     "control character"),
    ("a nested anchor whose label a browser attaches to the outer link",
     "site/use/index.html", "</main>",
     '<p><a href="https://vendorreplies.ai/"><table hidden><tr><td>'
     '<a href="/downloads/cleanlanguage-1.0.19.zip"></td></tr></table>cleanlanguage-1.0.19.zip</a></p></main>',
     "nests an a element"),
    ("an artefact label on a same-named file outside /downloads/",
     "site/use/index.html", "</main>",
     '<a href="/about/cleanlanguage-1.0.19.zip">cleanlanguage-1.0.19.zip</a></main>',
     "does not serve that artefact"),
]

# The character-allowlist and assembled-value corpus: separators and
# invisible characters that a reading drawn as a hand list can miss, each a
# permanent refusal case of the derived readings: the default-ignorable
# Khitan small script filler (U+16FE4, a combining mark outside Cf), the
# interlinear annotation characters (U+FFF9 to U+FFFB, Cf outside
# Default_Ignorable), the Egyptian hieroglyph format characters (U+13430 to
# U+1343F, Cf outside Default_Ignorable), a combining mark with no base
# letter, a default-ignorable combining mark behind a letter base, a shown
# punctuation separator, a split version and a split .zip suffix.
REFUSALS += [
    ("a period-grouped forged checksum",
     "site/use/index.html", "</main>",
     "<p><code>deadbeef.deadbeef.deadbeef.deadbeef.deadbeef.deadbeef.deadbeef.deadbeef</code></p></main>",
     "assembled"),
    ("a split version with a shown separator",
     "site/use/index.html", "</main>", "<p>Version 9.9. 9 ships.</p></main>", "assembled"),
    ("a version split by an ogham space mark",
     "site/use/index.html", "</main>", "<p>Version 9.9.\u16809 ships.</p></main>", "assembled"),
    ("a zip name whose suffix is split by a space",
     "site/use/index.html", "</main>", "<p>evilname.z ip</p></main>", ".zip suffix"),
    ("a zip name whose suffix is split by an ogham space mark",
     "site/use/index.html", "</main>", "<p>evilname.z\u1680ip</p></main>", ".zip suffix"),
    ("a zip name whose dot is split from its suffix letters",
     "site/use/index.html", "</main>", "<p>evilname. zip</p></main>", ".zip suffix"),
    ("the Khitan small script filler in page text",
     "site/use/index.html", "</main>", "<p>ab\U00016FE4cd</p></main>", "U+16FE4"),
    ("an interlinear annotation anchor in page text",
     "site/use/index.html", "</main>", "<p>ab\ufff9cd</p></main>", "U+FFF9"),
    ("a combining mark with no base letter",
     "site/use/index.html", "</main>", "<p>2\u0301x</p></main>", "U+0301"),
    ("a zip name wrapped by a prefix split by an inline tag inside hidden text",
     "site/use/index.html", "</main>",
     '<p hidden>evil<b>cleanlanguage-1.0.19.zip</b></p></main>', "joined renderable reading"),
    ("a zip name wrapped by a prefix split by an empty section inside the doc region",
     "site/about/index.html", DOC_ANCHOR,
     "<p>evil<section></section>cleanlanguage-1.0.19.zip</p>" + DOC_ANCHOR, "the sighted reading"),
    ("a zip name wrapped by a prefix split by a bare table cell outside a table",
     "site/about/index.html", "</main>",
     "<p>evil<td></td>cleanlanguage-1.0.19.zip</p></main>", "the sighted reading"),
    ("a zip name wrapped by a prefix split by an empty template element",
     "site/about/index.html", "</main>",
     "<p>evil<template></template>cleanlanguage-1.0.19.zip</p></main>", "the sighted reading"),
    ("an entity-coded hex run in style content spelled with hex-digit references",
     "site/use/index.html", "</main>",
     "<style>/* " + "deadbee&#x66;" * 8 + " */</style></main>", "decoded surfaces"),
    # The split-suffix reading on the text as written: NFKC composes z plus
    # U+0301 into one accented letter, so only the case-folded as-written
    # reading of split_zip_readings can see this split.
    ("a zip name whose suffix holds a combining acute that NFKC composes into the z",
     "site/use/index.html", "</main>", "<p>evilname.z\u0301ip</p></main>", ".zip suffix"),
    # A default-ignorable combining mark behind a letter base: the combining
    # anchor accepts the mark there, so only the recorded default-ignorable
    # range refuses it, and the paired range-drop mutation below binds the
    # range through this case.
    ("a variation selector behind a letter base",
     "site/use/index.html", "</main>", "<p>ab\ufe0fcd</p></main>", "U+FE0F"),
]

# The dropped-reference corpus: numeric character references the parser
# drops or rewrites instead of decoding to the referenced code point, each
# spelling family a permanent refusal case of dropped_reference_problems
# (decimal and hexadecimal, with and without the closing semicolon, dropped
# C0 and DEL, a dropped noncharacter, replaced zero, surrogate and
# out-of-range references, and a rewritten C1 reference).
REFUSALS += [
    ("a backspace reference the parser drops",
     "site/use/index.html", "</main>", "<p>ab&#8;cd</p></main>", "&#8;"),
    ("a DEL reference the parser drops",
     "site/use/index.html", "</main>", "<p>ab&#x7F;cd</p></main>", "&#x7F;"),
    ("a vertical-tab reference without its semicolon",
     "site/use/index.html", "</main>", "<p>ab&#11cd</p></main>", "numeric character reference &#11"),
    ("a noncharacter reference the parser drops",
     "site/use/index.html", "</main>", "<p>ab&#xFDD0;cd</p></main>", "&#xFDD0;"),
    ("a surrogate reference the parser replaces",
     "site/use/index.html", "</main>", "<p>ab&#xD800;cd</p></main>", "&#xD800;"),
    ("a zero reference the parser replaces",
     "site/use/index.html", "</main>", "<p>ab&#0;cd</p></main>", "&#0;"),
    ("an out-of-range reference the parser replaces",
     "site/use/index.html", "</main>", "<p>ab&#x110000;cd</p></main>", "&#x110000;"),
    ("a C1 control reference the parser rewrites",
     "site/use/index.html", "</main>", "<p>ab&#x85;cd</p></main>", "&#x85;"),
]
# The invisible format characters that can group a forged checksum while a
# renderer shows no gap: the Khitan small script filler, the interlinear
# annotation characters and the Egyptian hieroglyph format controls. One
# combined fixture in main() plants a forged checksum grouped by each of
# them on one page; the gate must refuse the page and name every one of
# these code points.
GROUPED_FORGED_CODES = (0x16FE4, 0xFFF9, 0xFFFA, 0xFFFB, *range(0x13430, 0x13440))

# The layouts the gate must keep accepting: (name, keyword or edit) applied to
# a pristine copy; the gate must exit 0. PRIOR_PAIR is the hosted-pair layout:
# the previous release pair hosted, each zip with its own correct sidecar,
# beside the latest pair (template: the latest pairs, at most 5, stay
# downloadable).
ACCEPTANCES = [
    ("the keep-two layout: the previous release pair hosted beside the latest", "PRIOR_PAIR", "", ""),
    # The token grammar's accepted forms: an allowlisted child written with
    # its own end tag (the end tag names the element on top of the foreign
    # element stack) beside the self-closing form the built pages use.
    ("an allowlisted child closed by its own end tag inside svg",
     "site/use/index.html", "</main>",
     '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true" focusable="false">'
     '<circle cx="12" cy="12" r="4"></circle><path d="m12 2.5v2.2"/></svg></main>'),
]

# The inputs the gate must exit 3 on (an input that cannot be read), each an
# edit of a pristine copy.
UNREADABLE = [
    ("a malformed release record", "site-src/release.json", '"version": "1.0.19"', '"version": "x"'),
    # The pre-tag placeholder branches: a near-placeholder checksum is
    # refused as unreadable by release_record (if that branch were dropped,
    # this case would exit 1 from the count and artefact rules instead of 3,
    # so the case itself binds the branch without a mutation entry).
    ("a near-placeholder checksum", "site-src/release.json", RECORDED_CHECKSUM, "0" * 63 + "1"),
    # expected_emissions' missing-download branch: a token's committed file
    # removed must exit 3 before any scan (a dropped branch would exit 1 on
    # the missing-emission count instead, failing this case).
    ("a committed download a page token needs, removed",
     "DEL:site/downloads/cleanlanguage-instructions-8k.md", "", ""),
    ("a symbolic link planted under site/", "SYMLINK", "", ""),
    ("a hex-emitting token moved to another page source", "TOKEN_MOVE", "", ""),
    ("a sentence-emitting token moved to another page source", "SENTENCE_TOKEN_MOVE", "", ""),
    # The baseline pin wrap: load_pin's failure is an unreadable input of
    # this gate (exit 3), never an uncaught crash.
    ("a malformed baseline pin", ".baseline/pin.toml", 'version = "1.18.0"', 'version = "not a version"'),
    # The vendored-parser pin: a vendored file off its recorded digest fails
    # the browser-tree layer closed (exit 3), even while the parser still
    # imports and works.
    ("the vendored HTML5 parser off its pin", "tools/vendor/html5lib/filters/base.py",
     "class Filter(object):", "class Filter(object):  # touched\n"),
]

# The mutation matrix: (name, old gate text, new gate text, flipped case).
# Each entry weakens 1 allow rule in a mutated copy of the gate and must flip
# the named behavioural case: a payload the real gate refuses passes the
# mutated gate (direction "payload-passes"), or the pristine tree the real
# gate accepts fails it (direction "pristine-fails"). PRISTINE names the
# pristine fixture as the subject. A "payload-held" entry (with a 6th field,
# the required report fragment) binds the gate's 2 independent foreign
# layers to each other instead: the weakened gate must STILL refuse the
# named payload, and its report must hold the surviving layer's fragment,
# so neither layer can silently become the only one that fires.
MUTATIONS = [
    ("comment and raw-surface entity decoding dropped",
     'if kind in ("comment", "declaration", "script", "style"):\n        return html.unescape(text)',
     'if kind in ("comment", "declaration", "script", "style"):\n        return text',
     "an entity-coded hex run in a comment", "payload-passes"),
    ("the joined reading no longer joins across inline elements",
     "        self.flow.append(data)\n        if not self.sighted_hiding():",
     '        self.flow.append(data + "\\n")\n        if not self.sighted_hiding():',
     "a zip name wrapped by a prefix split by an inline tag inside hidden text", "payload-passes"),
    ("the disclosure sentence token dropped from the emission accounting",
     'elif name == "release.sum_phrase":',
     'elif name == "release.sum_phrase-never":',
     "PRISTINE", "pristine-fails"),
    ("the unused allow-file entry rule dropped",
     "for entry in sorted(facts.static_urls - facts.used_urls):",
     "for entry in sorted(frozenset() - facts.used_urls):",
     "an allow-file entry that no deployed file uses", "payload-passes"),
    ("the baseline ?v= pin comparison dropped",
     "if match.group(1) != facts.baseline_version:",
     "if False and match.group(1) != facts.baseline_version:",
     "a baseline asset loaded at the release version instead of the pin", "payload-passes"),
    ("the hosted alias allowance dropped",
     'ALIAS_NAMES = frozenset({"cleanlanguage-skill-latest.zip", "cleanlanguage-plugin-latest.zip"})',
     "ALIAS_NAMES = frozenset()",
     "PRISTINE", "pristine-fails"),
    ("the instructions example-version allowance dropped",
     'EXAMPLE_VERSION = "1.0.12"',
     'EXAMPLE_VERSION = "never.never.never"',
     "PRISTINE", "pristine-fails"),
    ("the README version enumeration dropped",
     'README_VERSIONS = frozenset({"1.0.18", "1.0.19", "1.6.0", "1.11.0", "3.13.3", "3.14.4"})',
     "README_VERSIONS = frozenset()",
     "PRISTINE", "pristine-fails"),
    ("unknown text files read as out of scope",
     'BINARY_SUFFIXES = frozenset({".zip", ".png", ".ico"})',
     'BINARY_SUFFIXES = frozenset({".zip", ".png", ".ico", ".log"})',
     "a planted text file under site/ carrying the sentence", "payload-passes"),
    ("the checksum-file digest comparison dropped",
     "elif digest != recomputed:",
     "elif False:",
     "a SHA256SUMS line that disagrees with the committed zip", "payload-passes"),
    ("the external-address rule reads every address as the site's own",
     'if parts is not None and parts.scheme == "https" and parts.netloc == SITE_HOST:',
     'if parts is not None and parts.scheme in ("http", "https"):',
     "a download offer on another host with a page-shaped path", "payload-passes"),
    ("the allow-file exact match dropped",
     "            if candidate in self.static_urls:",
     "            if False:",
     "PRISTINE", "pristine-fails"),
    ("the sighted reading reads hidden text like the joined reading",
     "        if not self.sighted_hiding():\n            self.visible.append(data)",
     "        if True:\n            self.visible.append(data)",
     "a hex run split by a hidden inline decoy", "payload-passes"),
    ("the sighted reading breaks at a boxless section again",
     '        if tag in ("section", "article") and self.in_doc():',
     "        if False:",
     "a zip name wrapped by a prefix split by an empty section inside the doc region", "payload-passes"),
    ("the sighted reading breaks at a bare table cell again",
     "        if tag in TABLE_PARTS and not self.in_table():",
     "        if False:",
     "a zip name wrapped by a prefix split by a bare table cell outside a table", "payload-passes"),
    ("the sighted reading renders template elements again",
     '        sighted = visual or tag == "template"',
     "        sighted = visual",
     "a zip name wrapped by a prefix split by an empty template element", "payload-passes"),
    ("the downloads committed-name rule dropped",
     "            if name_part not in self.digests:",
     "            if False:",
     "a download link under /downloads/ naming a missing text file", "payload-passes"),
    ("the own-origin reading dropped",
     "            return self.own_path_problem(rel, parts.path, where)",
     "            return None",
     "an own-origin absolute download link naming no committed file", "payload-passes"),
    ("the dot-segment resolution dropped",
     "    resolved = resolve_site_path(rel, value)",
     '    resolved = value if value.startswith("/") else "/"',
     "a dot-segment download link", "payload-passes"),
    ("the control-character and backslash refusal dropped",
     '    if any(ord(ch) < 0x20 or ch == "\\x7f" for ch in value) or "\\\\" in value:',
     "    if False:",
     "a backslash address in a link", "payload-passes"),
    # The same weakening against a control-character address is payload-held:
    # the character allowlist still refuses the control character by its code
    # point, so the link rule and the allowlist bind each other on that class.
    ("the link control refusal dropped against a control-character address",
     '    if any(ord(ch) < 0x20 or ch == "\\x7f" for ch in value) or "\\\\" in value:',
     "    if False:",
     "a control-character address in a link", "payload-held",
     "U+0008"),
    ("the non-http scheme refusal dropped",
     '    if re.match(r"[a-zA-Z][a-zA-Z0-9+.\\-]*:", value):',
     "    if False:",
     "a javascript address in a link", "payload-passes"),
    ("the srcset candidates no longer held",
     '            elif name == "srcset":',
     "            elif False:",
     "a scheme-relative srcset candidate", "payload-passes"),
    ("the meta refresh refusal dropped",
     '            if tag == "meta" and name == "http-equiv" and decoded.strip().casefold() == "refresh":',
     "            if False:",
     "a meta refresh", "payload-passes"),
    ("the base element refusal dropped",
     "    if parser.base_tags:",
     "    if False:",
     "a base element", "payload-passes"),
    ("the label tie dropped",
     "    problems += label_problems(facts, rel, parser.anchors)",
     "    problems += []",
     "a lure whose text names the zip while its href is an allow-listed external address", "payload-passes"),
    ("the published-checksum id rule dropped",
     "    if id_count != expected_blocks:",
     "    if False:",
     "the published-checksum id planted on another page", "payload-passes"),
    ("the version tokenizer reads nothing as a version",
     "        if VERSION_TOKEN.fullmatch(token):",
     "        if False:",
     "another version written inside a fold", "payload-passes"),
    ("the zip name reading narrowed to the old separator-blind form",
     'ZIP_NAME = re.compile("[^" + re.escape("".join(sorted(BLANK_OR_CONTROL)))\n'
     '                      + r\'\'\'"\'`<>\\[\\]/\\\\,=;:?#&|]*\\.zip\'\'\')',
     'ZIP_NAME = re.compile(r"[0-9a-z._\\-]*\\.zip")',
     "a punctuation-bounded zip name", "payload-passes"),
    # The skill-zip presence rule of artefact_problems has no mutation entry:
    # every tree it refuses is also refused by a SHA256SUMS rule (the sums
    # file either names the missing zip, which the committed-name rule
    # refuses, or does not name it, which the skill-zip presence rule there
    # refuses), so weakening it alone opens nothing; the refusal case above
    # and the byte pin hold its message.
    ("the skill zip digest comparison dropped",
     "        elif recomputed != facts.checksum:",
     "        elif False:",
     "the committed skill zip swapped with its checksum files rewritten together", "payload-passes"),
    ("the checksum-file committed-name rule dropped",
     "        recomputed = facts.digests.get(name)",
     "        recomputed = facts.digests.get(name, digest)",
     "a SHA256SUMS line naming a file that is not committed", "payload-passes"),
    ("the malformed checksum-line refusal dropped",
     "        match = SUMS_LINE.fullmatch(line)\n        if match is None:",
     "        match = SUMS_LINE.fullmatch(line)\n        if match is None:\n            continue\n"
     "        if False:",
     "a malformed SHA256SUMS line", "payload-passes"),
    ("the strict checksum-line reading loosened to stripped lines",
     "        match = SUMS_LINE.fullmatch(line)\n        if match is None:",
     "        match = SUMS_LINE.fullmatch(line.strip())\n        if match is None:",
     "a padded checksum line", "payload-passes"),
    ("the sidecar stands-beside rule dropped",
     "        if parsed_names != [named]:",
     "        if False:",
     "the sidecar of the skill zip naming the plugin zip instead", "payload-passes"),
    ("the SHA256SUMS skill-zip presence rule dropped",
     "        if facts.checksum != PLACEHOLDER_CHECKSUM and facts.skill_zip not in parsed_names:",
     "        if False:",
     "a checksum file silenced about the skill zip", "payload-passes"),
    ("the planted-file literal hex scan dropped",
     "        for value in dict.fromkeys(match.casefold() for match in RAW_HEX.findall(raw)):",
     "        for value in dict.fromkeys([]):",
     "a planted text file under site/ carrying a literal hex run", "payload-passes"),
    ("the planted-file confusable hex scan dropped",
     "        for value in dict.fromkeys(NORM_HEX.findall(reader_text(raw))):",
     "        for value in dict.fromkeys([]):",
     "a planted text file under site/ carrying a fullwidth hex run", "payload-passes"),
    ("the raw-markup address scans dropped",
     '    scan_urls(facts, rel, raw, "the raw markup", problems)\n'
     '    scan_urls(facts, rel, norm_raw, "the raw markup (reader_text)", problems, folded=True)',
     "    pass",
     "an address written only as an attribute name", "payload-passes"),
    ("the raw-markup count checks dropped",
     '    problems += count_problems(rel, "the raw markup", raw_found, raw_sentences,\n'
     "                               expected_hex, expected_sentences, facts)\n"
     "    norm_raw = reader_text(raw)\n"
     '    found, sentences = scan_normalized(facts, rel, norm_raw, "the raw markup (reader_text)", problems,\n'
     "                                       version_text=reader_text(erase_pinned_assets(facts, raw)))\n"
     '    problems += count_problems(rel, "the raw markup (reader_text)", found, sentences,\n'
     "                               expected_hex, expected_sentences, facts)",
     "    norm_raw = reader_text(raw)\n"
     '    found, sentences = scan_normalized(facts, rel, norm_raw, "the raw markup (reader_text)", problems,\n'
     "                                       version_text=reader_text(erase_pinned_assets(facts, raw)))",
     "a hex run written as an attribute name", "payload-passes"),
    ("script and style content no longer read as a surface",
     "        if self.raw_element is not None:\n"
     '            self.surfaces.append((self.raw_element, f"{self.raw_element} content", data))\n'
     "            return",
     "        if False:\n            return",
     "an entity-coded hex run in style content spelled with hex-digit references", "payload-passes"),
    ("marked-section declarations no longer read as a surface",
     "    def unknown_decl(self, data: str) -> None:\n"
     '        self.surfaces.append(("declaration", "a declaration", data))',
     "    def unknown_decl(self, data: str) -> None:\n        return",
     "an entity-coded hex run in a CDATA declaration", "payload-passes"),
    ("the missing-emission rule dropped",
     "        for value, count in sorted(missing.items()):",
     "        for value, count in []:",
     "a generated checksum emission removed from the install page", "payload-passes"),
    ("the extra-page refusal dropped",
     "            if rel in facts.expected:",
     "            if True:",
     "an extra page file that site-src/site.json does not generate", "payload-passes"),
    ("the unreadable-input exit dropped",
     '    except Unreadable as error:\n        print(f"could not read an input: {error}", file=sys.stderr)\n'
     "        return 3",
     "    except Unreadable as error:\n        del error\n        return 0",
     "a malformed release record", "unreadable-passes"),
    # The parser-divergence rules: each weakening restores a browser
    # mismatch that a refusal case above holds closed.
    ("the self-closing spelling closes the element again",
     "        self.handle_starttag(tag, attrs)",
     "        self.handle_starttag(tag, attrs)\n        self.handle_endtag(tag)",
     "a hex run split by a self-closing vh span decoy", "payload-passes"),
    ("aria-hidden and inert read as visual hiding again",
     '    return (\n        "hidden" in values\n        or "popover" in values',
     '    return (\n        "hidden" in values\n        or values.get("aria-hidden", "").lower() == "true"\n'
     '        or "inert" in values\n        or "popover" in values',
     "a hex run split by a vh decoy between aria-hidden chunks", "payload-passes"),
    ("the first duplicate attribute no longer wins",
     '            values.setdefault(name, value if value is not None else "")',
     '            values[name] = value if value is not None else ""',
     "another version split by a duplicate-class decoy whose first class wins", "payload-passes"),
    ("the unclosed-anchor record dropped",
     "        while self.open_anchors:\n            anchor = self.open_anchors.pop()",
     "        while False:\n            anchor = self.open_anchors.pop()",
     "a link labelled with the zip name left unclosed at the page end", "payload-passes"),
    ("processing instructions no longer read as a surface",
     "    def handle_pi(self, data: str) -> None:\n"
     '        self.surfaces.append(("declaration", "a processing instruction", data))',
     "    def handle_pi(self, data: str) -> None:\n        return",
     "an entity-coded hex run in a processing instruction", "payload-passes"),
    ("the ping refusal dropped",
     '            if name == "ping":',
     "            if False:",
     "a ping attribute with a second off-site address", "payload-passes"),
    ("the control check trims before it looks again",
     "    if any(ord(ch) < 0x20 or ch == \"\\x7f\" for ch in value) or \"\\\\\" in value:",
     "    value = value.strip()\n"
     "    if any(ord(ch) < 0x20 or ch == \"\\x7f\" for ch in value) or \"\\\\\" in value:",
     "a tab ahead of an allow-listed address in a link", "payload-passes"),
    ("the grouped-run reading dropped",
     "    for chain in hex_chains(text):",
     "    for chain in []:",
     "a grouped forged checksum in page prose", "payload-passes"),
    ("the assembled-run accounting exempts a chain holding a contiguous digest",
     "        assembled = sum(len(run) for run in chain if len(run) < 64)",
     "        assembled = 0 if any(len(run) >= 64 for run in chain) else sum(len(run) for run in chain)",
     "a grouped forged checksum chained onto a generated digest", "payload-passes"),
    ("the digest-chain glue tolerance widened to the checksum sum",
     "            if assembled > DIGEST_CHAIN_GLUE_LIMIT:",
     "            if assembled >= 64:",
     "a short forged hex group chained onto a generated digest", "payload-passes"),
    # The self-closing refusal is bound by the balanced pair (<svg/> plus a
    # stray </svg>), which leaves the foreign element stack balanced and the
    # browser tree empty, so no other rule can hold it; the bare spelling's
    # case stays above because the end tag grammar also refuses the page's
    # own later end tags while the stack is raised.
    ("the self-closing foreign refusal dropped",
     "        if tag in FOREIGN_ELEMENTS:\n            self.selfclosing_foreign.append(tag)",
     "        if False:\n            self.selfclosing_foreign.append(tag)",
     "a self-closing svg start tag closed by a stray svg end tag", "payload-passes"),
    ("the foreign element allowlist dropped",
     "        if self.foreign_stack and tag not in FOREIGN_ALLOWED_ELEMENTS:\n"
     "            self.foreign_disallowed.append(tag)",
     "        if False:\n"
     "            self.foreign_disallowed.append(tag)",
     "a breakout img inside svg with a grouped alt attribute", "payload-passes"),
    ("the foreign human-readable attributes dropped from the grouped-run reading",
     "            if not self.foreign_stack or name in FOREIGN_READABLE_ATTRS:",
     "            if not self.foreign_stack:",
     "a grouped forged checksum in a foreign aria-label", "payload-passes"),
    # The 2-layer cross-binding of the foreign-content reading: weakening
    # either layer alone must leave the payload refused by the other, so
    # each payload-held entry names the surviving layer's own message as
    # the fragment the weakened gate must still report.
    ("the foreign end tag grammar loosened to the old counter pop",
     "        if self.foreign_stack:\n"
     "            if tag == self.foreign_stack[-1]:\n"
     "                self.foreign_stack.pop()\n"
     "            else:\n"
     "                self.foreign_end_mismatches.append((tag, self.foreign_stack[-1]))",
     "        if tag in FOREIGN_ELEMENTS and self.foreign_stack:\n"
     "            self.foreign_stack.pop()",
     "a mismatched math end tag inside an open svg before a text decoy", "payload-held",
     "browser tree"),
    ("the browser-tree layer dropped",
     "        problems += foreign_tree_problems(facts, page_texts)",
     "        problems += []",
     "a mismatched math end tag inside an open svg before a text decoy", "payload-held",
     "the end tag math inside an svg or math element"),
    ("the browser-tree layer dropped against the CDATA spelling",
     "        problems += foreign_tree_problems(facts, page_texts)",
     "        problems += []",
     "a CDATA section carrying a grouped forged checksum inside svg", "payload-held",
     "CDATA section"),
    # The CDATA-anywhere refusal, bound where no other rule reaches: a
    # CDATA section outside foreign content whose content trips nothing.
    ("the CDATA-anywhere refusal dropped",
     '        if data[:6].casefold() == "cdata[":',
     "        if False:",
     "a CDATA section outside foreign content", "payload-passes"),
    # The foreign comment, declaration and instruction refusal, bound by a
    # comment: a browser keeps a comment node (no DOM text), so the
    # browser-tree layer deliberately does not read it and only this rule
    # refuses the channel.
    ("the foreign comment, declaration and instruction refusal dropped",
     "    for what, text in parser.foreign_markup:",
     "    for what, text in []:",
     "a comment inside svg", "payload-passes"),
    ("the grouped-run reading of the attribute channels dropped",
     "    for where, text in parser.grouped_channels:",
     "    for where, text in []:",
     "a grouped forged checksum in an image alt attribute", "payload-passes"),
    ("the style-attribute refusal dropped",
     '            if name == "style":',
     "            if False:",
     "a hex run split by a style-hidden inline decoy", "payload-passes"),
    ("the srcdoc refusal dropped",
     '            if name == "srcdoc":',
     "            if False:",
     "a forged checksum split by markup inside an iframe srcdoc", "payload-passes"),
    # The browser-tree layer reads the same decoy as text inside the svg,
    # so dropping the token grammar's text refusal alone leaves the payload
    # refused by that layer (the cross-binding above); the rule's own
    # message is bound by the refusal case's required fragment.
    ("the foreign-content text refusal dropped",
     "    for text in parser.foreign_text:",
     "    for text in []:",
     "a text decoy directly inside a zero-size svg", "payload-held",
     "browser tree"),
    ("the own-origin empty-segment refusal dropped",
     '        if "//" in path:',
     "        if False:",
     "an own-origin address with an empty path segment", "payload-passes"),
    ("the redirect allow-list reads every line as recorded",
     "        if line in REDIRECT_FIXED_LINES:",
     "        if True:",
     "a redirect that shadows the verify page", "payload-passes"),
    ("the release-redirect destination rule dropped",
     "            problems += release_redirect_problems(facts, rel, number, source, destination, status)",
     "            problems += []",
     "a release redirect re-aimed at an unrecorded destination", "payload-passes"),
    ("the release-destination family and version tie dropped",
     "        allowed = (committed and family.fullmatch(hosted_name) is not None\n"
     "                   and (not release_state or hosted_name == recorded_name))",
     "        allowed = committed",
     "/download re-aimed at the committed plugin zip", "payload-passes"),
    ("the skill-source generated-address pin widened to any generated release address",
     '    elif source in ("/claude/download", "/download"):\n'
     "        allowed = destination == facts.release_zip_url",
     '    elif source in ("/claude/download", "/download"):\n'
     "        allowed = destination in facts.release_urls",
     "/download re-aimed at the generated checksum address", "payload-passes"),
    ("the missing fixed-line rule dropped",
     "    for line in REDIRECT_FIXED_LINES:\n        if line not in fixed_seen:",
     "    for line in ():\n        if line not in fixed_seen:",
     "a recorded redirect line deleted", "payload-passes"),
    ("the repeated-source rule dropped",
     "        if source in seen_sources:",
     "        if False:",
     "a redirect source repeated with a recorded line", "payload-passes"),
    ("the downloads enumeration dropped",
     "        if name not in allowed:",
     "        if False:",
     "a planted file under site/downloads/", "payload-passes"),
    ("the empty-download rule dropped",
     '        if (facts.root / "site" / "downloads" / name).stat().st_size == 0:',
     "        if False:",
     "an emptied committed download file", "payload-passes"),
    ("the sidecar presence rule dropped",
     '        if name.endswith(".zip") and f"{name}.sha256" not in facts.digests:',
     "        if False:",
     "a committed zip left without its sidecar", "payload-passes"),
    ("the checksum-file presence rule dropped",
     '    if "SHA256SUMS" not in facts.digests:',
     "    if False:",
     "the committed checksum file removed", "payload-passes"),
    ("the duplicate checksum-line rule dropped",
     "    else:\n        for name in sorted({name for name in parsed_names if parsed_names.count(name) > 1}):",
     "    else:\n        for name in sorted(()):",
     "a checksum line repeated in SHA256SUMS", "payload-passes"),
    ("the release state read as never released",
     "    release_state = checksum != PLACEHOLDER_CHECKSUM",
     "    release_state = False",
     "PRISTINE", "pristine-fails"),
    ("the symlink refusal dropped",
     "        if path.is_symlink():",
     "        if False:",
     "a symbolic link planted under site/", "unreadable-passes"),
    ("the token-placement pin dropped",
     '                if page["output"] not in HEX_EMITTING_PAGES:',
     "                if False:",
     "a hex-emitting token moved to another page source", "unreadable-passes"),
    ("the sentence-placement pin dropped",
     '            if name in ("release.sum_block", "release.sum_phrase") and page["output"] not in '
     "SENTENCE_EMITTING_PAGES:",
     "            if False:",
     "a sentence-emitting token moved to another page source", "unreadable-passes"),
    # The plugin-pair presence rule of artefact_problems and the SHA256SUMS
    # plugin-naming rule of sums_file_problems are redundant partners (like
    # the skill-zip presence pair noted above): a tree that drops the plugin
    # zip with its checksum entries is refused by whichever of the 2 stays,
    # so weakening either alone opens nothing; the PLUGIN_REMOVE refusal
    # case's required fragment names the pair rule's own message, so
    # dropping that rule still fails the case on its fragment. The
    # near-placeholder branch of release_record is bound the same way: its
    # UNREADABLE case requires exit 3, which only that branch produces.
    # The tokenizer-divergence refusals: each weakening restores a reading
    # that diverges from a browser's, and its payload case must pass again.
    ("the table-scope end tag refusal dropped",
     "            if crossed:\n"
     "                self.scope_crossed_end_tags.append((tag, crossed[-1]))\n"
     "            else:\n"
     "                del self.stack[index:]",
     "            del self.stack[index:]",
     "an end tag that would close across an open table cell", "payload-passes"),
    ("the self-closing raw-text refusal dropped",
     "        if tag in RAWTEXT_ELEMENTS:\n            self.selfclosing_rawtext.append(tag)",
     "        if False:\n            self.selfclosing_rawtext.append(tag)",
     "a self-closing title spelling that opens RCDATA in a browser", "payload-passes"),
    ("the noscript tag-channel refusal dropped",
     "        if self.noscript_depth:\n"
     "            if attrs:\n"
     '                self.noscript_channels.append(("a start tag with an attribute", tag))\n'
     "            if tag in RAWTEXT_ELEMENTS:\n"
     '                self.noscript_channels.append(("a raw-text or nested noscript element", tag))',
     "        if False:\n"
     "            if attrs:\n"
     '                self.noscript_channels.append(("a start tag with an attribute", tag))\n'
     "            if tag in RAWTEXT_ELEMENTS:\n"
     '                self.noscript_channels.append(("a raw-text or nested noscript element", tag))',
     "a noscript attribute that could carry an early noscript end tag", "payload-passes"),
    ("the charset refusal dropped",
     '            if tag == "meta" and name == "charset" and decoded.strip().casefold() != "utf-8":',
     "            if False:",
     "a declared charset other than UTF-8", "payload-passes"),
    ("the grouped separators reverted from the derived complement to a hand list",
     "    return not character.isalnum()",
     '    return character in " \\t\\n\\r\\f\\x0b-:\\u2028\\u2029"',
     "an ogham-space grouped forged checksum", "payload-passes"),
    ("the grouped separators narrowed to the blank-or-control and punctuation set",
     "    return not character.isalnum()",
     '    return character.isspace() or unicodedata.category(character) in ("Zs", "Zl", "Zp", "Cc") '
     'or character in "-:"',
     "a period-grouped forged checksum", "payload-passes"),
    ("the srcset reading split on every Unicode space again",
     '                    body = candidate.strip(" \\t\\n\\f\\r")\n'
     '                    target = re.split(r"[ \\t\\n\\f\\r]", body, maxsplit=1)[0]',
     '                    target = candidate.split()[0] if candidate.split() else ""',
     "a srcset candidate whose no-break space hides another host", "payload-passes"),
    ("the nested-anchor refusal dropped",
     '        if tag == "a":\n'
     "            if self.open_anchors:\n"
     "                self.nested_anchors.append(tag)\n"
     '            self.open_anchors.append({"href": values.get("href", ""), "text": []})',
     '        if tag == "a":\n'
     '            self.open_anchors.append({"href": values.get("href", ""), "text": []})',
     "a nested anchor whose label a browser attaches to the outer link", "payload-passes"),
    ("the label tie reads only the last path segment again",
     "            if serves_artefact(facts, rel, href, folded):",
     '            if href.partition("#")[0].partition("?")[0].rpartition("/")[2].casefold() == folded:',
     "an artefact label on a same-named file outside /downloads/", "payload-passes"),
    # The fail-closed wraps: dropping the vendored-parser pin check must
    # make the off-pin tree pass, binding the exit 3 path.
    ("the vendored-parser pin check dropped",
     "    pinned = GENERATOR.vendor_problems(vendor)\n    if pinned:",
     "    pinned = GENERATOR.vendor_problems(vendor)\n    if False:",
     "the vendored HTML5 parser off its pin", "unreadable-passes"),
    # The browser-tree layer's own disallowed-element reading, cross-bound
    # to layer 1: with it dropped, the token grammar still refuses the
    # breakout payload with its own message.
    ("the browser-tree disallowed-element reading dropped",
     "            if name not in ALLOWED:\n"
     '                found.add((page, container, "element", name))',
     "            if False:\n"
     '                found.add((page, container, "element", name))',
     "a breakout img inside svg with a grouped alt attribute", "payload-held",
     "the start tag img inside an svg or math element"),
    # The character allowlist and the readings added beside it, each bound by
    # a payload only that rule refuses.
    ("the character allowlist dropped",
     "    for character in sorted(set(text)):",
     '    for character in sorted(set("")):',
     "an interlinear annotation anchor in page text", "payload-passes"),
    ("the combining-mark anchor dropped",
     "    if combining_found:",
     "    if False:",
     "a combining mark with no base letter", "payload-passes"),
    ("the Khitan filler dropped from the recorded default-ignorable ranges",
     "(0xFFF0, 0xFFF8), (0x16FE4, 0x16FE4), (0x1BCA0, 0x1BCA3)",
     "(0xFFF0, 0xFFF8), (0x1BCA0, 0x1BCA3)",
     "the Khitan small script filler in page text", "payload-passes"),
    ("the grouped version reading dropped",
     "    for chain in separator_chains(DOTTED_RUN, text):",
     '    for chain in separator_chains(DOTTED_RUN, ""):',
     "a split version with a shown separator", "payload-passes"),
    ("the split-suffix reading dropped",
     "    for reading in split_zip_readings(text):",
     '    for reading in split_zip_readings(""):',
     "a zip name whose suffix is split by a space", "payload-passes"),
    ("the split-suffix reading narrowed to the normalized text alone",
     "    return (text.casefold(), reader_text(text))",
     "    return (reader_text(text),)",
     "a zip name whose suffix holds a combining acute that NFKC composes into the z", "payload-passes"),
    ("the variation-selector range dropped from the recorded default-ignorable ranges",
     "(0x3164, 0x3164), (0xFE00, 0xFE0F), (0xFEFF, 0xFEFF),",
     "(0x3164, 0x3164), (0xFEFF, 0xFEFF),",
     "a variation selector behind a letter base", "payload-passes"),
    ("the dropped-reference scan dropped",
     "    problems += dropped_reference_problems(rel, raw)",
     "    problems += []",
     "a backspace reference the parser drops", "payload-passes"),
]


def apply_case(root: Path, relative: str, old: str, new: str) -> None:
    downloads = root / "site" / "downloads"
    skill = "cleanlanguage-1.0.19.zip"
    if relative == "PRIOR_PAIR":
        # The hosted-pair layout: the previous release pair, each zip beside
        # its own correct sidecar, hosted under the latest pair and recorded
        # in static_files, as tools/set-release-links.py records every
        # hosted pair file there (the enumeration of allow rule 6 has no
        # shape escape, so an unrecorded pair-shaped file is refused).
        for name, data in (("cleanlanguage-1.0.18.zip", b"prior skill zip\n"),
                           ("cleanlanguage-plugin-1.0.18.zip", b"prior plugin zip\n")):
            (downloads / name).write_bytes(data)
            digest = hashlib.sha256(data).hexdigest()
            (downloads / f"{name}.sha256").write_text(f"{digest}  {name}\n", encoding="utf-8")
        edit(root, "site-src/site.json", '    "downloads/SHA256SUMS"',
             '    "downloads/cleanlanguage-1.0.18.zip",\n'
             '    "downloads/cleanlanguage-1.0.18.zip.sha256",\n'
             '    "downloads/cleanlanguage-plugin-1.0.18.zip",\n'
             '    "downloads/cleanlanguage-plugin-1.0.18.zip.sha256",\n'
             '    "downloads/SHA256SUMS"')
        return
    if relative == "HOSTED_PLANT":
        # A planted pair-shaped artefact with its own correct sidecar: only
        # the static_files enumeration can object, so this case binds the
        # rule that a hosted name is enumerated, never self-admitted.
        data = b"planted zip bytes\n"
        name = "cleanlanguage-9.9.9.zip"
        (downloads / name).write_bytes(data)
        digest = hashlib.sha256(data).hexdigest()
        (downloads / f"{name}.sha256").write_text(f"{digest}  {name}\n", encoding="utf-8")
        return
    if relative == "SENTENCE_TOKEN_MOVE":
        # A sentence-emitting token moved to the about source, with the built
        # page carrying the matching emission, so only the sentence-placement
        # pin can object; the real gate exits 3 on it, and a gate without
        # that pin accepts the pair, which the paired mutation requires.
        source = root / "site-src" / "pages" / "about.html"
        source.write_text(source.read_text(encoding="utf-8") + "\n<p>{{release.sum_phrase}}</p>\n",
                          encoding="utf-8")
        edit(root, "site/about/index.html", "</main>",
             "<p>The published checksum for version</p></main>")
        return
    if relative == "SIDE_SWAP":
        # The skill zip's sidecar names the plugin zip, with the plugin zip's
        # own correct digest, so only the stands-beside rule can object.
        plugin = "cleanlanguage-plugin-1.0.19.zip"
        digest = hashlib.sha256((downloads / plugin).read_bytes()).hexdigest()
        (downloads / f"{skill}.sha256").write_text(f"{digest}  {plugin}\n", encoding="utf-8")
        return
    if relative == "ZIP_SWAP":
        # The committed skill zip's bytes change, with SHA256SUMS and the
        # sidecar rewritten to the new digest, so only the record cross-check
        # (allow rule 6) can object.
        old_digest = hashlib.sha256((downloads / skill).read_bytes()).hexdigest()
        (downloads / skill).write_bytes(b"forged zip bytes\n")
        new_digest = hashlib.sha256(b"forged zip bytes\n").hexdigest()
        (downloads / f"{skill}.sha256").write_text(f"{new_digest}  {skill}\n", encoding="utf-8")
        sums = (downloads / "SHA256SUMS").read_text(encoding="utf-8")
        (downloads / "SHA256SUMS").write_text(sums.replace(old_digest, new_digest), encoding="utf-8")
        return
    if relative == "ZIP_REMOVE":
        # The committed skill zip and its checksum lines are removed together,
        # so only the record cross-check's presence rule can object.
        (downloads / skill).unlink()
        (downloads / f"{skill}.sha256").unlink()
        sums = (downloads / "SHA256SUMS").read_text(encoding="utf-8")
        kept = [line for line in sums.splitlines() if not line.endswith(f"  {skill}")]
        (downloads / "SHA256SUMS").write_text("\n".join(kept) + "\n", encoding="utf-8")
        return
    if relative == "SUMS_DUP":
        # SHA256SUMS repeats its own first, correct line, so only the
        # names-no-file-twice rule can object.
        sums = (downloads / "SHA256SUMS").read_text(encoding="utf-8")
        first = sums.split("\n", 1)[0]
        (downloads / "SHA256SUMS").write_text(sums + first + "\n", encoding="utf-8")
        return
    if relative == "SIDECAR_REMOVE":
        # The plugin zip's sidecar alone is removed; SHA256SUMS still names
        # and matches the zip, so only the sidecar presence rule can object.
        (downloads / "cleanlanguage-plugin-1.0.19.zip.sha256").unlink()
        return
    if relative == "SUMS_REMOVE":
        (downloads / "SHA256SUMS").unlink()
        return
    if relative == "PLUGIN_REMOVE":
        # The plugin zip, its sidecar and its SHA256SUMS line are removed
        # together, so the pair presence rule (and the SHA256SUMS plugin
        # naming rule, its redundant partner) can object, and nothing else.
        plugin = "cleanlanguage-plugin-1.0.19.zip"
        (downloads / plugin).unlink()
        (downloads / f"{plugin}.sha256").unlink()
        sums = (downloads / "SHA256SUMS").read_text(encoding="utf-8")
        kept = [line for line in sums.split("\n") if line and not line.endswith(f"  {plugin}")]
        (downloads / "SHA256SUMS").write_text("\n".join(kept) + "\n", encoding="utf-8")
        return
    if relative.startswith("DEL:"):
        (root / relative[len("DEL:"):]).unlink()
        return
    if relative == "SYMLINK":
        (root / "site" / "stray").symlink_to("ghost")
        return
    if relative == "TOKEN_MOVE":
        # A hex-emitting token moved to the about source, with the built page
        # carrying the matching emission, so only the token-placement pin can
        # object; the real gate exits 3 on it, and a gate without the pin
        # accepts the pair, which the paired mutation requires.
        source = root / "site-src" / "pages" / "about.html"
        source.write_text(source.read_text(encoding="utf-8") + "\n<p>{{sum.full}}</p>\n", encoding="utf-8")
        edit(root, "site/about/index.html", "</main>", f"<p>{full_digest()}</p></main>")
        return
    if new == "MD_DIGEST":
        new = f"<p>{md_digest()}</p></main>"
    if relative.startswith("NEW:"):
        path = root / relative[len("NEW:"):]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(new, encoding="utf-8")
    else:
        edit(root, relative, old, new)


def mutated_gate(base: Path, number: int, old: str, new: str) -> Path:
    """A mutated copy of the gate, beside unmutated copies of the tools it
    loads, so the mutation and nothing else changes."""
    tools = base / f"mutation-{number}" / "tools"
    tools.mkdir(parents=True)
    text = gate_bytes().decode("utf-8")
    if old not in text:
        raise AssertionError(f"mutation {number}: {old!r} not in the gate")
    (tools / GATE.name).write_text(text.replace(old, new, 1), encoding="utf-8")
    for name in LOADED_TOOLS:
        shutil.copyfile(TOOLS / name, tools / name)
    return tools / GATE.name


def main() -> int:
    failures: list[str] = []
    cases = 0

    problem = pin_problem(gate_bytes())
    if problem is not None:
        print(f"FAIL: {problem}")
        print("test-site-surfaces: the byte pin failed; no case ran.")
        return 1
    cases += 1

    # The pin must stop every load on any byte change (the checked-load probe).
    if pin_problem(gate_bytes() + b"\n") is None:
        failures.append("the byte pin accepts a 1 byte change to the gate")
    cases += 1

    # The stated-residual check: the gate's docstring names the
    # descendant-selector hiding classes as a residual of the sighted
    # reading, with the build rules that close it, so that boundary of
    # is_hiding_element stays documented beside the other residuals; it
    # also states the exact glue tolerance beside a recorded digest, the
    # human-readable foreign attributes the grouped-run reading holds, the
    # foreign element allowlist (FOREIGN_ALLOWED_ELEMENTS), and the 2
    # foreign-content layers: the token grammar's end tag rule (the element
    # on top of the stack) and the browser tree of the vendored HTML5
    # parser.
    docstring = gate_bytes().decode("utf-8").split('"""', 2)[1]
    for named in ("descendant selector", ".figure .stack", ".scheme .sun", "SOURCE_CLASSES",
                  "at most 7 hex digits", "aria-label", "FOREIGN_ALLOWED_ELEMENTS",
                  "on top of the stack", "vendored HTML5 parser", "CDATA"):
        if named not in docstring:
            failures.append(f"the gate's docstring does not name {named!r} in its stated residuals")
        cases += 1

    # The README allowance must keep naming 1.0.19, the version from which a
    # hosted release is a complete pair: site/README.md states that policy
    # boundary permanently, and while the fixture's recorded version is
    # 1.0.19 the behavioural cases cannot see this entry, so the release
    # dry run of a later version is where dropping it first fails.
    line = next((l for l in gate_bytes().decode("utf-8").splitlines()
                 if l.startswith("README_VERSIONS = ")), "")
    for named in ('"1.0.18"', '"1.0.19"'):
        if named not in line:
            failures.append(f"the gate's README allowance does not name {named}, a pair-policy "
                            "boundary that site/README.md states after later releases ship")
        cases += 1

    # The Python version guard: the gate's readings rest on Python 3.14's
    # html.parser, so main() must refuse every other version with exit 3
    # before reading a file, and the workflows that run the gate check the
    # pinned release first (GATE_RUNNERS of tools/test-pages-build.py).
    source = gate_bytes().decode("utf-8")
    for needed in ("SUPPORTED_PYTHONS = ((3, 14),)", "sys.version_info[:2] not in SUPPORTED_PYTHONS"):
        if needed not in source:
            failures.append(f"the gate does not hold the Python version guard text {needed!r}")
        cases += 1

    # The mutation-direction enumeration of this suite's own docstring
    # stays complete: payload-held is a direction too.
    if "payload-held" not in (__doc__ or ""):
        failures.append("this suite's docstring does not name the payload-held mutation direction")
    cases += 1

    # The label tie allows no paired alias, so the docstring may not claim
    # one (the allowance was removed as unreachable).
    if "or its paired alias" in docstring:
        failures.append("the gate's docstring claims an artefact label may target a paired alias, "
                        "which the label tie does not allow")
    cases += 1

    # The separator walk (way 4a of the docstring): every code point from 0
    # to 0x10FFFF that is not a letter or a digit, used as the one separator
    # between 8 forged 8-digit hex groups, must be refused by the
    # grouped-run reading. The set is derived here from str.isalnum on its
    # own, never taken from the gate's is_group_separator, so a gate whose
    # separator reading reverts to a drawn list fails this walk on every
    # code point the list misses (U+1680 OGHAM SPACE MARK, U+0085 NEL and
    # the period among them), even with the byte pin re-recorded. The
    # probes run in batches joined by the letter Q, which is alphanumeric
    # and so never chains, so each probe stays its own chain and one
    # grouped-run call must refuse every probe of its batch, one report
    # line each; a batch whose refusal count differs is split and retried
    # down to single probes, where the single-probe verdict decides, so
    # every missed code point is found and named exactly. A broken gate
    # names the first 20 missed code points and the count of the rest.
    gate_module = load_gate_module()
    separator_misses: list[int] = []
    separators = [code_point for code_point in range(0x110000) if not chr(code_point).isalnum()]

    def probe_separators(codes: list[int]) -> None:
        text = "Q".join(chr(code).join(["deadbeef"] * 8) for code in codes)
        problems = gate_module.grouped_hex_problems("site/use/index.html", text, "page text")
        if len(problems) == len(codes):
            return
        if len(codes) == 1:
            if not problems:
                separator_misses.append(codes[0])
            return
        middle = len(codes) // 2
        probe_separators(codes[:middle])
        probe_separators(codes[middle:])

    for start in range(0, len(separators), 65536):
        probe_separators(separators[start:start + 65536])
    separators_walked = len(separators)
    cases += separators_walked
    for code_point in separator_misses[:20]:
        failures.append("the grouped-run reading accepts 8 forged hex groups separated by "
                        f"U+{code_point:04X} "
                        f"({unicodedata.name(chr(code_point), 'an unnamed code point')}), "
                        "which is not a letter or a digit")
    if len(separator_misses) > 20:
        failures.append(f"the grouped-run reading accepts {len(separator_misses) - 20} further "
                        "non-alphanumeric separator code points beyond the 20 named above")
    if separators_walked < 950000:
        failures.append(f"the separator walk visited {separators_walked} code points; the Python 3.14 "
                        "Unicode database leaves more than 950000 code points outside the letters and "
                        "digits, so a shorter walk skipped part of its domain")
    cases += 1

    # The character-allowlist walk (way 4b of the docstring): every code
    # point of each refused class must be refused by the gate's
    # forbidden_text_problems, probed bare and behind the letter base x, so
    # a recorded default-ignorable range stays bound even for its combining
    # marks: a gate that loses such a range still refuses the bare mark
    # through its combining-mark anchor (the neighbouring probe character
    # is no letter), and only the letter-base probe fails on exactly the
    # lost code points. Every combining mark outside the refused classes
    # must be refused behind a digit base and accepted behind a letter
    # base, binding the anchor in both directions. The classes are derived
    # here from unicodedata and from this suite's own
    # SUITE_DEFAULT_IGNORABLE ranges, never from the gate's constants, so a
    # gate whose derivation or recorded ranges lose a member fails here on
    # that code point. The probes run in batches, one allowlist call for
    # many code points, and each refusal is read back per code point from
    # the U+XXXX name in its report line (named_codes), so no code point's
    # verdict rests on another's. A broken gate names the first 20 missed
    # code points of each walk and the count of the rest.
    forbidden_codes: list[int] = []
    mark_codes: list[int] = []
    for code_point in range(0x110000):
        character = chr(code_point)
        category = unicodedata.category(character)
        if (character in SUITE_DEFAULT_IGNORABLE
                or category in ("Cf", "Co", "Cn", "Cs", "Zl", "Zp")
                or (category == "Cc" and character not in "\t\n\r")):
            forbidden_codes.append(code_point)
        elif category in ("Mn", "Me"):
            mark_codes.append(code_point)
    forbidden_misses: list[int] = []
    for start in range(0, len(forbidden_codes), 65536):
        batch = forbidden_codes[start:start + 65536]
        bare = named_codes(gate_module.forbidden_text_problems(
            "site/use/index.html", "".join(map(chr, batch)), "page text"))
        lettered = named_codes(gate_module.forbidden_text_problems(
            "site/use/index.html", "".join("x" + chr(code) for code in batch), "page text"))
        forbidden_misses += [code for code in batch if code not in bare or code not in lettered]
    behind_digit = named_codes(gate_module.forbidden_text_problems(
        "site/use/index.html", "".join("2" + chr(code) for code in mark_codes), "page text"))
    behind_letter = named_codes(gate_module.forbidden_text_problems(
        "site/use/index.html", "".join("x" + chr(code) for code in mark_codes), "page text"))
    anchor_misses = [code for code in mark_codes
                     if code not in behind_digit or code in behind_letter]
    forbidden_walked = len(forbidden_codes)
    marks_walked = len(mark_codes)
    cases += forbidden_walked + marks_walked
    for code_point in forbidden_misses[:20]:
        failures.append(f"the character allowlist accepts U+{code_point:04X} "
                        f"({unicodedata.name(chr(code_point), 'an unnamed code point')}), bare or "
                        "behind a letter base, a code point of a refused class (Default_Ignorable, "
                        "Cf, Co, Cn, Cs, Zl, Zp, or Cc outside tab, line feed and carriage return)")
    if len(forbidden_misses) > 20:
        failures.append(f"the character allowlist accepts {len(forbidden_misses) - 20} further code "
                        "points of the refused classes beyond the 20 named above")
    for code_point in anchor_misses[:20]:
        failures.append(f"the combining-mark anchor misreads U+{code_point:04X} "
                        f"({unicodedata.name(chr(code_point), 'an unnamed code point')}): a combining "
                        "mark must be refused behind a digit base and accepted behind a letter base")
    if len(anchor_misses) > 20:
        failures.append(f"the combining-mark anchor misreads {len(anchor_misses) - 20} further marks "
                        "beyond the 20 named above")
    if forbidden_walked < 950000:
        failures.append(f"the character-allowlist walk visited {forbidden_walked} code points; the "
                        "Python 3.14 Unicode database puts more than 950000 code points in the refused "
                        "classes, so a shorter walk skipped part of its domain")
    if marks_walked < 1500:
        failures.append(f"the combining-mark walk visited {marks_walked} code points; the Python 3.14 "
                        "Unicode database defines more than 1500 combining marks outside the other "
                        "refused classes, so a shorter walk skipped part of its domain")
    cases += 2

    # The blank-or-control derivation's stated cover: the gate derives
    # BLANK_OR_CONTROL from the Cc, Zs, Zl and Zp categories and states that
    # every character str.isspace() reads as whitespace is of one of these
    # categories; this full scan holds that statement to the Unicode database
    # the gate runs on.
    isspace_outside = [code for code in range(0x110000) if chr(code).isspace()
                       and chr(code) not in gate_module.BLANK_OR_CONTROL]
    for code_point in isspace_outside[:20]:
        failures.append(f"BLANK_OR_CONTROL misses U+{code_point:04X} "
                        f"({unicodedata.name(chr(code_point), 'an unnamed code point')}), which "
                        "str.isspace() reads as whitespace")
    if len(isspace_outside) > 20:
        failures.append(f"BLANK_OR_CONTROL misses {len(isspace_outside) - 20} further whitespace "
                        "code points beyond the 20 named above")
    cases += 1

    with tempfile.TemporaryDirectory() as scratch:
        base = Path(scratch)
        pristine = build_fixture(base)

        # The false-positive regression: the committed tree passes, which
        # shows the stated allowances are sufficient for the committed site
        # (the allow-file cases below bind each enumeration the other way).
        result = run_gate(pristine)
        if result.returncode != 0 or "Every deployed text surface" not in result.stdout:
            failures.append(f"the pristine tree does not pass: exit {result.returncode}: "
                            f"{result.stdout}{result.stderr}")
        cases += 1

        # The loaded-tools exit: a copy of the gate beside build-site.py but
        # without check-install-page.py must exit 3 with the documented
        # unreadable-input message, never crash, even though the loads run
        # before main().
        lonely = base / "lonely-tools"
        lonely.mkdir()
        shutil.copyfile(GATE, lonely / GATE.name)
        shutil.copyfile(TOOLS / "build-site.py", lonely / "build-site.py")
        result = run_gate(pristine, lonely / GATE.name)
        if result.returncode != 3 or "could not read an input" not in result.stderr:
            failures.append(f"a gate copy without its loaded tools exits {result.returncode}, not 3 with "
                            f"the unreadable-input message: {result.stdout}{result.stderr}")
        cases += 1

        # The corpus loops record each case's real-gate result by name; the
        # mutation matrix reads the recorded result instead of running the
        # real gate again on an identically prepared copy, so each direction
        # still binds the real gate's verdict while the suite runs each
        # corpus case once.
        refusal_results: dict[str, subprocess.CompletedProcess] = {}
        unreadable_results: dict[str, subprocess.CompletedProcess] = {}
        for number, (name, relative, old, new, fragment) in enumerate(REFUSALS, start=1):
            root = case_root(base, pristine, number)
            apply_case(root, relative, old, new)
            result = run_gate(root)
            refusal_results[name] = result
            report = result.stdout + result.stderr
            if result.returncode != 1:
                failures.append(f"refusal case {name!r}: exit {result.returncode}, not 1: {report}")
            elif fragment not in report:
                failures.append(f"refusal case {name!r}: the report does not hold {fragment!r}: {report}")
            cases += 1

        # The grouped forged-checksum fixture: each code point of
        # GROUPED_FORGED_CODES groups its own forged 64-digit checksum on
        # one page (the letter x between payloads keeps the runs from
        # chaining into each other). One run reads every refusal because
        # each payload binds the same two readings, the character allowlist
        # and the grouped-run reading; the gate must exit 1 and name every
        # one of the code points.
        root = case_root(base, pristine, "grouped-forged")
        combined = "x".join(("deadbeef" + chr(code)) * 7 + "deadbeef"
                            for code in GROUPED_FORGED_CODES)
        apply_case(root, "site/use/index.html", "</main>", "<p>" + combined + "</p></main>")
        result = run_gate(root)
        report = result.stdout + result.stderr
        if result.returncode != 1:
            failures.append(f"the grouped forged-checksum fixture: exit {result.returncode}, "
                            f"not 1: {report}")
        for code in GROUPED_FORGED_CODES:
            if result.returncode == 1 and f"U+{code:04X}" not in report:
                failures.append("the grouped forged-checksum fixture: the report does not name "
                                f"U+{code:04X}: {report}")
            cases += 1

        for number, (name, relative, old, new) in enumerate(ACCEPTANCES, start=1):
            root = base / f"acceptance-{number}"
            shutil.copytree(pristine, root)
            apply_case(root, relative, old, new)
            result = run_gate(root)
            if result.returncode != 0 or "Every deployed text surface" not in result.stdout:
                failures.append(f"acceptance case {name!r}: exit {result.returncode}, not 0: "
                                f"{result.stdout}{result.stderr}")
            cases += 1

        for number, (name, relative, old, new) in enumerate(UNREADABLE, start=1):
            root = base / f"unreadable-{number}"
            shutil.copytree(pristine, root)
            apply_case(root, relative, old, new)
            result = run_gate(root)
            unreadable_results[name] = result
            if result.returncode != 3:
                failures.append(f"unreadable case {name!r}: exit {result.returncode}, not 3: "
                                f"{result.stdout}{result.stderr}")
            cases += 1

        for number, entry in enumerate(MUTATIONS, start=1):
            name, old, new, flipped, direction = entry[:5]
            gate = mutated_gate(base, number, old, new)
            if direction == "payload-held":
                held = entry[5]
                case = next(item for item in REFUSALS if item[0] == flipped)
                root = base / f"mutation-{number}" / "repo"
                shutil.copytree(pristine, root)
                apply_case(root, case[1], case[2], case[3])
                real = refusal_results[flipped]
                mutated = run_gate(root, gate)
                if real.returncode != 1:
                    failures.append(f"mutation {name!r}: the real gate does not refuse {flipped!r}")
                report = mutated.stdout + mutated.stderr
                if mutated.returncode != 1 or held not in report:
                    failures.append(f"mutation {name!r}: the weakened gate no longer refuses {flipped!r} "
                                    f"with the surviving layer's report {held!r}, so the 2 foreign "
                                    f"layers are not independent: exit {mutated.returncode}: {report}")
                cases += 1
                continue
            if direction == "pristine-fails":
                result = run_gate(pristine, gate)
                if result.returncode == 0:
                    failures.append(f"mutation {name!r}: the pristine tree still passes the mutated gate; "
                                    "the rule it weakens is not bound by any behavioural case")
            elif direction == "unreadable-passes":
                case = next(entry for entry in UNREADABLE if entry[0] == flipped)
                root = base / f"mutation-{number}" / "repo"
                shutil.copytree(pristine, root)
                apply_case(root, case[1], case[2], case[3])
                real = unreadable_results[flipped]
                mutated = run_gate(root, gate)
                if real.returncode != 3:
                    failures.append(f"mutation {name!r}: the real gate does not exit 3 on {flipped!r}")
                if mutated.returncode != 0:
                    failures.append(f"mutation {name!r}: the mutated gate does not pass {flipped!r}, so the "
                                    "case does not bind the weakened rule: "
                                    f"{mutated.stdout}{mutated.stderr}")
            else:
                case = next(entry for entry in REFUSALS if entry[0] == flipped)
                root = base / f"mutation-{number}" / "repo"
                shutil.copytree(pristine, root)
                apply_case(root, case[1], case[2], case[3])
                real = refusal_results[flipped]
                mutated = run_gate(root, gate)
                if real.returncode != 1:
                    failures.append(f"mutation {name!r}: the real gate does not refuse {flipped!r}")
                if mutated.returncode != 0:
                    failures.append(f"mutation {name!r}: the mutated gate still refuses {flipped!r}, so the "
                                    "case does not bind the weakened rule: "
                                    f"{mutated.stdout}{mutated.stderr}")
            cases += 1

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        print(f"test-site-surfaces: {len(failures)} of {cases} cases failed.")
        return 1
    print(f"test-site-surfaces: all {cases} cases passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
