#!/usr/bin/env python3
"""Behavioural cases and the byte pin for tools/check-site-surfaces.py.

The suite holds the site-wide allow gate 3 ways:

1. The byte pin: the gate file must hash to GATE_SHA256, recorded here by a
   reviewer with the change that lands it, so a 1 byte change to the gate
   stops every case below from running until the pin is re-recorded in the
   same reviewed change. The 2 tools the gate loads its readings from are
   pinned by their own suites (tools/test-install-page.py pins
   tools/check-install-page.py; tools/test-build-site.py and
   tools/test-gensrc-regenerate.py hold tools/build-site.py).

2. The payload corpus: every executed payload from the discovery history of
   the old deny scans and of the review rounds of this gate is a permanent
   refusal case. Each case copies a pristine
   fixture of the committed tree, injects the payload into a built page or a
   deployed file, runs the gate whole in a subprocess, and requires exit 1
   with the expected report. The pristine fixture itself must pass (the
   false-positive regression): the committed site is the proof that every
   stated allowance is sufficient, and a case that removes an allow-file
   entry or adds an unused one must fail, so the enumeration binds both ways.
   ACCEPTANCES holds the layouts the gate must keep accepting (the keep-two
   hosted pair among them), and UNREADABLE the inputs it must exit 3 on.

3. The mutation matrix: for each named weakening of an allow rule, the suite
   writes a mutated copy of the gate beside copies of the tools it loads and
   requires the weakening to flip a named behavioural case (a payload the
   real gate refuses passes the mutated gate, the pristine fixture that
   the real gate accepts fails it, or an unreadable input the real gate
   exits 3 on passes it), so a named rule is not held only by the byte pin.
   The matrix is an enumeration, not a completeness claim: a branch outside
   it is held only by the byte pin until a mutation is added here.

Run with: python3 -I tools/test-site-surfaces.py
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
import tempfile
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
GATE_SHA256 = "f6a07f3b33534dcf1d7014fdc433984322fb501ae28c359d469579f59f970b80"

RECORDED_CHECKSUM = "5fd540f8033c867d2c602bd964acc3dd81178125b9004c119f15c03fbe70c5a8"
FORGED_HEX = "deadbeef" * 8
FULLWIDTH_HEX = "\uff44\uff45\uff41\uff44\uff42\uff45\uff45\uff46" * 8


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
    return root


def case_root(base: Path, pristine: Path, number: int) -> Path:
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


def md_digest() -> str:
    return hashlib.sha256((REPO_ROOT / "site/downloads/cleanlanguage-instructions-8k.md").read_bytes()).hexdigest()


# The refusal corpus: (name, file, old, new, a fragment the report must hold).
# Each payload was executed against the tree the old deny scans gated and
# deployed silently there; each is a permanent regression case of this gate.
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
# The review-round corpus: each executed bypass of the gate's first version is
# a permanent refusal case, and the keep-two layout a permanent acceptance.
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
    ("an emptied SHA256SUMS", "NEW:site/downloads/SHA256SUMS", "", "", "does not name"),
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

# The layouts the gate must keep accepting: (name, keyword or edit) applied to
# a pristine copy; the gate must exit 0. PRIOR_PAIR is the keep-two layout:
# the previous release pair hosted, each zip with its own correct sidecar,
# beside the latest pair (template: the latest version and the one before it
# stay downloadable).
ACCEPTANCES = [
    ("the keep-two layout: the previous release pair hosted beside the latest", "PRIOR_PAIR", "", ""),
]

# The inputs the gate must exit 3 on (an input that cannot be read), each an
# edit of a pristine copy.
UNREADABLE = [
    ("a malformed release record", "site-src/release.json", '"version": "1.0.19"', '"version": "x"'),
]

# The mutation matrix: (name, old gate text, new gate text, flipped case).
# Each entry weakens 1 allow rule in a mutated copy of the gate and must flip
# the named behavioural case: a payload the real gate refuses passes the
# mutated gate (direction "payload-passes"), or the pristine tree the real
# gate accepts fails it (direction "pristine-fails"). PRISTINE names the
# pristine fixture as the subject.
MUTATIONS = [
    ("comment and raw-surface entity decoding dropped",
     'if kind in ("comment", "declaration", "script", "style"):\n        return html.unescape(text)',
     'if kind in ("comment", "declaration", "script", "style"):\n        return text',
     "an entity-coded hex run in a comment", "payload-passes"),
    ("the joined reading no longer joins across inline elements",
     "        self.flow.append(data)\n        if not self.sighted_hiding():",
     '        self.flow.append(data + "\\n")\n        if not self.sighted_hiding():',
     "a hex run split by an inline tag inside hidden text", "payload-passes"),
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
     "a download offer naming no file in href or text", "payload-passes"),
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
     "a hex run split by an empty section inside the doc region", "payload-passes"),
    ("the sighted reading breaks at a bare table cell again",
     "        if tag in TABLE_PARTS and not self.in_table():",
     "        if False:",
     "a hex run split by a bare table cell outside a table", "payload-passes"),
    ("the sighted reading renders template elements again",
     '        sighted = self.sighted_hiding() or hiding or tag == "template"',
     "        sighted = self.sighted_hiding() or hiding",
     "a hex run split by an empty template element", "payload-passes"),
    ("the own-origin downloads existence check dropped",
     "            if name_part and name_part not in self.digests:",
     "            if False:",
     "an own-origin absolute download link naming no committed file", "payload-passes"),
    ("the dot-segment resolution dropped",
     "    resolved = resolve_site_path(rel, value)",
     '    resolved = value if value.startswith("/") else "/"',
     "a dot-segment download link", "payload-passes"),
    ("the control-character and backslash refusal dropped",
     '    if any(ord(ch) < 0x20 or ch == "\\x7f" for ch in value) or "\\\\" in value:',
     "    if False:",
     "a control-character address in a link", "payload-passes"),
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
     'ZIP_NAME = re.compile(r"[^\\s\\"\'`<>\\[\\]/\\\\,=;:?#&|]*\\.zip")',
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
     "        match = SUMS_LINE.fullmatch(line.strip())\n        if match is None:",
     "        match = SUMS_LINE.fullmatch(line.strip())\n        if match is None:\n            continue\n"
     "        if False:",
     "a malformed SHA256SUMS line", "payload-passes"),
    ("the sidecar stands-beside rule dropped",
     "        if parsed_names != [named]:",
     "        if False:",
     "the sidecar of the skill zip naming the plugin zip instead", "payload-passes"),
    ("the SHA256SUMS skill-zip presence rule dropped",
     "        if facts.checksum != PLACEHOLDER_CHECKSUM and facts.skill_zip not in parsed_names:",
     "        if False:",
     "an emptied SHA256SUMS", "payload-passes"),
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
    ("script and style content no longer read as a surface",
     "        if self.raw_element is not None:\n"
     '            self.surfaces.append((self.raw_element, f"{self.raw_element} content", data))\n'
     "            return",
     "        if False:\n            return",
     "an entity-coded hex run in style content", "payload-passes"),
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
]


def apply_case(root: Path, relative: str, old: str, new: str) -> None:
    downloads = root / "site" / "downloads"
    skill = "cleanlanguage-1.0.19.zip"
    if relative == "PRIOR_PAIR":
        # The keep-two layout: the previous release pair, each zip beside its
        # own correct sidecar, hosted under the latest pair.
        for name, data in (("cleanlanguage-1.0.18.zip", b"prior skill zip\n"),
                           ("cleanlanguage-plugin-1.0.18.zip", b"prior plugin zip\n")):
            (downloads / name).write_bytes(data)
            digest = hashlib.sha256(data).hexdigest()
            (downloads / f"{name}.sha256").write_text(f"{digest}  {name}\n", encoding="utf-8")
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
    # is_hiding_element stays documented beside the other residuals.
    docstring = gate_bytes().decode("utf-8").split('"""', 2)[1]
    for named in ("descendant selector", ".figure .stack", ".scheme .sun", "SOURCE_CLASSES"):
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

    with tempfile.TemporaryDirectory() as scratch:
        base = Path(scratch)
        pristine = build_fixture(base)

        # The false-positive regression: the committed tree passes, which
        # proves every stated allowance in the gate's docstring is needed and
        # sufficient for the committed site.
        result = run_gate(pristine)
        if result.returncode != 0 or "Every deployed text surface" not in result.stdout:
            failures.append(f"the pristine tree does not pass: exit {result.returncode}: "
                            f"{result.stdout}{result.stderr}")
        cases += 1

        for number, (name, relative, old, new, fragment) in enumerate(REFUSALS, start=1):
            root = case_root(base, pristine, number)
            apply_case(root, relative, old, new)
            result = run_gate(root)
            report = result.stdout + result.stderr
            if result.returncode != 1:
                failures.append(f"refusal case {name!r}: exit {result.returncode}, not 1: {report}")
            elif fragment not in report:
                failures.append(f"refusal case {name!r}: the report does not hold {fragment!r}: {report}")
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
            if result.returncode != 3:
                failures.append(f"unreadable case {name!r}: exit {result.returncode}, not 3: "
                                f"{result.stdout}{result.stderr}")
            cases += 1

        for number, (name, old, new, flipped, direction) in enumerate(MUTATIONS, start=1):
            gate = mutated_gate(base, number, old, new)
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
                real = run_gate(root)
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
                real = run_gate(root)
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
