#!/usr/bin/env python3
"""Check: no tracked file or path name holds a worker or other third-party email address.

The adopter-owned rule .claude/rules/external/no-worker-identifiers.md bars any worker email
address, account identifier, seat label, or other third-party identifier from every public or
potentially public surface of this repository. This suite enforces the email class of that rule
on the stored blob of every file that git ls-files --stage lists at the repository root, and on
the name of every path it lists, the vendored trees .aiqt/, .baseline/, plugin/,
.claude/rules/aiqt/, and .claude/rules/security/ included. A pack update that imports a
third-party address therefore fails here and needs a maintainer decision; the vendored files are
never edited to pass.

Input. The content of each entry is read from the stored blob that the index names, never from
the working copy: git ls-files --stage gives the mode and the object name of each entry, and 1
call of git cat-file --batch, with replace objects off, gives the raw bytes of those blobs. So no
attribute, filter, or encoding, such as a working-tree-encoding of UTF-16LE, and no state of the
working copy, such as a file that is changed, removed, or replaced by a folder, changes what is
scanned: each file is scanned as the bytes that git stores and publishes. A tracked symbolic
link, mode 120000, is scanned by its own target text, the blob that git stores for it, never by
the file that it points to. The object of a submodule, mode 160000, is a commit of another
repository and is not read.

Candidates, read from the raw bytes of each blob, and of each path name, by candidates(). The
scan visits every at sign, so no candidate can hide another. Around each at sign it takes the
local part, the longest run of ASCII letters, digits, and the 5 characters . _ % + - that ends
right before it, and the domain run, the longest run of ASCII letters, digits, dots, and
hyphens that starts right after it; any other byte ends a run. Neither run holds an at sign, so
the domain run of 1 at sign can be the local part of the next, and both are read. Each dot of
the domain run that has at least 1 byte of the run before it and 2 or more ASCII letters right
after it ends a domain after those letters, and each such domain gives a candidate: the local
part, the at sign, and that domain. So a reserved name at the end of a longer domain run cannot
hide the candidate that stops before it. An at sign whose local part is empty, because the byte
right before it is not 1 of those named for the local part or it starts the data, gives no
candidate, and neither does 1 whose domain run ends no domain. Reading bytes keeps every tracked
blob in scope, images included, with no decode failure.

Work. Each byte is read a bounded number of times. The searches for an at sign, for a dot, and
for the line feeds that give the line number and the line of a hit each read only from where
the previous search of their kind stopped; each byte lies in at most 1 local part and 1 domain
run, and the letters after a dot are read once more to end a domain. Each candidate is tested
with slices no longer than its last label or an exempt name, and each hit is digested once,
over its longest candidate that is not exempt, which lies inside its local part and domain run.
So the work grows linearly with the size of a file, and text that holds no at sign costs 1
search for it.

The alphabetic last label keeps out text such as an action pinned to a plain version tag, whose
last label starts with a digit, or to a 40-character commit, whose domain part holds no dot.

Exemptions. 2 exemptions, each tested on a candidate folded to lower case, so each holds in any
letter case:

1. The candidate is exactly the maintainer's own email address, MAINTAINER. This covers the
   security contact in site/.well-known/security.txt, the plugin metadata, the security-txt
   checker and its tests, and the mixed-case form in the vendored specification.
2. The domain of the candidate is reserved for documentation: its last label is invalid, test,
   or example (RESERVED_LAST_LABELS), or it is, or ends with a dot and then, example.com,
   example.org, or example.net (RESERVED_DOMAINS).

An at sign passes only when every candidate that the scan reads at it is exempt, under either
exemption, or when it lies in a file on a line that the reviewed exact-line allowlist holds for
that file. So, off such a line, an address passes only when each shorter domain that it holds,
ending after 2 or more letters that follow a dot, gives an exempt candidate as well. An at sign
with 1 or more candidates that are not exempt is a hit, reported 1 time. A hit passes when its
line is in ALLOWLIST, the reviewed set of exact line texts, by file, for email-shaped text that
is no address. An allowlist entry that is not the exact text of a line of its file that holds a
hit is a failure, so the allowlist cannot silently go stale.

Path names. The whole name of every path that git lists, the names of its folders included, is
scanned as its raw bytes in the same way, with no allowlist, for a tracked symbolic link and a
submodule as for a file. Each name is read unquoted from git ls-files -z, so a name that holds a
space, a tab, a line feed, a double quote, a backslash, or a byte outside ASCII, valid UTF-8 or
not, is read and scanned as it is. A path name that holds a hit is never written: each hit in it
is a failure that names the path as path sha256 and the first 16 hexadecimal digits of the
sha256 of the path name, with the digest of the hit, and every other failure for that path (a
hit in its content, an unreadable blob, or a stale allowlist entry) names the path by that same
digest.

Report. What each failure names: a hit in the content of a file, or in the stored target text of
a tracked symbolic link, names 3 items, the file or link, the line number, which is 1 more than
the number of line feeds before the hit, and the first 16 hexadecimal digits of the sha256 of
the hit, the longest candidate of its at sign that is not exempt, and it is the only failure
that names a line; a hit in a path name names the path and
the digest of the hit, and no line; a stale allowlist entry names its file, its position, and
the same digest of its text, and no line; and the fail-closed failures below name no line and no
digest of a hit: a blob that cannot be read names its path and a fixed category, and a git call
that fails, that cannot be started, that lists no path, or whose reply scan() cannot read names
no path either, only a fixed category. No failure holds the text of a hit or of its line,
and each names a path whose name holds a hit only by the digest of that name, so this suite
copies no address that it catches, in a file or in a path name, into the CI log. Any other path
is written as printable_path() gives it: each character that is not printable, such as a line
feed, a carriage return, or the escape byte that starts a terminal escape sequence, and each
backslash, is written as a backslash escape, so each failure is 1 line of printable text and no
control character of a path name reaches the CI log. On a red run, the tree case prints every
failure in full, 1 to a line after a count, and never through a list comparison, which unittest
shortens when it is long, so no failure is dropped from the CI log.

Output of a red run. Run as a script, as CI and tools/run_all_checks.sh run it, the suite runs
through unittest.main() and its stock runner, which prints a traceback and the message of each
failure. So the suite redacts where it composes failure text from what it reads, and every
failure line that it composes passes through 1 function, emit(). emit() takes a member of
Category, a fixed enumeration of line templates, and fields of the digest type Digest, which only
its constructors make, each from a digest, a number, the category of an error, a name that this
source fixes, or a path as path_label() names it, each field of the kind that FIELD_KINDS names
for its place; it refuses a plain string, and only it makes a Line. A Digest and a Line cannot
be changed once they are made, and emit() and the report helpers refuse a field whose text is
not what its constructor gives for what the field was made from. scan(), drift(),
docstring_drift(), write_sections(), failing_cases(), tree_report(), and mirror_report() each
compose through it, and with show set it prints the line. Every other failure message is fixed
words: a case asserts through assertTrue() with fixed words, fails with a report of
tree_report() or mirror_report(), or compares digests, and names each subtest through
named_subtest(), which names a text as label() gives it, so no case hands unittest repository
text as a compared value, a message, or a subtest parameter. RedRunOutput checks that emit()
refuses a plain string, a field of another kind, and a field of each kind whose text was set by
hand after it was made, that composed() reads each line that emit() composes from the
constructors of Digest and no field that they cannot give, and that the report helpers refuse a
line that emit() did not compose; parses this source with writers() and
stray_messages(), the source case, to check that each failure message is fixed words or comes
from emit() or a report helper; and runs planted cases as CI runs the suite, to check that no
output holds the planted text, that standard output is empty, and that standard error is exactly
the transcript that planted_transcript() gives. That transcript allows these lines of the stock
runner, each matched whole and in its place, after the stream is split at each line feed with no
character removed: the progress line, 1 F for each planted case; for each record, a line of 70
equal signs, the header FAIL: with the name and the class of the case and, for the subtest case,
its parameter as a digest, a line of 70 hyphens, the line Traceback (most recent call last):, 1
frame line that names the absolute path of the suite, the line of the failing statement of the
case, and the case, the source line of that statement, a caret line of tildes and carets, which
may be absent, and the empty line after the message; then a line of 70 hyphens, the line that
counts the cases, of which only the time is matched by a pattern, as digits, an empty line, and
the summary. Every other line is a line of a message that a planted case composes, compared
with the line that the case gives, character for character. The source case names each use,
resolved through the imports of this file and through builtins within the scope of the use, of
a name of WRITERS outside the exemptions that writers() lists, each import of a module that
WRITERS does not name by its full name, a star or a relative import, a call of the bare name
getattr on a module, sys.modules, __builtins__, an unresolved read of a call of the bare name
globals, a capture target of subprocess rebound by an assignment, a deletion, a call of the bare
name setattr or delattr, or a call of an attribute __setattr__ or __delattr__, the __dict__,
__setattr__, or __delattr__ of a module, as an attribute or as a name imported from it, and a
buffered TestResult, so a write added to this file in any of the forms that ADDED_PLACES lists
fails the source case, which parses this file and runs none of what it reads. A write in a form
outside that list, such as a module reached as an attribute of another module, a writer carried
as a value in a variable, a container, or a
parameter, getattr(), globals(), setattr(), or delattr() reached by another name, such as
builtins.getattr or an alias, a writer named in the body of a class or of the module before a
later binding of its name, a name that a later Python adds to a listed module, or a field forged
with object.__new__() whose slots hold text that its constructor gives, is not found here, and
it is caught only where the planted child run reads it on a real stream of a path that its
cases exercise, while output that the suite does not compose stays unfiltered, as the generated
section says.

It fails closed: a git ls-files that fails, that cannot be started, or that lists no path, a git
cat-file that fails or that cannot be started, a reply of either that scan() cannot read, and a
listed entry whose stored blob cannot be read, are failures, never a skip. Each such failure is
a fixed category with only an exit code, a symbol from a fixed table, a fixed word, or the name
of a type, never text from the environment: a git ls-files or a git cat-file that fails gives
its exit code; an OSError that either reader raises, such as 1 from a git that cannot be
started, gives the errno name of the error, such as ENOENT, or, when the error carries no errno
that the errno module names, the name of its own type, as on main, such as ReaderError for a
subclass of ConnectionError of that name that another module defines, or, only when that name is
no ASCII identifier, the name of the first type of its method resolution order that OS_ERRORS
holds, as the generated section states; a blob that cannot be read gives
missing, when git holds no such object, not a
blob, when the object is of another type, or unexpected reply, when git cat-file does not answer
for that object as requested; a listing that tracked_files() cannot read, and any other error that
tracked_files() or stored_blobs() raises, such as 1 while it parses a reply, gives unexpected
reply in 1 line that names the step, git ls-files or git cat-file, and holds no text of the
error; an empty listing gives no detail. Each reader names in its docstring the malformations
that it gives unexpected reply for. So scan() reports any reply of git that it cannot read as a
fixed line, never as a traceback, and no failure line holds a diagnostic of git, a message of an
exception, an error text of the system, or the path of the repository root or of the git
program, whatever address such text holds. An unreadable blob is named by its path, or by the
digest of its path name when that name holds a hit.

Each caught example in the self-checks below is assembled at run time from parts, so this file's
own source holds no text that candidates() takes as a candidate and the suite needs no entry for
itself. The expected digests of the self-checks come from 3 sources, none of them digest(): a
known-answer literal, the first 16 hexadecimal digits of the sha256 of the bytes abc, which the
digest case compares with both sha256_prefix() and digest(); sha256_prefix(), the
expected-digest helper, which takes the first 16 hexadecimal digits of hashlib.sha256 and gives
every other expected digest but 1; and that 1, which the digest case computes in its own body
with hashlib.sha256. So a change to digest() or to its length, such as 1 that copies the hit in
hexadecimal, fails a case.

<!-- generated from the case labels of tools/test-no-worker-identifiers.py: start -->

Spellings that the scan catches, a closed set: outside the exemptions and the allowlisted lines,
the scan catches an address when, and only when, its text holds all 4 of these parts, in any
letter case, each pinned by its own subtest of test_each_caught_spelling_is_caught, named with
the words below:

- a local part of 1 or more ASCII letters, digits, dots, underscores, percent signs, plus signs,
  or hyphens;
- right after it, the ASCII at sign itself, the 1 byte 0x40;
- right after that, a domain run of ASCII letters, digits, dots, or hyphens;
- in that run, a dot with at least 1 byte of the run before it and 2 or more ASCII letters right
  after it.

Every other spelling of an address passes, whatever its encoding or inserted character. Examples
only, not a complete list, of other spellings that pass where they leave those 4 parts
incomplete, each pinned by its own subtest of
test_each_example_of_a_spelling_that_passes_gives_no_candidate, named with the words below:

- an address split across lines;
- an address assembled by code;
- an address written with the word at;
- an at sign outside ASCII, the fullwidth or the small commercial at sign;
- an at sign written as an HTML character reference, decimal, hexadecimal, or named;
- a percent-encoded at sign;
- an at sign written as a backslash escape;
- an at sign written as quoted-printable;
- a space, a tab, a carriage return, a less-than sign, or a zero-width space right after the at
  sign;
- a local part that ends in a letter outside ASCII, a tilde, an exclamation mark, or an
  apostrophe;
- a quoted local part;
- a domain written with letters outside ASCII;
- a domain written as a literal in square brackets;
- an underscore in the domain;
- a zero-width space inside the domain;
- a soft hyphen inside the domain;
- a zero-width joiner, a zero-width non-joiner, a word joiner, or a byte order mark inside the
  domain;
- a dot of the domain written as an HTML character reference, decimal, hexadecimal, or named;
- a percent-encoded dot of the domain;
- a dot of the domain written as a backslash escape;
- a dot of the domain written as quoted-printable;
- a dot of the domain written as the word dot, bare or in square brackets;
- a fullwidth or an ideographic full stop in place of a dot of the domain;
- a space before a dot of the domain.

Residual: the scan is limited to the email class, and within it to the closed set of spellings
above. These 3 forms that name no address pass it, because a committed pattern that names a real
label would itself publish the label; they rest on the rule, on the standing line that every QA
and drafting brief carries, and on any scan the maintainer keeps outside the repository. Each is
pinned by its own subtest of test_each_residual_text_form_gives_no_candidate, named for the
form:

- a seat label;
- a bare account handle;
- a numeric account identifier.

These 7 places are not read, each pinned by the case or cases named in brackets after it:

- an untracked file (test_an_untracked_file_is_not_read);
- the file that a tracked symbolic link points to, since a tracked symbolic link is scanned only
  by its own target text (test_the_file_that_a_tracked_symbolic_link_points_to_is_not_read);
- the content of a submodule (test_the_content_of_a_submodule_is_not_read);
- the object that a submodule entry names (test_a_submodule_is_not_read);
- an edit of a tracked file that is not staged
  (test_an_edit_of_a_tracked_file_that_is_not_staged_is_not_read);
- each stage of an unmerged entry but the highest that the index holds
  (test_each_stage_of_an_unmerged_entry_but_the_highest_is_not_read);
- the file that a stored pointer names, for a file kept outside Git, for example by Git LFS,
  whose blob is that pointer, since the scan reads only that pointer
  (test_a_file_kept_outside_git_is_scanned_only_as_its_stored_pointer).

Since the scan reads what the index holds, 2 of these places matter to a local run only: an edit
that is not staged, which lies in the working copy, and a stage below the highest, which lies in
the index. CI checks out a clean commit and is not affected. An address inside compressed or
encoded binary content passes, since the scan neither decompresses nor decodes, unless that
content holds the address as it is; the case
test_compressed_or_encoded_content_gives_no_candidate pins this with 1 subtest for each of these
9 compressions and encodings: zlib, gzip, bz2, lzma, base64, hex, utf-16, utf-16-be, and utf-32.
The scan still catches content that holds the address as it is, such as the 8 lines of that case
before they are compressed or encoded.

A surface that is not a file in this tree, such as a pull request title, description, or
comment, lies outside the input of the scan, so no case pins it, and tools/check-pr-text.py
carries no identifier pattern today. The digest of a hit or of a path name lets a reader who
already holds a guess of the address confirm the guess; it does not reveal the address. The
suite holds a path name back only from its own output, and the scan cannot keep a name out of
the output of Git or any other tool.

Run as a script, as CI and tools/run_all_checks.sh run it, the suite writes each failure message
as fixed words or composes it through 1 function, emit(), from a member of a fixed enumeration
of categories and from fields of 1 digest type. A field of that type is 1 of 5 kinds: a sha256
digest, or the word none where a mirror holds no section; a number, such as a count, a line
number, an exit code of Git, or the position of an allowlist entry; the category of an error;
the path of a mirror or the name of a case; or a repository-relative path that the scan passed.
A repository-relative path is escaped when its field is made, so every character that is not
printable is written as an escape. The suite names each subtest by parameters that are each a
number, None, or a text. A text is written as it is when it is printable ASCII and gives no
candidate, and otherwise as its digest. Output that the suite does not compose is not filtered.
Such output includes a traceback, which holds the absolute path of the suite in the checkout,
the lines of source that it names, and the message of its exception, which can hold the path of
a temporary folder. It also includes the values that unittest prints for a comparison and a
message of the interpreter, the framework, or a tool. It can hold any text that the run reads or
that its environment gives it, so a checkout path or a temporary folder path that holds an
address reaches the CI log.

The category of an error is its errno name, such as ENOENT, or, when the error carries no errno
that the errno module names, the name of the type of which the error is an instance, as on main,
such as ReaderError for a subclass of ConnectionError of that name that another module defines.
A type name can be set to any text, so only when that name is not an ASCII identifier, such as 1
set by assignment, which can hold an address, or 1 with a letter outside ASCII, is the category
instead the name of the first type of its method resolution order that is OSError or 1 of the 15
subclasses of OSError that builtins defines. So, for an OSError that a reader of Git raises, git
ls-files or git cat-file, the type of the error that the rule names is the type of which the
error is an instance, and no failure line holds a type name that is not an ASCII identifier.

A label that leaked into the history of an older pull request and was removed later is held for
the maintainer and is out of scope for the rule's enforcement.

Accepted false failures, each pinned by the case or cases named in brackets after it:

- a legitimate new third-party address is caught and needs a maintainer decision
  (test_a_third_party_address_is_caught);
- email-shaped text that does not represent an address is caught and is reworded to a reserved
  documentation domain, or is added to ALLOWLIST after review
  (test_an_allowlisted_line_passes_and_a_stale_entry_fails);
- a fixture address at a reserved domain whose domain run also ends a shorter domain that is not
  reserved, such as 1 at mail.corp.example.com or 1 that appends the label example to an
  ordinary domain, is caught, since that shorter candidate is not exempt, and is reworded to a
  reserved domain with no such shorter domain
  (test_a_reserved_domain_address_passes_only_when_every_candidate_is_exempt and
  test_an_exempt_candidate_hides_no_other);
- an action pinned to a version tag in which a dot is followed directly by 2 or more letters,
  such as v1.2.3-alpha.beta.1 or v2.0.0-rc.ab, is caught, since a domain then ends after those
  letters, while a tag passes where every domain that it ends is exempt, as in
  v1.2.3-pre.test.1, whose letters form a reserved last label, or v1.0.0-rc.example.com, and a
  tag whose every dot is followed by a digit, such as v1.2.3-rc.1, passes too
  (test_a_version_tag_is_caught_only_where_a_dot_is_followed_by_2_letters and
  test_a_version_tag_passes_where_every_domain_it_ends_is_exempt).

The suite tools/test-no-worker-identifiers.py renders this section from its case tables. Its
module docstring and docs/no-worker-identifiers.md each hold the section byte for byte, from its
start marker to its end marker, and test_each_mirror_holds_the_generated_section fails, naming
only each file with digests or the category of its error, when either differs or cannot be read.

Run with --check, the suite reports each such file in the same way, and it names each case of
GeneratedSection whose run does not end in a clean success: a case that ends with an assertion
failure or an error, a case that is skipped, in whole or in a subtest, and a case that is marked
as an expected failure, whatever its outcome. It reads each outcome that the run records, not
only whether the run was successful, and exits 1 when it names a case. After a change of a case
table or of the text of this section, run --write to regenerate both mirrors, and then set
SECTION_SHA256 to the sha256 that
test_the_rule_is_main_but_for_1_sentence_that_makes_the_page_section_part_of_it names for the
new section.

Run with --write, the suite first reads both mirrors and checks that each is not a symbolic
link, that it can be read, and that it holds 1 start marker before 1 end marker. It then checks
access through os.access(): write access to each mirror, and write and search access to the
folder of each. That check is an access check only: it makes no file and renames none, so a
write can still go wrong on a mirror that it reports as writable. Only when both mirrors meet
these checks does it write the section into each mirror that does not hold it already, 1 after
the other, the suite source first. Each write puts the new text in a new file in the folder of
its mirror and then renames that file over the mirror, so an OSError in a write leaves that
mirror as it was. Such an error does not stop the writes after it, and it does not undo a write
before it: a later mirror whose section differs is still written, and an earlier mirror may
already hold the new section, so the 2 can be left apart. The suite names the mirror whose write
went wrong by its path, the words write failed, the file is unchanged, and the category of its
error. Any other exception in a write, such as a KeyboardInterrupt, stops --write where it is
raised, with a traceback.

<!-- generated from the case labels of tools/test-no-worker-identifiers.py: end -->
"""
import ast
import base64
import builtins
import bz2
import contextlib
import enum
import errno
import gzip
import hashlib
import io
import lzma
import os
import re
import secrets
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
import zlib
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent

LETTER_BYTES = frozenset(b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz")
DOMAIN_BYTES = LETTER_BYTES | frozenset(b"0123456789.-")
LOCAL_BYTES = DOMAIN_BYTES | frozenset(b"_%+")
# The maintainer's own address, the only real address that this repository may hold.
MAINTAINER = "jeff" + "@" + "posluns.ca"
RESERVED_LAST_LABELS = ("invalid", "test", "example")
RESERVED_DOMAINS = ("example.com", "example.org", "example.net")
# The mode of a submodule in the output of git ls-files --stage, whose object is a commit of
# another repository and is not read. A symbolic link, mode 120000, is read: its stored blob is
# its own target text.
UNREAD_MODES = ("160000",)
# The bytes that each field of an entry of git ls-files --stage may hold: a mode of 6 octal
# digits, an object name of 40 or 64 lowercase hexadecimal digits, and a stage of 1 digit.
OCTAL_BYTES = frozenset(b"01234567")
HEX_BYTES = frozenset(b"0123456789abcdef")
STAGES = (b"0", b"1", b"2", b"3")
# The types of object that git cat-file --batch names in a header of 3 fields.
OBJECT_TYPES = (b"blob", b"tree", b"commit", b"tag")
GIT = "git"
DIGEST_DIGITS = 16

# Reviewed lines whose email-shaped text is no worker or third-party address, each the exact text
# of the line: a URL-userinfo fixture at the project's own domain, which the release-link tests
# use as a redirect form on this site's origin that the checker must refuse. Its host must stay
# this site's origin to keep that meaning, so it cannot move to a reserved documentation domain.
ALLOWLIST = {
    "tools/test-release-links.py": (
        "        (\"/r https://" + "user" + "@" + "cleanlanguage.ai/downloads/a.md 301\", \"form\"),",
    ),
}

MAINTAINER_BYTES = MAINTAINER.encode("ascii")
RESERVED_LAST_LABEL_BYTES = tuple(label.encode("ascii") for label in RESERVED_LAST_LABELS)
RESERVED_DOMAIN_BYTES = tuple(name.encode("ascii") for name in RESERVED_DOMAINS)


def digest(data):
    """The first DIGEST_DIGITS hexadecimal digits of the sha256 of the bytes data."""
    return hashlib.sha256(data).hexdigest()[:DIGEST_DIGITS]


def domain_ends(data, begin, stop):
    """(dot, end) for each domain that the domain run data[begin:stop] ends, in ascending order.

    A domain ends after the letters that follow a dot when the dot has at least 1 byte of the run
    before it and 2 or more ASCII letters right after it.
    """
    ends = []
    dot = data.find(b".", begin + 1, stop)
    while dot >= 0:
        end = dot + 1
        while end < stop and data[end] in LETTER_BYTES:
            end += 1
        if end - dot > 2:
            ends.append((dot, end))
        dot = data.find(b".", end, stop)
    return ends


def candidates(data):
    """(start, at, ends) for each at sign of the bytes data that gives a candidate, in order.

    start is where its local part starts, at is the position of the at sign, and ends lists the
    (dot, end) of each domain, so each data[start:end] is a candidate.
    """
    found = []
    at = data.find(b"@")
    while at >= 0:
        start = at
        while start > 0 and data[start - 1] in LOCAL_BYTES:
            start -= 1
        stop = at + 1
        while stop < len(data) and data[stop] in DOMAIN_BYTES:
            stop += 1
        if start < at:
            ends = domain_ends(data, at + 1, stop)
            if ends:
                found.append((start, at, ends))
        at = data.find(b"@", stop)
    return found


def exempt(data, start, at, dot, end):
    """Whether the candidate data[start:end], its at sign at at and its last dot at dot, is exempt."""
    if end - start == len(MAINTAINER_BYTES) and data[start:end].lower() == MAINTAINER_BYTES:
        return True
    if data[dot + 1:end].lower() in RESERVED_LAST_LABEL_BYTES:
        return True
    size = end - at - 1
    for name in RESERVED_DOMAIN_BYTES:
        if size == len(name) and data[at + 1:end].lower() == name:
            return True
        if size > len(name) and data[end - len(name) - 1:end].lower() == b"." + name:
            return True
    return False


def hits_in(data):
    """(line number, line start, line end, digest) for each hit in the bytes data.

    The line runs from line start up to line end, its line feed or the end of data excluded, and
    the digest is that of the longest candidate of the at sign that is not exempt. Line numbers
    and lines are found from the previous hit on, so the work stays linear.
    """
    found = []
    number = 1
    counted = 0
    line_start = 0
    line_end = -1
    for start, at, ends in candidates(data):
        open_ends = [end for dot, end in ends if not exempt(data, start, at, dot, end)]
        if not open_ends:
            continue
        number += data.count(b"\n", counted, start)
        counted = start
        if start > line_end:
            line_start = data.rfind(b"\n", max(line_end, 0), start) + 1
            line_end = data.find(b"\n", start)
            if line_end < 0:
                line_end = len(data)
        found.append((number, line_start, line_end, digest(data[start:open_ends[-1]])))
    return found


# An ASCII identifier, the text of an error field.
IDENTIFIER = "[A-Za-z_][A-Za-z0-9_]*"
# OSError and the subclasses of it that builtins defines, the types 1 of whose names
# error_category() gives for an error whose own type has a name that is no ASCII identifier. An
# alias, such as IOError, is the same type.
OS_ERRORS = (OSError, BlockingIOError, ChildProcessError, ConnectionError, BrokenPipeError,
             ConnectionAbortedError, ConnectionRefusedError, ConnectionResetError, FileExistsError,
             FileNotFoundError, InterruptedError, IsADirectoryError, NotADirectoryError, PermissionError,
             ProcessLookupError, TimeoutError)


def error_category(error):
    """The fixed category of the OSError error: its errno name, or the name of its type, as on main.

    The errno name, such as ENOENT, comes from the fixed table of the errno module; an error whose
    errno that table does not name gives the name of its own type, as main does, such as
    ReaderError for a subclass of ConnectionError of that name that another module defines. A
    type name can be set to any text, so a name that is not an ASCII identifier, such as 1 set by
    assignment, which can hold an at sign, or 1 with a letter outside ASCII, gives the name of
    the first type of the method resolution order of the error that OS_ERRORS holds instead. No
    message, path, or error text of the system that the error carries is used, and the category
    is an ASCII identifier, which FIELD_PATTERNS["error"] reads, so it holds no at sign and no hit.
    """
    name = errno.errorcode.get(error.errno) if isinstance(error.errno, int) else None
    if name:
        return name
    own = type(error).__name__
    if type(own) is str and re.fullmatch(IDENTIFIER, own):
        return own
    return next(kind.__name__ for kind in type(error).__mro__ if kind in OS_ERRORS)


def tracked_files(root, git=GIT):
    """(repository-relative path, mode, object name) for each entry of git ls-files --stage.

    The object name is that of the stored blob that the index names for the path. Each path
    appears 1 time, in sorted order. A reply that is not a listing as requested gives the fixed
    word unexpected reply in place of the list: a listing that no NUL ends; an entry with an
    empty path, an empty entry, an entry with no tab, and an entry that a stray NUL splits
    included; an entry whose part before its first tab is not 3 fields that 1 space each
    separates, such as 1 with too few or too many fields, an empty field, or a tab in place of a
    space; a mode that is not 6 octal digits, by its length or by a byte, a byte outside ASCII
    included; an object name that is not 40 or 64 lowercase hexadecimal digits, by its length or
    by a byte, a byte outside ASCII included; a stage other than 0, 1, 2, or 3; or a path name
    that os.fsdecode() cannot decode. A git ls-files that fails raises
    subprocess.CalledProcessError, and a git that cannot be started raises OSError.
    """
    listed = subprocess.run([git, "-C", str(root), "ls-files", "--stage", "-z"],
                            capture_output=True, check=True, stdin=subprocess.DEVNULL).stdout
    if not listed:
        return []
    if not listed.endswith(b"\0"):
        return "unexpected reply"
    entries = {}
    for entry in listed[:-1].split(b"\0"):
        info, _, path = entry.partition(b"\t")
        fields = info.split(b" ")
        if not path or len(fields) != 3:
            return "unexpected reply"
        mode, name, stage = fields
        if (len(mode) != 6 or not set(mode) <= OCTAL_BYTES or len(name) not in (40, 64)
                or not set(name) <= HEX_BYTES or stage not in STAGES):
            return "unexpected reply"
        try:
            rel = os.fsdecode(path)
        except ValueError:
            return "unexpected reply"
        entries[rel] = (mode.decode("ascii"), name.decode("ascii"))
    return [(rel, mode, name) for rel, (mode, name) in sorted(entries.items())]


def stored_blobs(root, names, git=GIT):
    """{object name: the raw bytes of its stored blob, or a fixed category} for each of names.

    1 call of git cat-file --batch reads every object from the object store at root, with
    replace objects off, so no attribute, filter, encoding, or state of the working copy changes
    the bytes. An object that cannot be read as a blob gives 1 fixed word in place of its bytes:
    missing, when git reports no such object; not a blob, when the object is a tree, a commit, or
    a tag; or unexpected reply, when the reply does not answer for that object as requested. A
    header of 2 fields other than missing gives unexpected reply for that object only, and the
    read goes on to the next object. Any other reply that does not answer stops the read, so that
    object and every later object give unexpected reply: a reply that is empty or that ends
    before the object is answered; a header that names another object, or that has too many or
    too few fields, an empty field or a stray separator among them; a type that is empty, that
    holds a byte outside ASCII, or that is no type of object that git names; a size that is no
    number, digits outside ASCII among them, or that has more digits than Python will convert to
    an integer, 4300 by default; or a body that is cut short or that no line feed ends. A git
    cat-file that fails raises subprocess.CalledProcessError, and a git that cannot be started
    raises OSError.
    """
    request = b"".join(name.encode("ascii") + b"\n" for name in names)
    reply = subprocess.run([git, "--no-replace-objects", "-C", str(root), "cat-file", "--batch"],
                           input=request, capture_output=True, check=True).stdout
    blobs = {}
    position = 0
    for name in names:
        header_end = reply.find(b"\n", position)
        header = reply[position:header_end].split(b" ") if header_end >= 0 else []
        if header[:1] != [name.encode("ascii")] or len(header) not in (2, 3):
            break
        if len(header) == 2:
            blobs[name] = "missing" if header[1] == b"missing" else "unexpected reply"
            position = header_end + 1
            continue
        try:
            size = int(header[2]) if header[2].isdigit() else -1
        except ValueError:
            size = -1
        body_end = header_end + 1 + size
        if header[1] not in OBJECT_TYPES or size < 0 or reply[body_end:body_end + 1] != b"\n":
            break
        blobs[name] = reply[header_end + 1:body_end] if header[1] == b"blob" else "not a blob"
        position = body_end + 1
    for name in names:
        blobs.setdefault(name, "unexpected reply")
    return blobs


def printable_path(rel):
    """The path rel as 1 line of printable text, each character that is not printable escaped.

    A character that str.isprintable() rejects, such as a line feed, a carriage return, the
    escape byte that starts a terminal escape sequence, or the 8-bit control sequence introducer,
    and each backslash, is written as a backslash escape: \\xHH for a character below 0x80 and for
    a byte of the name that is not valid UTF-8, which os.fsdecode() gives as a surrogate, and
    \\uHHHH or \\UHHHHHHHH with its code point for any other. So DEL, 0x7f, is written as \\x7f.
    Every other character, a printable character outside ASCII included, stays as it is. Every
    backslash of the result starts an escape, so no 2 path names give the same text.
    """
    parts = []
    for char in rel:
        value = ord(char)
        if char.isprintable() and char != "\\":
            parts.append(char)
        elif value < 0x80:
            parts.append("\\x{:02x}".format(value))
        elif 0xDC80 <= value <= 0xDCFF:
            parts.append("\\x{:02x}".format(value - 0xDC00))
        elif value <= 0xFFFF:
            parts.append("\\u{:04x}".format(value))
        else:
            parts.append("\\U{:08x}".format(value))
    return "".join(parts)


def path_label(rel, name_hits=None):
    """The name of rel in a failure: path sha256 and the digest of its name, or printable_path(rel).

    The digest stands for the path whenever its name holds a hit, so that no failure copies it;
    any other path is written by printable_path(), so that no failure holds a control character.
    name_hits is what hits_in() gives for the name, when the caller has it already.
    """
    name = os.fsencode(rel)
    if hits_in(name) if name_hits is None else name_hits:
        return "path sha256 " + digest(name)
    return printable_path(rel)


@enum.unique
class Category(enum.Enum):
    """The fixed categories of a line that emit() composes, each the template of its line.

    Each {} of a template takes 1 field of the digest type, Digest, in order; every other
    character of a line is fixed here.
    """

    PATH_NAME_HIT = "{}: email-shaped text in the path name, sha256 {}"
    CONTENT_HIT = "{}:{}: email-shaped text, sha256 {}"
    BLOB_MISSING = "{}: unreadable: missing"
    BLOB_NOT_A_BLOB = "{}: unreadable: not a blob"
    BLOB_UNEXPECTED = "{}: unreadable: unexpected reply"
    STALE_ENTRY = "{}: stale allowlist entry {}, no line that holds a hit, sha256 {}"
    LS_FILES_EXIT = "git ls-files failed: exit {}"
    LS_FILES_NOT_STARTED = "git ls-files failed: git could not be started: {}"
    LS_FILES_UNEXPECTED = "git ls-files gave an unexpected reply"
    LS_FILES_EMPTY = "git ls-files listed no file"
    CAT_FILE_EXIT = "git cat-file failed: exit {}"
    CAT_FILE_NOT_STARTED = "git cat-file failed: git could not be started: {}"
    CAT_FILE_UNEXPECTED = "git cat-file gave an unexpected reply"
    TREE_COUNT = "{} failure(s) in {} files read:"
    MIRROR_COUNT = "{} mirror(s) differ from the generated section:"
    MIRROR_UNREADABLE = "{}: unreadable: {}"
    MIRROR_STALE = "{}: section sha256 {}, not the generated sha256 {}"
    DOCSTRING_STALE = "the loaded module docstring: section sha256 {}, not the generated sha256 {}"
    WRITE_UNREADABLE = "{}: unreadable: {}, no mirror written"
    WRITE_SYMLINK = "{}: a symbolic link, no mirror written"
    WRITE_NO_MARKERS = "{}: no single pair of markers, no mirror written"
    WRITE_NOT_WRITABLE = "{}: not writable, no mirror written"
    WRITE_FOLDER_NOT_WRITABLE = "{}: its folder is not writable, no mirror written"
    WRITE_FAILED = "{}: write failed, the file is unchanged: {}"
    CASE_FAILS = "{}: does not hold"
    RULE_KEPT_DIFFER = "the first RULE_KEPT_LINES lines of the rule are not main's: sha256 {}"
    RULE_REST_DIFFER = "what follows main's kept lines is not the pointer alone: sha256 {}"
    SECTION_PIN_DIFFER = "the section is not the one that SECTION_SHA256 pins: sha256 {}"
    TRANSCRIPT_LINE_DIFFERS = "line {} of the standard error of the planted run is not the line of its transcript"


# The category of a blob that cannot be read, by the fixed word that stored_blobs() gives for it.
UNREADABLE = {"missing": Category.BLOB_MISSING, "not a blob": Category.BLOB_NOT_A_BLOB,
              "unexpected reply": Category.BLOB_UNEXPECTED}
# The kind of the field that each place of each template of Category takes, in order. Each kind
# is that of the constructors of Digest that make it: digest, of(), hex(), and sha256(); number,
# number(); path, path(); error, error(); fixed, fixed().
FIELD_KINDS = {
    Category.PATH_NAME_HIT: ("path", "digest"),
    Category.CONTENT_HIT: ("path", "number", "digest"),
    Category.BLOB_MISSING: ("path",),
    Category.BLOB_NOT_A_BLOB: ("path",),
    Category.BLOB_UNEXPECTED: ("path",),
    Category.STALE_ENTRY: ("path", "number", "digest"),
    Category.LS_FILES_EXIT: ("number",),
    Category.LS_FILES_NOT_STARTED: ("error",),
    Category.LS_FILES_UNEXPECTED: (),
    Category.LS_FILES_EMPTY: (),
    Category.CAT_FILE_EXIT: ("number",),
    Category.CAT_FILE_NOT_STARTED: ("error",),
    Category.CAT_FILE_UNEXPECTED: (),
    Category.TREE_COUNT: ("number", "number"),
    Category.MIRROR_COUNT: ("number",),
    Category.MIRROR_UNREADABLE: ("fixed", "error"),
    Category.MIRROR_STALE: ("fixed", "digest", "digest"),
    Category.DOCSTRING_STALE: ("digest", "digest"),
    Category.WRITE_UNREADABLE: ("fixed", "error"),
    Category.WRITE_SYMLINK: ("fixed",),
    Category.WRITE_NO_MARKERS: ("fixed",),
    Category.WRITE_NOT_WRITABLE: ("fixed",),
    Category.WRITE_FOLDER_NOT_WRITABLE: ("fixed",),
    Category.WRITE_FAILED: ("fixed", "error"),
    Category.CASE_FAILS: ("fixed",),
    Category.RULE_KEPT_DIFFER: ("digest",),
    Category.RULE_REST_DIFFER: ("digest",),
    Category.SECTION_PIN_DIFFER: ("digest",),
    Category.TRANSCRIPT_LINE_DIFFERS: ("number",),
}
# The categories of the lines that scan() composes.
SCAN_CATEGORIES = (Category.PATH_NAME_HIT, Category.CONTENT_HIT, Category.BLOB_MISSING, Category.BLOB_NOT_A_BLOB,
                   Category.BLOB_UNEXPECTED, Category.STALE_ENTRY, Category.LS_FILES_EXIT,
                   Category.LS_FILES_NOT_STARTED, Category.LS_FILES_UNEXPECTED, Category.LS_FILES_EMPTY,
                   Category.CAT_FILE_EXIT, Category.CAT_FILE_NOT_STARTED, Category.CAT_FILE_UNEXPECTED)
# Held by Digest alone, so that only its constructors make a Digest, and by emit() alone, so that
# only emit() makes a Line.
_DIGEST_KEY = object()
_LINE_KEY = object()


class Digest:
    """The digest type: 1 field of a line that emit() composes, made only by its constructors.

    Each constructor reduces what the suite reads to text that copies no text of a file, of a
    hit, of a section, or of an error, and gives the field its kind, as FIELD_KINDS names it:
    of() gives the first DIGEST_DIGITS hexadecimal digits of the sha256 of bytes, or the word
    none for no bytes, and sha256() all 64 of them; hex() takes a digest that hits_in() has made,
    only when it is DIGEST_DIGITS lowercase hexadecimal digits, which can hold no address; each
    of these 3 is of the kind digest. number() gives the decimal digits of an int, as str()
    writes them, such as a count, a line number, an exit code of git, or the position of an
    allowlist entry; path() a repository-relative path that is not empty as path_label() names
    it, by the digest of its name when that name holds a hit and otherwise by printable_path(),
    so the escape is made here, when the field is made, and the hits of the name that a caller
    passes, as name_hits, must be what hits_in() gives for that name; error() the category of an
    OSError, as error_category() gives it; and fixed() the path of a mirror or the name of a case
    of GeneratedSection, each a name that this source fixes. A plain string is no Digest, so
    emit() refuses it, and each constructor raises TypeError for a value of another type and for
    an empty path.

    A Digest cannot be changed once it is made: it holds what it was made from, the name of its
    constructor and the values that remade() reads, an int, bytes, None, or a str, which no
    assignment changes, together with its text and its kind, and an assignment to or a deletion
    of any attribute raises AttributeError. emit() and well_formed() call remade() again on what
    the field was made from and take the field only when its text and its kind are what remade()
    gives, so a field whose slots were set by hand, such as through object.__setattr__(), to
    text that its constructor does not give for what it holds, is refused.
    """

    __slots__ = ("_made", "_text", "_kind")

    def __init__(self, made=None, key=None):
        if key is not _DIGEST_KEY:
            raise TypeError("a Digest is made only by its constructors")
        text, kind = remade(made)
        object.__setattr__(self, "_made", made)
        object.__setattr__(self, "_text", text)
        object.__setattr__(self, "_kind", kind)

    def __setattr__(self, name, value):
        raise AttributeError("a Digest cannot be changed once it is made")

    def __delattr__(self, name):
        raise AttributeError("a Digest cannot be changed once it is made")

    @property
    def text(self):
        return self._text

    @property
    def kind(self):
        return self._kind

    @classmethod
    def of(cls, data):
        if data is not None and type(data) is not bytes:
            raise TypeError("Digest.of() takes bytes or None")
        return cls(("of", data), _DIGEST_KEY)

    @classmethod
    def hex(cls, text):
        return cls(("hex", text), _DIGEST_KEY)

    @classmethod
    def sha256(cls, data):
        return cls(("sha256", data), _DIGEST_KEY)

    @classmethod
    def number(cls, value):
        return cls(("number", value), _DIGEST_KEY)

    @classmethod
    def path(cls, rel, name_hits=None):
        if type(rel) is str and rel and name_hits is not None and name_hits != hits_in(os.fsencode(rel)):
            raise TypeError("Digest.path() takes for name_hits only what hits_in() gives for the name")
        return cls(("path", rel), _DIGEST_KEY)

    @classmethod
    def error(cls, error):
        if not isinstance(error, OSError):
            raise TypeError("Digest.error() takes an OSError")
        return cls(("error", error_category(error)), _DIGEST_KEY)

    @classmethod
    def fixed(cls, name):
        return cls(("fixed", name), _DIGEST_KEY)


# While scan() or tree_report() runs, the last dictionary maps each path whose field remade() has
# made in that call to the text that path_label() gave for it then, so path_label() renders each
# path 1 time in each call, not 1 time for each line that names it; hits_in() still reads the name
# of a path where the scan finds hits and where Digest.path() checks them. Each call
# starts with an empty dictionary, so it reads hits_in() and printable_path() as they stand when
# it starts, and the dictionary is dropped when the call ends.
PATH_TEXTS = []


@contextlib.contextmanager
def path_texts_reused():
    """A context in which remade() gives each path the text that path_label() gave it first there."""
    PATH_TEXTS.append({})
    try:
        yield
    finally:
        PATH_TEXTS.pop()


def remade(made):
    """(text, kind) of the field that a constructor of Digest makes from made, else TypeError.

    made is what the constructor holds: its name and the value that it reads, bytes or None for
    of(), bytes for sha256(), a digest for hex(), an int for number(), a path for path(), the
    category that error_category() gives for error(), and a name for fixed(). An int whose
    decimal digits Python will not write, by its limit on the conversion of an int to text, gives
    ValueError, as str() does. The text of a path is what path_label() gives for it; inside
    path_texts_reused(), as scan() and tree_report() run, it is what path_label() gave for that
    path the 1st time there, so each field is still checked against that text and its kind.
    """
    if type(made) is not tuple or len(made) != 2:
        raise TypeError("a Digest is made only by its constructors")
    name, value = made
    if name == "of":
        if value is None:
            return "none", "digest"
        if type(value) is bytes:
            return digest(value), "digest"
        raise TypeError("Digest.of() takes bytes or None")
    if name == "sha256":
        if type(value) is not bytes:
            raise TypeError("Digest.sha256() takes bytes")
        return hashlib.sha256(value).hexdigest(), "digest"
    if name == "hex":
        if type(value) is not str or len(value) != DIGEST_DIGITS or not set(value) <= set("0123456789abcdef"):
            raise TypeError("Digest.hex() takes a digest as hits_in() gives it")
        return value, "digest"
    if name == "number":
        if type(value) is not int:
            raise TypeError("Digest.number() takes an int")
        return str(value), "number"
    if name == "path":
        if type(value) is not str or not value:
            raise TypeError("Digest.path() takes a repository-relative path as a str that is not empty")
        if PATH_TEXTS:
            texts = PATH_TEXTS[-1]
            if value not in texts:
                texts[value] = path_label(value)
            return texts[value], "path"
        return path_label(value), "path"
    if name == "error":
        if type(value) is not str or not re.fullmatch(FIELD_PATTERNS["error"], value):
            raise TypeError("Digest.error() takes an OSError")
        return value, "error"
    if name == "fixed":
        if type(value) is not str or not (value in MIRRORS
                                          or value in unittest.defaultTestLoader.getTestCaseNames(GeneratedSection)):
            raise TypeError("Digest.fixed() takes the path of a mirror or the name of a case of GeneratedSection")
        return value, "fixed"
    raise TypeError("a Digest is made only by its constructors")


def intact(field):
    """The text of field when it is a Digest whose text and kind are what remade() gives for what
    it was made from, else None. A field with a slot set by hand to other text, or with a slot
    deleted, gives None."""
    if type(field) is not Digest:
        return None
    try:
        made, text, kind = field._made, field._text, field._kind
        again = remade(made)
    except (AttributeError, TypeError, ValueError):
        return None
    return text if type(text) is str and type(kind) is str and again == (text, kind) else None


class Line(str):
    """A line that emit() composed, with the category and the fields that it came from.

    Only emit() makes a Line: the constructor takes the text, the category, the fields, and a key
    that emit() alone holds, and raises TypeError without that key. A Line cannot be changed once
    it is made: its text is a str, its fields a tuple of Digests, which cannot be changed either,
    and an assignment to or a deletion of its category or its fields raises AttributeError.
    """

    __slots__ = ("category", "fields")

    def __new__(cls, text, category=None, fields=None, key=None):
        if key is not _LINE_KEY or type(text) is not str or type(fields) is not tuple:
            raise TypeError("a Line is made only by emit()")
        line = super().__new__(cls, text)
        object.__setattr__(line, "category", category)
        object.__setattr__(line, "fields", fields)
        return line

    def __setattr__(self, name, value):
        raise AttributeError("a Line cannot be changed once it is made")

    def __delattr__(self, name):
        raise AttributeError("a Line cannot be changed once it is made")


def emit(category, *fields, show=False):
    """The line of the Category category with the Digest fields in its places, as a Line.

    This is the 1 function through which every failure line that this suite composes from what it
    reads passes; with show True, it also prints the line to standard output, as the developer
    modes do. category must be a member of Category and each field a Digest of the kind that
    FIELD_KINDS names for its place, 1 for each place of the template, and show must be True or
    False; anything else, a plain string above all, raises TypeError, and so does a field whose
    text or kind is not what remade() gives for what it was made from, as intact() reads it. So no
    text that the suite reads reaches a line but through a constructor of Digest, and composed()
    reads each line that emit() gives as a line of its category.
    """
    if type(category) is not Category:
        raise TypeError("emit() takes a member of Category first")
    if not all(type(field) is Digest for field in fields):
        raise TypeError("emit() takes only fields of the digest type Digest")
    texts = tuple(intact(field) for field in fields)
    if None in texts:
        raise TypeError("emit() takes only fields that hold what their constructor gave them")
    if len(fields) != category.value.count("{}") or len(fields) != len(FIELD_KINDS[category]):
        raise TypeError("emit() takes 1 field for each place of the category")
    if tuple(field.kind for field in fields) != FIELD_KINDS[category]:
        raise TypeError("emit() takes for each place a field of the kind that FIELD_KINDS names")
    if type(show) is not bool:
        raise TypeError("emit() takes True or False for show")
    line = Line(category.value.format(*texts), category, fields, _LINE_KEY)
    if show:
        print(line)
    return line


# The text that a field of each kind may hold, as a regular expression of a whole field: the texts
# that the constructors of that kind give and no other. A digest is what of(), hex(), and sha256()
# give; a number is an int as str() writes it, so -0, 01, and +1 are not numbers, and number_text()
# also bounds its digits by the limit that str() applies; an error is an ASCII identifier, as
# error_category() gives it. A path is any text here and is read by path_text(),
# since a regular expression cannot read printable_path() or hits_in().
# The pattern of a fixed field is set after GeneratedSection, from the names that Digest.fixed()
# takes.
FIELD_PATTERNS = {
    "digest": "(?:[0-9a-f]{" + str(DIGEST_DIGITS) + "}|[0-9a-f]{64}|none)",
    "number": "(?:0|-?[1-9][0-9]*)",
    "error": IDENTIFIER,
    "path": ".+",
    "fixed": None,
}
# An escape that printable_path() writes, or 1 character that is not a backslash.
PATH_PART = re.compile(r"\\x([0-9a-f]{2})|\\u([0-9a-f]{4})|\\U([0-9a-f]{8})|([^\\])", re.DOTALL)


def path_text(text):
    """Whether text is a field that Digest.path() can give: path sha256 and the digest of a name, or
    printable_path() of a name that is not empty and holds no hit.

    The printable form is read back to the name that it writes, each escape to the character
    that printable_path() writes it for, and it is a path only when printable_path() of that name
    gives text again, character for character, and os.fsencode() of that name holds no hit. So an
    escape that printable_path() does not write, such as \\x61 for a printable a, \\u000a for a
    character below 0x80, \\udc80 for the byte 0x80, upper-case hexadecimal digits, or a code
    point above 0x10ffff, a backslash that starts no escape, a character that is not printable,
    and the name of a path that holds a hit, which Digest.path() names by its digest, are each
    not a path. The digest form is read as such whatever name it stands for, since that name is
    not in the line.
    """
    if re.fullmatch("path sha256 [0-9a-f]{" + str(DIGEST_DIGITS) + "}", text):
        return True
    chars = []
    position = 0
    while position < len(text):
        part = PATH_PART.match(text, position)
        if not part:
            return False
        if part.group(4) is not None:
            chars.append(part.group(4))
        else:
            value = int(part.group(1) or part.group(2) or part.group(3), 16)
            if value > 0x10FFFF:
                return False
            chars.append(chr(0xDC00 + value if part.group(1) and value >= 0x80 else value))
        position = part.end()
    rel = "".join(chars)
    try:
        name = os.fsencode(rel)
    except UnicodeError:
        return False
    return bool(rel) and printable_path(rel) == text and not hits_in(name)


def number_text(text):
    """Whether text is a field that Digest.number() can give: an int as str() writes it, with no
    more digits than sys.get_int_max_str_digits() lets str() write, when that limit is not 0."""
    limit = sys.get_int_max_str_digits()
    return bool(re.fullmatch(FIELD_PATTERNS["number"], text)) and (not limit or len(text.lstrip("-")) <= limit)


def field_text(text, kind):
    """Whether text is a whole field of the kind kind, as FIELD_PATTERNS, number_text(), and
    path_text() read it."""
    if kind == "path":
        return path_text(text)
    if kind == "number":
        return number_text(text)
    return bool(re.fullmatch(FIELD_PATTERNS[kind], text))


def filled(text, parts, kinds):
    """Whether text is parts[0], a field of kinds[0], parts[1], and so on, for any split of text."""
    if not kinds:
        return text == parts[0]
    if not text.startswith(parts[0]):
        return False
    rest = text[len(parts[0]):]
    return any(rest.startswith(parts[1], end) and field_text(rest[:end], kinds[0])
               and filled(rest[end:], parts[1:], kinds[1:]) for end in range(1, len(rest) + 1))


def composed(line, categories=tuple(Category)):
    """Whether line is a whole line of 1 of categories, each place filled with a field of its kind.

    The grammar of each category is its template, with each place a field of the kind that
    FIELD_KINDS names, as field_text() reads it: a digest of 16 or 64 lowercase hexadecimal digits
    or the word none; a number as str() writes an int, as number_text() reads it; an errno name or
    an ASCII identifier, as error_category() gives it; the path of a mirror or the name of a case of
    GeneratedSection, as Digest.fixed() takes them; or a path that path_text() reads. Each way of
    splitting the line into the fixed parts of the template and its fields is tried, so a field
    that holds the text of a fixed part is read as well. So a raw path with a character that is
    not printable, such as a bidirectional override, a path whose name holds a hit, an escape that
    printable_path() does not write, a number with a sign or a leading zero that str() does not
    write, a number with more digits than the limit of Python lets str() write, an error name
    outside that set, a fixed field that holds another name, a field that holds a space where its
    kind holds none, and text added before or after a template, are each not composed, but for
    text added before a template that starts with a path, which is read as part of that path:
    such a line is composed when that path with the added text is still a field that
    Digest.path() can give, the field of a file whose name holds the added text.
    """
    for category in categories:
        parts = category.value.split("{}")
        quick = re.escape(parts[0]) + "".join(
            "(?:" + (".+" if kind == "path" else FIELD_PATTERNS[kind]) + ")" + re.escape(part)
            for kind, part in zip(FIELD_KINDS[category], parts[1:]))
        if re.fullmatch(quick, line) and filled(line, parts, FIELD_KINDS[category]):
            return True
    return False


def well_formed(line):
    """Whether line is a Line that emit() made and that still holds what emit() composed: its
    category a member of Category, its fields Digests of the kinds of that category that each still
    hold what their constructor gave them, as intact() reads it, and its text the template with
    those fields in its places."""
    category, fields = getattr(line, "category", None), getattr(line, "fields", None)
    if not (type(line) is Line and type(category) is Category and type(fields) is tuple):
        return False
    texts = tuple(intact(field) for field in fields)
    return (None not in texts and tuple(field.kind for field in fields) == FIELD_KINDS[category]
            and str.__str__(line) == category.value.format(*texts))


@path_texts_reused()
def scan(root, allowlist, git=GIT):
    """(failures, number of blobs read) for the stored blobs and path names of the entries at root.

    The content of each entry is its stored blob, from stored_blobs(), never the working copy. A
    hit in a file passes on a line that allowlist holds for that file. A failure is a line that
    emit() composes: a hit in a path name as a digest of the path and of the hit, a hit in a file
    as path:line: and a digest, a blob that cannot be read with its fixed category, a stale
    allowlist entry, a git ls-files or a git cat-file that fails with its exit code, a git that
    cannot be started with the category of its error, a git ls-files that lists no path, or a
    reply of git that scan() cannot read. scan() is the boundary for every reply of git: a listing
    that tracked_files() gives as unexpected reply, and any other error that tracked_files() or
    stored_blobs() raises, give the fixed line git ls-files gave an unexpected reply or git
    cat-file gave an unexpected reply, for the step that raised it, with no text of the error. No
    failure holds the text of a hit or of its line, a path whose name holds a hit is named only
    by the digest of its name, any other path is written by printable_path(), so each failure is
    1 line with no control character, and no failure holds a diagnostic of git, the message of
    an exception, the error text of the system, or the path of root or of git. Each call runs in
    path_texts_reused(), so the text of a path is made 1 time, not 1 time for each line.
    """
    try:
        entries = tracked_files(root, git)
    except subprocess.CalledProcessError as error:
        return [emit(Category.LS_FILES_EXIT, Digest.number(error.returncode))], 0
    except OSError as error:
        return [emit(Category.LS_FILES_NOT_STARTED, Digest.error(error))], 0
    except Exception:
        return [emit(Category.LS_FILES_UNEXPECTED)], 0
    if isinstance(entries, str):
        return [emit(Category.LS_FILES_UNEXPECTED)], 0
    if not entries:
        return [emit(Category.LS_FILES_EMPTY)], 0
    names = sorted({name for _, mode, name in entries if mode not in UNREAD_MODES})
    try:
        blobs = stored_blobs(root, names, git)
    except subprocess.CalledProcessError as error:
        return [emit(Category.CAT_FILE_EXIT, Digest.number(error.returncode))], 0
    except OSError as error:
        return [emit(Category.CAT_FILE_NOT_STARTED, Digest.error(error))], 0
    except Exception:
        return [emit(Category.CAT_FILE_UNEXPECTED)], 0
    failures = []
    read = 0
    used = set()
    for rel, mode, object_name in entries:
        name = os.fsencode(rel)
        name_hits = hits_in(name)
        label = Digest.path(rel, name_hits)
        for _, _, _, hit in name_hits:
            failures.append(emit(Category.PATH_NAME_HIT, label, Digest.hex(hit)))
        if mode in UNREAD_MODES:
            continue
        data = blobs[object_name]
        if isinstance(data, str):
            failures.append(emit(UNREADABLE[data], label))
            continue
        read += 1
        allowed = {line.encode("utf-8") for line in allowlist.get(rel, ())}
        seen_start = None
        for number, line_start, line_end, hit in hits_in(data):
            if allowed:
                if line_start != seen_start:
                    seen_start = line_start
                    line = data[line_start:line_end]
                if line in allowed:
                    used.add((rel, line))
                    continue
            failures.append(emit(Category.CONTENT_HIT, label, Digest.number(number), Digest.hex(hit)))
    for rel, lines in sorted(allowlist.items()):
        rel_label = Digest.path(rel)
        for position, line in enumerate(lines, 1):
            if (rel, line.encode("utf-8")) not in used:
                failures.append(emit(Category.STALE_ENTRY, rel_label, Digest.number(position),
                                     Digest.of(line.encode("utf-8"))))
    return failures, read


def caught(local, domain):
    """An address assembled from its parts, so that this source holds no matchable text."""
    return local + "@" + domain


def sha256_prefix(data):
    """The expected digest of the bytes data, from hashlib directly and never from digest().

    The cases build their expected digests with this, apart from the known-answer literal and
    the 1 direct hashlib.sha256 check of the digest case, so a change to digest(), to
    DIGEST_DIGITS, or to what a failure names fails a case rather than changing the expected text
    with it.
    """
    return hashlib.sha256(data).hexdigest()[:16]


# The case tables. render() builds the generated section from them, and the module docstring and
# docs/no-worker-identifiers.md each hold that section byte for byte. A case that runs a table runs
# 1 subtest for each row, named with the words of the row, and each subtest reads the texts of its
# row, so a row of such a table cannot appear in the section without its subtest, or a subtest run
# without its row. A row of NOT_READ or of FALSE_FAILURES names the cases that pin it instead, and
# each such case is run under a recorder that checks what it reads, or what its fixture holds, as
# test_each_row_that_names_cases_is_what_those_cases_observe states. Each text is assembled at run
# time, so this source holds no text that candidates() takes as a candidate.
EXAMPLE_LOCAL = "worker-label-example"
PLACEHOLDER_DOMAIN = "placeholder-mail" + "." + "com"


def caught_spelling_rows(domain):
    """(part, ((text, longest candidate), ...)) for each of the 4 parts of the caught spellings.

    Each text holds all 4 parts and varies the part of its row over what the row names for it, in
    upper and lower case.
    """
    plain = caught(EXAMPLE_LOCAL, domain)
    whole = tuple((caught(local, domain), caught(local, domain))
                  for local in ("worker", "WORKER", "w", "worker2", "0123", "w.orker", "w_orker",
                                "w%orker", "w+orker", "w-orker"))
    runs = tuple((caught("worker", name), caught("worker", name))
                 for name in ("placeholdermail" + "." + "com", "PLACEHOLDER-MAIL" + "." + "COM",
                              "mail2" + "." + "com", "mail" + "." + "placeholder-mail" + "." + "com",
                              "placeholder-mail" + "." + "com"))
    return (
        ("a local part of 1 or more ASCII letters, digits, dots, underscores, percent signs, plus"
         " signs, or hyphens", whole),
        ("right after it, the ASCII at sign itself, the 1 byte 0x40", ((plain, plain),)),
        ("right after that, a domain run of ASCII letters, digits, dots, or hyphens", runs),
        ("in that run, a dot with at least 1 byte of the run before it and 2 or more ASCII letters"
         " right after it", (
             (caught("worker", "h" + "." + "co"), caught("worker", "h" + "." + "co")),
             (caught("worker", "host" + "." + "com1"), caught("worker", "host" + "." + "com")),
             (caught("worker", "host" + "." + "co-uk"), caught("worker", "host" + "." + "co")))),
    )


def passing_spelling_rows(local, domain):
    """(form, texts) for each example of a spelling that passes, each text assembled at run time."""
    return (
        ("an address split across lines", (
            local + "\n" + "@" + domain, caught(local, "\n" + domain),
            caught(local, "placeholder-mail" + "\n" + "." + "com"))),
        ("an address assembled by code", (
            "\"" + local + "\" + \"" + "@" + "\" + \"" + domain + "\"",)),
        ("an address written with the word at", (
            local + " at " + domain, local + " [at] " + domain, local + " (at) " + domain)),
        ("an at sign outside ASCII, the fullwidth or the small commercial at sign", (
            local + chr(0xFF20) + domain, local + chr(0xFE6B) + domain)),
        ("an at sign written as an HTML character reference, decimal, hexadecimal, or named", (
            local + "&#" + "64;" + domain, local + "&#x" + "40;" + domain,
            local + "&com" + "mat;" + domain)),
        ("a percent-encoded at sign", (local + "%" + "40" + domain,)),
        ("an at sign written as a backslash escape", (
            local + "\\u" + "0040" + domain, local + "\\x" + "40" + domain,
            local + "\\" + "100" + domain)),
        ("an at sign written as quoted-printable", (local + "=" + "40" + domain,)),
        ("a space, a tab, a carriage return, a less-than sign, or a zero-width space right after"
         " the at sign", (
            local + "@" + " " + domain, local + "@" + "\t" + domain, local + "@" + "\r" + domain,
            local + "@" + "<" + domain, local + "@" + chr(0x200B) + domain)),
        ("a local part that ends in a letter outside ASCII, a tilde, an exclamation mark, or an"
         " apostrophe", (
             "jos" + chr(233) + "@" + domain, "a~" + "@" + domain, "a!" + "@" + domain,
             "a'" + "@" + domain)),
        ("a quoted local part", (
            "\"" + local + "\"" + "@" + domain, "\"worker label\"" + "@" + domain)),
        ("a domain written with letters outside ASCII", (
            caught(local, "plac" + chr(233) + "holder" + "." + "com"),
            caught(local, chr(252) + "ber" + "." + "com"))),
        ("a domain written as a literal in square brackets", (caught(local, "[192.0.2.1]"),)),
        ("an underscore in the domain", (caught(local, "placeholder_mail" + "." + "com"),)),
        ("a zero-width space inside the domain", (
            caught(local, "placeholder-mail" + chr(0x200B) + "." + "com"),
            caught(local, "place" + chr(0x200B) + "holder-mail" + "." + "com"))),
        ("a soft hyphen inside the domain", (
            caught(local, "placeholder-mail" + chr(0xAD) + "." + "com"),
            caught(local, "place" + chr(0xAD) + "holder-mail" + "." + "com"))),
        ("a zero-width joiner, a zero-width non-joiner, a word joiner, or a byte order mark inside"
         " the domain", tuple(
            text for mark in (chr(0x200D), chr(0x200C), chr(0x2060), chr(0xFEFF))
            for text in (caught(local, "placeholder-mail" + mark + "." + "com"),
                         caught(local, "place" + mark + "holder-mail" + "." + "com")))),
        ("a dot of the domain written as an HTML character reference, decimal, hexadecimal, or"
         " named", (
            caught(local, "placeholder-mail" + "&#" + "46;" + "com"),
            caught(local, "placeholder-mail" + "&#x" + "2E;" + "com"),
            caught(local, "placeholder-mail" + "&per" + "iod;" + "com"))),
        ("a percent-encoded dot of the domain", (
            caught(local, "placeholder-mail" + "%" + "2E" + "com"),)),
        ("a dot of the domain written as a backslash escape", (
            caught(local, "placeholder-mail" + "\\x" + "2e" + "com"),
            caught(local, "placeholder-mail" + "\\u" + "002e" + "com"),
            caught(local, "placeholder-mail" + "\\" + "056" + "com"))),
        ("a dot of the domain written as quoted-printable", (
            caught(local, "placeholder-mail" + "=" + "2E" + "com"),)),
        ("a dot of the domain written as the word dot, bare or in square brackets", (
            caught(local, "placeholder-mail" + " dot " + "com"),
            caught(local, "placeholder-mail" + "[dot]" + "com"))),
        ("a fullwidth or an ideographic full stop in place of a dot of the domain", (
            caught(local, "placeholder-mail" + chr(0xFF0E) + "com"),
            caught(local, "placeholder-mail" + chr(0x3002) + "com"))),
        ("a space before a dot of the domain", (
            caught(local, "placeholder-mail" + " " + "." + "com"),)),
    )


# (part, ((text, longest candidate), ...)): the 4 parts of the caught spellings.
CAUGHT_PARTS = caught_spelling_rows(PLACEHOLDER_DOMAIN)
# (form, texts): the examples of a spelling that passes.
PASSING_SPELLINGS = passing_spelling_rows(EXAMPLE_LOCAL, PLACEHOLDER_DOMAIN)
# (form, texts): the 3 forms that name no address and that the residual states pass.
RESIDUAL_TEXT_FORMS = (
    ("a seat label", ("seat-label-example",)),
    ("a bare account handle", (EXAMPLE_LOCAL, "@" + EXAMPLE_LOCAL)),
    ("a numeric account identifier", ("0123456789" + "01",)),
)
# (name, encoder): the 9 compressions and encodings, each applied to ENCODED_PLAIN.
ENCODINGS = (
    ("zlib", zlib.compress),
    ("gzip", lambda data: gzip.compress(data, mtime=0)),
    ("bz2", bz2.compress),
    ("lzma", lzma.compress),
    ("base64", base64.b64encode),
    ("hex", lambda data: data.hex().encode("ascii")),
    ("utf-16", lambda data: data.decode("ascii").encode("utf-16")),
    ("utf-16-be", lambda data: data.decode("ascii").encode("utf-16-be")),
    ("utf-32", lambda data: data.decode("ascii").encode("utf-32")),
)
# 8 lines that each hold an address; they repeat so that each compressor shrinks them.
ENCODED_LINE = ("contact " + caught(EXAMPLE_LOCAL, PLACEHOLDER_DOMAIN) + "\n").encode("ascii")
ENCODED_PLAIN = ENCODED_LINE * 8


def place_row(parts, cases, keys):
    """(place, cases, keys, parts): the parts of the place joined with a comma and a space."""
    return (", ".join(parts), tuple(cases), tuple(tuple(each) for each in keys), tuple(parts))


# (place, cases, keys, parts): each place that the residual names as not read, the cases that pin
# it, for each case the keys of what observed_keys() gives for its fixture and for what its scan
# reads, and the parts of the place. Each part of a place is a key that a case of its row gives,
# so a part reworded in its row, the clause after a comma included, names a key that no fixture
# gives; each key is named, beside the code that observes it, in observed_keys(). The row of the
# object that a submodule entry names is observed with no address: a submodule entry whose object
# the repository does not hold, so a read of that object would fail as missing.
NOT_READ = (
    place_row(("an untracked file",), ("test_an_untracked_file_is_not_read",), (("an untracked file",),)),
    place_row(("the file that a tracked symbolic link points to",
               "since a tracked symbolic link is scanned only by its own target text"),
              ("test_the_file_that_a_tracked_symbolic_link_points_to_is_not_read",),
              (("the file that a tracked symbolic link points to",
                "since a tracked symbolic link is scanned only by its own target text"),)),
    place_row(("the content of a submodule",), ("test_the_content_of_a_submodule_is_not_read",),
              (("the content of a submodule",),)),
    place_row(("the object that a submodule entry names",), ("test_a_submodule_is_not_read",),
              (("the object that a submodule entry names",),)),
    place_row(("an edit of a tracked file that is not staged",),
              ("test_an_edit_of_a_tracked_file_that_is_not_staged_is_not_read",),
              (("an edit of a tracked file that is not staged",),)),
    place_row(("each stage of an unmerged entry but the highest that the index holds",),
              ("test_each_stage_of_an_unmerged_entry_but_the_highest_is_not_read",),
              (("each stage of an unmerged entry but the highest that the index holds",),)),
    place_row(("the file that a stored pointer names",
               "for a file kept outside Git, for example by Git LFS, whose blob is that pointer",
               "since the scan reads only that pointer"),
              ("test_a_file_kept_outside_git_is_scanned_only_as_its_stored_pointer",),
              (("the file that a stored pointer names",
                "for a file kept outside Git, for example by Git LFS, whose blob is that pointer",
                "since the scan reads only that pointer"),)),
)
# The words of a case name that say that the case pins a place that is not read.
NOT_READ_NAME_WORDS = ("_is_not_read", "_is_scanned_only_as_")
# The first line of the pointer that Git LFS stores in place of a file.
LFS_POINTER_START = b"version https://git-lfs.github.com/spec/v1\n"


def clause(text, kind, texts, shown=()):
    """1 clause of a row of FALSE_FAILURES: its text, its kind, the texts that the scan reads for it,
    and the parts of those texts that the clause shows, each of which its text must hold."""
    return (text, kind, tuple(texts), tuple(shown))


def clause_row(clauses, cases):
    """(text, cases, clauses): the clauses joined with spaces, then the cases that pin the row."""
    return (" ".join(text for text, _, _, _ in clauses), cases, clauses)


def version_pins(*tags):
    """An action pinned to each of tags, as a workflow writes it, assembled at run time."""
    return tuple("actions/checkout" + "@" + tag for tag in tags)


# (failure, cases, clauses): each accepted false failure, the cases that pin it, and its clauses.
# Each clause states a kind with the words of that kind, DENIED (is caught) or ALLOWED (passes),
# and its texts give that kind. The cases of a row, together, read each text of the row with the
# kind of its clause, and each of them reads 1 that no case outside the row reads that way.
FALSE_FAILURES = (
    clause_row((clause("a legitimate new third-party address is caught and needs a maintainer decision",
                       "DENIED", ("by " + caught(EXAMPLE_LOCAL, PLACEHOLDER_DOMAIN),)),),
               ("test_a_third_party_address_is_caught",)),
    clause_row((clause("email-shaped text that does not represent an address is caught and is reworded to"
                       " a reserved documentation domain, or is added to ALLOWLIST after review", "DENIED",
                       ("url https://" + caught("user", "project" + "." + "ai") + "/reviewed",)),),
               ("test_an_allowlisted_line_passes_and_a_stale_entry_fails",)),
    clause_row((clause("a fixture address at a reserved domain whose domain run also ends a shorter"
                       " domain that is not reserved, such as 1 at mail.corp.example.com or 1 that"
                       " appends the label example to an ordinary domain, is caught, since that"
                       " shorter candidate is not exempt, and is reworded to a reserved domain with no"
                       " such shorter domain", "DENIED",
                       (caught("fixture", "mail.corp" + "." + "example.com"),
                        caught("worker", PLACEHOLDER_DOMAIN) + "." + "example"),
                       ("mail.corp.example.com",)),),
               ("test_a_reserved_domain_address_passes_only_when_every_candidate_is_exempt",
                "test_an_exempt_candidate_hides_no_other")),
    clause_row((clause("an action pinned to a version tag in which a dot is followed directly by 2 or"
                       " more letters, such as v1.2.3-alpha.beta.1 or v2.0.0-rc.ab, is caught, since a"
                       " domain then ends after those letters,", "DENIED",
                       version_pins("v1.2.3-alpha.beta.1", "v2.0.0-rc.ab"),
                       ("v1.2.3-alpha.beta.1", "v2.0.0-rc.ab")),
                clause("while a tag passes where every domain that it ends is exempt, as in"
                       " v1.2.3-pre.test.1, whose letters form a reserved last label, or"
                       " v1.0.0-rc.example.com,", "ALLOWED",
                       version_pins("v1.2.3-pre.test.1", "v1.0.0-rc.example.com"),
                       ("v1.2.3-pre.test.1", "v1.0.0-rc.example.com")),
                clause("and a tag whose every dot is followed by a digit, such as v1.2.3-rc.1, passes"
                       " too", "ALLOWED", version_pins("v1.2.3-rc.1"), ("v1.2.3-rc.1",))),
               ("test_a_version_tag_is_caught_only_where_a_dot_is_followed_by_2_letters",
                "test_a_version_tag_passes_where_every_domain_it_ends_is_exempt")),
)
TABLES = {
    "CAUGHT_PARTS": CAUGHT_PARTS,
    "PASSING_SPELLINGS": PASSING_SPELLINGS,
    "RESIDUAL_TEXT_FORMS": RESIDUAL_TEXT_FORMS,
    "ENCODINGS": ENCODINGS,
    "NOT_READ": NOT_READ,
    "FALSE_FAILURES": FALSE_FAILURES,
}
# The label of every case table: (kind, KNOWN_RESIDUAL flag, the case of PatternSelfCheck that
# runs each row as a subtest, or None when each row names the cases that pin it). DENIED: the scan
# reports a hit for each text of a row; ALLOWED: no text of a row gives a candidate, or, for
# NOT_READ, an address in each place passes. A residual table holds rows that the residual or the
# accepted false failures state. render() prints the rows of a table, through printed(), only when
# the table is DENIED or residual.
LABELS = {
    "CAUGHT_PARTS": ("DENIED", False, "test_each_caught_spelling_is_caught"),
    "PASSING_SPELLINGS": ("ALLOWED", True,
                          "test_each_example_of_a_spelling_that_passes_gives_no_candidate"),
    "RESIDUAL_TEXT_FORMS": ("ALLOWED", True, "test_each_residual_text_form_gives_no_candidate"),
    "ENCODINGS": ("ALLOWED", True, "test_compressed_or_encoded_content_gives_no_candidate"),
    "NOT_READ": ("ALLOWED", True, None),
    "FALSE_FAILURES": ("DENIED", True, None),
}


def undone(texts, markers, plain, in_domain=False):
    """True when each of markers is in a text, each text holds 1, and each text is caught once each
    marker in it is written as plain; with in_domain, each marker lies after the at sign of its
    text."""
    if not all(any(marker in text for text in texts) for marker in markers):
        return False
    for text in texts:
        if not any(marker in text for marker in markers):
            return False
        if in_domain and ("@" not in text or any(0 <= text.find(marker) < text.index("@") for marker in markers)):
            return False
        for marker in markers:
            text = text.replace(marker, plain)
        if not hits_in(text.encode("utf-8")):
            return False
    return True


def spelled(markers, plain, in_domain=False):
    """A check of a row of PASSING_SPELLINGS: its texts are an address spelt with markers for plain."""
    return lambda row: undone(row[1], markers, plain, in_domain)


def runs(texts, side, named, classes):
    """True when the side (0 the local part, 1 the domain run) of each text holds only the bytes of
    named and the sides of the texts together hold a byte of each of classes."""
    sides = [text.split("@")[side] for text in texts]
    return (all(set(part) <= set(named) for part in sides)
            and all(any(re.search(pattern, part) for part in sides) for pattern in classes))


def tag_of(pin):
    """The version tag of an action pin, the text after its at sign."""
    return pin.split("@", 1)[1]


LETTERS_AND_DIGITS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
# The check that each description of a row states of its fixture, by table and by the exact words of
# the row, or of the clause for FALSE_FAILURES, kept apart from the tables and from render(): each
# check reads the texts of its row, or the samples of its clause, and gives True only when they do
# what the words say. A row or a clause whose words are not a key here fails, so a description
# changed with --write, while its fixture stays, fails until a check for the new words is written
# beside the code that it runs. ENCODINGS is tied to its fixture by its decoders, and NOT_READ by
# the keys of observed_keys().
DESCRIBED = {
    "CAUGHT_PARTS": {
        "a local part of 1 or more ASCII letters, digits, dots, underscores, percent signs, plus signs,"
        " or hyphens": lambda row: runs([text for text, _ in row[1]], 0, LETTERS_AND_DIGITS + "._%+-",
                                        ("[A-Z]", "[a-z]", "[0-9]", r"\.", "_", "%", r"\+", "-")),
        "right after it, the ASCII at sign itself, the 1 byte 0x40": lambda row: all(
            text.encode("ascii").count(b"@") == 1 and text.encode("ascii")[text.index("@")] == 0x40
            and re.search(r"[A-Za-z0-9._%+-]@[A-Za-z0-9.-]", text) for text, _ in row[1]),
        "right after that, a domain run of ASCII letters, digits, dots, or hyphens": lambda row: runs(
            [text for text, _ in row[1]], 1, LETTERS_AND_DIGITS + ".-", ("[A-Z]", "[a-z]", "[0-9]", r"\.", "-")),
        "in that run, a dot with at least 1 byte of the run before it and 2 or more ASCII letters right"
        " after it": lambda row: (
            all(re.search(r"@[A-Za-z0-9.-]*[A-Za-z0-9-]\.[A-Za-z]{2}", text)
                and re.search(r"[A-Za-z0-9-]\.[A-Za-z]{2,}$", address) for text, address in row[1])
            and any(text != address for text, address in row[1])),
    },
    "PASSING_SPELLINGS": {
        "an address split across lines": spelled(("\n",), ""),
        "an address assembled by code": spelled(("\" + \"",), ""),
        "an address written with the word at": spelled((" at ", " [at] ", " (at) "), "@"),
        "an at sign outside ASCII, the fullwidth or the small commercial at sign": spelled(
            (chr(0xFF20), chr(0xFE6B)), "@"),
        "an at sign written as an HTML character reference, decimal, hexadecimal, or named": spelled(
            ("&#" + "64;", "&#x" + "40;", "&com" + "mat;"), "@"),
        "a percent-encoded at sign": spelled(("%" + "40",), "@"),
        "an at sign written as a backslash escape": spelled(("\\u" + "0040", "\\x" + "40", "\\" + "100"), "@"),
        "an at sign written as quoted-printable": spelled(("=" + "40",), "@"),
        "a space, a tab, a carriage return, a less-than sign, or a zero-width space right after the at"
        " sign": spelled(("@" + " ", "@" + "\t", "@" + "\r", "@" + "<", "@" + chr(0x200B)), "@"),
        "a local part that ends in a letter outside ASCII, a tilde, an exclamation mark, or an"
        " apostrophe": spelled((chr(233) + "@", "~" + "@", "!" + "@", "'" + "@"), "x" + "@"),
        "a quoted local part": lambda row: (all(text.startswith("\"") for text in row[1])
                                            and undone(row[1], ("\"" + "@",), "@")),
        "a domain written with letters outside ASCII": spelled((chr(233), chr(252)), "e", True),
        "a domain written as a literal in square brackets": lambda row: all(
            re.fullmatch(r"[^@]+@\[[0-9]+(?:\.[0-9]+){3}\]", text) for text in row[1]),
        "an underscore in the domain": spelled(("_",), "-", True),
        "a zero-width space inside the domain": spelled((chr(0x200B),), "", True),
        "a soft hyphen inside the domain": spelled((chr(0xAD),), "", True),
        "a zero-width joiner, a zero-width non-joiner, a word joiner, or a byte order mark inside the"
        " domain": spelled((chr(0x200D), chr(0x200C), chr(0x2060), chr(0xFEFF)), "", True),
        "a dot of the domain written as an HTML character reference, decimal, hexadecimal, or named":
            spelled(("&#" + "46;", "&#x" + "2E;", "&per" + "iod;"), ".", True),
        "a percent-encoded dot of the domain": spelled(("%" + "2E",), ".", True),
        "a dot of the domain written as a backslash escape": spelled(
            ("\\x" + "2e", "\\u" + "002e", "\\" + "056"), ".", True),
        "a dot of the domain written as quoted-printable": spelled(("=" + "2E",), ".", True),
        "a dot of the domain written as the word dot, bare or in square brackets": spelled(
            (" dot ", "[dot]"), ".", True),
        "a fullwidth or an ideographic full stop in place of a dot of the domain": spelled(
            (chr(0xFF0E), chr(0x3002)), ".", True),
        "a space before a dot of the domain": spelled((" " + ".",), ".", True),
    },
    "RESIDUAL_TEXT_FORMS": {
        "a seat label": lambda row: all(re.fullmatch(r"[a-z]+(?:-[a-z]+)+", text) for text in row[1]),
        "a bare account handle": lambda row: all(
            re.fullmatch(r"@?[A-Za-z0-9._%+-]+", text)
            and hits_in((text.lstrip("@") + "@" + PLACEHOLDER_DOMAIN).encode("ascii")) for text in row[1]),
        "a numeric account identifier": lambda row: all(
            text.isascii() and text.isdigit() and len(text) >= 10 for text in row[1]),
    },
    "FALSE_FAILURES": {
        "a legitimate new third-party address is caught and needs a maintainer decision": lambda samples: all(
            len(hits_in(sample.encode("ascii"))) == 1 and "://" not in sample for sample in samples),
        "email-shaped text that does not represent an address is caught and is reworded to a reserved"
        " documentation domain, or is added to ALLOWLIST after review": lambda samples: all(
            0 <= sample.find("://") < sample.find("@") and len(hits_in(sample.encode("ascii"))) == 1
            for sample in samples),
        "a fixture address at a reserved domain whose domain run also ends a shorter domain that is not"
        " reserved, such as 1 at mail.corp.example.com or 1 that appends the label example to an"
        " ordinary domain, is caught, since that shorter candidate is not exempt, and is reworded to a"
        " reserved domain with no such shorter domain": lambda samples: all(
            sample.lower().endswith(RESERVED_DOMAINS + tuple("." + name for name in RESERVED_LAST_LABELS))
            and len(hits_in(sample.encode("ascii"))) == 1
            and hits_in(sample.encode("ascii"))[0][3] != digest(sample.encode("ascii")) for sample in samples),
        "an action pinned to a version tag in which a dot is followed directly by 2 or more letters, such"
        " as v1.2.3-alpha.beta.1 or v2.0.0-rc.ab, is caught, since a domain then ends after those"
        " letters,": lambda samples: all(
            sample.startswith("actions/") and re.search(r"\.[A-Za-z]{2}", tag_of(sample))
            and hits_in(sample.encode("ascii")) for sample in samples),
        "while a tag passes where every domain that it ends is exempt, as in v1.2.3-pre.test.1, whose"
        " letters form a reserved last label, or v1.0.0-rc.example.com,": lambda samples: all(
            sample.startswith("actions/") and re.search(r"\.[A-Za-z]{2}", tag_of(sample))
            and candidates(sample.encode("ascii")) and not hits_in(sample.encode("ascii")) for sample in samples),
        "and a tag whose every dot is followed by a digit, such as v1.2.3-rc.1, passes too": lambda samples: all(
            sample.startswith("actions/") and re.fullmatch(r"[^.]*(?:\.[0-9][^.]*)*", tag_of(sample))
            and not candidates(sample.encode("ascii")) for sample in samples),
    },
}

SUITE = "tools/test-no-worker-identifiers.py"
RULE = ".claude/rules/external/no-worker-identifiers.md"
# The page that holds the generated section in place of the rule, which makes that section part of
# itself. Every Claude Code session loads the rule at its start, and a maintainer rule kept outside
# this repository sets a target for the total size of such files; no session loads this page at
# its start.
PAGE = "docs/no-worker-identifiers.md"
# The workflow that runs tools/check-links.py, whose path filters must reach the page and the rule.
LINK_WORKFLOW = ".github/workflows/link-check.yml"
WORKFLOW = ".github/workflows/orchestration-registry.yml"
# The 2 files that hold the generated section, repository-relative: the module docstring of this
# suite and the page.
MIRRORS = (SUITE, PAGE)
# Each marker is assembled here, so that the source of this suite holds it only in its docstring.
GENERATED_START = "<!-- generated from the case labels of " + SUITE + ": start -->"
GENERATED_END = "<!-- generated from the case labels of " + SUITE + ": end -->"
SECTION_WIDTH = 96
DRIFT_CASE = "test_each_mirror_holds_the_generated_section"
# The 2 sentences that the header comment of the workflow holds in place of a restatement of this
# suite, read with each run of whitespace as 1 space.
POINTER = ("A further step, " + SUITE + ", scans the whole name of every tracked path and the stored"
           " blob of every tracked file and symbolic link for a worker or third-party email address."
           " Its module docstring, the rule " + RULE + ", and the generated section of " + PAGE
           + " state its input, its exemptions, the spellings that it catches, its report, and its"
           " residual; this comment does not restate them.")
# Words that a restatement of this suite in the comments of the workflow would hold, each read in
# any letter case; outside POINTER the comments hold none of them, nor any text of a row or a claim.
RESTATED_WORDS = ("email", "address", "at sign", "allowlist", "candidate", "digest", "stored blob",
                  "worker", "working copy", "index", "input", "ls-files", "cat-file", "submodule",
                  "symbolic link", "spelling", "residual", SUITE, RULE, PAGE)
# The rule is its text on main with 1 change: main's lines 75 to 143, the spellings that the scan
# catches, the residual, and the accepted false failures, which the generated section now states,
# are replaced by RULE_POINTER. Every other line is main's: RULE_KEPT_LINES lines, the last of
# them blank, whose bytes, each line ended by a line feed, have the sha256 RULE_KEPT_SHA256, taken
# from the rule on main (11579 characters) and from no file of this tree.
RULE_KEPT_LINES = 74
RULE_KEPT_SHA256 = "9d91577e6fc6ca5bf865d132c63f8fb0974c046be797f4b2780f486741660ec0"
RULE_MAIN_CHARACTERS = 11579
# The sha256 of render(), the section that RULE_POINTER makes part of the rule, taken when this
# pin was last reviewed. A change of the tables, of claims(), or of render() that changes what the
# section states, a row or a sentence removed or added among them, fails the rule case until this
# pin changes with it, so each change of the binding text is an edit of this line.
SECTION_SHA256 = "3f3d6368bf92f70c09d6f1ec789922c562ccc11b59b4201b0114984fd2dd26c9"
# The sentence that replaces main's lines 75 to 143, read with each run of whitespace as 1 space;
# its link is relative to the folder of the rule.
RULE_POINTER = ("The generated section of [`" + PAGE + "`](../../../" + PAGE + "), from its start"
                " marker to its end marker, states the spellings that the scan catches, the residual,"
                " the accepted false failures, and the category that names an error that a reader of"
                " git raises, and it is part of this rule and binds as this rule does.")
# Each clause, of the rule or of the generated section, that names a maintainer decision, read
# with each run of whitespace as 1 space, from the end of the clause before it up to a full stop,
# a semicolon, or a colon, with a leading bullet dash and the cases in brackets after a row left
# out: the dated record of the decision that made the rule, on main, and the 1 accepted false
# failure that needs a decision, as on main. Any other clause that holds the words maintainer
# decision, in any letter case, fails, so an edit in those words cannot let a decision reach a
# worker address; the case reads only those words, and a clause that grants a decision in other
# words passes it.
MAINTAINER_DECISION_CLAUSES = (
    "Adopter-owned, under the reserved `.claude/rules/external/` namespace (maintainer decision,"
    " 2026-11-26, fleet rule Entry 244).",
    "a legitimate new third-party address is caught and needs a maintainer decision;",
)


def paragraph(text):
    """text as 1 paragraph, wrapped at SECTION_WIDTH, never inside a word or at a hyphen."""
    return textwrap.fill(text, SECTION_WIDTH, break_long_words=False, break_on_hyphens=False)


def bullets(items):
    """1 bullet for each of items, each ended by a semicolon, the last by a full stop."""
    items = list(items)
    return "\n".join(textwrap.fill(item + (";" if index < len(items) - 1 else "."), SECTION_WIDTH,
                                   initial_indent="- ", subsequent_indent="  ",
                                   break_long_words=False, break_on_hyphens=False)
                     for index, item in enumerate(items))


def series(items):
    """items joined with commas, and with and before the last."""
    items = list(items)
    return ", ".join(items[:-1]) + ", and " + items[-1]


def pinned(rows):
    """Each row of rows as its text, then the names of the cases that pin it in brackets."""
    return ("{} ({})".format(row[0], " and ".join(row[1])) for row in rows)


def printed(name):
    """The rows of the table name, or none when its label makes it neither DENIED nor residual."""
    kind, residual, _ = LABELS[name]
    return TABLES[name] if kind == "DENIED" or residual else ()


def scan_kind(texts):
    """DENIED when each of the bytes texts gives a hit, ALLOWED when none does, else mixed."""
    hits = [bool(hits_in(text)) for text in texts]
    if hits and all(hits):
        return "DENIED"
    if hits and not any(hits):
        return "ALLOWED"
    return "mixed"


# The words that state a verdict in the generated section, by kind, each read in any letter case
# and only as a whole word, so the name of a case, whose words are joined by underscores, holds
# none. Each text of the section that holds 1 of them is a claim, a row of a table, or a clause of
# a row of FALSE_FAILURES, and the scan is run for each of them to observe its kind.
VERDICT_WORDS = (
    ("DENIED", re.compile(r"\b(?:catch|catches|caught|fail|fails)\b", re.IGNORECASE)),
    ("ALLOWED", re.compile(r"\b(?:pass|passes|not read)\b", re.IGNORECASE)),
)
# The kinds that a label, a clause, or a claim may give. A case checks each kind against these
# with a fixed message before it compares it, so a kind outside them reaches no output.
KINDS = tuple(kind for kind, _ in VERDICT_WORDS)


def published(text):
    """The examples that text publishes: each word, its trailing comma, semicolon or full stop left
    out, that holds a dot between 2 letters or digits, as a version tag or a domain does."""
    words = (word.rstrip(",;.") for word in text.split())
    return {word for word in words if re.search(r"[A-Za-z0-9]\.[A-Za-z0-9]", word)}


def verdicts(text):
    """The kinds whose verdict words text holds."""
    return {kind for kind, pattern in VERDICT_WORDS if pattern.search(text)}


def label(text, _candidates=candidates):
    """text as a subtest or a failure may print it: as it is, or as sha256 and its digest.

    A text that gives a candidate, or that is not printable ASCII, is printed only as its digest,
    so a row of a table, a clause, or the name of a case that holds an address, or a control
    character, reaches no output, as a path name that holds a hit is named only by its digest.
    It reads through the real candidates(), never through a wrapper that a recorder installs.
    A lone surrogate, such as os.fsdecode() gives for a byte that is not valid UTF-8, or such as
    a literal of the source can write as an escape, is encoded as surrogatepass encodes it, so
    such a text is named by its digest and raises no error, and no 2 texts share 1 encoding.
    """
    data = text.encode("utf-8", "surrogatepass")
    if text.isascii() and text.isprintable() and not _candidates(data):
        return text
    return "sha256 " + digest(data)


def named_subtest(case, /, **params):
    """The subtest of case named by params, each value an int, None, or a text as label() gives it.

    A value of any other type is named as label() gives its repr(), so the name of a subtest
    holds no candidate and no character that is not printable ASCII.
    """
    named = {}
    for key, value in params.items():
        if value is None or isinstance(value, int):
            named[key] = value
        elif isinstance(value, str):
            named[key] = label(value)
        else:
            named[key] = label(repr(value))
    return case.subTest(**named)


# What a line of drift() names besides its mirror, by the words that the drift claim states for it:
# digests, for a mirror whose section differs, and the category of its error, for a mirror that
# cannot be read. The claim states each, and observe_drift() sees each.
DRIFT_FORMS = (
    ("digests", "section sha256 [0-9a-f]{16}, not the generated sha256 [0-9a-f]{16}"),
    ("the category of its error", "unreadable: [A-Z][A-Z0-9]*"),
)


# The 2 places of NOT_READ that matter to a local run only, each with where it lies: an edit that
# is not staged lies in the working copy, and a stage below the highest in the index.
INDEX_PLACES = (("an edit that is not staged", "the working copy"), ("a stage below the highest", "the index"))
INDEX_SENTENCE = ("Since the scan reads what the index holds, 2 of these places matter to a local run"
                  " only: an edit that is not staged, which lies in the working copy, and a stage below"
                  " the highest, which lies in the index. CI checks out a clean commit and is not"
                  " affected.")


def observe_drift():
    """DENIED when drift() reports each of 2 stale mirrors, and each of 2 missing mirrors, by its
    path and, after it, only what the matching form of DRIFT_FORMS gives."""
    seen = []
    for form, (_, shape) in enumerate(DRIFT_FORMS):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for rel in MIRRORS:
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                if form == 0:
                    (root / rel).write_bytes(("old text\n" + GENERATED_START + "\nold text\n" + GENERATED_END
                                              + "\n").encode("ascii"))
            lines = drift(root)
        pattern = re.compile("(?:" + "|".join(re.escape(rel) for rel in MIRRORS) + "): " + shape)
        seen.append(len(lines) == len(MIRRORS) and all(pattern.fullmatch(line) for line in lines))
    return "DENIED" if all(seen) else "mixed"


def claims():
    """The fixed sentences of the section that state a verdict, by key: (text, kind, observe).

    observe() gives the kind that the scan, or drift(), gives for what the text states, and the
    text holds the verdict words of its kind and of no other; every other fixed text of the
    section holds no verdict word.
    """
    parts = len(CAUGHT_PARTS)
    return {
        "caught": (
            "Spellings that the scan catches, a closed set: outside the exemptions and the allowlisted"
            " lines, the scan catches an address when, and only when, its text holds all {} of these"
            " parts, in any letter case, each pinned by its own subtest of {}, named with the words"
            " below:".format(parts, LABELS["CAUGHT_PARTS"][2]),
            "DENIED",
            lambda: scan_kind([variant.encode("ascii") for _, texts in CAUGHT_PARTS for text, _ in texts
                               for variant in (text, text.upper(), text.lower())])),
        "passing": (
            "Every other spelling of an address passes, whatever its encoding or inserted character."
            " Examples only, not a complete list, of other spellings that pass where they leave those"
            " {} parts incomplete, each pinned by its own subtest of {}, named with the words"
            " below:".format(parts, LABELS["PASSING_SPELLINGS"][2]),
            "ALLOWED",
            lambda: scan_kind([text.encode("utf-8") for _, texts in PASSING_SPELLINGS for text in texts])),
        "residual": (
            "These {} forms that name no address pass it, because a committed pattern that names a"
            " real label would itself publish the label;".format(len(RESIDUAL_TEXT_FORMS)),
            "ALLOWED",
            lambda: scan_kind([text.encode("utf-8") for _, texts in RESIDUAL_TEXT_FORMS for text in texts])),
        "not read": (
            "These {} places are not read, each pinned by the case or cases named in brackets after"
            " it:".format(len(NOT_READ)),
            "ALLOWED",
            lambda: "ALLOWED" if all(seen for _, _, seen, _ in not_read_observations()) else "mixed"),
        "encoded": (
            "An address inside compressed or encoded binary content passes, since the scan neither"
            " decompresses nor decodes, unless that content holds the address as it is; the case {}"
            " pins this with 1 subtest for each of these {} compressions and encodings:"
            " {}.".format(LABELS["ENCODINGS"][2], len(ENCODINGS),
                                                       series(name for name, _ in printed("ENCODINGS"))),
            "ALLOWED",
            lambda: scan_kind([encode(ENCODED_PLAIN) for _, encode in ENCODINGS])),
        "as it is": (
            "The scan still catches content that holds the address as it is, such as the {} lines of"
            " that case before they are compressed or encoded.".format(ENCODED_PLAIN.count(b"\n")),
            "DENIED",
            lambda: scan_kind([ENCODED_LINE, ENCODED_PLAIN])),
        "drift": (
            "and " + DRIFT_CASE + " fails, naming only each file with digests or the category of its"
            " error, when either differs or cannot be read.",
            "DENIED",
            observe_drift),
    }


def render():
    """The generated section: its start marker, the text that the case tables give, its end marker.

    The text names each row of each table, in order, with the case or cases that pin it, and every
    count in it is the length of its table. Each fixed sentence that states a verdict comes from
    claims().
    """
    claim = {key: text for key, (text, _, _) in claims().items()}
    blocks = (
        GENERATED_START,
        paragraph(claim["caught"]),
        bullets(row[0] for row in printed("CAUGHT_PARTS")),
        paragraph(claim["passing"]),
        bullets(row[0] for row in printed("PASSING_SPELLINGS")),
        paragraph("Residual: the scan is limited to the email class, and within it to the closed set"
                  " of spellings above. " + claim["residual"] + " they rest on the rule, on the"
                  " standing line that every QA and drafting brief carries, and on any scan the"
                  " maintainer keeps outside the repository. Each is pinned by its own subtest of {},"
                  " named for the form:".format(LABELS["RESIDUAL_TEXT_FORMS"][2])),
        bullets(row[0] for row in printed("RESIDUAL_TEXT_FORMS")),
        paragraph(claim["not read"]),
        bullets(pinned(printed("NOT_READ"))),
        paragraph(INDEX_SENTENCE + " " + claim["encoded"] + " "
                  + claim["as it is"]),
        paragraph("A surface that is not a file in this tree, such as a pull request title,"
                  " description, or comment, lies outside the input of the scan, so no case pins it,"
                  " and tools/check-pr-text.py carries no identifier pattern today. The digest of a hit"
                  " or of a path name lets a reader who already holds a guess of the address confirm"
                  " the guess; it does not reveal the address. The suite holds a path name back only"
                  " from its own output, and the scan cannot keep a name out of the output of Git or"
                  " any other tool."),
        paragraph("Run as a script, as CI and tools/run_all_checks.sh run it, the suite writes each"
                  " failure message as fixed words or composes it through 1 function, emit(), from a"
                  " member of a fixed enumeration of categories and from fields of 1 digest type. A"
                  " field of that type is 1 of 5 kinds: a sha256 digest, or the word none where a"
                  " mirror holds no section; a number, such as a count, a line number, an exit code of"
                  " Git, or the position of an allowlist entry; the category of an error; the path of"
                  " a mirror or the name of a case; or a repository-relative path that the scan"
                  " passed. A repository-relative path is escaped when its field is made, so every"
                  " character that is not printable is written as an escape. The suite names each"
                  " subtest by parameters that are each a number, None, or a text. A text is written"
                  " as it is when it is printable ASCII and gives no candidate, and otherwise as its"
                  " digest. Output that"
                  " the suite does not compose is not filtered. Such output includes a traceback,"
                  " which holds the absolute path of the suite in the checkout, the lines of source"
                  " that it names, and the message of its exception, which can hold the path of a"
                  " temporary folder. It also includes the values that unittest prints for a"
                  " comparison and a message of the interpreter, the framework, or a tool. It can hold"
                  " any text that the run reads or that its environment gives it, so a checkout path"
                  " or a temporary folder path that holds an address reaches the CI log."),
        paragraph("The category of an error is its errno name, such as ENOENT, or, when the error"
                  " carries no errno that the errno module names, the name of the type of which the"
                  " error is an instance, as on main, such as ReaderError for a subclass of"
                  " ConnectionError of that name that another module defines. A type name can be set"
                  " to any text, so only when that name is not an ASCII identifier, such as 1 set by"
                  " assignment, which can hold an address, or 1 with a letter outside ASCII, is the"
                  " category instead the name of the first type of its method resolution order that"
                  " is OSError or 1 of the {} subclasses of OSError that builtins defines. So, for an"
                  " OSError that a reader of Git raises, git ls-files or git cat-file, the type of the"
                  " error that the rule names is the type of which the error is an instance, and no"
                  " failure line holds a type"
                  " name that is not an ASCII identifier.".format(len(OS_ERRORS) - 1)),
        paragraph("A label that leaked into the history of an older pull request and was removed later"
                  " is held for the maintainer and is out of scope for the rule's enforcement."),
        paragraph("Accepted false failures, each pinned by the case or cases named in brackets after"
                  " it:"),
        bullets(pinned(printed("FALSE_FAILURES"))),
        paragraph("The suite " + SUITE + " renders this section from its case tables. Its module"
                  " docstring and " + PAGE + " each hold the section byte for byte, from its start"
                  " marker to its end marker, " + claim["drift"]),
        paragraph("Run with --check, the suite reports each such file in the same way, and it names"
                  " each case of GeneratedSection whose run does not end in a clean success: a case"
                  " that ends with an assertion failure or an error, a case that is skipped, in whole"
                  " or in a subtest, and a case that is marked as an expected failure, whatever its"
                  " outcome. It reads each outcome that the run records, not only whether the run was"
                  " successful, and exits 1 when it names a case. After a change of a case table"
                  " or of the text of this section, run --write to regenerate both mirrors, and then"
                  " set SECTION_SHA256 to the sha256 that"
                  " test_the_rule_is_main_but_for_1_sentence_that_makes_the_page_section_part_of_it"
                  " names for the new section."),
        paragraph("Run with --write, the suite first reads both mirrors and checks that each is not"
                  " a symbolic link, that it can be read, and that it holds 1 start marker before 1"
                  " end marker. It then checks access through os.access(): write access to each"
                  " mirror, and write and search access to the folder of each. That check is an"
                  " access check only: it makes no file and renames none, so a write can still go"
                  " wrong on a mirror that it reports as writable. Only when both mirrors meet these"
                  " checks does it write the section into each mirror that does not hold it already,"
                  " 1 after the other, the suite source first. Each write puts the new text in a new"
                  " file in the folder of its mirror and then renames that file over the mirror, so"
                  " an OSError in a write leaves that mirror as it was. Such an error does not stop"
                  " the writes after it, and it does not undo a write before it: a later mirror whose"
                  " section differs is still written, and an earlier mirror may already hold the new"
                  " section, so the 2 can be left apart. The suite names the mirror whose write went"
                  " wrong by its path, the words write failed, the file is unchanged, and the category"
                  " of its error. Any other exception in a"
                  " write, such as a KeyboardInterrupt, stops --write where it is raised, with a"
                  " traceback."),
        GENERATED_END,
    )
    return "\n\n".join(blocks)


def section(data):
    """The generated section of the bytes data, from its start marker to the end of its end marker.

    None when data does not hold exactly 1 start marker and exactly 1 end marker, or when the end
    marker comes first.
    """
    start, end = GENERATED_START.encode("ascii"), GENERATED_END.encode("ascii")
    if data.count(start) != 1 or data.count(end) != 1:
        return None
    first, last = data.index(start), data.index(end)
    if last < first:
        return None
    return data[first:last + len(end)]


# A block quote marker or a list marker at the start of a line, with the spaces or tabs before it,
# as CommonMark reads the containers that a line opens or continues.
CONTAINER_MARKER = re.compile(r"[ \t]*(?:>|[-+*](?=[ \t]|$)|[0-9]{1,9}[.)](?=[ \t]|$))")


def page_breaks(text):
    """Each fixed reason why Markdown might not render the generated section of the page text as prose.

    The section itself is render(), whose lines start with no 4 spaces; what can change how it
    renders lies before it. So the start marker must start its line, after a blank line or at
    the start of the page, and no line before it may start a fence or an HTML block: once the
    block quote markers, list markers, spaces, and tabs at its start are left out, no such line
    may start with 3 or more backticks or tildes, or with a less-than sign. That bars, closed or
    not and however deep in a container it lies, every fenced code block and each of the 7 kinds
    of HTML block of CommonMark, a comment, a processing instruction, a declaration, and CDATA
    among them, with no model of where CommonMark ends each; a line that CommonMark does not
    read as such a start, such as a fence whose info string holds a backtick, is barred as well.
    Empty when none applies.
    """
    lines = text.split("\n")
    marked = [index for index, line in enumerate(lines) if GENERATED_START in line]
    if len(marked) != 1:
        return ["the page does not hold 1 start marker"]
    at = marked[0]
    reasons = []
    if not lines[at].startswith(GENERATED_START):
        reasons.append("the start marker does not start its line")
    if at and lines[at - 1].strip():
        reasons.append("the line before the start marker is not blank")
    for line in lines[:at]:
        rest = line
        match = CONTAINER_MARKER.match(rest)
        while match and match.end():
            rest = rest[match.end():]
            match = CONTAINER_MARKER.match(rest)
        rest = rest.lstrip(" \t")
        if re.match(r"`{3,}|~{3,}", rest):
            reason = "a line before the start marker starts a fence"
        elif rest.startswith("<"):
            reason = "a line before the start marker starts an HTML block"
        else:
            continue
        if reason not in reasons:
            reasons.append(reason)
    return reasons


def drift(root):
    """1 line for each mirror at root whose generated section is not render(), naming digests or
    the category of its error only.

    Each line names the repository-relative path and the digest of the section found, or none
    when section() finds none, and the digest of the generated section, so no text of a mirror
    reaches the output; a mirror that cannot be read gives the category of its error.
    """
    want = render().encode("ascii")
    lines = []
    for rel in MIRRORS:
        try:
            data = (root / rel).read_bytes()
        except OSError as error:
            lines.append(emit(Category.MIRROR_UNREADABLE, Digest.fixed(rel), Digest.error(error)))
            continue
        found = section(data)
        if found != want:
            lines.append(emit(Category.MIRROR_STALE, Digest.fixed(rel), Digest.of(found), Digest.of(want)))
    return lines


def replace_file(path, data):
    """Put the bytes data in place of the file at path, or leave that file as it was.

    data is written to a new file in the folder of path, which is given the permission bits of
    path and then renamed over it by os.replace(), so the file at path holds either its old bytes
    or all of data, never part of either. On any exception the new file is removed, where it can
    be, and the exception is raised again.
    """
    out = tempfile.NamedTemporaryFile("wb", prefix="." + path.name + ".", suffix=".tmp", dir=str(path.parent),
                                      delete=False)
    staged = out.name
    try:
        with out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        os.chmod(staged, path.stat().st_mode & 0o7777)
        os.replace(staged, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(staged)
        raise


def write_sections(root):
    """Write render() in place of the generated section of each mirror at root, or write none.

    Every mirror is read, and its section found, before any is written. When a mirror is a
    symbolic link, whose rename would replace the link and leave the file that it points to as it
    was, cannot be read, holds no single pair of markers, or, as os.access() reads it, gives no
    write access or sits in a folder that gives no write and search access, no mirror is written,
    and 1 line names each such mirror by its repository-relative path, with the category of its
    error or a fixed phrase, never its text; else the lines are empty. That access check makes no
    file and renames none, so a mirror that it reports as writable can still fail its write, as
    below. Then each mirror whose
    section is not render() is written, in the order of MIRRORS, by replace_file(), which writes
    the new text to a new file in the folder of the mirror and renames it over the mirror. An
    OSError in a write leaves that mirror as it was, and it does not stop the writes after it, so
    a later mirror whose section is not render() is still written; 1 line names that mirror by
    its path, the words write failed, the file is unchanged, and the category of its error. Any
    other exception is not caught.
    """
    want = render().encode("ascii")
    lines = []
    ready = []
    for rel in MIRRORS:
        path = root / rel
        if path.is_symlink():
            lines.append(emit(Category.WRITE_SYMLINK, Digest.fixed(rel)))
            continue
        try:
            data = path.read_bytes()
        except OSError as error:
            lines.append(emit(Category.WRITE_UNREADABLE, Digest.fixed(rel), Digest.error(error)))
            continue
        found = section(data)
        if found is None:
            lines.append(emit(Category.WRITE_NO_MARKERS, Digest.fixed(rel)))
        elif not os.access(path, os.W_OK):
            lines.append(emit(Category.WRITE_NOT_WRITABLE, Digest.fixed(rel)))
        elif not os.access(path.parent, os.W_OK | os.X_OK):
            lines.append(emit(Category.WRITE_FOLDER_NOT_WRITABLE, Digest.fixed(rel)))
        else:
            ready.append((path, rel, data, found))
    if lines:
        return lines
    for path, rel, data, found in ready:
        if found != want:
            try:
                replace_file(path, data.replace(found, want, 1))
            except OSError as error:
                lines.append(emit(Category.WRITE_FAILED, Digest.fixed(rel), Digest.error(error)))
    return lines


def uncaptured(kwargs):
    """The keyword arguments kwargs of a call of subprocess.run without capture_output, for a fake
    of subprocess.run that passes on the call with capture_output=True itself."""
    return {key: value for key, value in kwargs.items() if key != "capture_output"}


def git_bytes(root, *args):
    """The output of git at root, or None when git fails."""
    done = subprocess.run(["git", "-C", str(root)] + list(args), capture_output=True,
                          stdin=subprocess.DEVNULL)
    return done.stdout if done.returncode == 0 else None


def observed_keys(root, read=(), _hits=hits_in):
    """The keys of NOT_READ for what the repository at root holds and what a scan of it read.

    read is the bytes that each call of hits_in() read during that scan. Each key, and what gives
    it:

    an untracked file: a file that git does not list, outside a submodule, holds a hit; the file
    that a tracked symbolic link points to: that file holds a hit, and the stored target text holds
    none; since a tracked symbolic link is scanned only by its own target text: the scan read the
    target text of a tracked symbolic link and never the bytes of the file that it points to; the
    content of a submodule: the checkout of a submodule holds a file with a hit; the object that a
    submodule entry names: the repository does not hold that object, so a read of it would fail
    as missing, and this key needs no address; an edit of a tracked file that is not staged:
    the working copy of a tracked file holds a hit and its stored blob, which is no stored pointer,
    holds none; each stage of an unmerged entry but the highest that the index holds: a stage below
    the highest holds a hit; the file that a stored pointer names: as an edit that is not staged,
    where the stored blob is a pointer; for a file kept outside Git, for example by Git LFS, whose
    blob is that pointer: the stored blob of a tracked file starts as a Git LFS pointer and is not
    the bytes of its working copy; since the scan reads only that pointer: the scan read that
    pointer and never the bytes of the working copy.

    It reads through the real hits_in(), never through a wrapper that a recorder installs.
    """
    found = set()
    entries = []
    for record in (git_bytes(root, "ls-files", "--stage", "-z") or b"").split(b"\0"):
        if record:
            info, rel = record.split(b"\t", 1)
            mode, name, stage = info.split(b" ")
            entries.append((mode, name.decode("ascii"), int(stage), rel))
    highest = {}
    for _, _, stage, rel in entries:
        highest[rel] = max(highest.get(rel, 0), stage)
    links = [rel for mode, _, _, rel in entries if mode == b"160000"]
    read = [bytes(data) for data in read]
    for mode, name, stage, rel in entries:
        path = root / os.fsdecode(rel)
        stored = git_bytes(root, "cat-file", "blob", name) if mode != b"160000" else None
        if mode == b"160000":
            content = path.is_dir() and any(item.is_file() and _hits(item.read_bytes())
                                            for item in path.rglob("*"))
            if content:
                found.add("the content of a submodule")
            if git_bytes(root, "cat-file", "-e", name) is None:
                found.add("the object that a submodule entry names")
        elif mode == b"120000":
            pointed = path.read_bytes() if path.is_symlink() and path.is_file() else None
            if pointed is not None and _hits(pointed) and not _hits(stored or b""):
                found.add("the file that a tracked symbolic link points to")
            if (path.is_symlink() and stored is not None and stored == os.fsencode(os.readlink(path))
                    and stored in read and (pointed is None or pointed not in read)):
                found.add("since a tracked symbolic link is scanned only by its own target text")
        elif stage < highest[rel]:
            if stored is not None and _hits(stored):
                found.add("each stage of an unmerged entry but the highest that the index holds")
        elif stored is not None and path.is_file() and not path.is_symlink():
            working = path.read_bytes()
            pointer = stored.startswith(LFS_POINTER_START)
            if _hits(working) and not _hits(stored):
                found.add("the file that a stored pointer names" if pointer
                          else "an edit of a tracked file that is not staged")
            if pointer and working != stored:
                found.add("for a file kept outside Git, for example by Git LFS, whose blob is that pointer")
                if stored in read and working not in read:
                    found.add("since the scan reads only that pointer")
    for rel in (git_bytes(root, "ls-files", "--others", "-z") or b"").split(b"\0"):
        path = root / os.fsdecode(rel)
        if rel and not any(rel.startswith(link + b"/") for link in links) and path.is_file():
            if _hits(path.read_bytes()):
                found.add("an untracked file")
    return found


def case_class(name):
    """The class of PatternSelfCheck and FixtureRepository that holds the case name, or None."""
    for cls in (PatternSelfCheck, FixtureRepository):
        if name in unittest.defaultTestLoader.getTestCaseNames(cls):
            return cls
    return None


def outcome(result):
    """How the 1 case whose run the unittest.TestResult result holds ended, from each outcome
    that result records, not from result.wasSuccessful() alone.

    passed when the case ran 1 time and the result holds no failure, no error, no skip, no
    expected failure, and no unexpected success; failed when it ran 1 time and the result holds
    1 or more failures, each an assertion failure, and none of the rest; and None otherwise: a
    case that raises any other exception, in a subtest or not, that is skipped, in whole or in a
    subtest, that is marked as an expected failure, whether it then fails or passes, or that ran
    other than 1 time.
    """
    if (result.testsRun != 1 or result.skipped or result.errors or result.expectedFailures
            or result.unexpectedSuccesses):
        return None
    return "failed" if result.failures else "passed"


def recorded_outcome(name, records):
    """Run the case name with each module function in records wrapped; how it ended.

    records maps the name of a module function to record(real, *args), which calls real and
    records what it observes. The outcome is what outcome() gives for the run, and None for a
    name that is not a case of this suite.
    """
    cls = case_class(name)
    if cls is None:
        return None
    module = sys.modules[__name__]
    result = unittest.TestResult()
    with contextlib.ExitStack() as stack:
        for target, record in records.items():
            real = getattr(module, target)
            stack.enter_context(mock.patch.object(
                module, target, lambda *args, _real=real, _record=record, **kwargs: _record(_real, *args, **kwargs)))
        cls(name).run(result)
    return outcome(result)


def run_recorded(name, records):
    """True when the case name passed, as recorded_outcome() runs it with records."""
    return recorded_outcome(name, records) == "passed"


def not_read_observations():
    """(place, case, observed, keys) for each case of each row of NOT_READ.

    observed is True when the case passes and, in at least 1 of its calls of scan(), the fixture
    and what that scan read give, through observed_keys(), every key of that case in its row, and
    the scan reports no failure. For each key but the object that a submodule entry names, that is
    an address in the place of the row, or what the scan read there. keys is the union of what
    those calls gave.
    """
    observations = []
    for place, cases, keys, _ in NOT_READ:
        for name, wanted in zip(cases, keys):
            seen = []
            given = set()
            reading = []

            def on_hits(real, data, *args, _reading=reading, **kwargs):
                if _reading:
                    _reading[-1].append(bytes(data))
                return real(data, *args, **kwargs)

            def record(real, root, *args, _wanted=wanted, _seen=seen, _given=given, _reading=reading, **kwargs):
                _reading.append([])
                try:
                    result = real(root, *args, **kwargs)
                finally:
                    read = _reading.pop()
                held = observed_keys(root, read)
                _given.update(held)
                _seen.append(set(_wanted) <= held and result[0] == [])
                return result
            passed = run_recorded(name, {"scan": record, "hits_in": on_hits})
            observations.append((place, name, passed and any(seen), given))
    return observations


def fails_altered(name, wanted):
    """True when the case name fails with an assertion failure, and with no error, while each of
    its calls of scan() that observes the keys wanted, as not_read_observations() reads a call,
    and reports no failure, reports 1 failure.

    The added failure is the fixed line of an empty listing. So a case that makes the scan of its
    row but does not check what that scan reports passes and gives False, a case that raises an
    error other than an assertion failure on that report gives False as well, and a case that
    asserts what that scan reports gives True.
    """
    reading = []

    def on_hits(real, data, *args, **kwargs):
        if reading:
            reading[-1].append(bytes(data))
        return real(data, *args, **kwargs)

    def record(real, root, *args, **kwargs):
        reading.append([])
        try:
            result = real(root, *args, **kwargs)
        finally:
            read = reading.pop()
        if set(wanted) <= observed_keys(root, read) and result[0] == []:
            return [emit(Category.LS_FILES_EMPTY)], result[1]
        return result
    return recorded_outcome(name, {"scan": record, "hits_in": on_hits}) == "failed"


def false_failure_samples():
    """(row, index, sample, kind) for each text of each clause of each row of FALSE_FAILURES.

    row is the index of the row, index that of the text in the row, and sample its bytes.
    """
    found = []
    for row, (_, _, clauses) in enumerate(FALSE_FAILURES):
        texts = [(kind, sample) for _, kind, samples, _ in clauses for sample in samples]
        for index, (kind, sample) in enumerate(texts):
            found.append((row, index, sample.encode("utf-8"), kind))
    return found


def whole(part, data):
    """True when the bytes data hold the bytes part with no byte of LOCAL_BYTES right before or
    right after it, so that part is all of the run of those bytes that holds it, never a piece
    of a longer tag, domain, or address."""
    start = data.find(part)
    while start >= 0:
        end = start + len(part)
        if (start == 0 or data[start - 1] not in LOCAL_BYTES) and (end == len(data) or data[end] not in LOCAL_BYTES):
            return True
        start = data.find(part, start + 1)
    return False


def false_failure_examples():
    """(row, example) for each example that a clause of each row of FALSE_FAILURES shows, as bytes."""
    return [(row, part.encode("utf-8")) for row, (_, _, clauses) in enumerate(FALSE_FAILURES)
            for _, _, _, shown in clauses for part in shown]


def false_failure_reads():
    """{case: what of FALSE_FAILURES it observes}, for each case that passes.

    Every case of PatternSelfCheck and FixtureRepository is run with hits_in() and candidates()
    wrapped. A case observes a DENIED sample, the (row, index) pair of that text, when a call of
    hits_in() reads bytes that hold the sample whole, as whole() reads it, and gives a hit, and
    an ALLOWED sample when such a call gives none, or a call of candidates() reads bytes that
    hold it whole and gives no candidate. A case reads a published example, as ("example", row,
    example), when a call of either reads bytes that hold that example whole, whatever it gives.
    So a case that reads a sample or an example only inside a longer run, such as v2.0.0-rc.abc
    for v2.0.0-rc.ab, observes neither. A case that does not pass observes nothing.
    """
    samples = false_failure_samples()
    examples = false_failure_examples()
    reads = {}
    loader = unittest.defaultTestLoader
    for cls in (PatternSelfCheck, FixtureRepository):
        for name in loader.getTestCaseNames(cls):
            seen = set()

            def on_hits(real, data, *args, _seen=seen, **kwargs):
                result = real(data, *args, **kwargs)
                held = bytes(data)
                _seen.update((row, index) for row, index, sample, kind in samples
                             if whole(sample, held) and bool(result) == (kind == "DENIED"))
                _seen.update(("example", row, part) for row, part in examples if whole(part, held))
                return result

            def on_candidates(real, data, *args, _seen=seen, **kwargs):
                result = real(data, *args, **kwargs)
                held = bytes(data)
                if not result:
                    _seen.update((row, index) for row, index, sample, kind in samples
                                 if kind == "ALLOWED" and whole(sample, held))
                _seen.update(("example", row, part) for row, part in examples if whole(part, held))
                return result
            if run_recorded(name, {"hits_in": on_hits, "candidates": on_candidates}):
                reads[name] = seen
    return reads


def fails_inverted(name, row, index):
    """True when the case name fails with an assertion failure, and with no error, while the text
    at index of the row of FALSE_FAILURES whose position is row, alone, gives the opposite of its
    kind.

    The case is run with hits_in() and candidates() wrapped. A call of hits_in() that reads bytes
    that hold that text whole, as whole() reads it, gives no hit when the text is DENIED, and 1
    hit when it is ALLOWED and the call gives no hit; and a call of candidates() that reads bytes
    that hold an ALLOWED text whole, and gives no candidate, gives 1 candidate. Every other text
    of the row gives its own kind. So a case that reads that text but does not check the result
    of that read passes and gives False, even when it checks each other text of its row; a case
    that raises an error other than an assertion failure on that result, such as 1 that takes
    the first hit of the read and discards it, gives False as well; and a case that asserts the
    result gives True.
    """
    samples = [(sample, kind) for at, number, sample, kind in false_failure_samples() if (at, number) == (row, index)]

    def holds(data, kind):
        return any(whole(sample, data) for sample, sample_kind in samples if sample_kind == kind)

    def on_hits(real, data, *args, **kwargs):
        result = real(data, *args, **kwargs)
        held = bytes(data)
        if result and holds(held, "DENIED"):
            return []
        if not result and holds(held, "ALLOWED"):
            return [(1, 0, len(held), "0" * DIGEST_DIGITS)]
        return result

    def on_candidates(real, data, *args, **kwargs):
        result = real(data, *args, **kwargs)
        held = bytes(data)
        if not result and holds(held, "ALLOWED"):
            return [(0, 0, [(0, len(held))])]
        return result
    return recorded_outcome(name, {"hits_in": on_hits, "candidates": on_candidates}) == "failed"


class SubtestRecorder(unittest.TestResult):
    """A result that records the values of each subtest that a case runs, and whether it passed.

    A subtest that raises an error other than an assertion failure is recorded as not passed, as
    one that fails is, and the error is held in errors, as TestResult holds it. read() takes the
    bytes that the case reads; each subtest is given, in reads, what was read since the subtest
    before it ended, so the calls of a case before its first subtest count for that subtest.
    """

    def __init__(self):
        super().__init__()
        self.subtests = []
        self.reads = []
        self.pending = []

    def read(self, data):
        self.pending.append(bytes(data))

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        self.subtests.append((tuple(subtest.params.values()), err is None))
        self.reads.append(self.pending)
        self.pending = []


class PatternSelfCheck(unittest.TestCase):
    """The candidates and each exemption, pinned with examples assembled at run time.

    Each exemption case first asserts that the text gives the candidate it exempts.
    """

    PLACEHOLDER_DOMAIN = PLACEHOLDER_DOMAIN
    # The bytes that the docstring names for each run, spelt out here apart from LOCAL_BYTES and
    # DOMAIN_BYTES, so that a change to either set fails a case.
    DOCUMENTED_DOMAIN_BYTES = frozenset(b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
                                        b"0123456789.-")
    DOCUMENTED_LOCAL_BYTES = DOCUMENTED_DOMAIN_BYTES | frozenset(b"._%+-")

    def byte_texts(self, data):
        return [data[start:end] for start, _, ends in candidates(data) for _, end in ends]

    def texts(self, text):
        return [data.decode("ascii") for data in self.byte_texts(text.encode("ascii"))]

    def digests(self, text):
        return [hit for _, _, _, hit in hits_in(text.encode("ascii"))]

    def test_a_third_party_address_is_caught(self):
        address = caught("worker-label-example", self.PLACEHOLDER_DOMAIN)
        self.assertTrue(self.texts("contact " + address + " today") == [address], "the 2 values differ")
        line = "by " + address
        self.assertTrue(hits_in(("x\n" + line + "\n").encode("ascii"))
                        == [(2, 2, 2 + len(line), sha256_prefix(address.encode("ascii")))], "the 2 values differ")

    def test_the_digest_is_the_first_16_hexadecimal_digits_of_the_sha256(self):
        # A known value pins hashlib and the length apart from both helpers; then the digest of a
        # hit is computed in the case with hashlib directly.
        self.assertTrue(sha256_prefix(b"abc") == "ba7816bf8f01cfea", "the 2 values differ")
        self.assertTrue(digest(b"abc") == "ba7816bf8f01cfea", "the 2 values differ")
        address = caught("worker-label-example", self.PLACEHOLDER_DOMAIN).encode("ascii")
        self.assertTrue(self.digests(address.decode("ascii")) == [hashlib.sha256(address).hexdigest()[:16]],
                        "the 2 values differ")

    def test_each_residual_text_form_gives_no_candidate(self):
        """Each of the 3 forms that name no address and that the residual states pass gives no candidate.

        Each subtest is named for its form, as its row of RESIDUAL_TEXT_FORMS names it, and holds
        every text of that form, each assembled at run time; it fails when any of those texts gives
        a candidate. The control, an address written plainly, is caught.
        """
        self.assertTrue(len(hits_in(caught(EXAMPLE_LOCAL, self.PLACEHOLDER_DOMAIN).encode("ascii"))) == 1,
                        "the 2 values differ")
        for form, texts in RESIDUAL_TEXT_FORMS:
            with named_subtest(self, form=label(form)):
                self.assertTrue([candidates(text.encode("utf-8")) for text in texts] == [[] for _ in texts],
                                "the 2 values differ")

    def test_each_caught_spelling_is_caught(self):
        """Each of the 4 parts of the caught spellings, in its own subtest: every text is caught.

        Each subtest is named as its row of CAUGHT_PARTS names it. Each text gives 1 hit, whose
        longest candidate is the expected address and whose digest is that of the address, so a
        change to what the scan reads for a part fails its subtest.
        """
        for part, texts in CAUGHT_PARTS:
            with named_subtest(self, part=label(part)):
                for text, address in texts:
                    self.assertTrue(text.encode("ascii")[text.index("@")] == 0x40, "the 2 values differ")
                    self.assertTrue(self.texts(text)[-1:] == [address], "the 2 values differ")
                    self.assertTrue(self.digests(text) == [sha256_prefix(address.encode("ascii"))], "the 2 values differ")

    def test_each_example_of_a_spelling_that_passes_gives_no_candidate(self):
        """Each example of a spelling that passes gives no candidate, in its own subtest.

        Each subtest is named for its example, as its row of PASSING_SPELLINGS names it, and holds
        every text of that example; it fails when any of those texts gives a candidate. The
        control, the same address written plainly, is caught.
        """
        self.assertTrue(len(hits_in(caught(EXAMPLE_LOCAL, self.PLACEHOLDER_DOMAIN).encode("ascii"))) == 1,
                        "the 2 values differ")
        for form, texts in PASSING_SPELLINGS:
            with named_subtest(self, form=label(form)):
                self.assertTrue([candidates(text.encode("utf-8")) for text in texts] == [[] for _ in texts],
                                "the 2 values differ")

    def test_compressed_or_encoded_content_gives_no_candidate(self):
        """An address inside compressed or encoded binary content gives no candidate.

        The set, 9 forms, 1 subtest each, the rows of ENCODINGS: zlib, gzip, bz2, and lzma
        compression, and base64, hexadecimal, UTF-16 with a byte order mark, UTF-16 big-endian
        with no byte order mark, and UTF-32 with a byte order mark encoding of 8 lines that each
        hold an address, named zlib, gzip, bz2, lzma, base64, hex, utf-16, utf-16-be, and utf-32,
        in that order. The control: those lines, before they are compressed or encoded, give 8
        hits, and no form holds a line as it is. Content that holds the address as it is, such as
        a block that lzma stores uncompressed when it cannot shrink it, is caught; the lines
        repeat so that each compressor shrinks them.
        """
        self.assertTrue(len(hits_in(ENCODED_PLAIN)) == 8, "the 2 values differ")
        for name, encode in ENCODINGS:
            with named_subtest(self, form=label(name)):
                data = encode(ENCODED_PLAIN)
                self.assertTrue(ENCODED_LINE not in data, "the value is held")
                self.assertTrue(candidates(data) == [], "the 2 values differ")

    def test_an_exempt_candidate_hides_no_other(self):
        # A prefix, an at sign, a dotted local part that ends in a reserved label, a 2nd at sign,
        # and a non-reserved domain: the 2nd at sign gives its own candidate, which is caught.
        address = caught("w." + "example", self.PLACEHOLDER_DOMAIN)
        self.assertTrue(self.digests(address) == [sha256_prefix(address.encode("ascii"))], "the 2 values differ")
        masked = "p" + "@" + address
        self.assertTrue(self.texts(masked) == [caught("p", "w." + "example"), address], "the 2 values differ")
        self.assertTrue(self.digests(masked) == [sha256_prefix(address.encode("ascii"))], "the 2 values differ")
        # The maintainer's address in front of a 2nd at sign hides nothing either.
        behind = MAINTAINER + "@" + self.PLACEHOLDER_DOMAIN
        self.assertTrue(self.texts(behind) == [MAINTAINER, caught("posluns.ca", self.PLACEHOLDER_DOMAIN)],
                        "the 2 values differ")
        self.assertTrue(len(self.digests(behind)) == 1, "the 2 values differ")
        # A reserved last label after the domain hides nothing: the shorter domain is caught.
        plain = caught("worker", self.PLACEHOLDER_DOMAIN)
        suffixed = plain + "." + "example"
        self.assertTrue(self.texts(suffixed) == [plain, suffixed], "the 2 values differ")
        self.assertTrue(self.digests(suffixed) == [sha256_prefix(plain.encode("ascii"))], "the 2 values differ")

    def test_the_maintainer_address_in_any_case_is_exempt(self):
        for text in (MAINTAINER, MAINTAINER.upper(), "Jeff" + "@" + "Posluns.ca"):
            with named_subtest(self, text=text):
                line = "Contact: mailto:" + text + "\n"
                self.assertTrue(self.texts(line) == [text], "the 2 values differ")
                self.assertTrue(hits_in(line.encode("ascii")) == [], "the 2 values differ")

    def test_a_longer_address_at_the_maintainer_domain_is_caught(self):
        for address in (caught("other", "posluns" + "." + "ca"), "worker." + MAINTAINER, "x" + MAINTAINER,
                        MAINTAINER + "x", MAINTAINER + "." + "co"):
            with named_subtest(self, address=address):
                self.assertTrue(address in self.texts(address), "the value is not held")
                self.assertTrue(len(hits_in(address.encode("ascii"))) == 1, "the 2 values differ")

    def test_each_byte_value_extends_the_local_part_only_when_the_docstring_names_it(self):
        # Every byte value between a prefix and the maintainer's address. A byte that the docstring
        # puts in the local part joins the prefix to it, so the longer candidate is caught; any other
        # byte ends the local part, so the candidate is exactly the maintainer's address and exempt.
        for value in range(256):
            text = b"x" + bytes([value]) + MAINTAINER_BYTES
            with named_subtest(self, byte=value):
                if value in self.DOCUMENTED_LOCAL_BYTES:
                    self.assertTrue(self.byte_texts(text) == [text], "the 2 values differ")
                    self.assertTrue(len(hits_in(text)) == 1, "the 2 values differ")
                else:
                    self.assertTrue(hits_in(text) == [], "the 2 values differ")

    def test_each_byte_value_extends_the_domain_run_only_when_the_docstring_names_it(self):
        # Every byte value inside a domain. A byte that the docstring puts in the domain run keeps the
        # run whole, so the candidate is the whole text; any other byte ends the run before its dot.
        for value in range(256):
            text = b"worker" + b"@" + b"h" + bytes([value]) + b"x.com"
            with named_subtest(self, byte=value):
                if value in self.DOCUMENTED_DOMAIN_BYTES:
                    expected = [text]
                elif value == ord("@"):
                    expected = [b"h" + b"@" + b"x.com"]
                else:
                    expected = []
                self.assertTrue(self.byte_texts(text) == expected, "the 2 values differ")
                self.assertTrue(len(hits_in(text)) == len(expected), "the 2 values differ")

    def test_reserved_documentation_domains_are_exempt(self):
        for domain in ("example" + "." + "invalid", "x" + "." + "test", "host" + "." + "example",
                       "example" + "." + "com", "mail.example" + "." + "org", "example" + "." + "net",
                       "X" + "." + "TEST", "Example" + "." + "Com", "Mail.Example" + "." + "Org",
                       "a.EXAMPLE" + "." + "NET", "b.Example" + "." + "com"):
            with named_subtest(self, domain=domain):
                address = caught("fixture", domain)
                self.assertTrue(address in self.texts(address), "the value is not held")
                self.assertTrue(hits_in(address.encode("ascii")) == [], "the 2 values differ")

    def test_a_domain_that_only_contains_a_reserved_name_is_caught(self):
        for domain in ("notexample" + "." + "com", "example.com" + "." + "co", "testing" + "." + "io",
                       "host" + "." + "testing", "host" + "." + "examples", "host" + "." + "invalidx",
                       "host" + "." + "mytest", "host" + "." + "notexample", "host" + "." + "texample"):
            with named_subtest(self, domain=domain):
                address = caught("worker", domain)
                self.assertTrue(address in self.texts(address), "the value is not held")
                self.assertTrue(len(hits_in(address.encode("ascii"))) == 1, "the 2 values differ")

    def test_a_reserved_domain_address_passes_only_when_every_candidate_is_exempt(self):
        # The accepted false failure that the rule states: a whole domain that is reserved, whose
        # run also ends a shorter domain that is not, is caught with the digest of that shorter
        # candidate. A reserved domain whose every shorter domain is reserved as well passes.
        for domain, shorter in (("mail.corp" + "." + "example.com", "mail.corp"),
                                ("host.co" + "." + "test", "host.co")):
            with named_subtest(self, domain=domain):
                address = caught("fixture", domain)
                self.assertTrue(self.texts(address)[-1] == address, "the 2 values differ")
                self.assertTrue(self.digests(address) == [sha256_prefix(caught("fixture", shorter).encode("ascii"))],
                                "the 2 values differ")
        for domain in ("mail.example" + "." + "org", "a.b.example" + "." + "com"):
            with named_subtest(self, domain=domain):
                address = caught("fixture", domain)
                self.assertTrue(self.texts(address)[-1] == address, "the 2 values differ")
                self.assertTrue(hits_in(address.encode("ascii")) == [], "the 2 values differ")

    def test_non_addresses_are_not_matched(self):
        pin = "actions/checkout" + "@" + "v4.4.0"
        commit = "actions/checkout" + "@" + "0123456789abcdef0123456789abcdef01234567"
        for text in (pin, commit, "the maintainer, Jeff Posluns", "a @ b . co", "user" + "@" + "host",
                     "a" + "@" + "b.c", "a" + "@" + ".com", "@" + "host.com", "x" + "@" + "host.c1"):
            with named_subtest(self, text=text):
                self.assertTrue(self.texts(text) == [], "the 2 values differ")

    def test_a_version_tag_is_caught_only_where_a_dot_is_followed_by_2_letters(self):
        # The accepted false failure that the residual states: a domain ends after those letters,
        # whatever follows them, and a tag whose every dot is followed by a digit gives no candidate.
        for tag, domain in (("v1.2.3-alpha.beta.1", "v1.2.3-alpha.beta"), ("v2.0.0-rc.ab", "v2.0.0-rc.ab"),
                            ("v1.2.3.beta", "v1.2.3.beta"), ("v3.0.0-rc.beta2", "v3.0.0-rc.beta")):
            with named_subtest(self, tag=tag):
                pin = "actions/checkout" + "@" + tag
                self.assertTrue(self.texts(pin) == ["checkout" + "@" + domain], "the 2 values differ")
                self.assertTrue(len(hits_in(pin.encode("ascii"))) == 1, "the 2 values differ")
        for tag in ("v1.2.3-rc.1", "v1.0.0-beta.2", "v1.2.3-alpha.1", "v1.10.0-rc.12"):
            with named_subtest(self, tag=tag):
                self.assertTrue(self.texts("actions/checkout" + "@" + tag) == [], "the 2 values differ")

    def test_a_version_tag_passes_where_every_domain_it_ends_is_exempt(self):
        # The exception that the residual states: the letters after a dot form a reserved last
        # label, in any case, or close a reserved documentation domain, so every candidate is
        # exempt. Where 1 domain the tag ends is not exempt, the tag is still caught.
        for tag, domains in (("v1.2.3-pre.test.1", ("v1.2.3-pre.test",)),
                             ("v2.0.0.example", ("v2.0.0.example",)),
                             ("v1.0.0-rc.Invalid", ("v1.0.0-rc.Invalid",)),
                             ("v1.0.0-rc.example.com", ("v1.0.0-rc.example", "v1.0.0-rc.example.com"))):
            with named_subtest(self, tag=tag):
                pin = "actions/checkout" + "@" + tag
                self.assertTrue(self.texts(pin) == ["checkout" + "@" + domain for domain in domains],
                                "the 2 values differ")
                self.assertTrue(hits_in(pin.encode("ascii")) == [], "the 2 values differ")
        caught_part = "checkout" + "@" + "v1.2.3-alpha.test.beta"
        pin = "actions/" + caught_part
        self.assertTrue(self.texts(pin) == ["checkout" + "@" + "v1.2.3-alpha.test", caught_part], "the 2 values differ")
        self.assertTrue(self.digests(pin) == [sha256_prefix(caught_part.encode("ascii"))], "the 2 values differ")

    def test_the_digest_is_that_of_the_longest_candidate_that_is_not_exempt(self):
        # 1 domain run that ends 3 domains: 2 that are not exempt and, after them, a reserved one.
        shorter = caught("worker", "host" + "." + "co")
        longer = shorter + "." + "uk"
        text = longer + "." + "example"
        self.assertTrue(self.texts(text) == [shorter, longer, text], "the 2 values differ")
        self.assertTrue(self.digests(text) == [sha256_prefix(longer.encode("ascii"))], "the 2 values differ")

    def test_long_address_free_text_costs_bounded_work(self):
        # About 150000 bytes each, with no candidate: a run with no at sign, a long local part
        # before a long dotted domain run, many at signs, and many dots. A search that retries the
        # local part from every byte takes many seconds on the first.
        for data in (b"a" * 150000, b"a" * 75000 + b"@" + b"a.1" * 25000, (b"a.b" + b"@") * 37500,
                     b"x" + b"@" + b"a1." * 50000):
            with named_subtest(self, size=len(data), head=data[:8]):
                began = time.monotonic()
                self.assertTrue(hits_in(data) == [], "the 2 values differ")
                self.assertTrue((time.monotonic() - began) < 2.0, "the value is not less")

    def test_this_source_holds_no_matchable_text(self):
        self.assertTrue(candidates(Path(__file__).read_bytes()) == [], "the 2 values differ")


class FixtureRepository(unittest.TestCase):
    """The scan on a temporary repository: a hit, the allowlist, and every fail-closed path."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "repo"
        self.root.mkdir()
        self.git("init", "-q")

    def git(self, *args):
        env = dict(os.environ, GIT_CEILING_DIRECTORIES=self.tmp.name)
        subprocess.run(["git", "-C", str(self.root)] + list(args), check=True, capture_output=True,
                       stdin=subprocess.DEVNULL, env=env)

    def git_out(self, *args, data=b""):
        """The output of git at the fixture, its last line feed removed, with data as its input."""
        env = dict(os.environ, GIT_CEILING_DIRECTORIES=self.tmp.name)
        return subprocess.run(["git", "-C", str(self.root)] + list(args), check=True, capture_output=True,
                              input=data, env=env).stdout.decode("ascii").strip()

    def add(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        self.git("add", "--", rel)

    def add_entry(self, mode, object_name, rel):
        """An index entry for rel that names object_name, with no file behind it."""
        self.git("update-index", "--add", "--cacheinfo", "{},{},{}".format(mode, object_name, rel))

    def missing_object(self):
        """The object name of a blob that the repository does not hold."""
        return self.git_out("hash-object", "--stdin", data=b"never written\n")

    def tree_object(self):
        """The object name of an empty tree, written to the repository."""
        return self.git_out("mktree")

    def test_a_clean_repository_passes(self):
        text = "Contact: mailto:" + MAINTAINER + "\n" + caught("t", "x" + "." + "invalid") + "\n"
        self.assertTrue(len(candidates(text.encode("ascii"))) == 2, "the 2 values differ")
        self.add("a.txt", text)
        self.assertTrue(scan(self.root, {}) == ([], 1), "the 2 values differ")

    def test_a_planted_address_fails_naming_path_line_and_digest_only(self):
        address = caught("worker-label-example", "placeholder-mail" + "." + "com")
        self.add("docs/note.md", "first\nsecond " + address + "\n")
        failures, _ = scan(self.root, {})
        self.assertTrue(failures == ["docs/note.md:2: email-shaped text, sha256 "
                                   + sha256_prefix(address.encode("ascii"))], "the 2 values differ")
        self.assertTrue("worker-label-example" not in failures[0], "the value is held")
        self.assertTrue("second" not in failures[0], "the value is held")

    def test_a_masked_address_fails(self):
        address = caught("w." + "example", "placeholder-mail" + "." + "com")
        self.add("m.txt", "p" + "@" + address + "\n")
        failures, _ = scan(self.root, {})
        self.assertTrue(failures == ["m.txt:1: email-shaped text, sha256 " + sha256_prefix(address.encode("ascii"))],
                        "the 2 values differ")

    def test_an_address_in_a_path_name_fails_naming_the_path_by_its_digest_only(self):
        # A regular file whose name and content each hold an address, and a symbolic link whose name
        # holds 1: each failure names its path by the digest of the path name, never the name. The
        # link is read as its own target text, which holds no address.
        address = caught("worker-label-example", "placeholder-mail" + "." + "com")
        rel = "docs/" + address + ".md"
        link = "to-" + address
        self.add(rel, "first\nsecond " + address + "\n")
        os.symlink("docs", self.root / link)
        self.git("add", "--", link)
        failures, read = scan(self.root, {})
        self.assertTrue(read == 2, "the 2 values differ")
        named = "path sha256 " + sha256_prefix(rel.encode("ascii"))
        self.assertTrue(failures == [
        named + ": email-shaped text in the path name, sha256 " + sha256_prefix((address + ".md").encode("ascii")),
        named + ":2: email-shaped text, sha256 " + sha256_prefix(address.encode("ascii")),
        "path sha256 " + sha256_prefix(link.encode("ascii")) + ": email-shaped text in the path name, sha256 "
        + sha256_prefix(link.encode("ascii"))], "the 2 values differ")
        for failure in failures:
            self.assertTrue("worker-label-example" not in failure, "the value is held")
            self.assertTrue("placeholder-mail" not in failure, "the value is held")

    def test_an_address_in_a_folder_name_names_every_failure_of_the_path_by_its_digest(self):
        # The address in the first folder of 1 path and in a middle folder of another, never in the
        # last component: each failure, a stale entry included, names its path by its digest.
        address = caught("worker-label-example", "placeholder-mail" + "." + "com")
        first = address + "/note.md"
        middle = "docs/" + address + "/deep/note.md"
        for rel in (first, middle):
            self.add(rel, "first\nsecond " + address + "\n")
        failures, read = scan(self.root, {first: ("gone",)})
        self.assertTrue(read == 2, "the 2 values differ")
        hit = sha256_prefix(address.encode("ascii"))
        expected = []
        for rel in (middle, first):
            named = "path sha256 " + sha256_prefix(rel.encode("ascii"))
            expected += [named + ": email-shaped text in the path name, sha256 " + hit,
                         named + ":2: email-shaped text, sha256 " + hit]
        expected.append("path sha256 " + sha256_prefix(first.encode("ascii"))
                        + ": stale allowlist entry 1, no line that holds a hit, sha256 " + sha256_prefix(b"gone"))
        self.assertTrue(failures == expected, "the 2 values differ")
        for failure in failures:
            self.assertTrue("worker-label-example" not in failure, "the value is held")
            self.assertTrue("placeholder-mail" not in failure, "the value is held")

    def test_a_submodule_whose_name_holds_an_address_fails_unread_naming_its_digest(self):
        # A submodule entry with no checkout behind it: its name is scanned, and it is not read.
        address = caught("worker", "placeholder-mail" + "." + "com")
        sub = "mods/" + address
        self.add("real.txt", "text\n")
        self.git("update-index", "--add", "--cacheinfo", "160000," + "1" * 40 + "," + sub)
        self.assertTrue(scan(self.root, {}) == (["path sha256 " + sha256_prefix(sub.encode("ascii"))
                                               + ": email-shaped text in the path name, sha256 "
                                               + sha256_prefix(address.encode("ascii"))], 1), "the 2 values differ")

    def test_a_path_name_with_a_space_or_a_byte_outside_ascii_is_read_and_scanned(self):
        # Names that git quotes, or that hold a separator, when it lists paths without -z. Each
        # file is read, and a name that holds an address is named only by its digest. A file
        # system that refuses a name that is not valid UTF-8, as on macOS, drops the 2 such names.
        raw = os.fsdecode(b"raw\xff.txt")
        try:
            (self.root / raw).write_bytes(b"")
            (self.root / raw).unlink()
            raw_names = True
        except OSError:
            raw_names = False
        clean = ("with space.txt", "tab\tname.txt", "line\nfeed.txt", "double\"quote.txt",
                 "back\\slash.txt", "caf" + chr(233) + ".txt") + ((raw,) if raw_names else ())
        for rel in clean:
            self.add(rel, "text\n")
        self.assertTrue(scan(self.root, {}) == ([], len(clean)), "the 2 values differ")
        address = caught("worker-label-example", "placeholder-mail" + "." + "com")
        hit = sha256_prefix(address.encode("ascii"))
        marked = (("my notes/" + address + " copy.md", hit),
                  ("caf" + chr(233) + "/" + address + "/x.md", hit))
        if raw_names:
            marked += ((os.fsdecode(b"raw\xff/") + address + "/x.md", hit),)
        for rel, _ in marked:
            self.add(rel, "x " + address + "\n")
        failures, read = scan(self.root, {})
        self.assertTrue(read == (len(clean) + len(marked)), "the 2 values differ")
        expected = []
        for rel, name_hit in sorted(marked):
            named = "path sha256 " + sha256_prefix(os.fsencode(rel))
            expected += [named + ": email-shaped text in the path name, sha256 " + name_hit,
                         named + ":1: email-shaped text, sha256 " + hit]
        self.assertTrue(failures == expected, "the 2 values differ")
        for failure in failures:
            self.assertTrue("placeholder-mail" not in failure, "the value is held")
            self.assertTrue(failure.isascii(), "the condition does not hold")

    def address_folder(self):
        """A new folder in the temporary folder whose name is an address assembled at run time."""
        folder = Path(self.tmp.name) / caught("worker-label-example", "placeholder-mail" + "." + "com")
        folder.mkdir()
        return folder

    def check_no_address(self, failures):
        for failure in failures:
            self.assertTrue("worker-label-example" not in failure, "the value is held")
            self.assertTrue("placeholder-mail" not in failure, "the value is held")

    def test_an_unreadable_blob_is_named_by_a_fixed_category_only(self):
        # Entries whose stored object is missing or is no blob, 1 of them at a path that holds an
        # address: each failure holds the fixed category only, and names that path by its digest.
        rel = caught("worker", "placeholder-mail" + "." + "com")
        named = "path sha256 " + sha256_prefix(rel.encode("ascii"))
        self.add_entry("100644", self.missing_object(), rel)
        self.add_entry("100644", self.missing_object(), "plain.txt")
        self.add_entry("100644", self.tree_object(), "tree.txt")
        self.assertTrue(scan(self.root, {}) == ([
        "plain.txt: unreadable: missing",
        "tree.txt: unreadable: not a blob",
        named + ": email-shaped text in the path name, sha256 " + sha256_prefix(rel.encode("ascii")),
        named + ": unreadable: missing"], 0), "the 2 values differ")

    def test_a_blob_read_that_fails_names_only_its_exit_code_or_errno_name_or_error_type(self):
        # A git cat-file that fails with a diagnostic that holds an address, and start errors whose
        # text holds it: each failure is the exit code alone, or the errno name, or, when the error
        # has no errno, or has 1 that the errno table does not name, the name of its own type, as
        # on main, so 2 subclasses of ConnectionError that this case defines are named by their
        # own names, and 1 whose name is no ASCII identifier is named ConnectionError.
        # The listing before it runs as usual.
        self.add("a.txt", "text\n")
        program = str(self.address_folder() / "no-such-git")
        self.assertTrue((1 << 20) not in errno.errorcode, "the value is held")
        run = subprocess.run
        for error, text in ((subprocess.CalledProcessError(128, [GIT], output=b"", stderr=program.encode()),
                             "exit 128"),
                            (OSError(errno.EACCES, "denied for " + program, program),
                             "git could not be started: EACCES"),
                            (OSError(program), "git could not be started: OSError"),
                            (OSError(1 << 20, "no errno name for " + program, program),
                             "git could not be started: OSError")):
            with named_subtest(self, text=text, errno=getattr(error, "errno", None)):
                def blob_read_fails(args, **kwargs):
                    if "cat-file" in args:
                        raise error
                    return run(args, capture_output=True, **uncaptured(kwargs))
                with mock.patch.object(subprocess, "run", side_effect=blob_read_fails):
                    failures, read = scan(self.root, {})
                self.assertTrue((failures, read) == (["git cat-file failed: " + text], 0), "the 2 values differ")
        for label, error, name in self.subclass_errors(program):
            with named_subtest(self, subclass=label):
                def subclass_read_fails(args, **kwargs):
                    if "cat-file" in args:
                        raise error
                    return run(args, capture_output=True, **uncaptured(kwargs))
                with mock.patch.object(subprocess, "run", side_effect=subclass_read_fails):
                    failures, read = scan(self.root, {})
                self.assertTrue((failures, read) == (["git cat-file failed: git could not be started: " + name], 0),
                                "the 2 values differ")

    @staticmethod
    def subclass_errors(program):
        """3 errors of subclasses of ConnectionError, as another module could define them, each
        with an errno that the errno module does not name and a text that holds program, each with
        a label for its subtest and the name that its failure must give: 1 whose type has a name of
        its own, named by that name, as on main; 1 whose type is named TimeoutError, a name of
        OS_ERRORS that is not in its method resolution order, named TimeoutError, as on main; and
        1 whose type name was set to text that holds program, which is no ASCII identifier, named
        ConnectionError, the first type of that order that OS_ERRORS holds."""
        own = type("ReaderError", (ConnectionError,), {})
        renamed = type("TimeoutError", (ConnectionError,), {})
        unnamed = type("Unnamed", (ConnectionError,), {})
        unnamed.__name__ = "named for " + program
        return tuple((label, kind(1 << 20, "no errno name for " + program, program), name)
                     for label, kind, name in (("ReaderError", own, "ReaderError"),
                                               ("TimeoutError", renamed, "TimeoutError"),
                                               ("a name that is no identifier", unnamed, "ConnectionError")))

    def test_a_failed_listing_names_only_its_exit_code(self):
        # A real git that fails in a folder whose path holds an address, so that its diagnostic
        # holds the address, and a git whose given diagnostic holds it: each failure is the exit
        # code alone.
        missing = self.address_folder() / "missing-folder"
        stderr = subprocess.run([GIT, "-C", str(missing), "ls-files"], capture_output=True,
                                stdin=subprocess.DEVNULL).stderr
        self.assertTrue(b"placeholder-mail" in stderr, "the value is not held")
        failures, read = scan(missing, {})
        self.assertTrue(read == 0, "the 2 values differ")
        self.assertTrue(len(failures) == 1, "the 2 values differ")
        self.assertTrue(re.search(r"\Agit ls-files failed: exit [0-9]+\Z", failures[0]) is not None,
                        "the text does not match")
        self.check_no_address(failures)
        error = subprocess.CalledProcessError(128, [GIT], output=b"", stderr=stderr)
        with mock.patch.object(subprocess, "run", side_effect=error):
            self.assertTrue(scan(self.root, {}) == (["git ls-files failed: exit 128"], 0), "the 2 values differ")

    def test_a_git_that_cannot_start_names_only_its_errno_name_or_error_type(self):
        # A real program path that holds an address, then start errors whose text holds it: each
        # failure is the errno name, or, when the error has no errno, or has 1 that the errno table
        # does not name, the name of its own type, as on main, so 2 subclasses of ConnectionError
        # that this case defines are named by their own names, and 1 whose name is no ASCII
        # identifier is named ConnectionError.
        self.add("a.txt", "text\n")
        program = str(self.address_folder() / "no-such-git")
        failures, read = scan(self.root, {}, git=program)
        self.assertTrue((failures, read) == (["git ls-files failed: git could not be started: ENOENT"], 0),
                        "the 2 values differ")
        self.assertTrue((1 << 20) not in errno.errorcode, "the value is held")
        for error, text in ((OSError(errno.EACCES, "denied for " + program, program), "EACCES"),
                            (OSError(program), "OSError"),
                            (OSError(1 << 20, "no errno name for " + program, program), "OSError")):
            with named_subtest(self, text=text, errno=error.errno):
                self.assertTrue("placeholder-mail" in str(error), "the value is not held")
                with mock.patch.object(subprocess, "run", side_effect=error):
                    failures, read = scan(self.root, {})
                self.assertTrue((failures, read) == (["git ls-files failed: git could not be started: " + text], 0),
                                "the 2 values differ")
        for label, error, name in self.subclass_errors(program):
            with named_subtest(self, subclass=label):
                self.assertTrue("placeholder-mail" in str(error), "the value is not held")
                with mock.patch.object(subprocess, "run", side_effect=error):
                    failures, read = scan(self.root, {})
                self.assertTrue((failures, read) == (["git ls-files failed: git could not be started: " + name], 0),
                                "the 2 values differ")

    def test_an_empty_listing_names_no_path(self):
        # An empty repository whose path holds an address: the failure names no path.
        repo = self.address_folder() / "repo"
        repo.mkdir()
        subprocess.run([GIT, "-C", str(repo), "init", "-q"], check=True, capture_output=True,
                       stdin=subprocess.DEVNULL, env=dict(os.environ, GIT_CEILING_DIRECTORIES=self.tmp.name))
        self.assertTrue(scan(repo, {}) == (["git ls-files listed no file"], 0), "the 2 values differ")

    def test_an_unreadable_file_or_stale_entry_of_such_a_path_names_only_its_digest(self):
        rel = caught("worker", "placeholder-mail" + "." + "com")
        named = "path sha256 " + sha256_prefix(rel.encode("ascii"))
        self.add_entry("100644", self.missing_object(), rel)
        failures, _ = scan(self.root, {rel: ("gone",)})
        self.assertTrue(len(failures) == 3, "the 2 values differ")
        self.assertTrue(failures[0] == (named + ": email-shaped text in the path name, sha256 "
                        + sha256_prefix(rel.encode("ascii"))), "the 2 values differ")
        self.assertTrue(failures[1] == (named + ": unreadable: missing"), "the 2 values differ")
        self.assertTrue(failures[2] == (named + ": stale allowlist entry 1, no line that holds a hit, sha256 "
                        + sha256_prefix(b"gone")), "the 2 values differ")
        for failure in failures:
            self.assertTrue("placeholder-mail" not in failure, "the value is held")

    def test_an_allowlisted_line_passes_and_a_stale_entry_fails(self):
        # The line is this case's own, so that the row of FALSE_FAILURES that names this case
        # reads a text that no other case reads.
        line = "url https://" + caught("user", "project" + "." + "ai") + "/reviewed"
        self.assertTrue(len(hits_in(line.encode("ascii"))) == 1, "the 2 values differ")
        self.add("t.py", line + "\n")
        self.assertTrue(scan(self.root, {"t.py": (line,)}) == ([], 1), "the 2 values differ")
        moved = line + " moved"
        failures, _ = scan(self.root, {"t.py": (moved,)})
        self.assertTrue(len(failures) == 2, "the 2 values differ")
        self.assertTrue(failures[0].startswith("t.py:1: email-shaped text, sha256 "), "the condition does not hold")
        self.assertTrue(failures[1] == ("t.py: stale allowlist entry 1, no line that holds a hit, sha256 "
                        + sha256_prefix(moved.encode("ascii"))), "the 2 values differ")

    def test_an_allowlist_entry_covers_only_its_exact_line(self):
        line = "url https://" + caught("user", "project" + "." + "ai") + "/a"
        longer = line + " " + caught("worker-label-example", "placeholder-mail" + "." + "com")
        self.add("t.py", line + "\n" + longer + "\n" + " " + line + "\n")
        failures, _ = scan(self.root, {"t.py": (line,)})
        self.assertTrue(len(failures) == 3, "the 2 values differ")
        self.assertTrue([failure.split(" ")[0] for failure in failures] == ["t.py:2:", "t.py:2:", "t.py:3:"],
                        "the 2 values differ")

    def test_an_empty_allowlist_passes_no_hit(self):
        line = "url https://" + caught("user", "project" + "." + "ai") + "/a"
        self.add("t.py", line + "\n")
        for allowlist in ({}, {"t.py": ()}):
            with named_subtest(self, allowlist=allowlist):
                failures, _ = scan(self.root, allowlist)
                self.assertTrue(len(failures) == 1, "the 2 values differ")

    def test_an_allowlist_entry_applies_only_to_its_own_file(self):
        # The same line in 2 files, with an entry for 1 of them: the line in the other file fails.
        address = caught("user", "project" + "." + "ai")
        line = "url https://" + address + "/a"
        self.add("t.py", line + "\n")
        self.add("u.py", line + "\n")
        self.assertTrue(scan(self.root, {"t.py": (line,)})
                        == (["u.py:1: email-shaped text, sha256 " + sha256_prefix(address.encode("ascii"))], 2),
                        "the 2 values differ")

    def test_an_allowlist_entry_whose_line_holds_no_hit_is_stale(self):
        # 3 lines, each present exactly as an entry: 1 with no at sign, 1 whose only candidate is
        # exempt, and 1 that holds a hit. Only the last entry is used; the 2 others are stale.
        plain = "url https://project.ai/a"
        exempt_only = "url https://" + caught("user", "example" + "." + "com") + "/a"
        held = "url https://" + caught("user", "project" + "." + "ai") + "/a"
        self.assertTrue(len(candidates(exempt_only.encode("ascii"))) == 1, "the 2 values differ")
        self.assertTrue(hits_in(exempt_only.encode("ascii")) == [], "the 2 values differ")
        self.add("t.py", plain + "\n" + exempt_only + "\n" + held + "\n")
        self.assertTrue(scan(self.root, {"t.py": (plain, exempt_only, held)}) == ([
        "t.py: stale allowlist entry 1, no line that holds a hit, sha256 "
        + sha256_prefix(plain.encode("ascii")),
        "t.py: stale allowlist entry 2, no line that holds a hit, sha256 "
        + sha256_prefix(exempt_only.encode("ascii"))], 1), "the 2 values differ")

    def test_a_missing_stored_blob_fails_naming_it(self):
        self.add_entry("100644", self.missing_object(), "gone.txt")
        self.assertTrue(scan(self.root, {}) == (["gone.txt: unreadable: missing"], 0), "the 2 values differ")

    def test_a_stored_object_that_is_no_blob_fails_naming_it(self):
        self.add_entry("100644", self.tree_object(), "odd.txt")
        self.assertTrue(scan(self.root, {}) == (["odd.txt: unreadable: not a blob"], 0), "the 2 values differ")

    def listing_reply(self, reply):
        """A patch of subprocess.run under which git ls-files gives reply as its output.

        Every other call runs as usual.
        """
        run = subprocess.run

        def reply_with(args, **kwargs):
            if "ls-files" in args:
                return subprocess.CompletedProcess(args, 0, stdout=reply, stderr=b"")
            return run(args, capture_output=True, **uncaptured(kwargs))
        return mock.patch.object(subprocess, "run", side_effect=reply_with)

    def test_each_malformed_listing_gives_unexpected_reply(self):
        """Each malformation of a reply of git ls-files gives unexpected reply, never an error.

        Each subtest feeds tracked_files() 1 reply and names the malformation that it holds: an
        entry with too few fields, with 1 field, or with too many fields; an empty field; a byte
        outside ASCII in the mode or in the object name; a mode with a digit that is not octal, a
        mode that is not 6 digits long, an object name with a letter that is not lowercase
        hexadecimal, an object name that is not 40 or 64 digits long, or a stage other than 0, 1,
        2, or 3; a stray separator, a tab in place of a space or a NUL inside an entry; an entry
        with no tab, an empty entry, or an empty path; a listing that no NUL ends; and a path
        name that os.fsdecode() cannot decode, as on Windows, whose decoder refuses a byte that is
        not valid UTF-8. Each expects the fixed word unexpected reply from tracked_files() and the
        fixed failure line from scan(), and fails when its reply gives a listing or raises an
        error. Each guard of tracked_files() has a subtest that only that guard turns away: a
        mode of 5 octal digits, and an object name of 41 lowercase hexadecimal digits, pin the 2
        length guards. The control: a well-formed reply, whose path names hold a space, a tab, a
        letter outside ASCII, and a byte that is not valid UTF-8, gives its entries.
        """
        short, long = b"a" * 40, b"b" * 64
        good = (b"100644 " + short + b" 0\tdocs/a b\tc.txt\0" + b"120000 " + long + b" 0\tl\xc3\xa9\0"
                + b"100644 " + short + b" 0\traw\xff.txt\0")
        with self.listing_reply(good):
            self.assertTrue(tracked_files(self.root) == [
            ("docs/a b\tc.txt", "100644", short.decode("ascii")),
            ("l" + chr(0xE9), "120000", long.decode("ascii")),
            (os.fsdecode(b"raw\xff.txt"), "100644", short.decode("ascii"))], "the 2 values differ")

        def strict(data):
            return data.decode("utf-8", "surrogatepass")
        for malformation, reply, decode in (
                ("an entry with too few fields", b"100644 " + short + b"\tp.txt\0", None),
                ("an entry with 1 field", b"100644\tp.txt\0", None),
                ("an entry with too many fields", b"100644 " + short + b" 0 x\tp.txt\0", None),
                ("an empty field", b"100644  " + short + b" 0\tp.txt\0", None),
                ("a mode with a byte outside ASCII", b"1006\xc3\xa9 " + short + b" 0\tp.txt\0", None),
                ("an object name with a byte outside ASCII",
                 b"100644 " + b"a" * 38 + b"\xc3\xa9 0\tp.txt\0", None),
                ("a mode with a digit that is not octal", b"100648 " + short + b" 0\tp.txt\0", None),
                ("a mode that is not 6 digits long", b"10064 " + short + b" 0\tp.txt\0", None),
                ("an object name with a letter that is not lowercase hexadecimal",
                 b"100644 " + b"A" * 40 + b" 0\tp.txt\0", None),
                ("an object name that is not 40 or 64 digits long",
                 b"100644 " + b"a" * 41 + b" 0\tp.txt\0", None),
                ("a stage other than 0, 1, 2, or 3", b"100644 " + short + b" 4\tp.txt\0", None),
                ("a stray separator, a tab in place of a space", b"100644\t" + short + b" 0\tp.txt\0", None),
                ("a stray separator, a NUL inside an entry", b"100644 " + short + b" 0\tp\0.txt\0", None),
                ("an entry with no tab", b"100644 " + short + b" 0 p.txt\0", None),
                ("an empty entry", b"100644 " + short + b" 0\tp.txt\0\0", None),
                ("an empty path", b"100644 " + short + b" 0\t\0", None),
                ("a listing that no NUL ends", b"100644 " + short + b" 0\tp.txt", None),
                ("a path name that os.fsdecode() cannot decode, as on Windows",
                 b"100644 " + short + b" 0\traw\xff.txt\0", strict)):
            with named_subtest(self, malformation=malformation):
                decoder = mock.patch.object(os, "fsdecode", side_effect=decode or os.fsdecode)
                with self.listing_reply(reply), decoder:
                    self.assertTrue(tracked_files(self.root) == "unexpected reply", "the 2 values differ")
                    self.assertTrue(scan(self.root, {}) == (["git ls-files gave an unexpected reply"], 0),
                                    "the 2 values differ")

    def batch_reply(self, reply):
        """A patch of subprocess.run under which git cat-file --batch gives reply as its output.

        Every other call runs as usual, so a listing before it reads the fixture.
        """
        run = subprocess.run

        def reply_with(args, **kwargs):
            if "cat-file" in args:
                return subprocess.CompletedProcess(args, 0, stdout=reply, stderr=b"")
            return run(args, capture_output=True, **uncaptured(kwargs))
        return mock.patch.object(subprocess, "run", side_effect=reply_with)

    def test_each_malformed_or_short_batch_reply_gives_unexpected_reply(self):
        """Each way that a reply of git cat-file fails to answer for an object gives unexpected reply.

        Each subtest feeds stored_blobs() 1 reply for 2 objects, first and second, and names the
        fail-closed path that it takes: a reply that ends before an object is answered, a header
        that names another object, a header with too many fields, an empty field or a stray
        separator among them, or too few fields, a header of 2 fields other than missing, a
        header whose type is empty, holds a byte outside ASCII, or is no type of object that git
        names, a size that is no number, digits outside ASCII among them, a size with more digits
        than Python will convert to an integer, and a body that is cut short or that no line feed
        ends. Each fails when its path gives bytes, an empty clean blob among them, not a blob,
        or raises an error, in place of unexpected reply. A reply that does not answer stops the
        read, so every later object gives unexpected reply too; a header of 2 fields does not.
        """
        first, second, other = "1" * 40, "2" * 40, "3" * 40
        answered = first.encode("ascii") + b" blob 5\ntext\n\n"
        for path, reply, expected in (
                ("a reply that ends before an object is answered", answered,
                 {first: b"text\n", second: "unexpected reply"}),
                ("an empty reply", b"", {first: "unexpected reply", second: "unexpected reply"}),
                ("a header that names another object", answered + other.encode("ascii") + b" blob 5\ntext\n\n",
                 {first: b"text\n", second: "unexpected reply"}),
                ("a header with too many fields", answered + second.encode("ascii") + b" blob 5 x\ntext\n\n",
                 {first: b"text\n", second: "unexpected reply"}),
                ("a header with too few fields", answered + second.encode("ascii") + b"\n",
                 {first: b"text\n", second: "unexpected reply"}),
                ("a header with an empty field", answered + second.encode("ascii") + b"  blob 5\ntext\n\n",
                 {first: b"text\n", second: "unexpected reply"}),
                ("a header with a stray separator", answered + second.encode("ascii") + b" blob 5 \ntext\n\n",
                 {first: b"text\n", second: "unexpected reply"}),
                ("a size of digits outside ASCII",
                 answered + second.encode("ascii") + b" blob " + chr(0x665).encode("utf-8") + b"\ntext\n\n",
                 {first: b"text\n", second: "unexpected reply"}),
                ("a header of 2 fields other than missing",
                 first.encode("ascii") + b" ambiguous\n" + second.encode("ascii") + b" blob 5\ntext\n\n",
                 {first: "unexpected reply", second: b"text\n"}),
                ("a header whose type is empty", answered + second.encode("ascii") + b"  5\ntext\n\n",
                 {first: b"text\n", second: "unexpected reply"}),
                ("a header whose type holds a byte outside ASCII",
                 answered + second.encode("ascii") + b" bl" + chr(0xF6).encode("utf-8") + b"b 5\ntext\n\n",
                 {first: b"text\n", second: "unexpected reply"}),
                ("a header whose type is no type of object that git names",
                 answered + second.encode("ascii") + b" object 5\ntext\n\n",
                 {first: b"text\n", second: "unexpected reply"}),
                ("a size that is no number", answered + second.encode("ascii") + b" blob x\n\n",
                 {first: b"text\n", second: "unexpected reply"}),
                ("a size with more digits than Python will convert to an integer",
                 first.encode("ascii") + b" blob " + b"1" * 4301 + b"\ntext\n\n"
                 + second.encode("ascii") + b" blob 5\ntext\n\n",
                 {first: "unexpected reply", second: "unexpected reply"}),
                ("a body that is cut short", answered + second.encode("ascii") + b" blob 50\ntext\n",
                 {first: b"text\n", second: "unexpected reply"}),
                ("a body that no line feed ends", answered + second.encode("ascii") + b" blob 4\ntextX",
                 {first: b"text\n", second: "unexpected reply"}),
                ("every object after a reply that does not answer",
                 first.encode("ascii") + b" blob x\n\n" + second.encode("ascii") + b" blob 5\ntext\n\n",
                 {first: "unexpected reply", second: "unexpected reply"})):
            with named_subtest(self, path=path):
                with self.batch_reply(reply):
                    self.assertTrue(stored_blobs(self.root, [first, second]) == expected, "the 2 values differ")

    def test_an_error_inside_a_reader_gives_the_fixed_line_of_its_step(self):
        """scan() turns an error that a reader raises while it reads a reply into 1 fixed line.

        Each subtest names a step, git ls-files or git cat-file, and gives that step a reply that
        raises an arbitrary error, of a type that no reader names, as soon as the reader reads
        it; the text of the error holds an address assembled at run time. Each expects the fixed
        line of that step and fails when the error leaves scan() or when its text reaches the
        line.
        """
        self.add("a.txt", "text\n")
        text = "unforeseen for " + caught("worker-label-example", "placeholder-mail" + "." + "com")

        class Unforeseen(Exception):
            pass

        class RaisingReply:
            """A reply that raises Unforeseen whenever a reader reads it."""

            def __bool__(self):
                raise Unforeseen(text)

            def __getattr__(self, name):
                raise Unforeseen(text)

        run = subprocess.run
        for step in ("ls-files", "cat-file"):
            with named_subtest(self, step=step):
                def reply_with(args, **kwargs):
                    if step in args:
                        return subprocess.CompletedProcess(args, 0, stdout=RaisingReply(), stderr=b"")
                    return run(args, capture_output=True, **uncaptured(kwargs))
                with mock.patch.object(subprocess, "run", side_effect=reply_with):
                    failures, read = scan(self.root, {})
                self.assertTrue((failures, read) == (["git " + step + " gave an unexpected reply"], 0),
                                "the 2 values differ")
                self.check_no_address(failures)

    def test_a_short_batch_reply_fails_naming_the_file_it_leaves_unanswered(self):
        # A reply that answers for the first blob only: the second file fails as unexpected reply,
        # and is not read as an empty clean blob.
        self.add("a.txt", "text\n")
        self.add("b.txt", "more\n")
        name = self.git_out("rev-parse", ":a.txt")
        with self.batch_reply(name.encode("ascii") + b" blob 5\ntext\n\n"):
            self.assertTrue(scan(self.root, {}) == (["b.txt: unreadable: unexpected reply"], 1), "the 2 values differ")

    def test_a_replace_ref_does_not_change_what_is_scanned(self):
        """A stored blob that holds an address fails though a replace ref names a clean blob for it.

        The control: git cat-file with replace objects on gives the clean text for that blob. The
        scan turns them off, so it reads the blob that the index names, the 1 that git publishes.
        """
        line, hit = self.address_line()
        self.add("note.txt", line.decode("ascii"))
        stored = self.git_out("rev-parse", ":note.txt")
        clean = self.git_out("hash-object", "-w", "--stdin", data=b"text\n")
        self.git("replace", stored, clean)
        self.assertTrue(self.git_out("cat-file", "blob", stored) == "text", "the 2 values differ")
        self.assertTrue(scan(self.root, {}) == (["note.txt:1: email-shaped text, sha256 " + hit], 1),
                        "the 2 values differ")

    def test_a_failed_git_call_fails(self):
        # A folder that does not exist, so git -C fails wherever the temporary folder lies.
        failures, read = scan(Path(self.tmp.name) / "missing-folder", {})
        self.assertTrue(read == 0, "the 2 values differ")
        self.assertTrue(len(failures) == 1, "the 2 values differ")
        self.assertTrue(failures[0].startswith("git ls-files failed: exit "), "the condition does not hold")

    def test_a_git_that_cannot_start_fails(self):
        # A clean repository, so only the missing program can make the scan fail.
        self.add("a.txt", "text\n")
        self.assertTrue(scan(self.root, {}) == ([], 1), "the 2 values differ")
        failures, read = scan(self.root, {}, git=str(Path(self.tmp.name) / "no-such-git"))
        self.assertTrue(read == 0, "the 2 values differ")
        self.assertTrue(len(failures) == 1, "the 2 values differ")
        self.assertTrue(failures[0].startswith("git ls-files failed: git could not be started: "),
                        "the condition does not hold")

    def test_an_empty_listing_fails(self):
        failures, _ = scan(self.root, {})
        self.assertTrue(len(failures) == 1, "the 2 values differ")
        self.assertTrue(failures[0].startswith("git ls-files listed no file"), "the condition does not hold")

    def test_a_symbolic_link_is_read_as_its_own_target_text(self):
        # A link whose target text holds no address passes, and its blob is read.
        self.add("real.txt", "text\n")
        os.symlink("real.txt", self.root / "link.txt")
        self.git("add", "--", "link.txt")
        self.assertTrue(scan(self.root, {}) == ([], 2), "the 2 values differ")

    def test_a_symbolic_link_whose_own_target_text_holds_an_address_fails(self):
        # The target text is the stored blob of the link; the file it names does not exist, so a
        # scan that follows the link instead reads nothing there.
        address = caught("worker-label-example", "placeholder-mail" + "." + "com")
        os.symlink(address, self.root / "link.txt")
        self.git("add", "--", "link.txt")
        self.assertTrue(not (self.root / "link.txt").exists(), "the condition holds")
        self.assertTrue(scan(self.root, {}) == (["link.txt:1: email-shaped text, sha256 "
                                               + sha256_prefix(address.encode("ascii"))], 1), "the 2 values differ")

    def test_a_working_tree_encoding_file_whose_blob_holds_an_address_fails(self):
        """A file that git turns into UTF-16LE in the working copy is scanned as its stored blob.

        The attribute working-tree-encoding makes git store the file as UTF-8 and write it out
        as UTF-16LE, so the working copy gives no candidate while the blob, which git publishes,
        holds the address as it is.
        """
        line, hit = self.address_line()
        self.add(".gitattributes", "enc.txt text working-tree-encoding=UTF-16LE\n")
        working = line.decode("ascii").encode("utf-16-le")
        (self.root / "enc.txt").write_bytes(working)
        self.git("add", "--", "enc.txt")
        self.assertTrue(candidates((self.root / "enc.txt").read_bytes()) == [], "the 2 values differ")
        self.assertTrue((self.git_out("cat-file", "blob", ":enc.txt").encode("ascii") + b"\n") == line,
                        "the 2 values differ")
        self.assertTrue(scan(self.root, {}) == (["enc.txt:1: email-shaped text, sha256 " + hit], 2), "the 2 values differ")

    def test_the_state_of_the_working_copy_does_not_change_what_is_scanned(self):
        """A stored blob that holds an address fails whatever the working copy holds at its path.

        The working copy is rewritten without the address, then removed, then replaced by a
        folder; the index is left as it is, so each scan reads the same blob.
        """
        line, hit = self.address_line()
        self.add("note.txt", line.decode("ascii"))
        expected = (["note.txt:1: email-shaped text, sha256 " + hit], 1)
        self.assertTrue(scan(self.root, {}) == expected, "the 2 values differ")
        path = self.root / "note.txt"
        path.write_bytes(b"text\n")
        self.assertTrue(scan(self.root, {}) == expected, "the 2 values differ")
        path.unlink()
        self.assertTrue(scan(self.root, {}) == expected, "the 2 values differ")
        path.mkdir()
        self.assertTrue(scan(self.root, {}) == expected, "the 2 values differ")

    def test_a_submodule_is_not_read(self):
        # A submodule entry with no checkout behind it, which a read would report as missing.
        self.add("real.txt", "text\n")
        self.git("update-index", "--add", "--cacheinfo", "160000," + "1" * 40 + ",sub")
        self.assertTrue(scan(self.root, {}) == ([], 1), "the 2 values differ")

    def address_line(self):
        """A line that holds an address assembled at run time, and the expected digest of its hit."""
        address = caught("worker-label-example", "placeholder-mail" + "." + "com")
        line = ("x " + address + "\n").encode("ascii")
        self.assertTrue(len(hits_in(line)) == 1, "the 2 values differ")
        return line, sha256_prefix(address.encode("ascii"))

    def test_an_untracked_file_is_not_read(self):
        """An address-bearing file that git does not list passes; the control: once added, it fails."""
        line, hit = self.address_line()
        self.add("tracked.txt", "text\n")
        (self.root / "untracked.txt").write_bytes(line)
        self.assertTrue(scan(self.root, {}) == ([], 1), "the 2 values differ")
        self.git("add", "--", "untracked.txt")
        self.assertTrue(scan(self.root, {}) == (["untracked.txt:1: email-shaped text, sha256 " + hit], 2),
                        "the 2 values differ")

    def test_an_edit_of_a_tracked_file_that_is_not_staged_is_not_read(self):
        """An address in an edit of a tracked file that is not staged passes; the control: staged, it fails."""
        line, hit = self.address_line()
        self.add("note.txt", "text\n")
        (self.root / "note.txt").write_bytes(line)
        self.assertTrue(scan(self.root, {}) == ([], 1), "the 2 values differ")
        self.git("add", "--", "note.txt")
        self.assertTrue(scan(self.root, {}) == (["note.txt:1: email-shaped text, sha256 " + hit], 1),
                        "the 2 values differ")

    def test_each_stage_of_an_unmerged_entry_but_the_highest_is_not_read(self):
        """An unmerged entry is read only as the highest stage that the index holds for its path.

        Stages 1 and 2 hold an address and stage 3 holds none: the scan passes. The control: with
        the address in stage 3 as well, it fails.
        """
        line, hit = self.address_line()
        held = self.git_out("hash-object", "-w", "--stdin", data=line)
        clean = self.git_out("hash-object", "-w", "--stdin", data=b"text\n")

        def unmerged(third):
            info = "".join("100644 {} {}\tnote.txt\n".format(name, stage)
                           for stage, name in ((1, held), (2, held), (3, third)))
            self.git_out("update-index", "--index-info", data=info.encode("ascii"))
            self.assertTrue(len(self.git_out("ls-files", "--stage").splitlines()) == 3, "the 2 values differ")
        unmerged(clean)
        self.assertTrue(scan(self.root, {}) == ([], 1), "the 2 values differ")
        unmerged(held)
        self.assertTrue(scan(self.root, {}) == (["note.txt:1: email-shaped text, sha256 " + hit], 1),
                        "the 2 values differ")

    def test_the_file_that_a_tracked_symbolic_link_points_to_is_not_read(self):
        """A tracked link to an address-bearing file outside the repository passes.

        The link is read as its own target text, a path that holds no address. The control: the
        same file, tracked in the repository, fails.
        """
        line, hit = self.address_line()
        target = Path(self.tmp.name) / "outside.txt"
        target.write_bytes(line)
        self.add("real.txt", "text\n")
        os.symlink(str(target), self.root / "link.txt")
        self.git("add", "--", "link.txt")
        self.assertTrue(scan(self.root, {}) == ([], 2), "the 2 values differ")
        self.add("copy.txt", line.decode("ascii"))
        self.assertTrue(scan(self.root, {}) == (["copy.txt:1: email-shaped text, sha256 " + hit], 3),
                        "the 2 values differ")

    def test_a_file_kept_outside_git_is_scanned_only_as_its_stored_pointer(self):
        """A file whose blob is a pointer, as Git LFS stores it, is scanned as that pointer.

        The pointer is staged and the working copy then holds the address, as a checkout that
        fetches the file would; the scan passes. The control: the same text, staged, fails.
        """
        line, hit = self.address_line()
        pointer = ("version https://git-lfs.github.com/spec/v1\noid sha256:" + hashlib.sha256(line).hexdigest()
                   + "\nsize {}\n".format(len(line)))
        self.add("big.bin", pointer)
        (self.root / "big.bin").write_bytes(line)
        self.assertTrue(scan(self.root, {}) == ([], 1), "the 2 values differ")
        self.git("add", "--", "big.bin")
        self.assertTrue(scan(self.root, {}) == (["big.bin:1: email-shaped text, sha256 " + hit], 1), "the 2 values differ")

    def test_the_content_of_a_submodule_is_not_read(self):
        """A submodule whose checkout holds an address-bearing file passes.

        The control: the same file, tracked in the repository, fails.
        """
        line, hit = self.address_line()
        self.add("real.txt", "text\n")
        (self.root / "sub").mkdir()
        (self.root / "sub" / "note.txt").write_bytes(line)
        self.git("update-index", "--add", "--cacheinfo", "160000," + "1" * 40 + ",sub")
        self.assertTrue(scan(self.root, {}) == ([], 1), "the 2 values differ")
        self.add("copy.txt", line.decode("ascii"))
        self.assertTrue(scan(self.root, {}) == (["copy.txt:1: email-shaped text, sha256 " + hit], 2),
                        "the 2 values differ")

    def red_tree_run(self, root, allowlist):
        """(failures, read, output) of the tree case run on root, as unittest.main() runs it."""
        failures, read = scan(root, allowlist)
        stream = io.StringIO()
        tree_case = unittest.defaultTestLoader.loadTestsFromTestCase(NoWorkerIdentifiersInTree)
        with mock.patch.dict(globals(), {"ROOT": root, "ALLOWLIST": allowlist}):
            result = unittest.TextTestRunner(stream=stream, verbosity=0).run(tree_case)
        self.assertTrue((result.testsRun, len(result.failures), len(result.errors)) == (1, 1, 0),
                        "the tree case does not fail 1 time")
        return failures, read, stream.getvalue()

    def check_composed_output(self, failures, read, output, token):
        """The output holds the count line, then every failure, each a whole line that composed()
        reads as a line of 1 of SCAN_CATEGORIES, and no token and no character of RAW_CONTROLS."""
        lines = output.split("\n")
        head = "AssertionError: {} failure(s) in {} files read:".format(len(failures), read)
        self.assertTrue(head in lines, "the output does not hold the count line of the report")
        start = lines.index(head) + 1
        self.assertTrue(lines[start:start + len(failures)] == failures,
                        "a failure is not a whole line of the output, in order")
        self.assertTrue(all(composed(failure, SCAN_CATEGORIES) for failure in failures),
                        "a failure line is not a line that scan() composes")
        raw = sorted({"0x{:02x}".format(ord(char)) for char in output if char in self.RAW_CONTROLS})
        self.assertTrue(raw == [], "raw control characters in the output")
        self.assertTrue(not (token in output), "the output holds the planted address")
        self.check_no_address(lines)

    def test_a_red_tree_case_prints_every_failure_in_full(self):
        """The tree case, run as unittest.main() runs it, prints each failure in full as a composed line.

        The address of this case holds a random token made for each run. The repository holds 40
        files whose content holds it, a file whose path name holds it, a file whose path name
        holds a line feed and the escape byte of a terminal escape sequence and whose content holds
        it, a file whose path name holds a bidirectional override, a character above U+009F that is
        not printable, and whose content holds it, and an entry whose stored blob is missing, and
        the allowlist holds a stale entry: more failures than unittest shows in a diff, so a list
        comparison would shorten them. The output of the run must hold the count line and, right
        after it, every failure that the scan returns, in order, each as a whole line that
        composed() reads as a line of 1 of SCAN_CATEGORIES, the line of the missing blob among
        them, and no raw control character and no token. composed() must not read the line of the
        bidirectional override with that character raw as a composed line. Then the tree case is
        run with its root at a folder that does not exist, inside a folder whose name is the
        address, so that git ls-files fails: its output must hold the fixed line of that failure in
        the same way, and neither the token nor the path of that root.
        """
        token = secrets.token_hex(16)
        address = caught("worker-" + token, PLACEHOLDER_DOMAIN)
        line = "x " + address + "\n"
        hit = sha256_prefix(address.encode("ascii"))
        for index in range(40):
            self.add("f{:02d}.txt".format(index), line)
        self.add("notes/" + address + "/x.md", "text\n")
        self.add("line" + "\n" + "feed" + "\x1b[2K" + ".txt", line)
        self.add("bidi" + chr(0x202E) + "txt.md", line)
        self.add_entry("100644", self.missing_object(), "gone.txt")
        allowlist = {"stale.txt": ("a line that is gone",)}
        failures, read, output = self.red_tree_run(self.root, allowlist)
        self.assertTrue((len(failures), read) == (45, 43), "the 2 values differ")
        self.assertTrue(len(repr(failures)) > unittest.TestCase.maxDiff, "the value is not greater")
        self.assertTrue("line" + "\\x0a" + "feed" + "\\x1b[2K" + ".txt:1: email-shaped text, sha256 " + hit in failures,
                        "the path whose name holds control characters is not escaped")
        self.assertTrue("bidi" + "\\u202e" + "txt.md:1: email-shaped text, sha256 " + hit in failures,
                        "the path whose name holds a bidirectional override is not escaped")
        self.assertTrue("gone.txt: unreadable: missing" in failures, "the missing blob is not named")
        self.assertTrue(not composed("bidi" + chr(0x202E) + "txt.md:1: email-shaped text, sha256 " + hit,
                                     SCAN_CATEGORIES),
                        "composed() reads a path with a raw character that is not printable")
        self.check_composed_output(failures, read, output, token)
        folder = Path(self.tmp.name) / address
        folder.mkdir()
        failures, read, output = self.red_tree_run(folder / "missing", {})
        self.assertTrue(len(failures) == 1 and failures[0].startswith("git ls-files failed: "),
                        "the scan of a root that does not exist does not fail at git ls-files")
        self.check_composed_output(failures, read, output, token)
        self.assertTrue(not (str(folder) in output), "the output holds the path of the root")

    # The control characters that must never reach the output raw: every character below 0x20
    # but the line feed that ends each output line, 0x7f, and the 8-bit controls 0x80 to 0x9f,
    # among them the 8-bit control sequence introducer that starts a terminal escape sequence.
    RAW_CONTROLS = frozenset(chr(value) for value in list(range(0x20)) + list(range(0x7F, 0xA0))) - {"\n"}

    def check_tree_output_escapes(self, names):
        """The tree case, run on 1 file for each path in names, prints each failure as 1 line.

        names holds (path, the escaped text that names it in a failure). Each file holds a hit, so
        each path is named in a failure. The output must hold each failure as a whole line, and no
        character of RAW_CONTROLS and no address.
        """
        line, hit = self.address_line()
        for rel, _ in names:
            self.add(rel, line.decode("ascii"))
        failures, read = scan(self.root, {})
        self.assertTrue((failures, read)
                        == ([shown + ":1: email-shaped text, sha256 " + hit for _, shown in sorted(names)], len(names)),
                        "the 2 values differ")
        _, _, output = self.red_tree_run(self.root, {})
        raw = sorted({"0x{:02x}".format(ord(char)) for char in output if char in self.RAW_CONTROLS})
        self.assertTrue(raw == [], "raw control characters in the output")
        lines = output.split("\n")
        self.assertTrue("AssertionError: {} failure(s) in {} files read:".format(len(names), len(names)) in lines,
                        "the value is not held")
        dropped = [failure for failure in failures if failure not in lines]
        self.assertTrue(len(dropped) == 0, "a failure is not a whole line of the output")
        self.check_no_address(lines)

    def test_a_line_feed_in_a_path_name_is_escaped_in_the_output(self):
        self.check_tree_output_escapes([("line" + "\n" + "feed.txt", "line" + "\\x0a" + "feed.txt")])

    def test_a_carriage_return_in_a_path_name_is_escaped_in_the_output(self):
        self.check_tree_output_escapes([("carriage" + "\r" + "return.txt",
                                          "carriage" + "\\x0d" + "return.txt")])

    def test_a_terminal_escape_sequence_in_a_path_name_is_escaped_in_the_output(self):
        # Cursor up 1 line and erase it, once with the escape byte and once with the 8-bit
        # control sequence introducer, each of which would hide an earlier failure line on screen.
        self.check_tree_output_escapes([
            ("erase" + "\x1b[1A\x1b[2K" + "line.txt", "erase" + "\\x1b[1A\\x1b[2K" + "line.txt"),
            ("csi" + "\x9b1A\x9b2K" + "line.txt", "csi" + "\\u009b1A\\u009b2K" + "line.txt")])

    def test_a_backslash_in_a_path_name_is_escaped_in_the_output(self):
        # A name that holds the 4 characters \x0a and a name that holds a line feed: with the
        # backslash escaped, the 2 names give 2 texts.
        self.check_tree_output_escapes([
            ("text" + "\\" + "x0afeed.txt", "text" + "\\x5c" + "x0afeed.txt"),
            ("text" + "\n" + "feed.txt", "text" + "\\x0a" + "feed.txt")])

    def test_a_byte_that_is_not_valid_utf_8_in_a_path_name_is_escaped_in_the_output(self):
        # os.fsdecode() gives the byte 0xff as a surrogate, which is written as \xff, the byte. A
        # file system that refuses a name that is not valid UTF-8, as on macOS, skips this case.
        rel = os.fsdecode(b"raw" + b"\xff" + b".txt")
        try:
            (self.root / rel).write_bytes(b"")
            (self.root / rel).unlink()
        except OSError:
            self.skipTest("the file system refuses a name that is not valid UTF-8")
        self.check_tree_output_escapes([(rel, "raw" + "\\xff" + ".txt")])

    def test_a_bidirectional_override_in_a_path_name_is_escaped_in_the_output(self):
        # A character at U+00A0 or above that is not printable: the right-to-left override,
        # which would show the rest of the failure line reversed on screen.
        self.check_tree_output_escapes([("bidi" + chr(0x202E) + "txt.md", "bidi" + "\\u202e" + "txt.md")])

    def test_an_astral_character_that_is_not_printable_in_a_path_name_is_escaped_in_the_output(self):
        # A character above U+FFFF that is not printable: a tag character, which a terminal
        # shows as nothing.
        self.check_tree_output_escapes([("tag" + chr(0xE0041) + "name.txt", "tag" + "\\U000e0041" + "name.txt")])

    def test_a_delete_character_in_a_path_name_is_escaped_as_a_byte_in_the_output(self):
        # DEL, 0x7f, is not printable and lies below 0x80, so it is written as \x7f, the byte, not
        # by the code point form of a character at 0x80 or above.
        self.check_tree_output_escapes([("del" + chr(0x7F) + "name.txt", "del" + "\\x7f" + "name.txt")])

    def test_a_printable_character_outside_ascii_in_a_path_name_stays_raw_in_the_output(self):
        # A printable letter outside ASCII, in the Latin-1 range and above it, and a printable
        # character above U+FFFF: each stays as it is, and only what is not printable is escaped.
        rel = "caf" + chr(0xE9) + "-" + chr(0x540D) + "-" + chr(0x1D400) + ".txt"
        self.assertTrue(rel.isprintable(), "the condition does not hold")
        self.check_tree_output_escapes([(rel, rel)])


@path_texts_reused()
def tree_report(failures, read):
    """The message of a red tree case: a count, then every failure in full, 1 to a line.

    Each failure is 1 line of printable text, since scan() names each path by printable_path()
    or by a digest. The count line comes from emit(), and each failure must be a Line that emit()
    composed and that still holds what emit() composed, as well_formed() reads it, else TypeError
    is raised. The text of each path field is made again 1 time for each path, as
    path_texts_reused() gives it, not 1 time for each line that names the path.
    """
    if not all(well_formed(failure) for failure in failures):
        raise TypeError("tree_report() takes only lines that emit() composed")
    return "\n".join([emit(Category.TREE_COUNT, Digest.number(len(failures)), Digest.number(read))] + failures)


def docstring_drift():
    """1 line, digests only, when the module docstring as Python loaded it does not hold render()."""
    found = section(globals()["__doc__"].encode("utf-8"))
    want = render().encode("ascii")
    if found == want:
        return []
    return [emit(Category.DOCSTRING_STALE, Digest.of(found), Digest.of(want))]


def mirror_report(mirrors, loaded):
    """The message of a red drift case: a count, then each line of drift() and docstring_drift().

    The count line comes from emit(), and each line must be a Line that emit() composed and that
    still holds what emit() composed, as well_formed() reads it, else TypeError is raised.
    """
    lines = mirrors + loaded
    if not all(well_formed(line) for line in lines):
        raise TypeError("mirror_report() takes only lines that emit() composed")
    return "\n".join([emit(Category.MIRROR_COUNT, Digest.number(len(lines)))] + lines)


def formatted_run(test):
    """(result, output) of the case test run in process with a plain unittest.TestResult.

    output is the formatted failure text that the result holds: the name of each failed case or
    subtest, then its traceback and message as unittest formats them, so it holds what a run
    through unittest.main() prints for those failures.
    """
    result = unittest.TestResult()
    test.run(result)
    return result, "\n".join(str(failed) + "\n" + text for failed, text in result.failures + result.errors)


class NoWorkerIdentifiersInTree(unittest.TestCase):
    """Every tracked file of this repository holds no hit outside the allowlist.

    A red run prints every failure through tree_report(), never through a list comparison,
    which unittest shortens when it is long.
    """

    def test_every_tracked_file(self):
        failures, read = scan(ROOT, ALLOWLIST)
        if failures:
            self.fail(tree_report(failures, read))
        self.assertTrue(read > 0, "the scan read no file")


class GeneratedSection(unittest.TestCase):
    """The generated section, its 2 mirrors, its case tables, and the pointers of the rule and the workflow.

    Each assertion of these cases fails with fixed words, digests, or a report of mirror_report(),
    and each subtest is named through named_subtest(), so a failure names no text of a file or of
    the section.
    """

    def test_each_mirror_holds_the_generated_section(self):
        """The module docstring and the page each hold render() byte for byte between the markers.

        The source of this suite and the page are read as bytes, and the docstring as Python
        loaded it; a red run names each file with digests or the category of its error only, so no
        text of a mirror reaches the output. The docstring also states that every other spelling
        passes.
        """
        mirrors = drift(ROOT)
        loaded = docstring_drift()
        if mirrors or loaded:
            self.fail(mirror_report(mirrors, loaded))
        doc = globals()["__doc__"]
        self.assertTrue("Every other spelling of an address passes, whatever its encoding or inserted"
                        " character." in " ".join(doc.split()),
                        "the loaded module docstring does not state that every other spelling passes")

    def test_each_table_row_is_a_subtest_or_names_a_case_and_each_table_has_a_label(self):
        """Each table has a label, and each row is a subtest that passes or names cases that exist.

        A table that a case runs is run here under a recorder: its subtests must be its rows, in
        order and each 1 time, and each must pass, so a subtest cannot appear or vanish while the
        section stays. Each row holds 1 or more texts, and its subtest must read each of them
        through candidates(), so a row with no text, or a row whose subtest reads another row's
        texts, fails. Run again 1 time for each distinct text of the rows, with candidates()
        giving the wrong result for that text alone, the subtest of each row that holds it must
        fail with an assertion failure, every other subtest must pass, and the run must raise no
        error, so a subtest that reads its texts but checks the result for only some of them, or
        that meets the wrong result with an error, fails. Each row of ENCODINGS must give
        ENCODED_PLAIN back through the decoder that its name names, and through no other, so a row
        whose name and encoder differ fails. A case that is skipped counts as not run, never as a
        confirmation.
        Each case that a row names is a test of this suite. The cases of every class of this suite
        whose name says that a place is not read are exactly the cases that the rows of NOT_READ
        name.
        """
        self.assertTrue(sorted(TABLES) == sorted(LABELS), "the tables and the labels differ")
        loader = unittest.defaultTestLoader
        cases = set(loader.getTestCaseNames(PatternSelfCheck)) | set(loader.getTestCaseNames(FixtureRepository))
        every = {case for value in globals().values()
                 if isinstance(value, type) and issubclass(value, unittest.TestCase)
                 for case in loader.getTestCaseNames(value)}
        module = sys.modules[__name__]
        for name, (kind, residual, case) in sorted(LABELS.items()):
            with named_subtest(self, table=label(name)):
                rows = [row[0] for row in TABLES[name]]
                self.assertTrue(len(rows) == len(set(rows)), "a row is named twice")
                self.assertTrue(rows and all(rows), "a table or a row has no name")
                if case is None:
                    for number, row in enumerate(TABLES[name], 1):
                        with named_subtest(self, row=number):
                            self.assertTrue(row[1] and set(row[1]) <= cases,
                                            "the row names a case that is not a case of this suite")
                    continue
                self.assertTrue(case in cases, "the label names a case that is not a case of this suite")
                recorder = SubtestRecorder()
                real = candidates
                with mock.patch.object(module, "candidates", lambda data: (recorder.read(data), real(data))[1]):
                    PatternSelfCheck(case).run(recorder)
                self.assertTrue((recorder.testsRun, len(recorder.skipped)) == (1, 0), "the case is not run 1 time")
                self.assertTrue(recorder.wasSuccessful(), "the case does not pass")
                self.assertTrue(recorder.subtests == [((label(row),), True) for row in rows],
                                "the subtests of the case are not the rows of its table, in order")
                for number, (row, read) in enumerate(zip(TABLES[name], recorder.reads), 1):
                    texts = self.row_texts(name, row)
                    with named_subtest(self, row=number):
                        self.assertTrue(texts and all(texts), "the row holds no text")
                        self.assertTrue(all(text in read for text in texts),
                                        "the subtest of the row does not read the texts of its row")
                # The case again, 1 time for each distinct text of the rows, with candidates()
                # giving the wrong result for that text alone, no candidate where the label is
                # DENIED and 1 where it is ALLOWED, and its real result for any other bytes, so
                # that the checks of the case outside its subtests still hold: the subtest of each
                # row that holds the text must fail with an assertion failure and every other
                # subtest must pass, with no error in the run, so a subtest that reads its texts
                # but checks the result for only some of them, or that meets a wrong result with
                # an error in place of an assertion failure, fails this case.
                given = [] if kind == "DENIED" else [(0, 0, [(0, 0)])]
                texts = [self.row_texts(name, row) for row in TABLES[name]]
                missed = []
                for wrong in sorted({text for each in texts for text in each}):
                    inverted = SubtestRecorder()
                    with mock.patch.object(module, "candidates",
                                           lambda data, wrong=wrong: list(given) if bytes(data) == wrong else real(data)):
                        PatternSelfCheck(case).run(inverted)
                    if (inverted.subtests != [((label(row),), wrong not in each) for row, each in zip(rows, texts)]
                            or inverted.errors or inverted.skipped or inverted.testsRun != 1):
                        missed.append(wrong)
                self.assertTrue(not missed,
                                "a subtest of the case passes when the scan gives the wrong result for 1 text of its row")
        decoders = self.decoders()
        for number, (name, encode) in enumerate(ENCODINGS, 1):
            with named_subtest(self, table="ENCODINGS", row=number):
                self.assertTrue(name in decoders, "the row names no known encoding")
                data = encode(ENCODED_PLAIN)
                self.assertTrue([other for other in sorted(decoders) if self.decoded(decoders[other], data)] == [name],
                                "the row is not the encoding that its name names")
        for number, (place, pins, keys, parts) in enumerate(NOT_READ, 1):
            with named_subtest(self, table="NOT_READ", row=number):
                self.assertTrue(len(pins) == len(keys), "the row does not give 1 set of keys for each case")
                self.assertTrue(place == ", ".join(parts) and keys[0][0] == parts[0],
                                "the first key of the row is not its place")
                self.assertTrue(set(parts) <= {key for each in keys for key in each},
                                "a part of the place is a key that no case of the row gives")
        named = sorted(case for _, pins, _, _ in NOT_READ for case in pins)
        self.assertTrue(sorted(case for case in every if any(word in case for word in NOT_READ_NAME_WORDS)) == named,
                        "the cases that pin a place that is not read are not the cases that NOT_READ names")

    def decoders(self):
        """The decoder for each name that ENCODINGS may give a row, apart from the encoders of its rows."""
        def utf(codec, marks):
            return lambda data: data.decode(codec).encode("ascii") if data.startswith(marks) else None
        return {
            "zlib": zlib.decompress,
            "gzip": gzip.decompress,
            "bz2": bz2.decompress,
            "lzma": lambda data: lzma.decompress(data, format=lzma.FORMAT_XZ),
            "base64": lambda data: base64.b64decode(data, validate=True),
            "hex": lambda data: bytes.fromhex(data.decode("ascii")),
            "utf-16": utf("utf-16", (b"\xff\xfe", b"\xfe\xff")),
            "utf-16-be": lambda data: data.decode("utf-16-be").encode("ascii"),
            "utf-32": utf("utf-32", (b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff")),
        }

    def decoded(self, decoder, data):
        """True when decoder gives ENCODED_PLAIN back from data."""
        try:
            return decoder(data) == ENCODED_PLAIN
        except Exception:
            return False

    def row_texts(self, name, row):
        """The bytes that the scan reads for 1 row of a table that a case runs."""
        if name == "CAUGHT_PARTS":
            return [text.encode("ascii") for text, _ in row[1]]
        if name == "ENCODINGS":
            return [row[1](ENCODED_PLAIN)]
        return [text.encode("utf-8") for text in row[1]]

    def test_each_label_kind_is_what_the_scan_gives_for_each_row(self):
        """The kind of each table that a case runs is what the scan gives for every text of each row.

        DENIED: each text gives a hit; ALLOWED: no text gives a candidate. A table whose rows name
        their own cases is observed through those cases by
        test_each_row_that_names_cases_is_what_those_cases_observe. Each kind must be 1 of KINDS,
        and a red run names the table and the row number only.
        """
        for name, (kind, _, case) in sorted(LABELS.items()):
            with named_subtest(self, table=label(name)):
                self.assertTrue(kind in KINDS, "the label gives a kind that is not DENIED or ALLOWED")
            if case is None:
                continue
            for number, row in enumerate(TABLES[name], 1):
                with named_subtest(self, table=label(name), row=number):
                    texts = self.row_texts(name, row)
                    if all(hits_in(text) for text in texts):
                        observed = "DENIED"
                    elif not any(candidates(text) for text in texts):
                        observed = "ALLOWED"
                    else:
                        observed = "mixed"
                    self.assertTrue(observed == kind, "the scan does not give the kind of the label for the row")

    def test_each_description_is_what_its_fixture_does(self):
        """Each row of CAUGHT_PARTS, PASSING_SPELLINGS and RESIDUAL_TEXT_FORMS, and each clause of
        FALSE_FAILURES, is a key of DESCRIBED, whose check gives True for its texts or samples.

        The keys of each table in DESCRIBED are exactly its rows, or its clauses, so a description
        reworded with --write while its fixture stays fails until a check for the new words is
        written; each check reads the fixture and gives True only when it does what the words say.
        A red run names the table and the number of the row or the clause only.
        """
        for name in ("CAUGHT_PARTS", "PASSING_SPELLINGS", "RESIDUAL_TEXT_FORMS"):
            checks = DESCRIBED[name]
            with named_subtest(self, table=name):
                self.assertTrue(sorted(row[0] for row in TABLES[name]) == sorted(checks),
                                "the rows of the table are not the descriptions that DESCRIBED checks")
            for number, row in enumerate(TABLES[name], 1):
                with named_subtest(self, table=name, row=number):
                    self.assertTrue(row[0] in checks, "the row is a description that DESCRIBED does not check")
                    self.assertTrue(checks[row[0]](row) is True, "the fixture of the row does not do what it says")
        checks = DESCRIBED["FALSE_FAILURES"]
        clauses = [(number, index, words, samples) for number, (_, _, parts) in enumerate(FALSE_FAILURES, 1)
                   for index, (words, _, samples, _) in enumerate(parts, 1)]
        with named_subtest(self, table="FALSE_FAILURES"):
            self.assertTrue(sorted(words for _, _, words, _ in clauses) == sorted(checks),
                            "the clauses of the table are not the descriptions that DESCRIBED checks")
        for number, index, words, samples in clauses:
            with named_subtest(self, table="FALSE_FAILURES", row=number, clause=index):
                self.assertTrue(words in checks, "the clause is a description that DESCRIBED does not check")
                self.assertTrue(checks[words](samples) is True, "the samples of the clause do not do what it says")

    def test_a_description_that_its_fixture_does_not_bear_fails(self):
        """A description changed while its fixture stays fails the case that ties it to its fixture.

        Each change is made to the table alone, as --write would then publish it: the numeric
        account identifier renamed to describe an unsigned decimal amount, a passing spelling, a
        caught part and a clause of an accepted false failure each given other words, and the
        clause of the symbolic link row that says what the scan reads given words that say that the
        scan follows the link, once with its key changed to match and once with its key left as it
        was. Each must make its case fail, and its failure output, the name of each failed subtest
        included, must not hold the new words.
        """
        module = sys.modules[__name__]
        followed = "since the scan follows a tracked symbolic link to the file that it points to"

        def renamed(table, number, words):
            rows = list(TABLES[table])
            rows[number] = (words,) + tuple(rows[number][1:])
            return {table: tuple(rows)}

        link = NOT_READ[1]
        clause_row_0 = FALSE_FAILURES[0]
        changes = (
            ("numeric", "test_each_description_is_what_its_fixture_does",
             renamed("RESIDUAL_TEXT_FORMS", 2, "an unsigned decimal amount")),
            ("passing", "test_each_description_is_what_its_fixture_does",
             renamed("PASSING_SPELLINGS", 0, "an address written in capital letters")),
            ("caught", "test_each_description_is_what_its_fixture_does",
             renamed("CAUGHT_PARTS", 0, "a local part of 1 or more ASCII letters")),
            ("clause", "test_each_description_is_what_its_fixture_does",
             {"FALSE_FAILURES": (clause_row((clause("an unrelated text is caught and needs no decision",
                                                    *clause_row_0[2][0][1:]),), clause_row_0[1]),)
              + FALSE_FAILURES[1:]}),
            ("link", "test_each_place_of_not_read_is_what_its_cases_observe",
             {"NOT_READ": (NOT_READ[0], place_row((link[3][0], followed), link[1], ((link[3][0], followed),)))
              + NOT_READ[2:]}),
            ("link part", "test_each_place_of_not_read_is_what_its_cases_observe",
             {"NOT_READ": (NOT_READ[0], place_row((link[3][0], followed), link[1], link[2])) + NOT_READ[2:]}),
        )
        for key, case, change in changes:
            with named_subtest(self, change=key):
                tables = dict(TABLES)
                tables.update(change)
                result = unittest.TestResult()
                with mock.patch.dict(module.__dict__, dict(change, TABLES=tables)):
                    GeneratedSection(case).run(result)
                output = "\n".join(str(test) + "\n" + text for test, text in result.failures + result.errors)
                self.assertTrue(result.testsRun == 1 and result.failures and not result.errors,
                                "the changed description gives no failure")
                for words in (row[0] for rows in change.values() for row in rows):
                    self.assertTrue(not (words in output), "the failure output holds the words of a row")

    def test_each_guarded_change_fails_its_case(self):
        """Each change that narrows what the section, the pointer, or the link check states fails its case.

        The rule case fails when a caught part or a passing example is removed together with its
        key of DESCRIBED, when a paragraph of the section is removed, when a sentence is added to
        it, and when each line of the pointer is indented 4 spaces, which makes it a code block.
        The parity case fails when a text that a clause shows is removed from the texts of the
        clause, when a clause publishes an example that it does not show, and when a row of
        another table publishes an example. The link case fails when the pull_request trigger gains
        a branches or a types setting, when the job gains a condition, its if key bare, in single
        quotes, or in double quotes, and when the run line of the checker is only text inside a
        here-document of the run value of its step. The page case fails when the section of the
        page is put inside a fence opened before its start marker. The table case fails when the
        case of PASSING_SPELLINGS reads every text of each row but checks the result for its first
        text only, and when it checks each other text only by unpacking its result into an empty
        target, which raises an error, not an assertion failure, when the scan gives a candidate.
        Each must make its case fail with no error.
        """
        module = sys.modules[__name__]
        real = render()
        caught_parts = CAUGHT_PARTS[:1] + CAUGHT_PARTS[2:]
        passing = PASSING_SPELLINGS[:-1]
        residual = ((RESIDUAL_TEXT_FORMS[0][0] + ", such as v1.2.3-rc.ab",) + RESIDUAL_TEXT_FORMS[0][1:],) \
            + RESIDUAL_TEXT_FORMS[1:]

        def described(table, rows):
            return dict(DESCRIBED, **{table: {key: check for key, check in DESCRIBED[table].items()
                                             if key in [row[0] for row in rows]}})

        tag_row = FALSE_FAILURES[3]
        caught_tags = tag_row[2][0]

        def tags(words, texts):
            clauses = (clause(words, caught_tags[1], texts, caught_tags[3]),) + tag_row[2][1:]
            rows = FALSE_FAILURES[:3] + (clause_row(clauses, tag_row[1]),)
            return {"FALSE_FAILURES": rows, "TABLES": dict(TABLES, FALSE_FAILURES=rows)}

        rule = (ROOT / RULE).read_text(encoding="utf-8").split("\n")
        indented = "\n".join(rule[:RULE_KEPT_LINES] + ["    " + line if line else line for line in rule[RULE_KEPT_LINES:]])
        workflow = (ROOT / LINK_WORKFLOW).read_text(encoding="utf-8")
        page = (ROOT / PAGE).read_text(encoding="utf-8")
        rule_case = "test_the_rule_is_main_but_for_1_sentence_that_makes_the_page_section_part_of_it"
        parity = "test_each_row_that_names_cases_is_what_those_cases_observe"

        class FirstTextOnly(PatternSelfCheck):
            """PatternSelfCheck with a case of PASSING_SPELLINGS that reads every text of each row
            but checks the result for its first text only."""

            def test_each_example_of_a_spelling_that_passes_gives_no_candidate(self):
                self.assertTrue(len(hits_in(caught(EXAMPLE_LOCAL, self.PLACEHOLDER_DOMAIN).encode("ascii"))) == 1,
                                "the 2 values differ")
                for form, texts in PASSING_SPELLINGS:
                    with named_subtest(self, form=label(form)):
                        found = [candidates(text.encode("utf-8")) for text in texts]
                        self.assertTrue(found[0] == [], "the 2 values differ")

        class FirstTextOrError(PatternSelfCheck):
            """PatternSelfCheck with a case of PASSING_SPELLINGS that checks the result for the first
            text of each row by an assertion and for each other text only by unpacking it into an
            empty target, which raises ValueError, an error and no assertion failure, for a
            candidate."""

            def test_each_example_of_a_spelling_that_passes_gives_no_candidate(self):
                self.assertTrue(len(hits_in(caught(EXAMPLE_LOCAL, self.PLACEHOLDER_DOMAIN).encode("ascii"))) == 1,
                                "the 2 values differ")
                for form, texts in PASSING_SPELLINGS:
                    with named_subtest(self, form=label(form)):
                        found = [candidates(text.encode("utf-8")) for text in texts]
                        self.assertTrue(found[0] == [], "the 2 values differ")
                        for rest in found[1:]:
                            [] = rest

        link ="test_the_link_check_workflow_runs_on_a_change_to_the_page_or_the_rule"
        changes = (
            ("caught part removed", rule_case, {"CAUGHT_PARTS": caught_parts,
                                                "TABLES": dict(TABLES, CAUGHT_PARTS=caught_parts),
                                                "DESCRIBED": described("CAUGHT_PARTS", caught_parts)}, {}),
            ("passing example removed", rule_case, {"PASSING_SPELLINGS": passing,
                                                    "TABLES": dict(TABLES, PASSING_SPELLINGS=passing),
                                                    "DESCRIBED": described("PASSING_SPELLINGS", passing)}, {}),
            ("paragraph removed", rule_case, {"render": lambda: "\n\n".join(
                block for block in real.split("\n\n") if not block.startswith("A surface that is not a file"))}, {}),
            ("sentence added", rule_case, {"render": lambda: real.replace(
                GENERATED_END, "A worker address stays when the maintainer approves it.\n\n" + GENERATED_END)}, {}),
            ("pointer indented", rule_case, {}, {RULE: indented}),
            ("shown text removed", parity, tags(caught_tags[0], version_pins(caught_tags[3][0])), {}),
            ("example not shown", parity, tags(caught_tags[0].replace(caught_tags[3][1], caught_tags[3][1] + " or v3.0.0-rc.cd"),
                                               caught_tags[2]), {}),
            ("example in another row", parity, {"RESIDUAL_TEXT_FORMS": residual,
                                                "TABLES": dict(TABLES, RESIDUAL_TEXT_FORMS=residual)}, {}),
            ("branches on pull requests", link, {}, {LINK_WORKFLOW: workflow.replace(
                "  pull_request:\n", "  pull_request:\n    branches:\n      - release\n", 1)}),
            ("types on pull requests", link, {}, {LINK_WORKFLOW: workflow.replace(
                "  pull_request:\n", "  pull_request:\n    types:\n      - closed\n", 1)}),
            ("a condition on the job", link, {}, {LINK_WORKFLOW: workflow.replace(
                "    runs-on:", "    if: false\n    runs-on:", 1)}),
            ("a single-quoted condition on the job", link, {}, {LINK_WORKFLOW: workflow.replace(
                "    runs-on:", "    'if': false\n    runs-on:", 1)}),
            ("a double-quoted condition on the job", link, {}, {LINK_WORKFLOW: workflow.replace(
                "    runs-on:", '    "if": false\n    runs-on:', 1)}),
            ("run text in a here-document", link, {}, {LINK_WORKFLOW: workflow.replace(
                "        run: python3 -I tools/check-links.py\n",
                "        run: |\n          cat <<'EOF'\n          run: python3 -I tools/check-links.py\n          EOF\n", 1)}),
            ("page section fenced", "test_the_page_renders_its_section_as_markdown_prose", {}, {PAGE: page.replace(
                GENERATED_START, "```\n\n" + GENERATED_START, 1).replace(GENERATED_END, GENERATED_END + "\n\n```", 1)}),
            ("assertion dropped within a row", "test_each_table_row_is_a_subtest_or_names_a_case_and_each_table_has_a_label",
             {"PatternSelfCheck": FirstTextOnly}, {}),
            ("error in place of an assertion within a row",
             "test_each_table_row_is_a_subtest_or_names_a_case_and_each_table_has_a_label",
             {"PatternSelfCheck": FirstTextOrError}, {}),
        )
        for key, case, change, files in changes:
            with named_subtest(self, change=key):
                result = unittest.TestResult()
                with tempfile.TemporaryDirectory() as folder:
                    root = Path(folder)
                    for rel, text in files.items():
                        (root / rel).parent.mkdir(parents=True, exist_ok=True)
                        (root / rel).write_text(text, encoding="utf-8")
                    with mock.patch.dict(module.__dict__, dict(change, **({"ROOT": root} if files else {}))):
                        GeneratedSection(case).run(result)
                self.assertTrue(result.testsRun == 1 and result.failures and not result.errors,
                                "the change gives no failure of its case")

    def test_each_place_of_not_read_is_what_its_cases_observe(self):
        """Each case of a row of NOT_READ observes every key of its row, and each part of each place.

        Each case that a row names is run with scan() and hits_in() wrapped, and must pass and, in
        a call of scan() that reports no failure, give through observed_keys() every key of the
        row for that case: for every key but the object that a submodule entry names, an address
        in the place of its row, or what the scan read there. Each part of the place of a row, the
        clauses after its first comma included, is a key that a case of the row gives, so a place
        that states what no fixture or read gives fails. Each case must also fail with an assertion
        failure, and with no error, when each call of scan() of it that gives those keys and
        reports no failure reports 1, as fails_altered() runs it, so a case that makes the scan of
        its row but does not check what that scan reports, or that meets the report with an error
        in place of an assertion failure, fails. A red run names the row by its number.
        """
        observations = not_read_observations()
        for number, (place, cases, keys, parts) in enumerate(NOT_READ, 1):
            given = set().union(*(found for at, _, _, found in observations if at == place))
            with named_subtest(self, table="NOT_READ", row=number):
                self.assertTrue(place == ", ".join(parts), "the place of the row is not its parts")
                self.assertTrue(set(parts) <= given, "a part of the place is given by no case of the row")
            for name, observed in ((name, observed) for at, name, observed, _ in observations if at == place):
                with named_subtest(self, table="NOT_READ", row=number, case=label(name)):
                    self.assertTrue(observed, "the case does not observe what its keys in the row give")
                    self.assertTrue(fails_altered(name, keys[cases.index(name)]),
                                    "the case does not fail an assertion while the scan of its row reports a failure")

    def test_each_row_that_names_cases_is_what_those_cases_observe(self):
        """Each case that a row of FALSE_FAILURES names observes what its row states.

        The rows of NOT_READ are observed by test_each_place_of_not_read_is_what_its_cases_observe.
        Each clause of a row of FALSE_FAILURES
        gives its kind for each of its texts and shows the parts that it names; each row holds a
        DENIED clause, as the label of the table gives it. Every case of PatternSelfCheck and
        FixtureRepository is run with hits_in() and candidates() wrapped: the cases of a row,
        together, must read each text of the row with the kind of its clause, and each case of
        the row must read 1 text of the row that way that no case outside the row reads that way.
        The examples that a clause publishes, as published() reads them, are exactly the parts
        that it shows, each part is held whole by a text of the clause, and a case of its row reads
        each part whole; a row of any other table and a claim publish none. A text or an example is
        read, or held, whole only as whole() reads it, never inside a longer run. Each case of a
        row must also fail with an assertion failure, and with no error, when any 1 text of its
        row that it reads with its kind gives, alone, the opposite of its kind, as fails_inverted()
        runs it, so a case that reads a text of its row but checks no result of that read, or that
        meets that result with an error in place of an assertion failure, fails here, even when it
        checks every other text of the row. So a row that names a case that tests something else,
        or that does not check what it reads, a published example that no text of its clause holds
        whole or that no case of its row reads whole, such as 1 that its case reads only inside a
        longer tag, or a clause that states a kind that the scan does not give, fails. Each kind must be
        1 of KINDS, and a red run names the row and the clause by number only.
        """
        self.assertTrue(LABELS["NOT_READ"][0] == "ALLOWED", "the label of NOT_READ is not ALLOWED")
        self.assertTrue(LABELS["FALSE_FAILURES"][0] == "DENIED", "the label of FALSE_FAILURES is not DENIED")
        for number, (text, _, clauses) in enumerate(FALSE_FAILURES, 1):
            for index, (words, kind, samples, shown) in enumerate(clauses, 1):
                with named_subtest(self, table="FALSE_FAILURES", row=number, clause=index):
                    self.assertTrue(kind in KINDS, "the clause gives a kind that is not DENIED or ALLOWED")
                    self.assertTrue(scan_kind([sample.encode("utf-8") for sample in samples]) == kind,
                                    "the scan does not give the kind of the clause for its texts")
                    self.assertTrue(all(part in words for part in shown), "a clause does not show its texts")
                    self.assertTrue(published(words) == set(shown),
                                    "the clause publishes an example that it does not show")
                    self.assertTrue(all(any(whole(part.encode("utf-8"), sample.encode("utf-8")) for sample in samples)
                                        for part in shown),
                                    "the clause shows an example that no text of it holds whole")
            with named_subtest(self, table="FALSE_FAILURES", row=number):
                self.assertTrue("DENIED" in [kind for _, kind, _, _ in clauses], "the row holds no DENIED clause")
        for name in sorted(TABLES):
            if name != "FALSE_FAILURES":
                for number, row in enumerate(TABLES[name], 1):
                    with named_subtest(self, table=label(name), row=number):
                        self.assertTrue(not published(row[0]), "the row publishes an example that no clause shows")
        for key, (words, _, _) in sorted(claims().items()):
            with named_subtest(self, claim=label(key)):
                self.assertTrue(not published(words), "the claim publishes an example that no clause shows")
        reads = false_failure_reads()
        samples = false_failure_samples()
        examples = false_failure_examples()
        for row, (text, pins, _) in enumerate(FALSE_FAILURES):
            mine = {(at, index) for at, index, _, _ in samples if at == row}
            published_here = {("example", at, part) for at, part in examples if at == row}
            others = set().union(*(seen for name, seen in reads.items() if name not in pins))
            covered = set().union(*(reads.get(name, set()) for name in pins))
            with named_subtest(self, table="FALSE_FAILURES", row=row + 1):
                self.assertTrue(mine <= covered, "a text of the row is read with its kind by no case of the row")
                self.assertTrue(published_here <= covered,
                                "an example that the row publishes is read whole by no case of the row")
            for name in pins:
                with named_subtest(self, table="FALSE_FAILURES", row=row + 1, case=label(name)):
                    self.assertTrue(name in reads, "the case does not pass")
                    self.assertTrue(reads.get(name, set()) & mine - others,
                                    "the case reads no text of its row that only the cases of the row read")
                    for at, index in sorted(reads.get(name, set()) & mine):
                        with named_subtest(self, table="FALSE_FAILURES", row=row + 1, case=label(name), text=index + 1):
                            self.assertTrue(fails_inverted(name, at, index),
                                            "the case does not fail an assertion while this text of its row gives the "
                                            "opposite of its kind")

    def test_each_verdict_of_the_section_is_a_claim_whose_kind_the_scan_gives(self):
        """Every text of the section that states a verdict states the kind that the scan gives.

        Each claim holds the verdict words of its kind and of no other, and its observe() gives
        that kind; each clause of a row of FALSE_FAILURES holds the words of its kind only; a row
        of any other table holds no verdict word, since the sentence before its list states the
        verdict; and the fixed text that is left holds none. So an edit of the fixed text that
        states a verdict, or that turns a verdict round, fails here even after --write. Each kind
        must be 1 of KINDS, and a red run names the claim, the table, the row, or the clause only.
        """
        blocks = render().split("\n\n")
        fixed = " | ".join(" ".join(block.split()) for block in blocks if not block.startswith("- "))
        for key, (text, kind, observe) in sorted(claims().items()):
            with named_subtest(self, claim=label(key)):
                self.assertTrue(kind in KINDS, "the claim gives a kind that is not DENIED or ALLOWED")
                self.assertTrue(verdicts(text) == {kind}, "the claim does not hold the verdict words of its kind only")
                self.assertTrue(observe() == kind, "what the claim states does not give its kind")
                words = " ".join(text.split())
                self.assertTrue(fixed.count(words) == 1, "the section does not hold the claim 1 time")
                fixed = fixed.replace(words, " | ")
        for number, (words, _) in enumerate(DRIFT_FORMS, 1):
            with named_subtest(self, claim="drift", form=number):
                self.assertTrue(words in claims()["drift"][0], "the drift claim does not name what drift() names")
        for number, (text, _, clauses) in enumerate(FALSE_FAILURES, 1):
            for index, (words, kind, _, _) in enumerate(clauses, 1):
                with named_subtest(self, table="FALSE_FAILURES", row=number, clause=index):
                    self.assertTrue(kind in KINDS, "the clause gives a kind that is not DENIED or ALLOWED")
                    self.assertTrue(verdicts(words) == {kind},
                                    "the clause does not hold the verdict words of its kind only")
        rows = set()
        for name in sorted(TABLES):
            for number, row in enumerate(printed(name), 1):
                with named_subtest(self, table=label(name), row=number):
                    if name != "FALSE_FAILURES":
                        self.assertTrue(verdicts(row[0]) == set(), "the row holds a verdict word")
                    if name != "ENCODINGS":
                        pins = " (" + " and ".join(row[1]) + ")" if name in ("NOT_READ", "FALSE_FAILURES") else ""
                        rows.add(" ".join(row[0].split()) + pins)
        seen = set()
        for block in blocks:
            if block.startswith("- "):
                for item in ("\n" + block).split("\n- ")[1:]:
                    item = " ".join(item.split())
                    seen.add(item[:-1] if item.endswith((";", ".")) else item)
        self.assertTrue(seen == rows, "a bullet of the section is not a row of a table")
        self.assertTrue(verdicts(fixed) == set(), "the fixed text of the section states a verdict that no claim holds")

    def test_the_section_names_every_row_and_holds_only_printable_tables(self):
        """render() names each row of each table as a whole item and prints only DENIED or residual tables.

        Each row of a list is a whole bullet, from its dash to its semicolon or full stop, with the
        cases that pin it where its table names them, and each name of ENCODINGS is a whole item of
        its series, so a row whose words lie inside another row or inside a sentence is not taken
        for it. Each printed table is DENIED or residual, as the labels give it, and each line of
        the section is ASCII, 100 characters or fewer, with no backslash and no triple quote, so it
        is the same text in the source of the docstring and as Python loads it; and it gives no
        candidate.
        """
        text = render()
        bullets_seen = set()
        for block in text.split("\n\n"):
            if block.startswith("- "):
                for item in ("\n" + block).split("\n- ")[1:]:
                    item = " ".join(item.split())
                    bullets_seen.add(item[:-1] if item.endswith((";", ".")) else item)
        flat = " ".join(text.split())
        for name, (kind, residual, _) in sorted(LABELS.items()):
            with named_subtest(self, table=label(name)):
                self.assertTrue(kind == "DENIED" or residual, "the table is neither DENIED nor residual")
                if name == "ENCODINGS":
                    names = [row[0] for row in TABLES[name]]
                    self.assertTrue(": " + series(names) + "." in flat, "the series does not name each row")
                    continue
                for row in TABLES[name]:
                    words = " ".join(row[0].split())
                    if name in ("NOT_READ", "FALSE_FAILURES"):
                        words += " (" + " and ".join(row[1]) + ")"
                    self.assertTrue(words in bullets_seen, "a row is not a whole bullet")
        self.assertTrue(text.isascii(), "the section is not ASCII")
        self.assertTrue(len([line for line in text.split("\n") if len(line) > 100]) == 0,
                        "a line of the section holds more than 100 characters")
        self.assertTrue(not ("\\" in text), "the section holds a backslash")
        self.assertTrue(not ('"' * 3 in text), "the section holds a triple quote")
        self.assertTrue(len(candidates(text.encode("ascii"))) == 0, "the 2 values differ")
        self.assertTrue(text.count(GENERATED_START) == 1, "the section does not hold 1 start marker")
        self.assertTrue(text.startswith(GENERATED_START) and text.endswith(GENERATED_END), "the condition does not hold")

    def test_a_section_needs_exactly_1_start_marker_before_exactly_1_end_marker(self):
        start, end = GENERATED_START.encode("ascii"), GENERATED_END.encode("ascii")
        body = start + b"\ntext\n" + end
        self.assertTrue(section(b"head\n" + body + b"\ntail\n") == body, "the 2 values differ")
        self.assertTrue(start not in end, "the value is held")
        self.assertTrue(end not in start, "the value is held")
        self.assertTrue(SUITE.encode("ascii") in end, "the value is not held")
        for case, data in (("no marker", b"text\n"), ("no end marker", start + b"\ntext\n"),
                           ("no start marker", b"text\n" + end), ("the end marker first", end + b"\n" + start),
                           ("2 start markers", start + b"\n" + body), ("2 end markers", body + b"\n" + end),
                           ("2 sections", body + b"\n" + body)):
            with named_subtest(self, case=case):
                self.assertTrue(section(data) is None, "the value is not None")

    def test_write_sections_checks_every_mirror_before_it_writes_any(self):
        """write_sections() writes no mirror while any mirror cannot be read or holds no section.

        A mirror with no markers, a mirror that is a symbolic link to a stale page, and a mirror
        that is missing, each leave the other mirror stale and give 1 line that names only the
        path and a fixed phrase or category; the link stays a link, and the file that it points
        to keeps its bytes. With both mirrors
        stale and readable, both are rewritten and drift() then reports none. With both stale
        again and the write of the suite source stopped by ENOSPC after its new text is written to
        the new file, the 1 line names the suite source with write failed, the file is unchanged,
        and ENOSPC; the suite source still holds its old bytes, so it can still run --write; the
        page is still written and keeps its permission bits; and no new file is left beside
        either mirror.
        """
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for rel in MIRRORS:
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
            stale = (GENERATED_START + "\nold text\n" + GENERATED_END).encode("ascii")
            (root / SUITE).write_bytes(b"head\n" + stale + b"\ntail\n")
            (root / PAGE).write_bytes(b"no markers\n")
            self.assertTrue(len(drift(root)) == 2, "the 2 values differ")
            self.assertTrue(write_sections(root) == [PAGE + ": no single pair of markers, no mirror written"],
                            "the 2 values differ")
            self.assertTrue((root / SUITE).read_bytes() == (b"head\n" + stale + b"\ntail\n"), "the 2 values differ")
            self.assertTrue((root / PAGE).read_bytes() == b"no markers\n", "the 2 values differ")
            (root / PAGE).unlink()
            backing = root / "backing.md"
            backing.write_bytes(b"page\n" + stale + b"\n")
            (root / PAGE).symlink_to(backing)
            self.assertTrue(write_sections(root) == [PAGE + ": a symbolic link, no mirror written"],
                            "the 2 values differ")
            self.assertTrue((root / PAGE).is_symlink() and backing.read_bytes() == (b"page\n" + stale + b"\n"),
                            "the link of the page or the file that it points to was written")
            self.assertTrue((root / SUITE).read_bytes() == (b"head\n" + stale + b"\ntail\n"), "the 2 values differ")
            (root / PAGE).unlink()
            backing.unlink()
            self.assertTrue(write_sections(root) == [PAGE + ": unreadable: ENOENT, no mirror written"],
                            "the 2 values differ")
            self.assertTrue((root / SUITE).read_bytes() == (b"head\n" + stale + b"\ntail\n"), "the 2 values differ")
            self.assertTrue(drift(root) == [SUITE + ": section sha256 " + sha256_prefix(stale) + ", not the"
                                          " generated sha256 " + sha256_prefix(render().encode("ascii")),
                                          PAGE + ": unreadable: ENOENT"], "the 2 values differ")
            (root / PAGE).write_bytes(b"page\n" + stale + b"\n")
            self.assertTrue(write_sections(root) == [], "the 2 values differ")
            self.assertTrue((root / SUITE).read_bytes() == (b"head\n" + render().encode("ascii") + b"\ntail\n"),
                            "the 2 values differ")
            self.assertTrue((root / PAGE).read_bytes() == (b"page\n" + render().encode("ascii") + b"\n"),
                            "the 2 values differ")
            self.assertTrue(drift(root) == [], "the 2 values differ")
            (root / SUITE).write_bytes(b"head\n" + stale + b"\ntail\n")
            (root / PAGE).write_bytes(b"page\n" + stale + b"\n")
            os.chmod(root / PAGE, 0o640)
            real_fsync = os.fsync
            calls = []

            def full(descriptor):
                calls.append(descriptor)
                if len(calls) == 1:
                    raise OSError(errno.ENOSPC, "no space left")
                return real_fsync(descriptor)
            with mock.patch.object(os, "fsync", full):
                lines = write_sections(root)
            self.assertTrue(len(calls) == 2, "the 2 writes are not each made through a new file")
            self.assertTrue(lines == [SUITE + ": write failed, the file is unchanged: ENOSPC"], "the 2 values differ")
            self.assertTrue((root / SUITE).read_bytes() == (b"head\n" + stale + b"\ntail\n"),
                            "the failed write changed the suite source")
            self.assertTrue((root / PAGE).read_bytes() == (b"page\n" + render().encode("ascii") + b"\n"),
                            "the 2 values differ")
            self.assertTrue((root / PAGE).stat().st_mode & 0o7777 == 0o640, "the page lost its permission bits")
            for rel in MIRRORS:
                self.assertTrue([item.name for item in (root / rel).parent.iterdir()] == [Path(rel).name],
                                "a new file is left beside a mirror")

    def test_write_sections_writes_no_mirror_while_the_folder_of_a_mirror_is_read_only(self):
        """write_sections() writes no mirror while the folder of 1 mirror cannot take a new file.

        Both mirrors are stale, both files can be written, and the folder of the page is made
        read-only, so the new file of its write could not be made there. The 1 line must name the
        page with its folder is not writable, no mirror written, and both mirrors must keep their
        bytes. Where the run has the access of root, which os.access() reports as writable
        whatever the permission bits, the folder of the page is reported as read-only to
        os.access() for this case.
        """
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for rel in MIRRORS:
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
            stale = (GENERATED_START + "\nold text\n" + GENERATED_END).encode("ascii")
            (root / SUITE).write_bytes(b"head\n" + stale + b"\ntail\n")
            (root / PAGE).write_bytes(b"page\n" + stale + b"\n")
            page_folder = (root / PAGE).parent
            real_access = os.access

            def access(path, mode, *args, **kwargs):
                if Path(path) == page_folder and mode & os.W_OK:
                    return False
                return real_access(path, mode, *args, **kwargs)
            os.chmod(page_folder, 0o555)
            try:
                with mock.patch.object(os, "access", access if real_access(page_folder, os.W_OK) else real_access):
                    lines = write_sections(root)
            finally:
                os.chmod(page_folder, 0o755)
            self.assertTrue(lines == [PAGE + ": its folder is not writable, no mirror written"], "the 2 values differ")
            self.assertTrue((root / SUITE).read_bytes() == (b"head\n" + stale + b"\ntail\n"),
                            "the suite source was written while the folder of the page is read-only")
            self.assertTrue((root / PAGE).read_bytes() == (b"page\n" + stale + b"\n"), "the page was written")

    # The cases of GeneratedSection that the red-run case does not run on each change of a table, a
    # claim, a kind, or a table name: the red-run case itself, and the case of --check, which runs
    # every case of this class, the red-run case among them, and reads only the module docstring.
    # The 5 cases after them each run other cases of this class on inputs of their own, put over
    # those of the module, so a change would reach those cases only beneath their own inputs, and
    # each prints only fixed words and the fixed names of its own changes; each case of this class
    # that they run is run on each change itself.
    NOT_RUN_ON_A_CHANGE = ("test_a_red_run_of_these_cases_prints_no_text_of_a_file_or_of_the_section",
                           "test_check_runs_every_case_of_this_class",
                           "test_each_guarded_change_fails_its_case",
                           "test_a_published_example_read_only_inside_a_longer_text_fails",
                           "test_a_named_case_that_does_not_check_its_result_fails_the_parity_case",
                           "test_a_named_case_that_checks_only_some_texts_of_its_row_fails_the_parity_case",
                           "test_a_case_of_a_place_that_does_not_check_its_scan_fails_the_place_case")

    def test_a_red_run_of_these_cases_prints_no_text_of_a_file_or_of_the_section(self):
        """A failure of these cases, as unittest formats it, names no text of a mirror, the rule, the section, or a row.

        Each case below is run in process with a plain unittest.TestResult, through
        formatted_run(), and its output is the formatted failure text that the result holds, the
        name of each failed case or subtest and its traceback. The drift, rule,
        maintainer-decision, and section cases are each run on a doctored input that holds a
        sentinel and makes it fail, and their failure output must not hold the sentinel, which
        holds a random token made for each run, as the address below does; the 2 mirrors and the
        loaded module docstring each hold a stale section whose text holds the sentinel, so the
        drift case must fail through mirror_report(), naming all 3. Then a row of
        RESIDUAL_TEXT_FORMS and a clause of FALSE_FAILURES are each given words that hold an
        address, assembled at run time, and a verdict word; a claim is given the address; 2 labels
        and a clause are given a kind that holds the address; and a table is added whose name
        holds it. Every case of GeneratedSection but the 7 that NOT_RUN_ON_A_CHANGE names is run on
        each change; none may raise an error, the cases that the change breaks, the parity case
        among them, must fail, and no failure output, the name of each failed subtest included, may
        hold the address. Last, the workflow case is run on a workflow whose pointer paragraph also
        holds the address, and the case of write_sections() on a write that leaves the sentinel
        and the address in a mirror; each must fail, and its failure output must hold neither.
        """
        token = secrets.token_hex(16)
        sentinel = "sentinel-text-of-a-mirror-" + token
        fake = GENERATED_START + "\n\n" + sentinel + "\n\n" + GENERATED_END
        stale = GENERATED_START + "\n\n" + sentinel + " in a stale section\n\n" + GENERATED_END
        module = sys.modules[__name__]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for rel in MIRRORS + (RULE,):
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
            for rel in MIRRORS:
                (root / rel).write_text(sentinel + "\n" + stale + "\n", encoding="ascii")
            (root / RULE).write_text(sentinel + " " + RULE_POINTER + " needs a maintainer decision " + sentinel
                                     + ".\n" + GENERATED_START + "\n", encoding="ascii")
            for case in ("test_each_mirror_holds_the_generated_section",
                         "test_the_rule_is_main_but_for_1_sentence_that_makes_the_page_section_part_of_it",
                         "test_a_maintainer_decision_reaches_only_what_it_reaches_on_main",
                         "test_the_section_names_every_row_and_holds_only_printable_tables"):
                with named_subtest(self, case=case):
                    with mock.patch.object(module, "ROOT", root), \
                            mock.patch.object(module, "render", lambda: fake), \
                            mock.patch.dict(module.__dict__, {"__doc__": sentinel + "\n" + stale + "\n"}):
                        result, output = formatted_run(GeneratedSection(case))
                    self.assertTrue(result.testsRun == 1, "the case is not run 1 time")
                    self.assertTrue(result.failures and not result.errors, "the doctored input gives no failure")
                    self.assertTrue(not (sentinel in output), "the failure output holds the text of its input")
                    if case == DRIFT_CASE:
                        self.assertTrue("AssertionError: 3 mirror(s) differ from the generated section:"
                                        in output.split("\n"),
                                        "the drift case does not fail through mirror_report()")
        address = caught("sentinel-worker-" + token, PLACEHOLDER_DOMAIN)
        residual = ((RESIDUAL_TEXT_FORMS[0][0] + " that passes, " + address,) + RESIDUAL_TEXT_FORMS[0][1:],) \
            + RESIDUAL_TEXT_FORMS[1:]
        first = FALSE_FAILURES[0]
        failures = (clause_row((clause(first[2][0][0] + " by " + address, *first[2][0][1:]),), first[1]),) \
            + FALSE_FAILURES[1:]
        tables = dict(TABLES, RESIDUAL_TEXT_FORMS=residual, FALSE_FAILURES=failures)
        kind = "DENIED " + address
        kinds = (clause_row((clause(first[2][0][0], kind, *first[2][0][2:]),), first[1]),) + FALSE_FAILURES[1:]
        labels = dict(LABELS, RESIDUAL_TEXT_FORMS=(kind,) + LABELS["RESIDUAL_TEXT_FORMS"][1:],
                      FALSE_FAILURES=(kind,) + LABELS["FALSE_FAILURES"][1:])
        named = (("a further place", ("test_a_third_party_address_is_caught",)),)
        real_claims = claims

        def claimed():
            found = real_claims()
            text, claim_kind, observe = found["drift"]
            return dict(found, drift=(text + " " + address, claim_kind, observe))
        verdict, description, table_row, label_kind, section_case, decision, parity, comment = (
            "test_each_verdict_of_the_section_is_a_claim_whose_kind_the_scan_gives",
            "test_each_description_is_what_its_fixture_does",
            "test_each_table_row_is_a_subtest_or_names_a_case_and_each_table_has_a_label",
            "test_each_label_kind_is_what_the_scan_gives_for_each_row",
            "test_the_section_names_every_row_and_holds_only_printable_tables",
            "test_a_maintainer_decision_reaches_only_what_it_reaches_on_main",
            "test_each_row_that_names_cases_is_what_those_cases_observe",
            "test_the_workflow_comment_holds_the_pointer_alone_and_no_restated_word_or_row")
        changes = (
            ("row", {"RESIDUAL_TEXT_FORMS": residual, "FALSE_FAILURES": failures, "TABLES": tables},
             (verdict, description, parity)),
            ("claim", {"claims": claimed}, (parity,)),
            ("kind", {"FALSE_FAILURES": kinds, "TABLES": dict(TABLES, FALSE_FAILURES=kinds), "LABELS": labels},
             (verdict, label_kind, parity)),
            ("table name", {"TABLES": dict(TABLES, **{address: named}),
                            "LABELS": dict(LABELS, **{address: ("ALLOWED", True, None)})},
             (verdict, section_case)),
        )
        every = [case for case in unittest.defaultTestLoader.getTestCaseNames(GeneratedSection)
                 if case not in self.NOT_RUN_ON_A_CHANGE]
        self.assertTrue(set(must for _, _, cases in changes for must in cases) | {comment} <= set(every),
                        "a case that a change must break is not run on the changes")
        for key, change, must_fail in changes:
            for case in every:
                with named_subtest(self, change=key, case=case):
                    with mock.patch.dict(module.__dict__, change):
                        result, output = formatted_run(GeneratedSection(case))
                    self.assertTrue(result.testsRun == 1, "the case is not run 1 time")
                    self.assertTrue(not result.errors, "the malformed table gives an error")
                    if case in must_fail:
                        self.assertTrue(result.failures, "the malformed table gives no failure")
                    self.assertTrue(not (token in output or address in output or "sentinel-worker" in output),
                                    "the failure output holds the address of a table")
        workflow = (ROOT / WORKFLOW).read_text(encoding="utf-8").split("\n")
        last = next(index for index, line in enumerate(workflow) if "A further step, " + SUITE in line)
        while workflow[last + 1].strip().startswith("#") and workflow[last + 1].strip() != "#":
            last += 1
        margin = workflow[last][:len(workflow[last]) - len(workflow[last].lstrip())]
        asked = "\n".join(workflow[:last + 1] + [margin + "# Ask " + address] + workflow[last + 1:])
        real_write = write_sections

        def written(root):
            lines = real_write(root)
            if not lines:
                (root / SUITE).write_bytes((sentinel + "\n" + address + "\n").encode("ascii"))
            return lines
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / WORKFLOW).parent.mkdir(parents=True, exist_ok=True)
            (root / WORKFLOW).write_text(asked, encoding="utf-8")
            for key, case, change in (("comment", comment, {"ROOT": root}),
                                      ("write", "test_write_sections_checks_every_mirror_before_it_writes_any",
                                       {"write_sections": written})):
                with named_subtest(self, change=key, case=case):
                    with mock.patch.dict(module.__dict__, change):
                        result, output = formatted_run(GeneratedSection(case))
                    self.assertTrue(result.testsRun == 1 and result.failures and not result.errors,
                                    "the doctored input gives no failure")
                    self.assertTrue(not (token in output or address in output or "sentinel-worker" in output),
                                    "the failure output holds the text of its input")

    def test_a_published_example_read_only_inside_a_longer_text_fails(self):
        """A published example that its case reads only as a part of a longer tag fails the parity case.

        The example v2.0.0-rc.ab of the version tag clause stays in the section and in the table,
        while the first case of its row is replaced by 1 that reads every text of the row, each
        with its kind, but the longer tag v2.0.0-rc.abc in place of v2.0.0-rc.ab, first with the
        text of the clause unchanged and then with that text changed to the longer tag as well. A
        dot followed by letters still ends a domain in each, so each kind holds; the parity case
        must fail on each, since it compares each published example, and
        each text, with a whole run of what a case reads, never with a part of a longer run.
        """
        module = sys.modules[__name__]
        tag_row = FALSE_FAILURES[3]
        caught_tags = tag_row[2][0]
        name = tag_row[1][0]
        parity = "test_each_row_that_names_cases_is_what_those_cases_observe"
        longer = caught_tags[2][:1] + version_pins("v2.0.0-rc.abc")
        texts = [(kind, sample.replace("v2.0.0-rc.ab", "v2.0.0-rc.abc"))
                 for _, kind, samples, _ in tag_row[2] for sample in samples]

        def stand_in(case):
            for kind, sample in texts:
                case.assertTrue(bool(hits_in(sample.encode("ascii"))) == (kind == "DENIED"),
                                "the pin does not give the kind of its clause")
        clauses = (clause(caught_tags[0], caught_tags[1], longer, caught_tags[3]),) + tag_row[2][1:]
        rows = FALSE_FAILURES[:3] + (clause_row(clauses, tag_row[1]),)
        for key, change in (("the case alone", {}),
                            ("the case and the text", {"FALSE_FAILURES": rows,
                                                       "TABLES": dict(TABLES, FALSE_FAILURES=rows)})):
            with named_subtest(self, change=key):
                result = unittest.TestResult()
                with mock.patch.object(PatternSelfCheck, name, stand_in), \
                        mock.patch.dict(module.__dict__, change):
                    GeneratedSection(parity).run(result)
                self.assertTrue(result.testsRun == 1 and result.failures and not result.errors,
                                "the longer tag gives no failure of the parity case")

    def test_a_named_case_that_does_not_check_its_result_fails_the_parity_case(self):
        """A case that a row of FALSE_FAILURES names, with its assertions removed, fails the parity case.

        The case of the first row, of PatternSelfCheck, and the case of the second row, of
        FixtureRepository, are each replaced by a mutant that makes every read and every scan of
        the case, with the same texts and fixtures, and asserts nothing. The case of the first row
        is also replaced by a mutant that takes the first hit of its read and discards it, so it
        raises StopIteration, an error and no assertion failure, when that read gives no hit. The
        1st case of the version tag row, of PatternSelfCheck, is replaced by a mutant that runs the
        case as it is and then 2 subtests on v2.0.0-rc.ab: 1 asserts its hit, and 1 takes the first
        hit and discards it, so the inverted run of that text gives an assertion failure and an
        error together. Each mutant passes and still reads each text of its row that only the cases
        of the row read, so only the check that the case fails with an assertion failure, and with
        no error, while each text of its row is inverted can stop it; the parity case must fail on
        each, with no error.
        """
        parity = "test_each_row_that_names_cases_is_what_those_cases_observe"
        tag_case = getattr(PatternSelfCheck, FALSE_FAILURES[3][1][0])

        def third_party(case):
            address = caught("worker-label-example", case.PLACEHOLDER_DOMAIN)
            case.texts("contact " + address + " today")
            hits_in(("x\n" + "by " + address + "\n").encode("ascii"))

        def first_hit_discarded(case):
            address = caught("worker-label-example", case.PLACEHOLDER_DOMAIN)
            case.texts("contact " + address + " today")
            next(iter(hits_in(("x\n" + "by " + address + "\n").encode("ascii"))))

        def allowlisted(case):
            line = "url https://" + caught("user", "project" + "." + "ai") + "/reviewed"
            hits_in(line.encode("ascii"))
            case.add("t.py", line + "\n")
            scan(case.root, {"t.py": (line,)})
            scan(case.root, {"t.py": (line + " moved",)})

        def failure_and_error(case):
            tag_case(case)
            pin = ("actions/checkout" + "@" + "v2.0.0-rc.ab").encode("ascii")
            with named_subtest(case, read="its hit"):
                case.assertTrue(hits_in(pin), "the tag gives no hit")
            with named_subtest(case, read="its first hit"):
                next(iter(hits_in(pin)))
        for cls, row, mutant in ((PatternSelfCheck, 0, third_party), (FixtureRepository, 1, allowlisted),
                                 (PatternSelfCheck, 0, first_hit_discarded), (PatternSelfCheck, 3, failure_and_error)):
            name = FALSE_FAILURES[row][1][0]
            with named_subtest(self, row=row + 1, mutant=mutant.__name__):
                mutated = unittest.TestResult()
                with mock.patch.object(cls, name, mutant):
                    cls(name).run(mutated)
                    result = unittest.TestResult()
                    GeneratedSection(parity).run(result)
                self.assertTrue(mutated.wasSuccessful() and mutated.testsRun == 1, "the mutant does not pass")
                self.assertTrue(result.testsRun == 1 and result.failures and not result.errors,
                                "a case that checks nothing gives no failure of the parity case")

    def test_a_named_case_that_checks_only_some_texts_of_its_row_fails_the_parity_case(self):
        """A case that reads every text of its row but checks 1 of them not at all fails the parity case.

        The first case of the version tag row, of PatternSelfCheck, is replaced by a mutant that
        reads each text of the row through hits_in() and checks the kind of each but those that
        hold v2.0.0-rc.ab, whose reads it keeps. The mutant passes, and an inversion of the whole
        row fails it through the texts that it checks, so only the inversion of each text on its
        own can stop it; the parity case must fail, with no error.
        """
        parity = "test_each_row_that_names_cases_is_what_those_cases_observe"
        tag_row = FALSE_FAILURES[3]
        name = tag_row[1][0]
        texts = [(kind, sample) for _, kind, samples, _ in tag_row[2] for sample in samples]

        def partial(case):
            for kind, sample in texts:
                hits = hits_in(sample.encode("ascii"))
                if "v2.0.0-rc.ab" not in sample:
                    case.assertTrue(bool(hits) == (kind == "DENIED"), "the pin does not give the kind of its clause")
        mutated = unittest.TestResult()
        with mock.patch.object(PatternSelfCheck, name, partial):
            PatternSelfCheck(name).run(mutated)
            result = unittest.TestResult()
            GeneratedSection(parity).run(result)
        self.assertTrue(mutated.wasSuccessful() and mutated.testsRun == 1, "the mutant does not pass")
        self.assertTrue(result.testsRun == 1 and result.failures and not result.errors,
                        "a case that checks only some texts of its row gives no failure of the parity case")

    def test_a_case_of_a_place_that_does_not_check_its_scan_fails_the_place_case(self):
        """A case that a row of NOT_READ names, with its checks of the scan removed, fails the place case.

        The case of the untracked file is replaced by a mutant that builds the same fixture and
        makes the same 2 scans, before and after the file is added, and checks neither result.
        It is also replaced by a mutant that makes the same scans and raises RuntimeError, an
        error and no assertion failure, when its first scan reports a failure. Each mutant passes
        and its first scan still gives the key of its row with no failure, so only the check that
        the case fails with an assertion failure, and with no error, when that scan reports a
        failure in place of none can stop it; the place case must fail on each, with no error.
        """
        place_case = "test_each_place_of_not_read_is_what_its_cases_observe"
        name = NOT_READ[0][1][0]

        def unchecked(case):
            line, _ = case.address_line()
            case.add("tracked.txt", "text\n")
            (case.root / "untracked.txt").write_bytes(line)
            scan(case.root, {})
            case.git("add", "--", "untracked.txt")
            scan(case.root, {})

        def raising(case):
            line, _ = case.address_line()
            case.add("tracked.txt", "text\n")
            (case.root / "untracked.txt").write_bytes(line)
            if scan(case.root, {})[0]:
                raise RuntimeError("an incidental error")
            case.git("add", "--", "untracked.txt")
            scan(case.root, {})
        for mutant in (unchecked, raising):
            with named_subtest(self, mutant=mutant.__name__):
                mutated = unittest.TestResult()
                with mock.patch.object(FixtureRepository, name, mutant):
                    FixtureRepository(name).run(mutated)
                    result = unittest.TestResult()
                    GeneratedSection(place_case).run(result)
                self.assertTrue(mutated.wasSuccessful() and mutated.testsRun == 1, "the mutant does not pass")
                self.assertTrue(result.testsRun == 1 and result.failures and not result.errors,
                                "a case that does not check its scan gives no failure of the place case")

    def test_the_page_renders_its_section_as_markdown_prose(self):
        """Markdown renders the generated section of the page as prose and lists, not as code or a comment.

        page_breaks() must give no reason for the page: its start marker starts its line after a
        blank line, and no line before it starts a fence or an HTML block. It is first checked on
        the page with the section put inside a fence, a tilde fence, an HTML comment, a pre block,
        a processing instruction, CDATA, and a declaration, each opened before the start marker
        and closed after the end marker; with a line whose fence info string holds a backtick
        before a fence that CommonMark opens; with a div block that holds a fence line before a
        fence that CommonMark opens; with a fence inside a list item inside a block quote; and with
        the start marker indented 4 spaces. Each must give its reasons, in order. A red run names
        each reason by a fixed phrase.
        """
        text = (ROOT / PAGE).read_text(encoding="utf-8")
        self.assertTrue(page_breaks(text) == [], "Markdown does not render the section of the page as prose")
        fence = "a line before the start marker starts a fence"
        html = "a line before the start marker starts an HTML block"
        doctored_pages = (
            ("```\n\n", "\n\n```", [fence]),
            ("~~~~\n\n", "\n\n~~~~", [fence]),
            ("<!--\n\n", "\n\n-->", [html]),
            ("<pre>\n\n", "\n\n</pre>", [html]),
            ("<?x\n\n", "\n\n?>", [html]),
            ("<![CDATA[\n\n", "\n\n]]>", [html]),
            ("<!X\n\n", "\n\n>", [html]),
            ("```a`b\n```\n\n", "\n\n```", [fence]),
            ("<div>\n```\n\n```\n\n", "\n\n```", [html, fence]),
            ("> - ```\n\n", "", [fence]),
            ("    ", "", ["the start marker does not start its line"]),
        )
        for number, (before, after, reasons) in enumerate(doctored_pages, 1):
            with named_subtest(self, doctored=number):
                doctored = text.replace(GENERATED_START, before + GENERATED_START, 1).replace(
                    GENERATED_END, GENERATED_END + after, 1)
                self.assertTrue(page_breaks(doctored) == reasons,
                                "the reader does not give the reasons of a doctored page")

    def test_the_rule_is_main_but_for_1_sentence_that_makes_the_page_section_part_of_it(self):
        """The rule is its text on main, but for RULE_POINTER in place of main's lines 75 to 143.

        Its first RULE_KEPT_LINES lines, the last of them blank, are main's, byte for byte, as
        RULE_KEPT_SHA256 gives them; what follows, read with each run of whitespace as 1 space, is
        RULE_POINTER and nothing else, ended by a line feed, and each of its lines holds text and
        starts with no space or tab, so the pointer stays 1 paragraph with its link and is not
        rendered as a code block. So every line of the rule outside the replaced passages equals
        main, and the rule holds no copy of the section that can drift from it. The section that
        the pointer makes part of the rule, render(), has the sha256 SECTION_SHA256, so a change of
        what it states fails here until that pin changes with it. The rule holds neither marker,
        holds no more characters than on main, and its link resolves to the page; every Claude Code
        session loads the rule at its start, so the section lives in PAGE, outside .claude/ and
        under a name other than CLAUDE.md. A red run names fixed words and digests only.
        """
        data = (ROOT / RULE).read_bytes()
        lines = data.split(b"\n")
        kept = b"".join(line + b"\n" for line in lines[:RULE_KEPT_LINES])
        self.assertTrue(len(lines) > RULE_KEPT_LINES + 1, "the rule holds fewer lines than main keeps")
        self.assertTrue(hashlib.sha256(kept).hexdigest() == RULE_KEPT_SHA256,
                        emit(Category.RULE_KEPT_DIFFER, Digest.sha256(kept)))
        rest = b"\n".join(lines[RULE_KEPT_LINES:])
        self.assertTrue(rest.endswith(b"\n") and not rest.endswith(b"\n\n"), "the rule does not end with 1 line feed")
        self.assertTrue(" ".join(rest.decode("utf-8").split()) == RULE_POINTER,
                        emit(Category.RULE_REST_DIFFER, Digest.sha256(rest)))
        self.assertTrue(all(line.strip() and line[:1] not in (b" ", b"\t") for line in lines[RULE_KEPT_LINES:-1]),
                        "a line of the pointer is blank or indented, so the pointer is not 1 paragraph")
        section_data = render().encode("utf-8")
        self.assertTrue(hashlib.sha256(section_data).hexdigest() == SECTION_SHA256,
                        emit(Category.SECTION_PIN_DIFFER, Digest.sha256(section_data)))
        text = data.decode("utf-8")
        self.assertTrue(not (GENERATED_START in text or GENERATED_END in text), "the rule holds a marker")
        self.assertTrue(len(text) <= RULE_MAIN_CHARACTERS, "the rule holds more characters than on main")
        self.assertTrue(not (PAGE.startswith(".claude/") or Path(PAGE).name == "CLAUDE.md"),
                        "the page lies where every session loads it")
        self.assertTrue(Path(os.path.normpath(Path(RULE).parent / ("../../../" + PAGE))) == Path(PAGE),
                        "the link of the rule does not resolve to the page")

    def test_a_maintainer_decision_reaches_only_what_it_reaches_on_main(self):
        """Each clause of the rule or of the section that holds the words maintainer decision is 1 of main's.

        The rule and render() are each split into paragraphs at each blank line, each paragraph is
        read with each run of whitespace as 1 space, and each is split after each full stop,
        semicolon, or colon followed by a space; each clause that holds the words maintainer
        decision, in any letter case, with a leading bullet dash and the cases in brackets after a
        row left out, must be 1 of MAINTAINER_DECISION_CLAUSES. So a clause in those words that lets
        a decision reach a worker address, in the rule or in a row of FALSE_FAILURES after --write,
        fails, and so does such a clause that names both that address and another. The case reads
        only those words: a clause that grants a decision in other words passes it. A red run
        names the source and the number of the clause.
        """
        for source, text in (("rule", (ROOT / RULE).read_text(encoding="utf-8")), ("section", render())):
            parts = [part for block in re.split(r"\n[ \t]*\n", text)
                     for part in re.split(r"(?<=[.;:]) ", " ".join(block.split()))]
            for index, part in enumerate(parts):
                if "maintainer decision" in part.lower():
                    part = re.sub(r" \((?:test_\w+)(?: and test_\w+)*\)(?=[.;:]$)", "", part)
                    part = part[2:] if part.startswith("- ") else part
                    with named_subtest(self, source=source, clause=index):
                        self.assertTrue(part in MAINTAINER_DECISION_CLAUSES,
                                        "a clause names a maintainer decision that main does not name")

    def test_the_section_puts_each_place_of_a_local_run_where_it_lies(self):
        """The section names each of INDEX_PLACES with where it lies, and calls no such place a place of the index.

        An edit that is not staged lies in the working copy, not in the index, and a stage below
        the highest lies in the index; observed_keys() gives the first only when the working copy
        holds the address and the stored blob does not. The section, read with each run of
        whitespace as 1 space, holds "<place>, which lies in <where>" for each, and never "places
        of the index".
        """
        flat = " ".join(render().split())
        for number, (place, where) in enumerate(INDEX_PLACES, 1):
            with named_subtest(self, place=number):
                self.assertTrue("{}, which lies in {}".format(place, where) in flat,
                                "the section does not say where the place lies")
        self.assertTrue(not ("of the index in this list" in flat or "places of the index" in flat),
                        "the section calls a place of the working copy a place of the index")

    def test_the_page_says_that_its_section_is_part_of_the_rule(self):
        """The note of the page, above its section, says that the section is part of the rule.

        It names the reach of the rule as the rule does, public or potentially public surfaces.
        """
        text = (ROOT / PAGE).read_text(encoding="utf-8")
        note = " ".join(text.split(GENERATED_START)[0].split())
        self.assertTrue("is part of the rule and binds as the rule does" in note, "the page does not bind its section")
        self.assertTrue("public or potentially public surface" in note, "the page narrows the reach of the rule")

    def test_the_workflow_comment_holds_the_pointer_alone_and_no_restated_word_or_row(self):
        """The comments of the workflow hold POINTER 1 time, as a paragraph of its own, and outside it no listed word or row.

        The comment lines are read with each run of whitespace as 1 space, so a pointer that wraps
        is read whole. The paragraph of comment lines that holds POINTER, up to a bare # line or a
        line that is no comment, is POINTER and nothing else. Outside POINTER the comments hold
        none of RESTATED_WORDS, in any letter case, and no whole row of a table or whole claim of 5
        or more words; a shorter part of a row or a claim is not searched for. A restatement in
        other words, in another paragraph, passes.
        """
        lines = (ROOT / WORKFLOW).read_text(encoding="utf-8").split("\n")
        comments = " ".join(" ".join(line.strip()[1:].split()) for line in lines if line.strip().startswith("#"))
        comments = " ".join(comments.split())
        self.assertTrue(comments.count(POINTER) == 1, "the comments do not hold the pointer 1 time")
        paragraphs = [[]]
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("#") and stripped != "#":
                paragraphs[-1].append(stripped[1:])
            elif paragraphs[-1]:
                paragraphs.append([])
        flat = [" ".join(" ".join(paragraph).split()) for paragraph in paragraphs]
        self.assertTrue([text for text in flat if POINTER in text] == [POINTER],
                        "the paragraph of the pointer holds more than the pointer")
        rest = comments.replace(POINTER, " | ").lower()
        for word in RESTATED_WORDS:
            with named_subtest(self, word=word):
                self.assertTrue(not (word.lower() in rest), "the comments restate the suite")
        texts = [row[0] for name in sorted(TABLES) for row in TABLES[name]] + [text for text, _, _ in claims().values()]
        for text in texts:
            words = " ".join(text.split()).lower()
            if len(words.split()) >= 5:
                self.assertTrue(not (words in rest), "the comments restate a row or a claim")

    def test_the_link_check_workflow_runs_on_a_change_to_the_page_or_the_rule(self):
        """Each paths filter of the link check workflow, for a pull request and for a push, reaches PAGE and RULE.

        A filter is read as GitHub reads it, in order: ** matches any run of folders, none
        included, * any run of characters but a slash, and a pattern that starts with ! excludes
        what it matches, so the last pattern that matches a path decides. paths_filters() reads
        the filter of each of the 2 triggers, on.pull_request and on.push, and every item of each,
        reading on past a blank line or a comment line, as YAML does; a filter that it cannot read
        in full, an item that is not 1 quoted pattern, a pattern with a character that github_glob()
        does not read, a paths line under another trigger or outside on:, a 2nd filter for a
        trigger, or a paths-ignore filter, fails the case. The reader and reaches() are first
        checked on fixed filters, among them a blank line and a comment line before an exclusion and
        a pull_request_target trigger. trigger_keys() then reads every key of the 2 triggers: the
        pull_request trigger holds its paths filter alone, and the push trigger its paths filter
        and a branches filter of main alone, so a branches, types, or tags setting that narrows when
        the workflow runs fails the case; no line of the workflow holds an if key, bare or in single
        or double quotes, at its start or after a space, an opening brace, or a comma, and exactly
        1 step has the run value python3 -I tools/check-links.py, as step_runs() reads the run key
        of each step, so the run line held as text in a here-document or another block of a step
        does not count. step_runs() is first checked on fixed workflows, among them that form.
        """
        self.assertTrue(step_runs("jobs:\n  a:\n    steps:\n      - name: x\n        run: echo 1\n"
                                  "      - run: echo 2\n") == ["echo 1", "echo 2"], "the 2 values differ")
        self.assertTrue(step_runs("jobs:\n  a:\n    steps:\n      - name: x\n        run: |\n          cat <<'EOF'\n"
                                  "          run: echo 1\n          EOF\n") == ["|"], "the 2 values differ")
        for number, text in enumerate(("jobs:\n  a:\n    steps:\n      - name: x\n       run: echo 1\n",
                                       "jobs:\n  a:\n    steps:\n      name: x\n"), 1):
            with named_subtest(self, steps_fail_closed=number):
                self.assertTrue(step_runs(text) is None, "the value is not None")
        self.assertTrue(reaches(["docs/**/*.md"], PAGE), "the condition does not hold")
        self.assertTrue(not reaches(["docs/**/*.md", "!" + PAGE], PAGE), "the condition holds")
        self.assertTrue(reaches(["!docs/**", "docs/**/*.md"], PAGE), "the condition does not hold")
        self.assertTrue(not reaches(["*.md"], PAGE), "the condition holds")
        self.assertTrue(paths_filters('on:\n  push:\n    paths:\n      - "a/**"\n      - "!a/b.md"\n')
                        == {"push": ["a/**", "!a/b.md"]}, "the 2 values differ")
        for number, text in enumerate(('on:\n  push:\n    paths:\n      - "a/**"\n\n      - "!a/b.md"\n',
                                       'on:\n  push:\n    paths:\n      - "a/**"\n# a comment\n      - "!a/b.md"\n',
                                       'on:\n  push:\n    paths:\n      - "a/**"\n  # a comment\n'
                                       '      - "!a/b.md"\n'), 1):
            with named_subtest(self, read_on=number):
                self.assertTrue(paths_filters(text) == {"push": ["a/**", "!a/b.md"]}, "the 2 values differ")
        for number, text in enumerate(('on:\n  push:\n    paths:\n      - "a/**"\n      - a/b.md\n',
                                       'on:\n  push:\n    paths:\n      - "a/?.md"\n',
                                       'on:\n  push:\n    paths-ignore:\n      - "a/**"\n',
                                       'on:\n  push:\n    paths-ignore: ["a/**"]\n',
                                       'on:\n  push:\n    paths: ["a/**"]\n',
                                       'on:\n  pull_request_target:\n    paths:\n      - "a/**"\n',
                                       'on:\n  push:\n    paths:\n      - "a/**"\n    paths:\n      - "b/**"\n',
                                       'jobs:\n  push:\n    paths:\n      - "a/**"\n'), 1):
            with named_subtest(self, fails_closed=number):
                self.assertTrue(paths_filters(text) is None, "the value is not None")
        self.assertTrue(trigger_keys('on:\n  pull_request:\n    paths:\n      - "a/**"\n  push:\n    branches:\n'
                                     '      - main\n    paths:\n      - "a/**"\n')
                        == {"pull_request": {"paths": ["a/**"]}, "push": {"branches": ["main"], "paths": ["a/**"]}},
                        "the 2 values differ")
        for number, text in enumerate(('on:\n  push:\n    types: [opened]\n', 'on:\n  push:\n    - main\n',
                                       'on:\n  push:\n    paths:\n    - "a/**"\n', 'on:\n  push:\n  push:\n',
                                       'on: push\n'), 1):
            with named_subtest(self, keys_fail_closed=number):
                self.assertTrue(trigger_keys(text) is None, "the value is not None")
        text = (ROOT / LINK_WORKFLOW).read_text(encoding="utf-8")
        filters = paths_filters(text)
        self.assertTrue(filters is not None, "a paths filter of the workflow holds an item that this case cannot read")
        self.assertTrue(sorted(filters or {}) == ["pull_request", "push"],
                        "the workflow does not hold 1 paths filter for each of pull_request and push")
        for trigger, patterns in sorted((filters or {}).items()):
            for rel in (PAGE, RULE):
                with named_subtest(self, trigger=trigger, path=rel):
                    self.assertTrue(reaches(patterns, rel), "the filter does not reach the file")
        keys = trigger_keys(text)
        self.assertTrue(keys is not None and {trigger: sorted(each) for trigger, each in keys.items()}
                        == {"pull_request": ["paths"], "push": ["branches", "paths"]}
                        and keys["push"]["branches"] == ["main"],
                        "a trigger of the workflow holds a setting other than its paths filter and the push branch main")
        lines = [line.strip() for line in text.split("\n")]
        self.assertTrue(not any(re.search(r"""(?:^|[\s{,])(["']?)if\1[ \t]*:""", line) for line in lines),
                        "the workflow holds a condition")
        runs = step_runs(text)
        self.assertTrue(runs is not None and runs.count("python3 -I tools/check-links.py") == 1,
                        "no step has the run value python3 -I tools/check-links.py")

    def test_check_runs_every_case_of_this_class(self):
        """--check runs the drift case too, so it fails where only the loaded module docstring differs.

        The source of this suite and the page still hold the section, and the module docstring as
        Python loads it is replaced, so only the drift case sees the difference; --check must name
        that case and exit 1, and print no text of the docstring. Run inside --check, this case
        passes without a check, so --check does not run itself.

        Then the drift case is replaced, 1 at a time, by a case that passes, by 1 that is skipped,
        by 1 whose subtest is skipped, by 1 that is marked as an expected failure and fails, and by
        1 that is so marked and passes, and failing_cases(), which --check runs, is run on it
        alone: it must name the case for each but the 1st, so --check reads each outcome that the
        run records, not only whether the run was successful.
        """
        if CHECKING:
            return
        sentinel = "sentinel-text-of-a-docstring"
        module = sys.modules[__name__]
        output = io.StringIO()
        with mock.patch.dict(module.__dict__, {"__doc__": sentinel + "\n"}), contextlib.redirect_stdout(output):
            status = main(["--check"])
        self.assertTrue(status == 1, "--check does not exit 1")
        self.assertTrue((DRIFT_CASE + ": does not hold") in output.getvalue().split("\n"),
                        "--check does not name the drift case")
        self.assertTrue(not (sentinel in output.getvalue()), "--check prints the text of the docstring")

        def passing(case):
            pass

        def skipped(case):
            case.skipTest("a planted skip")

        def skipped_subtest(case):
            with named_subtest(case, part=1):
                case.skipTest("a planted skip")

        @unittest.expectedFailure
        def expected_failure(case):
            case.assertTrue(False, "a planted failure")

        @unittest.expectedFailure
        def unexpected_success(case):
            pass
        for replaced, named in ((passing, []), (skipped, [DRIFT_CASE + ": does not hold"]),
                                (skipped_subtest, [DRIFT_CASE + ": does not hold"]),
                                (expected_failure, [DRIFT_CASE + ": does not hold"]),
                                (unexpected_success, [DRIFT_CASE + ": does not hold"])):
            with named_subtest(self, replaced=replaced.__name__):
                with mock.patch.object(GeneratedSection, DRIFT_CASE, replaced):
                    lines = failing_cases((DRIFT_CASE,))
                self.assertTrue([str(line) for line in lines] == named,
                                "--check does not name exactly a case whose outcome is not passed")


# The text of a fixed field: the path of a mirror or the name of a case of GeneratedSection, the
# names that Digest.fixed() takes, longest first.
FIELD_PATTERNS["fixed"] = "(?:" + "|".join(re.escape(name) for name in sorted(
    set(MIRRORS) | set(unittest.defaultTestLoader.getTestCaseNames(GeneratedSection)), key=len, reverse=True)) + ")"
# The environment variable through which RedRunOutput gives each case of PlantedFailure its text.
PLANTED_VARIABLE = "NO_WORKER_IDENTIFIERS_PLANTED_TEXT"
RUN_ALL_CHECKS = "tools/run_all_checks.sh"
# The variables that ask Python 3.14 to colour the output of unittest; planted_run() leaves them
# out and sets NO_COLOR, so the stock runner writes no escape sequence to a pipe.
COLOUR_VARIABLES = ("FORCE_COLOR", "PYTHON_COLORS")
# For each case of PlantedFailure, the statement through which it fails, as the traceback of its
# record prints its source line.
PLANTED_STATEMENTS = {
    "test_a_comparison_of_a_planted_value":
        'self.assertEqual(digest(self.planted().encode("utf-8")), digest(b""), "the planted value is not empty")',
    "test_a_report_of_the_drift_check": "self.fail(mirror_report(mirrors, []))",
    "test_a_report_of_the_scan": "self.fail(tree_report(failures, read))",
    "test_a_subtest_named_by_a_planted_row": 'self.fail("the planted row fails")',
}


class PlantedFailure(unittest.TestCase):
    """Cases that each fail at 1 point where this suite composes failure text from planted input.

    load_tests() leaves them out of every run of this suite by its module; RedRunOutput runs the
    class by its name in a child process, as CI runs this suite, with the planted text in
    PLANTED_VARIABLE. Each composes its failure as the other cases of this suite do: a report of
    tree_report() over a scan of a fixture repository whose file content and path name hold the
    planted text, a report of mirror_report() over doctored mirrors whose section holds it, a
    comparison of digests, or a subtest named through named_subtest().
    """

    def planted(self):
        return os.environ.get(PLANTED_VARIABLE, "planted-text")

    def test_a_report_of_the_scan(self):
        text = self.planted()
        name = Path(text).name
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            git_bytes(root, "init", "-q")
            (root / "notes.txt").write_text("by " + text + "\n", encoding="utf-8")
            (root / name).write_text("text\n", encoding="utf-8")
            git_bytes(root, "add", "--", "notes.txt", name)
            failures, read = scan(root, {})
        if failures:
            self.fail(tree_report(failures, read))

    def test_a_report_of_the_drift_check(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for rel in MIRRORS:
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text(GENERATED_START + "\n" + self.planted() + "\n" + GENERATED_END + "\n",
                                        encoding="utf-8")
            mirrors = drift(root)
        if mirrors:
            self.fail(mirror_report(mirrors, []))

    def test_a_comparison_of_a_planted_value(self):
        self.assertEqual(digest(self.planted().encode("utf-8")), digest(b""), "the planted value is not empty")

    def test_a_subtest_named_by_a_planted_row(self):
        with named_subtest(self, row=self.planted(), number=1):
            self.fail("the planted row fails")


def planted_run():
    """(text, token, exit status, standard output, standard error) of 1 run of PlantedFailure.

    The class is run by its name in a child process, through the command line that CI and
    tools/run_all_checks.sh run, with that name added, and with the planted text in
    PLANTED_VARIABLE: a path inside a temporary folder whose name holds token, a random token
    made for each run, and whose last part is an address, assembled at run time, that holds the
    token too. The variables of COLOUR_VARIABLES are left out of its environment and NO_COLOR is
    set. Each output is returned as the bytes that the child wrote, with no byte removed or
    changed, escape sequences and carriage returns included.
    """
    token = secrets.token_hex(16)
    with tempfile.TemporaryDirectory(prefix="planted-" + token + "-") as folder:
        text = str(Path(folder) / caught("planted-" + token, PLACEHOLDER_DOMAIN))
        env = {key: value for key, value in os.environ.items() if key not in COLOUR_VARIABLES}
        env.update({PLANTED_VARIABLE: text, "NO_COLOR": "1"})
        done = subprocess.run([sys.executable, "-I", str(ROOT / SUITE), "PlantedFailure"],
                              cwd=str(ROOT), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              stdin=subprocess.DEVNULL, timeout=300)
    return text, token, done.returncode, done.stdout, done.stderr


def planted_messages(text):
    """For each case of PlantedFailure, run with the planted text text, (the end of the header of
    its record, the lines of its message): what the case composes, after the words that unittest
    prints before a message, with the empty line that unittest prints after it.

    The scan case gives the count line of tree_report() and the 2 lines of the scan, the line
    that names the fixture file by its path, line number, and the digest of the hit, and the
    line that names the path whose name is the address by the digest of that name; the drift case
    the count line of mirror_report() and 1 line for each mirror, naming its path and digests;
    the comparison case the line of assertEqual() that sets the digest of the planted text
    against the digest of an empty text, the 2 lines of its difference, and the line of its fixed
    words; and the subtest case its fixed words, with the header of its record ending in the
    subtest whose parameter is the planted text, as the digest that label() gives.
    """
    hit = sha256_prefix(Path(text).name.encode("ascii"))
    found = (GENERATED_START + "\n" + text + "\n" + GENERATED_END).encode("utf-8")
    generated = sha256_prefix(render().encode("ascii"))
    planted = sha256_prefix(text.encode("utf-8"))
    return {
        "test_a_comparison_of_a_planted_value":
            ("", ["AssertionError: '" + planted + "' != '" + sha256_prefix(b"") + "'",
                  "- " + planted, "+ " + sha256_prefix(b""), " : the planted value is not empty", ""]),
        "test_a_report_of_the_drift_check":
            ("", ["AssertionError: 2 mirror(s) differ from the generated section:"]
             + [rel + ": section sha256 " + sha256_prefix(found) + ", not the generated sha256 " + generated
                for rel in MIRRORS] + [""]),
        "test_a_report_of_the_scan":
            ("", ["AssertionError: 2 failure(s) in 2 files read:",
                  "notes.txt:1: email-shaped text, sha256 " + hit,
                  "path sha256 " + hit + ": email-shaped text in the path name, sha256 " + hit, ""]),
        "test_a_subtest_named_by_a_planted_row":
            (" (row='sha256 " + planted + "', number=1)", ["AssertionError: the planted row fails", ""]),
    }


def planted_transcript(text):
    """The standard error of a run of PlantedFailure with the planted text text, as the stock
    runner of unittest in Python 3.14 writes it: a list of (kind, value), each line of the
    stream in order, split at each line feed and at no other character.

    Each line is of the kind line, a str that the line must equal, character for character; but
    for the caret line of each traceback, of the kind caret, a str that the line equals or that
    is absent, and the line that counts the cases, of the kind time, a pattern that the whole
    line must match. These are all the lines, in this order: the progress line, 1 F for each
    case; then for each case, in the order of its name, its record: a line of 70 equal signs; the
    header FAIL: and the name of the case, then a space and, in brackets, __main__.PlantedFailure
    and the name again, joined by dots, then what planted_messages() gives to end it; a line of
    70 hyphens; the line Traceback (most recent call last):; 1 frame line, 2 spaces and File, the
    absolute path of the suite in double quotes, a comma, line and the number of the line of the
    statement of PLANTED_STATEMENTS for the case in this source, which must be the only line of
    that case that holds it, a comma, in and the name of the case; the source line, 4 spaces and
    that statement; the caret line, 4 spaces, a tilde for each character of the statement before
    its first opening bracket, and a caret for each character from that bracket to its end, which
    Python before 3.13 does not write; and the lines of its message as planted_messages() gives
    them, the empty line after it included; then a line of 70 hyphens, the line Ran, the number
    of cases, tests in, 1 or more digits, a dot, 3 digits, and s, an empty line, the summary
    FAILED (failures=, the number of cases, and a closing bracket, and the empty text after the
    line feed that ends the stream.
    """
    source = (ROOT / SUITE).read_text(encoding="utf-8").split("\n")
    methods = {node.name: node for statement in ast.parse("\n".join(source)).body
               if isinstance(statement, ast.ClassDef) and statement.name == "PlantedFailure"
               for node in statement.body if isinstance(node, ast.FunctionDef)}
    cases = sorted(PLANTED_STATEMENTS)
    lines = [("line", "F" * len(cases))]
    for name, (suffix, message) in sorted(planted_messages(text).items()):
        statement = PLANTED_STATEMENTS[name]
        node = methods.get(name)
        numbers = [number for number in range(node.lineno, node.end_lineno + 1)
                   if source[number - 1].strip() == statement] if node else []
        bracket = statement.index("(")
        lines += [("line", "=" * 70), ("line", "FAIL: " + name + " (__main__.PlantedFailure." + name + ")" + suffix),
                  ("line", "-" * 70), ("line", "Traceback (most recent call last):"),
                  ("line", '  File "' + str(ROOT / SUITE) + '", line ' + (str(numbers[0]) if len(numbers) == 1
                                                                          else "of no single statement")
                   + ", in " + name),
                  ("line", "    " + statement), ("caret", "    " + "~" * bracket + "^" * (len(statement) - bracket))]
        lines += [("line", line) for line in message]
    lines += [("line", "-" * 70), ("time", re.compile("Ran " + str(len(cases)) + " tests in [0-9]+[.][0-9]{3}s")),
              ("line", ""), ("line", "FAILED (failures=" + str(len(cases)) + ")"), ("line", "")]
    return lines


def transcript_fault(err, transcript):
    """None when the bytes err are the transcript, as planted_transcript() gives it, and otherwise
    the number, from 1, of the first line of err that is not the line of the transcript in its
    place, where a line that err lacks at its end counts as the line after its last.

    err is decoded as strict UTF-8 and split at each line feed and at no other character, and no
    character of it is removed, so a carriage return, an escape sequence, a line that a message
    adds, such as a line of 70 hyphens that would end a record, and a record, a frame, or a
    summary of any other shape each give a fault. A text that is not UTF-8 gives the fault 1.
    """
    try:
        lines = err.decode("utf-8").split("\n")
    except UnicodeDecodeError:
        return 1
    position = 0
    for kind, value in transcript:
        if kind == "caret":
            if position < len(lines) and lines[position] == value:
                position += 1
            continue
        if position >= len(lines) or not (value.fullmatch(lines[position]) if kind == "time"
                                          else lines[position] == value):
            return position + 1
        position += 1
    return None if position == len(lines) else position + 1


def without_planted(tests):
    """The suite tests with every case of PlantedFailure left out, at any depth."""
    kept = unittest.TestSuite()
    for test in tests:
        if isinstance(test, unittest.TestSuite):
            kept.addTest(without_planted(test))
        elif not isinstance(test, PlantedFailure):
            kept.addTest(test)
    return kept


def load_tests(loader, tests, pattern):
    """Every case of this module but those of PlantedFailure, which RedRunOutput runs by name."""
    return without_planted(tests)


# A line in the format of emit(): the template of a member of Category with each place filled by
# 1 or more characters, after the words that unittest prints before the first line of a failure
# message: AssertionError: and a space, and for assertTrue() also False is not true and a colon.
EMIT_PREFIX = re.compile("AssertionError: (?:False is not true : )?")
EMIT_LINE = re.compile("(?:" + EMIT_PREFIX.pattern + ")?(?:" + "|".join(
    ".+?".join(re.escape(part) for part in member.value.split("{}"))
    for member in sorted(Category, key=lambda member: len(member.value), reverse=True)) + ")")
# The writer set: for builtins and for each module that this suite may import, the names of it
# that write to standard output or standard error, open a file or a descriptor, such as
# /dev/stderr or descriptor 2, start a process that inherits both, run text as code, or reach a
# name of a module at run time. It is enumerated from each module that this suite imports: the
# Python source of each was read for each public name whose code, or a function of the same
# module that it calls, names print, a stream of sys, or os.write, which gives main of ast,
# base64, and gzip, compile of re, through its flag DEBUG, the 7 functions of subprocess that
# start a process, and the program and the text runner of unittest, with its text result, which
# writes to the stream that it is given. Each other name comes from the documentation of its
# module: each name that writes to a stream or a descriptor, such as eventfd_write of os, which
# writes 8 bytes to the descriptor that it is given, opens a file or a descriptor by a name or a
# number that it is given, such as open, GzipFile, BZ2File, and LZMAFile of the compression
# modules, starts a process, runs text as code, such as remote_exec of sys, which runs a file of
# Python code in the process that it names, this process included, or reaches a name at run
# time, such as _getframe and _current_frames of sys, whose frames give the globals of a module,
# or redirects a stream, such as login_tty of os, which makes the terminal that it is given
# standard input, output, and error; builtins, errno, sys, time, and zlib hold no Python source
# to read. The table is this enumeration as read with Python 3.14.4; a name that a later Python
# adds to a module is not in it. TestResult of unittest writes only when its buffer is set, which writers() reads apart. A
# module that this table does not name, such as logging, warnings, traceback, or pprint, may not
# be imported, and writers() names an import of it.
WRITERS = {
    "builtins": ("print", "input", "breakpoint", "help", "open", "exec", "eval", "__import__", "vars", "locals",
                 "exit", "quit", "copyright", "credits", "license"),
    "sys": ("stdout", "stderr", "__stdout__", "__stderr__", "displayhook", "__displayhook__", "excepthook",
            "__excepthook__", "unraisablehook", "__unraisablehook__", "breakpointhook", "__breakpointhook__",
            "exit", "modules", "_debugmallocstats", "remote_exec", "_getframe", "_current_frames"),
    "os": ("write", "writev", "pwrite", "pwritev", "eventfd_write", "sendfile", "splice", "copy_file_range",
           "fdopen", "open",
           "dup", "dup2", "system", "popen", "fork", "forkpty", "login_tty", "posix_spawn", "posix_spawnp",
           "execl",
           "execle", "execlp", "execlpe", "execv", "execve", "execvp", "execvpe", "spawnl", "spawnle",
           "spawnlp", "spawnlpe", "spawnv", "spawnve", "spawnvp", "spawnvpe", "startfile"),
    "io": ("open", "FileIO"),
    "subprocess": ("run", "Popen", "call", "check_call", "check_output", "getoutput", "getstatusoutput"),
    "unittest": ("main", "TestProgram", "TextTestRunner", "TextTestResult"),
    "re": ("DEBUG", "RegexFlag"),
    "ast": ("main",),
    "base64": ("main",),
    "gzip": ("main", "open", "GzipFile"),
    "bz2": ("open", "BZ2File"),
    "contextlib": (),
    "enum": (),
    "errno": (),
    "hashlib": (),
    "lzma": ("open", "LZMAFile"),
    "secrets": (),
    "tempfile": (),
    "textwrap": (),
    "time": (),
    "zlib": (),
    "pathlib": (),
    "unittest.mock": (),
}
WRITER_NAMES = frozenset(module + "." + name for module, names in WRITERS.items() for name in names)
# The first part of the name of each module that this suite may import.
KNOWN_MODULES = frozenset(module.split(".")[0] for module in WRITERS)
# The functions of subprocess that a call may make when it captures both streams of the process
# that it starts, by capture_output=True or by stdout set to subprocess.PIPE or subprocess.DEVNULL
# and stderr set to 1 of those or to subprocess.STDOUT; a descriptor number, a file, or any other
# value given for either is no capture, since the process then writes where that value points.
CAPTURED_CALLS = frozenset("subprocess." + name for name in ("run", "Popen", "call", "check_call", "check_output"))
# The capture targets: the names of subprocess that capture each stream, as a value of its keyword,
# each written at the call as that attribute of the name subprocess.
CAPTURES = {"stdout": frozenset(("subprocess.PIPE", "subprocess.DEVNULL")),
            "stderr": frozenset(("subprocess.PIPE", "subprocess.DEVNULL", "subprocess.STDOUT"))}
# The writers that a call may make when it gives the keyword stream, other than None, so it writes
# to that stream.
STREAM_CALLS = frozenset(("unittest.TextTestRunner", "unittest.TextTestResult"))
# The nodes that open a scope of names. A function or a comprehension in the body of a class does
# not see the names that the class binds.
SCOPES = (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef, ast.ListComp, ast.SetComp,
          ast.DictComp, ast.GeneratorExp)
# The writers that the body of the block if __name__ == "__main__": at the top level may name: the
# stock runner, whose output is the residual, and the exit with the status of the developer modes.
MAIN_BLOCK_NAMES = frozenset(("unittest.main", "sys.exit"))
# The names through which code reads or changes the names of a module: as an attribute of a name
# that resolves to the module, such as sys.__dict__, and as a name imported from it, such as
# from sys import __dict__.
MODULE_DUNDERS = ("__dict__", "__setattr__", "__delattr__")
# The methods of a case whose message is their argument at this index, when given by position.
MESSAGE_INDEX = {"fail": 0, "assertTrue": 1, "assertFalse": 1, "assertIsNone": 1, "assertIsNotNone": 1}


def writers(source):
    """(line number, what) for each place of the Python source text, in 1 of the forms below,
    through which it could write to standard output or standard error other than through emit().

    Each name is resolved within the scope of its use, through the nearest scope that binds it:
    that scope, each function that encloses it, and the module, in that order, and then
    builtins. A name resolves to the imports that bind it in that nearest scope, even where that
    scope also binds it otherwise, so import os and a later os = None in 1 function leave os.write
    in it resolved to os.write; a name that the nearest scope binds only otherwise, by an
    assignment, a parameter, a definition, an except clause, or a pattern of match, resolves to
    nothing; and the body of a class is not seen from a function in it. A binding in a scope that
    declares its name global is a binding of the module, and 1 in a scope that declares its name
    nonlocal is a binding of the nearest enclosing function that binds that name. import a.b
    binds a, import a as b binds b to a, and from a import n as m binds m to a.n, so an alias and
    a name imported from a module give the full name of what they name, and an attribute of such
    a name gives that name and the attribute. A name rebound in another function neither hides
    nor invents a writer. A name that := binds inside a comprehension is read as a binding of the
    comprehension, not of the scope that holds it, and a type parameter is not read as a binding.
    Python runs the body of a class or of the module in order, so a writer that such a body names
    before it binds that name otherwise, such as print('x') before print = None, writes at run
    time, while writers() reads the name as that binding and names no place. A place is:

    - a name or an attribute that resolves to a name of WRITER_NAMES, such as print,
      builtins.print, write after from os import write, o.write after import os as o,
      sys.__stderr__, or os.fdopen;
    - a name that resolves into a package in which no module of WRITERS lies, such as
      traceback.print_exc or pprint.pprint; an import of a module that WRITERS does not name by
      its full name, such as logging, warnings, or unittest.runner, though WRITERS names
      unittest; and an import of a name of WRITER_NAMES;
    - a star import or a relative import, whose names cannot be resolved;
    - a call of the bare name getattr, which resolves to builtins.getattr, whose first argument
      resolves to a module, such as getattr(sys, 'stderr');
    - sys.modules but as sys.modules[__name__], the module of this suite;
    - the name __builtins__;
    - a call of the bare name globals, which resolves to builtins.globals, read by a key that is
      not a string, or that names an import, or read through a method other than keys, values,
      or items;
    - an assignment to, or a deletion of, an attribute that resolves to subprocess.PIPE,
      subprocess.DEVNULL, or subprocess.STDOUT, the capture targets below, and a call of the bare
      name setattr or delattr, which resolves to builtins.setattr or builtins.delattr, whose first
      argument resolves to subprocess and whose second is not a string literal that names no
      capture target, such as setattr(subprocess, 'PIPE', 1) or delattr(subprocess, 'PIPE'), and
      a call of the attribute __setattr__ or __delattr__ of any name whose first argument and
      second argument are read in the same way, such as object.__setattr__(subprocess, 'PIPE', 1);
    - the attribute __dict__, __setattr__, or __delattr__ of a name that resolves to a module,
      such as sys.__dict__['stderr'] or subprocess.__setattr__('PIPE', 1), and an import of 1 of
      those 3 names from a module, such as from sys import __dict__ or from subprocess import
      __setattr__, which is named on the line of the import;
    - a TestResult whose buffer is set, by the keyword buffer or by an assignment to an attribute
      buffer.

    So getattr(), globals(), setattr(), and delattr() reached by another name, such as
    builtins.getattr, an alias that from builtins import getattr as g binds, or builtins.globals,
    are not places, nor are the __dict__, __setattr__, and __delattr__ of a module reached other
    than as that attribute of a name that resolves to the module or as a name imported from it,
    such as through object.__getattribute__().

    Not places: print in the body of emit(); a call of subprocess that captures both streams, by
    capture_output=True or by stdout set to subprocess.PIPE or subprocess.DEVNULL and stderr set
    to 1 of those or to subprocess.STDOUT, each written at the call as that attribute of the name
    subprocess, which the scope that binds it binds by import subprocess alone, so a name
    imported from subprocess, another name for the module, or any other value is no capture; an
    alias of such a function, name = subprocess.run, in a function that binds name itself, not
    under global or nonlocal and not in the body of a class in it, and whose every use of name is
    a call that captures in that way; a text runner or result given the keyword stream with a value
    other than None; and unittest.main and sys.exit in the body of a block at the top level whose
    test is exactly __name__ == "__main__", not in its else branch. A source that holds no single
    function emit() at its top level gives 1 place, at line 0. It reads names, not the flow of
    values, and not the identity of a module: a module reached as an attribute of another module,
    such as os.sys, a writer reached through a value that a variable, a parameter, or an object
    holds, such as a file that pathlib opens by the name /dev/stderr, and a module attribute set
    through a value that holds the module, such as setattr(m, 'PIPE', 1) after m = subprocess, are
    not resolved.
    """
    tree = ast.parse(source)
    emits = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "emit"]
    if len(emits) != 1:
        return [(0, "no single emit()")]
    in_emit = {id(node) for node in ast.walk(emits[0])}
    # The nodes of the body of each block if __name__ == "__main__": at the top level, its test
    # exactly that comparison, so neither its test nor its else branch, nor a block whose test is
    # another comparison, such as !=, or the same names in the other order, is a main block.
    in_main = {id(node) for block in tree.body
               if isinstance(block, ast.If) and isinstance(block.test, ast.Compare)
               and isinstance(block.test.left, ast.Name) and block.test.left.id == "__name__"
               and len(block.test.ops) == 1 and type(block.test.ops[0]) is ast.Eq
               and len(block.test.comparators) == 1 and isinstance(block.test.comparators[0], ast.Constant)
               and type(block.test.comparators[0].value) is str and block.test.comparators[0].value == "__main__"
               for statement in block.body for node in ast.walk(statement)}
    parents = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parents[id(child)] = node
    # The scope of each node, and the scope that encloses each scope. The parts of a function, a
    # class, or a comprehension that Python evaluates where it is defined, such as a default, a
    # decorator, a base, or the first iterable, lie in the enclosing scope.
    scope_of, enclosing, outside = {}, {}, {}
    stack = [(tree, tree)]
    while stack:
        node, scope = stack.pop()
        scope = outside.get(id(node), scope)
        scope_of[id(node)] = scope
        inner = scope
        if isinstance(node, SCOPES) and node is not tree:
            enclosing[id(node)] = scope
            inner = node
            parts = []
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                given = node.args
                parts = list(given.defaults) + [part for part in given.kw_defaults if part is not None]
                if not isinstance(node, ast.Lambda):
                    parts += list(node.decorator_list) + ([node.returns] if node.returns else [])
                    parts += [each.annotation for each in given.posonlyargs + given.args + given.kwonlyargs
                              + [given.vararg, given.kwarg] if each is not None and each.annotation is not None]
            elif isinstance(node, ast.ClassDef):
                parts = list(node.decorator_list) + list(node.bases) + list(node.keywords)
            else:
                parts = [node.generators[0].iter]
            outside.update((id(part), scope) for part in parts)
        stack.extend((child, inner) for child in ast.iter_child_nodes(node))
    declared, nonlocal_names = {}, {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Global):
            declared.setdefault(id(scope_of[id(node)]), set()).update(node.names)
        elif isinstance(node, ast.Nonlocal):
            nonlocal_names.setdefault(id(scope_of[id(node)]), set()).update(node.names)
    # Each binding as (name, the scope in which it is made, the full name of an import or None).
    bindings = []
    found = []
    for node in ast.walk(tree):
        scope = scope_of[id(node)]
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name not in WRITERS:
                    found.append((node.lineno, "import of " + alias.name))
                bindings.append((alias.asname or alias.name.split(".")[0], scope,
                                 alias.name if alias.asname else alias.name.split(".")[0]))
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if node.level:
                found.append((node.lineno, "a relative import"))
                continue
            if module not in WRITERS:
                found.append((node.lineno, "import of " + module))
            for alias in node.names:
                if alias.name == "*":
                    found.append((node.lineno, "a star import"))
                    continue
                bindings.append((alias.asname or alias.name, scope, module + "." + alias.name))
                if module + "." + alias.name in WRITER_NAMES:
                    found.append((node.lineno, "import of " + module + "." + alias.name))
                if alias.name in MODULE_DUNDERS:
                    found.append((node.lineno, alias.name + " of " + module))
        elif isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Load):
            bindings.append((node.id, scope, None))
        elif isinstance(node, ast.arg):
            bindings.append((node.arg, scope, None))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bindings.append((node.name, scope, None))
        elif isinstance(node, ast.ExceptHandler) and node.name:
            bindings.append((node.name, scope, None))
        elif isinstance(node, (ast.MatchAs, ast.MatchStar)) and node.name:
            bindings.append((node.name, scope, None))
        elif isinstance(node, ast.MatchMapping) and node.rest:
            bindings.append((node.rest, scope, None))
    made = {(id(scope), name) for name, scope, _ in bindings}

    def home(name, scope):
        # The scope that a binding of name made in scope binds it in: the module where scope
        # declares it global, and where scope declares it nonlocal, the nearest enclosing
        # function that binds it and does not declare it nonlocal too.
        if name in declared.get(id(scope), ()):
            return tree
        if name in nonlocal_names.get(id(scope), ()):
            outer = scope
            while outer is not tree:
                outer = enclosing[id(outer)]
                while isinstance(outer, ast.ClassDef):
                    outer = enclosing[id(outer)]
                if outer is not tree and (id(outer), name) in made and name not in nonlocal_names.get(id(outer), ()):
                    return home(name, outer)
        return scope

    imports, others = {}, {}
    for name, scope, full in bindings:
        target = id(home(name, scope))
        if full is None:
            others.setdefault(target, set()).add(name)
        else:
            imports.setdefault(target, {}).setdefault(name, set()).add(full)
    imported = {name for names in imports.values() for name in names}
    modules = set(WRITERS) | {"builtins"}

    def binder(name, scope):
        # The scope whose bindings name resolves to where scope is the scope of its use: the
        # nearest scope that binds it, or None where no scope binds it.
        while True:
            if name in declared.get(id(scope), ()):
                scope = tree
            if name not in nonlocal_names.get(id(scope), ()) and (
                    name in imports.get(id(scope), {}) or name in others.get(id(scope), ())):
                return scope
            if scope is tree:
                return None
            scope = enclosing[id(scope)]
            while isinstance(scope, ast.ClassDef):
                scope = enclosing[id(scope)]

    def lookup(name, scope):
        # What name resolves to where scope is the scope of its use: the imports that bind it in
        # the nearest scope that binds it, which that scope keeps even where it also binds the
        # name otherwise, such as by os = None after import os; nothing where that scope binds it
        # only otherwise; and, where no scope binds it, the name of builtins.
        bound = binder(name, scope)
        if bound is None:
            return {"builtins." + name} if hasattr(builtins, name) else set()
        return set(imports.get(id(bound), {}).get(name, ()))

    def resolve(node):
        if isinstance(node, ast.Name):
            return lookup(node.id, scope_of[id(node)])
        if isinstance(node, ast.Attribute):
            return {base + "." + node.attr for base in resolve(node.value)}
        return set()

    def keywords(call):
        return {keyword.arg: keyword.value for keyword in call.keywords if keyword.arg}

    def capture_target(node, key):
        # The attribute subprocess.PIPE or subprocess.DEVNULL, or for stderr subprocess.STDOUT,
        # written so at the call, whose name subprocess the scope that binds it binds by import
        # subprocess alone, so neither a name imported from subprocess, nor another name for the
        # module, nor a name subprocess that a scope also binds otherwise, is a capture target.
        if not (isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Load)
                and isinstance(node.value, ast.Name) and node.value.id == "subprocess"
                and "subprocess." + node.attr in CAPTURES[key]):
            return False
        bound = binder("subprocess", scope_of[id(node.value)])
        return (bound is not None and "subprocess" not in others.get(id(bound), ())
                and imports.get(id(bound), {}).get("subprocess") == {"subprocess"})

    def captures(call):
        given = keywords(call)
        return ((isinstance(given.get("capture_output"), ast.Constant) and given["capture_output"].value is True)
                or all(key in given and capture_target(given[key], key) for key in ("stdout", "stderr")))

    def captured_alias(node, parent):
        # name = subprocess.run in a function whose every use of name is a call that captures,
        # where the binding is 1 of that function: not of a class in it, and not of the module or
        # an enclosing function through global or nonlocal.
        if not (isinstance(parent, ast.Assign) and parent.value is node and len(parent.targets) == 1
                and isinstance(parent.targets[0], ast.Name)):
            return False
        scope = scope_of[id(parent.targets[0])]
        if not (isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef))
                and home(parent.targets[0].id, scope) is scope):
            return False
        uses = [use for use in ast.walk(scope) if isinstance(use, ast.Name) and use.id == parent.targets[0].id
                and isinstance(use.ctx, ast.Load)]
        return bool(uses) and all(isinstance(parents.get(id(use)), ast.Call) and parents[id(use)].func is use
                                  and captures(parents[id(use)]) for use in uses)

    for node in ast.walk(tree):
        parent = parents.get(id(node))
        if isinstance(node, ast.Name) and node.id == "__builtins__":
            found.append((node.lineno, "__builtins__"))
            continue
        if isinstance(node, ast.keyword) and node.arg == "buffer":
            found.append((node.value.lineno, "buffer"))
            continue
        if (isinstance(node, ast.Attribute) and node.attr == "buffer" and isinstance(node.ctx, ast.Store)):
            found.append((node.lineno, "buffer"))
            continue
        if (isinstance(node, ast.Attribute) and isinstance(node.ctx, (ast.Store, ast.Del))
                and resolve(node) & CAPTURES["stderr"]):
            found.append((node.lineno, "a rebound capture target"))
            continue
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("setattr", "delattr") \
                and "builtins." + node.func.id in resolve(node.func) and len(node.args) >= 2 \
                and "subprocess" in resolve(node.args[0]) \
                and not (isinstance(node.args[1], ast.Constant) and type(node.args[1].value) is str
                         and "subprocess." + node.args[1].value not in CAPTURES["stderr"]):
            found.append((node.lineno, "a rebound capture target"))
            continue
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                and node.func.attr in ("__setattr__", "__delattr__") and len(node.args) >= 2 \
                and "subprocess" in resolve(node.args[0]) \
                and not (isinstance(node.args[1], ast.Constant) and type(node.args[1].value) is str
                         and "subprocess." + node.args[1].value not in CAPTURES["stderr"]):
            found.append((node.lineno, "a rebound capture target"))
        if isinstance(node, ast.Attribute) and node.attr in MODULE_DUNDERS:
            for target in sorted(resolve(node.value)):
                if target in modules or target.split(".")[0] not in KNOWN_MODULES | {"builtins"}:
                    found.append((node.lineno, node.attr + " of " + target))
            continue
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "getattr" \
                and "builtins.getattr" in resolve(node.func) and node.args:
            for target in sorted(resolve(node.args[0])):
                if target in modules or target.split(".")[0] not in KNOWN_MODULES | {"builtins"}:
                    found.append((node.lineno, "getattr of " + target))
            continue
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "globals" \
                and "builtins.globals" in resolve(node.func):
            key_ok = (isinstance(parent, ast.Subscript) and isinstance(parent.slice, ast.Constant)
                      and isinstance(parent.slice.value, str) and parent.slice.value not in imported)
            method_ok = isinstance(parent, ast.Attribute) and parent.attr in ("keys", "values", "items")
            argument = isinstance(parent, (ast.Call, ast.keyword)) and node is not getattr(parent, "func", None)
            if not (key_ok or method_ok or argument):
                found.append((node.lineno, "globals"))
            continue
        if not (isinstance(node, (ast.Name, ast.Attribute)) and isinstance(node.ctx, ast.Load)):
            continue
        for name in sorted(resolve(node)):
            if name in WRITER_NAMES:
                call = parent if isinstance(parent, ast.Call) and parent.func is node else None
                given = keywords(call) if call else {}
                captured = name in CAPTURED_CALLS and (captures(call) if call else captured_alias(node, parent))
                streamed = (call is not None and name in STREAM_CALLS and "stream" in given
                            and not (isinstance(given["stream"], ast.Constant) and given["stream"].value is None))
                this_module = (name == "sys.modules" and isinstance(parent, ast.Subscript)
                               and isinstance(parent.slice, ast.Name) and parent.slice.id == "__name__")
                if (captured or streamed or this_module or (id(node) in in_emit and name == "builtins.print")
                        or (id(node) in in_main and name in MAIN_BLOCK_NAMES)):
                    continue
                found.append((node.lineno, name))
            elif isinstance(node, ast.Name) and name.split(".")[0] not in KNOWN_MODULES | {"builtins"}:
                found.append((node.lineno, name))
    return sorted(set(found))


def stray_messages(source):
    """(line number, method) for each call self.fail() or self.assert...() of the Python source
    text whose message, by position or by the keyword msg, is neither a string literal nor a call
    of emit(), tree_report(), or mirror_report()."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name) and node.func.value.id == "self"
                and (node.func.attr == "fail" or node.func.attr.startswith("assert"))):
            continue
        index = MESSAGE_INDEX.get(node.func.attr, 2)
        messages = node.args[index:index + 1] + [keyword.value for keyword in node.keywords if keyword.arg == "msg"]
        for message in messages:
            fixed = isinstance(message, ast.Constant) and isinstance(message.value, str)
            composed = (isinstance(message, ast.Call) and isinstance(message.func, ast.Name)
                        and message.func.id in ("emit", "tree_report", "mirror_report"))
            if not (fixed or composed):
                found.append((node.lineno, node.func.attr))
    return found


class RedRunOutput(unittest.TestCase):
    """What a red run prints at the points where this suite composes failure text.

    The first case checks that emit() refuses a plain string and that composed() reads exactly
    the fields that the constructors of Digest give; the second parses this source to name each
    write outside emit() in a form that ADDED_PLACES lists and each failure message that is
    neither fixed words nor a line of emit(); the third runs PlantedFailure as CI runs this suite
    and reads both streams of the child against its transcript; the fourth reads the formatted
    failure text of a table-driven case in process; the fifth pins that CI and
    tools/run_all_checks.sh run this suite as that script.
    """

    def test_emit_takes_only_a_category_and_digests_and_refuses_a_plain_string(self):
        """emit() composes a line from a member of Category and Digest fields, and refuses a plain string.

        A line that scan() composes for a hit in a file comes out as its template gives it, as a
        Line that holds its category, and each member of Category has 1 kind in FIELD_KINDS for
        each place of its template. Then each call below must raise TypeError: emit() given a
        plain string that holds an address, assembled at run time with a random token, in place
        of a field or of the category, the text of a template in place of its member, a subclass
        of str or an int in place of a field, a Digest of another kind than its place takes, too
        few or too many fields, or a show that is not True or False; a Digest made other than
        through its constructors; a Line made other than by emit(); a constructor given a value
        of another type, or a text that is no digest or no fixed name; path() given an empty path,
        or hits of the name that hits_in() does not give for it; and each report helper given a
        plain string, a Line made by str.__new__() with the address, or a Line of emit() whose
        fields were changed after emit() made it, in place of a Line as emit() composed it. Then,
        for a field of each kind, an assignment to its text, to its kind, or to the slot of its
        text, and a deletion of its text, must raise AttributeError, and so must an assignment to
        the fields or the category of a Line; and emit() must refuse the field, and each report
        helper a line of emit() that holds it, once its text is set by hand through
        object.__setattr__() to other text, and once what it was made from is set so to another
        value of the same type. Then composed() must read a line whose
        fixed field is the path of a mirror and must not read 1 whose fixed field is a name that
        Digest.fixed() does not take. Then composed() must read each line that emit() composes
        from the constructors of Digest, for a path with a space, an escape of each width, a
        printable character outside ASCII, or a hit in its name, for the numbers 0, 10, a negative
        number, and a number with as many digits as the limit of Python lets str() write, for an
        errno name and the name of a type that error_category() gives, a subclass renamed to hold
        the address among them, and for each form of a digest; and it must not read each variant
        built by hand that no constructor gives: a raw path whose name holds a hit, an escape that
        printable_path() does not write, a backslash that starts no escape, a raw character that
        is not printable, an empty path, the numbers -0, 01, 00, and +1, a number with 1 digit
        more than that limit, positive or negative, an error name that is no ASCII identifier,
        which error_category() never gives, a digest in upper case, and words before or after a
        template, but for words before a template that starts with a path, which it reads as part
        of that path. So a line can hold text that the suite reads only through a constructor of Digest, and
        composed() reads what the constructors give and nothing else.
        """
        def refused(call):
            try:
                call()
            except TypeError:
                return True
            return False
        line = emit(Category.CONTENT_HIT, Digest.path("a.txt", []), Digest.number(3), Digest.of(b"abc"))
        self.assertTrue(type(line) is Line and line.category is Category.CONTENT_HIT
                        and line == "a.txt:3: email-shaped text, sha256 " + sha256_prefix(b"abc"),
                        "emit() does not compose the line of its template")
        self.assertTrue(sorted(FIELD_KINDS, key=lambda member: member.name) == sorted(Category, key=lambda member: member.name)
                        and all(len(FIELD_KINDS[member]) == member.value.count("{}") for member in Category),
                        "a member of Category has no kind for each place of its template")
        address = caught("plain-" + secrets.token_hex(16), PLACEHOLDER_DOMAIN)

        class Text(str):
            """A subclass of str."""

        forged = str.__new__(Line, address)
        changed = emit(Category.LS_FILES_EXIT, Digest.number(1))
        object.__setattr__(changed, "fields", (Digest.path(address),))
        calls = (
            ("a plain string as a field", lambda: emit(Category.LS_FILES_EXIT, address)),
            ("a plain string as the category", lambda: emit(address)),
            ("the template of a category", lambda: emit(Category.LS_FILES_EMPTY.value)),
            ("a subclass of str as a field", lambda: emit(Category.LS_FILES_EXIT, Text(address))),
            ("an int as a field", lambda: emit(Category.LS_FILES_EXIT, 1)),
            ("a path where a number goes", lambda: emit(Category.LS_FILES_EXIT, Digest.path(address))),
            ("a digest and a plain string", lambda: emit(Category.TREE_COUNT, Digest.number(1), address)),
            ("too few fields", lambda: emit(Category.LS_FILES_EXIT)),
            ("too many fields", lambda: emit(Category.LS_FILES_EMPTY, Digest.number(1))),
            ("a show that is not True or False", lambda: emit(Category.LS_FILES_EMPTY, show="yes")),
            ("a Digest made directly", lambda: Digest(address)),
            ("a Line made directly", lambda: Line(address)),
            ("a plain string to of()", lambda: Digest.of(address)),
            ("a plain string to sha256()", lambda: Digest.sha256(address)),
            ("a text that is no digest to hex()", lambda: Digest.hex(address)),
            ("a plain string to number()", lambda: Digest.number("1")),
            ("bytes to path()", lambda: Digest.path(address.encode("ascii"))),
            ("an empty path to path()", lambda: Digest.path("")),
            ("hits of a name that hits_in() does not give to path()", lambda: Digest.path(address, [])),
            ("a plain string to error()", lambda: Digest.error(address)),
            ("a name that this source does not fix", lambda: Digest.fixed(address)),
            ("a plain string to tree_report()", lambda: tree_report([address], 1)),
            ("a plain string to mirror_report()", lambda: mirror_report([address], [])),
            ("a forged Line to tree_report()", lambda: tree_report([forged], 1)),
            ("a forged Line to mirror_report()", lambda: mirror_report([forged], [])),
            ("a changed Line to tree_report()", lambda: tree_report([changed], 1)),
            ("a changed Line to mirror_report()", lambda: mirror_report([], [changed])),
        )
        for name, call in calls:
            with named_subtest(self, call=name):
                self.assertTrue(refused(call), "the call does not raise TypeError")
        for name, text, held in (("the path of a mirror", MIRRORS[0], True),
                                 ("a name that is no mirror and no case", "notes.txt", False)):
            with named_subtest(self, fixed=name):
                self.assertTrue(composed(text + ": write failed, the file is unchanged: ENOENT") == held,
                                "composed() does not read a fixed field as the names that Digest.fixed() takes")
        # For each kind: the category of a line that takes 1 field of it, a constructor call that
        # makes such a field, and another value of what that constructor holds.
        kinds = (
            ("digest", Category.RULE_KEPT_DIFFER, lambda: Digest.of(b"abc"), ("of", b"abd")),
            ("number", Category.LS_FILES_EXIT, lambda: Digest.number(3), ("number", 4)),
            ("path", Category.BLOB_MISSING, lambda: Digest.path("notes.txt"), ("path", "other.txt")),
            ("error", Category.LS_FILES_NOT_STARTED, lambda: Digest.error(FileNotFoundError(errno.ENOENT, "x")),
             ("error", "EPERM")),
            ("fixed", Category.CASE_FAILS, lambda: Digest.fixed(MIRRORS[0]), ("fixed", MIRRORS[1])),
        )
        for kind, category, make, other in kinds:
            for change in ("an assignment to its text", "an assignment to its kind", "a deletion of its text",
                           "an assignment to the slot of its text"):
                with named_subtest(self, kind=kind, change=change):
                    field = make()
                    try:
                        if change == "an assignment to its text":
                            field.text = address
                        elif change == "an assignment to its kind":
                            field.kind = "path"
                        elif change == "a deletion of its text":
                            del field.text
                        else:
                            field._text = address
                    except AttributeError:
                        kept = True
                    else:
                        kept = False
                    self.assertTrue(kept and intact(field) == make().text, "a field is changed after it was made")
            for change, slot, value in (("its text set by hand", "_text", address),
                                        ("what it was made from set by hand", "_made", other)):
                with named_subtest(self, kind=kind, change=change):
                    field = make()
                    made = emit(category, field)
                    object.__setattr__(field, slot, value)
                    self.assertTrue(refused(lambda: emit(category, field)) and refused(lambda: tree_report([made], 1))
                                    and refused(lambda: mirror_report([], [made])),
                                    "a field set by hand after it was made is taken")
        for change in ("an assignment to the fields of a Line", "an assignment to the category of a Line"):
            with named_subtest(self, change=change):
                made = emit(Category.LS_FILES_EXIT, Digest.number(1))
                try:
                    if change == "an assignment to the fields of a Line":
                        made.fields = (Digest.path(address),)
                    else:
                        made.category = Category.LS_FILES_EMPTY
                except AttributeError:
                    kept = True
                else:
                    kept = False
                self.assertTrue(kept and well_formed(made), "a Line is changed after emit() made it")

        class Renamed(ConnectionError):
            """A subclass of OSError, renamed below to a name that no type of OS_ERRORS has."""

        Renamed.__name__ = "renamed " + address
        hit = Digest.of(address.encode("ascii"))
        # The limit of Python on the digits of an int that str() writes, 0 for none.
        limit = sys.get_int_max_str_digits()
        places = limit or 4300
        built = (
            ("a number with as many digits as the limit",
             emit(Category.LS_FILES_EXIT, Digest.number(10 ** (places - 1)))),
            ("a plain path", emit(Category.BLOB_MISSING, Digest.path("notes.txt"))),
            ("a path with a space", emit(Category.BLOB_MISSING, Digest.path("two words.txt"))),
            ("a path with a line feed and a backslash", emit(Category.BLOB_MISSING, Digest.path("a\nb\\x61.txt"))),
            ("a path with a byte that is not valid UTF-8",
             emit(Category.BLOB_MISSING, Digest.path(os.fsdecode(b"raw\xff.txt")))),
            ("a path with a bidirectional override", emit(Category.BLOB_MISSING, Digest.path("bidi‮.txt"))),
            ("a path with a character above U+FFFF that is not printable",
             emit(Category.BLOB_MISSING, Digest.path("tag\U000e0001.txt"))),
            ("a path with a printable character outside ASCII", emit(Category.BLOB_MISSING, Digest.path("café.txt"))),
            ("a path whose name holds a hit", emit(Category.PATH_NAME_HIT, Digest.path(address), hit)),
            ("a path that holds the text of the rest of its template",
             emit(Category.CONTENT_HIT, Digest.path("a:1: b.txt"), Digest.number(1), hit)),
            ("the number 0", emit(Category.LS_FILES_EXIT, Digest.number(0))),
            ("a negative number", emit(Category.LS_FILES_EXIT, Digest.number(-15))),
            ("the number 10", emit(Category.LS_FILES_EXIT, Digest.number(10))),
            ("an errno name", emit(Category.LS_FILES_NOT_STARTED, Digest.error(FileNotFoundError(errno.ENOENT, "x")))),
            ("an error with no errno", emit(Category.LS_FILES_NOT_STARTED, Digest.error(OSError("x")))),
            ("an errno that the table does not name", emit(Category.LS_FILES_NOT_STARTED, Digest.error(OSError(1 << 20, "x")))),
            ("a renamed subclass of OSError", emit(Category.LS_FILES_NOT_STARTED, Digest.error(Renamed("x")))),
            ("the word none and 64 digits", emit(Category.DOCSTRING_STALE, Digest.of(None), Digest.sha256(b"x"))),
            ("the path of a mirror", emit(Category.MIRROR_STALE, Digest.fixed(MIRRORS[1]), hit, hit)),
        )
        for name, line in built:
            with named_subtest(self, built=name):
                self.assertTrue(composed(line) and not (address in line),
                                "composed() does not read a line that emit() composes from the constructors")
        digits = hit.text
        variants = (
            ("a raw path whose name holds a hit", address + ": unreadable: missing", False),
            ("a path with a folder whose name holds a hit", "docs/" + address + ": unreadable: missing", False),
            ("words that hold a hit before a template that starts with a path",
             address + " notes.txt: unreadable: missing", False),
            ("words before a template that starts with a path, read as part of that path",
             "two words notes.txt: unreadable: missing", True),
            ("an escape of a printable character", "\\x61.txt: unreadable: missing", False),
            ("a 4-digit escape of a character below 0x80", "\\u000a.txt: unreadable: missing", False),
            ("an escape of a printable character outside ASCII", "\\u00e9.txt: unreadable: missing", False),
            ("a 4-digit escape of a byte that is not valid UTF-8", "\\udc80.txt: unreadable: missing", False),
            ("an 8-digit escape of a character below U+10000", "\\U0000202e.txt: unreadable: missing", False),
            ("an escape with upper-case digits", "\\x0A.txt: unreadable: missing", False),
            ("an escape above U+10FFFF", "\\U00110000.txt: unreadable: missing", False),
            ("an escape of a lone surrogate", "\\ud800.txt: unreadable: missing", False),
            ("a backslash that starts no escape", "a\\b.txt: unreadable: missing", False),
            ("a raw bidirectional override", "bidi‮.txt: unreadable: missing", False),
            ("an empty path", ": unreadable: missing", False),
            ("the number -0", "git ls-files failed: exit -0", False),
            ("a number with a leading zero", "git ls-files failed: exit 01", False),
            ("the number 00", "git ls-files failed: exit 00", False),
            ("a number with a plus sign", "git ls-files failed: exit +1", False),
            ("a number with 1 digit more than the limit", "git ls-files failed: exit 1" + "0" * places, not limit),
            ("a negative number with 1 digit more than the limit", "git ls-files failed: exit -1" + "0" * places,
             not limit),
            ("an error name that is no ASCII identifier",
             "git ls-files failed: git could not be started: E-FOO", False),
            ("the name of another type", "git ls-files failed: git could not be started: Renamed", True),
            ("an error name with a space", "git ls-files failed: git could not be started: Renamed type", False),
            ("an error name outside ASCII", "git ls-files failed: git could not be started: Erreur\u00e9", False),
            ("a digest in upper case", "the loaded module docstring: section sha256 " + digits.upper()
             + ", not the generated sha256 " + digits, False),
            ("words before a template that starts with fixed words", "x git ls-files listed no file", False),
            ("words after a template", "git ls-files listed no file x", False),
        )
        for name, text, wanted in variants:
            with named_subtest(self, grammar=name):
                self.assertTrue(composed(text) == wanted,
                                "composed() reads a field that no constructor of Digest gives, or misses 1 that it gives")

    # Each form of a place that writers() names, added to the source of this suite as a function at
    # its end: (name, lines before the line of the place, the line of the place, what writers()
    # names for it on that line). Each import that a form needs is on a line of its own before the
    # line of the place, so a check that reads an import but not a name resolved through it misses
    # the line of the place.
    ADDED_PLACES = (
        ("print", (), "print('x')", "builtins.print"),
        ("print of builtins", ("import builtins",), "builtins.print('x')", "builtins.print"),
        ("print under another name", ("from builtins import print as show",), "show('x')", "builtins.print"),
        ("open of a stream by name", (), "open('/dev/stderr', 'w').write('x')", "builtins.open"),
        ("exec", (), "exec('x = 1')", "builtins.exec"),
        ("eval", (), "eval('1')", "builtins.eval"),
        ("__import__", (), "__import__('sys').stderr.write('x')", "builtins.__import__"),
        ("vars of a module", (), "vars(sys)['stderr'].write('x')", "builtins.vars"),
        ("input", (), "input('x')", "builtins.input"),
        ("exit with a message", (), "exit('x')", "builtins.exit"),
        ("__builtins__", (), "__builtins__['print']('x')", "__builtins__"),
        ("stdout of sys", (), "sys.stdout.write('x')", "sys.stdout"),
        ("stderr of sys", (), "sys.stderr.write('x')", "sys.stderr"),
        ("__stderr__ of sys", (), "sys.__stderr__.write('x')", "sys.__stderr__"),
        ("a stream as a file", (), "print_to = dict(file=sys.__stdout__)", "sys.__stdout__"),
        ("a stream of sys under another name", ("import sys as streams",), "streams.stderr.write('x')", "sys.stderr"),
        ("a stream from sys", ("from sys import stderr as err",), "err.write('x')", "sys.stderr"),
        ("displayhook of sys", (), "sys.displayhook('x')", "sys.displayhook"),
        ("remote_exec of sys", (), "sys.remote_exec(os.getpid(), 'script.py')", "sys.remote_exec"),
        ("_getframe of sys", (), "sys._getframe(0).f_globals['sys'].stderr.write('x')", "sys._getframe"),
        ("_current_frames of sys", (), "sys._current_frames()", "sys._current_frames"),
        ("exit of sys with a message", (), "sys.exit('x')", "sys.exit"),
        ("sys.modules", (), "sys.modules['sys'].stderr.write('x')", "sys.modules"),
        ("getattr of sys", (), "getattr(sys, 'std' + 'err').write('x')", "getattr of sys"),
        ("getattr of builtins", ("import builtins",), "getattr(builtins, 'print')('x')", "getattr of builtins"),
        ("globals read by an import", (), "globals()['sys'].stderr.write('x')", "globals"),
        ("write of os", (), "os.write(2, b'x')", "os.write"),
        ("eventfd_write of os", (), "os.eventfd_write(2, 1)", "os.eventfd_write"),
        ("login_tty of os", (), "os.login_tty(3)", "os.login_tty"),
        ("write from os", ("from os import write",), "write(2, b'x')", "os.write"),
        ("os under another name", ("import os as o",), "o.write(2, b'x')", "os.write"),
        ("fdopen of os", (), "os.fdopen(2, 'w').write('x')", "os.fdopen"),
        ("dup2 of os", (), "os.dup2(1, 2)", "os.dup2"),
        ("system of os", (), "os.system('true')", "os.system"),
        ("open of io", (), "io.open(2, 'w').write('x')", "io.open"),
        ("a process that inherits both streams", (), "subprocess.run(['true'])", "subprocess.run"),
        ("a process that inherits standard error", (), "subprocess.run(['true'], stdout=subprocess.PIPE)",
         "subprocess.run"),
        ("a process with standard error None", (), "subprocess.run(['true'], stdout=1, stderr=None)",
         "subprocess.run"),
        ("a process with both streams set to descriptors 1 and 2", (),
         "subprocess.run(['true'], stdout=1, stderr=2)", "subprocess.run"),
        ("an alias of a process call that does not capture", (), "run = subprocess.run; run(['true'])",
         "subprocess.run"),
        ("a capture target imported by name and rebound", ("from subprocess import PIPE", "PIPE = 1"),
         "subprocess.run(['true'], stdout=PIPE, stderr=PIPE)", "subprocess.run"),
        ("a capture target imported by name", ("from subprocess import DEVNULL",),
         "subprocess.run(['true'], stdout=DEVNULL, stderr=DEVNULL)", "subprocess.run"),
        ("a capture target of subprocess under another name", ("import subprocess as sp",),
         "subprocess.run(['true'], stdout=sp.PIPE, stderr=sp.PIPE)", "subprocess.run"),
        ("a capture target whose module name the scope also binds otherwise",
         ("import subprocess", "if False:", "    subprocess = io"),
         "subprocess.run(['true'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)", "subprocess.run"),
        ("a rebound capture target", (), "subprocess.PIPE = 1", "a rebound capture target"),
        ("a capture target rebound by setattr", (), "setattr(subprocess, 'PIPE', 1)", "a rebound capture target"),
        ("a capture target deleted by delattr", (), "delattr(subprocess, 'STDOUT')", "a rebound capture target"),
        ("a name of subprocess set by setattr through a text that is not a literal", (),
         "setattr(subprocess, 'PI' + 'PE', 1)", "a rebound capture target"),
        ("the __dict__ of a module", (), "sys.__dict__['stderr'].write('x')", "__dict__ of sys"),
        ("the __setattr__ of a module", (), "subprocess.__setattr__('PIPE', 1)", "__setattr__ of subprocess"),
        ("the __delattr__ of a module", (), "subprocess.__delattr__('STDOUT')", "__delattr__ of subprocess"),
        ("the __dict__ of a module imported by name", (), "from sys import __dict__ as names",
         "__dict__ of sys"),
        ("the __setattr__ of a module imported by name", (), "from subprocess import __setattr__ as put",
         "__setattr__ of subprocess"),
        ("the __delattr__ of a module imported by name", (), "from subprocess import __delattr__",
         "__delattr__ of subprocess"),
        ("a capture target rebound by __setattr__ of object", (), "object.__setattr__(subprocess, 'PIPE', 1)",
         "a rebound capture target"),
        ("a capture target deleted by __delattr__ of object", (), "object.__delattr__(subprocess, 'DEVNULL')",
         "a rebound capture target"),
        ("an alias of a process call bound under global", ("global run",),
         "run = subprocess.run; run(['true'], capture_output=True)", "subprocess.run"),
        ("an alias of a process call bound under nonlocal", ("run = None", "def inner():", "    nonlocal run"),
         "    run = subprocess.run; run(['true'], capture_output=True)", "subprocess.run"),
        ("an alias of a process call bound in the body of a class", ("class Calls:",),
         "    run = subprocess.run; run(['true'], capture_output=True)", "subprocess.run"),
        ("main of unittest outside the main block", (), "unittest.main()", "unittest.main"),
        ("a text runner on standard error", (), "unittest.TextTestRunner().run(unittest.TestSuite())",
         "unittest.TextTestRunner"),
        ("a text runner given the stream None", (), "unittest.TextTestRunner(stream=None)",
         "unittest.TextTestRunner"),
        ("a buffered result", (), "unittest.TestResult().buffer = True", "buffer"),
        ("main of base64", (), "base64.main()", "base64.main"),
        ("main of ast", (), "ast.main()", "ast.main"),
        ("open of gzip", (), "gzip.open('/dev/stderr', 'wt').write('x')", "gzip.open"),
        ("open of bz2", (), "bz2.open('/dev/stderr', 'wt').write('x')", "bz2.open"),
        ("open of lzma", (), "lzma.open('/dev/stderr', 'wt').write('x')", "lzma.open"),
        ("the debug flag of re", (), "re.compile('x', re.DEBUG)", "re.DEBUG"),
        ("print_exc of traceback", ("import traceback",), "traceback.print_exc()", "traceback"),
        ("pprint of pprint", ("import pprint",), "pprint.pprint('x')", "pprint"),
        ("warn of warnings", ("import warnings",), "warnings.warn('x')", "warnings"),
        ("a logging call", ("import logging",), "logging.warning('x')", "logging"),
        ("a logging call under another name", ("from logging import warning as note",), "note('x')",
         "logging.warning"),
        ("a star import", (), "from os import *", "a star import"),
        ("a relative import", (), "from . import x", "a relative import"),
        ("an import of a module that the table does not name", (), "import shutil", "import of shutil"),
        ("an import of a submodule that the table does not name", (), "import unittest.runner",
         "import of unittest.runner"),
        ("a name imported from a submodule that the table does not name", (),
         "from unittest.runner import TextTestRunner", "import of unittest.runner"),
    )

    def test_no_listed_writer_form_is_outside_emit_and_each_failure_message_is_fixed_or_composed(self):
        """This source holds no write outside emit() in a form that ADDED_PLACES lists.

        The source of this suite is parsed: writers() must name no place, in 1 of the forms that
        it reads, through which it could write to standard output or standard error other than
        through emit(), and stray_messages() must name no call self.fail() or self.assert...()
        whose message is neither fixed words nor a line of emit(), tree_report(), or
        mirror_report(). Each import of the source must be of a module that WRITERS names. Then
        each form of ADDED_PLACES is added, 1 at a time, in the body of a new function, to a
        source that holds every import of this suite, in its own words, and an emit() that
        prints, and writers() must name the line of the place with what the form gives, so a
        check that stops resolving an alias, a name imported from a module, an attribute of a
        module, a module that WRITERS does not name, a call that does not capture both streams,
        or a capture target that is not subprocess.PIPE, subprocess.DEVNULL, or
        subprocess.STDOUT written at the call, fails the subtest of that form. 3 functions added
        together, 1 that imports write from os and calls it, 1 that imports another name as write
        and calls it, and 1 whose parameter is write and that calls it, must give exactly the
        import and the call of the first, so an alias resolved across scopes fails. An import of
        write under global in 1 function and its call in another, and an import of write under
        nonlocal in an inner function and its call in the outer, must each give exactly that
        import and that call. unittest.main() in a top-level block whose test is __name__ !=
        "__main__", or the 2 names in the other order, or in the else branch of the main block,
        must be named. A call of subprocess that captures both streams, an alias of it bound and
        called in 1 function, setattr() or object.__setattr__() of a name of subprocess that is no
        capture target, a text runner given its stream, print in the body of emit(), and
        unittest.main() in the body of the main block must not be named, and a source whose emit()
        is renamed must fail. So a
        write of each of these forms, or a composed message, added to this suite later fails
        here; a write in another form is the residual that the module docstring states.
        """
        source = (ROOT / SUITE).read_text(encoding="utf-8")
        self.assertTrue(writers(source) == [], "a place outside emit() could write to standard output or standard error")
        self.assertTrue(stray_messages(source) == [], "a failure message is neither fixed words nor a line of emit()")
        imported = {alias.name for node in ast.walk(ast.parse(source)) if isinstance(node, ast.Import)
                    for alias in node.names}
        imported |= {node.module for node in ast.walk(ast.parse(source)) if isinstance(node, ast.ImportFrom)}
        self.assertTrue(imported <= set(WRITERS), "the source imports a module that WRITERS does not name")
        tree = ast.parse(source)
        imports = "".join(ast.get_source_segment(source, node) + "\n" for node in tree.body
                          if isinstance(node, (ast.Import, ast.ImportFrom)))
        base = imports + "\n\ndef emit(line):\n    print(line)\n"
        self.assertTrue(writers(base) == [], "the imports of this suite and an emit() that prints are named")
        start = len(base.split("\n")) + 2
        for name, before, place, what in self.ADDED_PLACES:
            with named_subtest(self, added=name):
                body = "".join("    " + line + "\n" for line in before + (place,))
                text = "\n\ndef added():\n" + body
                line = start + len(before) + 1
                self.assertTrue((line, what) in writers(base + text), "the added place is not named on its line")
        with named_subtest(self, added="an alias in 1 function and the same name in 2 others"):
            text = ("\n\ndef added():\n    from os import write\n    write(2, b'x')\n"
                    "\n\ndef other():\n    from re import escape as write\n    write('x')\n"
                    "\n\ndef third(write):\n    write('x')\n")
            self.assertTrue([place for place in writers(base + text) if place[0] >= start]
                            == [(start + 1, "import of os.write"), (start + 2, "os.write")],
                            "an alias is not resolved in the scope of its use")
        for name, text, wanted in (
                ("an import under global in 1 function and its use in another",
                 "\n\ndef added():\n    global write\n    from os import write\n\n\ndef other():\n    write(2, b'x')\n",
                 [(start + 2, "import of os.write"), (start + 6, "os.write")]),
                ("an import under nonlocal in an inner function and its use in the outer",
                 "\n\ndef added():\n    write = None\n\n    def inner():\n        nonlocal write\n"
                 "        from os import write\n    inner()\n    write(2, b'x')\n",
                 [(start + 5, "import of os.write"), (start + 7, "os.write")])):
            with named_subtest(self, added=name):
                self.assertTrue([place for place in writers(base + text) if place[0] >= start] == wanted,
                                "an import under global or nonlocal is not resolved where it binds its name")
        for name, text, line in (
                ("main of unittest under the test !=", 'if __name__ != "__main__":\n    unittest.main()\n', 1),
                ("main of unittest in the else branch of the main block",
                 'if __name__ == "__main__":\n    pass\nelse:\n    unittest.main()\n', 3),
                ("main of unittest under the test with its names in the other order",
                 'if "__main__" == __name__:\n    unittest.main()\n', 1)):
            with named_subtest(self, added=name):
                self.assertTrue((start + line, "unittest.main") in writers(base + "\n\n" + text),
                                "a call outside the body of the exact main block is not named")
        with named_subtest(self, kept="main of unittest in the main block"):
            self.assertTrue(writers(base + '\n\nif __name__ == "__main__":\n    unittest.main()\n') == [],
                            "main of unittest in the body of the main block is named")
        for name, place in (("a captured process", "subprocess.run(['true'], capture_output=True)"),
                            ("a process with both streams piped",
                             "subprocess.run(['true'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)"),
                            ("an alias whose every call captures",
                             "run = subprocess.run; run(['true'], capture_output=True)"),
                            ("a name of subprocess that is no capture target set by setattr",
                             "setattr(subprocess, 'name', 1)"),
                            ("a name of subprocess that is no capture target set by __setattr__ of object",
                             "object.__setattr__(subprocess, 'name', 1)"),
                            ("a text runner given its stream", "unittest.TextTestRunner(stream=io.StringIO())")):
            with named_subtest(self, kept=name):
                self.assertTrue(writers(base + "\n\ndef added():\n    " + place + "\n") == [],
                                "a write to a stream that the call sets is named")
        self.assertTrue(writers(source.replace("\ndef emit(", "\ndef emitted(", 1)), "a source with no emit() passes")
        case = "\n\nclass Added(unittest.TestCase):\n    def test(self):\n        "
        for name, text in (("a composed message", "self.assertTrue(False, 'x' + str(1))\n"),
                           ("a composed failure", "self.fail(str(1))\n"),
                           ("a composed keyword message", "self.assertTrue(False, msg=str(1))\n")):
            with named_subtest(self, added=name):
                self.assertTrue(stray_messages(source + case + text), "the added message is not named")

    def test_a_red_run_as_ci_runs_it_prints_composed_lines_and_no_planted_text(self):
        """A red run of PlantedFailure, as CI runs this suite, writes exactly its transcript.

        First the checks below are tried on doctored output. planted_run() must return the
        streams that subprocess.run() gives it, byte for byte, so a run whose standard output is
        an escape sequence alone is returned as that sequence. transcript_fault() must give None
        for a standard error rendered from planted_transcript(), with and without its caret
        lines, and a fault for each change of it that DOCTORED_TRANSCRIPTS names. Then the class
        is run through planted_run(), with a planted text that holds a random token made for
        this run, and both of its streams are read in full, as the bytes that the child wrote.
        The child must exit 1. Neither stream may hold the token anywhere. Its standard output
        must be empty, byte for byte. Its standard error must be exactly the transcript that
        planted_transcript() gives, as transcript_fault() reads it: every line is a line of the
        stock runner whose shape that transcript states, the progress line, the separators, the
        header, the traceback line, the frame line, the source line and the caret line of each
        record, the line that counts the cases with its time, the empty lines, and the summary,
        or a line of a message that its case composes, as planted_messages() gives it, so the
        token and the digest of each planted value stand only where those lines put them. Each
        line of the transcript in the format of emit(), as EMIT_LINE matches it, after the words
        that unittest prints before a message, must be a line that composed() reads as a line of
        its category, each place a field of its kind, and those lines must hold the digest of the
        planted address. So a composed line, a compared value, or a subtest name that holds the
        planted text fails here, and so does a line that emit() composes with text added to its
        template, any line that it adds after its own, such as a template line with an empty
        place or a line of 70 hyphens that would end the record early, a record, a frame, or an
        escape sequence that the transcript does not hold, a carriage return before a line feed,
        a line printed to standard output, a case that stops composing its failure through
        tree_report() or mirror_report(), and a planted case whose failure is removed or
        replaced. The token is absent from all output of these planted cases because each hands
        the planted text only to a point where the suite composes; the generated section still
        leaves output that the suite does not compose unfiltered. This case reads the paths that
        its planted cases exercise, and no other path.
        """
        cases = unittest.defaultTestLoader.getTestCaseNames(PlantedFailure)
        self.assertTrue(sorted(cases) == sorted(PLANTED_STATEMENTS),
                        "the planted cases are not the 4 whose statements PLANTED_STATEMENTS holds")
        sample = caught("doctored-" + secrets.token_hex(16), PLACEHOLDER_DOMAIN)
        transcript = planted_transcript(sample)
        rendered = [value if kind != "time" else "Ran " + str(len(cases)) + " tests in 0.001s" for kind, value in transcript]
        good = "\n".join(rendered).encode("utf-8")
        plain = "\n".join(value for (kind, _), value in zip(transcript, rendered) if kind != "caret").encode("utf-8")
        colour = b"\x1b[0m"
        with mock.patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 1, colour, good + b"\r")):
            given = planted_run()[3:]
        self.assertTrue(given == (colour, good + b"\r"), "planted_run() changes the bytes that the child wrote")
        for name, output in (("the transcript", good), ("the transcript without its caret lines", plain)):
            with named_subtest(self, doctored=name):
                self.assertTrue(transcript_fault(output, transcript) is None, "the transcript gives a fault")
        for name, change in self.DOCTORED_TRANSCRIPTS:
            with named_subtest(self, doctored=name):
                self.assertTrue(transcript_fault(change(good.decode("utf-8")).encode("utf-8"), transcript) is not None,
                                "the doctored standard error gives no fault")
        text, token, status, out, err = planted_run()
        hit = sha256_prefix(Path(text).name.encode("ascii"))
        self.assertTrue(status == 1, "the planted run does not exit 1")
        self.assertTrue(not (token.encode("ascii") in out or token.encode("ascii") in err),
                        "the output of the planted run holds the planted text")
        self.assertTrue(out == b"", "the planted run writes to standard output")
        transcript = planted_transcript(text)
        fault = transcript_fault(err, transcript)
        self.assertTrue(fault is None, emit(Category.TRANSCRIPT_LINE_DIFFERS, Digest.number(fault or 0)))
        emitted = [value for kind, value in transcript if kind == "line" and EMIT_LINE.fullmatch(value)]
        bare = [line[EMIT_PREFIX.match(line).end():] if EMIT_PREFIX.match(line) else line for line in emitted]
        self.assertTrue(all(composed(line) for line in bare),
                        "a line of the transcript in the format of emit() is not a line that emit() composes")
        self.assertTrue(any(hit in line for line in emitted),
                        "no line of the transcript in the format of emit() holds the digest of the planted address")

    # Each change of a standard error rendered from planted_transcript() that transcript_fault()
    # must read as a fault: (name, a function from the text of the stream to the changed text).
    DOCTORED_TRANSCRIPTS = (
        ("an extra failure record", lambda text: text.replace(
            "\n" + "-" * 70 + "\nRan ", "\n" + "=" * 70 + "\nFAIL: test_extra (__main__.PlantedFailure.test_extra)\n"
            + "-" * 70 + "\nTraceback (most recent call last):\nAssertionError: extra\n\n" + "-" * 70 + "\nRan ")),
        ("a colour sequence around the word FAIL", lambda text: text.replace("FAIL: ", "\x1b[31mFAIL\x1b[0m: ", 1)),
        ("an escape sequence alone on a line before the summary", lambda text: text.replace(
            "\nFAILED", "\n\x1b[0m\nFAILED")),
        ("a carriage return before each line feed", lambda text: text.replace("\n", "\r\n")),
        ("a separator and an unexpected line inside a message", lambda text: text.replace(
            " files read:\n", " files read:\n" + "-" * 70 + "\nunexpected\n", 1)),
        ("a fake end of a record and a template line with an empty place after a scan line", lambda text: re.sub(
            "\npath sha256 [^\n]*\n", lambda match: match.group(0) + "\n" + "-" * 70
            + "\n: email-shaped text in the path name, sha256 \n", text, count=1)),
        ("a line after the summary", lambda text: text + "after\n"),
        ("no line feed after the summary", lambda text: text[:-1]),
        ("a 2nd frame in a traceback", lambda text: text.replace(
            "Traceback (most recent call last):\n", "Traceback (most recent call last):\n  File \"x.py\", line 1, in f\n"
            "    f()\n", 1)),
        ("a frame that names another line", lambda text: re.sub(
            ", line ([0-9]+), in ", lambda match: ", line " + str(int(match.group(1)) + 1) + ", in ", text, count=1)),
        ("an extra progress character", lambda text: "F" + text),
        ("a summary that counts an error", lambda text: text.replace("FAILED (failures=4)", "FAILED (failures=4, errors=1)")),
        ("a caret line of another shape", lambda text: text.replace("~^", "^^", 1)),
        ("a time of another shape", lambda text: text.replace(" tests in 0.001s", " tests in 0.1s")),
        ("an escape byte at the end of a message line", lambda text: text.replace(
            " files read:\n", " files read:\x1b[2K\n", 1)),
    )

    def test_a_scan_makes_the_text_of_each_path_1_time_and_still_refuses_a_changed_field(self):
        """scan() and tree_report() each make the text of a path 1 time, and still check each field.

        The 2 readers of git are replaced by fakes that list 1 file under a long path whose blob
        holds 40 hits, and path_label() is counted. scan() must give the 40 lines of a hit and call
        path_label() 1 time, and tree_report() of those lines 1 time more, so neither makes the
        text of the path again for each line. Then the text of the path field of a line is set by
        hand to other text: inside path_texts_reused(), as scan() and tree_report() run, emit()
        must refuse that field and tree_report() that line, so the reuse relaxes no check.
        """
        module = sys.modules[__name__]
        rel = "/".join(["folder"] * 40) + "/hits.txt"
        object_name = "0" * 40
        address = caught("worker-label-example", PLACEHOLDER_DOMAIN)
        data = "".join("line " + address + "\n" for _ in range(40)).encode("ascii")
        real_label = path_label
        calls = []

        def counted(*args, **kwargs):
            calls.append(1)
            return real_label(*args, **kwargs)
        with mock.patch.object(module, "tracked_files", lambda root, git=GIT: [(rel, "100644", object_name)]), \
                mock.patch.object(module, "stored_blobs", lambda root, names, git=GIT: {object_name: data}), \
                mock.patch.object(module, "path_label", counted):
            failures, read = scan(ROOT, {})
            self.assertTrue((len(failures), read) == (40, 1), "the 2 values differ")
            self.assertTrue(len(calls) == 1, "scan() makes the text of the path again for a line")
            report = tree_report(failures, read)
            self.assertTrue(len(calls) == 2, "tree_report() makes the text of the path again for a line")
        self.assertTrue(report.split("\n")[1:] == [str(failure) for failure in failures], "the 2 values differ")
        changed = failures[-1].fields[0]
        object.__setattr__(changed, "_text", "other.txt")
        with path_texts_reused():
            self.assertTrue(intact(changed) is None, "a path field set by hand is taken inside path_texts_reused()")
            with self.assertRaises(TypeError):
                emit(Category.BLOB_MISSING, changed)
        with self.assertRaises(TypeError):
            tree_report(failures, read)

    def test_a_subtest_over_a_table_row_is_named_by_digest(self):
        """A row whose words hold an address names its failed subtest by digest; a lone surrogate too.

        The first row of RESIDUAL_TEXT_FORMS is given words that end in an address with a random
        token, assembled at run time, and that address as its text, which gives a candidate, so its
        subtest fails. The case is run in process with a plain unittest.TestResult, and the
        formatted failure text, the name of each failed subtest and its traceback, must hold the
        digest of the words of the row and not the token. Then label() and named_subtest() name a
        text that holds a lone surrogate, as os.fsdecode() gives for a byte that is not valid UTF-8,
        by the digest of its surrogatepass encoding, and raise nothing.
        """
        token = secrets.token_hex(16)
        address = caught("row-" + token, PLACEHOLDER_DOMAIN)
        words = RESIDUAL_TEXT_FORMS[0][0] + " " + address
        rows = ((words, (address,)),) + RESIDUAL_TEXT_FORMS[1:]
        result = unittest.TestResult()
        with mock.patch.dict(sys.modules[__name__].__dict__, {"RESIDUAL_TEXT_FORMS": rows}):
            PatternSelfCheck("test_each_residual_text_form_gives_no_candidate").run(result)
        output = "\n".join(str(test) + "\n" + text for test, text in result.failures + result.errors)
        self.assertTrue(len(result.failures) == 1 and not result.errors, "the row gives no failure of its subtest")
        self.assertTrue(("sha256 " + sha256_prefix(words.encode("ascii"))) in output,
                        "the failed subtest is not named by the digest of the words of its row")
        self.assertTrue(not (token in output), "the failure output holds the words of the row")
        raw = os.fsdecode(b"raw\xff.txt")
        self.assertTrue(label(raw) == "sha256 " + sha256_prefix(raw.encode("utf-8", "surrogatepass")),
                        "label() does not name a text with a lone surrogate by its digest")
        with named_subtest(self, row=raw):
            pass

    def test_ci_and_run_all_checks_run_this_suite_as_its_script_with_no_argument(self):
        """The workflow and tools/run_all_checks.sh each run this suite as its script, 1 time.

        Each holds the run line of this suite, python3 -I and its path with no argument, exactly
        1 time, and every other line of each that names its path is a comment, so neither runs
        it through another runner, such as python3 -m unittest, or with an argument that selects
        some of its cases.
        """
        for rel, run_line in ((WORKFLOW, "run: python3 -I " + SUITE), (RUN_ALL_CHECKS, "run python3 -I " + SUITE)):
            with named_subtest(self, file=rel):
                lines = [line.strip() for line in (ROOT / rel).read_text(encoding="utf-8").split("\n")]
                self.assertTrue(lines.count(run_line) == 1, "the file does not run this suite as its script 1 time")
                self.assertTrue(all(line == run_line or line.startswith("#") for line in lines if SUITE in line),
                                "a line of the file names this suite outside a comment and its run line")


def github_glob(pattern):
    """The regular expression of the paths filter pattern: ** any run of folders, * no slash."""
    out = ""
    index = 0
    while index < len(pattern):
        if pattern.startswith("**/", index):
            out += "(?:.*/)?"
            index += 3
        elif pattern.startswith("**", index):
            out += ".*"
            index += 2
        elif pattern[index] == "*":
            out += "[^/]*"
            index += 1
        else:
            out += re.escape(pattern[index])
            index += 1
    return re.compile(out)


def paths_filters(text):
    """{trigger: its patterns in order} for each paths filter of the workflow text, or None.

    A filter is the list of items under a paths: line whose owner is the pull_request or the push
    trigger, itself directly under on: at the start of a line; each item is a line indented further
    than paths:, and a blank line or a comment line inside the list is skipped, as YAML reads it,
    so the list is read on to its first line that is indented no further than paths:. Each item
    must be 1 quoted pattern, and each pattern, after a leading !, may hold only characters that
    github_glob() reads: letters, digits, and / . _ - *. None, so that the case fails closed, when
    a line starts with paths-ignore, when a paths line is not paths: alone or has another owner,
    when a trigger has 2 filters, or when an item cannot be read.
    """
    def depth(line):
        return len(line) - len(line.lstrip(" "))

    def meaningful(line):
        return bool(line.strip()) and not line.strip().startswith("#")
    lines = text.split("\n")
    if any(line.lstrip(" ").startswith("paths-ignore") for line in lines):
        return None
    filters = {}
    for index, line in enumerate(lines):
        if not line.lstrip(" ").startswith("paths"):
            continue
        if line.strip() != "paths:":
            return None
        owners = []
        level = depth(line)
        for before in reversed(lines[:index]):
            if meaningful(before) and depth(before) < level:
                owners.append(before.strip())
                level = depth(before)
                if level == 0:
                    break
        if len(owners) != 2 or owners[1] != "on:" or owners[0] not in ("pull_request:", "push:"):
            return None
        trigger = owners[0][:-1]
        if trigger in filters:
            return None
        patterns = []
        for item in lines[index + 1:]:
            if not meaningful(item):
                continue
            if depth(item) <= depth(line):
                break
            match = re.fullmatch(r' +- "(!?[A-Za-z0-9/._*-]+)"', item)
            if not match:
                return None
            patterns.append(match.group(1))
        filters[trigger] = patterns
    return filters


def trigger_keys(text):
    """{trigger: {key: its items}} for the pull_request and push triggers of the workflow text, or None.

    The triggers are the lines 1 level under the line on: at the start of a line, the keys of a
    trigger the lines 1 level under it, each a name and a colon alone, and the items of a key the
    lines indented further, each a dash and 1 value, quoted or not; a blank line or a comment line
    is skipped. None, so that the case fails closed, when the workflow holds no such on: line or
    more than 1, when a trigger or a key is named twice, or when a line under on: is none of
    these, such as a key with its value on its own line or a list item where a key belongs.
    """
    def depth(line):
        return len(line) - len(line.lstrip(" "))

    lines = [line for line in text.split("\n") if line.strip() and not line.strip().startswith("#")]
    if lines.count("on:") != 1:
        return None
    triggers = {}
    levels = []
    key = None
    for line in lines[lines.index("on:") + 1:]:
        level = depth(line)
        if level == 0:
            break
        stripped = line.strip()
        if not levels or level == levels[0]:
            if not re.fullmatch(r"[a-z_]+:", stripped) or stripped[:-1] in triggers:
                return None
            if not levels:
                levels.append(level)
            trigger, key = stripped[:-1], None
            triggers[trigger] = {}
            continue
        if len(levels) == 1:
            levels.append(level)
        if level == levels[1] and level > levels[0]:
            if not re.fullmatch(r"[a-z_-]+:", stripped) or stripped[:-1] in triggers[trigger]:
                return None
            key = stripped[:-1]
            triggers[trigger][key] = []
        elif level > levels[1] and key is not None:
            match = re.fullmatch(r'- "?([^"\s]+)"?', stripped)
            if not match:
                return None
            triggers[trigger][key].append(match.group(1))
        else:
            return None
    return {name: keys for name, keys in triggers.items() if name in ("pull_request", "push")}


def step_runs(text):
    """The run value of each step of each job of the workflow text, in order, or None.

    A steps list is the lines indented further than a line steps: alone; each step starts with a
    dash and a space at 1 depth, the first line of the list, and its keys lie at the depth of the
    text after that dash, the first on the dash line itself. A key run: gives its value as it
    stands on its line, so a block scalar gives | or > and the lines of the block, which lie
    deeper, are no key; any line deeper than the keys belongs to the value of the key before it.
    So text that holds a run line inside a here-document or another block is not taken for a
    step. None, so that the case fails closed, when the first line of a list, or a line at its
    depth, is no dash and space, or when a line lies shallower than the first dash or between the
    dash and the keys. A list at the depth of steps: itself is not read, so it gives no run.
    """
    def depth(line):
        return len(line) - len(line.lstrip(" "))

    lines = [line for line in text.split("\n") if line.strip() and not line.strip().startswith("#")]
    runs = []
    for index, line in enumerate(lines):
        if line.strip() != "steps:":
            continue
        dash = None
        for item in lines[index + 1:]:
            if depth(item) <= depth(line):
                break
            if dash is None:
                dash = depth(item)
                if not item.lstrip(" ").startswith("- "):
                    return None
            if depth(item) == dash:
                if not item.lstrip(" ").startswith("- "):
                    return None
                key_line = item[dash + 2:]
            elif depth(item) == dash + 2:
                key_line = item[dash + 2:]
            elif depth(item) > dash + 2:
                continue
            else:
                return None
            if key_line.startswith("run:"):
                runs.append(key_line[len("run:"):].strip())
    return runs


def reaches(patterns, rel):
    """True when the paths filter patterns, read in order, includes the path rel.

    The last pattern that matches rel decides: a pattern that starts with ! excludes it, and any
    other includes it; a path that no pattern matches is not included.
    """
    included = False
    for pattern in patterns:
        excluded = pattern.startswith("!")
        if github_glob(pattern[1:] if excluded else pattern).fullmatch(rel):
            included = not excluded
    return included


# Not empty while --check runs the cases of GeneratedSection, so that the case that checks --check
# does not run it again.
CHECKING = []


def failing_cases(names=None):
    """1 line, by name only, for each case of GeneratedSection whose outcome is not passed.

    names are the cases to run, by default every case of the class. The outcome is what
    outcome() gives for the run of the case, so a case that fails or raises an error, and a case
    that is skipped, in whole or in a subtest, or marked as an expected failure, each give a line.
    """
    lines = []
    CHECKING.append(True)
    try:
        for name in unittest.defaultTestLoader.getTestCaseNames(GeneratedSection) if names is None else names:
            result = unittest.TestResult()
            GeneratedSection(name).run(result)
            if outcome(result) != "passed":
                lines.append(emit(Category.CASE_FAILS, Digest.fixed(name)))
    finally:
        CHECKING.pop()
    return lines


def main(argv):
    """The developer modes, which CI does not run; the exit status is 1 when a line is printed.

    --check prints 1 line, digests only, for each mirror whose section differs from render(), 1
    line with the category of its error for each mirror that cannot be read, and 1 line, by name
    only, for each case of GeneratedSection whose outcome, as outcome() reads it, is not passed,
    the drift case included: a case that fails or raises an error, and a case that is skipped or
    marked as an expected failure, so a table or a claim whose kind the scan does not give, and a
    module docstring that Python loads without the section, fail it as the drift does. --write
    checks that each mirror is not a symbolic link, that it can be read, and that it holds 1 pair
    of markers, and, through os.access() alone, that the mirror gives write access and its folder
    write and search access; that check makes no file and renames none. Only then does it write
    render() into each that does not hold it already, 1 after the other; otherwise it writes none
    and prints 1 line for each mirror that it cannot use,
    naming its path and the category of its error or a fixed phrase. Each write goes to a new
    file that is renamed over its mirror, so an OSError in a write leaves that mirror as it was.
    Such an error does not stop the writes after it: a later mirror that needs the section is
    still written, and the mirror whose write failed is named by its path, the words write
    failed, the file is unchanged, and the category of its error. Any other exception in a write
    stops --write with a traceback. Each line is a Line that emit() composed, and emit() prints
    it again from its category and fields.
    """
    if argv == ["--check"]:
        lines = drift(ROOT) + failing_cases()
    else:
        lines = write_sections(ROOT)
    for line in lines:
        emit(line.category, *line.fields, show=True)
    return 1 if lines else 0


if __name__ == "__main__":
    if sys.argv[1:] in (["--check"], ["--write"]):
        sys.exit(main(sys.argv[1:]))
    unittest.main()
