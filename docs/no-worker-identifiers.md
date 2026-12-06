# The email check of the no-worker-identifiers rule: generated tables

The rule [`no-worker-identifiers`](../.claude/rules/external/no-worker-identifiers.md) bars
every worker or other third-party identifier from every public or potentially public surface
of this repository, and `tools/test-no-worker-identifiers.py` enforces its email class. The
section below, from its start marker to its end marker, is part of the rule and binds as the
rule does. It is generated from the case tables of that suite, and it is kept here, not in the
rule, since every Claude Code session loads the rule at its start and no session loads this
page then. Do not edit the section by hand:
`python3 -I tools/test-no-worker-identifiers.py --write` rewrites it.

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

These 6 places are not read, each pinned by the case or cases named in brackets after it:

- an untracked file (test_an_untracked_file_is_not_read);
- the file that a tracked symbolic link points to, since a tracked symbolic link is scanned only
  by its own target text (test_the_file_that_a_tracked_symbolic_link_points_to_is_not_read);
- the content of a submodule (test_the_content_of_a_submodule_is_not_read and
  test_a_submodule_is_not_read);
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
encoded binary content passes, since the scan neither decompresses nor decodes; the case
test_compressed_or_encoded_content_gives_no_candidate pins this with 1 subtest for each of these
9 compressions and encodings: zlib, gzip, bz2, lzma, base64, hex, utf-16, utf-16-be, and utf-32.
The scan still catches content that holds the address as it is, such as the 8 lines of that case
before they are compressed or encoded.

A surface that is not a file in this tree, such as a pull request title, description, or
comment, lies outside the input of the scan, so no case pins it, and tools/check-pr-text.py
carries no identifier pattern today. The digest of a hit or of a path name lets a reader who
already holds a guess of the address confirm the guess; it does not reveal the address. The
suite holds a path name back only from its own output, and the scan cannot keep a name out of
the output of Git or any other tool. Run as a script, as CI and tools/run_all_checks.sh run it,
the suite prints each failed case or subtest through its own runner, which prints only the name
of the case, a parameter of a subtest that is an integer, a truth value, or None, the category
of the failure, and, for a failure of verify(), its words where they are a literal of the source
that is printable ASCII and gives no candidate, the lines that the scan or the drift check
returned, and digests; for any other exception it prints a fixed phrase and the name of its type
where that type is a builtin of Python, and it never prints a traceback, the message of an
exception, or a value that a self-check compared. For the whole run, it points file descriptors
1 and 2 at a private temporary file, so what a case, a fixture, a child process, a finalizer, or
a warning writes to sys.stdout, sys.stderr, or either descriptor while the cases run is never
printed, and the record of a failed case that wrote output holds only the digest of that output.
An exception that escapes the run, such as a KeyboardInterrupt, prints 1 fixed line, with the
name of its type where that type is a builtin of Python, and the suite exits with status 1. So a
temporary folder path or a checkout path reaches the CI log through no failure. Only these
routes lie outside it, each a way that a byte can reach the output that descriptors 1 and 2
name, or the terminal, other than through those 2 descriptors while they are held: text written
before the runner holds the descriptors, as the interpreter starts, while the suite loads, or
while unittest reads its arguments and loads the cases, such as a traceback of an error at
import or a usage message; text written after the runner points them back, by any code, such as
a thread that a case started, a finalizer, a function run at exit, or a warning at interpreter
exit, and text that a case left in a buffer that the runner does not flush, such as a stream
that the case opened on descriptor 1 or 2 or the output buffer of the C library, which reaches
the output when it is flushed after that; a case that writes to the output other than through
descriptors 1 and 2, itself or through a child process that it starts: through a descriptor or a
stream open on that output from before the hold, such as 1 that code opened at import, 1
inherited from the process that started the suite, descriptor 0 where it is open for writing on
the terminal, the copies of descriptors 1 and 2 that the runner keeps, or the stream that the
runner prints through, or through a file that it opens by name, such as /dev/tty or a path under
/proc that names a descriptor of another process; a process that holds that output from before
the hold, such as a child process that code started at import, which writes to it whenever it
writes; a case that undoes the hold, by pointing descriptor 1 or 2 elsewhere, or that changes
what the runner prints, by changing the runner, its result, or what record_lines() reads, such
as PRODUCED; and a run that does not go through the runner: through another runner, such as
python3 -m unittest, or with --check or --write, where what a case of GeneratedSection that
--check runs writes, and a traceback of an error, are printed as Python prints them. There a
traceback or a message can hold a checkout path or a temporary folder path, and an address that
such a path holds. A crash of the interpreter while the descriptors are held prints none of what
the run wrote, since the held file goes with the process. A label that leaked into the history
of an older pull request and was removed later is held for the maintainer and is out of scope
for the rule's enforcement.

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
Run with --check, the suite reports each such file in the same way, and names each case of
GeneratedSection that does not hold; run with --write, it reads both, checks that each can be
read and written and holds 1 start marker before 1 end marker, and only then writes the section
into each that does not hold it already, 1 after the other, the suite source first. Each write
replaces the whole file, and an OSError in a write does not stop the next: it can leave its
mirror empty or holding only part of its text, the other mirror is written all the same, before
or after it, so the 2 are left apart, and the suite names the mirror whose write went wrong by
its path and the category of its error. Any other exception in a write, such as a
KeyboardInterrupt, stops --write where it is raised, with a traceback.

<!-- generated from the case labels of tools/test-no-worker-identifiers.py: end -->
