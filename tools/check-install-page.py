#!/usr/bin/env python3
"""Check the install page against its outline and the rules of what its content means, and the files around it.

``site/install/index.html`` is the one install page. ``tools/build-site.py``
generates it on the shared template (baseline) from
``site-src/pages/install.html`` and the release record,
``site-src/release.json``, in 1 of 2 states: the placeholder state, while that
record's checksum is the all-zero placeholder, and the published state, while
it is any other. The gate holds the page in 3 layers: the whole page, with what stands around
its content (checks 1, 2, 5, 6, 8 and 9); the content itself, ``div.doc``, line by line against
the outline, ``tools/install-page-outline.txt`` (check 4); and 10 rules of what that content
means, which hold whatever the outline says and read the whole page where they do not say
otherwise, and then ``div.doc`` alone (checks 3 and 4). It also holds ``site/_headers`` and ``site/_redirects`` (check 7)
and refuses a server entry point (check 10). The 5 old
``site/install/<family>/index.html`` pages are folded into the page, each path
301-redirecting to ``/install/`` (check 7).

This is a TRIPWIRE for the common regressions in the STATIC MARKUP. It is
deliberately NOT a CSS engine or a browser.

What it verifies
----------------

1. What stands around the page's content (``opening_problems``): the first
   3 elements of the page's first body are ``a.skip``, ``header.mast`` and
   ``main`` (``BODY_OPENING``, each read as a tag and a class it carries,
   whatever its other classes, the ``main`` with any or none); that ``main``
   holds 1 element, ``div.wrap``, and that holds 1 element, ``div.doc``
   (``MAIN_OPENING``); the elements that the parser holds open around that
   ``div.doc`` are those of ``DOC_ANCESTORS``, each with exactly its
   attributes and values (``html`` with ``lang="en"`` and the class
   ``site-cleanlanguage``, a ``body`` with no attribute, ``main`` with the
   id ``main-content`` and ``div`` with the class ``wrap``), so another
   class or attribute on 1 of them fails; and no text other than whitespace
   sits directly in that body, ``main`` or ``div.wrap``. Every element
   counts, shown or hidden. The page holds exactly 1 element with the class
   ``doc``, that ``div.doc``, which the outline, rules h and j and the 2nd
   run of the 10 rules read (``pinned_doc``). The page holds exactly 1
   ``h1``, as the parser
   reads it. Because a browser can move into the body, above its first
   element, what that pin does not read, the page holds, shown or hidden, no
   element outside every element but ``html``, no element directly in that
   ``html`` but a ``head`` or a body, no element at any depth in that
   ``head`` outside those a head may hold (``HEAD_TAGS``, check 6), and no
   text other than whitespace outside every element, directly in that
   ``html`` or ``head``, or in an element in that ``head`` other than
   ``title``, ``script`` or ``style`` (``outside_problems``). In
   ``header.mast`` and in that body after ``main`` this check reads only the class
   ``doc``, an ``h1`` and text directly in that body; check 4 holds what ``div.doc`` holds.
2. No element on the page carries the retired selector attributes
   ``data-picker``, ``data-family-link``, ``data-family-section``,
   ``data-picker-reset`` or ``data-picker-status``.
3. Ids. No id is duplicated on the page. Each id of the outline's record
   ``kept-ids`` is on an element outside every element of ``INERT_ELEMENTS``
   (see below); no element, anywhere, carries an id of its record
   ``retired-ids``; each link outside every element of ``INERT_ELEMENTS``
   whose address starts with ``#`` names, as written, an id that such an
   element carries; the id ``copilot`` is on the row whose first cell says
   "Microsoft 365 Copilot" (``COPILOT_ROW``; ``id_problems``, with a row as
   check 4 reads it); and the id ``instruction-file`` (``FILE_ID``) is on
   the first ``p`` directly in the first ``details`` of the page.
   ``load_outline`` splits each of the 2 records at each space
   and exits 3 on an empty id or an id twice in the 2. Check 4
   runs this check, as its rule i, a 2nd time on ``div.doc`` alone.
4. The page's content and what it means. The outline holds what ``div.doc``
   holds (``outline_problems``): ``outline_lines`` writes 1 line for that
   ``div`` and for each element and each text in it, in the order of the
   page, as its depth, the number of elements that the parser holds open
   around it, counted from that ``div``, and the node. An element is its tag
   and each
   attribute of its start tag, in that order, with its decoded value; a
   text is written whole, each run of ASCII whitespace outside a ``pre``
   read as 1 space, a text of only ASCII whitespace there giving no line,
   and a text in a ``pre`` giving 1 line for each of its lines. Comments
   give no line. Each release value is replaced by its token
   (``outline_values``): the address of the checksum file, the address and
   the name of the skill zip and the version, each formed from the version
   of ``site-src/release.json``, and the 2 sizes that the page states in
   brackets, of the skill zip and of the full instruction file under
   ``site/downloads/``. The page must give exactly the node lines of the
   outline for the state of the release record (``release_state``): those
   marked ``.``, for both states, and those marked ``p``, for the published
   state, or ``z``, for the placeholder state. The gate names the first
   line that differs and nothing after it. So a word, an element, an
   attribute, a class, an address or an id added, changed, moved or removed
   in ``div.doc`` fails until the outline changes with the page;
   ``tools/test-install-page.py`` fails unless the outline is what its
   ``--print-outline`` prints from a build in each state. ``load_outline``
   exits 3 on an outline that is not in its form.

   10 rules hold whatever the outline says, so an edit that changes the page
   and the outline together still fails them. Each reads the whole page,
   and a row is an assistant's row in the form that rule b gives it
   (``page_rows``), named by the text with which its first cell starts.
   Where check 1 pins that ``div.doc``, the 10 rules then run a
   2nd time on that ``div`` alone, with what it holds and nothing else of
   the page (``doc_view``), so what a rule asks to be on the page stands in
   ``div.doc``: a plugin line, a block, a hash command, a row that offers
   the instruction file, the row with the id ``copilot``, a kept id or the
   id that a link of ``div.doc`` names does not count where it stands only
   in ``header.mast`` or in the body after ``main``, shown or hidden. So a
   link in ``div.doc`` to an id outside it, such as ``#main-content``,
   fails. A problem of the 2nd run that the page has already is not given
   again, and any other starts, after the path of the page, with the words
   of ``DOC_ALONE``. Where that view holds no body, check 1 pins nothing in
   it, so there rules h and j leave what they read
   of that ``div.doc`` to the 1st run. For rule a no link has to stand on
   the page, so its 2nd run refuses no page that its 1st passes.

   a. ``link_problems``: each link whose address, its query and fragment
      set aside, ends in ``.zip`` in any letter case is exactly the address
      of the skill zip of the version of ``site-src/release.json``. Each
      address that starts with ``/downloads/`` is linked once, and is, as
      written, with no query or fragment, the path of a regular file under
      ``site/``, so a missing file, a folder and a link each fail.
   b. ``row_kind_problems``: the page holds exactly 1 ``table``, and each
      ``tr`` of the page has 1 of 3 forms (``page_rows``). The head row
      holds 3 ``th`` directly and no other element and is the only ``tr`` of
      the page directly in a ``thead``. A group row holds 1 element
      directly, a ``th`` with ``colspan="3"``. No ``th`` of those 2 forms
      holds an element. An assistant's row holds 3 ``td`` directly and no
      other element; its first cell holds its name as text, texts
      with no element between them read as 1 text, which is printable ASCII
      with no space at either end and no 2 spaces together (``ROW_NAME``),
      and holds nothing after it: no element, so no ``span`` with the class
      ``sub``, the small line on plans that 2 rows held until the owner
      took it off; the template keeps such lines. Any other ``tr`` fails,
      with those forms in short
      (``ROW_FORMS``), and so do 2 assistant's rows whose names are equal
      without regard to letter case. The second cell of each assistant's
      row holds exactly 1
      link, whose words are 1 of ``ROW_KINDS`` ("Skill zip", "Skill",
      "Instruction file" or "Plugin") and whose address is of the kind that
      those words give: an address that ends in ``.zip`` (rule a holds which
      zip), ``#instruction-file`` or ``#plugin``. While the outline's record
      ``flat-zip`` is ``none``, the rows that offer the instruction file are
      exactly those of ``FILE_ROWS``, in that order. In either state of that
      record, ``site/downloads/`` holds no zip but a skill zip, a plugin zip
      or a flat zip of a version (``HOSTED_ZIP``) and the zip that the record
      names; a folder that cannot be listed fails. A change that brings a
      flat zip to the page writes its name into that record; the rule does
      not then hold which rows offer the instruction file, and words outside
      ``ROW_KINDS`` still need a change of that constant.
   c. ``plugin_line_problems``: ``code#plugin-add`` and ``code#plugin-get``
      each stand once, in that order, and the text of each is exactly its
      line of ``PLUGIN_LINES``.
   d. ``copy_problems``: each ``button`` with ``data-copy`` names an id that
      no other such button names and that exactly 1 element of the page
      carries, 1 inside an element of ``INERT_ELEMENTS`` counted too, and
      that 1 outside every such element; it stands in a ``pre``; and the
      text that ``copy.js`` would copy from the element with that id
      (``copied_text``: every text that it holds but the text of such
      buttons, with whitespace taken from both ends) is not empty and is the
      text of that ``pre``, read the same way. The gate runs no script;
      ``copied_text`` restates the click handler of ``copy.js`` and is not
      bound to the bytes of that file.
   e. ``block_problems``: ``say-chat`` and ``say-code`` each stand on
      exactly 1 element. Read as ``copied_text`` reads them, ``say-chat``
      holds at most 1,500 characters (``BLOCK_LIMIT``), and ``say-code``
      differs from it on no line but line 3, which ends with
      ``PLUGIN_SENTENCE``. Each that stands once has the 1 shape of a
      card, compared whole (``CARD_SHAPE``): it stands directly in a
      ``pre`` whose direct elements are exactly ``code``, ``button``; the
      start tag of that ``button`` carries each attribute that
      ``BLOCK_BUTTONS`` gives the block once and no other, in any order:
      the class ``copy``, the type ``button``, ``data-copy`` with the id of
      the block, its own ``aria-label``, and ``hidden`` with no value; that
      ``pre`` stands directly in an ``li`` whose direct elements are
      exactly ``h3``, ``p``, ``pre``;
      and that ``h3`` holds no element and text (``own_text``) that is
      more than whitespace and characters of ``UNSEEN``. The page holds
      no ``h3`` but the 1 in the ``li`` of each block that stands so.
      Any other shape fails, a sound one too, on purpose: the page has
      this 1 shape, and a change of the shape changes this rule. So a 2nd
      ``pre`` in a card, a link in its ``h3``, its ``button`` with no
      attribute and the heading of the
      Plugin or the Skill box as an ``h3`` fail where the outline follows
      them. The rule holds no more of a card than this, read as
      ``html.parser`` gives it: not text directly in the ``li``, an emptied
      ``p``, the 2 headings exchanged, a list in the ``p`` or the 2 cards
      inside a ``button``.
   f. ``size_problems``: the download button, the 1 ``a`` with the id
      ``get``, says "Download the skill (S)" as ``own_text`` reads the text
      directly in it, each run of ASCII whitespace as 1 space. In the
      published state S is "zip, N KB" for the skill zip of the record's
      version under ``site/downloads/``, which must be a regular file whose
      SHA-256 is the record's checksum; in the placeholder state S is "zip",
      and no zip is read. Each file of ``SIZE_LIMITS``, read as UTF-8, holds
      no more characters than its limit (11,000 and 8,000), and the element
      directly around each link to it says "(at most L characters)"; the
      element directly around each link to the full instruction file says
      "(N KB)", each read the same way. N is the size in bytes, divided by
      1000 and rounded as ``round()`` rounds it. A file that is missing, is
      not a regular file, cannot be read or, for a file of ``SIZE_LIMITS``,
      is not UTF-8 fails.
   g. ``hash_fold_problems``: in the published state only, each link whose
      address, its query and fragment set aside, ends in ``.sha256`` in any
      letter case is exactly the address of the checksum file of the
      record's skill zip, and ``pre#check`` and ``pre#check-windows`` each
      stand once with exactly their command of ``HASH_COMMANDS`` for that
      zip, read as ``copied_text`` reads them: ``shasum -a 256 -c`` on the
      checksum file, and for Windows the 1 PowerShell line that prints the
      zip's name with ``OK`` or ``FAILED``. The rule holds the words of the
      2 commands, which are the template's, and runs neither; they are not
      1 check in 2 forms. ``shasum -c`` checks each line of the checksum
      file. The PowerShell line compares the zip's hash with the first
      field of the first line that its pattern matches, a pattern in which
      each ``.`` of the zip's name stands for any character, and its
      ``FAILED`` can also mean, for a good zip, a checksum file that is
      missing or holds no such line. So on a checksum file of 2 lines the 2
      commands can disagree; the checksum file that a release build writes
      holds 1 line (``tools/test-release-package-dist.py``). In the
      placeholder state only,
      the page links no such address and no ``pre`` carries either of those
      2 ids. In either state, no element carries the
      class ``sum``, and the text of the page, every text of it joined,
      holds no run of 64 hexadecimal digits.
   h. ``fold_problems``: the page holds exactly 2 ``details``
      (``FOLD_COUNT``), each in ``div.doc``, without ``open`` and with
      exactly 1 ``summary`` directly in it, before any other element of it
      and any text of it but ASCII whitespace; and no ``details`` or
      ``summary`` carries an id.
   i. ``id_problems``: check 3.
   j. ``shown_problems``: in ``div.doc``, that ``div`` included, no element
      hides (``is_hiding_element``: by ``hidden``, ``inert``, ``popover``
      or ``aria-hidden="true"``, a class of ``HIDING_CLASSES``, a tag of
      ``HIDING_ELEMENTS`` or a ``dialog`` without ``open``) but 1 of
      ``MAY_HIDE``, with exactly its attributes, its place and its text; any
      other is named and fails, in a closed ``details`` too, with the first
      thing by which it differs from the 1 entry of its tag (its
      attributes, the element around it, its text or its place;
      ``hide_faults``) or as a tag that no entry has. Its text is all that
      it holds, texts with no element between them read as 1 text, so a
      comment in that text changes nothing where it holds no tag: check 9
      matches ``meta``, ``link`` and ``base`` start tags in the raw text of
      the page too, a tag in a comment included. A ``details`` without
      ``open`` hides what it holds outside its first ``summary``, as rule h
      holds the 2 folds. Each ``h1``, ``table``, ``a`` with the id
      ``get`` and ``summary`` reads as shown and holds text that no element
      hides and that is more than whitespace and characters of ``UNSEEN``
      (``seen_text``); so do each ``pre`` that holds a ``button`` with
      ``data-copy`` and each element with the id that such a button names,
      for which text whose only hiding is the 1 closed ``details`` around
      it counts too.
      Where check 1 pins that ``div.doc`` (``pinned_doc``), each of those 6
      kinds of element stands in it, so an ``h1``, a ``table``, the download
      button, a ``summary`` or such a ``pre`` in ``header.mast`` fails. The
      2nd run of the rules does not stand in for that list: no rule asks for
      an ``h1``, so for 1 in ``header.mast`` that run gives nothing.
      None of the texts read holds a character of ``UNSEEN`` but the no-break
      space: the rule does not judge where such a character shows, so it
      refuses a zero-width space and a bidi formatting character, and also
      a soft hyphen or a variation selector (U+FE0F) that hides nothing
      where it stands. It reads each text as ``html.parser`` gives it, with
      each character reference replaced by ``html.unescape``, which gives
      no character for a numeric reference to U+0001 to U+0008, U+000B,
      U+000E to U+001F or U+007F: such a control character fails as the
      character itself, and written as ``&#x1F;`` or ``&#1;`` the rule does
      not see it and the page passes. Each ``button`` with ``data-copy``
      carries ``hidden``. Each ``a`` with the id ``get`` has exactly the
      address of the skill zip of the version of
      ``site-src/release.json``. And 1 ``details`` holds a link
      to each of the 3 instruction files, ``/downloads/`` and the name of
      ``FULL_FILE`` or of a file of ``SIZE_LIMITS``, each with text that is
      more than whitespace and characters of ``UNSEEN``, text whose only
      hiding is the 1 closed ``details`` around it counted; in the text of
      such a link
      the rule refuses no character, but where the link stands in 1 of the
      parts whose text it reads: in the ``summary`` of that ``details`` a
      zero-width space in such a link fails as a character of the
      ``summary``.

   Rules f and g hold other things in each release state.
   ``tools/test-install-page.py`` runs the cases of each state in that
   state, by the record of the tree it runs in, and in either tree cases
   that set the record to the other state. The gate exits 3 where
   ``site-src/release.json`` or the outline is missing, cannot be read or
   is not in its form.
5. No inline code and no refused markup on the page, as checks 1 to
   10 of ``tools/check-inline-code.py`` define them for an HTML page, with that
   gate's own code: among them, no ``<script>`` without ``src`` other than a
   structured-data block, no ``on*`` attribute, no ``javascript:`` URL, no
   ``<style>`` element or ``style`` attribute, no script from another origin,
   and none of the elements that check 7 of that gate refuses because the
   parser can read them differently from a browser; and, by that same check 7,
   exactly 1 element with ``data-scheme-toggle``, the light and dark switch of
   template specification 7.33, in its place.
6. Versioned asset tokens and the script and stylesheet tags on the
   page: the page must hold a stylesheet link to each of ``fonts.css``,
   ``palettes.css`` and ``baseline.css`` from ``/assets/baseline/`` with
   ``?v=X.Y.Z``, and
   a script tag for ``copy.js`` with ``defer`` outside every element of
   ``INERT_ELEMENTS``, from ``/assets/baseline/`` with ``?v=X.Y.Z``, and no
   other stylesheet link: every ``<link>`` element whose ``rel`` names
   ``stylesheet``, read as the parsed element, and every ``<link>`` start
   tag naming ``stylesheet`` that a text match finds, a tag in a comment
   included, must be written in exactly the form
   ``<link rel="stylesheet" href="/assets/baseline/NAME?v=X.Y.Z">`` for 1
   of those 3 (``SHEET_TAG``), the only form in which the
   gate reads a stylesheet as loaded; and the page holds exactly 3
   stylesheet links, read as parsed elements, so a 2nd link to 1 of the 3
   stylesheets, with the same token or another, fails. The site has no
   stylesheet of its own, since ``baseline.css`` holds the rules of the
   install page from baseline 1.20.0: the page fails where its text holds
   ``assets/site.css`` in any letter case (``OWN_SHEET``), in a link, a
   comment or anywhere else, and where a file, folder or link
   ``site/assets/site.css`` exists, which ``tools/build-site.py`` writes
   and links on every page where ``site-src/assets/site.css`` exists. A
   later stylesheet of the site's own needs a change of this check and of
   the rule pin. So, with check 7's
   refusal of a ``Link`` header, the rule pin of
   ``tools/test-install-page.py`` reads every stylesheet that a link in the
   page's markup or a ``Link`` header in ``site/_headers`` names; a header
   that Cloudflare adds outside that file is not read. The page must hold
   exactly 1 ``scheme.js`` tag, written as exactly
   ``<script data-cfasync="false" src="/assets/baseline/scheme.js?v=X.Y.Z"></script>``,
   with no ``defer`` or ``async``, before the first stylesheet link, and it
   and every stylesheet link must start inside ``<head>``, read as parsed
   elements: ``html > head``, the first head or body the page opens
   (template specification 7.33, baseline 1.6.0), before the head ends where
   HTML5 ends it: at the first text other than whitespace, start tag other
   than those HTML5 allows in a head
   (``HEAD_TAGS``), or ``</body>``, ``</html>`` or ``</br>``. A self-closing tag
   leaves an element that is neither void, nor an ``svg``, nor in ``<svg>`` open,
   as a
   browser may; in ``<svg>`` this reading closes it, also where a browser may move it
   out of the ``svg`` and keep it open (check 5 refuses such an ``svg``). The
   reading fails closed where it does not model HTML5: such a
   start tag inside a ``<template>`` or ``<noscript>`` in the head ends the
   head, and a self-closing tag in ``<math>`` leaves its element open. Every
   other ``<script>`` with a ``src`` on the page is 1 of the baseline
   scripts this site uses
   (``ALLOWED_SCRIPTS``: ``copy.js``, ``search.js``, ``rail.js``) from
   ``/assets/baseline/``, with the same token and ``defer``, as exactly
   ``<script src="/assets/baseline/NAME?v=X.Y.Z" defer></script>``;
   ``select.js`` is refused, and the baseline's ``matrix.js`` is left out, by
   the owner's decision. Every ``src`` on the page is a path from the
   site's root whose first segment is 1 of ``LOADED_SEGMENTS`` (``assets``
   and ``images``, in any letter case), the first segments of every file that
   ``tools/test-install-page.py`` reads the committed page as loading
   (below), so check 7 refuses each header but those of ``INSTALL_HEADERS``,
   with their values, under a header pattern that it reads as able to match
   a path under them, and every redirect rule whose source it reads so but
   1 that sends an exact, unoccupied source to a pinned logo with the
   status 301 (``src="/downloads/a.png"`` and ``src="logo.svg"`` fail).
   Every ``src``, and every ``href`` of a ``link`` other than the canonical
   link, is also 1 of the files under ``assets/baseline/`` that
   ``tools/check-baseline-pin.py`` pins in ``.baseline/pin.toml``, read with
   that gate's own ``load_pin()``, or 1 of the site's 11 icons under
   ``images/icons/`` (``ICON_FILES``), whose names and bytes
   ``tools/test-build-site.py`` holds, as a path from the site's root
   (``load_path``): its query and fragment set aside, it starts with ``/``,
   and each of its segments is made only of ASCII letters and digits, ``.``,
   ``_``, ``~`` and ``-`` and is neither ``.`` nor ``..``. So a new
   ``/assets/install-illustration.svg``, whose bytes no pin holds,
   ``/images/cleanlanguage-card.png``, which is neither,
   ``/assets/../images/cleanlanguage-card.png``, ``/assets/./baseline/...``
   and ``/assets/%2e%2e/...`` fail; a correct new file outside the baseline
   and the icons fails until this check changes with it.
   ``tools/test-install-page.py``
   fails unless ``LOADED_SEGMENTS`` holds
   exactly the first segments of every ``src``, every ``href`` of a ``link``
   other than the canonical link, and every ``url()`` of the 3 stylesheets,
   read from the stylesheet's address, unless ``load_path`` reads each of
   them as a pinned file or as 1 of ``ICON_FILES``, and unless
   ``ICON_FILES`` holds exactly the files that the committed page loads
   from ``images/``; the gate
   itself does not read the stylesheets'
   ``url()``. Each ``<script>`` and stylesheet link is read as the parsed
   element, so the gate reads no tag inside a comment as a load, and a
   ``<script>`` or stylesheet link written in another spelling (letter
   case, a character reference, attribute order or spacing) is still
   counted. Any tag that carries an attribute twice fails: a
   browser may read the first value, and the load reading would take the last. Every
   ``<script>`` start tag with a ``src`` that a text match finds, a tag in a
   comment included, is ``scheme.js`` in its exact form or 1 of
   ``ALLOWED_SCRIPTS`` with a ``?v=X.Y.Z`` token and ``defer``. Each ``?v=``
   token of an address under ``/assets/baseline/`` that a text match finds
   on the page (``BASELINE_TOKEN``) is exactly the baseline version of
   ``.baseline/pin.toml``, read with ``load_pin()`` of
   ``tools/check-baseline-pin.py`` (``pinned_version``), so a token that
   writes that version with a further ``0`` at its end fails.
7. ``site/_headers``, read with the parser of ``tools/check-headers.py``
   (header names compared without regard to case, comments ignored), has a
   ``/*`` rule that sets ``Content-Security-Policy`` exactly once, to exactly
   the shared policy, ``SHARED_CSP`` below (template specification, baseline
   1.6.0, section 9, unchanged), and does not detach it. No rule sets or detaches
   ``X-Content-Security-Policy``, and no rule other than ``/*`` and ``/draft/*``
   sets, or other than ``/draft/*`` detaches, ``Content-Security-Policy``; a
   ``/draft/*`` rule appears only while a new
   version is staged, and ``tools/check-headers.py`` check 5 holds it to its
   exact lines. The policy allows ``'unsafe-inline'``, so it lets a browser run
   inline code on this page. The site's own pages must not use it
   (template specification, section 5), and check 5 and
   ``tools/check-inline-code.py`` enforce that rule. No rule sets a ``Link``
   header, which a browser can read as a stylesheet load that check 6 and the
   rule pin do not see; it refuses every ``Link`` header, one that only
   preloads included, because it does not read the header's value. Under a
   URL pattern that the gate reads, failing closed, as able to match the
   install page or a file the page loads (``reaches_page``, below), ``/*``
   included, only the
   headers and values that the committed file sets there may appear
   (``INSTALL_HEADERS``: under ``/*``, ``X-Frame-Options``,
   ``Permissions-Policy``, ``Cross-Origin-Opener-Policy`` and
   ``Content-Security-Policy``, and under
   ``/images/cleanlanguage-card.png``, a path under ``images``, where the
   page loads its icons, ``Cache-Control``, each with its committed value),
   so any other
   header or value there fails, and so does any detach: a ``Refresh``
   header, which can send the reader away from the page, a ``Link`` header,
   and a ``Content-Disposition`` header, which can make a browser download
   the page instead of showing it, among them; under ``/assets/*`` a
   ``Content-Type: text/plain``, which can stop a browser applying the
   stylesheets, fails too. ``tools/test-install-page.py``
   fails unless ``INSTALL_HEADERS`` holds exactly what the committed file
   sets under those patterns. The gate reads a pattern from its text alone,
   not with Cloudflare Pages' matcher, and fails closed (``reaches_install``):
   the pattern's path, after any ``https://`` and host, is normalized before
   any comparison (``path_segment``): the pattern ends at its first ``?`` or
   ``#``, which URL parsing reads as the start of the query or the fragment,
   so a ``/..`` there cannot climb out of the path, a backslash reads as
   ``/``, which
   WHATWG URL parsing gives it after a special scheme, each ``%XX``
   percent-encoding is decoded, and the dot segments ``.`` and ``..``,
   decoded forms included, are resolved; a path that cannot be normalized (no
   leading ``/``, a leading ``//``, which a browser may read as
   scheme-relative with a host of its own, a ``%`` without 2 hex digits
   after it, a percent-encoded
   byte outside UTF-8, a decoded ``/`` or backslash inside a segment, an
   empty segment other than the path's last, which an interior ``//``
   leaves and which a slash-collapsing normalizer may drop before it
   resolves a ``..`` after it, or a
   ``..`` that climbs above the root) is refused, failing closed. The gate
   reads a pattern as able to match the install page unless the first
   segment of that normalized path is not empty, is
   made only of ASCII letters and digits, ``.``, ``_``, ``~`` and ``-``, is
   neither ``.`` nor ``..``, and is not ``install`` in any letter case. So
   ``/``, ``/*``,
   ``/:page/*``, ``/install*``, ``/INSTALL/*``, ``/./install/*``,
   ``/about/../install/*``, ``/about/%2e%2e/install/*``, ``/%69nstall/*``,
   ``https://host``, ``https://host\\install/*``
   and ``https://host/install/*`` can, and
   ``/downloads/cleanlanguage-instructions.md``, ``/images/cleanlanguage-card.png``,
   ``/sitemap.xml``, ``/install/../about/*`` and ``/draft/*`` cannot.
   ``reaches_page`` reads a
   pattern the same way, and also as able to match a file the page loads
   when the first segment of its normalized path is 1 of ``LOADED_SEGMENTS``
   (check 6)
   in any letter case: ``/assets/*``, ``/ASSETS/baseline/copy.js``,
   ``https://host/assets/baseline/baseline.css``, ``/images/icons/*`` and
   ``/images/cleanlanguage-card.png`` can. Every rule of
   ``site/_headers`` is read with ``reaches_page``, so a header rule under
   ``/assets/`` fails, and so does 1 under ``/images/`` other than the
   committed rule of the earlier card image, 1 for an exact path that the
   redirect reading below accepts as a source included.
   ``site/_redirects`` is read by ``redirect_problems``, rule by rule,
   because a redirect of the install page can send the reader away from the
   page and a rewrite (status 200) can serve other content at its address,
   and a redirect or a rewrite of a stylesheet, a script, a font or an
   image that a page loads can make the browser load other content in its
   place, while the reader stays on the page; a blank line, and a
   line whose first field starts with ``#``, is skipped. Its lines end only
   at a line feed or at the end of the file, and a line that holds a control
   character other than the
   line feed (a carriage return, a vertical tab and a form feed among them),
   U+2028, U+2029, a byte order mark or whitespace other than the space
   fails, as ``tools/check-headers.py`` holds ``site/_headers`` but with no
   carriage return allowed before a line feed (``redirect_break``), since
   ``str.splitlines()`` would end a line at some of them, so that a field
   after one would go unjudged, and the gate does not know how Cloudflare
   Pages reads each. A rule whose source ``reaches_install`` reads as able
   to match the install page fails, unless the whole rule, fields and all, is
   the 301 of a folded family page, in its fields exactly
   ``/install/<family> /install/ 301`` or
   ``/install/<family>/ /install/ 301`` (``INSTALL_REDIRECTS``, each family
   in both spellings, since a rule is read as matching only its exact
   source and no folder is left at the folded address for Pages to add the
   slash for) and each
   exactly once, so of the rules that reach the install page exactly the 10
   committed 301s pass, and a rewrite (status 200) of 1 of them, another
   status, another destination, an 11th rule into ``/install/``, a splat or
   placeholder form and a duplicate all fail; the file must hold all 10, so a
   file missing 1 of them fails (every moved page path gets a 301 kept
   indefinitely); any other rule whose destination ``reaches_install``
   reads, failing closed, as able to reach the install page or a path under
   it fails, whatever its source and status, so an 11th rule into
   ``/install/`` fails from any source and in any spelling: without the
   trailing slash, with a fragment or a query, a subpath such as
   ``/install/claude/``, ``/install/index.html`` as a 200 rewrite, a full
   URL on a host, another letter case, a double slash, a dot-segment path
   such as ``/about/../install/``, a percent-encoded form and a backslash
   after the host among them; that reading fails closed on a path with no
   first segment, so the destination ``/``, the home page, and a bare
   address on another host, ``https://other.example`` with or without a
   ``/`` after it, fail too (a rule whose source's first segment is 1 of
   ``REQUESTED_FILES`` or ``LOADED_SEGMENTS`` is judged by the readings
   below of its source and not by this reading of its destination: the
   first is refused whatever its destination, and the second passes only
   as stated below, where ``target_problem`` reads its destination); so
   does any other rule whose destination holds a dot
   segment, ``.`` or ``..``, whatever path it would resolve to
   (``dot_segment``): the destination is read up to its first ``?`` or
   ``#`` and divided at each ``/`` and backslash, each piece is decoded,
   so ``%2e`` and ``%2E`` read as ``.``, and divided again at each decoded
   ``/`` and backslash, and a piece counts once each placeholder in it,
   such as ``:splat`` or ``:name``, is taken out, since a placeholder may
   stand for an empty text, so ``/go/* /:splat/../index.html 301`` and
   ``/go/x* /abc/..:splat 301`` fail; and so does a rule whose source's first
   segment, after any ``https://`` and host, is 1 of ``REQUESTED_FILES``
   (``favicon.ico``) in any letter case, the files that this gate judges
   among those that a browser may request from the site's root without a
   link, whatever its destination and status
   (``/favicon.ico https://other.example/x.ico 301``,
   ``/FAVICON.ICO /x.ico 200``, ``/favicon.ico/x /y 301`` and
   ``https://cleanlanguage.ai/favicon.ico /y 301`` fail). A rule whose
   source's first segment is 1 of ``LOADED_SEGMENTS`` in any letter case
   passes only when all of these hold, and fails otherwise: its source is an
   exact path (``exact_path_problem``: it starts with ``/``, so it carries
   no scheme or host, and each of its segments is not empty, is neither
   ``.`` nor ``..`` and holds only ASCII letters and digits, ``.``, ``_``,
   ``~`` and ``-``, so it holds no ``*``, splat, ``:`` placeholder, ``%``,
   ``?``, ``#`` or backslash and ends in no ``/``); it has exactly 2 fields
   after its source, a destination that is ``/`` and the path of a file
   under ``REDIRECT_TARGETS`` (``assets/baseline/logos/``) that
   ``tools/check-baseline-pin.py`` pins, as written, with no scheme, host,
   query, fragment, ``.`` or ``..`` segment, and then the status ``301``
   (``target_problem``, which reads the path with ``load_path``);
   and nothing under ``site/`` occupies its source, as a file, a folder, a
   link or a page that Pages serves there without its ``.html`` or
   ``.htm``, and no leading part of it is a file or a link, each compared in
   any letter case (``occupied``), while every folder under ``site/`` that
   this search enters can be listed; a folder that cannot be listed fails
   the rule and is named. A rule whose source matches none of these, such
   as ``/foo /assets/baseline/baseline.css 301``, is not judged further. So
   a request for a source under ``LOADED_SEGMENTS`` that passes, as this
   reading reads it, is sent to a pinned logo with the status 301, and the
   gate needs no search of the site for what loads that source. So
   ``/install/* / 302``, ``/install/claude/ / 200``,
   ``/install/claude/ /install/ 200``, ``/install/fresh/ /install/ 301``,
   ``/:page/* / 301``,
   ``/* / 302``, ``/assets/* / 302``, ``/assets/baseline/logos/aiqt-*.svg
   /assets/baseline/logos/aiqt.svg 301``,
   ``/assets/baseline/baseline.css /assets/baseline/fonts.css 200``,
   ``/assets/baseline/copy.js /assets/baseline/rail.js 302``,
   ``/assets/baseline/logos/aiqt-card.svg https://other.example/x.svg
   301``, ``/assets/baseline/logos/aiqt-card.svg
   /assets/baseline/select.js 301``,
   ``/assets/baseline/logos/aiqt-card.svg /assets/baseline/logos/aiqt.svg
   302`` and ``/assets/baseline/logos/aiqt-card.svg
   /assets/baseline/logos/aiqt.svg?x=1 301`` fail, and
   ``/assets/baseline/logos/aiqt-card.svg /assets/baseline/logos/aiqt.svg
   301`` passes while no file occupies that path. Each logo redirect that
   ``redirects_body`` of ``tools/set-release-links.py``, the release
   writer, writes is such a rule. ``tools/test-install-page.py`` reads
   the bytes of this file once and stops, before any code of this file
   runs in its process, unless their sha256 is the digest that it writes
   (``GATE_SHA256`` there), so that any change to this file, a comment
   included, fails that test until a reviewer, having read the change,
   records a new digest. As a second layer it pins, by sha256
   (``READER_SHA256`` there), ``redirect_problems`` and each function of
   this gate that a ``def`` at its top level binds and that a pinned
   function reads by name, with the module-level names that those
   functions read; a function reached in another way, such as through an
   alias, ``functools.partial`` or a class, is outside that second layer.
   These residuals are accepted: a rule of either file that reaches the
   install page or a file the page loads through any matching behaviour
   of Pages beyond that reading passes, such as a handling of letter case,
   of a trailing slash, of percent-encoding or of ``.html`` other than the
   one read here; a path that a page, script or stylesheet loads but that
   no file under ``site/`` occupies may be the source of such a rule, and a
   reader then gets a pinned logo in its place; a redirect of another path
   that a browser may request from the site's root without a link, such as
   ``/apple-touch-icon.png``, which a committed line of
   ``site/_redirects`` redirects, is judged as any other rule, since
   ``REQUESTED_FILES`` does not hold it; and a rule of
   ``site/_headers`` for ``/favicon.ico`` is held only to the checks that
   apply to every rule, since ``reaches_page`` does not read it as able to
   match the install page or a file the page loads.
   ``tools/test-release-links.py`` pins ``site/_redirects`` to
   the release writer's output, so a hand edit that adds such a rule fails that
   test, but a change to the writer, with the file written again, does not. Nor
   does the gate read a header that Cloudflare adds outside ``site/_headers``
   (zone settings, Transform Rules and the Pages defaults), or a redirect, a
   rewrite or a response that Cloudflare makes outside ``site/_redirects`` and
   the repository (Bulk Redirects, Page Rules, Redirect Rules, other zone
   settings, or a Worker on a route of the zone); check 10 refuses the server
   entry points that the repository can hold.
   A correct new header for every page, such as ``Cache-Control`` under
   ``/*``, fails until ``INSTALL_HEADERS`` changes with the file, and so does
   any header under ``/assets/*``.
8. Every element on the page, in ``div.doc`` or not, shown or hidden, is of
   a tag that the page uses somewhere on it (``PAGE_TAGS``), and carries
   only attributes that the page gives an element of its tag somewhere on
   it (``PAGE_ATTRIBUTES``), in either state of the release record. So a
   ``marquee``, a ``bdo``, a ``bdi``, a ``br`` or a ``section`` anywhere on
   it fails, and so do a presentation attribute that sizes a box outside
   the outline (``height`` on an ``img`` of the footer), ``dir`` on any
   element, ``open`` or an id on a ``details`` and ``hidden`` on any
   element but a ``button``. This check reads the names of tags and
   attributes, not the values of attributes or the classes: inside
   ``div.doc`` the outline holds those (check 4), and on the elements
   around it ``DOC_ANCESTORS`` does (check 1).
   ``tools/test-install-page.py`` fails unless ``PAGE_ATTRIBUTES`` holds
   exactly the attributes that the committed page, or an element line of
   the outline, in either release state, gives an element of each tag, and
   ``PAGE_TAGS`` exactly the tags of the committed page's elements. A
   correct new tag or attribute fails until they change with the page. No
   ``html`` or ``body`` start tag other than the first of each on the page
   carries any attribute, because a browser may add its attributes to the
   page's own element, so a later ``<body class="fresh">`` fails. Each
   page begins with exactly ``<!doctype html>`` on its own line, as
   ``tools/build-site.py`` writes it: without it a browser may render the page in
   quirks mode, where a class selector matches a class name without regard to
   case, while the outline and the rule pin compare class names with regard to
   case (``.DOC { display: none; }`` would match ``div.doc``). No end tag on
   the page closes an open element other than the innermost, as the
   parser holds them, as ``tools/build-site.py`` refuses it too, but for a
   self-closing tag in an ``svg``, which it reads as closed: here such an
   end tag closes every element opened inside its own, where a browser can
   ignore it, keep 1 of those open or reopen 1 (see below). An ``html``,
   ``head`` or body element, which a browser might not open again for a later
   start tag, does not count as open inside. The parser reads a self-closing
   ``<svg/>``, and a self-closing ``circle`` or ``path`` whose parent, as the
   parser holds it, is an ``svg`` (``SVG_SHAPES``, the elements that the
   committed page puts there), as closed at once, so what follows ``<svg/>``
   is not in an ``svg`` (``<span class="vh"><svg/><div/></span>`` fails). It
   reads only that parent: an HTML element such as a ``span`` ends no ``svg``
   here, so a ``<path/>`` after a ``span`` in an ``svg`` reads as closed too;
   check 5 refuses every ``svg`` but the 2 of the exact light and dark switch,
   so such a page fails anyway. The parser keeps any other self-closing tag's
   element that is not void open, in an ``svg`` too, so
   ``<span class="vh"><svg><div/></svg></span>`` and ``<svg><rect/></svg>``
   fail, though check 5 and the page tag pin refuse that ``svg`` and that
   ``rect`` anyway.
   Nor does an element count whose end tag the HTML standard lets a page omit
   where no more content follows in its parent, when that parent, as the
   parser holds it, is 1 at whose end tag a browser may close it too
   (``IMPLIED_ENDS``: an ``li``, ``dd``, ``p``, ``rt``, ``rp``, ``optgroup``,
   ``option``, ``tbody``, ``tfoot``, ``tr``, ``td`` or ``th`` in such a parent,
   so not a ``p`` in a ``span``, whose end tag a browser may then ignore) and
   that parent counts as opened. Every element counts as opened but a table
   part (``TABLE_PARTS``: a ``caption``, ``tbody``, ``tfoot``, ``thead``,
   ``tr``, ``td`` or ``th``), which counts only where its parent, as the
   parser holds it, is 1 that ``TABLE_PARTS`` names for it and itself counts
   as opened. So ``<span class="vh"><td><p>x</td></span>`` and its ``th``,
   ``caption`` and ``tr`` forms fail wherever they sit, in a ``template`` too,
   which check 5 refuses anyway. At a ``table`` start tag whose nearest
   enclosing ``caption``, ``table``, ``td`` or ``th``, as the parser holds
   them, is a ``table``, nothing the parser holds from that table on counts as
   opened; the search reads through every other element, a ``template``
   included, so
   ``<span class="vh"><table><tr><table></table><td><p>x</td></tr></table></span>``
   fails. A table part in any other parent holds what counts, so a ``p`` left
   open in a cell directly in a ``table`` fails at the cell's end tag, while
   ``<table><tr><td>x</table>``, a one-cell table without ``</td>``, passes
   this end-tag reading, though ``tools/build-site.py`` refuses that omission
   in a page it generates. Of the end tags that a page
   omits before a sibling, ``IMPLIED_ENDS`` holds only that of an ``li``
   directly in an ``li``, which a browser may close at the second's start tag, so
   ``<ul><li>a<li>b</ul>`` passes, though ``tools/build-site.py`` refuses it
   too, while ``<span class="vh"><li>a<li>b</span>``, after which a browser
   may keep the ``span`` open, fails. Other such omissions can still
   count, because the parser keeps the first element open around the next, so
   ``<ul><li><p>a<li>b</ul>``, ``<div><p>a<p>b</div>``, ``<dl><dd>a<dd>b</dl>``
   and ``<table><tr><td>a<td>b</table>`` fail, though each is valid HTML.
   A ``</p>`` where the parser holds no ``p`` open fails wherever it stands,
   directly in ``div.doc`` included: the parser reads nothing there, while a browser can make an
   empty ``p`` element from such an end tag (``stray``).
   That rule follows the open elements of this parser alone. A browser ends
   a ``p``, or another element, at some start tags where this parser keeps
   it open, so an end tag can be stray for a browser and not here; this gate
   does not look for such an end tag. ``tools/build-site.py --main-guard``
   refuses every page under ``site/`` on which the vendored HTML5 parser
   reports a parse error; that parser ends no ``p`` at a ``dialog`` or a
   ``search`` start tag, 2 tags that ``PAGE_TAGS`` does not hold.
   A table part (``TABLE_PARTS``) whose parent, as the parser holds it, is
   none that ``TABLE_PARTS`` names for it fails wherever it stands on the
   page, shown or hidden, 1 problem for each (``table_part_problems``): a
   browser may drop the start tag of a ``tr``, ``td``, ``th`` or ``tbody``
   outside a table, where this parser keeps the element, with its id, and
   reads a ``tr`` that holds 3 ``td`` as a row. Of the other pages on which
   this parser and a browser can build another tree,
   ``tools/build-site.py --main-guard``, which ``tools/run_all_checks.sh``
   runs, refuses each on which the vendored HTML5 parser reports a parse
   error, and that parser reports none for, for example, text directly in a
   ``table``, a ``tbody`` or a ``tr``, a ``p`` that a ``ul``, ``pre`` or
   ``table`` start tag ends and no ``</p>`` follows, or an ``li`` without
   its end tag.
9. On the page, every ``meta``, ``link`` and ``base`` element, at any
   depth, shown or hidden, and every start tag that ``TagReader`` reads in a
   text match of ``HEAD_TAG_TEXT``, a match in a comment included, is 1 that the
   committed page carries, with its attributes and values (``HEAD_PIN``). Its
   key is its tag and the first of ``KEY_ATTRIBUTES`` (``charset``,
   ``http-equiv``, ``name``, ``property``, ``sizes`` and ``rel``) that it
   carries, with
   that attribute's value, and it carries exactly the attributes of that key's
   entry, each with the value the entry gives. ``sizes`` stands before
   ``rel`` so that each of the 3 tab icon links, which differ in their
   ``sizes``, has a key and an address of its own. The entries leave free only the
   page's own text, address and dates (the ``content`` of the description,
   ``og:title``, ``og:description``, ``og:url``,
   ``article:published_time``, ``article:modified_time``, ``twitter:title``
   and ``twitter:description``, and the ``href`` of the canonical link), which
   the gate treats as metadata only and which change with each page and
   release, and the ``href`` of a stylesheet, which check 6 holds to its exact
   form. So a ``meta`` with ``http-equiv`` in any value fails: ``refresh``,
   which can send the reader away from the page,
   ``content-security-policy``, which can block
   the stylesheets, and ``default-style``, which selects among stylesheets
   that carry a ``title``; this page has none to select, because check 6
   holds each stylesheet to an exact form without one, so it fails only as
   an ``http-equiv`` that the committed page does not carry. So do a ``base``, whose
   ``href`` a browser may already ignore here, because ``site/_headers`` sets
   ``base-uri 'none'`` in the shared policy, but whose ``target`` that
   policy does not restrict, and can open every link elsewhere; a
   ``viewport`` or ``charset`` with another value, a ``color-scheme``
   meta and a ``link`` of another kind. ``tools/test-install-page.py`` fails
   unless ``HEAD_PIN`` holds exactly what the committed page carries, with
   exactly the values that its ``FREE_HEAD_VALUES`` leaves free. A correct ``meta`` or
   ``link`` of a key outside ``HEAD_PIN`` (a ``theme-color`` meta) or a changed pinned value
   (an ``og:image`` with another value) fails until ``HEAD_PIN`` changes with the page.
10. No server entry point that Cloudflare Pages runs, no Wrangler
    configuration file that it reads, and none of the root files named
    below that a Pages build image can read before the build command at the
    root of the repository that it builds exists in this checkout
    (``SERVER_ENTRIES``, each resolved from this checkout's root), as a
    file, a directory or a link: ``functions`` at
    the repository root, where Pages reads Pages Functions (a
    ``functions/_middleware.js`` can answer any request to the site),
    ``site/_worker.js``, a Worker that Pages runs in place of serving the
    files, and ``wrangler.toml``, ``wrangler.json`` and ``wrangler.jsonc`` at
    the repository root, which Pages can read as the project's configuration
    (its build output directory among them), and ``package.json`` at the
    repository root, whose dependencies the build image can install before
    the build command, running its install scripts, which can write under
    ``site/`` (an inference about the build image, not verified here; the
    refusal is cheap), and, by the same unverified inference,
    ``runtime.txt`` at the repository root, from which the build image can
    choose its Python (``site-src/README.md``), and ``requirements.txt``,
    ``Pipfile`` and ``Gemfile`` there, from which it can install
    dependencies before the build command. Each of the first 6 can redirect,
    rewrite or replace the install page or a file the page loads, or change
    what Pages serves, each of the last 4 can change what the build image
    runs before the build command, and no check here reads what any of them
    does; ``tools/build-site.py --check`` refuses none of those at the
    repository root, which sit outside ``site/``, nor a ``site/_worker.js``
    listed in ``static_files``. None exists at this commit. A correct future
    Function, Worker, Wrangler configuration or 1 of those root files fails
    until this check changes with it. This repository is no longer the Pages
    source (``site-src/README.md``), so no Pages build image reads its root
    files now; ``site/_worker.js`` lies in ``site/``, which the export sends to
    ``cleanlanguage_site``. The check still refuses each entry here.
    These residuals are accepted: the gate reads only this checkout, and it
    resolves each entry of ``SERVER_ENTRIES`` from this checkout's root, so it
    does not inspect ``cleanlanguage_site``, the repository that Pages now
    builds from, or its deployment configuration: its root directory, a
    dashboard setting, and any ``functions`` or Wrangler configuration that
    Pages reads there; while this repository was the Pages source
    (``site-src/README.md``), the build image read other files at the
    repository root before the build command, which this check does not refuse:
    ``.python-version``, which is committed and chose its Python then, and any
    other file by which it chose a tool's version or installed dependencies,
    beyond those refused above (which files those are is not verified
    here); nor does
    it read a zone feature that can change the HTML in transit (Email Address
    Obfuscation, Rocket Loader or the automatic Web Analytics script, say), or
    whether Pages serves a file other than the page at the install page URL
    (``tools/build-site.py --check`` refuses any file under ``site/`` that is
    neither generated nor listed in ``static_files``), or
    ``tools/pages-build.sh``, the script of the 6 site gates, which this gate
    does not run: ``tools/test-pages-build.py`` pins its committed bytes to a
    recorded sha256 (``SCRIPT_SHA256``), so a command added to it, such as 1
    that writes under ``site/`` after the gates, fails that test until a
    reviewer records the new digest; ``tools/run_all_checks.sh`` runs that
    test locally, and ``.github/workflows/pages-build.yml`` runs it on the
    triggers that workflow sets, so the pin holds only where 1 of those runs.

It reads the markup with ``html.parser``. Its readers are not a full HTML5 tree
builder: they model the open elements as tags nest, void elements, the head's
end (check 6), and class names split on ASCII
whitespace only, as HTML splits them (``class="btn&nbsp;inline"`` is 1 class,
not ``btn`` and ``inline``). A script or stylesheet inside ``<noscript>``,
``<template>``, ``<plaintext>``, a raw-text element or one of ``HIDING_ELEMENTS``
(``INERT_ELEMENTS`` of ``tools/check-inline-code.py``, whose content a
browser with scripting on might not render as page elements or, for ``audio``,
``canvas``, ``datalist``, ``meter``, ``object``, ``progress``, ``rp``,
``select`` and ``video``, may render only as fallback, only in its control or not
at all) is not in ``html > head``, so check 6 never counts it as placed there
or as the load of ``copy.js``; nor does check 3 count an in-page link inside one, or an
id there as a kept id or as a link's target. What guarantees the committed page is the
generator: ``tools/build-site.py --check``, a site gate, compares them byte
for byte with a fresh build, and the generator's validator holds each page's
``header.mast`` block to its pinned markup. The generator, not a page source,
writes each page's shell: ``head()`` writes the doctype and the ``html`` and
``head`` start tags, and ``build()`` the ``<body>`` line before the skip
link, while a page source in ``site-src/pages`` fills only ``div.wrap`` in
``main``. So a page whose doctype or opening ``<body>`` is gone can reach the
committed site only through a change to the generator's template or code, a
reviewed change to a tool; and check 8 refuses a page without the doctype.
The generator refuses a page source that
holds an ``html``, ``head``, ``body`` or ``frameset`` start tag, as written or
as the parser reads it (``with_about()`` in ``tools/build-site.py``).
The depth of a node in the outline (check 4) is the number of
elements that the parser holds open around it, counted from ``div.doc``, and
the gate assumes a browser's reading in these
ways where the 2 can differ: ``/>`` on an element that is not void
does not close it, but for an ``svg`` and, directly in an ``svg``, a
``circle`` or ``path`` (check 8); of 2 attributes with
the same name, the first counts (check 6 refuses that tag); and a heading
start tag closes a heading that is the current node. Where
``html.parser`` keeps open an element that a browser may close by an implied end
tag (a ``p`` before a ``div``, say), the outline holds the depth that the
parser gives, which can be greater than a browser's.

What it does NOT verify (the reviewer's and cross-family QA's job)
-----------------------------------------------------------------

It does not apply any stylesheet or run any script, and it does NOT judge
whether a stylesheet rule hides, clips, zeroes the opacity of or moves an
element of the page: ``tools/test-install-page.py`` pins each rule of the 3
stylesheets that it reads as able to match an element with a name and the
classes that the committed page, or an element line of the outline, gives
(its rule pin), and what a pinned rule does is what a reviewer accepted when
it was pinned. A changed ``site/assets/baseline/baseline.css`` is for
``tools/check-baseline-pin.py`` to refuse, which holds the bytes of that file
to ``.baseline/pin.toml``.

These residuals are accepted. Outside ``div.doc`` the gate holds only what checks 1, 2, 3, 5,
6, 8 and 9 and the 10 rules of check 4 state, so the address of a link in ``header.mast`` or
in the footer may change and the gate still passes, unless 1 of them holds the new address
wherever its link stands, as rules a, f, g and i hold 1 that ends in ``.zip`` or ``.sha256`` or
starts with ``/downloads/`` or ``#``, check 5 refuses a ``javascript:`` URL, and check 6 holds
a ``?v=`` token of 1 under ``/assets/baseline/`` to the pinned version.
``tools/build-site.py --check`` refuses such a change made in the built page, which then
differs from a fresh build; this gate runs no build. Inside ``div.doc`` an edit that changes
the page and the outline together passes the comparison of check 4, and then only the 10
rules and checks 1, 2, 3, 5, 6, 8 and 9 hold, each only what it states. The 10 rules are for
the visitor of the page: they hold what sends a visitor to a wrong address or file, or gives a
wrong checksum, command or size, and the form of the table, as each rule says it; every other
wrong part that comes with a renewed outline stands in the diff of that file and is left to
the person who reads that diff. In those matters the rules leave this open. No rule holds an
address in ``div.doc`` but those named above and, by rule j, that of the download button, so
the address of a help link may change with the outline. Rule b holds that the words of a
row's link and its address agree, and, while the outline records no flat zip, the 3 rows of
``FILE_ROWS``; which of ``ROW_KINDS`` any other row offers is left to the outline, so the row Claude
Code changed from "Plugin" to "Skill", with the address of the skill zip, passes. Rules c and g
hold the 2 plugin lines and, in the published state, the 2 hash commands, and no rule holds the words
of a
command in another element. Rule e holds that the 2 blocks agree but on line 3, and of their
words only the end of line 3 of ``say-code``; it limits the length of ``say-chat`` alone.
Rule g finds a checksum only as 64 hexadecimal digits in 1 run of the text of the page: 2
groups with a space between them, or 1 in an attribute, pass it. No rule asks for the text of an
``h2`` of the committed page, so an emptied ``h2`` passes, and none for what ``div.doc`` says of an
assistant
outside the table. So a part that an edit takes out of ``div.doc`` and out of the outline
together passes where no rule asks for it: each Copy button but those of the 2 blocks (rule e), the help link in the third cell
of a row, and the ids ``where`` and ``always``, which the outline does not record as kept.
Rule j does not see a control character that the
page writes as a numeric character reference for which ``html.unescape`` gives no character
(rule j). Rule d restates what ``copy.js`` copies and
does not read that script. Rule j reads what hides from the static markup alone: a class
outside ``HIDING_CLASSES`` passes it, whatever a stylesheet rule does with that class. Rule f
reads a size only in the words of the download button and in the element directly around a
link to 1 of the 3 instruction files (``FULL_FILE`` and ``SIZE_LIMITS``), so a size that the
page states elsewhere passes; it holds the hosted skill zip to the record's checksum in the
published state only, and reads of those 3 files only their sizes, in bytes or, read as
UTF-8, in characters, and no other file under ``site/downloads/``. An end tag closes
here the open element it names, a heading end tag the innermost open heading,
and every element opened inside it, and check 8
refuses an end tag that closes an element other than the innermost, unless each
element that it closes inside its own is an ``html``, ``head`` or body or 1
that ``IMPLIED_ENDS`` lets end there, so it
refuses these end tags, whose possible browser repairs can hide markup that the
gate reads as visible: an end tag a browser may ignore because its element is
not in scope (``</div>`` inside a table cell, which can leave a hiding ``div``
outside the table open) or, for an element outside the HTML standard's special
category, because a special element such as ``div`` is open inside it
(``<span class="vh"><div></span>``, after which a browser may keep the ``span``
open); an end tag whose element a browser may already have closed by an implied
end tag (``<p><div class="vh"></p>``, after which a browser may keep the
``div`` open); and an end tag that closes a formatting element (``a``, ``b``,
``big``, ``code``, ``em``, ``font``, ``i``, ``nobr``, ``s``, ``small``,
``strike``, ``strong``, ``tt`` or ``u``) out of order, which a browser may
reopen with its attributes (``<p><a class="vh">x</p>``, after which a browser
can hide the text of a later heading). The gate does not model the other
possible browser repairs, among them an implied end tag (see above; check 8
reads 1 only where ``IMPLIED_ENDS`` holds it) and a formatting element that a
browser may reopen after an implied end tag closed it. The inline-code checks,
and the load reading of check 6, share the residual that
``tools/check-inline-code.py`` states: ``html.parser`` is not a browser's
parser.

Python versions
---------------

Checks 1 to 6 read the markup with ``html.parser`` and rest on how it reads raw
text and comments on Python 3.14: which end tags close a raw-text element (on
3.14, ``</ script>`` does not close a ``script``), whether
``title`` holds markup, and whether ``--!>`` ends a comment. The gate is tested
on 3.14, so on any other (major, minor) version, 3.9 or later, it exits 3
before it reads a file (``SUPPORTED_PYTHONS`` below). Python 3.6 and older
cannot compile the file, which imports ``annotations`` from ``__future__``, and
Python 3.7 and 3.8 have no ``functools.cache``, which the file applies as it
loads, so they exit 1 instead. That guard does not prove that a given 3.14
patch release reads markup the same way, because ``html.parser`` also changes
within a minor version: Python 3.13.3 ends a raw-text element at ``</ script>``,
and the 3.13 branch has since taken the change that stops it.

Check 5 makes a second version check: ``inline_code_problems`` of
``tools/check-inline-code.py`` raises ``UnsupportedPython`` on a version outside
that gate's own ``SUPPORTED_PYTHONS``, and ``inline_code`` below catches it and
exits 3 with this gate's message. The guard in ``main()`` fires first, before
any file is read, so on a version outside this gate's list check 5 is never
reached. Both remain because they guard different code: this guard covers how
checks 1 to 6 read markup, and that check covers the inline-code gate's own
guarantees. ``tools/test-install-page.py`` fails unless every version listed
here is listed there too, and unless this guard, not the catch, refuses a faked
Python 3.13 and 3.15 with its own message. From 3.9 on, this guard as written
meets every unsupported version first. Should the lists part, the catch still
exits 3 with no result line, after the page is read; without it, the
exception would end the gate with exit 1.

``tools/test-install-page.py`` runs every case on the Python that runs it, and
``.github/workflows/install-page.yml`` runs it before the gate in the same job.
Before the gate reads a file, its ``main()`` runs ``parse()`` on each fragment
of ``READING_PROBES``, 1 for each of the 3 readings above: a ``</ script>``
inside a ``script``, markup inside a ``title``, and a comment ended by
``--!>``. Where the number of ``h1`` elements that ``parse()`` reads in a
fragment differs from the number that Python 3.14.4 gives, the gate exits 3 and
names that probe, so a release that changes a reading stops the gate wherever
it runs, ``tools/release-dry-run.sh`` included, which runs the gate without the
suite. The probe of a comment ended by ``--!>`` puts a ``-->`` after its
``h1``, so that where ``--!>`` does not end the comment, ``-->`` ends it after
the ``h1``, and the comment is not left open to the end of the input, where a
parser may read the comment's text up to its first ``>`` as data and then read
the ``h1``. The probes read no file: ``parse()`` reads
``tools/check-inline-code.py`` only for its ``INERT_ELEMENTS``, which do not
change the ``h1`` elements it reads, and for each probe ``main()`` gives
``parse()`` the empty tuple ``()`` in their place. The suite puts each reading
on the page: an ``h1`` after a ``</ script>`` in its JSON-LD and an ``h1``
in its ``title`` pass, and an ``h1`` after a comment ended by ``--!>`` fails as
a second ``h1``. It also runs, for each probe, a copy of the gate that expects
the other reading of it, which must exit 3 and name that probe, and 2 copies in
which the probe of a ``</ script>`` inside a ``script`` or the probe of markup
in a ``title`` reads its ``h1`` inside an open ``div``, as on a Python that
opens elements inside a ``script`` or a ``title``; each must exit 3 and name
its probe with ``tools/check-inline-code.py`` removed, which it cannot do if
that probe tries to read that file. The probe of a comment ended by ``--!>``
has no ``</br>``, and its only start tag is its ``h1``'s, with only the comment
before it, so no reading of it meets a start tag or a ``</br>`` while an
element is open, and ``parse()`` reads that file only at a start tag, a
self-closing one included, or a ``</br>`` end tag that it meets while it holds
an element open.

Exit codes:
  0  every check above passes
  1  the opening, the 1 h1, the outline, 1 of the 10 rules of check 4 (a link, a row, a plugin line, a Copy button, a
     block, a size, the hash of the download, a fold, an id or a part that a reader must see), a retired attribute, inline code, asset token,
     stylesheet, load path, pinned load, page attribute pin, page tag pin, html or body attribute,
     doctype, end tag order, stray </p>, parent of a table part, header, redirect, meta, link or base discipline, or server entry point regressed; or
     a file under site/downloads/ whose size this gate reads is missing, is not a regular file or could not be
     read (size_problems), site/downloads/ could not be listed (row_kind_problems), or a
     folder under site/ could not be listed (occupied): each is reported as a problem, failing closed
  2  an argument was given; the check takes none and refuses it before it
     reads any file that it checks
  3  site/install/index.html, site/_headers, site/_redirects, site-src/release.json or tools/install-page-outline.txt
     is missing or could not be read, site-src/release.json is not in the form that release_record() holds, the
     outline is not in the form that load_outline() holds,
     the baseline pin is malformed, a gate it reuses is missing or cannot be loaded, or the
     Python version is 3.9 or later and either not 3.14 or not one that tools/check-inline-code.py supports, or the
     number of h1 elements that parse() reads in a fragment of READING_PROBES differs from the number that Python 3.14.4
     gives
"""

from __future__ import annotations

import functools
import hashlib
import json
import os
import re
import stat
import sys
import types
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PAGE = REPO_ROOT / "site" / "install" / "index.html"
HEADERS = REPO_ROOT / "site" / "_headers"
REDIRECTS = REPO_ROOT / "site" / "_redirects"
# The release record that tools/build-site.py builds the page from; release_record() reads it and holds the form of
# its version, tag and checksum. release_state() reads from it which of the 2 states the page is in, and
# outline_values() the version and the checksum for the release values that the outline names by a token.
RELEASE = REPO_ROOT / "site-src" / "release.json"
# The outline: the content of the page, div.doc, line by line, for both states of the release record (load_outline,
# outline_problems). tools/test-install-page.py --print-outline writes its node lines from 2 builds.
OUTLINE = REPO_ROOT / "tools" / "install-page-outline.txt"
# The folder of the hosted files whose sizes the page states (outline_values).
DOWNLOADS = REPO_ROOT / "site" / "downloads"
WHERE = "site/install/index.html"

FAMILIES = ["claude", "chatgpt", "gemini", "copilot", "other-ai"]
# Check 7: the only rules of site/_redirects whose source can match the install page, and the only rules whose
# destination reaches_install reads, failing closed, as able to reach the install page or a path under it: the 301 of
# each folded family page in each of its 2 spellings, the fields "/install/<family> /install/ 301" and
# "/install/<family>/ /install/ 301", each
# required exactly once (the CleanLanguage row of the site table; migration rule: every moved page path gets a 301
# kept indefinitely). The spelling without the trailing slash is required too: once the folded page's folder is gone,
# Pages has no asset there to add the slash for, and a rule of site/_redirects is read as matching only its exact
# source, as the file's /privacy and /privacy/ pair shows. Any other such rule fails, a rewrite (status 200) of 1 of
# the 10, an 11th redirect into /install/ from any source and in any spelling of the destination, and a duplicate of
# 1 of the 10 included, and so does a file without all 10.
INSTALL_REDIRECTS = tuple((f"/install/{fam}{slash}", "/install/", "301") for fam in FAMILIES for slash in ("", "/"))
# Check 4: the checksum that a version bump writes into site-src/release.json until the post-release flip records
# the published one, and the count of 0 digits at or above which release_record() refuses any other checksum as near
# the placeholder, such as a mistyped one, as load_release() of tools/build-site.py refuses it.
PLACEHOLDER_CHECKSUM = "0" * 64
NEAR_PLACEHOLDER_ZEROS = 56
# Check 4: a version as site-src/release.json and the page may name one, X.Y.Z with no part holding a leading zero.
RELEASE_VERSION = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)")
RETIRED_ATTRS = ("data-picker", "data-family-link", "data-family-section", "data-picker-reset", "data-picker-status")
ALLOWED_SCRIPTS = ("copy.js", "search.js", "rail.js")
# The scheme.js tag must be written in exactly this form, with no defer, before the stylesheet links (specification
# 7.33).
SCHEME_TAG = re.compile(r'<script data-cfasync="false" src="/assets/baseline/scheme\.js\?v=[0-9]+\.[0-9]+\.[0-9]+"></script>')
# Every other script tag with a src must be written in exactly this form.
DEFERRED_TAG = re.compile(r'<script src="/assets/baseline/([a-z]+\.js)\?v=[0-9]+\.[0-9]+\.[0-9]+" defer></script>')
# Every stylesheet link must be written in exactly this form: 1 of the 3 baseline stylesheets with a ?v=X.Y.Z token.
# They are the 3 stylesheets that the rule pin of tools/test-install-page.py reads.
SHEET_TAG = re.compile(r'<link rel="stylesheet" href="/assets/baseline/(fonts|palettes|baseline)\.css'
                       r'\?v=[0-9]+\.[0-9]+\.[0-9]+">')
# The site has no stylesheet of its own: from baseline 1.20.0 baseline.css holds the rules of the install page. The
# address under which tools/build-site.py would serve and link one, as a text match finds it anywhere in the text of
# the page, in any letter case (check 6); common_checks() also refuses the file site/assets/site.css that it would
# write.
OWN_SHEET = re.compile(r"assets/site\.css", re.I)
# Each page begins with exactly this, as tools/build-site.py writes it: the doctype that can keep a browser in
# standards mode, where class selectors match class names with regard to case, as the outline and the rule pin compare
# them (check 8).
DOCTYPE = "<!doctype html>\n"
DRAFT_PATTERN = "/draft/*"
# The (major, minor) Python versions the gate is tested on; main() refuses every other version, 3.9 or later,
# with exit 3 before it reads a file. A listed version does not cover each of its patch releases (see Python versions).
SUPPORTED_PYTHONS = ((3, 14),)
# A listed version does not fix how html.parser reads raw text and comments, which a patch release can change, so main()
# runs parse() on each of these fragments before it reads a file, and exits 3 naming the probe when the number of h1
# elements read differs from the number given here, which Python 3.14.4 reads: a "</ script>" does not close a script, a
# title holds its markup as text, and "--!>" ends a comment (see Python versions).
READING_PROBES = (
    ("a </ script> inside a script", "<script></ script><h1>Probe</h1></script>", 0),
    ("markup inside a title", "<title><h1>Probe</h1></title>", 0),
    ("a comment ended by --!>", "<!-- probe --!><h1>Probe</h1> -->", 1),
)
# The shared policy (template specification, baseline 1.6.0, section 9, unchanged), on every page since promotion.
SHARED_CSP = (
    "default-src 'none'; script-src 'self' 'unsafe-inline' https://ajax.cloudflare.com "
    "https://static.cloudflareinsights.com; connect-src 'self' https://cloudflareinsights.com; "
    "style-src 'self'; font-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; "
    "frame-ancestors 'none'"
)
# The headers, by name in lower case, and the values that the committed site/_headers sets under each URL pattern
# that reaches_page reads, failing closed, as able to match the install page or a file the page loads (check 7). Under
# such a pattern any other
# header, another value or a detach fails. tools/test-install-page.py fails unless this holds exactly what the
# committed file sets there.
INSTALL_HEADERS = {
    "/*": (
        ("x-frame-options", "DENY"),
        ("permissions-policy", "accelerometer=(), autoplay=(), bluetooth=(), browsing-topics=(), camera=(), "
            "display-capture=(), fullscreen=(), geolocation=(), gyroscope=(), hid=(), magnetometer=(), microphone=(), "
            "midi=(), payment=(), serial=(), usb=()"),
        ("cross-origin-opener-policy", "same-origin"),
        ("content-security-policy", SHARED_CSP),
    ),
    # The link card of before 2027-01-02, which shared links still name and no page loads as a file: its rule lies under
    # images, 1 of LOADED_SEGMENTS, where the page loads its icons.
    "/images/cleanlanguage-card.png": (
        ("cache-control", "public, max-age=604800"),
    ),
}
# A first path segment that matches only itself in a URL pattern: letters, digits, ".", "_", "~" and "-" (check 7).
LITERAL_SEGMENT = re.compile(r"[A-Za-z0-9._~-]+")
BASELINE_ASSET = r'/assets/baseline/{name}\?v=[0-9]+\.[0-9]+\.[0-9]+"'
# An address under /assets/baseline/ with a ?v= token, as a text match finds it on the page: the path after that
# folder, and the token up to a quote, whitespace, "<", ">" or "#" (check 6).
BASELINE_TOKEN = re.compile(r"""/assets/baseline/([^"'\s<>?#]+)\?v=([^"'\s<>#]*)""")
# The elements the gate never keeps open, with or without "/>" on the start tag, as a browser may close each at once.
VOID = {
    "area", "base", "basefont", "bgsound", "br", "col", "embed", "frame", "hr", "img", "input", "keygen", "link", "meta",
    "param", "source", "track", "wbr",
}
# The start tags HTML5 allows in a head; any other start tag ends it, as text other than whitespace does.
HEAD_TAGS = {"base", "basefont", "bgsound", "link", "meta", "noframes", "noscript", "script", "style", "template", "title"}
HEADINGS = ("h1", "h2", "h3", "h4", "h5", "h6")
# Check 8: each element whose end tag the HTML standard lets a page omit where no more content follows in its parent
# element, with the parents at whose end tag a browser may close it too, so that such a parent's end tag with it left
# open inside is not refused where that parent counts as opened (TABLE_PARTS). A p in a span is not among them: a
# browser may ignore that </span> and keep the span open. An li in an li is: a browser may close the first at the
# second's start tag, while the parser holds the second inside the first, and the list's end tag closes both and is
# not refused.
P_PARENTS = (
    "address", "article", "aside", "blockquote", "caption", "dd", "details", "dialog", "div", "dt", "fieldset",
    "figcaption", "figure", "footer", "form", "header", "hgroup", "li", "main", "nav", "section", "td", "th",
)
IMPLIED_ENDS = {
    "li": ("li", "menu", "ol", "ul"), "dd": ("div", "dl"), "p": P_PARENTS, "rt": ("ruby",), "rp": ("ruby",),
    "optgroup": ("select",), "option": ("datalist", "optgroup", "select"), "tbody": ("table",), "tfoot": ("table",),
    "tr": ("table", "tbody", "tfoot", "thead"), "td": ("tr",), "th": ("tr",),
}
# Check 8: each table part, with the parents in which the parser counts it as opened, where that parent counts as
# opened too. Anywhere else, in a template too, the part does not count as opened, so IMPLIED_ENDS holds nothing
# directly in it. A part whose parent, as the parser
# holds it, is none of them fails itself (table_part_problems).
TABLE_PARTS = {
    "caption": ("table",), "tbody": ("table",), "tfoot": ("table",), "thead": ("table",),
    "tr": ("table", "tbody", "tfoot", "thead"), "td": ("tr",), "th": ("tr",),
}
# Check 8: the elements that the committed page puts directly in an svg. The parser reads "/>" on 1 of them as closing
# it when its parent, as the parser holds it, is an svg; it reads no HTML element as ending an svg, so a <path/> after a
# span in an svg reads as closed too (check 5 refuses every svg but the 2 of the exact switch). It keeps a
# self-closing div or p open, in an svg too.
SVG_SHAPES = ("circle", "path")
# HTML separates class names by ASCII whitespace only; str.split() also splits on U+00A0 and other spaces.
ASCII_WHITESPACE = re.compile(r"[ \t\n\f\r]+")
# Characters that has_visible_text reads as invisible, which a heading might be reduced to, besides the whitespace
# str.strip removes: the zero-width space, non-joiner and joiner (U+200B to U+200D), the zero-width no-break space
# or byte order mark (U+FEFF), the no-break
# space (U+00A0), the word joiner (U+2060), the soft hyphen (U+00AD), and the bidi formatting characters: the marks
# (U+200E, U+200F and U+061C), the embeddings, overrides and their pop (U+202A to U+202E), and the isolates and
# their pop (U+2066 to U+2069). has_visible_text also drops U+0000, which a browser may ignore in body text. The
# bidi formatting characters (BIDI_CONTROLS) can show the letters around them in another order
# (<h1>Chat&#x202E;GPT&#x202C;</h1> may show ChatTPG).
BIDI_CONTROLS = "\u200e\u200f\u061c\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"
ZERO_WIDTH = "\u200b\u200c\u200d\ufeff\u00a0\u2060\u00ad" + BIDI_CONTROLS
# Characters that may show nothing, which has_visible_text also reads as invisible:
# the Default_Ignorable_Code_Point set of DerivedCoreProperties.txt in the
# Unicode Character Database, version 16.0.0 (unicodedata.unidata_version on Python 3.14), other than the characters of
# ZERO_WIDTH, and 2 characters that are not in that set (its file lists 4174 code points, neither among them) but may
# show nothing: the Braille pattern blank (U+2800) and the Khitan small script filler (U+16FE4). Its 13 kinds: the
# combining grapheme joiner (U+034F); the Hangul fillers (U+115F, U+1160, U+3164 and U+FFA0); the Khmer inherent vowels
# (U+17B4 and U+17B5); the Mongolian free variation selectors and vowel separator (U+180B to U+180F); the invisible
# operators (U+2061 to U+2064); the deprecated format characters (U+206A to U+206F); the variation selectors (U+FE00
# to U+FE0F and U+E0100 to U+E01EF); the Khitan small script filler (U+16FE4); the shorthand format controls (U+1BCA0
# to U+1BCA3); the musical symbol format controls (U+1D173 to U+1D17A); the tag characters (U+E0000 to U+E007F); the
# code points that Unicode reserves as default ignorable (U+2065, U+FFF0 to U+FFF8, U+E0080 to U+E00FF and U+E01F0 to
# U+E0FFF); and the Braille pattern blank.
INVISIBLE = "".join(chr(code) for first, last in (
    (0x00AD, 0x00AD), (0x034F, 0x034F), (0x061C, 0x061C), (0x115F, 0x1160), (0x17B4, 0x17B5), (0x180B, 0x180F),
    (0x200B, 0x200F), (0x202A, 0x202E), (0x2060, 0x206F), (0x2800, 0x2800), (0x3164, 0x3164), (0xFE00, 0xFE0F),
    (0xFEFF, 0xFEFF), (0xFFA0, 0xFFA0), (0xFFF0, 0xFFF8), (0x16FE4, 0x16FE4), (0x1BCA0, 0x1BCA3), (0x1D173, 0x1D17A),
    (0xE0000, 0xE0FFF),
) for code in range(first, last + 1) if chr(code) not in ZERO_WIDTH)
# Characters outside those 2 sets that may show nothing, which has_visible_text reads as invisible too: the interlinear
# annotation characters (U+FFF9 to U+FFFB), and each control character (U+0001 to U+001F and U+007F to U+009F) but the
# 4 that HTML reads as whitespace: TAB, LF, FF and CR. U+000B, U+001C to U+001F and U+0085, which str.isspace reads as
# whitespace and HTML does not, are among them.
CONTROLS = "\ufff9\ufffa\ufffb" + "".join(
    chr(code) for code in (*range(0x01, 0x20), *range(0x7F, 0xA0)) if chr(code) not in "\t\n\f\r")
# The characters has_visible_text deletes before it looks for a visible one, as a table for str.translate.
# shown_problems() refuses each of them but the no-break space, which shows as a space, in the text that it reads.
UNSEEN = dict.fromkeys(map(ord, ZERO_WIDTH + INVISIBLE + CONTROLS + "\0"))
# What stands around the content of /install/, as tools/build-site.py builds it (check 1): the body's first
# elements, each a tag and a class it carries (None: any), then the 1 element that the main holds and the 1 element
# that this holds, div.doc, whose content the outline holds (outline_problems).
BODY_OPENING = (("a", "skip"), ("header", "mast"), ("main", None))
MAIN_OPENING = (("div", "wrap"), ("div", "doc"))
# Check 1: the elements that the parser holds open around div.doc, the outermost first, each with exactly the
# attributes and values that tools/build-site.py writes (opening_problems): by another class or attribute on 1 of
# them a stylesheet rule or a browser may hide or move everything that the outline holds.
DOC_ANCESTORS = (
    ("html", {"lang": "en", "class": "site-cleanlanguage"}), ("body", {}), ("main", {"id": "main-content"}),
    ("div", {"class": "wrap"}),
)
# The node lines of the outline: a state, "." for both states of the release record, "p" for the published state
# only and "z" for the placeholder state only, then the depth of the node, with div.doc at 0, then the node.
OUTLINE_NODE = re.compile(r"([.pz]) ((?:0|[1-9][0-9]*) \S.*)")
# The record lines of the outline, in their order, each "! " then its name, a space and its words (load_outline).
OUTLINE_RECORDS = ("form", "kept-ids", "retired-ids", "flat-zip")
# The form of the outline that this gate reads, the words of its "form" record.
OUTLINE_FORM = "1"
# The words of the "flat-zip" record of the outline: "none", or the name of 1 zip file (load_outline,
# row_kind_problems).
FLAT_ZIP = re.compile(r"[A-Za-z0-9._-]+\.zip")
# The zips that site/downloads/ may hold whatever the outline records: the skill zip, the plugin zip and the flat zip
# of a version (row_kind_problems).
HOSTED_ZIP = re.compile(r"cleanlanguage-(?:plugin-|flat-)?" + RELEASE_VERSION.pattern + r"\.zip")
# What a row of the table may offer, as the words of the link in its second cell, each with the address of that
# link; None stands for an address whose path ends in ".zip", which link_problems() holds to the skill zip of the
# release record (row_kind_problems).
ROW_KINDS = {"Skill zip": None, "Skill": None, "Instruction file": "#instruction-file", "Plugin": "#plugin"}
# The name of an assistant's row, the text with which its first cell starts: printable ASCII with no space at either
# end and no 2 spaces together (page_rows).
ROW_NAME = re.compile(r"[!-~]+(?: [!-~]+)*")
# The 3 forms of a tr of the page, in short, as row_kind_problems() gives them for a tr that has none of them
# (page_rows).
ROW_FORMS = ('the head row, the only tr in a thead, with 3 th; a group row, 1 th with colspan="3"; an assistant\'s '
             "row, 3 td, the first of which holds the name as text (printable ASCII, no space at either end, no "
             "2 spaces together) and nothing else, so no span with the class sub. Each of "
             "those th holds text only, and a cell without its end tag holds the cell after it")
# The rows that offer the instruction file while the outline records no flat zip, by their names and in the order of
# the page (row_kind_problems).
FILE_ROWS = ("Gemini", "Microsoft 365 Copilot", "Perplexity")
# The row that carries the id copilot, by its name (id_problems).
COPILOT_ROW = "Microsoft 365 Copilot"
# The id that the first p directly in the first details carries, the target of the rows of FILE_ROWS (id_problems).
FILE_ID = "instruction-file"
# The number of details that the page holds, each in div.doc (fold_problems).
FOLD_COUNT = 2
# The 2 plugin lines, each as the id of its code element and its exact text, in the order of the page
# (plugin_line_problems).
PLUGIN_LINES = (("plugin-add", "/plugin marketplace add jposluns/plugins"),
                ("plugin-get", "/plugin install cleanlanguage@jposluns"))
# The ids of the 2 blocks, the most characters that the first may hold, and the sentence that ends line 3 of the
# second, the only line on which the 2 may differ (block_problems).
BLOCKS = ("say-chat", "say-code")
BLOCK_LIMIT = 1500
PLUGIN_SENTENCE = "Use the CleanLanguage plugin if it is installed; otherwise use the CleanLanguage skill."
# The attributes of the Copy button of each block, as the built page writes them and html.parser reads them, None
# for 1 without a value (block_problems).
BLOCK_BUTTONS = {
    "say-chat": (("class", "copy"), ("type", "button"), ("data-copy", "say-chat"),
                 ("aria-label", "Copy the block for your instructions"), ("hidden", None)),
    "say-code": (("class", "copy"), ("type", "button"), ("data-copy", "say-code"),
                 ("aria-label", "Copy the block for CLAUDE.md or AGENTS.md"), ("hidden", None)),
}
# The 1 shape of the card of a block, in the words of the 2 messages on it; block_problems() compares the tags and
# the attributes of the button.
CARD_SHAPE = ("directly in a pre whose direct elements are exactly code, button, that button with exactly the "
              "attributes that BLOCK_BUTTONS gives the block, each once (class copy, type button, data-copy with the "
              "block's id, its aria-label, and hidden with no value), that pre directly in an li "
              "whose direct elements are exactly h3, p, pre")
# The full instruction file, whose size in KB the page states, and the 2 shorter ones, each with the most characters
# that it may hold, which the page states too (size_problems).
FULL_FILE = "cleanlanguage-instructions.md"
SIZE_LIMITS = (("cleanlanguage-instructions-11k.md", 11000), ("cleanlanguage-instructions-8k.md", 8000))
# The 2 hash commands of the published state, each as the id of its pre and its text, with {zip} for the name of the
# skill zip of the release record (hash_fold_problems). They are the template's words, held here and not run, and not 1
# check in 2 forms: shasum -c checks each line of the checksum file, while the PowerShell line reads the first line that
# its pattern matches, in which each . of the zip's name stands for any character, and its FAILED can also mean, for a
# good zip, a file that is missing or holds no such line. On a file of 2 lines the 2 can disagree; a release build
# writes 1 line.
HASH_COMMANDS = (("check", "shasum -a 256 -c {zip}.sha256"),
                 ("check-windows", "if ((Get-FileHash {zip} -Algorithm SHA256).Hash -eq ((Select-String -Path {zip}.sha256 "
                                   "-Pattern ' {zip}$').Line -split ' ')[0]) {{ '{zip}: OK' }} else {{ '{zip}: FAILED' }}"))
# A run of 64 hexadecimal digits, the form of a SHA-256 value (hash_fold_problems).
SUM_VALUE = re.compile(r"[0-9A-Fa-f]{64}")
# The whitespace that String.prototype.trim() of JavaScript takes from both ends of a text: the white space and the
# line terminators of ECMAScript (copied_text).
JS_SPACE = ("\t\n\v\f\r \u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f"
            "\u205f\u3000\ufeff")
# The words that start, after the path of the page, a problem that 1 of the 10 rules gives only on its 2nd run, on the
# div.doc that check 1 pins alone (doc_view, check_install_page).
DOC_ALONE = "in the div.doc that check 1 pins, read without the rest of the page, "

INLINE_RULE = (
    "the site's own pages must not use inline code (template specification, section 5), and this gate "
    "and tools/check-inline-code.py enforce that rule"
)


def die(message: str) -> None:
    print(f"check-install-page: {message}", file=sys.stderr)
    raise SystemExit(3)


# The names this gate reads from each sibling gate that load_tool() loads.
REUSED_NAMES = {
    "check-inline-code.py": ("inline_code_problems", "UnsupportedPython", "INERT_ELEMENTS"),
    "check-baseline-pin.py": ("load_pin", "Unreadable", "PREFIX"),
    "check-headers.py": ("parse",),
}


@functools.cache
def load_tool(name: str):
    """Load a sibling gate as a module, so this gate applies exactly its logic. The source is read, compiled and
    run as a fresh module, so no cached bytecode stands in for it; a source that is not a regular file, or that cannot
    be read, compiled or run, or that lacks any name REUSED_NAMES lists for it, is a gate it reuses that cannot be
    loaded (exit 3)."""
    path = Path(__file__).resolve().parent / name
    try:
        info = os.lstat(path)
    except OSError as error:
        die(f"tools/{name} could not be read: {error}")
    if not stat.S_ISREG(info.st_mode):
        die(f"tools/{name} is not a regular file")
    try:
        source = path.read_bytes()
    except OSError as error:
        die(f"tools/{name} could not be read: {error}")
    module = types.ModuleType(name.removesuffix(".py").replace("-", "_"))
    module.__file__ = str(path)
    try:
        exec(compile(source, str(path), "exec", dont_inherit=True), module.__dict__)
    except (Exception, SystemExit) as error:
        die(f"tools/{name} could not be loaded: {error!r}")
    for attribute in REUSED_NAMES[name]:
        if not hasattr(module, attribute):
            die(f"tools/{name} defines no {attribute}")
    return module


def inline_code(where: str, text: str) -> list[str]:
    """Check 5: each piece of inline code, read with tools/check-inline-code.py."""
    gate = load_tool("check-inline-code.py")
    try:
        problems = gate.inline_code_problems(text)
    except gate.UnsupportedPython as error:
        die(f"tools/check-inline-code.py {error}")
    return [f"{where} {problem}; {INLINE_RULE}." for problem in problems]


def inert_elements() -> tuple[str, ...]:
    """The elements whose content a browser with scripting on might not render as page elements (noscript, template,
    plaintext, the raw-text and RCDATA elements) or may render only as fallback, only in its control or not at all (the
    other elements of HIDING_ELEMENTS), as tools/check-inline-code.py names them for check 7."""
    return load_tool("check-inline-code.py").INERT_ELEMENTS


# The template's visually-hidden class is .vh (site/assets/baseline/baseline.css). The common name
# visually-hidden is kept although no stylesheet here defines it: an author who adds it means to hide
# the element, and this gate cannot see whether a later stylesheet defines it, so it fails closed.
# The gate also reads 2 classes as hiding on any element: only-dark, on which baseline.css sets display: none
# ("img.only-dark, .only-dark { display: none; }") and sets display: block again only on an img in the dark scheme,
# and skip, to which baseline.css gives an offset (".skip { position: absolute; left: 1rem; top: -4rem; ... }") that
# may put it off-screen until it has focus, depending on its containing block. Classes that the rules of baseline.css
# give display: none, or clip: rect(0 0 0 0) with width: 1px and height: 1px, only as a descendant (.scheme .sun and
# .scheme .moon, th .grp in a table.matrix with data-one-grp, .figure .stack, .figure .wide, .family .cards .cname,
# .family .sig .pre and .post, and img.only-light in the dark scheme) are not listed. Nor is navmenu-panel, which
# baseline.css gives display: none by itself, in print only ("@media print { .navmenu-panel { display: none; } }").
HIDING_CLASSES = ("vh", "visually-hidden", "only-dark", "skip")
# The HTML standard's rendering rules may hide these with no stylesheet: display: none on datalist, rp, script and
# title, and on noscript when scripting is on. The parser here reads each as an element that can hold the checked
# markup or, for script and title, its text (check 5 allows a structured-data block in a script), so
# the gate reads each as hiding itself and everything inside it. A browser may render the content of audio, canvas
# (with scripting on), meter, object (when it loads), progress and video only as fallback, and that of select only in
# its control, so they hide here too, which can refuse more than a browser may hide. Of the other elements that the
# HTML standard's rendering rules may hide, the void elements cannot hold that markup, as the parser never holds 1
# open; the parser holds head open as it holds any element that is not void, and check 1 refuses an element in
# html > head outside HEAD_TAGS (outside_problems); check 5 refuses style, template, noembed and noframes; a popover
# attribute and a dialog without open are tested in is_hiding_element, a details without open in PageParser.
HIDING_ELEMENTS = (
    "datalist", "noscript", "rp", "script", "title", "audio", "canvas", "meter", "object", "progress", "select", "video"
)
# Rule j of check 4: the only elements that may hide (is_hiding_element) in div.doc, each after why the page hides
# it: its tag; its attributes, all of them, each with its value (None: any value); the tag of the element directly
# around it, with an attribute and the value that this element carries (None: none asked); whether it is the last
# thing in that element; and its text, the 1 text that is all that it holds (may_hide).
MAY_HIDE = (
    # Words for a screen reader: the link opens in a new tab.
    ("span", {"class": "vh"}, ("a", "target", "_blank"), True, " (opens in a new tab)"),
    # Words for a screen reader: what the table holds.
    ("caption", {"class": "vh"}, ("table", "class", "where"), False, "What each assistant uses, and its help page"),
    # A Copy button: copy.js of the baseline takes hidden away, so the button shows only where that script runs.
    ("button", {"class": "copy", "type": "button", "data-copy": None, "aria-label": None, "hidden": ""},
     ("pre", None, None), False, "Copy"),
)
# Check 8: the attributes that the page gives an element of each tag, anywhere on it, in either state of the release
# record; a tag not listed carries none there, so it may carry none. Any other attribute on any element of the page
# fails, so a presentation attribute that sizes a box outside the outline (height on an img of the footer, say)
# fails, and so do dir and hidden on any element but those listed. tools/test-install-page.py fails unless this is
# exactly what the committed page, or an element line of the outline, in either release state, gives.
PAGE_ATTRIBUTES = {
    "a": ("aria-current", "aria-label", "class", "href", "id", "rel", "target"),
    "button": ("aria-label", "aria-pressed", "class", "data-copy", "data-scheme-toggle", "hidden", "type"),
    "caption": ("class",),
    "circle": ("cx", "cy", "r"),
    "code": ("aria-label", "id", "role", "tabindex"),
    "div": ("class", "id"),
    "footer": ("class",),
    "h2": ("id",),
    "header": ("class",),
    "html": ("class", "lang"),
    "img": ("alt", "class", "src"),
    "li": ("class", "id"),
    "link": ("href", "rel", "sizes", "type"),
    "main": ("id",),
    "meta": ("charset", "content", "name", "property"),
    "nav": ("aria-label", "class"),
    "p": ("aria-live", "class", "id", "role"),
    "path": ("d",),
    "pre": ("class", "id"),
    "script": ("data-cfasync", "defer", "src", "type"),
    "span": ("aria-hidden", "class"),
    "svg": (
        "aria-hidden", "class", "fill", "focusable", "height", "stroke", "stroke-linecap", "stroke-linejoin",
        "stroke-width", "viewbox", "width",
    ),
    "table": ("class",),
    "tbody": ("id",),
    "th": ("colspan", "id", "scope"),
    "tr": ("id",),
    "ul": ("aria-label", "class", "id"),
}
# Check 8: the tags of every element of the page, in either state of the release record; an element of any other tag
# there fails, shown or hidden, so a marquee, a bdo or a bdi anywhere on it fails. tools/test-install-page.py fails
# unless this is exactly the tags of the elements of the committed page.
PAGE_TAGS = (
    "a", "body", "button", "caption", "circle", "code", "details", "div", "footer", "h1", "h2", "h3", "head",
    "header", "html", "img", "li", "link", "main", "meta", "nav", "p", "path", "pre", "script", "span", "strong",
    "summary", "svg", "table", "tbody", "td", "th", "thead", "title", "tr", "ul",
)
# Checks 6 and 7: the first path segment of every file the committed page loads (each src, each href of a link other
# than the canonical link, and each url() of the 3 stylesheets, read from the stylesheet's address). Every src on the
# page must be a path under 1 of them (check 6). Under a pattern of site/_headers that reaches_page() reads as able to
# match the install page or a path under 1 of them, only the headers and values that INSTALL_HEADERS gives that pattern
# may appear, and a rule of site/_redirects whose source lies under 1 of them passes only as redirect_problems()
# states (check 7). tools/test-install-page.py fails unless this is exactly what the committed tree loads.
LOADED_SEGMENTS = ("assets", "images")
# Check 7: a segment of an exact source of site/_redirects under 1 of LOADED_SEGMENTS (exact_path_problem()).
EXACT_SEGMENT = re.compile(r"[A-Za-z0-9._~-]+")
# Check 7: the files that this gate judges among those that a browser may request from the site's root without a link,
# as it requests /favicon.ico for a page, each named as the whole first segment of a path; a redirect source whose
# first segment, after any https:// and host, is 1 of them, in any letter case, fails (redirect_problems()). It is
# not every such file: a redirect of another, such as /apple-touch-icon.png, which a committed line of
# site/_redirects redirects, is judged as any other rule, a residual that the module docstring names.
REQUESTED_FILES = ("favicon.ico",)
# Check 7: the folder, as a path from the site's root, that holds every destination that a rule of site/_redirects
# whose source lies under 1 of LOADED_SEGMENTS may have (redirect_problems()).
REDIRECT_TARGETS = "assets/baseline/logos/"
# Check 6: the site's icons, as paths from the site's root, the files outside the baseline pin that the page may load:
# the medal above the rail, the 3 tab icons and the touch icon of the head, and the row picture of each of the 6 family
# sites of the footer. tools/test-build-site.py holds their names and bytes, and tools/test-install-page.py fails
# unless this is exactly what the committed page loads from images/.
ICON_FILES = (
    "images/icons/aiqt-medal-row.png",
    "images/icons/auditthis-medal-row.png",
    "images/icons/cleanlanguage-medal-row.png",
    "images/icons/cleanlanguage-medal-tab-16.png",
    "images/icons/cleanlanguage-medal-tab-32.png",
    "images/icons/cleanlanguage-medal-tab-48.png",
    "images/icons/cleanlanguage-medal-touch.png",
    "images/icons/cleanlanguage-medal.webp",
    "images/icons/grclibrary-medal-row.png",
    "images/icons/opfiles-medal-row.png",
    "images/icons/secureconfig-medal-row.png",
)
# Check 10: the server entry points that Cloudflare Pages runs when they are present, and that can redirect, rewrite or
# replace any response: a Pages Function directory at the root of the repository that Pages builds from, and a Worker
# in the output directory, as a file or a directory; and the Wrangler configuration files that Pages reads at that
# root as the project's configuration, which can change what it serves; and a root package.json, whose install
# scripts the build image can run before the build command, and the root files from which it can choose its Python
# (runtime.txt) or install dependencies (requirements.txt, Pipfile and Gemfile) before the build command (an
# inference, not verified). This repository is no longer the Pages source (site-src/README.md), so no Pages build reads
# these here; the gate resolves each from this checkout's root and refuses it. None exists at this commit.
SERVER_ENTRIES = (
    "functions", "site/_worker.js", "wrangler.toml", "wrangler.json", "wrangler.jsonc", "package.json", "runtime.txt",
    "requirements.txt", "Pipfile", "Gemfile",
)
# Check 9: the attributes that name what a meta, link or base element is, in this order; the first of them that an
# element carries, with its value, is the element's key in HEAD_PIN (head_key). sizes stands before rel, so that each
# of the 3 tab icon links has a key of its own.
KEY_ATTRIBUTES = ("charset", "http-equiv", "name", "property", "sizes", "rel")
# Check 9: each meta, link and base element that the committed page carries, by its key, with every attribute it
# carries and that attribute's value; None where the value is free: the page's own text, address and dates, which the
# gate treats as metadata only, and the address of a stylesheet, which check 6 holds to its exact form. Every meta,
# link and base element on the page must carry exactly the attributes of its key's entry, with those values, so
# http-equiv in any value, a base, and any other meta or link fail. tools/test-install-page.py fails unless this holds
# exactly what the committed page carries, with exactly the values that its FREE_HEAD_VALUES leaves free.
HEAD_PIN = {
    ("meta", "charset", "utf-8"): {"charset": "utf-8"},
    ("meta", "name", "viewport"): {"name": "viewport", "content": "width=device-width, initial-scale=1"},
    ("meta", "name", "description"): {"name": "description", "content": None},
    ("meta", "name", "author"): {"name": "author", "content": "Jeff Posluns"},
    ("link", "rel", "canonical"): {"rel": "canonical", "href": None},
    ("meta", "property", "og:type"): {"property": "og:type", "content": "website"},
    ("meta", "property", "og:title"): {"property": "og:title", "content": None},
    ("meta", "property", "og:description"): {"property": "og:description", "content": None},
    ("meta", "property", "og:url"): {"property": "og:url", "content": None},
    ("meta", "property", "og:site_name"): {"property": "og:site_name", "content": "CleanLanguage.ai"},
    ("meta", "property", "og:image"): {
        "property": "og:image", "content": "https://cleanlanguage.ai/images/cleanlanguage-card-2027-01-02.png"},
    ("meta", "property", "og:image:alt"): {
        "property": "og:image:alt",
        "content": "CleanLanguage.ai: Precise, direct, natural AI writing. A skill you install in your AI assistant."},
    ("meta", "property", "article:published_time"): {"property": "article:published_time", "content": None},
    ("meta", "property", "article:modified_time"): {"property": "article:modified_time", "content": None},
    ("meta", "property", "article:author"): {
        "property": "article:author", "content": "https://linkedin.com/in/jposluns"},
    ("meta", "name", "twitter:card"): {"name": "twitter:card", "content": "summary_large_image"},
    ("meta", "name", "twitter:title"): {"name": "twitter:title", "content": None},
    ("meta", "name", "twitter:description"): {"name": "twitter:description", "content": None},
    ("meta", "name", "twitter:image"): {
        "name": "twitter:image", "content": "https://cleanlanguage.ai/images/cleanlanguage-card-2027-01-02.png"},
    ("meta", "name", "twitter:image:alt"): {
        "name": "twitter:image:alt",
        "content": "CleanLanguage.ai: Precise, direct, natural AI writing. A skill you install in your AI assistant."},
    ("link", "sizes", "16x16"): {
        "rel": "icon", "href": "/images/icons/cleanlanguage-medal-tab-16.png", "type": "image/png", "sizes": "16x16"},
    ("link", "sizes", "32x32"): {
        "rel": "icon", "href": "/images/icons/cleanlanguage-medal-tab-32.png", "type": "image/png", "sizes": "32x32"},
    ("link", "sizes", "48x48"): {
        "rel": "icon", "href": "/images/icons/cleanlanguage-medal-tab-48.png", "type": "image/png", "sizes": "48x48"},
    ("link", "rel", "apple-touch-icon"): {
        "rel": "apple-touch-icon", "href": "/images/icons/cleanlanguage-medal-touch.png"},
    ("link", "rel", "stylesheet"): {"rel": "stylesheet", "href": None},
}
# Check 9: a meta, link or base start tag, as a text match finds it, a tag in a comment or in text included.
HEAD_TAG_TEXT = re.compile(r"<(?:meta|link|base)\b[^>]*>", re.I)


def class_names(attrs: dict[str, str]) -> list[str]:
    """The class names of an element, split on ASCII whitespace only (ASCII_WHITESPACE)."""
    return [name for name in ASCII_WHITESPACE.split(attrs.get("class", "")) if name]


def is_hiding_element(tag: str, attrs: dict[str, str]) -> bool:
    classes = class_names(attrs)
    return (
        "hidden" in attrs
        or "inert" in attrs
        or "popover" in attrs
        or attrs.get("aria-hidden", "").lower() == "true"
        or any(name in classes for name in HIDING_CLASSES)
        or tag in HIDING_ELEMENTS
        or (tag == "dialog" and "open" not in attrs)
    )


def has_visible_text(data: str) -> bool:
    return bool(data.translate(UNSEEN).strip())


class PageParser(HTMLParser):
    """Collects the static markup the install page is checked against."""

    def __init__(self, inert_tags: tuple[str, ...] | None = None) -> None:
        super().__init__()
        # The tags read as inert: a tuple, which may be empty, or None to have inert_elements() read them from
        # tools/check-inline-code.py, which it does only at a start tag, a self-closing one included, or a </br>
        # end tag that the parser meets while it holds an element open. They decide only which ids and links
        # count, never which h1 elements count, so main() gives each probe of READING_PROBES the empty tuple,
        # and no probe reads a file.
        self.inert_tags = inert_tags
        self.stack: list[dict] = []
        self.order = 0
        self.id_counts: Counter = Counter()
        # The ids on an element outside every element of INERT_ELEMENTS. Such an element can still read as hidden,
        # so a browser need not render it; check 3 does not ask that it is visible.
        self.id_live: set[str] = set()
        self.retired: list[str] = []
        self.anchors: list[dict] = []
        self.hrefs: list[str] = []
        self.h1: list[dict] = []
        # Each element, in the order of self.order, with the order of the element the parser holds open around it,
        # for the pin of what stands around /install/'s content (check 1).
        self.elements: list[dict] = []
        self.texts: list[tuple[int, int]] = []
        # Each element, as its record of self.elements, and each text, as the string that the parser gives, in the
        # order of the page, with the number of elements that the parser holds open around it (outline_lines).
        self.nodes: list[tuple[int, dict | str]] = []
        self.page_hidden = False
        # The html and body start tags read so far, and each but the first of each that carries an attribute, which
        # a browser may add to the page's own element, an ancestor of every checked element (check 8).
        self.page_tags: Counter = Counter()
        self.later_attrs: list[str] = []
        # Each end tag that closes an open element other than the innermost and 1 of the elements it would close inside
        # it (check 8), unless each is an html, head or body or 1 that IMPLIED_ENDS lets end there (handle_endtag).
        self.misnested: list[str] = []
        # The line of each </p> that the parser meets while it holds no p open: a browser can make an empty p
        # element from such an end tag, which this parser does not read (check 8).
        self.stray: list[int] = []

    def handle_starttag(self, tag: str, attrs_list) -> None:
        # A browser may keep the first of 2 attributes with the same name, so here <p class="vh" class="x"> hides.
        attrs: dict[str, str] = {}
        for k, v in attrs_list:
            attrs.setdefault(k.lower(), v if v is not None else "")
        self.order += 1
        classes = class_names(attrs)
        # The parser closes a heading that is the current node at a heading start tag: <h1><h2>x leaves the h1 empty.
        if tag in HEADINGS and self.stack and self.stack[-1]["tag"] in HEADINGS:
            del self.stack[-1]
        parent = self.stack[-1] if self.stack else None
        # At a table start tag whose nearest enclosing caption, table, td or th, as the parser holds them, is a table,
        # that table and everything the parser holds inside it stop counting as opened (check 8). The search reads
        # through every other element, a template included, so there it marks the outer table too; check 5 refuses a
        # template anyway.
        if tag == "table":
            holder = next((index for index in range(len(self.stack) - 1, -1, -1)
                           if self.stack[index]["tag"] in ("caption", "table", "td", "th")), None)
            if holder is not None and self.stack[holder]["tag"] == "table":
                for frame in self.stack[holder:]:
                    frame["opened"] = False
        hiding = is_hiding_element(tag, attrs) or any(frame["hiding"] for frame in self.stack)
        # Hiding without the closed-details rule: an element whose only hiding is closed details sits in a fold, and
        # handle_data() keeps the text whose only hiding is the 1 closed details around it apart ("folded"), which only
        # shown_problems() reads (rule j of check 4).
        veiled = is_hiding_element(tag, attrs) or any(frame["veiled"] for frame in self.stack)
        # A browser may add the attributes of a later html or body start tag to the page's own html or body element,
        # so a hiding one can hide the whole page, the markup before it included. A browser that honours a frameset
        # start tag may drop the whole body. With either on the page, parse() reads each element, link and h1 as hidden.
        if (tag in ("html", "body") and is_hiding_element(tag, attrs)) or tag == "frameset":
            self.page_hidden = True
        if tag in ("html", "body"):
            self.page_tags[tag] += 1
            if self.page_tags[tag] > 1 and attrs:
                self.later_attrs.append(f"<{tag} {' '.join(attrs)}>")
        # The gate reads a details without open as hiding all its content but its first summary child.
        if parent and parent["closed"]:
            if tag == "summary" and not parent["summary"]:
                parent["summary"] = True
            else:
                hiding = True
        # An id inside an element of INERT_ELEMENTS counts in id_counts but not in id_live, and a link there is not in
        # hrefs: a browser with scripting on might not render that element's content as page elements, or may render
        # it only as fallback, only in its control or not at all.
        inert = any(frame["tag"] in (inert_elements() if self.inert_tags is None else self.inert_tags)
                    for frame in self.stack)
        if "id" in attrs:
            self.id_counts[attrs["id"]] += 1
            if not inert:
                self.id_live.add(attrs["id"])
        for name in RETIRED_ATTRS:
            if name in attrs:
                self.retired.append(f"<{tag} {name}>")
        anchor = None
        if tag == "a":
            # A browser may close an open link when another starts, so later text stops counting for it.
            for frame in self.stack:
                frame["a"] = None
            if not inert:
                self.hrefs.append(attrs.get("href", ""))
            anchor = {"id": attrs.get("id"), "href": attrs.get("href", ""), "hidden": hiding, "order": self.order,
                      "text": False, "chars": ""}
            self.anchors.append(anchor)
        # "attrs" records the names of the element's attributes (check 8), "values" its attributes with their
        # values (check 9), "written" each attribute of the start tag, in its order, None for 1 without a
        # value (outline_lines), "hidden" whether the element reads as hidden, by a closed details too, "text"
        # whether it holds visible text that no element hides, "chars" its text that no element hides, and "folded"
        # the text in it whose only hiding is the 1 closed details around it, which a reader sees once that fold is
        # opened (shown_problems), and "inert" whether it stands inside an element of INERT_ELEMENTS (doc_view).
        self.elements.append(
            {"tag": tag, "classes": classes, "id": attrs.get("id"), "hidden": hiding, "order": self.order,
             "parent": parent["order"] if parent else None, "text": False, "chars": "",
             "attrs": tuple(attrs), "values": attrs, "folded": "", "inert": inert,
             "written": tuple((k.lower(), v) for k, v in attrs_list)}
        )
        self.nodes.append((len(self.stack), self.elements[-1]))
        heading = None
        if tag == "h1":
            heading = {"hidden": hiding, "text": False, "chars": ""}
            self.h1.append(heading)
        if tag not in VOID:
            closed = tag == "details" and "open" not in attrs
            self.stack.append(
                {"tag": tag, "hiding": hiding, "veiled": veiled, "order": self.order, "closed": closed,
                 "summary": False, "h1": heading, "a": anchor,
                 "element": self.elements[-1],
                 "opened": tag not in TABLE_PARTS or (parent is not None and parent["opened"]
                                                      and parent["tag"] in TABLE_PARTS[tag])}
            )

    def handle_startendtag(self, tag: str, attrs_list) -> None:
        # A browser may ignore the "/" of "/>" on an element that is not void, so here <div hidden/> stays open and
        # hides what follows, as <div hidden> does. A void element never goes on the stack, so it needs no end tag.
        in_svg = bool(self.stack) and self.stack[-1]["tag"] == "svg"
        self.handle_starttag(tag, attrs_list)
        # The parser closes <svg/> at once, so what follows is not in it, and so too a shape (SVG_SHAPES) whose parent,
        # as it holds it, is an svg; a self-closing div or p stays open, in an svg too.
        if tag == "svg" or (in_svg and tag in SVG_SHAPES):
            self.stack.pop()

    def handle_endtag(self, tag: str) -> None:
        # A browser may read </br> as <br>, so the gate reads it as a br.
        if tag == "br":
            self.handle_starttag("br", [])
            return
        # The parser closes the innermost open heading at any heading end tag: </h2> closes an open h1.
        names = HEADINGS if tag in HEADINGS else (tag,)
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i]["tag"] in names:
                # Here an end tag closes every element opened inside its own; a browser can instead ignore it, keep
                # 1 of those open or reopen 1 later, so check 8 refuses such an end tag, as tools/build-site.py does. A
                # browser might open no second html, head or body element, so those this parser opens do not count, nor
                # does an element whose end tag a page may omit where its parent, as the parser holds it, ends here,
                # is 1 that IMPLIED_ENDS names for it and counts as opened (TABLE_PARTS).
                inside = [frame["tag"] for parent, frame in zip(self.stack[i:], self.stack[i + 1:])
                          if frame["tag"] not in ("html", "head", "body")
                          and not (parent["opened"] and parent["tag"] in IMPLIED_ENDS.get(frame["tag"], ()))]
                if inside:
                    self.misnested.append(f"</{tag}> closes <{self.stack[i]['tag']}> with <{inside[0]}> open inside it")
                del self.stack[i:]
                break
        else:
            # No open element has that name, so the parser reads nothing here; a browser can make an empty p element
            # from a </p> there, so check 8 refuses it.
            if tag == "p":
                self.stray.append(self.getpos()[0])

    def handle_data(self, data: str) -> None:
        # Text counts for the h1, the innermost open link and every open element only when no element around it
        # hides it: a hiding element (by itself or an ancestor) or a details without open, whose text outside its
        # first summary the gate reads as hidden. Each of them keeps that text ("chars"), which shown_problems()
        # reads.
        heading = next((frame["h1"] for frame in reversed(self.stack) if frame["h1"] is not None), None)
        anchor = next((frame["a"] for frame in reversed(self.stack) if frame["a"] is not None), None)
        hidden = bool(self.stack) and (self.stack[-1]["hiding"] or self.stack[-1]["closed"])
        if not hidden:
            for record in (heading, anchor, *(frame["element"] for frame in self.stack)):
                if record is not None:
                    record["chars"] += data
        # Text other than whitespace that sits directly in an element, or outside every element (None), shown or
        # hidden, with the order of the last start tag before it, for the pin of what stands around /install/'s
        # content; every text, whitespace included, for the outline (self.nodes); and visible text counts for every
        # open element.
        self.nodes.append((len(self.stack), data))
        if data.strip(" \t\n\f\r"):
            self.texts.append((self.stack[-1]["order"] if self.stack else None, self.order))
        if not hidden and has_visible_text(data):
            for record in (heading, anchor, *(frame["element"] for frame in self.stack)):
                if record is not None:
                    record["text"] = True
        elif hidden and not self.stack[-1]["veiled"] and sum(frame["closed"] for frame in self.stack) == 1:
            # Text whose only hiding is the 1 closed details around it sits in an openable fold: every open element
            # keeps it apart ("folded"), for shown_problems(). Text
            # in a closed details inside another is not kept: outside the first summary of the inner details it stays
            # hidden when the outer one is opened. A reader then sees the text of that first summary, and the gate
            # does not keep it either, failing closed. Kept
            # text counts as visible text ("text") for nothing.
            for frame in self.stack:
                frame["element"]["folded"] += data


class LoadScan(HTMLParser):
    """Check 6: where each <script> and stylesheet <link> element starts, which of them start outside the
    page's head, which start inside an element of INERT_ELEMENTS (inert_elements()), and each tag that repeats an
    attribute. The head is html > head with no other open element, so a load inside such an element never counts as
    in it, nor as the load of copy.js. Not a full HTML5 tree builder; the committed page rests on build-site.py
    --check and the generator's validator."""

    def __init__(self, text: str) -> None:
        super().__init__()
        self.lines = [0] + [match.end() for match in re.finditer("\n", text)]
        self.scripts: list[tuple[int, dict[str, str], str]] = []
        self.sheets: list[tuple[int, dict[str, str], str]] = []
        self.repeats: list[str] = []
        # The open elements, and the head or body elements opened so far: the page's head is html > head,
        # the first of them, until the head ends where HTML5 ends it.
        self.stack: list[str] = []
        self.heads = 0
        self.head_ended = False
        self.outside_head: set[int] = set()
        self.inert: set[int] = set()

    def handle_starttag(self, tag: str, attrs_list) -> None:
        attrs = {k.lower(): (v if v is not None else "") for k, v in attrs_list}
        line, column = self.getpos()
        element = (self.lines[line - 1] + column, attrs, self.get_starttag_text() or "")
        if len(attrs) != len(attrs_list):
            # A browser may read the first of 2 attributes with the same name, and these dicts read the last.
            self.repeats.append(element[2])
        if tag in ("head", "body"):
            self.heads += 1
        if tag not in HEAD_TAGS and tag not in ("html", "head"):
            self.head_ended = True
        if tag in ("script", "link") and (self.stack != ["html", "head"] or self.heads != 1 or self.head_ended):
            self.outside_head.add(element[0])
        if any(name in inert_elements() for name in self.stack):
            self.inert.add(element[0])
        if tag not in VOID:
            self.stack.append(tag)
        if tag == "script":
            self.scripts.append(element)
        elif tag == "link" and "stylesheet" in attrs.get("rel", "").lower().split():
            self.sheets.append(element)

    def handle_startendtag(self, tag: str, attrs_list) -> None:
        # A browser may honour the slash in foreign content, in <svg> or <math>; here it closes an svg and every
        # element in an svg, and any other element that is not void stays open, in <math> too, where this reading
        # fails closed (check 6).
        foreign = tag == "svg" or "svg" in self.stack
        self.handle_starttag(tag, attrs_list)
        if tag not in VOID and foreign:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("body", "html", "br"):
            # HTML5 ends the head at each of these end tags (</br> reads as <br>).
            self.head_ended = True
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data: str) -> None:
        if data.strip(" \t\n\f\r") and self.stack in ([], ["html"], ["html", "head"]):
            # Text other than whitespace in or before the head ends it (HTML5).
            self.head_ended = True


def parse(text: str, inert_tags: tuple[str, ...] | None = None) -> PageParser:
    parser = PageParser(inert_tags)
    parser.feed(text)
    parser.close()
    if parser.page_hidden:
        for record in parser.anchors + parser.h1 + parser.elements:
            record["hidden"] = True
    return parser


def common_checks(where: str, text: str, parser: PageParser) -> list[str]:
    """Checks 2, 3 (duplicates), 5 and 6, check 8's pins of the tags and attributes of the page (PAGE_TAGS,
    PAGE_ATTRIBUTES) and its refusals of a page without the doctype, of an end tag that closes an element other than
    the innermost, of a </p> where no p is open, of a later html or body start tag with attributes and of a table
    part in a parent that TABLE_PARTS does not name for it, and check 9 (HEAD_PIN), which hold on the page."""
    problems: list[str] = []
    for carrier in parser.retired:
        problems.append(f"{where}: the retired selector attribute appears on {carrier}; this site no longer uses select.js.")
    for dup_id, count in sorted(parser.id_counts.items()):
        if count > 1:
            problems.append(f'{where}: the id "{dup_id}" appears {count} times.')
    problems += inline_code(where, text)
    # Without the doctype a browser may match class names without regard to case, so .DOC could match div.doc.
    if not text.startswith(DOCTYPE):
        problems.append(f"{where}: the page does not begin with <!doctype html> on its own line, as tools/build-site.py "
                        "writes it.")
    for closure in parser.misnested:
        problems.append(f"{where}: {closure}; a browser may keep that element open, reopen it or ignore the end tag, "
                        "so what it hides may not be what this gate reads, and tools/build-site.py refuses it too, "
                        "unless a self-closing tag in an svg opened that element.")
    for line in parser.stray:
        problems.append(f"{where}: </p> on line {line} closes no open p, as the parser holds them; a browser can make "
                        "an empty p element from such an end tag, which this gate does not read.")
    loads = LoadScan(text)
    loads.feed(text)
    loads.close()
    for tag in loads.repeats:
        problems.append(f"{where}: {tag} carries an attribute twice; a browser may read the first, and this gate's "
                        "load check the last.")
    for name in ("fonts.css", "palettes.css", "baseline.css"):
        sheet = re.compile(r'<link rel="stylesheet" href="' + BASELINE_ASSET.format(name=re.escape(name)))
        if not any(sheet.match(text, at) for at, _, _ in loads.sheets):
            problems.append(f'{where}: no stylesheet link starts <link rel="stylesheet" href="/assets/baseline/{name}'
                            '?v=X.Y.Z", the only form in which this gate reads that file as loaded.')
    # The site has no stylesheet of its own, whose rules the rule pin would not read: the text match also finds its
    # address in a comment, in text or in another attribute, and the file is refused wherever the page stands.
    if OWN_SHEET.search(text):
        problems.append(f"{where}: the text of the page holds assets/site.css, the address of a stylesheet of the "
                        "site's own (OWN_SHEET); the site has none, and the rule pin reads only the 3 baseline "
                        "stylesheets.")
    if os.path.lexists(REPO_ROOT / "site" / "assets" / "site.css"):
        problems.append("site/assets/site.css exists; the site has no stylesheet of its own, and "
                        "tools/build-site.py writes that file and links it on every page where "
                        "site-src/assets/site.css exists.")
    scheme_tags = [at for at, _, _ in loads.scripts if SCHEME_TAG.match(text, at)]
    deferred = []
    for at, attrs, tag in loads.scripts:
        if "src" not in attrs or at in scheme_tags:
            continue
        name = DEFERRED_TAG.match(text, at)
        if name is None or name.group(1) not in ALLOWED_SCRIPTS:
            problems.append(
                f'{where}: {tag} is not, with its end tag, exactly <script src="/assets/baseline/NAME?v=X.Y.Z" defer>'
                f"</script> for 1 of the baseline scripts this site uses ({', '.join(ALLOWED_SCRIPTS)})."
            )
        elif at not in loads.inert:
            deferred.append(name.group(1))
    if "copy.js" not in deferred:
        problems.append(
            f'{where}: no script tag outside every element of INERT_ELEMENTS is written as <script '
            'src="/assets/baseline/copy.js?v=X.Y.Z" defer></script>, the only form in which this gate reads copy.js '
            "as loaded."
        )
    # The text match also finds a tag that the parser reads as a comment or as text.
    for match in re.finditer(r"<script\b[^>]*\bsrc=[^>]*>", text):
        if SCHEME_TAG.match(text, match.start()):
            continue
        tag = match.group(0)
        name = re.search(r'src="/assets/baseline/([a-z]+\.js)\?v=[0-9]+\.[0-9]+\.[0-9]+"', tag)
        if name is None or name.group(1) not in ALLOWED_SCRIPTS or not tag.endswith(" defer>"):
            problems.append(
                f'{where}: {tag} is not, with its end tag, exactly <script src="/assets/baseline/NAME?v=X.Y.Z" defer>'
                f"</script> for 1 of the baseline scripts this site uses ({', '.join(ALLOWED_SCRIPTS)})."
            )
    first_sheet = min((at for at, _, _ in loads.sheets), default=-1)
    if len(scheme_tags) != 1:
        problems.append(
            f'{where}: the page holds {len(scheme_tags)} script tags written as <script data-cfasync="false" '
            'src="/assets/baseline/scheme.js?v=X.Y.Z"></script>; exactly 1 is required.'
        )
    elif first_sheet == -1 or scheme_tags[0] > first_sheet:
        problems.append(f"{where}: the scheme.js tag does not come before the first stylesheet link, or the page has "
                        "none.")
    elif scheme_tags[0] in loads.outside_head or any(at in loads.outside_head for at, _, _ in loads.sheets):
        problems.append(f"{where}: the scheme.js tag or a stylesheet link starts outside <head>.")
    # Every stylesheet is 1 of the 3 the rule pin reads; the text match also finds a tag in a comment or in text.
    sheet_tags = [tag for _, _, tag in loads.sheets]
    sheet_tags += [match.group(0) for match in re.finditer(r"<link\b[^>]*>", text, re.I)
                   if "stylesheet" in match.group(0).lower()]
    for tag in dict.fromkeys(sheet_tags):
        if not SHEET_TAG.fullmatch(tag):
            problems.append(f'{where}: {tag} is not written as <link rel="stylesheet" href="ADDRESS"> with the address '
                            "of 1 of the only stylesheets that the rule pin reads: fonts.css, palettes.css or "
                            "baseline.css from /assets/baseline/ with a ?v=X.Y.Z token.")
    if len(loads.sheets) != 3:
        problems.append(f"{where}: the page holds {len(loads.sheets)} stylesheet links, not 3, 1 for each stylesheet "
                        "that the rule pin reads.")
    # Each ?v= token of an address under /assets/baseline/ is the pinned baseline version, so a further 0 at its end fails.
    for name, token in dict.fromkeys(BASELINE_TOKEN.findall(text)):
        if token != pinned_version():
            problems.append(f"{where}: /assets/baseline/{name} carries the token ?v={token}, not ?v={pinned_version()}, "
                            "the baseline version that tools/check-baseline-pin.py reads from .baseline/pin.toml.")
    # Check 8: a browser may add the attributes of a later html or body start tag to the page's own element.
    for tag in parser.later_attrs:
        problems.append(f"{where}: a later html or body start tag carries attributes ({tag}), which a browser may add "
                        "to the page's own element, around every checked element.")
    problems += page_attribute_problems(where, parser) + table_part_problems(where, parser)
    return problems + head_problems(where, text, parser)


@functools.cache
def pinned_files() -> frozenset[str]:
    """Check 6: the paths under assets/baseline/ that tools/check-baseline-pin.py pins in .baseline/pin.toml, from the
    site's root without its leading "/", read with that gate's own load_pin()."""
    tool = load_tool("check-baseline-pin.py")
    try:
        _, files = tool.load_pin(REPO_ROOT)
    except tool.Unreadable as error:
        die(f"tools/check-baseline-pin.py could not read the baseline pin: {error}")
    return frozenset(path for path in files if path.startswith(tool.PREFIX))


@functools.cache
def pinned_version() -> str:
    """Check 6: the baseline version that tools/check-baseline-pin.py pins in .baseline/pin.toml, read with that
    gate's own load_pin()."""
    tool = load_tool("check-baseline-pin.py")
    try:
        version, _ = tool.load_pin(REPO_ROOT)
    except tool.Unreadable as error:
        die(f"tools/check-baseline-pin.py could not read the baseline pin: {error}")
    return version


def load_path(target: str) -> str | None:
    """Check 6: the path of a load target from the site's root, without its leading "/", its query or its fragment;
    None unless that path is empty, or starts with "/" and each of its segments is LITERAL_SEGMENT and neither "."
    nor "..", so a target that a browser may resolve elsewhere (/assets/../images/a.png, assets/a.svg or
    //host/a.svg) has none."""
    path = re.split(r"[?#]", target, maxsplit=1)[0]
    segments = path.split("/")
    if segments[0] or not all(LITERAL_SEGMENT.fullmatch(name) and name not in (".", "..") for name in segments[1:]):
        return None
    return path[1:]


def page_attribute_problems(where: str, parser: PageParser) -> list[str]:
    """Check 8: each element of the page, checked or not, of a tag outside PAGE_TAGS, and each attribute that 1 carries
    outside PAGE_ATTRIBUTES; and check 6: each src that is not a path under 1 of LOADED_SEGMENTS, and each src and each
    href of a link other than the canonical link whose load_path is neither 1 of pinned_files nor 1 of ICON_FILES."""
    problems: dict[str, None] = {}
    for element in parser.elements:
        tag = ("an " if element["tag"][:1] in "aeiou" else "a ") + element["tag"]
        if element["tag"] not in PAGE_TAGS:
            problems[f"{where}: the page holds {tag}, a tag that the committed page does not use (PAGE_TAGS); by a tag "
                     "outside that list a browser may hide, scroll, reorder or move what it holds."] = None
        targets = [element["values"].get("src")]
        if element["tag"] == "link" and element["values"].get("rel") != "canonical":
            targets.append(element["values"].get("href"))
        for target in targets:
            if target is not None and load_path(target) not in pinned_files() and load_path(target) not in ICON_FILES:
                problems[f"{where}: {tag} may load {target!r}, which is not 1 of the files tools/check-baseline-pin.py "
                         "pins or 1 of the site's icons (ICON_FILES), read as a path from the site's root with no . or "
                         ".. segment (load_path); no check here reads what another file holds."] = None
        for name in element["attrs"]:
            if name not in PAGE_ATTRIBUTES.get(element["tag"], ()):
                problems[f"{where}: {tag} carries the attribute {name!r}, which the committed page gives no "
                         f"{element['tag']} (PAGE_ATTRIBUTES); by an attribute outside that list a browser may hide, "
                         "size or move the element or what is near it."] = None
        src = element["values"].get("src")
        if src is not None and (not src.startswith("/") or path_segment(src).lower() not in LOADED_SEGMENTS):
            problems[f"{where}: {tag} may load {src!r}, which is not under /{'/, /'.join(LOADED_SEGMENTS)}/ "
                     "(LOADED_SEGMENTS), where check 7 refuses each header but those of INSTALL_HEADERS and every "
                     "redirect rule but 1 that sends an exact, unoccupied source to a pinned logo with the status "
                     "301."] = None
    return list(problems)


def table_part_problems(where: str, parser: PageParser) -> list[str]:
    """Check 8: each table part (TABLE_PARTS), anywhere on the page, shown or hidden, whose parent, as the parser
    holds it, is none that TABLE_PARTS names for it, a part outside every element included: 1 problem for each, which
    names the part by its start tag, and that parent."""
    by_order = {element["order"]: element for element in parser.elements}
    problems: list[str] = []
    for element in parser.elements:
        around = by_order[element["parent"]]["tag"] if element["parent"] is not None else None
        if element["tag"] in TABLE_PARTS and around not in TABLE_PARTS[element["tag"]]:
            written = "".join(f" {name}" if value is None else f" {name}={json.dumps(value)}"
                              for name, value in element["written"])
            problems.append(f"{where}: <{element['tag']}{written}> is a table part whose parent, as the parser holds "
                            f"it, is {'no element' if around is None else f'<{around}>'}, not 1 of "
                            f"{', '.join(TABLE_PARTS[element['tag']])} (TABLE_PARTS); there a browser may drop that "
                            "start tag, with its attributes, or build another tree than this gate reads.")
    return problems


def head_key(tag: str, values: dict[str, str]) -> tuple[str, str | None, str | None]:
    """Check 9: the key of a meta, link or base element in HEAD_PIN: its tag, and the first of KEY_ATTRIBUTES that it
    carries, with that attribute's value (None and None if it carries none)."""
    name = next((name for name in KEY_ATTRIBUTES if name in values), None)
    return (tag, name, values[name] if name else None)


class TagReader(HTMLParser):
    """Check 9: the start tags of a fragment, each with its attributes, the first of 2 with the same name counting."""

    def __init__(self) -> None:
        super().__init__()
        self.tags: list[tuple[str, dict[str, str]]] = []

    def handle_starttag(self, tag: str, attrs_list) -> None:
        attrs: dict[str, str] = {}
        for k, v in attrs_list:
            attrs.setdefault(k.lower(), v if v is not None else "")
        self.tags.append((tag, attrs))

    def handle_startendtag(self, tag: str, attrs_list) -> None:
        self.handle_starttag(tag, attrs_list)


def head_problems(where: str, text: str, parser: PageParser) -> list[str]:
    """Check 9: each meta, link and base element on the page, at any depth, shown or hidden, and each start tag that
    TagReader reads in a text match of HEAD_TAG_TEXT, a match in a comment or in text included, that does not carry
    exactly the attributes of its key's entry in HEAD_PIN, with the values that entry gives."""
    tags = [(element["tag"], element["values"]) for element in parser.elements
            if element["tag"] in ("meta", "link", "base")]
    for match in HEAD_TAG_TEXT.finditer(text):
        reader = TagReader()
        reader.feed(match.group(0))
        reader.close()
        tags += reader.tags
    problems: dict[str, None] = {}
    for tag, values in tags:
        pinned = HEAD_PIN.get(head_key(tag, values))
        if pinned is None or set(values) != set(pinned) or any(
                value is not None and values[name] != value for name, value in pinned.items()):
            shown = "".join(f' {name}="{value}"' for name, value in values.items())
            problems[f"{where}: <{tag}{shown}> is not 1 of the meta, link and base elements that the committed page "
                     "carries, with their attributes and values (HEAD_PIN); an element outside that pin may send the "
                     "reader away from the page, replace its content or hide it."] = None
    return list(problems)


def fold(path: str) -> str:
    """Check 7: a path as the redirect reading compares it, in any letter case."""
    return path.lower()


def redirect_break(char: str) -> bool:
    """Check 7: whether site/_redirects may not hold a character, as tools/check-headers.py holds site/_headers but
    with no carriage return allowed before a line feed: a control character (U+0000 to U+001F and U+007F to U+009F)
    other than the line feed, every carriage return included,
    U+2028, U+2029, a byte order mark, or whitespace other than the space and the line feed. str.splitlines() ends a
    line, and str.split() a field, at some of these, and this gate does not know how Cloudflare Pages reads each, so
    each fails closed."""
    code = ord(char)
    return char != "\n" and (code < 0x20 or 0x7F <= code <= 0x9F or code in (0x2028, 0x2029, 0xFEFF)
                             or (char.isspace() and char != " "))


def exact_path_problem(source: str) -> str | None:
    """Check 7: why a source of site/_redirects is not an exact path (None if it is 1): it starts with "/", so it
    carries no scheme or host, and each of its segments is EXACT_SEGMENT and neither "." nor "..", so it holds no *, no
    splat, no : placeholder, no %, ?, # or backslash, no empty segment and no trailing "/"."""
    if not source.startswith("/"):
        return "it does not start with /, so it can carry a scheme and a host"
    for segment in source.split("/")[1:]:
        if not segment:
            return "it has an empty segment or a trailing /"
        if segment in (".", ".."):
            return f'it has the segment "{segment}"'
        if not EXACT_SEGMENT.fullmatch(segment):
            return (f"its segment {segment} holds a character other than ASCII letters, digits, ., _, ~ and -, such as "
                    "*, a : placeholder, %, ?, # or a backslash")
    return None


def list_folder(folder: Path) -> list[os.DirEntry]:
    """Check 7: the entries of a folder; an OSError passes through, so a folder that cannot be listed is named."""
    with os.scandir(folder) as entries:
        return list(entries)


def occupied(source: str) -> tuple[str | None, str | None]:
    """Check 7: what under site/ occupies an exact source, compared in any letter case: an entry at its path, as a
    file, a folder or a link, or a page there that Pages serves without its .html or .htm; or an entry at a leading
    part of its path that is not a folder (a file or a link). It returns the entry found and the folder that could not
    be listed, each None if there is none."""
    segments = source.split("/")[1:]
    folders = [REPO_ROOT / "site"]
    for depth, segment in enumerate(segments):
        last = depth == len(segments) - 1
        names = {fold(segment)} | ({fold(segment) + ".html", fold(segment) + ".htm"} if last else set())
        found: list[Path] = []
        for folder in folders:
            try:
                entries = list_folder(folder)
            except OSError as error:
                return None, f"the folder {folder.relative_to(REPO_ROOT)} could not be listed: {error}"
            for entry in entries:
                if fold(entry.name) not in names:
                    continue
                if last or not entry.is_dir(follow_symlinks=False):
                    return str(Path(entry.path).relative_to(REPO_ROOT)), None
                found.append(Path(entry.path))
        if not found:
            return None, None
        folders = found
    return None, None


def target_problem(fields: list[str]) -> str | None:
    """Check 7: why a rule of site/_redirects, its fields after the source, does not send its source to a pinned logo
    (None if it does): it has exactly 2 fields after its source, a destination and the status 301; and its destination
    is "/" and a path that load_path() reads, as written, so it carries no scheme, host, query or fragment, under
    REDIRECT_TARGETS, and 1 of pinned_files()."""
    if len(fields) != 3:
        return f"the number of its fields after its source is {len(fields) - 1}, not 2"
    destination, status = fields[1], fields[2]
    if status != "301":
        return f"its status is {status}, not 301"
    target = load_path(destination)
    if target is None or destination != "/" + target:
        return (f"its destination {destination} is not a path from the site's root, as load_path() reads it, with no "
                "query or fragment")
    if not target.startswith(REDIRECT_TARGETS):
        return f"its destination {destination} is not under /{REDIRECT_TARGETS}"
    if target not in pinned_files():
        return f"its destination {destination} is not 1 of the files that tools/check-baseline-pin.py pins"
    return None


def redirect_problems(redirects: str) -> list[str]:
    """Check 7: each line of site/_redirects that holds a character that redirect_break() refuses; each rule whose
    source fails, whatever its destination and status, when reaches_install reads it as able to match the install page,
    unless the whole rule, fields and all, is 1 of INSTALL_REDIRECTS, the 301 of a folded family page in 1 of its 2
    spellings, not yet seen (so a rewrite of 1 of the 10, an 11th rule into /install/ and a duplicate fail); each rule
    of INSTALL_REDIRECTS that the file does not hold, so each of the 10 is required exactly once (every moved page
    path gets a 301 kept
    indefinitely); each other rule whose destination reaches_install reads, failing closed, as able to reach the
    install page or a path under it, in any spelling (no trailing slash, a fragment or a query, a subpath, a 200
    rewrite of a path under it, a full URL on a host, another letter case and a double slash among them), so no
    other rule sends any source into /install/, and none to "/" or to a bare address on another host, whose path has
    no first segment, so that reaches_install refuses it; each other rule whose destination dot_segment() reads as
    holding a
    dot segment, "." or "..", with each placeholder taken out of a segment first, whatever path the destination
    would resolve to; a rule whose source's first segment is 1 of REQUESTED_FILES or
    LOADED_SEGMENTS is judged by the source readings here and never by these 2 destination readings: the first is
    refused whatever its destination, and the second passes only as stated below, where target_problem() reads its
    destination; and each rule whose source's first segment, after any https:// and host, is 1 of REQUESTED_FILES
    in any letter case. A rule whose
    source's first segment is 1 of LOADED_SEGMENTS, in any letter case, passes only when its source is an exact path
    (exact_path_problem()), nothing under site/ occupies it (occupied()) and target_problem() finds nothing; it fails
    otherwise. A rule whose source's first segment is none of these, and whose destination neither reads as able to
    reach /install/ nor holds a dot segment, is not judged further. The lines end only at a line feed or at the end
    of the file."""
    problems: list[str] = []
    seen: list[tuple[str, str, str]] = []
    reach = ("which this gate reads, failing closed, as able to match the install page or a file the page loads; a "
             "rule that matches such a path can send the reader away from the page or serve other content.")
    for number, line in enumerate(redirects.split("\n"), 1):
        for char in dict.fromkeys(char for char in line if redirect_break(char)):
            problems.append(f"site/_redirects line {number} holds the character U+{ord(char):04X}; a line of "
                            "site/_redirects may hold no control character, line or paragraph separator, byte order "
                            "mark or whitespace but the space, and ends only at a line feed or at the end of the file, "
                            "so that this gate reads its lines and fields as Cloudflare Pages may read them.")
        fields = line.split()
        if not fields or fields[0].startswith("#"):
            continue
        source = fields[0]
        head = f"site/_redirects line {number} has the source {source}, "
        if reaches_install(source):
            rule = tuple(fields)
            if rule in INSTALL_REDIRECTS and rule not in seen:
                # The 301 of a folded family page, its fields as INSTALL_REDIRECTS gives them, exactly once each.
                seen.append(rule)
                continue
            problems.append(head + reach + " Only the 301 of each folded family page passes, with the fields "
                            '"/install/<family> /install/ 301" or "/install/<family>/ /install/ 301" and each exactly '
                            "once (INSTALL_REDIRECTS).")
            continue
        requested = fold(path_segment(source))
        if requested in REQUESTED_FILES:
            problems.append(head + f"which this gate reads, failing closed, as able to match /{requested}, a file "
                            "that a browser may request from the site's root without a link for any page, the "
                            "install page included; a rule that matches it can send the browser elsewhere or serve "
                            "other content there.")
            continue
        if fold(path_segment(source)) not in LOADED_SEGMENTS:
            if len(fields) >= 2 and reaches_install(fields[1]):
                # The source does not reach the install page, so only the destination field sends the reader there.
                # The reading above refuses every rule whose source's first segment is 1 of REQUESTED_FILES,
                # whatever its destination. A rule whose source's first segment is 1 of LOADED_SEGMENTS is refused
                # below, before its destination is read, when its source is not an exact path; otherwise
                # target_problem() below reads its destination, which passes only to a pinned file.
                problems.append(head + f"and the destination {fields[1]}, which this gate reads, failing closed, as "
                                "able to reach the install page or a path under it; only the 301 of each folded "
                                "family page may send a source there, with the fields "
                                '"/install/<family> /install/ 301" or "/install/<family>/ /install/ 301" '
                                "(INSTALL_REDIRECTS), so that no other rule sends any source into /install/ in any "
                                "spelling.")
            if len(fields) >= 2 and dot_segment(fields[1]):
                problems.append(head + f"and the destination {fields[1]}, which holds a dot segment, \".\" or "
                                "\"..\", as dot_segment() reads it, with each placeholder such as :splat taken out "
                                "of a segment first, since a placeholder may stand for an empty text; this gate "
                                "refuses a destination with a dot segment instead of resolving the segment.")
            continue
        inexact = exact_path_problem(source)
        if inexact:
            problems.append(head + reach + f" Under a loaded segment only an exact path passes, and {inexact}.")
            continue
        why = target_problem(fields)
        if why:
            problems.append(head + reach + f" Under a loaded segment a rule passes only when it sends its source with "
                            f"the status 301 to a file under /{REDIRECT_TARGETS} that tools/check-baseline-pin.py pins, "
                            f"and {why}.")
            continue
        entry, unlisted = occupied(source)
        if unlisted:
            problems.append(head + f"which could not be evaluated: {unlisted}. A source under a loaded segment passes "
                            "only when every folder on its path can be listed.")
        elif entry is not None:
            problems.append(head + f"at or above which {entry} exists, compared in any letter case; under a loaded "
                            "segment only a path that no file, folder or link of the tree occupies, and that lies "
                            "beneath no file, passes, so that a rule there does not hide or replace a file of the "
                            "site.")
    for rule in INSTALL_REDIRECTS:
        if rule not in seen:
            problems.append(f'site/_redirects does not hold "{" ".join(rule)}", the 301 of a folded family page; '
                            "every moved page path gets a 301 kept indefinitely (the migration rules), so each rule "
                            "of INSTALL_REDIRECTS must appear exactly once.")
    return problems


def server_entry_problems() -> list[str]:
    """Check 10: each of SERVER_ENTRIES that exists, as a file, a directory or a link."""
    return [f"{name} exists; Cloudflare Pages may run it, or read it as the project's configuration or, by an "
            "inference not verified here, before the build command, and so may change what Pages serves at the install "
            "page or for a file the page loads, which no check here reads."
            for name in SERVER_ENTRIES if (REPO_ROOT / name).exists() or (REPO_ROOT / name).is_symlink()]


def outside_problems(where: str, parser: PageParser) -> list[str]:
    """Check 1: each element or text that a browser can move into the body, above its first element: an element,
    other than html, outside every element; an
    element directly in such an html other than a head or a body; an element at any depth in that head outside
    HEAD_TAGS; and text other than whitespace outside every element, directly in that html or that head, or in an
    element in that head other than title, script or style. Each is refused, shown or hidden; a browser may move an
    element of HEAD_TAGS between the head and the body back into the head, so there this can refuse more."""
    html = {element["order"] for element in parser.elements if element["parent"] is None and element["tag"] == "html"}
    head = {element["order"] for element in parser.elements if element["parent"] in html and element["tag"] == "head"}
    raw: set[int] = set()
    names = []
    for element in parser.elements:
        if element["parent"] in head:
            head.add(element["order"])
            if element["tag"] in ("title", "script", "style"):
                raw.add(element["order"])
            if element["tag"] not in HEAD_TAGS:
                names.append(element["tag"])
        elif (element["parent"] is None and element["tag"] != "html") or (
                element["parent"] in html and element["tag"] not in ("head", "body")):
            names.append(element["tag"])
    problems: list[str] = []
    if names:
        problems.append(f"{where}: the elements {names} sit outside the head and the body, or in the head, which may "
                        "not hold them; a browser may move them into the body, above the page's content.")
    if any(parent is None or parent in html or (parent in head and parent not in raw) for parent, _ in parser.texts):
        problems.append(f"{where}: text other than whitespace sits outside the head and the body, or in the head; a "
                        "browser may move it into the body, above the page's content.")
    return problems


def opening_path(parser: PageParser) -> list[dict]:
    """Check 1: the first elements of the first body, as many as BODY_OPENING names, then the 1 element that the
    main among them holds and the 1 element that this holds, where each has the tag and carries the class that
    BODY_OPENING and MAIN_OPENING give it; [] otherwise. Every element counts, shown or hidden."""
    children: dict = {}
    for element in parser.elements:
        children.setdefault(element["parent"], []).append(element)
    body = next((element for element in parser.elements if element["tag"] == "body"), None)
    path = children.get(body["order"], [])[:len(BODY_OPENING)] if body else []
    # The body's first elements, then every element in main and every element in div.wrap, 1 each.
    for _ in MAIN_OPENING:
        held = children.get(path[-1]["order"], []) if path else []
        path = path + held if len(held) == 1 else []
    pinned = BODY_OPENING + MAIN_OPENING
    if len(path) != len(pinned) or any(
            element["tag"] != tag or (name is not None and name not in element["classes"])
            for element, (tag, name) in zip(path, pinned)):
        return []
    return path


def pinned_doc(parser: PageParser) -> dict | None:
    """The div.doc that check 1 pins, the last element of opening_path(); None where the page gives no such path.
    outline_lines(), fold_problems(), shown_problems() and doc_view() read this element, and opening_problems()
    refuses a page on which another element carries the class doc."""
    path = opening_path(parser)
    return path[-1] if path else None


def opening_problems(where: str, parser: PageParser) -> list[str]:
    """Check 1's pin of what stands around /install/'s content: the first elements of the first body are
    BODY_OPENING, the main among them holds 1 element, div.wrap, and that holds 1 element, div.doc (MAIN_OPENING,
    opening_path); the elements that the parser holds open around that div.doc are those of DOC_ANCESTORS, each
    with exactly its attributes and values; no text other than whitespace sits directly in that body, main or
    div.wrap; and no other element of the page carries the class doc. Every element counts, shown or hidden.
    outline_problems() holds what that div.doc holds."""
    by_order = {element["order"]: element for element in parser.elements}
    path = opening_path(parser)
    if not path:
        return [
            f"{where}: what stands around the page's content is not a.skip, header.mast and main as the body's "
            "first elements, div.wrap alone in that main and div.doc alone in that div.wrap; the outline holds what "
            "that div.doc holds."
        ]
    body = by_order[path[0]["parent"]]
    problems: list[str] = []
    docs = sum("doc" in element["classes"] for element in parser.elements)
    if docs != 1:
        problems.append(f"{where}: {docs} elements of the page carry the class doc; only the div.doc that check 1 "
                        "pins may carry it, the 1 element that the outline and the 10 rules read (pinned_doc).")
    around: list[dict] = []
    parent = path[-1]["parent"]
    while parent is not None:
        around.insert(0, by_order[parent])
        parent = by_order[parent]["parent"]
    found = [(element["tag"], element["values"]) for element in around]
    if found != list(DOC_ANCESTORS):
        problems.append(
            f"{where}: the elements around div.doc are {found}, not {list(DOC_ANCESTORS)}, each with exactly those "
            "attributes and values (DOC_ANCESTORS); by another class or attribute on 1 of them a stylesheet rule or "
            "a browser may hide or move the page's content."
        )
    holders = {body["order"], *(element["order"] for element in path[len(BODY_OPENING) - 1:-1])}
    if any(parent in holders for parent, _ in parser.texts):
        problems.append(f"{where}: text other than whitespace sits directly in the body, main or div.wrap; the page's "
                        "content stands in div.doc, which the outline holds.")
    return problems


@functools.cache
def release_record() -> tuple[str, str]:
    """The version and checksum of site-src/release.json, the record tools/build-site.py builds the page
    from, held to this form (exit 3 otherwise): a JSON object whose version is RELEASE_VERSION, whose tag is v
    then that version, and whose checksum is 64 lower-case hex digits, either the all-zero placeholder or a value
    that is not near it (NEAR_PLACEHOLDER_ZEROS).
    A member name written twice in 1 object of the file is refused (exit 3), as
    unique_members() of tools/build-site.py refuses it: json.loads() alone keeps the last of 2 members with 1 name
    and reports nothing of the first. The record decides which node lines of the outline the page must give
    (release_state) and gives the version and the checksum for the release values that those lines name by a token
    (outline_values)."""

    def unique(pairs: list[tuple[str, object]]) -> dict:
        found: dict = {}
        for name, value in pairs:
            if name in found:
                raise ValueError(f"the member name {name!r} appears twice in 1 object")
            found[name] = value
        return found

    try:
        record = json.loads(RELEASE.read_text(encoding="utf-8"), object_pairs_hook=unique)
    except (OSError, UnicodeError) as error:
        die(f"site-src/release.json could not be read: {error}")
    except ValueError as error:
        die(f"site-src/release.json is not valid JSON with each member name once in its object: {error}")
    if not isinstance(record, dict):
        die("site-src/release.json is not a JSON object")
    version, tag, checksum = record.get("version"), record.get("tag"), record.get("checksum")
    if not isinstance(version, str) or not RELEASE_VERSION.fullmatch(version):
        die(f"site-src/release.json version {version!r} is not X.Y.Z with no leading zero")
    if tag != f"v{version}":
        die(f"site-src/release.json tag {tag!r} is not v{version}")
    if not isinstance(checksum, str) or not re.fullmatch(r"[0-9a-f]{64}", checksum):
        die("site-src/release.json checksum is not a 64 character lower-case SHA-256")
    if checksum != PLACEHOLDER_CHECKSUM and checksum.count("0") >= NEAR_PLACEHOLDER_ZEROS:
        die(f"site-src/release.json checksum {checksum} is not the zero placeholder but has {checksum.count('0')} "
            "of its 64 digits 0, such as a mistyped placeholder, which tools/build-site.py refuses too")
    return version, checksum


def load_outline() -> tuple[dict[str, str], list[tuple[int, str, str]]]:
    """The outline, tools/install-page-outline.txt, read once for each call and held to this form (exit 3
    otherwise): ASCII, every line ended by a line feed, with no carriage return and no empty line; first the record
    lines, 1 for each name of OUTLINE_RECORDS in that order, each "! " then the name, a space and its words, the
    words of "form" being OUTLINE_FORM, those of "kept-ids" and of "retired-ids" ids split at each space, none empty,
    no id twice in the 2 records, and those of "flat-zip" either "none" or 1 name that FLAT_ZIP reads; then at least 1
    node line and nothing else, each as OUTLINE_NODE reads it. It returns the words of each record by its name, and
    each node line as its line number in the file, its state and the rest of the line, the depth and the node.
    outline_problems() compares the node lines with the page, id_problems() reads the records "kept-ids" and
    "retired-ids", and row_kind_problems() the record "flat-zip"."""
    try:
        text = OUTLINE.read_bytes().decode("ascii")
    except (OSError, UnicodeError) as error:
        die(f"tools/{OUTLINE.name} could not be read as ASCII: {error}")
    if not text.endswith("\n") or "\r" in text:
        die(f"tools/{OUTLINE.name} does not end with a line feed, or holds a carriage return")
    lines = text[:-1].split("\n")
    records: dict[str, str] = {}
    for name, line in zip(OUTLINE_RECORDS, lines):
        if not line.startswith(f"! {name} ") or not line[len(name) + 3:].strip():
            die(f'tools/{OUTLINE.name} line {len(records) + 1} is not the record "! {name}" with its words')
        records[name] = line[len(name) + 3:]
    if len(records) != len(OUTLINE_RECORDS) or records["form"] != OUTLINE_FORM:
        die(f"tools/{OUTLINE.name} does not start with the {len(OUTLINE_RECORDS)} records {list(OUTLINE_RECORDS)}, "
            f'the first of them "! form {OUTLINE_FORM}"')
    ids = records["kept-ids"].split(" ") + records["retired-ids"].split(" ")
    if "" in ids or len(set(ids)) != len(ids):
        die(f'tools/{OUTLINE.name} does not give its records "kept-ids" and "retired-ids" as ids with 1 space '
            "between them, or names an id twice in them")
    if records["flat-zip"] != "none" and not FLAT_ZIP.fullmatch(records["flat-zip"]):
        die(f'tools/{OUTLINE.name} does not give its record "flat-zip" as "none" or as the name of 1 zip file')
    nodes: list[tuple[int, str, str]] = []
    for number, line in enumerate(lines[len(OUTLINE_RECORDS):], len(OUTLINE_RECORDS) + 1):
        match = OUTLINE_NODE.fullmatch(line)
        if match is None:
            die(f"tools/{OUTLINE.name} line {number} is not a node line: a state (., p or z), a depth and a node")
        nodes.append((number, match.group(1), match.group(2)))
    if not nodes:
        die(f"tools/{OUTLINE.name} holds no node line")
    return records, nodes


def release_state() -> str:
    """The state of the release record, as the outline names it: "z" while site-src/release.json holds the all-zero
    placeholder as its checksum, and "p" while it holds any other, a published checksum (release_record)."""
    return "z" if release_record()[1] == PLACEHOLDER_CHECKSUM else "p"


def release_addresses() -> tuple[str, str, str]:
    """The name of the skill zip of the version of site-src/release.json, the address of that zip and the address
    of its checksum file, each formed as release_tokens() of tools/build-site.py forms it."""
    version = release_record()[0]
    zip_name = f"cleanlanguage-{version}.zip"
    zip_url = f"https://github.com/jposluns/cleanlanguage/releases/download/v{version}/{zip_name}"
    return zip_name, zip_url, zip_url + ".sha256"


def outline_values() -> list[tuple[str, str]]:
    """The release values that the outline names by a token, each as the text that the page gives and the token that
    outline_lines() writes in its place, in the order in which it replaces them: the address of the checksum file
    ({sum_url}), the address of the skill zip ({zip_url}), the zip's name ({zip_name}) and the version ({version}),
    each formed from the version of site-src/release.json as release_tokens() of tools/build-site.py forms it; then
    the 2 sizes, each replaced only with the brackets round it: ({size.zip}), which is "zip, N KB" for the zip of
    that name under site/downloads/ while the record holds a published checksum and that file is a regular file
    whose SHA-256 is that checksum, and "zip" otherwise (with a published checksum, where the entry of that name is
    not a regular file, a symbolic link included, zip_size() of tools/build-site.py gives no text and raises
    Unreadable); and ({size.full}), "N KB" for site/downloads/cleanlanguage-instructions.md. N is the size of the file
    in bytes, divided by 1000 and rounded as round() rounds it. The 2nd size is left out where os.stat() fails for
    its file, so the page's line that states it differs from the outline's."""
    version, checksum = release_record()
    zip_name, zip_url, sum_url = release_addresses()
    values = [(sum_url, "{sum_url}"), (zip_url, "{zip_url}"), (zip_name, "{zip_name}"), (version, "{version}")]
    size_zip = "zip"
    try:
        if checksum != PLACEHOLDER_CHECKSUM and stat.S_ISREG(os.lstat(DOWNLOADS / zip_name).st_mode):
            data = (DOWNLOADS / zip_name).read_bytes()
            if hashlib.sha256(data).hexdigest() == checksum:
                size_zip = f"zip, {round(len(data) / 1000)} KB"
    except OSError:
        pass
    values.append((f"({size_zip})", "({size.zip})"))
    try:
        values.append((f"({round(os.stat(DOWNLOADS / 'cleanlanguage-instructions.md').st_size / 1000)} KB)",
                       "({size.full})"))
    except OSError:
        pass
    return values


def outline_lines(parser: PageParser) -> list[str]:
    """The content of the page as the node lines of the outline write it, without their state: 1 line for each
    element and each text that the div.doc that check 1 pins holds (pinned_doc), that div included, in the order of
    the page, as its depth, a space and the node; none where the page gives no such div. The depth is the number of
    elements that the parser holds open around the node, counted from that div, which stands at 0. An element is its
    tag, then
    each attribute of its start tag, in that order: a space and the name, then, unless it has no value, "=" and the
    decoded value as a JSON string in ASCII. A text is a JSON string in ASCII, so each character outside ASCII
    shows as an escape. Texts with no element between them read as 1 text. Outside a pre, a text that is only
    ASCII whitespace gives no line, and each run of ASCII whitespace in any other reads as 1 space; in a pre, a
    text gives 1 line for each of its lines, whitespace and empty lines included. In each value and each text,
    every "{" and "}" is doubled first, and then each release value of outline_values() is replaced by its token,
    so a token on a line stands for that release value and for no other text of the page. Comments give no line."""
    values = outline_values()

    def written(value: str) -> str:
        value = value.replace("{", "{{").replace("}", "}}")
        for held, token in values:
            value = value.replace(held, token)
        return json.dumps(value)

    pinned = pinned_doc(parser)
    doc = next((index for index, (_, node) in enumerate(parser.nodes) if node is pinned), None)
    if doc is None:
        return []
    base = parser.nodes[doc][0]
    lines: list[str] = []
    open_tags: list[str] = []
    index = doc
    while index < len(parser.nodes) and (index == doc or parser.nodes[index][0] > base):
        depth, node = parser.nodes[index]
        index += 1
        if isinstance(node, dict):
            del open_tags[depth - base:]
            open_tags.append(node["tag"])
            lines.append(f"{depth - base} {node['tag']}" + "".join(
                f" {name}" if value is None else f" {name}={written(value)}" for name, value in node["written"]))
            continue
        while index < len(parser.nodes) and isinstance(parser.nodes[index][1], str) and parser.nodes[index][0] == depth:
            node += parser.nodes[index][1]
            index += 1
        if "pre" in open_tags[:depth - base]:
            lines += [f"{depth - base} {written(line)}" for line in node.split("\n")]
        elif node.strip(" \t\n\f\r"):
            lines.append(f"{depth - base} {written(ASCII_WHITESPACE.sub(' ', node))}")
    return lines


def outline_problems(where: str, parser: PageParser) -> list[str]:
    """The first place at which the page's content (outline_lines) differs from the node lines of the outline
    (load_outline) for the state of the release record (release_state), those with the state "." and those with
    that state, in their order: a line of the outline that the page gives otherwise or not at all, or a line that
    the page gives after the outline's last. It names the line of the outline by its number in the file, and
    nothing after that first place."""
    state = release_state()
    held = [(number, node) for number, mark, node in load_outline()[1] if mark in (".", state)]
    found = outline_lines(parser)
    for (number, node), line in zip(held, found):
        if node != line:
            return [f"{where}: line {number} of tools/{OUTLINE.name} expects {node}; the page gives {line}."]
    if len(found) < len(held):
        number, node = held[len(found)]
        return [f"{where}: line {number} of tools/{OUTLINE.name} expects {node}; the page gives no further node."]
    if len(found) > len(held):
        return [f"{where}: tools/{OUTLINE.name} expects no node after its line {held[-1][0] if held else 0}; the "
                f"page gives {found[len(held)]}."]
    return []


def held_nodes(parser: PageParser, element: dict) -> list[tuple[int, dict | str]]:
    """Each element and each text that an element holds, at any depth, shown or hidden, in the order of the page,
    as parser.nodes gives them: the number of elements that the parser holds open around it, and the element's
    record or the text."""
    at = next(index for index, (_, node) in enumerate(parser.nodes) if node is element)
    end = at + 1
    while end < len(parser.nodes) and parser.nodes[end][0] > parser.nodes[at][0]:
        end += 1
    return parser.nodes[at + 1:end]


def own_text(parser: PageParser, element: dict) -> str:
    """The text that stands directly in an element, shown or hidden, with each run of ASCII whitespace read as 1
    space and none at either end; text in an element that it holds is left out."""
    held = held_nodes(parser, element)
    low = min((depth for depth, _ in held), default=0)
    return ASCII_WHITESPACE.sub(" ", "".join(node for depth, node in held
                                             if isinstance(node, str) and depth == low)).strip(" ")


def copied_text(parser: PageParser, element: dict) -> str:
    """The text that copy.js of the baseline would copy from an element, as its click handler reads it: every text
    that the element holds, at any depth, shown or hidden, but the text in a button with data-copy, with the
    characters of JS_SPACE taken from both ends."""
    texts: list[str] = []
    button = None
    for depth, node in held_nodes(parser, element):
        if button is not None and depth > button:
            continue
        button = None
        if isinstance(node, str):
            texts.append(node)
        elif node["tag"] == "button" and "data-copy" in node["values"]:
            button = depth
    return "".join(texts).strip(JS_SPACE)


def page_rows(parser: PageParser) -> tuple[list[tuple[str, dict, list[dict]]], list[dict]]:
    """The tr elements of the page, anywhere on it, by their form, each list in the order of the page. First the
    assistant's rows: each tr that holds 3 td elements directly and no other element, and whose first cell starts
    with text that is, whole, ROW_NAME, its name, texts with no element between them read as 1 text, and holds
    nothing after it, so that a span with the class sub, the small line on plans that 2 rows held until the owner
    took it off, gives the row none of the 3 forms; given as that name, the row's record, and the record of each a
    element that its second cell holds, at any depth. Then the record of each tr that has none of the 3 forms:
    every other tr but the head row, a tr that holds 3 th directly and no other element and is the only tr of the
    page directly in a thead, and a group row, a tr that holds 1 element directly, a th with colspan="3"; no th of
    those 2 forms holds an element."""
    children: dict = {}
    for element in parser.elements:
        children.setdefault(element["parent"], []).append(element)
    heads = [element["order"] for element in parser.elements if element["tag"] == "thead"]
    in_head = [element for element in parser.elements if element["tag"] == "tr" and element["parent"] in heads]
    rows: list[tuple[str, dict, list[dict]]] = []
    others: list[dict] = []
    for row in parser.elements:
        if row["tag"] != "tr":
            continue
        cells = children.get(row["order"], [])
        tags = [cell["tag"] for cell in cells]
        plain = not any(children.get(cell["order"]) for cell in cells)
        if tags == ["th", "th", "th"] and plain and len(in_head) == 1 and in_head[0] is row:
            continue
        if tags == ["th"] and plain and cells[0]["values"].get("colspan") == "3":
            continue
        held = held_nodes(parser, cells[0]) if tags == ["td", "td", "td"] else []
        texts = 0
        while texts < len(held) and isinstance(held[texts][1], str):
            texts += 1
        name = "".join(node for _, node in held[:texts])
        rest = held[texts:]
        if ROW_NAME.fullmatch(name) and not rest:
            links = [node for _, node in held_nodes(parser, cells[1]) if isinstance(node, dict) and node["tag"] == "a"]
            rows.append((name, row, links))
        else:
            others.append(row)
    return rows, others


def zip_address(href: str) -> bool:
    """Whether an address, its query and fragment set aside, ends in ".zip" in any letter case."""
    return re.split(r"[?#]", href, maxsplit=1)[0].lower().endswith(".zip")


def download_file(name: str) -> tuple[bytes | None, str]:
    """The bytes of a file under site/downloads/ and no words; or None and why the file gives none: it is not a
    regular file, a link included (os.lstat), or it is missing or cannot be read, with the error."""
    try:
        if not stat.S_ISREG(os.lstat(DOWNLOADS / name).st_mode):
            return None, "is not a regular file"
        return (DOWNLOADS / name).read_bytes(), ""
    except OSError as error:
        return None, f"could not be read: {error}"


def link_problems(where: str, parser: PageParser) -> list[str]:
    """Each link of the page, anywhere on it, whose address zip_address() reads as a zip and that is not exactly the
    address of the skill zip of the release record (release_addresses), named by its row where it stands in the
    second cell of 1 (page_rows); and each address that starts with "/downloads/" and that the page links more than
    once, or that is not "/" and a path that load_path() reads, as written, with no query or fragment, of a regular
    file under site/, a link included (os.lstat). A file that is missing fails here."""
    version = release_record()[0]
    zip_url = release_addresses()[1]
    rows = {link["order"]: name for name, _, links in page_rows(parser)[0] for link in links}
    problems: list[str] = []
    for anchor in parser.anchors:
        if zip_address(anchor["href"]) and anchor["href"] != zip_url:
            place = (f"of the row {rows[anchor['order']]}" if anchor["order"] in rows
                     else "outside the second cell of every assistant's row")
            problems.append(f"{where}: the link {place} names {anchor['href']}, not the skill zip of release "
                            f"v{version} (site-src/release.json).")
    hosted = Counter(anchor["href"] for anchor in parser.anchors if anchor["href"].startswith("/downloads/"))
    for href, count in hosted.items():
        if count != 1:
            problems.append(f"{where}: the page links {href} {count} times, not once.")
        path = load_path(href)
        try:
            regular = (path is not None and href == "/" + path
                       and stat.S_ISREG(os.lstat(REPO_ROOT / "site" / path).st_mode))
        except OSError:
            regular = False
        if not regular:
            problems.append(f"{where}: the link {href} names no regular file under site/, read as a path from the "
                            "site's root with no query or fragment.")
    return problems


def row_kind_problems(where: str, parser: PageParser) -> list[str]:
    """The form of the table and what its rows offer. The page not holding exactly 1 table; each tr of the page
    that has none of the 3 forms (page_rows), named by the tags of what it holds directly and by its text, every
    text that it holds, with a space between 2 of them, each run of ASCII whitespace read as 1 space and none at
    either end, with ROW_FORMS; and each set of 2 or more assistant's rows whose names are equal without regard to
    letter case. Each assistant's row (page_rows) whose second cell does not hold exactly 1 link; each whose link
    has words, the text directly in it (own_text), outside ROW_KINDS; and each whose link does not go to the address
    that ROW_KINDS gives those words: an address that zip_address() reads as a zip, or exactly the in-page address.
    While the record "flat-zip" of the outline is "none": the rows that offer the instruction file not being exactly
    FILE_ROWS, in that order. In either state of that record: each entry of site/downloads/ whose name ends in
    ".zip" in any letter case and is neither a skill zip, a plugin zip or a flat zip of a version (HOSTED_ZIP) nor
    the name that the record gives; a folder that cannot be listed fails here. So a change that brings a flat zip to
    the page writes its name into that record, and this function does not then hold which rows offer the
    instruction file."""
    problems: list[str] = []
    offered: list[str] = []
    rows, others = page_rows(parser)
    tables = sum(element["tag"] == "table" for element in parser.elements)
    if tables != 1:
        problems.append(f"{where}: the page holds {tables} table elements, not 1; rule b holds the rows of 1 table.")
    for row in others:
        tags = [element["tag"] for element in parser.elements if element["parent"] == row["order"]]
        said = ASCII_WHITESPACE.sub(" ", " ".join(node for _, node in held_nodes(parser, row)
                                                  if isinstance(node, str))).strip(" ")
        problems.append(f"{where}: the tr that holds {', '.join(tags) or 'no element'} directly and says "
                        f"{json.dumps(said)} has none of the 3 forms of a row (ROW_FORMS): {ROW_FORMS}.")
    alike: dict[str, list[str]] = {}
    for name, _, _ in rows:
        alike.setdefault(name.lower(), []).append(name)
    problems += [f"{where}: {len(names)} rows are named {', '.join(names)}; no 2 rows of the table may have names "
                 "that are equal without regard to letter case." for names in alike.values() if len(names) > 1]
    for name, _, links in rows:
        if len(links) != 1:
            problems.append(f"{where}: the row {name} holds {len(links)} links in its second cell, not 1.")
            continue
        kind, href = own_text(parser, links[0]), links[0]["values"].get("href", "")
        if kind not in ROW_KINDS:
            problems.append(f"{where}: the row {name} offers {kind}, which is none of {', '.join(ROW_KINDS)} "
                            "(ROW_KINDS).")
        elif not zip_address(href) if ROW_KINDS[kind] is None else href != ROW_KINDS[kind]:
            problems.append(f"{where}: the row {name} offers {kind}, but its link goes to {href}.")
        if ROW_KINDS.get(kind) == "#instruction-file":
            offered.append(name)
    flat = load_outline()[0]["flat-zip"]
    if flat == "none" and offered != list(FILE_ROWS):
        problems.append(f"{where}: the rows that offer the instruction file are {', '.join(offered) or 'none'}, "
                        f"not {', '.join(FILE_ROWS)} (FILE_ROWS), while tools/{OUTLINE.name} records no flat zip.")
    try:
        names = sorted(entry.name for entry in list_folder(DOWNLOADS))
    except OSError as error:
        return problems + [f"{where}: site/downloads could not be listed, so the zips that it holds cannot be "
                           f"read: {error}"]
    for name in names:
        if name.lower().endswith(".zip") and not HOSTED_ZIP.fullmatch(name) and name != flat:
            problems.append(f"{where}: site/downloads holds {name}; it may hold no zip but the skill, plugin and "
                            f"flat zips of a version (HOSTED_ZIP) and the zip that tools/{OUTLINE.name} records "
                            f'("flat-zip": {flat}).')
    return problems


def plugin_line_problems(where: str, parser: PageParser) -> list[str]:
    """Each id of PLUGIN_LINES that is not on exactly 1 code element whose text, every text that it holds at any
    depth, is exactly its line; and the 2 code elements standing in another order than PLUGIN_LINES gives."""
    problems: list[str] = []
    places: list[int] = []
    for name, line in PLUGIN_LINES:
        found = [element for element in parser.elements if element["id"] == name and element["tag"] == "code"]
        if len(found) != 1 or "".join(node for _, node in held_nodes(parser, found[0])
                                      if isinstance(node, str)) != line:
            problems.append(f"{where}: code#{name} does not stand once, or is not exactly `{line}`.")
        places += [element["order"] for element in found[:1]]
    if places != sorted(places):
        problems.append(f"{where}: code#{PLUGIN_LINES[0][0]} and code#{PLUGIN_LINES[1][0]} do not stand in that "
                        "order.")
    return problems


def copy_problems(where: str, parser: PageParser) -> list[str]:
    """Each id that 2 or more buttons with data-copy name; and each such button whose data-copy is not the id of
    exactly 1 element of the page, 1 inside an element of INERT_ELEMENTS counted too, or is the id of 1 that
    stands inside such an element; that stands in no pre; or that would copy (copied_text of the element with
    that id) no text or another text than the pre that holds the button gives, read the same way."""
    by_order = {element["order"]: element for element in parser.elements}
    buttons = [element for element in parser.elements
               if element["tag"] == "button" and "data-copy" in element["values"]]
    named = Counter(button["values"]["data-copy"] for button in buttons)
    problems = [f"{where}: {count} Copy buttons name the id {name}; each must name an id of its own."
                for name, count in named.items() if count > 1]
    for button in buttons:
        name = button["values"]["data-copy"]
        targets = [element for element in parser.elements if element["id"] == name]
        if len(targets) != 1 or name not in parser.id_live:
            problems.append(f"{where}: the id {name}, which a Copy button names, stands on {len(targets)} of the page's "
                            "elements, each inside an element of INERT_ELEMENTS counted too; it must stand on exactly "
                            "1, and that 1 outside every element of INERT_ELEMENTS.")
            continue
        holder = by_order.get(button["parent"])
        while holder is not None and holder["tag"] != "pre":
            holder = by_order.get(holder["parent"])
        if holder is None:
            problems.append(f"{where}: the Copy button for {name} stands in no pre.")
            continue
        copied, shown = copied_text(parser, targets[0]), copied_text(parser, holder)
        if copied != shown or not copied:
            problems.append(f"{where}: the Copy button for {name} would copy {copied!r}; it must copy {shown!r}, the "
                            "text of the pre that holds it, which may not be empty.")
    return problems


def block_problems(where: str, parser: PageParser) -> list[str]:
    """Each id of BLOCKS that is not on exactly 1 element. Then, each block read as its Copy button would copy it
    (copied_text): the first holding more than BLOCK_LIMIT characters; the first line, other than line 3, on which
    the second differs from the first, a line that only 1 of them has included; or, where no such line differs, a
    line 3 of the second that does not end with PLUGIN_SENTENCE, with a message of its own where both have the same
    line 3. And the cards, 1 shape compared whole: each block whose id is on exactly 1 element and that does not stand
    as CARD_SHAPE says, the start tag of that button with each attribute that BLOCK_BUTTONS gives the block once and
    no other, in any order, or whose h3 in that li holds an element or, directly in it (own_text), no text but
    whitespace and characters of UNSEEN; and each h3 of the page
    not directly in an li in which a block stands so.
    Any other shape, a sound one too, fails on purpose: the page has this 1 shape, and a change of it changes this rule."""
    problems: list[str] = []
    texts: list[str] = []
    by_order = {element["order"]: element for element in parser.elements}
    held: dict = {}
    for element in parser.elements:
        held.setdefault(element["parent"], []).append(element)
    cards: list[int] = []
    for name in BLOCKS:
        found = [element for element in parser.elements if element["id"] == name]
        if len(found) != 1:
            problems.append(f"{where}: the page holds {len(found)} elements with the id {name}, not 1.")
            continue
        texts.append(copied_text(parser, found[0]))
        pre = by_order.get(found[0]["parent"])
        card = by_order.get(pre["parent"]) if pre else None
        if ([(box["tag"], [element["tag"] for element in held[box["order"]]]) for box in (card, pre) if box]
                == [("li", ["h3", "p", "pre"]), ("pre", ["code", "button"])]
                and Counter(held[pre["order"]][1]["written"]) == Counter(BLOCK_BUTTONS[name])):
            cards.append(card["order"])
            heading = held[card["order"]][0]
            if not held.get(heading["order"]) and has_visible_text(own_text(parser, heading)):
                continue
        problems.append(f"{where}: the card of {name} has another shape than the 1 that rule e takes: {name} "
                        f"{CARD_SHAPE}, that h3 with no element in it and with text directly in it that is more "
                        "than whitespace and characters of UNSEEN.")
    problems += [f"{where}: the h3 that says {own_text(parser, element)!r} is 1 too many: the page may hold an h3 "
                 f"only directly in the li of a block ({' or '.join(BLOCKS)}) that it holds once and that stands "
                 f"{CARD_SHAPE}." for element in parser.elements if element["tag"] == "h3" and element["parent"] not in cards]
    if len(texts) != len(BLOCKS):
        return problems
    if len(texts[0]) > BLOCK_LIMIT:
        problems.append(f"{where}: {BLOCKS[0]} holds {len(texts[0]):,} characters, more than {BLOCK_LIMIT:,}.")
    first, second = texts[0].split("\n"), texts[1].split("\n")
    differs = next((number for number in range(1, max(len(first), len(second)) + 1)
                    if number != 3 and first[number - 1:number] != second[number - 1:number]), None)
    if differs is None and second[2:3] == first[2:3] != [] and not second[2].endswith(PLUGIN_SENTENCE):
        problems.append(f"{where}: line 3 of {BLOCKS[1]} is the same as line 3 of {BLOCKS[0]}; it must end with the "
                        f"plugin sentence, {PLUGIN_SENTENCE!r}.")
    elif differs is not None or not second[2:3] or not second[2].endswith(PLUGIN_SENTENCE):
        problems.append(f"{where}: {BLOCKS[1]} differs from {BLOCKS[0]} on line {differs or 3}, or has no line 3 that "
                        "ends with the plugin sentence; only line 3 may differ, and it must end with that sentence, "
                        f"{PLUGIN_SENTENCE!r}.")
    return problems


def size_problems(where: str, parser: PageParser) -> list[str]:
    """The sizes that the page states. The download button, the 1 a with the id get, says "Download the
    skill (S)" as the text directly in it (own_text). While site-src/release.json holds a published checksum, S is
    "zip, N KB" for the skill zip of the record's version under site/downloads/, which must be a regular file whose
    SHA-256 is that checksum (download_file); while it holds the placeholder, S is "zip", and no zip is read. For
    each file of SIZE_LIMITS, read as UTF-8, the file holds no more characters than its limit, and the element
    directly around each link to it says "(at most L characters)", L with a comma between its thousands; the
    element directly around each link to FULL_FILE says "(N KB)", each as own_text reads it. N is the size of the
    file in bytes, divided by 1000 and rounded as round() rounds it. A file that is missing, is not a regular file or
    cannot be read fails here, and so does a file of SIZE_LIMITS that is not UTF-8."""
    version, checksum = release_record()
    zip_name = release_addresses()[0]
    by_order = {element["order"]: element for element in parser.elements}
    problems: list[str] = []
    size: str | None = "zip"
    if checksum != PLACEHOLDER_CHECKSUM:
        data, why = download_file(zip_name)
        if data is not None and hashlib.sha256(data).hexdigest() != checksum:
            data, why = None, "does not have the checksum of site-src/release.json as its SHA-256"
        size = None if data is None else f"zip, {round(len(data) / 1000)} KB"
        if data is None:
            problems.append(f"{where}: the hosted zip of release {version}, site/downloads/{zip_name}, {why}; while "
                            "the record holds a published checksum, the button states the size of that file.")
    buttons = [element for element in parser.elements if element["id"] == "get" and element["tag"] == "a"]
    if len(buttons) != 1:
        problems.append(f"{where}: the page holds {len(buttons)} a elements with the id get, not 1, the download "
                        "button.")
    elif size is not None and own_text(parser, buttons[0]) != f"Download the skill ({size})":
        source = (f"the hosted zip of release {version}" if checksum != PLACEHOLDER_CHECKSUM
                  else "the placeholder of site-src/release.json")
        problems.append(f"{where}: the button says {own_text(parser, buttons[0])}, but {source} gives Download the "
                        f"skill ({size}).")
    for name, limit in ((FULL_FILE, None), *SIZE_LIMITS):
        data, why = download_file(name)
        text = ""
        if data is not None and limit is not None:
            try:
                text = data.decode("utf-8")
            except UnicodeError as error:
                data, why = None, f"could not be read as UTF-8: {error}"
        if data is None:
            problems.append(f"{where}: site/downloads/{name} {why}; this gate reads its size.")
            continue
        if limit is not None and len(text) > limit:
            problems.append(f"{where}: site/downloads/{name} holds {len(text):,} characters, more than {limit:,}.")
        words = f"({round(len(data) / 1000)} KB)" if limit is None else f"(at most {limit:,} characters)"
        for element in parser.elements:
            if element["tag"] == "a" and element["values"].get("href") == f"/downloads/{name}":
                holder = by_order.get(element["parent"])
                said = own_text(parser, holder) if holder is not None else ""
                if said != words:
                    problems.append(f"{where}: the line of the link /downloads/{name} says {said}, not {words}.")
    return problems


def hash_fold_problems(where: str, parser: PageParser) -> list[str]:
    """What the page says of the hash of the download, in the state of the release record (release_state). In the
    published state only: each link whose address, its query and fragment set aside, ends in ".sha256" in any
    letter case and is not exactly the address of the checksum file of the record's zip (release_addresses), and
    each id of HASH_COMMANDS that is not on exactly 1 pre whose text, as its Copy button would copy it
    (copied_text), is exactly its command for that zip. In the placeholder state only: any link whose address ends
    so, and each id of HASH_COMMANDS that a pre carries. In either state: an element with the class sum, or a run of 64 hexadecimal digits (SUM_VALUE) in the text
    of the page, every text of it joined in the order of the page, shown or hidden."""
    version = release_record()[0]
    zip_name, _, sum_url = release_addresses()
    sums = [anchor["href"] for anchor in parser.anchors
            if re.split(r"[?#]", anchor["href"], maxsplit=1)[0].lower().endswith(".sha256")]
    problems: list[str] = []
    if release_state() == "z":
        if sums:
            problems.append(f"{where}: the page links a .sha256 file ({', '.join(sums)}) while "
                            "site-src/release.json holds the placeholder.")
        for name, _ in HASH_COMMANDS:
            if any(element["id"] == name and element["tag"] == "pre" for element in parser.elements):
                problems.append(f"{where}: the page holds pre#{name}, the block of a hash command, while "
                                "site-src/release.json holds the placeholder.")
    else:
        problems += [f"{where}: the page links {href}, not the checksum file of the skill zip of release "
                     f"v{version} (site-src/release.json)." for href in sums if href != sum_url]
        for name, form in HASH_COMMANDS:
            command = form.format(zip=zip_name)
            found = [element for element in parser.elements if element["id"] == name and element["tag"] == "pre"]
            if len(found) != 1 or copied_text(parser, found[0]) != command:
                problems.append(f"{where}: pre#{name} does not stand once, or is not `{command}`.")
    if any("sum" in element["classes"] for element in parser.elements):
        problems.append(f"{where}: the page holds an element with the class sum.")
    if SUM_VALUE.search("".join(node for _, node in parser.nodes if isinstance(node, str))):
        problems.append(f"{where}: the text of the page holds a 64 digit value.")
    return problems


def fold_problems(where: str, parser: PageParser) -> list[str]:
    """The folds of the page, anywhere on it: the page does not hold exactly FOLD_COUNT details, or 1 of them
    carries open, or does not hold exactly 1 summary directly, or holds an element or text other than ASCII
    whitespace before that summary; where the page gives the div.doc that check 1 pins (pinned_doc), each details
    that this div does not hold, so that the first details of the page, which id_problems() reads, stands where
    shown_problems() holds what hides; and each details or summary that carries an id."""
    folds = [element for element in parser.elements if element["tag"] == "details"]
    doc = pinned_doc(parser)
    inside = [node for _, node in held_nodes(parser, doc)] if doc else []
    sound = 0
    for details in folds:
        held = held_nodes(parser, details)
        first = next((node for _, node in held if isinstance(node, dict) or node.strip(" \t\n\f\r")), None)
        summaries = [node for _, node in held if isinstance(node, dict) and node["tag"] == "summary"
                     and node["parent"] == details["order"]]
        sound += "open" not in details["attrs"] and len(summaries) == 1 and first is summaries[0]
    problems: list[str] = []
    if len(folds) != FOLD_COUNT or sound != FOLD_COUNT:
        problems.append(f"{where}: the page holds {len(folds)} details, {sound} of them closed with 1 summary, "
                        f"first in it; it must hold {FOLD_COUNT} (FOLD_COUNT), each closed, with its summary first.")
    outside = sum(not any(node is details for node in inside) for details in folds) if doc else 0
    if outside:
        problems.append(f"{where}: the div.doc that check 1 pins does not hold {outside} of the page's details; "
                        "each fold must stand in that div.doc, where rule j holds what may hide.")
    problems += [f"{where}: a {element['tag']} carries the id {element['id']}; no details or summary may carry "
                 "an id." for element in parser.elements
                 if element["tag"] in ("details", "summary") and element["id"] is not None]
    return problems


def id_problems(where: str, parser: PageParser) -> list[str]:
    """The ids of the page against the records of the outline (load_outline): each id of "kept-ids" that no element
    carries outside every element of INERT_ELEMENTS; each id of "retired-ids" that an element carries, anywhere;
    each address that starts with "#", of a link outside every element of INERT_ELEMENTS, whose rest is not such a
    carried id, as written; the id copilot not standing on the row whose first cell says COPILOT_ROW
    (page_rows); and FILE_ID not standing on the first p directly in the first details of the page."""
    records = load_outline()[0]
    problems = [f"{where}: the id {name} is missing outside every element of INERT_ELEMENTS; tools/{OUTLINE.name} "
                "keeps it for existing links (kept-ids)."
                for name in records["kept-ids"].split(" ") if name not in parser.id_live]
    problems += [f"{where}: the retired id {name} is back (retired-ids of tools/{OUTLINE.name})."
                 for name in records["retired-ids"].split(" ") if name in parser.id_counts]
    problems += [f"{where}: the link {href} names no id outside every element of INERT_ELEMENTS."
                 for href in dict.fromkeys(parser.hrefs)
                 if href.startswith("#") and href[1:] not in parser.id_live]
    if not any(name == COPILOT_ROW and row["id"] == "copilot" for name, row, _ in page_rows(parser)[0]):
        problems.append(f"{where}: copilot is not on the row of {COPILOT_ROW}.")
    details = next((element["order"] for element in parser.elements if element["tag"] == "details"), None)
    first = next((element for element in parser.elements if element["tag"] == "p" and element["parent"] == details), None)
    if details is None or first is None or first["id"] != FILE_ID:
        problems.append(f"{where}: {FILE_ID} is not on the first p directly in the first details.")
    return problems


def seen_text(record: dict, folded: bool = False) -> str:
    """The text of a record of the parser, of an h1, a link or an element, that no element hides ("chars"), where
    the record does not read as hidden; or, with folded, for an element that reads as hidden, its text whose only
    hiding is the 1 closed details around it ("folded"), which a reader sees once that fold is opened; and ""
    otherwise."""
    if not record["hidden"]:
        return record["chars"]
    return record["folded"] if folded else ""


def hide_faults(parser: PageParser, element: dict) -> list[str]:
    """For each entry of MAY_HIDE, the first thing by which an element differs from it, in this order, or "" where
    it differs in nothing. "its tag". "its attributes": they are the entry's, each with the entry's value, any
    value read as None where the entry gives None. "the element around it": the tag of the element directly around
    it, and the value that this element gives the attribute that the entry names (None where the entry names
    none). "its text": all that it holds is 1 text, the entry's, and nothing else, texts with no element between
    them read as 1 text, so a comment in that text changes nothing. "its place": where the entry
    asks it, nothing follows it in the element around it. shown_problems() gives it only elements of the div.doc
    that check 1 pins, each of which has an element around it."""
    around = next(holder for holder in parser.elements if holder["order"] == element["parent"])
    held = held_nodes(parser, element)
    last = held_nodes(parser, around)[-len(held) - 1][1] is element
    # Texts with no element between them read as 1 text, as outline_lines() reads them: a comment between 2 texts
    # gives the parser 2 texts, and a reader sees 1.
    joined: list[dict | str] = []
    for _, node in held:
        if joined and isinstance(node, str) and isinstance(joined[-1], str):
            joined[-1] += node
        else:
            joined.append(node)
    faults: list[str] = []
    for tag, attributes, (holder, asked, wanted), ends, text in MAY_HIDE:
        if element["tag"] != tag:
            faults.append("its tag")
        elif {name: None if attributes.get(name, "") is None else value
              for name, value in element["values"].items()} != attributes:
            faults.append("its attributes")
        elif (around["tag"], around["values"].get(asked)) != (holder, wanted):
            faults.append("the element around it")
        elif joined != [text]:
            faults.append("its text")
        else:
            faults.append("" if last or not ends else "its place")
    return faults


def may_hide(parser: PageParser, element: dict) -> bool:
    """Whether an element is 1 of MAY_HIDE: it differs in nothing from 1 entry (hide_faults)."""
    return "" in hide_faults(parser, element)


def shown_problems(where: str, parser: PageParser) -> list[str]:
    """What hides and what must show, as the parser reads the static markup. Each element in the div.doc that
    check 1 pins (pinned_doc), that div included, that is_hiding_element() reads as hiding and that is none of
    MAY_HIDE (may_hide), named by its start tag and by the first thing by which it differs from the first entry of
    MAY_HIDE that has its tag (hide_faults), or as a tag that no entry has. Each of these that
    holds no text but whitespace and characters of
    UNSEEN (seen_text), or whose text holds a character of UNSEEN other than the no-break space: an h1, a table, an
    a with the id get and a summary, each read without folded; and a pre that holds a button
    with data-copy and an element with the id that such a button names, each read with folded.
    Each of those 6 that stands outside that div.doc, where check 1 pins 1. Each such button
    without hidden. Each a with the id get whose address is not exactly that of the skill zip of the release record
    (release_addresses). And the page, where no details holds, for each of the 3 instruction files (FULL_FILE and
    SIZE_LIMITS), an a whose address is "/downloads/" and its name and that holds text that is more than whitespace
    and characters of UNSEEN, read with folded; in the text of such a link no
    character is refused, but where the link stands in 1 of the parts whose text is read, such as a summary."""
    version = release_record()[0]
    zip_url = release_addresses()[1]
    by_order = {element["order"]: element for element in parser.elements}
    doc = pinned_doc(parser)
    inside = [doc] + [node for _, node in held_nodes(parser, doc)] if doc else []
    problems: list[str] = []
    for node in inside:
        if isinstance(node, dict) and is_hiding_element(node["tag"], node["values"]) and not may_hide(parser, node):
            written = "".join(f" {name}" if value is None else f" {name}={json.dumps(value)}"
                              for name, value in node["written"])
            faults = [fault for fault in hide_faults(parser, node) if fault != "its tag"]
            differs = (f" From the {node['tag']} of MAY_HIDE it differs by {faults[0]}." if faults
                       else f" MAY_HIDE holds no {node['tag']}.")
            problems.append(f"{where}: <{node['tag']}{written}> hides; in div.doc nothing may hide but a closed "
                            "details, as rule h holds it, and the elements of MAY_HIDE, each with exactly its "
                            f"attributes, its place and its text.{differs}")
    # Each part whose text the rule reads, with that text and its element: the records of parser.h1 stand in the
    # order of the h1 elements of parser.elements.
    parts = [("the h1", seen_text(heading), element) for heading, element in zip(
        parser.h1, (element for element in parser.elements if element["tag"] == "h1"))]
    parts += [("a table", seen_text(element), element) for element in parser.elements if element["tag"] == "table"]
    for anchor in parser.anchors:
        if anchor["id"] == "get":
            parts.append(("the download button, a#get,", seen_text(anchor), by_order[anchor["order"]]))
            if anchor["href"] != zip_url:
                problems.append(f"{where}: the download button, a#get, leads to {anchor['href']}, not to the skill "
                                f"zip of release v{version} (site-src/release.json).")
    parts += [("a summary", seen_text(element), element) for element in parser.elements if element["tag"] == "summary"]
    for button in parser.elements:
        if button["tag"] != "button" or "data-copy" not in button["values"]:
            continue
        name = button["values"]["data-copy"]
        if "hidden" not in button["values"]:
            problems.append(f"{where}: the Copy button for {name} does not carry hidden, which copy.js takes away; "
                            "without it the button shows where that script does not run.")
        block = by_order.get(button["parent"])
        while block is not None and block["tag"] != "pre":
            block = by_order.get(block["parent"])
        parts += [(f"the pre that holds the Copy button for {name}", seen_text(block, True), block)] if block else []
        parts += [(f"the element with the id {name}, which a Copy button names,", seen_text(element, True), element)
                  for element in parser.elements if element["id"] == name and element is not block]
    for what, text, part in parts:
        if doc and not any(node is part for node in inside):
            problems.append(f"{where}: {what} stands outside the div.doc that check 1 pins; each part whose text "
                            "rule j reads must stand in that div.doc, where the rule holds what may hide.")
        if not has_visible_text(text):
            problems.append(f"{where}: {what} reads as hidden or holds no text that reads as visible.")
        problems += [f"{where}: {what} holds the character U+{ord(char):04X}, which may show nothing or show the "
                     "letters around it in another order." for char in dict.fromkeys(text)
                     if ord(char) in UNSEEN and char != "\u00a0"]
    files = [f"/downloads/{name}" for name in (FULL_FILE, *(name for name, _ in SIZE_LIMITS))]
    offered = [{node["values"].get("href") for _, node in held_nodes(parser, details)
                if isinstance(node, dict) and node["tag"] == "a" and has_visible_text(seen_text(node, True))}
               for details in parser.elements if details["tag"] == "details"]
    if not any(all(name in links for name in files) for links in offered):
        problems.append(f"{where}: no details holds a link to each of the {len(files)} instruction files "
                        f"({', '.join(files)}), each with text that a reader sees once that fold is opened.")
    return problems


def doc_view(parser: PageParser) -> PageParser | None:
    """The page as the 10 rules read it a 2nd time (check_install_page): a parser that holds only the div.doc that
    check 1 pins (pinned_doc) and what that div holds, each element, text, link and h1 as the record that parser
    gives it, with the ids and the in-page addresses of those elements alone; None where check 1 gives no such
    div. Where the view holds no body, pinned_doc() gives None for it, and there fold_problems() and shown_problems()
    leave what they read of that div to the reading of the whole page. There the h1 records and the id counts of the
    view change no output today, since each problem that a rule gives from them it gives in the same words on the
    whole page."""
    doc = pinned_doc(parser)
    if doc is None:
        return None
    view = PageParser()
    view.nodes = [(depth, node) for depth, node in parser.nodes if node is doc] + held_nodes(parser, doc)
    view.elements = [node for _, node in view.nodes if isinstance(node, dict)]
    held = {element["order"] for element in view.elements}
    view.anchors = [anchor for anchor in parser.anchors if anchor["order"] in held]
    view.h1 = [heading for heading, element in zip(
        parser.h1, (element for element in parser.elements if element["tag"] == "h1")) if element["order"] in held]
    view.id_counts = Counter(element["id"] for element in view.elements if element["id"] is not None)
    view.id_live = {element["id"] for element in view.elements if element["id"] is not None and not element["inert"]}
    view.hrefs = [element["values"].get("href", "") for element in view.elements
                  if element["tag"] == "a" and not element["inert"]]
    return view


def rule_problems(where: str, parser: PageParser) -> list[str]:
    """The 10 rules of check 4, a to j in that order, on 1 reading of the page: the whole page, or its doc_view()."""
    problems = link_problems(where, parser) + row_kind_problems(where, parser)
    problems += plugin_line_problems(where, parser) + copy_problems(where, parser)
    problems += block_problems(where, parser) + size_problems(where, parser)
    problems += hash_fold_problems(where, parser) + fold_problems(where, parser)
    return problems + id_problems(where, parser) + shown_problems(where, parser)


def check_install_page(text: str) -> list[str]:
    """Checks 1 to 6, 8 and 9 on /install/: the checks that hold on the page as a whole (common_checks), the 1 h1,
    what stands around the page's content (opening_problems, outside_problems), the content itself, line by line
    (outline_problems), and the 10 rules of what that content means, which hold whatever the outline says
    (rule_problems: link_problems, row_kind_problems, plugin_line_problems, copy_problems, block_problems,
    size_problems, hash_fold_problems, fold_problems, id_problems, shown_problems). The 10 rules run 2 times: on
    the whole page, and, where check 1 pins a div.doc, on that div alone (doc_view), so that what a rule asks to
    be on the page stands in that div, and a copy of it in header.mast or after main does not stand in for it.
    A problem of the 2nd run that the page has already is not given again; any other of its problems is given
    with the words DOC_ALONE after the path of the page."""
    parser = parse(text)
    where = WHERE
    problems = common_checks(where, text, parser)
    if len(parser.h1) != 1:
        problems.append(f"{where}: {len(parser.h1)} <h1> elements; exactly 1 is required.")
    problems += opening_problems(where, parser) + outside_problems(where, parser)
    problems += outline_problems(where, parser)
    problems += rule_problems(where, parser)
    view = doc_view(parser)
    if view is not None:
        problems += [f"{where}: {DOC_ALONE}{problem[len(where) + 2:]}"
                     for problem in rule_problems(where, view) if problem not in problems]
    return problems


def decoded_segment(segment: str) -> str | None:
    """A segment of a URL pattern's path with each %XX percent-encoding decoded as a byte and the bytes read as
    UTF-8; None where it cannot be decoded (a % without 2 hex digits after it, or bytes outside UTF-8), which
    path_segment() reads failing closed."""
    out = bytearray()
    index = 0
    while index < len(segment):
        if segment[index] == "%":
            if not re.fullmatch("[0-9A-Fa-f]{2}", segment[index + 1:index + 3]):
                return None
            out.append(int(segment[index + 1:index + 3], 16))
            index += 3
        else:
            out.extend(segment[index].encode("utf-8"))
            index += 1
    try:
        return out.decode("utf-8")
    except UnicodeDecodeError:
        return None


def path_segment(pattern: str) -> str:
    """The first segment of the path of a URL pattern, after any https:// and host, normalized before any
    comparison: the pattern ends at its first "?" or "#", which URL parsing reads as the start of the query or the
    fragment, so a "/.." there cannot climb out of the path, a backslash reads as "/", which WHATWG URL parsing
    gives it after a special scheme, each %XX
    percent-encoding is decoded (decoded_segment), and the dot segments "." and "..", decoded forms included, are
    resolved. It is "" where the path is empty or does not start with "/", or where the path, after any https:// and
    host, starts with "//", which a browser may read as scheme-relative with a host of its own, or where the path
    cannot be normalized
    (a segment that cannot be decoded, a decoded "/" or backslash inside a segment, an empty segment other than the
    path's last, which an interior "//" leaves and which a slash-collapsing normalizer may drop before it resolves a
    ".." after it, or a ".." that climbs above the root), and every caller refuses "", failing closed."""
    path = re.split(r"[?#]", pattern, maxsplit=1)[0]
    path = re.sub(r"^https://[^/\\]*", "", path).replace("\\", "/")
    if not path.startswith("/") or path.startswith("//"):
        return ""
    resolved: list[str] = []
    segments = path.split("/")[1:]
    for index, segment in enumerate(segments):
        if segment == "" and index != len(segments) - 1:
            return ""
        decoded = decoded_segment(segment)
        if decoded is None or "/" in decoded or "\\" in decoded:
            return ""
        if decoded == ".":
            continue
        if decoded == "..":
            if not resolved:
                return ""
            resolved.pop()
        else:
            resolved.append(decoded)
    return resolved[0] if resolved else ""


def dot_segment(destination: str) -> bool:
    """Check 7: whether a destination of site/_redirects holds a dot segment, "." or "..", which redirect_problems()
    refuses instead of resolving it. The destination is read up to its first "?" or "#", as path_segment() ends a
    pattern, and divided at each "/" and each backslash, a scheme and a host included as pieces of their own; each
    piece is decoded (decoded_segment), so %2e and %2E read as ".", and divided again at each decoded "/" and
    backslash. A piece counts when it is "." or ".." once each placeholder in it, a ":" with the letters, digits and
    underscores directly after it (the word characters of the re module), such as :splat or :name, is taken out,
    since a placeholder may stand for an empty text. A piece that cannot be decoded is not judged here, and the
    other pieces still are; where such a piece lies in the path that path_segment() reads, path_segment() gives "",
    which redirect_problems() refuses by reaches_install."""
    path = re.split(r"[?#]", destination, maxsplit=1)[0]
    for segment in re.split(r"[/\\]", path):
        decoded = decoded_segment(segment)
        if decoded is not None and any(re.sub(r":\w+", "", piece) in (".", "..")
                                       for piece in re.split(r"[/\\]", decoded)):
            return True
    return False


def reaches_install(pattern: str) -> bool:
    """Whether a URL pattern of site/_headers can match the install page (check 7), read from its text alone and
    failing closed: it can, unless the first segment of its path, after any https:// and host and after
    normalization (path_segment: a backslash read as "/", percent-encodings decoded and dot segments resolved,
    with a path that cannot be normalized read as ""), is LITERAL_SEGMENT, neither "." nor "..", and not "install"
    in any letter case."""
    first = path_segment(pattern)
    return not LITERAL_SEGMENT.fullmatch(first) or first in (".", "..") or first.lower() == "install"


def reaches_page(pattern: str) -> bool:
    """Whether this gate reads a URL pattern of site/_headers, failing closed, as able to match the install page or a
    file the page loads (check 7): reaches_install, or a first segment of its path that is 1 of LOADED_SEGMENTS in any
    letter case. Every rule of site/_headers is read with it; site/_redirects is read by redirect_problems()."""
    return reaches_install(pattern) or path_segment(pattern).lower() in LOADED_SEGMENTS


def check_headers(headers: str) -> list[str]:
    """Check 7: the site-wide policy and the headers under each URL pattern that reaches_page() reads as able to match
    the install page or a file the page loads, read with the parser of tools/check-headers.py."""
    problems: list[str] = []
    entries = load_tool("check-headers.py").parse(headers)
    site_csp = [
        (number, kind, value) for number, pattern, kind, name, value in entries
        if pattern == "/*" and name.lower() == "content-security-policy"
    ]
    if len(site_csp) != 1 or site_csp[0][1] != "set":
        problems.append(
            f"the /* rule of site/_headers sets or detaches Content-Security-Policy {len(site_csp)} times "
            "(lines " + (", ".join(str(entry[0]) for entry in site_csp) or "none") + "); "
            "it must set it exactly once and detach it nowhere."
        )
    elif site_csp[0][2] != SHARED_CSP:
        problems.append(
            f"the site-wide Content-Security-Policy (site/_headers line {site_csp[0][0]}) is not exactly "
            f"the shared policy: {site_csp[0][2]!r}"
        )
    for number, pattern, kind, name, _ in entries:
        if name.lower() == "link" and kind == "set":
            problems.append(
                f"site/_headers line {number} sets a Link header under {pattern}, which may load a stylesheet that "
                "the rule pin does not read; no rule may set one."
            )
        elif name.lower() == "x-content-security-policy":
            problems.append(
                f"site/_headers line {number} names X-Content-Security-Policy under {pattern}; "
                "only Content-Security-Policy carries the policy."
            )
        elif name.lower() == "content-security-policy" and kind == "detach" and pattern not in ("/*", DRAFT_PATTERN):
            problems.append(
                f"site/_headers line {number} detaches Content-Security-Policy under {pattern}; only "
                f"{DRAFT_PATTERN} may detach it, because it sets the same policy again."
            )
        elif name.lower() == "content-security-policy" and kind == "set" and pattern not in ("/*", DRAFT_PATTERN):
            problems.append(
                f"site/_headers line {number} sets a Content-Security-Policy for {pattern}; only /* and "
                f"{DRAFT_PATTERN} may set one."
            )
    # A detach has no value, so it never matches an entry of INSTALL_HEADERS.
    for number, pattern, kind, name, value in entries:
        if reaches_page(pattern) and (name.lower(), value) not in INSTALL_HEADERS.get(pattern, ()):
            problems.append(
                f"site/_headers line {number} {'sets' if kind == 'set' else 'detaches'} {name} under {pattern}, which "
                "this gate reads, failing closed, as able to match the install page or a file the install page loads; "
                "there only the headers and values of INSTALL_HEADERS may appear."
            )
    return problems


def main() -> int:
    if sys.version_info[:2] not in SUPPORTED_PYTHONS:
        supported = ", ".join(f"{major}.{minor}" for major, minor in SUPPORTED_PYTHONS)
        die(f"runs only on Python {supported}, the version it is tested on; "
            f"this is Python {sys.version_info[0]}.{sys.version_info[1]}")
    # Each probe gives parse() no inert elements, which decide no h1 element, so that no probe reads a file,
    # tools/check-inline-code.py included, even on a Python whose html.parser opens elements inside a script or a title.
    for name, fragment, expected in READING_PROBES:
        found = len(parse(fragment, ()).h1)
        if found != expected:
            elements = "1 h1 element" if found == 1 else f"{found} h1 elements"
            die(f"html.parser on this Python reads {name} otherwise than Python 3.14.4 does: it reads {elements} in "
                f"{fragment!r}, not {expected} (READING_PROBES)")
    for path in (PAGE, HEADERS, REDIRECTS, RELEASE, OUTLINE):
        if not path.is_file():
            die(f"{path.relative_to(REPO_ROOT)} cannot be read as a file")
    try:
        page_text = PAGE.read_text(encoding="utf-8")
        headers = HEADERS.read_text(encoding="utf-8")
        # Read with no translation of line endings, so that redirect_problems() sees each carriage return.
        redirects = REDIRECTS.read_bytes().decode("utf-8")
    except (OSError, UnicodeError) as error:
        die(f"a file could not be read: {error}")

    problems = check_install_page(page_text)
    problems += check_headers(headers) + redirect_problems(redirects) + server_entry_problems()

    if problems:
        print("Install page problems found:")
        for problem in problems:
            print(f"  - {problem}")
        return 1

    print(
        "Every check of this gate passes.\n"
        "This gate does not hold every address of a link in the header or the footer; "
        "tools/build-site.py --check compares the built page with a fresh build."
    )
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(f"{sys.argv[0]}: unknown argument {sys.argv[1]!r}; this check takes no argument", file=sys.stderr)
        sys.exit(2)
    sys.exit(main())
