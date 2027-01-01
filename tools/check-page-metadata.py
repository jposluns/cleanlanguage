#!/usr/bin/env python3
"""Check that every content page carries accurate author and date metadata.

The site declares an author and two dates per page, so a crawler and a reader
can both see who wrote a page and when it last changed. Hand-maintained dates
rot silently: a page gets edited, the stamped date stays where it was, and the
page then asserts something false. This gate makes that rot fail loudly.

What it verifies, per page
--------------------------

1. The required tags are present: ``author``, ``article:published_time``,
   ``article:modified_time``, and ``article:author``.
2. Both dates are ``YYYY-MM-DD``.
3. ``article:modified_time`` is not more than ``MODIFIED_STAMP_TOLERANCE_DAYS``
   days older than the file's last commit date, and is not in the future. This is
   the rot check: if a page changed well after the date it claims, the claim is
   false. A bounded tolerance is allowed because a squash merge re-dates edited
   pages to the merge day, which can be a day or more after the stamp was set.
   The comparison is one-sided, so a stamp made in a working tree before the
   commit lands does not fail spuriously. When HEAD and ``PROTECTED_REF`` have
   exactly 1 merge base, the page's mode and blob at HEAD equal its mode and blob
   at that base, and git hash-object of the working-tree path gives that same
   blob, the last commit date is read at that base, so a branch whose own commits
   changed a page and then restored it is not asked to restamp it. That hash
   applies the attributes and filters that git reads and can apply, such as a
   clean filter from local, global, system or environment configuration. An
   attribute or a filter that is not required and that git cannot apply, such as
   working-tree-encoding=UTF-16 on bytes with no byte order mark or a failing
   clean filter, makes git hash-object print an error, exit 0 and hash the bytes
   as they are. The hash also follows a symbolic link and does not see the
   working-tree mode, so it can differ from what staging the page would keep.
   Otherwise, such as with more than 1 merge base or in a clone without that ref,
   the date is read at HEAD.
4. ``article:published_time`` is the date the file was added to the
   repository, or a day before that date and after the date of the 1 parent
   of the commit that added the file. That parent does not hold the file, so
   the file came into the history after the parent's commit and no later
   than the adding commit. The earlier days are accepted because a change
   that lands as 1 commit on a later day gives each page it adds that day as
   its added date. A stamp after the added date, a stamp on or before the
   parent's date, and a stamp other than the added date when the adding
   commit has no parent, or when the parent's date is not before the added
   date, are problems.
   ``PUBLISHED_OVERRIDES`` records the deliberate exceptions, each with the
   first publication date that the page's stamp must equal in place of the
   dates from git: the 3 pages that moved from another path and keep their
   first publication dates. A recorded date is data that a reviewer reads;
   the gate does not compare it with git history.
   A known gap, which this gate does not close: the comparisons above need
   an added date from git. When git gives no added date for a page that
   has no entry in ``PUBLISHED_OVERRIDES``, the published stamp is checked
   only for its form, ``YYYY-MM-DD`` (check 2). It is compared with no
   date, so a stamp of any day passes, and so does a stamp of that form
   that names no calendar day. git gives no added date for, among others,
   a page that a merge commit (a commit with more than 1 parent) adds, and
   a page that a root commit adds when ``log.showRoot`` is false in git
   configuration. So for such a page, unlike in a shallow clone (below), a
   check that git history cannot answer passes.
5. ``article:modified_time`` is not in the future.
6. Every page's primary content entity (an Article and its siblings, a
   CreativeWork, or a WebPage) carries an ``author`` in which every author is a
   Person object whose name is the meta author, so a stray co-author fails. A
   secondary entity (a Comment, a Review, an FAQPage, or a typeless object) is
   exempt. The gate reads top-level JSON-LD objects and the members of a
   top-level array, skipping HTML comments; it does not descend into an
   ``@graph`` container, so a page whose only author sits inside an ``@graph``
   fails loudly rather than passing. An author name may be a string or a value
   object (``@value``); JSON-LD dates are not cross-checked here, since the
   meta-versus-git checks above already guard date rot.
7. Every page names the same author, so one page cannot drift from the rest.
8. Every active ``og:image`` and ``twitter:image`` URL on the site's own origin
   resolves to a file that exists at its exact spelling. The origin is matched by
   normalized scheme, host, and port, the query and fragment are ignored, and a
   declaration inside a ``<template>`` or ``<noscript>`` does not count. These
   URLs are absolute, because a crawler needs them to be, which puts them outside
   the relative-link scope of check-links.py, so a card pointing at a missing
   file would otherwise ship unnoticed.
The sitemap is no longer checked here. ``tools/generate-sitemap.py`` regenerates
``site/sitemap.xml`` from these same pages, driven by the same
``tools/sitemap-config.json``, and verifies it byte for byte, which subsumes and
strengthens the per-page listing and ``lastmod`` comparison this gate used to make.

What it does not verify
-----------------------

It proves the dates are internally consistent and consistent with git history,
and that the referenced card files exist. It does not prove any particular
crawler reads or displays any of it. It says nothing about whether the prose on
a page is current, only about when the file changed, and nothing about whether an
image's contents are correct, only that the file is there.

``site/404.html`` is out of scope: it is ``noindex`` and carries no social or
authorship metadata by design.

Git history is required. A shallow clone cannot answer when a file was added, so
this exits 3 rather than passing, on the principle that an unanswerable check is
never a pass. In CI that means ``actions/checkout`` needs ``fetch-depth: 0``.
The 3 git log calls that read the history of a page's path carry
``--no-follow``, so a ``log.follow`` setting in git configuration does not
move the added date, the adding commit's parent or the last change date.

Exit codes:
  0  every page passed
  1  at least one page has a problem
  2  an argument was given; the check takes none and refuses it before it
     reads any file that it checks
  3  the check could not run: a shallow clone, whose history is
     incomplete; git could not be run, such as when it is not on PATH; a
     failed git call, such as git merge-base when ``PROTECTED_REF`` shares
     no history with HEAD, or git hash-object when it fails for the
     working-tree page, such as when a required filter fails; a merge base
     list with no line; git output that the gate cannot use, such as a
     byte that is not ASCII in a date or an object name, or object names
     of different lengths in the readings for a page; a page could not
     be read; tools/sitemap-config.json could not be read or used to list
     the pages; no content pages were found; or tools/web_metadata.py or
     tools/sitemap_engine.py could not be loaded
"""

from __future__ import annotations

import datetime as dt
import html.parser
import json
import os
import re
import stat
import subprocess
import sys
import types
from pathlib import Path

# An argument is refused here, before the sibling modules below are read.
if __name__ == "__main__" and len(sys.argv) > 1:
    print(f"{sys.argv[0]}: unknown argument {sys.argv[1]!r}; this check takes no argument", file=sys.stderr)
    sys.exit(2)

REPO_ROOT = Path(__file__).resolve().parent.parent
SITE_ROOT = REPO_ROOT / "site"

TOOLS_DIR = Path(__file__).resolve().parent


def die(message: str) -> None:
    print(f"check-page-metadata: {message}", file=sys.stderr)
    raise SystemExit(3)


def _load_sibling(name: str, needs: tuple[str, ...]):
    """Load tools/<name>.py by its explicit path, leaving sys.path unchanged.

    The source is always read, compiled and run as a fresh module, so no cached
    bytecode stands in for it. The module is in sys.modules under name while it
    runs, so a later sibling can import it by that name, and is removed from it
    when the load fails. A source that is not a regular file, or that cannot be
    read, compiled or run, or that lacks any name in needs, means that the check
    could not run (exit 3).
    """
    path = TOOLS_DIR / f"{name}.py"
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


# The sibling modules load by explicit path, so sys.path never names the tools
# folder and no file planted there can be imported. web_metadata loads first
# under its own name, because sitemap_engine imports it by that name.
web_metadata = _load_sibling("web_metadata", ("UrlError", "parse_origin", "meta_tags", "link_tags", "contained",
                                              "same_origin_path", "locate_on_disk"))
engine = _load_sibling("sitemap_engine", ("EngineError", "load_config", "enumerate_pages"))

SITEMAP_CONFIG = REPO_ROOT / "tools" / "sitemap-config.json"

# Pages whose publish date cannot come from git history, each as (the expected
# first publication date, the reason). A page that was deleted and re-added, or
# moved in from elsewhere, belongs here rather than being handled by weakening
# the check: check_page() requires the page's article:published_time to equal
# the recorded date, in place of the date that git shows the file was added.
# The 3 pages moved from another path (/standard/ to /details/, /demo/ to
# /use/ and /instructions/ to /for-ai/, template 1.2); the added date that
# added_date() reads for the new path is that of the move, not of the first
# publication. A page that is new has no entry here: check_page() holds its
# stamp to the dates that git gives for the commit that added it.
PUBLISHED_OVERRIDES: dict[str, tuple[str, str]] = {
    "site/details/index.html": ("2026-07-28", "moved from site/standard/index.html"),
    "site/use/index.html": ("2026-07-28", "moved from site/demo/index.html"),
    "site/for-ai/index.html": ("2026-08-15", "moved from site/instructions/index.html"),
}


# Match the ld+json script tag tolerant of attribute order and quote style, and
# strip HTML comments before scanning so a commented-out block cannot satisfy
# the author requirement.
class _LDJSONScripts(html.parser.HTMLParser):
    """Collect the text of ``<script type="application/ld+json">`` elements.

    Parsing the markup, rather than matching a regex over raw HTML, matches the
    ``type`` attribute exactly (never a ``data-type`` suffix), handles attribute
    order and quoting, does not end a tag on a quoted ``>``, and never collects a
    commented-out block, all without altering the JSON text (a global comment
    strip would corrupt a JSON string that contains the comment delimiters).
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.blocks: list[str] = []
        self._collecting = False
        self._buf: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            # HTML tokenization keeps the first of a repeated attribute, so a
            # later duplicate never changes the effective type.
            values: dict[str, str] = {}
            for name, value in attrs:
                values.setdefault(name.lower(), value or "")
            self._collecting = (
                values.get("type", "").strip(" \t\n\f\r").lower() == "application/ld+json"
            )
            self._buf = []

    def handle_endtag(self, tag):
        if tag == "script" and self._collecting:
            self.blocks.append("".join(self._buf))
            self._collecting = False
            self._buf = []

    def handle_startendtag(self, tag, attrs):
        # HTML does not honour a self-closing flag on the non-void <script>
        # element: a browser's parser treats <script .../> as an opening tag
        # whose content follows. Mirror that so a mis-serialized block is
        # collected and checked, not silently dropped.
        if tag == "script":
            self.handle_starttag(tag, attrs)

    def handle_data(self, data):
        if self._collecting:
            self._buf.append(data)

    def close(self) -> None:
        # An unclosed <script> at end of input still holds buffered content; flush
        # it so a missing </script> cannot drop (and thus hide) a block.
        super().close()
        if self._collecting and self._buf:
            self.blocks.append("".join(self._buf))
            self._collecting = False
            self._buf = []


def ld_json_blocks(text: str) -> list[str]:
    """The text content of every ld+json script block in ``text``."""
    parser = _LDJSONScripts()
    parser.feed(text)
    parser.close()
    return parser.blocks


def _reject_json_constant(token: str) -> None:
    """Reject the constants ``json.loads`` accepts but strict JSON forbids.

    NaN and Infinity parse by default, so a block that carries them would read
    as well formed here yet be rejected by a strict consumer. Treat them as a
    parse failure, like any other malformed block.
    """
    raise ValueError(f"non-standard JSON constant {token}")


# The JSON-LD @type values that mark a page's primary content entity, whose
# author must name the meta author. Secondary entities (a Comment, a Review, an
# FAQPage, or a typeless object) are exempt. CreativeWork covers the landing
# page; Article and its siblings cover the rest.
PRIMARY_TYPES = frozenset({
    "Article", "NewsArticle", "TechArticle", "BlogPosting", "ScholarlyArticle",
    "Report", "CreativeWork", "WebPage",
})
# The schema.org author @type the gate accepts. A matching name carried on any
# other type (for example PostalAddress) does not satisfy the requirement.
AUTHOR_TYPES = frozenset({"Person"})


def _ld_types(obj: dict) -> set:
    """The set of @type values on ``obj`` (a string, or a list of strings)."""
    value = obj.get("@type")
    if isinstance(value, str):
        return {value}
    if isinstance(value, list):
        return {t for t in value if isinstance(t, str)}
    return set()


def _author_ok(author: object, meta_author: str) -> bool:
    """True when there is at least one author entry other than null and
    every entry other than null, since a null entry is skipped, is an
    accepted author-type object whose ``name``, with str.strip() applied, is
    ``meta_author``. str.strip() removes each character at the ends for
    which str.isspace() is true, such as ASCII white space, U+0085, U+00A0,
    U+3000 and U+001C to U+001F, and no other, such as U+200B. A stray or
    stale co-author, a non-Person author, or a bare-string author fails; a
    name may be a string or a value object ``{"@value": "..."}``, trimmed
    alike. This enforces the site's single-author convention."""
    items = [item for item in (author if isinstance(author, list) else [author])
             if item is not None]
    if not items:
        return False
    for item in items:
        if not isinstance(item, dict) or not (_ld_types(item) & AUTHOR_TYPES):
            return False
        name = item.get("name")
        if isinstance(name, dict):
            name = name.get("@value")
        if not (isinstance(name, str) and name.strip() == meta_author):
            return False
    return True


ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# A page's modified stamp may sit a little before the file's last commit date:
# a squash merge re-dates edited pages to the merge day, which can be a day or
# more after the stamp was set. Tolerate that window so a normal cross-day merge
# does not red the gate, while a stamp more than this many days behind the last
# commit still flags a forgotten bump. article:modified_time in the future is
# still rejected separately.
MODIFIED_STAMP_TOLERANCE_DAYS = 7

REQUIRED_PROPERTIES = ("article:published_time", "article:modified_time", "article:author")

# The site's own origin. Image URLs are written absolute, because a crawler needs
# an absolute URL, which puts them outside check-links.py's relative-link scope.
# A card URL pointing at a file that does not exist would otherwise ship
# unnoticed, so the image references are resolved back to files here.
SITE_ORIGIN = "https://cleanlanguage.ai"
IMAGE_REFERENCES = ("og:image", "twitter:image")

# The protected line, read by exact refname. A clone can lack this ref even
# with full history, such as a remote-less clone or a CI checkout that does
# not create it, and then every page is dated at HEAD. With the ref,
# last_change_date() dates a page at the 1 merge base of HEAD and this ref
# when the page's mode and blob at HEAD equal those at that base and git
# hash-object of its working-tree path gives that blob, so a branch that
# changes a page and then restores it is not asked to restamp it. The
# working-tree mode is not compared, and the hash applies the attributes
# and filters that git reads and can apply, as last_change_date() says.
PROTECTED_REF = "refs/remotes/origin/main"


# The variables through which git reads a pathspec as a glob, as a literal
# path or with no regard to case. git() removes them and sets
# GIT_LITERAL_PATHSPECS, so a page path is read as that path.
PATHSPEC_VARIABLES = ("GIT_GLOB_PATHSPECS", "GIT_NOGLOB_PATHSPECS", "GIT_ICASE_PATHSPECS")


def git(*args: str) -> bytes:
    """git's stdout for args, run in REPO_ROOT, as bytes that are neither
    decoded nor translated. blob_at() splits the git ls-tree -z output at
    each NUL byte, each entry at its first tab and the part before that tab
    at each space, and protected_base() splits the git for-each-ref listing
    at each line feed and each line at its first space. The other readings
    decode the output as ASCII and split it at each line feed, as
    output_lines() says, and a date, a merge base, an object name or a mode
    is decoded as ASCII. Output that is not of the form that git prints
    there means that the check could not run (exit 3), as unusable() says,
    save a refname below PROTECTED_REF, which protected_base() does not
    check against git's refname rules. So do object names of different
    lengths among those that last_change_date() reads for a page: each
    object name in the git for-each-ref listing, which holds the tip of
    PROTECTED_REF, each merge base, each object name in a git ls-tree
    entry and the git hash-object result. A path argument is a str, which
    subprocess encodes as os.fsencode() does. git runs with
    GIT_LITERAL_PATHSPECS set to 1 and without PATHSPEC_VARIABLES, so git
    log and git ls-tree read a page path as that path. git that cannot be
    run, such as when it is not on PATH, or a git call that fails means
    that the check could not run (exit 3); the message shows git's stderr
    decoded with os.fsdecode()."""
    environment = {key: value for key, value in os.environ.items() if key not in PATHSPEC_VARIABLES}
    environment["GIT_LITERAL_PATHSPECS"] = "1"
    try:
        result = subprocess.run(["git", "-C", str(REPO_ROOT), *args], capture_output=True,
                                env=environment)
    except OSError as error:
        die(f"git could not be run: {error}")
    if result.returncode != 0:
        die(f"git {' '.join(args)} failed: {os.fsdecode(result.stderr).strip()}")
    return result.stdout


def ascii_output(output: bytes, args: tuple[str, ...]) -> str:
    """output, which git printed for args, decoded as ASCII. It is used for
    the output that git prints in ASCII, such as a date or an object name,
    so a byte that is not ASCII there is output that the gate cannot use,
    and the check could not run (exit 3)."""
    try:
        return output.decode("ascii")
    except UnicodeDecodeError:
        die(f"git {' '.join(args)} printed a byte that is not ASCII: {output!r}")


# An object name as git prints it: 40 lower-case hexadecimal digits under
# SHA-1 and 64 under SHA-256.
OBJECT_NAME = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
# The mode and type pairs that git ls-tree prints for a tree entry: a
# regular file, an executable file or a symbolic link is a blob, a folder
# is a tree, and a gitlink is a commit.
TREE_ENTRIES = frozenset({(b"100644", b"blob"), (b"100755", b"blob"), (b"120000", b"blob"),
                          (b"040000", b"tree"), (b"160000", b"commit")})
# A date as git log --format=%cs prints it.
COMMIT_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def unusable(args: tuple[str, ...], output: bytes) -> None:
    """Stop the check (exit 3) for output, which git printed for args and
    which the gate cannot use, such as a value that git does not print
    there."""
    die(f"git {' '.join(args)} printed output that the gate cannot use: {output!r}")


def object_name(text: str, args: tuple[str, ...], output: bytes, length: int | None = None) -> str:
    """text, which git printed for args in output, when it is an object
    name and, when length is given, has that length; any other text stops
    the check (exit 3), since git prints the object names of a repository
    at 1 length."""
    if OBJECT_NAME.fullmatch(text) is None or (length is not None and len(text) != length):
        unusable(args, output)
    return text


def output_lines(output: bytes, args: tuple[str, ...]) -> list[str]:
    """The lines of output, which git printed for args, decoded as ASCII
    and split at each line feed, as git ends each line that it prints with
    a line feed. Output that is not empty and does not end with a line feed
    stops the check (exit 3)."""
    lines = ascii_output(output, args).split("\n")
    if lines.pop() != "":
        unusable(args, output)
    return lines


def commit_dates(*args: str, most: int | None = None) -> list[str]:
    """The dates that git log prints for args, 1 line for each commit that
    it lists, when each line is a calendar date in the form YYYY-MM-DD and,
    when most is given, there are at most that many. Any other output stops
    the check (exit 3)."""
    output = git(*args)
    dates = output_lines(output, args)
    if most is not None and len(dates) > most:
        unusable(args, output)
    for date in dates:
        if COMMIT_DATE.fullmatch(date) is None:
            unusable(args, output)
        try:
            dt.date.fromisoformat(date)
        except ValueError:
            unusable(args, output)
    return dates


def require_full_history() -> None:
    """Stop the check (exit 3) unless git rev-parse --is-shallow-repository
    prints the 1 line false, as it does in a repository with full history:
    the 1 line true means a shallow clone, and any other output is output
    that the gate cannot use."""
    args = ("rev-parse", "--is-shallow-repository")
    output = git(*args)
    status = output_lines(output, args)
    if status == ["true"]:
        die(
            "the repository is a shallow clone, so file history cannot be read. "
            "Unshallow it, or set fetch-depth: 0 on actions/checkout."
        )
    if status != ["false"]:
        unusable(args, output)


# The option that each git log call for the history of 1 path carries. With
# log.follow set to true in git configuration, git log acts as if --follow
# were given when it is given 1 path: it reads the commit that adds a page
# beside a similar file that it deletes as a rename, not as an addition,
# and goes on to list the history of the deleted path, and it can leave
# out a merge commit that changed the page. --no-follow on the command line
# outranks the setting, whichever source of configuration holds it, so the
# 3 calls read the history of the page's own path. The date reading in
# parent_date() names no path, so the setting does not reach it.
NO_FOLLOW = "--no-follow"


def added_date(relative: str) -> str | None:
    """The date the path was added, or None if history does not record it.
    The listing is read with NO_FOLLOW, so it holds the commits that add
    this path and none that add a path that git reads as its earlier name."""
    dates = commit_dates("log", "--diff-filter=A", "--format=%cs", NO_FOLLOW, "--", relative)
    return dates[-1] if dates else None


def parent_date(relative: str) -> str | None:
    """The date of the 1 parent of the commit that added_date() dates, or
    None when git lists no such commit, when that commit has no parent or
    more than 1, or when git log prints no date for the parent. The
    listing that added_date() reads is read a second time, with NO_FOLLOW
    as there and with each commit's parents in place of its date, and its
    last line is taken, as added_date() takes the last date. git lists a
    commit with 1 parent
    there when the commit's diff against that parent adds the path, so
    that parent does not hold the path. The parent's date is then read
    with git log -1 at the parent. A failed git call means that the check
    could not run (exit 3), and so does output that the gate cannot use: a
    byte that is not ASCII, a listing that is not empty and does not end
    with a line feed, a line of it that is not empty and is not object
    names joined by 1 space each, or a date reading that is not at most 1
    calendar date. The lengths of the names are not compared."""
    args = ("log", "--format=%P", "--diff-filter=A", NO_FOLLOW, "--", relative)
    output = git(*args)
    parents = [[object_name(name, args, output) for name in line.split(" ")] if line else []
               for line in output_lines(output, args)]
    if not parents or len(parents[-1]) != 1:
        return None
    dates = commit_dates("log", "--format=%cs", "-1", parents[-1][0], "--", most=1)
    return dates[0] if dates else None


def calendar_day(text: str | None) -> dt.date | None:
    """The day that text names when it is a calendar date in the form that
    COMMIT_DATE matches in full, YYYY-MM-DD in ASCII digits, or None."""
    if not isinstance(text, str) or COMMIT_DATE.fullmatch(text) is None:
        return None
    try:
        return dt.date.fromisoformat(text)
    except ValueError:
        return None


def protected_base() -> str | None:
    """The merge base of HEAD and PROTECTED_REF when there is exactly 1, or
    None when there are more than 1, since the base git prints then depends
    on commit dates, or when git for-each-ref lists no ref of exactly that
    name. Its listing is split at each line feed, which git refuses in a
    refname, and each refname is compared, as bytes, with PROTECTED_REF. A
    ref it does not list, such as a dangling symbolic ref, reads as absent.
    Any failed git call, such as git merge-base when the ref shares no
    history with HEAD, means that the check could not run (exit 3), as does
    a merge base list with no line. So does output that the gate cannot
    use: a listing that is not empty and does not end with a line feed, a
    line whose part before its first space neither is PROTECTED_REF nor
    starts with it and a slash, as each ref git lists for that pattern does,
    a line with no object name after its first space, a line whose object
    name differs in length from that of the listing's first line, the
    protected refname listed twice, merge base output that is not empty
    and does not end with a line feed, a merge base line that is not 1
    object name, an object name on more than 1 merge base line, or a merge
    base line whose object name differs in length from the tip of
    PROTECTED_REF, since git prints the object names of a repository at 1
    length."""
    args = ("for-each-ref", "--format=%(refname) %(objectname)", PROTECTED_REF)
    output = git(*args)
    lines = output.split(b"\n")
    if lines.pop() != b"":
        unusable(args, output)
    protected = PROTECTED_REF.encode("ascii")
    tip = None
    length = None
    for line in lines:
        name, _, line_tip = line.partition(b" ")
        if name != protected and not name.startswith(protected + b"/"):
            unusable(args, output)
        line_tip = object_name(ascii_output(line_tip, args), args, output, length)
        length = len(line_tip)
        if name == protected:
            if tip is not None:
                unusable(args, output)
            tip = line_tip
    if tip is None:
        return None
    merge_args = ("merge-base", "--all", "HEAD", tip)
    output = git(*merge_args)
    bases = output_lines(output, merge_args)
    if not bases:
        die(f"git merge-base --all HEAD {tip} printed no merge base")
    for base in bases:
        object_name(base, merge_args, output, len(tip))
    if len(set(bases)) != len(bases):
        unusable(merge_args, output)
    return bases[0] if len(bases) == 1 else None


def blob_at(revision: str, relative: str, length: int | None = None) -> tuple[str, str] | None:
    """The mode and object name of the file at relative in revision, or None
    when revision has no blob there. git ls-tree -z ends each entry with a
    NUL byte, and the entry's name is compared, as bytes, with
    os.fsencode(relative). A failed git call means that the check could not
    run (exit 3), and so does output that the gate cannot use: output that
    is not empty and does not end with a NUL byte, more than 1 entry, or an
    entry that is not a mode and type pair in TREE_ENTRIES, joined by 1
    space, then a space, an object name, of length digits when length is
    given, a tab and os.fsencode(relative). The part before the tab is
    split at each single space."""
    args = ("ls-tree", "-z", revision, "--", relative)
    output = git(*args)
    entries = output.split(b"\0")
    if entries.pop() != b"":
        unusable(args, output)
    if len(entries) > 1:
        unusable(args, output)
    for entry in entries:
        info, _, name = entry.partition(b"\t")
        fields = info.split(b" ")
        if name != os.fsencode(relative) or len(fields) != 3 or (fields[0], fields[1]) not in TREE_ENTRIES:
            unusable(args, output)
        blob = object_name(ascii_output(fields[2], args), args, output, length)
        if fields[1] == b"blob":
            return fields[0].decode("ascii"), blob
    return None


def last_change_date(relative: str) -> str | None:
    """The date of the last commit that changed the file, read at HEAD.

    When protected_base() gives a merge base, the file's mode and blob at HEAD
    equal its mode and blob there, and git hash-object of the working-tree
    path gives that same blob, the branch's own commits left the file as that
    base has it, so the date is read there instead. git hash-object applies
    the attributes and filters that git reads and can apply, such as those in
    the repository's attributes files, in core.attributesFile, in the user's
    and the system's attributes files, and in local, global, system or
    environment configuration, such as GIT_CONFIG_COUNT. An attribute or a
    filter that is not required and that git cannot apply, such as
    working-tree-encoding=UTF-16 on bytes with no byte order mark or a failing
    clean filter, makes git hash-object print an error, exit 0 and hash the
    bytes as they are, so the date can be read at the base where git add of
    the file fails; a required filter that fails makes git hash-object fail,
    so the gate exits 3. git hash-object follows a symbolic link, and the
    working-tree mode is not compared. So the working-tree check can differ
    from what staging the file would keep, such as for a clean filter that
    maps an edit back to the blob at HEAD, or for an uncommitted mode-only
    change. Otherwise the date is read at HEAD. At either revision the
    date is read with NO_FOLLOW. A failed git call means that
    the check could not run, so the gate exits 3, and so does output that the
    gate cannot use, such as a git hash-object result that is not 1 line
    holding an object name, an object name in a git ls-tree entry or a git
    hash-object result whose length differs from the merge base's, or more
    than 1 date from git log -1.
    """
    revision = "HEAD"
    base = protected_base()
    if base is not None:
        here = blob_at("HEAD", relative, len(base))
        # git hash-object of the working-tree path runs only when the mode
        # and blob at HEAD equal those at the base, so this function makes
        # from 2 to 6 git calls for a page, at most 1 of them git
        # hash-object.
        if here is not None and here == blob_at(base, relative, len(base)):
            args = ("hash-object", "--", relative)
            output = git(*args)
            lines = output_lines(output, args)
            if len(lines) != 1:
                unusable(args, output)
            if object_name(lines[0], args, output, len(base)) == here[1]:
                revision = base
    dates = commit_dates("log", "-1", "--format=%cs", NO_FOLLOW, revision, "--", relative, most=1)
    return dates[0] if dates else None


def content_pages() -> list[Path]:
    """The content pages, enumerated by the shared engine so this gate and the
    sitemap generator start from the same set. A bad shared config makes this
    gate exit 3, matching its own could-not-run contract, rather than crashing."""
    try:
        config = engine.load_config(SITEMAP_CONFIG)
        return engine.enumerate_pages(SITE_ROOT, config["include"], config["exclude"])
    except engine.EngineError as error:
        die(str(error))


def check_page(path: Path, today: str) -> tuple[list[str], str | None]:
    """Return the problems found on one page, and the author it names."""
    relative = path.relative_to(REPO_ROOT).as_posix()
    problems: list[str] = []
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        die(f"could not read {relative}: {error}")

    names: dict[str, str] = {}
    properties: dict[str, str] = {}
    image_refs: list[tuple[str, str]] = []
    for attributes in web_metadata.meta_tags(text):
        content = attributes.get("content")
        if content is None:
            continue
        if "name" in attributes:
            names[attributes["name"]] = content
        if "property" in attributes:
            properties[attributes["property"]] = content
        for ref in IMAGE_REFERENCES:
            if ref in (attributes.get("property"), attributes.get("name")):
                image_refs.append((ref, content))

    author = names.get("author")
    if not author:
        problems.append('missing <meta name="author">')

    for prop in REQUIRED_PROPERTIES:
        if prop not in properties:
            problems.append(f"missing {prop}")

    published = properties.get("article:published_time")
    modified = properties.get("article:modified_time")

    for label, value in (("article:published_time", published), ("article:modified_time", modified)):
        if value is not None and not ISO_DATE.match(value):
            problems.append(f"{label} is {value!r}, expected YYYY-MM-DD")

    added = added_date(relative)
    changed = last_change_date(relative)
    if changed is None:
        problems.append("git records no commit for this file, so its dates cannot be checked")

    if modified and ISO_DATE.match(modified):
        try:
            modified_date = dt.date.fromisoformat(modified)
        except ValueError:
            problems.append(f"article:modified_time {modified} is not a real calendar date")
        else:
            if changed:
                days_late = (dt.date.fromisoformat(changed) - modified_date).days
                if days_late > MODIFIED_STAMP_TOLERANCE_DAYS:
                    problems.append(
                        f"article:modified_time is {modified} but the file last changed {changed}, "
                        f"{days_late} days later, beyond the {MODIFIED_STAMP_TOLERANCE_DAYS}-day tolerance; "
                        f"update the stamp to {changed} or to within {MODIFIED_STAMP_TOLERANCE_DAYS} days of it"
                    )
            if modified > today:
                problems.append(f"article:modified_time {modified} is in the future (today is {today})")

    if published and ISO_DATE.match(published):
        override = PUBLISHED_OVERRIDES.get(relative)
        if override is not None:
            # The recorded date stands in for the added date, and the stamp
            # must equal it. A recorded date that is not a calendar date in
            # the form that git prints one is a problem of its own, so an
            # entry cannot admit a stamp that names no day.
            expected, reason = override
            if not isinstance(expected, str) or COMMIT_DATE.fullmatch(expected) is None:
                recorded = None
            else:
                try:
                    recorded = dt.date.fromisoformat(expected)
                except ValueError:
                    recorded = None
            if recorded is None:
                problems.append(
                    f"PUBLISHED_OVERRIDES records {expected!r} as the first publication date of this page "
                    f"({reason}), which is not a calendar date YYYY-MM-DD; correct the entry"
                )
            elif published != expected:
                problems.append(
                    f"article:published_time is {published} but PUBLISHED_OVERRIDES records {expected} as the "
                    f"first publication date of this page ({reason}); correct the stamp, or the recorded date"
                )
        elif added and published != added:
            # The 1 parent of the commit that added the page does not hold
            # the page, so the page came into the history after that
            # parent's commit and no later than the adding commit. A stamp
            # that names a day after the parent's date and before the added
            # date is accepted, since a change that lands as 1 commit on a
            # later day gives each page it adds that day as its added date.
            # A stamp of the parent's own day is a problem, although the
            # page may have been made later on that day. parent_date() is
            # read only for a stamp that names a day before the added date.
            # A stamp that names no such day, or for which there is no 1
            # parent to date, is held to the added date and is a problem,
            # and so is each stamp before the added date when the parent's
            # date is not before the added date, which git allows.
            stamp, last = calendar_day(published), calendar_day(added)
            first = None
            if stamp is not None and last is not None and stamp < last:
                first = calendar_day(parent_date(relative))
            if first is None or not first < last:
                problems.append(
                    f"article:published_time is {published} but git shows the file was added "
                    f"{added}; correct the stamp, or record the exception in PUBLISHED_OVERRIDES"
                )
            elif not first < stamp:
                problems.append(
                    f"article:published_time is {published} but git shows the file was added "
                    f"{added} by a commit whose parent, dated {first.isoformat()}, does not hold it, so the "
                    f"stamp must name a day after {first.isoformat()} and no later than {added}; correct the "
                    "stamp, or record the exception in PUBLISHED_OVERRIDES"
                )

    for reference, url in image_refs:
        try:
            url_path = web_metadata.same_origin_path(url, SITE_ORIGIN)
        except web_metadata.UrlError as error:
            problems.append(
                f"{reference} points at {url!r}, which is not a valid image URL "
                f"({error})"
            )
            continue
        if url_path is None:
            continue
        status, target = web_metadata.locate_on_disk(url_path, SITE_ROOT)
        if status == "outside":
            problems.append(
                f"{reference} points at {url}, which resolves outside "
                f"the site directory"
            )
        elif status == "missing":
            problems.append(
                f"{reference} points at {url}, but "
                f"{target.relative_to(REPO_ROOT)} does not exist"
            )
        elif status == "case":
            problems.append(
                f"{reference} points at {url}, but the file on disk is spelled "
                f"{target.relative_to(REPO_ROOT)}; a case-sensitive server "
                f"would return 404"
            )

    ld_author_ok = False
    ld_author_problem = False
    for raw in ld_json_blocks(text):
        try:
            parsed = json.loads(raw, parse_constant=_reject_json_constant)
        except (ValueError, RecursionError) as error:
            problems.append(f"JSON-LD does not parse: {error}")
            ld_author_problem = True
            continue
        for data in (parsed if isinstance(parsed, list) else [parsed]):
            if not isinstance(data, dict) or not (_ld_types(data) & PRIMARY_TYPES):
                # Only a primary content entity (Article, CreativeWork, ...) must
                # carry the author. A secondary entity (Comment, Review, FAQPage,
                # or a typeless object) is exempt, so a multi-entity page is
                # neither false-failed nor able to satisfy the requirement from a
                # secondary object. Date agreement is left to the meta-vs-git
                # checks above.
                continue
            if author is not None and _author_ok(data.get("author"), author):
                ld_author_ok = True
            else:
                problems.append(
                    "a primary JSON-LD content entity does not carry an author "
                    "that is a Person object whose name matches the meta author"
                )
                ld_author_problem = True

    if not ld_author_ok and not ld_author_problem:
        problems.append(
            "no JSON-LD primary content entity names an author matching the meta "
            "author; add a Person author whose name matches the meta author"
        )

    return problems, author


def report(line: str = "") -> None:
    """Print line with print(), with each lone surrogate from \\udc80 to
    \\udcff, which os.fsdecode() gives for a byte that the file system
    encoding could not decode, such as 0xff in a page path, shown as a
    backslash escape, such as the 4 characters \\xff. Every other character
    is printed unchanged, under any file system encoding. Under a file
    system encoding that is not UTF-8, such as ascii under LC_ALL=C with
    UTF-8 mode off, a byte of a UTF-8 path that it cannot decode is also
    shown as an escape, such as \\xc3\\xa9 for a folder named by the UTF-8
    bytes 0xc3 0xa9, where printing the line unchanged would write those 2
    bytes to a stdout whose error handler is surrogateescape."""
    print(re.sub("[\udc80-\udcff]", lambda match: f"\\x{ord(match.group()) - 0xdc00:02x}", line))


def main() -> int:
    require_full_history()
    pages = content_pages()
    if not pages:
        die(f"no content pages found under {SITE_ROOT}")

    today = dt.date.today().isoformat()
    findings: dict[str, list[str]] = {}
    authors: dict[str, list[str]] = {}

    for path in pages:
        relative = path.relative_to(REPO_ROOT).as_posix()
        try:
            problems, author = check_page(path, today)
        except (OSError, ValueError) as error:
            die(f"could not read {relative}: {error}")
        if problems:
            findings[relative] = problems
        if author:
            authors.setdefault(author, []).append(relative)

    if len(authors) > 1:
        listed = "; ".join(f"{name!r} on {len(files)} page(s)" for name, files in authors.items())
        findings.setdefault("(across pages)", []).append(
            f"pages disagree on the author: {listed}"
        )

    if findings:
        report("Page metadata problems found:")
        for relative, problems in findings.items():
            report(f"  {relative}")
            for problem in problems:
                report(f"    - {problem}")
        total = sum(len(v) for v in findings.values())
        report(f"\n{total} problem(s) across {len(findings)} page(s).")
        return 1

    author = next(iter(authors), "(none)")
    report(
        f"All {len(pages)} content pages carry author and date metadata "
        f"consistent with git history. Author: {author}."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
