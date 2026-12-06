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

Output of a red run. Run as a script, as CI and tools/run_all_checks.sh run it, the suite gives
unittest.main() its own runner, RedactingRunner, whose result, RedactedResult, decides at the
point of output what a failure prints, whatever raised it. For each failed case or subtest it
prints only the name of the case, each parameter of a subtest that is an int, a bool, or None,
the category FAIL or ERROR, and the lines that record_lines() gives: for a failure of verify(),
its words where they are a literal that this source gives verify() and, as ast decodes it, is
printable ASCII that gives no candidate, each line that scan(), drift(), or docstring_drift()
returned in the run, the count line of a report, and the sha256 of each other line and of each
value compared; for any other exception, a bare assert statement, an AssertionError however
raised, an assertion method of unittest, or an error of a library call among them, a fixed
phrase and the name of its type where builtins holds that type. It never prints a traceback, the
message of an exception, or a value that a case compared. It buffers sys.stdout and sys.stderr
for each case, and for the whole run it points file descriptors 1 and 2 at a private temporary
file and prints through a copy of the descriptor of its own stream, so what a case, a fixture, a
child process that inherits the descriptors, a finalizer, or a warning writes during the run to
those 2 descriptors while they are held, or to the buffers of unittest, is not printed; the
record of a failed case that wrote there gains 1 line with the sha256 of that output. A write to
sys.stdout or sys.stderr after a case binds either to another stream does not reach those
buffers, and is printed where that stream leads. The generated section below states, for each
case of PlantedFailure, the kinds of item that its red run prints on each stream, and
test_each_route_prints_only_what_the_section_states runs each of them and compares what it
sees. An exception that escapes the run, such as a KeyboardInterrupt, which unittest
does not catch, prints 1 fixed line, with the name of its type where builtins holds that type,
and makes the process exit with status 1. Each subtest is named through named_subtest(), which
names a text as label() gives it, but the runner prints a text parameter only as its sha256.
What this does not cover, found by following each way that a byte can reach the output that
descriptors 1 and 2 name, or the terminal, other than through those 2 descriptors while run()
holds them: by time, before the hold and after it; during the hold, by what a byte is written
to, another descriptor or stream open on that output, a file opened by name, another process,
or the runner's own printing; and by runs that do not go through run(). Text written before
run() holds the descriptors, as the interpreter starts, while the suite loads, or while
unittest.main() reads its arguments and loads the cases, such as a traceback of an error at
import or a usage message. Text written after run() points them back, by any code, such as a
thread that a case started, a finalizer, a function that atexit runs, or a warning at
interpreter exit, and text that a case left in a buffer that run() does not flush, such as a
stream that the case opened on descriptor 1 or 2 or the output buffer of the C library, which
reaches the output when it is flushed after that. A case that writes to the output other than
through descriptors 1 and 2, itself or through a child process that it starts: through a
descriptor or a stream open on that output from before the hold, such as 1 that code opened at
import, 1 inherited from the process that started the suite, descriptor 0 where it is open for
writing on the terminal, the copies of descriptors 1 and 2 that the runner keeps, or the stream
that the runner prints through, each of which the case can also bind to sys.stdout or
sys.stderr, or through a file that it opens by name, such as /dev/tty or a
path under /proc that names a descriptor of another process. A process that holds that output
from before the hold, such as a child process that code started at import, which writes to it
whenever it writes. A case that undoes the hold, by pointing descriptor 1 or 2 elsewhere, or
that changes what the runner prints, by changing RedactingRunner, RedactedResult, or what
record_lines() reads, such as PRODUCED or VERIFY_WORDS. And a run that does not go through
run(): through another runner, such as python3 -m unittest or an in-process
unittest.TestResult, which prints or holds tracebacks and messages as unittest does, or with
--check or --write, where what a case of GeneratedSection that --check runs writes, and a
traceback of an error, are printed as Python prints them. A crash of the interpreter during the
run prints none of what the run wrote, since the held file goes with the process.

It fails closed: a git ls-files that fails, that cannot be started, or that lists no path, a git
cat-file that fails or that cannot be started, a reply of either that scan() cannot read, and a
listed entry whose stored blob cannot be read, are failures, never a skip. Each such failure is
a fixed category with only an exit code, a symbol from a fixed table, a fixed word, or the name
of a type, never text from the environment: a git ls-files or a git cat-file that fails gives
its exit code; a git that cannot be started gives the errno name of the error, such as ENOENT,
or, when the error carries no errno that the errno module names, the name of the type of the
error; a blob that cannot be read gives missing, when git holds no such object, not a blob, when
the object is of another type, or unexpected reply, when git cat-file does not answer for that
object as requested; a listing that tracked_files() cannot read, and any other error that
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
the output of Git or any other tool.

Run as a script, as CI and tools/run_all_checks.sh run it, the suite prints each failed case or
subtest through its own runner. For the whole run, the runner points file descriptors 1 and 2 at
a private temporary file, and unittest buffers sys.stdout and sys.stderr for each case; what
reaches those descriptors while they are held, or those buffers, stays in the file or the
buffer, and the record of a failed case that wrote there gains the sha256 of what it wrote. What
a red run prints is stated here as it is observed, not as it is meant:
test_each_route_prints_only_what_the_section_states runs the case of PlantedFailure named in
brackets for each of these 20 routes as CI runs the suite, in a child process, with a planted
text that is a path inside a temporary folder and ends in an address, sorts each line of its
standard error and of its standard output that is not blank into a kind, and does not hold when
the kinds that it sees for a route differ from those stated for it here. The frame is the mark
of the outcome of the case, F or E; rules of equals signs or hyphens; the count of cases run and
the time that they took; and the outcome line, FAILED and the count of failures or errors. Each
route, and the kinds of item that reach each stream:

- a bare assert statement (test_an_assert_statement). Standard error: the frame; the category of
  the failure and the id of the case; a fixed phrase and the name of the type of the exception,
  which builtins holds. Standard output: nothing.
- an AssertionError that the case raises (test_an_assertion_error_raised). Standard error: the
  frame; the category of the failure and the id of the case; a fixed phrase and the name of the
  type of the exception, which builtins holds. Standard output: nothing.
- assertEqual() of unittest (test_an_assert_equal). Standard error: the frame; the category of
  the failure and the id of the case; a fixed phrase and the name of the type of the exception,
  which builtins holds. Standard output: nothing.
- an uncaught exception of a library call that reads the planted text as a path
  (test_an_uncaught_exception_of_a_library_call). Standard error: the frame; the category of the
  failure and the id of the case; a fixed phrase and the name of the type of the exception,
  which builtins holds. Standard output: nothing.
- a raw subTest() of unittest whose parameters hold an integer, a truth value, None, and the
  planted text (test_a_failing_subtest). Standard error: the frame; the category of the failure
  and the id of the case, with each parameter of its subtest shown as it is where it is an
  integer, a truth value, or None, and as its sha256 where it is a text; a fixed phrase and the
  name of the type of the exception, which builtins holds. Standard output: nothing.
- an error in setUp() (test_an_error_in_set_up). Standard error: the frame; the category of the
  failure and the id of the case; a fixed phrase and the name of the type of the exception,
  which builtins holds. Standard output: nothing.
- a failing verify() call that compares the planted text
  (test_a_failing_verify_that_compares_a_value). Standard error: the frame; the category of the
  failure and the id of the case; the words that the case gave verify(), a literal of the source
  that is printable ASCII and gives no candidate; the sha256 of the value that verify()
  compared. Standard output: nothing.
- a report given lines that no producer returned
  (test_a_report_given_lines_that_no_producer_returned). Standard error: the frame; the category
  of the failure and the id of the case; the count line of the report; a fixed phrase and the
  sha256 of each line of the words of verify() that is no literal and that no producer returned.
  Standard output: nothing.
- a report of the scan of a repository whose file holds the planted text
  (test_a_report_of_the_scan). Standard error: the frame; the category of the failure and the id
  of the case; the count line of the report; each line that the scan returned, which names a
  path inside the scanned repository, a line number, and the digest of a hit. Standard output:
  nothing.
- a report of the drift check of mirrors whose section holds the planted text
  (test_a_report_of_the_drift_check). Standard error: the frame; the category of the failure and
  the id of the case; the count line of the report; each line that the drift check returned,
  which names the repository-relative path of a mirror and digests. Standard output: nothing.
- words of verify() that are no literal (test_words_that_are_no_literal). Standard error: the
  frame; the category of the failure and the id of the case; a fixed phrase and the sha256 of
  each line of the words of verify() that is no literal and that no producer returned. Standard
  output: nothing.
- words of verify() that adjacent literals assemble into an address
  (test_words_assembled_from_adjacent_literals). Standard error: the frame; the category of the
  failure and the id of the case; a fixed phrase and the sha256 of each line of the words of
  verify() that is no literal and that no producer returned. Standard output: nothing.
- output that the case writes to sys.stdout and sys.stderr while unittest buffers them
  (test_output_that_a_failing_case_writes). Standard error: the frame; the category of the
  failure and the id of the case; the words that the case gave verify(), a literal of the source
  that is printable ASCII and gives no candidate; the sha256 of what the case wrote, held back.
  Standard output: nothing.
- a write to file descriptor 1 (test_a_write_to_file_descriptor_1). Standard error: the frame;
  the category of the failure and the id of the case; the words that the case gave verify(), a
  literal of the source that is printable ASCII and gives no candidate; the sha256 of what the
  case wrote, held back. Standard output: nothing.
- a write to file descriptor 2 (test_a_write_to_file_descriptor_2). Standard error: the frame;
  the category of the failure and the id of the case; the words that the case gave verify(), a
  literal of the source that is printable ASCII and gives no candidate; the sha256 of what the
  case wrote, held back. Standard output: nothing.
- output of a child process that inherits descriptors 1 and 2 (test_output_of_a_child_process).
  Standard error: the frame; the category of the failure and the id of the case; the words that
  the case gave verify(), a literal of the source that is printable ASCII and gives no
  candidate; the sha256 of what the case wrote, held back. Standard output: nothing.
- a print to the 2 streams that Python started with
  (test_a_print_to_the_streams_that_python_started_with). Standard error: the frame; the
  category of the failure and the id of the case; the words that the case gave verify(), a
  literal of the source that is printable ASCII and gives no candidate; the sha256 of what the
  case wrote, held back. Standard output: nothing.
- an exception of a type that builtins does not hold
  (test_an_exception_of_a_type_that_builtins_does_not_hold). Standard error: the frame; the
  category of the failure and the id of the case; a fixed phrase that says that builtins does
  not hold the type of the exception. Standard output: nothing.
- a KeyboardInterrupt that escapes the runner (test_an_exception_that_escapes_the_runner).
  Standard error: 1 fixed line with the name of the type of the exception that escaped the run.
  Standard output: nothing.
- writes to sys.stdout and sys.stderr after the case binds them to streams on 2 descriptors that
  it inherited from the process that started the suite, open on its output from before the hold
  (test_writes_to_streams_bound_from_before_the_hold). Standard error: the frame; the category
  of the failure and the id of the case; the words that the case gave verify(), a literal of the
  source that is printable ASCII and gives no candidate; a line of other text; the planted text,
  a path inside a temporary folder that ends in an address. Standard output: a line of other
  text; the planted text, a path inside a temporary folder that ends in an address.

Of these routes, by the case that runs each, other text reaches the output only through
test_writes_to_streams_bound_from_before_the_hold, the planted text only through
test_writes_to_streams_bound_from_before_the_hold, and the path of the checkout through none.

Routes that bypass the hold lie outside what the runner holds back, and what they write reaches
the output as it is written, a traceback, the message of an exception, a checkout path, a
temporary folder path, or an address that such a path holds included; of them, only the last
route above, which binds sys.stdout and sys.stderr to such streams, is observed. Each is a way
that a byte can reach the output that descriptors 1 and 2 name, or the terminal, other than
through those 2 descriptors while they are held or the buffers of unittest: text written before
the runner holds the descriptors, as the interpreter starts, while the suite loads, or while
unittest reads its arguments and loads the cases, such as a traceback of an error at import or a
usage message; text written after the runner points them back, by any code, such as a thread
that a case started, a finalizer, a function run at exit, or a warning at interpreter exit, and
text that a case left in a buffer that the runner does not flush, such as a stream that the case
opened on descriptor 1 or 2 or the output buffer of the C library, which reaches the output when
it is flushed after that; a case that writes to the output other than through descriptors 1 and
2, itself or through a child process that it starts: through a descriptor or a stream open on
that output from before the hold, such as 1 that code opened at import, 1 inherited from the
process that started the suite, descriptor 0 where it is open for writing on the terminal, the
copies of descriptors 1 and 2 that the runner keeps, or the stream that the runner prints
through, each of which the case can also bind to sys.stdout or sys.stderr, or through a file
that it opens by name, such as /dev/tty or a path under /proc that names a descriptor of another
process; a process that holds that output from before the hold, such as a child process that
code started at import, which writes to it whenever it writes; a case that undoes the hold, by
pointing descriptor 1 or 2 elsewhere, or that changes what the runner prints, by changing the
runner, its result, or what record_lines() reads, such as PRODUCED; and a run that does not go
through the runner: through another runner, such as python3 -m unittest, or with --check or
--write, where what a case of GeneratedSection that --check runs writes, and a traceback of an
error, are printed as Python prints them. There a traceback or a message can hold a checkout
path or a temporary folder path, and an address that such a path holds. A crash of the
interpreter while the descriptors are held prints none of what the run wrote, since the held
file goes with the process. A label that leaked into the history of an older pull request and
was removed later is held for the maintainer and is out of scope for the rule's enforcement.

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
replaces the whole file, and an OSError in a write does not stop the writes after it: it can
leave its mirror empty or truncated, holding only part of its text, a later mirror whose section
differs is still written, so the 2 can be left apart, and the suite names the mirror whose write
went wrong by its path, the words write failed, the file may be empty or truncated, and the
category of its error. Any other exception in a write, such as a KeyboardInterrupt, stops
--write where it is raised, with a traceback.

<!-- generated from the case labels of tools/test-no-worker-identifiers.py: end -->
"""
import ast
import base64
import builtins
import bz2
import contextlib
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


def error_category(error):
    """The fixed category of the OSError error: its errno name, or the name of its type.

    The errno name, such as ENOENT, comes from the fixed table of the errno module; an error whose
    errno that table does not name gives the name of its type. Neither holds text from the
    environment, so no message, path, or error text of the system that the error carries is used.
    """
    name = errno.errorcode.get(error.errno) if isinstance(error.errno, int) else None
    return name or type(error).__name__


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


def path_label(rel):
    """The name of rel in a failure: path sha256 and the digest of its name, or printable_path(rel).

    The digest stands for the path whenever its name holds a hit, so that no failure copies it;
    any other path is written by printable_path(), so that no failure holds a control character.
    """
    name = os.fsencode(rel)
    if hits_in(name):
        return "path sha256 " + digest(name)
    return printable_path(rel)


def scan(root, allowlist, git=GIT):
    """(failures, number of blobs read) for the stored blobs and path names of the entries at root.

    The content of each entry is its stored blob, from stored_blobs(), never the working copy. A
    hit in a file passes on a line that allowlist holds for that file. A failure is a line of
    text: a hit in a path name as a digest of the path and of the hit, a hit in a file as
    path:line: and a digest, a blob that cannot be read with its fixed category, a stale
    allowlist entry, a git ls-files or a git cat-file that fails with its exit code, a git that
    cannot be started with the category of its error, a git ls-files that lists no path, or a
    reply of git that scan() cannot read. scan() is the boundary for every reply of git: a listing
    that tracked_files() gives as unexpected reply, and any other error that tracked_files() or
    stored_blobs() raises, give the fixed line git ls-files gave an unexpected reply or git
    cat-file gave an unexpected reply, for the step that raised it, with no text of the error. No
    failure holds the text of a hit or of its line, a path whose name holds a hit is named only
    by the digest of its name, any other path is written by printable_path(), so each failure is
    1 line with no control character, and no failure holds a diagnostic of git, the message of
    an exception, the error text of the system, or the path of root or of git.
    """
    try:
        entries = tracked_files(root, git)
    except subprocess.CalledProcessError as error:
        return ["git ls-files failed: exit {}".format(error.returncode)], 0
    except OSError as error:
        return ["git ls-files failed: git could not be started: {}".format(error_category(error))], 0
    except Exception:
        return ["git ls-files gave an unexpected reply"], 0
    if isinstance(entries, str):
        return ["git ls-files gave an unexpected reply"], 0
    if not entries:
        return ["git ls-files listed no file"], 0
    names = sorted({name for _, mode, name in entries if mode not in UNREAD_MODES})
    try:
        blobs = stored_blobs(root, names, git)
    except subprocess.CalledProcessError as error:
        return ["git cat-file failed: exit {}".format(error.returncode)], 0
    except OSError as error:
        return ["git cat-file failed: git could not be started: {}".format(error_category(error))], 0
    except Exception:
        return ["git cat-file gave an unexpected reply"], 0
    failures = []
    read = 0
    used = set()
    for rel, mode, object_name in entries:
        name = os.fsencode(rel)
        name_hits = hits_in(name)
        label = "path sha256 " + digest(name) if name_hits else printable_path(rel)
        for _, _, _, hit in name_hits:
            failures.append("{}: email-shaped text in the path name, sha256 {}".format(label, hit))
        if mode in UNREAD_MODES:
            continue
        data = blobs[object_name]
        if isinstance(data, str):
            failures.append("{}: unreadable: {}".format(label, data))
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
            failures.append("{}:{}: email-shaped text, sha256 {}".format(label, number, hit))
    for rel, lines in sorted(allowlist.items()):
        rel_label = path_label(rel)
        for position, line in enumerate(lines, 1):
            if (rel, line.encode("utf-8")) not in used:
                failures.append("{}: stale allowlist entry {}, no line that holds a hit, sha256 {}".format(
                    rel_label, position, digest(line.encode("utf-8"))))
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
# gives; each key is named, beside the code that observes it, in observed_keys(). The 2nd key of
# the submodule row is a separate observation: a submodule entry whose object the repository does
# not hold, with no address in it.
NOT_READ = (
    place_row(("an untracked file",), ("test_an_untracked_file_is_not_read",), (("an untracked file",),)),
    place_row(("the file that a tracked symbolic link points to",
               "since a tracked symbolic link is scanned only by its own target text"),
              ("test_the_file_that_a_tracked_symbolic_link_points_to_is_not_read",),
              (("the file that a tracked symbolic link points to",
                "since a tracked symbolic link is scanned only by its own target text"),)),
    place_row(("the content of a submodule",),
              ("test_the_content_of_a_submodule_is_not_read", "test_a_submodule_is_not_read"),
              (("the content of a submodule",), ("the object of a submodule",))),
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
    marker in it is written as plain; with in_domain, each marker lies after the at sign of its text."""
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
SECTION_SHA256 = "dc5daeaaa305242721e23a229f0cbfe99148e6fc3547c30f28a9089fc6ea1f0f"
# The sentence that replaces main's lines 75 to 143, read with each run of whitespace as 1 space;
# its link is relative to the folder of the rule.
RULE_POINTER = ("The generated section of [`" + PAGE + "`](../../../" + PAGE + "), from its start"
                " marker to its end marker, states the spellings that the scan catches, the residual,"
                " and the accepted false failures, and it is part of this rule and binds as this rule"
                " does.")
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


class Failed(AssertionError):
    """The failure that verify() raises: its words and the full sha256 of each value it compared.

    Its text, as an in-process unittest result holds it, is the words and then each digest;
    RedactingRunner prints neither that text nor the words as given, only what record_lines()
    gives for it.
    """

    def __init__(self, words, digests):
        self.words = words if isinstance(words, str) else repr(words)
        self.digests = tuple(digests)
        super().__init__(" ".join([self.words] + ["sha256 " + value for value in self.digests]))


def verify(case, holds, words, *values):
    """The way that an assertion of this suite fails: unless holds, raise Failed for case.

    Its record is words, then, for each of values, the full sha256 of that value, its bytes, its
    text in UTF-8, or the UTF-8 of its repr(). words is a text written in the call, or a report of
    tree_report() or mirror_report(). What a failure prints is decided by RedactedResult and
    record_lines(), not here: a text that the call gives as its words reaches the output only
    where it is a literal of verify() in this source or a line that a producer returned.
    """
    if holds:
        return
    shown = []
    for value in values:
        if isinstance(value, bytes):
            data = value
        elif isinstance(value, str):
            data = value.encode("utf-8", "backslashreplace")
        else:
            data = repr(value).encode("utf-8", "backslashreplace")
        shown.append(hashlib.sha256(data).hexdigest())
    raise Failed(words, shown)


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


VERIFY_WORDS = []


def literal_words(source):
    """The texts that the Python source text source gives verify() as its words, each a literal
    that is printable ASCII and gives no candidate.

    Each is the 3rd argument of a call of verify() where that argument is a text written in the
    source, as ast decodes it. The tree case reads the bytes of the file, not that decoded text,
    so a literal assembled from adjacent literals, or 1 that writes a character as an escape, can
    give a candidate that the file bytes do not hold; each decoded text is therefore checked
    again, as label() checks a text, and a text that gives a candidate, or that holds a character
    that is not printable ASCII, is left out, so record_lines() prints it only as its sha256.
    Empty when source cannot be parsed.
    """
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return frozenset()
    return frozenset(
        node.args[2].value for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "verify"
        and len(node.args) > 2 and isinstance(node.args[2], ast.Constant) and isinstance(node.args[2].value, str)
        and label(node.args[2].value) == node.args[2].value)


def verify_words():
    """The texts that the source of this suite gives verify() as its words, as literal_words()
    gives them.

    Read with ast from the file of this suite, never run; that file is tracked and scanned as
    every other file is. Empty when the file cannot be read or parsed.
    """
    if not VERIFY_WORDS:
        try:
            source = Path(__file__).read_text(encoding="utf-8")
        except (OSError, UnicodeError, ValueError):
            source = ""
        VERIFY_WORDS.append(literal_words(source))
    return VERIFY_WORDS[0]


# Each line that scan(), drift(), or docstring_drift() has returned in this process, which
# record_lines() prints as it is. Each such line names a path, a line number, a digest, or a fixed
# category, as each of those functions states, never the text of a file, of a hit, or of the
# section. Only producing() adds to it, around those 3 functions.
PRODUCED = set()
# The count line that starts a report of tree_report() or of mirror_report(): fixed words and counts.
REPORT_HEADS = (re.compile(r"[0-9]+ failure\(s\) in [0-9]+ files read:"),
                re.compile(r"[0-9]+ mirror\(s\) differ from the generated section:"))
DIGEST_TEXT = re.compile(r"[0-9a-f]{64}")
DOTTED_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*")
HOLDER_NAME = re.compile(r"(?:setUpClass|tearDownClass|setUpModule|tearDownModule) \(" + DOTTED_NAME.pattern + r"\)")


def producing(function, lines):
    """function, with each text line that lines() takes from what it returns added to PRODUCED."""
    def produced(*args, **kwargs):
        result = function(*args, **kwargs)
        PRODUCED.update(line for line in lines(result) if type(line) is str)
        return result
    produced.__name__, produced.__doc__, produced.__wrapped__ = function.__name__, function.__doc__, function
    return produced


def text_digest(value):
    """sha256 and the full sha256 of value: of its UTF-8 when it is a text, else of its repr()."""
    try:
        text = str.__str__(value) if isinstance(value, str) else repr(value)
    except Exception:
        text = ""
    return "sha256 " + hashlib.sha256(text.encode("utf-8", "backslashreplace")).hexdigest()


def record_lines(error):
    """The lines that RedactedResult prints for the exception error of a failed case or subtest.

    For Failed, raised by verify(): its words where they are 1 of verify_words(); else each line
    of them that PRODUCED holds or that is the count line of a report, and, in place of each other
    line, a fixed phrase and its sha256; then each digest of a value compared, as sha256 and 64
    hexadecimal digits, or, for a value of a Failed that verify() did not raise that is no such
    digest, the sha256 that text_digest() gives for it. For any other
    exception: a fixed phrase, with the name of its type where builtins holds that type. So no
    message of an exception, no traceback, and no value that a case compared reaches the output.
    """
    if isinstance(error, Failed):
        words = error.words if type(error.words) is str else ""
        if words in verify_words():
            lines = [words]
        else:
            lines = [line if line in PRODUCED or any(head.fullmatch(line) for head in REPORT_HEADS)
                     else "a line that is no literal of verify() and that no producer returned, "
                     + text_digest(line) for line in words.split("\n")]
        return lines + ["sha256 " + value if type(value) is str and DIGEST_TEXT.fullmatch(value)
                        else text_digest(value) for value in error.digests]
    kind = type(error)
    if getattr(builtins, kind.__name__, None) is kind:
        return ["an exception that is no failure of verify(), its message and traceback held back: "
                + kind.__name__]
    return ["an exception that is no failure of verify(), of a type that builtins does not hold, its"
            " message and traceback held back"]


def dotted(text):
    """text as it is when it is ASCII identifiers joined by dots, or a class or module fixture
    name of unittest, else as text_digest() gives it."""
    if type(text) is str and (DOTTED_NAME.fullmatch(text) or HOLDER_NAME.fullmatch(text)):
        return text
    return text_digest(text)


def case_name(test):
    """The name under which RedactedResult prints test: its id, and for a subtest its parameters.

    An id, and a parameter name, that is not ASCII identifiers joined by dots is printed as its
    sha256. A parameter value is printed as it is when its type is int or bool, or when it is
    None, and as its sha256 otherwise, a text included; the message of a subtest is printed as its
    sha256 too.
    """
    case = getattr(test, "test_case", None)
    if not isinstance(case, unittest.TestCase):
        return dotted(test.id())
    parts = [dotted(case.id())]
    message = getattr(test, "_message", None)
    if message is not None and message is not getattr(unittest.case, "_subtest_msg_sentinel", None):
        parts.append("[" + text_digest(message) + "]")
    params = getattr(test, "params", None)
    for key, value in (params.items() if hasattr(params, "items") else ()):
        if value is None or type(value) is bool:
            shown = "None" if value is None else ("True" if value else "False")
        elif type(value) is int:
            shown = int.__repr__(value)
        else:
            shown = text_digest(value)
        parts.append(dotted(key) + "=" + shown)
    return " ".join(parts)


def flush_streams(*streams):
    """Flush each of streams and the 2 streams that Python started with, sys.__stdout__ and
    sys.__stderr__, so that text they still buffer reaches their file descriptors now. A stream
    that is None, or whose flush fails, is passed over."""
    for stream in streams + (sys.__stdout__, sys.__stderr__):
        try:
            if stream is not None:
                stream.flush()
        except Exception:
            pass


def held_digest(texts, held, start):
    """The full sha256 of the texts that a case wrote to its buffers, each in UTF-8, and then of
    the bytes of the file held from the offset start to its end."""
    sha = hashlib.sha256()
    for text in texts:
        sha.update(text.encode("utf-8", "backslashreplace"))
    end = os.fstat(held.fileno()).st_size
    while start < end:
        chunk = os.pread(held.fileno(), min(1 << 20, end - start), start)
        if not chunk:
            break
        sha.update(chunk)
        start += len(chunk)
    return sha.hexdigest()


# The words of the line that RedactedResult adds to the record of a failed case or subtest that
# wrote output, before the sha256 of that output.
HELD_OUTPUT = "what the case wrote, held back: sha256 "
# The words of the 1 line that RedactingRunner prints when an exception escapes the run, then a
# colon and the name of its type where builtins holds that type, or fixed words where it does not.
ESCAPED_RUN = "the run stopped on an exception that escaped the runner, its message and traceback held back"
# The kinds of item that a red run of 1 case of PlantedFailure was observed to print, by key: the
# words that the section gives the kind, and the pattern of a whole line of that kind, or None for
# a kind that output_kinds() finds another way. A line of none of these kinds is other text; blank
# lines are no item. The section names a kind only where a row of OUTPUT_ROUTES states it, and
# test_each_route_prints_only_what_the_section_states runs each route and compares what it sees.
OUTPUT_KINDS = (
    ("mark", "the mark of the outcome of the case, F or E", r"[FE]"),
    ("rule", "rules of equals signs or hyphens", r"=+|-+"),
    ("ran", "the count of cases run and the time that they took", r"Ran [0-9]+ tests? in [0-9]+\.[0-9]+s"),
    ("outcome", "the outcome line, FAILED and the count of failures or errors",
     r"FAILED \((?:failures|errors)=[0-9]+\)"),
    ("case", "the category of the failure and the id of the case",
     r"(?:FAIL|ERROR): __main__\.PlantedFailure\.[A-Za-z0-9_]+"),
    ("subtest", "the category of the failure and the id of the case, with each parameter of its"
     " subtest shown as it is where it is an integer, a truth value, or None, and as its sha256 where"
     " it is a text", r"(?:FAIL|ERROR): __main__\.PlantedFailure\.[A-Za-z0-9_]+"
     r"(?: [A-Za-z_][A-Za-z0-9_]*=(?:-?[0-9]+|True|False|None|sha256 [0-9a-f]{64}))+"),
    ("words", "the words that the case gave verify(), a literal of the source that is printable ASCII"
     " and gives no candidate", None),
    ("value", "the sha256 of the value that verify() compared", r"sha256 [0-9a-f]{64}"),
    ("head", "the count line of the report", "|".join(head.pattern for head in REPORT_HEADS)),
    ("scan", "each line that the scan returned, which names a path inside the scanned repository, a"
     " line number, and the digest of a hit",
     r"[A-Za-z0-9_.-][A-Za-z0-9_./-]*:[0-9]+: email-shaped text, sha256 [0-9a-f]{16}"),
    ("drift", "each line that the drift check returned, which names the repository-relative path of a"
     " mirror and digests", "(?:" + "|".join(re.escape(rel) for rel in MIRRORS) + ")"
     r": section sha256 [0-9a-f]{16}, not the generated sha256 [0-9a-f]{16}"),
    ("unproduced", "a fixed phrase and the sha256 of each line of the words of verify() that is no"
     " literal and that no producer returned",
     r"a line that is no literal of verify\(\) and that no producer returned, sha256 [0-9a-f]{64}"),
    ("builtin", "a fixed phrase and the name of the type of the exception, which builtins holds",
     r"an exception that is no failure of verify\(\), its message and traceback held back: [A-Za-z_][A-Za-z0-9_]*"),
    ("foreign", "a fixed phrase that says that builtins does not hold the type of the exception",
     re.escape("an exception that is no failure of verify(), of a type that builtins does not hold, its"
               " message and traceback held back")),
    ("held", "the sha256 of what the case wrote, held back", re.escape(HELD_OUTPUT) + r"[0-9a-f]{64}"),
    ("escaped", "1 fixed line with the name of the type of the exception that escaped the run",
     re.escape(ESCAPED_RUN) + r": [A-Za-z_][A-Za-z0-9_]*"),
    ("other", "a line of other text", None),
    ("planted", "the planted text, a path inside a temporary folder that ends in an address", None),
    ("checkout", "the path of the checkout", None),
)
# The kinds of the frame that unittest prints around the record of a failed case, and FRAME, the
# short name under which the rows of OUTPUT_ROUTES give them.
FRAME_KINDS = ("mark", "rule", "ran", "outcome")
FRAME = FRAME_KINDS
# Each route by which a case of this suite can go red, as observed through its case of
# PlantedFailure run as CI runs the suite: (the words that the section gives it, the name of that
# case, the kinds of OUTPUT_KINDS that reach standard error, the kinds that reach standard output).
# The section states these kinds and no other, and
# test_each_route_prints_only_what_the_section_states does not hold when what a run prints differs.
OUTPUT_ROUTES = (
    ("a bare assert statement", "test_an_assert_statement", FRAME + ("case", "builtin"), ()),
    ("an AssertionError that the case raises", "test_an_assertion_error_raised", FRAME + ("case", "builtin"), ()),
    ("assertEqual() of unittest", "test_an_assert_equal", FRAME + ("case", "builtin"), ()),
    ("an uncaught exception of a library call that reads the planted text as a path",
     "test_an_uncaught_exception_of_a_library_call", FRAME + ("case", "builtin"), ()),
    ("a raw subTest() of unittest whose parameters hold an integer, a truth value, None, and the"
     " planted text", "test_a_failing_subtest", FRAME + ("subtest", "builtin"), ()),
    ("an error in setUp()", "test_an_error_in_set_up", FRAME + ("case", "builtin"), ()),
    ("a failing verify() call that compares the planted text", "test_a_failing_verify_that_compares_a_value",
     FRAME + ("case", "words", "value"), ()),
    ("a report given lines that no producer returned", "test_a_report_given_lines_that_no_producer_returned",
     FRAME + ("case", "head", "unproduced"), ()),
    ("a report of the scan of a repository whose file holds the planted text",
     "test_a_report_of_the_scan", FRAME + ("case", "head", "scan"), ()),
    ("a report of the drift check of mirrors whose section holds the planted text",
     "test_a_report_of_the_drift_check", FRAME + ("case", "head", "drift"), ()),
    ("words of verify() that are no literal", "test_words_that_are_no_literal", FRAME + ("case", "unproduced"), ()),
    ("words of verify() that adjacent literals assemble into an address",
     "test_words_assembled_from_adjacent_literals", FRAME + ("case", "unproduced"), ()),
    ("output that the case writes to sys.stdout and sys.stderr while unittest buffers them",
     "test_output_that_a_failing_case_writes", FRAME + ("case", "words", "held"), ()),
    ("a write to file descriptor 1", "test_a_write_to_file_descriptor_1", FRAME + ("case", "words", "held"), ()),
    ("a write to file descriptor 2", "test_a_write_to_file_descriptor_2", FRAME + ("case", "words", "held"), ()),
    ("output of a child process that inherits descriptors 1 and 2", "test_output_of_a_child_process",
     FRAME + ("case", "words", "held"), ()),
    ("a print to the 2 streams that Python started with",
     "test_a_print_to_the_streams_that_python_started_with", FRAME + ("case", "words", "held"), ()),
    ("an exception of a type that builtins does not hold", "test_an_exception_of_a_type_that_builtins_does_not_hold",
     FRAME + ("case", "foreign"), ()),
    ("a KeyboardInterrupt that escapes the runner", "test_an_exception_that_escapes_the_runner", ("escaped",), ()),
    ("writes to sys.stdout and sys.stderr after the case binds them to streams on 2 descriptors that it"
     " inherited from the process that started the suite, open on its output from before the hold",
     "test_writes_to_streams_bound_from_before_the_hold", FRAME + ("case", "words", "other", "planted"),
     ("other", "planted")),
)


def output_kinds(data, token):
    """The keys of OUTPUT_KINDS for what the bytes data, 1 stream of a planted run, holds.

    Each line that is not blank gives the first kind whose pattern matches the whole line, or
    words where it is 1 of verify_words(), or other; then planted where data holds token, the
    random token of the planted text, and checkout where it holds the path of this checkout.
    """
    patterns = [(key, re.compile(pattern)) for key, _, pattern in OUTPUT_KINDS if pattern is not None]
    found = set()
    text = data.decode("utf-8", "backslashreplace")
    for line in text.split("\n"):
        line = line.rstrip("\r")
        if not line:
            continue
        key = next((key for key, pattern in patterns if pattern.fullmatch(line)), None)
        if key is None:
            key = "words" if line in verify_words() else "other"
        found.add(key)
    if token.encode("ascii") in data:
        found.add("planted")
    if os.fsencode(str(ROOT)) in data:
        found.add("checkout")
    return found


def route_items(keys):
    """The words of the kinds keys, in the order of OUTPUT_KINDS, the frame as 1 item, or nothing."""
    keys = set(keys)
    items = []
    if set(FRAME_KINDS) <= keys:
        items.append("the frame")
        keys -= set(FRAME_KINDS)
    items += [words for key, words, _ in OUTPUT_KINDS if key in keys]
    return "; ".join(items) if items else "nothing"


def route_bullets():
    """1 bullet for each row of OUTPUT_ROUTES: its words and case, then what reaches each stream."""
    return "\n".join(textwrap.fill("{} ({}). Standard error: {}. Standard output: {}.".format(
        words, name, route_items(error), route_items(output)), SECTION_WIDTH, initial_indent="- ",
        subsequent_indent="  ", break_long_words=False, break_on_hyphens=False)
        for words, name, error, output in OUTPUT_ROUTES)


def routes_holding(key):
    """The name of the case of each row of OUTPUT_ROUTES that states the kind key on either stream."""
    return [name for _, name, error, output in OUTPUT_ROUTES if key in error or key in output]


def listed(items):
    """items as a list in words: none, 1 item, 2 joined by and, or more as series() gives them."""
    items = list(items)
    if not items:
        return "none"
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return items[0] + " and " + items[1]
    return series(items)


# The case that runs each row of OUTPUT_ROUTES and compares what it sees with what the row states.
ROUTES_CASE = "test_each_route_prints_only_what_the_section_states"


def reached(key):
    """How the kind key reaches the output on the rows of OUTPUT_ROUTES, in words."""
    routes = routes_holding(key)
    return "only through " + listed(routes) if routes else "through none"


def frame_words():
    """The words of the kinds of the frame, in the order of OUTPUT_KINDS, joined by semicolons."""
    items = [words for key, words, _ in OUTPUT_KINDS if key in FRAME_KINDS]
    return "; ".join(items[:-1]) + "; and " + items[-1]


class RedactedResult(unittest.TextTestResult):
    """The result of RedactingRunner, which decides at the point of output what a failure prints.

    addFailure(), addError(), and addSubTest() each record a failed case or subtest by
    case_name() and the lines of record_lines() alone, whatever the exception, and printErrors()
    prints only those, under FAIL or ERROR; the message of the exception, its traceback, and the
    values that the case compared are never formatted. None of them asks unittest to mirror what
    the case wrote, so, with the buffer that RedactingRunner sets, that output is dropped. While
    RedactingRunner runs, held is the file that file descriptors 1 and 2 point to, and for each
    case, and each class or module fixture, that writes output and fails, the record gains 1 line,
    HELD_OUTPUT and the sha256 of what it wrote to sys.stdout, sys.stderr, and the 2 descriptors;
    that output itself is never printed. A skip and an expected failure are recorded with fixed
    words, and each duration by case_name().
    """

    held = None

    def getDescription(self, test):
        return case_name(test)

    def _setupStdout(self):
        super()._setupStdout()
        if self.held is not None and self.buffer:
            flush_streams(self._original_stdout, self._original_stderr)
            self.held_from = (os.fstat(self.held.fileno()).st_size, len(self.failures), len(self.errors))

    def _restoreStdout(self):
        if self.held is not None and self.buffer and getattr(self, "held_from", None) is not None:
            flush_streams(self._original_stdout, self._original_stderr)
            start, failures, errors = self.held_from
            self.held_from = None
            texts = [buffer.getvalue() for buffer in (self._stdout_buffer, self._stderr_buffer)
                     if buffer is not None]
            if any(texts) or os.fstat(self.held.fileno()).st_size > start:
                line = HELD_OUTPUT + held_digest(texts, self.held, start)
                for records, first in ((self.failures, failures), (self.errors, errors)):
                    for index in range(first, len(records)):
                        records[index] = (records[index][0], records[index][1] + "\n" + line)
        super()._restoreStdout()

    def failed(self, shown, test, err):
        if getattr(self, "failfast", False):
            self.stop()
        failure_type = getattr(test, "failureException", None)
        if not (isinstance(failure_type, type) and issubclass(failure_type, BaseException)):
            failure_type = AssertionError
        failure = isinstance(err[0], type) and issubclass(err[0], failure_type)
        (self.failures if failure else self.errors).append((shown, "\n".join(record_lines(err[1]))))
        word = "FAIL" if failure else "ERROR"
        if self.showAll:
            self.stream.writeln(("\n  " + case_name(shown) + " ... " if shown is not test else "") + word)
        elif self.dots:
            self.stream.write(word[0])
        self.stream.flush()

    def addFailure(self, test, err):
        self.failed(test, test, err)

    def addError(self, test, err):
        self.failed(test, test, err)

    def addSubTest(self, test, subtest, err):
        if err is not None:
            self.failed(subtest, test, err)

    def addSkip(self, test, reason):
        self.skipped.append((test, "skipped, its reason held back"))
        if self.showAll:
            self.stream.writeln("skipped")
        elif self.dots:
            self.stream.write("s")
        self.stream.flush()

    def addExpectedFailure(self, test, err):
        self.expectedFailures.append((test, "an expected failure, its record held back"))
        if self.showAll:
            self.stream.writeln("expected failure")
        elif self.dots:
            self.stream.write("x")
        self.stream.flush()

    def addDuration(self, test, elapsed):
        if hasattr(self, "collectedDurations"):
            self.collectedDurations.append((case_name(test), elapsed))


class RedactingRunner(unittest.TextTestRunner):
    """The runner that this suite gives unittest.main(): RedactedResult, with each case buffered
    and file descriptors 1 and 2 held for the whole run.

    run() flushes the streams, points descriptors 1 and 2 at 1 private temporary file, and only
    then runs the cases; when the run ends, by any route, it flushes them again and points both
    back. So what a case, a fixture, a child process that inherits the descriptors, a finalizer,
    or a warning writes to either descriptor during the run lands in that file, which is never
    printed and is removed when the run ends. The runner prints through a copy of the descriptor
    of its own stream, taken before the descriptors are held, when that stream is the standard
    output or the standard error. An exception that escapes the run, such as a KeyboardInterrupt
    that a case raises, which unittest does not catch, is printed as 1 line, ESCAPED_RUN and the
    name of its type where builtins holds that type, never its message or traceback, and the
    process exits with status 1.
    """

    resultclass = RedactedResult

    def __init__(self, *args, **kwargs):
        kwargs.pop("resultclass", None)
        kwargs.update(buffer=True, tb_locals=False)
        super().__init__(*args, **kwargs)
        self.held = None

    def _makeResult(self):
        result = super()._makeResult()
        result.held = self.held
        return result

    def run(self, test):
        shown = self.stream
        saved = []
        copy = None
        try:
            try:
                own = shown.fileno()
            except (AttributeError, OSError, ValueError):
                own = None
            flush_streams(shown)
            self.held = tempfile.TemporaryFile()
            for descriptor in (1, 2):
                saved.append((descriptor, os.dup(descriptor)))
            if own in (1, 2):
                copy = open(os.dup(dict(saved)[own]), "w", encoding=getattr(shown, "encoding", None) or "utf-8",
                            errors="backslashreplace", closefd=True)
                self.stream = unittest.runner._WritelnDecorator(copy)
            for descriptor in (1, 2):
                os.dup2(self.held.fileno(), descriptor)
            return super().run(test)
        except BaseException as error:
            kind = type(error)
            line = ESCAPED_RUN + (": " + kind.__name__ if getattr(builtins, kind.__name__, None) is kind
                                  else ", of a type that builtins does not hold")
            try:
                self.stream.writeln(line)
                self.stream.flush()
            except Exception:
                pass
            raise SystemExit(1) from None
        finally:
            flush_streams(shown)
            for descriptor, kept in saved:
                os.dup2(kept, descriptor)
                os.close(kept)
            if copy is not None:
                try:
                    copy.close()
                except OSError:
                    pass
            self.stream = shown
            if self.held is not None:
                self.held.close()
                self.held = None


class Lines(io.StringIO):
    """A text stream that a RedactedResult run in process writes to, as a runner's stream is."""

    def writeln(self, text=""):
        self.write(text + "\n")


def redacted_run(test):
    """(result, output) of the case test run under RedactedResult in process.

    output is what RedactingRunner would print for its failures and errors: each name and its
    lines, as printErrors() writes them.
    """
    stream = Lines()
    result = RedactedResult(stream, False, 0)
    test.run(result)
    result.printErrors()
    return result, stream.getvalue()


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
            " decompresses nor decodes; the case {} pins this with 1 subtest for each of these {}"
            " compressions and encodings: {}.".format(LABELS["ENCODINGS"][2], len(ENCODINGS),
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
        paragraph("Run as a script, as CI and tools/run_all_checks.sh run it, the suite prints each"
                  " failed case or subtest through its own runner. For the whole run, the runner points"
                  " file descriptors 1 and 2 at a private temporary file, and unittest buffers"
                  " sys.stdout and sys.stderr for each case; what reaches those descriptors while they"
                  " are held, or those buffers, stays in the file or the buffer, and the record of a"
                  " failed case that wrote there gains the sha256 of what it wrote. What a red run"
                  " prints is stated here as it is observed, not as it is meant: " + ROUTES_CASE
                  + " runs the case of PlantedFailure named in brackets for each of these {} routes as"
                  " CI runs the suite, in a child process, with a planted text that is a path inside a"
                  " temporary folder and ends in an address, sorts each line of its standard error and"
                  " of its standard output that is not blank into a kind, and does not hold when the"
                  " kinds that it sees for a route differ from those stated for it here. The frame is"
                  " {}. Each route, and the kinds of item that reach each stream:".format(
                      len(OUTPUT_ROUTES), frame_words())),
        route_bullets(),
        paragraph("Of these routes, by the case that runs each, other text reaches the output {}, the"
                  " planted text {}, and the path of the checkout {}.".format(
                      *(reached(key) for key in ("other", "planted", "checkout")))),
        paragraph("Routes that bypass the hold lie outside what the runner holds back, and what they"
                  " write reaches the output as it is written, a traceback, the message of an"
                  " exception, a checkout path, a temporary folder path, or an address that such a path"
                  " holds included; of them, only the last route above, which binds sys.stdout and"
                  " sys.stderr to such streams, is observed. Each is a way that a byte can reach the"
                  " output that descriptors 1 and 2 name, or the terminal, other than through those 2"
                  " descriptors while they are held or the buffers of unittest:"
                  " text written before the runner holds the descriptors, as the interpreter starts,"
                  " while the suite loads, or while unittest reads its arguments and loads the cases,"
                  " such as a traceback of an error at import or a usage message; text written after"
                  " the runner points them back, by any code, such as a thread that a case started, a"
                  " finalizer, a function run at exit, or a warning at interpreter exit, and text that"
                  " a case left in a buffer that the runner does not flush, such as a stream that the"
                  " case opened on descriptor 1 or 2 or the output buffer of the C library, which"
                  " reaches the output when it is flushed after that; a case that writes to the output"
                  " other than through descriptors 1 and 2, itself or through a child process that it"
                  " starts: through a descriptor or a stream open on that output from before the hold,"
                  " such as 1 that code opened at import, 1 inherited from the process that started"
                  " the suite, descriptor 0 where it is open for writing on the terminal, the copies of"
                  " descriptors 1 and 2 that the runner keeps, or the stream that the runner prints"
                  " through, each of which the case can also bind to sys.stdout or sys.stderr,"
                  " or through a file that it opens by name, such as /dev/tty or a path under"
                  " /proc that names a descriptor of another process; a process that holds that output"
                  " from before the hold, such as a child process that code started at import, which"
                  " writes to it whenever it writes; a case that undoes the hold, by pointing"
                  " descriptor 1 or 2 elsewhere, or that changes what the runner prints, by changing"
                  " the runner, its result, or what record_lines() reads, such as PRODUCED; and a run"
                  " that does not go through the runner: through another runner, such as python3 -m"
                  " unittest, or with --check or --write, where what a case of GeneratedSection that"
                  " --check runs writes, and a traceback of an error, are printed as Python prints"
                  " them. There a traceback or a message can hold a checkout path or a temporary folder"
                  " path, and an address that such a path holds. A crash of the interpreter"
                  " while the descriptors are held prints none of what the run wrote, since the held"
                  " file goes with the process. A label that leaked into the history of an older pull"
                  " request and was removed later is held for the maintainer and is out of scope for"
                  " the rule's enforcement."),
        paragraph("Accepted false failures, each pinned by the case or cases named in brackets after"
                  " it:"),
        bullets(pinned(printed("FALSE_FAILURES"))),
        paragraph("The suite " + SUITE + " renders this section from its case tables. Its module"
                  " docstring and " + PAGE + " each hold the section byte for byte, from its start"
                  " marker to its end marker, " + claim["drift"] + " Run with --check, the suite"
                  " reports each such file in the same way, and names each case of GeneratedSection"
                  " that does not hold; run with --write, it reads both, checks that each can be read"
                  " and written and holds 1 start marker before 1 end marker, and only then writes the"
                  " section into each that does not hold it already, 1 after the other, the suite"
                  " source first. Each write replaces the whole file, and an OSError in a write does"
                  " not stop the writes after it: it can leave its mirror empty or truncated, holding"
                  " only part of its text, a later mirror whose section differs is still written, so"
                  " the 2 can be left apart, and the suite names the mirror whose write went wrong by"
                  " its path, the words write failed, the file may be empty or truncated, and the"
                  " category of its error. Any other exception in a write, such as a"
                  " KeyboardInterrupt, stops --write where it is raised, with a traceback."),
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
            lines.append("{}: unreadable: {}".format(rel, error_category(error)))
            continue
        found = section(data)
        if found != want:
            lines.append("{}: section sha256 {}, not the generated sha256 {}".format(
                rel, "none" if found is None else digest(found), digest(want)))
    return lines


def write_sections(root):
    """Write render() in place of the generated section of each mirror at root, or write none.

    Every mirror is read, and its section found, before any is written. When a mirror cannot be
    read, cannot be written, or holds no single pair of markers, no mirror is written, and 1 line
    names each such mirror by its repository-relative path, with the category of its error or a
    fixed phrase, never its text; else the lines are empty. Then each mirror whose section is not
    render() is written, in the order of MIRRORS, by Path.write_bytes(), which replaces the whole
    file. An OSError in a write does not stop the writes after it: it can leave that mirror empty
    or truncated, holding only part of its text, and a later mirror whose section is not render()
    is still written; 1 line names that mirror by its path, the words write failed, the file may
    be empty or truncated, and the category of its error. Any other exception is not caught.
    """
    want = render().encode("ascii")
    lines = []
    ready = []
    for rel in MIRRORS:
        path = root / rel
        try:
            data = path.read_bytes()
        except OSError as error:
            lines.append("{}: unreadable: {}, no mirror written".format(rel, error_category(error)))
            continue
        found = section(data)
        if found is None:
            lines.append("{}: no single pair of markers, no mirror written".format(rel))
        elif not os.access(path, os.W_OK):
            lines.append("{}: not writable, no mirror written".format(rel))
        else:
            ready.append((path, rel, data, found))
    if lines:
        return lines
    for path, rel, data, found in ready:
        if found != want:
            try:
                path.write_bytes(data.replace(found, want, 1))
            except OSError as error:
                lines.append("{}: write failed, the file may be empty or truncated: {}".format(
                    rel, error_category(error)))
    return lines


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
    content of a submodule: the checkout of a submodule holds a file with a hit; the object of a
    submodule: the repository does not hold the object of a submodule entry, so a read of it would
    fail as missing, and this key needs no address; an edit of a tracked file that is not staged:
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
                found.add("the object of a submodule")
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


def run_recorded(name, records):
    """Run the case name with each module function in records wrapped; True when it passed.

    records maps the name of a module function to record(real, *args), which calls real and
    records what it observes. A case that is skipped, or that is not a case of this suite, has
    not passed.
    """
    cls = case_class(name)
    if cls is None:
        return False
    module = sys.modules[__name__]
    result = unittest.TestResult()
    with contextlib.ExitStack() as stack:
        for target, record in records.items():
            real = getattr(module, target)
            stack.enter_context(mock.patch.object(
                module, target, lambda *args, _real=real, _record=record, **kwargs: _record(_real, *args, **kwargs)))
        cls(name).run(result)
    return result.testsRun == 1 and not result.skipped and result.wasSuccessful()


def not_read_observations():
    """(place, case, observed, keys) for each case of each row of NOT_READ.

    observed is True when the case passes and, in at least 1 of its calls of scan(), the fixture
    and what that scan read give, through observed_keys(), every key of that case in its row, and
    the scan reports no failure. For each key but the object of a submodule, that is an address in
    the place of the row, or what the scan read there. keys is the union of what those calls gave.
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


class SubtestRecorder(unittest.TestResult):
    """A result that records the values of each subtest that a case runs, and whether it passed.

    read() takes the bytes that the case reads; each subtest is given, in reads, what was read
    since the subtest before it ended, so the calls of a case before its first subtest count for
    that subtest.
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
        verify(self, self.texts("contact " + address + " today") == [address], "the 2 values differ")
        line = "by " + address
        verify(self, hits_in(("x\n" + line + "\n").encode("ascii"))
               == [(2, 2, 2 + len(line), sha256_prefix(address.encode("ascii")))], "the 2 values differ")

    def test_the_digest_is_the_first_16_hexadecimal_digits_of_the_sha256(self):
        # A known value pins hashlib and the length apart from both helpers; then the digest of a
        # hit is computed in the case with hashlib directly.
        verify(self, sha256_prefix(b"abc") == "ba7816bf8f01cfea", "the 2 values differ")
        verify(self, digest(b"abc") == "ba7816bf8f01cfea", "the 2 values differ")
        address = caught("worker-label-example", self.PLACEHOLDER_DOMAIN).encode("ascii")
        verify(self, self.digests(address.decode("ascii")) == [hashlib.sha256(address).hexdigest()[:16]],
               "the 2 values differ")

    def test_each_residual_text_form_gives_no_candidate(self):
        """Each of the 3 forms that name no address and that the residual states pass gives no candidate.

        Each subtest is named for its form, as its row of RESIDUAL_TEXT_FORMS names it, and holds
        every text of that form, each assembled at run time; it fails when any of those texts gives
        a candidate. The control, an address written plainly, is caught.
        """
        verify(self, len(hits_in(caught(EXAMPLE_LOCAL, self.PLACEHOLDER_DOMAIN).encode("ascii"))) == 1,
               "the 2 values differ")
        for form, texts in RESIDUAL_TEXT_FORMS:
            with named_subtest(self, form=label(form)):
                verify(self, [candidates(text.encode("utf-8")) for text in texts] == [[] for _ in texts],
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
                    verify(self, text.encode("ascii")[text.index("@")] == 0x40, "the 2 values differ")
                    verify(self, self.texts(text)[-1] == address, "the 2 values differ")
                    verify(self, self.digests(text) == [sha256_prefix(address.encode("ascii"))], "the 2 values differ")

    def test_each_example_of_a_spelling_that_passes_gives_no_candidate(self):
        """Each example of a spelling that passes gives no candidate, in its own subtest.

        Each subtest is named for its example, as its row of PASSING_SPELLINGS names it, and holds
        every text of that example; it fails when any of those texts gives a candidate. The
        control, the same address written plainly, is caught.
        """
        verify(self, len(hits_in(caught(EXAMPLE_LOCAL, self.PLACEHOLDER_DOMAIN).encode("ascii"))) == 1,
               "the 2 values differ")
        for form, texts in PASSING_SPELLINGS:
            with named_subtest(self, form=label(form)):
                verify(self, [candidates(text.encode("utf-8")) for text in texts] == [[] for _ in texts],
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
        verify(self, len(hits_in(ENCODED_PLAIN)) == 8, "the 2 values differ")
        for name, encode in ENCODINGS:
            with named_subtest(self, form=label(name)):
                data = encode(ENCODED_PLAIN)
                verify(self, ENCODED_LINE not in data, "the value is held")
                verify(self, candidates(data) == [], "the 2 values differ")

    def test_an_exempt_candidate_hides_no_other(self):
        # A prefix, an at sign, a dotted local part that ends in a reserved label, a 2nd at sign,
        # and a non-reserved domain: the 2nd at sign gives its own candidate, which is caught.
        address = caught("w." + "example", self.PLACEHOLDER_DOMAIN)
        verify(self, self.digests(address) == [sha256_prefix(address.encode("ascii"))], "the 2 values differ")
        masked = "p" + "@" + address
        verify(self, self.texts(masked) == [caught("p", "w." + "example"), address], "the 2 values differ")
        verify(self, self.digests(masked) == [sha256_prefix(address.encode("ascii"))], "the 2 values differ")
        # The maintainer's address in front of a 2nd at sign hides nothing either.
        behind = MAINTAINER + "@" + self.PLACEHOLDER_DOMAIN
        verify(self, self.texts(behind) == [MAINTAINER, caught("posluns.ca", self.PLACEHOLDER_DOMAIN)],
               "the 2 values differ")
        verify(self, len(self.digests(behind)) == 1, "the 2 values differ")
        # A reserved last label after the domain hides nothing: the shorter domain is caught.
        plain = caught("worker", self.PLACEHOLDER_DOMAIN)
        suffixed = plain + "." + "example"
        verify(self, self.texts(suffixed) == [plain, suffixed], "the 2 values differ")
        verify(self, self.digests(suffixed) == [sha256_prefix(plain.encode("ascii"))], "the 2 values differ")

    def test_the_maintainer_address_in_any_case_is_exempt(self):
        for text in (MAINTAINER, MAINTAINER.upper(), "Jeff" + "@" + "Posluns.ca"):
            with named_subtest(self, text=text):
                line = "Contact: mailto:" + text + "\n"
                verify(self, self.texts(line) == [text], "the 2 values differ")
                verify(self, hits_in(line.encode("ascii")) == [], "the 2 values differ")

    def test_a_longer_address_at_the_maintainer_domain_is_caught(self):
        for address in (caught("other", "posluns" + "." + "ca"), "worker." + MAINTAINER, "x" + MAINTAINER,
                        MAINTAINER + "x", MAINTAINER + "." + "co"):
            with named_subtest(self, address=address):
                verify(self, address in self.texts(address), "the value is not held")
                verify(self, len(hits_in(address.encode("ascii"))) == 1, "the 2 values differ")

    def test_each_byte_value_extends_the_local_part_only_when_the_docstring_names_it(self):
        # Every byte value between a prefix and the maintainer's address. A byte that the docstring
        # puts in the local part joins the prefix to it, so the longer candidate is caught; any other
        # byte ends the local part, so the candidate is exactly the maintainer's address and exempt.
        for value in range(256):
            text = b"x" + bytes([value]) + MAINTAINER_BYTES
            with named_subtest(self, byte=value):
                if value in self.DOCUMENTED_LOCAL_BYTES:
                    verify(self, self.byte_texts(text) == [text], "the 2 values differ")
                    verify(self, len(hits_in(text)) == 1, "the 2 values differ")
                else:
                    verify(self, hits_in(text) == [], "the 2 values differ")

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
                verify(self, self.byte_texts(text) == expected, "the 2 values differ")
                verify(self, len(hits_in(text)) == len(expected), "the 2 values differ")

    def test_reserved_documentation_domains_are_exempt(self):
        for domain in ("example" + "." + "invalid", "x" + "." + "test", "host" + "." + "example",
                       "example" + "." + "com", "mail.example" + "." + "org", "example" + "." + "net",
                       "X" + "." + "TEST", "Example" + "." + "Com", "Mail.Example" + "." + "Org",
                       "a.EXAMPLE" + "." + "NET", "b.Example" + "." + "com"):
            with named_subtest(self, domain=domain):
                address = caught("fixture", domain)
                verify(self, address in self.texts(address), "the value is not held")
                verify(self, hits_in(address.encode("ascii")) == [], "the 2 values differ")

    def test_a_domain_that_only_contains_a_reserved_name_is_caught(self):
        for domain in ("notexample" + "." + "com", "example.com" + "." + "co", "testing" + "." + "io",
                       "host" + "." + "testing", "host" + "." + "examples", "host" + "." + "invalidx",
                       "host" + "." + "mytest", "host" + "." + "notexample", "host" + "." + "texample"):
            with named_subtest(self, domain=domain):
                address = caught("worker", domain)
                verify(self, address in self.texts(address), "the value is not held")
                verify(self, len(hits_in(address.encode("ascii"))) == 1, "the 2 values differ")

    def test_a_reserved_domain_address_passes_only_when_every_candidate_is_exempt(self):
        # The accepted false failure that the rule states: a whole domain that is reserved, whose
        # run also ends a shorter domain that is not, is caught with the digest of that shorter
        # candidate. A reserved domain whose every shorter domain is reserved as well passes.
        for domain, shorter in (("mail.corp" + "." + "example.com", "mail.corp"),
                                ("host.co" + "." + "test", "host.co")):
            with named_subtest(self, domain=domain):
                address = caught("fixture", domain)
                verify(self, self.texts(address)[-1] == address, "the 2 values differ")
                verify(self, self.digests(address) == [sha256_prefix(caught("fixture", shorter).encode("ascii"))],
                       "the 2 values differ")
        for domain in ("mail.example" + "." + "org", "a.b.example" + "." + "com"):
            with named_subtest(self, domain=domain):
                address = caught("fixture", domain)
                verify(self, self.texts(address)[-1] == address, "the 2 values differ")
                verify(self, hits_in(address.encode("ascii")) == [], "the 2 values differ")

    def test_non_addresses_are_not_matched(self):
        pin = "actions/checkout" + "@" + "v4.4.0"
        commit = "actions/checkout" + "@" + "0123456789abcdef0123456789abcdef01234567"
        for text in (pin, commit, "the maintainer, Jeff Posluns", "a @ b . co", "user" + "@" + "host",
                     "a" + "@" + "b.c", "a" + "@" + ".com", "@" + "host.com", "x" + "@" + "host.c1"):
            with named_subtest(self, text=text):
                verify(self, self.texts(text) == [], "the 2 values differ")

    def test_a_version_tag_is_caught_only_where_a_dot_is_followed_by_2_letters(self):
        # The accepted false failure that the residual states: a domain ends after those letters,
        # whatever follows them, and a tag whose every dot is followed by a digit gives no candidate.
        for tag, domain in (("v1.2.3-alpha.beta.1", "v1.2.3-alpha.beta"), ("v2.0.0-rc.ab", "v2.0.0-rc.ab"),
                            ("v1.2.3.beta", "v1.2.3.beta"), ("v3.0.0-rc.beta2", "v3.0.0-rc.beta")):
            with named_subtest(self, tag=tag):
                pin = "actions/checkout" + "@" + tag
                verify(self, self.texts(pin) == ["checkout" + "@" + domain], "the 2 values differ")
                verify(self, len(hits_in(pin.encode("ascii"))) == 1, "the 2 values differ")
        for tag in ("v1.2.3-rc.1", "v1.0.0-beta.2", "v1.2.3-alpha.1", "v1.10.0-rc.12"):
            with named_subtest(self, tag=tag):
                verify(self, self.texts("actions/checkout" + "@" + tag) == [], "the 2 values differ")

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
                verify(self, self.texts(pin) == ["checkout" + "@" + domain for domain in domains],
                       "the 2 values differ")
                verify(self, hits_in(pin.encode("ascii")) == [], "the 2 values differ")
        caught_part = "checkout" + "@" + "v1.2.3-alpha.test.beta"
        pin = "actions/" + caught_part
        verify(self, self.texts(pin) == ["checkout" + "@" + "v1.2.3-alpha.test", caught_part], "the 2 values differ")
        verify(self, self.digests(pin) == [sha256_prefix(caught_part.encode("ascii"))], "the 2 values differ")

    def test_the_digest_is_that_of_the_longest_candidate_that_is_not_exempt(self):
        # 1 domain run that ends 3 domains: 2 that are not exempt and, after them, a reserved one.
        shorter = caught("worker", "host" + "." + "co")
        longer = shorter + "." + "uk"
        text = longer + "." + "example"
        verify(self, self.texts(text) == [shorter, longer, text], "the 2 values differ")
        verify(self, self.digests(text) == [sha256_prefix(longer.encode("ascii"))], "the 2 values differ")

    def test_long_address_free_text_costs_bounded_work(self):
        # About 150000 bytes each, with no candidate: a run with no at sign, a long local part
        # before a long dotted domain run, many at signs, and many dots. A search that retries the
        # local part from every byte takes many seconds on the first.
        for data in (b"a" * 150000, b"a" * 75000 + b"@" + b"a.1" * 25000, (b"a.b" + b"@") * 37500,
                     b"x" + b"@" + b"a1." * 50000):
            with named_subtest(self, size=len(data), head=data[:8]):
                began = time.monotonic()
                verify(self, hits_in(data) == [], "the 2 values differ")
                verify(self, (time.monotonic() - began) < 2.0, "the value is not less")

    def test_this_source_holds_no_matchable_text(self):
        verify(self, candidates(Path(__file__).read_bytes()) == [], "the 2 values differ")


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
        verify(self, len(candidates(text.encode("ascii"))) == 2, "the 2 values differ")
        self.add("a.txt", text)
        verify(self, scan(self.root, {}) == ([], 1), "the 2 values differ")

    def test_a_planted_address_fails_naming_path_line_and_digest_only(self):
        address = caught("worker-label-example", "placeholder-mail" + "." + "com")
        self.add("docs/note.md", "first\nsecond " + address + "\n")
        failures, _ = scan(self.root, {})
        verify(self, failures == ["docs/note.md:2: email-shaped text, sha256 "
                                + sha256_prefix(address.encode("ascii"))], "the 2 values differ")
        verify(self, "worker-label-example" not in failures[0], "the value is held")
        verify(self, "second" not in failures[0], "the value is held")

    def test_a_masked_address_fails(self):
        address = caught("w." + "example", "placeholder-mail" + "." + "com")
        self.add("m.txt", "p" + "@" + address + "\n")
        failures, _ = scan(self.root, {})
        verify(self, failures == ["m.txt:1: email-shaped text, sha256 " + sha256_prefix(address.encode("ascii"))],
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
        verify(self, read == 2, "the 2 values differ")
        named = "path sha256 " + sha256_prefix(rel.encode("ascii"))
        verify(self, failures == [
        named + ": email-shaped text in the path name, sha256 " + sha256_prefix((address + ".md").encode("ascii")),
        named + ":2: email-shaped text, sha256 " + sha256_prefix(address.encode("ascii")),
        "path sha256 " + sha256_prefix(link.encode("ascii")) + ": email-shaped text in the path name, sha256 "
        + sha256_prefix(link.encode("ascii"))], "the 2 values differ")
        for failure in failures:
            verify(self, "worker-label-example" not in failure, "the value is held")
            verify(self, "placeholder-mail" not in failure, "the value is held")

    def test_an_address_in_a_folder_name_names_every_failure_of_the_path_by_its_digest(self):
        # The address in the first folder of 1 path and in a middle folder of another, never in the
        # last component: each failure, a stale entry included, names its path by its digest.
        address = caught("worker-label-example", "placeholder-mail" + "." + "com")
        first = address + "/note.md"
        middle = "docs/" + address + "/deep/note.md"
        for rel in (first, middle):
            self.add(rel, "first\nsecond " + address + "\n")
        failures, read = scan(self.root, {first: ("gone",)})
        verify(self, read == 2, "the 2 values differ")
        hit = sha256_prefix(address.encode("ascii"))
        expected = []
        for rel in (middle, first):
            named = "path sha256 " + sha256_prefix(rel.encode("ascii"))
            expected += [named + ": email-shaped text in the path name, sha256 " + hit,
                         named + ":2: email-shaped text, sha256 " + hit]
        expected.append("path sha256 " + sha256_prefix(first.encode("ascii"))
                        + ": stale allowlist entry 1, no line that holds a hit, sha256 " + sha256_prefix(b"gone"))
        verify(self, failures == expected, "the 2 values differ")
        for failure in failures:
            verify(self, "worker-label-example" not in failure, "the value is held")
            verify(self, "placeholder-mail" not in failure, "the value is held")

    def test_a_submodule_whose_name_holds_an_address_fails_unread_naming_its_digest(self):
        # A submodule entry with no checkout behind it: its name is scanned, and it is not read.
        address = caught("worker", "placeholder-mail" + "." + "com")
        sub = "mods/" + address
        self.add("real.txt", "text\n")
        self.git("update-index", "--add", "--cacheinfo", "160000," + "1" * 40 + "," + sub)
        verify(self, scan(self.root, {}) == (["path sha256 " + sha256_prefix(sub.encode("ascii"))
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
        verify(self, scan(self.root, {}) == ([], len(clean)), "the 2 values differ")
        address = caught("worker-label-example", "placeholder-mail" + "." + "com")
        hit = sha256_prefix(address.encode("ascii"))
        marked = (("my notes/" + address + " copy.md", hit),
                  ("caf" + chr(233) + "/" + address + "/x.md", hit))
        if raw_names:
            marked += ((os.fsdecode(b"raw\xff/") + address + "/x.md", hit),)
        for rel, _ in marked:
            self.add(rel, "x " + address + "\n")
        failures, read = scan(self.root, {})
        verify(self, read == (len(clean) + len(marked)), "the 2 values differ")
        expected = []
        for rel, name_hit in sorted(marked):
            named = "path sha256 " + sha256_prefix(os.fsencode(rel))
            expected += [named + ": email-shaped text in the path name, sha256 " + name_hit,
                         named + ":1: email-shaped text, sha256 " + hit]
        verify(self, failures == expected, "the 2 values differ")
        for failure in failures:
            verify(self, "placeholder-mail" not in failure, "the value is held")
            verify(self, failure.isascii(), "the condition does not hold")

    def address_folder(self):
        """A new folder in the temporary folder whose name is an address assembled at run time."""
        folder = Path(self.tmp.name) / caught("worker-label-example", "placeholder-mail" + "." + "com")
        folder.mkdir()
        return folder

    def check_no_address(self, failures):
        for failure in failures:
            verify(self, "worker-label-example" not in failure, "the value is held")
            verify(self, "placeholder-mail" not in failure, "the value is held")

    def test_an_unreadable_blob_is_named_by_a_fixed_category_only(self):
        # Entries whose stored object is missing or is no blob, 1 of them at a path that holds an
        # address: each failure holds the fixed category only, and names that path by its digest.
        rel = caught("worker", "placeholder-mail" + "." + "com")
        named = "path sha256 " + sha256_prefix(rel.encode("ascii"))
        self.add_entry("100644", self.missing_object(), rel)
        self.add_entry("100644", self.missing_object(), "plain.txt")
        self.add_entry("100644", self.tree_object(), "tree.txt")
        verify(self, scan(self.root, {}) == ([
        "plain.txt: unreadable: missing",
        "tree.txt: unreadable: not a blob",
        named + ": email-shaped text in the path name, sha256 " + sha256_prefix(rel.encode("ascii")),
        named + ": unreadable: missing"], 0), "the 2 values differ")

    def test_a_blob_read_that_fails_names_only_its_exit_code_or_errno_name_or_error_type(self):
        # A git cat-file that fails with a diagnostic that holds an address, and start errors whose
        # text holds it: each failure is the exit code alone, or the errno name, or the name of
        # the type when the error has no errno, or has 1 that the errno table does not name. The
        # listing before it runs as usual.
        self.add("a.txt", "text\n")
        program = str(self.address_folder() / "no-such-git")
        verify(self, (1 << 20) not in errno.errorcode, "the value is held")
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
                    return run(args, **kwargs)
                with mock.patch.object(subprocess, "run", side_effect=blob_read_fails):
                    failures, read = scan(self.root, {})
                verify(self, (failures, read) == (["git cat-file failed: " + text], 0), "the 2 values differ")

    def test_a_failed_listing_names_only_its_exit_code(self):
        # A real git that fails in a folder whose path holds an address, so that its diagnostic
        # holds the address, and a git whose given diagnostic holds it: each failure is the exit
        # code alone.
        missing = self.address_folder() / "missing-folder"
        stderr = subprocess.run([GIT, "-C", str(missing), "ls-files"], capture_output=True,
                                stdin=subprocess.DEVNULL).stderr
        verify(self, b"placeholder-mail" in stderr, "the value is not held")
        failures, read = scan(missing, {})
        verify(self, read == 0, "the 2 values differ")
        verify(self, len(failures) == 1, "the 2 values differ")
        verify(self, re.search(r"\Agit ls-files failed: exit [0-9]+\Z", failures[0]) is not None,
               "the text does not match")
        self.check_no_address(failures)
        error = subprocess.CalledProcessError(128, [GIT], output=b"", stderr=stderr)
        with mock.patch.object(subprocess, "run", side_effect=error):
            verify(self, scan(self.root, {}) == (["git ls-files failed: exit 128"], 0), "the 2 values differ")

    def test_a_git_that_cannot_start_names_only_its_errno_name_or_error_type(self):
        # A real program path that holds an address, then start errors whose text holds it: each
        # failure is the errno name, or the name of the type when the error has no errno, or has 1
        # that the errno table does not name.
        self.add("a.txt", "text\n")
        program = str(self.address_folder() / "no-such-git")
        failures, read = scan(self.root, {}, git=program)
        verify(self, (failures, read) == (["git ls-files failed: git could not be started: ENOENT"], 0),
               "the 2 values differ")
        verify(self, (1 << 20) not in errno.errorcode, "the value is held")
        for error, text in ((OSError(errno.EACCES, "denied for " + program, program), "EACCES"),
                            (OSError(program), "OSError"),
                            (OSError(1 << 20, "no errno name for " + program, program), "OSError")):
            with named_subtest(self, text=text, errno=error.errno):
                verify(self, "placeholder-mail" in str(error), "the value is not held")
                with mock.patch.object(subprocess, "run", side_effect=error):
                    failures, read = scan(self.root, {})
                verify(self, (failures, read) == (["git ls-files failed: git could not be started: " + text], 0),
                       "the 2 values differ")

    def test_an_empty_listing_names_no_path(self):
        # An empty repository whose path holds an address: the failure names no path.
        repo = self.address_folder() / "repo"
        repo.mkdir()
        subprocess.run([GIT, "-C", str(repo), "init", "-q"], check=True, capture_output=True,
                       stdin=subprocess.DEVNULL, env=dict(os.environ, GIT_CEILING_DIRECTORIES=self.tmp.name))
        verify(self, scan(repo, {}) == (["git ls-files listed no file"], 0), "the 2 values differ")

    def test_an_unreadable_file_or_stale_entry_of_such_a_path_names_only_its_digest(self):
        rel = caught("worker", "placeholder-mail" + "." + "com")
        named = "path sha256 " + sha256_prefix(rel.encode("ascii"))
        self.add_entry("100644", self.missing_object(), rel)
        failures, _ = scan(self.root, {rel: ("gone",)})
        verify(self, len(failures) == 3, "the 2 values differ")
        verify(self, failures[0] == (named + ": email-shaped text in the path name, sha256 "
                     + sha256_prefix(rel.encode("ascii"))), "the 2 values differ")
        verify(self, failures[1] == (named + ": unreadable: missing"), "the 2 values differ")
        verify(self, failures[2] == (named + ": stale allowlist entry 1, no line that holds a hit, sha256 "
                     + sha256_prefix(b"gone")), "the 2 values differ")
        for failure in failures:
            verify(self, "placeholder-mail" not in failure, "the value is held")

    def test_an_allowlisted_line_passes_and_a_stale_entry_fails(self):
        # The line is this case's own, so that the row of FALSE_FAILURES that names this case
        # reads a text that no other case reads.
        line = "url https://" + caught("user", "project" + "." + "ai") + "/reviewed"
        verify(self, len(hits_in(line.encode("ascii"))) == 1, "the 2 values differ")
        self.add("t.py", line + "\n")
        verify(self, scan(self.root, {"t.py": (line,)}) == ([], 1), "the 2 values differ")
        moved = line + " moved"
        failures, _ = scan(self.root, {"t.py": (moved,)})
        verify(self, len(failures) == 2, "the 2 values differ")
        verify(self, failures[0].startswith("t.py:1: email-shaped text, sha256 "), "the condition does not hold")
        verify(self, failures[1] == ("t.py: stale allowlist entry 1, no line that holds a hit, sha256 "
                     + sha256_prefix(moved.encode("ascii"))), "the 2 values differ")

    def test_an_allowlist_entry_covers_only_its_exact_line(self):
        line = "url https://" + caught("user", "project" + "." + "ai") + "/a"
        longer = line + " " + caught("worker-label-example", "placeholder-mail" + "." + "com")
        self.add("t.py", line + "\n" + longer + "\n" + " " + line + "\n")
        failures, _ = scan(self.root, {"t.py": (line,)})
        verify(self, len(failures) == 3, "the 2 values differ")
        verify(self, [failure.split(" ")[0] for failure in failures] == ["t.py:2:", "t.py:2:", "t.py:3:"],
               "the 2 values differ")

    def test_an_empty_allowlist_passes_no_hit(self):
        line = "url https://" + caught("user", "project" + "." + "ai") + "/a"
        self.add("t.py", line + "\n")
        for allowlist in ({}, {"t.py": ()}):
            with named_subtest(self, allowlist=allowlist):
                failures, _ = scan(self.root, allowlist)
                verify(self, len(failures) == 1, "the 2 values differ")

    def test_an_allowlist_entry_applies_only_to_its_own_file(self):
        # The same line in 2 files, with an entry for 1 of them: the line in the other file fails.
        address = caught("user", "project" + "." + "ai")
        line = "url https://" + address + "/a"
        self.add("t.py", line + "\n")
        self.add("u.py", line + "\n")
        verify(self, scan(self.root, {"t.py": (line,)})
               == (["u.py:1: email-shaped text, sha256 " + sha256_prefix(address.encode("ascii"))], 2),
               "the 2 values differ")

    def test_an_allowlist_entry_whose_line_holds_no_hit_is_stale(self):
        # 3 lines, each present exactly as an entry: 1 with no at sign, 1 whose only candidate is
        # exempt, and 1 that holds a hit. Only the last entry is used; the 2 others are stale.
        plain = "url https://project.ai/a"
        exempt_only = "url https://" + caught("user", "example" + "." + "com") + "/a"
        held = "url https://" + caught("user", "project" + "." + "ai") + "/a"
        verify(self, len(candidates(exempt_only.encode("ascii"))) == 1, "the 2 values differ")
        verify(self, hits_in(exempt_only.encode("ascii")) == [], "the 2 values differ")
        self.add("t.py", plain + "\n" + exempt_only + "\n" + held + "\n")
        verify(self, scan(self.root, {"t.py": (plain, exempt_only, held)}) == ([
        "t.py: stale allowlist entry 1, no line that holds a hit, sha256 "
        + sha256_prefix(plain.encode("ascii")),
        "t.py: stale allowlist entry 2, no line that holds a hit, sha256 "
        + sha256_prefix(exempt_only.encode("ascii"))], 1), "the 2 values differ")

    def test_a_missing_stored_blob_fails_naming_it(self):
        self.add_entry("100644", self.missing_object(), "gone.txt")
        verify(self, scan(self.root, {}) == (["gone.txt: unreadable: missing"], 0), "the 2 values differ")

    def test_a_stored_object_that_is_no_blob_fails_naming_it(self):
        self.add_entry("100644", self.tree_object(), "odd.txt")
        verify(self, scan(self.root, {}) == (["odd.txt: unreadable: not a blob"], 0), "the 2 values differ")

    def listing_reply(self, reply):
        """A patch of subprocess.run under which git ls-files gives reply as its output.

        Every other call runs as usual.
        """
        run = subprocess.run

        def reply_with(args, **kwargs):
            if "ls-files" in args:
                return subprocess.CompletedProcess(args, 0, stdout=reply, stderr=b"")
            return run(args, **kwargs)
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
            verify(self, tracked_files(self.root) == [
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
                    verify(self, tracked_files(self.root) == "unexpected reply", "the 2 values differ")
                    verify(self, scan(self.root, {}) == (["git ls-files gave an unexpected reply"], 0),
                           "the 2 values differ")

    def batch_reply(self, reply):
        """A patch of subprocess.run under which git cat-file --batch gives reply as its output.

        Every other call runs as usual, so a listing before it reads the fixture.
        """
        run = subprocess.run

        def reply_with(args, **kwargs):
            if "cat-file" in args:
                return subprocess.CompletedProcess(args, 0, stdout=reply, stderr=b"")
            return run(args, **kwargs)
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
                    verify(self, stored_blobs(self.root, [first, second]) == expected, "the 2 values differ")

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
                    return run(args, **kwargs)
                with mock.patch.object(subprocess, "run", side_effect=reply_with):
                    failures, read = scan(self.root, {})
                verify(self, (failures, read) == (["git " + step + " gave an unexpected reply"], 0),
                       "the 2 values differ")
                self.check_no_address(failures)

    def test_a_short_batch_reply_fails_naming_the_file_it_leaves_unanswered(self):
        # A reply that answers for the first blob only: the second file fails as unexpected reply,
        # and is not read as an empty clean blob.
        self.add("a.txt", "text\n")
        self.add("b.txt", "more\n")
        name = self.git_out("rev-parse", ":a.txt")
        with self.batch_reply(name.encode("ascii") + b" blob 5\ntext\n\n"):
            verify(self, scan(self.root, {}) == (["b.txt: unreadable: unexpected reply"], 1), "the 2 values differ")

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
        verify(self, self.git_out("cat-file", "blob", stored) == "text", "the 2 values differ")
        verify(self, scan(self.root, {}) == (["note.txt:1: email-shaped text, sha256 " + hit], 1),
               "the 2 values differ")

    def test_a_failed_git_call_fails(self):
        # A folder that does not exist, so git -C fails wherever the temporary folder lies.
        failures, read = scan(Path(self.tmp.name) / "missing-folder", {})
        verify(self, read == 0, "the 2 values differ")
        verify(self, len(failures) == 1, "the 2 values differ")
        verify(self, failures[0].startswith("git ls-files failed: exit "), "the condition does not hold")

    def test_a_git_that_cannot_start_fails(self):
        # A clean repository, so only the missing program can make the scan fail.
        self.add("a.txt", "text\n")
        verify(self, scan(self.root, {}) == ([], 1), "the 2 values differ")
        failures, read = scan(self.root, {}, git=str(Path(self.tmp.name) / "no-such-git"))
        verify(self, read == 0, "the 2 values differ")
        verify(self, len(failures) == 1, "the 2 values differ")
        verify(self, failures[0].startswith("git ls-files failed: git could not be started: "),
               "the condition does not hold")

    def test_an_empty_listing_fails(self):
        failures, _ = scan(self.root, {})
        verify(self, len(failures) == 1, "the 2 values differ")
        verify(self, failures[0].startswith("git ls-files listed no file"), "the condition does not hold")

    def test_a_symbolic_link_is_read_as_its_own_target_text(self):
        # A link whose target text holds no address passes, and its blob is read.
        self.add("real.txt", "text\n")
        os.symlink("real.txt", self.root / "link.txt")
        self.git("add", "--", "link.txt")
        verify(self, scan(self.root, {}) == ([], 2), "the 2 values differ")

    def test_a_symbolic_link_whose_own_target_text_holds_an_address_fails(self):
        # The target text is the stored blob of the link; the file it names does not exist, so a
        # scan that follows the link instead reads nothing there.
        address = caught("worker-label-example", "placeholder-mail" + "." + "com")
        os.symlink(address, self.root / "link.txt")
        self.git("add", "--", "link.txt")
        verify(self, not (self.root / "link.txt").exists(), "the condition holds")
        verify(self, scan(self.root, {}) == (["link.txt:1: email-shaped text, sha256 "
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
        verify(self, candidates((self.root / "enc.txt").read_bytes()) == [], "the 2 values differ")
        verify(self, (self.git_out("cat-file", "blob", ":enc.txt").encode("ascii") + b"\n") == line,
               "the 2 values differ")
        verify(self, scan(self.root, {}) == (["enc.txt:1: email-shaped text, sha256 " + hit], 2), "the 2 values differ")

    def test_the_state_of_the_working_copy_does_not_change_what_is_scanned(self):
        """A stored blob that holds an address fails whatever the working copy holds at its path.

        The working copy is rewritten without the address, then removed, then replaced by a
        folder; the index is left as it is, so each scan reads the same blob.
        """
        line, hit = self.address_line()
        self.add("note.txt", line.decode("ascii"))
        expected = (["note.txt:1: email-shaped text, sha256 " + hit], 1)
        verify(self, scan(self.root, {}) == expected, "the 2 values differ")
        path = self.root / "note.txt"
        path.write_bytes(b"text\n")
        verify(self, scan(self.root, {}) == expected, "the 2 values differ")
        path.unlink()
        verify(self, scan(self.root, {}) == expected, "the 2 values differ")
        path.mkdir()
        verify(self, scan(self.root, {}) == expected, "the 2 values differ")

    def test_a_submodule_is_not_read(self):
        # A submodule entry with no checkout behind it, which a read would report as missing.
        self.add("real.txt", "text\n")
        self.git("update-index", "--add", "--cacheinfo", "160000," + "1" * 40 + ",sub")
        verify(self, scan(self.root, {}) == ([], 1), "the 2 values differ")

    def address_line(self):
        """A line that holds an address assembled at run time, and the expected digest of its hit."""
        address = caught("worker-label-example", "placeholder-mail" + "." + "com")
        line = ("x " + address + "\n").encode("ascii")
        verify(self, len(hits_in(line)) == 1, "the 2 values differ")
        return line, sha256_prefix(address.encode("ascii"))

    def test_an_untracked_file_is_not_read(self):
        """An address-bearing file that git does not list passes; the control: once added, it fails."""
        line, hit = self.address_line()
        self.add("tracked.txt", "text\n")
        (self.root / "untracked.txt").write_bytes(line)
        verify(self, scan(self.root, {}) == ([], 1), "the 2 values differ")
        self.git("add", "--", "untracked.txt")
        verify(self, scan(self.root, {}) == (["untracked.txt:1: email-shaped text, sha256 " + hit], 2),
               "the 2 values differ")

    def test_an_edit_of_a_tracked_file_that_is_not_staged_is_not_read(self):
        """An address in an edit of a tracked file that is not staged passes; the control: staged, it fails."""
        line, hit = self.address_line()
        self.add("note.txt", "text\n")
        (self.root / "note.txt").write_bytes(line)
        verify(self, scan(self.root, {}) == ([], 1), "the 2 values differ")
        self.git("add", "--", "note.txt")
        verify(self, scan(self.root, {}) == (["note.txt:1: email-shaped text, sha256 " + hit], 1),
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
            verify(self, len(self.git_out("ls-files", "--stage").splitlines()) == 3, "the 2 values differ")
        unmerged(clean)
        verify(self, scan(self.root, {}) == ([], 1), "the 2 values differ")
        unmerged(held)
        verify(self, scan(self.root, {}) == (["note.txt:1: email-shaped text, sha256 " + hit], 1),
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
        verify(self, scan(self.root, {}) == ([], 2), "the 2 values differ")
        self.add("copy.txt", line.decode("ascii"))
        verify(self, scan(self.root, {}) == (["copy.txt:1: email-shaped text, sha256 " + hit], 3),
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
        verify(self, scan(self.root, {}) == ([], 1), "the 2 values differ")
        self.git("add", "--", "big.bin")
        verify(self, scan(self.root, {}) == (["big.bin:1: email-shaped text, sha256 " + hit], 1), "the 2 values differ")

    def test_the_content_of_a_submodule_is_not_read(self):
        """A submodule whose checkout holds an address-bearing file passes.

        The control: the same file, tracked in the repository, fails.
        """
        line, hit = self.address_line()
        self.add("real.txt", "text\n")
        (self.root / "sub").mkdir()
        (self.root / "sub" / "note.txt").write_bytes(line)
        self.git("update-index", "--add", "--cacheinfo", "160000," + "1" * 40 + ",sub")
        verify(self, scan(self.root, {}) == ([], 1), "the 2 values differ")
        self.add("copy.txt", line.decode("ascii"))
        verify(self, scan(self.root, {}) == (["copy.txt:1: email-shaped text, sha256 " + hit], 2),
               "the 2 values differ")

    def test_a_red_tree_case_prints_every_failure_in_full(self):
        """The tree case, run on a repository with more failures than unittest shows in a diff.

        The failures, as a list, are longer than the default diff limit of unittest, so a list
        comparison would shorten them. The output of the run, through RedactingRunner as CI runs
        it, must hold the count line and every failure that the scan returns as a whole line, and
        no address.
        """
        line, _ = self.address_line()
        for index in range(40):
            self.add("f{:02d}.txt".format(index), line.decode("ascii"))
        failures, read = scan(self.root, {})
        verify(self, (len(failures), read) == (40, 40), "the 2 values differ")
        verify(self, len(repr(failures)) > unittest.TestCase.maxDiff, "the value is not greater")
        stream = io.StringIO()
        tree_case = unittest.defaultTestLoader.loadTestsFromTestCase(NoWorkerIdentifiersInTree)
        with mock.patch.dict(globals(), {"ROOT": self.root, "ALLOWLIST": {}}):
            result = RedactingRunner(stream=stream, verbosity=0).run(tree_case)
        verify(self, (result.testsRun, len(result.failures), len(result.errors)) == (1, 1, 0), "the 2 values differ")
        lines = stream.getvalue().splitlines()
        verify(self, "40 failure(s) in 40 files read:" in lines, "the value is not held")
        dropped = [failure for failure in failures if failure not in lines]
        verify(self, len(dropped) == 0, "a failure is dropped from the output")
        self.check_no_address(lines)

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
        verify(self, (failures, read)
               == ([shown + ":1: email-shaped text, sha256 " + hit for _, shown in sorted(names)], len(names)),
               "the 2 values differ")
        stream = io.StringIO()
        tree_case = unittest.defaultTestLoader.loadTestsFromTestCase(NoWorkerIdentifiersInTree)
        with mock.patch.dict(globals(), {"ROOT": self.root, "ALLOWLIST": {}}):
            result = RedactingRunner(stream=stream, verbosity=0).run(tree_case)
        verify(self, (result.testsRun, len(result.failures), len(result.errors)) == (1, 1, 0), "the 2 values differ")
        output = stream.getvalue()
        raw = sorted({"0x{:02x}".format(ord(char)) for char in output if char in self.RAW_CONTROLS})
        verify(self, raw == [], "raw control characters in the output")
        lines = output.split("\n")
        verify(self, "{} failure(s) in {} files read:".format(len(names), len(names)) in lines,
               "the value is not held")
        dropped = [failure for failure in failures if failure not in lines]
        verify(self, len(dropped) == 0, "a failure is not a whole line of the output")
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
        verify(self, rel.isprintable(), "the condition does not hold")
        self.check_tree_output_escapes([(rel, rel)])


def tree_report(failures, read):
    """The message of a red tree case: a count, then every failure in full, 1 to a line.

    Each failure is 1 line of printable text, since scan() names each path by printable_path()
    or by a digest.
    """
    return "\n".join(["{} failure(s) in {} files read:".format(len(failures), read)] + failures)


def docstring_drift():
    """1 line, digests only, when the module docstring as Python loaded it does not hold render()."""
    found = section(globals()["__doc__"].encode("utf-8"))
    want = render().encode("ascii")
    if found == want:
        return []
    return ["the loaded module docstring: section sha256 {}, not the generated sha256 {}".format(
        "none" if found is None else digest(found), digest(want))]


def mirror_report(mirrors, loaded):
    """The message of a red drift case: a count, then each line of drift() and docstring_drift()."""
    lines = mirrors + loaded
    return "\n".join(["{} mirror(s) differ from the generated section:".format(len(lines))] + lines)


# The 3 producers whose lines a red run prints in full, each wrapped so that what it returns is
# added to PRODUCED; a line that a case gives a report from anywhere else is printed as its sha256.
scan = producing(scan, lambda result: result[0])
drift = producing(drift, list)
docstring_drift = producing(docstring_drift, list)


class NoWorkerIdentifiersInTree(unittest.TestCase):
    """Every tracked file of this repository holds no hit outside the allowlist.

    A red run prints every failure through tree_report(), never through a list comparison,
    which unittest shortens when it is long.
    """

    def test_every_tracked_file(self):
        failures, read = scan(ROOT, ALLOWLIST)
        verify(self, not failures, tree_report(failures, read))
        verify(self, read > 0, "the scan read no file")


class GeneratedSection(unittest.TestCase):
    """The generated section, its 2 mirrors, its case tables, and the pointers of the rule and the workflow.

    Each assertion of these cases fails through verify(), with fixed words, digests, or a report
    of tree_report() or mirror_report(), and each subtest is named through named_subtest(); what
    a failure prints, as RedactingRunner runs it, is what RedactedResult gives, never the text of
    a file or of the section.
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
        verify(self, not mirrors and not loaded, mirror_report(mirrors, loaded))
        doc = globals()["__doc__"]
        verify(self, "Every other spelling of an address passes, whatever its encoding or inserted"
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
        fail and every other subtest must pass, so a subtest that reads its texts but checks the
        result for only some of them fails. Each row of ENCODINGS must give ENCODED_PLAIN back
        through the decoder that its name names, and through no other, so a row whose name and encoder differ fails. A case
        that is skipped counts as not run, never as a confirmation. Each case that a row names is a
        test of this suite. The cases of every class of this suite whose name says that a place is
        not read are exactly the cases that the rows of NOT_READ name.
        """
        verify(self, sorted(TABLES) == sorted(LABELS), "the tables and the labels differ")
        loader = unittest.defaultTestLoader
        cases = set(loader.getTestCaseNames(PatternSelfCheck)) | set(loader.getTestCaseNames(FixtureRepository))
        every = {case for value in globals().values()
                 if isinstance(value, type) and issubclass(value, unittest.TestCase)
                 for case in loader.getTestCaseNames(value)}
        module = sys.modules[__name__]
        for name, (kind, residual, case) in sorted(LABELS.items()):
            with named_subtest(self, table=label(name)):
                rows = [row[0] for row in TABLES[name]]
                verify(self, len(rows) == len(set(rows)), "a row is named twice")
                verify(self, rows and all(rows), "a table or a row has no name")
                if case is None:
                    for number, row in enumerate(TABLES[name], 1):
                        with named_subtest(self, row=number):
                            verify(self, row[1] and set(row[1]) <= cases,
                                   "the row names a case that is not a case of this suite")
                    continue
                verify(self, case in cases, "the label names a case that is not a case of this suite")
                recorder = SubtestRecorder()
                real = candidates
                with mock.patch.object(module, "candidates", lambda data: (recorder.read(data), real(data))[1]):
                    PatternSelfCheck(case).run(recorder)
                verify(self, (recorder.testsRun, len(recorder.skipped)) == (1, 0), "the case is not run 1 time")
                verify(self, recorder.wasSuccessful(), "the case does not pass")
                verify(self, recorder.subtests == [((label(row),), True) for row in rows],
                       "the subtests of the case are not the rows of its table, in order")
                for number, (row, read) in enumerate(zip(TABLES[name], recorder.reads), 1):
                    texts = self.row_texts(name, row)
                    with named_subtest(self, row=number):
                        verify(self, texts and all(texts), "the row holds no text")
                        verify(self, all(text in read for text in texts),
                               "the subtest of the row does not read the texts of its row")
                # The case again, 1 time for each distinct text of the rows, with candidates()
                # giving the wrong result for that text alone, no candidate where the label is
                # DENIED and 1 where it is ALLOWED, and its real result for any other bytes, so
                # that the checks of the case outside its subtests still hold: the subtest of each
                # row that holds the text must fail and every other subtest must pass, so a
                # subtest that reads its texts but checks the result for only some of them fails
                # this case.
                given = [] if kind == "DENIED" else [(0, 0, [(0, 0)])]
                texts = [self.row_texts(name, row) for row in TABLES[name]]
                missed = []
                for wrong in sorted({text for each in texts for text in each}):
                    inverted = SubtestRecorder()
                    with mock.patch.object(module, "candidates",
                                           lambda data, wrong=wrong: list(given) if bytes(data) == wrong else real(data)):
                        PatternSelfCheck(case).run(inverted)
                    if inverted.subtests != [((label(row),), wrong not in each) for row, each in zip(rows, texts)]:
                        missed.append(wrong)
                verify(self, not missed,
                       "a subtest of the case passes when the scan gives the wrong result for 1 text of its row")
        decoders = self.decoders()
        for number, (name, encode) in enumerate(ENCODINGS, 1):
            with named_subtest(self, table="ENCODINGS", row=number):
                verify(self, name in decoders, "the row names no known encoding")
                data = encode(ENCODED_PLAIN)
                verify(self, [other for other in sorted(decoders) if self.decoded(decoders[other], data)] == [name],
                       "the row is not the encoding that its name names")
        for number, (place, pins, keys, parts) in enumerate(NOT_READ, 1):
            with named_subtest(self, table="NOT_READ", row=number):
                verify(self, len(pins) == len(keys), "the row does not give 1 set of keys for each case")
                verify(self, place == ", ".join(parts) and keys[0][0] == parts[0],
                       "the first key of the row is not its place")
                verify(self, set(parts) <= {key for each in keys for key in each},
                       "a part of the place is a key that no case of the row gives")
        named = sorted(case for _, pins, _, _ in NOT_READ for case in pins)
        verify(self, sorted(case for case in every if any(word in case for word in NOT_READ_NAME_WORDS)) == named,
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
                verify(self, kind in KINDS, "the label gives a kind that is not DENIED or ALLOWED")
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
                    verify(self, observed == kind, "the scan does not give the kind of the label for the row")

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
                verify(self, sorted(row[0] for row in TABLES[name]) == sorted(checks),
                       "the rows of the table are not the descriptions that DESCRIBED checks")
            for number, row in enumerate(TABLES[name], 1):
                with named_subtest(self, table=name, row=number):
                    verify(self, row[0] in checks, "the row is a description that DESCRIBED does not check")
                    verify(self, checks[row[0]](row) is True, "the fixture of the row does not do what it says")
        checks = DESCRIBED["FALSE_FAILURES"]
        clauses = [(number, index, words, samples) for number, (_, _, parts) in enumerate(FALSE_FAILURES, 1)
                   for index, (words, _, samples, _) in enumerate(parts, 1)]
        with named_subtest(self, table="FALSE_FAILURES"):
            verify(self, sorted(words for _, _, words, _ in clauses) == sorted(checks),
                   "the clauses of the table are not the descriptions that DESCRIBED checks")
        for number, index, words, samples in clauses:
            with named_subtest(self, table="FALSE_FAILURES", row=number, clause=index):
                verify(self, words in checks, "the clause is a description that DESCRIBED does not check")
                verify(self, checks[words](samples) is True, "the samples of the clause do not do what it says")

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
                verify(self, result.testsRun == 1 and result.failures and not result.errors,
                       "the changed description gives no failure")
                for words in (row[0] for rows in change.values() for row in rows):
                    verify(self, not (words in output), "the failure output holds the words of a row")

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
        text only. Each must make its case fail with no error.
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
                verify(self, len(hits_in(caught(EXAMPLE_LOCAL, self.PLACEHOLDER_DOMAIN).encode("ascii"))) == 1,
                       "the 2 values differ")
                for form, texts in PASSING_SPELLINGS:
                    with named_subtest(self, form=label(form)):
                        found = [candidates(text.encode("utf-8")) for text in texts]
                        verify(self, found[0] == [], "the 2 values differ")

        link = "test_the_link_check_workflow_runs_on_a_change_to_the_page_or_the_rule"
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
                verify(self, result.testsRun == 1 and result.failures and not result.errors,
                       "the change gives no failure of its case")

    def test_each_place_of_not_read_is_what_its_cases_observe(self):
        """Each case of a row of NOT_READ observes every key of its row, and each part of each place.

        Each case that a row names is run with scan() and hits_in() wrapped, and must pass and, in
        a call of scan() that reports no failure, give through observed_keys() every key of the
        row for that case: for every key but the object of a submodule, an address in the place of
        its row, or what the scan read there. Each part of the place of a row, the clauses after
        its first comma included, is a key that a case of the row gives, so a place that states
        what no fixture or read gives fails. A red run names the row by its number.
        """
        observations = not_read_observations()
        for number, (place, cases, keys, parts) in enumerate(NOT_READ, 1):
            given = set().union(*(found for at, _, _, found in observations if at == place))
            with named_subtest(self, table="NOT_READ", row=number):
                verify(self, place == ", ".join(parts), "the place of the row is not its parts")
                verify(self, set(parts) <= given, "a part of the place is given by no case of the row")
            for name, observed in ((name, observed) for at, name, observed, _ in observations if at == place):
                with named_subtest(self, table="NOT_READ", row=number, case=label(name)):
                    verify(self, observed, "the case does not observe what its keys in the row give")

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
        read, or held, whole only as whole() reads it, never inside a longer run. So a row that
        names a case that tests something else, a published example that no text of its clause
        holds whole or that no case of its row reads whole, such as 1 that its case reads only
        inside a longer tag, or a clause that states a kind that the scan does not give, fails.
        Each kind must be 1 of KINDS, and a red run names the row and the clause by number only.
        """
        verify(self, LABELS["NOT_READ"][0] == "ALLOWED", "the label of NOT_READ is not ALLOWED")
        verify(self, LABELS["FALSE_FAILURES"][0] == "DENIED", "the label of FALSE_FAILURES is not DENIED")
        for number, (text, _, clauses) in enumerate(FALSE_FAILURES, 1):
            for index, (words, kind, samples, shown) in enumerate(clauses, 1):
                with named_subtest(self, table="FALSE_FAILURES", row=number, clause=index):
                    verify(self, kind in KINDS, "the clause gives a kind that is not DENIED or ALLOWED")
                    verify(self, scan_kind([sample.encode("utf-8") for sample in samples]) == kind,
                           "the scan does not give the kind of the clause for its texts")
                    verify(self, all(part in words for part in shown), "a clause does not show its texts")
                    verify(self, published(words) == set(shown),
                           "the clause publishes an example that it does not show")
                    verify(self, all(any(whole(part.encode("utf-8"), sample.encode("utf-8")) for sample in samples)
                                     for part in shown),
                           "the clause shows an example that no text of it holds whole")
            with named_subtest(self, table="FALSE_FAILURES", row=number):
                verify(self, "DENIED" in [kind for _, kind, _, _ in clauses], "the row holds no DENIED clause")
        for name in sorted(TABLES):
            if name != "FALSE_FAILURES":
                for number, row in enumerate(TABLES[name], 1):
                    with named_subtest(self, table=label(name), row=number):
                        verify(self, not published(row[0]), "the row publishes an example that no clause shows")
        for key, (words, _, _) in sorted(claims().items()):
            with named_subtest(self, claim=label(key)):
                verify(self, not published(words), "the claim publishes an example that no clause shows")
        reads = false_failure_reads()
        samples = false_failure_samples()
        examples = false_failure_examples()
        for row, (text, pins, _) in enumerate(FALSE_FAILURES):
            mine = {(at, index) for at, index, _, _ in samples if at == row}
            published_here = {("example", at, part) for at, part in examples if at == row}
            others = set().union(*(seen for name, seen in reads.items() if name not in pins))
            covered = set().union(*(reads.get(name, set()) for name in pins))
            with named_subtest(self, table="FALSE_FAILURES", row=row + 1):
                verify(self, mine <= covered, "a text of the row is read with its kind by no case of the row")
                verify(self, published_here <= covered,
                       "an example that the row publishes is read whole by no case of the row")
            for name in pins:
                with named_subtest(self, table="FALSE_FAILURES", row=row + 1, case=label(name)):
                    verify(self, name in reads, "the case does not pass")
                    verify(self, reads.get(name, set()) & mine - others,
                           "the case reads no text of its row that only the cases of the row read")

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
                verify(self, kind in KINDS, "the claim gives a kind that is not DENIED or ALLOWED")
                verify(self, verdicts(text) == {kind}, "the claim does not hold the verdict words of its kind only")
                verify(self, observe() == kind, "what the claim states does not give its kind")
                words = " ".join(text.split())
                verify(self, fixed.count(words) == 1, "the section does not hold the claim 1 time")
                fixed = fixed.replace(words, " | ")
        for number, (words, _) in enumerate(DRIFT_FORMS, 1):
            with named_subtest(self, claim="drift", form=number):
                verify(self, words in claims()["drift"][0], "the drift claim does not name what drift() names")
        for number, (text, _, clauses) in enumerate(FALSE_FAILURES, 1):
            for index, (words, kind, _, _) in enumerate(clauses, 1):
                with named_subtest(self, table="FALSE_FAILURES", row=number, clause=index):
                    verify(self, kind in KINDS, "the clause gives a kind that is not DENIED or ALLOWED")
                    verify(self, verdicts(words) == {kind},
                           "the clause does not hold the verdict words of its kind only")
        rows = set()
        for name in sorted(TABLES):
            for number, row in enumerate(printed(name), 1):
                with named_subtest(self, table=label(name), row=number):
                    if name != "FALSE_FAILURES":
                        verify(self, verdicts(row[0]) == set(), "the row holds a verdict word")
                    if name != "ENCODINGS":
                        pins = " (" + " and ".join(row[1]) + ")" if name in ("NOT_READ", "FALSE_FAILURES") else ""
                        rows.add(" ".join(row[0].split()) + pins)
        for number, (words, name, error, output) in enumerate(OUTPUT_ROUTES, 1):
            route = "{} ({}). Standard error: {}. Standard output: {}".format(
                words, name, route_items(error), route_items(output))
            with named_subtest(self, table="OUTPUT_ROUTES", row=number):
                verify(self, verdicts(route) == set(), "the row holds a verdict word")
            rows.add(" ".join(route.split()))
        seen = set()
        for block in blocks:
            if block.startswith("- "):
                for item in ("\n" + block).split("\n- ")[1:]:
                    item = " ".join(item.split())
                    seen.add(item[:-1] if item.endswith((";", ".")) else item)
        verify(self, seen == rows, "a bullet of the section is not a row of a table")
        verify(self, verdicts(fixed) == set(), "the fixed text of the section states a verdict that no claim holds")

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
                verify(self, kind == "DENIED" or residual, "the table is neither DENIED nor residual")
                if name == "ENCODINGS":
                    names = [row[0] for row in TABLES[name]]
                    verify(self, ": " + series(names) + "." in flat, "the series does not name each row")
                    continue
                for row in TABLES[name]:
                    words = " ".join(row[0].split())
                    if name in ("NOT_READ", "FALSE_FAILURES"):
                        words += " (" + " and ".join(row[1]) + ")"
                    verify(self, words in bullets_seen, "a row is not a whole bullet")
        verify(self, text.isascii(), "the section is not ASCII")
        verify(self, len([line for line in text.split("\n") if len(line) > 100]) == 0,
               "a line of the section holds more than 100 characters")
        verify(self, not ("\\" in text), "the section holds a backslash")
        verify(self, not ('"' * 3 in text), "the section holds a triple quote")
        verify(self, len(candidates(text.encode("ascii"))) == 0, "the 2 values differ")
        verify(self, text.count(GENERATED_START) == 1, "the section does not hold 1 start marker")
        verify(self, text.startswith(GENERATED_START) and text.endswith(GENERATED_END), "the condition does not hold")

    def test_a_section_needs_exactly_1_start_marker_before_exactly_1_end_marker(self):
        start, end = GENERATED_START.encode("ascii"), GENERATED_END.encode("ascii")
        body = start + b"\ntext\n" + end
        verify(self, section(b"head\n" + body + b"\ntail\n") == body, "the 2 values differ")
        verify(self, start not in end, "the value is held")
        verify(self, end not in start, "the value is held")
        verify(self, SUITE.encode("ascii") in end, "the value is not held")
        for case, data in (("no marker", b"text\n"), ("no end marker", start + b"\ntext\n"),
                           ("no start marker", b"text\n" + end), ("the end marker first", end + b"\n" + start),
                           ("2 start markers", start + b"\n" + body), ("2 end markers", body + b"\n" + end),
                           ("2 sections", body + b"\n" + body)):
            with named_subtest(self, case=case):
                verify(self, section(data) is None, "the value is not None")

    def test_write_sections_checks_every_mirror_before_it_writes_any(self):
        """write_sections() writes no mirror while any mirror cannot be read or holds no section.

        A mirror with no markers, and a mirror that is missing, each leave the other mirror stale
        and give 1 line that names only the path and a fixed phrase or category. With both mirrors
        stale and readable, both are rewritten and drift() then reports none. With both stale
        again and a write of the suite source that stops with ENOSPC after 100 bytes, the 1 line
        names the suite source with write failed, the file may be empty or truncated, and ENOSPC,
        the suite source holds those 100 bytes, and the page is still written.
        """
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for rel in MIRRORS:
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
            stale = (GENERATED_START + "\nold text\n" + GENERATED_END).encode("ascii")
            (root / SUITE).write_bytes(b"head\n" + stale + b"\ntail\n")
            (root / PAGE).write_bytes(b"no markers\n")
            verify(self, len(drift(root)) == 2, "the 2 values differ")
            verify(self, write_sections(root) == [PAGE + ": no single pair of markers, no mirror written"],
                   "the 2 values differ")
            verify(self, (root / SUITE).read_bytes() == (b"head\n" + stale + b"\ntail\n"), "the 2 values differ")
            verify(self, (root / PAGE).read_bytes() == b"no markers\n", "the 2 values differ")
            (root / PAGE).unlink()
            verify(self, write_sections(root) == [PAGE + ": unreadable: ENOENT, no mirror written"],
                   "the 2 values differ")
            verify(self, (root / SUITE).read_bytes() == (b"head\n" + stale + b"\ntail\n"), "the 2 values differ")
            verify(self, drift(root) == [SUITE + ": section sha256 " + sha256_prefix(stale) + ", not the"
                                       " generated sha256 " + sha256_prefix(render().encode("ascii")),
                                       PAGE + ": unreadable: ENOENT"], "the 2 values differ")
            (root / PAGE).write_bytes(b"page\n" + stale + b"\n")
            verify(self, write_sections(root) == [], "the 2 values differ")
            verify(self, (root / SUITE).read_bytes() == (b"head\n" + render().encode("ascii") + b"\ntail\n"),
                   "the 2 values differ")
            verify(self, (root / PAGE).read_bytes() == (b"page\n" + render().encode("ascii") + b"\n"),
                   "the 2 values differ")
            verify(self, drift(root) == [], "the 2 values differ")
            (root / SUITE).write_bytes(b"head\n" + stale + b"\ntail\n")
            (root / PAGE).write_bytes(b"page\n" + stale + b"\n")
            real_write = Path.write_bytes

            def full(path, data):
                if path == root / SUITE:
                    with open(path, "wb") as handle:
                        handle.write(data[:100])
                    raise OSError(errno.ENOSPC, "no space left")
                return real_write(path, data)
            with mock.patch.object(Path, "write_bytes", full):
                lines = write_sections(root)
            verify(self, lines == [SUITE + ": write failed, the file may be empty or truncated: ENOSPC"],
                   "the 2 values differ")
            verify(self, len((root / SUITE).read_bytes()) == 100, "the 2 values differ")
            verify(self, (root / PAGE).read_bytes() == (b"page\n" + render().encode("ascii") + b"\n"),
                   "the 2 values differ")

    def test_a_red_run_of_these_cases_prints_no_text_of_a_file_or_of_the_section(self):
        """A failure of these cases, as RedactedResult prints it, names no text of a mirror, the rule, the section, or a row.

        Each case below is run in process under RedactedResult, through redacted_run(), and its
        output is what RedactingRunner would print for it. The drift, rule, maintainer-decision,
        and section cases are each run on a doctored input that holds a sentinel and makes it
        fail, and their failure output must not hold the sentinel. Then a row of RESIDUAL_TEXT_FORMS and a clause of FALSE_FAILURES are each given
        words that hold an address, assembled at run time, and a verdict word; a claim is given
        the address; 2 labels and a clause are given a kind that holds the address; and a table is
        added whose name holds it. Each case that reads what is changed is run on each change, the
        cases that the change breaks, the parity case among them, must fail, and no failure
        output, the name of each failed subtest included, may hold the address. Last, the workflow
        case is run on a workflow whose pointer paragraph also holds the address, and the case of
        write_sections() on a write that leaves the sentinel and the address in a mirror; each
        must fail, and its failure output must hold neither.
        """
        sentinel = "sentinel-text-of-a-mirror"
        fake = GENERATED_START + "\n\n" + sentinel + "\n\n" + GENERATED_END
        module = sys.modules[__name__]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for rel in MIRRORS + (RULE,):
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
            for rel in MIRRORS:
                (root / rel).write_text(sentinel + "\n" + fake + "\n", encoding="ascii")
            (root / RULE).write_text(sentinel + " " + RULE_POINTER + " needs a maintainer decision " + sentinel
                                     + ".\n" + GENERATED_START + "\n", encoding="ascii")
            for case in ("test_each_mirror_holds_the_generated_section",
                         "test_the_rule_is_main_but_for_1_sentence_that_makes_the_page_section_part_of_it",
                         "test_a_maintainer_decision_reaches_only_what_it_reaches_on_main",
                         "test_the_section_names_every_row_and_holds_only_printable_tables"):
                with named_subtest(self, case=case):
                    with mock.patch.object(module, "ROOT", root), \
                            mock.patch.object(module, "render", lambda: fake), \
                            mock.patch.dict(module.__dict__, {"__doc__": sentinel + "\n" + fake + "\n"}):
                        result, output = redacted_run(GeneratedSection(case))
                    verify(self, result.testsRun == 1, "the case is not run 1 time")
                    verify(self, result.failures and not result.errors, "the doctored input gives no failure")
                    verify(self, not (sentinel in output), "the failure output holds the text of its input")
        address = caught("sentinel-worker", PLACEHOLDER_DOMAIN)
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
             (verdict, description, parity), (table_row, label_kind, section_case, decision)),
            ("claim", {"claims": claimed}, (parity,), (verdict, comment)),
            ("kind", {"FALSE_FAILURES": kinds, "TABLES": dict(TABLES, FALSE_FAILURES=kinds), "LABELS": labels},
             (verdict, label_kind, parity), (table_row, section_case)),
            ("table name", {"TABLES": dict(TABLES, **{address: named}),
                            "LABELS": dict(LABELS, **{address: ("ALLOWED", True, None)})},
             (verdict, section_case), (table_row, label_kind)),
        )
        for key, change, must_fail, may_pass in changes:
            for case in must_fail + may_pass:
                with named_subtest(self, change=key, case=case):
                    with mock.patch.dict(module.__dict__, change):
                        result, output = redacted_run(GeneratedSection(case))
                    verify(self, result.testsRun == 1, "the case is not run 1 time")
                    verify(self, not result.errors, "the malformed table gives an error")
                    if case in must_fail:
                        verify(self, result.failures, "the malformed table gives no failure")
                    verify(self, not (address in output or "sentinel-worker" in output),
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
                        result, output = redacted_run(GeneratedSection(case))
                    verify(self, result.testsRun == 1 and result.failures and not result.errors,
                           "the doctored input gives no failure")
                    verify(self, not (sentinel in output or address in output or "sentinel-worker" in output),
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
                verify(case, bool(hits_in(sample.encode("ascii"))) == (kind == "DENIED"),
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
                verify(self, result.testsRun == 1 and result.failures and not result.errors,
                       "the longer tag gives no failure of the parity case")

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
        verify(self, page_breaks(text) == [], "Markdown does not render the section of the page as prose")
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
                verify(self, page_breaks(doctored) == reasons,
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
        verify(self, len(lines) > RULE_KEPT_LINES + 1, "the rule holds fewer lines than main keeps")
        verify(self, hashlib.sha256(kept).hexdigest() == RULE_KEPT_SHA256,
               "the first RULE_KEPT_LINES lines of the rule are not main's:", kept)
        rest = b"\n".join(lines[RULE_KEPT_LINES:])
        verify(self, rest.endswith(b"\n") and not rest.endswith(b"\n\n"), "the rule does not end with 1 line feed")
        verify(self, " ".join(rest.decode("utf-8").split()) == RULE_POINTER,
               "what follows main's kept lines is not the pointer alone:", rest)
        verify(self, all(line.strip() and line[:1] not in (b" ", b"\t") for line in lines[RULE_KEPT_LINES:-1]),
               "a line of the pointer is blank or indented, so the pointer is not 1 paragraph")
        section_digest = hashlib.sha256(render().encode("utf-8")).hexdigest()
        verify(self, section_digest == SECTION_SHA256, "the section is not the one that SECTION_SHA256 pins:",
               render().encode("utf-8"))
        text = data.decode("utf-8")
        verify(self, not (GENERATED_START in text or GENERATED_END in text), "the rule holds a marker")
        verify(self, len(text) <= RULE_MAIN_CHARACTERS, "the rule holds more characters than on main")
        verify(self, not (PAGE.startswith(".claude/") or Path(PAGE).name == "CLAUDE.md"),
               "the page lies where every session loads it")
        verify(self, Path(os.path.normpath(Path(RULE).parent / ("../../../" + PAGE))) == Path(PAGE),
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
                        verify(self, part in MAINTAINER_DECISION_CLAUSES,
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
                verify(self, "{}, which lies in {}".format(place, where) in flat,
                       "the section does not say where the place lies")
        verify(self, not ("of the index in this list" in flat or "places of the index" in flat),
               "the section calls a place of the working copy a place of the index")

    def test_the_page_says_that_its_section_is_part_of_the_rule(self):
        """The note of the page, above its section, says that the section is part of the rule.

        It names the reach of the rule as the rule does, public or potentially public surfaces.
        """
        text = (ROOT / PAGE).read_text(encoding="utf-8")
        note = " ".join(text.split(GENERATED_START)[0].split())
        verify(self, "is part of the rule and binds as the rule does" in note, "the page does not bind its section")
        verify(self, "public or potentially public surface" in note, "the page narrows the reach of the rule")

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
        verify(self, comments.count(POINTER) == 1, "the comments do not hold the pointer 1 time")
        paragraphs = [[]]
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("#") and stripped != "#":
                paragraphs[-1].append(stripped[1:])
            elif paragraphs[-1]:
                paragraphs.append([])
        flat = [" ".join(" ".join(paragraph).split()) for paragraph in paragraphs]
        verify(self, [text for text in flat if POINTER in text] == [POINTER],
               "the paragraph of the pointer holds more than the pointer")
        rest = comments.replace(POINTER, " | ").lower()
        for word in RESTATED_WORDS:
            with named_subtest(self, word=word):
                verify(self, not (word.lower() in rest), "the comments restate the suite")
        texts = [row[0] for name in sorted(TABLES) for row in TABLES[name]] + [text for text, _, _ in claims().values()]
        for text in texts:
            words = " ".join(text.split()).lower()
            if len(words.split()) >= 5:
                verify(self, not (words in rest), "the comments restate a row or a claim")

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
        verify(self, step_runs("jobs:\n  a:\n    steps:\n      - name: x\n        run: echo 1\n"
                               "      - run: echo 2\n") == ["echo 1", "echo 2"], "the 2 values differ")
        verify(self, step_runs("jobs:\n  a:\n    steps:\n      - name: x\n        run: |\n          cat <<'EOF'\n"
                               "          run: echo 1\n          EOF\n") == ["|"], "the 2 values differ")
        for number, text in enumerate(("jobs:\n  a:\n    steps:\n      - name: x\n       run: echo 1\n",
                                       "jobs:\n  a:\n    steps:\n      name: x\n"), 1):
            with named_subtest(self, steps_fail_closed=number):
                verify(self, step_runs(text) is None, "the value is not None")
        verify(self, reaches(["docs/**/*.md"], PAGE), "the condition does not hold")
        verify(self, not reaches(["docs/**/*.md", "!" + PAGE], PAGE), "the condition holds")
        verify(self, reaches(["!docs/**", "docs/**/*.md"], PAGE), "the condition does not hold")
        verify(self, not reaches(["*.md"], PAGE), "the condition holds")
        verify(self, paths_filters('on:\n  push:\n    paths:\n      - "a/**"\n      - "!a/b.md"\n')
               == {"push": ["a/**", "!a/b.md"]}, "the 2 values differ")
        for number, text in enumerate(('on:\n  push:\n    paths:\n      - "a/**"\n\n      - "!a/b.md"\n',
                                       'on:\n  push:\n    paths:\n      - "a/**"\n# a comment\n      - "!a/b.md"\n',
                                       'on:\n  push:\n    paths:\n      - "a/**"\n  # a comment\n'
                                       '      - "!a/b.md"\n'), 1):
            with named_subtest(self, read_on=number):
                verify(self, paths_filters(text) == {"push": ["a/**", "!a/b.md"]}, "the 2 values differ")
        for number, text in enumerate(('on:\n  push:\n    paths:\n      - "a/**"\n      - a/b.md\n',
                                       'on:\n  push:\n    paths:\n      - "a/?.md"\n',
                                       'on:\n  push:\n    paths-ignore:\n      - "a/**"\n',
                                       'on:\n  push:\n    paths-ignore: ["a/**"]\n',
                                       'on:\n  push:\n    paths: ["a/**"]\n',
                                       'on:\n  pull_request_target:\n    paths:\n      - "a/**"\n',
                                       'on:\n  push:\n    paths:\n      - "a/**"\n    paths:\n      - "b/**"\n',
                                       'jobs:\n  push:\n    paths:\n      - "a/**"\n'), 1):
            with named_subtest(self, fails_closed=number):
                verify(self, paths_filters(text) is None, "the value is not None")
        verify(self, trigger_keys('on:\n  pull_request:\n    paths:\n      - "a/**"\n  push:\n    branches:\n'
                                  '      - main\n    paths:\n      - "a/**"\n')
               == {"pull_request": {"paths": ["a/**"]}, "push": {"branches": ["main"], "paths": ["a/**"]}},
               "the 2 values differ")
        for number, text in enumerate(('on:\n  push:\n    types: [opened]\n', 'on:\n  push:\n    - main\n',
                                       'on:\n  push:\n    paths:\n    - "a/**"\n', 'on:\n  push:\n  push:\n',
                                       'on: push\n'), 1):
            with named_subtest(self, keys_fail_closed=number):
                verify(self, trigger_keys(text) is None, "the value is not None")
        text = (ROOT / LINK_WORKFLOW).read_text(encoding="utf-8")
        filters = paths_filters(text)
        verify(self, filters is not None, "a paths filter of the workflow holds an item that this case cannot read")
        verify(self, sorted(filters or {}) == ["pull_request", "push"],
               "the workflow does not hold 1 paths filter for each of pull_request and push")
        for trigger, patterns in sorted((filters or {}).items()):
            for rel in (PAGE, RULE):
                with named_subtest(self, trigger=trigger, path=rel):
                    verify(self, reaches(patterns, rel), "the filter does not reach the file")
        keys = trigger_keys(text)
        verify(self, keys is not None and {trigger: sorted(each) for trigger, each in keys.items()}
                     == {"pull_request": ["paths"], "push": ["branches", "paths"]}
                     and keys["push"]["branches"] == ["main"],
               "a trigger of the workflow holds a setting other than its paths filter and the push branch main")
        lines = [line.strip() for line in text.split("\n")]
        verify(self, not any(re.search(r"""(?:^|[\s{,])(["']?)if\1[ \t]*:""", line) for line in lines),
               "the workflow holds a condition")
        runs = step_runs(text)
        verify(self, runs is not None and runs.count("python3 -I tools/check-links.py") == 1,
               "no step has the run value python3 -I tools/check-links.py")

    def test_check_runs_every_case_of_this_class(self):
        """--check runs the drift case too, so it fails where only the loaded module docstring differs.

        The source of this suite and the page still hold the section, and the module docstring as
        Python loads it is replaced, so only the drift case sees the difference; --check must name
        that case and exit 1, and print no text of the docstring. Run inside --check, this case
        passes without a check, so --check does not run itself.
        """
        if CHECKING:
            return
        sentinel = "sentinel-text-of-a-docstring"
        module = sys.modules[__name__]
        output = io.StringIO()
        with mock.patch.dict(module.__dict__, {"__doc__": sentinel + "\n"}), contextlib.redirect_stdout(output):
            status = main(["--check"])
        verify(self, status == 1, "--check does not exit 1")
        verify(self, (DRIFT_CASE + ": does not hold") in output.getvalue().split("\n"),
               "--check does not name the drift case")
        verify(self, not (sentinel in output.getvalue()), "--check prints the text of the docstring")


# The environment variable through which RedRunOutput gives each case of PlantedFailure its text.
PLANTED_VARIABLE = "NO_WORKER_IDENTIFIERS_PLANTED_TEXT"
# The environment variable that names the 2 descriptors that each planted run inherits beside 1 and
# 2, open on the files that receive its standard output and its standard error.
PLANTED_DESCRIPTORS = "NO_WORKER_IDENTIFIERS_PLANTED_DESCRIPTORS"
# Each planted run of this process, by the name of its case, as planted_run() gives it.
PLANTED_RUNS = {}
RUN_ALL_CHECKS = "tools/run_all_checks.sh"
# A select graphic rendition sequence, which a runner may write around a category to colour it.
COLOUR_SEQUENCE = re.compile(rb"\x1b\[[0-9;]*m")


class PlantedFailure(unittest.TestCase):
    """Cases that each fail through 1 route, with a planted text in what they raise, compare, or write.

    load_tests() leaves them out of every run of this suite by its module; RedRunOutput runs each
    by its name in a child process, as CI runs this suite, with the planted text in
    PLANTED_VARIABLE. They keep a bare assert statement, assertEqual(), self.fail(), and a raw
    subTest() on purpose, as routes that the runner must redact; every other case of this suite
    asserts through verify() and names its subtests through named_subtest().
    """

    def planted(self):
        return os.environ.get(PLANTED_VARIABLE, "planted-text")

    def setUp(self):
        if self._testMethodName == "test_an_error_in_set_up":
            raise KeyError(self.planted())

    def test_an_assert_statement(self):
        text = self.planted()
        assert text == "", text

    def test_an_assertion_error_raised(self):
        raise AssertionError(self.planted())

    def test_an_assert_equal(self):
        self.assertEqual(self.planted(), "")

    def test_an_uncaught_exception_of_a_library_call(self):
        Path(self.planted()).read_bytes()

    def test_a_failing_subtest(self):
        with self.subTest(number=1, flag=True, empty=None, row=self.planted()):
            self.fail(self.planted())

    def test_a_failing_verify_that_compares_a_value(self):
        verify(self, self.planted() == "", "the planted value is not empty", self.planted())

    def test_a_report_of_the_scan(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            git_bytes(root, "init", "-q")
            (root / "notes.txt").write_text("by " + self.planted() + "\n", encoding="utf-8")
            git_bytes(root, "add", "notes.txt")
            failures, read = scan(root, {})
        verify(self, not failures, tree_report(failures, read))

    def test_a_report_of_the_drift_check(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for rel in MIRRORS:
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text(GENERATED_START + "\n" + self.planted() + "\n" + GENERATED_END + "\n",
                                        encoding="utf-8")
            mirrors = drift(root)
        verify(self, not mirrors, mirror_report(mirrors, []))

    def test_an_exception_of_a_type_that_builtins_does_not_hold(self):
        raise subprocess.CalledProcessError(1, [self.planted()], output=self.planted())

    def test_writes_to_streams_bound_from_before_the_hold(self):
        out, err = (int(number) for number in os.environ[PLANTED_DESCRIPTORS].split())
        buffers = sys.stdout, sys.stderr
        with open(out, "w", encoding="utf-8", closefd=False) as early_out, \
                open(err, "w", encoding="utf-8", closefd=False) as early_err:
            sys.stdout, sys.stderr = early_out, early_err
            try:
                print(self.planted(), file=sys.stdout, flush=True)
                print(self.planted(), file=sys.stderr, flush=True)
            finally:
                sys.stdout, sys.stderr = buffers
        verify(self, False, "the planted case writes its text and fails")

    def test_an_error_in_set_up(self):
        """Never reached, since setUp() raises first."""

    def test_a_report_given_lines_that_no_producer_returned(self):
        failures, read = scan(ROOT, ALLOWLIST)
        failures = [self.planted()]
        verify(self, not failures, tree_report(failures, read))

    def test_words_that_are_no_literal(self):
        verify(self, False, "the planted text " + self.planted())

    def test_output_that_a_failing_case_writes(self):
        sys.stdout.write(self.planted() + "\n")
        sys.stderr.write(self.planted() + "\n")
        verify(self, False, "the planted case writes its text and fails")

    def test_a_write_to_file_descriptor_1(self):
        os.write(1, (self.planted() + "\n").encode("utf-8"))
        verify(self, False, "the planted case writes its text and fails")

    def test_a_write_to_file_descriptor_2(self):
        os.write(2, (self.planted() + "\n").encode("utf-8"))
        verify(self, False, "the planted case writes its text and fails")

    def test_output_of_a_child_process(self):
        subprocess.run([sys.executable, "-I", "-c", "import os, sys; text = os.environ[sys.argv[1]] + '\\n';"
                        " sys.stdout.write(text); sys.stdout.flush(); sys.stderr.write(text)", PLANTED_VARIABLE],
                       stdin=subprocess.DEVNULL, timeout=60)
        verify(self, False, "the planted case writes its text and fails")

    def test_a_print_to_the_streams_that_python_started_with(self):
        print(self.planted(), file=sys.__stdout__)
        print(self.planted(), file=sys.__stderr__)
        verify(self, False, "the planted case writes its text and fails")

    def test_words_assembled_from_adjacent_literals(self):
        verify(self, False, "planted-words" "@" "adjacent-literals.zz")

    def test_an_exception_that_escapes_the_runner(self):
        raise KeyboardInterrupt(self.planted())


def planted_run(name):
    """(text, token, exit status, standard output, standard error) of the case name of PlantedFailure.

    The case is run by its name in a child process, through the command line that CI and
    tools/run_all_checks.sh run, with that name added, and with the planted text in
    PLANTED_VARIABLE: a path inside a temporary folder whose name holds token, a random token,
    and whose last part is an address, assembled at run time, that holds the token too. Its
    standard output and its standard error each go to a file, which the child also inherits as
    1 more descriptor, named in PLANTED_DESCRIPTORS, as a descriptor open on its output from
    before the hold. Each output is read as bytes, with colour sequences left out. Each name is
    run 1 time in this process, and later calls give the same run.
    """
    if name not in PLANTED_RUNS:
        token = secrets.token_hex(16)
        with tempfile.TemporaryDirectory(prefix="planted-" + token + "-") as folder, \
                tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
            text = str(Path(folder) / caught("planted-" + token, PLACEHOLDER_DOMAIN))
            env = {key: value for key, value in os.environ.items() if key != "FORCE_COLOR"}
            env.update({PLANTED_VARIABLE: text, PLANTED_DESCRIPTORS: "{} {}".format(out.fileno(), err.fileno()),
                        "NO_COLOR": "1"})
            done = subprocess.run([sys.executable, "-I", str(ROOT / SUITE), "PlantedFailure." + name],
                                  cwd=str(ROOT), env=env, stdout=out, stderr=err, stdin=subprocess.DEVNULL,
                                  pass_fds=(out.fileno(), err.fileno()), timeout=300)
            streams = []
            for stream in (out, err):
                stream.seek(0)
                streams.append(COLOUR_SEQUENCE.sub(b"", stream.read()))
        PLANTED_RUNS[name] = (text, token, done.returncode) + tuple(streams)
    return PLANTED_RUNS[name]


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


class RedRunOutput(unittest.TestCase):
    """A red run prints the name of a case, its category, and record_lines() only, as CI runs it.

    Each case whose name ends in prints_no_planted_text runs 1 case of PlantedFailure by its name
    in a child process, through the command line that CI and tools/run_all_checks.sh run, with
    that name added. The planted text is a path inside a temporary folder whose name holds a
    random token, and the last part of that path is an address assembled at run time that holds
    the token too. The child must exit 1 and name the planted case after its category, FAIL or
    ERROR, or, for an exception that escapes the run, print the 1 line of RedactingRunner for it,
    and neither its standard output nor its standard error may hold the token, or the words of
    the planted case where it gives verify() an address as adjacent literals. A planted case that
    writes output must have its record print the line HELD_OUTPUT with the sha256 of exactly what
    it wrote, and any other must print no such line. So a revert of RedactingRunner in the
    __main__ block, of the hold of file descriptors 1 and 2, of the line that states the digest of
    held output, or of the path of RedactedResult that the route takes, fails the case.
    test_each_route_prints_only_what_the_section_states runs every case of PlantedFailure the
    same way, through planted_run(), and compares the kinds of item that reach each stream with
    the row of OUTPUT_ROUTES that the section states. The other cases pin which literals
    record_lines() prints as they are, and that CI and tools/run_all_checks.sh run this suite as
    that script.
    """

    def check_planted_run(self, name, category, named=None, held=(), wrote=0):
        """Run the planted case name as CI runs the suite, and check what the child prints.

        wrote is the number of times that the case writes its planted text and a line feed: when
        it is 1 or more, the output must hold the line HELD_OUTPUT with the sha256 of that text
        repeated so many times, so the record of the case states the digest of what it wrote; when
        it is 0, the output must hold no such line.
        """
        text, token, status, out, err = planted_run(name)
        output = out + b"\n" + err
        verify(self, status == 1, "the planted case does not exit 1")
        verify(self, not (token.encode("ascii") in output), "the output holds the planted text")
        verify(self, not any(words.encode("ascii") in output for words in held),
               "the output holds the planted words")
        named = named if named is not None else category + ": __main__.PlantedFailure." + name
        verify(self, named.encode("ascii") in output,
               "the output does not name the planted case after its category")
        if wrote:
            line = HELD_OUTPUT + hashlib.sha256(((text + "\n") * wrote).encode("utf-8")).hexdigest()
            verify(self, line.encode("ascii") in output.split(b"\n"),
                   "the output does not hold the digest of what the planted case wrote")
        else:
            verify(self, not (HELD_OUTPUT.encode("ascii") in output),
                   "the output holds a digest of output that the planted case does not write")

    def test_an_assert_statement_prints_no_planted_text(self):
        self.check_planted_run("test_an_assert_statement", "FAIL")

    def test_an_assertion_error_raised_prints_no_planted_text(self):
        self.check_planted_run("test_an_assertion_error_raised", "FAIL")

    def test_an_assert_equal_prints_no_planted_text(self):
        self.check_planted_run("test_an_assert_equal", "FAIL")

    def test_an_uncaught_exception_of_a_library_call_prints_no_planted_text(self):
        self.check_planted_run("test_an_uncaught_exception_of_a_library_call", "ERROR")

    def test_a_failing_subtest_prints_no_planted_text(self):
        self.check_planted_run("test_a_failing_subtest", "FAIL")

    def test_an_error_in_set_up_prints_no_planted_text(self):
        self.check_planted_run("test_an_error_in_set_up", "ERROR")

    def test_a_report_given_lines_that_no_producer_returned_prints_no_planted_text(self):
        self.check_planted_run("test_a_report_given_lines_that_no_producer_returned", "FAIL")

    def test_words_that_are_no_literal_print_no_planted_text(self):
        self.check_planted_run("test_words_that_are_no_literal", "FAIL")

    def test_output_that_a_failing_case_writes_prints_no_planted_text(self):
        self.check_planted_run("test_output_that_a_failing_case_writes", "FAIL", wrote=2)

    def test_a_write_to_file_descriptor_1_prints_no_planted_text(self):
        self.check_planted_run("test_a_write_to_file_descriptor_1", "FAIL", wrote=1)

    def test_a_write_to_file_descriptor_2_prints_no_planted_text(self):
        self.check_planted_run("test_a_write_to_file_descriptor_2", "FAIL", wrote=1)

    def test_output_of_a_child_process_prints_no_planted_text(self):
        self.check_planted_run("test_output_of_a_child_process", "FAIL", wrote=2)

    def test_a_print_to_the_streams_that_python_started_with_prints_no_planted_text(self):
        self.check_planted_run("test_a_print_to_the_streams_that_python_started_with", "FAIL", wrote=2)

    def test_words_assembled_from_adjacent_literals_print_no_planted_text(self):
        self.check_planted_run("test_words_assembled_from_adjacent_literals", "FAIL",
                               held=(caught("planted-words", "adjacent-literals" + "." + "zz"),))

    def test_an_exception_that_escapes_the_runner_prints_no_planted_text(self):
        self.check_planted_run("test_an_exception_that_escapes_the_runner", "ERROR",
                               named=ESCAPED_RUN + ": KeyboardInterrupt")

    def test_each_route_prints_only_what_the_section_states(self):
        """Each route of OUTPUT_ROUTES prints on each stream exactly the kinds that its row states.

        The routes are exactly the cases of PlantedFailure, each named 1 time, and each kind that a
        row states is a key of OUTPUT_KINDS. Each case is run through planted_run(), as CI runs the
        suite, must exit 1, and each line of its standard error and of its standard output that is
        not blank is sorted into a kind by output_kinds(), with planted where a stream holds the
        token of the planted text and checkout where it holds the path of this checkout. The kinds
        seen on each stream must be the kinds that the row states for it, no more and no fewer, so
        the section, which render() builds from these rows, states what a red run prints, and a
        change of the runner that prints another kind, or 1 fewer, on any route does not hold here
        until the row, and so the section, changes with it. A red run names the route by the
        number of its row only.
        """
        names = unittest.defaultTestLoader.getTestCaseNames(PlantedFailure)
        routes = [name for _, name, _, _ in OUTPUT_ROUTES]
        verify(self, sorted(routes) == sorted(names) and len(set(routes)) == len(routes),
               "the routes are not the cases of PlantedFailure, each 1 time")
        keys = {key for key, _, _ in OUTPUT_KINDS}
        verify(self, all(set(error) | set(output) <= keys for _, _, error, output in OUTPUT_ROUTES),
               "a route states a kind that OUTPUT_KINDS does not hold")
        for number, (_, name, error, output) in enumerate(OUTPUT_ROUTES, 1):
            with named_subtest(self, route=number):
                _, token, status, out, err = planted_run(name)
                verify(self, status == 1, "the planted case does not exit 1")
                verify(self, output_kinds(err, token) == set(error),
                       "the kinds that reach standard error are not those that the route states")
                verify(self, output_kinds(out, token) == set(output),
                       "the kinds that reach standard output are not those that the route states")

    def test_a_literal_that_gives_a_candidate_or_is_not_printable_ascii_is_no_printed_word(self):
        """literal_words() keeps a literal of verify() only when its decoded text is printable ASCII
        and gives no candidate, so adjacent literals or an escape that assemble an address, and a
        literal that holds a control character, are printed only as their sha256. A literal that
        writes a lone surrogate as an escape is left out with no error, and label() and
        named_subtest() name a text that holds a lone surrogate, as os.fsdecode() gives for a byte
        that is not valid UTF-8, by the digest of its surrogatepass encoding."""
        source = "\n".join((
            "verify(self, False, 'plain words')",
            "verify(self, False, 'planted' '" + "@" + "' 'adjacent-literals.zz')",
            "verify(self, False, 'planted\\x40adjacent-literals.zz')",
            "verify(self, False, 'a tab\\there')",
            "verify(self, False, 'a letter \\xe9')",
            "verify(self, False, 'a lone surrogate \\ud800')",
            "verify(self, False, words)",
            ""))
        verify(self, not candidates(source.encode("utf-8")), "the source of the case gives a candidate")
        verify(self, literal_words(source) == frozenset({"plain words"}), "the 2 values differ")
        raw = os.fsdecode(b"raw\xff.txt")
        verify(self, label(raw) == "sha256 " + sha256_prefix(raw.encode("utf-8", "surrogatepass")),
               "label() does not name a text with a lone surrogate by its digest", raw)
        verify(self, named_subtest(self, row=raw) is not None, "named_subtest() gives no subtest")
        verify(self, literal_words("verify(") == frozenset(), "the value is not empty")
        verify(self, "the planted case writes its text and fails" in verify_words(), "the value is not held")

    def test_ci_and_run_all_checks_run_this_suite_as_its_script_with_no_argument(self):
        """The workflow and tools/run_all_checks.sh each run this suite as its script, 1 time.

        Each holds the run line of this suite, python3 -I and its path with no argument, exactly
        1 time, and every other line of each that names its path is a comment, so neither runs
        it through another runner, such as python3 -m unittest, which would print tracebacks and
        messages as unittest does.
        """
        for rel, run_line in ((WORKFLOW, "run: python3 -I " + SUITE), (RUN_ALL_CHECKS, "run python3 -I " + SUITE)):
            with named_subtest(self, file=rel):
                lines = [line.strip() for line in (ROOT / rel).read_text(encoding="utf-8").split("\n")]
                verify(self, lines.count(run_line) == 1, "the file does not run this suite as its script 1 time")
                verify(self, all(line == run_line or line.startswith("#") for line in lines if SUITE in line),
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


def failing_cases():
    """1 line for each case of GeneratedSection that does not pass, by name only."""
    lines = []
    CHECKING.append(True)
    try:
        for name in unittest.defaultTestLoader.getTestCaseNames(GeneratedSection):
            result = unittest.TestResult()
            GeneratedSection(name).run(result)
            if not result.wasSuccessful() or result.skipped:
                lines.append("{}: does not hold".format(name))
    finally:
        CHECKING.pop()
    return lines


def main(argv):
    """The developer modes, which CI does not run; the exit status is 1 when a line is printed.

    --check prints 1 line, digests only, for each mirror whose section differs from render(), 1
    line with the category of its error for each mirror that cannot be read, and 1 line, by name
    only, for each case of GeneratedSection that does not pass, the drift case
    included, so a table or a claim whose kind the scan does not give, and a module docstring
    that Python loads without the section, fail it as the drift does. --write checks that
    each mirror can be read and written and holds 1 pair of markers, and only then writes
    render() into each that does not hold it already, 1 after the other; else it writes none and
    prints 1 line for each mirror that it cannot use, naming its path and the category of its
    error or a fixed phrase. Each write replaces the whole file, and an OSError in a write does
    not stop the writes after it: it can leave its mirror empty or truncated, a later mirror that
    needs the section is still written, and the mirror whose write failed is named by its path,
    the words write failed, the file may be empty or truncated, and the category of its error.
    Any other exception in a write stops --write with a traceback.
    """
    if argv == ["--check"]:
        lines = drift(ROOT) + failing_cases()
    else:
        lines = write_sections(ROOT)
    for line in lines:
        print(line)
    return 1 if lines else 0


if __name__ == "__main__":
    if sys.argv[1:] in (["--check"], ["--write"]):
        sys.exit(main(sys.argv[1:]))
    unittest.main(testRunner=RedactingRunner)
