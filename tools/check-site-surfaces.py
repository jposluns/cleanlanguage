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
file that is not valid UTF-8 is refused. A symbolic link or a folder entry
that is not a regular file or a folder, anywhere under site/ (site/downloads/
included), is an input this gate refuses to read (exit 3), so an aliased or
swapped entry cannot stand in for a committed file.

Readings. Each HTML page is read 4 ways, so each text channel the parser
yields is scanned (the non-text channels are the stated residuals below):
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
      Text that a browser renders as nothing contributes nothing: no text
      and no flow break ([hidden], popover, a closed dialog, the .vh and
      other hiding classes, the HIDING_ELEMENTS of
      tools/check-install-page.py), so a hidden decoy character cannot split
      a shown run. aria-hidden="true" and inert are not visual hiding: a
      browser renders such text normally (the one removes it from the
      accessibility tree, the other only disables interaction), so this
      reading keeps that text as shown, and a .vh decoy between aria-hidden
      or inert chunks joins them here exactly as a sighted reader sees them
      joined. template content is never rendered and contributes nothing
      either. A FLOW_BREAKS tag breaks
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

The page reader parses where it matters as a browser does: a self-closing
spelling of a non-void start tag (<span class="vh" /> or <a href=... />) is a
start tag whose element stays open until its end tag, because HTML5 ignores
the slash on a non-void element; the first of a repeated attribute wins, as
browsers keep the first; and an empty attribute value is kept, never dropped.
So neither the self-closing spelling, a duplicate attribute, nor an empty
value can desynchronize these readings from what a browser shows or follows.
Where this tokenizer and a browser would read a page differently, the
construct is refused outright instead of modelled, because no deployed page
writes it:
  * an end tag whose matching open element lies beyond an HTML5 scope
    boundary (an open table, td, th, caption or template element), which a
    browser ignores while a plain pop would honour it;
  * a self-closing spelling of a raw-text or RCDATA element (title,
    textarea, script, style, xmp, iframe, noembed, noframes, noscript,
    plaintext), which HTML5 reads as an open element whose content is text
    until its end tag while this tokenizer would parse that content as
    markup;
  * inside a noscript element, any tag attribute, any raw-text or nested
    noscript element, and any comment, declaration, processing instruction
    or marked section: a JavaScript-enabled browser reads noscript content
    as raw text up to the first </noscript spelling, so any channel that
    could carry that spelling early would desynchronize this reading from
    the live tree (the deployed pages write only plain tags and text
    there);
  * an a element nested inside an open a element, which HTML5 closes at
    the nested start tag while this reading keeps it open, moving the
    shown label between links;
  * a meta charset declaring anything but UTF-8, and a meta http-equiv
    content-type: every deployed page is UTF-8 and is read here as UTF-8,
    so a page a browser would decode under another charset is refused
    before any comparison can diverge.

Channels no reading here can model are refused outright, because the
committed pages never use them, so refusing the channel closes it without
modelling it, failing closed: a style attribute (inline CSS can hide, move
or reorder what a browser shows, which no text reading decides), a srcdoc
attribute (a nested document this parser does not parse as markup, so a
value split by tags there would render joined while reading split), and any
non-whitespace text inside an svg or math element (foreign content whose
rendering rules differ from HTML's; the pages' own svg icons hold only
elements and whitespace, so this refusal never fires on the committed
site). The whole foreign fragment is held by 2 layers that cross-bind
the payload classes both can read (foreign text, a mismatched foreign
end tag, a disallowed element standing in the browser tree): for those,
either layer alone still refuses the payload when the other is weakened,
and tools/test-site-surfaces.py binds that both ways. The spellings only
the token stream shows (a self-closing foreign start tag, and a breakout
start tag HTML5 pops out of the tree before it can stand in it) are
layer 1's own refusals, bound by their behavioural cases alone:
  * Layer 1 reads the token stream as a strict grammar over a stack of
    the open foreign element names (the svg or math container and the
    allowlisted children), compared case-insensitively (the tokenizer
    lowers every tag name). Only the element names of
    FOREIGN_ALLOWED_ELEMENTS (path and circle, the names a scan of
    every built page under site/ finds inside the pages' svg icons; no
    page carries a math element) may start while the stack is raised,
    and any other start tag is refused outright, naming the tag:
    every HTML5 breakout tag (img, p, div and the rest of the spec's
    list) and foreignObject included. An end tag met while the stack
    is raised must name the element on top of the stack, or it is
    refused by name: HTML5 ignores a mismatched foreign end tag (a
    stray </math> inside an open svg leaves the svg open in a
    browser), so lowering any boundary for it would desynchronize this
    reading. A self-closing spelling of an allowlisted child closes at
    once, as HTML5 honours the flag in foreign content and the built
    pages write their icons that way; a self-closing svg or math start
    tag stays refused outright. A comment, a processing instruction, a
    declaration or a marked section met while the stack is raised is
    refused outright: no deployed page writes one there. A CDATA
    section is refused anywhere on a page, foreign or not: no built
    page ships one, and inside foreign content a browser reads it as
    text while this tokenizer reads a declaration.
  * Layer 2 reads the browser tree: each generated page is parsed
    with the vendored HTML5 parser (html5lib 1.1), loaded exactly as
    tools/build-site.py loads it (vendor_folder, the byte pin of
    vendor_problems, and a parser child under -I -S with the vendor
    folder first on its path and bytecode writing off). In that tree,
    every svg and math element may hold only descendant elements named
    in FOREIGN_ALLOWED_ELEMENTS and no non-whitespace text; anything
    else is refused, naming the page and the element. When the
    vendored parser cannot be loaded or its pin does not hold, this
    gate fails closed (exit 3) and says so.

The character allowlist, which runs before the allow rules on each page's
raw text, on each decoded surface (so a character spelled as an entity
reference is read too) and on every other deployed text file: any character
that is a Default_Ignorable_Code_Point (the ranges of
DEFAULT_IGNORABLE_RANGES, recorded from the Unicode standard with their
source version stated there), of Unicode general category Cf, Co, Cn, Cs,
Zl or Zp, a Cc control other than tab, line feed and carriage return, or a
combining mark (Mn or Me) whose base, the nearest preceding character that
is not itself a combining mark, is not a letter, is refused outright,
naming the file and the code point (forbidden_text_problems). A renderer
may show nothing or an undefined glyph for such a character, so no text
reading can decide what a reader sees around one; no deployed surface
carries any, so refusing the character closes the channel without
modelling it, failing closed. The category sets are derived at import by a
full scan of every code point with unicodedata, never hand-listed;
Default_Ignorable, which unicodedata does not expose, comes from the
recorded ranges.

Numeric character references are read on the raw markup of each page
before parsing (dropped_reference_problems): a reference to zero, to a C0
control other than tab, line feed and carriage return, to DEL, to a C1
control, to a surrogate, to a noncharacter or to a code point above
0x10FFFF, with or without its closing semicolon, is refused outright,
naming the page and the reference. The parser does not decode every such
spelling to the referenced character: html.unescape drops a reference to
a C0 control other than form feed, to DEL or to a noncharacter, where a
browser keeps the character in the DOM; it turns zero, a surrogate and an
out-of-range reference into U+FFFD; it rewrites most C1 references to the
windows-1252 characters a browser also shows; and a form-feed reference
decodes to a control the allowlist refuses. So an entity spelling of a
refused character could otherwise vanish from every decoded reading; no
deployed page writes any numeric reference to these code points, so
refusing the spelling itself closes the channel without modelling it,
failing closed. A reference the parser decodes faithfully needs no rule
here: the decoded surfaces carry the character itself, which the
allowlist above judges.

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
     run at all. Only the install and verify sources may carry a
     hex-emitting token at all (HEX_EMITTING_PAGES): a token moved to or
     added on any other page source is an input this gate refuses to read
     (exit 3), so the emission accounting cannot be re-aimed by editing
     another hand-authored source. In the readings a reader sees joined
     ((a) and (d)), in every non-page text file, and in each attribute
     value outside foreign content (a browser can render an attribute such
     as title or alt as shown text) plus the human-readable foreign
     attributes of FOREIGN_READABLE_ATTRS (aria-label and title, which
     assistive technology speaks), the hex runs whose gaps hold only group
     separator characters (is_group_separator: every character that is not
     a letter or a digit, the complement of the value alphabets rather than
     a drawn list, so a period, a comma or any other shown punctuation
     separates no less than a blank does) are read as one chain, and the runs of a
     chain that are not themselves contiguous runs of 64 or more must
     assemble to fewer than 64 hex digits, whatever their value; in a
     chain that holds a contiguous run of 64 or more they must assemble
     to at most 7 hex digits (DIGEST_CHAIN_GLUE_LIMIT), the exact
     tolerance beside a recorded digest. So a grouped spelling of a
     forged or a replayed checksum (deadbeef deadbeef ..., or the true
     value in groups of 8) is refused even when a genuine contiguous
     digest sits in the same chain, and so is any shorter forged group
     glued through separators onto a recorded digest: beside a digest, a
     chain tolerates only the incidental hex characters neighbouring
     words and labels contribute (the a and 256 of a page's SHA-256
     label), at most 7 hex digits, below even one 8-digit group.
  2. The published-checksum sentence (CHECKSUM_PUBLISHED_PHRASE of
     tools/build-site.py), read whitespace-collapsed through reader_text: on
     each generated page, in each reading, its count must equal the count the
     page's source tokens emit ({{release.sum_block}} in the release state,
     {{release.sum_phrase}}); every other file must not hold it. The id
     published-checksum, which {{release.sum_block}} emits in the release
     state, is held to the same per-page token count, so the id cannot be
     planted on another page or in the placeholder state. Only the install,
     verify and disclosure sources may carry a sentence-emitting token
     (SENTENCE_EMITTING_PAGES, {{release.sum_block}} and
     {{release.sum_phrase}}), and only the install and verify sources the
     block: a token moved to or added on any other page source is an input
     this gate refuses to read (exit 3).
  3. A zip-shaped name must be a name the release records. A name is read as
     the maximal run of characters ending in .zip that contains none of the
     separator characters (every blank-or-control character of the derived
     BLANK_OR_CONTROL set, the quotes, backquote, angle brackets,
     square brackets, slash, backslash, comma, equals, semicolon, colon,
     question mark, hash, ampersand and vertical bar), so a wrapped or
     punctuation-bounded spelling such as unofficial~name.zip or name(1).zip
     is read whole and refused; a name split by one of those separators reads
     as separate tokens, with two grouped backstops: a suffix token ending
     in .zip whose stem holds a letter or digit is itself read and refused
     by this rule, and a .zip suffix whose own four characters are
     interleaved with group separator characters (every character that is
     not a letter or a digit; SPLIT_ZIP) is refused outright, read both on
     the case-folded text as written and on the reader_text normalization
     (split_zip_readings), so a split inside the suffix cannot hide the
     name, not even behind a combining mark that NFKC would compose into a
     suffix letter before a normalized-only reading could see it. Allowed: on the pages and in the
     instruction downloads, the recorded skill and plugin zip names; in
     site/_headers, site/_redirects, site/downloads/SHA256SUMS and the
     .sha256 sidecars, additionally any committed file name under
     site/downloads/, because the hosted-pair layout legitimately names every
     hosted artefact there (the layout keeps previous release pairs beside
     the latest, at most 5 pairs in all, the MAX_HOSTED_VERSIONS of
     tools/set-release-links.py) and build-site.py --check holds that set to
     the reviewed static_files list of site-src/site.json; in site/_redirects and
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
     version. The rule also has a grouped reading
     (grouped_version_problems): in each chain of digits-and-dots runs
     joined only by group separator characters (every character that is not
     a letter or a digit), the consecutive runs that are not themselves
     version-shaped tokens (those are held one by one by this rule) are
     read assembled, and an assembly that is version-shaped must be an
     allowed version, so a version split by any separator (Version 9.9. 9)
     is refused. A version-shaped run bounds the assembly, because this
     rule already holds it and the committed style-guide sentence writes an
     allowed version directly before a separate number; the residual that
     leaves is stated below. Stated allowances:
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
         committed file under site/downloads/, because the hosted-pair
         layout keeps previous release pairs there (at most 5, the
         MAX_HOSTED_VERSIONS of tools/set-release-links.py) and those files
         name them;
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
     backslash (which URL parsing folds into a plain address) are refused;
     the control check runs on the raw attribute value before any
     whitespace is trimmed, so a control character can never be trimmed
     away before it is seen. A ping attribute is refused outright: it is a
     multi-address list that no deployed page carries, so no list-splitting
     semantics need modelling here.
     The rule runs over the link attributes (href, src, action, formaction,
     poster, cite, data, ping), each srcset candidate (split from its
     descriptors on the ASCII whitespace HTML5 splits srcset on, never on
     any other character, so a candidate holding a no-break space or a
     control character keeps it and is refused), and every URL-shaped
     token in any reading of any scanned file, the reader_text readings
     included, so an uppercase, fullwidth, invisible-split or tag-split
     spelling is read in normalized form (and compared case-folded there;
     the raw and decoded readings compare exactly; the invisible characters
     reader_text deletes are its ZERO_WIDTH and INVISIBLE sets, and every
     other invisible or format character is refused outright by the
     character allowlist before any comparison is needed). A meta http-equiv
     refresh and a base element are refused on every page: one redirects the
     reader and the other rebases every relative address. The rule binds
     both ways: an entry of site-src/external-urls.txt that no deployed file
     uses is refused too, so the committed enumeration cannot silently grow
     stale. An internal link, after dot-segment resolution against the
     page's own path, that lands under /downloads/ must name a committed
     file there; the bare /downloads/ folder names no committed file and is
     refused. An own-origin absolute address is held to the same
     dot-segment reading, and its resolved path must also exist under the
     committed site/ (the named file, or a folder holding an index.html),
     because tools/check-links.py and the build's link resolution skip
     absolute addresses, so no other gate resolves them. An own-origin
     path holding an empty segment (a doubled slash) is refused before any
     resolution: dropping the empty segment can read a different file than
     an edge serves, and no committed link writes one.
     A link whose shown label names a recorded artefact (a committed
     download name, a recorded zip name or a stable alias) must target that
     artefact: its href must be a generated release-artefact address whose
     last path segment is that name, or must resolve under the committed
     site to exactly /downloads/ followed by that name, so an
     artefact-named lure cannot point elsewhere, not even at a same-named
     file in another folder.
  6. The committed artefacts cross-check. Every entry under site/downloads/
     must be an enumerated artefact: a name the static_files list of
     site-src/site.json records there, or SHA256SUMS; any other entry is a
     planted file and is refused, whatever its shape, so a planted file can
     never allow-list its own digest, name or /downloads/ path (a
     pair-shaped name is not exempt: tools/set-release-links.py records
     every hosted pair file in static_files, so a legitimately hosted
     prior pair is always enumerated there). No committed download file may be
     empty. Every committed .zip there must have its .sha256 sidecar
     committed beside it, and site/downloads/SHA256SUMS must exist, in
     every state. In the release state the committed skill zip must exist
     and hash to the recorded checksum, the committed plugin zip must
     exist, and SHA256SUMS must name them both. Every .sha256 sidecar and
     SHA256SUMS line must equal the recomputed digest of the committed file
     it names; a .sha256 sidecar holds exactly 1 line and names the file it
     stands beside; SHA256SUMS names no file twice. Each checksum file is
     exactly '<sha256>  <file name>' lines, each ended by a line feed, with
     no blank line, no padding and no control or separator character, so
     the file feeds sha256sum -c unaltered; an empty, padded or otherwise
     decorated checksum file is refused, failing closed.
  7. site/_redirects is held to the recorded rules alone, so no line of it
     can shadow a deployed page or a committed file. Every non-empty line
     is exactly '<source> <destination> <status>' with single spaces.
     A line must be one of the fixed recorded lines (REDIRECT_FIXED_LINES:
     the 3 page moves, the 5 install folds, the legacy instruction-file
     names, /privacy, the icon aliases and the dropped-logo aliases), and
     each of those fixed lines must be present; or its source is one of the
     5 release-dependent sources (REDIRECT_RELEASE_SOURCES:
     /claude/download, /download, /download/checksum and the 2 latest
     aliases), its status 302 and its destination exactly what
     tools/set-release-links.py records for that source: for
     /claude/download and /download the generated skill zip address or a
     committed skill-family file under /downloads/ (in the release state,
     exactly the recorded version's zip), for /download/checksum the
     generated .sha256 address alone, and for each latest alias a
     committed file of its own family (in the release state, exactly the
     recorded version's pair member), so a release source cannot be
     re-aimed at the plugin when it serves the skill, at an older hosted
     pair while a release is current, or at any other committed file. Any
     other source, a repeated source, any other status and any other
     destination are refused, so a line like '/verify/ /about/ 301' or
     '/get-guide /downloads/missing.md 302' cannot take a page or a
     download out of circulation; tools/set-release-links.py writes exactly
     these rules, so a legitimate flip keeps passing.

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
    map's own comment states. A separator that survives the character
    allowlist is a shown character, a blank, or a combining mark behind a
    letter base, whose ink lands on the neighbouring glyph, so a reader
    sees a split value's gap or a marked letter beside it; the grouped
    readings still read the assembly across every
    such separator: hex runs chain under rule 1, a .zip suffix assembled
    across separators is refused outright under rule 3, and a version
    assembled from runs that are not themselves version-shaped tokens is
    refused under rule 4, and a suffix token ending in .zip whose stem
    holds a letter or digit is read and refused by rule 3 on its own.
    What stays open, each a named residual
    with the review obligation it leaves: a name whose stem is separated
    from an intact .zip suffix by a group separator (evilname .zip), which
    reads as a bare suffix token naming no file, because the committed
    prose of site/README.md writes that very shape (the template spelling
    cleanlanguage-<version>.zip and the .zip.sha256 sidecar wording), so
    reading an intact suffix backwards across separators would refuse the
    committed site; a version-shaped assembly glued around a run that is
    itself a version-shaped token (1.0.19 .2), which reads as that token,
    already held by rule 4, beside separate numbers, because the committed
    style-guide sentence writes the allowed example version directly
    before a date number (version 1.0.12, 14 October); a two-field
    version-shaped string (Version 9.9, which rule 4's X.Y.Z reading does
    not read as a version); and prose that names a host with no scheme
    (evil.example/path, www.mirror.example), which no reading here reads
    as an address. Each of these is prose deception whose gap or shape a
    reader can see, which no static scan decides, so reviewing prose
    edits to the hand-authored page sources for implied addresses,
    versions and grouped values stays a human review obligation that no
    rule here discharges; its impact is bounded because every real link
    stays allow-listed (a reader following links can only reach the
    genuine artefacts).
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
    as text. The display: contents model of reading (d) names .doc section
    and article; baseline.css also gives .hero-text display: contents below
    600px, where the hero's pinned structure (the source grammar and
    SOURCE_CLASSES placement pins of tools/build-site.py) keeps
    hand-authored text out of that element, so no decoy can ride it, and
    readings (a), (b) and (c) scan its text regardless.
  * Non-text channels: a value drawn in an image, in SVG path data or by
    the pinned stylesheets' CSS is invisible to every text reading here (a
    style attribute and a srcdoc attribute are refused outright above, so
    inline CSS hiding and nested documents cannot ride the scanned pages).
    Inside an svg or math element the rule is the 2-layer reading stated
    above. Layer 1, the token grammar, reads the foreign element stack:
    non-whitespace text, a self-closing svg or math start tag, any start
    tag whose name is outside FOREIGN_ALLOWED_ELEMENTS (path and circle,
    the element names the deployed pages write there, upper case
    included), any end tag that does not name the element on top of the
    stack, and any comment, processing instruction, declaration or
    marked section there are refused outright, naming what was met; a
    CDATA section is refused anywhere on a page. Layer 2 reads the
    browser tree the vendored HTML5 parser builds, in which every svg
    and math element may hold only FOREIGN_ALLOWED_ELEMENTS descendants
    and no non-whitespace text. For the payload classes both layers can
    read (foreign text, a mismatched end tag, a disallowed element
    standing in the tree), either layer alone refuses the payload when
    the other is weakened; the spellings only the token stream shows (a
    self-closing foreign start tag, a breakout start tag the browser
    tree never holds inside the foreign element) are layer 1's own
    refusals. The committed pages'
    icons write only the allowlisted names. A foreign element's
    human-readable aria-label and title attributes are inside the
    grouped-run reading (FOREIGN_READABLE_ATTRS); its other attribute
    values, SVG path data among them, stay outside every reading here.
    The scanned pages carry
    only pinned tags and attributes, and the static file set is
    enumerated, but a reviewed binary swap stays possible.
  * An attribute outside the link attributes and srcset that some consumer
    reads as an address (a data-* attribute, say) is scanned only as text:
    a scheme-relative or bare-path address there is not held.
  * Site-relative links are resolved for existence only under /downloads/;
    every other site-relative path is held by tools/build-site.py --check
    and tools/check-links.py, not here. Own-origin absolute addresses are
    resolved for existence here in full (rule 5), because those tools skip
    them.
  * Pure prose deception that names no protected shape and no address is not
    decidable by a static scan.
  * A wholly forged release record (site-src/release.json and SKILL.md edited
    together, the site regenerated) passes every static gate by construction;
    tools/check-release-checksum-live.py, unchanged, compares the committed
    verify page with the published release and stays the trust root for it.
  * Weakening of this gate itself is held by the behavioural cases and the
    byte pin of tools/test-site-surfaces.py.

Usage: python3 -I tools/check-site-surfaces.py [--root PATH]

The readings rest on how html.parser tokenizes markup on Python 3.14 (the
loaded tools/check-install-page.py states the same bound), so main() refuses
every other (major, minor) version with exit 3 before it reads a file
(SUPPORTED_PYTHONS), and every workflow that runs this gate or its suite
runs python3 -I tools/check-python-version.py first, which
tools/test-pages-build.py holds (GATE_RUNNERS).

Exit codes:
  0  every deployed text surface holds only recorded values
  1  a surface holds a character the allowlist refuses, or a run, sentence
     copy, name, version or address outside the allow rules, or an
     allow-file entry is unused
  3  an input cannot be read (a missing or malformed record, allow file, pin
     or page, a file that is not UTF-8, a tool this gate loads, or the
     vendored HTML5 parser, whose pin or parser child failing closes the
     gate), or the running Python is outside SUPPORTED_PYTHONS
"""

from __future__ import annotations

import bisect
import hashlib
import html
import importlib.util
import json
import re
import sys
import unicodedata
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


try:
    INSTALL_GATE = load_tool("check-install-page.py")
    GENERATOR = load_tool("build-site.py")
except Unreadable as error:
    # The loads run before main(), so the documented exit 3 is made here.
    print(f"could not read an input: {error}", file=sys.stderr)
    sys.exit(3)

reader_text = INSTALL_GATE.reader_text
FLOW_BREAKS = INSTALL_GATE.FLOW_BREAKS
PHRASE = GENERATOR.CHECKSUM_PUBLISHED_PHRASE
TOKEN = GENERATOR.TOKEN
SITE_ORIGIN = "https://cleanlanguage.ai"
SITE_HOST = "cleanlanguage.ai"
PLACEHOLDER_CHECKSUM = "0" * 64

# Every Default_Ignorable_Code_Point, as (first, last) code point ranges
# copied from DerivedCoreProperties.txt of the Unicode Character Database,
# version 16.0.0 (unicodedata.unidata_version on Python 3.14): 4175 code
# points that Unicode says to render as invisible where they are not
# supported, the Khitan small script filler (U+16FE4) included. Python's
# unicodedata does not expose this property, so the ranges are recorded
# here from that file, and the character allowlist refuses every one of
# them outright on a deployed surface (forbidden_text_problems).
DEFAULT_IGNORABLE_RANGES = (
    (0x00AD, 0x00AD), (0x034F, 0x034F), (0x061C, 0x061C), (0x115F, 0x1160), (0x17B4, 0x17B5), (0x180B, 0x180F),
    (0x200B, 0x200F), (0x202A, 0x202E), (0x2060, 0x206F), (0x3164, 0x3164), (0xFE00, 0xFE0F), (0xFEFF, 0xFEFF),
    (0xFFA0, 0xFFA0), (0xFFF0, 0xFFF8), (0x16FE4, 0x16FE4), (0x1BCA0, 0x1BCA3), (0x1D173, 0x1D17A),
    (0xE0000, 0xE0FFF),
)
DEFAULT_IGNORABLE = frozenset(chr(code) for first, last in DEFAULT_IGNORABLE_RANGES
                              for code in range(first, last + 1))

# The character classes below are derived together by one full scan over
# every code point at import, from unicodedata, never hand-listed: the scan
# writes each code point's general category into _CATEGORY_PAIRS (2 bytes
# per code point), out of which the classes are read as (first, last) code
# point ranges:
#   * BLANK_OR_CONTROL, the blank-or-control characters (every space of
#     general category Zs, Zl or Zp and every Cc control; every character
#     str.isspace() reads as whitespace is of one of these categories,
#     which tools/test-site-surfaces.py checks against the full scan),
#     which bounds allow rule 3's zip-name token (ZIP_NAME);
#   * FORBIDDEN_RANGES: every category whose name starts with C (Cc, Cf,
#     Cn, Co and Cs are all of them) plus Zl and Zp, with tab, line feed
#     and carriage return (the 3 allowed Cc controls) carved out and the
#     recorded DEFAULT_IGNORABLE_RANGES merged in; the character allowlist
#     refuses every one outright;
#   * COMBINING_RANGES: the combining marks (Mn and Me, never the spacing
#     Mc); one that FORBIDDEN_RANGES also holds (a default-ignorable mark)
#     is refused by that reading first. A mark outside FORBIDDEN_RANGES is
#     refused unless its base, the nearest preceding character that is not
#     itself a combining mark, is a letter.
# The ranges are kept as ranges, not as sets of characters, so membership
# is a bisect lookup and the scan's product stays small.
_CATEGORY_PAIRS = "".join(map(unicodedata.category, map(chr, range(sys.maxunicode + 1)))).encode("ascii")
_FIRST_LETTERS = _CATEGORY_PAIRS[0::2]


def _append_code(ranges: list[list[int]], code: int) -> None:
    if ranges and ranges[-1][1] == code - 1:
        ranges[-1][1] = code
    else:
        ranges.append([code, code])


def _regex_ranges(pattern: bytes, text: bytes, scale: int) -> list[tuple[int, int]]:
    """The (first, last) code point ranges the pattern's matches cover in a
    scan text holding ``scale`` bytes per code point."""
    return [(match.start() // scale, (match.end() - 1) // scale)
            for match in re.finditer(pattern, text)]


def _without_codes(ranges, codes) -> list[tuple[int, int]]:
    """The ranges with the given code points carved out."""
    kept: list[tuple[int, int]] = []
    for first, last in ranges:
        start = first
        for code in sorted(codes):
            if start <= code <= last:
                if start <= code - 1:
                    kept.append((start, code - 1))
                start = code + 1
        if start <= last:
            kept.append((start, last))
    return kept


def _merged_ranges(*range_groups) -> tuple[tuple[int, int], ...]:
    """The given (first, last) range groups folded into one sorted tuple of
    non-overlapping ranges."""
    merged: list[list[int]] = []
    for first, last in sorted(tuple(pair) for group in range_groups for pair in group):
        if merged and first <= merged[-1][1] + 1:
            if last > merged[-1][1]:
                merged[-1][1] = last
        else:
            merged.append([first, last])
    return tuple((first, last) for first, last in merged)


_blank_ranges = _regex_ranges(rb"(?:Cc|Z[slp])+", _CATEGORY_PAIRS, 2)
BLANK_OR_CONTROL = frozenset(chr(code) for first, last in _blank_ranges
                             for code in range(first, last + 1))
_zl_zp = [(code, code) for first, last in _blank_ranges for code in range(first, last + 1)
          if _CATEGORY_PAIRS[2 * code:2 * code + 2] in (b"Zl", b"Zp")]
FORBIDDEN_RANGES = _merged_ranges(
    _without_codes(_regex_ranges(rb"C+", _FIRST_LETTERS, 1), (0x09, 0x0A, 0x0D)),
    _zl_zp, DEFAULT_IGNORABLE_RANGES)
FORBIDDEN_STARTS = tuple(first for first, last in FORBIDDEN_RANGES)
_combining_codes: list[list[int]] = []
for _first, _last in _regex_ranges(rb"M+", _FIRST_LETTERS, 1):
    for _code in range(_first, _last + 1):
        if _CATEGORY_PAIRS[2 * _code + 1] in b"ne":
            _append_code(_combining_codes, _code)
COMBINING_RANGES = _merged_ranges(_combining_codes)
COMBINING_STARTS = tuple(first for first, last in COMBINING_RANGES)
del _CATEGORY_PAIRS, _FIRST_LETTERS, _blank_ranges, _zl_zp, _combining_codes


def in_character_ranges(code: int, starts: tuple[int, ...], ranges: tuple[tuple[int, int], ...]) -> bool:
    """Whether the code point falls in one of the derived (first, last) ranges."""
    index = bisect.bisect_right(starts, code) - 1
    return index >= 0 and code <= ranges[index][1]


# The ASCII characters the allowlist refuses: the C0 controls other than
# tab, line feed and carriage return, and DEL. Every other refused class
# (Default_Ignorable, Cf, Co, Cn, Cs, Zl, Zp and the combining marks) lies
# outside ASCII, so ASCII text without one of these characters holds
# nothing for forbidden_text_problems to report and skips its walk.
ASCII_FORBIDDEN = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def forbidden_text_problems(rel: str, text: str, where: str) -> list[str]:
    """The character allowlist: every character of a deployed text surface
    that is a Default_Ignorable_Code_Point, of general category Cf, Co, Cn,
    Cs, Zl or Zp, a Cc control other than tab, line feed and carriage
    return, or a combining mark (Mn, Me) whose base is not a letter, is
    refused outright, naming the file and the code point. A renderer may
    show nothing or an undefined glyph for such a character, so no reading
    here can decide what a reader sees around one; no deployed surface
    carries any, so refusing the character closes the channel without
    modelling it, failing closed. Each refused code point of the text is
    named once per call."""
    if text.isascii() and ASCII_FORBIDDEN.search(text) is None:
        return []
    problems: list[str] = []
    combining_found = False
    for character in sorted(set(text)):
        code = ord(character)
        if in_character_ranges(code, FORBIDDEN_STARTS, FORBIDDEN_RANGES):
            if character in DEFAULT_IGNORABLE:
                label = "a Unicode default-ignorable code point, which a renderer may show as nothing"
            else:
                label = (f"a character of Unicode general category {unicodedata.category(character)}, "
                         "for which a renderer shows no reliable glyph")
            problems.append(f"{rel}: {where} holds the character U+{code:04X} "
                            f"({unicodedata.name(character, 'an unnamed code point')}), {label}; no "
                            "deployed text surface carries one, so it is refused outright")
        elif in_character_ranges(code, COMBINING_STARTS, COMBINING_RANGES):
            combining_found = True
    if combining_found:
        reported: set[str] = set()
        for index, character in enumerate(text):
            if not in_character_ranges(ord(character), COMBINING_STARTS, COMBINING_RANGES):
                continue
            base = index - 1
            while base >= 0 and in_character_ranges(ord(text[base]), COMBINING_STARTS, COMBINING_RANGES):
                base -= 1
            if base >= 0 and unicodedata.category(text[base]).startswith("L"):
                continue
            if character in reported:
                continue
            reported.add(character)
            problems.append(f"{rel}: {where} holds the combining mark U+{ord(character):04X} "
                            f"({unicodedata.name(character, 'an unnamed code point')}) with no base "
                            "letter; a mark whose base is not a letter can draw over a neighbouring "
                            "glyph, and no deployed text surface carries one, so it is refused outright")
    return problems

# The numeric character references read on the raw markup of each page
# before parsing (dropped_reference_problems). CPython's html parser and
# html.unescape, which every decoded reading here rests on, do not decode
# every numeric reference to its code point, with or without the closing
# semicolon: a reference to a C0 control other than tab, line feed, form
# feed and carriage return, to DEL or to a noncharacter is dropped (the
# reference vanishes from the decoded text, while a browser keeps the
# character in the DOM), and a reference to zero, to a surrogate or to a
# code point above 0x10FFFF becomes U+FFFD. A reference to any other C1
# control or to a form feed does decode as a browser does, but only to a
# windows-1252 rewrite or to a control the character allowlist refuses.
# No deployed page writes a numeric reference to any of these code
# points, so each such spelling is refused outright on the raw markup,
# naming the file and the reference, before any decoding can drop it.
NUMERIC_REFERENCE = re.compile(r"&#(?:[0-9]+|[xX][0-9a-fA-F]+);?")


def reference_refusal(code: int) -> str | None:
    """Why a numeric character reference to this code point is refused, or
    None when the parser decodes the reference to the code point itself and
    the character allowlist can judge the decoded character."""
    if code == 0 or code > 0x10FFFF or 0xD800 <= code <= 0xDFFF:
        return "the parser decodes it to U+FFFD, not to the referenced code point"
    if code == 0x0C:
        return "it decodes to a form feed, a Cc control the character allowlist refuses"
    if (code < 0x20 and code not in (0x09, 0x0A, 0x0D)) or code == 0x7F:
        return ("html.unescape drops the reference to this control character while a browser "
                "keeps the character in the DOM")
    if 0x80 <= code <= 0x9F:
        return ("the parser decodes this C1 reference to a windows-1252 character or to the "
                "control itself, neither of which a deployed page writes")
    if 0xFDD0 <= code <= 0xFDEF or (code & 0xFFFF) in (0xFFFE, 0xFFFF):
        return ("html.unescape drops the reference to this noncharacter while a browser keeps "
                "the character in the DOM")
    return None


def dropped_reference_problems(rel: str, raw: str) -> list[str]:
    """The numeric character references the decoded readings cannot be
    trusted with (NUMERIC_REFERENCE, reference_refusal), read on the raw
    markup before parsing and refused outright, naming the file and the
    reference, so an entity spelling of a refused character cannot vanish
    from the decoded surfaces. Each refused spelling is named once."""
    problems: list[str] = []
    for reference in dict.fromkeys(NUMERIC_REFERENCE.findall(raw)):
        body = reference[2:].rstrip(";")
        is_hex = body[0] in "xX"
        digits = (body[1:] if is_hex else body).lstrip("0")
        if not digits:
            code = 0
        elif len(digits) > 7:
            # 8 or more significant digits name a code point above 0x10FFFF
            # in either base; the exact value does not matter to the rule.
            code = 0x110000
        else:
            code = int(digits, 16 if is_hex else 10)
        why = reference_refusal(code)
        if why is not None:
            problems.append(f"{rel}: the raw markup holds the numeric character reference {reference}; "
                            f"{why}, so no decoded reading here can be trusted to see what a browser "
                            "shows for it; no deployed page writes such a reference, so it is refused "
                            "outright before parsing")
    return problems


# The contiguous literal forms (reading (c)) and the normalized forms the
# other readings are scanned with. reader_text folds the case, so the
# normalized patterns are lower case; the raw pattern reads both cases, so an
# upper-case literal in a comment or any other channel is recognized too.
RAW_HEX = re.compile(r"[0-9a-fA-F]{64,}")
NORM_HEX = re.compile(r"[0-9a-f]{64,}")
# Allow rule 3's name reading: the maximal run ending in .zip that holds none
# of the separator characters, so a wrapped spelling is read whole. The
# separator class is every blank-or-control character of BLANK_OR_CONTROL
# plus the shown punctuation of allow rule 3's list.
ZIP_NAME = re.compile("[^" + re.escape("".join(sorted(BLANK_OR_CONTROL)))
                      + r'''"'`<>\[\]/\\,=;:?#&|]*\.zip''')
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
# The (major, minor) Python versions the gate's readings are tested on;
# main() refuses every other version with exit 3 before it reads a file,
# because html.parser's raw-text and comment tokenization changes between
# versions (tools/check-install-page.py states the same bound).
SUPPORTED_PYTHONS = ((3, 14),)
# The elements that bound an HTML5 scope. A browser ignores an end tag whose
# matching open element lies beyond one of these (a </div> inside an open td
# closes nothing there), while a plain pop would honour it and desynchronize
# every reading from the live tree, so such an end tag is refused outright.
SCOPE_BOUNDARIES = frozenset({"applet", "caption", "marquee", "object", "table", "td", "template", "th"})
# The elements whose content HTML5 reads as raw text or RCDATA. A
# self-closing spelling of one (<title/>) is a plain start tag to HTML5,
# which then reads text where this tokenizer would read markup, so it is
# refused outright; and inside a noscript element these elements, any tag
# attribute and any non-tag markup are refused outright, because a
# JavaScript-enabled browser reads noscript content as raw text up to the
# first </noscript spelling, which any of those channels could carry early.
RAWTEXT_ELEMENTS = frozenset({"iframe", "noembed", "noframes", "noscript", "plaintext",
                              "script", "style", "textarea", "title", "xmp"})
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
# Allow rules 1 and 2's token-placement pin: the only page outputs whose
# site-src sources may carry a hex-emitting token ({{release.sum_block}} and
# HEX_TOKENS) or a sentence-emitting token ({{release.sum_block}} and
# {{release.sum_phrase}}); a token on any other source is an unreadable
# input, so the emission accounting cannot be re-aimed from a hand-authored
# source edit.
HEX_EMITTING_PAGES = frozenset({"install/index.html", "verify/index.html"})
SENTENCE_EMITTING_PAGES = HEX_EMITTING_PAGES | frozenset({"disclosure/index.html"})
# The grouped readings of allow rules 1, 3 and 4: value runs whose gaps hold
# only group separator characters chain into one value a reader reads whole,
# so a value grouped as 'deadbeef deadbeef ...' or 'deadbeef.deadbeef....'
# is read as its chain's assembly. A group separator is every character that
# is not a letter or a digit (str.isalnum()), the complement of the value
# alphabets rather than a drawn set, so no separator character can be
# missing: a blank, a control, a hyphen, a colon, a period and every other
# shown or unshown non-alphanumeric character separate alike.
def is_group_separator(character: str) -> bool:
    return not character.isalnum()


# A group separator is never a letter or a digit (is_group_separator is the
# complement of str.isalnum), so a gap holding an alphanumeric character
# never chains. In a str pattern [^\W_] is exactly the alphanumeric
# characters (\w is those plus the underscore, and the underscore is a
# separator), so this search is a pre-check at regex speed, and
# is_group_separator still decides every gap the pre-check admits.
ALNUM_CHARACTER = re.compile(r"[^\W_]")


# Allow rule 3's split-suffix reading: a .zip suffix whose four characters
# are interleaved with group separator characters. In a str pattern [\W_] is
# exactly the characters is_group_separator reads as separators, because \w
# matches the alphanumeric characters of str.isalnum() plus the underscore.
# A contiguous .zip is the zip-name token reading's to judge; an interleaved
# spelling is written on no deployed surface, so split_zip_problems refuses
# it outright, on the case-folded text as written and on the reader_text
# normalization together (split_zip_readings), and a split inside the
# suffix cannot hide a name, not even behind a combining mark that NFKC
# composes into a suffix letter (z plus U+0301 reads as a single accented
# letter after NFKC, so only the as-written reading sees that split).
SPLIT_ZIP = re.compile(r"\.[\W_]*z[\W_]*i[\W_]*p(?![0-9a-z])")
# A hex run of any length, for the chain reading (NORM_HEX reads only runs
# of checksum length).
NORM_HEX_RUN = re.compile(r"[0-9a-f]+")
# Allow rule 1's exact tolerance beside a digest: in a chain holding a
# contiguous run of 64 or more, the shorter runs may assemble to at most
# this many hex digits, the incidental characters neighbouring words and
# labels contribute (the a and 256 of a SHA-256 label), below even one
# 8-digit group, so no forged group can be glued through separators onto a
# recorded digest.
DIGEST_CHAIN_GLUE_LIMIT = 7
# The foreign-content containers whose rendering rules differ from HTML's;
# any non-whitespace text inside one is refused outright (the committed
# pages' svg icons hold only elements), a self-closing foreign start tag is
# refused outright (HTML5 honours the self-closing flag there, so the
# foreign boundary would diverge from what a browser shows), and their
# attribute values are outside the grouped-run reading except the
# human-readable names of FOREIGN_READABLE_ATTRS (SVG path data is a
# stated residual).
FOREIGN_ELEMENTS = frozenset({"svg", "math"})
# The human-readable foreign attributes assistive technology speaks (and an
# AI reader reads) as the element's text while nothing is visually shown, so
# they stay inside the grouped-run reading even in foreign content; every
# other foreign attribute value is a stated residual.
FOREIGN_READABLE_ATTRS = frozenset({"aria-label", "title"})
# The only element names the deployed pages write inside an svg or math
# element. Derived by scanning every built page under site/ with this
# gate's own foreign-depth reading: each of the 14 generated pages' svg
# icons holds exactly path and circle start tags, and no page carries a
# math element. While the foreign counter is raised, a start tag outside
# this set is refused outright, naming the tag: HTML5's foreign-content
# rules pop the foreign element at a breakout start tag (img, p, div and
# the rest of the spec's list) and parse foreignObject content as HTML,
# so such a tag desynchronizes this reading's foreign boundary from what
# a browser shows and would take later attribute values out of the
# grouped-run reading; refusing every name the pages do not write there
# closes the class without modelling it.
FOREIGN_ALLOWED_ELEMENTS = frozenset({"circle", "path"})
# Allow rule 7's family shapes: the hosted file each release-dependent
# redirect source may serve, so a skill source can never be re-aimed at a
# plugin file or at any other committed download.
SKILL_PAIR_NAME = re.compile(r"cleanlanguage-[0-9]+\.[0-9]+\.[0-9]+\.zip")
PLUGIN_PAIR_NAME = re.compile(r"cleanlanguage-plugin-[0-9]+\.[0-9]+\.[0-9]+\.zip")
# Allow rule 7: the fixed redirect lines tools/set-release-links.py writes
# (redirects_body: the legacy instruction-file names, the 3 page moves, the
# 5 install folds, /privacy, the icon aliases and the dropped-logo aliases),
# each of which must be present exactly once, and the 5 release-dependent
# sources whose destinations follow the recorded release.
REDIRECT_RELEASE_SOURCES = frozenset({
    "/claude/download", "/download", "/download/checksum",
    "/downloads/cleanlanguage-skill-latest.zip", "/downloads/cleanlanguage-plugin-latest.zip",
})
REDIRECT_FIXED_LINES = (
    "/downloads/cleanlanguage-instructions.txt /downloads/cleanlanguage-instructions-11k.md 301",
    "/downloads/clean-language-instructions.txt /downloads/cleanlanguage-instructions-11k.md 301",
    "/downloads/cleanlanguage-short.md /downloads/cleanlanguage-instructions-11k.md 301",
    "/downloads/cleanlanguage.md /downloads/cleanlanguage-instructions.md 302",
    "/downloads/cleanlanguage-29k.md /downloads/cleanlanguage-instructions-29k.md 302",
    "/downloads/cleanlanguage-11k.md /downloads/cleanlanguage-instructions-11k.md 302",
    "/downloads/cleanlanguage-8k.md /downloads/cleanlanguage-instructions-8k.md 302",
    "/standard/ /details/ 301",
    "/demo/ /use/ 301",
    "/instructions/ /for-ai/ 301",
    "/install/claude/ /install/ 301",
    "/install/chatgpt/ /install/ 301",
    "/install/gemini/ /install/ 301",
    "/install/copilot/ /install/ 301",
    "/install/other-ai/ /install/ 301",
    "/privacy https://posluns.ca/privacy/ 301",
    "/privacy/ https://posluns.ca/privacy/ 301",
    "/favicon.svg /assets/baseline/logos/cleanlanguage-favicon.svg 301",
    "/apple-touch-icon.png /assets/baseline/logos/cleanlanguage-touch.png 301",
    "/assets/baseline/logos/aiqt-card.svg /assets/baseline/logos/aiqt.svg 301",
    "/assets/baseline/logos/aiqt-favicon.svg /assets/baseline/logos/aiqt.svg 301",
    "/assets/baseline/logos/aiqt-mono.svg /assets/baseline/logos/aiqt.svg 301",
    "/assets/baseline/logos/aiqt-touch.png /assets/baseline/logos/aiqt.svg 301",
    "/assets/baseline/logos/auditthis-card.svg /assets/baseline/logos/auditthis.svg 301",
    "/assets/baseline/logos/auditthis-favicon.svg /assets/baseline/logos/auditthis.svg 301",
    "/assets/baseline/logos/auditthis-mono.svg /assets/baseline/logos/auditthis.svg 301",
    "/assets/baseline/logos/auditthis-touch.png /assets/baseline/logos/auditthis.svg 301",
    "/assets/baseline/logos/cleanlanguage-card.svg /assets/baseline/logos/cleanlanguage.svg 301",
    "/assets/baseline/logos/cleanlanguage-mono.svg /assets/baseline/logos/cleanlanguage.svg 301",
    "/assets/baseline/logos/grclibrary-card.svg /assets/baseline/logos/grclibrary.svg 301",
    "/assets/baseline/logos/grclibrary-favicon.svg /assets/baseline/logos/grclibrary.svg 301",
    "/assets/baseline/logos/grclibrary-mono.svg /assets/baseline/logos/grclibrary.svg 301",
    "/assets/baseline/logos/grclibrary-touch.png /assets/baseline/logos/grclibrary.svg 301",
    "/assets/baseline/logos/opfiles-card.svg /assets/baseline/logos/opfiles.svg 301",
    "/assets/baseline/logos/opfiles-favicon.svg /assets/baseline/logos/opfiles.svg 301",
    "/assets/baseline/logos/opfiles-mono.svg /assets/baseline/logos/opfiles.svg 301",
    "/assets/baseline/logos/opfiles-touch.png /assets/baseline/logos/opfiles.svg 301",
    "/assets/baseline/logos/secureconfig-card.svg /assets/baseline/logos/secureconfig.svg 301",
    "/assets/baseline/logos/secureconfig-favicon.svg /assets/baseline/logos/secureconfig.svg 301",
    "/assets/baseline/logos/secureconfig-mono.svg /assets/baseline/logos/secureconfig.svg 301",
    "/assets/baseline/logos/secureconfig-touch.png /assets/baseline/logos/secureconfig.svg 301",
)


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
    """The file's bytes decoded as UTF-8, with no newline translation: a
    carriage return stays visible to every rule here, so a \\r\\n-decorated
    checksum or redirect file cannot read as clean lines while the deployed
    bytes differ (sha256sum -c and the Pages edge read the bytes)."""
    try:
        return path.read_bytes().decode("utf-8")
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
    site/downloads/, by file name. A symbolic link or an entry that is not a
    regular file there is an input this gate refuses to read, never one it
    silently skips."""
    downloads = root / "site" / "downloads"
    digests: dict[str, str] = {}
    if not downloads.is_dir():
        return digests
    for entry in sorted(downloads.iterdir()):
        if entry.is_symlink() or not entry.is_file():
            raise Unreadable(f"site/downloads/{entry.name} is a symbolic link or not a regular file; "
                             "a committed artefact is a regular file, so an aliased entry fails closed")
        digests[entry.name] = hashlib.sha256(entry.read_bytes()).hexdigest()
    return digests


def static_download_names(root: Path) -> frozenset[str]:
    """The file names the reviewed static_files list of site-src/site.json
    records under downloads/ (allow rule 6's enumeration)."""
    shown = "site-src/site.json"
    try:
        config = json.loads(read_text_file(root / "site-src" / "site.json", shown))
    except ValueError as error:
        raise Unreadable(f"{shown} is not valid JSON: {error}") from None
    statics = config.get("static_files")
    if not isinstance(statics, list) or not all(isinstance(entry, str) for entry in statics):
        raise Unreadable(f"{shown} holds no static_files list of names")
    return frozenset(entry[len("downloads/"):] for entry in statics if entry.startswith("downloads/"))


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
            if name == "release.sum_block" or name in HEX_TOKENS:
                if page["output"] not in HEX_EMITTING_PAGES:
                    raise Unreadable(f"site-src/pages/{page['source']} uses {{{{{name}}}}}, but only the install "
                                     "and verify sources carry a hex-emitting token (HEX_EMITTING_PAGES); "
                                     "moving one is a reviewed change of this gate")
            if name in ("release.sum_block", "release.sum_phrase") and page["output"] not in SENTENCE_EMITTING_PAGES:
                raise Unreadable(f"site-src/pages/{page['source']} uses {{{{{name}}}}}, but only the install, "
                                 "verify and disclosure sources carry a sentence-emitting token "
                                 "(SENTENCE_EMITTING_PAGES); moving one is a reviewed change of this gate")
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


def visually_hides(tag: str, values: dict[str, str]) -> bool:
    """Whether a browser renders nothing for this element (reading (d)'s
    hiding model): the [hidden] and popover attributes, a closed dialog, the
    hiding classes and the HIDING_ELEMENTS of tools/check-install-page.py.
    aria-hidden and inert are deliberately not read as hiding here: a browser
    renders such text normally, so reading it as hidden would let standard
    aria-hidden chunks around a .vh decoy show a joined forged value that no
    reading scans joined."""
    classes = INSTALL_GATE.class_names(values)
    return (
        "hidden" in values
        or "popover" in values
        or any(name in classes for name in INSTALL_GATE.HIDING_CLASSES)
        or tag in INSTALL_GATE.HIDING_ELEMENTS
        or (tag == "dialog" and "open" not in values)
    )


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
        # Each a start tag met while an a element is open, refused outright:
        # HTML5 closes the open link at the nested start tag while this
        # reading keeps it open, which would move the shown label between
        # links; no deployed page nests links.
        self.nested_anchors: list[str] = []
        self.base_tags = 0
        self.raw_element: str | None = None
        # The end tags whose matching open element lies beyond an HTML5
        # scope boundary, each (end tag, boundary), refused outright: a
        # browser ignores such an end tag while a plain pop would honour
        # it (SCOPE_BOUNDARIES).
        self.scope_crossed_end_tags: list[tuple[str, str]] = []
        # The self-closing spellings of raw-text and RCDATA elements
        # (RAWTEXT_ELEMENTS), each refused outright: HTML5 ignores the
        # slash and reads the content as text until the end tag, while
        # this tokenizer would parse it as markup.
        self.selfclosing_rawtext: list[str] = []
        # The channels met inside an open noscript element that could
        # carry an early </noscript spelling, each (what, detail),
        # refused outright (RAWTEXT_ELEMENTS comment).
        self.noscript_depth = 0
        self.noscript_channels: list[tuple[str, str]] = []
        # The open elements: (tag, hiding, sighted-hiding, inside-doc).
        self.stack: list[tuple[str, bool, bool, bool]] = []
        # Layer 1's foreign element stack: the open foreign element names
        # (svg, math and the allowlisted children), lower case as the
        # tokenizer lowers every tag name, so the comparison is
        # case-insensitive. The non-whitespace text found while the stack is
        # raised is refused outright.
        self.foreign_stack: list[str] = []
        self.foreign_text: list[str] = []
        # The end tags met while the stack is raised that do not name the
        # element on top of it, each (end tag, open element), refused
        # outright: HTML5 ignores a mismatched foreign end tag (a stray
        # </math> inside an open svg leaves the svg open in a browser), so
        # lowering any boundary for one would desynchronize this reading.
        self.foreign_end_mismatches: list[tuple[str, str]] = []
        # The comments, processing instructions, declarations and marked
        # sections met while the stack is raised, each (what, excerpt),
        # refused outright: no deployed page writes one there.
        self.foreign_markup: list[tuple[str, str]] = []
        # The CDATA-shaped marked sections anywhere on the page, refused
        # outright: no built page ships one, and inside foreign content a
        # browser reads it as text while this tokenizer reads a declaration.
        self.cdata_sections: list[str] = []
        # The self-closing foreign start tags (<svg/>, <math/>), each refused
        # outright: HTML5 honours the self-closing flag on a foreign element
        # while this reading keeps every self-closing spelling open.
        self.selfclosing_foreign: list[str] = []
        # The start tags met while the foreign counter is raised whose
        # names the deployed pages do not write inside svg or math, each
        # refused outright (FOREIGN_ALLOWED_ELEMENTS).
        self.foreign_disallowed: list[str] = []
        self.grouped_channels: list[tuple[str, str]] = []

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
        # The first of a repeated attribute wins and an empty value is kept,
        # as a browser keeps them, so <span class="vh" class=""> hides here
        # exactly as it hides in a browser.
        values: dict[str, str] = {}
        for name, value in attrs:
            values.setdefault(name, value if value is not None else "")
        hiding = self.hiding() or INSTALL_GATE.is_hiding_element(tag, values)
        visual = self.sighted_hiding() or visually_hides(tag, values)
        sighted = visual or tag == "template"
        doc = self.in_doc() or "doc" in INSTALL_GATE.class_names(values)
        if tag in FLOW_BREAKS and not hiding:
            self.flow.append("\n")
        if not sighted and self.sighted_break(tag):
            self.visible.append("\n")
        if tag == "base":
            self.base_tags += 1
        if tag == "a":
            if self.open_anchors:
                self.nested_anchors.append(tag)
            self.open_anchors.append({"href": values.get("href", ""), "text": []})
        if self.noscript_depth:
            if attrs:
                self.noscript_channels.append(("a start tag with an attribute", tag))
            if tag in RAWTEXT_ELEMENTS:
                self.noscript_channels.append(("a raw-text or nested noscript element", tag))
        if tag == "noscript":
            self.noscript_depth += 1
        if tag not in INSTALL_GATE.VOID:
            self.stack.append((tag, hiding, sighted, doc))
        if tag in ("script", "style"):
            self.raw_element = tag
        if self.foreign_stack and tag not in FOREIGN_ALLOWED_ELEMENTS:
            self.foreign_disallowed.append(tag)
        if tag in FOREIGN_ELEMENTS or (self.foreign_stack and tag in FOREIGN_ALLOWED_ELEMENTS):
            # Pushed before the attributes are recorded, so the container's
            # own attributes (an svg viewBox, a path's data) are foreign too.
            # A disallowed tag is never pushed: it is already refused above,
            # and pushing it would only hide the open foreign element from
            # the end tag rule.
            self.foreign_stack.append(tag)
        for name, value in attrs:
            self.surfaces.append(("attribute", f"{tag}@{name}", value if value is not None else ""))
            if not self.foreign_stack or name in FOREIGN_READABLE_ATTRS:
                self.grouped_channels.append((f"{tag}@{name}", value if value is not None else ""))

    def handle_startendtag(self, tag: str, attrs) -> None:
        """A self-closing spelling of a start tag. On a non-void element
        HTML5 ignores the slash and the element stays open until its end
        tag, so this reads it as a plain start tag; the default would call
        handle_endtag too, popping the element at once and desynchronizing
        every reading from what a browser shows (a <span class="vh" />
        would stop hiding, and an <a ... /> would close with an empty
        label). A void element is unaffected: handle_starttag never keeps
        one open. Foreign content is the one place HTML5 honours the
        flag: a self-closing svg or math start tag is recorded and
        refused outright rather than modelled (a browser pops <svg/> at
        once while this reading keeps it open, which would take every
        later attribute out of the grouped-run reading; no deployed page
        writes one), while a self-closing allowlisted child inside
        foreign content (<path/>, <circle/>, the exact forms the built
        pages' icons use) closes at once, popping the name this spelling
        of handle_starttag pushed. A raw-text or RCDATA element is the
        other exception: HTML5 ignores the slash on <title/> too, but
        then reads text until the end tag where this tokenizer would
        read markup, so that spelling is recorded and refused outright
        (RAWTEXT_ELEMENTS); no deployed page writes one."""
        if tag in FOREIGN_ELEMENTS:
            self.selfclosing_foreign.append(tag)
        if tag in RAWTEXT_ELEMENTS:
            self.selfclosing_rawtext.append(tag)
        in_foreign = bool(self.foreign_stack)
        self.handle_starttag(tag, attrs)
        if (in_foreign and tag in FOREIGN_ALLOWED_ELEMENTS
                and self.foreign_stack and self.foreign_stack[-1] == tag):
            self.foreign_stack.pop()

    def handle_endtag(self, tag: str) -> None:
        if tag in FLOW_BREAKS and not self.hiding():
            self.flow.append("\n")
        if not self.sighted_hiding() and self.sighted_break(tag):
            self.visible.append("\n")
        if tag == "a" and self.open_anchors:
            anchor = self.open_anchors.pop()
            self.anchors.append((anchor["href"], "".join(anchor["text"])))
        if tag == "noscript" and self.noscript_depth:
            self.noscript_depth -= 1
        if any(open_tag == tag for open_tag, _, _, _ in self.stack):
            # The pop honours the end tag only inside its HTML5 scope: a
            # browser ignores an end tag whose matching element lies beyond
            # an open scope boundary (SCOPE_BOUNDARIES), so popping across
            # one would desynchronize every reading; such an end tag is
            # recorded and refused outright, and pops nothing.
            index = max(number for number, entry in enumerate(self.stack) if entry[0] == tag)
            crossed = [entry[0] for entry in self.stack[index + 1:] if entry[0] in SCOPE_BOUNDARIES]
            if crossed:
                self.scope_crossed_end_tags.append((tag, crossed[-1]))
            else:
                del self.stack[index:]
        # Layer 1's end tag rule: while the foreign element stack is raised,
        # an end tag must name the element on top of it (the tokenizer
        # lowers both sides, so the comparison is case-insensitive); any
        # other end tag is recorded and refused, and pops nothing, because
        # HTML5 ignores a mismatched foreign end tag while popping here
        # would lower the boundary a browser keeps raised.
        if self.foreign_stack:
            if tag == self.foreign_stack[-1]:
                self.foreign_stack.pop()
            else:
                self.foreign_end_mismatches.append((tag, self.foreign_stack[-1]))
        if tag == self.raw_element:
            self.raw_element = None

    def handle_data(self, data: str) -> None:
        if self.raw_element is not None:
            self.surfaces.append((self.raw_element, f"{self.raw_element} content", data))
            return
        if self.foreign_stack and data.strip():
            self.foreign_text.append(data)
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
        if self.foreign_stack:
            self.foreign_markup.append(("a comment", data))
        if self.noscript_depth:
            self.noscript_channels.append(("a comment", data.strip()[:40]))

    def handle_decl(self, decl: str) -> None:
        self.surfaces.append(("declaration", "a declaration", decl))
        if self.foreign_stack:
            self.foreign_markup.append(("a declaration", decl))
        if self.noscript_depth:
            self.noscript_channels.append(("a declaration", decl.strip()[:40]))

    def unknown_decl(self, data: str) -> None:
        self.surfaces.append(("declaration", "a declaration", data))
        if data[:6].casefold() == "cdata[":
            self.cdata_sections.append(data)
        elif self.foreign_stack:
            self.foreign_markup.append(("a marked section", data))
        if self.noscript_depth:
            self.noscript_channels.append(("a marked section", data.strip()[:40]))

    def handle_pi(self, data: str) -> None:
        self.surfaces.append(("declaration", "a processing instruction", data))
        if self.foreign_stack:
            self.foreign_markup.append(("a processing instruction", data))
        if self.noscript_depth:
            self.noscript_channels.append(("a processing instruction", data.strip()[:40]))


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
        self.static_downloads = static_download_names(root)
        self.expected = expected_emissions(root, self.pages, self.version, self.checksum, self.digests)
        self.skill_zip = f"cleanlanguage-{self.version}.zip"
        self.plugin_zip = f"cleanlanguage-plugin-{self.version}.zip"
        try:
            self.static_urls = GENERATOR.load_external_urls(root)
        except GENERATOR.Unreadable as error:
            raise Unreadable(str(error)) from None
        self.release_urls = generated_urls(self.version)
        # The exact generated addresses allow rule 7 pins the release
        # redirect destinations to, built from the record like release_urls.
        tokens = GENERATOR.release_tokens(self.version, f"v{self.version}", PLACEHOLDER_CHECKSUM)
        self.release_zip_url = tokens["release.zip_url"]
        self.release_sum_url = tokens["release.sum_url"]
        # Case-folded lookup for the reader_text readings, whose text is
        # already folded; a folded hit marks the exact entry as used.
        self.static_urls_folded = {entry.casefold(): entry for entry in sorted(self.static_urls)}
        self.release_urls_folded = frozenset(entry.casefold() for entry in self.release_urls)
        try:
            baseline_version, _ = GENERATOR.load_pin(root)
        except GENERATOR.Unreadable as error:
            raise Unreadable(str(error)) from None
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
            # The hosted-pair allowance: these files name every committed
            # artefact, so each version inside a committed name is theirs.
            for name in self.digests:
                allowed.update(version_tokens(name))
        if rel == "for-ai/index.html" or (rel.startswith("downloads/") and rel.endswith(".md")):
            allowed.add(EXAMPLE_VERSION)
        if rel == "README.md":
            allowed |= README_VERSIONS
        return frozenset(allowed)

    def site_path_problem(self, rel: str, path: str, where: str) -> str | None:
        """A site path under /downloads/ must name a committed file there;
        the bare /downloads/ folder names none and is refused too."""
        if path.startswith("/downloads/") or path == "/downloads":
            name_part = path[len("/downloads/"):] if path.startswith("/downloads/") else ""
            if name_part not in self.digests:
                return (f"{rel}: {where} links /downloads/{name_part}, which is not a committed "
                        "file under site/downloads/; a download link names an enumerated artefact")
        return None

    def own_path_problem(self, rel: str, path: str, where: str) -> str | None:
        """An own-origin absolute address, held to the same reading as a
        site-relative one: dot segments resolved, /downloads/ existence, and
        the resolved path must exist under the committed site/ (the named
        file, or a folder holding an index.html), because the link gates
        that hold site-relative paths skip absolute addresses. An empty
        segment is refused before any resolution: dropping it can read a
        different file than an edge serves, and no committed link has one."""
        if "//" in path:
            return (f"{rel}: {where} links the own-origin path {path!r} with an empty segment; an edge "
                    "may serve a doubled slash differently from the folded path, so it is refused")
        resolved = resolve_site_path(rel, path if path.startswith("/") else "/" + path)
        problem = self.site_path_problem(rel, resolved, where)
        if problem is not None:
            return problem
        if resolved == "/":
            return None
        target = self.root / "site" / resolved.lstrip("/")
        if target.is_symlink():
            return (f"{rel}: {where} links the own-origin path {resolved}, which is a symbolic link "
                    "under site/; a deployed entry is a regular file")
        if target.is_file() or (target.is_dir() and (target / "index.html").is_file()):
            return None
        return (f"{rel}: {where} links the own-origin path {resolved}, which does not exist under the "
                "committed site/; an own-origin address resolves to a committed file or page, because "
                "the link gates that hold site-relative paths skip absolute addresses")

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
            return self.own_path_problem(rel, parts.path, where)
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
    # The control check runs before any trimming: Python's strip() would
    # remove \x1c-\x1f and other controls, so a trimmed-first reading would
    # never see them while URL parsing folds them into a plain address.
    if any(ord(ch) < 0x20 or ch == "\x7f" for ch in value) or "\\" in value:
        problems.append(f"{rel}: {where} holds the address or path {value!r} with a control character or a "
                        "backslash, which URL parsing can fold into a plain address; it is refused")
        return problems
    value = value.strip()
    if not value:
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


def serves_artefact(facts: FileFacts, rel: str, href: str, folded: str) -> bool:
    """Allow rule 5's tie target reading: the href serves the named artefact
    only when it is a generated release-artefact address whose last path
    segment is that name, or when it resolves under the committed site to
    exactly /downloads/ followed by that name; a matching file name in any
    other folder or on any other host is not that artefact."""
    value = href.strip()
    low = value.lower()
    if low.startswith(("https://", "http://")):
        candidate = normalized_url(value)
        bare = candidate.partition("#")[0].partition("?")[0]
        if candidate in facts.release_urls or bare in facts.release_urls:
            return bare.rpartition("/")[2].casefold() == folded
        try:
            parts = urlsplit(candidate)
        except ValueError:
            return False
        if parts.scheme != "https" or parts.netloc != SITE_HOST or "//" in parts.path:
            return False
        path = parts.path
    elif low.startswith("//") or re.match(r"[a-zA-Z][a-zA-Z0-9+.\-]*:", value):
        return False
    else:
        path = value
    return resolve_site_path(rel, path).casefold() == "/downloads/" + folded


def label_problems(facts: FileFacts, rel: str, anchors: list[tuple[str, str]]) -> list[str]:
    """Allow rule 5's label tie: a link whose shown label names a recorded
    artefact must target that artefact (a generated release-artefact address
    ending in that name, or a link resolving to exactly /downloads/ followed
    by that name under the committed site; serves_artefact)."""
    problems: list[str] = []
    # No paired skill-alias allowance here: an alias name in a page label
    # already trips the zip-name rule (the aliases are allowed only in
    # site/_redirects and site/README.md), and an alias as a link target is
    # not a committed file, so a page anchor can never legitimately pair a
    # versioned name with an alias; the committed pages never do. The old
    # allowance was unreachable, which left it untestable; it is removed
    # rather than kept as dead code.
    names = set(facts.digests) | {facts.skill_zip, facts.plugin_zip} | set(ALIAS_NAMES)
    ordered = sorted(names, key=len, reverse=True)
    for href, label in anchors:
        text = reader_text(label)
        for name in ordered:
            folded = name.casefold()
            if folded not in text:
                continue
            text = text.replace(folded, " ")
            if serves_artefact(facts, rel, href, folded):
                continue
            problems.append(f"{rel}: a link labelled with the artefact name {name} targets {href!r}, "
                            "which does not serve that artefact; a label that names a recorded "
                            "artefact targets the generated release address or /downloads/ file "
                            "of that exact name")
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
    version rule; the pinned form on any tag but an asset-loading link or
    script, the same value in prose or a comment, and a form whose version
    differs from the pin, are kept and are refused by the rule."""
    pinned = re.compile(r'<(?:link|script)\b[^<>]*?(?:href|src)="/assets/baseline/[a-z0-9.\-]+\.(?:css|js)\?v='
                        + re.escape(facts.baseline_version) + '"')
    return pinned.sub(" ", text)


def separator_chains(pattern: re.Pattern, text: str) -> list[list[str]]:
    """The maximal chains of runs of ``pattern`` whose gaps hold only group
    separator characters (is_group_separator): the runs a reader sees joined
    as one grouped value."""
    chains: list[list[str]] = []
    current: list[str] = []
    last_end = 0
    for match in pattern.finditer(text):
        gap = text[last_end:match.start()]
        if current and ALNUM_CHARACTER.search(gap) is None and all(map(is_group_separator, gap)):
            current.append(match.group(0))
        else:
            if current:
                chains.append(current)
            current = [match.group(0)]
        last_end = match.end()
    if current:
        chains.append(current)
    return chains


def hex_chains(text: str) -> list[list[str]]:
    """Allow rule 1's chains: the maximal chains of hex runs whose gaps hold
    only group separator characters."""
    return separator_chains(NORM_HEX_RUN, text)


def grouped_version_problems(facts: FileFacts, rel: str, text: str, where: str) -> list[str]:
    """Allow rule 4's grouped reading: in each chain of digits-and-dots runs
    joined only by group separator characters, the consecutive runs that are
    not themselves version-shaped tokens (those are held one by one by the
    version rule, so such a run bounds the assembly) are read assembled, and
    an assembly that is version-shaped must be an allowed version, so a
    forged version split by any separator (Version 9.9. 9) is refused. The
    bound leaves the stated residual of the docstring: digits glued around a
    version-shaped token read as that token beside separate numbers, the
    shape the committed style-guide sentence writes."""
    problems: list[str] = []
    allowed = facts.allowed_versions(rel)
    for chain in separator_chains(DOTTED_RUN, text):
        group: list[str] = []
        for run in [*chain, None]:
            if run is not None and not VERSION_TOKEN.fullmatch(run.strip(".")):
                group.append(run)
                continue
            if len(group) >= 2:
                token = "".join(group).strip(".")
                if VERSION_TOKEN.fullmatch(token) and token not in allowed:
                    problems.append(f"{rel}: {where} holds the version-shaped string {token}, assembled "
                                    "from shorter runs across group separator characters; a version is "
                                    "written contiguously, as the recorded version or a stated "
                                    "allowance, or not at all")
            group = []
    return problems


def split_zip_readings(text: str) -> tuple[str, str]:
    """The 2 readings the split-suffix rule scans: the case-folded text as
    written, in which a combining mark still sits between the suffix
    letters NFKC would compose it into, and the reader_text normalization,
    in which a confusable or compatibility spelling reads in ASCII form."""
    return (text.casefold(), reader_text(text))


def split_zip_problems(rel: str, text: str, where: str) -> list[str]:
    """Allow rule 3's split-suffix reading: a .zip suffix whose characters
    are interleaved with group separator characters (SPLIT_ZIP) is written
    on no deployed surface, so it is refused outright, naming the spelling;
    the contiguous spelling is left to the zip-name token reading. The rule
    scans both readings of split_zip_readings, so neither NFKC composition
    nor a confusable spelling hides the split."""
    found_spellings: dict[str, None] = {}
    for reading in split_zip_readings(text):
        found_spellings.update(dict.fromkeys(SPLIT_ZIP.findall(reading)))
    problems: list[str] = []
    for found in found_spellings:
        if found != ".zip":
            problems.append(f"{rel}: {where} holds the .zip suffix {found!r} assembled across group "
                            "separator characters; a zip name and its suffix are written contiguously "
                            "or not at all, so a split suffix is refused outright")
    return problems


def grouped_hex_problems(rel: str, text: str, where: str) -> list[str]:
    """Allow rule 1's grouped-run reading, by chain accounting: in each chain
    of hex runs joined only by group separator characters
    (is_group_separator; line breaks included, since a value grouped across
    source lines still renders on one line), the runs that are not
    themselves contiguous runs of 64 or more (those are held one by one by
    the count rules) must assemble to fewer than 64 hex digits, whatever
    their value; in a chain that holds such a contiguous run they must
    assemble to at most DIGEST_CHAIN_GLUE_LIMIT (7) hex digits. That is the
    exact tolerance beside a recorded digest, the incidental hex characters
    neighbouring words and labels contribute (the a and 256 of a SHA-256
    label), below even one 8-digit group, so neither a grouped checksum nor
    any shorter forged group can be glued through separators onto a recorded
    emission."""
    problems: list[str] = []
    for chain in hex_chains(text):
        assembled = sum(len(run) for run in chain if len(run) < 64)
        if any(len(run) >= 64 for run in chain):
            if assembled > DIGEST_CHAIN_GLUE_LIMIT:
                problems.append(f"{rel}: {where} chains {assembled} hex digits assembled from shorter runs "
                                "across group separator characters onto a checksum-length run, but at most "
                                f"{DIGEST_CHAIN_GLUE_LIMIT} incidental hex digits (a neighbouring word's or "
                                "label's) are tolerated beside a recorded digest; a checksum-shaped value "
                                "is written contiguously where the generator emits it, or not at all")
        elif assembled >= 64:
            problems.append(f"{rel}: {where} holds a run of {assembled} hex digits assembled from shorter "
                            "runs across group separator characters; a checksum-shaped value is written "
                            "contiguously where the generator emits it, or not at all")
    return problems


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


# Layer 2's parser child, modelled on tools/build-site.py's PARSER_CHILD and
# started exactly the same way (vendor_folder and vendor_problems of that
# tool, its PARSER_PYTHON under -I -S, the vendor folder first on the module
# search path, an empty environment, the vendor folder as the working folder
# and bytecode writing off), so this reading loads the vendored html5lib as
# the generator's own robots guard loads it. The child reads one JSON object
# of page texts by repository-relative name from stdin, parses each page with
# scripting off and, when the page holds the noscript spelling anywhere in
# its markup, with scripting on as well (the vendored parser consults the
# scripting flag only to decide how a noscript start tag parses, and a
# noscript element cannot open without that spelling in the markup, which a
# tag name carries literally, so both trees are equal on a page without it),
# and writes its foreign findings as one
# JSON list of [page, container, kind, detail] entries: every element
# descendant of an svg or math element whose local name is outside
# FOREIGN_ALLOWED_ELEMENTS (a nested svg or math included), and every
# non-whitespace text inside one (the element's own text and every
# descendant's text and tail; a comment node is no DOM text and is layer 1's
# to refuse). The child exits with the generator's own codes when the
# vendored parser does not import, is not 1.1 or was imported from outside
# the vendor folder; the parent fails closed on any of that.
FOREIGN_TREE_CHILD = '''
import sys
sys.dont_write_bytecode = True
vendor = sys.argv[1]
sys.path[:] = [vendor] + [folder for folder in sys.path if folder]
import json, os
pages = json.loads(sys.stdin.buffer.read().decode("utf-8"))
try:
    import html5lib
    import html5lib.treebuilders.etree
except Exception:
    sys.exit(''' + str(GENERATOR.CHILD_NO_IMPORT) + ''')
for name in ("html5lib", "six", "webencodings"):
    module = sys.modules.get(name)
    origin = getattr(module, "__file__", None)
    if module is not None and (not isinstance(origin, str)
                               or os.path.commonpath([os.path.realpath(origin), os.path.realpath(vendor)])
                               != os.path.realpath(vendor)):
        sys.exit(''' + str(GENERATOR.CHILD_OUTSIDE) + ''')
if getattr(html5lib, "__version__", None) != "1.1":
    sys.exit(''' + str(GENERATOR.CHILD_VERSION) + ''')
ALLOWED = frozenset(''' + repr(sorted(FOREIGN_ALLOWED_ELEMENTS)) + ''')
FOREIGN_NAMES = frozenset(''' + repr(sorted(FOREIGN_ELEMENTS)) + ''')
found = set()


def local(tag):
    return tag.rpartition("}")[2].lower() if isinstance(tag, str) else None


def walk_foreign(element, page, container):
    if element.text and element.text.strip():
        found.add((page, container, "text", element.text.strip()[:40]))
    for child in element:
        name = local(child.tag)
        if name is not None:
            if name not in ALLOWED:
                found.add((page, container, "element", name))
            walk_foreign(child, page, container)
        if child.tail and child.tail.strip():
            found.add((page, container, "text", child.tail.strip()[:40]))


def walk(element, page):
    name = local(element.tag)
    if name in FOREIGN_NAMES:
        walk_foreign(element, page, name)
        return
    for child in element:
        if isinstance(child.tag, str):
            walk(child, page)


for page in sorted(pages):
    modes = (False, True) if "noscript" in pages[page].lower() else (False,)
    for scripting in modes:
        parser = html5lib.HTMLParser(tree=html5lib.getTreeBuilder("etree"), namespaceHTMLElements=True)
        walk(parser.parse(pages[page], scripting=scripting), page)
sys.stdout.write(json.dumps(sorted(list(entry) for entry in found)))
'''


def foreign_tree_problems(facts: FileFacts, texts: dict[str, str]) -> list[str]:
    """Layer 2, the browser-tree reading: every generated page parsed with
    the vendored HTML5 parser (FOREIGN_TREE_CHILD), in whose tree every svg
    and math element may hold only descendant elements named in
    FOREIGN_ALLOWED_ELEMENTS and no non-whitespace text; anything else is
    refused, naming the page and the element. Raises Unreadable (the gate
    fails closed and says so) when the vendored parser's pin does not hold
    or the child cannot run or answers out of shape."""
    if not texts:
        return []
    import subprocess
    vendor = GENERATOR.vendor_folder(facts.root)
    pinned = GENERATOR.vendor_problems(vendor)
    if pinned:
        raise Unreadable("the vendored HTML5 parser cannot be trusted, so the foreign-content tree reading "
                         "fails closed: " + "; ".join(pinned[:3]))
    if not GENERATOR.PARSER_PYTHON:
        raise Unreadable("no Python interpreter is known to start the HTML5 parser child, so the "
                         "foreign-content tree reading fails closed")
    try:
        result = subprocess.run([GENERATOR.PARSER_PYTHON, "-I", "-S", "-c", FOREIGN_TREE_CHILD, str(vendor)],
                                input=json.dumps(texts).encode("utf-8"), capture_output=True, env={},
                                cwd=str(vendor), timeout=GENERATOR.PARSER_TIMEOUT)
    except subprocess.TimeoutExpired:
        raise Unreadable(f"the HTML5 parser child did not finish within {GENERATOR.PARSER_TIMEOUT:g} "
                         "seconds, so the foreign-content tree reading fails closed") from None
    except OSError as error:
        raise Unreadable(f"the HTML5 parser child cannot start ({type(error).__name__}), so the "
                         "foreign-content tree reading fails closed") from None
    if result.returncode in GENERATOR.CHILD_REFUSALS:
        raise Unreadable(GENERATOR.CHILD_REFUSALS[result.returncode]
                         + ", so the foreign-content tree reading fails closed")
    if result.returncode != 0 or result.stderr:
        raise Unreadable(f"the HTML5 parser child failed (exit status {result.returncode}), so the "
                         "foreign-content tree reading fails closed")
    malformed = Unreadable("the HTML5 parser child wrote output that is not its foreign findings, so the "
                           "foreign-content tree reading fails closed")
    try:
        entries = json.loads(result.stdout.decode("utf-8"))
    except ValueError:
        raise malformed from None
    if type(entries) is not list:
        raise malformed
    problems: list[str] = []
    for entry in entries:
        if (type(entry) is not list or len(entry) != 4 or any(type(field) is not str for field in entry)
                or entry[0] not in texts or entry[1] not in FOREIGN_ELEMENTS
                or entry[2] not in ("element", "text")):
            raise malformed
        page, container, kind, detail = entry
        if kind == "element":
            problems.append(f"{page}: the vendored HTML5 parser reads the element {detail} as a descendant "
                            f"of a {container} element in the browser tree, which is not a name of "
                            "FOREIGN_ALLOWED_ELEMENTS; a deployed page's foreign content holds only those "
                            "elements, so it is refused outright")
        else:
            problems.append(f"{page}: the vendored HTML5 parser reads the non-whitespace text {detail!r} "
                            f"inside a {container} element in the browser tree; a deployed page's foreign "
                            "content holds no text, so it is refused outright")
    return problems


def page_problems(facts: FileFacts, rel: str, raw: str) -> list[str]:
    """The 4 readings of one generated page against the allow rules."""
    problems: list[str] = []
    expected_hex, expected_sentences, expected_blocks = facts.expected.get(rel, (Counter(), 0, 0))

    parser = SurfaceParser()
    parser.feed(raw)
    parser.close()
    parser.finish()

    # The character allowlist runs on the raw text here and on every decoded
    # surface below, so a forbidden character written literally anywhere in
    # the markup, or spelled as a character reference in any channel the
    # parser decodes, is refused outright before any value comparison; and
    # a numeric reference the parser would drop or rewrite instead of
    # decoding is refused on the raw markup itself, before parsing, so the
    # entity spelling of a refused character cannot vanish unseen.
    problems += forbidden_text_problems(rel, raw, "the raw markup")
    problems += dropped_reference_problems(rel, raw)

    if parser.base_tags:
        problems.append(f"{rel}: the page carries a base element, which rebases every relative address on "
                        "the page; no deployed page carries one")

    # An end tag a browser ignores because its element is outside the
    # current HTML5 scope is refused outright rather than popped: honouring
    # it would desynchronize every reading from the live tree (a </div>
    # inside an open td leaves a browser's hidden div open while this
    # reading would close it).
    for tag, boundary in parser.scope_crossed_end_tags:
        problems.append(f"{rel}: the end tag {tag} would close across an open {boundary} element; a browser "
                        "ignores an end tag whose element lies outside the current HTML5 scope, so honouring "
                        "it would desynchronize every reading from what a browser shows; no deployed page "
                        "writes one, so it is refused outright")

    # A self-closing spelling of a raw-text or RCDATA element is refused
    # outright: HTML5 ignores the slash and reads the element's content as
    # raw text or RCDATA until its end tag, while this tokenizer parses
    # that content as markup, so every reading would diverge.
    for tag in parser.selfclosing_rawtext:
        problems.append(f"{rel}: the page writes a self-closing {tag} start tag; HTML5 ignores the slash and "
                        "reads the element's content as raw text or RCDATA until its end tag, while this "
                        "reading parses that content as markup; no deployed page writes one, so it is "
                        "refused outright")

    # A channel inside a noscript element that could carry an early
    # </noscript spelling is refused outright: a JavaScript-enabled browser
    # reads noscript content as raw text up to the first </noscript, so a
    # value hidden in an attribute or comment there would close the element
    # early in the live tree while this reading keeps it open.
    for what, detail in parser.noscript_channels:
        problems.append(f"{rel}: a noscript element holds {what} ({detail!r}); a JavaScript-enabled browser "
                        "reads noscript content as raw text up to the first </noscript spelling, which such "
                        "a channel could carry early; the deployed pages write only plain tags and text "
                        "there, so it is refused outright")

    # A nested link is refused outright: HTML5 closes the open a element at
    # the nested start tag while this reading keeps it open, which would
    # move the shown label between links and untie the label rule.
    for tag in parser.nested_anchors:
        problems.append(f"{rel}: the page nests an {tag} element inside an open a element; HTML5 closes the "
                        "open link at the nested start tag while this reading keeps it open, so the shown "
                        "label would attach to a different link in a browser; no deployed page nests links, "
                        "so it is refused outright")

    # Foreign content (svg, math) renders by rules no reading here models, so
    # any non-whitespace text inside it is refused outright; the pages' own
    # svg icons hold only elements and whitespace.
    for text in parser.foreign_text:
        problems.append(f"{rel}: an svg or math element holds the text {text.strip()[:40]!r}; this gate "
                        "does not model foreign-content rendering, and no deployed page writes text "
                        "there, so it is refused outright")

    # HTML5 honours the self-closing flag on a foreign element (a browser
    # pops <svg/> at once) while this gate reads every self-closing spelling
    # as an open start tag, so the foreign-content boundary would diverge
    # from what a browser shows and later attributes would leave the
    # grouped-run reading; no deployed page writes one, so it is refused
    # outright rather than modelled.
    for tag in parser.selfclosing_foreign:
        problems.append(f"{rel}: the page writes a self-closing {tag} start tag, which a browser closes at "
                        "once while this gate reads it as an open start tag, desynchronizing the "
                        "foreign-content boundary; no deployed page writes one, so it is refused outright")

    # Inside svg or math, only the element names the deployed pages write
    # there (FOREIGN_ALLOWED_ELEMENTS) are accepted: HTML5 pops the
    # foreign element at a breakout start tag (img, p, div, ...) and
    # parses foreignObject content as HTML, desynchronizing this reading's
    # foreign boundary from what a browser shows, so any other start tag
    # met while the foreign element stack is raised is refused outright,
    # naming the tag.
    for tag in parser.foreign_disallowed:
        problems.append(f"{rel}: the page writes the start tag {tag} inside an svg or math element, which is "
                        "not an element name the deployed pages write there (FOREIGN_ALLOWED_ELEMENTS); a "
                        "start tag HTML5 can pop out of foreign content desynchronizes the foreign-content "
                        "boundary from what a browser shows, so it is refused outright")

    # Layer 1's end tag rule: an end tag inside foreign content must name
    # the element on top of the foreign element stack. HTML5 ignores a
    # mismatched foreign end tag (a stray </math> inside an open svg leaves
    # the svg open in a browser) while a reading that lowered any boundary
    # for it would scan text a browser keeps foreign, so it is refused
    # outright, naming both sides; no deployed page writes one.
    for tag, open_name in parser.foreign_end_mismatches:
        problems.append(f"{rel}: the page writes the end tag {tag} inside an svg or math element while the "
                        f"open foreign element is {open_name}; HTML5 ignores a mismatched foreign end tag, "
                        "so it cannot close anything here either, and no deployed page writes one, so it is "
                        "refused outright")

    # Comments, processing instructions, declarations and marked sections
    # inside foreign content are refused outright: foreign content renders
    # by rules no reading here models, and no deployed page writes any of
    # them there.
    for what, text in parser.foreign_markup:
        problems.append(f"{rel}: an svg or math element holds {what} ({text.strip()[:40]!r}); no deployed "
                        "page writes a comment, processing instruction, declaration or marked section "
                        "inside foreign content, so it is refused outright")

    # A CDATA section is refused anywhere on a page: no built page ships
    # one, and inside foreign content a browser reads <![CDATA[...]]> as
    # character data (a real text node) while this tokenizer reads a
    # declaration, so the channel is closed rather than modelled.
    for data in parser.cdata_sections:
        problems.append(f"{rel}: the page holds a CDATA section ({data.strip()[:40]!r}); no built page "
                        "ships one anywhere, and inside foreign content a browser reads it as text, so it "
                        "is refused outright")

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
    flow_text = "".join(parser.flow)
    flow = reader_text(flow_text)
    found, sentences = scan_normalized(facts, rel, flow, "the joined renderable reading", problems)
    problems += count_problems(rel, "the joined renderable reading", found, sentences,
                               expected_hex, expected_sentences, facts)
    scan_urls(facts, rel, flow, "the joined renderable reading", problems, folded=True)
    problems += grouped_hex_problems(rel, flow, "the joined renderable reading")
    problems += grouped_version_problems(facts, rel, flow, "the joined renderable reading")
    problems += split_zip_problems(rel, flow_text, "the joined renderable reading")

    # Reading (d): the sighted reading, hidden and template text omitted,
    # joined only where the rendered boxes join.
    visible_text = "".join(parser.visible)
    visible = reader_text(visible_text)
    found, sentences = scan_normalized(facts, rel, visible, "the sighted reading", problems)
    problems += count_problems(rel, "the sighted reading", found, sentences,
                               expected_hex, expected_sentences, facts)
    scan_urls(facts, rel, visible, "the sighted reading", problems, folded=True)
    problems += grouped_hex_problems(rel, visible, "the sighted reading")
    problems += grouped_version_problems(facts, rel, visible, "the sighted reading")
    problems += split_zip_problems(rel, visible_text, "the sighted reading")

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
        problems += forbidden_text_problems(rel, decoded, where)
        version_text = None
        if kind == "attribute":
            tag, _, name = where.partition("@")
            if tag == "meta" and name == "http-equiv" and decoded.strip().casefold() == "refresh":
                problems.append(f"{rel}: {where} declares a meta refresh, which redirects the reader; no "
                                "deployed page carries one")
            if tag == "meta" and name == "charset" and decoded.strip().casefold() != "utf-8":
                problems.append(f"{rel}: {where} declares the charset {decoded.strip()!r}; every deployed "
                                "page is UTF-8 and this gate reads it as UTF-8, so a page a browser would "
                                "decode under another charset is refused outright")
            if tag == "meta" and name == "http-equiv" and decoded.strip().casefold() == "content-type":
                problems.append(f"{rel}: {where} declares a content-type meta, which can carry a charset "
                                "other than the UTF-8 this gate reads; no deployed page carries one, so it "
                                "is refused outright")
            if name == "ping":
                problems.append(f"{rel}: {where} carries a ping attribute, a multi-address list that no "
                                "deployed page uses; it is refused outright")
            if name == "style":
                problems.append(f"{rel}: {where} carries a style attribute; inline CSS can hide, move or "
                                "reorder what a browser shows, which no text reading here models, and no "
                                "deployed page uses one, so it is refused outright")
            if name == "srcdoc":
                problems.append(f"{rel}: {where} carries a srcdoc attribute, a nested document this gate "
                                "does not parse as markup, so a value split by tags there would render "
                                "joined while reading split; no deployed page uses one, so it is refused "
                                "outright")
            if name in ("href", "src") and tag in ("link", "script"):
                # Only an asset-loading tag may carry the pinned ?v= form;
                # the same value on any other tag or in prose trips the
                # version rule below (the docstring's rule 4 allowance).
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
                    # HTML5 splits a srcset URL from its descriptors on
                    # ASCII whitespace alone, so only those characters are
                    # trimmed or split here; any other character (a
                    # no-break space, an information separator) stays in
                    # the candidate, which the link rules then refuse.
                    body = candidate.strip(" \t\n\f\r")
                    target = re.split(r"[ \t\n\f\r]", body, maxsplit=1)[0]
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

    # The grouped readings of allow rules 1, 3 and 4 over the attribute
    # values outside foreign content, plus the human-readable foreign
    # attributes of FOREIGN_READABLE_ATTRS: a browser can render an
    # attribute as shown text or as a document (title, alt, srcdoc), and
    # assistive technology speaks a foreign aria-label or title, so a
    # grouped checksum, version or split zip suffix there reads as one
    # value to a reader while no joined reading scans it. A text run's
    # grouped value is already read by readings (a) and (d), which hold
    # all rendered text.
    for where, text in parser.grouped_channels:
        norm = reader_text(text)
        problems += grouped_hex_problems(rel, norm, where)
        problems += grouped_version_problems(facts, rel, norm, where)
        problems += split_zip_problems(rel, text, where)
    return problems


def release_redirect_problems(facts: FileFacts, rel: str, number: int, source: str,
                              destination: str, status: str) -> list[str]:
    """Allow rule 7 for one release-dependent redirect line: the destination
    is exactly what tools/set-release-links.py records for that source. The
    skill sources (/claude/download, /download) serve the generated skill zip
    address or a committed skill-family file; /download/checksum serves the
    generated .sha256 address alone; each latest alias serves a committed
    file of its own family. In the release state a hosted destination is
    exactly the recorded version's pair member, so no source can be re-aimed
    at an older hosted pair while a release is current; in the placeholder
    state the hosted side is the previous release's, so any committed file
    of the right family passes there."""
    hosted_name = destination[len("/downloads/"):] if destination.startswith("/downloads/") else None
    plugin_side = source == "/downloads/cleanlanguage-plugin-latest.zip"
    release_state = facts.checksum != PLACEHOLDER_CHECKSUM
    allowed = False
    if source == "/download/checksum":
        allowed = destination == facts.release_sum_url
    elif hosted_name is not None:
        committed = hosted_name in facts.digests
        family = PLUGIN_PAIR_NAME if plugin_side else SKILL_PAIR_NAME
        recorded_name = facts.plugin_zip if plugin_side else facts.skill_zip
        allowed = (committed and family.fullmatch(hosted_name) is not None
                   and (not release_state or hosted_name == recorded_name))
    elif source in ("/claude/download", "/download"):
        allowed = destination == facts.release_zip_url
    if status == "302" and allowed:
        return []
    return [f"{rel}: line {number} sends {source} to {destination} with status {status}, which is not the "
            "destination tools/set-release-links.py records for that source (the generated address of the "
            "recorded artefact, or a committed hosted file of the source's own family and, in the release "
            "state, of the recorded version) with status 302; a release-dependent redirect follows the record"]


def redirects_problems(facts: FileFacts, rel: str, raw: str) -> list[str]:
    """Allow rule 7: every line of site/_redirects is a recorded rule, every
    fixed recorded line is present, and no source repeats, so no line can
    shadow a deployed page or a committed file and no recorded move or fold
    can silently vanish."""
    problems: list[str] = []
    seen_sources: set[str] = set()
    fixed_seen: set[str] = set()
    lines = raw.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    for number, line in enumerate(lines, start=1):
        if not line:
            continue
        fields = line.split(" ")
        if len(fields) != 3 or not all(fields):
            problems.append(f"{rel}: line {number} is not '<source> <destination> <status>' with single "
                            "spaces; the redirect file holds nothing else")
            continue
        source, destination, status = fields
        if source in seen_sources:
            problems.append(f"{rel}: line {number} repeats the source {source}; the first matching rule "
                            "wins, so a repeated source is a shadowing rule and is refused")
        seen_sources.add(source)
        if line in REDIRECT_FIXED_LINES:
            fixed_seen.add(line)
            continue
        if source in REDIRECT_RELEASE_SOURCES:
            problems += release_redirect_problems(facts, rel, number, source, destination, status)
            continue
        problems.append(f"{rel}: line {number} holds the source {source}, which is not a recorded redirect "
                        "rule; only the recorded moves, folds, aliases and release-dependent sources "
                        "redirect, so no rule can shadow a deployed page or a committed file")
    for line in REDIRECT_FIXED_LINES:
        if line not in fixed_seen:
            problems.append(f"{rel}: the recorded rule '{line}' is missing; every recorded move, fold and "
                            "alias stays served, so a dropped line is a reviewed change of this gate")
    return problems


def text_file_problems(facts: FileFacts, rel: str, raw: str) -> list[str]:
    """A non-page deployed text file is 1 surface: the character allowlist,
    no hex run and no sentence copy at all (the .sha256 files and SHA256SUMS
    have their own line rule), and the zip, version and address rules with
    the file's stated allowances."""
    problems: list[str] = forbidden_text_problems(rel, raw, "the file")
    if rel == "_redirects":
        problems += redirects_problems(facts, rel, raw)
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
    if not is_sums:
        # The checksum files legitimately hold contiguous digests per line;
        # every other text file gets the grouped-run reading of rule 1.
        problems += grouped_hex_problems(rel, reader_text(raw), "the file (reader_text)")
    # The grouped version and split-suffix readings of rules 3 and 4 run on
    # every text file, the checksum files included: those files hold only
    # contiguous names and digests, so the readings stay silent there.
    problems += grouped_version_problems(facts, rel, reader_text(raw), "the file (reader_text)")
    problems += split_zip_problems(rel, raw, "the file")
    return problems


def sums_file_problems(facts: FileFacts, rel: str, raw: str) -> list[str]:
    """Allow rule 6 for one checksum file: every line names a committed
    download and carries exactly its recomputed digest, a sidecar holds
    exactly 1 line naming the file beside it, SHA256SUMS names no file twice
    and, in the release state, names the recorded skill zip; an empty file is
    refused by those rules, failing closed."""
    problems: list[str] = []
    parsed_names: list[str] = []
    # The file is exactly '<sha256>  <name>' lines, each ended by a line
    # feed: no blank line, no padding, no \r and no separator character, so
    # the bytes feed sha256sum -c unaltered. raw.split("\n") alone defines a
    # line here; splitlines() would also split on \x1c-\x1e and U+2028,
    # letting a decorated file read as clean lines.
    if not raw.endswith("\n") or raw == "\n":
        problems.append(f"{rel}: is empty or does not end with a line feed; a checksum file holds 1 complete "
                        "'<sha256>  <file name>' line per artefact, failing closed when emptied")
    lines = raw.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    for number, line in enumerate(lines, start=1):
        match = SUMS_LINE.fullmatch(line)
        if match is None:
            problems.append(f"{rel}: line {number} is not exactly '<sha256>  <file name>'; the checksum files "
                            "hold nothing else: no blank line, no padding and no control character")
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
        if facts.checksum != PLACEHOLDER_CHECKSUM and facts.plugin_zip not in parsed_names:
            problems.append(f"{rel}: does not name {facts.plugin_zip}, the recorded plugin zip; in the release "
                            "state the checksum file names the complete pair")
    return problems


def artefact_problems(facts: FileFacts) -> list[str]:
    """Allow rule 6: the enumeration of site/downloads/, the sidecar and
    SHA256SUMS presence rules, the non-empty rule, and the release-state
    cross-check of the committed pair against the record."""
    problems = []
    allowed = facts.static_downloads | {"SHA256SUMS"}
    for name in sorted(facts.digests):
        if name not in allowed:
            problems.append(f"site/downloads/{name} is not an enumerated artefact: not a static_files entry "
                            "of site-src/site.json and not SHA256SUMS; a planted file under site/downloads/ "
                            "is refused whatever its shape, so it can never allow-list its own digest, name "
                            "or path (tools/set-release-links.py records every hosted pair file in "
                            "static_files, so a hosted prior pair is always enumerated)")
        if (facts.root / "site" / "downloads" / name).stat().st_size == 0:
            problems.append(f"site/downloads/{name} is empty; no committed download file is empty")
        if name.endswith(".zip") and f"{name}.sha256" not in facts.digests:
            problems.append(f"site/downloads/{name} has no committed {name}.sha256 sidecar beside it; every "
                            "hosted zip carries its sidecar")
    if "SHA256SUMS" not in facts.digests:
        problems.append("site/downloads/SHA256SUMS is missing; the checksum file is committed in every state, "
                        "so a removed file fails closed")
    if facts.checksum != PLACEHOLDER_CHECKSUM:
        recomputed = facts.digests.get(facts.skill_zip)
        if recomputed is None:
            problems.append(f"site/downloads/{facts.skill_zip} is missing, but site-src/release.json is in the "
                            "release state; the recorded skill zip is committed beside the record")
        elif recomputed != facts.checksum:
            problems.append(f"site/downloads/{facts.skill_zip} hashes to {recomputed}, but "
                            f"site-src/release.json records {facts.checksum}; the committed artefact and the "
                            "record cannot disagree")
        if facts.plugin_zip not in facts.digests:
            problems.append(f"site/downloads/{facts.plugin_zip} is missing, but site-src/release.json is in "
                            "the release state; the recorded release hosts its complete pair")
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
        if path.is_symlink():
            raise Unreadable(f"site/{path.relative_to(site).as_posix()} is a symbolic link; a deployed "
                             "entry is a regular file or a folder, so an aliased entry fails closed")
        if not path.is_file():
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
    if sys.version_info[:2] not in SUPPORTED_PYTHONS:
        supported = ", ".join(f"{major}.{minor}" for major, minor in SUPPORTED_PYTHONS)
        print(f"check-site-surfaces: runs only on Python {supported}, the version its readings are "
              f"tested on; this is Python {sys.version_info[0]}.{sys.version_info[1]}", file=sys.stderr)
        return 3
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
        page_texts: dict[str, str] = {}
        for rel in pages:
            raw = read_text_file(root / "site" / rel, f"site/{rel}")
            if rel in facts.expected:
                page_texts[rel] = raw
                problems += page_problems(facts, rel, raw)
            else:
                problems.append(f"site/{rel} is not a page site-src/site.json generates; every deployed page "
                                "is a generated page, so an extra page file is refused")
        problems += foreign_tree_problems(facts, page_texts)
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
