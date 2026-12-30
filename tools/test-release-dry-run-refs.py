#!/usr/bin/env python3
"""Tests the ref comparison of tools/release-dry-run.sh by running the whole script in throwaway
folders.

The script's header states what the dry run proves at exit, how it proves it, what it does not
catch and the rules that its git calls keep; this docstring does not repeat them, and states what the
cases do and what they show. In these cases the script's worktree is the main worktree of the case's
repository, and no case runs in a clone made shallow. Cases
12, 13, 23 and 27 show the first sentence of the header's residual, and cases 15, 28, 29 and 30 the
second. No case shows the third or the fourth. Both runs of the skipped-ref case show the fifth, for a
tag and for a branch written before the run; no case writes such a ref during the run.

This test runs the real script, not an excerpt of it. Each ref case builds a repository in a
temporary folder whose commits hold a copy of tools/release-dry-run.sh, byte for byte, and
stand-ins for the tools it calls, and runs that copy with bash from the main worktree, so bash
itself reads every line of the script, in whatever spelling, and runs every line that the run
reaches. The stand-ins are 1 small Python
program, written under the name of each Python tool, and a tools/release-package.sh that runs it:
they read and stamp the versions and dates, build a fixed archive, refuse a release date that the
Released line does not name, write the site files that the script's assertions read, and pass every
gate. The repository has branches main, feature and other (other checked out in a second
worktree), a lightweight tag v1.0.0, an annotated tag v0.9.0 and refs/remotes/origin/main.

A ref case's writes are made at 5 points. A git stand-in, first on PATH for the run, runs the real
git for every call and makes the writes of the first 4 points. When the script first asks git to add
a worktree, the stand-in makes the case's first writes, which are all another worktree's, before it
adds the worktree. Once that call has added the worktree, the stand-in records the commit that the
new worktree's HEAD resolves to, makes the case's added writes and records the commit that HEAD then
resolves to. When the script runs git commit-tree given the dry run's message, which it does once it
has read the parent of its commit, the stand-in first makes the case's parent writes, in the dry
run's worktree, then runs that call and records the commit it prints. After the first later git call
that leaves the HEAD of the dry run's worktree at that commit, before that call returns, the
stand-in makes the case's second writes, in the dry run's worktree: these are the dry run's own
writes, or another worktree's writes when they need the dry run's commit. Once the check of step 5,
the script's last step before step 6, has passed, its stand-in makes the case's late writes, in the
dry run's worktree. So the before snapshot must precede the dry
run's first ref write, the leak check must read the commit that the dry run's git commit-tree wrote,
not the HEAD of its worktree at step 6 (case 39), and the after snapshot and the leak check must
follow step 5; a script in which any of these does not hold fails a ref case. A write that fails
ends the git call, or the run of that check, that makes it with exit 97, so the run cannot pass.
Every ref case also requires the commit that git commit-tree wrote to be a child of the commit that
the dry run's worktree resolved to once the added writes had run, with the dry run's identity, dates
and message, and with the tree of the commit that worktree was added at, changed only in the version
bump and the Released line. So a script that reads the parent in another folder fails case 42, and
a script that writes the tree in another folder, whose index holds no version bump, fails every ref
case. A script whose move of the HEAD of that worktree follows it to the branch moves feature onto
its commit and fails case 44. A script whose git commit-tree reads HEAD again makes a child of
feature and fails case 43, and a script whose move of that HEAD does not require it to be at the
parent moves it from feature and passes, which fails case 43. Every ref case other than cases 31 and
43 requires all 5 points to have been reached and its writes to have succeeded; case 31 requires
the first 4, and requires the run to stop before the fifth, and case 43 requires the first 3, and
requires the run to stop before the fourth.
Concurrency is modelled as sequenced writes, which a snapshot comparison cannot tell from a race,
and no real race is run.

A case expected to pass must exit 0 with the script's success message. A ref case expected to fail
must exit 1 without it, print the ref that differs and, when it fails on the snapshot comparison,
print that comparison's sentence, which says that a ref changed during the run, not who changed it,
and the whole before snapshot and the whole after one; when it fails on the leak check, it must
print the leak check's sentence, which says that no ref may contain the dry run's commit, with that
commit, followed by the refs that the case puts on that commit or a descendant of it. The test
reads those snapshots itself, with git, after the case's setup and once the run has ended, in the
format that the failure message prints. Each ref case also checks that its writes took effect: it
compares the whole-repository listing of git
for-each-ref, which the old whole-repository hash compared, taken after the case's setup and again
after the run, and requires exactly the refs that the case names to differ, so the old check failed
exactly the ref cases that name one. Case 20 also requires its new branch to be at a child of the
dry run's commit, case 27 requires its ref to be at a tree, cases 28 and 29 require the other
worktree's ref and HEAD to be at the dry run's commit, case 30 requires ORIG_HEAD of the main
worktree to be at the dry run's commit, case 31 requires the HEAD that its failure names to be at a
child of the dry run's commit, and cases 36, 37 and 38 require their new branch to be at a child of
the dry run's commit that their replace ref, graft or shallow entry shows with no parent.

The ref cases, each with its expected outcome:

- 01, the dry run alone: passes.
- 02, a concurrent commit on a branch in another worktree: passes.
- 03, a concurrent update of refs/remotes/origin/main, as a fetch does: passes.
- 04, a concurrent new branch from another worktree: passes.
- 16, as 02 with the main worktree detached: passes.
- 05, the dry run moves an existing tag: fails, naming the tag.
- 06, the dry run creates the dry tag at its commit: fails, naming the tag.
- 07, the dry run checks out a new branch at its commit in its worktree: fails, naming the branch.
- 08, the dry run puts its commit on the branch the main worktree has checked out: fails, naming
  HEAD's commit.
- 09, the dry run puts its commit on the detached HEAD of the main worktree: fails, naming HEAD's
  commit (the old whole-repository hash passed it, since git for-each-ref lists no HEAD).
- 10, the dry run adds a note: fails, naming the notes ref.
- 11, the dry run points a remote-tracking ref at its commit: fails, naming its commit and that ref.
- 12, the dry run deletes a branch other than the checked-out one: passes, an accepted residual.
- 13, the dry run moves a remote-tracking ref to a commit that already existed: passes, an accepted
  residual.
- 14, a concurrent tag from another worktree: fails, naming the tag, an accepted false failure,
  since tags are release artefacts.
- 15, a per-worktree ref inside the dry run's own worktree: passes, a blind spot before and after.
- 17, the dry run switches the main worktree to a new branch at the same commit: fails, naming the
  branch HEAD names.
- 18, the dry run detaches the main worktree at the same commit: fails, naming HEAD as detached
  (the old whole-repository hash passed it).
- 19, the dry run attaches a detached main worktree to main at the same commit: fails, naming the
  branch HEAD names (the old whole-repository hash passed it).
- 20, the dry run makes a child commit of its commit and points a new branch at that descendant:
  fails, naming the branch.
- 21, the dry run points refs/stash and a ref in a namespace of its own at its commit: fails,
  naming both.
- 22, the dry run deletes an existing tag: fails, printing the before snapshot that names it.
- 23, the dry run deletes a remote-tracking ref and a ref in a namespace of its own: passes, an
  accepted residual.
- 24, another worktree moves the branch the main worktree has checked out: fails, printing both
  snapshots.
- 25, the dry run deletes the branch the main worktree has checked out: fails closed, since HEAD
  then resolves to no commit.
- 26, another worktree detaches the main worktree's HEAD at the same commit: fails, naming HEAD as
  detached (the old whole-repository hash passed it).
- 27, the dry run points a ref in a namespace of its own at its commit's tree: passes, an accepted
  residual, since a ref that peels to no commit contains no commit.
- 28, another worktree points a per-worktree ref of its own at the dry run's commit: passes, an
  accepted residual, since git for-each-ref lists no other worktree's per-worktree refs.
- 29, another worktree checks out the dry run's commit on a detached HEAD: passes, an accepted
  residual, since git for-each-ref lists no HEAD.
- 30, the dry run points ORIG_HEAD of the main worktree at its commit: passes, a blind spot before
  and after, since git for-each-ref lists no ref outside refs/.
- 31, once the dry run's worktree is at its commit, a write keeps that commit in a ref and moves the
  HEAD of the dry run's worktree to a child of it: fails closed at the commit, naming that HEAD and
  the dry run's commit.
- 32, the dry run moves an existing tag after its last step: fails, naming the tag.
- 33, the dry run points a ref in a namespace of its own at its commit after its last step: fails,
  naming that ref.
- 34, the dry run adds a note under a notes ref other than refs/notes/commits: fails, naming that
  notes ref.
- 35, the dry run points per-worktree refs of the main worktree at its commit: fails, naming both.
- 36, the dry run points a new branch at a descendant of its commit and hides that commit's parent
  with a replace ref: fails, naming the branch.
- 37, as 36 with a graft in place of the replace ref: fails, naming the branch.
- 38, as 36 with a shallow entry in place of the replace ref: fails, naming the branch.
- 39, the dry run keeps its commit in a ref and moves the HEAD of its worktree to a child of it after
  its last step: fails, naming its commit and that ref.
- 40, the dry run moves an existing notes ref: fails, printing both snapshots.
- 41, the dry run deletes an existing notes ref: fails, printing both snapshots.
- 42, the dry run's worktree is moved to feature after it is added and before the dry run makes its
  commit: passes, and the dry run's commit is a child of feature.
- 43, the dry run's worktree is moved to feature after the dry run reads the parent of its commit:
  fails closed at the move of that HEAD, naming the parent and the dry run's commit, which is a child
  of that parent.
- 44, the dry run's worktree is attached to feature after it is added: passes, the dry run's commit
  is a child of feature, and feature does not move.

The 12 fail-closed cases run the whole script too: in a folder that is not a repository, in a
repository whose HEAD resolves to no commit, with a branch read that exits 2, with a tag and note
listing that git refuses in the before snapshot, with one that git refuses only in step 6, with a
leak check that git refuses, with each git call that makes or reads the dry run's commit or moves
HEAD to it refused in turn, with each git call that lists the filter drivers, finds the
info/attributes file, names the empty tree or reads the filter drivers that the attributes of the
dry run's commit name, git ls-tree and git check-attr, refused in turn, with the git check-attr that
asks git to refuse a GIT_ATTR_SOURCE that names no tree refused with another message than git's
own for that refusal, at exit 128 or at exit 1, or given git's own message at exit 1, or at exit
128 with another line after it or before it, with a blank line after it or before it, without the
newline that ends it, with a NUL byte after it, before it, inside it or before its newline, with a
carriage return or a space before its newline, after a line that holds a full stop, with a full stop
at its end and a blank line after it, with 3 full stops in a row and more words after it, or with a
line of only a full stop and then 2 blank lines after it, with an info/attributes file that cannot
be read, since it is a folder, with a git that ignores GIT_ATTR_SOURCE, and, in the check of
GIT_ATTR_SOURCE, with a mktemp that fails, a temporary file that standard error cannot be written
to, a cmp that cannot compare, a cat that cannot read that file to show it and an rm that cannot
remove, each in turn, each fails with exit 1
and the script's message, never read as an empty listing; in a repository with no tag and no note
it passes. A refused call is made by a git wrapper, first on PATH, that prints "wrapper: refused"
and the argument it refuses and exits 128, or the status the case names, when it is given that
argument, from the call that the case names on, and otherwise runs git. git's own
message is given by a git wrapper, first on PATH, that writes the standard error that the case
names, byte for byte, from a file, and exits with the status the case names, on each git check-attr
call not given --source, and otherwise runs git; the whole standard error of each run with that
wrapper must be that standard error as cat -v shows it, with a newline added when it does not end
with one, and then the script's message. The git that ignores GIT_ATTR_SOURCE is a git
wrapper, first on PATH, that removes it from the environment of every call. A failing mktemp, cmp,
cat or rm is a stand-in of that name, first on PATH: the mktemp stand-in exits 1, or prints the name
of a file in a folder that does not exist, so that the redirection of standard error to it fails,
git does not run and cmp cannot read that file; the cmp stand-in exits 2, as cmp does when it cannot
compare; the cat stand-in exits 2, in 1 run at once and in another once it has written a line that
holds full stops, where cat itself exits 1 when it cannot read a file, and the stand-in exits 10, 126
and 130 at once in 3 more runs, so the script must read a status of more than 1 digit whole, and the
script fails the run on any status of that read other than 0; and the rm stand-in exits 1 and removes
nothing. A run that a stand-in fails must record nothing after the check of GIT_ATTR_SOURCE, or,
when that check's git call does not run, after the naming of the empty tree. Each of these
wrappers, and the ones of the case of an info/attributes file that cannot be read and of the case
of those stand-ins, which refuse nothing, also records, in order, every
git call and, through a python3 wrapper first on PATH, every run of python3, which runs every tool
of the script and every Python program of its own. Each failing case requires the script's message
to be the last line of its output, the script's version line to be printed exactly when the
failing call comes after the script's read of the version, and, after the failing call or run,
nothing to be recorded other than the exit cleanup's git worktree remove and, when the failing call
is git ls-tree or git check-attr of the pipeline that reads the filter drivers of the dry-run
commit, the other call of that pipeline, so the run must end at that call. Each run of the case on
the filter settings and of the case of a git that ignores GIT_ATTR_SOURCE, and each run of the case
of the stand-ins other than the one whose rm removes nothing, must also leave in its TMPDIR no entry
that mktemp names, so the script must remove the file in which its check writes standard error on
each of those paths. These 12 cases make no ref
writes and do not use the git stand-in, so they reach none of its points and compare no listing.
The first 2 run the copy of the script in a folder that holds no commit of it, and they require the
wrapper to have recorded only the reads of the before snapshot that precede the failure. They also
turn on git's own trace2 log, which each run of git writes whatever path it is started by, and
require it to record a start of git for exactly those reads. So in a folder that is not a
repository, and in a repository whose HEAD resolves to no commit, the script makes no git call
before those reads, through PATH or by any other path, other than one that turns that log off. No
case shows which git call the script makes first in a repository whose HEAD resolves to a commit.

1 more case, the write case, runs the dry run 2 times with a git wrapper, first on PATH, that
records every call, and with a function that bash imports from the environment in place of its
printf, which, on the call that the run names, writes nothing and fails with exit 3, and otherwise
runs the builtin printf. The 2 runs name, in turn, the printf that writes git's message for cmp to
compare with the standard error of the check of GIT_ATTR_SOURCE, and the printf of the mark that
follows what cat reads of that standard error, the second call whose first argument starts with a
full stop, after that of turn_off_filters. Each run must fail with exit 1 and exactly the script's
message that it could not write that text, which names printf, before the version line, without a
message that gives a status of cmp or cat or says that git did not refuse that source, with the
function's refusal recorded once, nothing recorded after the check's git call and no entry that
mktemp names left in its TMPDIR.

1 more case, the locale case, runs the dry run with LC_ALL removed from its environment, LANG set
to C.UTF-8 and LANGUAGE to fr, with a git wrapper, first on PATH, that records the LC_ALL of each git
check-attr not given --source, and requires the run to pass and that check to run once, with LC_ALL
set to C. The wrapper also records the entries that mktemp names in that TMPDIR while that check
runs and when the script reads the version, and then makes a file under the name of each entry
that it recorded while the check ran, as another process that mktemp gives that name once the
script has freed it would. The case requires there to be 1 entry while the check runs, the file in
which it writes standard error, and none when the script reads the version, so the script must
remove that file before the run goes on, and requires the run to leave in its TMPDIR no entry that
mktemp names other than the file made later under that name, with the text that the wrapper wrote
in it, so the exit cleanup must not remove a file that another process makes under the name of a
file that the run has already removed. No git with a translation of its messages is run, so the
case shows the locale that the check gives git, not that git would translate its message without
it.

1 more case, the signal case, ends a run with HUP, INT or TERM, each in turn, which a git wrapper,
first on PATH, sends to the process group of the run when the script runs its check of
GIT_ATTR_SOURCE, once it has recorded the entries that mktemp names in the run's TMPDIR. The case
requires that entry list to hold 1 entry, the file in which the check writes standard error, the run
to end by that signal, as its exit status shows, before its read of the version, and the run to
leave in its TMPDIR no entry that mktemp names, so the script must remove that file on an exit that
such a signal causes while the check's git call runs. 1 more signal case ends a run with TERM, which
an rm stand-in, first on PATH, sends to the process group of the run once it has removed that file,
when the script removes it, and has made a new file under its name, as another process that mktemp
gives that name would; the case requires the run to end by TERM, as its exit status shows, and to
leave in its TMPDIR only that new file, with the text the stand-in wrote in it, so the script must
clear the name of the file before it removes it. The git wrapper and the rm stand-in each exit 1 if
their signal does not end them, which the script reads as a failure of the check or of the removal,
and a run that the signal does not end fails the case. 1 more signal case sends TERM in the same way
as the first, with an rm stand-in, first on PATH, that removes nothing and exits 1, so the exit
cleanup cannot remove the file of the check and writes its message, 3 times: with that write made,
refused with exit 3 and made to a pipe with no reader, each by the function of the cleanup case.
Each run must end by TERM, as its exit status shows, and leave that file in TMPDIR, the message must
be on standard error only when its write is made, and the function must have refused that write once
in each of the other 2 runs. No case sends a signal while mktemp runs, and only the hosted gate-removal
case makes the exit cleanup's removal of a folder fail.

1 more case, the line-ending case, runs the locale case and the second signal case again, each
once with a writer of the file made later that ends the line later with a CRLF and once with one
that ends it with a lone CR, and requires each such run to fail on the last assertion of its case,
the one that requires that file to hold later and an LF, with the message of that assertion; both
cases themselves run with the LF and pass. It also requires the helper of that assertion, which
compares the bytes of the file, to tell a file of later with a CRLF or a lone CR from later and an
LF, and to find later and an LF alike. A text read with its default newline handling reads a CRLF
or a CR as LF, so such a read finds all 3 files alike.

1 more case, the byte-capture case, gives run_bounded a shell that writes a CRLF and a lone CR on
standard output and a CRLF on standard error, and requires that helper to return both streams with
those bytes. Each check of the script's output that run_bounded returns, whole or by its last line,
sees each CR in the text it compares and each final LF, as does each check that compares the output
of 1 of the test's own git calls as it is; a check that looks for a part of the text does not, nor
does a check that strips the output of such a git call, or splits it into lines or into fields such
as object names, ref names, paths or counts. The held-commit case's comparison of its 2 snapshots of
the refs sees a CR inside their tag and note listing, but not a CR or LF that the strips of their
HEAD ref and HEAD commit remove, nor an LF at their end.

1 more case, the success-text case, gives the helper that finds the success message in a run's
output that message ended by a CRLF, by a lone CR and by no line end, and requires it to find each,
and to find nothing in a text without it, so a failing run that prints that message with another
line end than an LF still fails the checks that it did not print it.

1 more case, the last-line case, gives last_line a failure message ended by a CRLF, by a lone CR,
by no LF and by 2 LFs, and requires each to fail the test with a message that names how the text
ends, and a message ended by 1 LF to give its last line. Each check of the last line of a run that
fails, other than the held-commit case's comparison of the end of the text as written, and each ref
case expected to fail, reads it through last_line, so a message whose writer did not end it with
exactly 1 LF fails the case.

1 more case, the page-check case, runs the stand-in's set-release-links with --write in a folder of
its own and then with --check, which must pass, then turns 1 page that the write made to CRLF and
requires the check to exit 1 with the stand-in's message that names that page as out of date.

1 more case, the log-reader case, gives the reader of the logs and records that wrappers, recorders,
hooks and git write a file with a CRLF ending, a file with a lone CR and a file whose last line has
no LF, and requires the reader to fail the test, with a message that names the file, on each, and
to return the lines of an LF-only file and no line for an empty one.

1 more case, the skipped-ref case, writes a ref whose name git rejects, as a file of the ref store,
before the run: a tag, which the tag and note listing of the before snapshot skips with a warning
while git still exits 0, and, in turn, a branch, which only the leak check lists. The run must fail
with exit 1 at that listing, with the script's message that git wrote other text than the listing,
after git's warning that names the ref, and print the version line only in the run with the branch.

1 more case, the grep case, runs the dry run with a grep stand-in, first on PATH, that records each
of its runs among the git calls and exits 2, as grep does when it cannot read a file, when it is
given both the text and the file that the run names, and otherwise runs grep. Step 4 makes 9
searches for a text that must be absent, at its 5 calls of assert_lacks, 3 of them in loops: 2
loops over the 2 release pages and 1 over those 2 and the instructions page. The 9 runs name, in
turn, each of those 9 searches: the old zip name and the old version in each of the 2 release
pages, the sentinel date in each of the 3 pages, the sentinel date in site-src/site.json, and
the old skill version in the instructions page.
Each run must fail with exit 1 at that search, after the version line, with the script's message
that it could not search that file, and record nothing after it other than the exit cleanup's git
worktree remove.

1 more case, the match case, runs the dry run with a grep stand-in, first on PATH, that records each
of its runs among the git calls and, when it is given both the text and the file that the run
names, first appends to that file a text that the search matches, and then runs grep. The 9 runs
name, in turn, each of the 9 searches of the grep case, so grep finds a match in each. Each run must
fail with exit 1 at that search, after the version line, with exactly the script's message for that
search, and record nothing after it other than the exit cleanup's git worktree remove. The script at
main passes this case too, since a match there already failed the run with the same message: the
case pins that behaviour, which the change to step 4 keeps, and fails once a match no longer fails
the run.

1 more case, the missing-text case, runs the dry run with a grep stand-in, first on PATH, that records
each of its runs among the git calls and, when it is given exactly -q, the text and the file that the
run names, first removes from that file every line that the search matches, which it requires grep to
have found before and to find no longer, and then runs grep, which exits 1. Step 4 makes 27 searches
for a text that must be present through assert_contains, at its 21 lines that call it, 3 of them in
loops that run 3 times (2 over the 2 release pages and the instructions page, 1 over those 3 page
ids): 5 in site/_redirects, 7 in the install page, 7 in the verify page, 3 in the
instructions page, 2 in site-src/release.json and 3 in
site-src/site.json. 1 of the 7 in the install page is the whole command for Windows of the hash
check, so a page without that command fails its run. The 27 runs name, in turn, each of those 27
searches.
Each run must fail with exit 1 at that search, after the version line, with exactly the script's
message for that search, which names the file and the text, and record nothing after it other than
the exit cleanup's git worktree remove.

1 more case, the present-text grep case, runs the dry run with a grep stand-in, first on PATH, that
records each of its runs among the git calls and exits 2, as that of the grep case does, when it is
given exactly -q, the text and the file that the run names, and otherwise runs grep. The
27 runs name, in turn, each of the 27 searches of the missing-text case. Since assert_contains reads
any exit status of grep other than 0 as a failure, each run must fail in the same way as in the
missing-text case, with the same message.

1 more case, the sitemap case, covers the 6 searches of step 4 in site/sitemap.xml, which do not run
through assert_contains, 2 for each of the 3 pages: a grep -A1 that reads the page's entry, the line
that names its address and the line after it, and a grep -q that requires that entry to name the dry
run's date as its lastmod. It runs the dry run with a grep stand-in, first on PATH, that records
each of its runs among the git calls and, when it is given exactly -A1, the line that names the
address of the page that the run names and site/sitemap.xml, first requires that file to be the
stamped sitemap, then rewrites it without that page's entry or with the seed date as that entry's
lastmod, and then runs grep. The 6 runs name, in turn, each page with each of those 2 changes. Each
run must fail with exit 1 at the search that the change defeats, the read of the entry or the search
for its lastmod, after the version line, with exactly the script's message for that page, and record
nothing after it other than the exit cleanup's git worktree remove.

1 more case, the sitemap grep case, runs the dry run with a grep stand-in, first on PATH, that records
each of its runs among the git calls, exits 2 or, in turn, 5 at the grep -A1 that reads the entry of the
page that the run names and otherwise runs grep. The 6 runs name, in turn, each page with each of those
2 statuses. Each run must fail in the same way as in the sitemap case, at that search, with exactly the
script's message that it could not search site/sitemap.xml for the lastmod of that page, which names
the status of the stand-in, so no script whose message names the same status in every run passes.

1 more case, the manifest case, runs the dry run with a python3 stand-in, first on PATH, that records
each of its runs and, when it is given exactly -I, - and the dry-run version, first makes the Claude
Code manifest a symbolic link to itself, which stat cannot follow, and then runs python3. The run must
fail in the same way at that run of python3, with Python's OSError that names the manifest as its last
line.

1 more case, the skipped-manifest case, runs the dry run with the python3 stand-in of the manifest
case, which, in place of the link, removes the Claude Code manifest or, in turn, removes it and its
folder and puts a file in place of that folder, so stat raises FileNotFoundError in 1 run and
NotADirectoryError in the other. Each run must pass, with exit 0 and the success message, and record
no run of python3 that is given the path of that manifest: the step skips a manifest for these 2
errors.

1 more case, the closed-folder case, runs the dry run with a python3 stand-in, first on PATH, that
records each of its runs and, when it is given exactly -I, - and the dry-run version, sets the folder
of the Claude Code manifest to mode 000, so stat raises PermissionError, runs python3, sets the folder
to mode 700, so the exit cleanup can remove the worktree, and exits with the status of python3. The
run must fail in the same way as in the manifest case, with Python's PermissionError that names the
manifest as its last line. A user who can search a folder of mode 000, as root usually can, gets no
error from that stat, so the case first runs stat on an entry of such a folder of its own and, when
that raises FileNotFoundError, not PermissionError, skips itself with a message that says so.

1 more case, the placeholder-state case, runs the dry run with a grep stand-in, first on PATH, that
records each of its runs among the git calls and exits 1 when it is given exactly -q, the record
line that holds the zero placeholder and site-src/release.json: the read with which the pre-tag
placeholder step of the script requires the throwaway copy's record to hold the zero placeholder
once the writer has run there. The run must fail with exit 1, after the version line, with the
script's message that a gate refused the pre-tag placeholder state as its last line, and record
nothing after that read other than the exit cleanup's git worktree remove; a script without that
step, whose run then succeeds, fails this case.

1 more case, the placeholder-gate case, covers the 6 gates that the pre-tag placeholder step runs in
its throwaway copy once that read has passed: check-release-links, check-links, check-install-page,
build-site with --check, check-instructions-page and check-headers. It runs the dry run with a python3
stand-in, first on PATH, that records each of its runs as the python3 wrapper of the fail-closed cases
does and exits 7 when it is given exactly -I and the gate that the run names while it runs in a folder
named tree, as the throwaway copy is, and otherwise runs python3; a grep stand-in, first on PATH too,
records each of its runs among the git calls and runs grep. The 6 runs name, in turn, each of those
6 gates. In each run the stand-in must have refused that gate once, in a folder of that name, after
the recorded read of the zero placeholder; the run must fail with exit 1, after the version line, with
exactly the script's message that a gate refused the pre-tag placeholder state with exit 7 as its last
line, and record nothing after that refusal other than the exit cleanup's git worktree remove. The
same gate passes when step 3 runs it in the worktree, so a script whose placeholder step leaves out 1
of the 6 gates passes the run that names it, which fails this case.

1 more case, the moved-line case, covers the 16 searches of step 4 for the 301 lines of the 8 moved
and folded page addresses, 1 line for each address with its trailing slash and 1 without it. These
searches do not run through assert_contains: each is a grep given exactly -qxF, --, the line and
site/_redirects. The case runs the dry run with a grep stand-in, first on PATH, that records each of
its runs among the git calls and, when it is given exactly those 4 arguments with the line that the
run names, first removes that line from the file, which it requires grep to have found there before
and to find no longer, and then runs grep, which exits 1. The 16 runs name, in turn, each of the 16
lines. Each run must fail with exit 1 at that search, after the version line, with exactly the
script's message for a missing moved-page line, which names the line, and record nothing after it
other than the exit cleanup's git worktree remove. A script that does not search for 1 of the 16
lines passes the run that names it, which fails this case. No case makes 1 of these 16 searches exit
with a status above 1.

1 more case, the hosted-version case, runs the dry run 6 times, each in a fixture with 1 more commit
on main. The first commit adds a lone plugin zip of version 0.0.1000000000000000000, whose third
number has 19 digits, and the second puts the 4 files of a pair of version 0.00.1 in place of the
fixture's lone plugin zip. Each of these 2 runs must fail with exit 1, without the success message,
with exactly the script's message that a file is hosted under a version that is not X.Y.Z in
canonical form as its last line, which names the plugin zip in the first run and the skill zip in the
second. The third commit adds cleanlanguage-plugin-v0.8.0.zip, whose name holds no digit directly
after the prefix, and that run must fail in the same way, with exactly the script's message that the
file is hosted under a name that starts with cleanlanguage-plugin and is not that of a plugin zip of a
version or of its sidecar. The fourth commit sets the Version line of SKILL.md to 1.00.0 and keeps
the fixture's lone plugin zip of version 0.9.0, and that run must fail in the same way, with exactly
the script's message that the version at HEAD is not in that form and cannot be compared with
1.0.19. The fifth commit adds a lone plugin zip of version 1.0.20, and so does the sixth; the copy of
the script holds 1.0.21 in its first_flat_version line in the fifth run and 1.0.20 in the sixth, and
so do the stand-ins in their FIRST_FLAT_VERSION line. Each
of these 2 runs must fail in the same way: the fifth with exactly the script's message that from
version 1.0.19 a hosted version is a complete pair, and the sixth with exactly its message that from
version 1.0.20 a hosted version is a complete pair with its flat zip.
A script that compares the first numbers of a version before it reads the length of the last
evicts the zip of the first run and passes, a script that takes the 4 files of the second run as a
complete pair keeps them and passes, a script that does not read the file of the third run passes,
and a script that reads the version of the fourth run as above 1.0.19, that says in the fifth run
how many zips and sidecars that pair holds, or that gives the sixth run the words of the fifth, ends
with another message, so each fails this case. Each
run has a git stand-in first on PATH that copies the site/downloads/ of the dry run's worktree
when the exit cleanup removes that worktree, and the copy must hold the files of the commit, each
with its bytes, and no other entry. A script that evicts or adds a hosted file before it stops with
the same message fails this case.

1 more case, the dirname case, runs the dry run with a dirname stand-in, first on PATH, that records
each of its runs, prints what dirname prints for its arguments, so a cd given that output would
succeed, and then exits 2. The run must fail with exit 1 and exactly the script's message that it
could not find the folder that holds it, before the version line, and the stand-in's run on the
script's path must be the only run recorded, so the run stops before any git call.

1 more case, the cleanup case, runs the dry run 9 times with a git wrapper, first on PATH, that
records every call and refuses the exit cleanup's git worktree remove, so the registration of the
dry run's worktree is left in the repository, which the case reads with git worktree list. It runs
3 times in each of 3 states, 1 state after another. In the first state nothing else fails: the run
must print the success message and then exit 1, and record nothing after that refused call. In the
second and the third, a cut stand-in, first on PATH, also fails the first read of a checksum in step
1a, with exit 2 and with exit 143, a status above 127: the run must keep that status and record
nothing after that read other than the refused git worktree remove. In each state, the first run
makes the write of the exit cleanup's message, and must end with the script's message that the
exit cleanup could not unregister that worktree, naming it, as its last line. The second runs with
a function that bash imports from the environment in place of its printf, which, on each call given
%s and a text that starts as the exit cleanup's messages do, writes nothing and fails with exit 3,
and otherwise runs the builtin printf, and the third with a function that makes that write to a
pipe whose read end is closed, so the write raises SIGPIPE in the shell that makes it: each of
those 2 runs must end with the same status as the first run of its state, without that message,
and the function must have refused that write once.

1 more case, the message case, makes 6 checks of the script fail, each in turn, together with the
write to standard error that comes before the end of that run: fail's own message, when git refuses
the listing of the filter drivers; and the text that git or a tool wrote before the check fails,
when git refuses the tag and note listing of the before snapshot or the listing of the leak check,
when git warns, in the listing of the leak check, of a branch whose name it rejects, when the git
check-attr that must refuse a GIT_ATTR_SOURCE that names no tree gives another message at exit 128,
and when the probe of tools/skill-release-date-client.py fails with exit 2. Each of the 6 is run 2
times, with a function like those of the cleanup case that refuses that write with exit 3, and with
one that makes it to a pipe with no reader. The tag and note listing of a snapshot runs in a command
substitution, where bash, outside its POSIX mode, keeps set -e only when its option inherit_errexit
is on, so the refused write of that check runs a third time with BASH_ENV naming a file that turns
that option on, which bash reads before it runs the script. Each of the 13 runs must end with exit
1, without that
text on standard error, with the script's message for that check as its last line, or the
wrapper's message when fail's own message is the write refused, and with the version line only
when the check comes after the read of the version, and the function must have refused that write
once.

1 more case, the worktree-add case, runs the dry run with a git wrapper, first on PATH, that records
every call and refuses the dry run's git worktree add, once mktemp has made the folder of its
worktree, so no worktree is registered. The run must end at that refusal with the wrapper's status,
128, after the version line, without the success message, with the wrapper's message as its last
line and without the exit cleanup's message that it could not unregister a worktree. It must record
no git worktree remove and nothing else after that refused call, leave no worktree registered other
than those of the fixture, which the case reads with git worktree list, and leave in its TMPDIR no
entry that mktemp names. So the exit cleanup tries to unregister only a worktree that git worktree
add has added.

1 more case, the exit-status case, runs the dry run with a cut stand-in, first on PATH, that records
each of its runs and exits 2. The run must end at the first read of a checksum in step 1a, after
the version line, with exit 2, a status that no check of the script gives, without the success
message and with the stand-in's message as its last line, and record nothing after that read other
than the exit cleanup's git worktree remove. The case also requires the last paragraph of the
script's header to be, word for word, the paragraph of exit codes that the case holds, which counts
a status other than 0 and 1 as a failure too, so a header that names only 0 and 1 fails it.

1 more case, the call case, reads the calls of assert_contains and assert_lacks in the script's text
and requires them to match the 27 searches of the missing-text case and the 9 searches of the grep
case, in number and in order, each call in a loop written out once for each word of its loop: each
call of assert_contains must give the file and the text of the search at its place among the 27, and
each call of assert_lacks the file, the message and, as its last grep argument, the text of the
search at its place among the 9. It fails with a line that names each call missing from a list and
each entry of a list with no call. It does not read the script with a regular expression alone:
bash -n must first read the script with no error and no warning; a restricted bash, with a PATH that
names an empty folder, then defines the script's text as the body of 1 function, which it does not
run, and prints that body as bash reads it, with no comment, each continued line joined and each
simple command on a line of its own. In that printing, outside the body of each here-document, each
line that names either function must be its definition, which must be there once, or a call of it
alone, at the top of the script or in for loops over a list of words; the case writes out each
variable named in braces with its value in a run at the fixture's version, and fails on any other
expansion. So a name inside a string, after an operator, in a command substitution or in another
compound command fails the case as a call that it cannot read. 1 more case gives that reading short
scripts and requires it to find no call in a comment, to read a continued call and the calls of a
loop whole, and to refuse each of those other forms. 1 more case, the reader-session case, records
each process that the reading of the script starts and requires exactly 2, each a bash started in a
new session that it leads and killed with its process group once it ends. Residual of the call
case: it does not see a
call in the body of a here-document, a call on a line that it skips as such a body because a string
holds the form of a here-document operator or a call made through a name that it does not hold, such
as one built from parts, run by eval or held in a variable. It reads a line that continues a string
and starts with a call as a call, which fails the case. It does not compare the grep options before
the text of a call of assert_lacks, reads as written a word outside quotes that bash would expand in
another way, such as a file name pattern, and does not show that the values it writes out are those
of a run, which the cases that run the script show for each search of the 2 lists.

1 more case, the held-commit case, runs the dry run once, which must pass, and finds the dry-run
commit that the run left in the object store, which is the same object in a second run at the same
HEAD, since its parent, tree, identity, dates and message are. It then points a lightweight tag and
an annotated tag at that commit, a tag at a child of it, and 2 notes refs at that commit and at that
child, and runs the dry run again. Since nothing moves those refs, the 2 snapshots agree; the run
must fail on the leak check alone, with its sentence, naming exactly those 5 refs, with the
whole-repository listing unchanged. Every ref case that writes a tag or a note fails on the
snapshot comparison, before the leak check, so this case is the one that requires the leak check
to list tags and notes.

1 more case turns commit signing on in the fixture's configuration, with a gpg.program stand-in
that records each call and fails, and first checks, in a repository of its own, that git commit
then tries to sign and fails. The dry run must pass without calling that stand-in. The script
turns signing off for the git commit-tree that makes its commit, but on the git version the cases
ran on git commit-tree does not sign under that setting in any case, so this case does not show
that the script turns it off.

1 more case writes 8 hooks that git runs around a commit, a checkout, an index write or a ref
update, pre-commit, prepare-commit-msg, commit-msg, post-commit, post-checkout,
reference-transaction, post-index-change and pre-auto-gc, to a folder that the fixture's
configuration names as core.hooksPath. Each hook records its name when it runs; the commit-msg
hook also adds a trailer to the message, and the post-commit hook keeps the commit just made in a
ref and moves HEAD to the commit of the same tree and parent with the dry run's message, as a hook
that hides the commit made from the leak check would. The case first checks, in a repository of its
own, that a git commit and a git worktree add then run the first 6 of those hooks. The dry run must
then pass with no hook run and the whole-repository listing unchanged.

7 more cases each configure programs that git runs from its configuration or from attributes, each
of which records its name when it runs, and first check, in a repository of their own, that git
then runs each of them: a core.fsmonitor program, which on its third run in a linked worktree also
moves that worktree's HEAD to a new child of it; clean and smudge commands of a required filter
driver that the main worktree's info/attributes gives every path; the process command of a driver,
not required, that info/attributes gives every path; a pager that pager.<command> names for each
subcommand that the script runs and, in a second run, one that core.pager names, with
pager.<command> set to true for each of those subcommands, each with the run's standard output on a
pseudo-terminal; textconv and diff command drivers that
info/attributes gives every path, and diff.external; an editor that core.editor names and one that
sequence.editor names; and, in a partial clone made without blobs,
the upload-pack program of its promisor remote. The dry run must pass with none of them run and the
whole-repository listing unchanged, or, in the partial clone, fail closed at its read of the version
with no fetch run.

1 more case, the linked-worktree filter case, configures the clean and smudge commands of 3 filter
drivers only in a file that a conditional include adds to the configuration of a linked worktree, so
the listing of the filter drivers from the main worktree does not see them: info/attributes gives
the first to 1 path, a .gitattributes file committed in the tree that the dry run releases gives the
second to every path under site/, and the file that core.attributesFile names gives the third to
every path under site-src/. The packager's stand-in of this case, of the producer case and of the
read case also runs git archive of HEAD, as tools/release-package.sh does. The case first checks, in
a repository of its own, that a git worktree add then runs the smudge command of each driver, and
that a git archive in that worktree runs that of the second although GIT_ATTR_SOURCE names the empty
tree. The dry run must then pass with none of them run and the whole-repository listing unchanged. 1
more case gives every path, through info/attributes, a filter driver named a=b, whose commands
either the configuration that the listing reads or only that of a linked worktree defines, and
requires the run to fail with exit 1 at the script's refusal of that name, before its read of the
version, with no command of the driver run. 1 more case, the producer case, gives the path named
file, through info/attributes, a required filter driver that the configuration that the listing
reads defines, and every path under site/, through a .gitattributes file committed in the tree that
the dry run releases, a second driver that only the configuration of a linked worktree defines. It
runs the dry run with a function that bash imports from the environment in place of its printf,
which fails with exit 2, from the call that the run names on, on each call given %s and 1 more
argument, the form in which the script writes the names of the filter drivers to turn off, and
otherwise runs the builtin printf. The 2 runs name, in turn, the first such call, which writes the
names that the listing and info/attributes give, and the second, which writes those that the
attributes of the dry-run commit give. Each run must fail with exit 1 and exactly the script's
message that it could not read the names of the filter drivers to turn off, before the version line
in the first run and after it in the second, with no command of either driver run and nothing
recorded after that call other than the exit cleanup's git worktree remove.

1 more case, the read case, gives the same paths the same 2 drivers, with the same packager's
stand-in, and runs the dry run with a function that bash imports from the environment in place of
its read. On each call given -r and the name of a variable, the form in which the script reads the
lines of a list, the function runs the builtin read and then, when the line read is the one that
the run names, fails with the status that the run names, and otherwise returns what the builtin
read returns; it runs the builtin read for every other call. The lines named are, in turn, the line
of the tag v1.0.0 in the tag and note listing of the before snapshot, the same line in that of the
after snapshot, the second line read that matches it, the setting filter.listed.clean in the
listing of the filter settings that git config gives, the name listed among the names of the filter
drivers that the listing and info/attributes give, the name tree among those that the attributes of
the dry-run commit give, and the line of a branch held in the listing of the leak check, each at
exit 2 and at exit 1, the status that bash's read gives an error in reading, as at the end of its
input. Those are the 6 lists that read_lines can read in a run, so there are 12 runs. read_lines
reads the listing of the leak check only when it is not empty, so before each run that names the
branch held, a first run of the dry run, which must pass, leaves the dry-run commit in the object
store, and the case points held at that commit, so the leak check of the second run lists that
branch. Each of the 12 runs must fail with exit 1 and exactly the script's message that it could
not read a line of that list, at exit 2, or every line of it, at exit 1, after the version line for
the after snapshot, the name tree and the leak check only, with no command of either driver run,
the function's refusal recorded once and nothing recorded after it other than the exit cleanup's
git worktree remove.

1 more case, the read-input case, runs the dry run 5 times, with filter drivers whose names
read_lines must read whole and unchanged, each with clean and smudge commands that record each run.
Each of the first 3 runs has 1 driver: an empty name, which info/attributes gives the path named
file through the word filter= and which only the configuration of a linked worktree defines; a
name that starts and ends with a space, which the configuration that the listing reads defines and
which no path is given; and the name a\\b, which holds a backslash, which that configuration defines
and which info/attributes gives the path named file. The fourth run has 2: the name x, which that
configuration defines and which no path is given, and the empty name, defined and given that path as
in the first run. The fifth run has those 2 and the name y, which info/attributes gives the path
site/_redirects and which only the configuration of a linked worktree defines. The first list of
names to turn off holds the names that the listing gives, in the order of the configuration, and
then those that info/attributes names, sorted; the second holds those that the attributes of the
dry-run commit give, sorted, so an empty name comes first in it. So an empty line stands alone in
the first list of the first run, first and before a nonempty line in the second list of the first,
fourth and fifth runs, last and after nonempty lines in the first list of the fourth run, and
between 2 nonempty lines, x and y, in the first list of the fifth run. It first checks, in a
repository of its own, that a git worktree add runs the smudge command of each name that
info/attributes gives a path, and that git config lists each other name whole. Each run must pass
with no command of a driver run and the whole-repository listing unchanged. A git wrapper, first on
PATH, records the GIT_CONFIG_PARAMETERS of each git call of the run, and the filter settings there at
the last call must be, in order, those that turn off each name that the 2 lists of names to turn off
hold, in the order in which they hold it and as many times, under its whole name: the drivers of the
run and a driver named unspecified, which git check-attr prints for a path of the dry-run commit
that no attribute gives a driver; for each, its clean, smudge and process commands set to empty and
its required flag set to false. So a line that read_lines returns changed fails each run, the run of
the name that no path is given included, and an empty line that it drops, repeats or moves fails
each run that holds an empty line in the place where that happens, of the 4 places above.

1 more case, whose configuration names a hook folder, a core.fsmonitor program, an attributes file
and the commands of 2 filter drivers, reads git's trace2 log of a run and requires every run of git
that the script starts after the before snapshot, other than a run in the form of the reads of the 2
snapshots or of the leak check, the exit cleanup's git worktree remove included, to run with
core.hooksPath set to the null device and core.fsmonitor set to false, and each of them other than
the first 3, which list the filter drivers, find the info/attributes file and name the empty tree
before the attribute and filter settings exist, and the check that git refuses a GIT_ATTR_SOURCE
that names no tree, which sets its own, also to run with GIT_ATTR_NOSYSTEM set, GIT_ATTR_SOURCE set
to the empty tree, core.attributesFile set to the null device and the commands of both configured
filter drivers empty. Each of those 4 is exempt from these settings only in the argument form and
with the GIT_ATTR_SOURCE that the script gives it, and only once, so a later run in that form must
run with them. The first 3 need no attribute or filter setting, since they read no index and pass no
file content through a filter, although the configuration that they read can include a file that
lies in a worktree. Every run of git, the reads of the 2 snapshots and the leak check included, must
run with lazy fetching turned off; the reads must start no program, and the other runs no program
other than git, and no automatic maintenance or fetch, although the case's gc.auto and
maintenance.auto ask for it. A run in the form of those reads is a git symbolic-ref, rev-parse or
for-each-ref given -C and the path of the main worktree first, or a git call given --contains; the
case reads every such run as one of those reads, wherever the script makes it, so it does not show
that the script makes such a call only in the 2 snapshots and the leak check. The textconv and diff
driver case passes against the script before these settings too, since no git call of the script
runs a diff.

1 more case, the text case, makes 4 checks on the texts that state or repeat what the script and the
test do: the comment lines at the top of the script, called its header here, the script's other
comment lines, this docstring, the test's comment lines, the squash message that
.github/squash/290.txt commits, and the description and the squash message that the export of the
branch holds as PR-BODY.md and SQUASH-MSG at the top of the repository. First, 4 blocks are
repeated word for word, each run of whitespace read as 1 space: the residual, the remainder of the
filter settings and the remainder of the tools' git calls, which the header states, and the
residual of the test, which this docstring states. Each block is 1 whole paragraph, the lines from a
blank line or the start of its text to the next blank line or the end of it, and each must be there
once, start with its first words, end with its last words and be the same in the text that states
it and in the 2 squash messages and the description, so a word added, removed or changed anywhere in
its paragraph fails the case. Second, 5 sentences that are repeated inside paragraphs that differ
must each be held once, word for word, in each text that holds them: the listing rule, the scope of
another worktree's writes and the shallow-clone caveat, which the header states; the exemption of
the trace2 case, which this docstring states; and the clearing of the name of the file of the check
of GIT_ATTR_SOURCE, which the script's other comment lines state; each also in the 2 squash
messages and, other than the exemption, in the description. Third, no sentence of 8 words or more
in 1 of these texts may be a changed copy of a sentence of another: each pair of sentences from 2
of them whose words difflib.SequenceMatcher finds at least 85 percent alike must be equal, once
each run of whitespace is read as 1 space and backticks are dropped, a sentence ending at a full
stop, a semicolon or a colon followed by a space. The 2 squash messages are not compared with each
other in this way; fourth, they must be equal byte for byte. The header, the script's other comment lines, this
docstring, the test's comment lines and the committed squash message are read in every checkout,
CI included. When the committed squash message is missing, the case asks git whether the folder
above the tools folder is the top folder of a repository: it runs git rev-parse --show-toplevel
there, in the fixed environment that a later paragraph describes, with LC_ALL=C and with
GIT_CEILING_DIRECTORIES set to the path of the parent of that folder. Git reads that value as a list
of paths separated by colons, so the parent is the only ceiling directory, and git looks for a
repository in that folder alone, only when that path holds no colon. When git names that folder, as
in a checkout, the case fails. When git exits 128 with a
message that starts with "fatal: not a git repository" or "fatal: invalid gitfile format", or names
another folder, as for a copy of the tools or for a folder whose .git folder or .git file is not a
repository, the case skips that message in a subtest that says so and names every check it skips.
When git cannot answer, as when it is not on PATH, runs out of time, or exits with another status
or message, the case fails and does not skip. A copy of the tools that lacks the committed squash
message therefore fails the case on a host where git is not on PATH, where the earlier check, which
tested only whether .git exists, skipped that message for a copy without .git. PR-BODY.md and
SQUASH-MSG are not committed, so a checkout lacks them, and a folder that lacks PR-BODY.md or
SQUASH-MSG skips each missing one in the same way. A review export of a later pull request holds
that pull request's texts as PR-BODY.md and SQUASH-MSG, so the case compares each of these 2
that the folder holds only when SQUASH-MSG ends its subject with (#290). When SQUASH-MSG
ends its subject otherwise, it skips each of them in a subtest that says it is not a text of PR 290
and names every check it skips. When SQUASH-MSG is missing, the case has no subject by which to
tell whose text PR-BODY.md is, so it skips a PR-BODY.md that the folder holds in a subtest that
says it cannot be identified as a text of PR 290 and names every check it skips. The case compares
every text that it does not skip. It reads only the script's comment lines. The call case, the
reader-session case and the exit-status case also read the script's text themselves, and every
other case that reads it copies it, to run it or, as the export case, the unidentified-description
case and the top-folder case do, to run the text case on that copy.

1 more case, the export case, runs the text case alone in a temporary folder that holds only copies
of the script and the test, with a PR-BODY.md and a SQUASH-MSG that repeat none of the texts. The run
must pass, skipping both with the message that each is not a text of PR 290, when the subject of
SQUASH-MSG ends with (#291), and fail on them when it ends with (#290).

1 more case, the unidentified-description case, runs the text case alone in the same way, in a
folder that holds a PR-BODY.md and no SQUASH-MSG. The run must pass and skip PR-BODY.md with exactly
the message for a missing SQUASH-MSG, and its output must not say that PR-BODY.md is not a text of
PR 290.

1 more case, the top-folder case, runs the text case alone in the same way, in 7 folders that hold
only copies of the script and the test, so each lacks the committed squash message. The first also
holds an empty, read-only .git folder and the second an empty, read-only .git file, neither of
which is a repository. The third holds a .git file that points to a repository in another folder
whose core.worktree setting names that other folder, so git names that other folder as the top
folder. Each of these 3 runs must pass and skip the committed squash message with exactly the
message for a folder that git does not name as the top folder of a repository. The fourth is a
repository that git init made; the run must fail with the message for a folder that git names so.
The last 3 hold no .git. The fifth run has first on PATH a git stand-in that exits 128 with a
message that git gives for a repository that it refuses to read, and the seventh run a git
stand-in that names / and exits 0 with a message on standard error; each of these 2 runs must fail
with the message that git could not answer, its exit status and the stand-in's message. The sixth
run has on PATH only an empty folder, so it must fail with the message that no git is on PATH. None
of the 4 runs that must fail may skip the committed squash message. A text case that decides by
whether .git exists fails the first 3 runs and skips in the last 3, and one that skips only for the
message "fatal: not a git repository" fails the second run, so the top-folder case fails on each.

1 more case, the timeout case, asks git in the way that the text case does, in a folder with no
.git, with a bound of 1 second and with first on PATH a git stand-in that sleeps for 30 seconds.
The question must fail with the message that the stand-in ran longer than its bound and was killed.

7 more cases, the hosted-state cases, run the script with the real tools on a hosted tree that they
build once, in a temporary folder. That tree is a clone of the checkout, made with git clone
--no-local, since the page metadata gate reads the history of each page, with the tracked files of
the checkout written over it and committed when they differ, so the code under test is the
checkout's, uncommitted changes included. It is then put into the state that a hosting pull request
leaves: the real packager builds the release that SKILL.md names, at its Released date; every
regular file under site/downloads/ of either zip family, a version-named skill or plugin zip or a
.zip.sha256 sidecar of one, is deleted; 4 synthetic kept pairs are written at 4 versions below the
release's, each 1 patch level below the one before it, where a patch level that would go below 0
becomes 9 and lowers the minor number by 1, and a minor number that would go below 0 becomes 9 and
lowers the major number by 1, each complete, each sidecar giving its zip's digest; both
version-named zips of the build are copied into site/downloads/; the real writer runs with
--checksum, --plugin-checksum and, as --date, the
day of the run, read from the clock once; check-release-links, check-headers and build-site.py
--check must pass; dist/ is removed; generate-sitemap.py --write runs; and the result, when it
differs from the clone's HEAD, is committed on a branch of its own, so the tree hosts 5 complete
pairs, the cap. Each run of the script has
DRY_DATE set to that same day and a git wrapper first on PATH, which runs the real git for every
call and, when the exit cleanup asks git to remove the dry run's worktree, first records the path
given, the entries of site/downloads/ there and copies of the site/_headers, site/_redirects,
site-src/site.json and site/for-ai/index.html of that worktree.
That call is the first that the exit cleanup makes, and the cleanup runs after the run's last
step, so the record holds the worktree as the run leaves it, just before the cleanup removes it.
The hosted success case requires the run to exit 0 with the success message for the next version
and to make that call once, the entries of site/downloads/ to be those of the hosted tree with the
files of the oldest pair replaced by the files of the dry-run version's pair, 4 for each, or 6 for one
that is due at the latch that the hosted tree holds, so the flip
leaves the paired layout at the cap of 5 hosted versions, each of the 3 copies to name no file of
the oldest pair, which site/_headers and site-src/site.json of the hosted tree name before the
run, those 2 copies to name every file of the new pair, the copy of site/_redirects to hold
the /download line of the new hosted skill zip and to name the new plugin zip, and the copy of the
instructions page to name the dry-run version and not the hosted one, since the run reconciles the
portable renderings and rebuilds that page as a real bump does. A script whose
eviction leaves a sixth pair fails this case, at the writer's refusal of more pairs than the cap
allows. The hosted fault case runs the script 4 times with a grep stand-in, first on
PATH, that runs grep for every call and, just before the search of step 4 for the plugin latest
line, which comes before the check of the evicted files, makes 1 fault, once: in turn, it
copies the evicted oldest plugin zip back into site/downloads/, or it appends a line that names
that zip to
site/_headers, site/_redirects or site-src/site.json. Each run must exit 1 without the success
message, with the script's message that the zip is still in place after the flip, or that the file
still names the removed zip, as its last line. A script without that check goes on to step 5, so
it fails each of the 4 runs. The hosted copy case runs the script once with another grep stand-in,
first on PATH, that runs grep for every call and, when it is given exactly -q, the record line that
holds the zero placeholder and site-src/release.json, the read that the pre-tag placeholder step
makes in its throwaway copy once the writer has run there, first records the folder that it runs in
and the entries of site/downloads/ there. The run must exit 0 with the success message, the stand-in
must have made that record once, in a folder named tree, as the throwaway copy is, and those entries
must be those of the hosted tree: the copy holds the files of the oldest pair, which step 1a
evicts from the worktree and a version-bump pull request still ships, and no file of the dry-run
version's pair. A script whose copy lacks an evicted pair fails this case. The hosted copy-failure
case runs the script once with a cp stand-in, first on PATH, that runs cp for every call other than
the one given exactly -R, a full stop and a target named tree, the copy of the worktree that the
pre-tag placeholder step makes into its temporary folder, whose target it records and which it
fails with exit 1, with nothing copied. The run must exit 1 with the script's message that it could
not copy the worktree as its last line, the stand-in must have refused 1 copy, into a folder of the
run's TMPDIR, and the entries that mktemp names in that TMPDIR must be the same after the run as
before it. That folder holds the folder of the evicted files by then, and the run ends before the
step removes it, so a script whose exit cleanup does not remove it fails this case. The hosted
gate-removal case runs the script once with a python3 stand-in, first on PATH, that records the
folder above the one it runs in and exits 7 when it is given exactly -I and check-release-links in
a folder named tree, and otherwise runs python3, and with an rm stand-in, first on PATH too, that
exits 1 with nothing removed when it is given exactly -rf and the folder recorded, the temporary
folder of that step, and otherwise runs rm. The run must exit 1, the python3 stand-in must have
refused that gate once, and the last 2 lines of standard error must be the script's message that a
gate refused the pre-tag placeholder state with exit 7 and then the exit cleanup's message that it
could not remove that folder, which names it. A script that removes that folder before it reads
what the gates returned ends at the refused removal, without the first of those 2 messages, and
fails this case. The hosted folder-signal case runs the script once with an rm stand-in, first on
PATH, that runs rm for every call other than the first that is given exactly -rf and a folder that
holds a folder named tree, the removal of the temporary folder of that step by the step itself. At
that call it records the folder, removes it, makes a new folder under its name, as another process
that mktemp gives that name would, with 1 file in it, named later, sends TERM to the process above
it, the bash that runs the script, and exits 0. The stand-in must have acted once, on a folder of
the run's TMPDIR, the run must end by TERM, as its exit status shows, and the new folder must still
be there after the run, with that file as its only entry and the text the stand-in wrote in it. A
script that removes that folder while it still holds its name fails this case, since its exit
cleanup then removes the new folder. The hosted folder-removal case runs the script once with an rm
stand-in, first on PATH, that runs rm for every call other than the first that is given exactly -rf
and a folder that holds a folder named tree, which it records and fails with exit 1, with nothing
removed. The stand-in must have refused 1 removal, of a folder of the run's TMPDIR, the run must
exit 1, and the last line of standard error must be exactly the script's message that it could not
remove the folder of the pre-tag placeholder state, with the recorded folder as the folder that it
names. A script whose message names no folder there, as one that reads the name that the step has
cleared, fails this case. These 7 cases are the exception to the first sentence of the
residual of the test below: they run the real packaging, gates and site rewrite, with only the git
wrapper and, first on PATH, a grep stand-in in the fault case and the copy case, a cp stand-in in
the copy-failure case, a python3 and an rm stand-in in the gate-removal case, and an rm stand-in in
the folder-signal case and in the folder-removal case.

2 more cases, the source cases, run no script: each builds the hosted tree once more, in the same
way, from a source other than the checkout, a clone of the hosted tree on a branch of its own. The
pre-tag source case commits there the version bump of the dry-run version: the Version line of
SKILL.md and of the short skill and the version of both plugin manifests set to it, the Released
line of both skills set to the day of
the run, the real writer run with the zero placeholder, and generate-sitemap.py --write, after
which check-release-links must pass, with the hosted release's plugin zip still tracked there and
the dry-run version's not yet. The hosted tree built from it, with no synthetic kept pair asked
for, must host the dry-run version, with the files
of that version's pair as the only hosted family entries that git tracks and SHA256SUMS naming it. A builder
that keeps an earlier zip without its pair fails this case, at the writer's refusal of an
incomplete pair. The
same-stamp source case makes the hosting commit of the hosted tree again with git commit-tree,
with the same tree and parent, its 2 dates those of the parent's commit time, which the packager
stamped into the hosted zips, so the rebuild of the hosted tree from it, with the same 4 synthetic
kept pairs asked for, gives the same files and
leaves every one as it is. The hosted tree built from it must host the same version and keep the
source's commit as its HEAD. A hosted tree that commits whether or not the tree differs fails this
case, at git commit's refusal of a commit that changes nothing.

1 more case, the kept-version case, requires versions_below, which gives the hosted tree the
versions of its kept pairs, to give 1.0.18 to 1.0.15 for 1.0.19, 1.0.9 to 1.0.6 for 1.1.0 and 1.9.9
to 1.9.6 for 2.0.0, to give no version when 0 are asked for, and to fail the test for 0.0.3, which
has 3 versions below it. 1 more case reads the syntax tree of this file and requires hosted_tree to
bind kept, the version by which it names the 2 zips of each older pair, in 1 place, as the target of
a loop over versions_below(version, older); it builds no tree. A hosted_tree that counts the patch
levels below the release itself fails this case. The hosted-state cases build the hosted tree at
the version of the checkout and, in the pre-tag window case, at the next one.

6 more cases, the flat cases, run the script with the stand-ins and a planted latch of the flat zip.
Each plants its own value in the first_flat_version line of the copy of the script, which is then
the script in every other byte, and in the FIRST_FLAT_VERSION line of the stand-ins, whatever value
the checkout holds. With a planted value, the packager's stand-in writes the flat zip and its
.sha256 for a version that is due at it and leaves neither in dist/ for any other version, and the
writer's stand-in refuses --flat-checksum without --plugin-checksum or for a version that is not
due, and for a due version needs it, holds the flat zip in site/downloads/ to it and writes the flat
sidecar. Each run has first on PATH the python3 wrapper of the fail-closed cases, the git wrapper of
the hosted-version case and the grep stand-in of the hosted copy case, so the case reads the
arguments of each run of the writer's stand-in, site/downloads/ of the dry run's worktree at the
exit cleanup and the entries of site/downloads/ in the throwaway copy of step 1d. The unarmed case
plants the empty string and, in turn, 1.0.2, above the dry-run version: the run must pass, end its
output with the line that the flat path did not run and then the success message, give no run of
the writer's stand-in the option, and leave no flat name in the worktree or in the copy. The armed
case plants 1.0.1, the dry-run version, and, in turn, 1.0.0: the run must pass, end its output with
the line that the flat path ran, which names the planted value, and then the success message; the
3 runs of the writer's stand-in must be the one with the zero placeholder, without the option, and
then the flip and its check, each with --flat-checksum and the digest of the stand-in's flat zip;
the worktree must hold the 6 files of 1.0.1, the flat zip and its sidecar as the stand-ins write
them, and a SHA256SUMS of the 2 lines of the skill and plugin zips; and the copy must hold no file
of 1.0.1. The build case plants 1 value in the script and another in the stand-ins, 4 times: the
script due and the build without the flat zip, with 1.0.1 and the empty string and with 1.0.0 and
1.0.2, and the script not due and the build with it, with the empty string and 1.0.1 and with 1.0.2
and 1.0.1. Each run must fail with exit 1 at the check of the build of step 1, with exactly the
script's message that the build did not write the flat zip, or wrote it for a version for which
none is due, as its last line, without either line on the flat path, before any run of the writer's
stand-in. The fault case runs the script 5 times with a python3 stand-in, first on PATH, in place of
those 3 wrappers, that runs python3 for every call and, after the run that the case names, makes 1
fault, once. With 1.0.1 planted, it writes another digest into the flat .sha256 of dist/ after the
second build, writes a flat zip into dist/ after the refused build, and, after the flip, removes the
flat zip from site/downloads/ or appends a line to its sidecar there; with the empty string planted,
it writes a flat zip of 1.0.1 into site/downloads/ after the flip. Each run must fail with exit 1,
with exactly the script's message for that check as its last line: that the flat zip build is not
reproducible, that the refused build left the flat zip in place, that the flat zip is not a regular
file after the flip, that its sidecar is not byte-equal to the dist manifest, or that the flat zip is
in place after the flip of a version for which none is due. The cap case plants 0.9.5 and commits, in place of the fixture's lone plugin zip, 5
hosted pairs of 6 files, 0.9.5 to 0.9.9: the run must pass, the worktree must hold the hosted
entries with the 6 files of 0.9.5 replaced by the 6 of 1.0.1, and SHA256SUMS, and the copy must
hold the hosted entries, the 6 files of 0.9.5 included. A script that evicts only 4 files of a due
pair fails this case. The incomplete case commits the same pairs without the flat zip of 0.9.7 and,
in turn, without the sidecar of that zip: each run must fail with exit 1, with exactly the script's
message that the pair of 0.9.7 is incomplete without its flat zip as its last line, before any run
of the writer's stand-in, and leave the hosted files as the commit holds them.

2 more cases, the flat hosted cases, run the script with the real tools, each on a hosted tree of
its own, built as that of the hosted-state cases with 4 older pairs kept and with the case's value
planted in the 6 programs of the tree that hold the latch: the writer, check-release-links,
check-headers, check-release-checksum-live, the script and the packager. hosted_tree follows the
latch that its tree holds: it deletes each flat zip and flat sidecar under site/downloads/ with the
files of the 2 zip families, writes a flat zip and its sidecar for each kept pair that is due, and,
when the release is due, commits the flat zip of the build and gives the writer --flat-checksum.
Each run has the git wrapper of the hosted-state cases and the grep stand-in of the hosted copy
case. The first case plants the dry-run version, so the tree hosts 5 pairs of 4 files: the run must
exit 0 and end its output with the line that the flat path ran and then the success message, the
entries of site/downloads/ must be those of the tree with the 4 files of the oldest pair replaced
by the 6 files of the dry-run version, the copies of site/_headers, site/_redirects and
site-src/site.json must name no file of the oldest pair, the first and the third must name each of
the 6, and the copy of step 1d must hold the entries of the tree. The second case plants the oldest
hosted version, so the tree hosts 5 pairs of 6 files: the run must meet the same demands with the 6
files of the oldest pair replaced, and the copy of step 1d must hold the entries of the tree, the 6
files of the oldest pair included, and no file of the dry-run version, its flat zip and flat
sidecar included. A script that leaves the flat zip of the dry-run version in that copy fails this
case, at the writer's refusal of that zip in the copy. These 2 cases run the real packaging, gates
and site rewrite, as the hosted-state cases do.

Every git and bash process runs with a fixed environment: HOME and TMPDIR in the temporary folder,
the global and system git configuration pointed at the null device, the commit identity and the
hook folder given as GIT_CONFIG_COUNT entries (the environment form of git -c), fixed author and
committer dates, and DRY_DATE fixed, other than in the hosted-state, source and flat hosted cases, which leave
the 2 dates to the clock, but for the commit that the same-stamp source case makes, and set DRY_DATE
to the day of the run; a ref case's run also has REF_CASE_HOOKS, the
folder of its writes. Every git and bash process that the test starts itself is bounded by a
timeout, runs in a session of its own, and is killed with its process group when it ends or times
out. A process that
1 of those starts, such as a git call of the script or the bash of a case's writes, has no
session or timeout of its own: it runs in that process group, unless it leaves it, and is killed
with it. The test reads the standard output and standard error of each process that it starts as
bytes, and translates no newline itself. Outside run_on_terminal, it decodes each stream that a
check reads as UTF-8, strictly, so each such check sees every byte, a carriage return before a
newline included. No check reads the standard output of a run of the test itself: the export case
and the unidentified-description case never decode it, and the top-folder case, which runs the test
as it runs a git process, decodes it strictly as UTF-8 as well. run_on_terminal is the exception:
the process that it starts writes its standard output to a pseudo-terminal, whose own newline
handling can turn a newline into a carriage return and a newline before the test reads it, the
test decodes both of its streams as UTF-8 with replacement, so the bytes of a UTF-8 character that
is cut short read as 1 U+FFFD, as does each other byte that is not UTF-8, and the check of what it
wrote there removes each carriage return before a newline first.

Residual of the test: stand-ins replace the packaging, the gates and the site rewrite, which the
next step of release-dry-run.yml runs with the real tools, and the script runs with an environment
that the test fixes, with a git stand-in first on PATH in the ref cases and a git wrapper there in
some other cases, not with those of that workflow. A change to the script is caught only when it
changes what a case observes, so a change that acts only outside the cases, such as one that tests
for the stand-ins or for the workflow's environment, or that moves a ref no case writes or stops
step 6 reading one, is not caught. The text case does not catch a paragraph added next to a block,
words added next to a repeated sentence, a copy changed so far that its words are less than 85
percent alike to those of the sentence it copies, a fact restated in other words, a change in a
text that it does not read, or a change to a text that the checkout lacks, as CI lacks PR-BODY.md
and SQUASH-MSG. The cases run on 1 git version with its default ref backend.

Usage: python3 -I tools/test-release-dry-run-refs.py
Exit status: 0 when every case passes, 1 otherwise.
"""

from __future__ import annotations

import ast
import datetime
import difflib
import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
DRY_RUN = REPO_ROOT / "tools" / "release-dry-run.sh"
# The bound in seconds on each git or bash process a case starts.
TIMEOUT = 120
REAP_TIMEOUT = 5
# The sentence with which the snapshot comparison fails, and the one with which the leak check
# fails; the docstring paragraph on what a case expected to fail must print states what each says.
SNAPSHOT_MESSAGE = "a git ref that the dry run must never move changed during the run"
LEAK_MESSAGE = "no git ref may contain the dry-run commit at the end of the run"
# The text of the 2 snapshots that a snapshot mismatch must print, as the docstring states.
BEFORE = "before:\n{before}\nand after:\n{after}\n"
# The date every run stamps, and the success message of a run at the fixture's version.
DRY_DATE = "2026-01-02"
# The identity and the time, in seconds since the epoch, of the commit that every run makes.
DRY_IDENTITY = "release-dry-run <release-dry-run@invalid>"
DRY_EPOCH = int(datetime.datetime.fromisoformat(f"{DRY_DATE}T12:00:00+00:00").timestamp())
SUCCESS = "release-dry-run: every step, gate, and assertion passed for v1.0.1 (nothing was published).\n"
# The name of the empty tree in a repository of SHA-1 object names, as the fixture's are.
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
# The checksum of the archive that the packager's stand-in builds for version 1.0.1.
DRY_CHECKSUM = hashlib.sha256(b"archive of 1.0.1\n").hexdigest()
# (the text, the file searched) of each search of the missing-text case, in order; the docstring
# paragraph of that case states which searches these are.
PRESENT_SEARCHES = (
    ("releases/download/v1.0.1/cleanlanguage-1.0.1.zip", "site/_redirects"),
    ("cleanlanguage-1.0.1.zip", "site/install/index.html"),
    ("cleanlanguage-1.0.1.zip.sha256", "site/verify/index.html"),
    (DRY_CHECKSUM, "site/verify/index.html"),
    ("published checksum for version 1.0.1 is", "site/verify/index.html"),
    ('"version": "1.0.1"', "site-src/release.json"),
    (f'"checksum": "{DRY_CHECKSUM}"', "site-src/release.json"),
    ("releases/download/v1.0.1/cleanlanguage-1.0.1.zip", "site/install/index.html"),
    ("Download the skill (zip", "site/install/index.html"),
    ("shasum -a 256 -c cleanlanguage-1.0.1.zip.sha256", "site/install/index.html"),
    ("if ((Get-FileHash cleanlanguage-1.0.1.zip -Algorithm SHA256).Hash -eq ((Select-String -Path "
     "cleanlanguage-1.0.1.zip.sha256 -Pattern ' cleanlanguage-1.0.1.zip[$]').Line -split ' ')\\[0\\]) "
     "{ 'cleanlanguage-1.0.1.zip: OK' } else { 'cleanlanguage-1.0.1.zip: FAILED' }", "site/install/index.html"),
    (f'<code class="sum" id="published-checksum">{DRY_CHECKSUM}</code>', "site/verify/index.html"),
    ("sha256sum cleanlanguage-1.0.1.zip", "site/verify/index.html"),
    (f'article:modified_time" content="{DRY_DATE}"', "site/install/index.html"),
    (f'"dateModified": "{DRY_DATE}"', "site/install/index.html"),
    (f'article:modified_time" content="{DRY_DATE}"', "site/verify/index.html"),
    (f'"dateModified": "{DRY_DATE}"', "site/verify/index.html"),
    (f'article:modified_time" content="{DRY_DATE}"', "site/for-ai/index.html"),
    (f'"dateModified": "{DRY_DATE}"', "site/for-ai/index.html"),
    (f'"id": "install", .*"modified": "{DRY_DATE}"', "site-src/site.json"),
    (f'"id": "verify", .*"modified": "{DRY_DATE}"', "site-src/site.json"),
    (f'"id": "instructions", .*"modified": "{DRY_DATE}"', "site-src/site.json"),
    ("^/privacy https://posluns.ca/privacy/ 301$", "site/_redirects"),
    ("^/privacy/ https://posluns.ca/privacy/ 301$", "site/_redirects"),
    ("^/favicon.svg /assets/baseline/logos/cleanlanguage-favicon.svg 301$", "site/_redirects"),
    ("^/apple-touch-icon.png /assets/baseline/logos/cleanlanguage-touch.png 301$", "site/_redirects"),
    ("Version: 1.0.1\\b", "site/for-ai/index.html"),
)
# (the pattern, the text planted, the file searched, the message of that search) of each search of the
# grep case, in order; the docstring paragraph of that case states which searches these are. The grep
# case, the match case and the call case read them.
ABSENT_SEARCHES = (
    ("cleanlanguage-1.0.0.zip", "cleanlanguage-1.0.0.zip", "site/install/index.html",
     "site/install/index.html still names cleanlanguage-1.0.0.zip after the rewrite"),
    ("cleanlanguage-1.0.0.zip", "cleanlanguage-1.0.0.zip", "site/verify/index.html",
     "site/verify/index.html still names cleanlanguage-1.0.0.zip after the rewrite"),
    ("version 1.0.0\\b", "version 1.0.0", "site/install/index.html",
     "site/install/index.html still names version 1.0.0 after the flip"),
    ("version 1.0.0\\b", "version 1.0.0", "site/verify/index.html",
     "site/verify/index.html still names version 1.0.0 after the flip"),
    ("2020-01-01", "2020-01-01", "site/install/index.html",
     "the sentinel date survived in site/install/index.html; stamping did not run"),
    ("2020-01-01", "2020-01-01", "site/verify/index.html",
     "the sentinel date survived in site/verify/index.html; stamping did not run"),
    ("2020-01-01", "2020-01-01", "site/for-ai/index.html",
     "the sentinel date survived in site/for-ai/index.html; stamping did not run"),
    ("2020-01-01", "2020-01-01", "site-src/site.json",
     "the sentinel date survived in site-src/site.json; stamping did not run"),
    ("Version: 1.0.0\\b", "Version: 1.0.0", "site/for-ai/index.html",
     "site/for-ai/index.html still embeds version 1.0.0 after the bump"),
)
# The 16 lines of site/_redirects that the moved-line case names, in the order in which step 4 searches for
# them; the docstring paragraph of that case states which lines these are.
MOVED_LINES = tuple(f"{source}{slash} {target} 301"
                    for source, target in (("/standard", "/details/"), ("/demo", "/use/"),
                                           ("/instructions", "/for-ai/"), ("/install/claude", "/install/"),
                                           ("/install/chatgpt", "/install/"), ("/install/gemini", "/install/"),
                                           ("/install/copilot", "/install/"), ("/install/other-ai", "/install/"))
                    for slash in ("", "/"))
# The arguments, after -I, of each run of python3 that the placeholder-gate case names, in the order in which
# the pre-tag placeholder step makes them; the docstring paragraph of that case states which gates these are.
PRETAG_GATES = ("tools/check-release-links.py", "tools/check-links.py", "tools/check-install-page.py",
                "tools/build-site.py --check", "tools/check-instructions-page.py", "tools/check-headers.py")
# The values, by variable name, with which the call case writes out the calls it reads, as its docstring
# paragraph states.
SCRIPT_VALUES = {"dry_tag": "v1.0.1", "dry_version": "1.0.1", "dry_zip": "cleanlanguage-1.0.1.zip",
                 "version": "1.0.0", "checksum": DRY_CHECKSUM, "dry_date": DRY_DATE, "seed_date": "2020-01-01"}

# The stand-in that the docstring paragraph on how a ref case runs the real script describes, which
# Fixture writes for every case that builds a repository.
STUB = r'''"""A stand-in for a tool of the release path, chosen by its file name."""
import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

NAME = Path(sys.argv[0]).stem
SKILL = Path("cleanlanguage/skills/cleanlanguage/SKILL.md")
# The value that a flat case plants here, as it plants the first_flat_version line of the script.
FIRST_FLAT_VERSION = ""


def flat_due(version):
    form = r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
    read = [re.fullmatch(form, text) for text in (version, FIRST_FLAT_VERSION)]
    return all(read) and [int(part) for part in read[0].groups()] >= [int(part) for part in read[1].groups()]


def field(text, key):
    for line in text.split("\n"):
        if line.startswith(key):
            return line[len(key):].strip()
    return None


def options(args):
    found, index = {}, 0
    while index < len(args):
        if args[index] in ("--check", "--write"):
            found[args[index]] = True
            index += 1
        else:
            found[args[index]] = args[index + 1]
            index += 2
    return found


def pages(found):
    version, tag, checksum, date = found["--version"], found["--tag"], found["--checksum"], found["--date"]
    stamps = f'<meta property="article:modified_time" content="{date}">\n"dateModified": "{date}"\n'
    url = f"https://example.invalid/releases/download/{tag}/cleanlanguage-{version}.zip"
    # With --plugin-checksum, as the real writer's paired flip: both committed zips held to their checksums, the
    # 2 sidecars and SHA256SUMS in the form of the stand-in packager's, the 3 skill-side lines (the short links to
    # the hosted skill zip and the skill latest line, with /download/checksum kept on the release .sha256 URL) and
    # the plugin latest line.
    plugin, hosted = found.get("--plugin-checksum"), {}
    latest = ""
    download = url
    # --flat-checksum, as the real writer takes it: refused without --plugin-checksum and for a version that is not
    # due, and needed for one that is due, whose committed flat zip is held to it and whose flat sidecar is written.
    flat = found.get("--flat-checksum")
    if flat is not None and (plugin is None or not flat_due(version)):
        sys.exit(f"set-release-links: --flat-checksum is refused for version {version}")
    if plugin is not None and flat_due(version):
        flat_name = f"cleanlanguage-flat-{version}.zip"
        if flat is None:
            sys.exit(f"set-release-links: version {version} needs --flat-checksum")
        if hashlib.sha256(Path("site/downloads", flat_name).read_bytes()).hexdigest() != flat:
            sys.exit(f"set-release-links: site/downloads/{flat_name} does not hash to --flat-checksum")
        hosted[f"site/downloads/{flat_name}.sha256"] = f"{flat}  {flat_name}\n"
    if plugin is not None:
        name = f"cleanlanguage-plugin-{version}.zip"
        skill_name = f"cleanlanguage-{version}.zip"
        if hashlib.sha256(Path("site/downloads", name).read_bytes()).hexdigest() != plugin:
            sys.exit(f"set-release-links: site/downloads/{name} does not hash to --plugin-checksum")
        if hashlib.sha256(Path("site/downloads", skill_name).read_bytes()).hexdigest() != checksum:
            sys.exit(f"set-release-links: site/downloads/{skill_name} does not hash to --checksum")
        download = f"/downloads/{skill_name}"
        latest = (f"/downloads/cleanlanguage-skill-latest.zip /downloads/{skill_name} 302\n"
                  f"/downloads/cleanlanguage-plugin-latest.zip /downloads/{name} 302\n")
        hosted["site/downloads/SHA256SUMS"] = f"{checksum}  {skill_name}\n{plugin}  {name}\n"
        hosted[f"site/downloads/{skill_name}.sha256"] = f"{checksum}  {skill_name}\n"
        hosted[f"site/downloads/{name}.sha256"] = f"{plugin}  {name}\n"
    return hosted | {
        "site/_redirects": f"/claude/download {download} 302\n/download {download} 302\n"
                           f"/download/checksum {url}.sha256 302\n" + latest
                           + "/privacy https://posluns.ca/privacy/ 301\n"
                           "/privacy/ https://posluns.ca/privacy/ 301\n"
                           "/favicon.svg /assets/baseline/logos/cleanlanguage-favicon.svg 301\n"
                           "/apple-touch-icon.png /assets/baseline/logos/cleanlanguage-touch.png 301\n"
                           "/standard /details/ 301\n"
                           "/standard/ /details/ 301\n"
                           "/demo /use/ 301\n"
                           "/demo/ /use/ 301\n"
                           "/instructions /for-ai/ 301\n"
                           "/instructions/ /for-ai/ 301\n"
                           "/install/claude /install/ 301\n"
                           "/install/claude/ /install/ 301\n"
                           "/install/chatgpt /install/ 301\n"
                           "/install/chatgpt/ /install/ 301\n"
                           "/install/gemini /install/ 301\n"
                           "/install/gemini/ /install/ 301\n"
                           "/install/copilot /install/ 301\n"
                           "/install/copilot/ /install/ 301\n"
                           "/install/other-ai /install/ 301\n"
                           "/install/other-ai/ /install/ 301\n",
        "site/install/index.html": stamps + f'<a href="{url}">Download the skill (zip)</a>\n'
                                   f"shasum -a 256 -c cleanlanguage-{version}.zip.sha256\n"
                                   f"if ((Get-FileHash cleanlanguage-{version}.zip -Algorithm SHA256).Hash -eq "
                                   f"((Select-String -Path cleanlanguage-{version}.zip.sha256 -Pattern "
                                   f"' cleanlanguage-{version}.zip$').Line -split ' ')[0]) "
                                   f"{{ 'cleanlanguage-{version}.zip: OK' }} else "
                                   f"{{ 'cleanlanguage-{version}.zip: FAILED' }}\n",
        "site/verify/index.html": stamps + f"cleanlanguage-{version}.zip.sha256\n"
                                  f"published checksum for version {version} is "
                                  f'<code class="sum" id="published-checksum">{checksum}</code>\n'
                                  f"sha256sum cleanlanguage-{version}.zip\n",
        "site/for-ai/index.html": stamps + f"Version: {version}\n",
        "site-src/release.json": f'{{"version": "{version}", "checksum": "{checksum}"}}\n',
        "site-src/site.json": f'{{"id": "install", "modified": "{date}"}}\n'
                              f'{{"id": "verify", "modified": "{date}"}}\n'
                              f'{{"id": "instructions", "modified": "{date}"}}\n',
        "site/sitemap.xml": "".join(f"<loc>https://cleanlanguage.ai/{page}/</loc>\n<lastmod>{date}</lastmod>\n"
                                    for page in ("install", "verify", "for-ai")),
    }


if NAME == "skill-version":
    print(field(sys.stdin.read(), "Version:"))
elif NAME == "skill-release-date-client":
    if sys.argv[1] == "baseline":
        print("1.0.0")
    else:
        print(field(Path(sys.argv[2]).read_text(encoding="utf-8"), "Released:"))
elif NAME == "release-package":
    found = options(sys.argv[1:])
    text = SKILL.read_text(encoding="utf-8")
    version, released = field(text, "Version:"), field(text, "Released:")
    dist = Path("dist")
    # The 7 outputs of the real packager: the 2 skill zips, the version-named plugin zip, a .sha256
    # beside each, and SHA256SUMS, the .sha256 files of the version-named skill zip and of the plugin zip
    # joined in LC_ALL=C name order. For a
    # version that is due it writes the flat zip and its .sha256 too, 9 outputs, and for any other version
    # it leaves neither of those 2 in dist/.
    skill = (f"cleanlanguage-{version}.zip", "cleanlanguage.zip")
    plugin = f"cleanlanguage-plugin-{version}.zip"
    flat = f"cleanlanguage-flat-{version}.zip"
    names = skill + (plugin,)
    if released != found["--release-date"] or not flat_due(version):
        for path in (dist / flat, dist / (flat + ".sha256")):
            path.unlink(missing_ok=True)
    if released != found["--release-date"]:
        for name in names:
            for path in (dist / name, dist / (name + ".sha256")):
                path.unlink(missing_ok=True)
        (dist / "SHA256SUMS").unlink(missing_ok=True)
        sys.exit(f"release-package: the Released line ({released}) does not match the release date "
                 f"({found['--release-date']})")
    dist.mkdir(exist_ok=True)
    for name in names + ((flat,) if flat_due(version) else ()):
        data = f"{'plugin ' if name == plugin else 'flat ' if name == flat else ''}archive of {version}\n".encode("utf-8")
        digest = hashlib.sha256(data).hexdigest()
        (dist / name).write_bytes(data)
        (dist / (name + ".sha256")).write_text(f"{digest}  {name}\n", encoding="utf-8")
    versioned = sorted((f"cleanlanguage-{version}.zip.sha256", plugin + ".sha256"),
                       key=lambda name: name.encode("utf-8"))
    (dist / "SHA256SUMS").write_bytes(b"".join((dist / name).read_bytes() for name in versioned))
elif NAME == "build-portable-text":
    text = SKILL.read_text(encoding="utf-8")
    version, released = field(text, "Version:"), field(text, "Released:")
    for name in ("cleanlanguage-instructions.md", "cleanlanguage-instructions-29k.md"):
        Path("site/downloads", name).write_text(f"Version: {version}\nReleased: {released}\n",
                                                encoding="utf-8")
elif NAME == "set-release-links":
    found = options(sys.argv[1:])
    for path, text in pages(found).items():
        if "--check" in found:
            if Path(path).read_bytes() != text.encode("utf-8"):
                sys.exit(f"set-release-links: {path} is out of date")
        else:
            Path(path).write_text(text, encoding="utf-8")
    # The late point of a ref case, which the docstring describes.
    hooks = os.environ.get("REF_CASE_HOOKS")
    if "--check" in found and hooks and not (Path(hooks) / "late.done").exists():
        (Path(hooks) / "late.done").write_bytes(b"")
        if subprocess.run(["bash", "--noprofile", "--norc", "-e", str(Path(hooks) / "late.sh")],
                          stdout=sys.stderr).returncode != 0:
            sys.exit(97)
        (Path(hooks) / "late.ok").write_bytes(b"")
'''
STUB_TOOLS = ("skill-version", "skill-release-date-client", "release-package", "set-release-links",
              "generate-sitemap", "check-release-links", "check-page-metadata", "check-links",
              "check-install-page", "build-site", "check-baseline-pin", "check-instructions-page", "check-headers",
              "build-portable-text")
STAMPS = '<meta property="article:modified_time" content="2026-01-01">\n"dateModified": "2026-01-01"\n'
# The files of the fixture's first commit, other than the script and the stand-ins.
FILES = {
    "file": "base\n",
    "cleanlanguage/skills/cleanlanguage/SKILL.md": "# Skill\n\nVersion: 1.0.0  \n\nBody.\n",
    # The short skill, which the script stamps with SKILL.md: its Released line has no hard break.
    "cleanlanguage/skills/cleanlanguage-8k/SKILL.md": "# Short\n\nVersion: 1.0.0\nReleased: 2026-01-01\n\nBody.\n",
    "cleanlanguage/.claude-plugin/plugin.json": '{\n  "version": "1.0.0"\n}\n',
    "site-src/site.json": '{"id": "install", "modified": "2026-01-01"}\n{"id": "verify", "modified": "2026-01-01"}\n'
                          '{"id": "instructions", "modified": "2026-01-01"}\n',
    "site-src/release.json": '{"version": "1.0.0"}\n',
    "site/install/index.html": STAMPS,
    "site/verify/index.html": STAMPS,
    "site/sitemap.xml": "".join(f"<loc>https://cleanlanguage.ai/{page}/</loc>\n<lastmod>2026-01-01</lastmod>\n"
                                for page in ("install", "verify", "for-ai")),
    "site/_redirects": "/privacy https://posluns.ca/privacy/ 301\n",
    # step 4 searches site/_headers for every evicted name, so the fixture holds one.
    "site/_headers": "/assets/*\n  X-Robots-Tag: noindex\n",
    # site/downloads/ holds committed files in the real tree, so the dry run copies the new zips into it. The lone
    # plugin zip stands for the layout from before pairs were hosted, whose version has no complete pair: every run
    # of the script walks its eviction over it (the hosted-state cases prove the eviction itself, with the real
    # writer). Step 4 searches only for the names that the run evicted, so a run that does not evict this zip
    # passes that step.
    "site/downloads/cleanlanguage-instructions.md": "instructions\n",
    # The 4 portable renderings and the instructions page that step 1c and the
    # writer reconcile: the generated pair is rewritten by the stand-in's
    # build-portable-text, the condensed pair is stamped by the script itself,
    # and the page is rewritten by the stand-in's set-release-links.
    "site/downloads/cleanlanguage-instructions-29k.md": "instructions\n",
    "site/downloads/cleanlanguage-instructions-11k.md": "Version: 1.0.0\nReleased: 2026-01-01\n",
    "site/downloads/cleanlanguage-instructions-8k.md": "Version: 1.0.0\nReleased: 2026-01-01\n",
    "site/for-ai/index.html": STAMPS + "Version: 1.0.0\n",
    "site/downloads/cleanlanguage-plugin-0.9.0.zip": "a plugin zip without its pair\n",
}
# The git stand-in of the ref cases, whose first 4 points the docstring describes. It runs the first
# writes as concurrent.sh, the added writes as added.sh, with ${wt} naming the new worktree, the parent
# writes as parent.sh, with ${wt} naming the folder it runs in, and the second writes as own.sh; of the
# commits that the docstring says it records, it names the 2 around the added writes checked and base,
# and the one that git commit-tree prints dry.
HOOK = """#!/bin/sh
real={real}
hooks={hooks}
point=
previous=
subcommand=
message=
added=
for arg in "$@"; do
  if [ "${{previous}}" = worktree ] && [ "${{arg}}" = add ]; then point=worktree; fi
  if [ "${{previous}}" = --detach ]; then added="${{arg}}"; fi
  if [ "${{arg}}" = commit-tree ]; then subcommand=commit-tree; fi
  case "${{arg}}" in "Dry run: version "*) message=dry ;; esac
  previous="${{arg}}"
done
if [ "${{point}}" = worktree ] && [ ! -e "${{hooks}}/worktree.done" ]; then
  : > "${{hooks}}/worktree.done"
  PATH={path} bash --noprofile --norc -e "${{hooks}}/concurrent.sh" >&2 || exit 97
  : > "${{hooks}}/concurrent.ok"
  "${{real}}" "$@" || exit
  "${{real}}" -C "${{added}}" rev-parse --verify HEAD > "${{hooks}}/checked" || exit
  wt="${{added}}" PATH={path} bash --noprofile --norc -e "${{hooks}}/added.sh" >&2 || exit 97
  "${{real}}" -C "${{added}}" rev-parse --verify HEAD > "${{hooks}}/base" || exit
  : > "${{hooks}}/added.ok"
  exit 0
fi
if [ "${{subcommand}}" = commit-tree ] && [ "${{message}}" = dry ] && [ ! -e "${{hooks}}/commit.done" ]; then
  : > "${{hooks}}/commit.done"
  wt="$(pwd)" PATH={path} bash --noprofile --norc -e "${{hooks}}/parent.sh" >&2 || exit 97
  : > "${{hooks}}/parent.ok"
  "${{real}}" "$@" > "${{hooks}}/dry" || exit
  cat "${{hooks}}/dry"
  exit 0
fi
if [ ! -e "${{hooks}}/commit.done" ] || [ -e "${{hooks}}/own.done" ]; then
  exec "${{real}}" "$@"
fi
"${{real}}" "$@" || exit
if [ "$("${{real}}" rev-parse --verify -q HEAD)" != "$(cat "${{hooks}}/dry")" ]; then
  exit 0
fi
: > "${{hooks}}/own.done"
dry="$(cat "${{hooks}}/dry")" PATH={path} bash --noprofile --norc -e "${{hooks}}/own.sh" >&2 || exit 97
: > "${{hooks}}/own.ok"
"""


def run_bounded(args: list, env: dict, cwd: Path, timeout: float = TIMEOUT, pass_fds: tuple = ()):
    """Run args, as the docstring paragraph on the processes that the test starts says, with standard
    input from /dev/null, the descriptors pass_fds left open and timeout the bound in seconds, and
    return (exit code, stdout, stderr), each stream read as that paragraph says. A run that outlives
    timeout fails the test, and however the wait ends, the process is reaped."""
    proc = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            env=env, cwd=cwd, start_new_session=True, pass_fds=pass_fds)
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        kill_group(proc.pid)
        proc.communicate(timeout=REAP_TIMEOUT)
        raise AssertionError(f"{args[0]} ran longer than {timeout} seconds and was killed")
    finally:
        kill_group(proc.pid)
        try:
            proc.wait(timeout=REAP_TIMEOUT)
        finally:
            for stream in (proc.stdout, proc.stderr):
                if stream is not None:
                    stream.close()
    return proc.returncode, stdout.decode("utf-8"), stderr.decode("utf-8")


def kill_group(pgid: int) -> None:
    try:
        os.killpg(pgid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def environment(home: Path) -> dict:
    """The fixed environment that the docstring paragraph on the processes that the test starts
    describes, with home as HOME and TMPDIR."""
    config = (("user.name", "release-dry-run test"), ("user.email", "release-dry-run-test@invalid"),
              ("commit.gpgSign", "false"), ("tag.gpgSign", "false"), ("core.hooksPath", os.devnull))
    env = {"PATH": os.environ.get("PATH", os.defpath), "HOME": str(home), "TMPDIR": str(home), "LC_ALL": "C",
           "TZ": "UTC", "DRY_DATE": DRY_DATE, "GIT_CEILING_DIRECTORIES": str(home),
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_AUTHOR_DATE": "2026-01-01T12:00:00 +0000", "GIT_COMMITTER_DATE": "2026-01-01T12:00:00 +0000",
           "GIT_CONFIG_COUNT": str(len(config))}
    for index, (key, value) in enumerate(config):
        env[f"GIT_CONFIG_KEY_{index}"] = key
        env[f"GIT_CONFIG_VALUE_{index}"] = value
    return env


def real_git(env: dict) -> str:
    found = shutil.which("git", path=env["PATH"])
    if found is None:
        raise AssertionError("no git on PATH")
    return found


def planted(text: str, line: str, value: str, name: str) -> str:
    """text with value planted between the double quotes of its 1 line that starts with line, the start of the
    assignment of the latch of the flat zip in name; the test fails unless text holds that line once."""
    found = re.findall(rf'^{re.escape(line)}"[0-9.]*"$', text, re.M)
    if len(found) != 1:
        raise AssertionError(f"{name} holds {len(found)} lines of the form {line}\"...\", not 1")
    return text.replace(f"\n{found[0]}\n", f'\n{line}"{value}"\n')


def place_script(folder: Path, flat: str | None = None) -> Path:
    """Write the copy of the script that the docstring paragraph on how a ref case runs the real script
    describes at folder/tools/release-dry-run.sh, and return its path. Given flat, the copy holds that value
    in its first_flat_version line, as the docstring paragraph of the flat cases says."""
    target = folder / "tools" / "release-dry-run.sh"
    target.parent.mkdir(parents=True, exist_ok=True)
    if flat is None:
        target.write_bytes(DRY_RUN.read_bytes())
    else:
        target.write_bytes(planted(DRY_RUN.read_bytes().decode("utf-8"), "first_flat_version=", flat,
                                   DRY_RUN.name).encode("utf-8"))
    target.chmod(0o755)
    return target


def recording_python(folder: Path, env: dict) -> str:
    """Write folder/python3, the python3 wrapper that the docstring paragraph of the fail-closed cases
    describes, which appends "python3" and the arguments of each run it is given, joined by spaces, as
    a line of folder/events. Return the shell line with which a git wrapper in folder records a git
    call there."""
    real = shutil.which("python3", path=env["PATH"])
    if real is None:
        raise AssertionError("no python3 on PATH")
    events = shlex.quote(str(folder / "events"))
    (folder / "python3").write_text(f"#!/bin/sh\nprintf 'python3 %s\\n' \"$*\" >> {events}\nexec {shlex.quote(real)} "
                                    '"$@"\n', encoding="utf-8")
    (folder / "python3").chmod(0o755)
    return f"printf 'git %s\\n' \"$*\" >> {events}\n"


def temporary_files(folder: Path) -> list:
    """The names of the entries of folder, the TMPDIR of a case, that start with tmp., as the names
    that mktemp gives by its default template do."""
    return sorted(entry.name for entry in folder.iterdir() if entry.name.startswith("tmp."))


def holds_exactly(path: Path, data: bytes) -> bool:
    """The helper that the docstring paragraph on the line-ending case describes. Return whether the
    file at path holds data and nothing else."""
    return path.read_bytes() == data


def lines_of(path: Path) -> list:
    """The reader that the docstring paragraph on the log-reader case describes. Return the text of the
    file at path, read as strict UTF-8 and split on LF alone, without the empty string after its last
    LF; a CR at any place in the text fails the test."""
    text = path.read_bytes().decode("utf-8")
    if "\r" in text:
        raise AssertionError(f"{path} holds a CR, which no writer of it gives a line")
    if text and not text.endswith("\n"):
        raise AssertionError(f"{path} does not end with an LF")
    return text.split("\n")[:-1]


def single_line(path: Path) -> str:
    """The 1 line of the file at path, a record that the git stand-in of a ref case, or a case's
    writes that it runs, wrote, read as lines_of reads it; the test fails when the file holds another
    number of lines."""
    lines = lines_of(path)
    if len(lines) != 1:
        raise AssertionError(f"{path} holds {len(lines)} lines, not 1")
    return lines[0]


def events(folder: Path) -> list:
    """The git calls and python3 runs that the wrappers in folder recorded, in order."""
    return lines_of(folder / "events")


def nth_call(word: str, number: int):
    """A predicate, given each recorded event in order, that is true of the number-th git call, counted
    from 1, that is given the argument word, as a refusing wrapper counts them."""
    seen = [0]

    def predicate(event: str) -> bool:
        if event.startswith("git ") and word in event.split()[1:]:
            seen[0] += 1
            return seen[0] == number
        return False
    return predicate


def attribute_source_check(event: str) -> bool:
    """True of the event of the check of GIT_ATTR_SOURCE, a git check-attr not given --source."""
    words = event.split()
    return words[:1] == ["git"] and "check-attr" in words and "--source" not in words


def refusing_git(folder: Path, env: dict, refused: str | None = None, status: int = 128, after: int = 0) -> Path:
    """A folder holding the git wrapper that refuses a call, which the docstring paragraph of the
    fail-closed cases describes, with refused the argument, status the exit status and after the
    number of calls given that argument that it lets through first. It also appends the arguments of
    each call it is given, joined by spaces, as a line of folder/log, appends the character x to
    folder/count for each call given refused, and writes folder/events through recording_python."""
    real = real_git(env)
    folder.mkdir()
    record = recording_python(folder, env)
    refusal = ""
    if refused is not None:
        refusal = (
            "refuse=no\n"
            "for arg in \"$@\"; do\n"
            f"  if [ \"${{arg}}\" = {shlex.quote(refused)} ]; then refuse=yes; fi\n"
            "done\n"
            "if [ \"${refuse}\" = yes ]; then\n"
            f"  printf 'x' >> {shlex.quote(str(folder / 'count'))}\n"
            f"  if [ \"$(wc -c < {shlex.quote(str(folder / 'count'))})\" -gt {after} ]; then\n"
            f"    printf 'wrapper: refused %s\\n' {shlex.quote(refused)} >&2\n"
            f"    exit {status}\n"
            "  fi\n"
            "fi\n")
    (folder / "git").write_text(
        "#!/bin/sh\n"
        f"printf '%s\\n' \"$*\" >> {shlex.quote(str(folder / 'log'))}\n"
        + record + refusal +
        f"exec {shlex.quote(real)} \"$@\"\n", encoding="utf-8")
    (folder / "git").chmod(0o755)
    return folder


def mimicking_git(folder: Path, env: dict, status: int, message: bytes) -> Path:
    """A folder holding the git wrapper that gives git's own message, which the docstring paragraph of
    the fail-closed cases describes, with message the standard error and status the exit status. It
    keeps message in the file folder/stderr, since a shell argument cannot hold a NUL byte, and writes
    folder/events through recording_python."""
    folder.mkdir()
    record = recording_python(folder, env)
    (folder / "stderr").write_bytes(message)
    (folder / "git").write_text(
        "#!/bin/sh\n"
        + record +
        "attr=no\n"
        "source=no\n"
        "for arg in \"$@\"; do\n"
        "  if [ \"${arg}\" = check-attr ]; then attr=yes; fi\n"
        "  if [ \"${arg}\" = --source ]; then source=yes; fi\n"
        "done\n"
        "if [ \"${attr}\" = yes ] && [ \"${source}\" = no ]; then\n"
        f"  cat {shlex.quote(str(folder / 'stderr'))} >&2\n"
        f"  exit {status}\n"
        "fi\n"
        f"exec {shlex.quote(real_git(env))} \"$@\"\n", encoding="utf-8")
    (folder / "git").chmod(0o755)
    return folder


def ignoring_git(folder: Path, env: dict) -> Path:
    """A folder holding the git wrapper that ignores GIT_ATTR_SOURCE, which the docstring paragraph of
    the fail-closed cases describes. It writes folder/events through recording_python."""
    folder.mkdir()
    record = recording_python(folder, env)
    (folder / "git").write_text(f"#!/bin/sh\n{record}unset GIT_ATTR_SOURCE\nexec {shlex.quote(real_git(env))} "
                                '"$@"\n', encoding="utf-8")
    (folder / "git").chmod(0o755)
    return folder


def printf_ending(ending: str) -> str:
    """ending, a line ending of LF, CRLF or a lone CR, in the escapes of a printf format."""
    return ending.replace("\r", "\\r").replace("\n", "\\n")


def locale_recording_git(folder: Path, env: dict, log: Path, entries: Path, ending: str = "\n") -> Path:
    """A folder holding the git wrapper of the locale case, which the docstring describes. It writes
    log, a line for each value of LC_ALL that it records, or "unset"; folder/names, a line for each
    name that it records while the check runs; and entries, the line show and then a line for each
    name that it records at the read of the version, a git show call. Its text for each name of
    folder/names is later and then ending. It runs git for every call."""
    folder.mkdir()
    names = shlex.quote(str(folder / "names"))
    (folder / "git").write_text(
        "#!/bin/sh\n"
        "attr=no\n"
        "source=no\n"
        "show=no\n"
        "for arg in \"$@\"; do\n"
        "  if [ \"${arg}\" = check-attr ]; then attr=yes; fi\n"
        "  if [ \"${arg}\" = --source ]; then source=yes; fi\n"
        "  if [ \"${arg}\" = show ]; then show=yes; fi\n"
        "done\n"
        "if [ \"${attr}\" = yes ] && [ \"${source}\" = no ]; then\n"
        f"  printf '%s\\n' \"${{LC_ALL-unset}}\" >> {shlex.quote(str(log))}\n"
        "  for entry in \"${TMPDIR}\"/tmp.*; do\n"
        f"    if [ -e \"${{entry}}\" ]; then printf '%s\\n' \"${{entry##*/}}\" >> {names}; fi\n"
        "  done\n"
        "fi\n"
        "if [ \"${show}\" = yes ]; then\n"
        f"  printf 'show\\n' >> {shlex.quote(str(entries))}\n"
        "  for entry in \"${TMPDIR}\"/tmp.*; do\n"
        f"    if [ -e \"${{entry}}\" ]; then printf '%s\\n' \"${{entry##*/}}\" >> {shlex.quote(str(entries))}; fi\n"
        "  done\n"
        f"  if [ -e {names} ]; then\n"
        f"    while IFS= read -r entry; do printf 'later{printf_ending(ending)}' > \"${{TMPDIR}}/${{entry}}\"; done < "
        + names + "\n"
        "  fi\n"
        "fi\n"
        f"exec {shlex.quote(real_git(env))} \"$@\"\n", encoding="utf-8")
    (folder / "git").chmod(0o755)
    return folder


def signalling_git(folder: Path, env: dict, name: str, entries: Path) -> Path:
    """A folder holding the git wrapper of the first signal case, which the docstring describes, with
    name the signal that it sends. It writes each name of the entry list that it records as a line of
    entries, and runs git for every other call."""
    folder.mkdir()
    (folder / "git").write_text(
        "#!/bin/sh\n"
        "attr=no\n"
        "source=no\n"
        "for arg in \"$@\"; do\n"
        "  if [ \"${arg}\" = check-attr ]; then attr=yes; fi\n"
        "  if [ \"${arg}\" = --source ]; then source=yes; fi\n"
        "done\n"
        "if [ \"${attr}\" = yes ] && [ \"${source}\" = no ]; then\n"
        "  for entry in \"${TMPDIR}\"/tmp.*; do\n"
        f"    if [ -e \"${{entry}}\" ]; then printf '%s\\n' \"${{entry##*/}}\" >> {shlex.quote(str(entries))}; fi\n"
        "  done\n"
        f"  kill -{name} 0\n"
        "  exit 1\n"
        "fi\n"
        f"exec {shlex.quote(real_git(env))} \"$@\"\n", encoding="utf-8")
    (folder / "git").chmod(0o755)
    return folder


def signalling_rm(folder: Path, env: dict, name: str, ending: str = "\n") -> Path:
    """A folder holding the rm stand-in of the second signal case, which the docstring describes, with
    name the signal that it sends. It acts on the first regular file of TMPDIR whose name starts with
    tmp. that it is given, and creates folder/signalled, empty, as the mark that makes it act once.
    Its text for the name of that file is later and then ending. It runs rm for every other call."""
    real = shutil.which("rm", path=env["PATH"])
    if real is None:
        raise AssertionError("no rm on PATH")
    folder.mkdir()
    mark = shlex.quote(str(folder / "signalled"))
    (folder / "rm").write_text(
        "#!/bin/sh\n"
        f"if [ ! -e {mark} ]; then\n"
        "  for arg in \"$@\"; do\n"
        "    case \"${arg}\" in\n"
        "      \"${TMPDIR}\"/tmp.*)\n"
        "        if [ -f \"${arg}\" ]; then\n"
        f"          : > {mark}\n"
        f"          {shlex.quote(real)} -f \"${{arg}}\" || exit 1\n"
        f"          printf 'later{printf_ending(ending)}' > \"${{arg}}\"\n"
        f"          kill -{name} 0\n"
        "          exit 1\n"
        "        fi ;;\n"
        "    esac\n"
        "  done\n"
        "fi\n"
        f"exec {shlex.quote(real)} \"$@\"\n", encoding="utf-8")
    (folder / "rm").chmod(0o755)
    return folder


def git_log(folder: Path) -> list:
    """The calls that the wrapper in folder recorded, in order."""
    return lines_of(folder / "log")


def git_starts(log: Path) -> list:
    """The arguments of each run of git that git's trace2 log at log records, in order, without the
    program name."""
    starts = []
    for line in lines_of(log):
        fields = line.split(None, 3)
        if len(fields) == 4 and fields[2] == "start":
            starts.append(fields[3].split(" ", 1)[1] if " " in fields[3] else "")
    return starts


def last_line(err: str) -> str:
    """The last line of err. The docstring paragraph of the last-line case states the texts on which
    the test fails instead; it also fails when that line holds a CR in any place."""
    if not err.endswith("\n"):
        raise AssertionError(f"the run's standard error does not end with an LF: {err!r}")
    if err.endswith("\n\n"):
        raise AssertionError(f"the run's standard error ends with more than 1 LF: {err!r}")
    line = err[:-1].split("\n")[-1]
    if "\r" in line:
        raise AssertionError(f"the last line of the run's standard error holds a CR: {line!r}")
    return line


def printed_success(out: str) -> bool:
    """Whether out holds the success message without its final LF; the docstring paragraph of the
    success-text case describes this helper."""
    return SUCCESS.rstrip("\n") in out


def run_script(script: Path, env: dict, first_on_path: Path | None = None, pass_fds: tuple = ()):
    """Run the copy of the script as the docstring paragraph on how a ref case runs the real script
    says, from the folder from which the workflow runs the script, with first_on_path, when given,
    first on PATH, and return what run_bounded returns."""
    env = dict(env)
    if first_on_path is not None:
        env["PATH"] = str(first_on_path) + os.pathsep + env["PATH"]
    return run_bounded(["bash", "--noprofile", "--norc", str(script)], env, script.parent.parent, pass_fds=pass_fds)


def broken_pipe() -> int:
    """The write end of a new pipe whose read end is already closed, the pipe with no reader that the
    docstring paragraph of the cleanup case describes. The caller closes it."""
    read_end, write_end = os.pipe()
    os.close(read_end)
    return write_end


def failing_printf(form: str, start: str, record: Path, broken: int | None) -> str:
    """The value of BASH_FUNC_printf%% for a function of the cleanup case, which the docstring
    describes, with the write that it refuses, or makes to a pipe with no reader, given as the call
    with exactly 2 arguments, form and a text that starts with start: on each such call it first
    appends the line printf refused to record. broken is None for the function that refuses the
    write, or otherwise the descriptor of that pipe."""
    failure = "return 3" if broken is None else f"builtin printf \"$@\" >&{broken}\nreturn"
    return ("() { if [ \"$#\" -eq 2 ] && [ \"$1\" = " + shlex.quote(form) + " ]; then\n"
            f"case \"$2\" in {shlex.quote(start)}*)\n"
            f"builtin printf 'printf refused\\n' >> {shlex.quote(str(record))}\n"
            f"{failure} ;;\nesac\nfi\nbuiltin printf \"$@\"\n}}")


def dry_run_commit(fixture: "Fixture") -> str:
    """The name of the 1 dry-run commit that a run that passed left in the object store of fixture."""
    commits = [line.split() for line in fixture.git("cat-file", "--batch-all-objects",
                                                    "--batch-check=%(objecttype) %(objectname)").splitlines()]
    subjects = fixture.git("log", "--no-walk=unsorted", "--format=%H %s",
                           *[object_name for kind, object_name in commits if kind == "commit"]).splitlines()
    dry = [line.split()[0] for line in subjects if line.split(" ", 1)[1] == "Dry run: version 1.0.1"]
    if len(dry) != 1:
        raise AssertionError(f"the run did not leave exactly 1 dry-run commit: {subjects}")
    return dry[0]


CONCURRENT_COMMIT = """printf 'other\\n' >> "${other}/file"
git -C "${other}" commit -q -am "Other worktree\""""
FETCHED = """fetched="$(git -C "${other}" commit-tree -p refs/remotes/origin/main -m Fetched 'refs/remotes/origin/main^{tree}')"
git -C "${other}" update-ref refs/remotes/origin/main "${fetched}\""""

# (case, setup before the run, the first writes, the second writes, with ${dry} naming the dry run's
# commit, expected outcome, the texts a failure must print, {dry} standing for the dry run's commit,
# {before} for the before snapshot and {after} for the after one, and the refs whose line in the
# whole-repository listing must differ): the docstring describes the writes of each point, the
# outcomes and the listing. A case expected to fail prints SNAPSHOT_MESSAGE when its texts hold BEFORE
# and LEAK_MESSAGE otherwise; one expected to fail closed need print neither.
CASES = (
    ("01 the dry run alone", "", "", "", "pass", (), ()),
    ("02 a concurrent commit on a branch in another worktree", "", CONCURRENT_COMMIT, "", "pass", (),
     ("refs/heads/other",)),
    ("03 a concurrent update of refs/remotes/origin/main, as a fetch does", "", FETCHED, "", "pass", (),
     ("refs/remotes/origin/main",)),
    ("04 a concurrent new branch from another worktree", "", 'git -C "${other}" branch topic', "", "pass",
     (), ("refs/heads/topic",)),
    ("16 a concurrent commit in another worktree with the main worktree detached", "git checkout -q --detach",
     CONCURRENT_COMMIT, "", "pass", (), ("refs/heads/other",)),
    ("05 the dry run moves an existing tag", "", "", "git tag -f v1.0.0 HEAD", "fail",
     (BEFORE, "{dry} refs/tags/v1.0.0"), ("refs/tags/v1.0.0",)),
    ("06 the dry run creates the dry tag at its commit", "", "", "git tag v1.0.1 HEAD", "fail",
     (BEFORE, "{dry} refs/tags/v1.0.1"), ("refs/tags/v1.0.1",)),
    ("07 the dry run checks out a new branch at its commit in its worktree", "", "", "git checkout -q -b dry-run",
     "fail", ("these refs contain its commit {dry}:\nrefs/heads/dry-run\n",), ("refs/heads/dry-run",)),
    ("08 the dry run puts its commit on the branch the main worktree has checked out", "", "",
     'git -C "${repo_root}" update-ref HEAD "${dry}"', "fail", (BEFORE, "HEAD commit: {dry}"),
     ("refs/heads/main",)),
    ("09 the dry run puts its commit on the detached HEAD of the main worktree", "git checkout -q --detach", "",
     'git -C "${repo_root}" update-ref --no-deref HEAD "${dry}"', "fail", (BEFORE, "HEAD commit: {dry}"), ()),
    ("10 the dry run adds a note", "", "", "git notes add -m dry HEAD", "fail",
     (BEFORE, "refs/notes/commits"), ("refs/notes/commits",)),
    ("11 the dry run points a remote-tracking ref at its commit", "", "",
     "git update-ref refs/remotes/origin/main HEAD", "fail",
     ("these refs contain its commit {dry}:\nrefs/remotes/origin/main\n",), ("refs/remotes/origin/main",)),
    ("12 the dry run deletes a branch other than the checked-out one", "", "",
     'git -C "${repo_root}" branch -q -D feature', "pass", (), ("refs/heads/feature",)),
    ("13 the dry run moves a remote-tracking ref to a commit that already existed", "", "",
     "git update-ref refs/remotes/origin/main feature", "pass", (), ("refs/remotes/origin/main",)),
    ("14 a concurrent tag from another worktree", "", 'git -C "${other}" tag v2.0.0', "", "fail",
     (BEFORE, "refs/tags/v2.0.0"), ("refs/tags/v2.0.0",)),
    ("15 a per-worktree ref inside the dry run's own worktree", "", "",
     "git update-ref refs/bisect/bad HEAD\ngit rev-parse --verify -q refs/bisect/bad >/dev/null", "pass", (), ()),
    ("17 the dry run switches the main worktree to a new branch at the same commit", "", "",
     'git -C "${repo_root}" checkout -q -b twin', "fail", (BEFORE, "HEAD ref: refs/heads/twin"),
     ("refs/heads/twin",)),
    ("18 the dry run detaches the main worktree at the same commit", "", "",
     'git -C "${repo_root}" checkout -q --detach', "fail", (BEFORE, "HEAD ref: detached"), ()),
    ("19 the dry run attaches a detached main worktree to main at the same commit", "git checkout -q --detach", "",
     'git -C "${repo_root}" checkout -q main', "fail", (BEFORE, "HEAD ref: refs/heads/main"), ()),
    ("20 the dry run points a new branch at a descendant of its commit", "", "",
     'child="$(git commit-tree -p "${dry}" -m Descendant "${dry}^{tree}")"\ngit update-ref refs/heads/carry "${child}"',
     "fail",
     ("these refs contain its commit {dry}:\nrefs/heads/carry\n",), ("refs/heads/carry",)),
    ("21 the dry run points refs/stash and a ref in a namespace of its own at its commit", "", "",
     "git update-ref refs/stash HEAD\ngit update-ref refs/keep/dry HEAD", "fail",
     ("these refs contain its commit {dry}:\nrefs/keep/dry\nrefs/stash\n",), ("refs/keep/dry", "refs/stash")),
    ("22 the dry run deletes an existing tag", "", "", "git tag -d v0.9.0 >/dev/null", "fail", (BEFORE,),
     ("refs/tags/v0.9.0",)),
    ("23 the dry run deletes a remote-tracking ref and a ref in a namespace of its own",
     "git update-ref refs/keep/old HEAD", "",
     "git update-ref -d refs/remotes/origin/main\ngit update-ref -d refs/keep/old", "pass", (),
     ("refs/keep/old", "refs/remotes/origin/main")),
    ("24 another worktree moves the branch the main worktree has checked out", "",
     'git -C "${other}" update-ref refs/heads/main refs/heads/feature', "", "fail", (BEFORE,), ("refs/heads/main",)),
    ("25 the dry run deletes the branch the main worktree has checked out", "", "",
     'git -C "${repo_root}" update-ref -d refs/heads/main', "fail closed",
     ("release-dry-run: could not resolve HEAD to a commit",), ("refs/heads/main",)),
    ("26 another worktree detaches the main worktree's HEAD at the same commit", "",
     'git -C "${other}" update-ref --no-deref main-worktree/HEAD HEAD', "", "fail", (BEFORE, "HEAD ref: detached"),
     ()),
    ("27 the dry run points a ref in a namespace of its own at its commit's tree", "", "",
     "git update-ref refs/keep/tree 'HEAD^{tree}'", "pass", (), ("refs/keep/tree",)),
    ("28 another worktree points a per-worktree ref of its own at the dry run's commit", "", "",
     'git -C "${other}" update-ref refs/worktree/leak "${dry}"', "pass", (), ()),
    ("29 another worktree checks out the dry run's commit on a detached HEAD", "", "",
     'git -C "${other}" checkout -q --detach "${dry}"', "pass", (), ()),
    ("30 the dry run points ORIG_HEAD of the main worktree at its commit", "", "",
     'git -C "${repo_root}" update-ref ORIG_HEAD "${dry}"', "pass", (), ()),
    ("31 once the dry run's worktree is at its commit, a write keeps that commit in a ref and moves that "
     "worktree's HEAD to a child of it",
     "", "",
     'git update-ref refs/keep/dry HEAD\nchild="$(git commit-tree -p HEAD -m Moved \'HEAD^{tree}\')"\n'
     'git update-ref --no-deref HEAD "${child}"\nprintf \'%s\\n\' "${child}" > "${REF_CASE_HOOKS}/child"',
     "fail closed",
     ("release-dry-run: the HEAD of the dry run's worktree is at {child}, not at the dry-run commit "
      "{dry}; another process moved that HEAD\n",),
     ("refs/keep/dry",)),
    ("32 the dry run moves an existing tag after its last step", "", "", "", "fail",
     (BEFORE, "{dry} refs/tags/v1.0.0"), ("refs/tags/v1.0.0",)),
    ("33 the dry run points a ref in a namespace of its own at its commit after its last step", "", "", "",
     "fail", ("these refs contain its commit {dry}:\nrefs/keep/late\n",), ("refs/keep/late",)),
    ("34 the dry run adds a note under a notes ref other than refs/notes/commits", "", "",
     "git notes --ref=review add -m dry HEAD", "fail", (BEFORE, "refs/notes/review"), ("refs/notes/review",)),
    ("35 the dry run points per-worktree refs of the main worktree at its commit", "", "",
     'git -C "${repo_root}" update-ref refs/bisect/bad "${dry}"\n'
     'git -C "${repo_root}" update-ref refs/worktree/leak "${dry}"', "fail",
     ("these refs contain its commit {dry}:\nrefs/bisect/bad\nrefs/worktree/leak\n",),
     ("refs/bisect/bad", "refs/worktree/leak")),
    ("36 the dry run hides a new branch at a descendant of its commit with a replace ref", "", "",
     'child="$(git commit-tree -p "${dry}" -m Descendant "${dry}^{tree}")"\ngit update-ref refs/heads/carry "${child}"\n'
     'git replace "${child}" "$(git commit-tree -m Replacement "${dry}^{tree}")"', "fail",
     ("these refs contain its commit {dry}:\nrefs/heads/carry\n",), ("refs/heads/carry", "refs/replace/{carry}")),
    ("37 the dry run hides a new branch at a descendant of its commit with a graft", "", "",
     'child="$(git commit-tree -p "${dry}" -m Descendant "${dry}^{tree}")"\ngit update-ref refs/heads/carry "${child}"\n'
     'printf \'%s\\n\' "${child}" >> "$(git rev-parse --git-path info/grafts)"', "fail",
     ("these refs contain its commit {dry}:\nrefs/heads/carry\n",), ("refs/heads/carry",)),
    ("38 the dry run hides a new branch at a descendant of its commit with a shallow entry", "", "",
     'child="$(git commit-tree -p "${dry}" -m Descendant "${dry}^{tree}")"\ngit update-ref refs/heads/carry "${child}"\n'
     'printf \'%s\\n\' "${child}" >> "$(git rev-parse --git-path shallow)"', "fail",
     ("these refs contain its commit {dry}:\nrefs/heads/carry\n",), ("refs/heads/carry",)),
    ("39 the dry run keeps its commit in a ref and moves its worktree's HEAD to a child of it after its last "
     "step", "", "", "", "fail", ("these refs contain its commit {dry}:\nrefs/keep/held\n",), ("refs/keep/held",)),
    ("40 the dry run moves an existing notes ref", "git notes add -m old HEAD", "", "git notes add -m dry HEAD",
     "fail", (BEFORE, "refs/notes/commits"), ("refs/notes/commits",)),
    ("41 the dry run deletes an existing notes ref", "git notes add -m old HEAD", "",
     "git update-ref -d refs/notes/commits", "fail", (BEFORE, "refs/notes/commits"), ("refs/notes/commits",)),
    ("42 the dry run's worktree is moved to another commit before the dry run makes its commit", "", "", "",
     "pass", (), ()),
    ("43 the dry run's worktree is moved to another commit after the dry run reads the parent of its commit",
     "", "", "", "fail closed",
     ("release-dry-run: could not move the HEAD of the dry run's worktree from {base} to the dry-run commit "
      "{dry}\n",), ()),
    ("44 the dry run's worktree is attached to feature before the dry run makes its commit", "", "", "",
     "pass", (), ()),
)
# The parent writes that the docstring describes, by case number, with ${wt} naming the dry run's
# worktree.
PARENT = {
    "43": 'git update-ref --no-deref HEAD refs/heads/feature\n'
          'test "$(git rev-parse --verify HEAD)" = "$(git rev-parse --verify refs/heads/feature)"',
}
# The late writes that the docstring describes, by case number, with ${dry} naming the dry-run commit.
LATE = {
    "32": "git tag -f v1.0.0 HEAD",
    "33": "git update-ref refs/keep/late HEAD",
    "39": 'git update-ref refs/keep/held "${dry}"\nchild="$(git commit-tree -p "${dry}" -m Later "${dry}^{tree}")"\n'
          'git update-ref --no-deref HEAD "${child}"\ntest "$(git rev-parse --verify HEAD)" = "${child}"',
}
# The added writes that the docstring describes, by case number, with ${wt} naming the dry run's
# worktree.
ADDED = {
    "42": 'git -C "${wt}" update-ref --no-deref HEAD refs/heads/feature',
    "44": 'git -C "${wt}" symbolic-ref HEAD refs/heads/feature',
}
# The ref cases that the docstring requires to reach only the first 4 points.
STOP_AT_COMMIT = ("31",)
# The ref cases that the docstring requires to reach only the first 3 points.
STOP_AT_MOVE = ("43",)


class Fixture:
    """The repository of a case, which the docstring paragraph on how a ref case runs the real script
    describes, with main checked out in the main worktree, feature 1 commit past the base, v1.0.0 and
    refs/remotes/origin/main at main, and v0.9.0 at the base. Given flat, a flat case's value, the copy of
    the script holds it in its first_flat_version line, and the stand-ins hold tools_flat, or flat when
    tools_flat is not given, as their FIRST_FLAT_VERSION."""

    def __init__(self, tmp: Path, flat: str | None = None, tools_flat: str | None = None):
        self.tmp = tmp
        self.env = environment(tmp)
        self.main = tmp / "main"
        self.other = tmp / "other"
        self.hooks = tmp / "hooks"
        self.main.mkdir()
        self.hooks.mkdir()
        self.script = place_script(self.main, flat)
        stub = STUB
        if flat is not None:
            stub = planted(STUB, "FIRST_FLAT_VERSION = ", flat if tools_flat is None else tools_flat, "the stand-in")
        for name in STUB_TOOLS:
            (self.main / "tools" / f"{name}.py").write_text(stub, encoding="utf-8")
        package = self.main / "tools" / "release-package.sh"
        package.write_text('#!/bin/sh\nexec python3 -I "$(dirname "$0")/release-package.py" "$@"\n',
                           encoding="utf-8")
        package.chmod(0o755)
        for name, text in FILES.items():
            (self.main / name).parent.mkdir(parents=True, exist_ok=True)
            (self.main / name).write_text(text, encoding="utf-8")
        self.git("init", "-q", "-b", "main")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "Base")
        self.git("tag", "-a", "-m", "v0.9.0", "v0.9.0")
        self.git("checkout", "-q", "-b", "feature")
        (self.main / "file").write_text("base\nfeature\n", encoding="utf-8")
        self.git("commit", "-q", "-am", "Feature")
        self.git("checkout", "-q", "main")
        (self.main / "file").write_text("base\nmain\n", encoding="utf-8")
        self.git("commit", "-q", "-am", "Main")
        self.git("tag", "v1.0.0")
        self.git("update-ref", "refs/remotes/origin/main", "main")
        self.git("worktree", "add", "-q", "-b", "other", str(self.other), "main")

    def git(self, *args: str, cwd: Path | None = None) -> str:
        code, out, err = run_bounded(["git", *args], self.env, cwd or self.main)
        if code != 0:
            raise AssertionError(f"the fixture's git {' '.join(args)} exited {code}: {err.strip()}")
        return out

    def snapshot(self) -> str | None:
        """The refs that step 6 compares, read from the main worktree as the docstring paragraph on what
        a case expected to fail must print says the test reads them, or None when HEAD resolves to no
        commit."""
        code, ref, _ = run_bounded(["git", "symbolic-ref", "-q", "HEAD"], self.env, self.main)
        if code not in (0, 1):
            return None
        code, commit, _ = run_bounded(["git", "rev-parse", "--verify", "-q", "HEAD"], self.env, self.main)
        if code != 0:
            return None
        listing = self.git("for-each-ref", "--format=%(objectname) %(refname)", "refs/tags", "refs/notes")
        head = ref.strip() if ref.strip() else "detached"
        return f"HEAD ref: {head}\nHEAD commit: {commit.strip()}\n{listing}".rstrip("\n")

    def hook(self, concurrent: str, own: str, late: str = "", added: str = "", parent: str = "") -> Path:
        """Write the case's writes and the git stand-in, and return the folder that holds it."""
        variables = f"repo_root={shlex.quote(str(self.main))}\nother={shlex.quote(str(self.other))}\n"
        (self.hooks / "concurrent.sh").write_text(variables + concurrent + "\n", encoding="utf-8")
        (self.hooks / "added.sh").write_text(variables + added + "\n", encoding="utf-8")
        (self.hooks / "parent.sh").write_text(variables + parent + "\n", encoding="utf-8")
        (self.hooks / "own.sh").write_text(variables + 'wt="$(pwd)"\n' + own + "\n", encoding="utf-8")
        (self.hooks / "late.sh").write_text(
            variables + f'wt="$(pwd)"\ndry="$(cat {shlex.quote(str(self.hooks / "dry"))})"\n' + late + "\n",
            encoding="utf-8")
        folder = self.tmp / "hook"
        folder.mkdir()
        (folder / "git").write_text(HOOK.format(real=shlex.quote(real_git(self.env)),
                                                hooks=shlex.quote(str(self.hooks)),
                                                path=shlex.quote(self.env["PATH"])), encoding="utf-8")
        (folder / "git").chmod(0o755)
        return folder


class RefComparisonCases(unittest.TestCase):
    def run_case(self, number: str, setup: str, concurrent: str, own: str):
        """(fixture, exit code, stdout, stderr, dry commit, before snapshot, after snapshot, listing
        before, listing after), the snapshots and the listings that the docstring says the test reads
        itself."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fixture = Fixture(Path(tmp.name))
        if setup:
            code, _, err = run_bounded(["bash", "--noprofile", "--norc", "-e", "-c", setup], fixture.env, fixture.main)
            self.assertEqual(code, 0, f"the case's setup exited {code}: {err}")
        listing_before = fixture.git("for-each-ref")
        before = fixture.snapshot()
        env = dict(fixture.env, REF_CASE_HOOKS=str(fixture.hooks))
        code, out, err = run_script(fixture.script, env,
                                    fixture.hook(concurrent, own, LATE.get(number, ""), ADDED.get(number, ""),
                                                 PARENT.get(number, "")))
        marks = ("concurrent.ok", "added.ok", "parent.ok")
        if number not in STOP_AT_MOVE:
            marks += ("own.ok",)
        if number not in STOP_AT_COMMIT + STOP_AT_MOVE:
            marks += ("late.ok",)
        for mark in marks:
            self.assertTrue((fixture.hooks / mark).exists(),
                            f"the case's writes did not run to the end ({mark} is missing)\n{out}{err}")
        if number in STOP_AT_COMMIT:
            self.assertFalse((fixture.hooks / "late.done").exists(),
                             f"case {number}: the run went on past the dry-run commit\n{out}{err}")
        if number in STOP_AT_MOVE:
            self.assertFalse((fixture.hooks / "own.done").exists() or (fixture.hooks / "late.done").exists(),
                             f"case {number}: the run moved the HEAD of its worktree to the dry-run commit, or "
                             f"went on past that move\n{out}{err}")
        dry = single_line(fixture.hooks / "dry")
        return fixture, code, out, err, dry, before, fixture.snapshot(), listing_before, fixture.git("for-each-ref")

    def assert_dry_commit(self, name: str, fixture: Fixture, dry: str) -> None:
        """Assert what the docstring requires every ref case to show of dry, the commit that the dry
        run's git commit-tree wrote, with base and checked the 2 commits that the git stand-in records
        after and before the added writes."""
        checked = single_line(fixture.hooks / "checked")
        base = single_line(fixture.hooks / "base")
        tree = fixture.git("rev-parse", "--verify", f"{dry}^{{tree}}").strip()
        stamp = f"{DRY_EPOCH} +0000"
        self.assertEqual(fixture.git("cat-file", "commit", dry),
                         f"tree {tree}\nparent {base}\nauthor {DRY_IDENTITY} {stamp}\n"
                         f"committer {DRY_IDENTITY} {stamp}\n\nDry run: version 1.0.1\n",
                         f"case {name}: the dry run's commit is not the child of {base} it must make")
        self.assertEqual(fixture.git("diff-tree", "-r", "--name-only", checked, dry).split(),
                         ["cleanlanguage/.claude-plugin/plugin.json",
                          "cleanlanguage/skills/cleanlanguage-8k/SKILL.md",
                          "cleanlanguage/skills/cleanlanguage/SKILL.md"],
                         f"case {name}: the dry run's commit changes other files than the version bump")
        self.assertEqual(fixture.git("show", f"{dry}:cleanlanguage/skills/cleanlanguage/SKILL.md"),
                         f"# Skill\n\nVersion: 1.0.1  \nReleased: {DRY_DATE}  \n\nBody.\n",
                         f"case {name}: the dry run's commit does not hold the version bump")
        self.assertEqual(fixture.git("show", f"{dry}:cleanlanguage/skills/cleanlanguage-8k/SKILL.md"),
                         f"# Short\n\nVersion: 1.0.1\nReleased: {DRY_DATE}\n\nBody.\n",
                         f"case {name}: the dry run's commit does not hold the version bump of the short skill")
        self.assertEqual(fixture.git("show", f"{dry}:cleanlanguage/.claude-plugin/plugin.json"),
                         '{\n  "version": "1.0.1"\n}\n',
                         f"case {name}: the dry run's commit does not hold the plugin version bump")
        if name.startswith(("42 ", "44 ")):
            feature = fixture.git("rev-parse", "--verify", "refs/heads/feature").strip()
            self.assertEqual((base, checked == base), (feature, False),
                             f"case {name}: the dry run's worktree was not moved from the commit it was added at "
                             "to feature before the dry run made its commit")

    @staticmethod
    def differing(before: str, after: str) -> tuple:
        """The refs whose line in git for-each-ref differs between the 2 listings, sorted."""
        def lines(listing):
            return dict(reversed(line.split("\t", 1)) for line in listing.split("\n") if line)
        old, new = lines(before), lines(after)
        return tuple(sorted(ref for ref in old.keys() | new.keys() if old.get(ref) != new.get(ref)))

    def check(self, name, setup, concurrent, own, outcome, texts, changed):
        number = name.split()[0]
        fixture, code, out, err, dry, snapshot, after_snapshot, before, after = self.run_case(number, setup,
                                                                                              concurrent, own)
        self.assertIsNotNone(snapshot, f"case {name}: the before snapshot could not be read")
        if any("{carry}" in ref for ref in changed):
            carry = fixture.git("rev-parse", "--verify", "refs/heads/carry").strip()
            changed = tuple(ref.format(carry=carry) for ref in changed)
        self.assertEqual(self.differing(before, after), tuple(sorted(changed)),
                         f"case {name}: these refs changed in the whole-repository listing, not {changed!r}, so "
                         "the case's writes are not those it states")
        self.assert_dry_commit(name, fixture, dry)
        if outcome == "pass":
            self.assertEqual((code, SUCCESS in out), (0, True),
                             f"case {name}: expected the dry run to pass, got exit {code}\n{out}{err}")
        else:
            self.assertEqual(code, 1, f"case {name}: expected the dry run to fail with exit 1, got exit {code}\n"
                             f"{out}{err}")
            self.assertFalse(printed_success(out), f"case {name}: the dry run printed its success message")
            last_line(err)
            if outcome == "fail":
                message = SNAPSHOT_MESSAGE if BEFORE in texts else LEAK_MESSAGE
                self.assertIn(message, err, f"case {name}: the failure does not say {message!r}\n{err}")
            for text in texts:
                if "{after}" in text:
                    self.assertIsNotNone(after_snapshot, f"case {name}: the after snapshot could not be read")
                if "{child}" in text:
                    self.assertTrue((fixture.hooks / "child").exists(), f"case {name}: the case recorded no child")
                    child = single_line(fixture.hooks / "child")
                    self.assertEqual(fixture.git("rev-parse", "--verify", f"{child}^").strip(), dry,
                                     f"case {name}: the HEAD it moved is not at a child of the dry run's commit")
                    text = text.replace("{child}", child)
                base = single_line(fixture.hooks / "base")
                wanted = text.format(dry=dry, base=base, before=snapshot, after=after_snapshot)
                self.assertIn(wanted, err, f"case {name}: the failure does not name {wanted!r}\n{err}")
        if name.startswith("20 "):
            self.assertEqual(fixture.git("rev-parse", "--verify", "refs/heads/carry^").strip(), dry,
                             "case 20: refs/heads/carry is not at a child of the dry run's commit")
        if name.startswith("27 "):
            self.assertEqual(fixture.git("cat-file", "-t", "refs/keep/tree").strip(), "tree",
                             "case 27: refs/keep/tree is not at a tree")
        if name.startswith("28 "):
            self.assertEqual(fixture.git("rev-parse", "--verify", "refs/worktree/leak", cwd=fixture.other).strip(),
                             dry, "case 28: the other worktree's refs/worktree/leak is not at the dry run's commit")
        if name.startswith("29 "):
            self.assertEqual(fixture.git("rev-parse", "--verify", "HEAD", cwd=fixture.other).strip(), dry,
                             "case 29: the other worktree's HEAD is not at the dry run's commit")
            code, _, _ = run_bounded(["git", "symbolic-ref", "-q", "HEAD"], fixture.env, fixture.other)
            self.assertEqual(code, 1, f"case 29: git symbolic-ref -q HEAD in the other worktree exited {code}, not 1, "
                             "so its HEAD is not shown detached")
        if name.startswith("30 "):
            self.assertEqual(fixture.git("rev-parse", "--verify", "ORIG_HEAD").strip(), dry,
                             "case 30: ORIG_HEAD of the main worktree is not at the dry run's commit")
        if name.startswith("36 "):
            self.assertEqual(fixture.git("--no-replace-objects", "rev-parse", "--verify", "refs/heads/carry^").strip(),
                             dry, "case 36: refs/heads/carry is not at a child of the dry run's commit")
            self.assertEqual(fixture.git("rev-list", "--count", "refs/heads/carry").strip(), "1",
                             "case 36: the replace ref does not hide the parent of refs/heads/carry")
        if name.startswith(("37 ", "38 ")):
            parents = [line for line in fixture.git("--no-replace-objects", "cat-file", "-p",
                                                    "refs/heads/carry").splitlines() if line.startswith("parent ")]
            self.assertEqual(parents, [f"parent {dry}"],
                             f"case {name}: refs/heads/carry is not at a child of the dry run's commit")
            self.assertEqual(fixture.git("rev-list", "--count", "refs/heads/carry").strip(), "1",
                             f"case {name}: the {'graft' if number == '37' else 'shallow entry'} does not hide "
                             "the parent of refs/heads/carry")


def case_method(case: tuple):
    def test(self):
        self.check(*case)
    test.__doc__ = f"case {case[0]}: expected to {case[4]}"
    return test


for _case in CASES:
    setattr(RefComparisonCases, f"test_case_{_case[0].split()[0]}", case_method(_case))


# The line the script prints once it has read the version at HEAD, after the before snapshot, the
# reads of the filter settings and the check of GIT_ATTR_SOURCE.
VERSION_LINE = "release-dry-run: version 1.0.0 at HEAD"
# The text of the exit cleanup's git worktree remove, as a git wrapper records it.
CLEANUP = " worktree remove --force "
# The paragraph of exit codes that the docstring paragraph of the exit-status case says the case holds,
# each run of whitespace read as 1 space.
EXIT_CODES = ("Exit codes: 0 every step, gate, and assertion passed 1 something failed Any status other than 0 "
              "and 1 means that something failed too: the script's own checks exit 1, but a command that fails "
              "outside them ends the run with its own status, which set -e passes on, and a signal that ends the "
              "run gives the status of that signal.")
# The message with which the exit cleanup reports that git worktree remove did not remove the worktree.
UNREGISTERED = "release-dry-run: the exit cleanup could not unregister the worktree "


# The git wrapper of the hosted-version case. On the exit cleanup's git worktree remove it copies the
# site/downloads/ of that worktree into the case's folder, and it runs the real git for every call.
VERSION_GIT = """#!/bin/sh
previous=
last=
remove=
for arg in "$@"; do
  if [ "${{previous}}" = worktree ] && [ "${{arg}}" = remove ]; then remove=yes; fi
  previous="${{arg}}"
  last="${{arg}}"
done
if [ -n "${{remove}}" ]; then
  cp -R "${{last}}/site/downloads" {case}/downloads || exit 97
fi
exec {real} "$@"
"""


def recording_stand_in(folder: Path, tool: str, commands: str) -> None:
    """Write folder/tool, a stand-in that appends its name and its arguments, joined by spaces, as a line
    of folder/events and then runs commands."""
    (folder / tool).write_text(f"#!/bin/sh\nprintf '{tool} %s\\n' \"$*\" >> {shlex.quote(str(folder / 'events'))}\n"
                               + commands, encoding="utf-8")
    (folder / tool).chmod(0o755)


class FailClosedCases(unittest.TestCase):
    def assert_stops(self, code, out, err, message, reached_version):
        """Assert the end of a failing run that the docstring paragraph of the fail-closed cases requires,
        with message the start of its last line and reached_version whether it must print the version
        line."""
        self.assertEqual((code, printed_success(out)), (1, False), f"exit {code}\n{out}{err}")
        self.assertTrue(last_line(err).startswith(message),
                        f"the run did not end with {message!r}\n{err}")
        self.assertEqual(VERSION_LINE in out, reached_version,
                         f"the run {'did not reach' if reached_version else 'went on to'} the version line\n{out}{err}")

    def assert_ends_at(self, folder: Path, failing, partners: tuple = ()) -> None:
        """Assert that nothing is recorded after the failing call or run other than what the docstring
        paragraph of the fail-closed cases allows, with failing true of the event of that call or run,
        the first such event that the wrappers in folder recorded, and partners the texts of the git
        calls of its pipeline."""
        recorded = events(folder)
        index = next((number for number, event in enumerate(recorded) if failing(event)), None)
        self.assertIsNotNone(index, f"the wrappers recorded no event that fails the run: {recorded}")
        later = [event for event in recorded[index + 1:]
                 if not (event.startswith("git ") and any(text in event for text in (*partners, CLEANUP)))]
        self.assertEqual(later, [], f"the run went on past {recorded[index]!r}")

    def test_a_folder_that_is_not_a_repository_fails(self):
        with tempfile.TemporaryDirectory() as name:
            tmp = Path(name)
            env = dict(environment(tmp), GIT_TRACE2=str(tmp / "trace2"))
            wrapper = refusing_git(tmp / "wrapper", env)
            code, out, err = run_script(place_script(tmp / "plain"), env, wrapper)
            self.assert_stops(code, out, err, "release-dry-run: could not read the branch HEAD names", False)
            calls = git_log(wrapper)
            self.assertEqual(len(calls), 1, f"the script made other git calls than the branch read: {calls}")
            self.assertTrue(calls[0].startswith("-C ") and calls[0].endswith(" symbolic-ref -q HEAD"), calls)
            self.assertEqual(git_starts(tmp / "trace2"), calls,
                             "git's trace2 log records other runs of git than the branch read")
            self.assert_ends_at(wrapper, nth_call("symbolic-ref", 1))

    def test_a_head_that_resolves_to_no_commit_fails(self):
        with tempfile.TemporaryDirectory() as name:
            tmp = Path(name)
            env = environment(tmp)
            script = place_script(tmp / "unborn")
            self.assertEqual(run_bounded(["git", "init", "-q", "-b", "main"], env, tmp / "unborn")[0], 0)
            env = dict(env, GIT_TRACE2=str(tmp / "trace2"))
            wrapper = refusing_git(tmp / "wrapper", env)
            code, out, err = run_script(script, env, wrapper)
            self.assert_stops(code, out, err, "release-dry-run: could not resolve HEAD to a commit", False)
            calls = git_log(wrapper)
            self.assertEqual(len(calls), 2, f"the script made other git calls than the 2 HEAD reads: {calls}")
            self.assertTrue(calls[0].startswith("-C ") and calls[0].endswith(" symbolic-ref -q HEAD"), calls)
            self.assertTrue(calls[1].startswith("-C ") and calls[1].endswith(" rev-parse --verify -q HEAD"), calls)
            self.assertEqual(git_starts(tmp / "trace2"), calls,
                             "git's trace2 log records other runs of git than the 2 HEAD reads")
            self.assert_ends_at(wrapper, nth_call("rev-parse", 1))

    def test_a_branch_read_with_another_failing_status_fails(self):
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env, "symbolic-ref", status=2)
            code, out, err = run_script(fixture.script, fixture.env, wrapper)
            self.assert_stops(code, out, err,
                              f"release-dry-run: could not read the branch HEAD names in {fixture.main} "
                              "(git symbolic-ref exit 2)", False)
            self.assert_ends_at(wrapper, nth_call("symbolic-ref", 1))

    def test_a_tag_and_note_listing_that_git_refuses_fails(self):
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env, "refs/tags")
            code, out, err = run_script(fixture.script, fixture.env, wrapper)
            self.assertIn("wrapper: refused refs/tags", err)
            self.assert_stops(code, out, err, "release-dry-run: could not list the tags and notes", False)
            self.assert_ends_at(wrapper, nth_call("refs/tags", 1))

    def test_a_tag_and_note_listing_that_git_refuses_in_step_6_fails(self):
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env, "refs/tags", after=1)
            code, out, err = run_script(fixture.script, fixture.env, wrapper)
            self.assertIn("wrapper: refused refs/tags", err)
            self.assert_stops(code, out, err, "release-dry-run: could not list the tags and notes", True)
            self.assertEqual(sum("refs/tags" in call.split() for call in git_log(wrapper)), 2,
                             "the tag and note listing was not read exactly 2 times")
            self.assert_ends_at(wrapper, nth_call("refs/tags", 2))

    def test_a_leak_check_that_git_refuses_fails(self):
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env, "--contains")
            code, out, err = run_script(fixture.script, fixture.env, wrapper)
            self.assertIn("wrapper: refused --contains", err)
            self.assert_stops(code, out, err, "release-dry-run: could not list the refs", True)
            self.assert_ends_at(wrapper, nth_call("--contains", 1))

    def test_a_git_call_of_the_dry_run_commit_that_fails_fails(self):
        # (the argument refused, the number of such calls let through first, the message that must end
        # the run): the docstring paragraph of the fail-closed cases describes these refusals.
        for refused, after, message in (
                ("-u", 0, "release-dry-run: could not stage the dry-run version bump"),
                ("write-tree", 0, "release-dry-run: could not write the tree of the dry-run commit"),
                ("--verify", 1, "release-dry-run: could not read the HEAD of the dry run's worktree before its commit"),
                ("commit-tree", 0, "release-dry-run: could not make the dry-run commit"),
                ("update-ref", 0, "release-dry-run: could not move the HEAD of the dry run's worktree from "),
                ("--verify", 2, "release-dry-run: could not read the HEAD of the dry run's worktree after its commit"),
        ):
            with self.subTest(refused=refused, after=after), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name))
                wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env, refused, after=after)
                code, out, err = run_script(fixture.script, fixture.env, wrapper)
                self.assertIn(f"wrapper: refused {refused}", err)
                self.assert_stops(code, out, err, message, True)
                self.assert_ends_at(wrapper, nth_call(refused, after + 1))

    def test_no_tag_and_no_note_passes(self):
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            fixture.git("tag", "-d", "v1.0.0", "v0.9.0")
            self.assertEqual(fixture.git("for-each-ref", "refs/tags", "refs/notes"), "")
            code, out, err = run_script(fixture.script, fixture.env)
            self.assertEqual((code, SUCCESS in out), (0, True), err)

    def test_a_git_call_of_the_filter_settings_that_fails_fails(self):
        # (the argument refused, the number of such calls let through first, the exit status of the
        # refusal, the message that must end the run, whether the run reaches the version line, the
        # partners of the call refused): the docstring paragraph of the fail-closed cases describes these
        # refusals. The second git check-attr is the one of the pipeline with git ls-tree.
        drivers = "release-dry-run: could not read the filter drivers that the attributes of the dry-run commit "
        source = ("release-dry-run: git did not refuse a GIT_ATTR_SOURCE that names no tree as it refuses such "
                  "a source")
        for refused, after, status, message, reached_version, partners in (
                ("--get-regexp", 0, 128, "release-dry-run: could not list the filter drivers of ", False, ()),
                ("--git-path", 0, 128, "release-dry-run: could not find the info/attributes file of ", False, ()),
                ("hash-object", 0, 128, "release-dry-run: could not name the empty tree of ", False, ()),
                ("check-attr", 0, 128, f"{source}, so the dry run cannot show that git reads that variable "
                                       "(git check-attr exit 128)", False, ()),
                ("check-attr", 0, 1, f"{source}, so the dry run cannot show that git reads that variable "
                                     "(git check-attr exit 1)", False, ()),
                ("ls-tree", 0, 128, drivers, True, (" check-attr --source ",)),
                ("check-attr", 1, 128, drivers, True, (" ls-tree -r --name-only ",)),
        ):
            with self.subTest(refused=refused, after=after, status=status), \
                    tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name))
                wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env, refused, status=status, after=after)
                code, out, err = run_script(fixture.script, fixture.env, wrapper)
                self.assertIn(f"wrapper: refused {refused}", err)
                self.assert_stops(code, out, err, message, reached_version)
                self.assert_ends_at(wrapper, nth_call(refused, after + 1), partners)
                self.assertEqual(temporary_files(fixture.tmp), [],
                                 "the run left the file of its check of GIT_ATTR_SOURCE, or its worktree, in TMPDIR")
        # (the exit status, the standard error of the first git check-attr, byte for byte, the whole
        # standard error that the run must print before its message, as cat -v shows it): the docstring
        # paragraph of the fail-closed cases lists these outcomes of git's own message. A command
        # substitution drops every NUL byte, so only a comparison of the bytes themselves fails the 4 NUL
        # outcomes.
        refusal = b"fatal: bad --attr-source or GIT_ATTR_SOURCE"
        shown = refusal.decode("ascii")
        for status, stderr, printed in (
                (1, refusal + b"\n", f"{shown}\n"), (128, refusal + b"\nerror: and another reason\n",
                                                     f"{shown}\nerror: and another reason\n"),
                (128, b"error: an earlier reason\n" + refusal + b"\n", f"error: an earlier reason\n{shown}\n"),
                (128, refusal + b"\n\n", f"{shown}\n\n"), (128, b"\n" + refusal + b"\n", f"\n{shown}\n"),
                (128, refusal, f"{shown}\n"),
                (128, refusal + b"\n\0", f"{shown}\n^@\n"), (128, b"\0" + refusal + b"\n", f"^@{shown}\n"),
                (128, b"fatal: bad\0 --attr-source or GIT_ATTR_SOURCE\n",
                 "fatal: bad^@ --attr-source or GIT_ATTR_SOURCE\n"),
                (128, refusal + b"\0\n", f"{shown}^@\n"), (128, refusal + b"\r\n", f"{shown}^M\n"),
                (128, refusal + b" \n", f"{shown} \n"),
                (128, b"error: a reason in file.txt\n" + refusal + b"\n", f"error: a reason in file.txt\n{shown}\n"),
                (128, refusal + b".\n\n", f"{shown}.\n\n"), (128, refusal + b" ... or another\n",
                                                            f"{shown} ... or another\n"),
                (128, refusal + b"\n.\n\n\n", f"{shown}\n.\n\n\n")):
            with self.subTest(status=status, stderr=stderr), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name))
                wrapper = mimicking_git(fixture.tmp / "wrapper", fixture.env, status, stderr)
                code, out, err = run_script(fixture.script, fixture.env, wrapper)
                message = (f"{source}, so the dry run cannot show that git reads that variable (git check-attr exit "
                           f"{status})")
                self.assertEqual(err, f"{printed}{message}\n", "the run did not print exactly that standard error, "
                                 "as cat -v shows it, and then its message")
                self.assert_stops(code, out, err, message, False)
                self.assert_ends_at(wrapper, attribute_source_check)
                self.assertEqual(temporary_files(fixture.tmp), [],
                                 "the run left the file of its check of GIT_ATTR_SOURCE in TMPDIR")

    def test_the_attribute_source_check_runs_in_the_c_locale(self):
        # The docstring describes this case: the caller's locale, the git wrapper and what the run must do.
        self.run_in_the_c_locale("\n")

    def run_in_the_c_locale(self, ending: str) -> None:
        """The locale case, which the docstring describes, with ending passed to locale_recording_git."""
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            env = {key: value for key, value in fixture.env.items() if key != "LC_ALL"}
            env.update(LANG="C.UTF-8", LANGUAGE="fr")
            log = fixture.tmp / "locales"
            entries = fixture.tmp / "entries"
            wrapper = locale_recording_git(fixture.tmp / "wrapper", env, log, entries, ending)
            code, out, err = run_script(fixture.script, env, wrapper)
            self.assertEqual((code, SUCCESS in out), (0, True), f"exit {code}\n{out}{err}")
            self.assertEqual(lines_of(log) if log.exists() else [], ["C"],
                             "the check of GIT_ATTR_SOURCE did not run once with LC_ALL set to C")
            self.assertEqual(lines_of(entries) if entries.exists() else [], ["show"],
                             "the file of the check of GIT_ATTR_SOURCE was still in TMPDIR when the script read the "
                             "version, or the script did not read it once")
            names = lines_of(wrapper / "names") if (wrapper / "names").exists() else []
            self.assertEqual(len(names), 1, f"TMPDIR did not hold 1 entry that mktemp names, the file of the check, "
                             f"while the check ran: {names}")
            self.assertEqual(temporary_files(fixture.tmp), names,
                             "the run removed the file made later under the name of the file of its check of "
                             "GIT_ATTR_SOURCE, or left that file or its worktree in TMPDIR")
            self.assertTrue(holds_exactly(fixture.tmp / names[0], b"later\n"),
                            "the file made later under the name of the file of the check was changed")

    def test_an_info_attributes_file_that_cannot_be_read_fails(self):
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            (fixture.main / ".git" / "info" / "attributes").mkdir()
            wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env)
            code, out, err = run_script(fixture.script, fixture.env, wrapper)
            self.assert_stops(code, out, err,
                              "release-dry-run: could not read the filter drivers that .git/info/attributes names",
                              False)
            self.assert_ends_at(wrapper, lambda event: event.startswith("python3 ")
                                and event.endswith(" .git/info/attributes"))

    def test_a_git_that_ignores_the_attribute_source_fails(self):
        # The docstring paragraph of the fail-closed cases describes the git wrapper of this case.
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            wrapper = ignoring_git(fixture.tmp / "ignoring", fixture.env)
            code, out, err = run_script(fixture.script, fixture.env, wrapper)
            self.assert_stops(code, out, err, "release-dry-run: git ignores GIT_ATTR_SOURCE", False)
            self.assert_ends_at(wrapper, attribute_source_check)
            self.assertEqual(temporary_files(fixture.tmp), [],
                             "the run left the file of its check of GIT_ATTR_SOURCE in TMPDIR")

    def test_a_tool_of_the_attribute_source_check_that_fails_fails(self):
        # The docstring paragraph of the fail-closed cases describes the stand-ins of this case and what
        # each run must do. (the tool that a stand-in replaces, the stand-in's commands, the message that
        # must end the run, whether the check's git call runs, whether the run must leave no entry that
        # mktemp names in TMPDIR)
        compare = ("release-dry-run: could not compare the standard error of the check of GIT_ATTR_SOURCE with "
                   "git's message (cmp exit 2)")
        for tool, commands, message, checked, clean in (
                ("mktemp", "exit 1\n", "release-dry-run: could not make a temporary file for the standard error of "
                 "the check of GIT_ATTR_SOURCE", False, True),
                ("mktemp", "printf '%s\\n' \"${TMPDIR}/missing/stderr\"\n", compare, False, True),
                ("cmp", "cat > /dev/null\nexit 2\n", compare, True, True),
                ("cat", "exit 2\n", "release-dry-run: could not read the standard error of the check of "
                 "GIT_ATTR_SOURCE to show it (cat exit 2)", True, True),
                ("cat", "printf 'cat: a.b: a reason.\\n'\nexit 2\n", "release-dry-run: could not read the standard "
                 "error of the check of GIT_ATTR_SOURCE to show it (cat exit 2)", True, True),
                ("cat", "exit 10\n", "release-dry-run: could not read the standard error of the check of "
                 "GIT_ATTR_SOURCE to show it (cat exit 10)", True, True),
                ("cat", "exit 126\n", "release-dry-run: could not read the standard error of the check of "
                 "GIT_ATTR_SOURCE to show it (cat exit 126)", True, True),
                ("cat", "exit 130\n", "release-dry-run: could not read the standard error of the check of "
                 "GIT_ATTR_SOURCE to show it (cat exit 130)", True, True),
                ("rm", "exit 1\n", "release-dry-run: could not remove the temporary file ", True, False)):
            with self.subTest(tool=tool, commands=commands), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name))
                wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env)
                (wrapper / tool).write_text("#!/bin/sh\n" + commands, encoding="utf-8")
                (wrapper / tool).chmod(0o755)
                code, out, err = run_script(fixture.script, fixture.env, wrapper)
                self.assert_stops(code, out, err, message, False)
                self.assertEqual(any(attribute_source_check(event) for event in events(wrapper)), checked,
                                 f"the check's git call {'did not run' if checked else 'ran'}: {events(wrapper)}")
                self.assert_ends_at(wrapper, attribute_source_check if checked else nth_call("hash-object", 1))
                if clean:
                    self.assertEqual(temporary_files(fixture.tmp), [],
                                     "the run left the file of its check of GIT_ATTR_SOURCE in TMPDIR")

    def test_a_write_of_the_attribute_source_check_that_fails_fails(self):
        # The docstring describes this case: the function imported in place of bash's printf, the 2 writes
        # that it refuses and what each run must do. (the pattern of the first argument of the call
        # refused, the number of the call with such a first argument that is refused, counted from 1, the
        # message that must end the run)
        writes = (
            (shlex.quote("fatal: bad --attr-source or GIT_ATTR_SOURCE\\n"), 1,
             "release-dry-run: could not write git's message for cmp to compare with the standard error of the "
             "check of GIT_ATTR_SOURCE (printf exit 3)"),
            ("'.'*", 2, "release-dry-run: could not write the mark that ends what cat read of the standard error of "
             "the check of GIT_ATTR_SOURCE (printf exit 3)"),
        )
        for pattern, nth, message in writes:
            with self.subTest(pattern=pattern, nth=nth), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name))
                wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env)
                count = shlex.quote(str(wrapper / "matches"))
                record = wrapper / "refused-writes"
                env = dict(fixture.env)
                env["BASH_FUNC_printf%%"] = (
                    f"() {{ case \"${{1-}}\" in {pattern})\n"
                    f"builtin printf x >> {count}\n"
                    f"if [ \"$(wc -c < {count})\" -eq {nth} ]; then\n"
                    f"builtin printf 'printf refused\\n' >> {shlex.quote(str(record))}\n"
                    "return 3\nfi ;;\nesac\nbuiltin printf \"$@\"\n}")
                code, out, err = run_script(fixture.script, env, wrapper)
                self.assertEqual(last_line(err), message, f"the run did not end with {message!r}\n{err}")
                self.assert_stops(code, out, err, message, False)
                self.assertNotIn("(cat exit ", err)
                self.assertNotIn("(cmp exit ", err)
                self.assertNotIn("git did not refuse", err)
                self.assertEqual(lines_of(record) if record.exists() else [],
                                 ["printf refused"], "the function did not refuse that write once")
                self.assert_ends_at(wrapper, attribute_source_check)
                self.assertEqual(temporary_files(fixture.tmp), [],
                                 "the run left the file of its check of GIT_ATTR_SOURCE in TMPDIR")

    def test_a_dirname_that_fails_fails(self):
        # The docstring describes this case: the dirname stand-in and what the run must do.
        real = shutil.which("dirname", path=os.environ.get("PATH", os.defpath))
        self.assertIsNotNone(real, "no dirname on PATH")
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env)
            recording_stand_in(wrapper, "dirname", f"{shlex.quote(real)} \"$@\" || exit 3\nexit 2\n")
            code, out, err = run_script(fixture.script, fixture.env, wrapper)
            message = "release-dry-run: could not find the folder that holds the script"
            self.assert_stops(code, out, err, message, False)
            self.assertEqual(last_line(err), message, f"the run did not end with exactly that message\n{err}")
            self.assertEqual(events(wrapper), [f"dirname {fixture.script}"],
                             "the run did not stop at its first run of dirname, before any git call")

    def test_an_exit_cleanup_that_cannot_unregister_the_worktree_fails(self):
        # The docstring describes this case: the git wrapper, the 3 states of the run, the 3 writes of the
        # cleanup's message in each state, in the order of these loops, and what each run must do.
        for cut_status in (None, 2, 143):
            for write in ("made", "refused", "broken"):
                with self.subTest(cut_status=cut_status, write=write), tempfile.TemporaryDirectory() as name:
                    fixture = Fixture(Path(name))
                    wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env, "remove")
                    if cut_status is not None:
                        recording_stand_in(wrapper, "cut",
                                           f"printf 'cut: the stand-in cannot read it\\n' >&2\nexit {cut_status}\n")
                    env = dict(fixture.env)
                    refused_writes = wrapper / "refused-writes"
                    broken = broken_pipe() if write == "broken" else None
                    try:
                        if write != "made":
                            env["BASH_FUNC_printf%%"] = failing_printf(
                                "%s", "release-dry-run: the exit cleanup could not ", refused_writes, broken)
                        code, out, err = run_script(fixture.script, env, wrapper, () if broken is None else (broken,))
                    finally:
                        if broken is not None:
                            os.close(broken)
                    self.assertEqual(sum("remove" in call.split() for call in git_log(wrapper)), 1,
                                     "the exit cleanup did not run git worktree remove once")
                    self.assertEqual((code, printed_success(out)) if cut_status else (code, SUCCESS in out),
                                     (cut_status, False) if cut_status else (1, True),
                                     f"exit {code}\n{out}{err}")
                    if cut_status:
                        self.assertIn("cut: the stand-in cannot read it", err)
                    listed = [line.split(" ", 1)[1] for line in
                              fixture.git("worktree", "list", "--porcelain").splitlines() if line.startswith("worktree ")]
                    known = (os.path.realpath(fixture.main), os.path.realpath(fixture.other))
                    left = [path for path in listed if os.path.realpath(path) not in known]
                    self.assertEqual(len(left), 1, f"the run did not leave the registration of its worktree: {listed}")
                    self.assertEqual(lines_of(refused_writes) if refused_writes.exists()
                                     else [], [] if write == "made" else ["printf refused"],
                                     "the function did not refuse the write of the cleanup's message once")
                    if write != "made":
                        self.assertNotIn(UNREGISTERED, err)
                    else:
                        last = last_line(err)
                        suffix = f" from {fixture.main}"
                        self.assertTrue(last.startswith(UNREGISTERED) and last.endswith(suffix),
                                        f"the run did not end with the cleanup's message\n{err}")
                        self.assertEqual(os.path.realpath(last[len(UNREGISTERED):-len(suffix)]),
                                         os.path.realpath(left[0]),
                                         "the cleanup's message does not name the worktree whose registration is left")
                    self.assert_ends_at(wrapper, (lambda event: event.startswith("cut ")) if cut_status
                                        else nth_call("remove", 1))

    def test_a_check_whose_message_cannot_be_written_still_exits_1(self):
        # The docstring describes this case: the check that fails in each run, the write of the function
        # imported in place of bash's printf and what the run must still do. (what fails, the argument that
        # the git wrapper refuses, or None, the form and the start of the text of that write, the start of
        # the last line of the run, whether the run reaches the version line)
        checks = (
            ("fail", "--get-regexp", "release-dry-run: %s\\n", "could not list the filter drivers ",
             "wrapper: refused --get-regexp", False),
            ("snapshot", "refs/tags", "%s\\n", "wrapper: refused refs/tags",
             "release-dry-run: could not list the tags and notes of ", False),
            ("leak check", "--contains", "%s\\n", "wrapper: refused --contains",
             "release-dry-run: could not list the refs of ", True),
            ("warning", None, "%s", "warning: ignoring ref with broken name ",
             "release-dry-run: git wrote other text than the listing of the refs of ", True),
            ("attribute source", None, "%s\\n", "mimic: another message",
             "release-dry-run: git did not refuse a GIT_ATTR_SOURCE that names no tree ", False),
            ("probe", None, "%s\\n", "python3: the probe fails",
             "release-dry-run: tools/skill-release-date.py is unavailable or broken (probe exit 2)", True),
        )
        real_python = shutil.which("python3", path=os.environ.get("PATH", os.defpath))
        self.assertIsNotNone(real_python, "no python3 on PATH")
        for check, refused, form, start, last, reached_version in checks:
            writes = ("refused", "broken") + (("refused with set -e kept",) if check == "snapshot" else ())
            for write in writes:
                with self.subTest(check=check, write=write), tempfile.TemporaryDirectory() as name:
                    fixture = Fixture(Path(name))
                    folder = fixture.tmp / "wrapper"
                    if check == "attribute source":
                        wrapper = mimicking_git(folder, fixture.env, 128, b"mimic: another message\n")
                    else:
                        wrapper = refusing_git(folder, fixture.env, refused)
                    if check == "warning":
                        head = fixture.git("rev-parse", "HEAD").strip()
                        (fixture.main / ".git" / "refs" / "heads" / "bad..name").write_text(head + "\n", encoding="ascii")
                    if check == "probe":
                        (wrapper / "python3").write_text(
                            "#!/bin/sh\n"
                            f"printf 'python3 %s\\n' \"$*\" >> {shlex.quote(str(wrapper / 'events'))}\n"
                            "case \"$*\" in *'skill-release-date-client.py baseline'*)\n"
                            "  printf 'python3: the probe fails\\n' >&2\n  exit 2 ;;\nesac\n"
                            f"exec {shlex.quote(real_python)} \"$@\"\n", encoding="utf-8")
                    record = fixture.tmp / "refused-writes"
                    broken = broken_pipe() if write == "broken" else None
                    try:
                        env = dict(fixture.env, **{"BASH_FUNC_printf%%": failing_printf(form, start, record, broken)})
                        if write == "refused with set -e kept":
                            startup = fixture.tmp / "startup"
                            startup.write_text("shopt -s inherit_errexit\n", encoding="utf-8")
                            env["BASH_ENV"] = str(startup)
                        code, out, err = run_script(fixture.script, env, wrapper, () if broken is None else (broken,))
                    finally:
                        if broken is not None:
                            os.close(broken)
                    self.assertEqual((code, printed_success(out)), (1, False), f"exit {code}\n{out}{err}")
                    self.assertTrue(last_line(err).startswith(last), f"the run did not end with {last!r}\n{err}")
                    self.assertNotIn(start, err, "the text whose write the function refused is on standard error")
                    self.assertEqual(VERSION_LINE in out, reached_version, f"{out}{err}")
                    self.assertEqual(lines_of(record) if record.exists() else [],
                                     ["printf refused"], "the function did not refuse that write once")

    def test_a_worktree_add_that_fails_unregisters_nothing(self):
        # The docstring describes this case: the git wrapper and what the run must do.
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env, "--detach")
            code, out, err = run_script(fixture.script, fixture.env, wrapper)
            self.assertEqual((code, printed_success(out)), (128, False), f"exit {code}\n{out}{err}")
            self.assertIn(VERSION_LINE, out)
            self.assertEqual(last_line(err), "wrapper: refused --detach", f"the run did not end at that refusal\n{err}")
            self.assertNotIn(UNREGISTERED, err)
            self.assertEqual([call for call in git_log(wrapper) if "remove" in call.split()], [],
                             "the exit cleanup ran git worktree remove for a worktree that git worktree add did not add")
            listed = [line.split(" ", 1)[1] for line in fixture.git("worktree", "list", "--porcelain").splitlines()
                      if line.startswith("worktree ")]
            known = (os.path.realpath(fixture.main), os.path.realpath(fixture.other))
            self.assertEqual([path for path in listed if os.path.realpath(path) not in known], [],
                             f"a worktree other than those of the fixture is registered: {listed}")
            self.assertEqual(temporary_files(fixture.tmp), [], "the run left the folder of its worktree in TMPDIR")
            self.assert_ends_at(wrapper, nth_call("--detach", 1))

    def test_a_command_that_fails_outside_the_checks_ends_the_run_with_its_status(self):
        # The docstring describes this case: the cut stand-in, what the run must do and the paragraph of
        # exit codes that the header must hold.
        last = paragraphs(header_text(DRY_RUN.read_text(encoding="utf-8")))[-1]
        self.assertEqual(last, EXIT_CODES, f"the last paragraph of the header is not that of the exit codes, "
                         f"{EXIT_CODES!r}, but {last!r}")
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env)
            recording_stand_in(wrapper, "cut", "printf 'cut: the stand-in cannot read it\\n' >&2\nexit 2\n")
            code, out, err = run_script(fixture.script, fixture.env, wrapper)
            self.assertEqual((code, printed_success(out)), (2, False), f"exit {code}\n{out}{err}")
            self.assertIn(VERSION_LINE, out)
            self.assertEqual(last_line(err), "cut: the stand-in cannot read it",
                             f"the run did not end at the failing cut\n{err}")
            self.assert_ends_at(wrapper, lambda event: event.startswith("cut "))

    def test_a_grep_that_cannot_search_for_an_absent_text_fails(self):
        # The docstring describes this case; ABSENT_SEARCHES gives the fields of each search.
        real = shutil.which("grep", path=os.environ.get("PATH", os.defpath))
        self.assertIsNotNone(real, "no grep on PATH")
        for text, _, path, _ in ABSENT_SEARCHES:
            with self.subTest(text=text, path=path), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name))
                wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env)
                (wrapper / "grep").write_text(
                    "#!/bin/sh\n"
                    f"printf 'grep %s\\n' \"$*\" >> {shlex.quote(str(wrapper / 'events'))}\n"
                    "text=no\n"
                    "file=no\n"
                    "for arg in \"$@\"; do\n"
                    f"  if [ \"${{arg}}\" = {shlex.quote(text)} ]; then text=yes; fi\n"
                    f"  if [ \"${{arg}}\" = {shlex.quote(path)} ]; then file=yes; fi\n"
                    "done\n"
                    "if [ \"${text}\" = yes ] && [ \"${file}\" = yes ]; then\n"
                    f"  printf 'grep: %s: the stand-in cannot read it\\n' {shlex.quote(path)} >&2\n"
                    "  exit 2\n"
                    "fi\n"
                    f"exec {shlex.quote(real)} \"$@\"\n", encoding="utf-8")
                (wrapper / "grep").chmod(0o755)
                code, out, err = run_script(fixture.script, fixture.env, wrapper)
                self.assertIn(f"grep: {path}: the stand-in cannot read it", err)
                self.assert_stops(code, out, err, f"release-dry-run: could not search {path} for a text that must "
                                  "be absent from it (grep exit 2)", True)
                self.assert_ends_at(wrapper, lambda event: event.startswith("grep ")
                                    and event.endswith(f" {text} {path}"))

    def test_a_text_that_must_be_absent_and_is_found_fails(self):
        # The docstring describes this case; ABSENT_SEARCHES gives the fields of each search.
        real = shutil.which("grep", path=os.environ.get("PATH", os.defpath))
        self.assertIsNotNone(real, "no grep on PATH")
        for text, planted, path, message in ABSENT_SEARCHES:
            with self.subTest(text=text, path=path), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name))
                wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env)
                planted_in = wrapper / "planted"
                (wrapper / "grep").write_text(
                    "#!/bin/sh\n"
                    f"printf 'grep %s\\n' \"$*\" >> {shlex.quote(str(wrapper / 'events'))}\n"
                    "text=no\n"
                    "file=no\n"
                    "for arg in \"$@\"; do\n"
                    f"  if [ \"${{arg}}\" = {shlex.quote(text)} ]; then text=yes; fi\n"
                    f"  if [ \"${{arg}}\" = {shlex.quote(path)} ]; then file=yes; fi\n"
                    "done\n"
                    "if [ \"${text}\" = yes ] && [ \"${file}\" = yes ]; then\n"
                    f"  printf '\\n%s\\n' {shlex.quote(planted)} >> {shlex.quote(path)} || exit 3\n"
                    f"  printf '%s\\n' {shlex.quote(path)} >> {shlex.quote(str(planted_in))}\n"
                    "fi\n"
                    f"exec {shlex.quote(real)} \"$@\"\n", encoding="utf-8")
                (wrapper / "grep").chmod(0o755)
                code, out, err = run_script(fixture.script, fixture.env, wrapper)
                self.assertEqual(lines_of(planted_in) if planted_in.exists() else [],
                                 [path], "the stand-in did not plant the text in that file once")
                self.assert_stops(code, out, err, f"release-dry-run: {message}", True)
                self.assertEqual(last_line(err), f"release-dry-run: {message}",
                                 f"the run did not end with exactly the message of that search\n{err}")
                self.assert_ends_at(wrapper, lambda event: event.startswith("grep ")
                                    and event.endswith(f" {text} {path}"))

    def test_a_text_that_must_be_present_and_is_missing_fails(self):
        # The docstring describes this case: the grep stand-in and what each run must do.
        real = shutil.which("grep", path=os.environ.get("PATH", os.defpath))
        self.assertIsNotNone(real, "no grep on PATH")
        for text, path in PRESENT_SEARCHES:
            with self.subTest(text=text, path=path), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name))
                wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env)
                removed_from = wrapper / "removed"
                left = shlex.quote(str(wrapper / "left"))
                (wrapper / "grep").write_text(
                    "#!/bin/sh\n"
                    f"printf 'grep %s\\n' \"$*\" >> {shlex.quote(str(wrapper / 'events'))}\n"
                    f"if [ \"$#\" -eq 3 ] && [ \"$1\" = -q ] && [ \"$2\" = {shlex.quote(text)} ] "
                    f"&& [ \"$3\" = {shlex.quote(path)} ]; then\n"
                    f"  {shlex.quote(real)} -q -e \"$2\" \"$3\" || exit 3\n"
                    f"  {shlex.quote(real)} -v -e \"$2\" \"$3\" > {left} || [ \"$?\" -eq 1 ] || exit 3\n"
                    f"  cat {left} > \"$3\" || exit 3\n"
                    f"  if {shlex.quote(real)} -q -e \"$2\" \"$3\"; then exit 3; fi\n"
                    f"  printf '%s\\n' \"$3\" >> {shlex.quote(str(removed_from))}\n"
                    "fi\n"
                    f"exec {shlex.quote(real)} \"$@\"\n", encoding="utf-8")
                (wrapper / "grep").chmod(0o755)
                code, out, err = run_script(fixture.script, fixture.env, wrapper)
                self.assertEqual(lines_of(removed_from) if removed_from.exists() else [],
                                 [path], "the stand-in did not remove the text from that file once")
                message = f"release-dry-run: expected {path} to contain: {text}"
                self.assert_stops(code, out, err, message, True)
                self.assertEqual(last_line(err), message,
                                 f"the run did not end with exactly the message of that search\n{err}")
                self.assert_ends_at(wrapper, lambda event: event == f"grep -q {text} {path}")

    def test_a_grep_that_cannot_search_for_a_present_text_fails(self):
        # The docstring describes this case: the grep stand-in and what each run must do.
        real = shutil.which("grep", path=os.environ.get("PATH", os.defpath))
        self.assertIsNotNone(real, "no grep on PATH")
        for text, path in PRESENT_SEARCHES:
            with self.subTest(text=text, path=path), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name))
                wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env)
                (wrapper / "grep").write_text(
                    "#!/bin/sh\n"
                    f"printf 'grep %s\\n' \"$*\" >> {shlex.quote(str(wrapper / 'events'))}\n"
                    f"if [ \"$#\" -eq 3 ] && [ \"$1\" = -q ] && [ \"$2\" = {shlex.quote(text)} ] "
                    f"&& [ \"$3\" = {shlex.quote(path)} ]; then\n"
                    "  printf 'grep: %s: the stand-in cannot read it\\n' \"$3\" >&2\n"
                    "  exit 2\n"
                    "fi\n"
                    f"exec {shlex.quote(real)} \"$@\"\n", encoding="utf-8")
                (wrapper / "grep").chmod(0o755)
                code, out, err = run_script(fixture.script, fixture.env, wrapper)
                self.assertIn(f"grep: {path}: the stand-in cannot read it", err)
                message = f"release-dry-run: expected {path} to contain: {text}"
                self.assert_stops(code, out, err, message, True)
                self.assertEqual(last_line(err), message,
                                 f"the run did not end with exactly the message of that search\n{err}")
                self.assert_ends_at(wrapper, lambda event: event == f"grep -q {text} {path}")

    def test_a_sitemap_entry_that_is_missing_or_not_stamped_fails(self):
        # The docstring describes this case: the 6 searches of site/sitemap.xml, the grep stand-in and what
        # each run must do.
        real = shutil.which("grep", path=os.environ.get("PATH", os.defpath))
        self.assertIsNotNone(real, "no grep on PATH")
        pages = ("install", "verify", "for-ai")

        def sitemap(dates: dict) -> str:
            return "".join(f"<loc>https://cleanlanguage.ai/{page}/</loc>\n<lastmod>{dates[page]}</lastmod>\n"
                           for page in pages if page in dates)
        stamped = sitemap({page: DRY_DATE for page in pages})
        lastmod = f"grep -q <lastmod>{DRY_DATE}</lastmod>"
        for page in pages:
            for part in ("entry", "lastmod"):
                with self.subTest(page=page, part=part), tempfile.TemporaryDirectory() as name:
                    fixture = Fixture(Path(name))
                    wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env)
                    loc = f"<loc>https://cleanlanguage.ai/{page}/</loc>"
                    dates = {other: DRY_DATE for other in pages if other != page}
                    if part == "lastmod":
                        dates[page] = "2020-01-01"
                    (wrapper / "stamped").write_text(stamped, encoding="utf-8")
                    (wrapper / "changed").write_text(sitemap(dates), encoding="utf-8")
                    changed_in = wrapper / "changed-in"
                    (wrapper / "grep").write_text(
                        "#!/bin/sh\n"
                        f"printf 'grep %s\\n' \"$*\" >> {shlex.quote(str(wrapper / 'events'))}\n"
                        f"if [ \"$#\" -eq 3 ] && [ \"$1\" = -A1 ] && [ \"$2\" = {shlex.quote(loc)} ] "
                        "&& [ \"$3\" = site/sitemap.xml ]; then\n"
                        f"  cmp -s {shlex.quote(str(wrapper / 'stamped'))} \"$3\" || exit 3\n"
                        f"  cat {shlex.quote(str(wrapper / 'changed'))} > \"$3\" || exit 3\n"
                        f"  printf '%s\\n' \"$3\" >> {shlex.quote(str(changed_in))}\n"
                        "fi\n"
                        f"exec {shlex.quote(real)} \"$@\"\n", encoding="utf-8")
                    (wrapper / "grep").chmod(0o755)
                    code, out, err = run_script(fixture.script, fixture.env, wrapper)
                    self.assertEqual(lines_of(changed_in) if changed_in.exists() else [],
                                     ["site/sitemap.xml"], "the stand-in did not rewrite the stamped sitemap once")
                    message = f"release-dry-run: the sitemap lastmod for /{page}/ was not stamped to {DRY_DATE}"
                    self.assert_stops(code, out, err, message, True)
                    self.assertEqual(last_line(err), message,
                                     f"the run did not end with exactly the message of that page\n{err}")
                    read = [False]

                    def failing(event: str) -> bool:
                        if read[0]:
                            return event == lastmod
                        read[0] = event == f"grep -A1 {loc} site/sitemap.xml"
                        return read[0] and part == "entry"
                    self.assert_ends_at(wrapper, failing)

    def test_a_grep_that_cannot_read_the_sitemap_fails(self):
        # The docstring describes this case: the grep stand-in and what each run must do.
        real = shutil.which("grep", path=os.environ.get("PATH", os.defpath))
        self.assertIsNotNone(real, "no grep on PATH")
        for page in ("install", "verify", "for-ai"):
            for status in (2, 5):
                with self.subTest(page=page, status=status), tempfile.TemporaryDirectory() as name:
                    fixture = Fixture(Path(name))
                    wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env)
                    read = f"-A1 <loc>https://cleanlanguage.ai/{page}/</loc> site/sitemap.xml"
                    recording_stand_in(wrapper, "grep",
                                       f"if [ \"$*\" = {shlex.quote(read)} ]; then\n  exit {status}\nfi\n"
                                       f"exec {shlex.quote(real)} \"$@\"\n")
                    code, out, err = run_script(fixture.script, fixture.env, wrapper)
                    message = (f"release-dry-run: could not search site/sitemap.xml for the lastmod of /{page}/ "
                               f"(grep exit {status})")
                    self.assert_stops(code, out, err, message, True)
                    self.assertEqual(last_line(err), message,
                                     f"the run did not end with exactly the message of that page\n{err}")
                    self.assert_ends_at(wrapper, lambda event: event == f"grep {read}")

    def test_a_manifest_whose_stat_fails_fails(self):
        # The docstring describes this case: the python3 stand-in and what the run must do.
        manifest = "cleanlanguage/.claude-plugin/plugin.json"
        stamp = f"-I - {SCRIPT_VALUES['dry_version']}"
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env)
            real = shutil.which("python3", path=fixture.env["PATH"])
            self.assertIsNotNone(real, "no python3 on PATH")
            linked_in = wrapper / "linked-in"
            recording_stand_in(
                wrapper, "python3",
                f"if [ \"$*\" = {shlex.quote(stamp)} ]; then\n"
                f"  ln -sf plugin.json {manifest} || exit 3\n"
                f"  pwd >> {shlex.quote(str(linked_in))}\n"
                "fi\n"
                f"exec {shlex.quote(real)} \"$@\"\n")
            code, out, err = run_script(fixture.script, fixture.env, wrapper)
            self.assertEqual(len(lines_of(linked_in)) if linked_in.exists() else 0, 1,
                             "the stand-in did not make the manifest a symbolic link to itself once")
            self.assert_stops(code, out, err, "OSError: [Errno ", True)
            self.assertTrue(last_line(err).endswith(f": {manifest!r}"),
                            f"the run did not end with Python's message that names the manifest\n{err}")
            self.assert_ends_at(wrapper, lambda event: event == f"python3 {stamp}")

    def test_a_manifest_that_stat_does_not_find_is_skipped(self):
        # The docstring describes this case: the 2 states, the python3 stand-in and what each run must do.
        folder = "cleanlanguage/.claude-plugin"
        manifest = f"{folder}/plugin.json"
        stamp = f"-I - {SCRIPT_VALUES['dry_version']}"
        for state, change in (("absent", f"rm -f {manifest}"),
                              ("its folder is a file", f"rm -f {manifest} && rmdir {folder} && : > {folder}")):
            with self.subTest(state=state), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name))
                wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env)
                real = shutil.which("python3", path=fixture.env["PATH"])
                self.assertIsNotNone(real, "no python3 on PATH")
                changed_in = wrapper / "changed-in"
                recording_stand_in(
                    wrapper, "python3",
                    f"if [ \"$*\" = {shlex.quote(stamp)} ]; then\n"
                    f"  {{ {change}; }} || exit 3\n"
                    f"  pwd >> {shlex.quote(str(changed_in))}\n"
                    "fi\n"
                    f"exec {shlex.quote(real)} \"$@\"\n")
                code, out, err = run_script(fixture.script, fixture.env, wrapper)
                self.assertEqual(len(lines_of(changed_in)) if changed_in.exists() else 0, 1,
                                 "the stand-in did not change the manifest once")
                self.assertEqual((code, printed_success(out)), (0, True), f"exit {code}\n{out}{err}")
                read = [event for event in events(wrapper)
                        if event.startswith("python3 ") and f" {manifest} " in event]
                self.assertEqual(read, [], "the run read the version of a manifest that it must skip")

    def test_a_manifest_in_a_folder_that_cannot_be_searched_fails(self):
        # The docstring describes this case: its own stat, the python3 stand-in and what the run must do.
        folder = "cleanlanguage/.claude-plugin"
        manifest = f"{folder}/plugin.json"
        stamp = f"-I - {SCRIPT_VALUES['dry_version']}"
        with tempfile.TemporaryDirectory() as name:
            closed = Path(name) / "closed"
            closed.mkdir()
            closed.chmod(0)
            try:
                (closed / "entry").stat()
            except PermissionError:
                pass
            except FileNotFoundError:
                self.skipTest("this user can search a folder of mode 000, as root usually can, so the case "
                              "cannot make the stat of the manifest fail")
            finally:
                closed.rmdir()
            fixture = Fixture(Path(name))
            wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env)
            real = shutil.which("python3", path=fixture.env["PATH"])
            self.assertIsNotNone(real, "no python3 on PATH")
            closed_in = wrapper / "closed-in"
            recording_stand_in(
                wrapper, "python3",
                f"if [ \"$*\" = {shlex.quote(stamp)} ]; then\n"
                f"  chmod 000 {folder} || exit 3\n"
                f"  pwd >> {shlex.quote(str(closed_in))}\n"
                f"  {shlex.quote(real)} \"$@\"\n"
                "  status=$?\n"
                f"  chmod 700 {folder} || exit 3\n"
                "  exit \"${status}\"\n"
                "fi\n"
                f"exec {shlex.quote(real)} \"$@\"\n")
            code, out, err = run_script(fixture.script, fixture.env, wrapper)
            self.assertEqual(len(lines_of(closed_in)) if closed_in.exists() else 0, 1,
                             "the stand-in did not close the folder of the manifest once")
            self.assert_stops(code, out, err, "PermissionError: [Errno ", True)
            self.assertTrue(last_line(err).endswith(f": {manifest!r}"),
                            f"the run did not end with Python's message that names the manifest\n{err}")
            self.assert_ends_at(wrapper, lambda event: event == f"python3 {stamp}")

    def test_a_pre_tag_placeholder_state_that_fails_its_gate_fails(self):
        # The docstring describes this case: the grep stand-in fails the placeholder-state step's
        # read of the zero placeholder, the run must stop with that step's message, and a script
        # without the step, whose run then succeeds, fails this case.
        real = shutil.which("grep", path=os.environ.get("PATH", os.defpath))
        self.assertIsNotNone(real, "no grep on PATH")
        text = '"checksum": "' + "0" * 64 + '"'
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env)
            (wrapper / "grep").write_text(
                "#!/bin/sh\n"
                f"printf 'grep %s\\n' \"$*\" >> {shlex.quote(str(wrapper / 'events'))}\n"
                f"if [ \"$#\" -eq 3 ] && [ \"$1\" = -q ] && [ \"$2\" = {shlex.quote(text)} ] "
                "&& [ \"$3\" = site-src/release.json ]; then\n"
                "  exit 1\n"
                "fi\n"
                f"exec {shlex.quote(real)} \"$@\"\n", encoding="utf-8")
            (wrapper / "grep").chmod(0o755)
            code, out, err = run_script(fixture.script, fixture.env, wrapper)
            self.assert_stops(code, out, err,
                              "release-dry-run: a gate refused the pre-tag placeholder state (exit 1)", True)
            self.assert_ends_at(wrapper, lambda event: event == f"grep -q {text} site-src/release.json")

    def test_a_gate_that_refuses_the_pre_tag_placeholder_state_fails(self):
        # The docstring describes this case: PRETAG_GATES gives the 6 gates, the python3 stand-in refuses
        # the gate that the run names in the throwaway copy alone, and the grep stand-in records the read
        # of the zero placeholder.
        real_grep = shutil.which("grep", path=os.environ.get("PATH", os.defpath))
        self.assertIsNotNone(real_grep, "no grep on PATH")
        placeholder = 'grep -q "checksum": "' + "0" * 64 + '" site-src/release.json'
        message = ("release-dry-run: a gate refused the pre-tag placeholder state (exit 7), which a version-bump "
                   "pull request ships")
        self.assertEqual(len(set(PRETAG_GATES)), 6)
        for gate in PRETAG_GATES:
            with self.subTest(gate=gate), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name))
                wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env)
                real_python = shutil.which("python3", path=fixture.env["PATH"])
                self.assertIsNotNone(real_python, "no python3 on PATH")
                refused_in = wrapper / "refused-in"
                recording_stand_in(wrapper, "grep", f"exec {shlex.quote(real_grep)} \"$@\"\n")
                recording_stand_in(
                    wrapper, "python3",
                    f"if [ \"$*\" = {shlex.quote('-I ' + gate)} ]; then\n"
                    "  case \"$(pwd)\" in\n"
                    "    */tree)\n"
                    f"      pwd >> {shlex.quote(str(refused_in))}\n"
                    "      exit 7 ;;\n"
                    "  esac\n"
                    "fi\n"
                    f"exec {shlex.quote(real_python)} \"$@\"\n")
                code, out, err = run_script(fixture.script, fixture.env, wrapper)
                folders = lines_of(refused_in) if refused_in.exists() else []
                self.assertEqual([Path(folder).name for folder in folders], ["tree"],
                                 "the stand-in did not refuse that gate once, in the throwaway copy")
                self.assert_stops(code, out, err, message, True)
                self.assertEqual(last_line(err), message,
                                 f"the run did not end with exactly the message of the placeholder step\n{err}")
                recorded = events(wrapper)
                self.assertIn(placeholder, recorded, "the run did not record the read of the zero placeholder")
                self.assertLess(recorded.index(placeholder), recorded.index(f"python3 -I {gate}"),
                                "the gate ran before the read of the zero placeholder")
                self.assert_ends_at(wrapper, lambda event: event == f"python3 -I {gate}")

    def test_a_moved_page_line_that_is_missing_fails(self):
        # The docstring describes this case: MOVED_LINES gives the 16 lines, and the grep stand-in removes
        # the line that the run names just before the search for it.
        real = shutil.which("grep", path=os.environ.get("PATH", os.defpath))
        self.assertIsNotNone(real, "no grep on PATH")
        self.assertEqual(len(set(MOVED_LINES)), 16)
        for line in MOVED_LINES:
            with self.subTest(line=line), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name))
                wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env)
                removed_from = wrapper / "removed"
                left = shlex.quote(str(wrapper / "left"))
                (wrapper / "grep").write_text(
                    "#!/bin/sh\n"
                    f"printf 'grep %s\\n' \"$*\" >> {shlex.quote(str(wrapper / 'events'))}\n"
                    f"if [ \"$#\" -eq 4 ] && [ \"$1\" = -qxF ] && [ \"$2\" = -- ] && [ \"$3\" = {shlex.quote(line)} ] "
                    "&& [ \"$4\" = site/_redirects ]; then\n"
                    f"  {shlex.quote(real)} -qxF -- \"$3\" \"$4\" || exit 3\n"
                    f"  {shlex.quote(real)} -vxF -- \"$3\" \"$4\" > {left} || [ \"$?\" -eq 1 ] || exit 3\n"
                    f"  cat {left} > \"$4\" || exit 3\n"
                    f"  if {shlex.quote(real)} -qxF -- \"$3\" \"$4\"; then exit 3; fi\n"
                    f"  printf '%s\\n' \"$4\" >> {shlex.quote(str(removed_from))}\n"
                    "fi\n"
                    f"exec {shlex.quote(real)} \"$@\"\n", encoding="utf-8")
                (wrapper / "grep").chmod(0o755)
                code, out, err = run_script(fixture.script, fixture.env, wrapper)
                self.assertEqual(lines_of(removed_from) if removed_from.exists() else [],
                                 ["site/_redirects"], "the stand-in did not remove the line from that file once")
                message = f"release-dry-run: expected site/_redirects to hold the moved-page line: {line}"
                self.assert_stops(code, out, err, message, True)
                self.assertEqual(last_line(err), message,
                                 f"the run did not end with exactly the message of that line\n{err}")
                self.assert_ends_at(wrapper, lambda event: event == f"grep -qxF -- {line} site/_redirects")

    def test_a_hosted_version_that_cannot_be_compared_fails(self):
        # The docstring describes this case: what each of the 6 runs commits, the value that the last 2 plant, and
        # the message each must end with.
        long_version = "0.0.1" + "0" * 18
        long_zip = f"site/downloads/cleanlanguage-plugin-{long_version}.zip"
        pair = [f"site/downloads/cleanlanguage-{family}0.00.1.zip{end}"
                for family in ("", "plugin-") for end in ("", ".sha256")]
        lone = "site/downloads/cleanlanguage-plugin-0.9.0.zip"
        lettered = "site/downloads/cleanlanguage-plugin-v0.8.0.zip"
        later_zip = "site/downloads/cleanlanguage-plugin-1.0.20.zip"
        form = "which is not X.Y.Z in canonical form, each number without a leading zero and of at most 18 digits"
        stops = "so the dry run stops instead of keeping or evicting a file by that version"
        for state, added, removed, version, latch, message in (
                ("a number of 19 digits", [long_zip], [], "1.0.0", None,
                 f"release-dry-run: {long_zip} is hosted under the version {long_version}, {form}, {stops}"),
                ("a leading zero", pair, [lone], "1.0.0", None,
                 f"release-dry-run: {pair[0]} is hosted under the version 0.00.1, {form}, {stops}"),
                ("no digit directly after the prefix", [lettered], [], "1.0.0", None,
                 f"release-dry-run: {lettered} is hosted under a name that starts with cleanlanguage-plugin and is "
                 "not cleanlanguage-plugin-X.Y.Z.zip or cleanlanguage-plugin-X.Y.Z.zip.sha256, so the dry run stops "
                 "instead of keeping or evicting a file by that name"),
                ("the version at HEAD", [], [], "1.00.0", None,
                 "release-dry-run: site/downloads/ hosts the plugin zip of version 0.9.0 without its pair, and "
                 f"SKILL.md at HEAD names version 1.00.0, {form}, so the dry run cannot compare it with 1.0.19 "
                 "and stops instead of evicting this lone zip"),
                ("a lone plugin zip above 1.0.19 that is not due", [later_zip], [], "1.0.0", "1.0.21",
                 "release-dry-run: site/downloads/ hosts the plugin zip of version 1.0.20 without its pair; from "
                 "version 1.0.19 a hosted version is a complete pair, in the pre-tag window as in the published "
                 "state, so the dry run stops instead of evicting it"),
                ("a lone plugin zip above 1.0.19 that is due", [later_zip], [], "1.0.0", "1.0.20",
                 "release-dry-run: site/downloads/ hosts the plugin zip of version 1.0.20 without its pair; from "
                 "version 1.0.20 a hosted version is a complete pair with its flat zip, in the pre-tag window as in "
                 "the published state, so the dry run stops instead of evicting it"),
        ):
            with self.subTest(state=state), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name), flat=latch)
                for path in added:
                    (fixture.main / path).write_text("a hosted file\n", encoding="utf-8")
                for path in removed:
                    (fixture.main / path).unlink()
                skill = fixture.main / "cleanlanguage/skills/cleanlanguage/SKILL.md"
                skill.write_text(skill.read_text(encoding="utf-8").replace("Version: 1.0.0", f"Version: {version}"),
                                 encoding="utf-8")
                fixture.git("add", "-A")
                fixture.git("commit", "-q", "-m", "The hosted files and the version of the run")
                hosted = {path.name: path.read_bytes() for path in (fixture.main / "site/downloads").iterdir()}
                wrapper, case = fixture.tmp / "wrapper", fixture.tmp / "case"
                wrapper.mkdir()
                case.mkdir()
                (wrapper / "git").write_text(VERSION_GIT.format(case=shlex.quote(str(case)),
                                                                real=shlex.quote(real_git(fixture.env))),
                                             encoding="utf-8")
                (wrapper / "git").chmod(0o755)
                code, out, err = run_script(fixture.script, fixture.env, wrapper)
                self.assertEqual((code, "every step, gate, and assertion passed" in out), (1, False),
                                 f"exit {code}\n{out}{err}")
                self.assertEqual(last_line(err), message,
                                 f"the run did not end with exactly the message for that version\n{err}")
                self.assertTrue((case / "downloads").is_dir(),
                                "the stand-in did not copy site/downloads/ at the exit cleanup's git worktree remove")
                self.assertEqual({path.name: path.read_bytes() for path in (case / "downloads").iterdir()}, hosted,
                                 "the run did not leave the hosted files as the commit holds them")


# The 2 functions of step 4 whose calls the call case reads.
CHECKED_FUNCTIONS = ("assert_contains", "assert_lacks")
# A name of 1 of those functions as a whole word, in a line of bash's printing of the script.
NAMED = re.compile(r"\bassert_(?:contains|lacks)\b")
# A here-document operator, which bash prints with its body on the lines after it, ended by a line that
# holds only its delimiter; a here-string operator, <<<, is not one.
HERE_DOCUMENT = re.compile(r"(?<!<)<<(?!<)(-?)\s*\\?(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\2")
# A variable named in braces, the only expansion that the call case writes out.
BRACED = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")
# Any other expansion: a variable not in braces, a special parameter, a command substitution, an
# arithmetic expansion, a quoting of $'...' or $"..." form, or a backtick.
OTHER_EXPANSION = re.compile(r"\$[{(\w'\"@*#?!$-]|`")
# The header of a for loop over a list of words, as bash prints it.
LOOP_HEADER = re.compile(r"for ([A-Za-z_][A-Za-z0-9_]*) in (.*);")
# The characters of a shell operator, which no word of a call that the case reads may be made of.
OPERATOR_CHARACTERS = frozenset("();<>|&")


class UnreadCall(Exception):
    """A text of the script that the call case cannot read as a call that it can write out."""


def canonical_script(script: Path) -> list:
    """The lines of the printing of the script's text that the docstring paragraph of the call case
    describes, each indented 4 spaces for each compound command around it. The read of bash -n that
    comes first keeps the text from ending that function before its end, and the bash that prints it
    must define no other function. Each of the 2 bash processes runs through run_bounded, with the
    environment that environment gives, but with the PATH that that paragraph names."""
    bash = shutil.which("bash", path=os.environ.get("PATH", os.defpath))
    if bash is None:
        raise UnreadCall("no bash on PATH")
    with tempfile.TemporaryDirectory() as name:
        env = dict(environment(Path(name)), PATH=name)
        code, _, err = run_bounded([bash, "--norc", "--noprofile", "-n", str(script)], env, Path(name))
        if code != 0 or err:
            raise UnreadCall(f"bash -n did not read {script} cleanly (exit {code}): {err}")
        program = 'eval "__script_body () {\n$1\n}" || exit 3\ndeclare -F\ndeclare -f __script_body\n'
        code, out, err = run_bounded([bash, "--norc", "--noprofile", "-r", "-c", program, "bash",
                                      script.read_text(encoding="utf-8")], env, Path(name))
    lines = out.splitlines()
    expected_start = ["declare -f __script_body", "__script_body () ", "{ "]
    if code != 0 or err or lines[:3] != expected_start or lines[-1] != "}":
        raise UnreadCall(f"bash did not print {script} as the body of 1 function (exit {code}): "
                         f"{err}{out[:200]}")
    return lines[1:]


def call_words(line: str) -> list:
    """The words of 1 call that bash prints on line, quotes removed, or UnreadCall when the line holds an
    unclosed quote, another command, a redirection or an operator, other than the ; that ends it."""
    lexer = shlex.shlex(line, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        words = list(lexer)
    except ValueError as error:
        raise UnreadCall(f"cannot split {line!r} into words: {error}") from None
    if words and words[-1] == ";":
        words.pop()
    if any(word and set(word) <= OPERATOR_CHARACTERS for word in words):
        raise UnreadCall(f"{line!r} holds an operator or a redirection, not 1 call alone")
    return words


def written_out(word: str, values: dict) -> str:
    """word written out with values, the value of each variable by name, or UnreadCall, as the
    docstring paragraph of the call case states; a variable that values lacks raises UnreadCall too."""
    if OTHER_EXPANSION.search(BRACED.sub("", word)):
        raise UnreadCall(f"the word {word!r} holds an expansion that the call case does not write out")
    missing = [name for name in BRACED.findall(word) if name not in values]
    if missing:
        raise UnreadCall(f"the word {word!r} names {', '.join(missing)}, whose value the call case does not hold")
    return BRACED.sub(lambda match: values[match.group(1)], word)


def script_calls(lines: list) -> dict:
    """{function name: the words that follow it in each of its calls, written out with SCRIPT_VALUES and
    the words of each for loop around the call, in the order in which a run reaches them}, read from
    canonical_script's lines. Each line that names 1 of CHECKED_FUNCTIONS must keep the rule that the
    docstring paragraph of the call case states for such a line, or raises UnreadCall rather than being
    passed over."""
    body = []
    index = 0
    while index < len(lines):
        line = lines[index]
        body.append((index, len(line) - len(line.lstrip(" ")), line.strip()))
        index += 1
        for dash, _, delimiter in HERE_DOCUMENT.findall(line):
            while index < len(lines) and (lines[index].lstrip("\t") if dash else lines[index]) != delimiter:
                index += 1
            if index == len(lines):
                raise UnreadCall(f"the here-document that {delimiter} ends has no end")
            index += 1
    definitions = dict.fromkeys(CHECKED_FUNCTIONS, 0)
    top = []
    loops = {}
    for position, (index, indent, text) in enumerate(body):
        if not NAMED.search(text):
            continue
        words = text.split()
        if len(words) == 3 and words[0] == "function" and words[1] in CHECKED_FUNCTIONS and words[2] == "()":
            definitions[words[1]] += 1
            continue
        if words[0] not in CHECKED_FUNCTIONS or indent < 4 or indent % 4:
            raise UnreadCall(f"line {index + 1} of bash's printing of the script names "
                             f"{NAMED.search(text).group()} other than as a call alone or its definition: {text}")
        children = top
        for header in enclosing_loops(body, position, indent):
            if header not in loops:
                header_text = body[header][2]
                variable, listed = LOOP_HEADER.fullmatch(header_text).groups()
                loop_words = call_words(listed)
                if any(OTHER_EXPANSION.search(word) or set(word) & set("*?[") for word in loop_words):
                    raise UnreadCall(f"the for loop {header_text!r} runs over words that the call case does "
                                     "not write out")
                loops[header] = (variable, loop_words, [])
                children.append(("loop", loops[header]))
            children = loops[header][2]
        children.append(("call", (words[0], call_words(text)[1:])))
    for name, count in definitions.items():
        if count != 1:
            raise UnreadCall(f"bash's printing of the script defines {name} {count} times, not once")
    calls = {name: [] for name in CHECKED_FUNCTIONS}

    def expand(items: list, values: dict) -> None:
        for kind, item in items:
            if kind == "call":
                calls[item[0]].append(tuple(written_out(word, values) for word in item[1]))
            else:
                variable, loop_words, inner = item
                for word in loop_words:
                    expand(inner, dict(values, **{variable: word}))

    expand(top, SCRIPT_VALUES)
    return calls


def enclosing_loops(body: list, position: int, indent: int) -> list:
    """The positions in body of the headers of the for loops around the line at position, outermost
    first, or UnreadCall when any compound command around it is not a for loop over a list of words."""
    headers = []
    while indent > 4:
        before = next((number for number in range(position - 1, -1, -1) if body[number][1] < indent), None)
        if (before is None or before == 0 or body[before][2] != "do" or body[before][1] != indent - 4
                or body[before - 1][1] != indent - 4 or not LOOP_HEADER.fullmatch(body[before - 1][2])):
            raise UnreadCall(f"line {body[position][0] + 1} of bash's printing of the script is inside a "
                             "compound command that is not a for loop over a list of words")
        headers.insert(0, before - 1)
        position, indent = before - 1, indent - 4
    return headers


def unmatched(name: str, list_name: str, calls: list, entries: list, show) -> list:
    """A line for each call of name that has no entry at its place in the list named list_name, and for
    each entry of that list that has no call at its place."""
    problems = []
    matcher = difflib.SequenceMatcher(None, calls, entries, autojunk=False)
    for tag, call_start, call_end, entry_start, entry_end in matcher.get_opcodes():
        if tag == "equal":
            continue
        for number in range(call_start, call_end):
            problems.append(f"call {number + 1} of {name}, {show(calls[number])}, is missing from {list_name}")
        for number in range(entry_start, entry_end):
            problems.append(f"entry {number + 1} of {list_name}, {show(entries[number])}, has no call of {name}")
    return problems


class CallCases(unittest.TestCase):
    def test_the_calls_of_step_4_match_the_lists_of_searches(self):
        # The docstring describes this case: how it reads the calls and how they must match the 2 lists.
        try:
            calls = script_calls(canonical_script(DRY_RUN))
        except UnreadCall as error:
            self.fail(f"the call case cannot read the calls of {DRY_RUN.name}: {error}")
        problems = []
        present = [words for words in calls["assert_contains"] if len(words) != 2]
        absent = [words for words in calls["assert_lacks"] if len(words) < 3]
        problems += [f"a call of assert_contains is given {len(words)} words, not a file and a text: "
                     f"{shlex.join(words)}" for words in present]
        problems += [f"a call of assert_lacks is given {len(words)} words, not a file, a message and a grep "
                     f"argument: {shlex.join(words)}" for words in absent]
        problems += unmatched("assert_contains", "PRESENT_SEARCHES",
                              [(words[1], words[0]) for words in calls["assert_contains"] if len(words) == 2],
                              list(PRESENT_SEARCHES), lambda search: f"the text {search[0]!r} in {search[1]}")
        problems += unmatched("assert_lacks", "ABSENT_SEARCHES",
                              [(words[-1], words[0], words[1]) for words in calls["assert_lacks"] if len(words) >= 3],
                              [(text, path, message) for text, _, path, message in ABSENT_SEARCHES],
                              lambda search: f"the text {search[0]!r} in {search[1]}, with the message {search[2]!r}")
        self.assertEqual(problems, [], "the calls of step 4 do not match the lists of its searches:\n"
                         + "\n".join(problems))

    def test_the_call_reader_reads_only_calls_alone(self):
        # (the lines of a script, the calls it holds, or None when the reader must refuse it): the docstring
        # states the forms that the reading must read and those that it must refuse.
        prefix = "assert_contains() { :; }\nassert_lacks() { :; }\n"
        for lines, expected in (
                ("# assert_contains site/a b\n", {"assert_contains": [], "assert_lacks": []}),
                ("assert_contains \\\n  site/a \"${dry_version}\"\n",
                 {"assert_contains": [("site/a", "1.0.1")], "assert_lacks": []}),
                ("for page in a b; do\n  assert_lacks \"${page}\" \"m ${page}\" -F x\ndone\n",
                 {"assert_contains": [], "assert_lacks": [("a", "m a", "-F", "x"), ("b", "m b", "-F", "x")]}),
                ("echo \"assert_contains site/a b\"\n", None),
                ("true && assert_lacks site/a m b\n", None),
                ("if true; then\n  assert_contains site/a b\nfi\n", None),
                ("x=\"$(assert_contains site/a b)\"\n", None),
                ("assert_contains site/a \"${unknown}\"\n", None)):
            with self.subTest(lines=lines), tempfile.TemporaryDirectory() as name:
                script = Path(name) / "script.sh"
                script.write_text(prefix + lines, encoding="utf-8")
                if expected is None:
                    with self.assertRaises(UnreadCall):
                        script_calls(canonical_script(script))
                else:
                    self.assertEqual(script_calls(canonical_script(script)), expected)

    def test_the_call_reader_starts_each_bash_in_a_session_of_its_own(self):
        # The docstring describes this case. A record of a process holds the start_new_session it is
        # given and the session id that the kernel gives it, read before it is reaped, and each process
        # group that run_bounded kills is recorded too.
        real_popen = subprocess.Popen
        real_kill_group = kill_group
        started = []
        killed = []

        def recording_popen(*args, **kwargs):
            proc = real_popen(*args, **kwargs)
            try:
                session = os.getsid(proc.pid)
            except ProcessLookupError:
                session = None
            command = args[0] if args else kwargs["args"]
            started.append((command[0], kwargs.get("start_new_session", False), proc.pid, session))
            return proc

        def recording_kill_group(pgid: int) -> None:
            killed.append(pgid)
            real_kill_group(pgid)

        with mock.patch.object(subprocess, "Popen", recording_popen), \
                mock.patch.object(sys.modules[__name__], "kill_group", recording_kill_group):
            canonical_script(DRY_RUN)
        self.assertEqual(len(started), 2, f"canonical_script started {len(started)} processes, not 2: {started}")
        caller = os.getsid(0)
        for program, new_session, pid, session in started:
            with self.subTest(pid=pid):
                self.assertEqual(Path(program).name, "bash", f"canonical_script started {program}, not bash")
                self.assertIs(new_session, True, f"bash {pid} was started without start_new_session=True")
                self.assertEqual(session, pid, f"bash {pid} does not lead a session of its own (session {session}, "
                                 f"caller's session {caller})")
                self.assertIn(pid, killed, f"the process group of bash {pid} was not killed once it ended")


class SignalCases(unittest.TestCase):
    def test_a_signal_during_the_attribute_source_check_leaves_no_file(self):
        # The docstring describes this case, the first of its signal cases: the signals, when the git
        # wrapper sends them and what each run must do. Each is a signal that a hang-up, an interrupt
        # typed at a terminal or a kill of the job sends.
        for name_of_signal in ("HUP", "INT", "TERM"):
            with self.subTest(signal=name_of_signal), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name))
                entries = fixture.tmp / "entries"
                wrapper = signalling_git(fixture.tmp / "wrapper", fixture.env, name_of_signal, entries)
                code, out, err = run_script(fixture.script, fixture.env, wrapper)
                during = lines_of(entries) if entries.exists() else []
                self.assertEqual(len(during), 1, f"TMPDIR did not hold 1 entry that mktemp names, the file of the "
                                 f"check, while the check ran: {during}")
                self.assertEqual(code, -signal.Signals[f"SIG{name_of_signal}"],
                                 f"the run did not end by {name_of_signal}\n{out}{err}")
                self.assertFalse(printed_success(out))
                self.assertNotIn(VERSION_LINE, out, f"the run went on past the check\n{out}{err}")
                self.assertEqual(temporary_files(fixture.tmp), [],
                                 f"the run left the file of its check of GIT_ATTR_SOURCE in TMPDIR after "
                                 f"{name_of_signal} (exit {code})")

    def test_a_signal_during_the_removal_of_the_file_of_the_check_removes_no_later_file(self):
        # The docstring describes this case, the second of its signal cases: the rm stand-in, the new file
        # that it makes and what the run must do.
        self.end_the_removal_with_term("\n")

    def end_the_removal_with_term(self, ending: str) -> None:
        """The second signal case, which the docstring describes, with ending passed to signalling_rm."""
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            stand_in = signalling_rm(fixture.tmp / "stand-in", fixture.env, "TERM", ending)
            code, out, err = run_script(fixture.script, fixture.env, stand_in)
            self.assertTrue((stand_in / "signalled").exists(), f"the rm stand-in was not run\n{out}{err}")
            self.assertEqual(code, -signal.SIGTERM, f"the run did not end by TERM\n{out}{err}")
            self.assertFalse(printed_success(out))
            self.assertNotIn(VERSION_LINE, out, f"the run went on past the check\n{out}{err}")
            left = temporary_files(fixture.tmp)
            self.assertEqual(len(left), 1, f"the run did not leave in TMPDIR only the file made later: {left}")
            self.assertTrue(holds_exactly(fixture.tmp / left[0], b"later\n"),
                            "the file left in TMPDIR is not the file made later under that name")

    def test_a_signal_ends_the_run_when_the_exit_cleanup_cannot_write_its_message(self):
        # The docstring describes this case, the last of its signal cases: the rm stand-in, the 3 writes of
        # the cleanup's message and what each run must do.
        message = "release-dry-run: the exit cleanup could not remove the temporary file "
        for write in ("made", "refused", "broken"):
            with self.subTest(write=write), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name))
                entries = fixture.tmp / "entries"
                wrapper = signalling_git(fixture.tmp / "wrapper", fixture.env, "TERM", entries)
                (wrapper / "rm").write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
                (wrapper / "rm").chmod(0o755)
                record = fixture.tmp / "refused-writes"
                env = dict(fixture.env)
                broken = broken_pipe() if write == "broken" else None
                try:
                    if write != "made":
                        env["BASH_FUNC_printf%%"] = failing_printf("%s", message, record, broken)
                    code, out, err = run_script(fixture.script, env, wrapper, () if broken is None else (broken,))
                finally:
                    if broken is not None:
                        os.close(broken)
                self.assertEqual(code, -signal.SIGTERM, f"the run did not end by TERM\n{out}{err}")
                self.assertNotIn(VERSION_LINE, out, f"the run went on past the check\n{out}{err}")
                self.assertEqual(len(temporary_files(fixture.tmp)), 1,
                                 f"the run did not leave the file of the check: {temporary_files(fixture.tmp)}")
                self.assertEqual(message in err, write == "made", f"{err}")
                self.assertEqual(lines_of(record) if record.exists() else [],
                                 [] if write == "made" else ["printf refused"],
                                 "the function did not refuse the write of the cleanup's message once")


class ExactFileCases(unittest.TestCase):
    def test_a_file_whose_line_ending_differs_is_not_the_file_made_later(self):
        # The docstring describes this case. (the run of a case, the message of its last check)
        runs = ((FailClosedCases.run_in_the_c_locale,
                 "the file made later under the name of the file of the check was changed"),
                (SignalCases.end_the_removal_with_term,
                 "the file left in TMPDIR is not the file made later under that name"))
        for run, message in runs:
            for ending in ("\r\n", "\r"):
                with self.subTest(run=run.__name__, ending=ending):
                    with self.assertRaises(AssertionError) as caught:
                        run(self, ending)
                    self.assertTrue(str(caught.exception).endswith(message),
                                    f"the run did not fail on its check of the file made later: {caught.exception}")
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "later"
            for data in (b"later\r\n", b"later\r"):
                path.write_bytes(data)
                self.assertFalse(holds_exactly(path, b"later\n"), f"a file of {data!r} was taken for the file made later")
            path.write_bytes(b"later\n")
            self.assertTrue(holds_exactly(path, b"later\n"), "the file made later was not found to hold later")


class ByteCaptureCases(unittest.TestCase):
    def test_a_crlf_or_a_lone_cr_that_a_process_prints_is_kept(self):
        with tempfile.TemporaryDirectory() as name:
            code, out, err = run_bounded(["sh", "-c", "printf 'a\\r\\nb\\r'; printf 'c\\r\\n' >&2"],
                                         environment(Path(name)), Path(name))
            self.assertEqual((code, out, err), (0, "a\r\nb\r", "c\r\n"),
                             "the helper that runs each process did not give exit 0 and the bytes that the process printed")


class PageCheckCases(unittest.TestCase):
    def test_the_check_of_the_pages_refuses_a_page_turned_to_crlf(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            tool = folder / "tools" / "set-release-links.py"
            tool.parent.mkdir()
            tool.write_text(STUB, encoding="utf-8")
            for page in ("site/install", "site/verify", "site/for-ai", "site-src"):
                (folder / page).mkdir(parents=True)
            env = environment(folder)
            values = ["--version", "1.0.1", "--tag", "v1.0.1", "--checksum", "0" * 64, "--date", DRY_DATE]
            for mode in ("--write", "--check"):
                code, out, err = run_bounded(["python3", "-I", str(tool), *values, mode], env, folder)
                self.assertEqual(code, 0, f"the stand-in's set-release-links {mode} exited {code}\n{out}{err}")
            page = folder / "site" / "install" / "index.html"
            page.write_bytes(page.read_bytes().replace(b"\n", b"\r\n"))
            code, out, err = run_bounded(["python3", "-I", str(tool), *values, "--check"], env, folder)
            self.assertEqual(code, 1, f"the stand-in's check exited {code}, not 1, on a page turned to CRLF\n{out}{err}")
            self.assertEqual(last_line(err), "set-release-links: site/install/index.html is out of date",
                             "the last line of the standard error of the stand-in's check is not the message that "
                             f"names the page turned to CRLF as out of date\n{out}{err}")


class SuccessTextCases(unittest.TestCase):
    def test_the_success_message_is_found_whatever_ends_its_line(self):
        text = SUCCESS.rstrip("\n")
        for ending in ("\r\n", "\r", ""):
            with self.subTest(ending=ending):
                self.assertTrue(printed_success(f"release-dry-run: version 1.0.0 at HEAD\n{text}{ending}"),
                                f"the success message ended by {ending!r} was not found")
        self.assertFalse(printed_success("release-dry-run: version 1.0.0 at HEAD\n"),
                         "the success message was found in a text without it")


class LastLineCases(unittest.TestCase):
    def test_the_last_line_refuses_a_message_not_ended_by_exactly_1_lf(self):
        for err, wanted in (("warning\nfailed\r\n", "holds a CR"), ("warning\nfailed\r", "does not end with an LF"),
                            ("warning\nfailed", "does not end with an LF"),
                            ("warning\nfailed\n\n", "ends with more than 1 LF")):
            with self.subTest(err=err):
                with self.assertRaises(AssertionError) as caught:
                    last_line(err)
                self.assertIn(wanted, str(caught.exception))
        self.assertEqual(last_line("warning\nfailed\n"), "failed", "last_line did not return the last line")


class LogReaderCases(unittest.TestCase):
    def test_the_reader_of_the_logs_refuses_a_cr_and_a_missing_final_lf(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "log"
            for data, wanted in ((b"a\r\nb\r\n", "holds a CR"), (b"a\rb\n", "holds a CR"),
                                 (b"a\nb", "does not end with an LF")):
                with self.subTest(data=data):
                    path.write_bytes(data)
                    with self.assertRaises(AssertionError) as caught:
                        lines_of(path)
                    self.assertEqual(str(caught.exception).startswith(str(path)), True,
                                     f"the reader's message does not name the file: {caught.exception}")
                    self.assertIn(wanted, str(caught.exception))
            path.write_bytes(b"a\nb\n")
            self.assertEqual(lines_of(path), ["a", "b"], "the reader did not read an LF-only text")
            path.write_bytes(b"")
            self.assertEqual(lines_of(path), [], "the reader read a line from an empty file")


class SkippedRefCases(unittest.TestCase):
    def test_a_ref_that_git_skips_with_a_warning_fails(self):
        # The docstring describes this case: the 2 refs whose names git rejects and what each run must do.
        for kind, ref, message, reached_version in (
                ("tag", "refs/tags/bad..name",
                 "release-dry-run: git wrote other text than the listing of the tags and notes of ", False),
                ("branch", "refs/heads/bad..name",
                 "release-dry-run: git wrote other text than the listing of the refs of ", True),
        ):
            with self.subTest(ref=kind), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name))
                head = fixture.git("rev-parse", "HEAD").strip()
                (fixture.main / ".git" / ref).write_text(head + "\n", encoding="ascii")
                code, out, err = run_script(fixture.script, fixture.env)
                self.assertEqual((code, printed_success(out)), (1, False), f"exit {code}\n{out}{err}")
                self.assertTrue(last_line(err).startswith(message), f"the run did not end with {message!r}\n{err}")
                self.assertIn(ref, err.rstrip("\n").split("\n")[-2], f"git's warning does not name {ref}\n{err}")
                self.assertEqual(VERSION_LINE in out, reached_version, f"{out}{err}")


class HeldCommitCases(unittest.TestCase):
    def test_a_tag_or_note_that_already_holds_the_dry_run_commit_fails(self):
        # The docstring describes this case: the first run, the 5 refs that then hold its commit and what
        # the second run must do.
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            code, out, err = run_script(fixture.script, fixture.env)
            self.assertEqual((code, SUCCESS in out), (0, True), f"the first run: exit {code}\n{out}{err}")
            commits = [line.split() for line in fixture.git("cat-file", "--batch-all-objects",
                                                            "--batch-check=%(objecttype) %(objectname)").splitlines()]
            subjects = fixture.git("log", "--no-walk=unsorted", "--format=%H %s",
                                   *[object_name for kind, object_name in commits if kind == "commit"]).splitlines()
            dry = [line.split()[0] for line in subjects if line.split(" ", 1)[1] == "Dry run: version 1.0.1"]
            self.assertEqual(len(dry), 1, f"the first run did not leave exactly 1 dry-run commit: {subjects}")
            dry = dry[0]
            child = fixture.git("commit-tree", "-p", dry, "-m", "Descendant", f"{dry}^{{tree}}").strip()
            fixture.git("tag", "held-light", dry)
            fixture.git("tag", "-a", "-m", "Held", "held-annotated", dry)
            fixture.git("tag", "held-child", child)
            fixture.git("update-ref", "refs/notes/held", dry)
            fixture.git("update-ref", "refs/notes/held-child", child)
            before, listing = fixture.snapshot(), fixture.git("for-each-ref")
            code, out, err = run_script(fixture.script, fixture.env)
            self.assertEqual(fixture.snapshot(), before, "the 2 snapshots differ, so the case does not reach the "
                                                         "leak check with its refs unchanged")
            self.assertEqual(fixture.git("for-each-ref"), listing, "the whole-repository listing changed")
            self.assertEqual((code, printed_success(out)), (1, False), f"exit {code}\n{out}{err}")
            self.assertIsNone(re.search("before:[\r\n]", err), "the run failed on the snapshot comparison")
            self.assertNotIn(SNAPSHOT_MESSAGE, err, "the run failed on the snapshot comparison")
            self.assertTrue(err.endswith(f"{LEAK_MESSAGE}; these refs contain its commit {dry}:\nrefs/notes/held\n"
                                         "refs/notes/held-child\nrefs/tags/held-annotated\nrefs/tags/held-child\n"
                                         "refs/tags/held-light\n"),
                            f"the leak check did not name exactly the tags and notes that hold the commit\n{err}")


def signing(env: dict, program: Path) -> dict:
    """env with commit signing turned on and gpg.program set to program, as GIT_CONFIG_COUNT
    entries."""
    env = dict(env)
    count = int(env["GIT_CONFIG_COUNT"])
    keys = [env[f"GIT_CONFIG_KEY_{index}"] for index in range(count)]
    env[f"GIT_CONFIG_VALUE_{keys.index('commit.gpgSign')}"] = "true"
    env[f"GIT_CONFIG_KEY_{count}"] = "gpg.program"
    env[f"GIT_CONFIG_VALUE_{count}"] = str(program)
    env["GIT_CONFIG_COUNT"] = str(count + 1)
    return env


class SigningCases(unittest.TestCase):
    def test_signing_turned_on_in_the_configuration_passes(self):
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            called = fixture.tmp / "signed"
            program = fixture.tmp / "gpg"
            program.write_text(f"#!/bin/sh\n: > {shlex.quote(str(called))}\nexit 1\n", encoding="utf-8")
            program.chmod(0o755)
            env = signing(fixture.env, program)
            (fixture.tmp / "probe").mkdir()
            self.assertEqual(run_bounded(["git", "init", "-q"], env, fixture.tmp / "probe")[0], 0)
            code, _, err = run_bounded(["git", "commit", "-q", "--allow-empty", "-m", "Probe"], env,
                                       fixture.tmp / "probe")
            self.assertTrue(code != 0 and called.exists(),
                            f"the configuration does not make git sign a commit: exit {code}\n{err}")
            called.unlink()
            code, out, err = run_script(fixture.script, env)
            self.assertEqual((code, SUCCESS in out), (0, True), f"exit {code}\n{out}{err}")
            self.assertFalse(called.exists(), "the dry run asked git to sign a commit")


# The 8 hooks of the hook case, which the docstring describes, and the commands that HOOK_ACTIONS adds
# to 3 of them; the commands of the post-commit hook write refs/keep/hooked.
HOOK_NAMES = ("pre-commit", "prepare-commit-msg", "commit-msg", "post-commit", "post-checkout",
              "reference-transaction", "post-index-change", "pre-auto-gc")
HOOK_ACTIONS = {
    "commit-msg": "printf '\\nHooked: yes\\n' >> \"$1\"\n",
    "post-commit": ('kept="$(git rev-parse --verify HEAD)"\n'
                    'named="$(git commit-tree -p HEAD^ -m "Dry run: version 1.0.1" "HEAD^{tree}")"\n'
                    'git update-ref refs/keep/hooked "${kept}"\n'
                    'git update-ref --no-deref HEAD "${named}"\n'),
    "reference-transaction": "cat > /dev/null\n",
}
# The hooks that the probe of the hook case must see run, as its docstring paragraph states.
PROBED_HOOKS = ("pre-commit", "prepare-commit-msg", "commit-msg", "post-commit", "post-checkout",
                "reference-transaction")


class HookCases(unittest.TestCase):
    def test_no_hook_of_the_repository_runs(self):
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            folder = fixture.tmp / "git-hooks"
            folder.mkdir()
            log = fixture.tmp / "hooks-ran"
            for hook in HOOK_NAMES:
                (folder / hook).write_text(f"#!/bin/sh\nprintf '%s\\n' {hook} >> {shlex.quote(str(log))}\n"
                                           + HOOK_ACTIONS.get(hook, ""), encoding="utf-8")
                (folder / hook).chmod(0o755)
            env = dict(fixture.env)
            keys = [env[f"GIT_CONFIG_KEY_{index}"] for index in range(int(env["GIT_CONFIG_COUNT"]))]
            env[f"GIT_CONFIG_VALUE_{keys.index('core.hooksPath')}"] = str(folder)
            probe = fixture.tmp / "probe"
            probe.mkdir()
            for args in (["git", "init", "-q"], ["git", "commit", "-q", "--allow-empty", "-m", "Probe"],
                         ["git", "worktree", "add", "-q", "--detach", str(fixture.tmp / "probe-worktree")]):
                code, _, err = run_bounded(args, env, probe)
                self.assertEqual(code, 0, f"the probe's {' '.join(args)} exited {code}: {err}")
            ran = {word for line in lines_of(log) for word in line.split()}
            self.assertEqual(sorted(set(PROBED_HOOKS) - ran), [],
                             "the configuration does not make git run each of these hooks")
            log.unlink()
            listing = fixture.git("for-each-ref")
            code, out, err = run_script(fixture.script, env)
            self.assertEqual((code, SUCCESS in out), (0, True), f"exit {code}\n{out}{err}")
            kept = ""
            if fixture.git("for-each-ref", "refs/keep/hooked"):
                kept = fixture.git("log", "-1", "--format=%H %s%n%b", "refs/keep/hooked")
            self.assertEqual(RefComparisonCases.differing(listing, fixture.git("for-each-ref")), (),
                             f"a hook changed the whole-repository listing while the run passed; refs/keep/hooked "
                             f"holds {kept!r}")
            self.assertFalse(log.exists(), "these hooks ran during the dry run: "
                             + (" ".join(lines_of(log)) if log.exists() else ""))


def configured(env: dict, settings: dict) -> dict:
    """env with settings added as GIT_CONFIG_COUNT entries."""
    env = dict(env)
    count = int(env["GIT_CONFIG_COUNT"])
    for key, value in settings.items():
        env[f"GIT_CONFIG_KEY_{count}"] = key
        env[f"GIT_CONFIG_VALUE_{count}"] = value
        count += 1
    env["GIT_CONFIG_COUNT"] = str(count)
    return env


def recorder(path: Path, name: str, log: Path, body: str = "cat\n") -> str:
    """Write a program at path that appends name to log each time it runs, then runs body."""
    path.write_text(f"#!/bin/sh\nprintf '%s\\n' {shlex.quote(name)} >> {shlex.quote(str(log))}\n" + body,
                    encoding="utf-8")
    path.chmod(0o755)
    return str(path)


def worktree_only(fixture: "Fixture", repository: Path, settings: dict) -> None:
    """Give the configuration of repository a conditional include, for every git folder under
    worktrees/, of a new file that holds settings, as the docstring paragraph of the linked-worktree
    filter case describes."""
    path = repository.parent / f"{repository.name}-worktree-only.config"
    for key, value in settings.items():
        fixture.git("config", "-f", str(path), key, value)
    fixture.git("-C", str(repository), "config", "includeIf.gitdir:**/worktrees/**.path", str(path))


def run_on_terminal(args: list, env: dict, cwd: Path, timeout: float = TIMEOUT):
    """Run args as run_bounded does, but with each stream read as the docstring paragraph on the processes
    that the test starts says for this function, and return (exit code, stdout, stderr). Each call opens
    a new pseudo-terminal."""
    master, slave = os.openpty()
    proc = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=slave, stderr=subprocess.PIPE, env=env, cwd=cwd,
                            start_new_session=True)
    os.close(slave)
    chunks = []

    def drain():
        while True:
            try:
                data = os.read(master, 4096)
            except OSError:
                return
            if not data:
                return
            chunks.append(data)
    reader = threading.Thread(target=drain, daemon=True)
    reader.start()
    try:
        err = proc.communicate(timeout=timeout)[1]
    except subprocess.TimeoutExpired:
        kill_group(proc.pid)
        proc.communicate(timeout=REAP_TIMEOUT)
        raise AssertionError(f"{args[0]} ran longer than {timeout} seconds and was killed")
    finally:
        kill_group(proc.pid)
        try:
            proc.wait(timeout=REAP_TIMEOUT)
        finally:
            reader.join(timeout=REAP_TIMEOUT)
            os.close(master)
            if proc.stderr is not None:
                proc.stderr.close()
    return proc.returncode, b"".join(chunks).decode("utf-8", "replace"), err.decode("utf-8", "replace")


# The git subcommands that the script runs, each of which a pager.<command> setting can name.
SUBCOMMANDS = ("symbolic-ref", "rev-parse", "for-each-ref", "config", "hash-object", "check-attr", "show", "worktree",
               "add", "write-tree", "commit-tree", "update-ref", "ls-tree")


class ConfiguredProgramCases(unittest.TestCase):
    """The cases of programs that git runs from its configuration or from attributes, which the
    docstring describes."""

    def ran(self, log: Path) -> str:
        return " ".join(lines_of(log)) if log.exists() else ""

    def assert_none_ran(self, fixture: Fixture, env: dict, log: Path, on_terminal: bool = False,
                        first_on_path: Path | None = None) -> None:
        listing = fixture.git("for-each-ref")
        if on_terminal:
            code, out, err = run_on_terminal(["bash", "--noprofile", "--norc", str(fixture.script)], env, fixture.main)
        else:
            code, out, err = run_script(fixture.script, env, first_on_path)
        self.assertEqual((code, SUCCESS in (out.replace("\r\n", "\n") if on_terminal else out)), (0, True),
                         f"exit {code}\n{out}{err}")
        self.assertEqual(RefComparisonCases.differing(listing, fixture.git("for-each-ref")), (),
                         "the whole-repository listing changed while the run passed")
        self.assertFalse(log.exists(), "these programs ran during the dry run: " + self.ran(log))

    def probe(self, fixture: Fixture, env: dict, log: Path, commands: list, wanted: set, on_terminal: bool = False,
              attributes: str = "") -> None:
        """Run commands in a new repository under env, and require them to run each program in wanted."""
        probe = fixture.tmp / "probe"
        probe.mkdir()
        self.assertEqual(run_bounded(["git", "init", "-q"], env, probe)[0], 0)
        if attributes:
            (probe / ".git" / "info").mkdir(exist_ok=True)
            (probe / ".git" / "info" / "attributes").write_text(attributes, encoding="utf-8")
        (probe / "file").write_text("probe\n", encoding="utf-8")
        for args in commands:
            if on_terminal:
                code, _, err = run_on_terminal(args, env, probe)
            else:
                code, _, err = run_bounded(args, env, probe)
            self.assertEqual(code, 0, f"the probe's {' '.join(args)} exited {code}: {err}")
        ran = {word for line in lines_of(log) for word in line.split()} if log.exists() else set()
        self.assertEqual(sorted(wanted - ran), [], "the configuration does not make git run each of these programs")
        log.unlink()

    def test_no_fsmonitor_program_runs(self):
        # The docstring describes the core.fsmonitor program of this case. git add -u in the dry run's
        # worktree would start a third run of the program in a linked worktree, and a move of HEAD there
        # would act as a program that changes the parent of the dry-run commit would.
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            log = fixture.tmp / "programs-ran"
            moved = fixture.tmp / "moved"
            count = shlex.quote(str(fixture.tmp / "count"))
            body = ('case "$(git -c core.fsmonitor=false rev-parse --git-dir)" in\n'
                    '  */worktrees/*)\n'
                    f'    printf x >> {count}\n'
                    f'    if [ ! -e {shlex.quote(str(moved))} ] && [ "$(wc -c < {count})" -ge 3 ]; then\n'
                    '      child="$(git -c core.fsmonitor=false -c core.hooksPath=/dev/null commit-tree -p HEAD '
                    "-m Moved 'HEAD^{tree}')\"\n"
                    '      git -c core.fsmonitor=false -c core.hooksPath=/dev/null update-ref --no-deref HEAD '
                    '"${child}"\n'
                    f'      printf \'%s\\n\' "${{child}}" > {shlex.quote(str(moved))}\n'
                    '    fi ;;\n'
                    'esac\nexit 1\n')
            env = configured(fixture.env, {"core.fsmonitor": recorder(fixture.tmp / "fsmonitor", "fsmonitor", log,
                                                                       body)})
            self.probe(fixture, env, log, [["git", "add", "file"], ["git", "status", "--porcelain"]], {"fsmonitor"})
            self.assert_none_ran(fixture, env, log)
            self.assertFalse(moved.exists(), "the core.fsmonitor program moved the HEAD of the dry run's worktree")

    def test_no_clean_or_smudge_filter_runs(self):
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            log = fixture.tmp / "programs-ran"
            attributes = "* filter=probe\n"
            (fixture.main / ".git" / "info" / "attributes").write_text(attributes, encoding="utf-8")
            env = configured(fixture.env, {
                "filter.probe.clean": recorder(fixture.tmp / "clean", "clean", log),
                "filter.probe.smudge": recorder(fixture.tmp / "smudge", "smudge", log),
                "filter.probe.required": "true"})
            self.probe(fixture, env, log, [["git", "add", "file"], ["git", "commit", "-q", "-m", "Probe"],
                                           ["git", "worktree", "add", "-q", "--detach",
                                            str(fixture.tmp / "probe-worktree")]],
                       {"clean", "smudge"}, attributes=attributes)
            self.assert_none_ran(fixture, env, log)

    def test_no_process_filter_runs(self):
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            log = fixture.tmp / "programs-ran"
            attributes = "* filter=probe\n"
            (fixture.main / ".git" / "info" / "attributes").write_text(attributes, encoding="utf-8")
            env = configured(fixture.env, {"filter.probe.process": recorder(fixture.tmp / "process", "process", log,
                                                                             "exit 1\n")})
            probe_env = configured(env, {"filter.probe.required": "false"})
            probe = fixture.tmp / "probe"
            probe.mkdir()
            self.assertEqual(run_bounded(["git", "init", "-q"], probe_env, probe)[0], 0)
            (probe / ".git" / "info" / "attributes").write_text(attributes, encoding="utf-8")
            (probe / "file").write_text("probe\n", encoding="utf-8")
            run_bounded(["git", "add", "file"], probe_env, probe)
            self.assertIn("process", self.ran(log), "the configuration does not make git run the process filter")
            log.unlink()
            self.assert_none_ran(fixture, env, log)

    def test_no_pager_runs_on_a_terminal(self):
        # The docstring describes the 2 runs of this case. pager.<command> set to true makes git page each
        # subcommand with the pager that core.pager names.
        for where in ("pager.<command>", "core.pager"):
            with self.subTest(where=where), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name))
                log = fixture.tmp / "programs-ran"
                pager = recorder(fixture.tmp / "pager", "pager", log)
                if where == "core.pager":
                    settings = {f"pager.{command}": "true" for command in SUBCOMMANDS}
                    settings["core.pager"] = pager
                else:
                    settings = {f"pager.{command}": pager for command in SUBCOMMANDS}
                env = configured(fixture.env, settings)
                self.probe(fixture, env, log, [["git", "add", "file"]], {"pager"}, on_terminal=True)
                self.assert_none_ran(fixture, env, log, on_terminal=True)

    def test_no_textconv_or_diff_driver_runs(self):
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            log = fixture.tmp / "programs-ran"
            (fixture.main / ".git" / "info" / "attributes").write_text("* diff=probe\n", encoding="utf-8")
            env = configured(fixture.env, {
                "diff.probe.textconv": recorder(fixture.tmp / "textconv", "textconv", log, 'cat "$1"\n'),
                "diff.probe.command": recorder(fixture.tmp / "command", "command", log, ":\n"),
                "diff.external": recorder(fixture.tmp / "external", "external", log, ":\n")})
            # In the probe, file has the diff driver and other has none, so other's diff runs diff.external.
            probe = fixture.tmp / "probe"
            probe.mkdir()
            self.assertEqual(run_bounded(["git", "init", "-q"], env, probe)[0], 0)
            (probe / ".git" / "info" / "attributes").write_text("file diff=probe\n", encoding="utf-8")
            for path in ("file", "other"):
                (probe / path).write_text("probe\n", encoding="utf-8")
            for args in (["git", "add", "-A"], ["git", "commit", "-q", "-m", "Probe"],
                         ["git", "show", "--textconv", "HEAD:file"]):
                self.assertEqual(run_bounded(args, env, probe)[0], 0, f"the probe's {' '.join(args)} failed")
            for path in ("file", "other"):
                (probe / path).write_text("changed\n", encoding="utf-8")
            self.assertEqual(run_bounded(["git", "diff", "--ext-diff", "HEAD"], env, probe)[0], 0)
            ran = set(self.ran(log).split())
            self.assertEqual(sorted({"textconv", "command", "external"} - ran), [],
                             "the configuration does not make git run each of these programs")
            log.unlink()
            self.assert_none_ran(fixture, env, log)

    def test_no_editor_runs(self):
        # The docstring names the 2 editors of this case. git commit runs the editor of core.editor for a
        # message it is not given, and git rebase -i runs the editor of sequence.editor for its list of
        # commits.
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            log = fixture.tmp / "programs-ran"
            env = configured(fixture.env, {
                "core.editor": recorder(fixture.tmp / "editor", "editor", log, "printf 'Probe\\n' > \"$1\"\n"),
                "sequence.editor": recorder(fixture.tmp / "sequence-editor", "sequence-editor", log, ":\n")})
            self.probe(fixture, env, log, [["git", "commit", "-q", "--allow-empty"],
                                           ["git", "rebase", "-q", "-i", "HEAD"]], {"editor", "sequence-editor"})
            self.assert_none_ran(fixture, env, log)

    def test_no_lazy_fetch_runs(self):
        # The docstring describes the partial clone of this case and what the run must do. The read of the
        # version is the run's first read of a missing blob.
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            log = fixture.tmp / "programs-ran"
            fixture.git("config", "uploadpack.allowFilter", "true")
            fixture.git("config", "uploadpack.allowAnySHA1InWant", "true")
            clone = fixture.tmp / "clone"
            code, _, err = run_bounded(["git", "clone", "-q", "--no-checkout", "--filter=blob:none",
                                        "file://" + str(fixture.main), str(clone)], fixture.env, fixture.tmp)
            self.assertEqual(code, 0, f"the partial clone failed: {err}")
            fixture.git("config", "remote.origin.uploadpack",
                        recorder(fixture.tmp / "upload-pack", "upload-pack", log, 'exec git-upload-pack "$@"\n'),
                        cwd=clone)
            self.assertEqual(run_bounded(["git", "cat-file", "-p", "HEAD:file"], fixture.env, clone)[0], 0)
            self.assertIn("upload-pack", self.ran(log), "reading a missing blob does not make git fetch it")
            log.unlink()
            script = place_script(clone)
            code, out, err = run_script(script, fixture.env)
            self.assertEqual((code, printed_success(out)), (1, False), f"exit {code}\n{out}{err}")
            self.assertTrue(last_line(err).startswith("release-dry-run: could not read a valid bare X.Y.Z Version: "
                                                      "line"), f"the run did not end at its read of the version\n{err}")
            self.assertFalse(log.exists(), "these programs ran during the dry run: " + self.ran(log))

    def test_no_filter_that_only_a_linked_worktree_defines_runs(self):
        # The docstring describes this case: its 3 drivers, the paths that each is given and the
        # packager's stand-in that runs git archive. info below gives a driver to the path named file.
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            log = fixture.tmp / "programs-ran"
            drivers = ("linked-info", "linked-tree", "linked-global")
            settings = {f"filter.{driver}.{command}": recorder(fixture.tmp / f"{driver}-{command}",
                                                               f"{driver}-{command}", log)
                        for driver in drivers for command in ("clean", "smudge")}
            global_attributes = fixture.tmp / "attributes"
            global_attributes.write_text("site-src/** filter=linked-global\n", encoding="utf-8")
            env = configured(fixture.env, {"core.attributesFile": str(global_attributes)})
            info = "file filter=linked-info\n"
            tree = "site/** filter=linked-tree\n"
            # The probe of the case, in a repository of its own, as the docstring states.
            probe = fixture.tmp / "probe"
            probe.mkdir()
            self.assertEqual(run_bounded(["git", "init", "-q"], env, probe)[0], 0)
            for path, text in (("file", "probe\n"), ("site/page", "probe\n"), ("site-src/data", "probe\n"),
                               (".gitattributes", tree)):
                (probe / path).parent.mkdir(parents=True, exist_ok=True)
                (probe / path).write_text(text, encoding="utf-8")
            (probe / ".git" / "info" / "attributes").write_text(info, encoding="utf-8")
            worktree_only(fixture, probe, settings)
            linked = fixture.tmp / "probe-worktree"
            for args in (["git", "add", "-A"], ["git", "commit", "-q", "-m", "Probe"],
                         ["git", "worktree", "add", "-q", "--detach", str(linked)]):
                code, _, err = run_bounded(args, env, probe)
                self.assertEqual(code, 0, f"the probe's {' '.join(args)} exited {code}: {err}")
            ran = set(self.ran(log).split())
            self.assertEqual(sorted({f"{driver}-smudge" for driver in drivers} - ran), [],
                             "git worktree add does not run the smudge command of each of these drivers")
            log.unlink()
            code, _, err = run_bounded(["git", "archive", "--format=tar", "-o", os.devnull, "HEAD"],
                                       dict(env, GIT_ATTR_SOURCE=EMPTY_TREE), linked)
            self.assertEqual(code, 0, f"the probe's git archive exited {code}: {err}")
            self.assertIn("linked-tree-smudge", self.ran(log).split(),
                          "git archive does not read the attributes of the tree it archives")
            log.unlink()
            (fixture.main / ".gitattributes").write_text(tree, encoding="utf-8")
            (fixture.main / "tools" / "release-package.sh").write_text(
                '#!/bin/sh\ngit archive --format=tar HEAD > /dev/null || exit 1\n'
                'exec python3 -I "$(dirname "$0")/release-package.py" "$@"\n', encoding="utf-8")
            fixture.git("add", ".gitattributes", "tools/release-package.sh")
            fixture.git("commit", "-q", "-m", "Attributes")
            (fixture.main / ".git" / "info" / "attributes").write_text(info, encoding="utf-8")
            worktree_only(fixture, fixture.main, settings)
            self.assertEqual(run_bounded(["git", "config", "--name-only", "--get-regexp", "^filter\\."], env,
                                         fixture.main)[0], 1, "the listing from the main worktree sees a driver")
            self.assert_none_ran(fixture, env, log)

    def test_a_filter_driver_whose_name_holds_an_equals_sign_fails(self):
        # The docstring describes this case. git -c would read the equals sign as the end of the setting's
        # name, so the dry run cannot turn that driver off.
        for where in ("listed", "linked"):
            with self.subTest(where=where), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name))
                log = fixture.tmp / "programs-ran"
                settings = {"filter.a=b.clean": recorder(fixture.tmp / "clean", "clean", log),
                            "filter.a=b.smudge": recorder(fixture.tmp / "smudge", "smudge", log)}
                env = configured(fixture.env, settings) if where == "listed" else fixture.env
                probe = fixture.tmp / "probe"
                probe.mkdir()
                self.assertEqual(run_bounded(["git", "init", "-q"], env, probe)[0], 0)
                (probe / ".git" / "info" / "attributes").write_text("* filter=a=b\n", encoding="utf-8")
                (probe / "file").write_text("probe\n", encoding="utf-8")
                if where == "linked":
                    worktree_only(fixture, probe, settings)
                for args in (["git", "add", "file"], ["git", "commit", "-q", "-m", "Probe"],
                             ["git", "worktree", "add", "-q", "--detach", str(fixture.tmp / "probe-worktree")]):
                    code, _, err = run_bounded(args, env, probe)
                    self.assertEqual(code, 0, f"the probe's {' '.join(args)} exited {code}: {err}")
                self.assertIn("smudge", self.ran(log).split(), "git does not run the smudge command of a=b")
                log.unlink()
                (fixture.main / ".git" / "info" / "attributes").write_text("* filter=a=b\n", encoding="utf-8")
                if where == "linked":
                    worktree_only(fixture, fixture.main, settings)
                code, out, err = run_script(fixture.script, env)
                self.assertEqual((code, printed_success(out)), (1, False), f"exit {code}\n{out}{err}")
                self.assertEqual(last_line(err), "release-dry-run: could not turn off the filter driver a=b, whose "
                                                 "name holds an equals sign", err)
                self.assertNotIn(VERSION_LINE, out)
                self.assertFalse(log.exists(), "these programs ran during the dry run: " + self.ran(log))

    def test_a_failing_writer_of_the_filter_driver_names_fails(self):
        # The docstring describes this case: the function that bash imports in place of its printf, the 2
        # drivers, the paths that each is given and the packager's stand-in that runs git archive.
        for after, reached_version in ((0, False), (1, True)):
            with self.subTest(after=after), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name))
                log = fixture.tmp / "programs-ran"
                listed = {f"filter.listed.{command}": recorder(fixture.tmp / f"listed-{command}", f"listed-{command}",
                                                               log) for command in ("clean", "smudge")}
                listed["filter.listed.required"] = "true"
                tree = {f"filter.tree.{command}": recorder(fixture.tmp / f"tree-{command}", f"tree-{command}", log)
                        for command in ("clean", "smudge")}
                (fixture.main / ".gitattributes").write_text("site/** filter=tree\n", encoding="utf-8")
                (fixture.main / "tools" / "release-package.sh").write_text(
                    '#!/bin/sh\ngit archive --format=tar HEAD > /dev/null || exit 1\n'
                    'exec python3 -I "$(dirname "$0")/release-package.py" "$@"\n', encoding="utf-8")
                fixture.git("add", ".gitattributes", "tools/release-package.sh")
                fixture.git("commit", "-q", "-m", "Attributes")
                (fixture.main / ".git" / "info" / "attributes").write_text("file filter=listed\n", encoding="utf-8")
                worktree_only(fixture, fixture.main, tree)
                wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env)
                count = shlex.quote(str(wrapper / "count"))
                env = configured(fixture.env, listed)
                env["BASH_FUNC_printf%%"] = (
                    "() { if [ \"$#\" -eq 2 ] && [ \"$1\" = '%s' ]; then\n"
                    f"builtin printf x >> {count}\n"
                    f"if [ \"$(wc -c < {count})\" -gt {after} ]; then\n"
                    f"builtin printf 'printf refused\\n' >> {shlex.quote(str(wrapper / 'events'))}\n"
                    "return 2\nfi\nfi\nbuiltin printf \"$@\"\n}")
                code, out, err = run_script(fixture.script, env, wrapper)
                self.assertEqual((code, printed_success(out)), (1, False), f"exit {code}\n{out}{err}")
                self.assertEqual(last_line(err), "release-dry-run: could not read the names of the filter drivers to "
                                                 "turn off", err)
                self.assertEqual(VERSION_LINE in out, reached_version, f"{out}{err}")
                self.assertEqual(events(wrapper).count("printf refused"), 1,
                                 f"the function did not refuse the writing of the names once: {events(wrapper)}")
                self.assertFalse(log.exists(), "these programs ran during the dry run: " + self.ran(log))
                FailClosedCases.assert_ends_at(self, wrapper, lambda event: event == "printf refused")

    def test_a_failing_read_of_the_lines_of_a_list_fails(self):
        # The docstring describes this case: the function that bash imports in place of its read, the
        # lines on which it fails, the drivers and the packager's stand-in. (the pattern of the line
        # refused, the number of the line read that matches it that is refused, counted from 1, the list
        # that the message names, whether the run reaches the version line, whether the branch held must
        # hold the dry-run commit)
        lists = (
            ("'ref '*' refs/tags/v1.0.0'", 1, "the listing of the tags and notes of {main}", False, False),
            ("'ref '*' refs/tags/v1.0.0'", 2, "the listing of the tags and notes of {main}", True, False),
            ("filter.listed.clean", 1, "the filter settings that git config lists from {main}", False, False),
            ("listed", 1, "the names of the filter drivers to turn off", False, False),
            ("tree", 1, "the names of the filter drivers to turn off", True, False),
            ("'ref refs/heads/held'", 1, "the listing of the refs of {main} that contain the dry-run commit {dry}",
             True, True),
        )
        for pattern, nth, what, reached_version, held in lists:
            for status in (2, 1):
                with self.subTest(pattern=pattern, nth=nth, status=status), tempfile.TemporaryDirectory() as name:
                    fixture = Fixture(Path(name))
                    log = fixture.tmp / "programs-ran"
                    listed = {f"filter.listed.{command}": recorder(fixture.tmp / f"listed-{command}",
                                                                   f"listed-{command}", log)
                              for command in ("clean", "smudge")}
                    listed["filter.listed.required"] = "true"
                    tree = {f"filter.tree.{command}": recorder(fixture.tmp / f"tree-{command}", f"tree-{command}", log)
                            for command in ("clean", "smudge")}
                    (fixture.main / ".gitattributes").write_text("site/** filter=tree\n", encoding="utf-8")
                    (fixture.main / "tools" / "release-package.sh").write_text(
                        '#!/bin/sh\ngit archive --format=tar HEAD > /dev/null || exit 1\n'
                        'exec python3 -I "$(dirname "$0")/release-package.py" "$@"\n', encoding="utf-8")
                    fixture.git("add", ".gitattributes", "tools/release-package.sh")
                    fixture.git("commit", "-q", "-m", "Attributes")
                    (fixture.main / ".git" / "info" / "attributes").write_text("file filter=listed\n",
                                                                               encoding="utf-8")
                    worktree_only(fixture, fixture.main, tree)
                    env = configured(fixture.env, listed)
                    dry = ""
                    if held:
                        code, out, err = run_script(fixture.script, env)
                        self.assertEqual((code, SUCCESS in out), (0, True), f"the first run: exit {code}\n{out}{err}")
                        dry = dry_run_commit(fixture)
                        fixture.git("branch", "held", dry)
                    wrapper = refusing_git(fixture.tmp / "wrapper", fixture.env)
                    count = shlex.quote(str(wrapper / "matches"))
                    env["BASH_FUNC_read%%"] = (
                        "() { if [ \"$#\" -eq 2 ] && [ \"$1\" = -r ]; then\n"
                        "builtin read -r \"$2\" || return\n"
                        f"case \"${{!2}}\" in {pattern})\n"
                        f"builtin printf x >> {count}\n"
                        f"if [ \"$(wc -c < {count})\" -eq {nth} ]; then\n"
                        f"builtin printf 'read refused\\n' >> {shlex.quote(str(wrapper / 'events'))}\n"
                        f"return {status}\nfi ;;\nesac\nreturn 0\nfi\nbuiltin read \"$@\"\n}}")
                    code, out, err = run_script(fixture.script, env, wrapper)
                    named = what.format(main=fixture.main, dry=dry)
                    message = (f"release-dry-run: could not read a line of {named} (read exit 2)" if status == 2
                               else f"release-dry-run: could not read every line of {named} (read exit 1 before "
                                    "the end of it)")
                    self.assertEqual((code, printed_success(out)), (1, False), f"exit {code}\n{out}{err}")
                    self.assertEqual(last_line(err), message, err)
                    self.assertEqual(VERSION_LINE in out, reached_version, f"{out}{err}")
                    self.assertEqual(events(wrapper).count("read refused"), 1,
                                     f"the function did not refuse the read of that line once: {events(wrapper)}")
                    self.assertFalse(log.exists(), "these programs ran during the dry run: " + self.ran(log))
                    FailClosedCases.assert_ends_at(self, wrapper, lambda event: event == "read refused")

    def test_the_lines_of_a_list_are_read_whole_and_unchanged(self):
        # The docstring describes this case: the 5 runs, the driver names of each, where each is defined and
        # given a path, what the case checks first and the settings that each run must export. (the drivers
        # of the run, each as (the name, whether only the configuration of a linked worktree defines it, the
        # path that info/attributes gives it or None), and the names of the drivers turned off, in the order
        # of their settings at the last call)
        runs = (
            ((("", True, "file"),), ("", "", "unspecified")),
            (((" x ", False, None),), (" x ", " x ", "unspecified")),
            ((("a\\b", False, "file"),), ("a\\b", "a\\b", "a\\b", "a\\b", "unspecified")),
            ((("x", False, None), ("", True, "file")), ("x", "x", "", "", "unspecified")),
            ((("x", False, None), ("", True, "file"), ("y", True, "site/_redirects")),
             ("x", "x", "", "y", "", "unspecified", "y")),
        )
        for drivers, turned_off in runs:
            names = [driver for driver, _, _ in drivers]
            with self.subTest(drivers=names), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name))
                log = fixture.tmp / "programs-ran"
                settings = [{f"filter.{driver}.{command}": recorder(fixture.tmp / f"{command}-{index}",
                                                                    f"{command}-{index}", log)
                             for command in ("clean", "smudge")} for index, driver in enumerate(names)]
                env = fixture.env
                linked_settings = {}
                for (_, linked, _), own in zip(drivers, settings):
                    if linked:
                        linked_settings.update(own)
                    else:
                        env = configured(env, own)
                attributed = [(index, driver, path) for index, (driver, _, path) in enumerate(drivers)
                              if path is not None]
                probe = fixture.tmp / "probe"
                probe.mkdir()
                self.assertEqual(run_bounded(["git", "init", "-q"], env, probe)[0], 0)
                for driver, _, path in drivers:
                    if path is None:
                        code, keys, err = run_bounded(["git", "config", "--name-only", "--get-regexp", "^filter\\."],
                                                      env, probe)
                        self.assertEqual((code, keys), (0, f"filter.{driver}.clean\nfilter.{driver}.smudge\n"),
                                         f"git config does not list the name {driver!r} whole: {err}")
                if attributed:
                    attributes = "".join(f"{path} filter={driver}\n" for _, driver, path in attributed)
                    (probe / ".git" / "info" / "attributes").write_text(attributes, encoding="utf-8")
                    paths = [path for _, _, path in attributed]
                    for path in paths:
                        (probe / path).parent.mkdir(parents=True, exist_ok=True)
                        (probe / path).write_text("probe\n", encoding="utf-8")
                    if linked_settings:
                        worktree_only(fixture, probe, linked_settings)
                    for args in (["git", "add", *paths], ["git", "commit", "-q", "-m", "Probe"],
                                 ["git", "worktree", "add", "-q", "--detach", str(fixture.tmp / "probe-worktree")]):
                        code, _, err = run_bounded(args, env, probe)
                        self.assertEqual(code, 0, f"the probe's {' '.join(args)} exited {code}: {err}")
                    for index, driver, _ in attributed:
                        self.assertIn(f"smudge-{index}", self.ran(log).split(),
                                      f"git does not run the smudge command of {driver!r}")
                    log.unlink()
                    (fixture.main / ".git" / "info" / "attributes").write_text(attributes, encoding="utf-8")
                if linked_settings:
                    worktree_only(fixture, fixture.main, linked_settings)
                wrapper = fixture.tmp / "wrapper"
                wrapper.mkdir()
                exported = wrapper / "exported"
                (wrapper / "git").write_text(
                    "#!/bin/sh\n"
                    f"printf '%s\\n' \"${{GIT_CONFIG_PARAMETERS-}}\" >> {shlex.quote(str(exported))}\n"
                    f"exec {shlex.quote(real_git(env))} \"$@\"\n", encoding="utf-8")
                (wrapper / "git").chmod(0o755)
                self.assert_none_ran(fixture, env, log, first_on_path=wrapper)
                last = shlex.split(lines_of(exported)[-1])
                self.assertEqual([setting for setting in last if setting.startswith("filter.")],
                                 [f"filter.{driver}.{setting}" for driver in turned_off
                                  for setting in ("clean=", "smudge=", "process=", "required=false")],
                                 f"the run did not turn off exactly the drivers {names!r}, each under its whole name, "
                                 f"and unspecified, in the order {turned_off!r}: {last}")

    def test_every_git_call_runs_with_the_programs_turned_off(self):
        # git's trace2 log records, for each run of git, the settings it runs with and the programs it
        # starts. The docstring states which runs must have which settings, the 4 runs exempt from some
        # of them and the runs that this case reads as the reads of the 2 snapshots and the leak check.
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name))
            trace = fixture.tmp / "trace2"
            # The values below, which the docstring lists, differ from those of the script's settings, so
            # a run of git that does not turn them off records them, and a script that turns off only the
            # first filter driver fails.
            env = configured(fixture.env, {"filter.probe.clean": "false", "filter.probe.smudge": "false",
                                           "filter.probe.process": "false", "filter.second.clean": "false",
                                           "filter.second.smudge": "false", "filter.second.process": "false",
                                           "filter.second.required": "true", "gc.auto": "1",
                                           "maintenance.auto": "true",
                                           "core.fsmonitor": str(fixture.tmp / "fsmonitor"),
                                           "core.attributesFile": str(fixture.tmp / "attributes")})
            keys = [env[f"GIT_CONFIG_KEY_{index}"] for index in range(int(env["GIT_CONFIG_COUNT"]))]
            (fixture.tmp / "git-hooks").mkdir()
            env[f"GIT_CONFIG_VALUE_{keys.index('core.hooksPath')}"] = str(fixture.tmp / "git-hooks")
            env.update(GIT_TRACE2_EVENT=str(trace),
                       GIT_TRACE2_CONFIG_PARAMS="core.hooksPath,core.fsmonitor,core.attributesFile,filter.*",
                       GIT_TRACE2_ENV_VARS="GIT_NO_LAZY_FETCH,GIT_ATTR_NOSYSTEM,GIT_ATTR_SOURCE")
            code, out, err = run_script(fixture.script, env)
            self.assertEqual((code, SUCCESS in out), (0, True), f"exit {code}\n{out}{err}")
            runs = {}
            for line in lines_of(trace):
                event = json.loads(line)
                run = runs.setdefault(event["sid"], {"argv": None, "params": {}, "children": []})
                if event["event"] == "start":
                    run["argv"] = event["argv"][1:]
                elif event["event"] == "def_param":
                    run["params"][event["param"]] = event["value"]
                elif event["event"] == "child_start":
                    run["children"].append(event.get("argv"))
            off = {"core.hookspath": "/dev/null", "core.fsmonitor": "false", "filter.probe.clean": "",
                   "filter.probe.smudge": "", "filter.probe.process": "", "filter.probe.required": "false",
                   "filter.second.clean": "", "filter.second.smudge": "", "filter.second.process": "",
                   "filter.second.required": "false", "core.attributesfile": "/dev/null",
                   "GIT_ATTR_NOSYSTEM": "1", "GIT_ATTR_SOURCE": EMPTY_TREE, "GIT_NO_LAZY_FETCH": "1"}
            early = ("core.hookspath", "core.fsmonitor", "GIT_NO_LAZY_FETCH")
            reads = {"symbolic-ref", "rev-parse", "for-each-ref"}
            # The 4 runs that the docstring exempts from all but the early settings, each in the argument
            # form that the script gives it, after the options of git_off, with the GIT_ATTR_SOURCE that it
            # runs with.
            git_off = ["--no-pager", "-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false"]
            exempt = {("config", "--name-only", "--get-regexp", "^filter\\."): None,
                      ("rev-parse", "--git-path", "info/attributes"): None,
                      ("hash-object", "-t", "tree", "--stdin"): None,
                      ("check-attr", "filter", "--", "tools/release-dry-run.sh"): ".."}
            exempted = []
            seen = []
            for run in runs.values():
                argv = run["argv"] or []
                if argv[:2] == ["-C", str(fixture.main)] and argv[2] in reads or "--contains" in argv:
                    self.assertEqual((run["params"].get("GIT_NO_LAZY_FETCH"), run["children"]), ("1", []),
                                     f"the read {argv} ran without lazy fetching turned off, or started a program")
                    continue
                seen.append(" ".join(argv))
                wanted = off
                form = tuple(argv[len(git_off):]) if argv[:len(git_off)] == git_off else None
                if (form in exempt and form not in exempted
                        and run["params"].get("GIT_ATTR_SOURCE") == exempt[form]):
                    exempted.append(form)
                    wanted = {key: off[key] for key in early}
                self.assertEqual({key: run["params"].get(key) for key in wanted}, wanted,
                                 f"git {' '.join(argv)} ran without every program turned off")
                # The docstring states which programs a run of git may start; a run of git that it starts
                # is checked in turn by this loop.
                for child in run["children"]:
                    self.assertTrue(child and child[0] == "git" and child[1:2] not in (["gc"], ["maintenance"],
                                                                                    ["fetch"]),
                                    f"git {' '.join(argv)} started {child}")
            for call in ("config --name-only --get-regexp", "rev-parse --git-path info/attributes",
                         "hash-object -t tree --stdin", "check-attr filter --", "show HEAD:", "worktree add --detach",
                         "add -u", "write-tree", "rev-parse --verify HEAD", "commit-tree -p", "update-ref --no-deref",
                         "ls-tree -r --name-only", "check-attr --source", "worktree remove --force"):
                self.assertTrue(any(call in run for run in seen), f"no run of git {call} was recorded: {seen}")


# The bound in seconds on each process of the hosted-state cases, which run the real packager, writer,
# gates and dry run in place of the quick stand-ins.
HOSTED_TIMEOUT = 480
# The git wrapper of the hosted-state cases. On the exit cleanup's git worktree remove it records, in the
# case's folder, the path given, the entries of site/downloads/, copies of the 3 files that step 4
# searches for a removed zip and a copy of the instructions page, all read from that worktree, and then
# runs the real git for every call.
HOSTED_GIT = """#!/bin/sh
previous=
last=
remove=
for arg in "$@"; do
  if [ "${{previous}}" = worktree ] && [ "${{arg}}" = remove ]; then remove=yes; fi
  previous="${{arg}}"
  last="${{arg}}"
done
if [ -n "${{remove}}" ]; then
  printf '%s\\n' "${{last}}" >> {case}/removed || exit 97
  ls -A "${{last}}/site/downloads" > {case}/downloads || exit 97
  cp "${{last}}/site/_headers" "${{last}}/site/_redirects" "${{last}}/site-src/site.json" \\
    "${{last}}/site/for-ai/index.html" {case}/ || exit 97
fi
exec {real} "$@"
"""
# The grep stand-in of the fault case. When step 4 searches site/_redirects for the plugin latest line,
# which comes before its check of the evicted files, it makes the run's fault once, and it then runs the
# real grep for every call.
HOSTED_GREP = """#!/bin/sh
if [ "$#" -eq 3 ] && [ "$1" = -qxF ] && [ "$2" = {latest} ] && [ "$3" = site/_redirects ] \\
    && [ ! -e {case}/faulted ]; then
  : > {case}/faulted || exit 97
  {fault} || exit 97
fi
exec {real} "$@"
"""
# The grep stand-in of the copy case. At the read of the zero placeholder, which the pre-tag placeholder
# step makes in its throwaway copy, it records, in the case's folder, the folder that it runs in and the
# entries of site/downloads/ there, and it runs the real grep for every call.
HOSTED_COPY_GREP = """#!/bin/sh
if [ "$#" -eq 3 ] && [ "$1" = -q ] && [ "$2" = {record} ] && [ "$3" = site-src/release.json ]; then
  pwd >> {case}/copy-folder || exit 97
  ls -A site/downloads > {case}/copy-downloads || exit 97
fi
exec {real} "$@"
"""
# The commands of the stand-ins of the copy-failure case, the gate-removal case, the folder-signal case and
# the folder-removal case, which the docstring describes: each stand-in runs its commands and then the real
# tool, for every call that they do not end.
HOSTED_CP = """if [ "$#" -eq 3 ] && [ "$1" = -R ] && [ "$2" = . ] && [ "${{3##*/}}" = tree ]; then
  printf '%s\\n' "$3" >> {case}/refused || exit 97
  exit 1
fi
"""
HOSTED_PYTHON = """if [ "$*" = '-I tools/check-release-links.py' ] && [ "$(basename "$(pwd)")" = tree ]; then
  dirname "$(pwd)" >> {case}/refused || exit 97
  exit 7
fi
"""
HOSTED_RM = """if [ "$#" -eq 2 ] && [ "$1" = -rf ] && [ -f {case}/refused ] && [ "$2" = "$(cat {case}/refused)" ]; then
  exit 1
fi
"""
HOSTED_LATER_RM = """if [ "$#" -eq 2 ] && [ "$1" = -rf ] && [ -d "$2/tree" ] && [ ! -e {case}/signalled ]; then
  printf '%s\\n' "$2" >> {case}/signalled || exit 97
  {real} -rf "$2" || exit 97
  mkdir "$2" || exit 97
  printf 'later\\n' > "$2/later" || exit 97
  kill -TERM "${{PPID}}" || exit 97
  exit 0
fi
"""
HOSTED_STEP_RM = """if [ "$#" -eq 2 ] && [ "$1" = -rf ] && [ -d "$2/tree" ] && [ ! -e {case}/refused ]; then
  printf '%s\\n' "$2" >> {case}/refused || exit 97
  exit 1
fi
"""


def versions_below(version: str, count: int) -> list:
    """The count versions below version, an X.Y.Z, at which hosted_tree writes its kept pairs, nearest
    first, each 1 patch level below the one before it. A patch level that would go below 0 becomes 9 and
    lowers the minor number by 1, and a minor number that would go below 0 becomes 9 and lowers the major
    number by 1. A version with fewer than count such versions below it fails the test."""
    numbers = [int(part) for part in version.split(".")]
    found = []
    for _ in range(count):
        place = 2
        while place >= 0 and numbers[place] == 0:
            numbers[place] = 9
            place -= 1
        if place < 0:
            raise AssertionError(f"version {version} has fewer than {count} versions below it for the older pairs")
        numbers[place] -= 1
        found.append(".".join(str(number) for number in numbers))
    return found


# The 6 programs that hold the latch of the flat zip, each with the start of the 1 line that assigns it.
FLAT_CARRIERS = (("tools/set-release-links.py", "FIRST_FLAT_VERSION = "),
                 ("tools/check-release-links.py", "FIRST_FLAT_VERSION = "),
                 ("tools/check-headers.py", "FIRST_FLAT_VERSION = "),
                 ("tools/check-release-checksum-live.py", "FIRST_FLAT_VERSION = "),
                 ("tools/release-dry-run.sh", "first_flat_version="),
                 ("tools/release-package.sh", "first_flat_version="))


def flat_due(version: str, latch: str) -> bool:
    """Whether version is due at latch: each is X.Y.Z, each number without a leading zero, and version is not
    below latch. While latch is the empty string, no version is due."""
    read = [re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", text) for text in (version, latch)]
    return all(read) and [int(part) for part in read[0].groups()] >= [int(part) for part in read[1].groups()]


def hosted_names(version: str, latch: str) -> list:
    """The 4 file names of the hosted pair of version and after them, when version is due at latch, those of its
    flat zip and of the sidecar of that zip, 6 names."""
    names = [f"cleanlanguage-{version}.zip", f"cleanlanguage-{version}.zip.sha256",
             f"cleanlanguage-plugin-{version}.zip", f"cleanlanguage-plugin-{version}.zip.sha256"]
    if flat_due(version, latch):
        names += [f"cleanlanguage-flat-{version}.zip", f"cleanlanguage-flat-{version}.zip.sha256"]
    return names


def latch_of(root: Path) -> str:
    """The value that tools/set-release-links.py of root assigns to FIRST_FLAT_VERSION, in 1 line."""
    found = re.findall(r'^FIRST_FLAT_VERSION = "([0-9.]*)"$',
                       (root / "tools" / "set-release-links.py").read_bytes().decode("utf-8"), re.M)
    if len(found) != 1:
        raise AssertionError(f"tools/set-release-links.py of {root} assigns FIRST_FLAT_VERSION {len(found)} times")
    return found[0]


def hosted_tree(tmp: Path, env: dict, today: str, source: Path = REPO_ROOT, name: str = "hosted",
                older: int = 0, flat: str | None = None) -> tuple:
    """Build in tmp/name the hosted repository that the docstring paragraph of the hosted-state cases
    describes, from source, the checkout unless a case names another repository, with older synthetic kept
    pairs committed under the new pair, and return its path and the version that it hosts. Given flat, a flat
    hosted case's value, each of FLAT_CARRIERS holds it in the tree. The tree follows the latch that it
    holds (latch_of): each version that is due at it is hosted with its flat zip and the sidecar of that zip."""
    root = tmp / name
    git = real_git(env)

    def step(*args: str) -> str:
        code, out, err = run_bounded(list(args), env, root, HOSTED_TIMEOUT)
        if code != 0:
            raise AssertionError(f"{' '.join(args)} exited {code} while the hosted tree was built\n{out}{err}")
        return out

    # The page metadata gate reads the history of each page, so the hosted tree is a clone, with the
    # tracked files of the source written over it.
    code, out, err = run_bounded([git, "clone", "-q", "--no-local", str(source), str(root)], env, tmp,
                                 HOSTED_TIMEOUT)
    if code != 0:
        raise AssertionError(f"git clone of {source} exited {code}\n{out}{err}")
    step(git, "switch", "-q", "-c", "hosting")
    code, out, err = run_bounded([git, "-C", str(source), "ls-files", "-z", "-s"], env, source)
    if code != 0:
        raise AssertionError(f"git ls-files exited {code} in {source}\n{err}")
    for entry in filter(None, out.split("\0")):
        stage, path = entry.split("\t", 1)
        mode = stage.split(" ", 1)[0]
        if mode not in ("100644", "100755"):
            raise AssertionError(f"{path} is tracked with mode {mode}, which the hosted tree does not copy")
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((source / path).read_bytes())
        target.chmod(0o755 if mode == "100755" else 0o644)
    if flat is not None:
        for relative, line in FLAT_CARRIERS:
            carrier = root / relative
            carrier.write_bytes(planted(carrier.read_bytes().decode("utf-8"), line, flat, relative).encode("utf-8"))
    latch = latch_of(root)
    step(git, "add", "-A")
    if step(git, "status", "--porcelain", "--untracked-files=all"):
        step(git, "commit", "-q", "-m", "The uncommitted changes of the checkout")
    skill = (root / "cleanlanguage/skills/cleanlanguage/SKILL.md").read_text(encoding="utf-8")
    version = re.search(r"^Version:[ \t]*([0-9]+\.[0-9]+\.[0-9]+)", skill, re.M)
    released = re.search(r"^Released:[ \t]*([0-9]{4}-[0-9]{2}-[0-9]{2})", skill, re.M)
    if version is None or released is None:
        raise AssertionError("SKILL.md of the revision under test holds no Version: or no Released: line")
    version, released = version.group(1), released.group(1)
    step("bash", "--noprofile", "--norc", "tools/release-package.sh", "--tag", f"v{version}",
         "--release-date", released)
    plugin = f"cleanlanguage-plugin-{version}.zip"
    skill = f"cleanlanguage-{version}.zip"
    downloads = root / "site" / "downloads"
    # A source in the pre-tag window, or in the published state of an earlier release, already hosts files
    # of the 2 zip families. This builder puts the tree into a fresh hosted state of its own, so each such
    # regular file goes first, whichever family and version it belongs to; an entry of such a name that is
    # not a regular file is left, so the writer refuses it.
    for pattern in ("cleanlanguage-[0-9]*.zip", "cleanlanguage-[0-9]*.zip.sha256",
                    "cleanlanguage-plugin-*.zip", "cleanlanguage-plugin-*.zip.sha256",
                    "cleanlanguage-flat-*.zip", "cleanlanguage-flat-*.zip.sha256"):
        for previous in sorted(downloads.glob(pattern)):
            if previous.is_file() and not previous.is_symlink():
                previous.unlink()
    # older synthetic kept pairs at the versions below version that versions_below gives, each complete, with
    # each sidecar giving its zip's digest, as the writer and check 9 demand of a kept pair, and each that is
    # due at the latch with a flat zip and its sidecar in the same form.
    for kept in versions_below(version, older):
        kept_zips = [(f"cleanlanguage-{kept}.zip", f"skill {kept}\n".encode("ascii")),
                     (f"cleanlanguage-plugin-{kept}.zip", f"plugin {kept}\n".encode("ascii"))]
        if flat_due(kept, latch):
            kept_zips.append((f"cleanlanguage-flat-{kept}.zip", f"flat {kept}\n".encode("ascii")))
        for kept_name, data in kept_zips:
            (downloads / kept_name).write_bytes(data)
            (downloads / f"{kept_name}.sha256").write_text(
                f"{hashlib.sha256(data).hexdigest()}  {kept_name}\n", encoding="utf-8")
    shutil.copyfile(root / "dist" / skill, downloads / skill)
    shutil.copyfile(root / "dist" / plugin, downloads / plugin)
    checksum = (root / "dist" / f"{skill}.sha256").read_text(encoding="utf-8").split(" ")[0]
    plugin_checksum = (root / "dist" / f"{plugin}.sha256").read_text(encoding="utf-8").split(" ")[0]
    # The writer takes --flat-checksum exactly when the version is due, with the flat zip of the build committed
    # beside the 2 others.
    flat_option = []
    if flat_due(version, latch):
        flat_zip = f"cleanlanguage-flat-{version}.zip"
        shutil.copyfile(root / "dist" / flat_zip, downloads / flat_zip)
        flat_option = ["--flat-checksum",
                       (root / "dist" / f"{flat_zip}.sha256").read_text(encoding="utf-8").split(" ")[0]]
    step(sys.executable, "-I", "tools/set-release-links.py", "--version", version, "--tag", f"v{version}",
         "--checksum", checksum, "--plugin-checksum", plugin_checksum, *flat_option, "--date", today)
    for gate in (("tools/check-release-links.py",), ("tools/check-headers.py",), ("tools/build-site.py", "--check")):
        step(sys.executable, "-I", *gate)
    shutil.rmtree(root / "dist")
    step(sys.executable, "-I", "tools/generate-sitemap.py", "--write")
    step(git, "add", "-A")
    # A source that already hosts this release's zips, built in the same 2-second zip time stamp as this
    # rebuild, is left unchanged by every step above, and git commit refuses to make a commit that changes
    # nothing, so the hosting commit is made only when the tree differs, as the commit above is.
    if step(git, "status", "--porcelain", "--untracked-files=all"):
        step(git, "commit", "-q", "-m", f"Host the zip pair of release {version}")
    left = step(git, "status", "--porcelain", "--untracked-files=all")
    if left:
        raise AssertionError(f"the hosting commit left changes in the hosted tree:\n{left}")
    for hosted_name in (plugin, skill, f"{skill}.sha256", f"{plugin}.sha256", *hosted_names(version, latch)[4:]):
        if step(git, "ls-files", "--", f"site/downloads/{hosted_name}") != f"site/downloads/{hosted_name}\n":
            raise AssertionError(f"the hosting commit does not hold site/downloads/{hosted_name}")
    return root, version


class HostedStateCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # The writer's date and the dry run's are both the day the case runs, read once here.
        cls.today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.tmp = Path(folder.name)
        # The commits of the hosted tree carry the time at which they are made, as those of a hosting pull
        # request do, so the fixed commit dates of the other cases are left out.
        cls.env = {key: value for key, value in environment(cls.tmp).items()
                   if key not in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE")}
        cls.env["DRY_DATE"] = cls.today
        cls.root, cls.version = hosted_tree(cls.tmp, cls.env, cls.today, older=4)
        cls.latch = latch_of(cls.root)
        major_minor, patch = cls.version.rsplit(".", 1)
        cls.dry_version = f"{major_minor}.{int(patch) + 1}"
        cls.oldest = versions_below(cls.version, 4)[-1]
        cls.old = f"site/downloads/cleanlanguage-plugin-{cls.oldest}.zip"
        cls.new = f"site/downloads/cleanlanguage-plugin-{cls.dry_version}.zip"
        cls.success = (f"release-dry-run: every step, gate, and assertion passed for v{cls.dry_version} "
                       "(nothing was published).\n")

    @classmethod
    def pair_of(cls, version: str) -> list:
        """The file names of the hosted pair of version: 4, or 6 when version is due at the latch that the
        hosted tree holds (hosted_names)."""
        return hosted_names(version, cls.latch)

    def dry_run(self, name: str, fault: str = "", copy: bool = False, stand_ins: tuple = ()):
        """Run the hosted tree's own copy of the script with the git wrapper and, given fault, the grep
        stand-in of the fault case or, given copy, that of the copy case, or, given stand_ins, a stand-in
        for each (tool, commands) of it, all written to a folder named name, first on PATH, and return
        that folder and what run_bounded returns."""
        case = self.tmp / name
        case.mkdir()
        (case / "git").write_text(HOSTED_GIT.format(case=shlex.quote(str(case)),
                                                    real=shlex.quote(real_git(self.env))), encoding="utf-8")
        (case / "git").chmod(0o755)
        if fault:
            latest = (f"/downloads/cleanlanguage-plugin-latest.zip /downloads/cleanlanguage-plugin-"
                      f"{self.dry_version}.zip 302")
            real_grep = shutil.which("grep", path=self.env["PATH"])
            self.assertIsNotNone(real_grep, "no grep on PATH")
            (case / "grep").write_text(HOSTED_GREP.format(latest=shlex.quote(latest), case=shlex.quote(str(case)),
                                                          fault=fault, real=shlex.quote(real_grep)),
                                       encoding="utf-8")
            (case / "grep").chmod(0o755)
        if copy:
            real_grep = shutil.which("grep", path=self.env["PATH"])
            self.assertIsNotNone(real_grep, "no grep on PATH")
            record = '"checksum": "' + "0" * 64 + '"'
            (case / "grep").write_text(HOSTED_COPY_GREP.format(record=shlex.quote(record),
                                                               case=shlex.quote(str(case)),
                                                               real=shlex.quote(real_grep)), encoding="utf-8")
            (case / "grep").chmod(0o755)
        for tool, commands in stand_ins:
            real = shutil.which(tool, path=self.env["PATH"])
            self.assertIsNotNone(real, f"no {tool} on PATH")
            (case / tool).write_text("#!/bin/sh\n" + commands.format(case=shlex.quote(str(case)),
                                                                     real=shlex.quote(real))
                                     + f"exec {shlex.quote(real)} \"$@\"\n", encoding="utf-8")
            (case / tool).chmod(0o755)
        env = dict(self.env)
        env["PATH"] = str(case) + os.pathsep + env["PATH"]
        return case, run_bounded(["bash", "--noprofile", "--norc", "tools/release-dry-run.sh"], env, self.root,
                                 HOSTED_TIMEOUT)

    def test_a_copy_of_the_worktree_that_fails_leaves_no_temporary_folder(self):
        # The docstring describes this case: the cp stand-in fails the copy of the worktree of step 1d, so
        # the run ends while the temporary folder of that step is there, and only the exit cleanup removes it.
        before = temporary_files(self.tmp)
        case, (code, out, err) = self.dry_run("copy-failure", stand_ins=(("cp", HOSTED_CP),))
        refused = lines_of(case / "refused") if (case / "refused").exists() else []
        self.assertEqual([Path(target).parent.parent for target in refused], [self.tmp],
                         f"the cp stand-in did not refuse 1 copy into a folder of TMPDIR\n{out}{err}")
        self.assertEqual(code, 1, f"the run with the failing copy exited {code}, not 1\n{out}{err}")
        self.assertEqual(last_line(err), "release-dry-run: could not copy the worktree for the pre-tag "
                         "placeholder state", f"the run did not end at the copy of step 1d\n{out}{err}")
        self.assertEqual(temporary_files(self.tmp), before,
                         "the run left in its TMPDIR an entry that mktemp names, which was not there before it")

    def test_a_gate_refusal_is_reported_when_the_temporary_folder_cannot_be_removed(self):
        # The docstring describes this case: the python3 stand-in refuses the first gate of step 1d in the
        # throwaway copy, and the rm stand-in refuses the removal of the temporary folder of that step.
        case, (code, out, err) = self.dry_run("gate-removal",
                                              stand_ins=(("python3", HOSTED_PYTHON), ("rm", HOSTED_RM)))
        refused = lines_of(case / "refused") if (case / "refused").exists() else []
        self.assertEqual(len(refused), 1, "the python3 stand-in did not refuse the gate once, in the throwaway "
                         f"copy\n{out}{err}")
        self.assertEqual(code, 1, f"the run with the refused gate exited {code}, not 1\n{out}{err}")
        self.assertEqual(err.split("\n")[-3:],
                         ["release-dry-run: a gate refused the pre-tag placeholder state (exit 7), which a "
                          "version-bump pull request ships",
                          f"release-dry-run: the exit cleanup could not remove the folder {refused[0]}", ""],
                         "the run did not end with the message of the refused gate and then that of the exit "
                         f"cleanup\n{out}{err}")

    def test_a_signal_during_the_removal_of_the_temporary_folder_removes_no_later_folder(self):
        # The docstring describes this case: at the removal of the temporary folder of step 1d by that step,
        # the rm stand-in removes it, makes a new folder under its name and ends the run with TERM.
        case, (code, out, err) = self.dry_run("folder-signal", stand_ins=(("rm", HOSTED_LATER_RM),))
        signalled = lines_of(case / "signalled") if (case / "signalled").exists() else []
        self.assertEqual([Path(folder).parent for folder in signalled], [self.tmp],
                         f"the rm stand-in did not act once, on a folder of TMPDIR\n{out}{err}")
        self.assertEqual(code, -signal.SIGTERM, f"the run did not end by TERM\n{out}{err}")
        later = Path(signalled[0])
        self.assertTrue(later.is_dir() and not later.is_symlink(),
                        f"the run removed the folder made later under the name {later}\n{out}{err}")
        self.assertEqual(sorted(entry.name for entry in later.iterdir()), ["later"],
                         "the folder left under that name does not hold only the file made later")
        self.assertTrue(holds_exactly(later / "later", b"later\n"),
                        "the file left in that folder is not the file made later")

    def test_a_temporary_folder_that_the_step_cannot_remove_fails_the_run_with_its_name(self):
        # The docstring describes this case: the rm stand-in refuses the removal of the temporary folder of
        # step 1d by that step, the first removal of a folder that holds a folder named tree.
        case, (code, out, err) = self.dry_run("folder-removal", stand_ins=(("rm", HOSTED_STEP_RM),))
        refused = lines_of(case / "refused") if (case / "refused").exists() else []
        self.assertEqual([Path(folder).parent for folder in refused], [self.tmp],
                         f"the rm stand-in did not refuse 1 removal, of a folder of TMPDIR\n{out}{err}")
        self.assertEqual(code, 1, f"the run with the refused removal exited {code}, not 1\n{out}{err}")
        self.assertEqual(last_line(err), f"release-dry-run: could not remove the folder {refused[0]} of the "
                         "pre-tag placeholder state", "the run did not end at the removal of step 1d with a "
                         f"message that names the folder\n{out}{err}")

    def test_the_copy_of_the_pre_tag_state_holds_the_evicted_pair(self):
        # The docstring describes this case. The hosted tree holds 5 pairs, the cap, so step 1a evicts the
        # oldest from the worktree, while the copy of step 1d must hold what a version-bump pull request
        # ships: every hosted entry, that pair included, and not the dry-run version's pair.
        before = sorted(entry.name for entry in (self.root / "site" / "downloads").iterdir())
        for name in self.pair_of(self.oldest):
            self.assertIn(name, before)
        for name in self.pair_of(self.dry_version):
            self.assertNotIn(name, before)
        case, (code, out, err) = self.dry_run("copy", copy=True)
        self.assertEqual(code, 0, f"the dry run of the hosted tree exited {code}\n{out}{err}")
        self.assertIn(self.success, out, f"the dry run of the hosted tree printed no success line\n{out}{err}")
        self.assertTrue((case / "copy-folder").exists(), f"the grep stand-in made no record\n{out}{err}")
        folders = lines_of(case / "copy-folder")
        self.assertEqual(len(folders), 1, f"the read of the zero placeholder ran {len(folders)} times")
        self.assertEqual(Path(folders[0]).name, "tree",
                         f"the read of the zero placeholder ran in {folders[0]}, not in the throwaway copy")
        held = sorted(lines_of(case / "copy-downloads"))
        for name in self.pair_of(self.oldest):
            self.assertIn(name, held,
                          f"site/downloads/ of the copy of step 1d lacks {name}, a file of the pair of "
                          f"{self.oldest}, which step 1a evicts from the worktree and a version-bump pull "
                          "request still ships")
        self.assertEqual(held, before,
                         "site/downloads/ of the copy of step 1d does not hold the entries of the hosted tree, "
                         "which a version-bump pull request ships as they are")

    def test_a_hosted_tree_passes_with_the_oldest_pair_evicted_and_the_cap_kept(self):
        # The docstring describes this case. The committed hosted tree holds 5 pairs, the cap, and names the
        # oldest pair's files in site/_headers and site-src/site.json (site/_redirects names only the current
        # pair's), so their absence after the run shows the eviction of a pair above the cap.
        old_name = self.old.removeprefix("site/")
        for path in ("site/_headers", "site-src/site.json"):
            self.assertIn(old_name, (self.root / path).read_text(encoding="utf-8"),
                          f"the hosted tree's {path} does not name {old_name}, so its absence after the run "
                          "shows nothing")
        before = sorted(entry.name for entry in (self.root / "site" / "downloads").iterdir())
        for name in self.pair_of(self.oldest):
            self.assertIn(name, before)
        case, (code, out, err) = self.dry_run("passing")
        self.assertEqual(code, 0, f"the dry run of the hosted tree exited {code}\n{out}{err}")
        self.assertIn(self.success, out, f"the dry run of the hosted tree printed no success line\n{out}{err}")
        removed = lines_of(case / "removed")
        self.assertEqual(len(removed), 1, f"the exit cleanup asked git to remove a worktree {len(removed)} times")
        wanted = sorted(set(before) - set(self.pair_of(self.oldest)) | set(self.pair_of(self.dry_version)))
        self.assertEqual(lines_of(case / "downloads"), wanted,
                         f"site/downloads/ of the dry run's worktree, as the run left it, is not the hosted entries "
                         f"with the pair of {self.oldest} replaced by the pair of {self.dry_version}")
        for name in ("_headers", "_redirects", "site.json"):
            text = (case / name).read_text(encoding="utf-8")
            self.assertNotIn(f"cleanlanguage-{self.oldest}.zip", text,
                             f"{name} of the dry run's worktree still names a file of the pair of {self.oldest}")
            self.assertNotIn(old_name, text, f"{name} of the dry run's worktree still names {old_name}")
        for name in ("_headers", "site.json"):
            text = (case / name).read_text(encoding="utf-8")
            for hosted_name in self.pair_of(self.dry_version):
                self.assertIn(hosted_name, text,
                              f"{name} of the dry run's worktree does not name {hosted_name}")
        redirects = (case / "_redirects").read_text(encoding="utf-8")
        self.assertIn(f"/download /downloads/cleanlanguage-{self.dry_version}.zip 302\n", redirects)
        self.assertIn(self.new.removeprefix("site/"), redirects,
                      f"_redirects of the dry run's worktree does not name {self.new.removeprefix('site/')}")
        instructions_page = (case / "index.html").read_text(encoding="utf-8")
        self.assertIn(f"Version: {self.dry_version}", instructions_page,
                      "the instructions page of the dry run's worktree does not name the dry-run version, so "
                      "the run did not reconcile the portable renderings and rebuild the page")
        self.assertNotIn(f"Version: {self.version}", instructions_page,
                         f"the instructions page of the dry run's worktree still names version {self.version}")

    def test_a_removed_zip_left_in_place_or_still_named_fails_at_step_4(self):
        # The docstring describes this case: the grep stand-in, its 4 faults and the message each must end with.
        old_name = self.old.removeprefix("site/")
        line = shlex.quote(f"# {old_name}")
        faults = (
            ("zip", f"cp {shlex.quote(str(self.root / self.old))} {shlex.quote(self.old)}",
             f"release-dry-run: {self.old} is still in place after the flip"),
        ) + tuple(
            (path, f"printf '%s\\n' {line} >> {path}",
             f"release-dry-run: {path} still names the removed {self.old} after the flip")
            for path in ("site/_headers", "site/_redirects", "site-src/site.json"))
        for name, fault, message in faults:
            with self.subTest(fault=name):
                case, (code, out, err) = self.dry_run(f"fault-{name.replace('/', '-')}", fault)
                self.assertTrue((case / "faulted").exists(), f"the grep stand-in made no fault\n{out}{err}")
                self.assertEqual(code, 1, f"the run with the fault {name} exited {code}, not 1\n{out}{err}")
                self.assertNotIn(self.success, out)
                self.assertEqual(last_line(err), message, f"the run with the fault {name} did not end at the "
                                 f"check of the removed zips of step 4\n{out}{err}")

    def source_step(self, source: Path, *args: str, env: dict | None = None) -> str:
        """Run args in source, a repository that a source case builds, bounded as each process of the
        hosted-state cases is, and return its standard output; a run that exits otherwise than 0 fails."""
        code, out, err = run_bounded(list(args), self.env if env is None else env, source, HOSTED_TIMEOUT)
        self.assertEqual(code, 0, f"{' '.join(args)} exited {code} in {source}\n{out}{err}")
        return out

    def source_clone(self, name: str) -> Path:
        """Clone the hosted tree to the folder name, for a source case, on a branch of that name, since
        hosted_tree makes the branch hosting in its clone of the source, and return its path."""
        source = self.tmp / name
        code, out, err = run_bounded([real_git(self.env), "clone", "-q", "--no-local", str(self.root), str(source)],
                                     self.env, self.tmp, HOSTED_TIMEOUT)
        self.assertEqual(code, 0, f"git clone of the hosted tree exited {code}\n{out}{err}")
        self.source_step(source, real_git(self.env), "switch", "-q", "-c", name)
        return source

    def test_a_source_in_the_pre_tag_window_is_hosted_with_its_previous_zip_removed(self):
        # The docstring describes this case. The source is the hosted tree with the version bump of the next
        # release committed: SKILL.md, the short skill and both plugin manifests at that version, the Released
        # line of both skills the day of the run, and the writer run with the zero placeholder, so the hosted
        # plugin side keeps the zip of the hosted release, which check-release-links must pass as the pre-tag
        # window.
        git = real_git(self.env)
        source = self.source_clone("pre-tag-source")
        # The packager holds the short skill to the version and the Released date of SKILL.md, so the bump
        # stamps both; the Released line of SKILL.md ends in a hard break of 2 spaces, the short skill's in none.
        for name, line_end in (("cleanlanguage/skills/cleanlanguage/SKILL.md", "  "),
                               ("cleanlanguage/skills/cleanlanguage-8k/SKILL.md", "")):
            skill = source / name
            lines = skill.read_bytes().decode("utf-8").split("\n")
            at = next(index for index, line in enumerate(lines) if line.startswith("Version:"))
            lines[at] = re.sub(r"[0-9][0-9.]*", self.dry_version, lines[at], count=1)
            self.assertTrue(lines[at + 1].startswith("Released:"), f"{name} holds no Released: line after Version:")
            lines[at + 1] = f"Released: {self.today}{line_end}"
            skill.write_bytes("\n".join(lines).encode("utf-8"))
        for manifest in ("cleanlanguage/.claude-plugin/plugin.json", "cleanlanguage/plugin.json"):
            data = json.loads((source / manifest).read_text(encoding="utf-8"))
            data["version"] = self.dry_version
            (source / manifest).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        self.source_step(source, sys.executable, "-I", "tools/set-release-links.py", "--version", self.dry_version,
                         "--tag", f"v{self.dry_version}", "--checksum", "0" * 64, "--date", self.today)
        self.source_step(source, sys.executable, "-I", "tools/generate-sitemap.py", "--write")
        self.source_step(source, sys.executable, "-I", "tools/check-release-links.py")
        self.source_step(source, git, "add", "-A")
        self.source_step(source, git, "commit", "-q", "-m", f"Bump to {self.dry_version}")
        tracked = self.source_step(source, git, "ls-files", "--", "site/downloads/cleanlanguage-plugin-*")
        self.assertIn(f"site/downloads/cleanlanguage-plugin-{self.version}.zip\n", tracked,
                      f"the source does not host the plugin zip of {self.version}")
        self.assertNotIn(self.new, tracked, f"the source already hosts {self.new}")
        root, version = hosted_tree(self.tmp, self.env, self.today, source=source, name="hosted-from-pre-tag")
        self.assertEqual(version, self.dry_version)
        self.assertEqual(self.source_step(root, git, "ls-files", "--", "site/downloads/cleanlanguage-plugin-*"),
                         f"{self.new}\n{self.new}.sha256\n",
                         f"the hosting commit does not host {self.new} and its sidecar alone on the plugin side")
        self.assertIn(Path(self.new).name, (root / "site/downloads/SHA256SUMS").read_text(encoding="utf-8"))

    def test_a_source_that_the_rebuild_leaves_unchanged_gets_no_commit(self):
        # The docstring describes this case. The source is the hosted tree with its hosting commit made again,
        # with the same tree and parent, at the commit time of that parent, of which the packager stamped the
        # hosted zips, so the rebuild gives the same zips and every step leaves the tree as it is.
        git = real_git(self.env)
        source = self.source_clone("same-stamp-source")
        tree = self.source_step(source, git, "rev-parse", "--verify", "HEAD^{tree}").strip()
        parent = self.source_step(source, git, "rev-parse", "--verify", "HEAD^").strip()
        stamp = "@" + self.source_step(source, git, "show", "-s", "--format=%ct", parent).strip() + " +0000"
        env = dict(self.env, GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp)
        again = self.source_step(source, git, "commit-tree", "-p", parent, "-m", "Host the plugin zip again", tree,
                                 env=env).strip()
        self.source_step(source, git, "reset", "-q", "--hard", again)
        root, version = hosted_tree(self.tmp, self.env, self.today, source=source, name="hosted-same-stamp",
                                    older=4)
        self.assertEqual(version, self.version)
        self.assertEqual(self.source_step(root, git, "rev-parse", "--verify", "HEAD").strip(), again,
                         "hosted_tree made a commit on a source that the rebuild leaves unchanged")


class KeptVersionCases(unittest.TestCase):
    def test_the_kept_versions_are_below_a_release_of_any_patch_level(self):
        # The docstring describes this case.
        self.assertEqual(versions_below("1.0.19", 4), ["1.0.18", "1.0.17", "1.0.16", "1.0.15"])
        self.assertEqual(versions_below("1.1.0", 4), ["1.0.9", "1.0.8", "1.0.7", "1.0.6"])
        self.assertEqual(versions_below("2.0.0", 4), ["1.9.9", "1.9.8", "1.9.7", "1.9.6"])
        self.assertEqual(versions_below("1.1.0", 0), [])
        with self.assertRaisesRegex(AssertionError, "^version 0.0.3 has fewer than 4 versions below it "):
            versions_below("0.0.3", 4)

    def test_the_hosted_tree_takes_its_kept_versions_from_versions_below(self):
        # The docstring describes this case, which reads the syntax tree of this file and builds no tree.
        module = ast.parse(Path(__file__).read_text(encoding="utf-8"))
        builders = [node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == "hosted_tree"]
        self.assertEqual(len(builders), 1, "this file does not define hosted_tree once")
        bound = [node for node in ast.walk(builders[0])
                 if isinstance(node, ast.Name) and node.id == "kept" and isinstance(node.ctx, ast.Store)]
        loops = [node for node in ast.walk(builders[0]) if isinstance(node, ast.For) and node.target in bound]
        self.assertEqual((len(bound), len(loops)), (1, 1), "hosted_tree does not bind kept as the target of 1 loop alone")
        self.assertEqual(ast.dump(loops[0].iter),
                         ast.dump(ast.parse("versions_below(version, older)", mode="eval").body),
                         "the loop of hosted_tree does not take kept from versions_below(version, older)")
        names = {"".join(part.value if isinstance(part, ast.Constant) else "{" + ast.unparse(part.value) + "}"
                         for part in node.values)
                 for node in ast.walk(loops[0]) if isinstance(node, ast.JoinedStr)}
        self.assertLessEqual({"cleanlanguage-{kept}.zip", "cleanlanguage-plugin-{kept}.zip"}, names,
                             "the loop of hosted_tree does not name the 2 zips of an older pair by kept")


# The checksums of the plugin archive and of the flat archive that the packager's stand-in builds for version 1.0.1.
DRY_PLUGIN_CHECKSUM = hashlib.sha256(b"plugin archive of 1.0.1\n").hexdigest()
DRY_FLAT_CHECKSUM = hashlib.sha256(b"flat archive of 1.0.1\n").hexdigest()
# The line that a run prints before its success message, for a dry-run version that is due and for one that is not.
FLAT_RAN = "release-dry-run: the flat zip path ran for version 1.0.1, which is due from version {latch}.\n"
FLAT_DID_NOT_RUN = "release-dry-run: the flat zip path did not run; no flat zip is due for version 1.0.1.\n"


class FlatCases(unittest.TestCase):
    def run_flat(self, fixture: Fixture):
        """Run the fixture's copy of the script with the wrappers that the docstring paragraph of the flat cases
        describes, and return what run_bounded returns, the python3 runs of the writer's stand-in, in order,
        the folder with the copy of site/downloads/ that the git wrapper made, or None, and the entries of
        site/downloads/ in the throwaway copy of step 1d, or None."""
        wrapper, case = fixture.tmp / "wrapper", fixture.tmp / "case"
        wrapper.mkdir()
        case.mkdir()
        recording_python(wrapper, fixture.env)
        real_grep = shutil.which("grep", path=fixture.env["PATH"])
        self.assertIsNotNone(real_grep, "no grep on PATH")
        for tool, text in (("git", VERSION_GIT.format(case=shlex.quote(str(case)),
                                                      real=shlex.quote(real_git(fixture.env)))),
                           ("grep", HOSTED_COPY_GREP.format(record=shlex.quote('"checksum": "' + "0" * 64 + '"'),
                                                            case=shlex.quote(str(case)),
                                                            real=shlex.quote(real_grep)))):
            (wrapper / tool).write_text(text, encoding="utf-8")
            (wrapper / tool).chmod(0o755)
        result = run_script(fixture.script, fixture.env, wrapper)
        writer_runs = [event for event in (events(wrapper) if (wrapper / "events").exists() else [])
                       if event.startswith("python3 -I tools/set-release-links.py ")]
        copied = sorted(lines_of(case / "copy-downloads")) if (case / "copy-downloads").exists() else None
        return result, writer_runs, case / "downloads" if (case / "downloads").is_dir() else None, copied

    @staticmethod
    def writer_runs(flat: str) -> list:
        """The 3 runs of the writer's stand-in in a run at the fixture's version, as the python3 wrapper records
        them: with the zero placeholder, the flip and its check, the last 2 with flat, the words of the
        --flat-checksum option with a space after them, or the empty string."""
        start = "python3 -I tools/set-release-links.py --version 1.0.1 --tag v1.0.1 --checksum "
        flip = f"{start}{DRY_CHECKSUM} --plugin-checksum {DRY_PLUGIN_CHECKSUM} {flat}--date {DRY_DATE}"
        return [f"{start}{'0' * 64} --date {DRY_DATE}", flip, f"{flip} --check"]

    @staticmethod
    def flat_names(names) -> list:
        return sorted(name for name in names if name.startswith("cleanlanguage-flat"))

    def test_an_unarmed_dry_run_hosts_no_flat_zip(self):
        # The docstring describes this case: the value planted is the empty string, or a version above the
        # dry-run version.
        for latch in ("", "1.0.2"):
            with self.subTest(latch=latch), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name), flat=latch)
                (code, out, err), writer_runs, downloads, copied = self.run_flat(fixture)
                self.assertEqual((code, printed_success(out)), (0, True), f"exit {code}\n{out}{err}")
                self.assertTrue(out.endswith(FLAT_DID_NOT_RUN + SUCCESS),
                                f"the run did not print that the flat path did not run, and then the success "
                                f"message\n{out}")
                self.assertNotIn("the flat zip path ran", out)
                self.assertEqual(writer_runs, self.writer_runs(""))
                self.assertIsNotNone(downloads, "the git wrapper copied no site/downloads/")
                self.assertEqual(self.flat_names(path.name for path in downloads.iterdir()), [],
                                 "site/downloads/ of the dry run's worktree holds a flat name")
                self.assertEqual(self.flat_names(copied or []), [])

    def test_an_armed_dry_run_passes_the_flat_checksum_twice(self):
        # The docstring describes this case: the value planted is the dry-run version, or the version at HEAD.
        flat = "cleanlanguage-flat-1.0.1.zip"
        for latch in ("1.0.1", "1.0.0"):
            with self.subTest(latch=latch), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name), flat=latch)
                (code, out, err), writer_runs, downloads, copied = self.run_flat(fixture)
                self.assertEqual((code, printed_success(out)), (0, True), f"exit {code}\n{out}{err}")
                self.assertTrue(out.endswith(FLAT_RAN.format(latch=latch) + SUCCESS),
                                f"the run did not print that the flat path ran, and then the success message\n{out}")
                self.assertNotIn("the flat zip path did not run", out)
                self.assertEqual(writer_runs, self.writer_runs(f"--flat-checksum {DRY_FLAT_CHECKSUM} "))
                self.assertIsNotNone(downloads, "the git wrapper copied no site/downloads/")
                held = {path.name: path.read_bytes() for path in downloads.iterdir()}
                self.assertEqual(self.flat_names(held), [flat, f"{flat}.sha256"])
                for hosted_name in hosted_names("1.0.1", latch):
                    self.assertIn(hosted_name, held)
                self.assertEqual(held[flat], b"flat archive of 1.0.1\n")
                self.assertEqual(held[f"{flat}.sha256"], f"{DRY_FLAT_CHECKSUM}  {flat}\n".encode("utf-8"))
                self.assertEqual(held["SHA256SUMS"], f"{DRY_CHECKSUM}  cleanlanguage-1.0.1.zip\n"
                                 f"{DRY_PLUGIN_CHECKSUM}  cleanlanguage-plugin-1.0.1.zip\n".encode("utf-8"),
                                 "SHA256SUMS of the dry run's worktree is not the 2 lines of the skill and plugin zips")
                self.assertIsNotNone(copied, "the grep stand-in made no record of the throwaway copy")
                self.assertEqual([entry for entry in copied if "1.0.1" in entry], [],
                                 "site/downloads/ of the copy of step 1d holds a file of the dry-run version")

    def test_a_build_that_differs_from_the_latch_in_its_flat_outputs_fails(self):
        # The docstring describes this case: (the value in the script, the value in the stand-ins, the message).
        flat = "dist/cleanlanguage-flat-1.0.1.zip"
        for latch, tools_latch, message in (
                ("1.0.1", "", f"release-dry-run: the build did not write {flat}, which is due from version 1.0.1"),
                ("1.0.0", "1.0.2", f"release-dry-run: the build did not write {flat}, which is due from version 1.0.0"),
                ("", "1.0.1", f"release-dry-run: the build wrote {flat} for version 1.0.1, for which no flat zip is due"),
                ("1.0.2", "1.0.1",
                 f"release-dry-run: the build wrote {flat} for version 1.0.1, for which no flat zip is due")):
            with self.subTest(latch=latch, tools_latch=tools_latch), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name), flat=latch, tools_flat=tools_latch)
                (code, out, err), writer_runs, downloads, copied = self.run_flat(fixture)
                self.assertEqual((code, printed_success(out)), (1, False), f"exit {code}\n{out}{err}")
                self.assertEqual(last_line(err), message, f"the run did not end at the check of the build\n{out}{err}")
                self.assertNotIn("the flat zip path", out)
                self.assertEqual(writer_runs, [], "the writer's stand-in ran after the build that the run refuses")
                self.assertIsNotNone(downloads, "the git wrapper copied no site/downloads/")
                self.assertEqual(self.flat_names(path.name for path in downloads.iterdir()), [])

    def test_a_fault_on_the_flat_path_fails(self):
        # The docstring describes this case: (the fault, the value planted, the pattern of the arguments of the
        # runs of python3 that the stand-in counts, the number of the run after which it makes the fault, the
        # commands of the fault, the message).
        flat = "cleanlanguage-flat-1.0.1.zip"
        build, flip = "*release-package.py*", "*set-release-links.py*--plugin-checksum*"
        zeros = "0" * 64
        for state, latch, pattern, number, fault, message in (
                ("a second build with another flat zip", "1.0.1", build, 2,
                 f"printf '%s  {flat}\\n' {zeros} > dist/{flat}.sha256",
                 f"the flat zip build is not reproducible: {DRY_FLAT_CHECKSUM} vs {zeros} under a different "
                 "umask/ZIPOPT"),
                ("a refused build that leaves the flat zip", "1.0.1", build, 3, f"printf 'left\\n' > dist/{flat}",
                 f"the refused build left dist/{flat} in place"),
                ("a flip without the flat zip", "1.0.1", flip, 1, f"rm site/downloads/{flat}",
                 f"site/downloads/{flat} is not a regular file after the flip, which hosts the complete pair of "
                 "1.0.1"),
                ("a flat sidecar that is not the dist manifest", "1.0.1", flip, 1,
                 f"printf '\\n' >> site/downloads/{flat}.sha256",
                 f"site/downloads/{flat}.sha256 is not byte-equal to the version-named dist manifest of the build"),
                ("a flat zip of a version that is not due", "", flip, 1, f"printf 'stray\\n' > site/downloads/{flat}",
                 f"site/downloads/{flat} is in place after the flip of version 1.0.1, for which no flat zip is due")):
            with self.subTest(state=state), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name), flat=latch)
                wrapper = fixture.tmp / "wrapper"
                wrapper.mkdir()
                real = shutil.which("python3", path=fixture.env["PATH"])
                self.assertIsNotNone(real, "no python3 on PATH")
                matched, faulted = shlex.quote(str(wrapper / "matched")), shlex.quote(str(wrapper / "faulted"))
                (wrapper / "python3").write_text(
                    "#!/bin/sh\n"
                    f"{shlex.quote(real)} \"$@\"\n"
                    "status=$?\n"
                    "case \"$*\" in\n"
                    f"  {pattern})\n"
                    f"    printf 'run\\n' >> {matched} || exit 97\n"
                    f"    if [ \"$(wc -l < {matched})\" -eq {number} ]; then\n"
                    f"      {fault} || exit 97\n"
                    f"      : > {faulted} || exit 97\n"
                    "    fi ;;\n"
                    "esac\n"
                    "exit \"${status}\"\n", encoding="utf-8")
                (wrapper / "python3").chmod(0o755)
                code, out, err = run_script(fixture.script, fixture.env, wrapper)
                self.assertTrue((wrapper / "faulted").exists(), f"the python3 stand-in made no fault\n{out}{err}")
                self.assertEqual((code, printed_success(out)), (1, False), f"exit {code}\n{out}{err}")
                self.assertEqual(last_line(err), f"release-dry-run: {message}",
                                 f"the run did not end at the check that the fault defeats\n{out}{err}")
                self.assertNotIn("the flat zip path", out)

    def hosting(self, fixture: Fixture, versions: tuple, latch: str, without: str = "") -> dict:
        """Commit in fixture, in place of its lone plugin zip, the files of the hosted pair of each of versions,
        each as hosted_names names them at latch, other than the file named without, and return the entries of
        site/downloads/ as that commit holds them, each with its bytes."""
        downloads = fixture.main / "site" / "downloads"
        (downloads / "cleanlanguage-plugin-0.9.0.zip").unlink()
        for version in versions:
            for hosted_name in hosted_names(version, latch):
                if hosted_name != without:
                    (downloads / hosted_name).write_text(f"{hosted_name}\n", encoding="utf-8")
        fixture.git("add", "-A")
        fixture.git("commit", "-q", "-m", "The hosted pairs of the run")
        return {path.name: path.read_bytes() for path in downloads.iterdir()}

    def test_a_due_pair_above_the_cap_goes_with_its_flat_zip(self):
        # The docstring describes this case: 5 hosted pairs of 6 files, the oldest of which the run evicts.
        versions = ("0.9.5", "0.9.6", "0.9.7", "0.9.8", "0.9.9")
        with tempfile.TemporaryDirectory() as name:
            fixture = Fixture(Path(name), flat="0.9.5")
            hosted = self.hosting(fixture, versions, "0.9.5")
            old, new = hosted_names("0.9.5", "0.9.5"), hosted_names("1.0.1", "0.9.5")
            self.assertEqual((len(old), len(new), len(self.flat_names(hosted))), (6, 6, 10))
            (code, out, err), writer_runs, downloads, copied = self.run_flat(fixture)
            self.assertEqual((code, printed_success(out)), (0, True), f"exit {code}\n{out}{err}")
            self.assertIn(FLAT_RAN.format(latch="0.9.5"), out)
            self.assertIsNotNone(downloads, "the git wrapper copied no site/downloads/")
            self.assertEqual(sorted(path.name for path in downloads.iterdir()),
                             sorted((set(hosted) - set(old)) | set(new) | {"SHA256SUMS"}),
                             "site/downloads/ of the dry run's worktree is not the hosted entries with the 6 files "
                             "of 0.9.5 replaced by the 6 of 1.0.1, and SHA256SUMS")
            self.assertEqual(copied, sorted(hosted),
                             "site/downloads/ of the copy of step 1d does not hold the hosted entries, the 6 files "
                             "of 0.9.5 included, and no file of the dry-run version")

    def test_a_due_pair_without_a_flat_file_fails(self):
        # The docstring describes this case: the hosted pair of 0.9.7 lacks its flat zip, or the sidecar of that zip.
        versions = ("0.9.5", "0.9.6", "0.9.7", "0.9.8", "0.9.9")
        message = ("release-dry-run: site/downloads/ hosts an incomplete pair of version 0.9.7; from version 0.9.5 "
                   "every hosted pair is complete with its flat zip, the 3 zips and a .zip.sha256 sidecar beside "
                   "each, so the dry run stops instead of evicting it")
        for without in ("cleanlanguage-flat-0.9.7.zip", "cleanlanguage-flat-0.9.7.zip.sha256"):
            with self.subTest(without=without), tempfile.TemporaryDirectory() as name:
                fixture = Fixture(Path(name), flat="0.9.5")
                hosted = self.hosting(fixture, versions, "0.9.5", without)
                self.assertNotIn(without, hosted)
                (code, out, err), writer_runs, downloads, copied = self.run_flat(fixture)
                self.assertEqual((code, printed_success(out)), (1, False), f"exit {code}\n{out}{err}")
                self.assertEqual(last_line(err), message, f"the run did not end at the incomplete pair\n{out}{err}")
                self.assertEqual(writer_runs, [])
                self.assertIsNotNone(downloads, "the git wrapper copied no site/downloads/")
                self.assertEqual({path.name: path.read_bytes() for path in downloads.iterdir()}, hosted,
                                 "the run did not leave the hosted files as the commit holds them")


class FlatHostedCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # As the hosted-state cases: the day of the run, read once, and the commit dates left to the clock.
        cls.today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.tmp = Path(folder.name)
        cls.env = {key: value for key, value in environment(cls.tmp).items()
                   if key not in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE")}
        cls.env["DRY_DATE"] = cls.today
        skill = (REPO_ROOT / "cleanlanguage/skills/cleanlanguage/SKILL.md").read_text(encoding="utf-8")
        found = re.search(r"^Version:[ \t]*([0-9]+\.[0-9]+\.[0-9]+)", skill, re.M)
        if found is None:
            raise AssertionError("SKILL.md of the revision under test holds no Version: line")
        cls.version = found.group(1)
        major_minor, patch = cls.version.rsplit(".", 1)
        cls.dry_version = f"{major_minor}.{int(patch) + 1}"
        cls.oldest = versions_below(cls.version, 4)[-1]

    def flat_run(self, name: str, latch: str):
        """Build the hosted tree named name with latch planted and 4 older pairs kept, run its script as the
        hosted copy case does, and return the entries of site/downloads/ of the tree, the case's folder and
        what run_bounded returns."""
        self.root, version = hosted_tree(self.tmp, self.env, self.today, name=name, older=4, flat=latch)
        self.assertEqual(version, self.version)
        self.assertEqual(latch_of(self.root), latch)
        before = sorted(entry.name for entry in (self.root / "site" / "downloads").iterdir())
        # dry_run of the hosted-state cases reads tmp, env and root of the case that it is given.
        case, result = HostedStateCases.dry_run(self, f"{name}-run", copy=True)
        return before, case, result

    def assert_flat_run(self, latch: str, before: list, case: Path, code: int, out: str, err: str) -> tuple:
        """Assert what both cases require of a run at latch, and return the names of the oldest pair and of the
        dry-run version's pair at latch, and the entries of site/downloads/ in the copy of step 1d."""
        old, new = hosted_names(self.oldest, latch), hosted_names(self.dry_version, latch)
        for hosted_name in old:
            self.assertIn(hosted_name, before)
        self.assertEqual(code, 0, f"the dry run of the hosted tree exited {code}\n{out}{err}")
        self.assertTrue(out.endswith(
            f"release-dry-run: the flat zip path ran for version {self.dry_version}, which is due from version "
            f"{latch}.\nrelease-dry-run: every step, gate, and assertion passed for v{self.dry_version} (nothing "
            "was published).\n"), f"the run did not print that the flat path ran, and then the success message\n{out}")
        self.assertEqual(lines_of(case / "downloads"), sorted((set(before) - set(old)) | set(new)),
                         f"site/downloads/ of the dry run's worktree, as the run left it, is not the hosted entries "
                         f"with the files of {self.oldest} replaced by the 6 of {self.dry_version}")
        for name in ("_headers", "_redirects", "site.json"):
            text = (case / name).read_text(encoding="utf-8")
            for hosted_name in old:
                self.assertNotIn(hosted_name, text, f"{name} of the dry run's worktree still names {hosted_name}")
        for name in ("_headers", "site.json"):
            text = (case / name).read_text(encoding="utf-8")
            for hosted_name in new:
                self.assertIn(hosted_name, text, f"{name} of the dry run's worktree does not name {hosted_name}")
        folders = lines_of(case / "copy-folder")
        self.assertEqual([Path(folder).name for folder in folders], ["tree"],
                         "the read of the zero placeholder did not run once, in the throwaway copy")
        return old, new, sorted(lines_of(case / "copy-downloads"))

    def test_a_hosted_tree_at_the_latch_evicts_and_hosts_6_files(self):
        # The docstring describes this case: the latch is the dry-run version, so no hosted version is due.
        before, case, (code, out, err) = self.flat_run("at-the-latch", self.dry_version)
        self.assertEqual([name for name in before if name.startswith("cleanlanguage-flat")], [])
        old, new, held = self.assert_flat_run(self.dry_version, before, case, code, out, err)
        self.assertEqual((len(old), len(new)), (4, 6))
        self.assertEqual(held, before)

    def test_the_pre_tag_copy_holds_no_flat_file(self):
        # The docstring describes this case: the latch is the oldest hosted version, so each of the 5 is due.
        before, case, (code, out, err) = self.flat_run("all-due", self.oldest)
        self.assertEqual(len([name for name in before if name.startswith("cleanlanguage-flat")]), 10)
        old, new, held = self.assert_flat_run(self.oldest, before, case, code, out, err)
        self.assertEqual((len(old), len(new)), (6, 6))
        for hosted_name in new:
            self.assertNotIn(hosted_name, held,
                             f"site/downloads/ of the copy of step 1d holds {hosted_name}, which a version-bump "
                             "pull request does not ship")
        self.assertEqual(held, before,
                         "site/downloads/ of the copy of step 1d does not hold the entries of the hosted tree, the "
                         f"6 files of {self.oldest} included")


# The names and paths of the texts that the text case reads, which its docstring paragraph lists.
HEADER = "the script's header"
SCRIPT_COMMENTS = "the script's other comment lines"
DOCSTRING = "the test's docstring"
TEST_COMMENTS = "the test's comment lines"
COMMITTED_SQUASH = REPO_ROOT / ".github" / "squash" / "290.txt"
DESCRIPTION = REPO_ROOT / "PR-BODY.md"
SQUASH_MESSAGE = REPO_ROOT / "SQUASH-MSG"
COMMITTED = ".github/squash/290.txt"
EXPORTED = {"PR-BODY.md": DESCRIPTION, "SQUASH-MSG": SQUASH_MESSAGE}
# The end of the subject that the docstring paragraph of the text case names for SQUASH-MSG.
OWN_SUBJECT_END = "(#290)"
# The 2 squash messages and the description, whose role the docstring paragraph of the text case states.
HOUSE = (COMMITTED, "PR-BODY.md", "SQUASH-MSG")
# (name, the text that states the block, first words, last words, the texts that repeat it) of each
# block of the first check of the text case, which its docstring paragraph states.
REPEATED = (
    ("the residual", HEADER, "Residual: the proof does not catch", "standard error while that listing runs.",
     HOUSE),
    ("the filter remainder", HEADER, "So no filter runs during a git call of the dry run,",
     "comes to name during the run.", HOUSE),
    ("the tools remainder", HEADER, "The git calls of the tools that the script runs", "attribute and filter settings.",
     HOUSE),
    ("the residual of the test", DOCSTRING, "Residual of the test:", "with its default ref backend.", HOUSE),
)
# (name, sentence, the texts that hold it) of each sentence of the second check of the text case, which
# its docstring paragraph states.
SENTENCES = (
    ("the listing rule",
     "The tag and note listing of each snapshot and the listing of the leak check fail the run when git writes "
     "anything to standard error while it lists, as when git for-each-ref skips a ref whose name it rejects, "
     "with a warning, and still exits 0.", (HEADER,) + HOUSE),
    ("the scope of another worktree's writes",
     "A ref that another worktree writes during the run fails the proof only when it is a tag or a note, when "
     "it is the HEAD of the script's worktree or the branch that worktree has checked out, when it is a ref "
     "that git for-each-ref lists from the script's worktree, created or moved onto the dry-run commit or a "
     "descendant of it, or when git fails or writes to standard error while it lists the refs of a snapshot "
     "or of the leak check, as it does for a ref whose name it rejects; any other such write is outside the "
     "proof.", (HEADER,) + HOUSE),
    ("the shallow-clone caveat",
     "In a shallow clone, the leak check, which reads with the shallow file turned off, finds the parents of "
     "a commit at the shallow boundary missing, so there it can fail the run on git's message about them or "
     "naming a ref that does not contain the dry-run commit; release-dry-run.yml checks out the whole "
     "history, so its run is not shallow.", (HEADER,) + HOUSE),
    ("the exemption of the trace2 case",
     "Each of those 4 is exempt from these settings only in the argument form and with the GIT_ATTR_SOURCE "
     "that the script gives it, and only once, so a later run in that form must run with them.",
     (DOCSTRING, COMMITTED, "SQUASH-MSG")),
    ("the clearing of the name of the check's file",
     "Before it goes on or fails, the run clears the name of the temporary file of the check of "
     "GIT_ATTR_SOURCE, so that the exit cleanup cannot remove a file that another process makes later under "
     "that name, and then tries to remove the file itself, and fails if that removal fails; a signal that "
     "ends the run between that clearing and that removal, or a failure of that removal, leaves the file "
     "behind, since the exit cleanup then has no name to remove.", (SCRIPT_COMMENTS,) + HOUSE),
)
# The least number of words and the share of words alike of the third check of the text case, which
# its docstring paragraph states.
SHORTEST = 8
ALIKE = 0.85
# The starts of the 2 messages with which git, under LC_ALL=C, says that a folder is in no repository
# and that a .git file is not one, and the message with which the text case skips the committed squash
# message in such a folder; the docstring paragraph of the text case states them.
NOT_A_REPOSITORY = ("fatal: not a git repository", "fatal: invalid gitfile format")
NO_TOP_FOLDER = (f"{COMMITTED} is not in this folder, which git does not name as the top folder of a repository, "
                 "so it is left out of the repeated blocks, the repeated sentences, the check for changed copies and "
                 "the byte comparison of the 2 squash messages; every text that this case does not skip is compared")


def repository_top(folder: Path, timeout: float = TIMEOUT) -> bool:
    """Whether git names folder as the top folder of a repository, asked as the docstring paragraph of
    the text case states, with timeout the bound in seconds. Return False when git exits 128 with 1 of
    NOT_A_REPOSITORY at the start of its standard error, or names another folder; raise
    AssertionError, which fails the case and never skips it, when git cannot answer."""
    try:
        with tempfile.TemporaryDirectory() as name:
            env = environment(Path(name))
            env["GIT_CEILING_DIRECTORIES"] = str(folder.parent)
            code, out, err = run_bounded([real_git(env), "rev-parse", "--show-toplevel"], env, folder, timeout)
    except (OSError, UnicodeDecodeError) as error:
        raise AssertionError(f"git could not answer whether {folder} is the top folder of a repository: "
                             f"{error}") from error
    if code == 128 and err.startswith(NOT_A_REPOSITORY):
        return False
    lines = out.split("\n")
    if code != 0 or err or len(lines) != 2 or not lines[0] or lines[1]:
        raise AssertionError(f"git could not answer whether {folder} is the top folder of a repository: "
                             f"git rev-parse --show-toplevel exited {code} with standard output {out!r} and "
                             f"standard error {err!r}")
    return Path(lines[0]).resolve() == folder.resolve()


def header_text(script: str) -> str:
    """The header that the docstring paragraph of the text case names, without the script's first line
    and without comment marks."""
    lines = []
    for line in script.splitlines()[1:]:
        if not line.startswith("#"):
            break
        lines.append(line[2:] if line.startswith("# ") else line[1:])
    return "\n".join(lines)


def comment_text(source: str, skip_header: bool) -> str:
    """The comment lines of source after its first line, each a line whose first character other than
    a space is #, without their comment marks and the spaces around them; when skip_header, without
    the comment lines at the top that header_text reads."""
    lines, in_header = [], skip_header
    for line in source.splitlines()[1:]:
        if in_header and line.startswith("#"):
            continue
        in_header = False
        if line.strip().startswith("#"):
            lines.append(line.strip().lstrip("#").strip())
    return "\n".join(lines)


def paragraphs(text: str) -> list:
    """The paragraphs of text, each read as the docstring paragraph of the text case reads a block."""
    found, lines = [], []
    for line in text.split("\n") + [""]:
        if line.strip():
            lines.append(line)
        elif lines:
            found.append(" ".join(" ".join(lines).split()))
            lines = []
    return found


def repeated_block(text: str, first: str, last: str):
    """The paragraph of text that holds first, as paragraphs reads it, or None when first occurs in text
    other than once, or when that paragraph does not start with first or does not end with last, which
    the docstring paragraph of the text case requires of a block."""
    if " ".join(text.split()).count(first) != 1:
        return None
    for paragraph in paragraphs(text):
        if first in paragraph:
            return paragraph if paragraph.startswith(first) and paragraph.endswith(last) else None
    return None


def first_difference(block: str, other: str) -> str:
    """The first word at which 2 blocks differ, with its number, counted from 1."""
    words, others = block.split(), other.split()
    for number, (word, another) in enumerate(zip(words, others), 1):
        if word != another:
            return f"word {number}, {word!r} against {another!r}"
    return f"word {min(len(words), len(others)) + 1}, where the shorter block ends"


def sentences(text: str) -> list:
    """The sentences of text of at least SHORTEST words, each listed once, read and split as the
    docstring paragraph of the text case states for its third check, the last ending at the end of
    text."""
    flat = " ".join(text.replace("`", "").split())
    return list(dict.fromkeys(part for part in re.split(r"(?<=[.;:]) ", flat) if len(part.split()) >= SHORTEST))


def drifted_copies(texts: dict) -> list:
    """Each pair of sentences of 2 texts of texts, other than the 2 squash messages, that differ
    although difflib.SequenceMatcher finds their words at least ALIKE alike, each as 2 lines that name
    the text and quote the sentence."""
    found = []
    split = {name: [(part, part.split()) for part in sentences(text)] for name, text in texts.items()}
    names = list(texts)
    for index, name in enumerate(names):
        for other in names[index + 1:]:
            if {name, other} == {COMMITTED, "SQUASH-MSG"}:
                continue
            for sentence, words in split[name]:
                matcher = difflib.SequenceMatcher(None, autojunk=False)
                matcher.set_seq2(words)
                for another, other_words in split[other]:
                    if sentence == another or 2 * min(len(words), len(other_words)) < ALIKE * (
                            len(words) + len(other_words)):
                        continue
                    matcher.set_seq1(other_words)
                    if matcher.real_quick_ratio() >= ALIKE and matcher.quick_ratio() >= ALIKE \
                            and matcher.ratio() >= ALIKE:
                        found.append(f"{name}: {sentence!r}\n{other}: {another!r}")
    return found


class RepeatedTextCases(unittest.TestCase):
    def test_each_repeated_text_is_the_same_in_every_text_that_holds_it(self):
        # The docstring states the 4 checks of this case, the texts that it reads and when it skips 1.
        script = DRY_RUN.read_text(encoding="utf-8")
        source = Path(__file__).read_text(encoding="utf-8")
        texts = {
            HEADER: header_text(script),
            SCRIPT_COMMENTS: comment_text(script, True),
            DOCSTRING: ast.get_docstring(ast.parse(source), clean=False) or "",
            TEST_COMMENTS: comment_text(source, False),
        }
        if COMMITTED_SQUASH.is_file():
            texts[COMMITTED] = COMMITTED_SQUASH.read_text(encoding="utf-8")
        else:
            with self.subTest(text=COMMITTED):
                # The docstring paragraph of this case states how it asks git about this folder and
                # when it fails here instead of skipping.
                self.assertFalse(repository_top(REPO_ROOT), f"{COMMITTED} is missing from a folder that git names "
                                 "as the top folder of a repository, as a checkout is")
                self.skipTest(NO_TOP_FOLDER)
        # The docstring paragraph of this case states when it compares PR-BODY.md and SQUASH-MSG and how it
        # skips each otherwise.
        subject = SQUASH_MESSAGE.read_text(encoding="utf-8").split("\n", 1)[0] if SQUASH_MESSAGE.is_file() else None
        for place, path in EXPORTED.items():
            checks = ("the repeated blocks, the repeated sentences, the check for changed copies and the byte "
                      "comparison of the 2 squash messages" if place == "SQUASH-MSG" else
                      "the repeated blocks, the repeated sentences and the check for changed copies")
            if path.is_file() and subject is not None and subject.endswith(OWN_SUBJECT_END):
                texts[place] = path.read_text(encoding="utf-8")
            elif path.is_file() and subject is None:
                with self.subTest(text=place):
                    self.skipTest(f"{place} at the top of the repository cannot be identified as a text of PR 290, "
                                  f"since SQUASH-MSG there is missing, so it is left out of {checks}; every text "
                                  "that this case does not skip is compared")
            elif path.is_file():
                with self.subTest(text=place):
                    self.skipTest(f"{place} at the top of the repository is not a text of PR 290, since SQUASH-MSG "
                                  f"there does not end its subject with {OWN_SUBJECT_END}, so it is left out of "
                                  f"{checks}; every text that this case does not skip is compared")
            else:
                with self.subTest(text=place):
                    self.skipTest(f"{place} is not at the top of the repository, as in a checkout, so it is left "
                                  f"out of {checks}; every text that this case does not skip is compared")
        for name, source_text, first, last, copies in REPEATED:
            with self.subTest(block=name):
                stated = repeated_block(texts[source_text], first, last)
                self.assertIsNotNone(stated, f"{name}: {source_text} holds no paragraph that starts with {first!r} "
                                     f"and ends with {last!r}, or holds its first words other than once")
                for place in copies:
                    if place not in texts:
                        continue
                    block = repeated_block(texts[place], first, last)
                    self.assertIsNotNone(block, f"{name}: {place} holds no paragraph that starts with {first!r} "
                                         f"and ends with {last!r}, or holds its first words other than once")
                    self.assertEqual(block, stated, f"{name}: {place} differs from {source_text} at "
                                     f"{first_difference(block, stated)}")
        for name, sentence, places in SENTENCES:
            with self.subTest(sentence=name):
                for place in places:
                    if place not in texts:
                        continue
                    held = " ".join(texts[place].split()).count(sentence)
                    self.assertEqual(held, 1, f"{name}: {place} holds the sentence {held} times, not once, word for "
                                     f"word: {sentence!r}")
        with self.subTest(check="changed copies"):
            found = drifted_copies(texts)
            self.assertEqual(found, [], f"{len(found)} pairs of sentences are changed copies of each other, not "
                             "equal copies:\n" + "\n".join(found))
        if COMMITTED in texts and "SQUASH-MSG" in texts:
            with self.subTest(check="the 2 squash messages"):
                self.assertEqual(COMMITTED_SQUASH.read_bytes(), SQUASH_MESSAGE.read_bytes(),
                                 f"{COMMITTED} and SQUASH-MSG differ")

    def test_the_texts_at_the_top_are_compared_only_when_they_are_those_of_pr_290(self):
        # The docstring describes this case. (the subject of SQUASH-MSG, whether the text case must pass)
        case = "RepeatedTextCases.test_each_repeated_text_is_the_same_in_every_text_that_holds_it"
        for subject, passes in (("Change another thing (#291)", True), ("Change another thing (#290)", False)):
            with self.subTest(subject=subject), tempfile.TemporaryDirectory() as name:
                root = Path(name)
                (root / "tools").mkdir()
                shutil.copyfile(DRY_RUN, root / "tools" / DRY_RUN.name)
                shutil.copyfile(__file__, root / "tools" / Path(__file__).name)
                (root / "PR-BODY.md").write_text("A text that repeats none of the texts.\n", encoding="utf-8")
                (root / "SQUASH-MSG").write_text(f"{subject}\n\nA text that repeats none of the texts.\n",
                                                 encoding="utf-8")
                result = subprocess.run([sys.executable, "-I", str(root / "tools" / Path(__file__).name), case],
                                        cwd=root, capture_output=True, timeout=120, start_new_session=True)
                stderr = result.stderr.decode("utf-8")
                if passes:
                    self.assertEqual(result.returncode, 0, stderr)
                    for place, checks in (
                            ("PR-BODY.md", "the repeated blocks, the repeated sentences and the check for changed "
                                           "copies"),
                            ("SQUASH-MSG", "the repeated blocks, the repeated sentences, the check for changed "
                                           "copies and the byte comparison of the 2 squash messages")):
                        expected = (f"{place} at the top of the repository is not a text of PR 290, since "
                                    f"SQUASH-MSG there does not end its subject with {OWN_SUBJECT_END}, so it is "
                                    f"left out of {checks}; every text that this case does not skip is compared")
                        self.assertIn(f"(text={place!r}) ... skipped {expected!r}", stderr)
                else:
                    self.assertEqual(result.returncode, 1, stderr)
                    self.assertIn("PR-BODY.md holds no paragraph that starts with", stderr)
                    self.assertIn("SQUASH-MSG holds the sentence 0 times", stderr)

    def test_a_description_without_squash_msg_cannot_be_identified(self):
        # The docstring describes this case.
        case = "RepeatedTextCases.test_each_repeated_text_is_the_same_in_every_text_that_holds_it"
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / "tools").mkdir()
            shutil.copyfile(DRY_RUN, root / "tools" / DRY_RUN.name)
            shutil.copyfile(__file__, root / "tools" / Path(__file__).name)
            (root / "PR-BODY.md").write_text("A text that repeats none of the texts.\n", encoding="utf-8")
            result = subprocess.run([sys.executable, "-I", str(root / "tools" / Path(__file__).name), case],
                                    cwd=root, capture_output=True, timeout=120, start_new_session=True)
            stderr = result.stderr.decode("utf-8")
            self.assertEqual(result.returncode, 0, stderr)
            expected = ("PR-BODY.md at the top of the repository cannot be identified as a text of PR 290, since "
                        "SQUASH-MSG there is missing, so it is left out of the repeated blocks, the repeated "
                        "sentences and the check for changed copies; every text that this case does not skip is "
                        "compared")
            self.assertIn(f"(text='PR-BODY.md') ... skipped {expected!r}", stderr)
            self.assertNotIn("is not a text of PR 290", stderr)

    def test_a_folder_is_read_as_a_checkout_only_when_git_names_it_as_the_top_folder(self):
        # The docstring describes this case.
        case = "RepeatedTextCases.test_each_repeated_text_is_the_same_in_every_text_that_holds_it"
        refusal = "fatal: detected dubious ownership in repository"
        warning = "warning: a message on standard error"
        skips = ("empty .git folder", "empty .git file", "another top folder")
        for state in skips + ("repository", "git cannot answer", "no git on PATH", "standard error on exit 0"):
            with self.subTest(state=state), tempfile.TemporaryDirectory() as name:
                root, home = Path(name) / "root", Path(name) / "home"
                (root / "tools").mkdir(parents=True)
                home.mkdir()
                shutil.copyfile(DRY_RUN, root / "tools" / DRY_RUN.name)
                shutil.copyfile(__file__, root / "tools" / Path(__file__).name)
                env = environment(home)
                stand_in = Path(name) / "bin"
                stand_in.mkdir()
                if state == "empty .git folder":
                    (root / ".git").mkdir()
                    (root / ".git").chmod(0o555)
                elif state == "empty .git file":
                    (root / ".git").write_bytes(b"")
                    (root / ".git").chmod(0o444)
                elif state == "another top folder":
                    other = Path(name) / "other"
                    for args in (["init", "-q", str(other)], ["-C", str(other), "config", "core.worktree", str(other)]):
                        code, _, err = run_bounded([real_git(env)] + args, env, home)
                        self.assertEqual(code, 0, err)
                    (root / ".git").write_text(f"gitdir: {other / '.git'}\n", encoding="utf-8")
                elif state == "repository":
                    code, _, err = run_bounded([real_git(env), "init", "-q"], env, root)
                    self.assertEqual(code, 0, err)
                elif state == "no git on PATH":
                    env["PATH"] = str(stand_in)
                else:
                    script = (f"printf '%s\\n' {shlex.quote(refusal)} >&2\nexit 128\n" if state == "git cannot answer"
                              else f"printf '%s\\n' /\nprintf '%s\\n' {shlex.quote(warning)} >&2\nexit 0\n")
                    (stand_in / "git").write_text(f"#!/bin/sh\n{script}", encoding="utf-8")
                    (stand_in / "git").chmod(0o755)
                    env["PATH"] = f"{stand_in}{os.pathsep}{env['PATH']}"
                code, _, stderr = run_bounded([sys.executable, "-I", str(root / "tools" / Path(__file__).name),
                                               case], env, root)
                if state in skips:
                    self.assertEqual(code, 0, stderr)
                    self.assertIn(f"(text={COMMITTED!r}) ... skipped {NO_TOP_FOLDER!r}", stderr)
                    continue
                self.assertEqual(code, 1, stderr)
                self.assertNotIn(f"(text={COMMITTED!r}) ... skipped", stderr)
                if state == "repository":
                    self.assertIn(f"{COMMITTED} is missing from a folder that git names as the top folder of a "
                                  "repository, as a checkout is", stderr)
                elif state == "no git on PATH":
                    self.assertIn("AssertionError: no git on PATH", stderr)
                else:
                    self.assertIn(f"git could not answer whether {root.resolve()} is the top folder of a "
                                  "repository: git rev-parse --show-toplevel exited "
                                  f"{128 if state == 'git cannot answer' else 0}", stderr)
                    self.assertIn(refusal if state == "git cannot answer" else warning, stderr)

    def test_the_top_folder_check_fails_when_git_runs_out_of_time(self):
        # The docstring describes this case.
        with tempfile.TemporaryDirectory() as name:
            stand_in = Path(name) / "bin"
            stand_in.mkdir()
            (stand_in / "git").write_text("#!/bin/sh\nexec sleep 30\n", encoding="utf-8")
            (stand_in / "git").chmod(0o755)
            path = f"{stand_in}{os.pathsep}{os.environ.get('PATH', os.defpath)}"
            with mock.patch.dict(os.environ, {"PATH": path}), \
                    self.assertRaisesRegex(AssertionError, f"^{re.escape(str(stand_in / 'git'))} ran longer than 1 "
                                           "seconds and was killed$"):
                repository_top(Path(name), timeout=1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
