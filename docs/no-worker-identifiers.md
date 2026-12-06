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
