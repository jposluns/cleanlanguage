#!/usr/bin/env python3
"""Fail if the site's published checksum does not match the released asset.

``check-release-links.py`` proves the displayed checksum is well formed and
internally consistent, but deliberately fetches nothing. This companion closes
that gap over the network: it confirms the checksum shown on the verify page is
the true SHA-256 of the published release asset for the version the site names.

It is the machine-visible completion signal for a release. The release workflow
publishes the assets and stops; the orchestrator flips the site checksum out of
band under a user token (see the release runbook), matching the rest of the
fleet, which keeps pull request authorship out of Actions. If that flip is
forgotten or wrong, a release run still goes green, so without this check the
site could show a stale checksum indefinitely with nothing to surface it. This
check goes red on each condition that the Exit codes entries below name for
codes 1 to 3, among them drift between the site and the published release the
site names. In CI, the workflow runs its tests and then this check on a pull
request or a push to main that changes a file it or its tests read, which the
workflow's path filters name, on a daily schedule and on manual dispatch, and a
failing test stops the job before this check runs; the orchestrator runs it as
the final step of the runbook. GitHub may not run a path-filtered workflow for
a change to more files than it compares, which is not checked offline; the
daily schedule still runs the tests on main, and then this check unless a test
fails.

Behaviour:
  - Reads the version and displayed checksum from ``site/verify/index.html``.
    While ``site-src/release.json`` holds the zero placeholder of a version
    bump, the page shows no checksum and says that it appears after the
    version is published, once a separate site update adds it; the version is
    read from that note and the site checksum is taken as the placeholder.
    When that version has a published release whose zip and ``.sha256`` the
    gate can download and read, with a well-formed manifest that the zip
    hashes to, the page fails as drift.
    When the release is published but the gate cannot download or read those
    assets, the manifest is malformed or the zip does not hash to it, or
    when the release status cannot be read or is neither 200 nor 404, the
    comparison cannot run and reports no drift. Exit codes below gives the
    code for each outcome. With no published release (status 404), the page
    is held to the rules for an unpublished release below, which pass only
    in the pre-tag window. Without the note, the version is read from the
    first sentence that names the published checksum's version and the
    checksum from the first checksum element. The gate is whole-page
    equality: the page must equal, byte for byte, the page that
    ``tools/build-site.py`` renders at base /
    from the committed sources for that version, its tag and that checksum or
    the placeholder (rendered_verify_page, verify_page), whatever version
    SKILL.md names, as ``tools/check-release-links.py`` requires of the same
    page for ``release.json``. The page it reads is ``site/verify/index.html``
    of the checked-out commit, not the deployed site, so the gate fetches no
    page of https://cleanlanguage.ai/, and a deploy that Cloudflare Pages has
    not finished cannot fail the push run of the commit it deploys. Any other
    page is refused, whatever it adds, removes or hides: a contradicting step,
    markup such as ``noscript``, ``select`` or a misnested ``details`` around
    or before the download block, an inline script, or a second checksum in
    any form, its groups joined by U+200B or by dots included. So does a page
    that a browser shows the same way, such as one with a double space in
    step 1 or with the html element's attributes in another order: the
    committed page is always the generator's render, so the remedy is to run
    ``tools/build-site.py``. While ``site-src/site.json`` names a base other
    than /, a draft is staged: ``tools/build-site.py`` writes only the draft,
    not the live pages, and the gate still renders this page at base / from
    the sources, the draft's changes included. So a correct live page that
    the draft renders differently is refused, and running
    ``tools/build-site.py`` cannot clear it; the report then says that a
    draft is staged and that promotion, after the owner approves it, is the
    remedy (staged_draft, draft_advice): the pull request of step 5 under
    "Staging at /draft/ and promotion" in ``.baseline/README.md``, of which
    ``tools/build-site.py --base / --promote`` is 1 step. Every page that is
    not the render is refused, whether or not a draft is staged. For a clearer
    report, the gate first applies the rule that
    ``tools/check-release-links.py`` also applies (download_block_problems),
    and reports the equality only for a page that keeps it: the page carries
    the download block that ``tools/build-site.py`` renders for that version
    and checksum (download_block) exactly once, byte for byte, where build()
    writes it, and no other part of the page, comments, scripts and hidden
    elements included, carries the checksum element's id, the class ``sum``,
    the not-yet-published note or the earlier note it replaced (that the
    checksum "appears here once that version is published"), "published
    checksum" wording, a 64 digit hexadecimal value (in its text, also in
    groups split by whitespace, hyphens or colons), a link to a ``.sha256``
    file or to a path that ``site/_redirects`` sends there, or a step that
    tells the reader not to install the file. Either note is refused in the
    page as written, in its decoded text and comments, and in each decoded
    attribute value, such as an ``aria-label`` or a ``title``, when the letters
    of that text spell it in order, in any letter case. A character that is not
    a letter between them is ignored, such as white space, punctuation or a
    default ignorable code point such as a soft hyphen or a zero width joiner,
    and in the decoded text so is the markup between them, the end of 1
    paragraph and the start of the next included. A letter replaced by a letter
    of another script that looks the same, or a letter added or left out, still
    hides the note from the rule. A page whose comments nest too deeply for
    the rule's reader breaks the rule too, never an uncaught RecursionError.
    ``site/_redirects`` is a required file in either state, read as bytes and
    decoded as UTF-8, and one that holds a carriage return anywhere is refused,
    naming its line, before the page is compared with the render. A page that
    is not the render or breaks the rule, or shows the placeholder as the published
    checksum, is refused before any release is read, and the gate also stops
    there when the generator cannot render the block or, for any reason it
    refuses a build, the page. A page that passes is the render, so it shows
    the checksum it was read by in its checksum element, or the note for the
    zero placeholder; when the gate can download and read the published
    release's zip and ``.sha256``, with a well-formed manifest that the zip
    hashes to, the comparison below holds that checksum, or the placeholder, to
    the published one.
  - The equality holds the page to the generator, not the generator to what
    it should write. A change to ``site-src/pages/verify.html``, to the
    generator code that renders the page, or to what its head loads, made in
    the sources and regenerated, is refused above, before any release is
    read, only when it fails 1 of the checks above, such as the check that
    the page carries the not-yet-published note or a checksum element and the
    sentence that names its version (which deleting ``{{release.sum_block}}``
    from ``site-src/pages/verify.html`` fails) or the rule above
    (download_block_problems), which a plain 64 digit hexadecimal value added
    at the end of the document breaks. Any other such
    change passes these checks of the page, as a second checksum in the page
    source whose groups are joined by dots does, and as a zip file name for
    another version written in place of the current one does.
    ``tools/test-build-site.py`` pins the whole rendered page in each state
    (VERIFY_PAGE_PIN), so a change to the page as rendered for the stand-in
    release fails there until the pin is updated on purpose. The pin
    holds the page as rendered for a stand-in release (PIN_VERSION,
    PIN_CHECKSUM) and the stand-in date PIN_DATE, and the same test requires
    the render for ``site-src/release.json`` at the
    ``modified`` dates in ``site-src/site.json``, which
    ``tools/check-release-links.py`` requires this page to be, and the render
    for that version with the checksum "a" * 64 and the verify page's
    ``modified`` date 2099-12-31, to be the pinned rendering of the same
    state with the stand-in values replaced (check_committed_render). A
    generator change that renders differently only for sets of release
    values and date that none of these renders uses passes the pin, that
    comparison and, once regenerated, these checks of the page, until the
    committed ``release.json`` and verify page ``modified`` date become a set
    it renders differently for; the test runs on every pull request and push
    to ``main`` (``site-draft.yml``), so it fails then.
    The site has no stylesheet of its own: SITE_CSS_PIN in that test is None,
    so a file added at ``site-src/assets/site.css`` fails there on that pin
    and, since the generator then links it on the page, on VERIFY_PAGE_PIN.
    ``tools/check-release-links.py`` names the
    stylesheet and script files the page loads and the gate that pins each,
    and what else refuses such a file.
  - If the release ``vX`` for that version is not published yet, the pass is
    conditional. The site is ahead of the release in the 1 state this gate
    passes only when it names the current skill version (``Version:`` in
    ``cleanlanguage/skills/cleanlanguage/SKILL.md``), the page carries the
    not-yet-published note, and the tag ``vX`` does not exist yet, which is the
    pre-tag window the release runbook creates. In that window the SKILL.md
    ``Released:`` line is still checked, with no further network call: a
    malformed line exits 3, and a line missing above the undated baseline
    fails. Before the tag, no checksum for the version is published, so a page
    that shows a well-formed checksum as published there (the previous
    version's digest or a locally built one passed to
    ``tools/set-release-links.py``) is an inconsistency and fails, the Released
    line still checked and the more severe code winning.
    ``tools/build-site.py`` refuses a checksum close to the zero placeholder
    (56 or more of its 64 digits 0), such as a mistyped placeholder, so a page
    that shows one is not the render and is refused before any release is read.
    A different version with no release is a real inconsistency and fails. An
    existing tag with no published release is a deleted or unfinished release
    and reads as unverifiable, as does a release or tag status that cannot be
    read or is neither 200 nor 404; on each such path the SKILL.md
    ``Released:`` line is still checked with no further network call, and the
    more severe code wins. When the release status of the version the site
    names cannot be read, or is neither 200 nor 404, and SKILL.md names a
    different version, the release-date check below probes the release SKILL.md
    names instead. 1 broken state stays invisible to this check: a bump that
    updated both the verify page and SKILL.md but whose tag was never pushed is
    indistinguishable from the pre-tag window by repository state alone.
  - If the release exists, downloads the version-named zip and its ``.sha256``,
    proves the release is self-consistent (the zip hashes to its own manifest),
    and requires the site's displayed checksum, or the placeholder while the
    page carries the note, to equal that published digest: a difference is
    drift. A download or read that fails, a malformed manifest or a zip that
    does not hash to it stops only this comparison, and the release-date
    check below still runs.
  - Separately, and whatever version the site names, checks the release for
    the version SKILL.md names on its own terms: it probes that
    release; on 200 it requires the SKILL.md ``Released:`` line to admit the
    UTC day of the release ``published_at`` record (that day, or a day as
    close to it as ``tools/skill-release-date.py`` allows; its
    ``confirm_published`` op decides that alone, for this gate as for the
    release workflow, and the gate compares no 2 days itself) and requires
    the release
    record to be immutable (``immutable`` exactly true, so its assets and
    record cannot have been replaced since publication); on 404 it checks the
    tag exactly as the same-version path does, so only a confirmed absent tag
    means the release is not published yet and the date comparison is skipped
    (a line missing above the undated baseline still fails there, as in the
    pre-tag window), while an existing tag, or a tag whose status cannot be
    read or is neither 200 nor 404, cannot be verified; any other release
    status cannot be verified. The line may be absent only when that version
    is at or below the undated baseline declared in
    ``tools/skill-release-date.py``; the line and that rule are read first,
    and then no network call is made for the date check at all. An undated
    release at or below that baseline is therefore not checked for
    immutability either. The meaning of ``published_at`` is an assumption,
    isolated in ``release_day_from_published_at`` in that tool; see its
    docstring.
  - The hosted plugin side (plugin_side_code), in the state that the committed
    ``site/downloads/SHA256SUMS`` records, is checked in the pre-tag window
    and whenever the release the site names is published. The unhosted state,
    that file absent: nothing is hosted, no gh call is made for the plugin
    side, no ``cleanlanguage*`` entry other than the real hosted
    instructions files (INSTRUCTIONS; an entry at one of those names that is
    not a regular file exits 3)
    under ``site/downloads/`` may be committed, and no line of
    ``site/_redirects`` naming ``cleanlanguage-plugin`` or matching
    HOSTED_SKILL_LINE may be committed; the unhosted
    layout itself is refused from FIRST_PAIRED_VERSION on (below), in the
    pre-tag window as in the published state. The pre-tag
    state, the page carrying the not-yet-published
    note: the plugin side keeps the previously hosted version, so with no gh
    call the file must be 2 lines in sha256sum form (SUMS_LINES) whose skill
    line and plugin line name the same version, that version must be below
    the SKILL.md version, and the committed plugin zip it names must hash to
    its plugin line. In that window the hosted plugin zip and ``SHA256SUMS``
    are bound only to each other and to that bound: no gate binds them to a
    published release, since no gh call is made. The same is so there of the
    flat zip of a hosted version that is due and of its sidecar, which are
    bound only to each other (the flat side, below). The published state, the page
    showing a published checksum of a published release: the file is held to
    the same form, the same version rule and the same hash of the zip to its
    line, and the gate also downloads that
    release's ``cleanlanguage-plugin-<v>.zip.sha256`` and ``SHA256SUMS``
    through the same release-asset route as the zip above
    (published_plugin_assets), and requires the plugin line of the committed
    ``SHA256SUMS`` to name that version and give the published digest, its
    skill line to give the skill digest verified above (the published skill
    zip hashing to its own manifest), the committed hosted zip to hash to the
    plugin digest, and the committed ``SHA256SUMS`` to be byte-equal to the
    published one.
    The hosted skill side and the pair latch: outside the unhosted state the
    gate reads, of the hosted files, only the committed ``SHA256SUMS``, the
    4 pair files of the hosted version, the version that ``SHA256SUMS``
    names, and, when that version is due (flat_due), its 2 flat files (the
    flat side, below); no file of an older kept pair is read. The committed skill zip of that version, when
    it is hosted, is held to the skill line of the committed ``SHA256SUMS``,
    each committed ``.zip.sha256`` sidecar of its skill zip and its plugin zip is held
    to its zip's digest and name, '<digest>  <zip name>' with 1 LF (to
    that zip's line in ``SHA256SUMS`` when the zip
    is absent), and such a sidecar that is not a regular file, a broken
    symbolic link included, exits 3. From FIRST_PAIRED_VERSION the hosted
    version must be a complete pair,
    so the unhosted layout is refused whenever the page's release
    is at or above it, and the plugin-only layout whenever the hosted
    version is at or above it or the release due (the SKILL.md version in
    the pre-tag state, the page's release otherwise) is above it
    (above_first_paired), in the
    pre-tag window as in the published state; in
    every state a hosted pair file of the hosted version pulls in the rest
    of its pair.
    The flat side: for a hosted version that is due (flat_due), the gate
    also reads, with no gh call, that version's
    ``cleanlanguage-flat-<v>.zip`` and its ``.zip.sha256`` sidecar, the last
    2 names of hosted_names, in the pre-tag state as in the published one.
    Both are then due with the 4 files of the pair, 6 files, an entry at either
    name that is not a regular file exits 3, and the sidecar is held to the
    flat zip's digest and name, '<digest>  <zip name>' with 1 LF;
    ``SHA256SUMS`` never names the flat zip. In the published state, when
    the page's release is due, the gate also downloads that release's
    ``cleanlanguage-flat-<v>.zip.sha256`` (published_flat_sidecar), after
    the comparisons of the plugin side, and requires the hosted flat zip to
    hash to the digest it gives and the hosted flat sidecar to be byte-equal
    to it. The gate requests a flat asset in no other state and for no
    release that is not due. In the unhosted state, a page that names a
    release that is due as published fails, also below FIRST_PAIRED_VERSION.
    The gate opens no archive, so it does not compare the entries of the
    flat zip with those of the skill zip.
    A published asset the gate cannot download or read, or that is malformed,
    stops only this comparison. Every check that needs only the committed
    ``SHA256SUMS``, the hosted files it reads, SKILL.md and the verify page
    runs before
    the state branch, in both hosted states, so a problem it finds is reported
    before any stop of the download.
    Like the verify page, these are files of the
    checked-out commit; the gate fetches no page of the site. Each folder on
    the path of a file read under ``site/`` (``site/`` and ``site/downloads/``)
    is read with lstat first: a symbolic link there, also a broken one, or an
    entry that is not a folder exits 3, so a link at ``site/downloads`` is never
    read as the unhosted state; only an absent ``site/downloads/`` is.
    Scope against check 9: in the pre-tag and published states, a stray
    ``cleanlanguage*`` entry or 2nd plugin zip under ``site/downloads/``,
    the completeness, the 5-pair cap and the not-above-current bound of the
    older kept version pairs, the bytes, digests and file types of those
    older pairs' zips and sidecars (this gate reads no hosted file other than
    ``SHA256SUMS``, the hosted version's 4 pair files and, when that version
    is due, its 2 flat files), and every
    ``site/_redirects`` line
    this gate
    does not read there (the plugin latest line, the skill-side lines and
    any hijacked hosted path included) are held by check 9
    (``tools/check-release-links.py``), not by this gate; in the unhosted
    state this gate fails every committed ``cleanlanguage*`` entry other
    than the real hosted instructions files under ``site/downloads/`` and
    any plugin or hosted skill line of ``site/_redirects``.

Requires the ``gh`` CLI and, in CI, ``GH_TOKEN`` with ``contents: read``.

Exit codes:
  0  every check that ran passed: the site checksum matches the published
     release the site names and the release-date check of the version SKILL.md
     names passes, or the site is ahead of an unpublished release in the
     pre-tag window (it names the current skill version and carries the
     not-yet-published note, the tag does not exist yet, and the SKILL.md
     Released line is well formed, and present above the undated baseline)
  1  drift or inconsistency: the release the site names is published, the gate
     can download and read its zip and ``.sha256``, the manifest is well formed
     and the zip hashes to it, and the site shows a different checksum or
     carries the note that the checksum appears after that version is
     published, once a separate site update adds it, or the site names an
     unreleased version that is not the current skill version, or it shows a
     checksum as published while the release the site names and its tag do
     not exist, or the SKILL.md Released date does not admit the UTC day of
     the ``published_at`` record of the release SKILL.md names, or the
     Released line is missing above the undated baseline (also in the pre-tag
     window),
     or the hosted side breaks its state: in the unhosted state a
     ``cleanlanguage*`` entry other than the real hosted instructions files,
     a plugin line or a hosted skill line is committed, the unhosted
     layout itself stands at or above FIRST_PAIRED_VERSION, or the page names
     a release that is due (flat_due) as published; in the pre-tag
     or published state the
     committed ``site/downloads/SHA256SUMS`` is not 2 lines in sha256sum form,
     its skill line and plugin line name different versions, the hosted
     plugin zip it names does not hash to its plugin line, the hosted
     version's skill zip, when hosted, does not hash to its skill line, a
     hosted ``.zip.sha256`` sidecar of its skill zip and its plugin zip
     does not give its zip's digest and name, or a file of the hosted
     version's pair is missing
     while another of its pair files is hosted, the hosted version is at or
     above
     FIRST_PAIRED_VERSION or the release due is above it (the plugin-only
     layout at or above the latch, and the one a release above the latch
     keeps, included), or the hosted version is due (flat_due) and its flat
     zip, its flat sidecar or another file of its pair is missing, or its
     flat sidecar does not give the flat zip's digest and name; in the pre-tag state the
     version that file names is not below the SKILL.md version (a SKILL.md
     version that is not X.Y.Z exits 3, below); in the published state that file names
     another version, its plugin line or the hosted zip differs from the
     published plugin ``.sha256``, it is not byte-equal to the published
     ``SHA256SUMS``, or its skill line differs from the skill digest verified
     above (the published skill zip hashing to its own manifest), also when
     it is byte-equal to a published ``SHA256SUMS`` that carries the same
     skill line, or, when the page's release is due (flat_due), the hosted
     flat zip does not hash to the digest of the published flat ``.sha256``
     or the hosted flat sidecar is not byte-equal to it
  2  an argument was given: the check takes none and refuses it before it
     reads any file that it checks and before any gh call. Otherwise, could
     not verify: a gh call that cannot be run or whose status or value
     the gate cannot read; a status other than 200 or 404 for a release or a
     tag the gate reads; a tag the gate reads that exists with no published
     release; for the release the site names, when it is published, a zip or
     ``.sha256`` the gate cannot download or read, a malformed manifest, or a
     zip that does not hash to its manifest, and, in the published state, a
     plugin ``.sha256`` or ``SHA256SUMS`` the gate cannot download or read or
     that is malformed, and there, when the page's release is due (flat_due),
     a flat ``.sha256`` the gate cannot download or read or that is malformed;
     or, for the release SKILL.md names, when it is published and SKILL.md has
     a Released line or names a version above the undated baseline, an
     ``immutable`` field that is not exactly true, or, with a Released line, a
     ``published_at`` that is malformed
  3  a required file is missing, is not a regular file or could not be read,
     among them, outside the unhosted state, ``site/downloads/SHA256SUMS``,
     the hosted plugin zip it names and, when hosted, the hosted version's
     skill zip and that version's 2 hosted
     ``.zip.sha256`` sidecars and, when that version is due (flat_due) and
     they are hosted, its flat zip and flat sidecar (the only hosted files
     this gate reads), and
     in any state an entry at a real hosted
     instructions file name that is not a regular file; ``site/_redirects`` is not UTF-8 or
     holds a carriage return anywhere; in any state a ``site/downloads/``
     that exists but cannot be listed, or a ``site/`` or ``site/downloads/``
     (or any other folder on the path of a required file) that is a symbolic
     link, also a broken one, or is not a folder; the verify page, when it does not carry the
     not-yet-published note, has no checksum element, shows a checksum that is
     not a 64 character lower-case SHA-256 or that is the zero placeholder, or
     does not state which version its checksum belongs to; the verify page is
     otherwise not the page the generator writes for the state it shows, or the
     generator could not render its download block or the page (see Behaviour);
     SKILL.md has no ``Version:`` line, its first ``Version:`` line is not a
     bare X.Y.Z version, or, when SKILL.md has no Released line, the extractor
     rejects that version; the SKILL.md Released line is malformed; a call of
     tools/skill-release-date.py, which runs in a child process, did not give a
     result the gate could accept (see run_release_date_child); or SIGCHLD
     could not be reset to its default disposition (see reset_sigchld)

When the verify page passes its own checks and the release it names is
published, the release-date check, the site-checksum comparison and the check
of the hosted plugin side all run, and each reports any failure it finds, also
when the comparison stops because the download fails, the downloaded assets
cannot be read, or the manifest is malformed or undecodable, so neither failure
hides the other. When that release returns a status other than 200 or 404, or a
status that cannot be read while SKILL.md names a different version, and when
the site names an unreleased version that is not the current skill version, the
comparison does not run: the gate reports a release it could not verify, or the
inconsistency, and the release-date check still runs. When SKILL.md names a
different version from the site, that check reports any failure it finds; when
it names the same version, it reads no release record, so it compares no date
and no immutable field. Within the date check of a published release, a
Released line missing above the undated baseline does not hide an immutable
field that is not exactly true: both are reported and the more severe 2 wins.
The extractor is probed inside main, not at import, so a probe that ends in
exit 3 is reported and contributes 3 while the checksum comparison still runs
and reports. The gate then exits with the most severe code, the highest one (3
over 2 over 1 over 0), since 2 and 3 mean a check could not complete.

Before it starts any child, main resets SIGCHLD to its default
disposition (reset_sigchld), because an ignored SIGCHLD, inherited across
exec from the caller, makes the kernel reap each child as it ends, so the gate
could not see an extractor child end, and the exit status of a gh child would
be lost. The verdict therefore does not depend on that inherited state; when
the reset fails, the gate exits 3 before it starts any child.

The extractor runs in a separate python3 -I child for each call
(run_release_date_child), so extractor code never runs in this process, and
what it does to its own process, such as exiting, raising, rewriting a
global, or signalling itself, acts on the child. The timeout applies to each
child: a gate run starts several children, and the gate waits for each child
for up to CHILD_TIMEOUT_SECONDS and then, after a kill, for up to
REAP_GRACE_SECONDS more before it reaps the child, so these waits can hold
the gate for up to their sum on each call (the residual below is outside
these bounds). The gate takes a result from a child only when the child
exits 0 and prints exactly 1 JSON object that matches the contract, and
it reads only a bounded part of what the child prints (see RESULT_LIMIT).
While the child runs, an ordinary write cannot grow any 1 file it writes
past its cap: output_cap(limit) bytes, 1 byte past the larger read bound,
or a lower file size limit the caller set, soft or hard (applied_cap). The
cap is RLIMIT_FSIZE, set in the child before exec as both its soft and its
hard limit, so a child without CAP_SYS_RESOURCE, and any process it starts
without it, cannot raise it. After the wait, a child whose stdout or stderr
has a final size that reached that cap, including a lower limit the caller
set, is unavailable, and the reason names that cap. Residuals: RLIMIT_FSIZE
limits the logical size of a file, not the disk space allocated to it, so
deliberate child code can reserve disk blocks past the end of a file (with
fallocate, for example) without growing it; the cap is not compared with
the free space of the file system, so a file below the cap can still run
out of space; the check reads only the final size, so a child that fills
stdout to the cap, truncates it and writes a valid reply is accepted; the
cap applies to each file, not to their total, so a child can write any
number of files, each up to the cap; the cap limits how far a write can
extend a file, so a file already larger than the cap keeps its size and
its content can still be changed;
a child, or a process it starts, that holds CAP_SYS_RESOURCE (as a gate
run as root gives it) can raise the hard limit and then the soft one, so
the cap holds only until it raises it; and its stdin file has the same cap
but is not checked, so a child that fills it and still replies validly
keeps its verdict.
Every other outcome of a child that the gate observes exits 3 with its
report, never 2, 1, or 0. On a normal end and on a timeout, the gate kills
the process group of the child before it reaps the child, or exits 3 when it
cannot; on the other paths described in run_release_date_child it may
not. The gate reaps a child only once it has seen that child end, and when
it sees no end within REAP_GRACE_SECONDS of a kill, it exits 3 and leaves
the child unreaped. A process the child started is killed with the group
only while it is in the group: a process that leaves the child's process
group, by any means, can outlive the gate.
Separation is not a sandbox. The child runs with the uid, filesystem, and
network of the gate, so extractor code can do whatever that uid can do,
including writing files, reaching the network, and signalling the gate.
While the child runs, its ordinary writes cannot grow any 1 file past its
cap, except as the residuals above state, but the child can still reserve
disk blocks past the end of a file, create any number of files and write
to each up to the cap, and use CPU and memory. A signal
it sends to the gate acts on the gate as that signal acts on any process:
it can interrupt, stop, or end the gate outside the exit codes above, and
no bound of the gate limits its effect.
More generally, extractor code can act on the gate and on its own children
through the uid, by signals, tracing, resource limits, or any other means
that uid has, and so can hold, stop, or end the gate, or keep from the gate
what a child does, beyond any bound of the gate and outside the exit codes
above. A report of the gate states what the gate saw, which such action can
make differ from what the child did. If the gate is killed while it waits,
the child, in its own session, can be left running. Each call reads the
extractor file afresh, so a file replaced during a run can give different
calls different code. The extractor remains the authority on content, so
changed extractor code that returns a wrong but well-formed answer, or
classifies a value as malformed, is not detectable here, as it never was;
the stderr the gate relays on a failure is extractor-controlled text, as the
error text it reported was before.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import resource
import signal
import stat
import subprocess
import sys
import tempfile
import time
import types
import urllib.parse
from html.parser import HTMLParser
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
VERIFY_PAGE = REPO_ROOT / "site" / "verify" / "index.html"
REDIRECTS = REPO_ROOT / "site" / "_redirects"
SKILL = REPO_ROOT / "cleanlanguage" / "skills" / "cleanlanguage" / "SKILL.md"
DOWNLOADS = REPO_ROOT / "site" / "downloads"
REPO = "jposluns/cleanlanguage"
# site/downloads/SHA256SUMS, and the published SHA256SUMS, as tools/check-release-links.py reads it: the skill zip line
# and then the plugin zip line, each in sha256sum form and ended by 1 LF; read as bytes, so a CR is refused. Each
# version component is canonical (no leading zero), so no 2 spellings name 1 version.
SUMS_LINES = re.compile(rb"([0-9a-f]{64})  cleanlanguage-((?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*))\.zip\n"
                        rb"([0-9a-f]{64})  cleanlanguage-plugin-((?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*))\.zip\n")
# The hosted instructions static files, the 1 cleanlanguage-named family under site/downloads that is not a hosted
# zip family: cleanlanguage-instructions.md and its 3 committed size-labelled renderings (8k, 11k and 29k), anchored to those exact file names, so
# the unhosted scan of check_plugin_side lists every other cleanlanguage* entry, a near-miss name such as a bare
# cleanlanguage-instructions, cleanlanguage.zip or cleanlanguage-instructions.zip included, and refuses any entry at
# one of the real names that is not a regular file. tools/set-release-links.py, tools/check-release-links.py,
# tools/check-headers.py and tools/check-release-checksum-live.py carry this pattern with the same text;
# tools/test-release-links.py holds the 4 equal.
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
# The first release that publishes the plugin zip and SHA256SUMS on GitHub. From this version on, the verify page
# links to the plugin zip of the release it names, and the published state downloads that zip and checks it against
# the published SHA256SUMS (github_plugin_zip_code).
FIRST_PLUGIN_RELEASE = "1.0.17"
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


def read_regular_nofollow(path: Path) -> bytes:
    """The bytes of ``path``, opened without following a symbolic link in its last component (O_NOFOLLOW) and
    read only when the opened descriptor is a regular file, so the file checked is the file read. A symbolic link
    raises OSError (ELOOP); any other file that is not regular raises OSError naming that; an absent path raises
    FileNotFoundError."""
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

# The verify page's checksum element exactly as tools/build-site.py writes it, from which the gate reads the
# checksum and the version that select the download block it requires (download_block_problems).
DISPLAYED_SUM = re.compile(r'<code class="sum" id="published-checksum">([^<]*)</code>')
DISPLAYED_VERSION = re.compile(r"published checksum for version ([0-9][0-9.]*) is")
# The verify page's note while site-src/release.json holds the zero placeholder (tools/build-site.py, sum_tokens).
PENDING_VERSION = re.compile(r"The checksum for version ([0-9][0-9.]*) appears here after that version is published, "
                             r"once a separate site update adds it; compare the checksum of your file with it then\.")
PLACEHOLDER = "0" * 64
# What download_block_problems refuses outside the download block, as tools/check-release-links.py reads it, and the
# address of the verify page, against which it resolves a relative link. PENDING_NOTE matches the note and the
# earlier note it replaced, which said that the checksum "appears here once that version is published", in the
# letters (letters) of the page as written, of its decoded text and comments, and of each decoded attribute value, so
# white space, punctuation and a code point of IGNORABLE, such as a soft hyphen, between them do not hide it, nor, in
# the decoded text, the markup between 2 paragraphs.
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
SHA256 = re.compile(r"^[0-9a-f]{64}$")
SKILL_VERSION = re.compile(r"^Version:[ \t]*([0-9]+\.[0-9]+\.[0-9]+)[ \t]*$", re.M)
VERSION_LINE = re.compile(r"^Version:[^\n]*", re.M)

# The 1 shared strict Released-line extractor, run as a separate
# python3 -I child with a JSON request and reply (see run_release_date_child)
# so this gate applies the same grammar, the same baseline, and the same single
# published_at interpretation as every other caller.
RELEASE_DATE_TOOL = Path(__file__).resolve().parent / "skill-release-date.py"

# The bounds on 1 extractor child. CHILD_TIMEOUT_SECONDS applies to
# each child separately (see the module docstring); on a timeout the gate
# kills the process group of the child where it can, and exits 3. After a
# kill, the gate waits at most REAP_GRACE_SECONDS to see the child end before
# it reaps it, and exits 3, leaving it unreaped, when it sees no end, so no
# reap blocks the gate. Of what the child prints, the gate reads at most
# STDERR_LIMIT bytes of stderr and 1 byte more than the stdout bound, which is
# RESULT_LIMIT bytes plus ECHO_BYTES_PER_CHARACTER bytes for each character of
# the request argument, so a longer stdout is refused and the memory a reply
# takes stays bounded by the request the gate already holds.
# ECHO_BYTES_PER_CHARACTER is the most bytes 1 character can take through
# repr and then ASCII JSON (a printable character outside the basic plane
# becomes a surrogate pair of 2 \uXXXX escapes, 12 bytes); the allowance is
# there so that a malformed message that echoes the argument keeps its verdict
# (see test_an_echoed_request_of_any_size_keeps_its_verdict). While the
# child runs, an ordinary write cannot grow a file past
# applied_cap(output_cap(limit)) bytes (RLIMIT_FSIZE, soft and hard), and
# after the wait a stdout or stderr file whose final size, checked with fstat,
# reached the cap exits 3 naming the cap (see the module docstring for what
# this does not bound).
CHILD_TIMEOUT_SECONDS = 20
REAP_GRACE_SECONDS = 5
RESULT_LIMIT = 65536
ECHO_BYTES_PER_CHARACTER = 12
STDERR_LIMIT = 4096

# The exit code of an internal failure of the extractor itself.
EXTRACTOR_INTERNAL_ERROR = 6

DAY_FORM = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
BASELINE_FORM = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")


def _is_day(value) -> bool:
    return type(value) is str and DAY_FORM.fullmatch(value) is not None


def _is_flag(value) -> bool:
    return type(value) is bool


def _is_version(value) -> bool:
    return type(value) is str and BASELINE_FORM.fullmatch(value) is not None


# The JSON contract of the extractor --json mode: for each op, the check its
# value must pass, what that check requires (for the report), and the outcomes
# the op may reply with. Types are checked by identity, so 0, 1, or "true" is
# never read as a bool.
RELEASE_DATE_CONTRACT = {
    "extract": (_is_day, "a YYYY-MM-DD string", ("value", "absent", "malformed")),
    "requires_release_date": (_is_flag, "a JSON true or false", ("value", "malformed")),
    "release_day_from_published_at": (_is_day, "a YYYY-MM-DD string", ("value", "malformed")),
    "baseline": (_is_version, "a bare X.Y.Z version string", ("value",)),
    "confirm_published": (_is_day, "a YYYY-MM-DD string", ("value", "malformed", "refused")),
}

# The exact key set of a reply with each outcome. refused is a reply of
# confirm_published only: a publication day that the Released line does not
# admit.
REPLY_KEYS = {
    "value": frozenset({"op", "outcome", "value"}),
    "absent": frozenset({"op", "outcome"}),
    "malformed": frozenset({"op", "outcome", "message"}),
    "refused": frozenset({"op", "outcome", "message"}),
}


def _unavailable(message: str) -> None:
    print(f"check-release-checksum-live: {message}", file=sys.stderr)
    raise SystemExit(3)


class ReleaseDateMalformed(Exception):
    """The extractor's ``Malformed`` verdict on content, re-raised under a
    class this gate owns, so no caller looks the extractor class up."""


class ReleaseDateRefused(Exception):
    """The extractor's ``Refused`` verdict, re-raised in the same way: a
    well-formed publication day that the Released line does not admit."""


class _RepeatedKey(Exception):
    """A JSON object in a reply names 1 key more than once."""


def _object_without_repeated_keys(pairs: list) -> dict:
    """Build a JSON object from its ``pairs``, refusing a repeated key, so
    a reply is never read with the last of 2 values winning."""
    keys = [key for key, _ in pairs]
    if len(set(keys)) != len(keys):
        raise _RepeatedKey()
    return dict(pairs)


def _wait_unreaped(proc: subprocess.Popen, timeout: float) -> bool:
    """Wait up to ``timeout`` seconds for the child ``proc`` to end, without
    reaping it (os.waitid with WNOWAIT), so neither its pid nor the group id
    it leads can be reused while the gate may still signal them. Returns
    True when the child has ended and False on a timeout. WNOHANG with a
    short sleep bounds the wait, as Popen.wait does with a timeout."""
    deadline = time.monotonic() + timeout
    delay = 0.0005
    while os.waitid(os.P_PID, proc.pid, os.WEXITED | os.WNOWAIT | os.WNOHANG) is None:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return False
        delay = min(delay * 2, remaining, 0.05)
        time.sleep(delay)
    return True


def _reap(proc: subprocess.Popen) -> str | None:
    """Reap the child ``proc`` once the gate sees it end, waiting at most
    REAP_GRACE_SECONDS for that with the same non-blocking poll as the main
    wait (_wait_unreaped), so the reap never blocks the gate. Returns None
    once the child is reaped, or the reason when the gate saw no end within
    that grace; the child is then left unreaped."""
    if not _wait_unreaped(proc, REAP_GRACE_SECONDS):
        return (
            f"could not be reaped (the gate saw no end of it within "
            f"{REAP_GRACE_SECONDS} seconds after its kill)"
        )
    proc.wait()
    return None


def _kill_group(proc: subprocess.Popen, ended: bool) -> str | None:
    """Kill the process group of the child ``proc``, which has not been
    reaped yet, so neither its pid nor the group id it leads can have been
    reused, and then reap the child (see _reap); ``ended`` is whether the
    child has already ended. Returns None, or the reason when the group
    could not be killed or the child could not be reaped: when the group
    could not be killed, the gate tries to kill the child itself when
    ``ended`` is false, and reaps the child only when it has ended or that
    kill succeeded, so it never waits on a child it could not kill."""
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    except OSError as error:
        problem = f"could not kill the process group of its child ({type(error).__name__}: {error})"
        if not ended:
            try:
                os.kill(proc.pid, signal.SIGKILL)
            except OSError:
                proc.poll()
                return problem
        unreaped = _reap(proc)
        return problem if unreaped is None else f"{problem}, and {unreaped}"
    return _reap(proc)


def output_cap(limit: int) -> int:
    """The size limit, in bytes, on each file the child writes, under
    ordinary writes: 1 byte past the larger of the 2 read bounds
    (``limit + 1`` bytes of stdout and STDERR_LIMIT bytes of stderr), so a
    reply 1 byte too long is still read and refused as too long. An
    ordinary write cannot extend a file past the cap. For what the cap
    does not bound, see the residuals in the module docstring."""
    return max(limit + 1, STDERR_LIMIT) + 1


def applied_cap(cap: int) -> int:
    """The file size limit the child gets, as both its soft and its hard
    limit: the lowest of ``cap``, a finite inherited soft limit and a
    finite inherited hard limit. A lower soft limit the caller set is kept
    for the child rather than raised, and a lower hard limit is one that a
    process without CAP_SYS_RESOURCE cannot raise."""
    soft, hard = resource.getrlimit(resource.RLIMIT_FSIZE)
    for inherited in (soft, hard):
        if inherited != resource.RLIM_INFINITY and inherited < cap:
            cap = inherited
    return cap


def run_release_date_child(op: str, arg: str | None = None, **fields: str) -> dict:
    """Run the extractor once, as ``skill-release-date.py --json`` under
    ``sys.executable -I``, for the op ``op`` with ``arg``, or with the named
    values ``fields`` for an op whose request names its values (``expected``
    and ``published_at`` for confirm_published), and return its reply,
    checked against the contract (RELEASE_DATE_CONTRACT and REPLY_KEYS).

    The child gets an empty environment, the tool directory as its working
    directory, and its own session, so it leads a process group of its own.
    The request is written to a temporary file that is its stdin, and its
    stdout and stderr go to temporary files, so the gate never blocks on a
    pipe and reads only a bounded part of each. While the child runs, an
    ordinary write cannot grow any file it writes past
    applied_cap(output_cap(limit)) bytes, which is lower than
    output_cap(limit) when the caller set a lower file size limit
    (RLIMIT_FSIZE, set by limit_output before exec as both its soft and
    its hard limit), and after the wait a stdout or stderr file whose
    final size, checked with fstat, reached that cap exits 3 naming that
    cap before the exit code is read. The module docstring lists what the
    cap and this check do not bound. The wait, bounded by
    CHILD_TIMEOUT_SECONDS for this
    child, leaves the child unreaped. On a normal end and on a timeout, the
    process group of the child is then killed before the child is reaped,
    or the call exits 3 when the group cannot be killed; on the other
    paths this docstring describes it may not
    be. The child is reaped only once the gate sees it end, and when the
    gate sees no end within REAP_GRACE_SECONDS of the kill, the call exits 3
    and leaves the child unreaped (see _reap). A process the child started
    is killed with the group only while it is in the group, so a process
    that leaves the child's process group, by any means, can outlive the
    gate. A wait that reports the child is no longer a child of the gate
    (ChildProcessError) signals nothing, as its pid may be reused, and
    exits 3.

    This function returns only a reply from a child that exits 0 and whose
    stdout, within the bound (see RESULT_LIMIT), is exactly 1 ASCII JSON
    object, with no key repeated, that matches the contract. When it does
    not return, it exits 3 as unavailable, naming the reason and relaying at
    most STDERR_LIMIT bytes of the child stderr, or an exception passes
    through it; it never gives a content verdict, a pass, or a drift for any
    other outcome. Every Exception raised while the gate prepares, starts,
    waits for, kills, reaps, or reads its child exits 3 that way.

    A BaseException that is not an Exception, such as a KeyboardInterrupt,
    is not caught that way. When one reaches the gate while it waits, the
    gate kills the group and reaps the child before it passes on, or exits 3
    when the group cannot be killed or the child cannot be reaped; one
    raised anywhere else, including during that kill, passes on at once,
    and a child already started may then be left unkilled, unreaped, or
    both."""

    def fail(reason: str, printed: bytes = b"") -> None:
        message = f"{RELEASE_DATE_TOOL.name} {reason} in {op}, so the extractor is unavailable"
        shown = printed.decode("utf-8", errors="replace").strip()
        if shown:
            message += f"; it printed: {shown}"
        _unavailable(message)

    executable = sys.executable
    if not executable or not os.path.isabs(executable):
        fail(f"could not run (the interpreter path {executable!r} is not absolute)")
    values = dict(fields) if arg is None else {"arg": arg, **fields}
    request = {"op": op, **values}
    limit = RESULT_LIMIT + ECHO_BYTES_PER_CHARACTER * sum(len(value) for value in values.values())
    try:
        cap = applied_cap(output_cap(limit))

        def limit_output() -> None:
            # Runs in the child, before exec: an ordinary write cannot grow a
            # file past cap; the module docstring lists what the cap does
            # not bound. The cap is the hard limit too, so a child
            # without CAP_SYS_RESOURCE, or a process it starts without it,
            # can neither raise the soft limit past the cap nor raise the
            # hard limit.
            # The gate has no threads (it imports no threading, and
            # reset_sigchld already requires the main thread), so a
            # preexec_fn is safe here.
            resource.setrlimit(resource.RLIMIT_FSIZE, (cap, cap))

        with tempfile.TemporaryFile() as stdin, tempfile.TemporaryFile() as stdout, \
                tempfile.TemporaryFile() as stderr:
            stdin.write(json.dumps(request, ensure_ascii=True).encode("ascii"))
            stdin.seek(0)
            try:
                proc = subprocess.Popen(
                    [executable, "-I", str(RELEASE_DATE_TOOL), "--json"],
                    stdin=stdin, stdout=stdout, stderr=stderr, env={},
                    cwd=RELEASE_DATE_TOOL.parent, start_new_session=True,
                    preexec_fn=limit_output,
                )
            except OSError as error:
                fail(f"could not run ({type(error).__name__}: {error})")
            try:
                ended = _wait_unreaped(proc, CHILD_TIMEOUT_SECONDS)
            except ChildProcessError:
                # The child is no longer a child of the gate, so its pid and
                # group id may already be reused: neither is signalled.
                raise
            except BaseException:
                problem = _kill_group(proc, ended=False)
                if problem is not None:
                    fail(problem)
                raise
            problem = _kill_group(proc, ended)
            if problem is not None:
                fail(problem)
            stderr.seek(0)
            printed = stderr.read(STDERR_LIMIT)
            stdout.seek(0)
            data = stdout.read(limit + 1)
            capped = [name for name, handle in (("stdout", stdout), ("stderr", stderr))
                      if os.fstat(handle.fileno()).st_size >= cap]
    except Exception as error:
        # An Exception from the machinery of the gate itself exits 3, never
        # a traceback read as drift (exit 1); a BaseException that is not an
        # Exception, SystemExit from fail among them, passes through.
        fail(f"could not be run, waited for, or read ({type(error).__name__}: {error})")
    if capped:
        fail(f"wrote {' and '.join(capped)} up to the output cap of {cap} bytes", printed)
    code = proc.returncode
    if not ended:
        # Only what the gate saw is reported: it saw no end of the child
        # within the timeout, which is not proof that the child was running.
        fail(f"was not seen to end within {CHILD_TIMEOUT_SECONDS} seconds", printed)
    if code < 0:
        try:
            name = signal.Signals(-code).name
        except ValueError:
            name = str(-code)
        fail(f"was killed by signal {name}", printed)
    if code == EXTRACTOR_INTERNAL_ERROR:
        fail("failed unexpectedly (internal error)", printed)
    if code != 0:
        fail(f"exited {code}", printed)
    if len(data) > limit:
        fail(f"printed more than {limit} bytes", printed)

    def breach(rule: str) -> None:
        fail(f"printed a result that does not match the contract ({rule})", printed)

    try:
        reply = json.loads(data.decode("ascii"), object_pairs_hook=_object_without_repeated_keys)
    except _RepeatedKey:
        breach("a key appears more than once")
    except (ValueError, RecursionError):
        fail("did not print a JSON result", printed)
    if type(reply) is not dict:
        breach("not a JSON object")
    outcome = reply.get("outcome")
    if type(outcome) is not str or outcome not in REPLY_KEYS:
        breach("its outcome is not value, absent, malformed, or refused")
    if set(reply) != REPLY_KEYS[outcome]:
        breach(f"a result with outcome {outcome} has exactly the keys {', '.join(sorted(REPLY_KEYS[outcome]))}")
    if type(reply["op"]) is not str or reply["op"] != op:
        breach(f"it answers an op other than {op}")
    check, expected, outcomes = RELEASE_DATE_CONTRACT[op]
    if outcome not in outcomes:
        breach(f"{outcome} is not a result of {op}")
    if outcome == "value" and not check(reply["value"]):
        breach(f"the value is not {expected}")
    if outcome in ("malformed", "refused") and type(reply["message"]) is not str:
        breach("the message is not a string")
    return reply


def release_date_call(name: str, *args, **fields):
    """Run the extractor op ``name`` with ``args``, or with the named values
    ``fields``, in a child of its own (see run_release_date_child) and map
    its reply: a ``value`` reply returns the value, an ``absent`` reply
    returns None, a ``malformed`` reply, the extractor's ``Malformed``
    verdict on content, is raised as ``ReleaseDateMalformed`` with its
    message, and a ``refused`` reply, its ``Refused`` verdict, as
    ``ReleaseDateRefused`` with its message. run_release_date_child
    returns only a reply that matches the contract, so no other outcome of
    a child reaches this mapping (see run_release_date_child for what it
    does instead)."""
    reply = run_release_date_child(name, *args, **fields)
    if reply["outcome"] == "malformed":
        raise ReleaseDateMalformed(reply["message"])
    if reply["outcome"] == "refused":
        raise ReleaseDateRefused(reply["message"])
    if reply["outcome"] == "absent":
        return None
    return reply["value"]


def reset_sigchld() -> None:
    """Reset SIGCHLD to its default disposition before the gate starts any
    child. An ignored SIGCHLD, inherited across exec from the caller, makes
    the kernel reap each child as it ends, so os.waitid would report ECHILD
    for every extractor child and the exit status of a gh child would be
    lost. Exits 3 when the disposition cannot be reset, as in a thread other
    than the main thread (ValueError) or on an OSError."""
    try:
        signal.signal(signal.SIGCHLD, signal.SIG_DFL)
    except (OSError, ValueError) as error:
        _unavailable(
            f"could not reset SIGCHLD to its default disposition ({type(error).__name__}: {error}), "
            f"so the end of a child could be lost"
        )


def probe_release_date_tool() -> int:
    """Run the extractor once, for its baseline, before the checks. Returns 0,
    or 3 after reporting why the extractor is unavailable. Each later call
    runs a child of its own, so a failure here is reported once and stays in
    effect through the load_code main combines, even when a later call
    succeeds, while each later call stands on its own."""
    try:
        release_date_call("baseline")
    except SystemExit as stop:
        if stop.code != 3:
            raise
        return 3
    return 0


# The problems check_plugin_side has found and not yet reported. die and cannot_verify report them before their own
# line, so a stop that ends the plugin side never hides a problem found before it.
UNREPORTED_PLUGIN_PROBLEMS: list[str] = []


def report_plugin_problems() -> None:
    """Print each problem in UNREPORTED_PLUGIN_PROBLEMS under its heading, then empty the list."""
    if UNREPORTED_PLUGIN_PROBLEMS:
        print("Hosted plugin inconsistency found:")
        for problem in UNREPORTED_PLUGIN_PROBLEMS:
            print(f"  - {problem}")
        sys.stdout.flush()
        UNREPORTED_PLUGIN_PROBLEMS.clear()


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


def die(message: str) -> None:
    report_plugin_problems()
    print(f"check-release-checksum-live: {message}", file=sys.stderr)
    raise SystemExit(3)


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


def cannot_verify(message: str) -> None:
    report_plugin_problems()
    print(f"check-release-checksum-live: could not verify: {message}", file=sys.stderr)
    raise SystemExit(2)


def require_real_folders(path: Path, missing_ok: bool = False, shown_path: str | None = None) -> bool:
    """Exit 3 unless each folder on ``path`` below the tree root, ``path`` itself
    included, is a real folder: each is read with lstat, so a symbolic link
    (also a broken one) or any other entry that is not a folder is refused,
    naming that folder (``path`` itself as ``shown_path`` when given), and never
    followed. An absent folder exits 3 as missing, or, with ``missing_ok``,
    returns False. Returns True when every folder is present."""
    try:
        parts = path.relative_to(REPO_ROOT).parts
        folders = [REPO_ROOT.joinpath(*parts[:end]) for end in range(1, len(parts) + 1)]
    except ValueError:
        # A path outside the tree, as a test may set: path itself is still read with lstat.
        folders = [path]
    for current in folders:
        shown = shown_path if shown_path and current == path else (
            current.relative_to(REPO_ROOT).as_posix() if current.is_relative_to(REPO_ROOT) else str(current))
        try:
            mode = os.lstat(current).st_mode
        except (FileNotFoundError, NotADirectoryError):
            if missing_ok:
                return False
            die(f"{shown} does not exist")
        except OSError as error:
            die(f"{shown} could not be read: {type(error).__name__}: {error}")
        if stat.S_ISLNK(mode):
            die(f"{shown} is a symbolic link, not a folder")
        if not stat.S_ISDIR(mode):
            die(f"{shown} is not a folder")
    return True


def require_regular_file(path: Path, shown: str) -> None:
    """Exit 3 unless the required file ``path`` (named ``shown``) is a regular
    file, naming the real reason. Each folder on its path below the tree root
    is first read with lstat (require_real_folders), so a folder on the way
    that is a symbolic link exits 3 and is never followed. An absent path
    reads as missing; a stat that
    fails for another reason, such as a directory that cannot be searched, is
    reported as that error, never as a missing file, since ``Path.is_file``
    reads any such error as False. The path itself is read with lstat, so a
    symbolic link is not a regular file, even when it resolves to one."""
    require_real_folders(path.parent)
    try:
        mode = os.lstat(path).st_mode
    except (FileNotFoundError, NotADirectoryError):
        die(f"{shown} does not exist")
    except OSError as error:
        die(f"{shown} could not be read: {type(error).__name__}: {error}")
    if not stat.S_ISREG(mode):
        die(f"{shown} is not a regular file")


def gh(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=check)


def api_status(path: str, what: str) -> int:
    """Return the HTTP status for a GitHub API path.

    A transient error must not read as "not found", so a status this cannot
    parse is treated as unverifiable rather than as a 404.
    """
    try:
        proc = gh("api", "--include", "--silent", path, check=False)
    except FileNotFoundError:
        cannot_verify("the gh CLI is not available")
    except (OSError, UnicodeError) as error:
        cannot_verify(f"could not read {what}: {error!r}")
    # A status is 3 ASCII digits that end the line or are followed by a
    # space ("HTTP/2.0 404 Not Found"), so int never reads a digit of another
    # script and a longer number is never cut to its first 3 digits.
    codes = re.findall(r"^HTTP/[0-9.]+ ([0-9]{3})(?: |$)", proc.stdout + "\n" + proc.stderr, re.M)
    if not codes:
        cannot_verify(f"could not read {what} (gh exit {proc.returncode})")
    return int(codes[-1])


def release_status(tag: str) -> int:
    """Return the HTTP status for the release, mirroring the release workflow."""
    return api_status(f"repos/{REPO}/releases/tags/{tag}", f"the release status for {tag}")


def tag_status(tag: str) -> int:
    """Return the HTTP status for the tag ref itself."""
    return api_status(f"repos/{REPO}/git/ref/tags/{tag}", f"the tag status for {tag}")


def release_published_at(tag: str) -> str:
    """Return the raw ``published_at`` value of release ``tag``, as gh prints it.

    The value is interpreted only by the extractor, whose
    ``release_day_from_published_at`` states the assumption it rests on and
    whose ``confirm_published`` op reads the value through it. A gh failure, including an
    OSError or output that does not decode, is unverifiable.
    """
    try:
        proc = gh("api", f"repos/{REPO}/releases/tags/{tag}", "--jq", ".published_at", check=False)
    except FileNotFoundError:
        cannot_verify("the gh CLI is not available")
    except (OSError, UnicodeError) as error:
        cannot_verify(f"could not read published_at for release {tag}: {error!r}")
    if proc.returncode != 0:
        cannot_verify(f"could not read published_at for release {tag} (gh exit {proc.returncode})")
    return proc.stdout.removesuffix("\n")


def release_immutable(tag: str) -> str:
    """Return the raw ``immutable`` field of release ``tag``, as gh prints it.

    The caller accepts only exactly ``true``. A gh failure, including an
    OSError or output that does not decode, is unverifiable."""
    try:
        proc = gh("api", f"repos/{REPO}/releases/tags/{tag}", "--jq", ".immutable", check=False)
    except FileNotFoundError:
        cannot_verify("the gh CLI is not available")
    except (OSError, UnicodeError) as error:
        cannot_verify(f"could not read the immutable field of release {tag}: {error!r}")
    if proc.returncode != 0:
        cannot_verify(f"could not read the immutable field of release {tag} (gh exit {proc.returncode})")
    return proc.stdout.removesuffix("\n")


def skill_released() -> str | None:
    """Return the ``Released:`` date in SKILL.md, or None when it has no line.

    A malformed line is a required file that cannot be read correctly (exit 3).
    """
    require_regular_file(SKILL, str(SKILL.relative_to(REPO_ROOT)))
    try:
        text = SKILL.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        die(f"cleanlanguage/skills/cleanlanguage/SKILL.md could not be read: {error}")
    try:
        return release_date_call("extract", text)
    except ReleaseDateMalformed as error:
        die(f"the Released line in cleanlanguage/skills/cleanlanguage/SKILL.md is malformed: {error}")


def skill_version() -> str:
    """Return the current version named by ``cleanlanguage/skills/cleanlanguage/SKILL.md``."""
    require_regular_file(SKILL, str(SKILL.relative_to(REPO_ROOT)))
    try:
        text = SKILL.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        die(f"cleanlanguage/skills/cleanlanguage/SKILL.md could not be read: {error}")
    line = VERSION_LINE.search(text)
    if line is None:
        die("no 'Version:' line found in cleanlanguage/skills/cleanlanguage/SKILL.md")
    match = SKILL_VERSION.match(line.group(0))
    if match is None:
        die("the first 'Version:' line in cleanlanguage/skills/cleanlanguage/SKILL.md is not a bare X.Y.Z version")
    return match.group(1)


def released_line(current: str) -> tuple[str | None, bool]:
    """Return the SKILL.md Released date, or None, and whether the line is
    required for version ``current``; reads no network state. A malformed line
    or version exits 3."""
    released = skill_released()
    try:
        required = released is None and release_date_call("requires_release_date", current)
    except ReleaseDateMalformed as error:
        die(f"the SKILL.md version {current} was rejected by the extractor: {error}")
    return released, required


def report_missing_released_line(current: str, situation: str) -> None:
    """Report a Released line missing above the undated baseline for version
    ``current``; ``situation`` states the release state the gate observed."""
    baseline = release_date_call("baseline")
    print("Release date inconsistency found:")
    print(f"  - {situation}")
    print(
        f"  - cleanlanguage/skills/cleanlanguage/SKILL.md names {current}, above the "
        f"undated baseline {baseline}, but has no Released: line"
    )


def offline_release_line_code(situation: str) -> int:
    """Check the SKILL.md Released line with no network call, on a path where
    the release state is already known (the pre-tag window, or a tag with no
    release) or cannot be verified (a release or tag status that cannot be
    read, or a tag status that is neither 200 nor 404); ``situation`` states
    that state. A malformed line is never hidden behind a could-not-verify
    result.
    Returns 0, 1 when the line is missing above the undated baseline, or the
    code (2 or 3) the check stopped with, after its own report."""
    try:
        current = skill_version()
        released, required = released_line(current)
        if released is None and required:
            report_missing_released_line(current, situation)
            return 1
    except SystemExit as stop:
        if stop.code in (2, 3):
            return stop.code
        raise
    return 0


def check_release_date(site_version: str, site_status: int | None) -> bool:
    """Check the release SKILL.md names, on its own terms.

    The release probed is the one for the SKILL.md version, whatever version
    the site names, so a site that still names the previous release cannot
    hide a wrong date on a published newer one. ``site_status`` is the status
    already read for the release the site names; it is None only when that
    status could not be read and SKILL.md names a different version, so it is
    never used. Returns False (after printing why) on an inconsistency; exits
    2 when the state cannot be verified."""
    current = skill_version()
    tag = f"v{current}"
    # The line and the baseline rule are read first: an undated release at or
    # below the baseline checks no date, so it makes no network call at all.
    released, required = released_line(current)
    if released is None and not required:
        return True
    try:
        status = site_status if current == site_version else release_status(tag)
        if status == 404:
            # As on the same-version path in main: only a confirmed absent tag
            # means the release is not published yet. An existing tag with no
            # release is a deleted or failed release, and a tag status that
            # cannot be read cannot be verified.
            tag_state = tag_status(tag)
            if tag_state == 200:
                cannot_verify(
                    f"tag {tag} exists but release {tag}, the version SKILL.md names, is not "
                    f"published; if a release run is publishing {tag} right now, re-run this "
                    f"check once it completes, and otherwise the release was deleted or its "
                    f"publish failed"
                )
            if tag_state != 404:
                cannot_verify(f"unexpected HTTP {tag_state} reading tag {tag}")
            print(
                f"Release {tag}, the version SKILL.md names, is not published yet and its "
                f"tag does not exist; its Released date is checked once it is published."
            )
            # As in the same-version pre-tag window, a line missing above the
            # undated baseline still fails (a malformed one already exited 3).
            if released is None:
                report_missing_released_line(
                    current, f"release {tag}, the version SKILL.md names, is not published yet and its tag does not exist"
                )
                return False
            return True
        if status != 200:
            if current == site_version:
                # The same release the site names: the caller has already
                # reported this status, so it is not reported twice.
                raise SystemExit(2)
            cannot_verify(f"unexpected HTTP {status} reading release {tag}, the version SKILL.md names")
    except SystemExit as stop:
        # A release state that cannot be verified does not hide a Released
        # line missing above the baseline: it is reported too, and the exit
        # stays the more severe 2.
        if stop.code == 2 and released is None:
            report_missing_released_line(
                current, f"the release state of {tag}, the version SKILL.md names, could not be verified"
            )
        raise
    # A Released line missing above the baseline (exit 1) does not hide the
    # immutable check, a property of the release record itself: the missing
    # line is reported first, and an immutable field that is not exactly true,
    # or cannot be read, still stops with the more severe 2.
    if released is None:
        report_missing_released_line(current, f"release {tag} is published")
    # The date comparison relies on published_at still being the first
    # publication instant; an immutable release cannot have had its assets
    # replaced since, so anything but exactly true cannot be verified.
    immutable = release_immutable(tag)
    if immutable != "true":
        cannot_verify(
            f"the immutable field of release {tag} is {immutable!r}, not true, so its "
            f"published_at cannot be relied on as the first publication instant"
        )
    if released is None:
        # With no line there is no day to compare, so published_at is not read.
        return False
    raw = release_published_at(tag)
    try:
        published_day = release_date_call("release_day_from_published_at", raw)
    except ReleaseDateMalformed as error:
        cannot_verify(f"the published_at of release {tag} is unusable: {error}")
    # Whether the Released line admits that day is decided by the extractor
    # alone, through the confirm_published op that the release workflow asks
    # at its readback, so this gate and the workflow cannot disagree and the
    # gate compares no 2 days itself.
    try:
        release_date_call("confirm_published", expected=released, published_at=raw)
    except ReleaseDateMalformed as error:
        cannot_verify(
            f"the Released date {released} could not be held against the published_at of release {tag}: {error}"
        )
    except ReleaseDateRefused as refusal:
        print("Release date inconsistency found:")
        print(f"  - cleanlanguage/skills/cleanlanguage/SKILL.md says Released: {released}")
        print(f"  - release {tag} published_at reads {raw} (UTC day {published_day})")
        print(f"  - {refusal}")
        print(
            "\nThe Released line must name a UTC day that admits the day the "
            "release was first published (the last line above gives the limit). "
            "The release is immutable, so neither its published zip "
            "nor its record can be replaced. If the line was edited after the "
            "release, restore the value the published zip carries; if the "
            "published zip itself names the wrong day, the remedy is a corrective "
            "new version whose Released line names its own publication day. The "
            "first-publication readback the release workflow printed when it "
            "created the release (its run log) records the day GitHub recorded."
        )
        return False
    print(
        f"The SKILL.md Released date {released} admits the publication day {published_day} of release {tag}."
    )
    return True


def release_date_code(site_version: str, site_status: int | None) -> int:
    """Run check_release_date and return its exit code (0 or 1), or the code
    (2 or 3) it stopped with, after its own report, so the caller can still
    run and report the checksum comparison."""
    try:
        return 0 if check_release_date(site_version, site_status) else 1
    except SystemExit as stop:
        if stop.code in (2, 3):
            return stop.code
        raise


def published_digest(tag: str, zip_name: str, manifest_name: str) -> str:
    """Download the release zip and its manifest, prove the zip hashes to its
    own manifest, and return that published digest; exits 2 when it cannot."""
    with tempfile.TemporaryDirectory() as tmp:
        try:
            gh(
                "release", "download", tag, "--repo", REPO, "--dir", tmp, "--clobber",
                "--pattern", zip_name, "--pattern", manifest_name,
            )
        except subprocess.CalledProcessError as exc:
            cannot_verify(
                f"could not download {zip_name} / {manifest_name} from {tag}: "
                f"{exc.stderr.strip()}"
            )
        zip_path = Path(tmp) / zip_name
        manifest_path = Path(tmp) / manifest_name
        # A downloaded asset whose stat fails for a reason other than its
        # absence is reported as that error, never as a missing asset.
        # Each is read with lstat, so a symbolic link is not a regular file.
        for asset in (zip_path, manifest_path):
            try:
                present = stat.S_ISREG(os.lstat(asset).st_mode)
            except (FileNotFoundError, NotADirectoryError):
                present = False
            except OSError as error:
                cannot_verify(f"could not read {asset.name} from {tag}: {type(error).__name__}: {error}")
            if not present:
                cannot_verify(f"release {tag} is missing {zip_name} or {manifest_name}")

        # The manifest must be exactly a 64-hex digest, 2 spaces, the expected
        # basename and 1 LF, read as bytes, the line tools/release-package.sh
        # writes and the bytes the release workflow's verify_published_asset
        # compares: a manifest without its final LF, with a CR or with any other
        # byte is refused. A crafted path inside it cannot redirect the check.
        # Both files are read with read_regular_nofollow, so a symbolic link
        # put in place after the lstat above is refused, never followed.
        try:
            data = read_regular_nofollow(manifest_path)
        except OSError as error:
            cannot_verify(f"could not read {manifest_name} from {tag}: {error!r}")
        manifest = re.fullmatch(rb"([0-9a-f]{64})  " + re.escape(zip_name.encode("ascii")) + rb"\n", data)
        if manifest is None:
            cannot_verify(f"{manifest_name} is not '<digest>  {zip_name}' and 1 LF")
        claimed = manifest.group(1).decode("ascii")

        computed = hashlib.sha256(read_regular_nofollow(zip_path)).hexdigest()
        if computed != claimed:
            cannot_verify(
                f"published {zip_name} ({computed}) does not match its own "
                f"manifest ({claimed}); the release is malformed"
            )
    return claimed


def published_plugin_assets(tag: str, version: str) -> tuple[str, bytes]:
    """Download the plugin ``.sha256`` and ``SHA256SUMS`` of release ``tag`` through the route published_digest uses,
    and return the plugin digest and the bytes of ``SHA256SUMS``; exits 2 when either cannot be downloaded or read,
    or is malformed: the manifest must be exactly ``<digest>  cleanlanguage-plugin-<version>.zip`` and 1 LF, the
    line tools/release-package.sh writes, and ``SHA256SUMS`` must be 2 lines in sha256sum form (SUMS_LINES) that
    both name ``version``."""
    manifest_name = f"cleanlanguage-plugin-{version}.zip.sha256"
    zip_name = manifest_name.removesuffix(".sha256")
    with tempfile.TemporaryDirectory() as tmp:
        try:
            gh(
                "release", "download", tag, "--repo", REPO, "--dir", tmp, "--clobber",
                "--pattern", manifest_name, "--pattern", "SHA256SUMS",
            )
        except subprocess.CalledProcessError as exc:
            cannot_verify(f"could not download {manifest_name} / SHA256SUMS from {tag}: {exc.stderr.strip()}")
        read = {}
        for name in (manifest_name, "SHA256SUMS"):
            asset = Path(tmp) / name
            try:
                present = stat.S_ISREG(os.lstat(asset).st_mode)
            except (FileNotFoundError, NotADirectoryError):
                present = False
            except OSError as error:
                cannot_verify(f"could not read {name} from {tag}: {type(error).__name__}: {error}")
            if not present:
                cannot_verify(f"release {tag} is missing {manifest_name} or SHA256SUMS")
            try:
                read[name] = read_regular_nofollow(asset)
            except OSError as error:
                cannot_verify(f"could not read {name} from {tag}: {type(error).__name__}: {error}")
    manifest = re.fullmatch(rb"([0-9a-f]{64})  " + re.escape(zip_name.encode("ascii")) + rb"\n", read[manifest_name])
    if manifest is None:
        cannot_verify(f"the published {manifest_name} of {tag} is not '<digest>  {zip_name}' and 1 LF")
    sums = SUMS_LINES.fullmatch(read["SHA256SUMS"])
    if sums is None or sums.group(2) != sums.group(4) or sums.group(4).decode("ascii") != version:
        cannot_verify(f"the published SHA256SUMS of {tag} is not 2 lines in sha256sum form naming the zips of {version}")
    return manifest.group(1).decode("ascii"), read["SHA256SUMS"]


def published_flat_sidecar(tag: str, version: str) -> tuple[str, bytes]:
    """Download ``cleanlanguage-flat-<version>.zip.sha256`` of release ``tag`` through the route published_digest
    uses, and return the digest it gives and its bytes; exits 2 when it cannot be downloaded or read, is not a
    regular file, or is not exactly ``<digest>  cleanlanguage-flat-<version>.zip`` and 1 LF, the form of the plugin
    ``.sha256`` that published_plugin_assets reads. check_plugin_side calls it only in the published state, for a
    ``version`` that is due (flat_due)."""
    manifest_name = f"cleanlanguage-flat-{version}.zip.sha256"
    zip_name = manifest_name.removesuffix(".sha256")
    with tempfile.TemporaryDirectory() as tmp:
        try:
            gh("release", "download", tag, "--repo", REPO, "--dir", tmp, "--clobber", "--pattern", manifest_name)
        except subprocess.CalledProcessError as exc:
            cannot_verify(f"could not download {manifest_name} from {tag}: {(exc.stderr or '').strip()}")
        asset = Path(tmp) / manifest_name
        try:
            present = stat.S_ISREG(os.lstat(asset).st_mode)
        except (FileNotFoundError, NotADirectoryError):
            present = False
        except OSError as error:
            cannot_verify(f"could not read {manifest_name} from {tag}: {type(error).__name__}: {error}")
        if not present:
            cannot_verify(f"release {tag} is missing {manifest_name}")
        try:
            data = read_regular_nofollow(asset)
        except OSError as error:
            cannot_verify(f"could not read {manifest_name} from {tag}: {type(error).__name__}: {error}")
    manifest = re.fullmatch(rb"([0-9a-f]{64})  " + re.escape(zip_name.encode("ascii")) + rb"\n", data)
    if manifest is None:
        cannot_verify(f"the published {manifest_name} of {tag} is not '<digest>  {zip_name}' and 1 LF")
    return manifest.group(1).decode("ascii"), data


def github_plugin_zip_code(tag: str, version: str, skill_digest: str | None = None) -> int:
    """Download the GitHub plugin zip ``cleanlanguage-plugin-<version>.zip`` of release ``tag``, the file the verify
    page links to, with its published ``.sha256`` and the published ``SHA256SUMS``, and check that the zip hashes to
    the digest of that ``.sha256`` and to the plugin line of that ``SHA256SUMS``, and that the skill line of that
    ``SHA256SUMS`` gives ``skill_digest``, the skill digest the caller has verified, when given. Returns 0 when
    every check holds; 2 (after reporting) when ``version`` is not X.Y.Z (nothing can be checked, so the gate fails
    closed), when a file cannot be downloaded or read or is not a regular file, when the ``.sha256`` is not
    '<digest>  <zip>' and 1 LF, when ``SHA256SUMS`` is not 2 lines in sha256sum form (SUMS_LINES) that both name
    ``version``, or when a digest disagrees (the release is malformed). Each file is read with
    read_regular_nofollow. A version below FIRST_PLUGIN_RELEASE publishes no plugin zip, so nothing is downloaded
    and 0 is returned."""

    def stop(message: str) -> int:
        print(f"check-release-checksum-live: could not verify: {message}", file=sys.stderr)
        return 2

    key = version_key(version)
    if key is None:
        return stop(f"the version {version!r} is not X.Y.Z, so the GitHub plugin zip of {tag} cannot be checked")
    if key < version_key(FIRST_PLUGIN_RELEASE):
        return 0
    zip_name = f"cleanlanguage-plugin-{version}.zip"
    manifest_name = f"{zip_name}.sha256"
    names = (zip_name, manifest_name, "SHA256SUMS")

    read = {}
    try:
        with tempfile.TemporaryDirectory() as tmp:
            try:
                gh("release", "download", tag, "--repo", REPO, "--dir", tmp, "--clobber",
                   "--pattern", zip_name, "--pattern", manifest_name, "--pattern", "SHA256SUMS")
            except subprocess.CalledProcessError as exc:
                return stop(f"could not download the GitHub plugin zip {zip_name} / {manifest_name} / SHA256SUMS "
                            f"from {tag}: {(exc.stderr or '').strip()}")
            for name in names:
                try:
                    read[name] = read_regular_nofollow(Path(tmp) / name)
                except (FileNotFoundError, NotADirectoryError):
                    return stop(f"release {tag} is missing the GitHub plugin zip {zip_name}, {manifest_name} or "
                                f"SHA256SUMS")
    except (OSError, UnicodeError) as error:
        return stop(f"could not download or read the GitHub plugin zip {zip_name} / {manifest_name} / SHA256SUMS "
                    f"from {tag}: {type(error).__name__}: {error}")
    manifest = re.fullmatch(rb"([0-9a-f]{64})  " + re.escape(zip_name.encode("ascii")) + rb"\n", read[manifest_name])
    if manifest is None:
        return stop(f"the published {manifest_name} of {tag} is not '<digest>  {zip_name}' and 1 LF")
    sums = SUMS_LINES.fullmatch(read["SHA256SUMS"])
    if sums is None or sums.group(2) != sums.group(4) or sums.group(4).decode("ascii") != version:
        return stop(f"the published SHA256SUMS of {tag} is not 2 lines in sha256sum form naming the zips of {version}")
    computed = hashlib.sha256(read[zip_name]).hexdigest()
    listed = sums.group(3).decode("ascii")
    if computed != listed:
        return stop(f"the GitHub plugin zip {zip_name} of {tag} hashes to {computed}, but the published SHA256SUMS "
                    f"gives {listed}; the release is malformed")
    manifest_digest = manifest.group(1).decode("ascii")
    if computed != manifest_digest:
        return stop(f"the GitHub plugin zip {zip_name} of {tag} hashes to {computed}, but the published "
                    f"{manifest_name} gives {manifest_digest}; the release is malformed")
    skill_listed = sums.group(1).decode("ascii")
    if skill_digest is not None and skill_listed != skill_digest:
        return stop(f"the skill line of the published SHA256SUMS of {tag} gives {skill_listed}, but the verified "
                    f"skill zip digest is {skill_digest}; the release is malformed")
    print(f"The GitHub plugin zip {zip_name} of release {tag} matches its published {manifest_name} and its line in "
          f"the published SHA256SUMS.")
    return 0


def check_plugin_side(version: str, redirects: str, pending: bool, current: str | None = None,
                      released: bool = False, skill_digest: str | None = None) -> int:
    """Check the hosted plugin side in the state the committed site/downloads/SHA256SUMS records (see the module
    docstring): the unhosted state with no gh call, the pre-tag state (``pending``, the page carrying the
    not-yet-published note) with no gh call, and the published state against the plugin ``.sha256`` and
    ``SHA256SUMS`` of release ``v<version>``, which the caller has found published; there the skill line of the
    committed ``SHA256SUMS`` is also held to ``skill_digest``, the skill digest the caller has verified, when given.
    ``released`` says the caller has
    found release ``v<version>`` published while the page still carries the note (the site has not yet moved to it),
    so the pre-tag report says the hosted version waits for the site to move to that release, never that the release
    is not yet out. In the pre-tag state the hosted
    version must be below ``current``, the SKILL.md version (read by skill_version when None); there the hosted zip
    and SHA256SUMS are bound only to each other and to that bound, since no gh call is made. Returns 0, or 1 after
    reporting each problem; exits 2 or 3 as die and cannot_verify do, as plugin_side_code does before it returns 2
    for an uncaught read error. Every check that needs only local data (the SHA256SUMS form, its 2 lines naming 1
    version, the hosted zip a regular file hashing to its line, the pre-tag bound, and the hosted version against
    the verify page) runs before the state branch, so a problem it finds is reported before any stop of the download
    (UNREPORTED_PLUGIN_PROBLEMS). In the pre-tag and published states this function reads, of the hosted files, only
    the committed SHA256SUMS and the 4 pair files of the hosted version, the version that SHA256SUMS names; for a
    hosted version that is due (flat_due) it also reads the 2 flat files of that version, the last 2 names of
    hosted_names; a stray
    cleanlanguage* entry
    or 2nd plugin zip, the completeness, cap and not-above-current bound of the older kept pairs, the bytes, digests
    and file types of those older pairs' zips and sidecars, and the redirect lines this gate
    does not read there (the plugin latest line and the skill-side lines included) are
    held by check 9 (tools/check-release-links.py), not here; in the unhosted state this gate fails every committed
    cleanlanguage* entry other than the real hosted instructions files (an entry at one of those names that is not a
    regular file exits 3) and any plugin or hosted skill line of site/_redirects. The pair latch: from
    FIRST_PAIRED_VERSION the hosted version must be a complete pair; the
    unhosted
    layout is refused whenever ``version`` is at or above the latch, and the plugin-only layout whenever the hosted
    version is at or above it or the release due (``current``, the SKILL.md version, in the pre-tag state;
    ``version`` otherwise) is above it (above_first_paired), in the pre-tag window as in the published state; in
    every state a hosted pair file of the hosted version pulls in the rest of its pair, and a hosted sidecar of its
    skill zip and its plugin zip is held to its zip's digest,
    or to that zip's line in SHA256SUMS when the zip is absent. The flat side: a hosted version that is due
    (flat_due) is whole only with its 2 flat files, each read as a regular file (exit 3 otherwise), and its flat
    sidecar is held to the digest and name of the flat zip beside it. In the published state, when ``version`` is
    due, the published flat ``.sha256`` (published_flat_sidecar) is downloaded after the comparisons of the plugin
    side, and the hosted flat zip must hash to the digest it gives and the hosted flat sidecar must be byte-equal to
    it; no other state requests a flat asset. In the unhosted state a ``version`` that is due and that the page
    names as published fails."""
    # site/ and site/downloads/ are read with lstat first: a symbolic link there, also a broken one, exits 3 and is
    # never read as the unhosted state; only a site/downloads/ that does not exist is.
    try:
        names = []
        if require_real_folders(DOWNLOADS, missing_ok=True, shown_path="site/downloads"):
            # Every cleanlanguage* entry other than a real hosted instructions file is listed, so in the unhosted
            # state a near-miss name such as cleanlanguage.zip or cleanlanguage-instructions.zip fails with the
            # family names; an entry at a real instructions file name that is not a regular file exits 3.
            for entry in os.scandir(DOWNLOADS):
                if not entry.name.startswith("cleanlanguage"):
                    continue
                if INSTRUCTIONS.fullmatch(entry.name):
                    if not entry.is_file(follow_symlinks=False):
                        die(f"site/downloads/{entry.name} is not a regular file")
                    continue
                names.append(entry.name)
            names.sort()
    except FileNotFoundError:
        names = []
    except OSError as error:
        die(f"site/downloads could not be listed: {type(error).__name__}: {error}")
    sums_path = DOWNLOADS / "SHA256SUMS"
    problems = UNREPORTED_PLUGIN_PROBLEMS
    problems.clear()
    try:
        info = os.lstat(sums_path)
    except (FileNotFoundError, NotADirectoryError):
        info = None
    except OSError as error:
        die(f"site/downloads/SHA256SUMS could not be read: {type(error).__name__}: {error}")
    if info is None:
        # The unhosted state: nothing is hosted, so no gh call is made and no cleanlanguage* file other than the
        # instructions statics and no hosted line may be committed; from FIRST_PAIRED_VERSION the latch also forbids
        # the unhosted layout itself, in the pre-tag window as in the published state.
        absent = "but site/downloads/SHA256SUMS, the record of the hosted zips, is absent"
        problems += [f"site/downloads/{name} is committed, {absent}" for name in names]
        problems += [f"site/_redirects holds the plugin line {line!r}, {absent}"
                     for line in redirects.split("\n") if "cleanlanguage-plugin" in line]
        problems += [f"site/_redirects holds the hosted skill line {line!r}, {absent}"
                     for line in redirects.split("\n") if HOSTED_SKILL_LINE.search(line)]
        if not below_first_paired(version):
            page_state = (f"names release v{version} as published" if not pending
                          else f"carries the not-yet-published note for version {version}")
            problems.append(f"site/downloads/SHA256SUMS, the record of the hosted zips, is absent, but the verify "
                            f"page {page_state}; from version {FIRST_PAIRED_VERSION} the site hosts a release pair "
                            f"under site/downloads/, in the pre-tag window as in the published state")
        elif not pending and flat_due(version):
            # The page names a release that is due (flat_due) as published while nothing is hosted, below the pair
            # latch: its flat zip is not hosted, so no state passes with a flat zip that is due and was not read.
            problems.append(f"site/downloads/SHA256SUMS, the record of the hosted zips, is absent, but the verify "
                            f"page names release v{version} as published; from version {FIRST_FLAT_VERSION} the "
                            f"site hosts a published release with its flat zip under site/downloads/")
    else:
        if not stat.S_ISREG(info.st_mode):
            die("site/downloads/SHA256SUMS is not a regular file")
        try:
            committed = read_regular_nofollow(sums_path)
        except OSError as error:
            die(f"site/downloads/SHA256SUMS could not be read: {type(error).__name__}: {error}")
        match = SUMS_LINES.fullmatch(committed)
        if match is None:
            problems.append("site/downloads/SHA256SUMS is not 2 lines in sha256sum form, '<sha256>  "
                            "cleanlanguage-<version>.zip' and then '<sha256>  cleanlanguage-plugin-<version>.zip'")
        else:
            plugin_sum, hosted = match.group(3).decode("ascii"), match.group(4).decode("ascii")
            skill_line_version = match.group(2).decode("ascii")
            tag = f"v{version}"
            # Every check that needs only local data runs here, before the state branch and so before the download.
            # The pre-tag and published states: the skill line names the version the file names.
            if skill_line_version != hosted:
                problems.append(f"site/downloads/SHA256SUMS names the skill zip of version {skill_line_version} and "
                                f"the plugin zip of version {hosted}; both lines must name the hosted version")
            zip_name = f"cleanlanguage-plugin-{hosted}.zip"
            zip_path = DOWNLOADS / zip_name
            require_regular_file(zip_path, f"site/downloads/{zip_name}")
            try:
                digest = hashlib.sha256(read_regular_nofollow(zip_path)).hexdigest()
            except OSError as error:
                die(f"site/downloads/{zip_name} could not be read: {type(error).__name__}: {error}")
            if digest != plugin_sum:
                problems.append(f"site/downloads/{zip_name} hashes to {digest}, but site/downloads/SHA256SUMS "
                                f"gives {plugin_sum}")
            # The hosted skill side of the paired layout, checked locally when its files are committed: the hosted
            # version's skill zip is held to the skill line of SHA256SUMS (in the published state that line is held
            # below to the published skill digest, so the committed zip binds to the published asset), and each
            # committed .zip.sha256 sidecar of its skill zip and its plugin zip is held to its zip's digest and name,
            # '<digest>  <zip name>' with 1 LF; no zip or sidecar of any other hosted version is read. A sidecar
            # whose zip is absent is held to that zip's line in SHA256SUMS, so a lone sidecar is still read, and such
            # a sidecar that is not a regular file, a broken symbolic link included, exits 3 like every other file
            # this gate reads.
            skill_zip_name = f"cleanlanguage-{hosted}.zip"
            skill_zip_path = DOWNLOADS / skill_zip_name
            skill_committed_sum = match.group(1).decode("ascii")
            hosted_digests = {zip_name: digest}
            try:
                skill_info = os.lstat(skill_zip_path)
            except (FileNotFoundError, NotADirectoryError):
                skill_info = None
            except OSError as error:
                die(f"site/downloads/{skill_zip_name} could not be read: {type(error).__name__}: {error}")
            if skill_info is not None:
                require_regular_file(skill_zip_path, f"site/downloads/{skill_zip_name}")
                try:
                    skill_zip_digest = hashlib.sha256(read_regular_nofollow(skill_zip_path)).hexdigest()
                except OSError as error:
                    die(f"site/downloads/{skill_zip_name} could not be read: {type(error).__name__}: {error}")
                hosted_digests[skill_zip_name] = skill_zip_digest
                if skill_zip_digest != skill_committed_sum:
                    problems.append(f"site/downloads/{skill_zip_name} hashes to {skill_zip_digest}, but the skill "
                                    f"line of site/downloads/SHA256SUMS gives {skill_committed_sum}")
            listed_digests = {zip_name: plugin_sum, skill_zip_name: skill_committed_sum}
            present_sidecars = set()
            for hosted_zip in (skill_zip_name, zip_name):
                sidecar_path = DOWNLOADS / f"{hosted_zip}.sha256"
                try:
                    sidecar_info = os.lstat(sidecar_path)
                except (FileNotFoundError, NotADirectoryError):
                    continue
                except OSError as error:
                    die(f"site/downloads/{hosted_zip}.sha256 could not be read: {type(error).__name__}: {error}")
                if not stat.S_ISREG(sidecar_info.st_mode):
                    die(f"site/downloads/{hosted_zip}.sha256 is not a regular file")
                present_sidecars.add(hosted_zip)
                try:
                    sidecar = read_regular_nofollow(sidecar_path)
                except OSError as error:
                    die(f"site/downloads/{hosted_zip}.sha256 could not be read: {type(error).__name__}: {error}")
                zip_digest = hosted_digests.get(hosted_zip, listed_digests[hosted_zip])
                if sidecar != f"{zip_digest}  {hosted_zip}\n".encode("ascii"):
                    problems.append(f"site/downloads/{hosted_zip}.sha256 does not name site/downloads/{hosted_zip} "
                                    f"with its digest {zip_digest}; each hosted .zip.sha256 sidecar is exactly "
                                    f"'<digest>  <zip name>' with 1 LF")
            # The flat side of a hosted version that is due (flat_due), the last 2 names of hosted_names: the flat
            # zip and its .zip.sha256 sidecar are each read when hosted, an entry at either name that is not a
            # regular file exits 3, and the sidecar is held to the flat zip's digest and name as the 2 sidecars
            # above are held to theirs. SHA256SUMS never names the flat zip, so a flat sidecar whose zip is absent
            # is held to nothing here; the completeness rule below names the absent zip. For a hosted version that
            # is not due the list is empty and nothing is read.
            flat_names = hosted_names(hosted)[4:]
            flat_read = {}
            for flat_name in flat_names:
                flat_path = DOWNLOADS / flat_name
                try:
                    flat_info = os.lstat(flat_path)
                except (FileNotFoundError, NotADirectoryError):
                    continue
                except OSError as error:
                    die(f"site/downloads/{flat_name} could not be read: {type(error).__name__}: {error}")
                if not stat.S_ISREG(flat_info.st_mode):
                    die(f"site/downloads/{flat_name} is not a regular file")
                try:
                    flat_read[flat_name] = read_regular_nofollow(flat_path)
                except OSError as error:
                    die(f"site/downloads/{flat_name} could not be read: {type(error).__name__}: {error}")
            flat_zip_name = f"cleanlanguage-flat-{hosted}.zip"
            flat_digest = (hashlib.sha256(flat_read[flat_zip_name]).hexdigest() if flat_zip_name in flat_read
                           else None)
            flat_sidecar = flat_read.get(f"{flat_zip_name}.sha256")
            if (flat_digest is not None and flat_sidecar is not None
                    and flat_sidecar != f"{flat_digest}  {flat_zip_name}\n".encode("ascii")):
                problems.append(f"site/downloads/{flat_zip_name}.sha256 does not name site/downloads/{flat_zip_name} "
                                f"with its digest {flat_digest}; each hosted .zip.sha256 sidecar is exactly "
                                f"'<digest>  <zip name>' with 1 LF")
            # The pair latch and pair completeness: from FIRST_PAIRED_VERSION the hosted version must be a complete
            # pair, in the pre-tag window as in the published state, and in
            # every state a hosted pair file of the hosted version pulls in the rest of its pair, so a half-hosted or
            # rolled-back plugin-only layout never passes at or above the latch (the older kept pairs are held whole
            # by check 9, not here); and every release above the latch follows a flip that
            # hosted its predecessor's pair, so the pair is due too when the release due (the SKILL.md version in
            # the pre-tag state, the page's release otherwise) is above the latch, whatever the hosted version.
            # A hosted version that is due (flat_due) is hosted with the 6 names of hosted_names, so the pair and
            # the 2 flat files are due together there, whatever the pair latch says.
            hosted_pair_files = ({skill_zip_name} if skill_info is not None else set())
            hosted_pair_files |= {f"{name}.sha256" for name in present_sidecars}
            if pending:
                # The SKILL.md version, which the pre-tag bound below compares the hosted version with.
                current = skill_version() if current is None else current
            pair_due = not below_first_paired(hosted)
            kept_above = not pair_due and above_first_paired(current if pending else version)
            if hosted_pair_files or pair_due or kept_above or flat_names:
                missing = sorted(set(hosted_names(hosted)) - {zip_name} - hosted_pair_files - set(flat_read))
                if missing:
                    whole = "both zips and both .zip.sha256 sidecars"
                    if flat_names:
                        why = (f"from version {FIRST_FLAT_VERSION} a hosted version is a complete pair with its flat "
                               f"zip, in the pre-tag window as in the published state")
                        whole = "the 3 zips and the 3 .zip.sha256 sidecars"
                    elif pair_due:
                        why = (f"from version {FIRST_PAIRED_VERSION} a hosted version is a complete pair, in the "
                               f"pre-tag window as in the published state")
                    elif kept_above:
                        why = (f"above version {FIRST_PAIRED_VERSION} the site hosts a release pair in every state, "
                               f"so no pre-pair layout may be kept")
                    else:
                        why = "a hosted pair file makes the whole pair due"
                    problems.append(f"site/downloads hosts the plugin zip of version {hosted} without "
                                    + ", ".join(f"site/downloads/{name}" for name in missing)
                                    + f"; {why}: {whole}")
            if pending:
                # The pre-tag state: the hosted version is below the SKILL.md version (current), with no gh call.
                if (version_key(current) is None or version_key(hosted) is None
                        or not version_key(hosted) < version_key(current)):
                    problems.append(f"site/downloads/SHA256SUMS names the plugin zip of version {hosted}, but SKILL.md "
                                    f"says {current} and the verify page carries the not-yet-published note; in the "
                                    f"pre-tag window the hosted version must be below the SKILL.md version")
            elif hosted != version:
                problems.append(f"site/downloads/SHA256SUMS names the plugin zip of version {hosted}, but the "
                                f"verify page names release {tag}")
            if pending:
                # The pre-tag state: the hosted side keeps the previously hosted version, checked with no gh call.
                if not problems:
                    awaited = (f"the site moves to release v{version}, which is already out" if released
                               else f"release v{version} is published")
                    if flat_names:
                        print(f"The hosted site/downloads/{flat_zip_name} hashes to the digest that "
                              f"site/downloads/{flat_zip_name}.sha256 gives.")
                    if skill_info is not None:
                        print(f"The hosted site/downloads/{skill_zip_name} and site/downloads/{zip_name} hash to "
                              f"their lines in site/downloads/SHA256SUMS; the hosted side stays at version {hosted} "
                              f"until {awaited}.")
                    else:
                        print(f"The hosted site/downloads/{zip_name} hashes to its line in site/downloads/SHA256SUMS; "
                              f"the plugin side stays at version {hosted} until {awaited}.")
            else:
                # The published state: the committed plugin side is held to the release the site names; only the
                # download and the comparisons with the published assets run here.
                published, published_sums = published_plugin_assets(tag, version)
                manifest_name = f"cleanlanguage-plugin-{version}.zip.sha256"
                if plugin_sum != published:
                    problems.append(f"the plugin line of site/downloads/SHA256SUMS gives {plugin_sum}, but the "
                                    f"published {manifest_name} gives {published}")
                if digest != published:
                    problems.append(f"site/downloads/{zip_name} hashes to {digest}, but the published "
                                    f"{manifest_name} gives {published}")
                if committed != published_sums:
                    problems.append(f"site/downloads/SHA256SUMS is not byte-equal to the published SHA256SUMS of "
                                    f"release {tag}")
                # The skill line is held to the skill digest the caller has verified (the published skill zip
                # hashing to its own manifest), as the plugin line is held to the published plugin manifest.
                skill_sum = match.group(1).decode("ascii")
                if skill_digest is not None and skill_sum != skill_digest:
                    problems.append(f"the skill line of site/downloads/SHA256SUMS gives {skill_sum}, but the "
                                    f"published cleanlanguage-{version}.zip.sha256 gives {skill_digest}")
                # The flat side of a release that is due (flat_due): the published flat .sha256 is downloaded, after
                # the comparisons above, so a stop of this download hides none of them, and the hosted flat zip must
                # hash to the digest it gives and the hosted flat sidecar must be byte-equal to it. The offline
                # checks hold the hosted flat zip only to its own sidecar, so a flat zip replaced together with its
                # sidecar fails here alone. For a release that is not due no flat asset is requested.
                flat_published = flat_due(version)
                if flat_published:
                    flat_manifest_name = f"cleanlanguage-flat-{version}.zip.sha256"
                    flat_sum, flat_manifest = published_flat_sidecar(tag, version)
                    if flat_digest is not None and flat_digest != flat_sum:
                        problems.append(f"site/downloads/{flat_zip_name} hashes to {flat_digest}, but the published "
                                        f"{flat_manifest_name} gives {flat_sum}")
                    if flat_sidecar is not None and flat_sidecar != flat_manifest:
                        problems.append(f"site/downloads/{flat_zip_name}.sha256 is not byte-equal to the published "
                                        f"{flat_manifest_name} of release {tag}")
                if not problems:
                    if skill_info is not None:
                        print(f"The hosted site/downloads/{skill_zip_name}, site/downloads/{zip_name} and "
                              f"site/downloads/SHA256SUMS match the published zips and SHA256SUMS of release {tag}.")
                    else:
                        print(f"The hosted site/downloads/{zip_name} and site/downloads/SHA256SUMS match the "
                              f"published {manifest_name} and SHA256SUMS of release {tag}.")
                    if flat_published:
                        print(f"The hosted site/downloads/{flat_zip_name} and site/downloads/{flat_zip_name}.sha256 "
                              f"match the published {flat_manifest_name} of release {tag}.")
    if problems:
        report_plugin_problems()
        return 1
    return 0


def plugin_side_code(version: str, redirects: str, pending: bool, current: str | None = None,
                     released: bool = False, skill_digest: str | None = None) -> int:
    """Run check_plugin_side and return its code (0 or 1), or the code (2 or 3) it stopped with, after its own
    report, so the caller can still report every other check. A download directory, a gh run or a read that fails
    at the operating-system level is a comparison that cannot run (2), never an uncaught traceback."""
    try:
        return check_plugin_side(version, redirects, pending, current, released, skill_digest)
    except SystemExit as stop:
        if stop.code in (2, 3):
            return stop.code
        raise
    except (OSError, UnicodeError) as error:
        report_plugin_problems()
        print(
            f"check-release-checksum-live: could not verify: could not download or read the hosted plugin side of "
            f"v{version}: {type(error).__name__}: {error}",
            file=sys.stderr,
        )
        return 2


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


def rendered_verify_page(version: str, checksum: str) -> bytes:
    """site/verify/index.html as tools/build-site.py renders it at base / from the committed sources for ``version``,
    the tag v``version`` and ``checksum`` (verify_page), whatever version SKILL.md names: the page the gate requires
    byte for byte. Raises LookupError when the generator cannot render it, which a refusal on any page causes."""
    try:
        module = types.ModuleType("build_site_page")
        module.__file__ = str(GENERATOR)
        exec(compile(GENERATOR.read_bytes(), str(GENERATOR), "exec", dont_inherit=True), module.__dict__)
        release = {"version": version, "tag": f"v{version}", "checksum": checksum}
        return module.verify_page(module.REPO_ROOT, release)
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
    """The base path site-src/site.json names when it is not /, which means a draft is staged, or None. The gate
    renders the live verify page at base / from the sources, the draft's changes included, while tools/build-site.py
    writes only the draft, so this selects the report and never the verdict. None also when the file cannot be read
    or names no base as a string, so the report is as without a draft; the generator refuses a site.json it cannot
    read, so the gate has already stopped at the render (rendered_verify_page)."""
    try:
        config = json.loads((REPO_ROOT / "site-src" / "site.json").read_text(encoding="utf-8", errors="strict"))
    except (OSError, UnicodeError, ValueError):
        return None
    base = config.get("base") if isinstance(config, dict) else None
    return base if isinstance(base, str) and base != "/" else None


def draft_advice(base: str) -> str:
    """The advice while site-src/site.json names ``base``, a base other than /, so a draft is staged (staged_draft)."""
    return (f"site-src/site.json names base {base}, so a draft is staged: tools/build-site.py writes only the draft, "
            f"not the live pages, and this gate renders the live verify page at base / from the sources, the draft's "
            f"changes included. Promotion after the owner approves it is the remedy: the pull request of step 5 under "
            f"\"Staging at /draft/ and promotion\" in .baseline/README.md, of which tools/build-site.py --base / "
            f"--promote is 1 step")


def first_difference(written: bytes, rendered: bytes) -> str:
    """Where ``written`` first departs from ``rendered``, by line, for the report."""
    lines, expected = written.split(b"\n"), rendered.split(b"\n")
    for number, (line, wanted) in enumerate(zip(lines, expected), start=1):
        if line != wanted:
            return f"first at line {number}"
    return f"the page has {len(lines)} lines, the render {len(expected)}"


def check_site_checksum(load_code: int = 0) -> int:
    """Check the site checksum, the release date and, in the pre-tag window
    and on a published release, the hosted plugin side, returning the most
    severe code of the checks that ran (0 to 3), or stopping with 2 or 3 when
    the gate cannot go on; main combines it with ``load_code``, the result of
    its extractor probe, which the pre-tag window also reads so that it says
    there is nothing to reconcile only when the gate passes."""
    require_regular_file(VERIFY_PAGE, str(VERIFY_PAGE.relative_to(REPO_ROOT)))
    # A required file that cannot be read or decoded exits 3, never an
    # uncaught traceback (exit 1, drift); main still combines it with the
    # extractor probe result.
    try:
        verify = VERIFY_PAGE.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        die(f"{VERIFY_PAGE.relative_to(REPO_ROOT)} could not be read: {type(error).__name__}: {error}")

    pending = PENDING_VERSION.search(verify)
    if pending is not None:
        # The not-yet-published state: the site holds the zero placeholder, so a
        # published release whose zip and .sha256 published_digest can download
        # and read, with a well-formed manifest that the zip hashes to, makes it
        # drift below.
        version = pending.group(1)
        site_sum = PLACEHOLDER
    else:
        shown = DISPLAYED_SUM.search(verify)
        stated = DISPLAYED_VERSION.search(verify)
        if shown is None:
            die('the verify page has no <code class="sum" id="published-checksum"> block')
        site_sum = shown.group(1).strip()
        if not SHA256.match(site_sum):
            die(f"the displayed checksum {site_sum!r} is not a 64 character lower-case SHA-256")
        if site_sum == PLACEHOLDER:
            die("the verify page shows the zero placeholder as the published checksum")

        if stated is None:
            die("the verify page does not state which version its checksum belongs to")
        version = stated.group(1)
    # The rule tools/check-release-links.py applies: the page carries the download block that tools/build-site.py
    # writes for the version and checksum read above, and nothing outside it that belongs to either state. A page
    # that breaks it is in neither state the generator writes.
    require_regular_file(REDIRECTS, str(REDIRECTS.relative_to(REPO_ROOT)))
    try:
        redirects = REDIRECTS.read_bytes().decode("utf-8", errors="strict")
    except (OSError, UnicodeError) as error:
        die(f"{REDIRECTS.relative_to(REPO_ROOT)} could not be read: {type(error).__name__}: {error}")
    # Read as bytes, not as text, which would translate a CR into an LF: a CR anywhere is refused, as check 9 of
    # tools/check-release-links.py and tools/check-install-page.py refuse it.
    if "\r" in redirects:
        line = redirects[:redirects.index("\r")].count("\n") + 1
        die(f"{REDIRECTS.relative_to(REPO_ROOT)} line {line} holds a carriage return; save it with LF line ends only")
    try:
        block = download_block(version, site_sum)
        rendered = rendered_verify_page(version, site_sum)
    except LookupError as error:
        die(str(error))
    problems = download_block_problems(verify, block, redirects)
    # The gate: the whole page, byte for byte, as tools/build-site.py renders it from the committed sources for the
    # version and checksum read above. The rule above names the commonest faults more clearly, so a page that breaks
    # it is reported by it alone; both stop the gate in die() below.
    try:
        written = VERIFY_PAGE.read_bytes()
    except OSError as error:
        die(f"{VERIFY_PAGE.relative_to(REPO_ROOT)} could not be read: {type(error).__name__}: {error}")
    # While a draft is staged, tools/build-site.py does not write the live page, so the report does not say to run it.
    staged = staged_draft()
    if not problems and written != rendered:
        problems.append(f"is not the page tools/build-site.py renders for version {version} and that checksum from "
                        f"the committed sources ({first_difference(written, rendered)})"
                        + ("; run tools/build-site.py" if staged is None else ""))
    if problems:
        state = "carries the not-yet-published note" if pending is not None else "shows a published checksum"
        die(f"the verify page {state}, but " + "; ".join(problems)
            + ("" if staged is None else f". {draft_advice(staged)}"))
    tag = f"v{version}"
    zip_name = f"cleanlanguage-{version}.zip"
    manifest_name = f"{zip_name}.sha256"

    try:
        status = release_status(tag)
    except SystemExit as stop:
        if stop.code != 2:
            raise
        # The status cannot be read, so the checksum comparison cannot run,
        # and the more severe code wins, so a malformed line (exit 3) is not
        # hidden. When SKILL.md names the same version, the state of its
        # release is this unreadable status, so the Released line is checked
        # offline. When it names a different version, that release was never
        # probed, so the release-date check probes it on its own terms, as on
        # the unexpected-status path below, and a wrong date on a
        # published newer release is still reported.
        try:
            same_version = skill_version() == version
        except SystemExit as unreadable:
            if unreadable.code != 3:
                raise
            return 3
        if not same_version:
            return max(2, release_date_code(version, None))
        return max(2, offline_release_line_code(
            f"the release state of {tag}, the version the verify page names, could not be verified"
        ))
    if status == 404:
        current = skill_version()
        if version != current:
            print("Release checksum inconsistency found:")
            print(f"  - the verify page names version {version}, which has no published release")
            print(f"  - cleanlanguage/skills/cleanlanguage/SKILL.md names {current} as the current version")
            print(
                f"\nA site legitimately ahead of its release names the current skill "
                f"version. This looks like a typo or a stale bump; align the verify "
                f"page with SKILL.md, or publish release {tag} and then flip the site with "
                f"tools/set-release-links.py using {flip_steps()}."
            )
            # The release SKILL.md names is still checked on its own terms, so
            # this inconsistency cannot hide a wrong date on a published release.
            return max(1, release_date_code(version, status))
        try:
            tag_state = tag_status(tag)
        except SystemExit as stop:
            if stop.code != 2:
                raise
            tag_state = None
        if tag_state != 404:
            # The release cannot be verified (exit 2), but the Released line is
            # still checked offline, with no further network call, and the more
            # severe code wins, so a malformed line (exit 3) or a line missing
            # above the baseline is not hidden.
            if tag_state == 200:
                print(
                    f"check-release-checksum-live: could not verify: tag {tag} exists but "
                    f"release {tag} is not published; if a release run is publishing {tag} "
                    f"right now, re-run this check once it completes, and otherwise the "
                    f"release was deleted or its publish failed",
                    file=sys.stderr,
                )
                situation = f"release {tag} is not published but its tag exists"
            else:
                if tag_state is not None:
                    print(
                        f"check-release-checksum-live: could not verify: unexpected HTTP {tag_state} reading tag {tag}",
                        file=sys.stderr,
                    )
                situation = f"release {tag} is not published and the state of its tag could not be verified"
            return max(2, offline_release_line_code(situation))
        situation = f"release {tag} is not published yet and its tag does not exist"
        if pending is None:
            # Before the tag, the only page that states nothing false is the note. A
            # checksum shown as published for a version with no release (the previous version's digest or a locally
            # built one passed to tools/set-release-links.py) fails, as does a page whose step 3 then rejects the
            # download. A checksum close to the zero placeholder, such as a mistyped one, never reaches this point:
            # the generator refuses to render it, so the gate stops at the render above. The Released line is still
            # checked, and the more severe code wins.
            print("Release checksum inconsistency found:")
            print(f"  - the verify page shows {site_sum} as the published checksum for version {version}")
            print(f"  - {situation}, so no checksum for {version} is published")
            print(
                f"\nBefore the tag, no checksum is published, so the verify page can only carry the note that the "
                f"checksum appears after that version is published, once a separate site update adds it. Run "
                f"tools/set-release-links.py for {version} with the zero placeholder checksum; once release {tag} is "
                f"published, flip the site with tools/set-release-links.py using {flip_steps()}; see the release "
                f"runbook."
            )
            return max(1, offline_release_line_code(situation))
        print(
            f"Release {tag} is not published yet; the site and SKILL.md both name "
            f"{version} ahead of the release, which is expected before the tag."
        )
        # The release and its tag are confirmed absent, so the Released line
        # is checked offline: a malformed line, or one missing above the
        # undated baseline, is still reported in this window, and so is the
        # hosted plugin side, in the unhosted or pre-tag state, with no gh
        # call. The window says there is nothing to reconcile only when those
        # checks and the extractor probe all pass, so the gate then exits 0.
        code = max(offline_release_line_code(situation), plugin_side_code(version, redirects, pending=True,
                                                                          current=current))
        if max(load_code, code) == 0:
            print("Nothing to reconcile.")
        return code
    if status != 200:
        # The checksum comparison cannot run (exit 2), but the release-date
        # check below still runs, and the more severe code wins. When SKILL.md
        # names this same version, that check reads no release record, so it
        # compares no date.
        print(
            f"check-release-checksum-live: could not verify: unexpected HTTP {status} reading release {tag}",
            file=sys.stderr,
        )
        return max(2, release_date_code(version, status))

    # A failed download or a malformed release stops only the checksum
    # comparison (exit 2); the release-date check below still runs and reports
    # any failure it finds.
    try:
        claimed = published_digest(tag, zip_name, manifest_name)
    except SystemExit as stop:
        if stop.code != 2:
            raise
        claimed = None
    except (OSError, UnicodeError) as error:
        # The download directory, the downloaded zip, or the gh run itself
        # failed at the operating-system level: the comparison cannot run
        # (exit 2), never an uncaught traceback read as drift (exit 1).
        print(
            f"check-release-checksum-live: could not verify: could not download or read "
            f"{zip_name} / {manifest_name} from {tag}: {type(error).__name__}: {error}",
            file=sys.stderr,
        )
        claimed = None

    # The release SKILL.md names is checked on its own terms,
    # regardless of the version the site names (see check_release_date). A date
    # edited after release goes red here; a release that slipped past the
    # last UTC midnight that its Released line admits is refused or caught by
    # the release workflow itself, and goes red here too. Both checks run, and each reports any failure it finds,
    # before the gate exits with the more severe code, so a date failure cannot
    # hide checksum drift.
    date_code = release_date_code(version, status)

    if claimed is None:
        checksum_code = 2
    elif site_sum != claimed:
        print("Release checksum drift found:")
        if pending is not None:
            print(f"  - the verify page says the checksum for version {version} appears after that version is "
                  f"published, once a separate site update adds it")
        else:
            print(f"  - the verify page shows {site_sum} for version {version}")
        print(f"  - the published {zip_name} is {claimed}")
        print(
            f"\nThe release {tag} is published but the site was not flipped to its "
            f"checksum. Run the orchestrator's post-release site flip, tools/set-release-links.py with "
            f"{flip_steps()}, where the published release checksum is {claimed}; see the release runbook."
        )
        checksum_code = 1
    else:
        print(
            f"The verify page checksum {site_sum} matches the published {zip_name} "
            f"for release {tag}."
        )
        checksum_code = 0
    # The hosted plugin side of this published release: the unhosted state makes no gh call, the pre-tag state (the
    # page still carries the note) keeps the previously hosted version, and the published state is held to the
    # release's plugin .sha256 and SHA256SUMS, with its skill line held to claimed, the skill digest verified above.
    # A failure here hides neither report above, nor they it.
    plugin_code = plugin_side_code(version, redirects, pending=pending is not None, released=True,
                                   skill_digest=claimed)
    # The GitHub plugin zip the verify page links to, from FIRST_PLUGIN_RELEASE on, is downloaded and held to its
    # published .sha256 and to the published SHA256SUMS in every hosting state, with the skill line of that
    # SHA256SUMS held to claimed, so a missing or wrong GitHub zip, plugin .sha256 or skill line cannot pass.
    github_code = github_plugin_zip_code(tag, version, skill_digest=claimed)
    return max(date_code, checksum_code, plugin_code, github_code)


def main() -> int:
    """Run the gate. SIGCHLD is reset first, before any child starts (see
    reset_sigchld). The extractor is then probed here, inside the protected
    path, so a probe that ends in exit 3 contributes 3 while the checksum
    comparison still runs and reports; the most severe code wins (3 over 2
    over 1 over 0)."""
    reset_sigchld()
    load_code = probe_release_date_tool()
    try:
        code = check_site_checksum(load_code)
    except SystemExit as stop:
        if stop.code not in (2, 3):
            raise
        code = stop.code
    code = max(load_code, code)
    if code >= 2:
        raise SystemExit(code)
    return code


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(f"{sys.argv[0]}: unknown argument {sys.argv[1]!r}; this check takes no argument", file=sys.stderr)
        sys.exit(2)
    sys.exit(main())
